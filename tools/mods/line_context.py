"""What a writer reads beside a mod layer's line, without `just ctx`.

`tools/mods/batch.py#items_for` gives each DialogueInfo item a `context`
(`Lines.of`), and the chunk's sidecar `<chunk>.context.json` what its
items share (`Shared`), each once:

  item     `speaker`, `filters`, `audience` and `script` as core's items
           have them (tools/edit/ctx.py#DialogueContext), `clip` for a line
           with a recording, `quest_name` for the entry that names its
           quest, `journals`, the names of the journals the line or its
           script names, and `prev` and `next`, the keys of the lines
           around it in its topic as the engine orders it with the mod. An
           item of a script literal has only `line`, the key of its line.
  sidecar  `journals` by id, with every entry; `speakers` by id, what
           their records say of them; `lines` by key: each line a `prev`,
           a `next` or a `line` names that is no item of the chunk.

A key is `<topic>:<id>`, as the plugin spells them. English is the merged
English game's with the mod (tools/links/linkmap.py#GameEnglish), so a line
of core reads as the mod's player meets it, and Spanish the plugin's; a line
with none yet has no `es`.
"""
from __future__ import annotations

from typing import Any

from tools.checks.audience import is_female
from tools.edit.ctx import filter_line, speaker_line
from tools.links import linkmap
from tools.mods import merge, quests
from tools.mods.merge import fold
from tools.mods.renames import Maps
from tools.tree import cell_table

Record = dict[str, Any]
Shared = dict[str, dict[str, Any]]


def empty() -> Shared:
    return {'journals': {}, 'speakers': {}, 'lines': {}}


def line_key(topic: str, rid: str) -> str:
    return f'{topic}:{rid}'


