"""Reviewed choices stay tied to complete candidates and source bytes."""
import json
from pathlib import Path
import sys
import tempfile
from typing import Any
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import reviewed_pairing as rp


class ReviewedPairingTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.source = self.root / 'source.json'
        self.source.write_text('[{"text": "Reviewed prose", "script_text": "Choice 1"}]')
        self.path = self.root / 'reviews.json'
        self.cells: dict[str, Any] = dict(accepted=dict(pueblo=dict(
            topic_cell_en='town', witnesses=[dict(source=str(self.source))])))
        candidate: dict[str, Any] = dict(topic_en='snow', source=str(self.source),
            position=1, pairs=[dict(spanish_id='es1', english_id='en1')],
            unclaimed_english=[dict(id='extra')])
        self.refusal: dict[str, Any] = dict(copies=[dict(topic_es='nieve',
            source=str(self.source), position=0, cells=['pueblo'],
            candidates=[candidate, {**candidate, 'topic_en': 'Thirsk'}])])
        self.recovery: dict[str, Any] = dict(refused=dict(nieve=self.refusal), recovered={})
        self.entry: dict[str, str] = dict(topic_es='nieve', topic_en='snow',
            evidence_sha256=rp.basis(self.refusal, self.cells, self.root),
            review='audit.md', reason='Full responses describe snow.')
        self.write()

    def write(self) -> None:
        self.path.write_text(json.dumps(dict(version=1, entries=[self.entry])))

    def inspect(self) -> dict[str, Any]:
        return rp.inspect(self.path, self.recovery, self.cells, self.root)

    def test_accepts_only_selected_complete_candidate_without_mutating_input(self) -> None:
        before = json.dumps(self.recovery)
        accepted = self.inspect()['accepted']['nieve']
        self.assertEqual(accepted['topic_en'], 'snow')
        self.assertEqual(len(accepted['copies'][0]['candidates']), 1)
        self.assertEqual(accepted['copies'][0]['candidates'][0]['unclaimed_english'], [dict(id='extra')])
        self.assertEqual(json.dumps(self.recovery), before)

    def test_changed_prose_or_script_invalidates_review_without_signature_change(self) -> None:
        for text in ('Changed prose', 'Changed script'):
            with self.subTest(text=text):
                self.source.write_text(text)
                report = self.inspect()
                self.assertFalse(report['accepted'])
                self.assertEqual(report['rejected']['nieve']['reason'], 'review evidence changed')

    def test_changed_cells_or_copy_inventory_invalidates_review(self) -> None:
        self.cells['accepted']['pueblo']['topic_cell_en'] = 'different'
        self.assertFalse(self.inspect()['accepted'])
        self.cells['accepted']['pueblo']['topic_cell_en'] = 'town'
        self.refusal['copies'].append(self.refusal['copies'][0])
        self.assertFalse(self.inspect()['accepted'])

    def test_existing_origin_or_absent_candidate_cannot_be_overridden(self) -> None:
        self.recovery['refused'] = {}
        self.assertFalse(self.inspect()['accepted'])
        self.recovery['refused'] = dict(nieve=self.refusal)
        self.entry['topic_en'] = 'missing'
        self.write()
        self.assertFalse(self.inspect()['accepted'])

    def test_duplicate_named_english_copies_and_incomplete_spanish_copies_refused(self) -> None:
        self.refusal['copies'][0]['candidates'].append(self.refusal['copies'][0]['candidates'][0])
        self.entry['evidence_sha256'] = rp.basis(self.refusal, self.cells, self.root)
        self.write()
        self.assertFalse(self.inspect()['accepted'])
        self.refusal['copies'][0]['candidates'].pop()
        self.refusal['copies'].append(dict(topic_es='nieve', source=str(self.source),
                                          position=8, cells=['pueblo'], candidates=[]))
        self.entry['evidence_sha256'] = rp.basis(self.refusal, self.cells, self.root)
        self.write()
        self.assertFalse(self.inspect()['accepted'])

    def test_duplicate_entries_and_malformed_documents_are_errors(self) -> None:
        for document in (dict(version=True, entries=[]), dict(version=1, entries=[{}, self.entry]),
                         dict(version=1, entries=[self.entry, self.entry])):
            self.path.write_text(json.dumps(document))
            with self.assertRaises(ValueError):
                self.inspect()
