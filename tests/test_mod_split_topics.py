"""A topic the parent renames per master takes the layer's recorded
destination at each use (plan/261126-1044/D3, plan/261126-1044/PO4; tools/mods/split_topics.py).

Core renames the English topic `kept` per master, as it renames "business"
to "negocio" and "asuntos": its line k1 sits under `guardado` and k2 under
`conservado`. Bob, a Breton, answers `guardado` alone.
"""
from __future__ import annotations

import json
from typing import Any

import mod_fixture as fx
import test_mod_chain
from fixture_layers import write
from test_mod_layer import Fixture
from tools.checks import mod_coverage
from tools.mods import generate, split_topics
from tools.mods.renames import Maps

Record = dict[str, Any]

HEADER = '# ' + '\t'.join(split_topics.COLUMNS) + '\n'
REGISTRY = ('# master\tkind\ttopic_en\ttopic_es\tnote\n'
            f'{fx.MASTER}\tTopic\tkept\tguardado\t\n{fx.MASTER}\tTopic\tkept\tconservado\t\n'
            f'{fx.MASTER}\tTopic\trumors\trumores\t\n')
UNRECORDED = "the parent renames 'kept' per master (conservado, guardado) and the layer records " \
             'no destination for it'


def split_core() -> dict[str, list[Record]]:
    core = fx.core()
    core['04_Dialogue/0002_kept.json'] = [fx.topic('kept', deleted=True)]
    core['04_Dialogue/0003_guardado.json'] = [fx.topic('guardado'),
                                              fx.info('k1', '', 'Uno.', speaker_race='Breton')]
    core['04_Dialogue/0004_conservado.json'] = [fx.topic('conservado'),
                                                fx.info('k2', '', 'Dos.', speaker_race='Imperial')]
    return core


def uses(race: str = 'Imperial') -> list[Record]:
    """The mod's three uses of `kept`: a new line k3, an AddTopic in a new
    script beside a plain one, and one in the result of line b."""
    records = fx.source() + [fx.info('k3', 'k2', 'Kept three.', speaker_race=race),
                             fx.script('teach', 'AddTopic "kept"', 'AddTopic "rumors"')]
    records[6] = dict(records[6], script_text='AddTopic "kept"\nAddTopic "rumors"')
    return records


