"""The `said` table: what a voiced line's recording says, and the check that
holds core's rows and each mod's rewrites to it (tools/tree/said.py,
tools/checks/said.py)."""
from __future__ import annotations

import unittest
from typing import Any

from tools.checks import said as check
from tools.checks import twin_drift
from tools.tree import said
from tools.tree.aligned import AlignedRow, said_english

HEAD = 'topic\tid\tenglish\tsource\tnote\n'
KEEP_HEAD = 'topic\tid\tenglish\tnote\n'
LINES = {('hello', '1')}


def info(topic: str, iid: str, text: str, sound: str = 'vo\\o\\m\\Hlo_OM074.mp3',
         flags: str = '') -> list[dict[str, Any]]:
    return [{'type': 'Dialogue', 'id': topic},
            {'type': 'DialogueInfo', 'id': iid, 'text': text, 'sound_path': sound,
             'flags': flags}]


def aligned(iid: str, en: str, es: str = 'x', topic: str = 'Hello', match: str = 'id',
            said_text: str = '') -> AlignedRow:
    return {'type': 'DialogueInfo', 'id': iid, 'field': 'text', 'en': en, 'es': es,
            'match': match, 'topic': topic, 'layer': 'core', 'scope': 'core',
            'en_sources': [], 'es_sources': [], 'said': said_text}


class TableTests(unittest.TestCase):
    def test_a_row_reads_with_its_sources(self) -> None:
        rows, bad = said.parse(HEAD + 'Hello\t1\tCurse this weather.\tpfp,comment\t\n', 't')
        self.assertEqual(bad, [])
        self.assertEqual(rows[('hello', '1')].sources, ('pfp', 'comment'))

    def test_malformed_rows_are_problems(self) -> None:
        _rows, bad = said.parse(HEAD + 'Hello\t1\tX.\tguess\t\n'
                                'Hello\t2\t\tpfp\t\n'
                                'Hello\t3\tY.\tpfp\t\n' 'hello\t3\tZ.\tear\t\n', 't')
        self.assertEqual(len(bad), 3)
        self.assertTrue(any('unknown source guess' in why for why in bad))
        self.assertTrue(any('required' in why for why in bad))
        self.assertTrue(any('listed twice' in why for why in bad))

    def test_a_kept_rewrite_needs_its_reason(self) -> None:
        rows, bad = said.parse_keep(KEEP_HEAD + 'Hello\t1\tX.\t\n', 't')
        self.assertEqual(rows, {})
        self.assertIn('needs a note', bad[0])

    def test_a_player_sex_twin_takes_its_lines_row(self) -> None:
        table, _ = said.parse(HEAD + 'Hello\t1\tCurse this weather.\tpfp\t\n', 't')
        rows = [aligned('1', 'I hate this weather.'),
                aligned('1F', 'I hate this weather.', match='player-sex-copy'),
                aligned('2', 'I hate this weather.')]
        said.apply(rows, table)
        self.assertEqual([said_english(r) for r in rows],
                         ['Curse this weather.', 'Curse this weather.', 'I hate this weather.'])

    def test_an_id_ending_in_f_is_a_twin_only_when_aligned_as_one(self) -> None:
        self.assertEqual(said.line_key('Hello', '12F', 'id'), ('hello', '12F'))
        self.assertEqual(said.line_key('Hello', '12F', 'player-sex-copy'), ('hello', '12'))
        self.assertEqual(said.line_key('Hello', '12f', 'player-sex-copy'), ('hello', '12'))


    def test_a_row_in_the_other_case_of_an_accent_names_no_line(self) -> None:
        # The engine folds A to Z only (tools/tree/fold.py#engine_fold), so
        # "Órdenes" is not the topic "órdenes"; "ÓRDENES" differs only in
        # letters it does fold.
        table, _ = said.parse(HEAD + 'Órdenes\t1\tOrders.\tpfp\t\n', 't')
        self.assertNotIn(said.line_key('órdenes', '1', 'id'), table)
        self.assertIn(said.line_key('ÓRDENES', '1', 'id'), table)
        masters = said.infos(info('Órdenes', '1', 'Orders.'))
        self.assertEqual(said.rewrites(masters, info('órdenes', '1', 'Other words.')), [])
        self.assertEqual(len(said.rewrites(masters, info('ÓRDENES', '1', 'Other words.'))), 1)


