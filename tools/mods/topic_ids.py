"""Batches of a mod layer's new topic ids: list, extract, judge and write
rows of its `topics.tsv` (TOOL-0717).

A topic the English mod adds takes the Spanish id of a row of the layer's
own `topics.tsv` (tools/mods/renames.py#Maps.own_rows); until it has one,
the build refuses every line, script and record that names it. This module
gives those rows the batch path a `names` row and a cell name have:

  list     `python3 -m tools.mods.strings list --topics-unnamed` lists each
           live topic of the English mod that no topics.tsv of the chain
           names (`unnamed`), in the mod's order, as rows of the strings
           TSV: type `Dialogue`, kind `topic`, reason `new`. With
           `--topic-order <tsv>` (a `topic_en` column) it lists only the
           file's topics still unnamed, in the file's order.
  extract  `batch extract` (or `strings units`, which `just run prepare
           --topics-unnamed` runs) gives one item per topic (`items_for`):
           type `topics`, id the English. With context it carries
           `answers`, the topic's own lines with their speakers; `links`,
           the spoken lines whose English links it as a whole word for a
           speaker who can say it (tools/links/topic_graph.py#Side.link_sets);
           `prefix`, those that link it only by a word's start; `adds`,
           the lines and scripts that AddTopic it; each list at most MOST,
           the rest in the chunk's sidecar by key (`more`); `counts`;
           `settled`, what the chain already says for that English (a
           `names` row of any kind, core's renderings of a name, a cell part,
           a term); `near`, the chain's topics whose English differs from it
           only by an article or a number, with their Spanish ids. No
           count of the Spanish lines an id would paint: a mod layer's
           topics link only by markup (owner, 2026-12-01).
  apply    `batch apply` of a file of `topics` items (`judge`): `es_new`
           becomes the topic's row (master the mod, kind Topic), its
           `rationale` the row's note. An answer fails that is empty, keeps
           a leading article, capitalizes an English id written in lower
           case (`form_problems`), keeps the English without a rationale, or holds a tab, a
           line break or a character Windows-1252 lacks. Two topics whose ids
           fold the same (the engine folds only A to Z, DEC-0639) fail, in
           the batch or against the chain, and so does any problem
           `Maps.own_problems` finds in the rows after the batch that it
           did not find before (a Spanish id the parent already holds). The
           dry run prints each row change; it runs no generator. In
           `apply-each` a topic batch
           runs alone, each judged against the rows the ones before would
           leave (as cell batches are, TOOL-0694).

`needed` lists the unnamed topics a selection of the mod's records needs:
a line of the topic, a line whose English links it whole, an AddTopic of
it. `just run prepare --journal/--topic` refuses a selection that needs one
(TOOL-0719): its lines would wait, or fail linkmap once the topic is named.
"""
from __future__ import annotations

import argparse
from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
import re
import sys
from typing import Any

from tools.layout import Tree
from tools.links import linkmap, topic_collisions, topic_graph
from tools.links.topics import Registry, Row as TopicRow, read_registry
from tools.mods import merge, source as mod_source
from tools.mods.merge import fold
from tools.mods.renames import Maps
from tools.tree import protect

Record = dict[str, Any]

TOPICS_TYPE = 'topics'
KIND = 'topic'
FIELD = 'id'
NEW = 'new'
# The entries of each of an item's lists it shows whole; the rest go to the
# chunk's sidecar by key (`more`), at most SIDECAR_MOST of them.
MOST = 12
SIDECAR_MOST = 200
# A leading word no id keeps (the topics.tsv header, DEC-0185).
ARTICLES = frozenset({'el', 'la', 'los', 'las', 'lo', 'un', 'una', 'unos', 'unas'})
ENGLISH_ARTICLES = frozenset({'the', 'a', 'an'})
# A script's AddTopic and the id it names.
ADD_TOPIC = re.compile(r'\baddtopic\b[\s,]*(?:"([^"]+)"|([^\s,"()]+))', re.I)
WORD = re.compile(r"[a-z0-9']+")
# A run of letters, accented ones included.
LETTERS = re.compile(r"[^\W\d_]+")


