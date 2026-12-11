"""The display-neutral markers (tools/links/place_markers.py): a marker lands
only where plain matching already shows the same link alone (PO2)."""
import functools
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from tools.links import expected as ex
from tools.links import place_markers as pm
from tools.mods import generate, store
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

    def test_a_markup_topic_s_name_is_no_plain_match_so_it_waits(self) -> None:
        """Intent: a topic its game seeds by a `.mrk` keyword is never marked pre-flip.
        Why it exists: C5's first TR run marked TR journal words ("consejo") that
        plain matching never linked, and TR's displayed report changed.
        Scenario: "consejo" is keyed by a keyword no text holds."""
        trie = protect.build_trie(['casa', 'consejo'], {'consejo': 'zz consejo zz'})
        out = pm.place('Mi consejo.', [link(3, 'consejo', 'consejo')], trie, {}, set())
        self.assertEqual((out.text, dict(out.skipped)), ('Mi consejo.', {pm.SPAN: 1}))

    def test_raw_positions_skip_the_markers(self) -> None:
        shown = ex.render('Un @forastera# y casa.')
        self.assertEqual([pm.raw_at(shown, p) for p in (0, 3, 13, 15)], [0, None, 15, 17])


class PlaceAllTest(unittest.TestCase):
    """C7's `--flip` mode (`place_all`): every expected link by its form,
    whatever plain matching shows, the shown text held."""

    def placed(self, text: str, *links: ex.Row, forms: list[ex.Form] | None = None
               ) -> pm.Placed:
        registry = forms or []
        return pm.place_all(text, links, {(f.form, f.target.lower()): f for f in registry},
                            {f.key() for f in registry})

    def test_a_span_change_is_marked_whole_with_its_row(self) -> None:
        """Intent: D2 marks the whole word, with its `.top` row.
        Why it exists: the plan's D2; `place` left it for the flip.
        Scenario: "forasteros" opens "forastero" through the registry."""
        forms = [ex.Form('forasteros', 0, 'forastero')]
        out = self.placed('Los forasteros.', link(4, 'forasteros', 'forastero'), forms=forms)
        self.assertEqual((out.text, out.rows), ('Los @forasteros#.', {'forasteros': 'forastero'}))

    def test_an_overlapped_link_is_marked(self) -> None:
        out = self.placed('El nerevarine.', link(3, 'nerevarine', 'nerevarine'))
        self.assertEqual((out.text, out.markers), ('El @nerevarine#.', 1))

    def test_links_that_cross_are_left(self) -> None:
        out = self.placed('La gran casa.', link(3, 'gran casa', 'gran casa'),
                          link(8, 'casa', 'casa'))
        self.assertEqual((out.text, dict(out.skipped)), ('La gran casa.', {pm.CROSSED: 2}))

    def test_a_span_holding_a_marker_is_left_and_one_on_it_kept(self) -> None:
        out = self.placed('La gran @casa#.', link(3, 'gran casa', 'gran casa'))
        self.assertEqual((out.text, dict(out.skipped)), ('La gran @casa#.', {pm.CROSSED: 1}))
        out = self.placed('Mi @casa#.', link(3, 'casa', 'casa'))
        self.assertEqual(dict(out.skipped), {pm.MARKED: 1})

    def test_a_layer_s_first_row_starts_its_table_with_the_header(self) -> None:
        """Intent: the phrase-forms table a placement starts parses.
        Why it exists: the C7 rehearsal's first TD `.top` row made a table
        with no header, which `phrase_forms.read` refuses.
        Scenario: two appends to a table that does not exist yet."""
        from tools.links import phrase_forms
        home = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, home)
        path = home / 'tables' / 'phrase-forms.tsv'
        pm.append_rows(path, {'Pergaminos': 'pergamino'}, 'n')
        pm.append_rows(path, {'casas': 'casa'}, 'n')
        self.assertEqual([(r.phrase, r.topic) for r in phrase_forms.read(str(path))],
                         [('Pergaminos', 'pergamino'), ('casas', 'casa')])

    def test_no_form_no_marker(self) -> None:
        out = self.placed('Los forasteros.', link(4, 'forasteros', 'forastero'))
        self.assertEqual(dict(out.skipped), {pm.NO_FORM: 1})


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


