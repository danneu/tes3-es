"""Progress projection preserves editorial history and identifies exact Git records."""
import contextlib
import io
import json
from pathlib import Path
import subprocess
from typing import Any
import unittest
from unittest.mock import patch

import test_completion_ledger
import completion_ledger as ledger
import progress_report as progress
import run_state as rs


class ProgressTests(unittest.TestCase):
    def setUp(self) -> None:
        self.fixture = test_completion_ledger.LedgerTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.root = self.fixture.root
        self.git('init', '-q')
        self.git('config', 'user.name', 'Test')
        self.git('config', 'user.email', 'test@example.invalid')
        self.git('add', 'STATUS.md')
        self.git('commit', '-qm', 'Editorial starting point')
        head = self.git('rev-parse', 'HEAD').strip()
        self.baseline = self.root / 'progress/pass6/baseline.json'
        self.baseline.parent.mkdir(parents=True)
        self.baseline.write_text(json.dumps(dict(version=1, kind='editorial_baseline', reason='Prior work.',
            plan=dict(path='plan.tsv', sha256=rs.digest((self.root / 'plan.tsv').read_bytes())),
            evidence=dict(commit=head, path='STATUS.md', sha256=rs.digest((self.root / 'STATUS.md').read_bytes())),
            completed_units=['a-01'], optional_units=['book-bk_reflections...'])))
        self.status = self.root / 'STATUS.md'
        self.prefix = '# Board\n\nKeep manual history.\n'
        self.suffix = '\n\n## Deferred\nKeep this exact text.\n'
        self.status.write_text(self.prefix + progress.START + '\nold report\n' + progress.END + self.suffix)

    def git(self, *args: str) -> str:
        return subprocess.check_output(['git', '-C', str(self.root), *args], text=True, stderr=subprocess.PIPE)

    def add_record(self) -> Path:
        applied, checked = self.fixture.ready()
        return Path(ledger.record(self.root, applied, checked, 'scope | with newline\ntext')['path'])

    def test_editorial_baseline_retains_credit_and_orders_required_before_optional(self) -> None:
        before = self.status.read_bytes()
        report = progress.run(self.root)
        self.assertEqual(report['completed_required'], 1)
        self.assertEqual(report['remaining'], ['b-01', 'b-02'])
        self.assertEqual(report['optional_remaining'], ['book-bk_reflections...'])
        self.assertEqual(report['next_unit'], 'b-01')
        self.assertEqual(before, self.status.read_bytes())

    def test_overlap_with_baseline_does_not_double_count_and_write_preserves_surroundings(self) -> None:
        self.add_record()
        result = progress.run(self.root, write=True)
        self.assertEqual(result['completed_required'], 3)
        self.assertEqual(result['remaining'], [])
        self.assertEqual(result['runs'][0]['units'], 3)
        text = self.status.read_text()
        self.assertTrue(text.startswith(self.prefix))
        self.assertTrue(text.endswith(self.suffix))
        self.assertIn('scope &#124; with newline text', text)
        self.assertIn('pending commit', text)
        before = self.status.read_bytes()
        with patch.object(progress, 'atomic_text', side_effect=AssertionError('unnecessary rewrite')):
            progress.run(self.root, write=True)
        self.assertEqual(before, self.status.read_bytes())

    def test_exact_commit_lookup_distinguishes_untracked_staged_and_committed(self) -> None:
        path = self.add_record()
        self.assertIsNone(progress.run(self.root)['runs'][0]['commit'])
        self.git('add', str(path.relative_to(self.root)))
        self.assertIsNone(progress.run(self.root)['runs'][0]['commit'])
        self.git('commit', '-qm', 'Save completion')
        commit = self.git('rev-parse', 'HEAD').strip()
        self.assertEqual(progress.run(self.root)['runs'][0]['commit'], commit)
        self.git('commit', '--allow-empty', '-qm', 'Later commit')
        self.assertEqual(progress.run(self.root)['runs'][0]['commit'], commit)
        # Valid JSON formatting changes are not the committed record bytes.
        path.write_bytes(path.read_bytes() + b' ')
        self.assertIsNone(progress.run(self.root)['runs'][0]['commit'])

    def test_missing_or_foreign_baseline_and_changed_plan_refuse(self) -> None:
        original = self.baseline.read_bytes()
        for field, value in [('completed_units', ['foreign']), ('optional_units', ['a-01', 'a-01'])]:
            baseline = json.loads(original)
            baseline[field] = value
            self.baseline.write_text(json.dumps(baseline))
            with self.assertRaises(ValueError):
                progress.run(self.root)
        self.baseline.write_bytes(original)
        plan = self.root / 'plan.tsv'
        plan.write_bytes(plan.read_bytes() + b'\n')
        with self.assertRaisesRegex(ValueError, 'plan differs'):
            progress.run(self.root)
        self.baseline.unlink()
        with self.assertRaises(OSError):
            progress.run(self.root)

    def test_unverifiable_baseline_history_refuses(self) -> None:
        baseline = json.loads(self.baseline.read_bytes())
        baseline['evidence']['sha256'] = '0' * 64
        self.baseline.write_text(json.dumps(baseline))
        with self.assertRaisesRegex(ValueError, 'historical evidence differs'):
            progress.run(self.root)

    def test_other_plan_ledger_and_foreign_rows_refuse(self) -> None:
        path = self.add_record()
        original = path.read_bytes()
        for change in ('hash', 'row'):
            record = json.loads(original)
            if change == 'hash':
                record['completion']['plan']['sha256'] = '0' * 64
            else:
                record['completion']['plan']['units'][0]['selector'] = '--topic Wrong'
            record['sha256'] = rs.digest(rs.encoded(record['completion']))
            path.write_text(json.dumps(record))
            with self.assertRaises(ValueError):
                progress.run(self.root)

    def test_missing_duplicate_or_reversed_markers_refuse_without_writes(self) -> None:
        for content in ('No markers', progress.END + progress.START,
                        progress.START + progress.START + progress.END):
            self.status.write_text(content)
            with self.assertRaises(ValueError):
                progress.run(self.root, write=True)
            self.assertEqual(self.status.read_text(), content)

    def test_status_or_baseline_drift_during_render_refuses(self) -> None:
        render = progress.render
        before = self.status.read_bytes()
        def change_status(result: dict[str, Any]) -> str:
            self.status.write_text('External edit')
            return render(result)
        with patch.object(progress, 'render', side_effect=change_status):
            with self.assertRaisesRegex(ValueError, 'changed before publication'):
                progress.run(self.root, write=True)
        self.assertEqual(self.status.read_text(), 'External edit')
        self.status.write_bytes(before)
        def change_baseline(result: dict[str, Any]) -> str:
            self.baseline.write_bytes(self.baseline.read_bytes() + b' ')
            return render(result)
        with patch.object(progress, 'render', side_effect=change_baseline):
            with self.assertRaisesRegex(ValueError, 'changed before publication'):
                progress.run(self.root, write=True)
        self.assertEqual(self.status.read_bytes(), before)

    def test_interrupted_publication_preserves_status_and_shared_lock_refuses(self) -> None:
        before = self.status.read_bytes()
        with patch('atomic.os.replace', side_effect=OSError('interrupted')):
            with self.assertRaises(OSError):
                progress.run(self.root, write=True)
        self.assertEqual(self.status.read_bytes(), before)
        with ledger.locked(self.root), self.assertRaises(OSError):
            progress.run(self.root, write=True)

    def test_cli_json_and_write(self) -> None:
        with patch.object(progress, 'ROOT', self.root), contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(progress.main(['--json']), 0)
            self.assertEqual(json.loads(output.getvalue())['next_unit'], 'b-01')
            self.assertEqual(progress.main(['--write']), 0)
        self.assertIn('Next required unit: b-01.', self.status.read_text())


if __name__ == '__main__':
    unittest.main()
