import shutil
import tempfile
import unittest
from collections.abc import Mapping
from pathlib import Path
from unittest import mock

from tools import layout
from tools.links import link_oracle
from tools.tree import protect

ROOT = layout.tree().root
HAVE_ENGINE = ((ROOT / link_oracle.REFERENCE / link_oracle.ENGINE_SOURCES[0]).is_file()
               and any(shutil.which(name) for name in link_oracle.COMPILERS))
NEEDS = 'needs references/openmw (just fetch-references) and a C++ compiler (nix develop)'

Plain = tuple[int, int, str]


def engine(ids: list[str], texts: list[str], forms: Mapping[str, str] | None = None) -> list[list[Plain]]:
    """What the engine acts on in each text, every id being a live topic."""
    topics = {protect.engine_fold(name) for name in ids}
    found = link_oracle.engine_matches(ids, forms or {}, texts)
    return [[(begin, end, topic) for begin, end, topic, _ in link_oracle.acted_on(matches, topics)]
            for matches in found]


def copy(ids: list[str], texts: list[str], forms: Mapping[str, str] | None = None) -> list[list[Plain]]:
    trie = protect.build_trie(ids)
    return [protect.hyperlinks(text, trie, forms or {}) for text in texts]


@unittest.skipUnless(HAVE_ENGINE, NEEDS)
class EngineMatchesTest(unittest.TestCase):
    """What OpenMW's own matcher answers, through the driver."""

    def test_a_capital_outside_a_to_z_matches_only_itself(self) -> None:
        # Intent: the engine, not our copy of it, says which case links.
        # Why it exists: release 0.0.9 shipped the id "Órdenes" under lines
        # that said "órdenes"; the copy folded "Ó" and every check passed.
        found = link_oracle.engine_matches(
            ['órdenes', 'Columbrete-Élfico'], {},
            ['Discutamos tus órdenes.', 'Órdenes nuevas.',
             'Un COLUMBRETE-Élfico.', 'Un columbrete-élfico.'])
        self.assertEqual(found, [[(15, 22, 'órdenes', False)], [],
                                 [(3, 20, 'columbrete-Élfico', False)], []])

    def test_an_explicit_link_spans_its_marks_in_characters(self) -> None:
        # The engine answers in bytes; "Ó" is two of them and one character.
        found = link_oracle.engine_matches(
            ['órdenes'], {'Órdenes': 'órdenes'}, ['Así: @Órdenes# del capitán.'])
        self.assertEqual(found, [[(5, 14, 'órdenes', True)]])

    def test_an_id_matches_whatever_its_record_type(self) -> None:
        # The engine seeds every Dialogue record, a Voice id like "Alarm"
        # too (DialogueManager::getKeywordSearch). The driver is handed ids,
        # never the copy's notion of a topic (plan/261113-1855/D1).
        self.assertEqual(engine(['Alarm'], ['Suena la alarma.']), [[(9, 14, 'alarm')]])

    def test_a_match_that_names_no_live_topic_is_not_acted_on(self) -> None:
        # The matcher answers for a mark naming nothing and for a Voice id;
        # the engine teaches neither. The Voice id still takes the span of
        # the topic "ala" under it, so that topic is missing, as in the game.
        found = link_oracle.engine_matches(
            ['Alarm', 'ala', 'vivec'], {}, ['Una @marca# de Vivec.', 'Suena la alarma.'])
        self.assertEqual(found, [[(4, 11, 'marca', True), (15, 20, 'vivec', False)],
                                 [(9, 14, 'alarm', False)]])
        topics = {'ala', 'vivec'}
        self.assertEqual([link_oracle.acted_on(matches, topics) for matches in found],
                         [[(15, 20, 'vivec', False)], []])

    def test_many_texts_are_answered_in_order(self) -> None:
        texts = ['Vivec.', '', 'Nada.', 'Vivec y Vivec.']
        self.assertEqual(engine(['Vivec'], texts),
                         [[(0, 5, 'vivec')], [], [], [(0, 5, 'vivec'), (8, 13, 'vivec')]])

    def test_a_text_may_hold_newlines_and_tabs(self) -> None:
        self.assertEqual(engine(['Vivec'], ['uno\nVivec\tdos\r\nVivec']),
                         [[(4, 9, 'vivec'), (15, 20, 'vivec')]])


FIXTURE_IDS = ['órdenes', 'Columbrete-Élfico', 'gremio de luchadores', 'maestro del gremio',
               'sanador', 'entrega', 'vivec']
FIXTURE_FORMS = {'Órdenes': 'órdenes', 'sanadora': 'sanador'}
FIXTURE_TEXTS = [
    'Discutamos tus órdenes.',
    'Órdenes nuevas.',
    '@Órdenes# del capitán, y más órdenes.',
    'Un Columbrete-Élfico y un columbrete-élfico.',
    'Me ascendió a maestro del Gremio de Luchadores.',
    'Habla con la sanadora, o con la @sanadora#.',
    'Sjoring Corazón-de-Vivec, el sanador.',
    'dijo "Vivec" (Vivec) [Vivec] \'Vivec\'\nVivec\tVivec',
    'Una @marca# que no nombra nada, y la entrega.',
    '',
]


@unittest.skipUnless(HAVE_ENGINE, NEEDS)
class CopyAgainstEngineTest(unittest.TestCase):
    """The Python copy answers as the engine does, and a wrong copy shows."""

    def test_the_copy_agrees_with_the_engine(self) -> None:
        self.assertEqual(copy(FIXTURE_IDS, FIXTURE_TEXTS, FIXTURE_FORMS),
                         engine(FIXTURE_IDS, FIXTURE_TEXTS, FIXTURE_FORMS))

    def planted(self) -> None:
        self.assertNotEqual(copy(FIXTURE_IDS, FIXTURE_TEXTS, FIXTURE_FORMS),
                            engine(FIXTURE_IDS, FIXTURE_TEXTS, FIXTURE_FORMS))

    def test_a_copy_that_folds_every_capital_differs(self) -> None:
        # The 0.0.9 fault, planted (plan/261113-1855/PO2).
        with mock.patch.object(protect, 'engine_fold', str.lower):
            self.planted()

    def test_a_copy_that_resolves_overlaps_leftmost_first_differs(self) -> None:
        def leftmost(matches: list[Plain]) -> list[Plain]:
            out: list[Plain] = []
            for match in matches:
                if not out or match[0] >= out[-1][1]:
                    out.append(match)
            return out
        with mock.patch.object(protect, 'resolve_overlaps', leftmost):
            self.planted()

    def test_a_copy_that_misses_a_separator_differs(self) -> None:
        with mock.patch.object(protect, 'LINK_SEPARATORS', protect.LINK_SEPARATORS.replace('[', '')):
            self.planted()


class BuildTest(unittest.TestCase):
    def test_a_missing_reference_tree_is_an_error_not_a_skip(self) -> None:
        # plan/261113-1855/D4: a check that skips the engine is how a wrong
        # copy ships.
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaisesRegex(link_oracle.OracleError, 'fetch-references'):
                link_oracle.binary(Path(folder))

    def test_an_answer_out_of_form_is_an_error(self) -> None:
        with self.assertRaises(link_oracle.OracleError):
            link_oracle.parsed(b'1\nnot a match\n', [b'x'])
        with self.assertRaises(link_oracle.OracleError):
            link_oracle.parsed(b'0\n0\n', [b'x'])


if __name__ == '__main__':
    unittest.main()