# --- what the mod adds ------------------------------------------------------------

def unnamed(maps: Maps, records: Iterable[Record]) -> list[str]:
    """The English ids of the live topics the mod adds that no topics.tsv
    of the chain (the parent's ancestry's, the layer's own) names, in the
    mod's order, each once."""
    out: dict[str, str] = {}
    for rec in records:
        if (rec.get('type') == 'Dialogue' and rec.get('dialogue_type') == 'Topic'
                and not merge.deleted(rec) and str(rec.get('id') or '').strip()):
            english = str(rec['id'])
            if not maps.topics_of(english):
                out.setdefault(fold(english), english)
    return list(out.values())


def read_order(path: str) -> list[str]:
    """The English topics of an order file, in its order: the `topic_en`
    column its `#` header names, else the first column."""
    column = 0
    out: list[str] = []
    with open(path, encoding='utf-8') as stream:
        for number, line in enumerate(stream, 1):
            line = line.rstrip('\n')
            if line.startswith('#'):
                names = [part.strip() for part in line.lstrip('#').split('\t')]
                if 'topic_en' in names:
                    column = names.index('topic_en')
                continue
            if not line.strip():
                continue
            parts = line.split('\t')
            if len(parts) <= column or not parts[column].strip():
                raise ValueError(f'{path}:{number}: no topic in column {column + 1}')
            out.append(parts[column])
    return out


def listing(layout: Tree, layer: str, order: str | None = None) -> list[dict[str, str]]:
    """The unnamed topics as rows of the strings TSV
    (tools/mods/strings.py#COLUMNS); with `order`, those of the order file,
    in its order, a topic already named or not the mod's left out and
    counted on stderr."""
    maps = Maps(layout, layout.layer(layer).id, world=False)
    found = unnamed(maps, mod_source.load(layout, maps.layer.id, world=False).records)
    names = found
    if order is not None:
        known = {fold(name): name for name in found}
        wanted = read_order(order)
        names = list(dict.fromkeys(known[fold(name)] for name in wanted if fold(name) in known))
        left = len({fold(name) for name in wanted}) - len(names)
        if left:
            print(f'topics: {left} topics of {order} are named already or not the mod\'s',
                  file=sys.stderr)
    return [{'record': f'Dialogue:{name}', 'key': f'{TOPICS_TYPE}:{name}', 'type': 'Dialogue',
             'id': name, 'topic': '', 'field': FIELD, 'kind': KIND, 'reason': NEW,
             'english': name, 'core_en': '', 'core_es': ''} for name in names]


# --- the English game -------------------------------------------------------------

@dataclass(frozen=True)
class Said:
    """One INFO of the English game: its dialogue's id and type."""
    topic: str
    kind: str
    rec: Record

    @property
    def key(self) -> str:
        return f'{self.topic}:{self.rec.get("id")}'


@dataclass(frozen=True)
class Hit:
    """One line's link to a topic, and whether as a whole word."""
    line: int
    whole: bool


def add_topics(code: str) -> list[str]:
    """The topics a script's AddTopic names, as it spells them, its
    comments aside."""
    text = '\n'.join(line.partition(';')[0] for line in code.splitlines())
    return list(dict.fromkeys(quoted or bare for quoted, bare in ADD_TOPIC.findall(text)))


