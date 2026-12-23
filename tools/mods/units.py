"""The unit plan of a mod layer's dialogue: which unit every line goes to.

plan/261126-1044/D8 keeps each quest's journal and lines together, places a
shared line once and groups the rest of the dialogue by topic. `plan` reads
the English mod and gives every live INFO of a spoken dialogue (Topic,
Greeting, Persuasion, Voice) and every journal entry one `Place`: a unit
(`group`), a block inside it, and how it got there.

A quest group is the set of the mod's journals that lines join: a line that
names two of them, by its filters or its result script
(tools/mods/quests.py#line_journals), joins them. A journal the mod does not
define, such as a vanilla quest a line tests as a gate, joins nothing and
places nothing. The group is named by its first journal in the mod's order.

A line that names a journal of the mod goes once, to the block of the first
one it names. A line that names none goes to the quest group of the first
of these signals that names exactly one group (`SIGNALS`):

  choice chain   a Choice line inherits the group of a line of its topic,
                 with its speaker or none, whose script offers that choice
  speaker+topic  the lines of its speaker and topic that name a journal
  neighbour      the line before or after it in its topic, same speaker
  local          a local variable of its speaker that a quest's lines or
                 the speaker's journal script set
  global         a global that only quest material sets: a script that
                 names a journal, or a line that does. One that anything
                 else sets (`Random100`) ties nothing.
  result script  StartScript of a journal's script, Set of a quest global,
                 AddTopic of a topic a quest owns
  topic owner    half or more of its topic's lines name journals, most of
                 them one group's
  item           an item a quest's scripts or lines add or remove, gold aside

A line its speaker alone ties to a quest stays in its topic's unit (owner
ruling, C18). Every other line goes to the unit of its topic, named by the
topic's English id. Plan order: the quest groups in the order of their first
journal, each group's journal entries first and then its lines block by
block; then the topic units, Topic dialogues before greetings, persuasion
and voice.

`Plan.picks` gives the places as the `group` and `block` columns of a
`strings list` (tools/mods/quests.py#Pick), so `batch extract` and the
packer (tools/mods/batch.py#runs) read them unchanged. `partition` puts
every visible string of the plan's records in one of `PARTS`.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
import re
from typing import Any

from tools.mods import generate, quests
from tools.mods.merge import fold
from tools.mods.source import record_key
from tools.mods.store import LITERAL
from tools.tree.literals import script_literals

Record = dict[str, Any]

SPOKEN: tuple[str, ...] = ('Topic', 'Greeting', 'Persuasion', 'Voice')
JOURNAL = 'Journal'
# How a place was found: a journal's own entry, a line naming a journal,
# a signal of `SIGNALS`, or none (its topic's unit).
ENTRY, NAMED, TOPIC = 'entry', 'journal', 'topic'
SIGNALS: tuple[str, ...] = ('choice chain', 'speaker+topic', 'neighbour', 'local', 'global',
                            'result script', 'topic owner', 'item')
QUESTS, TOPICS = 'quests', 'topics'
# Items no quest owns by moving them.
COMMON_ITEMS = re.compile(r'gold_\d+$')

SET = re.compile(r'\bset\s+("[^"]+"|[\w.\-]+)\s+to\b', re.I)
START = re.compile(r'\bstartscript\b[\s,]*("[^"]+"|[\w\-]+)', re.I)
ADDTOPIC = re.compile(r'\baddtopic\b[\s,]*("[^"]+"|[\w\-]+)', re.I)
ITEM = re.compile(r'\b(?:additem|removeitem)\b[\s,]*("[^"]+"|[\w\-]+)', re.I)
CHOICE = re.compile(r'\bchoice\b(.*)', re.I)
CHOICE_N = re.compile(r'"[^"]*"\s*,?\s*(\d+)')


@dataclass(frozen=True)
class Place:
    """A record's unit: its group, its block (a journal or a topic, as the
    mod spells it), and how it was placed (`ENTRY`, `NAMED`, a signal,
    `TOPIC`)."""
    group: str
    block: str
    how: str

    @property
    def part(self) -> str:
        return TOPICS if self.how == TOPIC else QUESTS


@dataclass
class Line:
    rec: Record
    key: str
    topic: str
    kind: str
    speaker: str
    journals: list[str] = field(default_factory=list)  # the mod's, folded


def code(text: str) -> str:
    """A script without its comments."""
    return '\n'.join(part.partition(';')[0] for part in (text or '').splitlines())


def unquoted(value: str) -> str:
    return fold(value.strip('"'))


def offers(text: str) -> set[int]:
    """The choices a result script offers."""
    return {int(n) for args in CHOICE.findall(code(text)) for n in CHOICE_N.findall(args)}


def choices(rec: Record) -> list[int]:
    """The choices a line answers, by its Choice filters."""
    out: list[int] = []
    for flt in rec.get('filters') or []:
        if flt.get('function') == 'Choice':
            try:
                out.append(int((flt.get('value') or {}).get('data')))
            except (TypeError, ValueError):
                pass
    return out


class Groups:
    """Union-find over the mod's journals; a group is named by its first
    journal in the mod's order."""

    def __init__(self, journals: Sequence[str]) -> None:
        self.rank = {name: number for number, name in enumerate(journals)}
        self.parent = {name: name for name in journals}

    def find(self, name: str) -> str:
        while self.parent[name] != name:
            self.parent[name] = self.parent[self.parent[name]]
            name = self.parent[name]
        return name

    def join(self, names: Sequence[str]) -> None:
        for other in names[1:]:
            a, b = self.find(names[0]), self.find(other)
            if a != b:
                first, last = sorted((a, b), key=self.rank.__getitem__)
                self.parent[last] = first


