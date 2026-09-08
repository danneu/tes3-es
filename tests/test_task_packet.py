"""Behavioral coverage for explicit, read-only writer/verifier task packets."""

import json
from pathlib import Path
import subprocess
import sys
from typing import Any
import unittest
from unittest.mock import patch

import test_next_action as fixtures

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts/pass6'))
import next_action as na
import run_state as rs
import task_packet as tp

JsonObject = dict[str, Any]


class TaskPacketTests(unittest.TestCase):
    def setUp(self) -> None:
        self.fixture = fixtures.NextActionTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)

    def packet(self, index: int = 0, relative: bool = False) -> JsonObject:
        fixture = self.fixture
        rs.save(fixture.state_path, fixture.state)
        chunk = Path(fixture.chunks[index].name) if relative else fixture.chunks[index]
        return tp.inspect(fixture.state_path, chunk)

    def command(self, chunk: Path, as_json: bool = True,
                state_path: Path | None = None) -> list[str]:
        arguments: list[str] = [sys.executable, '-B', str(Path(rs.__file__)), '--state',
                                str(state_path or self.fixture.state_path), 'task',
                                '--chunk', str(chunk)]
        if as_json:
            arguments.append('--json')
        return arguments

    def assert_ref(self, actual: JsonObject, path: Path) -> None:
        self.assertEqual(actual, dict(path=str(path), sha256=rs.digest(path.read_bytes())))

    def test_writer_packet_binds_selected_original_brief_and_state(self) -> None:
        fixture = self.fixture
        packet = self.packet(1)
        self.assertEqual(packet['version'], 1)
        self.assertEqual(packet['run_id'], fixture.state['run_id'])
        self.assertEqual(packet['identity'], fixture.state['identity'])
        self.assertEqual(packet['root'], str(fixture.root))
        self.assertEqual(packet['role'], 'writer')
        self.assertIsNone(packet['parent'])
        self.assertEqual(packet['items'], 1)
        self.assert_ref(packet['state'], fixture.state_path)
        self.assert_ref(packet['chunk'], fixture.chunks[1])
        self.assert_ref(packet['input'], fixture.chunks[1])
        self.assert_ref(packet['brief'], fixture.brief)
        for binding in ('state', 'chunk', 'input', 'brief'):
            self.assertIn(packet[binding]['path'], packet['prompt'])
            self.assertIn(packet[binding]['sha256'], packet['prompt'])
        self.assertNotIn(str(fixture.chunks[0]), packet['prompt'])

    def test_verifier_packet_binds_exact_current_writer_and_original(self) -> None:
        fixture = self.fixture
        old = fixture.register(0)
        current = fixture.register(0, supersedes=[old])
        Path(fixture.event(old)['output']['path']).unlink()
        packet = self.packet()
        self.assertEqual(packet['role'], 'verifier')
        self.assertEqual(packet['parent'], current)
        self.assert_ref(packet['input'], Path(fixture.event(current)['output']['path']))
        self.assert_ref(packet['chunk'], fixture.chunks[0])
        self.assertIn(current, packet['prompt'])
        self.assertNotIn(old, packet['prompt'])

    def test_relative_chunk_is_resolved_from_saved_root(self) -> None:
        absolute = self.packet(2)
        self.assertEqual(self.packet(2, relative=True), absolute)

    def test_handoff_results_register_reused_ids_with_distinct_topics(self) -> None:
        fixture = self.fixture
        items: list[JsonObject] = [dict(fixture.items[0], meta=dict(topic=topic, scope='core'))
                                   for topic in ('First', 'Second')]
        fixture.write(fixture.chunks[0].name, items)
        fixture.state = rs.initialize(fixture.root, 'topics', [str(fixture.chunks[0])],
                                      str(fixture.brief), fixture.state['basis'])
        writer_task = self.packet()
        output = fixture.write('writer.json', [dict(item, es_new='Nuevo') for item in items])
        writer = fixture.register(0, output=str(output),
                                  output_sha256=rs.digest(output.read_bytes()))
        verifier_task = self.packet()
        self.assertEqual(verifier_task['parent'], writer)
        self.assertEqual(verifier_task['chunk'], writer_task['input'])
        reviewed = fixture.write('verified.json', [dict(items[0], es_new='Corregido'),
                                                   dict(items[1], es_new='Nuevo')])
        corrected: JsonObject = dict(scope='core', type='DialogueInfo', id=items[0]['id'],
                                      field='text', topic='First', reason='English First settles this.')
        disputed: JsonObject = dict(corrected, topic='Second', reason='Unresolved context in Second.',
                                     es_writer='Nuevo', es_verifier='Alternativa')
        fixture.register(0, 'verifier', verifier_task['parent'], output=str(reviewed),
                         output_sha256=rs.digest(reviewed.read_bytes()),
                         report=dict(accepted=0, corrected=[corrected], disputed=[disputed]))
        row = fixture.row(0)
        self.assertEqual(row['action'], 'resolve')
        self.assertEqual([item['topic'] for item in row['decisions']], ['second'])

    def test_each_role_requires_full_research_and_preserves_artifact_boundaries(self) -> None:
        for role in ('writer', 'verifier'):
            if role == 'verifier':
                self.fixture.register(0)
            packet = self.packet()
            prompt: str = packet['prompt'].lower()
            with self.subTest(role=role):
                # These are task obligations, not a snapshot of presentation or wording.
                for instruction in ('guidelines.md', 'just ctx', 'just term',
                                    'quest', 'journal', 'dialogue', 'book',
                                    'english', 'record', 'unresolved context',
                                    'es_new', 'src/'):
                    self.assertIn(instruction, prompt)
                self.assertIn('--dry-run', prompt)
        self.assertIn('independent', prompt)
        for report_field in ('accepted', 'corrected', 'disputed', 'reason', 'topic'):
            self.assertIn(report_field, prompt)

    def test_other_chunk_conflict_does_not_prevent_explicit_available_work(self) -> None:
        self.fixture.register(0)
        self.fixture.register(0)
        self.assertEqual(self.packet(1)['role'], 'writer')
        with self.assertRaises(ValueError):
            self.packet(0)

    def test_ready_and_unresolved_dispute_are_not_verifier_tasks(self) -> None:
        fixture = self.fixture
        fixture.register(0, 'verifier', fixture.register(0))
        disputed: JsonObject = dict(fixture.items[1], reason='Two readings remain after research.')
        fixture.register(1, 'verifier', fixture.register(1),
                         report=dict(accepted=0, corrected=[], disputed=[disputed]))
        for index in (0, 1):
            with self.subTest(index=index), self.assertRaises(ValueError):
                self.packet(index)

    def test_unknown_chunk_is_refused_even_when_content_matches(self) -> None:
        fixture = self.fixture
        duplicate = fixture.write('different path.json', [fixture.items[0]])
        rs.save(fixture.state_path, fixture.state)
        with self.assertRaises(ValueError):
            tp.inspect(fixture.state_path, duplicate)

    def test_stale_source_brief_other_chunk_or_writer_prevents_task_generation(self) -> None:
        fixture = self.fixture
        writer = fixture.register(2)
        paths: list[Path] = [fixture.source, fixture.brief, fixture.chunks[2],
                             Path(fixture.event(writer)['output']['path'])]
        for path in paths:
            original = path.read_bytes()
            path.write_text('[]')
            try:
                with self.subTest(path=path), self.assertRaises(ValueError):
                    self.packet(0)
            finally:
                path.write_bytes(original)

    def test_historical_state_or_active_result_cannot_launch_new_work(self) -> None:
        fixture = self.fixture
        fixture.state = rs.initialize(fixture.root, 'history', [str(p) for p in fixture.chunks],
                                       str(fixture.brief), fixture.state['basis'], historical=True)
        with self.assertRaises(ValueError):
            self.packet()
        fixture.register(1, historical=True, evidence=['Legacy result'])
        fixture.state['historical'] = False
        with self.assertRaises(ValueError):
            self.packet()

    def test_cli_json_and_human_are_deterministic_without_writes_or_reservations(self) -> None:
        fixture = self.fixture
        fixture.register(0)
        expected = self.packet()
        before = fixture.snapshot()
        results: list[str] = []
        for as_json in (True, True, False):
            result = subprocess.run(self.command(fixture.chunks[0], as_json),
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            if as_json:
                self.assertEqual(json.loads(result.stdout), expected)
                results.append(result.stdout)
            else:
                self.assertEqual(result.stdout.strip(), tp.render(expected).strip())
                self.assertIn(expected['parent'], result.stdout)
        self.assertEqual(results[0], results[1])
        self.assertEqual(fixture.snapshot(), before)

    def test_cli_refusals_do_not_create_files_or_state_locks(self) -> None:
        fixture = self.fixture
        fixture.register(0, 'verifier', fixture.register(0))
        rs.save(fixture.state_path, fixture.state)
        before = fixture.snapshot()
        result = subprocess.run(self.command(fixture.chunks[0]), capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(result.stdout.strip())
        self.assertEqual(fixture.snapshot(), before)
        absent = fixture.root / 'absent' / 'state.json'
        result = subprocess.run(self.command(fixture.chunks[0], state_path=absent),
                                capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(absent.parent.exists())

    def test_observed_state_or_evidence_drift_during_inspection_is_refused(self) -> None:
        fixture = self.fixture
        recommend = na.recommend
        for state_change in (True, False):
            rs.save(fixture.state_path, fixture.state)
            source = fixture.source.read_bytes()
            calls: int = 0

            def changing_recommendation(state: JsonObject) -> JsonObject:
                nonlocal calls
                result: JsonObject = recommend(state)
                calls += 1
                if calls == 1:
                    if state_change:
                        fixture.state_path.write_text(fixture.state_path.read_text() + ' ')
                    else:
                        fixture.source.write_text('[]')
                return result

            try:
                with self.subTest(state_change=state_change), patch.object(
                        na, 'recommend', changing_recommendation), self.assertRaises(ValueError):
                    tp.inspect(fixture.state_path, fixture.chunks[0])
            finally:
                fixture.source.write_bytes(source)


if __name__ == '__main__':
    unittest.main()
