"""A mod layer's dialogue batches: selection by journal and topic, the
context of each line and its sidecar, and where chunks are cut
(tools/mods/quests.py, tools/mods/line_context.py, tools/mods/batch.py#runs)."""
from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any
import unittest
from unittest.mock import patch

import mod_fixture as fx
from fixture_layers import write
from test_mod_store import Fixture
from tools.checks import audience
from tools.edit import batch as core_batch
from tools.links import linkmap, phrase_forms
from tools.mods import batch as mod_batch, generate, quests, strings as mod_strings

Record = dict[str, Any]


def journal(name: str) -> Record:
    return dict(fx.topic(name), dialogue_type='Journal')


def entry(iid: str, index: int, text: str, **extra: Any) -> Record:
    return fx.info(iid, '', text, data={'dialogue_type': 'Journal', 'disposition': index,
                                        'speaker_rank': -1, 'speaker_sex': 'Any',
                                        'player_rank': -1}, **extra)


def tests_journal(name: str, value: int) -> Record:
    return {'index': 0, 'filter_type': 'Journal', 'function': 'JournalType', 'comparison': 'Equal',
            'id': name, 'value': {'type': 'Integer', 'data': value}}


def source() -> list[Record]:
    """A mod with a quest: its journal, two lines of the topic `kept` that
    test it or set it, an unrelated line, and two scripts."""
    return [fx.header([[f'{fx.MASTER}.esm', 100]], author='Ann', description='A mod.'),
            fx.script('sets', 'Journal "q_one" 10', 'MessageBox "You wake."'),
            fx.script('other', 'MessageBox "Nothing."', '; Journal q_one 10'),
            fx.npc('ann', 'Ann', npc_flags='FEMALE', faction='Guild', data={'rank': 2}),
            journal('Q_One'),
            entry('j1', 0, 'The Quest', quest_state='Name'),
            entry('j2', 20, 'I met Ann.'), entry('j3', 10, 'I began.'),
            journal('Q_Two'), entry('t1', 5, 'Another.'),
            fx.topic('kept'),
            fx.info('k3', 'k2', 'See the rumors of Kept.', 'k4', speaker_id='ann',
                    filters=[tests_journal('Q_one', 10)],
                    script_text='Choice "Yes." 1 "No." 2'),
            fx.info('k4', 'k3', 'Fine.', 'k5', speaker_id='ann',
                    script_text='Journal, "Q_One", 20\r\nGoodbye'),
            fx.info('k5', 'k4', 'Unrelated.', speaker_class='Scout')]


class PickTests(unittest.TestCase):
    def test_a_journal_takes_its_entries_lines_and_scripts(self) -> None:
        picks = quests.picks(source(), ['q_one'], [])
        self.assertEqual(list(picks), [
            'DialogueInfo:Q_One:j1', 'DialogueInfo:Q_One:j2', 'DialogueInfo:Q_One:j3',
            'DialogueInfo:kept:k3', 'DialogueInfo:kept:k4', 'Script:sets'])
        self.assertEqual(list(picks.values()), [quests.Pick('q_one', 'Q_One')] * 3
                         + [quests.Pick('q_one', 'kept')] * 2 + [quests.Pick('q_one', 'Script')])

    def test_a_topic_takes_its_lines_and_the_first_selector_wins(self) -> None:
        picks = quests.picks(source(), ['Q_One'], ['KEPT'])
        self.assertEqual({key: pick.group for key, pick in picks.items()
                          if ':kept:' in key},
                         {'DialogueInfo:kept:k3': 'Q_One', 'DialogueInfo:kept:k4': 'Q_One',
                          'DialogueInfo:kept:k5': 'KEPT'})

    def test_an_id_the_mod_lacks_is_refused(self) -> None:
        for journals, topics in ((['kept'], []), ([], ['Q_One']), ([], ['nothing']), (['x'], [])):
            with self.subTest(journals=journals, topics=topics), self.assertRaises(ValueError):
                quests.picks(source(), journals, topics)

    def test_a_script_names_a_journal_with_or_without_quotes_and_commas(self) -> None:
        self.assertEqual(quests.script_journals(
            'Journal, "A b", 40\nif ( GetJournalIndex c_d >= 10 )\nplayer->SetJournalIndex "E" 1\n'
            '; Journal f 1\nMessageBox "read"'), ['A b', 'c_d', 'E'])

    def test_a_word_journal_inside_quoted_text_names_no_journal(self) -> None:
        """Regression, D8 scope: `Choice "[Hand over the journal.]"` gave a
        journal `.]`, which fused 60 unrelated quests into one group."""
        self.assertEqual(quests.script_journals(
            'Choice "[Hand over the journal.]" 1 "A journal." 2\n'
            'MessageBox "Your journal is updated" "Ok"\nJournal "q_x" 10'), ['q_x'])


