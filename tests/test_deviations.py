"""The deviations lists (tools/checks/deviations.py) and their cites
(tools/checks/cites.py)."""
from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from fixture_layers import Declared, build, write
from tools import layout
from tools.checks import cites, deviations


def entry(tag: str, number: int, body: str | None = None) -> str:
    return (f'## DEV-{tag}-{number}. Entry {number} (2026-10-24)\n'
            + (body if body is not None else
               'Source: the mod does one thing.\nOurs: the plugin does another,\n'
               'over two lines.\nRecords: Info:1.\nWhy: TOOL-0484.\n') + '\n')


HEAD = ('# Deviations\n\n<!-- history-note -->\n> ## not a heading DEV-OLD-9\n'
        '<!-- /history-note -->\n\nTemplate:\n\n    ## DEV-TAG-N. Title (YYYY-MM-DD)\n\n')


class NoteTest(unittest.TestCase):
    def test_a_row_that_sanctions_a_logic_change_names_a_live_entry(self) -> None:
        live = frozenset({'DEV-CORE-10'})
        self.assertIsNone(deviations.note_problem('DEV-CORE-10: a reason (DEC-0350)', live, cite=True))
        self.assertIsNone(deviations.note_problem('DEV-CORE-10: a reason', live))
        for note, wanted in (('DEC-0350: a reason', 'the note must be'),
                             ('DEV-CORE-9: a reason (DEC-0350)', 'DEV-CORE-9 is no live entry'),
                             ('DEV-CORE-10: a reason', 'must cite')):
            with self.subTest(note):
                self.assertIn(wanted, deviations.note_problem(note, live, cite=True) or '')


class ParseTest(unittest.TestCase):
    def test_a_well_formed_file_has_no_problem(self) -> None:
        found, problems = deviations.parse(HEAD + entry('PFP', 1) + entry('PFP', 3), 'PFP')
        self.assertEqual(problems, [])
        self.assertEqual([e.id for e in found], ['DEV-PFP-1', 'DEV-PFP-3'])
        self.assertEqual(found[0].parts['Ours'], 'the plugin does another, over two lines.')

    def test_a_cost_may_follow_why(self) -> None:
        body = 'Source: a.\nOurs: c.\nRecords: b.\nWhy: d.\nCost: e.\n'
        found, problems = deviations.parse(HEAD + entry('PFP', 1, body), 'PFP')
        self.assertEqual(problems, [])
        self.assertEqual(found[0].parts['Cost'], 'e.')

    def test_an_empty_file_is_well_formed(self) -> None:
        self.assertEqual(deviations.parse(HEAD, 'CORE'), ([], []))

    def test_another_tag_a_repeat_and_a_fall_are_problems(self) -> None:
        text = HEAD + entry('PFP', 2) + entry('ED', 3) + entry('PFP', 2) + entry('PFP', 1)
        problems = [p for _, p in deviations.parse(text, 'PFP')[1]]
        self.assertEqual(problems, ["DEV-ED-3 names tag ED; this layer's is PFP",
                                    'DEV-PFP-2 repeats line 11',
                                    'DEV-PFP-1 does not rise from DEV-PFP-3'])

    def test_a_bad_heading_or_body_is_a_problem(self) -> None:
        cases = {
            '## DEV-PFP-1 Entry (2026-10-24)\n': 'not an entry heading',
            '## DEV-pfp-1. Entry (2026-10-24)\n': 'not an entry heading',
            entry('PFP', 1, 'Source: a.\nRecords: b.\nOurs: c.\nWhy: d.\n'): 'in that order',
            entry('PFP', 1, 'Source: a.\nOurs: c.\nRecords: b.\n'): 'in that order',
            entry('PFP', 1, 'Source: a.\nOurs:\nRecords: b.\nWhy: d.\n'): 'Ours: is empty',
            entry('PFP', 1, 'Source: a.\nCost: e.\nOurs: c.\nRecords: b.\nWhy: d.\n'): 'in that order',
            entry('PFP', 1, 'Source: a.\nOurs: c.\nRecords: b.\nWhy: d.\nCost:\n'): 'Cost: is empty',
            entry('PFP', 1, 'Before.\nSource: a.\nOurs: c.\nRecords: b.\nWhy: d.\n'):
                'text before the first label',
        }
        for text, wanted in cases.items():
            with self.subTest(text=text):
                problems = deviations.parse(HEAD + text, 'PFP')[1]
                self.assertTrue(any(wanted in p for _, p in problems), problems)


