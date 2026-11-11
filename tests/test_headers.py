import unittest

from tools.checks.headers import header_problems, mod_problems, problems

ENGLISH = ['Morrowind.esm', 'Tribunal.esm', 'Bloodmoon.esm']


class ProblemsTests(unittest.TestCase):
    def test_a_chained_header_passes(self) -> None:
        names = ['Morrowind.esm', 'Tribunal.esm', 'Bloodmoon.esm', 'Morrowind (es).esp',
                 'Tribunal (es).esp']
        self.assertEqual(problems(names, ENGLISH, ['Morrowind (es).esp', 'Tribunal (es).esp']), [])

    def test_a_skipped_english_master_is_reported(self) -> None:
        # The Construction Set misreads the references of a plugin that
        # skips an English master (research/1/F1 item 3, H1).
        names = ['Morrowind.esm', 'Bloodmoon.esm', 'Morrowind (es).esp', 'Tribunal (es).esp']
        found = problems(names, ENGLISH, ['Morrowind (es).esp', 'Tribunal (es).esp'])
        self.assertEqual(found, ["misses the English masters ['Tribunal.esm'], which load before it"])

    def test_names_compare_without_case(self) -> None:
        self.assertEqual(problems(['morrowind.ESM', 'morrowind (ES).esp'], ENGLISH[:1],
                                  ['Morrowind (es).esp']), [])

    def test_a_missing_earlier_plugin_is_reported(self) -> None:
        found = problems(['Morrowind.esm', 'Tribunal.esm'], ENGLISH[:2], ['Morrowind (es).esp'])
        self.assertEqual(found, ["misses ['Morrowind (es).esp'], which load before it"])

    def test_a_later_plugin_is_reported(self) -> None:
        found = problems(['Morrowind.esm', 'Tribunal (es).esp'], ENGLISH[:1], [])
        self.assertEqual(found, ["lists ['Tribunal (es).esp'], which do not load before it"])

    def test_spanish_masters_out_of_order_are_reported(self) -> None:
        found = problems(['Morrowind.esm', 'Tribunal (es).esp', 'Morrowind (es).esp'], ENGLISH[:1],
                         ['Morrowind (es).esp', 'Tribunal (es).esp'])
        self.assertEqual(len(found), 1)
        self.assertIn('out of load order', found[0])

    def test_a_spanish_master_before_an_english_one_is_reported(self) -> None:
        # It would shift the English masters' cell reference indices.
        found = problems(['Morrowind (es).esp', 'Tribunal.esm'], ENGLISH[1:2], ['Morrowind (es).esp'])
        self.assertIn('a Spanish master comes before an English one', found)


class HeaderProblemsTests(unittest.TestCase):
    def header(self, file_type: str, size: int = 0) -> dict[str, object]:
        return {'type': 'Header', 'file_type': file_type,
                'masters': [['Morrowind.esm', 79837557], ['Morrowind (es).esp', size]]}

    def test_a_master_file_passes(self) -> None:
        self.assertEqual(header_problems(self.header('Esm'), ENGLISH[:1], ['Morrowind (es).esp']), [])

    def test_a_plugin_file_is_reported(self) -> None:
        # The Construction Set resolves no reference into an unflagged
        # master (research/1/F18).
        found = header_problems(self.header('Esp'), ENGLISH[:1], ['Morrowind (es).esp'])
        self.assertEqual(found, ['file_type is Esp, not Esm'])

    def test_a_spanish_master_size_is_reported(self) -> None:
        found = header_problems(self.header('Esm', 38657986), ENGLISH[:1], ['Morrowind (es).esp'])
        self.assertEqual(found, ['master Morrowind (es).esp has size 38657986, not 0'])



class ModProblemsTests(unittest.TestCase):
    """plan/261111-1152/PO4: a mod layer's plugin masters its English mod
    last, at the pin's size, so the engine refuses it without the mod or
    before it."""
    PARENT = ['Morrowind (es).esp', 'Tribunal (es).esp']

    def found(self, masters: list[list[object]]) -> list[str]:
        return mod_problems(masters, ENGLISH[:2], self.PARENT, 'Mod.ESP', 300)

    def test_the_english_mod_last_at_its_size_passes(self) -> None:
        self.assertEqual(self.found([['Morrowind.esm', 1], ['Tribunal.esm', 2],
                                     ['Tribunal (es).esp', 0], ['Mod.ESP', 300]]), [])

    def test_a_missing_or_misplaced_english_mod_is_reported(self) -> None:
        for masters in ([['Morrowind.esm', 1], ['Tribunal.esm', 2], ['Tribunal (es).esp', 0]],
                        [['Morrowind.esm', 1], ['Tribunal.esm', 2], ['Mod.ESP', 300],
                         ['Tribunal (es).esp', 0]]):
            with self.subTest(masters=masters):
                self.assertIn('does not name the English mod Mod.ESP last', self.found(masters))

    def test_another_size_is_reported(self) -> None:
        self.assertEqual(self.found([['Morrowind.esm', 1], ['Tribunal.esm', 2], ['Mod.ESP', 30]]),
                         ["master Mod.ESP has size 30, not the pin's 300"])

    def test_a_parent_plugin_out_of_order_is_reported(self) -> None:
        found = self.found([['Morrowind.esm', 1], ['Tribunal.esm', 2], ['Tribunal (es).esp', 0],
                            ['Morrowind (es).esp', 0], ['Mod.ESP', 300]])
        self.assertEqual(len(found), 1)
        self.assertIn('not parent plugins in load order', found[0])


if __name__ == '__main__':
    unittest.main()
