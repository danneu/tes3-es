"""The size budgets (tools/checks/sizes.py, plan/261022-1259/D12)."""
from __future__ import annotations

import contextlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from fixture_layers import Declared, build, write
from tools.checks import runner, sizes


def words(n: int) -> str:
    return ' '.join(['palabra'] * n)


class SizesTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.tree = build(Path(temporary.name), Declared('core'))
        for name in ('status', 'digest', 'decisions', 'tooling'):
            write(self.tree.doc(name), '')

    def measure(self) -> dict[str, int]:
        return sizes.measure(self.tree)[0]

    def test_the_board_and_digest_are_measured_in_bytes(self) -> None:
        write(self.tree.doc('status'), 'Señor\n')  # the ñ is two bytes
        write(self.tree.doc('digest'), 'abc\n')
        counts = self.measure()
        self.assertEqual((counts['status_bytes'], counts['digest_bytes']), (7, 4))

    def test_a_digest_line_over_the_cap_counts_outside_the_history_note(self) -> None:
        cap = sizes.LINE_CAP
        write(self.tree.doc('digest'),
              'x' * cap + '\n' + 'ñ' * (cap + 1) + '\n'
              '<!-- history-note -->\n' + 'y' * (cap + 1) + '\n<!-- /history-note -->\n')
        counts, lines = sizes.measure(self.tree)
        self.assertEqual(counts['digest_long_lines'], 1)
        self.assertEqual(lines, [f'sizes: docs/DIGEST.md:2 {cap + 1} characters'])

    def test_an_entry_counts_its_body_words_to_the_next_heading(self) -> None:
        cap = sizes.WORDS_CAP
        heading = '## DEC-0001. A long title ' + words(50) + '\n'
        write(self.tree.doc('decisions'),
              '# Decisions\n\nPreamble ' + words(500) + '\n\n'
              + heading + words(cap - 10) + '\n### A part\n' + words(7) + '\n'
              '## DEC-0002. Over\n' + words(cap + 1) + '\n'
              '## Appendix\n' + words(500) + '\n')
        write(self.tree.doc('tooling'), '## TOOL-0003. At the cap\n' + words(cap) + '\n')
        found = sizes.entries(self.tree.doc('decisions').read_text(encoding='utf-8'))
        self.assertEqual([(e.token, e.words) for e in found],
                         [('DEC-0001', cap - 10 + 3 + 7), ('DEC-0002', cap + 1)])
        counts, lines = sizes.measure(self.tree)
        self.assertEqual((counts['long_decisions'], counts['long_tooling']), (1, 0))
        self.assertEqual(lines, [f'sizes: docs/DECISIONS.md:9 DEC-0002 {cap + 1} words'])

    def test_the_final_caps(self) -> None:
        within = {'status_bytes': sizes.STATUS_CAP, 'digest_bytes': sizes.DIGEST_CAP,
                  'digest_long_lines': 0, 'long_decisions': 0, 'long_tooling': 0}
        self.assertEqual(sizes.over_caps(within), [])
        over = dict(within, status_bytes=sizes.STATUS_CAP + 1, long_tooling=1)
        self.assertEqual(sizes.over_caps(over), ['status_bytes', 'long_tooling'])

    def test_the_runner_records_overages_without_blocking(self) -> None:
        counts = {'status_bytes': 1, 'digest_bytes': 2, 'digest_long_lines': 0,
                  'long_decisions': 0, 'long_tooling': 0}
        self.assertEqual(runner.metrics('sizes', sizes.summary(counts) + '\n', ''), (counts, True))
        over = dict(counts, digest_long_lines=3)
        out = 'sizes: docs/DIGEST.md:4 512 characters\n' + sizes.summary(over) + '\n'
        self.assertEqual(runner.metrics('sizes', out, ''), (over, True))

    def test_the_check_warns_over_a_cap(self) -> None:
        write(self.tree.doc('digest'), 'x' * (sizes.LINE_CAP + 1) + '\n')
        with mock.patch.object(sizes, 'tree', return_value=self.tree), \
                contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(sizes.main([]), 0)
        self.assertIn('sizes: digest_long_lines 1 over its cap of 0\n', out.getvalue())
        write(self.tree.doc('digest'), 'x\n')
        with mock.patch.object(sizes, 'tree', return_value=self.tree), \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(sizes.main([]), 0)

if __name__ == '__main__':
    unittest.main()
