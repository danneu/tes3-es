"""A mod layer's new topic ids as batches (tools/mods/topic_ids.py,
TOOL-0717..0719): listed, extracted with what settles them, dry-run and
applied into the layer's topics.tsv; a dialogue selection that needs an
unnamed topic refused, and a line linking one told."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any
import unittest
from unittest.mock import patch

import mod_fixture as fx
from fixture_layers import write
from test_mod_lines import entry, journal, tests_journal
from test_mod_store import Fixture
from tools.edit import batch as core_batch
from tools.mods import strings as mod_strings, topic_ids
from tools.runs import run_loop

Record = dict[str, Any]


def source() -> list[Record]:
    """A mod adding five topics: two that differ by number, one whose
    English begins another's, and "drink", which a publican answers. Lines
    of `kept` link them whole or by a word's start, and a line and a
    script AddTopic them; a journal's line links "Old Ebonheart"."""
    return [fx.header([[f'{fx.MASTER}.esm', 100]], author='Ann', description='A mod.'),
            fx.script('adds', 'AddTopic "Old Ebonheart"', '; AddTopic drink'),
            fx.npc('ann', 'Ann', npc_flags='FEMALE'),
            # The publican who says k4 and answers "drink": a line that
            # names no speaker links only for an NPC who can say it.
            fx.npc('pub', 'Pub', **{'class': 'Publican'}),
            journal('Q_One'), entry('j1', 0, 'The Quest', quest_state='Name'),
            fx.topic('kept'),
            fx.info('k3', 'k2', 'Ask about Old Ebonheart. Household slaves work there.', 'k4',
                    speaker_id='ann', filters=[tests_journal('Q_One', 10)]),
            fx.info('k4', 'k3', 'Drinking is fun.', 'k5', speaker_class='Publican'),
            fx.info('k5', 'k4', 'Ebonheart is far.', script_text='AddTopic "drink"'),
            fx.topic('Old Ebonheart'), fx.info('o1', '', 'The old city.', speaker_id='ann'),
            fx.topic('Ebonheart'), fx.info('e1', '', 'A city.'),
            fx.topic('household slave'), fx.info('h1', '', 'One slave.'),
            fx.topic('household slaves'), fx.info('h2', '', 'Many slaves.'),
            fx.topic('drink'), fx.info('d1', '', 'Have one.', speaker_class='Publican')]


