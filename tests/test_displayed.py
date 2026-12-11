"""The links the game displays (tools/links/displayed.py): the shown text,
each link's place in it and target, per set of topics a window holds."""
import shutil
import unittest

from tools import layout
from tools.links import displayed as dp
from tools.links import link_oracle
from tools.tree import protect

ROOT = layout.tree().root
HAVE_ENGINE = ((ROOT / link_oracle.REFERENCE / link_oracle.ENGINE_SOURCES[0]).is_file()
               and any(shutil.which(name) for name in link_oracle.COMPILERS))
NEEDS = 'needs references/openmw (just fetch-references) and a C++ compiler (nix develop)'


class DisplayedTest(unittest.TestCase):
    """`displayed` is `Response::write` in characters."""

    def test_a_marker_shows_its_name_and_links_only_a_held_topic(self) -> None:
        text = 'Hola, @forastera#. Vivec y @nada#.'
        matches = [(6, 17, 'forastero', True), (19, 24, 'vivec', False), (27, 33, 'nada', True)]
        self.assertEqual(link_oracle.displayed(text, matches, {'forastero', 'vivec'}),
                         ('Hola, forastera. Vivec y nada.', [(6, 15, 'forastero'),
                                                            (17, 22, 'vivec')]))
        self.assertEqual(link_oracle.displayed(text, matches, set()),
                         ('Hola, forastera. Vivec y nada.', []))

    def test_pseudo_asterisks_are_not_shown(self) -> None:
        self.assertEqual(link_oracle.displayed('@a\x7f\x7f#', [(0, 5, 'a', True)], {'a'}),
                         ('a', [(0, 1, 'a')]))


class GroupsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.trie = protect.build_trie(['gran casa', 'casa', 'gran', 'vivec', 'forastero'])

    def test_overlapping_matches_join_and_each_run_stands_alone(self) -> None:
        # "casa" twice is two groups: each run shows what the window's
        # topics among its own make it show, whatever the other shows.
        text = 'La gran casa, la casa de Vivec.'
        every = frozenset({'gran casa', 'casa', 'gran', 'vivec'})
        self.assertEqual(dp.groups(text, self.trie, {}, every),
                         [(3, 12, ('casa', 'gran', 'gran casa')), (17, 21, ('casa',)),
                          (25, 30, ('vivec',))])
        # A window that cannot hold "gran casa" never seeds it.
        self.assertEqual(dp.groups('La gran casa.', self.trie, {},
                                   frozenset({'gran', 'casa'})),
                         [(3, 7, ('gran',)), (8, 12, ('casa',))])

    def test_a_marker_is_a_group_of_its_target(self) -> None:
        text = 'Una @forastera# y un forastero.'
        self.assertEqual(dp.groups(text, self.trie, {'forastera': 'forastero'},
                                   frozenset({'forastero'})),
                         [(4, 15, ('forastero',)), (21, 30, ('forastero',))])
        self.assertEqual(dp.groups('Una @nadie#.', self.trie, {}, frozenset({'forastero'})), [])

    def test_a_forced_topic_is_in_every_subset(self) -> None:
        self.assertEqual(dp.subsets(('a', 'b'), frozenset()), [(), ('a',), ('b',), ('a', 'b')])
        self.assertEqual(dp.subsets(('a', 'b'), frozenset({'b'})), [('b',), ('a', 'b')])

    def test_a_position_falls_in_the_shown_text(self) -> None:
        text = 'Una @forastera# y un forastero.'
        tokens = [(4, 15, 'forastero', True)]
        self.assertEqual([dp.shown_at(p, text, tokens) for p in (0, 4, 8, 15, 21)],
                         [0, 4, 4, 13, 19])


@unittest.skipUnless(HAVE_ENGINE, NEEDS)
class ViewsTest(unittest.TestCase):
    """The engine answers each view with only its topics seeded."""

    def test_a_longer_topic_the_window_lacks_hides_no_shorter_one(self) -> None:
        text = 'La gran casa.'
        found = link_oracle.engine_views({}, [(['gran casa', 'casa'], text), (['casa'], text)])
        self.assertEqual(found, [[(3, 12, 'gran casa', False)], [(8, 12, 'casa', False)]])

    def test_display_lists_every_view_of_every_group(self) -> None:
        trie = protect.build_trie(['gran casa', 'casa', 'vivec'])
        item = dp.Text(dp.DIALOGUE, '1', 'saludo', '@Vivec# y la gran casa.',
                       frozenset({'gran casa', 'casa', 'vivec'}), frozenset({'casa'}))
        written = {'gran casa': 'gran casa', 'casa': 'casa', 'vivec': 'Vivec'}
        [shown] = dp.display([item], trie, {}, written)
        self.assertEqual(shown.shown, 'Vivec y la gran casa.')
        self.assertEqual([(v.group, v.seeded, v.spans) for v in shown.views], [
            ((0, 5, ('vivec',)), (), []),
            ((0, 5, ('vivec',)), ('vivec',), [(0, 5, 'vivec')]),
            ((11, 20, ('casa', 'gran casa')), ('casa',), [(16, 20, 'casa')]),
            ((11, 20, ('casa', 'gran casa')), ('casa', 'gran casa'), [(11, 20, 'gran casa')])])
        rows = list(dp.rows([shown]))
        self.assertEqual(rows[0], ['dialogue', '1', 'saludo', '', '', '',
                                   'Vivec y la gran casa.'])
        self.assertEqual(rows[4], ['dialogue', '1', 'saludo', '11-20 casa;gran casa',
                                   'casa;gran casa', '11-20:gran casa', ''])


class JournalEntriesTest(unittest.TestCase):
    def test_a_quest_name_a_deleted_entry_and_a_replaced_copy(self) -> None:
        def info(iid: str, text: str, **more: object) -> dict[str, object]:
            return {'type': 'DialogueInfo', 'id': iid, 'text': text,
                    'data': {'dialogue_type': 'Journal'}, **more}
        first = [{'type': 'Dialogue', 'id': 'Q', 'dialogue_type': 'Journal'},
                 info('1', 'La misión', quest_state='Name'), info('2', 'Vi a Vivec.'),
                 info('3', 'Viejo.')]
        later = [{'type': 'Dialogue', 'id': 'Q', 'dialogue_type': 'Journal'},
                 info('3', 'Nuevo.'), info('2', '', flags='DELETED')]
        self.assertEqual(dp.journal_entries([first, later]), [('3', 'Q', 'Nuevo.')])


if __name__ == '__main__':
    unittest.main()
