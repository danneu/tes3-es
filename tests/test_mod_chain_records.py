"""The record checks of a mod layer on a mod layer read its whole ancestry
(plan/261126-1044/D2): the load orders danmw-inspect and our merge are
handed, and the layers `layer-clash` compares.

The chain is tests/test_mod_chain.py's: `td` on core, `tr` on `td` and
`fa` on `tr`.
"""
from __future__ import annotations

import json
from pathlib import Path
import unittest

import mod_fixture as fx
from fixture_layers import write
import test_mod_chain
from test_mod_chain import FA, TD, TR
from tools.checks import inspector, layer_clash, merge_order, script_compile
from tools.mods import merge

DATA = '/data'


class ChainRecordChecks(test_mod_chain.Chain):

    def setUp(self) -> None:
        super().setUp()
        self.build('td', 'tr', 'fa')
        # Core's built plugin as our merge reads it (tools/checks/merge_order.py#files).
        write(self.tree.tmp('core') / f'{fx.PLUGIN_DIR}.json',
              json.dumps([r for recs in fx.core().values() for r in recs], ensure_ascii=False))

    def names(self, order: tuple[Path, ...] | list[Path]) -> list[str]:
        return [path.name for path in order]

    def test_the_engine_load_order_holds_each_ancestors_english_mod_and_plugin(self) -> None:
        # Each English file loads before every Spanish plugin, and each
        # mod ancestor's plugin before the layer's own.
        self.assertEqual(self.names(inspector.spanish_order(self.tree, 'fa', DATA)), [
            f'{fx.MASTER}.esm', TD, TR, FA, f'{fx.PLUGIN_DIR}.esp',
            'TD (es).esp', 'TR (es).esp', 'Fa (es).esp'])
        # One level is as it was.
        self.assertEqual(self.names(inspector.spanish_order(self.tree, 'td', DATA)), [
            f'{fx.MASTER}.esm', TD, f'{fx.PLUGIN_DIR}.esp', 'TD (es).esp'])

    def test_the_english_order_a_scripts_source_compiles_in_holds_the_ancestors_mods(
            self) -> None:
        self.assertEqual(self.names(script_compile.english_order(self.tree, 'tr', DATA)),
                         [f'{fx.MASTER}.esm', TD, TR])

    def test_our_merge_reads_the_same_order_and_each_file_finds_its_masters(self) -> None:
        files = merge_order.files(self.tree, 'tr')
        self.assertEqual([f.name for f in files], self.names(
            inspector.spanish_order(self.tree, 'tr', DATA)))
        self.assertEqual(merge.loadable(files)[1], [])

    def test_an_ancestor_is_no_clash_of_the_layer_on_it(self) -> None:
        # TR changes TD's guard and TD's cell, which TD's plugin writes too:
        # TR's English mod changes TD's, so TR's plugin winning is the
        # English order, not a sibling dropping another's change.
        for layer in ('tr', 'fa'):
            with self.subTest(layer):
                self.assertEqual(layer_clash.clashes(self.tree, layer), [])


# Chain's own tests run in tests/test_mod_chain.py, not again here.
for _name in [n for n in vars(test_mod_chain.Chain) if n.startswith('test_')]:
    setattr(ChainRecordChecks, _name, None)


if __name__ == '__main__':
    unittest.main()