class CheckTest(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def tree(self, *tags: str | None) -> layout.Tree:
        names = ['core', 'a', 'b'][:len(tags)]
        tree = build(self.root, *[Declared(n, parent=None if n == 'core' else 'core',
                                           masters=['M'] if n == 'core' else [],
                                           plugins=[('M (es)', 'M')] if n == 'core' else [],
                                           mod=None if n == 'core' else f'{n}.esp',
                                           deviations=t) for n, t in zip(names, tags)])
        return tree

    def where(self, tree: layout.Tree, name: str, part: str = '') -> str:
        """A layer's declaration, or one of its parts, as the check names it."""
        home = tree.layer(name).home
        path = tree.place(name, part) if part else home / layout.DECLARATION
        return str(path.relative_to(self.root))

    def test_every_layer_needs_a_tag_and_a_translation_layer_a_file(self) -> None:
        tree = self.tree('CORE', None, 'B')
        problems, total = deviations.check(tree)
        self.assertEqual(total, 0)
        self.assertEqual(problems, [
            f'deviations: {self.where(tree, "core", "deviations")}:0 missing',
            f'deviations: {self.where(tree, "a")}:0 declares no deviations tag'])

    def test_a_mod_layer_file_is_still_checked_when_it_has_one(self) -> None:
        tree = self.tree('CORE', 'A')
        write(tree.place('core', 'deviations'), HEAD + entry('CORE', 1))
        write(tree.place('a', 'deviations'), HEAD + entry('CORE', 2))
        problems, total = deviations.check(tree)
        self.assertEqual(total, 2)
        self.assertEqual(problems, [
            f"deviations: {self.where(tree, 'a', 'deviations')}:11 DEV-CORE-2 names tag CORE; "
            "this layer's is A"])

    def test_a_shared_or_reserved_tag_is_a_problem(self) -> None:
        tree = self.tree('CORE', 'CORE', 'RUN')
        for name in ('core', 'a', 'b'):
            write(tree.place(name, 'deviations'), HEAD)
        problems, _ = deviations.check(tree)
        self.assertEqual(problems, [
            f"deviations: {self.where(tree, 'a')}:0 tag CORE is also layer core's",
            f'deviations: {self.where(tree, "b")}:0 tag RUN is a cite prefix'])

    def test_a_tag_must_be_capitals(self) -> None:
        layout.write_layer(self.root, 'core', None, ['M'], [('M (es)', 'M')], deviations='co')
        with self.assertRaises(layout.LayoutError):
            layout.Tree(self.root)

    def test_cites_resolve_dev_tokens_against_live_entries(self) -> None:
        tree = self.tree('CORE', 'PFP')
        write(tree.place('core', 'deviations'), HEAD)
        write(tree.place('a', 'deviations'), HEAD + entry('PFP', 1))
        self.assertEqual(deviations.live_ids(tree), frozenset({'DEV-PFP-1'}))
        live = cites.Entries({'DEC': frozenset(), 'TOOL': frozenset({484})},
                             devs=frozenset({'PFP-1'}))
        text = ('DEV-PFP-1 holds; DEV-PFP-2 is gone; DEV-pfp-1 and DEV-PFP-01 are malformed; '
                'DEV-TAG-N is the placeholder and DEV- the prefix.\n')
        self.assertEqual(cites.problems_in(text, live),
                         [(1, 'dead', 'DEV-PFP-2'), (1, 'malformed', 'DEV-PFP-01'),
                          (1, 'malformed', 'DEV-pfp-1')])


if __name__ == '__main__':
    unittest.main()
