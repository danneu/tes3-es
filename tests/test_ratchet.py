"""The ratchet: a baseline that has to state the truth, in both directions."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from typing import Any, TypeAlias

from fixture_layers import Declared, build
from tools.checks import runner as checks

JsonObject: TypeAlias = dict[str, Any]

HEADER = """# The counts that cannot be zero yet.
# check\tmetric\tvalue\tnote
"""


class RatchetTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.path = self.root / 'ratchet.tsv'
        self.write(['lint\tprose_issues\t50\tprose findings, pass 6 lowers this',
                    'variety\tstale\t10\towner call, see TOOLING 181'])

    def write(self, rows: list[str]) -> None:
        self.path.write_text(HEADER + '\n'.join(rows) + '\n')

    def receipt(self, prose: int = 50, stale: int = 10,
                extra: JsonObject | None = None) -> JsonObject:
        return {'checks': [
            {'name': 'lint', 'metrics': {'name_issues': 0, 'prose_issues': prose}},
            {'name': 'variety', 'metrics': {'hits': 0, 'stale': stale}},
            {'name': 'build', 'metrics': {}},
        ] + ([extra] if extra else [])}

    def test_baseline_value_passes_and_a_rise_fails(self) -> None:
        result = checks.ratchet(self.path, self.receipt())
        self.assertTrue(result['passed'])
        self.assertEqual(result['problems'], [])
        self.assertEqual(result['rows'][0],
                         {'check': 'lint', 'metric': 'prose_issues',
                          'baseline': 50, 'value': 50})
        risen = checks.ratchet(self.path, self.receipt(prose=51))
        self.assertFalse(risen['passed'])
        self.assertEqual(risen['problems'], ['ratchet: lint.prose_issues 51 > 50'])

    def test_a_fall_fails_so_the_file_states_the_truth(self) -> None:
        result = checks.ratchet(self.path, self.receipt(prose=49, stale=0))
        self.assertFalse(result['passed'])
        self.assertEqual(result['problems'],
                         ['ratchet: lint.prose_issues 49 < 50, lower it',
                          'ratchet: variety.stale 0 < 10, lower it'])

    def test_a_row_the_run_did_not_produce_is_stale(self) -> None:
        self.write(['lint\tprose_issues\t50\tprose findings',
                    'topics\twarnings\t18\tregistry against the stages'])
        result = checks.ratchet(self.path, self.receipt())
        self.assertFalse(result['passed'])
        self.assertEqual(result['problems'],
                         ['ratchet: stale ratchet.tsv:4 topics warnings 18 '
                          'registry against the stages'])
        self.assertIsNone(result['rows'][1]['value'])

    def test_a_staged_subset_ignores_baselines_for_skipped_checks(self) -> None:
        self.write(['lint\tprose_issues\t50\tprose findings',
                    'topics\twarnings\t18\tregistry against the stages'])
        result = checks.ratchet(self.path, self.receipt(), only={'lint', 'build'})
        self.assertTrue(result['passed'])
        self.assertEqual(len(result['rows']), 1)

    def test_a_produced_metric_with_no_row_is_not_ratcheted(self) -> None:
        run = self.receipt(extra={'name': 'topics',
                                  'metrics': {'problems': 0, 'warnings': 99}})
        self.assertTrue(checks.ratchet(self.path, run)['passed'])

    def test_rewrite_lowers_the_values_and_keeps_comments_and_notes(self) -> None:
        changed = checks.rewrite(self.path, self.receipt(prose=48, stale=10))
        self.assertEqual(changed, ['lint.prose_issues 50 -> 48'])
        text = self.path.read_text()
        self.assertEqual(text, HEADER
                         + 'lint\tprose_issues\t48\tprose findings, '
                           'pass 6 lowers this\n'
                           'variety\tstale\t10\towner call, see TOOLING 181\n')
        self.assertTrue(checks.ratchet(self.path, self.receipt(prose=48))['passed'])

    def test_rewrite_refuses_a_receipt_that_reused_results(self) -> None:
        before = self.path.read_text()
        run = self.receipt(prose=48, extra={'name': 'topics', 'metrics': {},
                                            'reused_from': '20260101T000000Z'})
        with self.assertRaisesRegex(ValueError, 'reused 1 stored results; run `just check`'):
            checks.rewrite(self.path, run)
        self.assertEqual(before, self.path.read_text())

    def test_rewrite_refuses_a_stale_row_and_a_malformed_file(self) -> None:
        self.write(['lint\tprose_issues\t50\tprose findings',
                    'topics\twarnings\t18\tregistry against the stages'])
        before = self.path.read_text()
        with self.assertRaises(ValueError):
            checks.rewrite(self.path, self.receipt())
        self.assertEqual(before, self.path.read_text())
        for rows in (['lint\tprose_issues\tmany\tnot a count'],
                     ['lint\tprose_issues\t50\tfirst',
                      'lint\tprose_issues\t60\tsecond'],
                     ['lint\tprose_issues\t50']):
            with self.subTest(rows=rows):
                self.write(rows)
                with self.assertRaises(ValueError):
                    checks.ratchet(self.path, self.receipt())

    def test_a_missing_file_ratchets_nothing(self) -> None:
        self.path.unlink()
        self.assertEqual(checks.ratchet(self.path, self.receipt()),
                         {'rows': [], 'problems': [], 'passed': True})

    def test_a_mod_layer_ratchet_holds_its_own_checks_in_its_set_run(self) -> None:
        # The TR set's linkmap counts are held by its own file (TOOL-0778).
        tree = build(self.root / 'tree', Declared('core'),
                     Declared('td', parent='core', mod='TD.esm', bundle=False),
                     Declared('tr', parent='td', mod='TR.esm'))
        def own(layer: str) -> Path:
            return tree.place(layer, 'ratchet')
        files = {layer: checks.ratchet_files(tree, layer) for layer in ('core', 'td', 'tr')}
        self.assertEqual(files['core'], [('', own('core'))])
        self.assertEqual(files['td'], [('td:', own('td')), ('tr:', own('tr'))])
        self.assertEqual(files['tr'], [('tr:', own('tr'))])
        path = tree.place('tr', 'ratchet')
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(HEADER + 'linkmap\tundeclared\t5\tlines that lost a link\n')
        run = {'checks': [{'name': 'tr:linkmap', 'metrics': {'undeclared': 6}},
                          {'name': 'linkmap', 'metrics': {'undeclared': 0}}]}
        # td has no file, so it ratchets nothing; tr's row reads tr's check.
        self.assertEqual(checks.ratchets(tree, 'td', run)['problems'],
                         ['ratchet: tr:linkmap.undeclared 6 > 5'])
        run['checks'][0]['metrics']['undeclared'] = 4
        # `just ratchet` rewrites no file of the set unless it can rewrite
        # all: td's file comes first and would change, tr's cannot be.
        head = tree.place('td', 'ratchet')
        head.parent.mkdir(parents=True, exist_ok=True)
        head.write_text(HEADER + 'linkmap\tundeclared\t9\tthe head\'s own\n')
        run['checks'].append({'name': 'td:linkmap', 'metrics': {'undeclared': 3}})
        before = path.read_text()
        path.write_text(before + 'twins\tgroups\t1\tnot produced by this run\n')
        with self.assertRaisesRegex(ValueError, 'tr:twins.groups was not produced'):
            checks.rewrite_all(tree, 'td', run)
        self.assertIn('\t9\t', head.read_text())
        path.write_text(before)
        self.assertEqual(checks.rewrite_all(tree, 'td', run),
                         ['td:linkmap.undeclared 9 -> 3', 'tr:linkmap.undeclared 5 -> 4'])
        self.assertTrue(path.read_text().endswith('linkmap\tundeclared\t4\tlines that lost a link\n'))
        self.assertTrue(checks.ratchets(tree, 'tr', run)['passed'])
        # A reused receipt is refused even where no file of the run exists.
        head.unlink()
        path.unlink()
        run['checks'].append({'name': 'tr:twins', 'metrics': {},
                              'reused_from': '20260101T000000Z'})
        with self.assertRaisesRegex(ValueError, 'reused 1 stored results'):
            checks.rewrite_all(tree, 'td', run)

    def test_the_last_receipt_is_the_newest_one(self) -> None:
        tree = build(self.root / 'tree', Declared('core'))
        directory = checks.receipts(tree, 'core')
        (directory / 'first').mkdir(parents=True)
        (directory / 'second').mkdir()
        for name, stamp in (('first', 1000), ('second', 2000)):
            path = directory / name / 'receipt.json'
            path.write_text(json.dumps({'checks': []}))
            os.utime(path, (stamp, stamp))
        self.assertEqual(checks.newest(tree, 'core'), directory / 'second')


if __name__ == '__main__':
    unittest.main()
