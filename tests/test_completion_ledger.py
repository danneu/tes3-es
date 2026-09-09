"""Durable historical facts stay distinct from live validation and unit totals."""
import contextlib
import io
import json
from pathlib import Path
import shutil
from typing import Any
import unittest
from unittest.mock import patch

import test_run_coverage
import completion_ledger as ledger
import complete_run
import prepare_run
import run_state as rs


class LedgerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.fixture = test_run_coverage.CoverageTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.root = self.fixture.root

    def ready(self, name: str = 'trial') -> tuple[Path, Path]:
        fixture = self.fixture.fixture
        prepared = prepare_run.prepare(self.root, name, ['a:01:01', 'b:01:02'],
                                       fixture.plan.resolve(), fixture.brief.resolve(), fixture.aligned.resolve())
        return self.fixture.complete(prepared)

    def test_record_preserves_proof_and_exact_retry_after_source_changes(self) -> None:
        applied, checked = self.ready()
        before = {p: p.read_bytes() for p in (self.root / 'src').rglob('*') if p.is_file()}
        result = ledger.record(self.root, applied, checked, 'Three units')
        path = Path(result['path'])
        original = path.read_bytes()
        payload = result['record']['completion']
        self.assertEqual(payload['summary']['coverage']['unit_ids'], ['a-01', 'b-01', 'b-02'])
        self.assertEqual(payload['summary']['counts'], dict(accepted=3, corrected=0, disputed=0))
        self.assertTrue(payload['source_basis'])
        self.assertTrue(payload['summary']['evidence'])
        self.assertEqual(before, {p: p.read_bytes() for p in before})
        next(iter(before)).write_text('[]')
        with self.assertRaises(ValueError):
            complete_run.summarize(self.root, applied, checked, 'Three units')
        retried = ledger.record(self.root, applied, checked, 'Three units')
        self.assertEqual(retried['status'], 'previously_recorded')
        self.assertEqual(original, path.read_bytes())
        self.assertEqual(ledger.inspect(self.root)['plans'][0]['unit_count'], 3)

    def test_history_survives_removal_of_original_artifacts(self) -> None:
        applied, checked = self.ready()
        ledger.record(self.root, applied, checked, 'history')
        shutil.rmtree(self.root / 'tmp')
        shutil.rmtree(self.root / 'src')
        (self.root / 'plan.tsv').unlink()
        result = ledger.inspect(self.root)
        self.assertEqual(result['status'], 'historical')
        self.assertEqual(result['records'], 1)
        self.assertEqual(result['plans'][0]['unit_ids'], ['a-01', 'b-01', 'b-02'])

    def test_overlapping_runs_count_units_once_and_keep_both_records(self) -> None:
        applied, checked = self.ready()
        ledger.record(self.root, applied, checked, 'first')
        applied, checked = self.ready('second')
        ledger.record(self.root, applied, checked, 'second')
        result = ledger.inspect(self.root)
        self.assertEqual(result['records'], 2)
        self.assertEqual(len(result['plans']), 1)
        self.assertEqual(result['plans'][0]['unit_count'], 3)

    def test_changed_frozen_plan_has_separate_credit(self) -> None:
        applied, checked = self.ready()
        ledger.record(self.root, applied, checked, 'first')
        plan = self.root / 'plan.tsv'
        plan.write_text(plan.read_text().replace('--topic First\t4', '--topic First\t5'))
        applied, checked = self.ready('second')
        ledger.record(self.root, applied, checked, 'new plan')
        result = ledger.inspect(self.root)
        self.assertEqual(len(result['plans']), 2)
        self.assertEqual([p['unit_count'] for p in result['plans']], [3, 3])

    def test_conflicting_retry_preserves_record(self) -> None:
        applied, checked = self.ready()
        path = Path(ledger.record(self.root, applied, checked, 'scope')['path'])
        original = path.read_bytes()
        with self.assertRaisesRegex(ValueError, 'conflicting retry'):
            ledger.record(self.root, applied, checked, 'different scope')
        receipt = checked / 'receipt.json'
        receipt.write_bytes(receipt.read_bytes() + b' ')
        with self.assertRaisesRegex(ValueError, 'conflicting retry'):
            ledger.record(self.root, applied, checked, 'scope')
        self.assertEqual(path.read_bytes(), original)

    def test_stale_or_failed_validation_cannot_publish(self) -> None:
        applied, checked = self.ready()
        receipt = checked / 'receipt.json'
        original = receipt.read_bytes()
        failed = json.loads(original)
        failed['passed'] = False
        receipt.write_text(json.dumps(failed))
        with self.assertRaises(ValueError):
            ledger.record(self.root, applied, checked, 'failed')
        receipt.write_bytes(original)
        self.fixture.fixture.source.write_text('[]')
        with self.assertRaises(ValueError):
            ledger.record(self.root, applied, checked, 'stale')
        self.assertFalse(list(ledger.directory(self.root).glob('*.json')))

    def test_same_run_from_another_application_path_cannot_overwrite_history(self) -> None:
        applied, checked = self.ready()
        path = Path(ledger.record(self.root, applied, checked, 'scope')['path'])
        original = path.read_bytes()
        copy = applied.parent / 'copied-application'
        shutil.copytree(applied, copy)
        with self.assertRaises(FileExistsError):
            ledger.record(self.root, copy, checked, 'scope')
        self.assertEqual(path.read_bytes(), original)
        self.assertEqual(ledger.inspect(self.root)['records'], 1)

    def test_missing_application_cannot_publish(self) -> None:
        with self.assertRaises(OSError):
            ledger.record(self.root, self.root / 'missing', self.root / 'checks', 'missing')
        self.assertFalse(list(ledger.directory(self.root).glob('*.json')))

    def test_legacy_unbound_completion_cannot_publish(self) -> None:
        prepared = self.fixture.prepare()
        args = rs.read(prepared / 'workflow-args.json')
        del args['coverage'], args['preparation_version']
        (prepared / 'workflow-args.json').write_text(json.dumps(args))
        basis = rs.read(prepared / 'inputs.json')
        (prepared / 'inputs.json').write_text(json.dumps(
            {p: h for p, h in basis.items() if not p.startswith('tmp/runs/')}))
        applied, checked = self.fixture.complete(prepared)
        with self.assertRaisesRegex(ValueError, 'bound unit coverage'):
            ledger.record(self.root, applied, checked, 'legacy')
        self.assertFalse(list(ledger.directory(self.root).glob('*.json')))

    def test_corruption_fails_instead_of_silently_reducing_totals(self) -> None:
        applied, checked = self.ready()
        path = Path(ledger.record(self.root, applied, checked, 'scope')['path'])
        saved = json.loads(path.read_bytes())
        saved['completion']['summary']['coverage']['unit_ids'].pop()
        path.write_text(json.dumps(saved))
        with self.assertRaisesRegex(ValueError, 'corrupt'):
            ledger.inspect(self.root)

    def test_interrupted_publication_preserves_previous_records_and_retries(self) -> None:
        applied, checked = self.ready()
        first = Path(ledger.record(self.root, applied, checked, 'first')['path'])
        original = first.read_bytes()
        applied, checked = self.ready('second')
        with patch.object(ledger.os, 'link', side_effect=OSError('interrupted')):
            with self.assertRaises(OSError):
                ledger.record(self.root, applied, checked, 'second')
        self.assertEqual(first.read_bytes(), original)
        self.assertEqual(ledger.inspect(self.root)['records'], 1)
        self.assertEqual(list(ledger.directory(self.root).glob('*.tmp')), [])
        ledger.record(self.root, applied, checked, 'second')
        self.assertEqual(ledger.inspect(self.root)['records'], 2)

    def test_changed_source_after_summary_cannot_publish(self) -> None:
        applied, checked = self.ready()
        summarize = complete_run.summarize
        def changed(root: Path, app: Path, validation: Path, scope: str) -> dict[str, Any]:
            result = summarize(root, app, validation, scope)
            (root / 'spell-nofix.txt').write_text('changed')
            return result
        with patch.object(complete_run, 'summarize', side_effect=changed):
            with self.assertRaisesRegex(ValueError, 'changed before recording'):
                ledger.record(self.root, applied, checked, 'scope')
        self.assertFalse(list(ledger.directory(self.root).glob('*.json')))

    def test_cli_reports_history_and_refuses_shared_lock(self) -> None:
        applied, checked = self.ready()
        args = ['record', '--application', str(applied), '--checks', str(checked), '--scope', 'scope']
        with patch.object(ledger, 'ROOT', self.root), contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(ledger.main(args), 0)
            self.assertEqual(ledger.main(['status']), 0)
            with ledger.locked(self.root):
                self.assertEqual(ledger.main(args), 1)
                self.assertEqual(ledger.main(['status']), 1)


if __name__ == '__main__':
    unittest.main()
