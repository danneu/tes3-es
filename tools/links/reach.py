"""Whether a line's marker opens a topic the line's speaker or quest offers.

A mod layer's topic links only through a marker `@form#` (DEC-0720), so a
marker is a choice the writer made, and a wrong one opens another quest's
topic: "@deuda#" in a line about a casino debt opens the topic of a debt
quest elsewhere, "@Mujer Sabia#" about one tribe's wise woman opens the
topic about another's. The English links the same word by plain matching;
there the link is an accident the line owes nothing for (an `en-accident`
row), and the marker should not have been written (TOOL-0733).

`Reach` reads the English game (tools/mods/merge.py#State: the masters, the
ancestry's English mods and the layer's) once, and `offered` judges one
marker. A topic is offered to a line when one of its responses

  quest    has a Journal filter on a journal the line belongs to: one its
           own filters or result script name, or, for a journal entry, its
           own journal;
  speaker  is said by the line's own speaker id, at any stage, and can
           answer a plain click (`clickable`);
  open     names no speaker id and no journal: a cell, a faction or anyone
           answers it, so the topic is public knowledge;
  helper   names no journal and is said by a speaker of the line's quest
           (an actor whose lines the quest's journals filter or write), and
           can answer a plain click.

A topic whose English id starts with a capital letter, a leading article
aside (a person, a place, a book, "the Fortuna"), is always offered: a line that names the person means the person,
whoever answers. A response a plain click cannot give is left out of the
speaker and helper rules: one filtered by Choice (it answers a button), or
by a Local variable the speaker's script does not declare.

This is a heuristic, not the engine's filter walk: it ignores disposition,
rank, items, deaths and the stage bounds of a journal filter, and it reads
no cell placement. linkmap and link-oracle decide what a line links;
topic_collisions.compatible decides whether a plain match links for a
speaker, which a marker never asks. What none of them models is whether
the marked topic belongs to the line, so this module adds that, measured
on wave w01 of C17 (TOOL-0733). Its rules see no actor behind a line said
by class or faction, so the batch also passes a marker the line's English
owes (tools/mods/batch.py#Loaded.reach_problems).
"""
from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any

from tools.tree.fold import engine_fold

Record = dict[str, Any]

# A journal a result script writes: `Journal "id" 10`, `SetJournalIndex id, 10`.
JOURNAL_CALL = re.compile(
    r'\b(?:journal|setjournalindex)\b[\s,]*(?:"([^"]+)"|([^\s,;"]+))', re.IGNORECASE)
# A script's declared local variables.
DECLARED = re.compile(r'^\s*(?:short|long|float)\s+(\w+)', re.IGNORECASE | re.MULTILINE)


# The articles a name's English id may start with ("the Fortuna"), as
# tools/mods/topic_ids.py#ENGLISH_ARTICLES reads them.
ARTICLES = frozenset({'the', 'a', 'an'})


def is_name(topic: str) -> bool:
    """Whether an English topic id is a name: its first word past a
    leading article starts with a capital ("Mournhold", "the Fortuna")."""
    words = topic.split()
    if len(words) > 1 and words[0].lower() in ARTICLES:
        words = words[1:]
    return bool(words) and words[0][:1].isupper()


def script_journals(text: str) -> set[str]:
    """The journals (engine_fold) a script names in a Journal or
    SetJournalIndex call, comments stripped."""
    out: set[str] = set()
    for raw in text.splitlines():
        for m in JOURNAL_CALL.finditer(raw.split(';', 1)[0]):
            name = (m.group(1) if m.group(1) is not None else m.group(2)).strip()
            if name:
                out.add(engine_fold(name))
    return out


def filter_journals(rec: Mapping[str, Any]) -> frozenset[str]:
    """The journals (engine_fold) a DialogueInfo's Journal filters name."""
    return frozenset(engine_fold(str(f.get('id') or '')) for f in rec.get('filters') or ()
                     if f.get('filter_type') == 'Journal' and f.get('id'))


@dataclass(frozen=True)
class Response:
    """What `offered` needs of one response of a topic."""
    speaker: str                 # speaker_id, engine_fold; '' for none
    journals: frozenset[str]     # its Journal filters' journals
    choice: bool                 # filtered by Choice: it answers a button
    locals: frozenset[str]       # the Local variables its filters ask for

    @classmethod
    def of(cls, rec: Mapping[str, Any]) -> Response:
        filters = rec.get('filters') or ()
        return cls(engine_fold(str(rec.get('speaker_id') or '')), filter_journals(rec),
                   any(f.get('function') == 'Choice' for f in filters),
                   frozenset(engine_fold(str(f.get('id') or '')) for f in filters
                             if f.get('filter_type') == 'Local'))


