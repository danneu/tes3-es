"""The commit gate: a commit passes only when a saved full `just check`
receipt verified exactly its tree (tools/checks/runner.py#gate)."""
import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from typing import Any, TypeAlias
from unittest.mock import patch

from fixture_layers import Declared, build, isolated_git_env, write
from tools import layout
from tools.checks import runner as checks

JsonObject: TypeAlias = dict[str, Any]


class CommitGateTests(unittest.TestCase):
    """The pre-commit hook runs no check: a commit passes only when a saved
    full receipt verified exactly the index's tree under the same outside
    inputs, and the working tree is the index."""

    def receipt(self, tree: str = 'T1', outside: JsonObject | None = None,
                tests: bool = True, reused_from: str | None = None) -> JsonObject:
        return {'selection': {'mode': 'full'}, 'status': 'passed', 'passed': True,
                'unit_tests': {'passed': tests}, 'tree': tree,
                'checks': [{'name': 'lint', 'reused_from': None},
                           {'name': 'typecheck', 'reused_from': reused_from}],
                'fingerprint': outside if outside is not None else {'masters': {'M': 'a'}}}

    def test_a_receipt_with_a_reused_row_never_vouches(self) -> None:
        found, reasons = self.decide([self.receipt(reused_from='20260101T000000Z')])
        self.assertIsNone(found)
        self.assertEqual(reasons, [
            'the passing receipt of this tree reused 1 stored results (`just check-quick`); '
            'only a fresh `just check` verifies a commit',
            'no passing full `just check` receipt'])
        # A fresh receipt of the same tree still vouches, newer quick runs or not.
        self.assertEqual(self.decide([self.receipt(reused_from='r'), self.receipt()])[0],
                         Path('r1'))

    def test_a_receipt_whose_rows_cannot_say_never_vouches(self) -> None:
        for rows in ([], None, ['not a row']):
            with self.subTest(rows=rows):
                receipt = dict(self.receipt(), checks=rows)
                self.assertIsNone(self.decide([receipt])[0])

    def decide(self, receipts: list[JsonObject], tree: str = 'T1',
               outside: JsonObject | None = None, changed: list[str] | None = None,
               untracked: list[str] | None = None) -> tuple[Path | None, list[str]]:
        rows = [(Path(f'r{n}'), r) for n, r in enumerate(receipts)]
        return checks.gate(rows, tree, outside if outside is not None else {'masters': {'M': 'a'}},
                           changed or [], untracked or [])

    def test_a_receipt_of_the_same_tree_and_inputs_vouches_for_the_commit(self) -> None:
        self.assertEqual(self.decide([self.receipt()]), (Path('r0'), []))
        # An older receipt of the same tree still counts (a change undone).
        self.assertEqual(self.decide([self.receipt('T2'), self.receipt()])[0], Path('r1'))

    def test_another_tree_or_changed_outside_inputs_refuse(self) -> None:
        found, reasons = self.decide([self.receipt('T0')])
        self.assertIsNone(found)
        self.assertIn('verified another tree', reasons[0])
        moved = {'masters': {'M': 'b'}}
        found, reasons = self.decide([self.receipt()], outside=moved)
        self.assertIsNone(found)
        self.assertEqual(reasons, ['outside inputs changed since the newest passing receipt: '
                                   'masters'])

    def test_failed_partial_or_untested_runs_never_vouch(self) -> None:
        failed = dict(self.receipt(), passed=False, status='failed')
        staged = dict(self.receipt(), selection={'mode': 'staged'})
        for receipt in (failed, staged, self.receipt(tests=False), {}):
            with self.subTest(receipt=receipt):
                self.assertEqual(self.decide([receipt]),
                                 (None, ['no passing full `just check` receipt']))

    def test_a_working_tree_unlike_the_index_refuses(self) -> None:
        found, reasons = self.decide([self.receipt()], changed=['a.json'],
                                     untracked=['tools/new.py'])
        self.assertIsNone(found)
        self.assertEqual(len(reasons), 2)

    def test_the_basis_reads_only_paths_the_gate_counts_as_inputs(self) -> None:
        # One file of every kind the basis hashes; the gate must count each
        # as a check input, or an untracked one would slip past it.
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            fixture = build(root, Declared('core', masters=['M'], plugins=[('core', 'M')]))
            write(fixture.plugin_dirs('core')[0] / '01_Book.json', '[]')
            write(fixture.place('core', 'dupes-keep'), '')
            for name in ('tools/a/b.py', 'tools/c.sh', 'scripts/d.sh', 'tests/e.py',
                         'flake.nix', 'flake.lock', 'justfile', 'README.md', 'docs/f/g.md',
                         'docs/DECISIONS.md'):
                write(root / name, '')
            found = checks.basis(fixture, 'core')
            self.assertEqual(len(found), 13)
            for path in found:
                self.assertTrue(checks.is_input(path), path)