@dataclass
class Plan:
    """Each record's place by pin key, in plan order; each quest group's
    journals (folded) in the mod's order; the English spelling of each
    journal and topic id."""
    places: dict[str, Place]
    journals: dict[str, list[str]]
    spelled: dict[str, str]
    topics: dict[str, list[str]] = field(default_factory=dict)  # group -> topics

    def units(self) -> list[str]:
        return list(dict.fromkeys(place.group for place in self.places.values()))

    def picks(self, units: Sequence[str] = (), parts: Sequence[str] = ()
              ) -> dict[str, quests.Pick]:
        """The places of the named units and parts, as picks, in plan
        order; a name no unit has is an error."""
        known = {fold(unit): unit for unit in self.units()}
        for name in units:
            if fold(name) not in known:
                raise ValueError(f'the plan has no unit {name!r}')
        for name in parts:
            if name not in (QUESTS, TOPICS):
                raise ValueError(f'a part is {QUESTS} or {TOPICS}, not {name!r}')
        wanted = {fold(name) for name in units}
        return {key: quests.Pick(place.group, place.block) for key, place in self.places.items()
                if fold(place.group) in wanted or place.part in parts}


def lines_of(records: Sequence[Record]) -> tuple[list[Line], list[Line], list[str], dict[str, str]]:
    """The spoken lines and the journal entries, the mod's journals in its
    order (folded), and the English spelling of each journal."""
    spoken: list[Line] = []
    entries: list[Line] = []
    journals: list[str] = []
    spelled: dict[str, str] = {}
    for rec in records:
        if rec.get('type') == 'Dialogue' and str(rec.get('dialogue_type')) == JOURNAL:
            name = fold(rec['id'])
            if name not in spelled:
                journals.append(name)
                spelled[name] = str(rec['id'])
    own = set(journals)
    for rec, dial in quests.dialogue(records):
        kind, topic = str(dial.get('dialogue_type')), str(dial['id'])
        line = Line(rec, record_key(rec, topic), topic, kind, fold(rec.get('speaker_id')))
        if kind == JOURNAL:
            entries.append(line)
        elif kind in SPOKEN:
            line.journals = list(dict.fromkeys(
                name for name in map(fold, quests.line_journals(rec)) if name in own))
            spoken.append(line)
    return spoken, entries, journals, spelled