class English:
    """The English game with the mod (`maps.english_files` and the mod
    last): each topic's answers, the spoken lines and the scripts, and the
    links the lines make, by linkmap's engine model and speaker test."""

    def __init__(self, layout: Tree, maps: Maps, records: Sequence[Record]) -> None:
        from tools.checks.load_order import plugin_file
        state = merge.load(maps.english_files
                           + [plugin_file(str(layout.layer(maps.layer.id).mod), list(records))])
        game = linkmap.game_records(state)
        self.side = topic_graph.scan_english_files([game], structural=False)[0]
        self.lines: list[Said] = []
        self.scripts: list[Record] = []
        self.answers: dict[str, list[int]] = {}
        topic, kind = '', ''
        for rec in game:
            if rec.get('type') == 'Dialogue':
                topic, kind = str(rec.get('id') or ''), str(rec.get('dialogue_type') or '')
            elif rec.get('type') == 'DialogueInfo':
                if kind == 'Topic':
                    self.answers.setdefault(fold(topic), []).append(len(self.lines))
                self.lines.append(Said(topic, kind, rec))
            elif rec.get('type') == 'Script':
                self.scripts.append(rec)
        self._compatible: dict[tuple[str, tuple[str, ...]], bool] = {}

    def hits(self, wanted: Collection[str], lines: Iterable[int] | None = None
             ) -> dict[str, list[Hit]]:
        """Folded topic of `wanted` -> each spoken line of `lines` (all by
        default) whose English links it for its speaker, a Topic line's
        own topic aside (topic_graph.py's self-echo)."""
        out: dict[str, list[Hit]] = {}
        for number in (range(len(self.lines)) if lines is None else lines):
            said = self.lines[number]
            text = str(said.rec.get('text') or '')
            if said.kind not in topic_collisions.LINE_TYPES or not text:
                continue
            matches = self.side.matches(text)
            found = [m for m in matches
                     if m[2] in wanted and not (said.kind == 'Topic' and m[2] == fold(said.topic))]
            if not found:
                continue
            who = topic_collisions.speaker(said.rec)
            whole = {(beg, phrase) for beg, _end, phrase in protect.whole_word_only(text, matches)}
            seen: dict[str, Hit] = {}
            for beg, _end, phrase in found:
                if not self.compatible(phrase, who):
                    continue
                hit = Hit(number, (beg, phrase) in whole)
                old = seen.get(phrase)
                if old is None or (hit.whole and not old.whole):
                    seen[phrase] = hit
            for phrase, hit in seen.items():
                out.setdefault(phrase, []).append(hit)
        return out

    def compatible(self, phrase: str, who: dict[str, str]) -> bool:
        """Whether a speaker with the filters `who` answers the topic
        (topic_graph.py#Side.link_sets' test, cell-blind)."""
        signature = tuple(who[name] for name in topic_collisions.FILTER_FIELDS)
        key = (phrase, signature)
        if key not in self._compatible:
            self._compatible[key] = any(
                topic_collisions.compatible(who, response, cells=False,
                                            actors=self.side.actors)
                for response in self.side.responses.get(phrase, ()))
        return self._compatible[key]

    def adds(self, wanted: Collection[str]) -> dict[str, list[dict[str, str]]]:
        """Folded topic of `wanted` -> the lines and scripts that AddTopic it."""
        out: dict[str, list[dict[str, str]]] = {}
        for number, said in enumerate(self.lines):
            for name in add_topics(str(said.rec.get('script_text') or '')):
                if fold(name) in wanted:
                    out.setdefault(fold(name), []).append(
                        {'type': 'DialogueInfo', 'key': said.key, 'line': str(number)})
        for rec in self.scripts:
            for name in add_topics(str(rec.get('text') or '')):
                if fold(name) in wanted:
                    out.setdefault(fold(name), []).append({'type': 'Script',
                                                           'key': str(rec.get('id'))})
        return out


# --- needed topics ------------------------------------------------------------------

