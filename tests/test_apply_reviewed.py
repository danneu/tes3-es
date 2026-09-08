"""Reviewed application, exact exceptions and interruption recovery."""
import json
import contextlib
import fcntl
import io
from pathlib import Path
import sys
import tempfile
import unittest
from typing import Any, TypeAlias
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts/pass6'))
import apply_reviewed as ar
import run_state as rs

JsonObject: TypeAlias = dict[str, Any]


class ApplicationTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        (self.root / 'src/core').mkdir(parents=True)
        (self.root / 'tmp').mkdir()
        self.a = self.root / 'src/core/a.json'
        self.b = self.root / 'src/core/b.json'
        self.write(self.a, [{'type': 'Dialogue', 'id': 'First', 'dialogue_type': 'Topic'},
                            {'type': 'DialogueInfo', 'id': 'reused', 'text': 'Primero.', 'script_text': 'unchanged'},
                            {'type': 'DialogueInfo', 'id': 'unrelated', 'text': 'No tocar.'}])
        self.write(self.b, [{'type': 'Dialogue', 'id': 'Second', 'dialogue_type': 'Topic'},
                            {'type': 'DialogueInfo', 'id': 'reused', 'text': 'Segundo.'},
                            {'type': 'Book', 'id': 'book', 'text': '<BR>Un libro.'}])
        self.items = [dict(type='DialogueInfo', id='reused', field='text', es=text,
                           meta={'topic': topic, 'scope': 'core'}, protect=[])
                      for topic, text in [('First', 'Primero.'), ('Second', 'Segundo.')]]
        self.items.append(dict(type='Book', id='book', field='text', es='<BR>Un libro.', protect=[]))
        self.texts = ['El primero.', 'El segundo.', '<BR>El libro.']
        self.brief = self.root / 'brief.md'
        self.brief.write_text('Translate faithfully.')
        for p in ['spell-nofix.txt', 'variety-keep.txt']:
            (self.root / p).write_text('')
        (self.root / 'variety-lexicon.tsv').write_text('pattern\tnote\treplacement\n')
        self.state_path = self.root / 'tmp/state.json'
        self.out = self.root / 'tmp/application'

    def write(self, path: Path, data: JsonObject | list[JsonObject]) -> None:
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')

    def state(self, decisions: list[JsonObject] | None = None,
              disputed: list[JsonObject] | None = None) -> JsonObject:
        chunk = self.root / 'tmp/input.json'
        self.write(chunk, self.items)
        basis = {str(p): ar.checks.sha(p) for p in self.root.glob('src/**/*.json')}
        basis[str(self.brief)] = ar.checks.sha(self.brief)
        state = rs.initialize(self.root, 'trial', [str(chunk)], str(self.brief), basis)
        output = [dict(x, es_new=t) for x, t in zip(self.items, self.texts)]
        writer = self.root / 'tmp/writer.json'
        self.write(writer, output)
        spec = dict(run=state['identity'], chunk=str(chunk), role='writer', origin='test writer',
                    input_sha256=ar.checks.sha(chunk), output=str(writer), output_sha256=ar.checks.sha(writer))
        wid = rs.register(state, spec)
        verifier = self.root / 'tmp/verifier.json'
        self.write(verifier, output)
        spec.update(role='verifier', parent=wid, input_sha256=ar.checks.sha(writer),
                    output=str(verifier), output_sha256=ar.checks.sha(verifier),
                    report={'accepted': len(self.items)-len(disputed or []), 'corrected': [], 'disputed': disputed or []})
        vid = rs.register(state, spec)
        if decisions:
            final = self.root / 'tmp/final.json'
            self.write(final, output)
            spec.update(role='amendment', parent=vid, input_sha256=ar.checks.sha(verifier),
                        output=str(final), output_sha256=ar.checks.sha(final), decisions=decisions)
            rs.register(state, spec)
        self.write(self.state_path, state)
        return state

    def prepare(self, decisions: list[JsonObject] | None = None,
                disputed: list[JsonObject] | None = None) -> JsonObject:
        self.state(decisions=decisions, disputed=disputed)
        return ar.prepare(self.root, self.state_path, self.out)

    def test_preflight_is_readonly_and_application_is_idempotent(self) -> None:
        originals = [self.a.read_bytes(), self.b.read_bytes()]
        plan = self.prepare()
        self.assertEqual(originals, [self.a.read_bytes(), self.b.read_bytes()])
        self.assertEqual(len(plan['targets']), 3)
        self.assertEqual(ar.inspect(self.root, self.out)['status'], 'prepared')
        self.assertEqual(ar.apply(self.root, self.out)['status'], 'applied')
        a, b = rs.read(self.a), rs.read(self.b)
        self.assertEqual(a[1]['text'], 'El primero.')
        self.assertEqual(a[1]['script_text'], 'unchanged')
        self.assertEqual(a[2]['text'], 'No tocar.')
        self.assertEqual(b[1]['text'], 'El segundo.')
        self.assertEqual(b[2]['text'], '<BR>El libro.')
        with patch.object(ar, 'publish', side_effect=AssertionError('already applied')):
            self.assertEqual(ar.apply(self.root, self.out)['status'], 'applied')
        self.assertFalse(rs.report(rs.load(self.state_path))['review_complete'])

    def test_all_plugin_copies_are_applied(self) -> None:
        (self.root / 'src/other').mkdir()
        twin = self.root / 'src/other/a.json'
        twin.write_bytes(self.a.read_bytes())
        self.prepare()
        ar.apply(self.root, self.out)
        self.assertEqual(rs.read(twin)[1]['text'], 'El primero.')

    def test_conflicting_copies_and_wrong_old_text_refuse_all_writes(self) -> None:
        (self.root / 'src/other').mkdir()
        twin = self.root / 'src/other/a.json'
        other = rs.read(self.a)
        other[1]['text'] = 'Different.'
        self.write(twin, other)
        before = self.a.read_bytes()
        with self.assertRaisesRegex(ValueError, 'conflicting'):
            self.prepare()
        self.assertEqual(before, self.a.read_bytes())
        self.assertFalse(self.out.exists())

    def test_disputes_history_stale_review_and_missing_targets_refuse(self) -> None:
        self.state(disputed=[{'id': 'book', 'reason': 'Unresolved reading.'}])
        with self.assertRaises(ValueError):
            ar.prepare(self.root, self.state_path, self.out)
        state = self.state()
        state['historical'] = True
        self.write(self.state_path, state)
        with self.assertRaises(ValueError):
            ar.prepare(self.root, self.state_path, self.out)
        self.state()
        (self.root / 'tmp/verifier.json').write_text('[]')
        with self.assertRaises(ValueError):
            ar.prepare(self.root, self.state_path, self.out)
        self.items[0]['id'] = 'missing'
        with self.assertRaisesRegex(ValueError, 'missing target'):
            self.prepare()

    def test_protected_records_and_unsupported_fields_refuse(self) -> None:
        (self.root / 'spell-nofix.txt').write_text('DialogueInfo:reused\n')
        with self.assertRaisesRegex(ValueError, 'protected record'):
            self.prepare()
        (self.root / 'spell-nofix.txt').write_text('')
        (self.root / 'variety-keep.txt').write_text('Book:book\n')
        with self.assertRaisesRegex(ValueError, 'protected record'):
            self.prepare()
        (self.root / 'variety-keep.txt').write_text('')
        self.items[0]['field'] = 'script_text'
        with self.assertRaisesRegex(ValueError, 'only DialogueInfo.text'):
            self.prepare()

    def link_fixture(self) -> JsonObject:
        data = rs.read(self.a)
        data.insert(0, {'type': 'Dialogue', 'id': 'Avance', 'dialogue_type': 'Topic'})
        data[2]['text'] = 'Avance de la verdad.'
        self.write(self.a, data)
        self.items[0]['es'] = 'Avance de la verdad.'
        self.items[0]['protect'] = ['Avance']
        self.texts[0] = 'El progreso de la verdad.'
        return dict(type='DialogueInfo', id='reused', field='text', topic='First',
                    es_new=self.texts[0], reason='Wrong book title introduced accidental link.',
                    evidence=['Book title'], owner_required=False, links=['Avance'])

    def test_only_exact_reviewed_link_drops_are_allowed(self) -> None:
        decision = self.link_fixture()
        with self.assertRaisesRegex(ValueError, 'topic links dropped'):
            self.prepare()
        plan = self.prepare(decisions=[decision])
        self.assertEqual(plan['targets'][0]['decision']['links'], ['Avance'])
        ar.apply(self.root, self.out)
        self.assertEqual(rs.read(self.a)[2]['text'], self.texts[0])

    def test_extra_override_and_placeholder_failure_cannot_be_forced(self) -> None:
        decision = self.link_fixture()
        decision['links'].append('other')
        with self.assertRaisesRegex(ValueError, 'does not match'):
            self.prepare(decisions=[decision])
        decision['links'] = ['Avance']
        self.texts[0] += ' %PCName'
        decision['es_new'] = self.texts[0]
        with self.assertRaisesRegex(ValueError, 'placeholders changed'):
            self.prepare(decisions=[decision])

    def test_book_markup_and_cell_phrase_losses_refuse_all_writes(self) -> None:
        self.texts[-1] = 'El libro.'
        with self.assertRaisesRegex(ValueError, 'book markup changed'):
            self.prepare()
        self.texts[-1] = '<BR>El libro.'
        self.items[0]['protect'] = ['Primero']
        self.texts[0] = 'Algo diferente.'
        with self.assertRaisesRegex(ValueError, 'protected phrases dropped'):
            self.prepare()
        self.assertFalse(self.out.exists())

    def test_crash_after_publish_before_receipt_resumes_from_bytes(self) -> None:
        self.prepare()
        publish = ar.publish
        def crash(path: Path, data: bytes, mode: int | None) -> None:
            publish(path, data, mode)
            raise KeyboardInterrupt
        with patch.object(ar, 'publish', side_effect=crash), self.assertRaises(KeyboardInterrupt):
            ar.apply(self.root, self.out)
        status = ar.inspect(self.root, self.out)
        self.assertEqual(status['status'], 'partial')
        self.assertEqual(len(status['applied']), 1)
        self.assertEqual(ar.apply(self.root, self.out)['status'], 'applied')

    def test_unexpected_change_blocks_resume_without_overwriting_it(self) -> None:
        self.prepare()
        self.a.write_text('unexpected edit')
        before = self.b.read_bytes()
        self.assertEqual(ar.inspect(self.root, self.out)['status'], 'blocked')
        with self.assertRaises(ValueError):
            ar.apply(self.root, self.out)
        self.assertEqual(self.a.read_text(), 'unexpected edit')
        self.assertEqual(self.b.read_bytes(), before)

    def test_unrelated_source_and_rules_and_evidence_block_application(self) -> None:
        self.prepare()
        for path in [self.root / 'src/core/new.json', self.root / 'new-rules.tsv']:
            path.write_text('[]')
            with self.assertRaises(ValueError):
                ar.apply(self.root, self.out)
            path.unlink()
        (self.root / 'tmp/writer.json').write_text('[]')
        with self.assertRaises(ValueError):
            ar.apply(self.root, self.out)

    def test_snapshot_corruption_reuse_and_status_do_not_write_sources(self) -> None:
        self.prepare()
        before = self.a.read_bytes()
        receipt = (self.out / 'receipt.json').read_bytes()
        ar.inspect(self.root, self.out)
        self.assertEqual(receipt, (self.out / 'receipt.json').read_bytes())
        with self.assertRaises(FileExistsError):
            ar.prepare(self.root, self.state_path, self.out)
        (self.out / '0000.after.json').write_text('corrupt')
        with self.assertRaises(ValueError):
            ar.apply(self.root, self.out)
        self.assertEqual(before, self.a.read_bytes())

    def test_noop_run_is_applied_without_source_writes(self) -> None:
        self.texts = [x['es'] for x in self.items]
        self.prepare()
        with patch.object(ar, 'publish', side_effect=AssertionError('no-op')):
            self.assertEqual(ar.apply(self.root, self.out)['status'], 'applied')

    def test_cli_and_checks_lock(self) -> None:
        self.state()
        with patch.object(ar, 'ROOT', self.root), contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            with patch.object(sys, 'argv', ['apply-reviewed', '--state', str(self.state_path), '--out', str(self.out)]):
                self.assertEqual(ar.main(), 0)
            with (self.root / 'tmp/pass6-checks.lock').open('a') as lock:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                with patch.object(sys, 'argv', ['apply-reviewed', '--apply', str(self.out)]):
                    self.assertEqual(ar.main(), 1)
            with patch.object(sys, 'argv', ['apply-reviewed', '--apply', str(self.out)]):
                self.assertEqual(ar.main(), 0)
            before = (self.out / 'receipt.json').read_bytes()
            with patch.object(sys, 'argv', ['apply-reviewed', '--status', str(self.out)]):
                self.assertEqual(ar.main(), 0)
            self.assertEqual(before, (self.out / 'receipt.json').read_bytes())

    def test_atomic_publish_failure_preserves_original_bytes(self) -> None:
        before = self.a.read_bytes()
        with patch.object(ar.os, 'replace', side_effect=OSError('simulated publish failure')):
            with self.assertRaises(OSError):
                ar.publish(self.a, b'replacement')
        self.assertEqual(self.a.read_bytes(), before)
        self.assertEqual(list(self.a.parent.glob('.a.json.*')), [])


if __name__ == '__main__':
    unittest.main()