class CopyOnlyTests(unittest.TestCase):
    """A female twin copies its male line only when the verdict's words are not in it."""

    def test_the_verdict_words_are_matched_in_the_text_the_game_shows(self) -> None:
        """Intent: a marker inside the verdict's words still hands the line to a writer.
        Why it exists: the verdict's hash reads the shown text (TOOL-0804), so the
        words it names must be matched there too, or `amigo de @sangre#` would pass.
        Scenario: a "choice label" verdict on a text whose shown words name it."""
        from tools.checks import player_sex_review as review
        row = review.Row('P', '1', 't', 'Topic', '', review.TWIN, 'audit',
                         'amigo de sangre', review.CHOICE_SHAPE, '')
        for male in ('Eres mi amigo de sangre.', 'Eres mi amigo de @sangre#.'):
            item = {'field': 'text', 'es': '', 'meta': {'dialogue_type': 'Topic'},
                    'pair': {'half': 'female', 'other_es': male}}
            with self.subTest(male=male):
                self.assertEqual(mod_batch.copy_only(item, row), '')


class LineBatchTests(Fixture):
    def extract(self, *options: str) -> list[Record]:
        self.out = self.root / 'batch.json'
        code, _out, err = self.run_quiet(core_batch.main, [
            'extract', '', str(self.out), '--layer', 'ed', *options])
        self.assertEqual(code, 0, err)
        return json.loads(self.out.read_text())

    def shared(self) -> dict[str, Any]:
        return json.loads(mod_batch.sidecar(self.out).read_text())

    def test_the_items_of_a_journal_come_in_order_with_each_literal_by_its_line(self) -> None:
        self.make(source())
        items = self.extract('--journal', 'Q_One')
        self.assertEqual([(i['id'], i['en']) for i in items], [
            ('j1', 'The Quest'), ('j2', 'I met Ann.'), ('j3', 'I began.'),
            ('k3', 'See the rumors of Kept.'), ('k3', 'Yes.'), ('k3', 'No.'),
            ('k4', 'Fine.'), ('sets', 'You wake.')])

    def test_a_line_carries_what_it_needs_and_shares_the_rest(self) -> None:
        self.make(source())
        items = {(i['id'], i['en']): i['context'] for i in self.extract('--journal', 'Q_One')}
        line = items['k3', 'See the rumors of Kept.']
        line.pop('audience')    # no build here to hear it in
        self.assertEqual(line, {
            'speaker': 'ann', 'filters': ["journal 'Q_one' == 10"],
            'script': 'Choice "Yes." 1 "No." 2', 'prev': 'kept:k2', 'next': 'kept:k4',
            'journals': ['Q_One']})
        self.assertEqual(items['k3', 'Yes.'], {'line': 'kept:k3'})
        self.assertEqual(items['j1', 'The Quest']['quest_name'], True)
        self.assertEqual(items['j3', 'I began.']['speaker'], '(anyone)  index=10')
        self.assertNotIn('prev', items['j3', 'I began.'])
        shared = self.shared()
        self.assertEqual(shared['journals']['Q_One'], {
            'quest': {'en': 'The Quest'}, 'entries': [
                {'index': 10, 'en': 'I began.'}, {'index': 20, 'en': 'I met Ann.'}]})
        self.assertEqual(shared['speakers'], {'ann': {
            'type': 'Npc', 'name': 'Ann', 'sex': 'female', 'race': 'Breton', 'faction': 'Guild',
            'rank': 2}})
        # A line that is an item is not told twice; k2 is the parent's.
        self.assertEqual(shared['lines'], {
            'kept:k2': {'speaker': '(anyone)', 'en': 'Kept two.', 'es': 'Dos.'},
            'kept:k5': {'speaker': "(anyone)  class='Scout'", 'en': 'Unrelated.'}})

    def test_a_literal_alone_has_its_whole_line_in_the_sidecar(self) -> None:
        self.make(source())
        report = self.root / 'literals.tsv'
        # k4 tells its neighbour k3 too, without the script.
        report.write_text(mod_strings.tsv([
            item for item in mod_strings.resolve(self.tree, 'ed')
            if item.field == 'script_text:literal' or item.where.id == 'k4']))
        out = self.root / 'batch.json'
        self.run_quiet(core_batch.main, ['extract', str(report), str(out), '--layer', 'ed'])
        line = json.loads(mod_batch.sidecar(out).read_text())['lines']['kept:k3']
        self.assertEqual((line['en'], line['script']),
                         ('See the rumors of Kept.', 'Choice "Yes." 1 "No." 2'))

    def test_a_sidecar_an_earlier_extract_wrote_is_removed(self) -> None:
        self.make(self.records())
        stale = mod_batch.sidecar(self.root / 'batch.json')
        stale.write_text('{}')
        report = self.root / 'names.tsv'
        report.write_text(mod_strings.tsv([i for i in mod_strings.resolve(self.tree, 'ed')
                                           if i.where.type == 'Npc']))
        self.run_quiet(core_batch.main, ['extract', str(report), str(self.root / 'batch.json'),
                                         '--layer', 'ed'])
        self.assertFalse(stale.exists())

    def test_a_line_names_the_topics_its_english_links(self) -> None:
        """tools/links/linkmap.py#EnglishLinks: each with its Spanish ids,
        none for a topic with no id yet; its own topic is no link."""
        self.make(source())
        found = {i['id']: i['links'] for i in self.extract('--topic', 'kept') if 'links' in i}
        self.assertEqual(found['k3']['english'], [['rumors', ['rumores']]])
        self.assertEqual(found['k5']['english'], [])

    def test_a_dry_run_fails_an_english_link_the_spanish_drops_undeclared(self) -> None:
        """Regression: a line new in the mod has no row to break, so a batch
        that lost its English link passed, and `linkmap` said so after apply."""
        self.make(source())
        item = {i['id']: i for i in self.extract('--topic', 'kept') if 'links' in i}['k3']

        def dry(es: str, **extra: Any) -> tuple[int, str]:
            batch = self.root / 'one.json'
            batch.write_text(json.dumps([dict(
                {k: item[k] for k in ('type', 'id', 'field', 'meta')}, es_new=es, **extra)]))
            code, out, err = self.run_quiet(core_batch.main, [
                'apply', str(batch), '--layer', 'ed', '--dry-run'])
            return code, out + err

        code, said = dry('Nada que ver.')
        self.assertEqual(code, 1, said)
        self.assertIn('batch: FAIL DialogueInfo:k3 links: not-carried k3 rumors -- English link; '
                      'Spanish rumores: the Spanish does not link it', said)
        for extra in ({'es': 'Los @rumores#.', 'links_new': {'link': ['rumores']}},
                      {'es': 'Nada.', 'links_new': {'en': [['rumors', 'en-drop', 'a reason']]}}):
            code, said = dry(**extra)
            self.assertEqual(code, 0, said)

    def test_a_line_linking_the_layer_s_own_topic_writes_its_marker(self) -> None:
        """DEC-0720: the item lists the topic under `markup`, apply fails a
        plain mention and a marker the engine would show, and passes the
        declared marker."""
        records = source()
        records[11]['text'] = 'See the rumors of Kept, cursed.'
        records += [fx.topic('cursed'), fx.info('n1', '', 'The cursed ones.')]
        self.make(records)
        write(self.tree.place('ed', 'topics'), '# master\tkind\ttopic_en\ttopic_es\tnote\n'
              'Mod\tTopic\tcursed\tmaldito\t\n')
        items = self.extract('--topic', 'kept')
        item = {i['id']: i for i in items if 'links' in i}['k3']
        self.assertEqual(item['links']['markup'], [['maldito', ['maldito']],
                                                   ['rumores', ['rumores']]])
        literal = next(i for i in items if i['id'] == 'k3' and i['en'] == 'Yes.')

        def dry(*pairs: tuple[Record, str]) -> tuple[int, str]:
            batch = self.root / 'one.json'
            batch.write_text(json.dumps([dict(
                {k: one[k] for k in ('type', 'id', 'field', 'meta')}, es_new=es,
                links_new={'link': ['rumores', 'maldito']} if one is item else {})
                for one, es in pairs]))
            code, out, err = self.run_quiet(core_batch.main, [
                'apply', str(batch), '--layer', 'ed', '--dry-run'])
            return code, out + err

        code, said = dry((item, 'Los rumores, maldito.'))
        self.assertEqual(code, 1, said)
        self.assertIn('unreachable k3 maldito', said)
        code, said = dry((item, 'Los rumores, @maldito#.'), (literal, 'Sí, @maldito#.'))
        self.assertEqual(code, 1, said)
        self.assertIn('where the engine shows the marks', said)
        # One rule for every topic (plan
        # docs/plans/impl/261210-2200-core-markup-links.md, C1): a marker of
        # core's topic stands too, and one opening no topic fails.
        code, said = dry((item, 'Los @rumores#, @maldito#.'))
        self.assertEqual(code, 0, said)
        code, said = dry((item, 'Los rumores, @maldita#.'))
        self.assertEqual(code, 1, said)
        self.assertIn('opens no live topic (a form other than a topic id takes a '
                      'phrase-forms row): @maldita#', said)

    def test_a_marker_the_english_owes_passes_reach_on_a_line_said_by_class(self) -> None:
        """TR's animal products answers: a line said by any Alchemist marks
        "@cera de dreugh#", whose topic only named NPCs answer. Reach's
        rules see no speaker on the line and refused the marker that
        linkmap owes (EnglishLinks.owed); the owed link now passes, and a
        marker no actor of the line can show still fails."""
        for answerer, owed in (('Scout', True), ('Guard', False)):
            with self.subTest(answerer=answerer):
                records = source()
                records[13]['text'] = 'Unrelated, cursed.'
                records += [fx.npc('hunter', 'Hunter', **{'class': answerer}),
                            fx.topic('cursed'),
                            fx.info('n1', '', 'The cursed ones.', speaker_id='hunter')]
                self.make(records)
                write(self.tree.place('ed', 'topics'), '# master\tkind\ttopic_en\ttopic_es\t'
                      'note\nMod\tTopic\tcursed\tmaldito\t\n')
                item = {i['id']: i for i in self.extract('--topic', 'kept')
                        if 'links' in i}['k5']
                batch = self.root / 'one.json'
                batch.write_text(json.dumps([dict(
                    {k: item[k] for k in ('type', 'id', 'field', 'meta')},
                    es_new='Nada que ver, @maldito#.', links_new={'link': ['maldito']})]))
                code, out, err = self.run_quiet(core_batch.main, [
                    'apply', str(batch), '--layer', 'ed', '--dry-run'])
                said = out + err
                self.assertEqual("@maldito# opens the topic 'cursed'" in said, not owed, said)
                if owed:
                    self.assertEqual(code, 0, said)

    def test_a_journal_entry_marks_the_layer_s_own_topic_and_a_quest_name_does_not(
            self) -> None:
        """The owner, 2026-12-02: a journal entry parses markers
        (journalviewmodel.cpp#BaseEntry::ensureLoaded), so its item lists
        the markup topic its English links and its marker passes; a quest
        name is shown raw, so it carries no `links` and a marker fails."""
        records = source()
        records[5]['text'] = 'The Cursed Quest'
        records[6]['text'] = 'I met Ann, cursed, and heard rumors.'
        records += [fx.topic('cursed'), fx.info('n1', '', 'The cursed ones.')]
        self.make(records)
        write(self.tree.place('ed', 'topics'), '# master\tkind\ttopic_en\ttopic_es\tnote\n'
              'Mod\tTopic\tcursed\tmaldito\t\n')
        items = {i['id']: i for i in self.extract('--journal', 'Q_One')}
        self.assertEqual(items['j2']['links'], {
            'english': [['cursed', ['maldito']], ['rumors', ['rumores']]],
            'markup': [['maldito', ['maldito']], ['rumores', ['rumores']]]})
        self.assertNotIn('links', items['j1'])

        def dry(one: Record, es: str) -> tuple[int, str]:
            batch = self.root / 'one.json'
            batch.write_text(json.dumps([dict(
                {k: one[k] for k in ('type', 'id', 'field', 'meta')}, es_new=es)]))
            code, out, err = self.run_quiet(core_batch.main, [
                'apply', str(batch), '--layer', 'ed', '--dry-run'])
            return code, out + err

        code, said = dry(items['j2'], 'Conocí a Ann, @maldita#, y oí rumores.')
        self.assertEqual(code, 1, said)
        self.assertIn('opens no live topic (a form other than a topic id takes a '
                      'phrase-forms row): @maldita#', said)
        code, said = dry(items['j2'], 'Conocí a Ann, @maldito#, y oí @rumores#.')
        self.assertEqual(code, 0, said)
        code, said = dry(items['j2'], 'Conocí a Ann, @maldito#, y oí rumores.')
        self.assertEqual(code, 0, said)
        code, said = dry(items['j1'], 'La misión @maldito#')
        self.assertEqual(code, 1, said)
        self.assertIn('where the engine shows the marks', said)

    def test_an_english_link_with_no_spanish_topic_yet_is_not_owed(self) -> None:
        records = source()
        records[11]['text'] = 'See the news of Kept.'
        records += [fx.topic('news'), fx.info('n1', '', 'Some news.')]
        self.make(records)
        item = {i['id']: i for i in self.extract('--topic', 'kept') if 'links' in i}['k3']
        self.assertEqual(item['links']['english'], [['news', []]])
        batch = self.root / 'one.json'
        batch.write_text(json.dumps([dict(
            {k: item[k] for k in ('type', 'id', 'field', 'meta')}, es_new='Las noticias.')]))
        code, _out, err = self.run_quiet(core_batch.main, [
            'apply', str(batch), '--layer', 'ed', '--dry-run'])
        self.assertEqual(code, 0, err)

    def test_a_drafts_line_says_who_hears_it(self) -> None:
        """Regression, C17's pilot: no item carried `audience`, since the
        draft's built plugin lacks every line still to translate."""
        self.make(source())
        write(generate.built_json(self.tree, 'ed'), '[]')
        write(generate.placed_json(self.tree, 'ed'), json.dumps(
            mod_strings.generated(self.tree, 'ed').placed))
        self.assertEqual(audience.Hearing('ed', {('kept', 'k3')}).line('kept', 'k3'), 'ed: either')
        items = {(i['id'], i['en']): i for i in self.extract('--journal', 'Q_One')}
        self.assertEqual(items['k4', 'Fine.']['context']['audience'], 'ed: either')
        self.assertNotIn('audience', items['k3', 'Yes.']['context'])

    def test_a_list_by_journal_gives_the_same_batch_through_its_tsv(self) -> None:
        self.make(source())
        items = self.extract('--journal', 'Q_One', '--chunk', '3')
        chunks = [p.read_text() for p in sorted(self.root.glob('batch.0*.json'))]
        listed = self.root / 'list.tsv'
        self.run_quiet(mod_strings.main, ['list', '--layer', 'ed', '--journal', 'Q_One',
                                          '--out', str(listed)])
        out = self.root / 'again.json'
        self.run_quiet(core_batch.main, ['extract', str(listed), str(out), '--layer', 'ed',
                                         '--chunk', '3'])
        self.assertEqual(json.loads(out.read_text()), items)
        self.assertEqual([p.read_text() for p in sorted(self.root.glob('again.0*.json'))], chunks)

    def test_a_report_and_a_journal_together_are_refused(self) -> None:
        self.make(source())
        code, _out, err = self.run_quiet(core_batch.main, [
            'extract', 'x.tsv', str(self.root / 'b.json'), '--layer', 'ed', '--topic', 'kept'])
        self.assertEqual(code, 1)
        self.assertIn('give "" as the report', err)

    def test_units_select_by_topic_and_take_a_chunk_size(self) -> None:
        self.make(source())
        code, out, err = self.run_quiet(mod_strings.main, [
            'units', '--layer', 'ed', '--prefix', 'p', '--last', '9', '--journal', 'Q_One',
            '--chunk', '4'])
        self.assertEqual(code, 0, err)
        self.assertIn('8 selected in 3 chunks', out)
        chunks: list[Path] = sorted((self.root / 'tmp' / 'batches').glob('p.00[0-9].json'))
        # The journal, then a line with its literals and the next line.
        self.assertEqual([[i['id'] for i in json.loads(p.read_text())] for p in chunks],
                         [['j1', 'j2', 'j3'], ['k3', 'k3', 'k3', 'k4'], ['sets']])


