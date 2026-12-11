"""The display-neutral markers (tools/links/place_markers.py): a marker lands
only where plain matching already shows the same link alone (PO2)."""
import json
import os
import tempfile
import unittest

from tools.links import expected as ex
from tools.links import place_markers as pm
from tools.tree import protect

TRIE = protect.build_trie(['casa', 'gran casa', 'forastero', 'nerevar', 'nerevarine', 'Mara'])


def link(begin: int, word: str, topic: str) -> ex.Row:
    return ex.Row(ex.LINK, ex.Where('core', ex.DIALOGUE, '1', 'q'), begin, begin + len(word),
                  word, topic)


class PlaceTest(unittest.TestCase):
    def placed(self, text: str, *links: ex.Row, forms: list[ex.Form] | None = None
               ) -> pm.Placed:
        registry = forms or []
        return pm.place(text, links, TRIE, {(f.form, f.target.lower()): f for f in registry},
                        {f.key() for f in registry})

    def test_a_lone_plain_match_is_marked_and_the_shown_text_kept(self) -> None:
        out = self.placed('Mi casa y Mara.', link(3, 'casa', 'casa'), link(10, 'Mara', 'Mara'))
        self.assertEqual(out.text, 'Mi @casa# y @Mara#.')
        self.assertEqual((out.markers, dict(out.skipped), out.rows), (2, {}, {}))

    def test_a_span_change_waits_for_the_flip(self) -> None:
        # D2: plain matching shows only "forastero" of "forasteros".
        out = self.placed('Los forasteros.', link(4, 'forasteros', 'forastero'))
        self.assertEqual((out.text, dict(out.skipped)), ('Los forasteros.', {pm.SPAN: 1}))

    def test_another_topics_overlapping_match_waits_for_the_flip(self) -> None:
        # A window holding "nerevar" but not "nerevarine" shows "nerevar" here.
        out = self.placed('El nerevarine.', link(3, 'nerevarine', 'nerevarine'))
        self.assertEqual(dict(out.skipped), {pm.SHARED: 1})
        out = self.placed('La gran casa.', link(8, 'casa', 'casa'))
        self.assertEqual(dict(out.skipped), {pm.SHARED: 1})

    def test_an_existing_marker_is_left(self) -> None:
        out = self.placed('Mi @casa#.', link(3, 'casa', 'casa'))
        self.assertEqual((out.text, dict(out.skipped)), ('Mi @casa#.', {pm.MARKED: 1}))

    def test_a_registry_form_gives_its_dels_and_row(self) -> None:
        forms = [ex.Form('casa', 0, 'hogar'), ex.Form('casa', 1, 'casa')]
        out = self.placed('Mi casa.', link(3, 'casa', 'casa'), forms=forms)
        self.assertEqual((out.text, out.rows), ('Mi @casa\x7f#.', {'casa*': 'casa'}))

    def test_raw_positions_skip_the_markers(self) -> None:
        shown = ex.render('Un @forastera# y casa.')
        self.assertEqual([pm.raw_at(shown, p) for p in (0, 3, 13, 15)], [0, None, 15, 17])


class JournalPlacesTest(unittest.TestCase):
    def test_a_quest_name_is_never_a_place_a_marker_may_land(self) -> None:
        """Intent: journal markers land in entry bodies alone.
        Why it exists: a quest name shows its marks literally (protect.links_text),
        so C4 must never offer one to `place`.
        Scenario: a journal with a quest name and one entry."""
        journal = [{'type': 'Dialogue', 'id': 'MS_Casa'},
                   {'type': 'DialogueInfo', 'id': '1', 'text': 'La casa',
                    'data': {'dialogue_type': 'Journal'}, 'quest_state': 'Name'},
                   {'type': 'DialogueInfo', 'id': '2', 'text': 'Llegué a la casa.',
                    'data': {'dialogue_type': 'Journal'}}]
        handle, path = tempfile.mkstemp(suffix='.json')
        self.addCleanup(os.unlink, path)
        with os.fdopen(handle, 'w', encoding='utf-8') as out:
            json.dump(journal, out)
        places = pm.live_places([path], ex.JOURNAL)
        self.assertEqual(places, {(ex.JOURNAL, '2', 'ms_casa'): (path, 2)})


if __name__ == '__main__':
    unittest.main()