class TopicBatch(Fixture):
    def setUp(self) -> None:
        super().setUp()
        self.make(source())
        self.topics = self.tree.place('ed', 'topics')
        write(self.topics, '# The Spanish id of each topic Mod adds.\n'
              '# master\tkind\ttopic_en\ttopic_es\tnote\n')

    def listed(self, *extra: str) -> Path:
        path = self.root / 'topics.tsv.list'
        code, _out, err = self.run_quiet(mod_strings.main, [
            'list', '--layer', 'ed', '--topics-unnamed', '--out', str(path), *extra])
        self.assertEqual(code, 0, err)
        return path

    def extracted(self, *extra: str) -> list[Record]:
        out = self.root / 'batches' / 't.json'
        code, _out, err = self.run_quiet(core_batch.main, [
            'extract', str(self.listed()), str(out), '--layer', 'ed', *extra])
        self.assertEqual(code, 0, err)
        self.out = out
        items: list[Record] = json.loads(out.read_text(encoding='utf-8'))
        return items

    def answered(self, answers: dict[str, str], **extra: Any) -> Path:
        entries = [dict({'type': i['type'], 'id': i['id'], 'field': i['field'],
                         'es_new': answers[i['id']], 'note': '', 'meta': i['meta']}, **extra)
                   for i in self.extracted('--no-context') if i['id'] in answers]
        path = self.root / 'batches' / 't.out.json'
        path.write_text(json.dumps(entries, ensure_ascii=False), encoding='utf-8')
        return path

    def apply(self, path: Path, *extra: str) -> tuple[int, str]:
        code, out, err = self.run_quiet(core_batch.main, [
            'apply', str(path), '--layer', 'ed', *extra])
        return int(code), out + err

    def test_the_list_holds_the_unnamed_topics_in_the_mods_order(self) -> None:
        rows = mod_strings.read_tsv(self.listed())
        self.assertEqual([(r['type'], r['id'], r['kind'], r['reason']) for r in rows], [
            ('Dialogue', name, 'topic', 'new') for name in
            ('Old Ebonheart', 'Ebonheart', 'household slave', 'household slaves', 'drink')])
        write(self.topics, self.topics.read_text() + 'Mod\tTopic\tdrink\tbebida\t\n')
        self.assertNotIn('drink', [r['id'] for r in mod_strings.read_tsv(self.listed())])

    def test_an_order_file_chooses_and_orders_the_topics(self) -> None:
        order = self.root / 'order.tsv'
        order.write_text('# rank\ttopic_en\tclass\n1\tdrink\ttranslate\n'
                         '2\tOld Ebonheart\tproper\n3\tnot the mod\'s\ttranslate\n')
        rows = mod_strings.read_tsv(self.listed('--topic-order', str(order)))
        self.assertEqual([r['id'] for r in rows], ['drink', 'Old Ebonheart'])

    def test_an_item_carries_answers_links_adds_and_what_settles_it(self) -> None:
        write(self.tree.place('ed', 'names'), '# type\tenglish\tspanish\tnote\n'
              'Book\tEbonheart\tEbonheart\t\n')
        items = {i['id']: i for i in self.extracted()}
        old = items['Old Ebonheart']
        self.assertEqual(old['answers'], [
            {'key': 'Old Ebonheart:o1', 'speaker': 'ann', 'en': 'The old city.'}])
        self.assertEqual([line['key'] for line in old['links']], ['kept:k3'])
        self.assertEqual(old['adds'], [{'key': 'adds', 'type': 'Script'}])
        self.assertEqual(old['counts'], {'answers': 1, 'links': 1, 'prefix': 0, 'adds': 1})
        # "Old Ebonheart" is the longer match in k3; k5 links "Ebonheart",
        # which the names table settles.
        ebon = items['Ebonheart']
        self.assertEqual([line['key'] for line in ebon['links']], ['kept:k5'])
        self.assertEqual(ebon['settled']['names'][0]['es'], 'Ebonheart')
        # Only a publican answers "drink": k4 says it inside a longer word.
        drink = items['drink']
        self.assertNotIn('links', drink)
        self.assertEqual([line['key'] for line in drink['prefix']], ['kept:k4'])
        self.assertEqual([add['key'] for add in drink['adds']], ['kept:k5'])
        self.assertEqual(items['household slave']['near'],
                         [{'en': 'household slaves', 'es': None}])
        self.assertEqual([line['key'] for line in items['household slaves']['links']],
                         ['kept:k3'])

    def test_a_long_list_keeps_its_first_entries_and_puts_the_rest_in_the_sidecar(self) -> None:
        with patch.object(topic_ids, 'MOST', 0):
            items = {i['id']: i for i in self.extracted('--chunk', '40')}
        drink = items['drink']
        self.assertNotIn('prefix', drink)
        self.assertEqual(drink['counts']['prefix'], 1)
        self.assertEqual(drink['more'], {'answers': ['drink:d1'], 'prefix': ['kept:k4'],
                                         'adds': ['kept:k5']})
        sidecar = json.loads(self.out.with_name('t.000.context.json').read_text())
        self.assertEqual(sidecar['lines']['kept:k4'], {
            'speaker': "(anyone)  class='Publican'", 'en': 'Drinking is fun.'})

    def test_a_dry_run_writes_nothing_and_apply_writes_sorted_rows(self) -> None:
        path = self.answered({'drink': 'bebida', 'Old Ebonheart': 'Vieja Ebonheart'},
                             rationale='the cells say it')
        before = self.topics.read_text()
        code, said = self.apply(path, '--dry-run')
        self.assertEqual(code, 0, said)
        self.assertIn('topics.tsv: + Mod\tTopic\tdrink\tbebida\tthe cells say it', said)
        self.assertIn('batch apply: 2 items would change, 0 no-ops, 0 warnings, '
                      'topics.tsv -0 +2 rows (dry run)', said)
        # `run finish` reads the counts from this line.
        match = run_loop.DRY_LINE.search(said)
        assert match is not None, said
        self.assertEqual(match.group(1, 2), ('2', '0'))
        self.assertEqual(self.topics.read_text(), before)
        code, said = self.apply(path)
        self.assertEqual(code, 0, said)
        self.assertEqual(self.topics.read_text(), before
                         + 'Mod\tTopic\tdrink\tbebida\tthe cells say it\n'
                         'Mod\tTopic\tOld Ebonheart\tVieja Ebonheart\tthe cells say it\n')
        # Named now, it lists no more, and its lines reach the strings.
        self.assertNotIn('drink', [r['id'] for r in mod_strings.read_tsv(self.listed())])
        self.assertIn('d1', [s.where.id for s in mod_strings.resolve(self.tree, 'ed')])

    def test_two_ids_that_fold_alike_or_a_parent_topic_fail(self) -> None:
        path = self.answered({'household slave': 'esclavo', 'household slaves': 'esclavo'})
        code, said = self.apply(path, '--dry-run')
        self.assertEqual(code, 1, said)
        self.assertIn("folds as the id of 'household slave'", said)
        path = self.answered({'Ebonheart': 'Rumores'}, rationale='a test')
        code, said = self.apply(path, '--dry-run')
        self.assertEqual(code, 1, said)
        self.assertIn("the Spanish id 'Rumores' of 'ebonheart' is already a topic of the parent",
                      said)

    def test_the_house_form_is_held(self) -> None:
        for es, message in (('la bebida', "no leading article ('la')"),
                            ('Bebida', 'the English id is lower case'),
                            ('drink', 'an id that keeps the English says why'),
                            ('be\tbida', 'no tab'), ('bebida ', 'trailing')):
            with self.subTest(es=es):
                code, said = self.apply(self.answered({'drink': es}), '--dry-run')
                self.assertEqual(code, 1, said)
                self.assertIn(message, said)
        code, said = self.apply(self.answered({'drink': 'drink'}, rationale='an in-world word'),
                                '--dry-run')
        self.assertEqual(code, 0, said)

    def test_apply_each_judges_a_runs_topic_chunks_against_each_other(self) -> None:
        first = self.answered({'household slave': 'esclavo'})
        second = self.root / 'batches' / 't2.out.json'
        first.rename(second)
        first = self.answered({'household slaves': 'esclavo'})
        code, out, err = self.run_quiet(core_batch.main, [
            'apply-each', str(second), str(first), '--layer', 'ed', '--dry-run'])
        self.assertEqual(code, 1, out + err)
        self.assertIn("folds as the id of 'household slave'", out + err)

    def test_a_selection_whose_lines_need_an_unnamed_topic_is_refused(self) -> None:
        def units() -> tuple[int, str]:
            code, out, err = self.run_quiet(mod_strings.main, [
                'units', '--layer', 'ed', '--prefix', 'q', '--journal', 'Q_One'])
            return code, out + err
        code, said = units()
        self.assertEqual(code, 1, said)
        self.assertIn('the selection needs 2 topics with no Spanish id yet: '
                      'Old Ebonheart (1: links kept:k3); household slaves (1: links kept:k3)',
                      said)
        write(self.topics, self.topics.read_text()
              + 'Mod\tTopic\tOld Ebonheart\tVieja Ebonheart\t\n'
              'Mod\tTopic\thousehold slaves\tesclavos domésticos\t\n')
        code, said = units()
        self.assertEqual(code, 0, said)

    def test_a_dialogue_dry_run_tells_a_link_to_a_topic_with_no_id(self) -> None:
        write(self.topics, self.topics.read_text() + 'Mod\tTopic\tOld Ebonheart\tVieja '
              'Ebonheart\t\n')
        out = self.root / 'line.json'
        code, _o, err = self.run_quiet(core_batch.main, [
            'extract', '', str(out), '--layer', 'ed', '--topic', 'kept'])
        self.assertEqual(code, 0, err)
        item = {i['id']: i for i in json.loads(out.read_text())}['k3']
        batch = self.root / 'one.json'
        batch.write_text(json.dumps([dict({k: item[k] for k in ('type', 'id', 'field', 'meta')},
                                          es_new='Pregunta por la @Vieja Ebonheart#.',
                                          links_new={'link': ['Vieja Ebonheart']})]))
        code, said = self.apply(batch, '--dry-run')
        self.assertEqual(code, 0, said)
        self.assertIn("batch: note DialogueInfo:k3 links 'household slaves' in English, a topic "
                      'with no Spanish id yet', said)
        self.assertNotIn("links 'Old Ebonheart' in English", said)