def needed(layout: Tree, maps: Maps, records: Sequence[Record], keys: Collection[str],
           english: English | None = None) -> dict[str, list[str]]:
    """English topic -> why the mod's records of pin keys `keys` need it,
    for each unnamed topic they need: `line <key>` for a line of it (the
    build refuses it), `links <key>` for a line whose English links it
    whole for its speaker (once named, the line must carry it, TOOL-0710),
    `adds <key>` for a line or script that AddTopics it."""
    names = {fold(name): name for name in unnamed(maps, records)}
    if not names:
        return {}
    wanted = {fold(key) for key in keys}
    english = english or English(layout, maps, records)
    out: dict[str, list[str]] = {}

    def need(topic: str, why: str) -> None:
        out.setdefault(names[topic], []).append(why)
    picked = [number for number, said in enumerate(english.lines)
              if fold(mod_source.record_key(said.rec, said.topic)) in wanted]
    for number in picked:
        said = english.lines[number]
        if fold(said.topic) in names and said.kind == 'Topic':
            need(fold(said.topic), f'line {said.key}')
    for topic, found in english.hits(set(names), picked).items():
        for hit in found:
            if hit.whole:
                need(topic, f'links {english.lines[hit.line].key}')
    for number in picked:
        said = english.lines[number]
        for name in add_topics(str(said.rec.get('script_text') or '')):
            if fold(name) in names:
                need(fold(name), f'adds {said.key}')
    for rec in english.scripts:
        if fold(mod_source.record_key(rec, '')) in wanted:
            for name in add_topics(str(rec.get('text') or '')):
                if fold(name) in names:
                    need(fold(name), f'adds Script:{rec.get("id")}')
    return out


def refusal(found: Mapping[str, list[str]], most: int = 20) -> str:
    """The message of a selection that needs unnamed topics."""
    shown = [f'{name} ({len(why)}: {why[0]})' for name, why in list(found.items())[:most]]
    more = f'; and {len(found) - most} more' if len(found) > most else ''
    return (f'the selection needs {len(found)} topics with no Spanish id yet: '
            + '; '.join(shown) + more + '. Name them first (a `topics` run, '
            'tools/mods/topic_ids.py), or select another unit')


# --- extract ------------------------------------------------------------------------

def near_key(english: str) -> tuple[str, ...]:
    """An English id without a leading article, each word without a plural
    ending: two ids with one key differ only by an article or a number."""
    words = WORD.findall(english.lower())
    if words and words[0] in ENGLISH_ARTICLES and len(words) > 1:
        words = words[1:]

    def single(word: str) -> str:
        if word.endswith("'s"):
            word = word[:-2]
        if len(word) > 4 and word.endswith('ies'):
            return word[:-3] + 'y'
        if len(word) > 3 and word.endswith('s') and not word.endswith('ss'):
            return word[:-1]
        return word
    return tuple(single(word) for word in words)


class Context:
    """What an item says beside its topic's lines, read once: the chain's
    topic rows, names tables, core's names and cell rows."""

    def __init__(self, layout: Tree, layer: str, maps: Maps, unnamed_now: Sequence[str]) -> None:
        from tools.mods import cells, names as mod_names
        from tools.tree import cell_table
        self.layer = layer
        self.near: dict[tuple[str, ...], list[tuple[str, str | None]]] = {}
        for registry in (*maps.registries, maps.own_registry):
            for row in registry.rows:
                spanish = registry.spanish(row)
                if row.kind == 'Topic' and row.topic_en and spanish:
                    self.near.setdefault(near_key(row.topic_en), []).append(
                        (row.topic_en, spanish))
        for name in unnamed_now:
            self.near.setdefault(near_key(name), []).append((name, None))
        self.names: dict[str, list[dict[str, str]]] = {}
        for item in layout.ancestry(layer):
            if item.mod is None:
                continue
            for row in mod_names.read(layout, item.id).rows:
                self.names.setdefault(fold(row.english), []).append(
                    {'kind': row.kind, 'es': row.spanish, 'where': row.where})
        self.core: dict[str, list[dict[str, Any]]] = {}
        for (kind, english), spanish in maps.core_names.items():
            if any(es != english for es in spanish):
                self.core.setdefault(fold(english), []).append(
                    {'kind': kind, 'es': sorted(spanish)})
        shown = {row.english: row.spanish for item in layout.ancestry(layer)
                 for row in cell_table.own_rows(item.id)}
        self.cells = {key: sorted(forms) for key, forms in cells.part_forms(shown).items()
                      if any(form.lower() != key for form in forms)}
        self.shown_cells = cell_table.shown_by_key(layer)

    def settled(self, english: str) -> dict[str, Any]:
        from tools.terms import glossary
        out: dict[str, Any] = {}
        key = fold(english)
        for name, found in (('names', self.names.get(key)), ('core', self.core.get(key)),
                            ('cell_parts', self.cells.get(key))):
            if found:
                out[name] = found
        terms = [{'id': term['id'], 'preferred': term['preferred']}
                 for term in glossary.term_reasons(english, 'text', self.layer)]
        if terms:
            out['terms'] = terms
        return out

    def near_of(self, english: str) -> list[dict[str, Any]]:
        return [{'en': en, 'es': es} for en, es in self.near.get(near_key(english), [])
                if fold(en) != fold(english)]


