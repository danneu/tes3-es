"""Completion joins actual review/application state with check execution evidence."""
import contextlib
import io
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import test_apply_reviewed
import test_checks
import complete_run as completion
import checks
import apply_reviewed as ar
import run_state as rs


class CompletionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.fixture = test_apply_reviewed.ApplicationTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.check_fixture = test_checks.ChecksTests()
        self.check_fixture.setUp()
        self.addCleanup(self.check_fixture.doCleanups)
        self.root = self.fixture.root
        self.app = self.fixture.out
        self.validation = self.root / 'tmp/checks'
        self.commands = patch.object(checks, 'COMMANDS', self.check_fixture.commands())
        self.commands.start()
        self.addCleanup(self.commands.stop)

    def validate(self) -> None:
        with contextlib.redirect_stdout(io.StringIO()):
            checks.execute(self.root, self.validation)

    def ready(self) -> None:
        self.fixture.prepare()
        ar.apply(self.root, self.app)
        self.validate()

    def test_complete_snapshot_is_readonly_and_counts_targets_not_copies(self) -> None:
        self.ready()
        before = {p: p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        report = completion.summarize(self.root, self.app, self.validation, 'One | scope\nline')
        self.assertEqual((report['targets'], report['changed_fields'], report['changed_files']), (3, 3, 2))
        self.assertIn('One &#124; scope line', report['status_row_draft'])
        self.assertEqual(report['counts'], dict(accepted=3, corrected=0, disputed=0))
        self.assertFalse(rs.report(rs.load(self.fixture.state_path))['review_complete'])
        self.assertEqual(before, {p: p.read_bytes() for p in self.root.rglob('*') if p.is_file()})

    def test_checks_before_application_and_partial_application_cannot_complete(self) -> None:
        plan = self.fixture.prepare()
        self.validate()
        with self.assertRaisesRegex(ValueError, 'application is not complete'):
            completion.summarize(self.root, self.app, self.validation, 'scope')
        row = plan['files'][0]
        (self.root / row['path']).write_bytes((self.app / row['after_snapshot']).read_bytes())
        with self.assertRaisesRegex(ValueError, 'application is not complete'):
            completion.summarize(self.root, self.app, self.validation, 'scope')
        ar.apply(self.root, self.app)
        with self.assertRaisesRegex(ValueError, 'checks are not current'):
            completion.summarize(self.root, self.app, self.validation, 'scope')

    def test_missing_failed_or_foreign_checks_refuse(self) -> None:
        self.ready()
        path = self.validation / 'receipt.json'
        original = rs.read(path)
        for changes in ({'passed': False}, {'root': '/another/checkout'}, {'checks': []}):
            checks.save(path, dict(original, **changes))
            with self.assertRaises(ValueError):
                completion.summarize(self.root, self.app, self.validation, 'scope')
        path.unlink()
        with self.assertRaises(OSError):
            completion.summarize(self.root, self.app, self.validation, 'scope')

    def test_changed_source_rules_review_snapshots_and_logs_refuse(self) -> None:
        self.ready()
        paths = [self.fixture.a, self.root / 'spell-nofix.txt', self.root / 'tmp/verifier.json',
                 self.app / '0000.after.json', self.validation / 'lint.stdout.log', self.app / 'plan.json']
        for path in paths:
            with self.subTest(path=path):
                original = path.read_bytes()
                path.write_bytes(original + b' ')
                with self.assertRaises(ValueError):
                    completion.summarize(self.root, self.app, self.validation, 'scope')
                path.write_bytes(original)

    def test_missing_log_inventory_or_forged_metrics_refuse(self) -> None:
        self.ready()
        path = self.validation / 'receipt.json'
        original = path.read_bytes()
        for changes in ({'logs': {}}, {'metrics': {'name_issues': 999}}):
            receipt = rs.read(path)
            receipt['checks'][0].update(changes)
            checks.save(path, receipt)
            with self.assertRaises(ValueError):
                completion.summarize(self.root, self.app, self.validation, 'scope')
            path.write_bytes(original)

    def test_noop_review_completes_with_zero_changes(self) -> None:
        self.fixture.texts = [x['es'] for x in self.fixture.items]
        self.ready()
        result = completion.summarize(self.root, self.app, self.validation, 'noop')
        self.assertEqual((result['changed_fields'], result['changed_files']), (0, 0))

    def test_resolved_dispute_keeps_original_review_counts(self) -> None:
        decision = dict(type='Book', id='book', field='text', es_new=self.fixture.texts[-1],
                        reason='Full book settles the reading.', evidence=['Full English book'],
                        owner_required=False)
        self.fixture.prepare(decisions=[decision], disputed=[{'id': 'book', 'reason': 'Check context'}])
        ar.apply(self.root, self.app)
        self.validate()
        result = completion.summarize(self.root, self.app, self.validation, 'resolved')
        self.assertEqual(result['counts'], dict(accepted=2, corrected=0, disputed=1))
        self.assertEqual(result['unresolved_decisions'], 0)

    def test_evidence_changed_during_inspection_refuses(self) -> None:
        self.ready()
        inspect = checks.inspect
        def changed(root: Path, out: Path) -> dict[str, object]:
            result = inspect(root, out)
            with (self.app / 'receipt.json').open('a') as stream:
                stream.write(' ')
            return result
        with patch.object(checks, 'inspect', side_effect=changed), self.assertRaisesRegex(ValueError, 'changed during'):
            completion.summarize(self.root, self.app, self.validation, 'scope')

    def test_cli_prints_draft_and_rejects_shared_lock(self) -> None:
        import fcntl
        self.ready()
        output = io.StringIO()
        args = ['complete-run', '--application', str(self.app), '--checks', str(self.validation), '--scope', 'trial']
        with patch.object(completion, 'ROOT', self.root), patch.object(sys, 'argv', args), \
                contextlib.redirect_stdout(output), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(completion.main(), 0)
            self.assertIn('pending commit', output.getvalue())
            with (self.root / 'tmp/pass6-checks.lock').open('a') as lock:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                self.assertEqual(completion.main(), 1)


if __name__ == '__main__':
    unittest.main()