class FirstCapital(unittest.TestCase):
    """`form_problems` judges case past a leading English article, and
    lets a proper name the English capitalizes start the Spanish id
    (DEC-0185)."""

    def lower(self, english: str, es: str) -> bool:
        return any('lower case' in problem for problem in topic_ids.form_problems(english, es))

    def test_an_article_dropped_leaves_the_next_words_capital(self) -> None:
        for english, es in (('the Professor', 'Profesor'), ('the Avenue', 'Avenida'),
                            ('the Spirit of Neen', 'Espíritu de Neen'),
                            ('an Ashlander', 'Ashlander'), ('a Dunmer', 'Dunmer')):
            with self.subTest(english=english):
                self.assertFalse(self.lower(english, es))

    def test_a_proper_name_moved_to_the_front_keeps_its_capital(self) -> None:
        self.assertFalse(self.lower('rogue Orlukh', 'Orlukh renegados'))
        self.assertFalse(self.lower('the rogue Orlukh', 'Orlukh renegados'))

    def test_an_ordinary_lower_case_id_stays_lower_case(self) -> None:
        for english, es in (('dreams of a flood', 'Sueños de una inundación'),
                            ('the dreams', 'Sueños'), ('rogue Orlukh', 'Renegados Orlukh'),
                            ('drink', 'Bebida')):
            with self.subTest(english=english):
                self.assertTrue(self.lower(english, es))
        self.assertFalse(self.lower('dreams of a flood', 'sueños de una inundación'))
