"""PO6's post-flip links check (tools/links/post_flip.py): a rewritten line
keeps how often it links each target unless its rows declare the change."""
import unittest

from tools.links import displayed as dp
from tools.links import post_flip as pf


def shown(iid: str, text: str, views: list[dp.View], context: str = dp.DIALOGUE) -> dp.Shown:
    item = dp.Text(context, iid, 'Saludo', text, frozenset())
    return dp.Shown(item, text, views)


def line(iid: str, shown_text: str, *links: tuple[str, str]) -> pf.Line:
    return pf.Line(iid, 'Saludo', shown_text, tuple(links))


class LinesTest(unittest.TestCase):
    def test_each_group_counts_in_its_fullest_view(self) -> None:
        text = 'La fe y la gran casa.'
        found = [shown('1', text, [
            dp.View((3, 5, ('fe verdadera',)), (), []),
            dp.View((3, 5, ('fe verdadera',)), ('fe verdadera',), [(3, 5, 'fe verdadera')]),
            dp.View((11, 20, ('casa', 'gran casa')), ('casa',), [(16, 20, 'casa')]),
            dp.View((11, 20, ('casa', 'gran casa')), ('casa', 'gran casa'),
                    [(11, 20, 'gran casa')]),
        ])]
        self.assertEqual(pf.lines_of(found), {('1', 'saludo'): [
            line('1', text, ('fe', 'fe verdadera'), ('gran casa', 'gran casa'))]})

    def test_the_page_and_the_journal_are_not_lines(self) -> None:
        found = [shown('1', 'Fe.', [], dp.PAGE), shown('2', 'Fe.', [], dp.JOURNAL)]
        self.assertEqual(pf.lines_of(found), {})

    def test_the_cache_round_trips(self) -> None:
        lines = {('1', 'saludo'): [line('1', 'La fe.', ('fe', 'fe verdadera'))]}
        self.assertEqual(pf.load(pf.dump(lines)), lines)


class DeclarationsTest(unittest.TestCase):
    TABLE = ('# comment\nkind\tid\tdialogue\ttopic\tword\tnote\n'
             'link\t12F\t\tFe Verdadera\t\t\n'
             'en-drop\t12\t\tfaith\t\tkeeps: gender\n'
             'link\t14\tRequisitos\tarmas\t\t\n'
             'drop\t13\t\tguar\t\tTR: its guar de carga\n')

    def test_link_and_drop_rows_by_family_dialogue_and_target(self) -> None:
        self.assertEqual(pf.declarations([self.TABLE]), {
            ('12', '', 'fe verdadera'): frozenset({('link', '')}),
            ('14', 'requisitos', 'armas'): frozenset({('link', '')}),
            ('13', '', 'guar'): frozenset({('drop', 'TR: its guar de carga')})})

    def test_the_first_row_under_a_commented_header_counts(self) -> None:
        table = '# a comment\n# kind\tid\tdialogue\ttopic\tword\tnote\nlink\t9\t\tfe\t\t\n'
        self.assertEqual(pf.declarations([table]), {('9', '', 'fe'): frozenset({('link', '')})})

    def test_a_parent_row_follows_its_moved_text(self) -> None:
        # A mod moved 12's text to 20 and 20's to 21; 30's own text went
        # elsewhere (it is a target), so its row goes.
        moves = [[{'12': '20', '12f': '20F', '20': '21'}]]
        table = ('kind\tid\tdialogue\ttopic\tword\tnote\n'
                 'link\t12\t\tfe\t\t\nlink\t12F\t\tfe\t\t\nlink\t20\t\tley\t\t\n'
                 'link\t30\t\tguar\t\t\n')
        self.assertEqual(pf.declarations([table], [[{'12': '20', '12f': '20F', '20': '21',
                                                     'x': '30'}]]), {
            ('20', '', 'fe'): frozenset({('link', '')}),
            ('21', '', 'ley'): frozenset({('link', '')})})
        self.assertEqual(pf.moved_rows('12F', pf.steps_of(moves[0])), '20f')

    def test_a_whitespace_edit_declares_nothing(self) -> None:
        plain = 'link\t1\t\tfe\t\tnota\n'
        spaced = 'link\t1\t\tfe\t\tnota \n'
        self.assertEqual(pf.declarations([plain]), pf.declarations([spaced]))

    def test_a_copy_shares_its_lines_family(self) -> None:
        self.assertEqual(pf.family('2245F'), '2245')
        self.assertEqual(pf.family('2245'), '2245')