def shown_line(said: Said, shown_cells: Mapping[str, str]) -> dict[str, Any]:
    """A line as an item lists it: its key, speaker, filters and English."""
    from tools.edit.ctx import filter_line, speaker_line
    out: dict[str, Any] = {'key': said.key, 'speaker': speaker_line(said.rec, shown_cells)}
    filters = [filter_line(flt) for flt in said.rec.get('filters') or []]
    if filters:
        out['filters'] = filters
    if said.kind != 'Topic':
        out['dialogue_type'] = said.kind
    out['en'] = str(said.rec.get('text') or '')
    return out


def items_for(layout: Tree, layer: str, rows: list[dict[str, str]], context: bool = True,
              limit: int | None = None) -> list[dict[str, Any]]:
    """One `topics` item per topic row of a strings list, in the rows'
    order; a row that names no unnamed topic of the mod now is reported
    and skipped."""
    layer = layout.layer(layer).id
    maps = Maps(layout, layer, world=False)
    records = mod_source.load(layout, layer, world=False).records
    now = unnamed(maps, records)
    known = {fold(name): name for name in now}
    chosen: list[str] = []
    for row in rows:
        name = known.get(fold(row['english']))
        if name is None:
            print(f'batch: {row["english"]!r}: no topic of the mod without a Spanish id now',
                  file=sys.stderr)
            continue
        if name in chosen:
            continue
        chosen.append(name)
        if limit is not None and len(chosen) >= limit:
            break
    items: list[dict[str, Any]] = [{
        'type': TOPICS_TYPE, 'id': name, 'field': FIELD, 'en': name, 'es': '',
        'flags': [NEW], 'protect': [], 'twins': [],
        'meta': {'layer': layer, 'key': f'{TOPICS_TYPE}:{name}', 'english': name}}
        for name in chosen]
    if not context or not items:
        return items
    english = English(layout, maps, records)
    wanted = {fold(name) for name in chosen}
    hits = english.hits(wanted)
    adds = english.adds(wanted)
    about = Context(layout, layer, maps, now)
    for item in items:
        topic = fold(item['id'])
        found = hits.get(topic, [])
        whole = [hit for hit in found if hit.whole]
        lists: dict[str, list[dict[str, Any]]] = {
            'answers': [shown_line(english.lines[n], about.shown_cells)
                        for n in english.answers.get(topic, [])],
            'links': [shown_line(english.lines[hit.line], about.shown_cells) for hit in whole],
            'prefix': [shown_line(english.lines[hit.line], about.shown_cells)
                       for hit in found if not hit.whole],
            'adds': [({'key': add['key'], 'type': add['type']} if add['type'] == 'Script'
                      else shown_line(english.lines[int(add['line'])], about.shown_cells))
                     for add in adds.get(topic, [])]}
        item['counts'] = {name: len(entries) for name, entries in lists.items()}
        shared: dict[str, dict[str, Any]] = {'journals': {}, 'speakers': {}, 'lines': {}}
        more: dict[str, list[str]] = {}
        for name, entries in lists.items():
            if entries[:MOST]:
                item[name] = entries[:MOST]
            for entry in entries[MOST:MOST + SIDECAR_MOST]:
                if 'en' in entry:
                    shared['lines'][entry['key']] = {k: v for k, v in entry.items() if k != 'key'}
                more.setdefault(name, []).append(entry['key'])
        if more:
            item['more'] = more
        if any(shared.values()):
            # tools/mods/batch.py#SHARED: the sidecar's part of the item.
            item['_shared'] = {kind: lines for kind, lines in shared.items() if lines}
        settled = about.settled(item['id'])
        if settled:
            item['settled'] = settled
        near = about.near_of(item['id'])
        if near:
            item['near'] = near
    return items