class SplitTopicTests(Fixture):

    def split(self, records: list[Record], rows: str = '', k3: str = 'conservado',
              draft: bool = False) -> None:
        self.make(records=records, core_files=split_core(), draft=draft, store=[
            fx.header_own(records),
            fx.own('DialogueInfo', 'k3', {'text': 'Kept three.'}, text='Tres.', _topic=k3)])
        write(self.tree.place('core', 'topics'), REGISTRY)
        if rows:
            write(self.tree.place('ed', 'split-topics'), HEADER + rows)

    def test_each_use_waits_for_a_recorded_destination(self) -> None:
        self.split(uses())
        error = self.error()
        for record in ('DialogueInfo:kept:k3', 'Script:teach', 'DialogueInfo:rumors:b'):
            self.assertIn(f'{record}: {UNRECORDED}', error)
        # A draft refuses each use and emits the rest.
        self.split(uses(), draft=True)
        made = generate.Generator(self.tree, 'ed').run()
        self.assertEqual(sorted((item.record, item.reason) for item in made.refused),
                         [(record, split_topics.UNRECORDED) for record in
                          ('DialogueInfo:kept:k3', 'DialogueInfo:rumors:b', 'Script:teach')])

    def test_each_use_takes_its_record_s_row_else_the_topic_s(self) -> None:
        self.split(uses(), 'kept\t*\tguardado\tHlaalu quest givers say it\n'
                           'kept\tDialogueInfo:kept:k3\tconservado\tDovor Oren says it\n')
        built = self.passes()
        lines = self.by_id(built)
        # The record's row places the new line; the line core holds keeps its pair.
        self.assertEqual(self.order(built, 'conservado'), ['k2', 'k3'])
        self.assertEqual(lines['k3']['text'], 'Tres.')
        self.assertEqual(self.order(built, 'guardado'), ['k1'])
        # The topic's row rewrites each AddTopic of it; a plain one takes its one id.
        self.assertEqual(lines['teach']['text'], fx.script(
            'teach', 'AddTopic "guardado"', 'AddTopic "rumores"')['text'])
        self.assertEqual(lines['b']['script_text'], 'AddTopic "guardado"\nAddTopic "rumores"')

    def test_a_wrong_but_live_destination_fails(self) -> None:
        # A row that names a live topic outside the split stops the build.
        self.split(uses(), 'kept\t*\trumores\tthe wrong topic\n')
        self.assertIn("'rumores' is not one of the parent's ids of 'kept' (conservado, guardado)",
                      self.error())
        # A plugin whose line or AddTopic sits on the other half fails mod-coverage.
        self.split(uses(), 'kept\t*\tconservado\tHlaalu quest givers say it\n')
        built = self.passes()
        teach = next(n for n, r in enumerate(built) if r.get('id') == 'teach')
        built[teach] = dict(built[teach], text=built[teach]['text'].replace(
            '"conservado"', '"guardado"'))
        self.write_built(built)
        found = mod_coverage.problems(self.tree, 'ed')[0]
        self.assertIn(f"record {teach} (Script teach) differs from what the generator makes; "
                      'run the build', found)
        moved = self.generate()
        k3 = next(r for r in moved if r.get('id') == 'k3')
        moved.remove(k3)
        moved.insert(next(n for n, r in enumerate(moved) if r.get('id') == 'guardado') + 1, k3)
        self.assertIn('the plugin lacks DialogueInfo:conservado:k3', mod_coverage.record_problems(
            Maps(self.tree, 'ed'), uses(), moved))

    def test_a_row_no_use_needs_or_that_misnames_its_topic_stops_even_a_draft(self) -> None:
        plain = fx.source()
        for name, records, rows, problem in (
                ('stale topic row', plain, 'kept\t*\tguardado\tgone\n',
                 'kept *: no use needs it'),
                ('stale record row', uses(), 'kept\t*\tconservado\te\n'
                                             'kept\tScript:new\tguardado\te\n',
                 'kept Script:new: no use needs it'),
                ('paired line', uses(), 'kept\t*\tconservado\te\n'
                                        'kept\tDialogueInfo:kept:k2\tguardado\te\n',
                 'kept DialogueInfo:kept:k2: no use needs it'),
                ('repeats the topic row', uses(), 'kept\t*\tconservado\te\n'
                                                  'kept\tScript:teach\tconservado\te\n',
                 "Script:teach takes 'conservado', as the topic's `*` row"),
                ('twice', uses(), 'kept\t*\tconservado\te\nkept\t*\tguardado\te\n',
                 'kept *: a second row'),
                ('no split', uses(), 'kept\t*\tconservado\te\nrumors\t*\trumores\te\n',
                 "the parent does not rename 'rumors' per master"),
                ('no note', uses(), 'kept\t*\tconservado\t\n', 'a row needs a note')):
            with self.subTest(name):
                self.split(records, rows, draft=True)
                with self.assertRaises(generate.GenerateError) as raised:
                    generate.Generator(self.tree, 'ed').run()
                self.assertIn(problem, str(raised.exception))

    def test_a_speaker_who_answers_both_halves_fails(self) -> None:
        # DEC-0176: k3 with no race filter lets Bob answer `conservado` too.
        self.split(uses(race=''), 'kept\t*\tconservado\tHlaalu quest givers say it\n')
        self.assertIn("Dialogue:conservado and Dialogue:guardado: the NPC bob answers both "
                      "Spanish ids of the English topic 'kept' (DEC-0176), through k3 and k1",
                      self.error())

    def test_a_speaker_cell_takes_only_the_npcs_placed_in_a_cell_it_starts(self) -> None:
        # k3 has no race filter, but a speaker cell: Bob answers it only
        # placed in a cell whose name starts with it, case aside, as the
        # engine matches it; placed nowhere, he may answer it anywhere.
        for cell, home, answers in (('Hallway', 'Hall of Bob', False),
                                    ('hall', 'Hallway Annex', True), ('Hallway', '', True)):
            with self.subTest(cell=cell, home=home):
                self.bob_in(cell, [fx.interior(home, ['bob'])] if home else [], answers)

    def test_an_unnamed_exterior_goes_by_its_regions_name(self) -> None:
        # The engine names an unnamed exterior by its region's name, not its
        # id; a region it cannot find names it otherwise, so Bob may answer.
        for region, name, answers in (('r_hall', 'Hallway Wilds', True),
                                      ('r_hall', 'Grazelands', False), ('r_gone', '', True)):
            with self.subTest(region=region, name=name):
                self.bob_in('Hallway', [
                    {'type': 'Region', 'flags': '', 'id': 'r_hall', 'name': name or 'X'},
                    dict(fx.exterior('', (3, 4)), region=region, references=[
                        {'id': 'bob', 'refr_index': 9, 'translation': [0.0, 0.0, 0.0]}])],
                    answers)

    def test_an_npc_a_script_can_move_or_make_follow_answers_anywhere(self) -> None:
        # Bob stands in "Hall of Bob", but a script can take him along: one
        # that names him beside a move, a result line of his own, or his
        # own script's `companion` local. Quoted words move no one.
        home = [fx.interior('Hall of Bob', ['bob'])]
        for name, script, result, answers in (
                ('moved by name', '"bob"->PositionCell 0 0 0 0 "Hallway"', '', True),
                ('placed by name', 'PlaceItemCell "Bob" "Hallway" 0 0 0 0', '', True),
                ('follows by his own line', '', 'AiFollow player 0 0 0 0', True),
                ('companion', 'short companion', '', True),
                ('quoted words only', 'Journal "bob move" 10', '', False),
                ('a line with no speaker', '', 'AiFollow player 0 0 0 0', False)):
            with self.subTest(name):
                self.bob_in('Hallway', home, answers, script, result,
                            own=name == 'companion',
                            speaker='' if name == 'a line with no speaker' else 'bob')

    def bob_in(self, cell: str, english_extra: list[Record], answers: bool,
               script: str = '', result: str = '', own: bool = False,
               speaker: str = 'bob') -> None:
        """Build a draft whose k3 has no race filter and the speaker cell
        `cell`, the English master holding `english_extra`; with `script`, a
        new script `mover` of that line (Bob's own `new` with `own`), and
        with `result`, the line r9 of `speaker` under `rumors` running it.
        Bob answers both halves when `answers`."""
        records = uses(race='')
        records[-2]['speaker_cell'] = cell
        store = [fx.header_own(records),
                 fx.own('DialogueInfo', 'k3', {'text': 'Kept three.'}, text='Tres.',
                        _topic='conservado')]
        if script and own:
            records = [fx.script('new', script) if rec.get('id') == 'new' else rec
                       for rec in records]
        elif script:
            records.append(fx.script('mover', script))
        if result:
            at = next(n for n, rec in enumerate(records) if rec.get('id') == 'b') + 1
            records.insert(at, fx.info('r9', 'b', 'Rumor nine.', speaker_id=speaker,
                                       script_text=result))
            store.append(fx.own('DialogueInfo', 'r9', {'text': 'Rumor nine.'},
                                text='Rumor nueve.', _topic='rumores'))
        self.make(records=records, core_files=split_core(), draft=True, store=store)
        write(self.tree.place('core', 'topics'), REGISTRY)
        write(self.tree.place('ed', 'split-topics'),
              HEADER + 'kept\t*\tconservado\tHlaalu quest givers say it\n')
        write(self.tree.english(fx.MASTER), json.dumps(fx.english() + english_extra))
        made = generate.Generator(self.tree, 'ed').run()
        both = "the NPC bob answers both Spanish ids of the English topic 'kept' (DEC-0176)"
        self.assertEqual(any(both in line for line in made.problems), answers, made.problems)
        # The scripts and lines the case names are in the plugin.
        built = {rec.get('id') for rec in made.records}
        self.assertLessEqual({'mover'} if script and not own else set(), built)
        self.assertLessEqual({'r9'} if result else set(), built)


