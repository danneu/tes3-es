"""The expected links (tools/links/expected.py): the shown text, the
occurrences and their D2 span, the judge verdicts and the table check."""
import json
import re
import subprocess
import tempfile
import unittest
from unittest import mock
from pathlib import Path

from tools.links import expected as ex
from tools.tree import protect


class ShownTest(unittest.TestCase):
    def test_a_marker_shows_its_name_and_positions_follow(self) -> None:
        shown = ex.render('Un @forastera# y un forastero.')
        self.assertEqual(shown.text, 'Un forastera y un forastero.')
        self.assertEqual(shown.tokens, ((3, 14, 3, 12),))
        self.assertEqual([shown.at(p) for p in (0, 3, 15, 20)], [0, 3, 13, 18])

    def test_an_occurrence_runs_to_its_word_end_and_a_marker_counts(self) -> None:
        # D2: "forasteros" links whole; a marker's name is its span.
        trie = protect.build_trie(['forastero', 'gran casa', 'casa'])
        shown = ex.render('Los forasteros y @forastera# de la gran casa.')
        found = ex.occurrences(shown, {'forastero', 'casa', 'gran casa'}, trie,
                               {'forastera': 'forastero'})
        self.assertEqual([(o.begin, o.end, o.word, o.topic, o.explicit) for o in found], [
            (4, 14, 'forasteros', 'forastero', False),
            (17, 26, 'forastera', 'forastero', True),
            (33, 42, 'gran casa', 'gran casa', False)])

    def test_only_the_asked_topics_take_part_in_an_overlap(self) -> None:
        # After the flip nothing matches plainly, so a longer topic the line
        # does not link hides no shorter one it does.
        trie = protect.build_trie(['gran casa', 'casa'])
        found = ex.occurrences(ex.render('La gran casa.'), {'casa'}, trie, {})
        self.assertEqual([(o.begin, o.end) for o in found], [(8, 12)])

    def test_a_pseudo_asterisk_is_not_shown(self) -> None:
        shown = ex.render('Tu @premio\x7f\x7f# y más.')
        self.assertEqual(shown.text, 'Tu premio y más.')
        self.assertEqual(shown.tokens, ((3, 13, 3, 9),))

    def test_a_word_stands_only_between_non_letters(self) -> None:
        self.assertEqual(ex.word_spans('casa, casas y casa', 'casa'), [(0, 4), (14, 18)])


def item(**more: object) -> dict[str, object]:
    base: dict[str, object] = {
        'item': '001-01', 'kind': ex.REPEAT, 'context': ex.DIALOGUE, 'topic': 'casa',
        'targets': ['casa'], 'es': 'Mi casa es tu casa.', 'en': 'My house is your house.',
        'en_count': 1, 'candidates': [{'n': 1, 'begin': 3, 'end': 7, 'word': 'casa'},
                                      {'n': 2, 'begin': 14, 'end': 18, 'word': 'casa'}],
        'fixed': [], 'where': [{'layer': 'core', 'context': ex.DIALOGUE, 'id': '1',
                                'dialogue': 'saludo'}]}
    base.update(more)
    return base


