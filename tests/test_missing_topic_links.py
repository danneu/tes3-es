"""Behavioral tests for advisory missing topic links, including run 39's defect."""
import csv
import io
import json
from pathlib import Path
import sys
import tempfile
from typing import Any
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import missing_topic_links as ml


class MissingTopicLinksTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.src = self.root / 'src'
        self.src.mkdir()
        self.en = self.root / 'english.json'
        self.table = self.root / 'aligned.tsv'
        self.batch = self.root / 'batch.json'
        self.current = 'Mis ancestros elfos.'
        self.records: list[dict[str, Any]] = [
            dict(type='Dialogue', id='ancestros elfos', dialogue_type='Topic'),
            dict(type='DialogueInfo', id='answer', speaker_id='Athellor', text='Sí.'),
            dict(type='Dialogue', id='noción absurda', dialogue_type='Topic'),
            dict(type='DialogueInfo', id='17893171522351311733', speaker_id='Athellor',
                 text=self.current)]
        self.write_source()
        english = [dict(record) for record in self.records]
        english[0]['id'] = 'Elven Ancestry'
        english[2]['id'] = 'absurd notion'
        english[3]['text'] = 'My Elven Ancestry.'
        self.en.write_text(json.dumps(english))
        self.write_table()
        self.write_batch('Mi ascendencia élfica.')

    def write_source(self) -> None:
        (self.src / 'topics.json').write_text(json.dumps(self.records))

    def write_table(self, extra: list[str] | None = None) -> None:
        stream = io.StringIO()
        writer = csv.writer(stream, delimiter='\t', quoting=csv.QUOTE_NONE)
        writer.writerow(['type', 'id', 'field', 'en', 'es', 'topic'])
        writer.writerow(['DialogueInfo', '17893171522351311733', 'text',
                         'My Elven Ancestry.', self.current, 'noción absurda'])
        if extra:
            writer.writerow(extra)
        self.table.write_text(stream.getvalue())

    def write_batch(self, text: str) -> None:
        self.batch.write_text(json.dumps([dict(type='DialogueInfo',
            id='17893171522351311733', field='text', meta=dict(topic='noción absurda'),
            en='Untrusted batch English', es_new=text)]))

    def inspect(self, proposed: bool = True) -> dict[str, Any]:
        return ml.inspect(self.table, [self.src], [self.en], [self.batch] if proposed else [])

    def test_cell_suggestions_preserve_findings_and_detect_late_cell_drift(self) -> None:
        before = self.inspect()
        self.records.extend([
            dict(type='Cell', name='Pueblo', data=dict(flags='', grid=[1, 2])),
            dict(type='Dialogue', id='nieve', dialogue_type='Topic'),
            dict(type='DialogueInfo', id='snow-es', speaker_cell='Pueblo', text='Nieve.')])
        self.write_source()
        english = json.loads(self.en.read_bytes())
        english.extend([
            dict(type='Cell', name='Town', data=dict(flags='', grid=[1, 2])),
            dict(type='Dialogue', id='snow', dialogue_type='Topic'),
            dict(type='DialogueInfo', id='snow-en', speaker_cell='Town', text='Snow.')])
        self.en.write_text(json.dumps(english))
        report = self.inspect()
        self.assertEqual(report['findings'], before['findings'])
        self.assertIn('nieve', report['unmapped_topics'])
        self.assertEqual(report['cell_pairing']['suggestions'][0]['proposed_topic_en'], 'snow')
        self.assertNotIn('nieve', report['diagnostic_unmapped_topics'])
        self.assertEqual(report['cell_recovery']['recovered']['nieve']['topic_en'], 'snow')
        table = self.table.read_text()
        self.table.write_text(table.replace('My Elven Ancestry.', 'My Elven Ancestry and snow.'))
        expanded = self.inspect()
        self.assertEqual({finding['topic_es'] for finding in expanded['findings']},
                         {'ancestros elfos', 'nieve'})
        self.write_batch('Mis ancestros elfos y nieve.')
        self.assertEqual(self.inspect()['count'], 0)
        # An unclaimed English response for Athellor must not supply eligibility.
        self.records[-1]['speaker_id'] = 'SomeoneElse'
        self.write_source()
        english[-1]['speaker_id'] = 'SomeoneElse'
        english.append(dict(type='DialogueInfo', id='unclaimed', speaker_id='Athellor',
                            text='Snow.', speaker_cell='Other'))
        self.en.write_text(json.dumps(english))
        self.write_batch('Mis ancestros elfos.')
        partial = self.inspect()
        self.assertIn('nieve', partial['cell_recovery']['recovered'])
        self.assertEqual(partial['count'], 0)
        original = ml.cell_pairing.suggestions
        def change(*args: Any, **kwargs: Any) -> dict[str, Any]:
            result = original(*args, **kwargs)
            self.records[-3]['name'] = 'Changed town'
            self.write_source()
            return result
        with patch.object(ml.cell_pairing, 'suggestions', side_effect=change):
            with self.assertRaisesRegex(ValueError, 'inputs changed'):
                self.inspect()

    def test_report_exposes_pairing_failures_without_hiding_findings(self) -> None:
        self.records.extend([
            dict(type='Dialogue', id='sin pareja', dialogue_type='Topic'),
            dict(type='DialogueInfo', id='new-es-id', speaker_id='Unique', text='Texto.')])
        self.write_source()
        report = self.inspect()
        self.assertEqual(report['count'], 1)
        self.assertIn('sin pareja', report['unmapped_topics'])
        failure = next(f for f in report['pairing_failures'] if f['topic_es'] == 'sin pareja')
        self.assertEqual(failure['reason'], 'no_overlap')
        self.assertEqual(failure['signature_count'], 1)
        self.assertEqual(failure['candidates'], [])

    def test_run39_inherited_and_proposed_gap_then_correction(self) -> None:
        for text in ('Mis ancestros élficos.', 'Mi ascendencia élfica.'):
            self.write_batch(text)
            report = self.inspect()
            self.assertTrue(report['advisory'])
            self.assertEqual(report['count'], 1)
            finding = report['findings'][0]
            self.assertEqual((finding['topic_en'], finding['topic_es']),
                             ('Elven Ancestry', 'ancestros elfos'))
            self.assertFalse(finding['already_missing'])
        self.write_batch('Mis ANCESTROS ELFOS.')
        self.assertEqual(self.inspect()['count'], 0)
        self.current = 'Mis ancestros élficos.'
        self.records[3]['text'] = self.current
        self.write_source()
        self.write_table()
        self.assertTrue(self.inspect(False)['findings'][0]['already_missing'])

    def test_unrelated_speaker_and_deleted_response_do_not_suggest_link(self) -> None:
        self.records[1]['speaker_id'] = 'Falco Galenus'
        self.write_source()
        self.assertEqual(self.inspect()['count'], 0)
        self.records[1]['speaker_id'] = 'Athellor'
        self.records[1]['flags'] = 'DELETED'
        # Use the record form recognized by the shared scanner.
        self.records[1]['deleted'] = True
        self.write_source()
        self.assertEqual(self.inspect()['count'], 0)

    def test_exact_topic_identity_and_word_boundaries(self) -> None:
        self.write_table(['DialogueInfo', '17893171522351311733', 'text',
                          'No ancestry mention.', 'Otro.', 'otra'])
        self.assertEqual(self.inspect()['count'], 1)
        content = self.table.read_text().replace('My Elven Ancestry.', 'My Elven Ancestryish.')
        self.table.write_text(content)
        self.assertEqual(self.inspect()['count'], 0)

    def test_missing_english_reported_and_stale_spanish_refused(self) -> None:
        self.table.write_text(self.table.read_text().replace('My Elven Ancestry.', ''))
        self.assertEqual(len(self.inspect()['skipped']), 1)
        self.write_table()
        self.records[3]['text'] = 'Changed source'
        self.write_source()
        with self.assertRaisesRegex(ValueError, 'stale Spanish'):
            self.inspect()

    def test_duplicate_foreign_and_noncore_proposals_refused(self) -> None:
        items = json.loads(self.batch.read_text())
        self.batch.write_text(json.dumps(items * 2))
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            self.inspect()
        items[0]['meta']['topic'] = 'other'
        self.batch.write_text(json.dumps(items))
        with self.assertRaisesRegex(ValueError, 'absent'):
            self.inspect()
        items[0]['scope'] = 'mod'
        self.batch.write_text(json.dumps(items))
        with self.assertRaisesRegex(ValueError, 'core'):
            self.inspect()

    def test_overlapping_topics_are_separate_candidates(self) -> None:
        self.records.extend([
            dict(type='Dialogue', id='elfos', dialogue_type='Topic'),
            dict(type='DialogueInfo', id='short-answer', speaker_id='Athellor', text='Sí.')])
        self.write_source()
        english = json.loads(self.en.read_text())
        english.extend([
            dict(type='Dialogue', id='Elven', dialogue_type='Topic'),
            dict(type='DialogueInfo', id='short-answer', speaker_id='Athellor', text='Yes.')])
        self.en.write_text(json.dumps(english))
        self.assertEqual({f['topic_en'] for f in self.inspect()['findings']},
                         {'Elven', 'Elven Ancestry'})

    def test_books_skipped_and_cli_findings_exit_zero(self) -> None:
        items = json.loads(self.batch.read_text())
        items.append(dict(type='Book', id='book', field='text', es_new='Texto.'))
        self.batch.write_text(json.dumps(items))
        self.assertEqual(self.inspect()['skipped_books'], 1)
        from contextlib import redirect_stdout
        stream = io.StringIO()
        with redirect_stdout(stream):
            code = ml.main(['--aligned', str(self.table), '--src', str(self.src),
                            '--en', str(self.en), '--batch', str(self.batch)])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(stream.getvalue())['count'], 1)

    def add_npc(self, **attributes: Any) -> None:
        self.records.append(dict(type='Npc', id='ATHELLOR', **attributes))
        self.write_source()

    def test_known_actor_rejects_generic_filters_including_empty_faction(self) -> None:
        self.add_npc(race='High Elf', **{'class': 'Noble', 'faction': ''})
        self.records[1]['speaker_id'] = ''
        for field, value in [('speaker_race', 'Nord'), ('speaker_class', 'Savant'),
                             ('speaker_faction', 'Temple')]:
            with self.subTest(field=field):
                self.records[1][field] = value
                self.write_source()
                report = self.inspect()
                self.assertEqual(report['count'], 0)
                self.assertEqual(len(report['suppressed']), 1)
                self.assertEqual(report['actor_profiles']['athellor']['known']['speaker_faction'], '')
                del self.records[1][field]
        self.records[1]['speaker_race'] = 'HIGH ELF'
        self.write_source()
        self.assertEqual(self.inspect()['count'], 1)

    def test_named_response_restricts_generic_line_and_checks_both_sides(self) -> None:
        self.add_npc(race='High Elf')
        self.records[3]['speaker_id'] = ''
        self.records[3]['speaker_race'] = 'Nord'
        self.write_source()
        self.assertEqual(self.inspect()['count'], 0)
        self.records[3]['speaker_race'] = ''
        self.records[1]['speaker_race'] = 'Nord'
        self.write_source()
        self.assertEqual(self.inspect()['count'], 0)
        self.records[1]['speaker_race'] = 'High Elf'
        self.write_source()
        self.assertEqual(self.inspect()['count'], 1)

    def test_missing_partial_and_conflicting_profiles_retain_uncertainty(self) -> None:
        self.records[1]['speaker_id'] = ''
        self.records[1]['speaker_race'] = 'Nord'
        self.write_source()
        self.assertEqual(self.inspect()['count'], 1)
        self.add_npc(faction='')
        self.assertEqual(self.inspect()['count'], 1)
        self.add_npc(race='High Elf')
        self.assertEqual(self.inspect()['count'], 1)  # other copy lacks race
        self.records[-2]['race'] = 'Nord'
        self.write_source()
        self.assertEqual(self.inspect()['count'], 1)  # disagreement is not load order
        self.records[-2]['race'] = 'High Elf'
        self.write_source()
        self.assertEqual(self.inspect()['count'], 0)

    def test_deleted_npc_copy_does_not_assert_attributes(self) -> None:
        self.records[1]['speaker_id'] = ''
        self.records[1]['speaker_race'] = 'Nord'
        self.add_npc(race='High Elf')
        self.assertEqual(self.inspect()['count'], 0)
        self.add_npc(flags='DELETED')
        report = self.inspect()
        self.assertEqual(report['count'], 1)
        self.assertEqual(report['actor_profiles']['athellor']['known'], {})

    def test_generic_filters_and_explicit_sex_constraints_still_apply(self) -> None:
        self.records[1]['speaker_id'] = ''
        self.records[3]['speaker_id'] = ''
        self.records[1]['speaker_class'] = 'Savant'
        self.records[3]['speaker_class'] = 'Noble'
        self.write_source()
        self.assertEqual(self.inspect()['count'], 0)
        self.records[3]['speaker_class'] = ''
        self.records[1]['data'] = {'speaker_sex': 'Female'}
        self.records[3]['data'] = {'speaker_sex': 'Male'}
        self.write_source()
        self.assertEqual(self.inspect()['count'], 0)
        self.records[3]['data'] = {'speaker_sex': 'Any'}
        self.write_source()
        self.assertEqual(self.inspect()['count'], 1)

    def add_creature(self, **attributes: Any) -> None:
        self.records.append(dict(type='Creature', id='ATHELLOR', **attributes))
        self.write_source()

    def test_creature_requires_explicit_ids_on_both_sides(self) -> None:
        self.add_creature()
        self.assertEqual(self.inspect()['count'], 1)
        self.records[1]['speaker_id'] = ''
        self.write_source()
        report = self.inspect()
        self.assertEqual(report['count'], 0)
        self.assertEqual(len(report['suppressed']), 1)
        self.assertEqual(report['actor_profiles']['athellor']['kind'], 'Creature')
        self.records[1]['speaker_id'] = 'Athellor'
        self.records[3]['speaker_id'] = ''
        self.write_source()
        self.assertEqual(self.inspect()['count'], 0)
        self.records[3]['speaker_id'] = 'Someone else'
        self.write_source()
        self.assertEqual(self.inspect()['count'], 0)

    def test_named_creature_ignores_npc_filters(self) -> None:
        self.add_creature()
        for field in ('speaker_race', 'speaker_class', 'speaker_faction'):
            self.records[1][field] = 'one'
            self.records[3][field] = 'two'
        self.records[1]['data'] = {'speaker_sex': 'Female'}
        self.records[3]['data'] = {'speaker_sex': 'Male'}
        self.write_source()
        report = self.inspect()
        self.assertEqual(report['count'], 1)
        self.assertEqual(report['actor_profiles']['athellor']['known'], {})

    def test_uncertain_actor_kind_retains_generic_candidates(self) -> None:
        self.records[1]['speaker_id'] = ''
        self.write_source()
        self.assertEqual(self.inspect()['count'], 1)
        self.add_creature()
        self.assertEqual(self.inspect()['count'], 0)
        self.add_npc(race='Nord')
        report = self.inspect()
        self.assertEqual(report['count'], 1)
        self.assertEqual(report['actor_profiles']['athellor']['kind'], 'unknown')
        self.records.pop()
        self.add_creature(flags='DELETED')
        self.assertEqual(self.inspect()['count'], 1)

    def test_multiple_agreeing_creature_copies_and_input_drift(self) -> None:
        self.records[1]['speaker_id'] = ''
        self.add_creature()
        self.add_creature()
        self.assertEqual(self.inspect()['count'], 0)
        original = ml.actor_profiles
        def change(sources: list[Path]) -> dict[str, dict[str, Any]]:
            profiles = original(sources)
            self.records[-1]['flags'] = 'DELETED'
            self.write_source()
            return profiles
        with patch.object(ml, 'actor_profiles', side_effect=change):
            with self.assertRaisesRegex(ValueError, 'inputs changed'):
                self.inspect()

    def test_read_only_and_input_drift_refused(self) -> None:
        before = {path: path.read_bytes() for path in self.root.rglob('*') if path.is_file()}
        self.inspect()
        self.assertEqual(before, {path: path.read_bytes() for path in self.root.rglob('*') if path.is_file()})
        original = ml.tc.english_ids
        def change(paths: list[str], signatures: list[ml.align.Topic],
                   failures: list[dict[str, Any]] | None = None) -> dict[str, list[str]]:
            result = original(paths, signatures, failures)
            self.en.write_text('[]')
            return result
        with patch.object(ml.tc, 'english_ids', side_effect=change):
            with self.assertRaisesRegex(ValueError, 'inputs changed'):
                self.inspect()

    def test_reviewed_ambiguity_enables_findings_and_review_file_drift_is_refused(self) -> None:
        import reviewed_pairing as rp
        self.records.extend([
            dict(type='Cell', name='Pueblo', data=dict(flags='', grid=[1, 2])),
            dict(type='Dialogue', id='nieve', dialogue_type='Topic'),
            dict(type='DialogueInfo', id='snow-es', speaker_cell='Pueblo', text='Nieve.'),
            dict(type='Dialogue', id='Thirsk', dialogue_type='Topic'),
            dict(type='DialogueInfo', id='claimed', speaker_cell='Town', text='Thirsk.')])
        self.write_source()
        english = json.loads(self.en.read_bytes())
        english.extend([
            dict(type='Cell', name='Town', data=dict(flags='', grid=[1, 2])),
            dict(type='Dialogue', id='snow', dialogue_type='Topic'),
            dict(type='DialogueInfo', id='snow-en', speaker_cell='Town', text='Snow.'),
            *self.records[-2:]])
        self.en.write_text(json.dumps(english))
        self.table.write_text(self.table.read_text().replace('My Elven Ancestry.', 'Snow.'))
        before = self.inspect()
        self.assertEqual(before['count'], 0)
        review = self.root / 'review.json'
        review.write_text(json.dumps(dict(version=1, entries=[dict(topic_es='nieve', topic_en='snow',
            evidence_sha256=rp.basis(before['cell_recovery']['refused']['nieve'],
                                    before['cell_pairing']['correspondences'], ml.ROOT),
            review='audit.md', reason='Snow context reviewed.')])))
        after = ml.inspect(self.table, [self.src], [self.en], [self.batch], review)
        self.assertEqual([f['topic_es'] for f in after['findings']], ['nieve'])
        self.assertIn('nieve', after['unmapped_topics'])
        self.assertNotIn('nieve', after['diagnostic_unmapped_topics'])
        original = rp.inspect
        def change(*args: Any, **kwargs: Any) -> dict[str, Any]:
            result = original(*args, **kwargs)
            review.write_text('{}')
            return result
        with patch.object(rp, 'inspect', side_effect=change):
            with self.assertRaisesRegex(ValueError, 'inputs changed'):
                ml.inspect(self.table, [self.src], [self.en], [self.batch], review)


if __name__ == '__main__':
    unittest.main()