class RunsTests(unittest.TestCase):
    """tools/mods/batch.py#runs on a selection's groups and blocks."""

    def items(self, *rows: tuple[str, str, str]) -> list[Record]:
        return [{'type': 'DialogueInfo', 'en': 'x', 'meta': {'record': record},
                 mod_batch.PICK: quests.Pick(group, block)} for group, block, record in rows]

    def records(self, pieces: list[list[Record]]) -> list[str]:
        return [''.join(item['meta']['record'] for item in piece) for piece in pieces]

    def test_a_group_a_chunk_can_hold_is_never_cut(self) -> None:
        items = self.items(('A', 'j', 'a'), ('A', 't', 'b'), ('B', 'j', 'c'), ('B', 't', 'd'),
                           ('B', 't', 'e'))
        self.assertEqual(self.records(mod_batch.packed(items, 4)), ['ab', 'cde'])

    def test_a_larger_group_is_cut_between_its_blocks(self) -> None:
        items = self.items(('A', 'j', 'a'), ('A', 'j', 'b'), ('A', 't', 'c'), ('A', 't', 'd'),
                           ('A', 'u', 'e'))
        self.assertEqual(self.records(mod_batch.packed(items, 3)), ['ab', 'cde'])

    def test_a_larger_block_is_cut_between_its_records(self) -> None:
        items = self.items(('A', 't', 'a'), ('A', 't', 'b'), ('A', 't', 'b'), ('A', 't', 'c'),
                           ('A', 't', 'c'))
        self.assertEqual(self.records(mod_batch.packed(items, 2)), ['a', 'bb', 'cc'])

    def test_the_byte_budget_cuts_a_group_too(self) -> None:
        items = self.items(('A', 'j', 'a'), ('A', 't', 'b'))
        with patch.object(mod_batch, 'CHUNK_BYTES',
                          mod_batch.FRAME_BYTES + mod_batch.item_bytes(items[0])):
            self.assertEqual(self.records(mod_batch.packed(items, 9)), ['a', 'b'])

    def test_the_file_holds_neither_the_place_nor_the_shared_part(self) -> None:
        [item] = self.items(('A', 'j', 'a'))
        item[mod_batch.SHARED] = {'lines': {}}
        self.assertEqual(set(json.loads(mod_batch.dumped_items([item]))[0]),
                         {'type', 'en', 'meta'})


