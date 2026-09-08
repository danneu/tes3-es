"""Observable guarantees for shared review evidence across execution tools."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import subprocess
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts/pass6'))
import run_state as rs


class RunStateTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.items = [dict(type='DialogueInfo', id='same', field='text', es='Antes',
                           meta=dict(topic=topic, scope='core')) for topic in ('First', 'Second')]
        self.chunk = self.write('input.json', self.items)
        self.brief = self.root/'brief.md'
        self.brief.write_text('Rewrite.')
        (self.root/'src').mkdir()
        self.source = self.write('src/source.json', self.items)
        self.state = self.init()
        self.output = self.write('writer.json', [dict(r, es_new='Nuevo') for r in self.items])
        self.writer = self.register('writer', self.output)

    def write(self, name, value):
        path = self.root/name
        path.write_text(json.dumps(value))
        return path

    def init(self, historical=False):
        basis = {str(p): rs.digest(p.read_bytes()) for p in (self.brief, self.source)}
        return rs.initialize(self.root, 'trial', [str(self.chunk)], str(self.brief), basis, historical)

    def spec(self, role, out, parent=None, **extra):
        state = self.state
        event = next((e for e in state['events'] if e['id'] == parent), None)
        expected = event['output']['sha256'] if event else rs.digest(self.chunk.read_bytes())
        return dict(run=state['identity'], chunk=str(self.chunk), role=role, origin='direct Codex',
                    input_sha256=expected, output=str(out), output_sha256=rs.digest(out.read_bytes()),
                    parent=parent, **extra)

    def register(self, role, out, parent=None, **extra):
        return rs.register(self.state, self.spec(role, out, parent, **extra))

    def review(self, disputed=None, **extra):
        out = self.write('review.json', json.loads(self.output.read_text()))
        return self.register('verifier', out, self.writer,
                             report=dict(accepted=2-len(disputed or []), corrected=[], disputed=disputed or []), **extra)

    def test_direct_handoff_completion_and_source_drift(self):
        self.assertIn('missing verification', rs.report(self.state)['chunks'][0]['blockers'])
        self.review()
        result = rs.report(self.state)
        self.assertTrue(result['review_complete'])
        self.assertEqual(result['items'], 2)
        self.assertEqual(result['counts'], dict(accepted=2, corrected=0, disputed=0))
        self.source.write_text('[]')
        self.assertFalse(rs.report(self.state)['review_complete'])

    def test_new_source_files_invalidate_the_prepared_basis(self):
        self.review()
        self.write('src/new.json', [])
        self.assertFalse(rs.report(self.state)['review_complete'])

    def test_cli_status_is_read_only_and_failed_registration_preserves_state(self):
        path = self.root/'state.json'
        rs.save(path, self.state)
        before = {p: p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        command = [sys.executable, str(Path(rs.__file__)), '--state', str(path)]
        result = subprocess.run(command+['status', '--json'], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)['review_reports'], 0)
        self.assertEqual(before, {p: p.read_bytes() for p in self.root.rglob('*') if p.is_file()})
        bad = self.spec('writer', self.output)
        bad['run'] = 'wrong'
        result = subprocess.run(command+['register', str(self.write('bad-spec.json', bad))],
                                capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('another run', result.stderr)
        self.assertEqual(path.read_bytes(), before[path])

    def test_changed_outputs_and_wrong_input_binding_cannot_inherit_review(self):
        self.review()
        self.output.write_text('[]')
        self.assertIn('stale or unavailable evidence', rs.report(self.state)['chunks'][0]['blockers'])
        spec = self.spec('writer', self.output)
        spec['input_sha256'] = 'not the input'
        with self.assertRaisesRegex(ValueError, 'fingerprint mismatch'):
            rs.register(self.state, spec)

    def test_membership_requires_topic_and_rejects_missing_extra_duplicates(self):
        cases = [[dict(type='DialogueInfo', id='same', field='text', es_new='Ambiguous')],
                 [dict(self.items[0], es_new='Missing')],
                 [dict(r, es_new='Extra') for r in self.items] + [dict(self.items[0], id='foreign', es_new='X')],
                 [dict(self.items[0], es_new='Duplicate')]*2]
        before = copy.deepcopy(self.state)
        for index, rows in enumerate(cases):
            with self.subTest(index=index), self.assertRaises(ValueError):
                self.register('writer', self.write(f'bad-{index}.json', rows))
            self.assertEqual(self.state, before)

    def test_retries_are_idempotent_conflicts_need_explicit_supersession(self):
        self.assertEqual(self.register('writer', self.output), self.writer)
        self.assertEqual(len(self.state['events']), 1)
        review = self.review()
        other = self.register('writer', self.output, evidence=['second attempt'])
        self.assertFalse(rs.report(self.state)['review_complete'])
        chosen = self.register('writer', self.output, supersedes=[self.writer, other])
        self.assertFalse(rs.report(self.state)['review_complete'])
        self.register('verifier', self.root/'review.json', chosen,
                      report=dict(accepted=2, corrected=[], disputed=[]), supersedes=[review])
        self.assertTrue(rs.report(self.state)['review_complete'])

    def test_targeted_decision_requires_evidence_and_owner_authorization(self):
        disputed = [dict(r, reason='Two readings') for r in self.items]
        review = self.review(disputed)
        rows = json.loads(self.output.read_text())
        rows[0]['es_new'] = 'Elegido'
        out = self.write('amendment.json', rows)
        decision = dict(self.items[0], es_new='Elegido', reason='Full quest settles it',
                        evidence=['English record First'], owner_required=True)
        with self.assertRaisesRegex(ValueError, 'owner authorization'):
            self.register('amendment', out, review, decisions=[decision])
        decision['owner_authorization'] = 'Owner accepted the recommendation in this session'
        self.register('amendment', out, review, decisions=[decision])
        result = rs.report(self.state)
        self.assertEqual(result['unresolved_decisions'], 1)
        self.assertFalse(result['review_complete'])
        second = dict(self.items[1], es_new='Nuevo', reason='Writer reading is faithful',
                      evidence=['English record Second'], owner_required=False)
        self.register('amendment', self.write('settled.json', rows), result['chunks'][0]['current_event'],
                      decisions=[second])
        self.assertTrue(rs.report(self.state)['review_complete'])
        rows[1]['es_new'] = 'Unreviewed change'
        with self.assertRaisesRegex(ValueError, 'unreviewed target'):
            self.register('amendment', self.write('bad-amendment.json', rows), review, decisions=[decision])

    def test_unreported_verifier_changes_and_missing_owner_evidence_are_rejected(self):
        rows = json.loads(self.output.read_text())
        rows[1]['es_new'] = 'Changed without a correction'
        out = self.write('unreported.json', rows)
        with self.assertRaisesRegex(ValueError, 'without classifying'):
            self.register('verifier', out, self.writer,
                          report=dict(accepted=2, corrected=[], disputed=[]))

    def test_topic_rename_requires_explicit_evidenced_identity_mapping(self):
        review = self.review()
        rows = json.loads(self.output.read_text())
        rows[0]['meta']['topic'] = 'Renamed'
        out = self.write('renamed.json', rows)
        with self.assertRaisesRegex(ValueError, 'foreign'):
            self.register('amendment', out, review)
        reconciliation = {'from': self.items[0], 'to': rows[0],
                          'reason': 'Approved topic rename', 'evidence': ['Decision record']}
        self.register('amendment', out, review, reconciliations=[reconciliation])
        self.assertTrue(rs.report(self.state)['review_complete'])

    def test_overlapping_classification_and_foreign_run_rejected(self):
        row = dict(self.items[0], reason='Correction')
        with self.assertRaisesRegex(ValueError, 'overlapping'):
            self.register('verifier', self.output, self.writer,
                          report=dict(accepted=0, corrected=[row], disputed=[row]))
        spec = self.spec('writer', self.output)
        spec['run'] = 'a different preparation with the same targets'
        with self.assertRaisesRegex(ValueError, 'another run'):
            rs.register(self.state, spec)

    def test_historical_import_matches_direct_accounting_and_preserves_claims(self):
        self.state = self.init(historical=True)
        collection = self.root/'collection'
        collection.mkdir()
        writer_path = self.root/'input.out.json'
        writer_path.write_bytes(self.output.read_bytes())
        result = dict(verified=str(self.output), accepted=7, corrected=[], disputed=[])
        rows = [dict(chunk=str(self.chunk), result=result, journal_line=4, cache_key='claude-review')]
        self.write('collection/results.json', rows)
        self.write('collection/summary.json', dict(provenance={'journal': 'original journal'}, missing_results=[]))
        rs.import_claude(self.state, collection)
        before = copy.deepcopy(self.state)
        rs.import_claude(self.state, collection)
        self.assertEqual(before, self.state)
        result = rs.report(self.state)
        self.assertEqual(result['counts']['accepted'], 2)
        self.assertEqual(result['chunks'][0]['reported_accepted'], 7)
        self.assertFalse(result['review_complete'])
        # A direct historical review uses exactly the same accounting contract.
        self.state = self.init(historical=True)
        writer = self.register('writer', writer_path, historical=True, evidence=['saved writer'])
        self.register('verifier', self.output, writer, historical=True, evidence=['direct review'],
                      report=dict(accepted=7, corrected=[], disputed=[]))
        self.assertEqual(rs.report(self.state)['counts'], result['counts'])
        self.assertEqual(rs.report(self.state)['chunks'][0]['blockers'], result['chunks'][0]['blockers'])

    def test_foreign_import_is_atomic_and_missing_artifact_is_explicit(self):
        self.state = self.init(historical=True)
        collection = self.root/'collection'
        collection.mkdir()
        result = dict(verified=str(self.root/'absent.json'), accepted=2, corrected=[], disputed=[])
        rows = [dict(chunk=str(self.chunk), result=result, journal_line=1, cache_key='ok'),
                dict(chunk='foreign.json', result=result, journal_line=2, cache_key='bad')]
        self.write('collection/results.json', rows)
        self.write('collection/summary.json', dict(provenance={}))
        before = copy.deepcopy(self.state)
        with self.assertRaisesRegex(ValueError, 'foreign'):
            rs.import_claude(self.state, collection)
        self.assertEqual(self.state, before)
        self.write('collection/results.json', rows[:1])
        rs.import_claude(self.state, collection)
        result = rs.report(self.state)
        self.assertEqual(result['review_reports'], 1)
        self.assertIn('stale or unavailable evidence', result['chunks'][0]['blockers'])

    def test_interrupted_publish_keeps_previous_state_and_version_is_checked(self):
        path = self.root/'state.json'
        rs.save(path, self.state)
        before = path.read_bytes()
        self.review()
        with patch.object(rs.os, 'replace', side_effect=OSError('interrupted')):
            with self.assertRaises(OSError):
                rs.save(path, self.state)
        self.assertEqual(path.read_bytes(), before)
        state = json.loads(before)
        state['version'] = 99
        path.write_text(json.dumps(state))
        with self.assertRaisesRegex(ValueError, 'unsupported'):
            rs.load(path)


if __name__ == '__main__':
    unittest.main()