class ChainTests(test_mod_chain.Chain):
    """A destination TD records places TD's line; TR's copy of the line
    keeps it, and TR's own AddTopic needs TR's own row (plan/261126-1044/D2)."""

    def setUp(self) -> None:
        super().setUp()
        for inside, recs in split_core().items():
            write(self.tree.plugin_dirs('core')[0] / inside, json.dumps(recs, ensure_ascii=False))
        write(self.tree.place('core', 'topics'), REGISTRY)
        td = test_mod_chain.td_source() + [
            fx.topic('kept'), fx.info('k3', 'k2', 'Kept three.', speaker_race='Imperial')]
        self.put('td', td, [
            fx.own('Npc', 'td_guard', {'name': 'Guard'}, name='Guardia'),
            fx.own('DialogueInfo', 'n1', {'text': 'News.'}, text='Noticias.',
                   _topic=test_mod_chain.NEWS),
            fx.own('DialogueInfo', 'k3', {'text': 'Kept three.'}, text='Tres.',
                   _topic='conservado')])
        write(self.tree.place('td', 'split-topics'),
              HEADER + 'kept\t*\tconservado\tTD gives it to Imperials\n')

    def tr(self, *extra: Record) -> list[Record]:
        return test_mod_chain.tr_source() + [
            fx.topic('kept'),
            fx.info('k3', 'k2', 'Kept three.', speaker_race='Imperial', speaker_class='Scout'),
            *extra]

    def test_a_child_keeps_the_place_its_mod_parent_recorded(self) -> None:
        self.put('tr', self.tr(), [
            fx.own('DialogueInfo', 'n2', {'text': 'More news.'}, text='Más noticias.',
                   _topic=test_mod_chain.NEWS)])
        self.build('td', 'tr')
        tr = generate.read_built(self.tree, 'tr')
        topic = ''
        for rec in tr:
            if rec['type'] == 'Dialogue':
                topic = rec['id']
            elif rec.get('id') == 'k3':
                self.assertEqual((topic, rec['text'], rec['speaker_class']),
                                 ('conservado', 'Tres.', 'Scout'))
        # TR's AddTopic of the split topic is TR's own use.
        self.put('tr', self.tr(fx.script('teach', 'AddTopic "kept"')), [
            fx.own('DialogueInfo', 'n2', {'text': 'More news.'}, text='Más noticias.',
                   _topic=test_mod_chain.NEWS)])
        with self.assertRaises(generate.GenerateError) as raised:
            generate.Generator(self.tree, 'tr').run()
        self.assertIn(f'Script:teach: {UNRECORDED}', str(raised.exception))


# Chain's own tests run in tests/test_mod_chain.py, not again here.
for _name in [n for n in vars(test_mod_chain.Chain) if n.startswith('test_')]:
    setattr(ChainTests, _name, None)


if __name__ == '__main__':
    import unittest
    unittest.main()
