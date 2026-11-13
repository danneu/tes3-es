"""Failure evidence must describe matching without changing its decisions."""
from typing import Any
import unittest

from tools.tree import align


def topic(name: str, signatures: list[str], prefix: str = '') -> align.Topic:
    return (name, 'Topic', [(f'{prefix or name}-{i}', signature, '', '')
                            for i, signature in enumerate(signatures)])


class PairingDiagnosticTests(unittest.TestCase):
    def test_regenerated_ids_and_translated_cells_remain_unpaired(self) -> None:
        def signature(cell: str) -> str:
            return align.info_sig(dict(speaker_cell=cell))
        english = [topic('snow', [signature(c) for c in ('', 'Skaal Village',
            'Fort Frostmoth', 'Raven Rock', 'Solstheim')])]
        spanish = [topic('nieve', [signature(c) for c in ('', 'Poblado Skaal',
            'Fuerte Frostmoth', 'Roca del Cuervo', 'Solstheim')])]
        failures: list[dict[str, Any]] = []
        self.assertEqual(align.pair_topics(english, spanish, failures), [])
        self.assertEqual(failures[0]['reason'], 'below_threshold')
        self.assertEqual(failures[0]['best_overlap'], 2)
        self.assertEqual(failures[0]['signature_count'], 5)
        self.assertEqual(failures[0]['candidates'][0]['topic_en'], 'snow')

    def test_ties_keep_all_candidates_and_take_precedence_over_threshold(self) -> None:
        english = [topic('snow', ['a']), topic('Captain Carius', ['a']), topic('other', ['z'])]
        spanish = [topic('nieve', ['a', 'b', 'c'])]
        failures: list[dict[str, Any]] = []
        self.assertEqual(align.pair_topics(english, spanish, failures), [])
        self.assertEqual(failures[0]['reason'], 'tied_candidates')
        self.assertEqual({c['topic_en'] for c in failures[0]['candidates']}, {'snow', 'Captain Carius'})
        self.assertTrue(all(c['best'] for c in failures[0]['candidates']))

    def test_structural_matches_remain_competitors_but_id_matches_do_not(self) -> None:
        english = [topic('first', ['a', 'b']), topic('second', ['a']), topic('claimed', ['a'], 'shared')]
        spanish = [topic('uno', ['a', 'b']), topic('dos', ['a']), topic('ocupado', ['a'], 'shared')]
        failures: list[dict[str, Any]] = []
        pairs = align.pair_topics(english, spanish, failures)
        self.assertEqual(pairs, align.pair_topics(english, spanish))
        self.assertEqual(set(pairs), {(2, 2), (0, 0)})
        self.assertEqual(failures[0]['topic_es'], 'dos')
        self.assertEqual({c['topic_en'] for c in failures[0]['candidates']}, {'first', 'second'})

    def test_stage_three_claims_an_english_topic_once(self) -> None:
        # Town-wide lines share their signature with every topic of the town:
        # "little advice" covers all of "pequeño consejo" and half of "nieve".
        english = [topic('little advice', ['town', 'fort']), topic('snow', ['z'])]
        spanish = [topic('nieve', ['town', 'hut']), topic('pequeño consejo', ['town', 'fort'])]
        failures: list[dict[str, Any]] = []
        self.assertEqual(align.pair_topics(english, spanish, failures), [(1, 0)])
        self.assertEqual([(f['topic_es'], f['reason']) for f in failures], [('nieve', 'claimed')])

    def test_stage_three_pairs_none_of_an_equal_claim(self) -> None:
        english = [topic('little advice', ['town', 'fort'])]
        spanish = [topic('nieve', ['town']), topic('lobos', ['fort'])]
        failures: list[dict[str, Any]] = []
        self.assertEqual(align.pair_topics(english, spanish, failures), [])
        self.assertEqual([f['reason'] for f in failures], ['claimed', 'claimed'])

    def test_no_overlap_and_duplicate_names_have_explicit_evidence(self) -> None:
        english = [topic('Advancement', ['a']), topic('Advancement', ['a'], 'copy')]
        spanish = [topic('Avance', ['a']), topic('sin respuesta', [])]
        failures: list[dict[str, Any]] = []
        self.assertEqual(align.pair_topics(english, spanish, failures), [])
        self.assertEqual(failures[0]['reason'], 'tied_candidates')
        self.assertEqual(len({c['english_topic_index'] for c in failures[0]['candidates']}), 2)
        self.assertEqual(failures[1]['reason'], 'no_overlap')
        self.assertEqual(failures[1]['candidates'], [])
