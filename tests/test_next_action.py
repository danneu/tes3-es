"""Behavioral coverage for read-only, evidence-bound run recommendations."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from typing import Any
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts/pass6'))
import next_action as na
import run_state as rs

JsonObject = dict[str, Any]


class NextActionTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        (self.root / 'src').mkdir()
        self.items: list[JsonObject] = [
            dict(type='DialogueInfo', id=str(index), field='text', es='Antes',
                 meta=dict(topic='Shared topic', scope='core')) for index in range(3)]
        self.chunks: list[Path] = [self.write(f'chunk {index}.json', [item])
                                  for index, item in enumerate(self.items)]
        self.source = self.write('src/source.json', self.items)
        self.brief = self.root / 'brief with spaces.md'
        self.brief.write_text('Read the complete quest and all relevant speakers.')
        basis: dict[str, str] = {str(path): rs.digest(path.read_bytes())
                                for path in (self.source, self.brief)}
        self.state: JsonObject = rs.initialize(self.root, 'trial', [str(p) for p in self.chunks],
                                               str(self.brief), basis)
        self.state_path = self.root / 'state with spaces.json'

    def write(self, name: str, data: Any) -> Path:
        path = self.root / name
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
        return path

    def register(self, index: int, role: str = 'writer', parent: str | None = None,
                 **changes: Any) -> str:
        output = self.write(f'result {len(self.state["events"])}.json',
                            [dict(self.items[index], es_new='Nuevo')])
        parents: dict[str, JsonObject] = {event['id']: event for event in self.state['events']}
        spec: JsonObject = dict(
            run=self.state['identity'], chunk=str(self.chunks[index]), role=role,
            origin='direct independent review', output=str(output),
            output_sha256=rs.digest(output.read_bytes()),
            input_sha256=parents[parent]['output']['sha256'] if parent else
            rs.digest(self.chunks[index].read_bytes()))
        if parent is not None:
            spec['parent'] = parent
        if role == 'verifier':
            spec['report'] = dict(accepted=1, corrected=[], disputed=[])
        spec.update(changes)
        return rs.register(self.state, spec)

    def event(self, identifier: str) -> JsonObject:
        return next(event for event in self.state['events'] if event['id'] == identifier)

    def row(self, index: int) -> JsonObject:
        result: JsonObject = na.recommend(self.state)
        return next(row for row in result['chunks'] if row['chunk'] == str(self.chunks[index]))

    def command(self, path: Path | None = None, as_json: bool = True) -> list[str]:
        result: list[str] = [sys.executable, '-B', str(Path(rs.__file__)), '--state',
                             str(path or self.state_path), 'next']
        if as_json:
            result.append('--json')
        return result

    def snapshot(self) -> dict[str, tuple[bytes, int]]:
        return {str(path.relative_to(self.root)): (path.read_bytes(), path.stat().st_mtime_ns)
                for path in self.root.rglob('*') if path.is_file()}

    def assert_globally_blocked(self) -> None:
        result: JsonObject = na.recommend(self.state)
        self.assertEqual(result['action'], 'blocked')
        self.assertTrue(result['blockers'])
        self.assertTrue(all(row['action'] == 'blocked' for row in result['chunks']))

    def test_new_run_recommends_bound_writing_without_mutating_state(self) -> None:
        before = copy.deepcopy(self.state)
        result: JsonObject = na.recommend(self.state)
        self.assertEqual(self.state, before)
        self.assertEqual(result['run_id'], 'trial')
        self.assertEqual(result['identity'], self.state['identity'])
        self.assertEqual(result['action'], 'review')
        self.assertEqual(result['blockers'], [])
        for index, row in enumerate(result['chunks']):
            self.assertEqual(row['action'], 'write')
            self.assertIsNone(row['parent'])
            self.assertEqual(row['items'], 1)
            self.assertEqual(row['input'], dict(path=str(self.chunks[index]),
                                                sha256=rs.digest(self.chunks[index].read_bytes())))
            self.assertEqual(row['brief'], self.state['brief'])
            self.assertTrue(row['reason'])

    def test_interrupted_run_preserves_independent_write_verify_and_ready_actions(self) -> None:
        writer = self.register(1)
        reviewed_writer = self.register(2)
        verifier = self.register(2, 'verifier', reviewed_writer)
        self.assertEqual(self.row(0)['action'], 'write')
        verifying = self.row(1)
        self.assertEqual(verifying['action'], 'verify')
        self.assertEqual(verifying['parent'], writer)
        self.assertEqual(verifying['input'], {key: self.event(writer)['output'][key]
                                              for key in ('path', 'sha256')})
        self.assertEqual(self.row(2)['action'], 'ready')
        self.assertEqual(self.row(2)['parent'], verifier)
        self.assertEqual(na.recommend(self.state)['action'], 'review')

    def test_dispute_requires_resolution_then_exact_amendment_becomes_ready(self) -> None:
        writer = self.register(0)
        dispute: JsonObject = dict(self.items[0], reason='Two interpretations remain.')
        verifier = self.register(0, 'verifier', writer,
                                 report=dict(accepted=0, corrected=[], disputed=[dispute]))
        self.assertEqual(self.row(0)['action'], 'resolve')
        self.assertEqual(self.row(0)['parent'], verifier)
        decision: JsonObject = dict(self.items[0], es_new='Nuevo', reason='Full quest settles meaning.',
                                    evidence=['English journal 10'], owner_required=False)
        amendment = self.register(0, 'amendment', verifier, decisions=[decision])
        self.assertEqual(self.row(0)['action'], 'ready')
        self.assertEqual(self.row(0)['parent'], amendment)

    def test_all_reviewed_chunks_recommend_preflight_only(self) -> None:
        for index in range(3):
            self.register(index, 'verifier', self.register(index))
        result: JsonObject = na.recommend(self.state)
        self.assertEqual(result['action'], 'preflight')
        self.assertTrue(all(row['action'] == 'ready' for row in result['chunks']))
        self.assertNotIn('apply', [result['action'], *(row['action'] for row in result['chunks'])])

    def test_partial_amendment_reports_only_remaining_exact_topic_and_current_parent(self) -> None:
        items: list[JsonObject] = [dict(self.items[0], id='reused',
                                       meta=dict(topic=topic, scope='core'))
                                   for topic in ('First', 'Second')]
        self.write(self.chunks[0].name, items)
        self.state = rs.initialize(self.root, 'partial', [str(self.chunks[0])],
                                   str(self.brief), self.state['basis'])
        output = self.write('partial output.json', [dict(item, es_new='Nuevo') for item in items])
        binding: JsonObject = dict(output=str(output), output_sha256=rs.digest(output.read_bytes()))
        writer = self.register(0, **binding)
        disputes: list[JsonObject] = [dict(item, reason=f'Meaning in {item["meta"]["topic"]}')
                                      for item in items]
        verifier = self.register(0, 'verifier', writer, **binding,
                                 report=dict(accepted=0, corrected=[], disputed=disputes))
        decision: JsonObject = dict(items[0], es_new='Nuevo', reason='English settles First.',
                                    evidence=['Complete First quest'], owner_required=False)
        amendment = self.register(0, 'amendment', verifier, **binding, decisions=[decision])
        row = self.row(0)
        self.assertEqual(row['action'], 'resolve')
        self.assertEqual(row['parent'], amendment)
        self.assertEqual(row['input'], dict(path=str(output), sha256=binding['output_sha256']))
        self.assertEqual(row['unresolved_decisions'], 1)
        self.assertEqual(row['decisions'], [dict(scope='core', type='DialogueInfo', id='reused',
                                                 field='text', topic='second',
                                                 reason='Meaning in Second')])

    def test_conflicting_writer_blocks_only_its_chunk_and_never_selects_a_parent(self) -> None:
        self.register(0)
        self.register(0)
        blocked = self.row(0)
        self.assertEqual(blocked['action'], 'blocked')
        self.assertIsNone(blocked['parent'])
        self.assertIsNone(blocked['input'])
        self.assertEqual(self.row(1)['action'], 'write')
        self.assertNotEqual(na.recommend(self.state)['action'], 'preflight')

    def test_superseded_writer_uses_replacement_and_ignores_unneeded_old_output(self) -> None:
        first = self.register(0)
        replacement = self.register(0, supersedes=[first])
        Path(self.event(first)['output']['path']).unlink()
        self.assertEqual(self.row(0)['action'], 'verify')
        self.assertEqual(self.row(0)['parent'], replacement)
        self.assertEqual(self.row(1)['action'], 'write')

    def test_review_of_superseded_parent_is_blocked_until_review_is_superseded(self) -> None:
        first = self.register(0)
        review = self.register(0, 'verifier', first)
        replacement = self.register(0, supersedes=[first])
        self.assertEqual(self.row(0)['action'], 'blocked')
        chosen = self.register(0, 'verifier', replacement, supersedes=[review])
        self.assertEqual(self.row(0)['action'], 'ready')
        self.assertEqual(self.row(0)['parent'], chosen)

    def test_conflicting_verifiers_and_amendments_do_not_become_resolution_tasks(self) -> None:
        writer = self.register(0)
        verifier = self.register(0, 'verifier', writer)
        second = self.register(0, 'verifier', writer)
        self.assertEqual(self.row(0)['action'], 'blocked')
        chosen = self.register(0, 'verifier', writer, supersedes=[verifier, second])
        self.register(0, 'amendment', chosen, decisions=[])
        self.register(0, 'amendment', chosen, decisions=[])
        self.assertEqual(self.row(0)['action'], 'blocked')

    def test_changed_or_missing_lone_writer_output_blocks_entire_run(self) -> None:
        writer = self.register(0)
        output = Path(self.event(writer)['output']['path'])
        output.write_text('[]')
        self.assert_globally_blocked()
        output.unlink()
        self.assert_globally_blocked()

    def test_stale_unreached_amendment_still_blocks_entire_run(self) -> None:
        writer = self.register(0)
        first = self.register(0, 'verifier', writer)
        amendment = self.register(0, 'amendment', first, decisions=[])
        self.register(0, 'verifier', writer, supersedes=[first])
        Path(self.event(amendment)['output']['path']).write_text('[]')
        self.assert_globally_blocked()

    def test_stale_superseded_parent_needed_by_active_review_blocks_entire_run(self) -> None:
        writer = self.register(0)
        self.register(0, 'verifier', writer)
        self.register(0, supersedes=[writer])
        Path(self.event(writer)['output']['path']).unlink()
        self.assert_globally_blocked()

    def test_preparation_drift_in_any_chunk_brief_or_source_blocks_every_chunk(self) -> None:
        for path in (self.chunks[2], self.brief, self.source):
            original = path.read_bytes()
            path.write_text('[]')
            with self.subTest(path=path):
                self.assert_globally_blocked()
            path.write_bytes(original)
        self.write('src/new.json', [])
        self.assert_globally_blocked()

    def test_source_transition_after_completed_review_never_recommends_reapplication(self) -> None:
        for index in range(3):
            self.register(index, 'verifier', self.register(index))
        self.assertEqual(na.recommend(self.state)['action'], 'preflight')
        # Applying reviewed text intentionally changes the preparation basis.
        self.source.write_text(json.dumps([dict(item, es='Nuevo') for item in self.items]))
        self.assert_globally_blocked()

    def test_historical_run_and_unchained_historical_result_block_every_chunk(self) -> None:
        self.state = rs.initialize(self.root, 'history', [str(p) for p in self.chunks],
                                   str(self.brief), self.state['basis'], historical=True)
        self.assert_globally_blocked()
        self.register(0, historical=True, evidence=['Saved legacy writer'])
        # A historical active event must remain a blocker even if the containing
        # run flag is changed; it has no fresh original input binding.
        self.state['historical'] = False
        self.assert_globally_blocked()

    def test_inspect_and_cli_are_deterministic_and_leave_every_file_untouched(self) -> None:
        self.register(1)
        rs.save(self.state_path, self.state)
        before = self.snapshot()
        first: JsonObject = na.inspect(self.state_path)
        self.assertEqual(first, na.inspect(self.state_path))
        outputs: list[str] = []
        for as_json in (True, True, False):
            result = subprocess.run(self.command(as_json=as_json), capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            if as_json:
                self.assertEqual(json.loads(result.stdout), first)
                outputs.append(result.stdout)
            else:
                self.assertIn('trial', result.stdout)
                self.assertIn('verify', result.stdout.lower())
        self.assertEqual(outputs[0], outputs[1])
        self.assertEqual(self.snapshot(), before)

    def test_missing_or_invalid_state_cli_fails_without_creating_directories_or_locks(self) -> None:
        missing = self.root / 'absent' / 'state.json'
        result = subprocess.run(self.command(missing), capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(missing.parent.exists())
        self.state_path.write_text('{ broken json')
        before = self.snapshot()
        result = subprocess.run(self.command(), capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.snapshot(), before)

    def test_inspect_refuses_state_or_input_drift_during_recommendation(self) -> None:
        recommend = na.recommend
        for state_change in (True, False):
            rs.save(self.state_path, self.state)
            source = self.source.read_bytes()
            calls: int = 0

            def changing_recommendation(state: JsonObject) -> JsonObject:
                nonlocal calls
                result: JsonObject = recommend(state)
                calls += 1
                if calls == 1:
                    if state_change:
                        self.state_path.write_text(self.state_path.read_text() + ' ')
                    else:
                        self.source.write_text('[]')
                return result

            with self.subTest(state_change=state_change), patch.object(
                    na, 'recommend', changing_recommendation), self.assertRaises(ValueError):
                na.inspect(self.state_path)
            self.source.write_bytes(source)


if __name__ == '__main__':
    unittest.main()