class RewriteTests(unittest.TestCase):
    def test_only_new_words_on_the_masters_recording_are_a_rewrite(self) -> None:
        masters = said.infos(info('Hello', '1', 'I hate this weather.')
                             + info('Hello', '2', 'Hmm.', sound='vo\\x.mp3')
                             + info('Hello', '3', 'Same  text.')
                             + info('Hello', '4', 'Gone.'))
        mod = (info('Hello', '1', 'Curse this weather.', sound='Vo/O/M/hlo_om074.mp3')
               + info('Hello', '2', 'Die!', sound='vo\\y.mp3')
               + info('Hello', '3', 'Same text.')
               + info('Hello', '4', 'Gone, fixed.', flags='DELETED')
               + info('Hello', '5', 'New line.'))
        found = said.rewrites(masters, mod)
        self.assertEqual([(r.id, r.master, r.mod) for r in found],
                         [('1', 'I hate this weather.', 'Curse this weather.')])


class CheckTests(unittest.TestCase):
    def rewrite(self, mod: str = 'Curse this weather.') -> said.Rewrite:
        return said.Rewrite('Hello', '1', 'vo\\o\\m\\hlo_om074.mp3', 'I hate this weather.', mod)

    def table(self, text: str) -> dict[said.Key, said.Said]:
        return said.parse(HEAD + text, 't')[0]

    def kept(self, text: str) -> dict[said.Key, said.Said]:
        return said.parse_keep(KEEP_HEAD + text, 't')[0]

    def test_a_rewrite_is_followed_kept_or_open(self) -> None:
        followed = self.table('Hello\t1\tCurse this weather.\tpfp\t\n')
        kept = self.kept('Hello\t1\tCurse this weather.\tthe actor says hate\n')
        self.assertEqual(check.verdicts([self.rewrite()], followed, {}, 'pfp', LINES), ([], [], ['said']))
        self.assertEqual(check.verdicts([self.rewrite()], {}, kept, 'pfp', LINES), ([], [], ['kept']))
        problems, opened, marks = check.verdicts([self.rewrite()], {}, {}, 'pfp', LINES)
        self.assertEqual((problems, marks), ([], ['open']))
        self.assertIn('core has no said row', opened[0])

    def test_a_new_mod_text_reopens_the_line_and_stales_its_rows(self) -> None:
        # The mod's next version says something else: the said row sourced
        # from it and the keep row both name words it no longer says.
        followed = self.table('Hello\t1\tCurse this weather.\tpfp\t\n')
        kept = self.kept('Hello\t1\tCurse this weather.\tx\n')
        problems, opened, marks = check.verdicts([self.rewrite('Blast this weather.')],
                                                 followed, kept, 'pfp', LINES)
        self.assertEqual((len(opened), marks), (1, ['open']))
        self.assertEqual([p.split()[0] for p in problems], ['stale', 'stale'])

    def test_a_rewrite_no_parent_line_matches_fails(self) -> None:
        # The table keys lines as the parent's aligned table does; a mod
        # line under a topic or id core renamed cannot take a row.
        problems, opened, marks = check.verdicts([self.rewrite()], {}, {}, 'pfp', set())
        self.assertEqual((opened, marks), ([], ['unmatched']))
        self.assertIn('unmatched', problems[0])

    def test_a_row_from_other_evidence_outlives_the_mod(self) -> None:
        heard = self.table('Hello\t1\tCurse this weather.\tear\t\n')
        self.assertEqual(check.verdicts([], heard, {}, 'pfp', LINES), ([], [], []))

    def test_core_rows_must_name_a_line_and_change_its_english(self) -> None:
        table = self.table('Hello\t1\tI hate this weather.\tpfp\t\n'
                           'Hello\t9\tWhatever.\tear\t\n')
        problems = check.core_problems([aligned('1', 'I hate this weather.')], table)
        self.assertEqual([p.split()[0] for p in problems], ['same', 'orphan'])


class TwinTests(unittest.TestCase):
    def test_lines_whose_recordings_differ_are_no_drift(self) -> None:
        # Two records share "I hate this weather." but one actor says
        # "Curse this weather.": their Spanish rightly differs.
        rows = [aligned('1', 'I hate this weather.', 'Odio este tiempo.'),
                aligned('2', 'I hate this weather.', 'Maldito sea este tiempo.',
                        said_text='Curse this weather.')]
        _spoken, voiced = twin_drift.speakerless_groups(rows, {}, {'hello'}, None)
        self.assertEqual(voiced, [])



class RunnerTests(unittest.TestCase):
    def test_open_rewrites_are_recorded_but_only_problems_fail(self) -> None:
        from tools.checks import runner
        self.assertEqual(runner.metrics('pfp:said', 'said: 0 problems, 539 open, 542 rewrites\n', ''),
                         ({'problems': 0, 'open': 539}, True))
        self.assertEqual(runner.metrics('said', 'said: 2 problems, 3 rows\n', ''),
                         ({'problems': 2}, False))


if __name__ == '__main__':
    unittest.main()
