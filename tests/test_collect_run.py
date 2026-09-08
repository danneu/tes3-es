"""Collection of complete and interrupted saved Workflow journals."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts/pass6'))
import collect_run


class CollectionTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.workflow = self.root / 'workflow.json'
        self.journal = self.root / 'journal.jsonl'
        self.workflow.write_text(json.dumps({'runId': 'test-run', 'args': {
            'chunks': ['batches/a.000.json', 'batches/b.000.json']}}))
        (self.root / 'batches').mkdir()
        # A file is deliberately present with no matching verifier event.
        (self.root / 'batches/b.000.verified.json').write_text('[]')

    def event(self, chunk='a', key='verify-a', disputes=None):
        return {'type': 'result', 'key': key, 'result': {
            'verified': str(self.root / f'batches/{chunk}.000.verified.json'),
            'accepted': 3, 'corrected': [], 'disputed': disputes or [], 'dryrun_ok': True}}

    def collect(self, events, name='collection', tail=''):
        self.journal.write_text(''.join(json.dumps(e)+'\n' for e in events)+tail)
        return collect_run.collect(self.root, self.workflow, self.journal, self.root / name)

    def test_missing_result_is_not_zero_disputes_or_a_file_on_disk(self):
        result = self.collect([self.event()])
        self.assertFalse(result['complete_results'])
        self.assertEqual(result['reported_chunks'], 1)
        self.assertEqual(result['missing_results'], ['batches/b.000.json'])
        self.assertEqual(result['missing_verified_files'], ['batches/a.000.json'])
        self.assertEqual(result['disputed'], 0)

    def test_latest_retry_counts_once_and_preserves_chunk_for_reused_ids(self):
        dispute = dict(id='reused', es_writer='Uno', es_verifier='Otro', reason='Choice')
        first = self.event(disputes=[dispute])
        second = self.event('b', 'verify-b', [dispute])
        result = self.collect([first, first, second])
        self.assertTrue(result['complete_results'])
        self.assertEqual((result['accepted'], result['disputed']), (6, 2))
        disputes = json.loads((self.root / 'collection/disputes.json').read_text())
        self.assertEqual([d['chunk'] for d in disputes], ['batches/a.000.json', 'batches/b.000.json'])
        self.assertEqual(disputes[0]['journal_line'], 2)
        failed = self.collect([first, {'type': 'failed', 'key': 'verify-a'}, second], 'failed')
        self.assertEqual(failed['missing_results'], ['batches/a.000.json'])
        pending = self.collect([first, second, {'type': 'started', 'key': 'new-attempt'}], 'pending')
        self.assertFalse(pending['complete_results'])
        self.assertEqual(len(pending['unresolved_attempts']), 1)

    def test_partial_tail_collects_known_results_but_malformed_middle_refuses(self):
        result = self.collect([self.event(), self.event('b', 'verify-b')], tail='{"type":')
        self.assertTrue(result['partial_journal_tail'])
        self.assertFalse(result['complete_results'])
        self.journal.write_text('{broken}\n'+json.dumps(self.event())+'\n')
        with self.assertRaisesRegex(ValueError, 'malformed journal line'):
            collect_run.collect(self.root, self.workflow, self.journal, self.root / 'broken')
        self.assertFalse((self.root / 'broken').exists())

    def test_foreign_result_invalid_counts_and_reuse_refuse(self):
        for event in (self.event('other'), self.event()):
            if event['result']['verified'].endswith('a.000.verified.json'):
                event['result']['accepted'] = -1
            with self.assertRaises(ValueError):
                self.collect([event])
        self.collect([self.event()])
        before = {p: p.read_bytes() for p in (self.root / 'collection').iterdir()}
        with self.assertRaises(FileExistsError):
            self.collect([self.event('b', 'verify-b')])
        self.assertEqual(before, {p: p.read_bytes() for p in (self.root / 'collection').iterdir()})


if __name__ == '__main__':
    unittest.main()