class AddMarkupTest(unittest.TestCase):
    def test_a_del_form_is_offered_as_its_marker_text(self) -> None:
        """Intent: an item offers the form a writer types between @ and #.
        Why it exists: Codex review of C7; `recompensa*` is the `.top` key,
        and `@recompensa*#` would show its asterisk.
        Scenario: a topic opened by its id and by a one-DEL form."""
        from types import SimpleNamespace
        side = SimpleNamespace(markup=lambda: {'precio a su cabeza'},
                               names={'precio a su cabeza': 'precio a su cabeza'},
                               forms={'recompensa*': 'precio a su cabeza'})
        item: dict[str, Any] = {'links': {'link': ['precio a su cabeza']}}
        mod_batch.add_markup(item, side)
        self.assertEqual(item['links']['markup'],
                         [['precio a su cabeza', ['precio a su cabeza', 'recompensa\x7f']]])


class DeclaredMarkerTest(unittest.TestCase):
    """DEC-0814 on a mod layer: a line's marker may name a topic of a layer
    outside its game only where that layer's links.tsv declares the line
    links it (tools/links/phrase_forms.py#conditional_targets)."""

    @staticmethod
    def declared(owners: dict[tuple[str, str], str] | None = None) -> Any:
        """A layer outside the game declares that line 10 links punavit."""
        return phrase_forms.Declared(
            [linkmap.Row('link', '10', '', 'punavit', '', '')], owners or {})

    def test_only_the_declared_line_passes(self) -> None:
        def found(iid: str) -> Any:
            where = SimpleNamespace(id=iid, type='DialogueInfo', topic='t', dialogue_type='Topic')
            return SimpleNamespace(where=where, field='text')

        es = 'Ese @punavit#.'
        self.assertEqual(mod_batch.marker_problems(found('10'), es, set(), {}, None,
                                                   lambda: set(), self.declared), [])
        for iid, chain in (('11', self.declared), ('10', None)):
            with self.subTest(iid=iid, declared=chain is not None):
                self.assertEqual(
                    mod_batch.marker_problems(found(iid), es, set(), {}, None,
                                              lambda: set(), chain),
                    ['an explicit link that opens no live topic (a form other than a '
                     'topic id takes a phrase-forms row): @punavit#'])

    def test_a_copy_takes_its_lines_declared_topics_by_the_games_owners(self) -> None:
        """Regression: `Loaded.declared` gave a copy only the F twin that
        conditional_targets added, so a speaker-split half `10W` of line 10
        failed a marker its line's links.tsv row declares. It now reads the
        owners of the game `links_of` reads (linkmap.py#mod_side), as
        linkmap gives the copy its line's rows."""
        where = SimpleNamespace(id='10W', type='DialogueInfo', topic='t', dialogue_type='Topic')
        copy = SimpleNamespace(where=where, field='text')
        loaded = mod_batch.Loaded(
            None, 'ed', None, None, {}, {}, None, None, {}, {}, None, (),  # type: ignore[arg-type]
            live_topics=set(), owners={('10w', 't'): '10'})
        with patch.object(mod_batch.phrase_forms, 'conditional_targets',
                          lambda *args: self.declared().manifest.rows):
            self.assertEqual(loaded.declared().topics('10W', 't'), {'punavit'})
            self.assertEqual(mod_batch.marker_problems(copy, 'Ese @punavit#.', set(), {},
                                                       None, lambda: set(), loaded.declared), [])


if __name__ == '__main__':
    unittest.main()