class Signals:
    """What ties a journal-less line to quest groups, read once from the
    mod's quest material."""

    def __init__(self, records: Sequence[Record], spoken: list[Line], groups: Groups) -> None:
        self.groups = groups
        own = set(groups.parent)
        named = [line for line in spoken if line.journals]
        scripts = {fold(rec['id']): rec for rec in records
                   if rec.get('type') == 'Script' and not rec.get('deleted')
                   and 'DELETED' not in str(rec.get('flags', ''))}
        self.npc_script = {fold(rec['id']): fold(rec['script']) for rec in records
                           if rec.get('type') in ('Npc', 'Creature') and rec.get('script')}
        self.script_journals = {
            sid: {name for name in map(fold, quests.script_journals(str(rec.get('text') or '')))
                  if name in own} for sid, rec in scripts.items()}
        self.script_sets = {sid: {unquoted(v) for v in SET.findall(code(str(rec.get('text') or '')))}
                            for sid, rec in scripts.items()}
        globals_: dict[str, set[str]] = defaultdict(set)
        self.items: dict[str, set[str]] = defaultdict(set)
        self.locals: dict[tuple[str, str], set[str]] = defaultdict(set)
        free: set[str] = set()
        for sid, rec in scripts.items():
            found = self.script_journals[sid]
            text = code(str(rec.get('text') or ''))
            if not found:
                free |= self.script_sets[sid]
                continue
            for var in self.script_sets[sid]:
                if '.' not in var:
                    globals_[var] |= found
            for item in ITEM.findall(text):
                self.items[unquoted(item)] |= found
        for line in spoken:
            text = code(str(line.rec.get('script_text') or ''))
            sets = {unquoted(v) for v in SET.findall(text)}
            if not line.journals:
                free |= sets
                continue
            for var in sets:
                globals_[var] |= set(line.journals)
                if line.speaker:
                    self.locals[(line.speaker, var)] |= set(line.journals)
            for item in ITEM.findall(text):
                self.items[unquoted(item)] |= set(line.journals)
        # A global is a quest's only when nothing outside quest material sets it.
        self.globals = {var: found for var, found in globals_.items() if var not in free}
        self.by_speaker_topic: dict[tuple[str, str], set[str]] = defaultdict(set)
        owned: dict[str, Counter[str]] = defaultdict(Counter)
        size: Counter[str] = Counter(fold(line.topic) for line in spoken)
        for line in named:
            group = self.group_of(line.journals)
            if line.speaker:
                self.by_speaker_topic[(line.speaker, fold(line.topic))] |= group
            for one in group:
                owned[fold(line.topic)][one] += 1
        self.owner: dict[str, str] = {}
        for topic, counts in owned.items():
            top, count = counts.most_common(1)[0]
            total = sum(counts.values())
            if total * 2 >= size[topic] and count * 2 > total:
                self.owner[topic] = top
        self.by_topic: dict[str, list[Line]] = defaultdict(list)
        for line in spoken:
            self.by_topic[fold(line.topic)].append(line)
        self.position = {id(line): number for lines in self.by_topic.values()
                         for number, line in enumerate(lines)}
        self.offering: dict[tuple[str, int], list[Line]] = defaultdict(list)
        for line in spoken:
            for number in offers(str(line.rec.get('script_text') or '')):
                self.offering[(fold(line.topic), number)].append(line)

    def group_of(self, journals: Iterable[str]) -> set[str]:
        return {self.groups.find(name) for name in journals}

    def of(self, line: Line) -> dict[str, set[str]]:
        """The groups each signal but the choice chain names for a
        journal-less line."""
        out: dict[str, set[str]] = {}
        topic, speaker = fold(line.topic), line.speaker
        filters = line.rec.get('filters') or []
        if speaker and (speaker, topic) in self.by_speaker_topic:
            out['speaker+topic'] = set(self.by_speaker_topic[(speaker, topic)])
        near: set[str] = set()
        lines, at = self.by_topic[topic], self.position[id(line)]
        for other in lines[max(at - 1, 0):at] + lines[at + 1:at + 2]:
            if other.journals and speaker and other.speaker == speaker:
                near |= self.group_of(other.journals)
        if near:
            out['neighbour'] = near
        local: set[str] = set()
        if speaker:
            script = self.npc_script.get(speaker, '')
            for flt in filters:
                if flt.get('filter_type') not in ('Local', 'NotLocal'):
                    continue
                var = fold(flt.get('id'))
                if (speaker, var) in self.locals:
                    local |= self.group_of(self.locals[(speaker, var)])
                elif self.script_journals.get(script) and var in self.script_sets[script]:
                    local |= self.group_of(self.script_journals[script])
        if local:
            out['local'] = local
        found = set().union(*(self.group_of(self.globals[fold(flt.get('id'))]) for flt in filters
                              if flt.get('filter_type') == 'Global'
                              and fold(flt.get('id')) in self.globals))
        if found:
            out['global'] = found
        text = code(str(line.rec.get('script_text') or ''))
        result: set[str] = set()
        for name in START.findall(text):
            result |= self.group_of(self.script_journals.get(unquoted(name), ()))
        for var in SET.findall(text):
            if unquoted(var) in self.globals:
                result |= self.group_of(self.globals[unquoted(var)])
        for name in ADDTOPIC.findall(text):
            if unquoted(name) in self.owner:
                result.add(self.owner[unquoted(name)])
        if result:
            out['result script'] = result
        if topic in self.owner:
            out['topic owner'] = {self.owner[topic]}
        moved = set().union(*(self.group_of(self.items[fold(flt.get('id'))]) for flt in filters
                              if flt.get('filter_type') == 'Item'
                              and fold(flt.get('id')) in self.items
                              and not COMMON_ITEMS.match(fold(flt.get('id')))))
        if moved:
            out['item'] = moved
        return out