def declared(before: dict[pf.DeclKey, pf.Rows], after: dict[pf.DeclKey, pf.Rows]) -> pf.Declared:
    return pf.Declared(before, after)


NONE = declared({}, {})
LINK = frozenset({('link', '')})
NOTED = frozenset({('link', 'said twice, as the English')})


class CompareTest(unittest.TestCase):
    KEY = ('1', 'saludo')

    def test_a_span_may_change_but_not_a_count(self) -> None:
        before = {self.KEY: [line('1', 'La fe verdadera.', ('fe verdadera', 'fe verdadera'))]}
        moved = {self.KEY: [line('1', 'La fe.', ('fe', 'fe verdadera'))]}
        [change] = pf.compare(before, moved, NONE)
        self.assertEqual(change.problems, [])
        lost = {self.KEY: [line('1', 'La fe.')]}
        [change] = pf.compare(before, lost, NONE)
        self.assertEqual(change.problems, ['fe verdadera 1 -> 0'])

    def test_a_new_row_declares_a_new_link_only(self) -> None:
        before = {self.KEY: [line('1', 'Hola.')]}
        after = {self.KEY: [line('1', 'Hola, forastero.', ('forastero', 'forastero'))]}
        new_row = declared({}, {('1', '', 'forastero'): LINK})
        self.assertEqual(pf.compare(before, after, new_row)[0].problems, [])
        self.assertEqual(pf.compare(before, after, NONE)[0].problems, ['forastero 0 -> 1'])
        # A removed row allows no link where there was one, not a new one.
        gone = declared({('1', '', 'forastero'): LINK}, {})
        self.assertEqual(pf.compare(before, after, gone)[0].problems, ['forastero 0 -> 1'])
        self.assertEqual(pf.compare(after, before, gone)[0].problems, [])

    def test_a_changed_note_declares_a_count(self) -> None:
        once = {self.KEY: [line('1', 'Fe.', ('Fe', 'fe'))]}
        twice = {self.KEY: [line('1', 'Fe y fe.', ('Fe', 'fe'), ('fe', 'fe'))]}
        noted = declared({('1', '', 'fe'): LINK}, {('1', '', 'fe'): NOTED})
        self.assertEqual(pf.compare(once, twice, noted)[0].problems, [])

    def test_a_row_with_a_dialogue_declares_that_line_alone(self) -> None:
        other = ('1', 'otro')
        before = {self.KEY: [line('1', 'Hola.')], other: [line('1', 'Hola.')]}
        after = {self.KEY: [line('1', 'Hola, @forastero#.', ('forastero', 'forastero'))],
                 other: [line('1', 'Hola, @forastero#.', ('forastero', 'forastero'))]}
        row = declared({}, {('1', 'saludo', 'forastero'): LINK})
        problems = {change.key: change.problems for change in pf.compare(before, after, row)}
        self.assertEqual(problems, {self.KEY: [], other: ['forastero 0 -> 1']})

    def test_a_dialogue_drop_under_a_kept_link_allows_no_gain(self) -> None:
        # The every-dialogue link stays; a new drop for this dialogue
        # allows losing the link, not linking it more.
        kept = {('1', '', 'fe'): LINK}
        drop = pf.restricted(dict(kept), {**kept, ('1', 'saludo', 'fe'): frozenset({('drop', 'mod')})})
        once = {self.KEY: [line('1', 'Fe.', ('Fe', 'fe'))]}
        twice = {self.KEY: [line('1', 'Fe y fe.', ('Fe', 'fe'), ('fe', 'fe'))]}
        none = {self.KEY: [line('1', 'Nada.')]}
        self.assertEqual(pf.compare(once, twice, drop)[0].problems, ['fe 1 -> 2'])
        self.assertEqual(pf.compare(once, none, drop)[0].problems, [])

    def test_an_unchanged_line_is_not_listed(self) -> None:
        same = {self.KEY: [line('1', 'Hola.')]}
        self.assertEqual(pf.compare(same, same, NONE), [])

    def test_an_undone_pairs_copy_leaves_its_line_to_both_sexes(self) -> None:
        male, female = ('1', 'saludo'), ('1f', 'saludo')
        before = {male: [line('1', 'Hola, @forastero#.', ('forastero', 'forastero'))],
                  female: [line('1F', 'Hola, @forastera#.', ('forastera', 'forastero'))]}
        undone = {male: before[male]}
        [change] = pf.compare(before, undone, NONE)
        self.assertEqual((change.key, change.problems), (female, []))
        # A copy whose line is gone too lost its links.
        [change] = pf.compare({female: before[female]}, {}, NONE)
        self.assertEqual(change.problems, ['forastero 1 -> 0'])

    def test_a_copys_change_is_declared_by_its_lines_row(self) -> None:
        key = ('1f', 'saludo')
        before = {key: [line('1F', 'Hola.')]}
        after = {key: [line('1F', 'Hola, @forastera#.', ('forastera', 'forastero'))]}
        new_row = declared({}, {('1', '', 'forastero'): LINK})
        self.assertEqual(pf.compare(before, after, new_row)[0].problems, [])

    def test_a_new_copy_is_held_to_its_lines_baseline(self) -> None:
        male, female = ('1', 'saludo'), ('1f', 'saludo')
        before = {male: [line('1', 'Hola, @forastero#.', ('forastero', 'forastero'))]}
        split = {**before, female: [line('1F', 'Hola, @forastera#.', ('forastera', 'forastero'))]}
        [change] = pf.compare(before, split, NONE)
        self.assertEqual((change.key, change.problems), (female, []))
        bare = {**before, female: [line('1F', 'Hola.')]}
        self.assertEqual(pf.compare(before, bare, NONE)[0].problems, ['forastero 1 -> 0'])

    def test_a_renamed_dialogue_keeps_its_lines_baseline(self) -> None:
        old, new = ('1', 'asistentes'), ('1', 'limosneros')
        before = {old: [line('1', 'Ve al @culto#.', ('culto', 'culto'))]}
        self.assertEqual(pf.compare(before, {new: before[old]}, NONE), [])
        after = {new: [line('1', 'Ve ya al @culto#.', ('culto', 'culto'))]}
        [change] = pf.compare(before, after, NONE)
        self.assertEqual((change.key, change.problems), (new, []))
        lost = {new: [line('1', 'Ve.')]}
        self.assertEqual(pf.compare(before, lost, NONE)[0].problems, ['culto 1 -> 0'])
        # A copy of a renamed line is held to the line's old baseline.
        copy = {**after, ('1f', 'limosneros'): [line('1F', 'Ve, @culto#.', ('culto', 'culto'))]}
        problems = {change.key: change.problems for change in pf.compare(before, copy, NONE)}
        self.assertEqual(problems, {new: [], ('1f', 'limosneros'): []})
        # An id in two dialogues, both gone, has no single old key.
        two = {old: before[old], ('1', 'otro'): before[old]}
        problems = {change.key: change.problems for change in pf.compare(two, after, NONE)}
        self.assertEqual(problems[new], ['culto 0 -> 1'])

    def test_a_rename_is_one_to_one(self) -> None:
        old, kept, new = ('1', 'asistentes'), ('1', 'otro'), ('1', 'limosneros')
        linked = [line('1', 'Ve al @culto#.', ('culto', 'culto'))]
        # The id's other dialogue stays: the new key is a new line.
        before = {old: linked, kept: [line('1', 'Hola.')]}
        after = {kept: before[kept], new: linked}
        problems = {change.key: change.problems for change in pf.compare(before, after, NONE)}
        self.assertEqual(problems[new], ['culto 0 -> 1'])
        # Two new dialogues cannot both inherit one old line.
        split = {new: linked, ('1', 'tercero'): linked}
        problems = {change.key: change.problems for change in pf.compare({old: linked}, split, NONE)}
        self.assertEqual(problems[new], ['culto 0 -> 1'])

    def test_a_renamed_line_reads_its_old_dialogues_rows(self) -> None:
        old, new = ('1', 'asistentes'), ('1', 'limosneros')
        before = {old: [line('1', 'Ve al @culto#.', ('culto', 'culto'))]}
        after = {new: [line('1', 'Ve.')]}
        # The old dialogue's link row is gone: the loss is declared.
        removed = declared({('1', 'asistentes', 'culto'): LINK}, {})
        self.assertEqual(pf.compare(before, after, removed)[0].problems, [])
        copy = {('1f', 'limosneros'): [line('1F', 'Ve.')], new: before[old]}
        problems = {change.key: change.problems for change in pf.compare(before, copy, removed)}
        self.assertEqual(problems[('1f', 'limosneros')], [])


if __name__ == '__main__':
    unittest.main()