class Lines:
    """The spoken lines and journals of a mod layer's game, merged: `game`
    the Spanish one with the layer's placed plugin, `english` the English
    one with the mod."""

    def __init__(self, layer: str, maps: Maps, game: merge.State, english: merge.State) -> None:
        self.game = game
        self.english = english
        self.texts = linkmap.GameEnglish([linkmap.game_records(english)], maps.info_back)
        self.pairs = linkmap.registry_pairs(linkmap.ancestry_registry(maps))
        self.shown_cells = cell_table.shown_by_key(layer)
        self.orders: dict[str, tuple[list[merge.Line], dict[str, int]]] = {}
        self.journals: dict[str, dict[str, Any] | None] = {}

    def order(self, topic: str) -> tuple[list[merge.Line], dict[str, int]]:
        """A topic's live lines in the engine's order, and each one's place."""
        key = fold(topic)
        if key not in self.orders:
            lines = self.game.order(topic)
            self.orders[key] = lines, {fold(line.record.get('id')): n
                                       for n, line in enumerate(lines)}
        return self.orders[key]

    def en(self, topic: str, rid: str, twin_of: str = '') -> str:
        topics = self.pairs.get(fold(topic), {fold(topic)})
        return self.texts.text(rid, topic, topics, twin_of) or ''

    def line(self, topic: str, rec: Record, twin_of: str = '') -> dict[str, Any]:
        """One line of the sidecar."""
        out: dict[str, Any] = {'speaker': speaker_line(rec, self.shown_cells),
                               'en': self.en(topic, str(rec.get('id')), twin_of)}
        if rec.get('text'):
            out['es'] = str(rec['text'])
        return {**out, **self.filters(rec)}

    @staticmethod
    def filters(rec: Record) -> dict[str, Any]:
        found = [filter_line(flt) for flt in rec.get('filters') or []]
        return {'filters': found} if found else {}

    def spelled(self, topic: str) -> str:
        """A dialogue's id as the game spells it."""
        found = self.game.topics.get(fold(topic))
        return str(found.record.get('id')) if found is not None else topic

    def journal(self, name: str) -> dict[str, Any] | None:
        """A journal's quest name and entries by index; None for one the
        game lacks."""
        key = fold(name)
        if key not in self.journals:
            entries: list[dict[str, Any]] = []
            found: dict[str, Any] = {}
            for line in self.game.order(name):
                rec = line.record
                shown = {k: v for k, v in (('en', self.en(name, str(rec.get('id')))),
                                           ('es', str(rec.get('text') or ''))) if v}
                if rec.get('quest_state') == 'Name':
                    found['quest'] = shown
                else:
                    state = rec.get('quest_state')
                    entries.append({'index': (rec.get('data') or {}).get('disposition'),
                                    **({'state': state} if state else {}), **shown})
            entries.sort(key=lambda entry: entry['index'] or 0)
            self.journals[key] = {**found, 'entries': entries} if entries or found else None
        return self.journals[key]

    def speaker(self, rid: str) -> dict[str, Any] | None:
        """What a speaker's record says of them, with the Spanish name where
        it differs; None for an id that is no NPC nor creature."""
        for kind in ('Npc', 'Creature'):
            found = self.english.flat.get((kind, fold(rid)))
            if found is None:
                continue
            rec = found[0]
            out: dict[str, Any] = {'type': kind, 'name': str(rec.get('name') or '')}
            shown = self.game.flat.get((kind, fold(rid)))
            if shown is not None and shown[0].get('name') != rec.get('name'):
                out['name_es'] = str(shown[0].get('name') or '')
            if kind == 'Npc':
                out['sex'] = 'female' if is_female(rec) else 'male'
                out.update({name: rec[name] for name in ('race', 'class', 'faction')
                            if rec.get(name)})
                rank = (rec.get('data') or {}).get('rank')
                if rec.get('faction') and rank is not None:
                    out['rank'] = rank
            return out
        return None

    def of(self, topic: str, rid: str, source: Record, twin_of: str = '',
           literal: bool = False) -> tuple[dict[str, Any], Shared]:
        """A line's `context` and what it shares (the module docstring), or
        with `literal` that of a literal of its result script. `source` is
        the mod's record: its script shows the English literals."""
        lines, places = self.order(topic)
        at = places.get(fold(rid))
        rec = lines[at].record if at is not None else source
        shared = empty()
        journals = [self.spelled(name) for name in quests.line_journals(source)]
        if literal:
            line = self.line(topic, rec, twin_of)
            shared['lines'][line_key(topic, rid)] = {**line, 'script': script_line(source)}
            out: dict[str, Any] = {'line': line_key(topic, rid)}
        else:
            out = {'speaker': speaker_line(rec, self.shown_cells), **self.filters(rec)}
            if str(source.get('script_text') or '').strip():
                out['script'] = script_line(source)
            if rec.get('sound_path'):
                out['clip'] = str(rec['sound_path'])
            if rec.get('quest_state') == 'Name':
                out['quest_name'] = True
            if journal_entry(rec):
                journals = [self.spelled(topic)]
            elif at is not None:
                for label, near in (('prev', at - 1), ('next', at + 1)):
                    if 0 <= near < len(lines):
                        other = lines[near].record
                        key = line_key(topic, str(other.get('id')))
                        out[label] = key
                        shared['lines'][key] = self.line(topic, other)
            if journals:
                out['journals'] = journals
        for name in journals:
            found = self.journal(name)
            if found is not None:
                shared['journals'][name] = found
        for other in [rec] + [line.record for line in (
                lines[max(at - 1, 0):at + 2] if at is not None else [])]:
            speaker = str(other.get('speaker_id') or '')
            known = self.speaker(speaker) if speaker else None
            if known is not None:
                shared['speakers'][speaker] = known
        return out, shared


def journal_entry(rec: Record) -> bool:
    return (rec.get('data') or {}).get('dialogue_type') == 'Journal'


def script_line(rec: Record) -> str:
    return ' ; '.join(line.strip() for line in str(rec['script_text']).splitlines() if line.strip())
