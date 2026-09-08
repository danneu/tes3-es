"""Behavioral coverage for exact link amendments to reviewed results."""
from contextlib import redirect_stderr, redirect_stdout
import copy
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from typing import Any
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts/pass6'))
import amend_links as al
import apply_reviewed as ar
import run_state as rs

JsonObject = dict[str, Any]


class AmendLinksTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        (self.root / 'src/core').mkdir(parents=True)
        (self.root / 'tmp').mkdir()
        self.source = self.write('src/core/dialogue.json', [
            dict(type='Dialogue', id='Avance', dialogue_type='Topic'),
            dict(type='Dialogue', id='Verdad', dialogue_type='Topic'),
            dict(type='Dialogue', id='First', dialogue_type='Topic'),
            dict(type='DialogueInfo', id='shared', text='Avance de la verdad.'),
            dict(type='Dialogue', id='Second', dialogue_type='Topic'),
            dict(type='DialogueInfo', id='shared', text='Avance.'),
            dict(type='Book', id='book', text='<BR>Avance.')])
        self.items: list[JsonObject] = [
            dict(type='DialogueInfo', id='shared', field='text', es='Avance de la verdad.',
                 meta=dict(topic='First', scope='core'), protect=['Avance', 'Verdad']),
            dict(type='DialogueInfo', id='shared', field='text', es='Avance.',
                 meta=dict(topic='Second', scope='core'), protect=['Avance']),
            dict(type='Book', id='book', field='text', es='<BR>Avance.', protect=['Avance'])]
        self.chunk = self.write('tmp/input.json', self.items)
        self.brief = self.root / 'brief.md'
        self.brief.write_text('Read the full context before interpreting links.')
        for name in ('spell-nofix.txt', 'variety-keep.txt'):
            (self.root / name).write_text('')
        (self.root / 'variety-lexicon.tsv').write_text('pattern\tnote\treplacement\n')
        basis: dict[str, str] = {str(path): rs.digest(path.read_bytes())
                                for path in (self.source, self.brief)}
        self.state: JsonObject = rs.initialize(self.root, 'trial', [str(self.chunk)],
                                               str(self.brief), basis)
        self.output = self.write('tmp/result.json', [dict(row, es_new=text) for row, text in zip(
            self.items, ('El progreso.', 'Avance.', '<BR>Avance.'))])
        self.writer = self.register('writer')
        self.verifier = self.register('verifier', parent=self.writer,
                                      report=dict(accepted=3, corrected=[], disputed=[]))
        self.state_path = self.root / 'tmp/state with spaces.json'

    def write(self, name: str, data: Any) -> Path:
        path = self.root / name
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
        return path

    def register(self, role: str, **changes: Any) -> str:
        spec: JsonObject = dict(run=self.state['identity'], chunk=str(self.chunk), role=role,
                                origin='independent test review', input_sha256=rs.digest(
                                    (self.chunk if role == 'writer' else self.output).read_bytes()),
                                output=str(self.output), output_sha256=rs.digest(self.output.read_bytes()))
        spec.update(changes)
        return rs.register(self.state, spec)

    def amend(self, **changes: Any) -> str:
        args: JsonObject = dict(parent=self.verifier, kind='DialogueInfo', identifier='shared',
                                topic='First', links=['Avance', 'Verdad'],
                                reason='The complete quest confirms these matches are accidental.',
                                origin='direct Codex', evidence=['Complete English quest, entry 10'],
                                source_settled=True)
        args.update(changes)
        return al.record(self.state, **args)

    def command(self) -> list[str]:
        return [sys.executable, str(Path(rs.__file__)), '--state', str(self.state_path),
                'amend-links', '--parent', self.verifier, '--type', 'DialogueInfo',
                '--id', 'shared', '--topic', 'First', '--link', 'Avance', '--link', 'Verdad',
                '--reason', "The quest's full context; accidental matches", '--origin', 'direct Codex',
                '--evidence', 'English journal 10; full quest', '--source-settled']

    def test_registers_exact_target_and_keeps_reviewed_artifact_and_sources(self) -> None:
        source, output = self.source.read_bytes(), self.output.read_bytes()
        event_id = self.amend()
        event = next(event for event in self.state['events'] if event['id'] == event_id)
        self.assertEqual(event['parent'], self.verifier)
        self.assertEqual(event['output'], self.state['events'][1]['output'])
        self.assertEqual(len(event['decisions']), 1)
        decision = event['decisions'][0]
        self.assertEqual(rs.target(decision), rs.target(self.items[0]))
        self.assertEqual(decision['es_new'], 'El progreso.')
        self.assertEqual(set(decision['links']), {'Avance', 'Verdad'})
        self.assertFalse(decision['owner_required'])
        self.assertEqual(source, self.source.read_bytes())
        self.assertEqual(output, self.output.read_bytes())
        self.assertTrue(rs.report(self.state)['review_complete'])

    def test_requires_exact_dropped_set_and_case_insensitive_distinct_links(self) -> None:
        for links in ([], ['Avance'], ['Avance', 'Verdad', 'First'], ['Avance', 'avance', 'Verdad'],
                      ['Avance', ''], ['Avance de la verdad']):
            before = copy.deepcopy(self.state)
            with self.subTest(links=links), self.assertRaises(ValueError):
                self.amend(links=links)
            self.assertEqual(self.state, before)
        self.amend(links=['avance', 'VERDAD'])

    def test_source_vocabulary_preserves_accents_and_whole_word_boundaries(self) -> None:
        records: list[JsonObject] = rs.read(self.source)
        records[0]['id'] = 'ánima'
        records[1]['id'] = 'ira'
        records[3]['text'] = 'Ánima; mirada.'
        self.write('src/core/dialogue.json', records)
        self.items[0]['es'] = 'Ánima; mirada.'
        self.items[0]['protect'] = []
        self.write('tmp/input.json', self.items)
        self.write('tmp/result.json', [dict(row, es_new=text) for row, text in zip(
            self.items, ('El espíritu.', 'Avance.', '<BR>Avance.'))])
        basis: dict[str, str] = {str(path): rs.digest(path.read_bytes())
                                for path in (self.source, self.brief)}
        self.state = rs.initialize(self.root, 'accent-trial', [str(self.chunk)],
                                   str(self.brief), basis)
        self.writer = self.register('writer')
        self.verifier = self.register('verifier', parent=self.writer,
                                      report=dict(accepted=3, corrected=[], disputed=[]))
        for links in (['anima'], ['ánima', 'ira']):
            before = copy.deepcopy(self.state)
            with self.subTest(links=links), self.assertRaises(ValueError):
                self.amend(links=links)
            self.assertEqual(self.state, before)
        event_id = self.amend(links=['ÁNIMA'])
        event = next(event for event in self.state['events'] if event['id'] == event_id)
        self.assertEqual(event['decisions'][0]['links'], ['ÁNIMA'])

    def test_reused_identifier_requires_exact_dialogue_topic(self) -> None:
        for changes in (dict(topic=None), dict(topic='Missing'), dict(topic='Second'),
                        dict(identifier='missing'), dict(kind='NPC')):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.amend(**changes)
        self.amend(topic='FIRST', identifier='SHARED')

    def test_blank_evidence_reason_origin_and_ambiguous_authority_are_refused(self) -> None:
        cases: list[JsonObject] = [dict(reason=' '), dict(origin=''), dict(evidence=[]),
                                  dict(evidence=['ok', ' ']), dict(source_settled=False),
                                  dict(owner_authorization='owner approved'),
                                  dict(source_settled=False, owner_authorization=' ')]
        for changes in cases:
            before = copy.deepcopy(self.state)
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.amend(**changes)
            self.assertEqual(self.state, before)

    def test_owner_authorization_is_explicit_and_preserved(self) -> None:
        authorization = 'Owner approved these exact drops in the conversation.'
        event_id = self.amend(source_settled=False, owner_authorization=authorization)
        decision = next(event for event in self.state['events'] if event['id'] == event_id)['decisions'][0]
        self.assertTrue(decision['owner_required'])
        self.assertEqual(decision['owner_authorization'], authorization)

    def test_retry_is_idempotent_but_new_sibling_amendment_is_refused(self) -> None:
        first = self.amend()
        saved = copy.deepcopy(self.state)
        self.assertEqual(self.amend(), first)
        self.assertEqual(self.state, saved)
        with self.assertRaises(ValueError):
            self.amend(reason='Different research')
        self.assertEqual(self.state, saved)
        descendant = self.amend(parent=first, reason='Additional corroboration')
        self.assertNotEqual(first, descendant)
        saved = copy.deepcopy(self.state)
        self.assertEqual(self.amend(), first)
        self.assertEqual(self.state, saved)

    def test_missing_unreviewed_and_superseded_parents_are_refused(self) -> None:
        for parent in ('missing', self.writer):
            with self.subTest(parent=parent), self.assertRaises(ValueError):
                self.amend(parent=parent)
        replacement = self.register('verifier', parent=self.writer, supersedes=[self.verifier],
                                    report=dict(accepted=3, corrected=[], disputed=[]), origin='replacement')
        with self.assertRaises(ValueError):
            self.amend()
        self.amend(parent=replacement)

    def test_disputes_and_conflicting_review_attempts_are_not_resolved(self) -> None:
        initial = copy.deepcopy(self.state)
        self.register('verifier', parent=self.writer,
                      report=dict(accepted=3, corrected=[], disputed=[]), origin='second review')
        with self.assertRaises(ValueError):
            self.amend()
        self.state = initial
        disputed = self.register('verifier', parent=self.writer, supersedes=[self.verifier],
                                 report=dict(accepted=2, corrected=[], disputed=[dict(
                                     type='DialogueInfo', id='shared', topic='First', field='text',
                                     reason='Unsettled interpretation')]))
        with self.assertRaises(ValueError):
            self.amend(parent=disputed)

    def test_historical_and_changed_evidence_are_refused_without_mutation(self) -> None:
        self.state['historical'] = True
        with self.assertRaises(ValueError):
            self.amend()
        self.state['historical'] = False
        for path in (self.source, self.brief, self.chunk, self.output):
            contents = path.read_bytes()
            path.write_text('[]')
            before = copy.deepcopy(self.state)
            with self.subTest(path=path), self.assertRaises(ValueError):
                self.amend()
            self.assertEqual(self.state, before)
            path.write_bytes(contents)
        self.write('src/core/new.json', [])
        with self.assertRaises(ValueError):
            self.amend()

    def test_unfinished_other_chunk_does_not_block_selected_review(self) -> None:
        other = self.write('tmp/other.json', [dict(type='Book', id='other', field='text', es='Otro')])
        self.state = rs.initialize(self.root, 'trial', [str(self.chunk), str(other)],
                                   str(self.brief), self.state['basis'])
        self.writer = self.register('writer')
        self.verifier = self.register('verifier', parent=self.writer,
                                      report=dict(accepted=3, corrected=[], disputed=[]))
        self.amend()
        status = rs.report(self.state)
        self.assertFalse(status['review_complete'])
        self.assertFalse(status['chunks'][0]['blockers'])
        self.assertIn('missing writing', status['chunks'][1]['blockers'])

    def test_amendment_chain_preserves_decisions_for_distinct_dialogue_targets(self) -> None:
        output: list[JsonObject] = rs.read(self.output)
        output[1]['es_new'] = 'Progreso.'
        self.write('tmp/result.json', output)
        self.state['events'] = []
        self.writer = self.register('writer')
        self.verifier = self.register('verifier', parent=self.writer,
                                      report=dict(accepted=3, corrected=[], disputed=[]))
        first = self.amend()
        self.amend(parent=first, topic='Second', links=['Avance'])
        rs.save(self.state_path, self.state)
        application = self.root / 'tmp/application'
        ar.prepare(self.root, self.state_path, application)
        ar.apply(self.root, application)
        records: list[JsonObject] = rs.read(self.source)
        self.assertEqual(records[3]['text'], 'El progreso.')
        self.assertEqual(records[5]['text'], 'Progreso.')

    def test_chain_with_reconciliation_requires_explicit_advanced_registration(self) -> None:
        target: JsonObject = dict(type='DialogueInfo', id='shared', field='text', topic='First')
        amendment = self.register(
            'amendment', parent=self.verifier, decisions=[],
            reconciliations=[{'from': target, 'to': target, 'reason': 'Identity confirmed',
                              'evidence': ['Source record identity']}])
        before = copy.deepcopy(self.state)
        with self.assertRaises(ValueError):
            self.amend(parent=amendment)
        self.assertEqual(self.state, before)

    def test_books_cannot_receive_irrelevant_topic_link_amendments(self) -> None:
        output: list[JsonObject] = rs.read(self.output)
        output[2]['es_new'] = '<BR>Progreso.'
        self.write('tmp/result.json', output)
        self.state['events'] = []
        self.writer = self.register('writer')
        self.verifier = self.register('verifier', parent=self.writer,
                                      report=dict(accepted=3, corrected=[], disputed=[]))
        before = copy.deepcopy(self.state)
        with self.assertRaises(ValueError):
            self.amend(kind='Book', identifier='book', topic=None, links=['Avance'])
        self.assertEqual(self.state, before)

    def test_amendment_enables_application_only_for_reviewed_exact_drop(self) -> None:
        rs.save(self.state_path, self.state)
        application = self.root / 'tmp/application'
        with self.assertRaisesRegex(ValueError, 'topic links dropped'):
            ar.prepare(self.root, self.state_path, application)
        self.amend()
        rs.save(self.state_path, self.state)
        plan = ar.prepare(self.root, self.state_path, application)
        self.assertEqual(set(plan['targets'][0]['decision']['links']), {'Avance', 'Verdad'})
        self.assertEqual(ar.apply(self.root, application)['status'], 'applied')
        records: list[JsonObject] = rs.read(self.source)
        self.assertEqual(records[3]['text'], 'El progreso.')
        self.assertEqual(records[5]['text'], 'Avance.')
        self.assertEqual(records[6]['text'], '<BR>Avance.')

    def test_cli_retry_and_failed_request_preserve_persisted_bytes(self) -> None:
        rs.save(self.state_path, self.state)
        first = subprocess.run(self.command(), capture_output=True, text=True)
        self.assertEqual(first.returncode, 0, first.stderr)
        saved = self.state_path.read_bytes()
        retry = subprocess.run(self.command(), capture_output=True, text=True)
        self.assertEqual(retry.returncode, 0, retry.stderr)
        self.assertEqual(retry.stdout, first.stdout)
        self.assertEqual(self.state_path.read_bytes(), saved)
        invalid = subprocess.run(self.command() + ['--link', 'unrelated'], capture_output=True, text=True)
        self.assertNotEqual(invalid.returncode, 0)
        self.assertEqual(self.state_path.read_bytes(), saved)
        event = rs.load(self.state_path)['events'][-1]
        self.assertEqual(event['decisions'][0]['reason'], "The quest's full context; accidental matches")

    def test_source_drift_before_save_prevents_cli_publication(self) -> None:
        rs.save(self.state_path, self.state)
        saved = self.state_path.read_bytes()
        register = rs.register

        def register_with_source_edit(state: JsonObject, spec: JsonObject) -> str:
            result = register(state, spec)
            if spec['role'] == 'amendment':
                self.source.write_text('[]')
            return result

        with patch.object(sys, 'argv', self.command()[1:]), patch.object(rs, 'register', register_with_source_edit):
            with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()), self.assertRaises(SystemExit) as error:
                rs.main()
        self.assertNotEqual(error.exception.code, 0)
        self.assertEqual(self.source.read_text(), '[]')
        self.assertEqual(self.state_path.read_bytes(), saved)


if __name__ == '__main__':
    unittest.main()