def first(found: dict[str, set[str]]) -> tuple[str, str] | None:
    """The first signal in `SIGNALS` order naming one group, and the group."""
    for name in SIGNALS:
        if len(found.get(name, ())) == 1:
            return name, next(iter(found[name]))
    return None


def plan(records: Sequence[Record]) -> Plan:
    """The unit plan of the mod's dialogue (see the module docstring)."""
    spoken, entries, journals, spelled = lines_of(records)
    groups = Groups(journals)
    for line in spoken:
        groups.join(line.journals)
    signals = Signals(records, spoken, groups)
    found = {id(line): signals.of(line) for line in spoken if not line.journals}
    # A choice inherits its parent's group, until nothing changes.
    for _round in range(len(spoken)):
        changed = False
        for line in spoken:
            if line.journals or not choices(line.rec):
                continue
            got: set[str] = set()
            for number in choices(line.rec):
                for parent in signals.offering.get((fold(line.topic), number), ()):
                    if parent is line or (parent.speaker and line.speaker
                                          and parent.speaker != line.speaker):
                        continue
                    if parent.journals:
                        got |= signals.group_of(parent.journals)
                    else:
                        best = first(found[id(parent)])
                        if best is not None:
                            got.add(best[1])
            if got and found[id(line)].get('choice chain') != got:
                found[id(line)]['choice chain'] = got
                changed = True
        if not changed:
            break
    # A placed line's block: its group's journal its speaker and topic name
    # most, else its topic's, else the group's first journal.
    named_by: dict[tuple[str, str], Counter[str]] = defaultdict(Counter)
    for line in spoken:
        if line.journals:
            named_by[(line.speaker, fold(line.topic))][line.journals[0]] += 1
            named_by[('', fold(line.topic))][line.journals[0]] += 1
    quest_lines: dict[str, list[tuple[Line, Place]]] = defaultdict(list)
    topic_lines: dict[str, list[Line]] = defaultdict(list)
    for line in spoken:
        if line.journals:
            group = groups.find(line.journals[0])
            quest_lines[group].append((line, Place(spelled[group], spelled[line.journals[0]],
                                                   NAMED)))
            continue
        best = first(found[id(line)])
        if best is None:
            topic_lines[fold(line.topic)].append(line)
            continue
        how, group = best
        candidates = [name for counts in (named_by[(line.speaker, fold(line.topic))],
                                          named_by[('', fold(line.topic))])
                      for name, _n in counts.most_common() if groups.find(name) == group]
        block = candidates[0] if candidates else group
        quest_lines[group].append((line, Place(spelled[group], spelled[block], how)))
    places: dict[str, Place] = {}
    members: dict[str, list[str]] = defaultdict(list)
    for name in journals:
        members[groups.find(name)].append(name)
    of_journal: dict[str, list[Line]] = defaultdict(list)
    for entry in entries:
        of_journal[fold(entry.topic)].append(entry)
    for group in members:
        root = spelled[group]
        for name in members[group]:
            for entry in of_journal[name]:
                places[entry.key] = Place(root, spelled[name], ENTRY)
        held = quest_lines[group]
        blocks = list(dict.fromkeys(place.block for _line, place in held))
        for line, place in sorted(held, key=lambda pair: blocks.index(pair[1].block)):
            places.setdefault(line.key, place)
    kinds = {fold(line.topic): line.kind for line in spoken}
    for topic in sorted(topic_lines, key=lambda t: kinds[t] != 'Topic'):
        for line in topic_lines[topic]:
            places.setdefault(line.key, Place(line.topic, line.topic, TOPIC))
    # The topics a unit needs Spanish ids for: its Topic dialogues and the
    # topics its lines' results add.
    topics: dict[str, dict[str, str]] = defaultdict(dict)
    for line in spoken:
        group = places[line.key].group
        if line.kind == 'Topic':
            topics[group].setdefault(fold(line.topic), line.topic)
        for name in ADDTOPIC.findall(code(str(line.rec.get('script_text') or ''))):
            topics[group].setdefault(unquoted(name), name.strip('"'))
    return Plan(places, {spelled[g]: names for g, names in members.items()},
                spelled, {g: sorted(t.values(), key=fold) for g, t in topics.items()})


# --- the coverage partition ----------------------------------------------------------

