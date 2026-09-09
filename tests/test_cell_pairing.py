"""Cell witnesses are advisory evidence, never automatic alignment changes."""
import json
from pathlib import Path
import sys
import tempfile
from typing import Any
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import align
import cell_pairing as cp


def cell(name: str, x: int = 1, **extra: Any) -> dict[str, Any]:
    return dict(type='Cell', name=name, data=dict(flags='', grid=[x, 2]), **extra)


def dialogue(name: str, cells: list[str], prefix: str) -> list[dict[str, Any]]:
    return [dict(type='Dialogue', id=name, dialogue_type='Topic'),
            *[dict(type='DialogueInfo', id=f'{prefix}{i}', speaker_cell=value, text='Text')
              for i, value in enumerate(cells)]]


class CellPairingTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.en = self.root / 'en.json'
        self.es = self.root / 'es.json'

    def write(self, en: list[dict[str, Any]], es: list[dict[str, Any]]) -> None:
        self.en.write_text(json.dumps(en))
        self.es.write_text(json.dumps(es))

    def mapping(self) -> dict[str, Any]:
        return cp.correspondences([self.en], [self.es])

    def report(self) -> dict[str, Any]:
        _, topics, _ = align.scan(align.json_files([str(self.es)]))
        return cp.suggestions([self.en], [self.es], topics,
                              {topic[0] for topic in topics}, {})

    def test_agreed_copies_keep_grid_and_source_witnesses(self) -> None:
        self.write([cell('Snow town'), cell('Snow town', 3)],
                   [cell('Pueblo'), cell('Pueblo'), cell('Pueblo', 3)])
        evidence = self.mapping()['accepted']['pueblo']
        self.assertEqual(evidence['topic_cell_en'], 'snow town')
        self.assertEqual([e['grid'] for e in evidence['witnesses']], [[1, 2], [3, 2]])
        self.assertEqual(len(evidence['witnesses'][0]['spanish']), 2)
        self.assertEqual(evidence['witnesses'][0]['english'][0]['source'], str(self.en.resolve()))

    def test_missing_deleted_conflicting_and_malformed_copies_are_unknown(self) -> None:
        variants: list[list[dict[str, Any]]] = [[], [cell('Town', flags='DELETED')],
            [cell('Town'), cell('Other')],
            [cell('Town'), dict(type='Cell', name='Town', data={})]]
        for english in variants:
            with self.subTest(english=english):
                self.write(english, [cell('Pueblo')])
                self.assertNotIn('pueblo', self.mapping()['accepted'])
        for spanish in ([cell('Pueblo'), cell('Otro')],
                        [cell('Pueblo'), dict(type='Cell', name='Pueblo', data={})],
                        [cell('Pueblo'), dict(type='Cell', name='Other', data=dict(grid=[1, 2]))]):
            self.write([cell('Town')], spanish)
            self.assertNotIn('pueblo', self.mapping()['accepted'])

    def test_reverse_ambiguity_and_interior_coordinates_do_not_supply_a_map(self) -> None:
        self.write([cell('Town'), cell('Town', 3)], [cell('Uno'), cell('Dos', 3)])
        self.assertEqual(self.mapping()['accepted'], {})
        interior = cell('Interior')
        interior['data']['flags'] = 'IS_INTERIOR | HAS_WATER'
        self.write([cell('Town'), interior], [cell('Pueblo')])
        self.assertIn('pueblo', self.mapping()['accepted'])
        self.write([interior], [cell('Pueblo')])
        self.assertEqual(self.mapping()['accepted'], {})

    def test_snow_candidate_has_scores_without_changing_input(self) -> None:
        self.write([cell('Town'), cell('Town2', 3)] + dialogue('snow', ['Town', 'Town2', 'Solstheim'], 'en'),
                   [cell('Pueblo'), cell('Pueblo2', 3)] + dialogue('nieve', ['Pueblo', 'Pueblo2', 'Solstheim'], 'es'))
        before = self.es.read_bytes()
        suggestion = self.report()['suggestions'][0]
        self.assertEqual(suggestion['status'], 'candidate')
        self.assertEqual(suggestion['proposed_topic_en'], 'snow')
        self.assertEqual(suggestion['candidates'][0]['overlap_before'], 1)
        self.assertEqual(suggestion['candidates'][0]['overlap_after'], 3)
        self.assertEqual(suggestion['cells'], ['pueblo', 'pueblo2'])
        self.assertEqual(self.es.read_bytes(), before)

    def test_exact_labels_only_and_bear_wolf_ties_survive(self) -> None:
        self.write([cell('Town')] + dialogue('bears', ['Town'], 'bear')
                   + dialogue('wolves', ['Town'], 'wolf'),
                   [cell('Pueblo')] + dialogue('osos', ['Pueblo'], 'es')
                   + dialogue('prefijo', ['Pue'], 'prefix'))
        suggestions = self.report()['suggestions']
        self.assertEqual(len(suggestions), 1)
        self.assertEqual(suggestions[0]['status'], 'unpaired')
        self.assertEqual(suggestions[0]['failure']['reason'], 'tied_candidates')
        self.assertEqual({c['topic_en'] for c in suggestions[0]['candidates']}, {'bears', 'wolves'})

    def test_reused_id_replacement_is_explicit(self) -> None:
        wrong = dialogue('pligrimage', ['Ghostgate'], 'shared')
        right = dialogue('pilgrimage', ['Ghostgate'], 'shared')
        right[1]['filters'] = [dict(id='Ashlanders')]
        spanish = dialogue('peregrinaje', ['Puerta Espiritual'], 'shared')
        spanish[1]['filters'] = right[1]['filters']
        self.write([cell('Ghostgate')] + wrong + right,
                   [cell('Puerta Espiritual')] + spanish)
        suggestion = self.report()['suggestions'][0]
        self.assertEqual(suggestion['status'], 'replacement')
        self.assertEqual(suggestion['previous_topic_en'], 'pligrimage')
        self.assertEqual(suggestion['proposed_topic_en'], 'pilgrimage')
        self.assertEqual(self.recovery()['recovered'], {})

    def recovery(self, origins: dict[str, list[str]] | None = None) -> dict[str, Any]:
        return cp.recover([self.en], [self.es], self.report(), origins or {})

    def test_recovery_preserves_partial_membership_and_provenance(self) -> None:
        self.write([cell('Town')] + dialogue('law', ['Town', 'Other'], 'en'),
                   [cell('Pueblo')] + dialogue('ley', ['Pueblo'], 'es'))
        before = (self.en.read_bytes(), self.es.read_bytes())
        evidence = self.recovery()['recovered']['ley']['copies'][0]
        self.assertEqual(evidence['source'], str(self.es.resolve()))
        candidate = evidence['candidates'][0]
        self.assertEqual(candidate['source'], str(self.en.resolve()))
        self.assertEqual([(p['spanish_id'], p['english_id']) for p in candidate['pairs']], [('es0', 'en0')])
        self.assertEqual(candidate['unclaimed_english'], [dict(id='en1', position=3)])
        self.assertEqual(self.recovery({'ley': ['existing']})['recovered'], {})
        self.assertEqual((self.en.read_bytes(), self.es.read_bytes()), before)

    def test_recovery_refuses_partial_and_nonunique_info_matches(self) -> None:
        variants: list[tuple[list[str], list[str]]] = [
            (['Town', 'Town2'], ['Pueblo', 'Pueblo2', 'Missing']),
            (['Town', 'Town', 'Town2'], ['Pueblo', 'Pueblo2']),
            (['Town', 'Town2'], ['Pueblo', 'Pueblo', 'Pueblo2'])]
        for en_cells, es_cells in variants:
            with self.subTest(en=en_cells, es=es_cells):
                self.write([cell('Town'), cell('Town2', 3)] + dialogue('snow', en_cells, 'en'),
                           [cell('Pueblo'), cell('Pueblo2', 3)] + dialogue('nieve', es_cells, 'es'))
                self.assertEqual(self.recovery()['recovered'], {})

    def test_recovery_checks_claimed_english_competitors_and_all_spanish_copies(self) -> None:
        self.write([cell('Town')] + dialogue('snow', ['Town'], 'en')
                   + dialogue('other', ['Town'], 'claimed'),
                   [cell('Pueblo')] + dialogue('nieve', ['Pueblo'], 'es')
                   + dialogue('other', ['Town'], 'claimed'))
        self.assertTrue(any(s['status'] == 'candidate' for s in self.report()['suggestions']))
        self.assertEqual(self.recovery()['recovered'], {})
        self.write([cell('Town')] + dialogue('snow', ['Town'], 'en'),
                   [cell('Pueblo')] + dialogue('nieve', ['Pueblo'], 'es')
                   + dialogue('nieve', ['Unknown'], 'copy'))
        self.assertEqual(self.recovery()['recovered'], {})