class CommitGateRepositoryTests(unittest.TestCase):
    """The gate end to end in a throwaway repository: `just check` (here
    `execute` with stub checks) writes a receipt, the hook (`main
    --staged`) reads it."""

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.tree = build(self.root, Declared('core', masters=['M'], plugins=[('core', 'M')]))
        self.plugin = self.tree.plugin_dirs('core')[0]
        write(self.plugin / '01_Book.json', '[]')
        write(self.plugin / '02_Misc.json', '[]')
        self.data = self.root / 'data'
        write(self.data / 'M.esm', 'master')
        write(self.root / '.gitignore', '/tmp/\n/data/\n')
        env = isolated_git_env()
        env['MW_DATA'] = str(self.data)
        patcher = patch.dict(os.environ, env, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.git('init', '-q')
        self.git('add', '-A')
        self.git('commit', '-q', '-m', 'init')
        self.commands = {'typecheck': [sys.executable, '-c',
                                       'print("typecheck: 0 kind mismatches")']}

    def git(self, *args: str) -> str:
        return subprocess.run(['git', *args], cwd=self.root, check=True, text=True,
                              capture_output=True).stdout

    def check(self) -> JsonObject:
        """`just check`: every check and the unit tests, into a new receipt."""
        self.runs = getattr(self, 'runs', 0) + 1
        out = checks.receipts(self.tree, 'core') / f'2026010{self.runs}'
        with contextlib.redirect_stdout(io.StringIO()):
            return checks.execute(self.tree, 'core', out, self.commands,
                                  [sys.executable, '-c', 'pass'])

    def hook(self) -> tuple[int, str]:
        err = io.StringIO()
        with layout.override(self.tree), \
                patch.object(checks, 'commands_for', lambda layer: self.commands), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            code = checks.main(['--staged'])
        return code, err.getvalue()

    def test_a_quick_receipt_of_the_staged_tree_is_refused(self) -> None:
        receipt = self.check()
        self.git('add', '-A')
        self.assertEqual(self.hook(), (0, ''))
        # The same receipt, its row marked as reused, as `just check-quick`
        # writes it: same tree, same outside inputs, refused.
        path = checks.receipts(self.tree, 'core') / '20260101' / 'receipt.json'
        receipt['checks'][0]['reused_from'] = '20251231'
        path.write_text(json.dumps(receipt))
        code, err = self.hook()
        self.assertEqual(code, 1)
        self.assertIn('reused 1 stored results (`just check-quick`); only a fresh '
                      '`just check` verifies a commit', err)

    def test_a_checked_tree_commits_once_staged(self) -> None:
        write(self.plugin / '01_Book.json', '[1]')
        receipt = self.check()
        self.assertTrue(receipt['passed'])
        self.assertIsNotNone(receipt['tree'])
        code, err = self.hook()   # checked, not yet staged
        self.assertEqual(code, 1)
        self.assertIn('01_Book.json', err)
        self.git('add', '-A')
        self.assertEqual(self.hook(), (0, ''))

    def test_a_file_changed_after_the_check_refuses(self) -> None:
        self.check()
        write(self.plugin / '01_Book.json', '[2]')
        self.git('add', '-A')
        code, err = self.hook()
        self.assertEqual(code, 1)
        self.assertIn('verified another tree', err)

    def test_partial_staging_refuses(self) -> None:
        write(self.plugin / '01_Book.json', '[1]')
        write(self.plugin / '02_Misc.json', '[1]')
        self.check()
        self.git('add', self.plugin.relative_to(self.root).as_posix() + '/01_Book.json')
        code, err = self.hook()
        self.assertEqual(code, 1)
        self.assertIn('the working tree differs from the index in', err)
        self.assertIn('02_Misc.json', err)

    def test_an_untracked_input_is_verified_and_must_be_staged(self) -> None:
        added = write(self.plugin / '03_Npc.json', '[]')
        self.check()
        self.assertIn('untracked files', self.hook()[1])
        self.git('add', added.relative_to(self.root).as_posix())
        self.assertEqual(self.hook(), (0, ''))

    def test_receipts_come_newest_first_whatever_their_names(self) -> None:
        # The run loop names a receipt after its run (tools/runs/run_loop.py).
        base = checks.receipts(self.tree, 'core')
        for n, name in enumerate(('zz-run', '20260101T000000Z')):
            write(base / name / 'receipt.json', '{}')
            os.utime(base / name / 'receipt.json', (1000 + n, 1000 + n))
        self.assertEqual([d.name for d, _r in checks.full_receipts(self.tree, 'core')],
                         ['20260101T000000Z', 'zz-run'])

    def test_a_changed_master_refuses(self) -> None:
        self.check()
        self.assertEqual(self.hook()[0], 0)
        write(self.data / 'M.esm', 'patched master')
        code, err = self.hook()
        self.assertEqual(code, 1)
        self.assertIn('outside inputs changed', err)
        self.assertIn('masters', err)


if __name__ == '__main__':
    unittest.main()
