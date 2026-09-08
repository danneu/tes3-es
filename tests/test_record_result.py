"""Behavioral coverage for direct writer/verifier result registration."""
from contextlib import redirect_stderr
import copy
import io
import json
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
from typing import Any
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts/pass6'))
import record_result as rr
import run_state as rs

JsonObject = dict[str, Any]


class RecordResultTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        (self.root / 'src').mkdir()
        self.items: list[JsonObject] = [
            dict(type='DialogueInfo', id='shared', field='text', es='Antes',
                 meta=dict(topic=topic, scope='core')) for topic in ('First', 'Second')]
        self.chunk = self.write('input with spaces.json', self.items)
        self.other = self.write('other.json', [dict(self.items[0], id='other')])
        self.source = self.write('src/source.json', self.items)
        self.brief = self.root / 'brief.md'
        self.brief.write_text('Read the complete quest.')
        self.state: JsonObject = self.initialize()
        self.output = self.write('writer result.json', [dict(row, es_new='Nuevo') for row in self.items])
        self.review = self.write('review result.json', json.loads(self.output.read_text()))
        self.report = self.write('review report.json', dict(accepted=2, corrected=[], disputed=[]))

    def write(self, name: str, data: Any) -> Path:
        path = self.root / name
        path.write_text(json.dumps(data))
        return path

    def initialize(self, historical: bool = False) -> JsonObject:
        basis: dict[str, str] = {str(path): rs.digest(path.read_bytes())
                                for path in (self.source, self.brief)}
        return rs.initialize(self.root, 'trial', [str(self.chunk), str(self.other)],
                             str(self.brief), basis, historical)

    def spec(self, **changes: Any) -> JsonObject:
        args: JsonObject = dict(chunk=self.chunk, role='writer', output=self.output,
                                origin='direct Codex', evidence=['Full quest and NPC context'])
        args.update(changes)
        return rr.build_spec(self.state, **args)

    def writer(self) -> str:
        return rs.register(self.state, self.spec())

    def verifier(self, parent: str, **changes: Any) -> JsonObject:
        args: JsonObject = dict(role='verifier', output=self.review, parent=parent,
                                report_path=self.report)
        args.update(changes)
        return self.spec(**args)

    def test_writer_binds_saved_input_and_current_output_without_mutation(self) -> None:
        before = copy.deepcopy(self.state)
        spec = self.spec()
        self.assertEqual(self.state, before)
        self.assertEqual(spec['run'], self.state['identity'])
        self.assertEqual(spec['input_sha256'], rs.digest(self.chunk.read_bytes()))
        self.assertEqual(spec['output_sha256'], rs.digest(self.output.read_bytes()))
        self.assertEqual(spec['origin'], 'direct Codex')
        self.assertEqual(spec['evidence'], ['Full quest and NPC context'])
        first = rs.register(self.state, spec)
        self.assertEqual(rs.register(self.state, self.spec()), first)
        self.assertEqual(len(self.state['events']), 1)

    def test_verifier_binds_explicit_writer_and_preserves_report(self) -> None:
        writer = self.writer()
        spec = self.verifier(writer)
        self.assertEqual(spec['parent'], writer)
        self.assertEqual(spec['input_sha256'], rs.digest(self.output.read_bytes()))
        self.assertEqual(spec['output_sha256'], rs.digest(self.review.read_bytes()))
        self.assertEqual(spec['report'], json.loads(self.report.read_text()))
        rs.register(self.state, spec)
        first = rs.report(self.state)['chunks'][0]
        self.assertEqual(first['counts'], dict(accepted=2, corrected=0, disputed=0))

    def test_blank_origin_or_evidence_and_unsupported_role_are_refused(self) -> None:
        cases: list[JsonObject] = [dict(origin=' '), dict(evidence=[]), dict(evidence=['']),
                                  dict(evidence=['valid', '  ']), dict(role='amendment')]
        for changes in cases:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.spec(**changes)

    def test_writer_rejects_verifier_arguments(self) -> None:
        for changes in (dict(parent='unknown'), dict(report_path=self.report)):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.spec(**changes)

    def test_verifier_requires_report_and_explicit_same_chunk_writer(self) -> None:
        writer = self.writer()
        other_output = self.write('other writer.json', [dict(self.items[0], id='other', es_new='Otro')])
        foreign_writer = rs.register(self.state, self.spec(chunk=self.other, output=other_output))
        review = rs.register(self.state, self.verifier(writer))
        cases: list[JsonObject] = [dict(parent=None), dict(parent='missing'),
                                  dict(parent=foreign_writer), dict(parent=review), dict(report_path=None)]
        for changes in cases:
            args: JsonObject = dict(parent=writer)
            args.update(changes)
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.verifier(**args)

    def test_superseded_writer_cannot_receive_a_new_verifier(self) -> None:
        writer = self.writer()
        replacement = self.spec(evidence=['A replacement attempt'])
        replacement['supersedes'] = [writer]
        chosen = rs.register(self.state, replacement)
        with self.assertRaises(ValueError):
            self.verifier(writer)
        rs.register(self.state, self.verifier(chosen))

    def test_changed_parent_output_is_refused(self) -> None:
        writer = self.writer()
        self.output.write_text('[]')
        with self.assertRaises(ValueError):
            self.verifier(writer)

    def test_changed_unreviewed_writer_cannot_be_hidden_by_new_result(self) -> None:
        self.writer()
        self.output.write_text('[]')
        replacement = self.write('replacement.json', [dict(row, es_new='Otro') for row in self.items])
        with self.assertRaises(ValueError):
            self.spec(output=replacement)

    def test_historical_and_foreign_chunk_are_refused(self) -> None:
        with self.assertRaises(ValueError):
            self.spec(chunk=self.write('foreign.json', self.items))
        self.state = self.initialize(historical=True)
        with self.assertRaises(ValueError):
            self.spec()

    def test_preparation_drift_is_refused_without_mutating_state(self) -> None:
        for path in (self.source, self.brief, self.chunk):
            original = path.read_bytes()
            before = copy.deepcopy(self.state)
            path.write_text('[]')
            with self.subTest(path=path), self.assertRaises(ValueError):
                self.spec()
            self.assertEqual(self.state, before)
            path.write_bytes(original)
        self.write('src/added.json', [])
        with self.assertRaises(ValueError):
            self.spec()

    def test_registration_still_rejects_unreported_changes_and_bad_membership(self) -> None:
        writer = self.writer()
        before = copy.deepcopy(self.state)
        self.review.write_text(json.dumps([dict(row, es_new='Changed') for row in self.items]))
        with self.assertRaises(ValueError):
            rs.register(self.state, self.verifier(writer))
        self.assertEqual(self.state, before)
        self.output.write_text(json.dumps([dict(self.items[0], es_new='Missing another target')]))
        with self.assertRaises(ValueError):
            rs.register(self.state, self.spec())
        self.assertEqual(self.state, before)

    def test_source_drift_during_output_read_prevents_cli_publication(self) -> None:
        state_path = self.root / 'state.json'
        rs.save(state_path, self.state)
        saved = state_path.read_bytes()
        read_bytes = Path.read_bytes

        def read_with_source_edit(path: Path) -> bytes:
            contents = read_bytes(path)
            if path.resolve() == self.output.resolve():
                self.source.write_text('[]')
            return contents

        argv: list[str] = [str(Path(rs.__file__)), '--state', str(state_path), 'record',
                           '--role', 'writer', '--chunk', str(self.chunk),
                           '--output', str(self.output), '--origin', 'direct Codex',
                           '--evidence', 'Complete quest']
        with patch.object(sys, 'argv', argv), patch.object(Path, 'read_bytes', read_with_source_edit):
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as failure:
                rs.main()
        self.assertNotEqual(failure.exception.code, 0)
        self.assertEqual(self.source.read_text(), '[]')
        self.assertEqual(state_path.read_bytes(), saved)

    def test_explicit_verifier_parent_does_not_resolve_conflicting_writers(self) -> None:
        first = self.writer()
        second = rs.register(self.state, self.spec(evidence=['Independent second attempt']))
        self.assertNotEqual(first, second)
        rs.register(self.state, self.verifier(first))
        status = rs.report(self.state)
        self.assertFalse(status['review_complete'])
        self.assertEqual(len(self.state['events']), 3)
        self.assertTrue(all(not event['supersedes'] for event in self.state['events']))
        self.assertTrue(any('conflict' in blocker for blocker in status['chunks'][0]['blockers']))

    @unittest.skipUnless(shutil.which('just'), 'just is required for recipe integration')
    def test_just_recipe_preserves_literal_origin_and_evidence(self) -> None:
        repo = Path(__file__).resolve().parents[1]
        state_path = self.root / 'state with spaces.json'
        rs.save(state_path, self.state)
        origin = "Codex writer's result; direct review"
        evidence: list[str] = ["NPC's full context; complete quest", 'English record 12; journal 5']
        result = subprocess.run(
            ['just', '--justfile', str(repo / 'justfile'), 'run-state',
             '--state', str(state_path), 'record', '--role', 'writer',
             '--chunk', str(self.chunk), '--output', str(self.output), '--origin', origin,
             '--evidence', evidence[0], '--evidence', evidence[1]],
            cwd=repo, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        events: list[JsonObject] = rs.load(state_path)['events']
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]['origin'], origin)
        self.assertEqual(events[0]['evidence'], evidence)

    def test_cli_handoff_retry_and_failed_registration_preserve_state(self) -> None:
        state_path = self.root / 'state.json'
        rs.save(state_path, self.state)
        command: list[str] = [sys.executable, str(Path(rs.__file__)), '--state', str(state_path),
                              'record', '--chunk', self.chunk.name, '--origin', 'direct Codex',
                              '--evidence', 'Complete quest', '--evidence', 'NPC dialogue']
        writer_args: list[str] = ['--role', 'writer', '--output', self.output.name]
        writer = subprocess.run(command + writer_args, capture_output=True, text=True)
        self.assertEqual(writer.returncode, 0, writer.stderr)
        saved = state_path.read_bytes()
        retry = subprocess.run(command + writer_args, capture_output=True, text=True)
        self.assertEqual(retry.returncode, 0, retry.stderr)
        self.assertEqual(retry.stdout, writer.stdout)
        self.assertEqual(state_path.read_bytes(), saved)
        parent = rs.load(state_path)['events'][0]['id']
        verifier_args: list[str] = ['--role', 'verifier', '--output', self.review.name,
                                    '--parent', parent, '--report', self.report.name]
        verifier = subprocess.run(command + verifier_args, capture_output=True, text=True)
        self.assertEqual(verifier.returncode, 0, verifier.stderr)
        self.assertEqual(len(rs.load(state_path)['events']), 2)
        saved = state_path.read_bytes()
        verifier_retry = subprocess.run(command + verifier_args, capture_output=True, text=True)
        self.assertEqual(verifier_retry.returncode, 0, verifier_retry.stderr)
        self.assertEqual(verifier_retry.stdout, verifier.stdout)
        self.assertEqual(state_path.read_bytes(), saved)
        self.report.write_text(json.dumps(dict(accepted=2, corrected='invalid', disputed=[])))
        invalid = subprocess.run(command + verifier_args, capture_output=True, text=True)
        self.assertNotEqual(invalid.returncode, 0)
        self.assertEqual(state_path.read_bytes(), saved)


if __name__ == '__main__':
    unittest.main()