# --- apply --------------------------------------------------------------------------

@dataclass
class Chain:
    """What a topic batch is judged against, loaded once per session
    (tools/mods/batch.py#Session): the parent's maps and the mod's records.
    The layer's own topics.tsv is read on every judgment."""
    layout: Tree
    layer: str
    maps: Maps
    records: Sequence[Record]
    # The rows the staged batches judged so far would leave; None until
    # the first (`judge`'s `staged`).
    staged: list[TopicRow] | None = None

    @property
    def registry(self) -> Registry:
        return read_registry(self.layout.place(self.layer, 'topics'))


def load_chain(layout: Tree, layer: str, maps: Maps | None = None,
               records: Sequence[Record] | None = None) -> Chain:
    layer = layout.layer(layer).id
    maps = maps or Maps(layout, layer, world=False)
    if records is None:
        records = mod_source.load(layout, layer, world=False).records
    return Chain(layout, layer, maps, records)


@dataclass
class Answer:
    problems: list[str] = field(default_factory=list)
    english: str = ''
    spanish: str = ''
    note: str = ''


def form_problems(english: str, es: str) -> list[str]:
    """What the house form of a topic id (the topics.tsv header, DEC-0185)
    and the plugin's encoding say of `es`."""
    out: list[str] = []
    if es != es.strip() or '  ' in es:
        out.append('no leading, trailing or double space')
    if any(c in es for c in '\t\r\n'):
        out.append('a topic id holds no tab and no line break')
    try:
        es.encode('cp1252')
    except UnicodeEncodeError as error:
        out.append(f'a character Windows-1252 lacks: {error}')
    words = es.split()
    if len(words) > 1 and words[0].lower() in ARTICLES:
        out.append(f'no leading article ({words[0]!r})')
    first_es = next(iter(LETTERS.findall(es)), '')
    if (first_es[:1].isupper() and lower_case(english)
            and first_es.casefold() not in names_within(english)):
        out.append(f'the English id is lower case, so the Spanish one is too ({es!r})')
    return out


def lower_case(english: str) -> bool:
    """Whether an English id starts in lower case, a leading lower-case
    article aside: the topics.tsv header drops it, so its "t" says nothing
    of the case of "the Professor" (DEC-0185)."""
    words = english.split()
    if len(words) > 1 and words[0] in ENGLISH_ARTICLES:
        words = words[1:]
    first = next((c for c in ' '.join(words) if c.isalpha()), '')
    return first.islower()


def names_within(english: str) -> set[str]:
    """The words an English id capitalizes past its first, folded: a proper
    name the Spanish may keep and move to the front, capital and all
    ("rogue Orlukh" -> "Orlukh renegados")."""
    return {word.casefold() for word in LETTERS.findall(english)[1:] if word[:1].isupper()}