class VerdictTest(unittest.TestCase):
    def test_a_candidate_verdict_gives_a_row_per_place(self) -> None:
        rows = ex.verdict_rows(item(where=[
            {'layer': 'core', 'context': 'dialogue', 'id': '1', 'dialogue': 'saludo'},
            {'layer': 'pfp', 'context': 'dialogue', 'id': '1', 'dialogue': 'saludo'}]),
            {'links': [{'candidate': 2}], 'reason': 'the second renders "house"'})
        self.assertEqual([r.fields() for r in rows], [
            ['link', 'dialogue', '1', 'saludo', '14', '18', 'casa', 'casa',
             'the second renders "house"']] * 2)
        self.assertEqual([r.where.layer for r in rows], ['core', 'pfp'])

    def test_none_is_a_row_without_a_span(self) -> None:
        [row] = ex.verdict_rows(item(), {'links': [], 'reason': 'not owed'})
        self.assertEqual(row.fields()[:8], ['none', 'dialogue', '1', 'saludo', '', '', '',
                                            'casa'])

    def test_a_word_verdict_finds_its_nth_whole_word_place(self) -> None:
        found = item(kind=ex.NOT_CARRIED, topic='house', targets=['casa', 'hogar'],
                     candidates=[])
        [row] = ex.verdict_rows(found, {'links': [{'word': 'casa', 'nth': 2,
                                                   'target': 'Hogar'}], 'reason': 'r'})
        self.assertEqual((row.begin, row.end, row.topic), (14, 18, 'hogar'))

    def test_word_and_nth_are_case_sensitive(self) -> None:
        # The brief says `word` is copied exactly, and the judges counted
        # `nth` that way: "catacumbas" skips "Catacumbas de Narsis".
        text = 'Las Catacumbas de Narsis y las catacumbas viejas.'
        found = item(kind=ex.NOT_CARRIED, topic='catacombs', targets=['catacumbas'],
                     candidates=[], es=text,
                     fixed=[{'begin': 4, 'end': 24, 'word': 'Catacumbas de Narsis',
                             'topic': 'Catacumbas de Narsis'}])
        [row] = ex.verdict_rows(found, {'links': [{'word': 'catacumbas', 'nth': 1,
                                                   'target': 'catacumbas'}], 'reason': 'r'})
        self.assertEqual((row.begin, row.end, row.word), (31, 41, 'catacumbas'))
        with self.assertRaises(ex.ExpectedError):
            ex.verdict_rows(found, {'links': [{'word': 'catacumbas', 'nth': 2,
                                               'target': 'catacumbas'}], 'reason': 'r'})
        self.assertEqual(ex.word_spans('Mina y mina.', 'mina'), [(7, 11)])

    def test_malformed_verdicts_are_refused(self) -> None:
        bad = [
            (item(), {'links': [{'candidate': 3}], 'reason': 'r'}),
            (item(), {'links': [{'candidate': 1, 'word': 'x'}], 'reason': 'r'}),
            (item(), {'links': [], 'reason': ''}),
            (item(), {'links': [], 'reason': 'two\nlines'}),
            (item(), {'links': None, 'reason': 'r'}),
            (item(fixed=[{'begin': 3, 'end': 7, 'word': 'casa', 'topic': 'casa'}]),
             {'links': [{'candidate': 1}], 'reason': 'r'}),
            (item(kind=ex.NOT_CARRIED, candidates=[]),
             {'links': [{'word': 'cas', 'nth': 1, 'target': 'casa'}], 'reason': 'r'}),
            (item(kind=ex.NOT_CARRIED, candidates=[]),
             {'links': [{'word': 'casa', 'nth': 1, 'target': 'hogar'}], 'reason': 'r'}),
        ]
        for found, verdict in bad:
            with self.subTest(verdict=verdict), self.assertRaises(ex.ExpectedError):
                ex.verdict_rows(found, verdict)

    def test_import_refuses_a_missing_or_partial_answer(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            batches = Path(tmp) / 'batches'
            batches.mkdir()
            (batches / '001.json').write_text(json.dumps({'items': [
                item(), item(item='001-02')]}), encoding='utf-8')
            with self.assertRaisesRegex(ex.ExpectedError, 'missing'):
                ex.apply_verdicts(Path(tmp))
            (batches / '001.out.json').write_text(json.dumps({'items': [
                {'item': '001-01', 'links': [], 'reason': 'r'}]}), encoding='utf-8')
            with self.assertRaisesRegex(ex.ExpectedError, '001-02: no verdict'):
                ex.apply_verdicts(Path(tmp))
            (batches / '001.out.json').write_text(json.dumps({'items': [
                {'item': '001-01', 'links': [], 'reason': 'r'},
                {'item': '001-02', 'links': [{'candidate': 1}], 'reason': 'r'}]}),
                encoding='utf-8')
            self.assertEqual(len(ex.apply_verdicts(Path(tmp))), 2)


class ImportGuardTest(unittest.TestCase):
    def test_two_answers_may_not_take_the_same_words(self) -> None:
        where = ex.Where('core', ex.JOURNAL, '1', 'q')
        rows = [ex.Row(ex.LINK, where, 0, 4, 'casa', 'casa', 'r'),
                ex.Row(ex.LINK, where, 0, 4, 'casa', 'hogar', 'r'),
                ex.Row(ex.LINK, ex.Where('pfp', ex.JOURNAL, '1', 'q'), 0, 4, 'casa', 'casa', 'r')]
        self.assertEqual(len(ex.overlaps(rows)), 1)

    def test_prepare_stops_where_ctx_finds_no_section(self) -> None:
        items = [item()]
        with mock.patch.object(ex, 'ctx_texts', return_value={}):
            self.assertEqual(ex.attach_ctx(mock.Mock(), items), ['core 1'])


class TableTest(unittest.TestCase):
    def test_a_written_table_reads_back(self) -> None:
        rows = [ex.Row(ex.LINK, ex.Where('core', ex.DIALOGUE, '1', 'saludo'), 3, 7, 'casa',
                       'casa', 'renders "house"'),
                ex.Row(ex.NONE, ex.Where('core', ex.JOURNAL, '2', 'Q'), None, None, '',
                       'casa', 'not owed')]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'links-verdicts.tsv'
            ex.write_table(path, rows)
            self.assertEqual([r.fields() for r in ex.read_rows(path, 'core', (ex.LINK, ex.NONE),
                                                               note=True)],
                             [r.fields() for r in rows])

    def test_a_bad_row_does_not_parse(self) -> None:
        verdict = (ex.LINK, ex.NONE)
        bad = [(['link', 'dialogue', '1', 's', '7', '3', 'casa', 'casa', 'r'], verdict, True),
               (['none', 'dialogue', '1', 's', '1', '', '', 'casa', 'r'], verdict, True),
               (['link', 'dialogue', '1', 's', '3', '7', 'casa', 'casa', ''], verdict, True),
               (['link', 'book', '1', 's', '3', '7', 'casa', 'casa', 'r'], verdict, True),
               (['residue', 'dialogue', '1', 's', '', '', '', 'casa', 'r'], verdict, True),
               (['none', 'dialogue', '1', 's', '', '', '', 'casa', ''], (ex.LINK, ex.RESIDUE),
                False)]
        for fields, kinds, note in bad:
            with self.subTest(fields=fields), self.assertRaises(ex.ExpectedError):
                ex.parse_row(fields, 'core', 'here', kinds, note)

    def test_check_holds_each_row_to_the_shown_text(self) -> None:
        texts = {('dialogue', '1', 'saludo'): ('1', 'Saludo', 'Mi @casita# es tu casa.'),
                 ('journal', '2', 'q'): ('2', 'Q', 'Una casa.')}
        rows = [ex.Row(ex.LINK, ex.Where('core', 'dialogue', '1', 'saludo'), 3, 9,
                       'casita', 'casa'),
                ex.Row(ex.LINK, ex.Where('core', 'dialogue', '1', 'saludo'), 16, 20,
                       'casa', 'casa'),
                ex.Row(ex.NONE, ex.Where('core', 'journal', '2', 'Q'), None, None, '',
                       'casa', 'not owed')]
        self.assertEqual(ex.check_rows(rows, texts, {'casa'}), [])
        broken = [ex.Row(ex.LINK, ex.Where('core', 'dialogue', '1', 'saludo'), 0, 2, 'Mi',
                         'nada'),
                  ex.Row(ex.LINK, ex.Where('core', 'dialogue', '1', 'saludo'), 1, 4, 'Xi',
                         'casa'),
                  ex.Row(ex.LINK, ex.Where('core', 'dialogue', '9', 'saludo'), 0, 2, 'Mi',
                         'casa')]
        self.assertEqual(ex.check_rows(broken, texts, {'casa'}), [
            "dialogue 1@saludo: 'nada' is no live topic",
            "dialogue 1@saludo: 1-4 reads 'i c', not 'Xi'",
            "dialogue 1@saludo: 'Xi' at 1 overlaps another row",
            'dialogue 9@saludo: no live line'])
        # A slice clips at the text's end; the check does not.
        past = ex.Row(ex.LINK, ex.Where('core', 'journal', '2', 'Q'), 4, 12, 'casa.', 'casa')
        self.assertEqual(ex.check_rows([past], texts, {'casa'}),
                         ["journal 2@Q: 'casa.' ends at 12, past the text (9 characters)"])

    def test_every_link_stands_on_a_marker_that_opens_its_topic(self) -> None:
        texts = {('dialogue', '1', 'saludo'): ('1', 'Saludo', 'Mi @casita# es tu casa @hogar#.')}
        where = ex.Where('core', 'dialogue', '1', 'saludo')
        rows = [ex.Row(ex.LINK, where, 3, 9, 'casita', 'casa'),
                ex.Row(ex.LINK, where, 16, 20, 'casa', 'casa'),
                ex.Row(ex.LINK, where, 21, 26, 'hogar', 'casa'),
                ex.Row(ex.NONE, where, None, None, '', 'casa', 'not owed')]
        self.assertEqual(ex.marker_problems(rows, texts, {'casita': 'casa'}), [
            "dialogue 1@saludo: 'casa' at 16-20 has no marker; it links 'casa' only by one",
            "dialogue 1@saludo: the marker on 'hogar' at 21 opens 'hogar', not 'casa'"])

    def test_a_none_verdict_withdraws_the_rule_s_links_of_its_text(self) -> None:
        where = ex.Where('pfp', ex.JOURNAL, '1', 'q')
        rule = [ex.Row(ex.LINK, where, 0, 4, 'Casa', 'casa'),
                ex.Row(ex.LINK, where, 5, 9, 'Mesa', 'mesa')]
        never = ex.Row(ex.NONE, where, None, None, '', 'casa', 'never written')
        self.assertEqual([r.topic for r in ex.mechanical_links(rule, [never])], ['mesa'])
        # It answers no residue, yet it is no stray verdict.
        self.assertEqual(ex.coverage([], [never], ex.withdrawn(rule, [never])), [])
        self.assertEqual(ex.coverage([], [never]), [
            "journal 1@q: a 'casa' verdict where no residue is"])
        # A none that answers a residue question (a rejected prefix) is that
        # answer: the text's other links of the topic stand (Codex review of C7).
        prefix = ex.Row(ex.RESIDUE, where, None, None, '', 'casa')
        self.assertEqual(ex.withdrawn(rule + [prefix], [never]), set())
        self.assertEqual(len(ex.mechanical_links(rule + [prefix], [never])), 2)
        # Only a none is exempt: a link verdict on a withdrawn pair is stray.
        stray = ex.Row(ex.LINK, where, 0, 4, 'Casa', 'casa', 'r')
        self.assertEqual(ex.coverage([], [never, stray], ex.withdrawn(rule, [never])), [
            "journal 1@q: a 'casa' verdict where no residue is"])

    def test_every_residue_place_has_a_verdict_and_no_more(self) -> None:
        def at(iid: str, kind: str = ex.RESIDUE) -> ex.Row:
            return ex.Row(kind, ex.Where('core', ex.DIALOGUE, iid, 'saludo'), None, None, '',
                          'casa', '' if kind == ex.RESIDUE else 'r')
        self.assertEqual(ex.coverage([at('1')], [at('1', ex.NONE)]), [])
        self.assertEqual(ex.coverage([at('1')], [at('2', ex.NONE)]), [
            "dialogue 1@saludo: no verdict for its 'casa' residue",
            "dialogue 2@saludo: a 'casa' verdict where no residue is"])

    def test_each_question_on_a_line_needs_its_own_verdict(self) -> None:
        where = ex.Where('core', ex.JOURNAL, '1', 'q')
        casa = ex.Row(ex.RESIDUE, where, None, None, '', 'casa')
        # A not-carried question names its English topic and its Spanish targets.
        house = ex.Row(ex.RESIDUE, where, None, None, '', 'house', 'hogar|Casa grande')
        answer = ex.Row(ex.NONE, where, None, None, '', 'casa', 'r')
        self.assertEqual(ex.coverage([casa, house], [answer]), [
            "journal 1@q: no verdict for its 'house' residue"])
        target = ex.Row(ex.LINK, where, 0, 4, 'casa', 'casa grande', 'r')
        self.assertEqual(ex.coverage([casa, house], [answer, target]), [])

    def test_live_texts_keep_the_last_copy_and_drop_a_quest_name(self) -> None:
        def info(iid: str, kind: str, text: str, **more: object) -> dict[str, object]:
            return {'type': 'DialogueInfo', 'id': iid, 'text': text,
                    'data': {'dialogue_type': kind}, **more}
        first = [{'type': 'Dialogue', 'id': 'Q'}, info('1', 'Journal', 'Nombre',
                                                        quest_state='Name'),
                 info('2', 'Journal', 'Viejo.'), {'type': 'Dialogue', 'id': 'Saludo 1'},
                 info('3', 'Greeting', 'Hola.'), info('4', 'Voice', 'Ay.')]
        later = [{'type': 'Dialogue', 'id': 'Q'}, info('2', 'Journal', 'Nuevo.')]
        self.assertEqual(ex.live_texts([first, later]), {
            ('journal', '2', 'q'): ('2', 'Q', 'Nuevo.'),
            ('dialogue', '3', 'saludo 1'): ('3', 'Saludo 1', 'Hola.')})


class CacheTest(unittest.TestCase):
    def test_the_key_names_the_frozen_commit_and_the_code(self) -> None:
        # A change to the generator must not reuse a cache it did not write.
        key = ex.generator_key()
        self.assertRegex(key, '^[0-9a-f]{16}$')
        with mock.patch.object(ex, 'FROZEN', 'f' * 40):
            self.assertNotEqual(ex.generator_key(), key)

    def test_the_frozen_tools_hold_every_name_the_classifier_uses(self) -> None:
        # frozen_build runs this file with the frozen commit's tools.
        source = Path(ex.__file__).read_text(encoding='utf-8')
        for module, path in (('markers', 'tools/tree/markers.py'),
                             ('protect', 'tools/tree/protect.py'),
                             ('align', 'tools/tree/align.py')):
            done = subprocess.run(['git', 'show', f'{ex.FROZEN}:{path}'],
                                  capture_output=True, text=True)
            if done.returncode != 0:
                self.skipTest('the frozen commit is not in this clone')
            names = set(re.findall(rf'\b{module}\.([A-Za-z_]\w*)', source)) - {'py'}
            for name in sorted(names):
                with self.subTest(f'{module}.{name}'):
                    self.assertRegex(done.stdout, rf'(?m)^(def |class )?{name}\b')


class PrefixTest(unittest.TestCase):
    """A journal occurrence whose word only starts with the topic id goes to
    the judge; a spoken line's manifest row already means it."""

    def split(self, context: str) -> ex.Split:
        out = ex.Split()
        where = ex.Where('core', context, '1', 'q')
        text = 'Mara vio a Marandus.'
        found = [ex.Occurrence(0, 4, 'Mara', 'mara'), ex.Occurrence(11, 19, 'Marandus', 'mara')]
        english = [(0, 4, 'mara'), (11, 15, 'mara')]
        ex.sort(out, where, ex.render(text), 'Mara saw Mara.', found, english,
                lambda topic: {topic}, {'mara': 'Mara'}, context)
        return out

    def test_a_journal_prefix_word_is_residue_and_the_rest_mechanical(self) -> None:
        out = self.split(ex.JOURNAL)
        self.assertEqual([(r.word, r.topic) for r in out.rows], [('Mara', 'Mara')])
        self.assertEqual([(r.kind, [c.word for c in r.candidates], [f.word for f in r.fixed])
                          for r in out.residue], [(ex.PREFIX, ['Marandus'], ['Mara'])])

    def test_a_spoken_line_links_every_counted_occurrence(self) -> None:
        out = self.split(ex.DIALOGUE)
        self.assertEqual([r.word for r in out.rows], ['Mara', 'Marandus'])
        self.assertEqual(out.residue, [])


class SameBatchesTest(unittest.TestCase):
    def test_kept_batches_must_hold_exactly_the_residue(self) -> None:
        where = ex.Where('core', ex.DIALOGUE, '1', 'saludo')
        residue = [ex.Residue(ex.REPEAT, where, 'casa', ['casa'], 'x', 'y', 1, [])]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / '001.json'
            path.write_text(json.dumps({'items': [item()]}), encoding='utf-8')
            self.assertEqual(ex.same_batches([path], residue), [])
            moved = [ex.Residue(ex.REPEAT, ex.Where('core', ex.DIALOGUE, '2', 'saludo'),
                                'casa', ['casa'], 'x', 'y', 1, [])]
            self.assertEqual(len(ex.same_batches([path], moved)), 2)


def link(word: str, topic: str, iid: str = '1') -> ex.Row:
    return ex.Row(ex.LINK, ex.Where('core', ex.DIALOGUE, iid, 'q'), 0, len(word), word, topic)


class RegistryTest(unittest.TestCase):
    """One registry of marker forms for every layer: a word's plain form
    opens its own live id, then an existing `.top` row's topic, then its
    most linked one; each other topic takes one DEL more."""

    def test_a_word_takes_one_del_per_other_topic_ties_by_id(self) -> None:
        links = [link('recompensa', 'recompensa'), link('recompensa', 'premio'),
                 link('Recompensa', 'Botín'), link('recompensa', 'Botín')]
        forms = ex.registry(links, {'recompensa', 'premio', 'botín'}, {})
        self.assertEqual([(f.form, f.dels, f.target) for f in forms], [
            ('Recompensa', 1, 'Botín'), ('recompensa', 1, 'Botín'), ('recompensa', 2, 'premio')])

    def test_a_lowercase_form_of_a_capitalised_id_takes_a_plain_row(self) -> None:
        # The engine folds A to Z, so "maran" names no topic of its own.
        forms = ex.registry([link('maran', 'Mara'), link('Khajiitas', 'Khajiita')],
                            {'mara', 'khajiita'}, {})
        self.assertEqual([(f.form, f.dels, f.target) for f in forms], [
            ('Khajiitas', 0, 'Khajiita'), ('maran', 0, 'Mara')])
        self.assertEqual(ex.form_problems([link('maran', 'Mara')], forms), [])

    def test_an_existing_top_row_keeps_the_plain_form(self) -> None:
        links = [link('forastera', 'extranjero')] * 2 + [link('forastera', 'forastero')]
        forms = ex.registry(links, {'forastero', 'extranjero'}, {'forastera': 'forastero'})
        self.assertEqual([(f.form, f.dels, f.target) for f in forms], [
            ('forastera', 0, 'forastero'), ('forastera', 1, 'extranjero')])

    def test_every_link_needs_a_form_that_opens_it(self) -> None:
        forms = [ex.Form('casa', 0, 'hogar'), ex.Form('casa', 1, 'casa')]
        self.assertEqual(ex.form_problems([link('casa', 'casa'), link('casa', 'hogar')],
                                          forms), [])
        self.assertEqual(len(ex.form_problems([link('casas', 'hogar')], forms)), 1)
        # A plain own id is direct only while no row takes its plain key.
        self.assertEqual(len(ex.form_problems([link('casa', 'casa')], forms[:1])), 1)
        self.assertEqual(ex.form_problems([link('Casa', 'casa')], []), [])

    def test_the_table_reads_back_and_refuses_a_repeat(self) -> None:
        forms = [ex.Form('casa', 0, 'hogar'), ex.Form('casa', 1, 'Casa')]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'link-forms.tsv'
            ex.write_forms(path, forms)
            self.assertEqual(ex.read_forms(path), forms)
            with path.open('a', encoding='utf-8') as stream:
                stream.write('casa\t1\tpremio\ncasa\t2\thogar\nca*sa\t0\tx\n')
            with self.assertRaises(ex.ExpectedError) as caught:
                ex.read_forms(path)
            self.assertEqual(len(str(caught.exception).splitlines()), 3)


if __name__ == '__main__':
    unittest.main()