@dataclass(frozen=True)
class Line:
    """The line a marker sits in: its speaker id (engine_fold, '' for none)
    and the journals it belongs to; `spoken` is False for a journal entry."""
    speaker: str
    journals: frozenset[str]
    spoken: bool = True


def line_of(rec: Mapping[str, Any], topic: str, dialogue_type: str) -> Line:
    """The `Line` of a DialogueInfo record of `topic`: a journal entry
    belongs to its journal, a spoken line to the journals its filters and
    result script name."""
    if dialogue_type == 'Journal':
        return Line('', frozenset({engine_fold(topic)}), spoken=False)
    return Line(engine_fold(str(rec.get('speaker_id') or '')),
                filter_journals(rec) | script_journals(str(rec.get('script_text') or '')))


@dataclass
class Reach:
    """The English game's topics as `offered` reads them."""
    responses: dict[str, list[Response]] = field(default_factory=dict)
    names: dict[str, str] = field(default_factory=dict)          # topic -> id as spelled
    locals: dict[str, frozenset[str]] = field(default_factory=dict)   # actor -> its locals
    helpers: dict[str, set[str]] = field(default_factory=dict)   # journal -> its speakers

    @classmethod
    def build(cls, topics: Iterable[tuple[Record, str, Iterable[Record]]],
              actors: Iterable[Record], scripts: Iterable[Record]) -> Reach:
        """From each dialogue (its record, its type and its live infos), the
        NPC and Creature records and the Script records."""
        out = cls()
        declared = {engine_fold(str(s.get('id') or '')):
                    frozenset(engine_fold(v) for v in DECLARED.findall(str(s.get('text') or '')))
                    for s in scripts}
        for actor in actors:
            script = engine_fold(str(actor.get('script') or ''))
            if script:
                out.locals[engine_fold(str(actor.get('id') or ''))] = \
                    declared.get(script, frozenset())
        helpers: dict[str, set[str]] = defaultdict(set)
        for dial, kind, infos in topics:
            key = engine_fold(str(dial.get('id') or ''))
            found: list[Response] = []
            for rec in infos:
                response = Response.of(rec)
                if response.speaker:
                    for journal in response.journals | script_journals(
                            str(rec.get('script_text') or '')):
                        helpers[journal].add(response.speaker)
                if kind == 'Topic':
                    found.append(response)
            if kind == 'Topic':
                out.responses[key] = found
                out.names[key] = str(dial.get('id') or '')
        out.helpers = dict(helpers)
        return out

    @classmethod
    def of_state(cls, state: Any) -> Reach:
        """From a merged game (tools/mods/merge.py#State)."""
        topics = ((topic.record, str(topic.record.get('dialogue_type') or ''),
                   [line.record for line in topic.order.final()])
                  for topic in state.topics.values())
        actors = (rec for (kind, _key), (rec, _file) in state.flat.items()
                  if kind in ('Npc', 'Creature'))
        scripts = (rec for (kind, _key), (rec, _file) in state.flat.items() if kind == 'Script')
        return cls.build(topics, actors, scripts)

    def clickable(self, response: Response, speaker: str) -> bool:
        """Whether a plain click may give `response` from `speaker`."""
        return not response.choice and response.locals <= self.locals.get(speaker, frozenset())

    def why(self, topic: str, line: Line) -> str:
        """The rule (module doc) by which `topic` (an English id) is offered
        to `line`; '' when none is. A topic the game lacks is offered: the
        link checks own that finding."""
        key = engine_fold(topic)
        responses = self.responses.get(key)
        if responses is None:
            return 'unknown'
        if is_name(self.names.get(key, '')):
            return 'name'
        helpers = set().union(*(self.helpers.get(j, set()) for j in line.journals))
        for response in responses:
            if response.journals & line.journals:
                return 'quest'
            if (line.spoken and line.speaker and response.speaker == line.speaker
                    and self.clickable(response, line.speaker)):
                return 'speaker'
            if response.journals:
                continue
            if not response.speaker and not response.choice:
                return 'open'
            if response.speaker in helpers and self.clickable(response, response.speaker):
                return 'helper'
        return ''

    def offered(self, topic: str, line: Line) -> bool:
        return bool(self.why(topic, line))

    def speakers(self, topic: str, most: int = 3) -> str:
        """Who answers `topic`, for a message: its speaker ids and journals."""
        responses = self.responses.get(engine_fold(topic), [])
        who = sorted({r.speaker for r in responses if r.speaker})
        quests = sorted({j for r in responses for j in r.journals})
        parts = []
        if who:
            parts.append('said by ' + ', '.join(who[:most]) + (' ...' if len(who) > most else ''))
        if quests:
            parts.append('in ' + ', '.join(quests[:most]) + (' ...' if len(quests) > most else ''))
        return '; '.join(parts) or 'no plain response'