def answer_of(item: Any, names: Mapping[str, str], rows: Mapping[str, TopicRow]) -> Answer:
    """One item judged on its own: `names` are the unnamed topics by fold,
    `rows` the layer's own rows by folded English."""
    from tools.tree import notes as tree_notes
    if not isinstance(item, dict):
        return Answer(['an item must be an object'])
    meta = item.get('meta') if isinstance(item.get('meta'), dict) else {}
    english = str(meta.get('english') or item.get('id') or '')
    if str(item.get('id') or english) != english:
        return Answer([f'id {item.get("id")!r} and meta.english {english!r} differ'])
    row = rows.get(fold(english))
    if fold(english) not in names and row is None:
        return Answer([f'{english!r} names no topic of the mod that the layer names or still '
                       'needs a Spanish id (id and meta.english must be the extracted ones; '
                       'copy the input meta)'])
    english = names.get(fold(english)) or (row.topic_en if row is not None else english)
    es = item.get('es_new')
    if not isinstance(es, str) or not es.strip():
        return Answer(['es_new is empty'], english)
    problems = form_problems(english, es)
    rationale = item.get('rationale')
    if rationale is not None and (not isinstance(rationale, str)
                                  or len(rationale) > tree_notes.LIMIT):
        problems.append(f'rationale must be text of at most {tree_notes.LIMIT} characters')
        rationale = None
    note = (rationale or '').strip()
    if any(c in note for c in '\t\r\n'):
        problems.append('a rationale holds no tab and no line break')
    if es == english and not note:
        problems.append('an id that keeps the English says why in a rationale (a name, a '
                        'one-word place, a coinage, a word core keeps, an in-world word)')
    if row is not None and row.topic_es != es and not note:
        problems.append(f'the row says {row.topic_es!r} ({row.note!r}): a rationale says why '
                        'it changes')
    return Answer(problems, english, es, note or (row.note if row is not None and
                                                  row.topic_es == es else ''))


def master_of(layout: Tree, layer: str) -> str:
    """The `master` column of the layer's rows: its English mod's stem."""
    from pathlib import Path
    return Path(str(layout.layer(layer).mod)).stem


def collisions(rows: Sequence[TopicRow], answered: Collection[str]) -> list[str]:
    """The answered rows (folded English) whose Spanish id folds as another
    English topic's does; one the parent holds is `Maps.own_problems`'."""
    by_id: dict[str, set[str]] = {}
    spelled: dict[str, str] = {}
    for row in rows:
        by_id.setdefault(fold(row.topic_es), set()).add(fold(row.topic_en))
        spelled[fold(row.topic_en)] = row.topic_en
    out: list[str] = []
    for row in rows:
        if fold(row.topic_en) not in answered:
            continue
        others = sorted(spelled[e] for e in by_id[fold(row.topic_es)] - {fold(row.topic_en)})
        if others:
            out.append(f'{row.topic_en!r} -> {row.topic_es!r} folds as the id of '
                       + ', '.join(map(repr, others)) + ' does: two topics never share an id '
                       '(DEC-0176); the engine folds only A to Z (DEC-0639)')
    return out


def write_rows(path: str, rows: Sequence[TopicRow]) -> None:
    """The layer's topics.tsv with `rows`, its leading comment kept, rows
    sorted by English then Spanish, folded as Python lowers them (the
    order `tools/links/topics.py#sort_key` gives one master and kind)."""
    from pathlib import Path
    target = Path(path)
    lines = target.read_text(encoding='utf-8').splitlines() if target.exists() else []
    lead = 0
    while lead < len(lines) and lines[lead].startswith('#'):
        lead += 1
    if any(line.startswith('#') for line in lines[lead:]):
        raise ValueError(f'{path}: a comment after a row; move it to the top first')
    comments = lines[:lead] or ['# master\tkind\ttopic_en\ttopic_es\tnote']
    body = ['\t'.join((row.master, row.kind, row.topic_en, row.topic_es, row.note))
            for row in sorted(rows, key=lambda r: (r.master, r.kind, r.topic_en.lower(),
                                                   r.topic_es.lower()))]
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(''.join(line + '\n' for line in [*comments, *body]), encoding='utf-8')