# The parts a visible string of the plan's records is in, each exactly one.
PLANNED, DONE, CORE, REFUSED = 'planned', 'done', 'core', 'refused'
PARTS: tuple[str, ...] = (PLANNED, DONE, CORE, REFUSED)
# How a string takes core's Spanish (tools/mods/generate.py#RESOLVED).
FROM_CORE: frozenset[str] = frozenset({generate.CORE, generate.REVIEWED, generate.VOICED,
                                       generate.INHERITED})
# A string a mod layer owns: this one, or a donor of it.
OWNED: frozenset[str] = frozenset({generate.OWN, generate.DONATED})
# A string: its record's pin key, its field and its English.
Key = tuple[str, str, str]
LITERAL_FIELD = 'script_text' + LITERAL


def universe(records: Sequence[Record]) -> dict[Key, str]:
    """Every visible string of the plan's records, from the English mod,
    mapped to its record's pin key: each live spoken line's and journal
    entry's text and each visible literal of its result script
    (tools/tree/literals.py)."""
    out: dict[Key, str] = {}
    for rec, dial in quests.dialogue(records):
        if str(dial.get('dialogue_type')) not in SPOKEN + (JOURNAL,):
            continue
        key = record_key(rec, str(dial['id']))
        if rec.get('text'):
            out[(key, 'text', str(rec['text']))] = key
        for literal in script_literals(str(rec.get('script_text') or '')):
            if literal:
                out[(key, LITERAL_FIELD, literal)] = key
    return out


@dataclass
class Partition:
    """Each string's part and reason (the short status, or the refusal's
    reason), the faults that break the partition, and each unit's topics
    that have no Spanish id yet."""
    parts: dict[Key, tuple[str, str]]
    problems: list[str]
    missing: dict[str, list[str]]

    def counts(self, plan: Plan, units: Iterable[str] | None = None) -> dict[str, Counter[str]]:
        """Unit -> its strings by part, of the named units or all."""
        wanted = None if units is None else {fold(unit) for unit in units}
        out: dict[str, Counter[str]] = defaultdict(Counter)
        for (record, _field, _english), (part, _reason) in self.parts.items():
            place = plan.places.get(record)
            if place is not None and (wanted is None or fold(place.group) in wanted):
                out[place.group][part] += 1
        return out


def partition(plan: Plan, records: Sequence[Record],
              strings: Iterable[tuple[str, str, str, str]], refused: Mapping[str, str],
              short: Mapping[str, str], needed: Iterable[str],
              has_id: Callable[[str], bool]) -> Partition:
    """Sort every string of `universe` into one of PARTS by a build's
    resolved `strings` (record, field, English, status) and its `refused`
    records (pin key -> reason): planned when a status's short name
    (`short`) is in `needed`, done when it is our own or a donor's, core when it is
    core's, else refused with its reason. A string with two statuses (a
    line split by sex) takes the first that applies in that order. A
    string in no part, a planned one with no unit and a string of the
    plan's records the universe lacks are problems. Each unit's topics
    that `has_id` says have no Spanish id are `missing`."""
    wanted = frozenset(needed)
    every = universe(records)
    statuses: dict[Key, list[str]] = defaultdict(list)
    problems: list[str] = []
    for record, field_name, english, status in strings:
        if record not in plan.places:
            continue
        key = (record, field_name, english)
        if key not in every:
            problems.append(f'{record} {field_name} {english[:60]!r}: a string of the plan '
                            'the English mod does not hold')
            continue
        statuses[key].append(status)
    parts: dict[Key, tuple[str, str]] = {}
    for key, record in every.items():
        found = statuses.get(key)
        if not found:
            if record in refused:
                parts[key] = (REFUSED, refused[record])
            else:
                problems.append(f'{record} {key[1]} {key[2][:60]!r}: in no part: neither '
                                'resolved nor refused')
            continue
        reasons = [short.get(status, status) for status in found]
        resolved = [status in FROM_CORE | OWNED for status in found]
        if any(reason in wanted for reason in reasons):
            parts[key] = (PLANNED, next(r for r in reasons if r in wanted))
        elif not all(resolved):
            parts[key] = (REFUSED, next(r for r, ok in zip(reasons, resolved) if not ok))
        elif OWNED & set(found):
            parts[key] = (DONE, next(r for r, status in zip(reasons, found) if status in OWNED))
        else:
            parts[key] = (CORE, reasons[0])
        if parts[key][0] == PLANNED and record not in plan.places:
            problems.append(f'{record}: planned with no unit')
    missing: dict[str, list[str]] = {}
    for group, topics in plan.topics.items():
        lacking = [topic for topic in topics if not has_id(topic)]
        if lacking:
            missing[group] = lacking
    return Partition(parts, problems, missing)
