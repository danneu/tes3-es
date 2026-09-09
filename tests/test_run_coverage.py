"""Frozen-unit credit follows the actual extraction and completed review."""
import contextlib
import io
import json
from pathlib import Path
import sys
from typing import Any
import unittest
from unittest.mock import patch

import test_prepare_run
import test_checks
import prepare_run
import run_state as rs
import run_coverage as coverage
import apply_reviewed as application
import checks
import complete_run


class CoverageTests(unittest.TestCase):
    def setUp(self) -> None:
        self.fixture = test_prepare_run.PreparationTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.root: Path = self.fixture.root.resolve()
        self.validation = test_checks.ChecksTests()
        self.validation.setUp()
        self.addCleanup(self.validation.doCleanups)
        commands = patch.object(checks, 'COMMANDS', self.validation.commands())
        commands.start()
        self.addCleanup(commands.stop)

    def prepare(self, companion: bool = False) -> Path:
        manifest: Path | None = None
        if companion:
            self.fixture.records.append({'type': 'Book', 'id': 'extra-book', 'text': 'Libro.'})
            self.fixture.save_source()
            manifest = self.root / 'companions.json'
            manifest.write_text(json.dumps([dict(type='Book', id='extra-book', field='text',
                                                 reason='Related passage.')]))
        return prepare_run.prepare(self.root, 'trial', ['a:01:01', 'b:01:02'],
                                   self.fixture.plan.resolve(), self.fixture.brief.resolve(),
                                   self.fixture.aligned.resolve(), manifest)

    def state(self, prepared: Path) -> tuple[Path, dict[str, Any]]:
        state_path = prepared / 'state.json'
        args: list[str] = ['run-state', '--state', str(state_path), 'init', '--prepared',
                           str(prepared), '--run-id', 'trial']
        with patch.object(rs, 'ROOT', self.root), patch.object(sys, 'argv', args), \
                contextlib.redirect_stdout(io.StringIO()):
            rs.main()
        return state_path, rs.load(state_path)

    def reviewed(self, prepared: Path) -> Path:
        state_path, state = self.state(prepared)
        for index, chunk in enumerate(state['chunks'].values()):
            output = prepared / f'review-{index}.json'
            output.write_text(json.dumps([dict(item, es_new=item['es']) for item in chunk['data']]))
            spec: dict[str, Any] = dict(run=state['identity'], role='writer', origin='test writer',
                chunk=chunk['path'], input_sha256=chunk['sha256'], output=str(output),
                output_sha256=checks.sha(output))
            parent = rs.register(state, spec)
            spec.update(role='verifier', origin='test independent verifier', parent=parent,
                        input_sha256=checks.sha(output),
                        report=dict(accepted=len(chunk['data']), corrected=[], disputed=[]))
            rs.register(state, spec)
        state_path.write_text(json.dumps(state))
        return state_path

    def complete(self, prepared: Path) -> tuple[Path, Path]:
        state_path = self.reviewed(prepared)
        applied, validated = prepared / 'application', prepared / 'checks'
        application.prepare(self.root, state_path, applied)
        application.apply(self.root, applied)
        with contextlib.redirect_stdout(io.StringIO()):
            checks.execute(self.root, validated)
        return applied, validated

    def test_overlaps_reused_ids_empty_unit_and_companion_complete_without_extra_credit(self) -> None:
        prepared = self.prepare(companion=True)
        applied, validated = self.complete(prepared)
        before = {p: p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        result = complete_run.summarize(self.root, applied, validated, 'fixture')
        covered = result['coverage']
        self.assertEqual(covered['unit_ids'], ['a-01', 'b-01', 'b-02'])
        self.assertEqual([unit['targets'] for unit in covered['units']], [3, 2, 0])
        self.assertEqual(covered['unit_targets'], 3)
        self.assertEqual(covered['added_companion_targets'], 1)
        self.assertEqual(result['targets'], 4)
        self.assertEqual(result['changed_fields'], 0)
        self.assertIn('| 3 | 4 | 0 | 0 |', result['status_row_draft'])
        self.assertEqual(before, {p: p.read_bytes() for p in self.root.rglob('*') if p.is_file()})

    def test_changed_bound_artifacts_refuse_completion(self) -> None:
        prepared = self.prepare(companion=True)
        applied, validated = self.complete(prepared)
        document = rs.read(prepared / 'coverage.json')
        paths = [prepared / 'coverage.json', self.fixture.plan, self.root / 'companions.json',
                 Path(document['units'][0]['extraction']['path']),
                 Path(document['companions']['extraction']['path'])]
        for path in paths:
            with self.subTest(path=path):
                original = path.read_bytes()
                path.write_bytes(original + b' ')
                with self.assertRaises(ValueError):
                    complete_run.summarize(self.root, applied, validated, 'fixture')
                path.write_bytes(original)
        (prepared / 'coverage.json').unlink()
        with self.assertRaises((OSError, ValueError)):
            complete_run.summarize(self.root, applied, validated, 'fixture')

    def test_foreign_rows_missing_or_duplicate_membership_refuse(self) -> None:
        prepared = self.prepare()
        document = rs.read(prepared / 'coverage.json')
        args = rs.read(prepared / 'workflow-args.json')
        reviewed = [coverage.target(item) for p in args['chunks'] for item in rs.read(self.root / p)]
        self.assertTrue(coverage.inspect(self.root, coverage.ref(prepared / 'coverage.json'), reviewed)['available'])
        for kind in ('foreign', 'missing', 'duplicate', 'extra-reviewed', 'duplicate-reviewed'):
            with self.subTest(kind=kind):
                modified = json.loads(json.dumps(document))
                targets = list(reviewed)
                if kind == 'foreign':
                    modified['units'][0]['row']['selector'] = '--topic Foreign'
                elif kind == 'missing':
                    modified['units'][0]['targets'].pop()
                elif kind == 'duplicate':
                    modified['units'].append(modified['units'][0])
                elif kind == 'extra-reviewed':
                    targets.append(('core', 'Book', 'foreign', 'text', ''))
                else:
                    targets.append(targets[0])
                (prepared / 'coverage.json').write_text(json.dumps(modified))
                with self.assertRaises(ValueError):
                    coverage.inspect(self.root, coverage.ref(prepared / 'coverage.json'), targets)

    def test_missing_or_unbound_coverage_cannot_initialize(self) -> None:
        prepared = self.prepare()
        args = rs.read(prepared / 'workflow-args.json')
        basis = rs.read(prepared / 'inputs.json')
        del basis[args['coverage']]
        with self.assertRaisesRegex(ValueError, 'not bound'):
            rs.initialize(self.root, 'trial', args['chunks'], args['brief'], basis, coverage=args['coverage'])
        (prepared / 'coverage.json').unlink()
        with self.assertRaises(OSError):
            rs.initialize(self.root, 'trial', args['chunks'], args['brief'], basis, coverage=args['coverage'])

    def test_legacy_completion_does_not_invent_coverage(self) -> None:
        prepared = self.prepare()
        # Model a genuine older preparation: no coverage marker or artifacts.
        args = rs.read(prepared / 'workflow-args.json')
        del args['coverage'], args['preparation_version']
        (prepared / 'workflow-args.json').write_text(json.dumps(args))
        basis = rs.read(prepared / 'inputs.json')
        basis = {p: h for p, h in basis.items() if not p.startswith('tmp/runs/')}
        (prepared / 'inputs.json').write_text(json.dumps(basis))
        applied, validated = self.complete(prepared)
        result = complete_run.summarize(self.root, applied, validated, 'legacy')
        self.assertFalse(result['coverage']['available'])
        self.assertIn('checks pass |  |', result['status_row_draft'])

    def test_plan_change_between_first_selection_and_capture_uses_captured_rows(self) -> None:
        select = prepare_run.select_units
        calls = 0
        def changing(plan: Path, ranges: list[str]) -> list[dict[str, str]]:
            nonlocal calls
            rows = select(plan, ranges)
            calls += 1
            if calls == 1:
                plan.write_text(plan.read_text().replace('--topic First', '--topic Empty'))
            return rows
        with patch.object(prepare_run, 'select_units', side_effect=changing):
            prepared = self.prepare()
        document = rs.read(prepared / 'coverage.json')
        self.assertEqual(document['units'][0]['row']['selector'], '--topic Empty')
        self.assertEqual(document['units'][0]['targets'], [])
        self.state(prepared)

    def test_plan_change_after_capture_cannot_publish_readiness(self) -> None:
        select = prepare_run.select_units
        calls = 0
        def changing(plan: Path, ranges: list[str]) -> list[dict[str, str]]:
            nonlocal calls
            rows = select(plan, ranges)
            calls += 1
            if calls == 2:
                plan.write_text(plan.read_text().replace('--topic First', '--topic Empty'))
            return rows
        with patch.object(prepare_run, 'select_units', side_effect=changing):
            with self.assertRaises(ValueError):
                self.prepare()
        self.assertFalse((self.root / 'tmp/runs/trial/workflow-args.json').exists())

    def test_changed_coverage_invalidates_review_before_application(self) -> None:
        prepared = self.prepare()
        state_path = self.reviewed(prepared)
        state = rs.load(state_path)
        self.assertTrue(rs.report(state)['review_complete'])
        (prepared / 'coverage.json').write_text('{}')
        self.assertFalse(rs.report(state)['review_complete'])
        with self.assertRaises(ValueError):
            application.prepare(self.root, state_path, prepared / 'application')
        self.assertFalse((prepared / 'application').exists())

    def test_new_preparation_cannot_silently_omit_required_coverage(self) -> None:
        prepared = self.prepare()
        args = rs.read(prepared / 'workflow-args.json')
        del args['coverage']
        (prepared / 'workflow-args.json').write_text(json.dumps(args))
        with self.assertRaises((ValueError, SystemExit)), contextlib.redirect_stderr(io.StringIO()):
            self.state(prepared)
        self.assertFalse((prepared / 'state.json').exists())


if __name__ == '__main__':
    unittest.main()