def judge(items: list[Any], chain: Chain, args: argparse.Namespace,
          staged: bool = False) -> tuple[int, bool]:
    """Judge a batch of `topics` items against the layer's topics.tsv and,
    unless a dry run, write it; the exit code and whether it wrote. A
    `staged` dry run judges against the rows the staged batches before it
    would leave and, when it passes, leaves its own there."""
    registry = chain.registry
    before = (list(chain.staged) if staged and chain.staged is not None
              else [row for row in registry.rows if row.kind == 'Topic'])
    rows = {fold(row.topic_en): row for row in before}
    names = {fold(name): name for name in unnamed(chain.maps, chain.records)}
    failed = 0
    answered: dict[str, Answer] = {}
    for item in items:
        answer = answer_of(item, names, rows)
        where = f"{TOPICS_TYPE}:{item.get('id') if isinstance(item, dict) else item!r}"
        if answer.english and fold(answer.english) in answered:
            answer.problems.append('a second item of the topic')
        if answer.problems:
            failed += 1
            for problem in answer.problems:
                print(f'batch: FAIL {where}: {problem}', file=sys.stderr)
            if not args.force or not answer.spanish:
                continue
        answered[fold(answer.english)] = answer
    master = master_of(chain.layout, chain.layer)
    after = dict(rows)
    changed: list[str] = []
    for key, answer in answered.items():
        new = TopicRow(master, 'Topic', answer.english, answer.spanish, answer.note)
        old = rows.get(key)
        if old is None or (old.topic_es, old.note) != (new.topic_es, new.note):
            after[key] = new
            changed.append(key)
    after_rows = list(after.values())
    for problem in collisions(after_rows, set(answered)):
        failed += 1
        print(f'batch: FAIL {TOPICS_TYPE}: {problem}', file=sys.stderr)
    had = set(own_problems(chain, before))
    for problem in own_problems(chain, after_rows):
        if problem not in had:
            failed += 1
            print(f'batch: FAIL {problem}', file=sys.stderr)
    name = chain.layout.place(chain.layer, 'topics').name
    for key in changed:
        old = rows.get(key)
        if old is not None:
            print(f'{name}: - ' + '\t'.join((old.master, old.kind, old.topic_en, old.topic_es,
                                             old.note)))
        new = after[key]
        print(f'{name}: + ' + '\t'.join((new.master, new.kind, new.topic_en, new.topic_es,
                                         new.note)))
    noops = len(answered) - len(changed)
    counts = f'{name} -{sum(1 for key in changed if key in rows)} +{len(changed)} rows'
    if failed and not args.force:
        print(f'batch apply: {failed} items fail; nothing written', file=sys.stderr)
        return 1, False
    if args.dry_run:
        if staged:
            chain.staged = after_rows
        # tools/runs/run_loop.py#DRY_LINE reads this line's shape.
        print(f'batch apply: {len(changed)} items would change, {noops} no-ops, {failed} '
              f'warnings, {counts} (dry run)')
        return 0, False
    if changed:
        write_rows(registry.path, [*after_rows, *(row for row in registry.rows
                                                  if row.kind != 'Topic')])
    print(f'batch apply: {len(changed)} topics in the topics.tsv of {chain.layer}, {noops} '
          f'no-ops, {failed} warnings, {counts}')
    return 0, bool(changed)


def own_problems(chain: Chain, rows: Sequence[TopicRow]) -> list[str]:
    """`Maps.own_problems` of the layer with `rows` as its own topics.tsv."""
    maps = chain.maps.sibling(chain.layer)
    maps.__dict__['own_registry'] = Registry(rows, chain.registry.path)
    return maps.own_problems()


def is_topics(items: Sequence[Any]) -> bool | None:
    """True for a batch of `topics` items, False for one with none, None
    for a mix, which no one batch may be: they write different files."""
    kinds = {isinstance(item, dict) and item.get('type') == TOPICS_TYPE for item in items}
    return None if len(kinds) > 1 else (kinds == {True})