class StoreTest(unittest.TestCase):
    """A generated mod layer is marked in its store (`in_store`)."""

    def run_store(self, store_text: str, built_text: str
                  ) -> tuple[tuple[int, pm.Writes] | str, pm.Placed, Path]:
        home = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, home)
        path = home / 'Dialogue.json'
        topic: dict[str, Any] = {'type': 'Dialogue', 'id': 'q', 'dialogue_type': 'Topic'}
        own: dict[str, Any] = {'type': 'DialogueInfo', 'id': '1', 'text': store_text,
                               '_english': {'text': 'abc'}}
        path.write_text(store.dumps([('q', topic), ('q', own)]), encoding='utf-8')
        found = store.Store(home, [(path, 'q', topic), (path, 'q', own)])
        built = [{'type': 'Dialogue', 'id': 'q'}] + [
            {'type': 'DialogueInfo', 'id': iid, 'text': text, 'data': {'dialogue_type': 'Topic'}}
            for iid, text in (('1', built_text), ('2', 'La casa de otro.'))]
        by_key = {(ex.DIALOGUE, '1', 'q'): [link(3, 'casa', 'casa')],
                  (ex.DIALOGUE, '2', 'q'): [link(3, 'casa', 'casa')]}
        total = pm.Placed('')
        with mock.patch.object(store, 'read', return_value=found), \
                mock.patch.object(generate, 'read_built', return_value=built):
            done = pm.in_store(mock.Mock(), 'mod', ex.DIALOGUE, by_key,
                               functools.partial(pm.place, trie=TRIE, forms={}, keys=set()),
                               total)
        return done, total, path

    def test_the_layer_s_own_text_is_marked_and_another_s_counted(self) -> None:
        """Intent: a mod layer writes markers into the texts its store owns.
        Why it exists: C5; core's or an ancestor's text is that layer's to mark.
        Scenario: line 1 is the store's, line 2 comes from below."""
        done, total, path = self.run_store('Mi casa.', 'Mi casa.')
        assert not isinstance(done, str)
        texts, writes = done
        self.assertEqual((texts, total.markers, dict(total.skipped)), (1, 1, {pm.NOT_OWN: 1}))
        for write in writes.values():
            write()
        data = json.loads(path.read_text(encoding='utf-8'))
        self.assertEqual(data[1]['text'], 'Mi @casa#.')
        self.assertEqual(data[1]['_english'], {'text': 'abc'})

    def test_a_store_text_its_build_does_not_show_is_refused(self) -> None:
        done, _total, _path = self.run_store('Mi casa.', 'Mi casa vieja.')
        self.assertIsInstance(done, str)
        self.assertIn('just build', str(done))


class UnionTrieTest(unittest.TestCase):
    """The trie of the load orders that show a layer's texts (`union_trie`)."""

    def trie_of(self, games: dict[str, tuple[set[str], dict[str, str]]],
                orders: list[tuple[str, ...]] | None = None, layer: str = 'core'
                ) -> tuple[protect.Trie, set[str]]:
        from tools.checks import link_oracle, merge_order
        from tools.links import markup, phrase_forms
        if orders is None:
            orders = [('core',)] + [('core', name) for name in games if name != 'core']
        layout = mock.Mock()
        layout.layer.side_effect = lambda name: mock.Mock(id=name)
        with mock.patch.object(phrase_forms, 'orders', return_value=orders), \
                mock.patch.object(merge_order, 'files',
                                  side_effect=lambda _l, name: [mock.Mock(records=name)]), \
                mock.patch.object(link_oracle, 'store', side_effect=lambda files: {
                    n.lower(): (n, 'Topic') for f in files for n in games[f][0]}), \
                mock.patch.object(markup, 'keywords', side_effect=lambda name, _l: games[name][1]):
            return pm.union_trie(layout, layer)

    def test_a_topic_keyed_in_one_game_and_plain_in_another_is_mixed_whatever_its_case(
            self) -> None:
        """Intent: a link to a topic some game showing the text keys by `.mrk` waits.
        Why it exists: Codex review of C5; "Casa" plain in one game and "casa" keyed
        in another are one engine topic, so a marker would add a link there.
        Scenario: core's game holds "Casa" plainly; a mod's game respells and keys it."""
        trie, mixed = self.trie_of({'core': ({'Casa'}, {}),
                                    'mod': ({'casa'}, {'casa': 'zz casa zz'})})
        self.assertEqual(mixed, {'casa'})
        self.assertEqual([m[2] for m in protect.trie_matches('la casa', trie)], ['casa'])

    def test_a_topic_only_keyed_never_matches_by_name(self) -> None:
        trie, mixed = self.trie_of({'core': ({'Casa'}, {}),
                                    'mod': ({'Casa', 'consejo'}, {'consejo': 'zz c zz'})})
        self.assertEqual((mixed, protect.trie_matches('un consejo', trie)), (set(), []))

    def test_a_sibling_loaded_with_the_layer_adds_its_plain_topics(self) -> None:
        """Intent: a marker splits no plain match of a mod installed beside the layer.
        Why it exists: Codex review of C5; pfp is no ancestor of TR, but the full
        TR + pfp install loads its topics ("Bal Ur") into TR's windows.
        Scenario: an install order loads tr with pfp; tr's trie holds pfp's topic, and
        a game without the layer (pfp's own) adds nothing."""
        games = {'core': ({'Casa'}, {}), 'tr': ({'Casa'}, {}),
                 'pfp': ({'Casa', 'Bal Ur'}, {}), 'other': ({'Casa', 'Otro'}, {})}
        orders = [('core',), ('core', 'tr'), ('core', 'pfp'), ('core', 'other'),
                  ('core', 'tr', 'pfp')]
        trie, _mixed = self.trie_of(games, orders, 'tr')
        self.assertEqual([m[2] for m in protect.trie_matches('en bal ur y otro', trie)],
                         ['bal ur'])


