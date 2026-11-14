"""The `id-case` check: no two record ids differ only in the case of a
letter the engine does not fold (tools/checks/id_case.py)."""
from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from tools import layout
from tools.checks import id_case
from tools.checks import runner


class PairsTest(unittest.TestCase):
    def test_ids_the_engine_folds_together_are_no_pair(self) -> None:
        # A to Z fold under both, and an accent is never folded away.
        own = [('Latest Rumors', 'a'), ('latest rumors', 'b'),
               ('órdenes', 'a'), ('ordenes', 'b'), ('órdenes', 'c')]
        self.assertEqual(id_case.pairs(own, []), [])

    def test_two_ids_apart_only_in_an_accented_capital_are_a_pair(self) -> None:
        found = id_case.pairs([('Órdenes', 'a.json'), ('órdenes', 'b.json')], [])
        self.assertEqual(len(found), 1)
        self.assertIn("'Órdenes' (a.json)", found[0])
        self.assertIn("'órdenes' (b.json)", found[0])

    def test_a_pair_with_a_layer_below_is_reported_once_by_the_layer_above(self) -> None:
        below = [('órdenes', 'core.json')]
        found = id_case.pairs([('ÓRDENES', 'mod.json')], below)
        self.assertEqual(len(found), 1)
        self.assertIn('core.json', found[0])
        # A pair that sits wholly below is the lower layer's to report.
        self.assertEqual(id_case.pairs([('other', 'mod.json')],
                                       [('Órdenes', 'a'), ('órdenes', 'b')]), [])


class CheckTest(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        layout.write_layer(self.root, 'core', None, ['M'], [('M (es)', 'M')])
        layout.write_layer(self.root, 'mod', 'core', [], [], mod='A.esp')
        self.tree = layout.Tree(self.root)
        self.write(self.tree.plugin_dirs('core')[0] / 'Dialogue.json', ['órdenes', 'Balmora'])

    def write(self, path: Path, ids: list[str]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        records = [{'type': 'Dialogue', 'id': name, 'dialogue_type': 'Topic'} for name in ids]
        path.write_text(json.dumps(records, ensure_ascii=False), encoding='utf-8')

    def run_check(self, layer: str) -> tuple[int, str]:
        out = io.StringIO()
        with layout.override(self.tree), contextlib.redirect_stdout(out):
            code = id_case.main(['--layer', layer])
        return code, out.getvalue()

    def test_a_clean_tree_passes_and_counts_the_layers_own_ids(self) -> None:
        self.assertEqual(self.run_check('core'), (0, 'id-case: 0 problems, 2 ids\n'))
        self.assertEqual(self.run_check('mod'), (0, 'id-case: 0 problems, 0 ids\n'))

    def test_a_mod_layers_id_is_held_to_the_ids_it_loads_on(self) -> None:
        path = self.tree.place('mod', 'plugins') / 'Dialogue.json'
        self.write(path, ['Órdenes'])
        code, text = self.run_check('mod')
        self.assertEqual(code, 1)
        self.assertIn('id-case: 1 problems, 1 ids', text)
        self.assertIn(f"'Órdenes' ({path.relative_to(self.root).as_posix()})", text)
        # Core holds no pair of its own.
        self.assertEqual(self.run_check('core')[0], 0)


class RunnerTest(unittest.TestCase):
    def test_id_case_is_a_gate_in_every_layers_check_set(self) -> None:
        command = ['python3', '-m', 'tools.checks.id_case', '--layer']
        self.assertEqual(runner.commands_for('core')[runner.ID_CASE], [*command, 'core'])
        self.assertEqual(runner.mod_commands('mod')[f'mod{runner.SEP}{runner.ID_CASE}'],
                         [*command, 'mod'])
        self.assertEqual(runner.metrics('id-case', 'id-case: 0 problems, 9 ids\n', ''),
                         ({'problems': 0}, True))
        self.assertEqual(runner.metrics('mod:id-case', 'id-case: 1 problems, 9 ids\n', ''),
                         ({'problems': 1}, False))
        with self.assertRaises(ValueError):
            runner.metrics('id-case', 'id-case: done\n', '')


if __name__ == '__main__':
    unittest.main()