class SettleRowsTest(unittest.TestCase):
    """The `.top` rows a placement needs, against the tables along and below
    its layer (`settle_rows`)."""

    def settle(self, wanted: dict[str, str], ancestor: str, below: str
               ) -> tuple[dict[str, str], dict[str, set[int]], list[str], Path]:
        from tools.links import phrase_forms
        home = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, home)
        head = '# ' + '\t'.join(phrase_forms.COLUMNS) + '\n'
        tables = {'core': home / 'core.tsv', 'td': home / 'td.tsv', 'tr': home / 'tr.tsv'}
        tables['core'].write_text(head + ancestor, encoding='utf-8')
        tables['td'].write_text(head, encoding='utf-8')
        tables['tr'].write_text(head + below, encoding='utf-8')
        chains = {'core': ['core'], 'td': ['core', 'td'], 'tr': ['core', 'td', 'tr']}
        layout = mock.Mock()
        layout.ordered.return_value = [mock.Mock(id=name) for name in chains]
        layout.ancestry.side_effect = lambda name: [mock.Mock(id=a) for a in chains[name]]
        layout.has.return_value = True
        layout.place.side_effect = lambda name, _part: tables[name]
        layer_rows = lambda name: [row for a in chains[name] for row in  # noqa: E731
                                   phrase_forms.read(str(tables[a]))]
        with mock.patch.object(phrase_forms, 'layer_rows', side_effect=layer_rows):
            new, drop, conflicts = pm.settle_rows(layout, 'td', wanted)
        return new, drop, conflicts, tables['tr']

    def test_an_ancestor_s_identical_row_is_reused(self) -> None:
        new, drop, conflicts, _tr = self.settle({'orcas': 'Orco'}, 'orcas\torco\tn\n', '')
        self.assertEqual((new, drop, conflicts), ({}, {}, []))

    def test_a_descendant_s_identical_row_moves_up(self) -> None:
        """Intent: one row per phrase along an ancestry stays true when a row
        is written above a layer that holds it.
        Why it exists: the C7 rehearsal's core run added "orca -> Orco", which TR
        already held, and phrase_forms.layer_rows then refused TR's game.
        Scenario: td needs a row tr holds; td gains it and tr's copy is dropped."""
        new, drop, conflicts, tr = self.settle({'orca': 'Orco'}, '', 'orca\tOrco\tn\n')
        self.assertEqual((new, drop, conflicts), ({'orca': 'Orco'}, {str(tr): {2}}, []))
        pm.drop_lines(str(tr), {2})
        self.assertNotIn('orca', tr.read_text(encoding='utf-8'))

    def test_another_target_anywhere_is_a_conflict(self) -> None:
        _new, _drop, conflicts, _tr = self.settle({'orca': 'Orco', 'casas': 'casa'},
                                                  'casas\tcasona\tn\n', 'orca\tballena\tn\n')
        self.assertEqual(len(conflicts), 2)


if __name__ == '__main__':
    unittest.main()
