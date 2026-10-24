import unittest

from tools.checks.headers import problems

ENGLISH = ['Morrowind.esm', 'Tribunal.esm', 'Bloodmoon.esm']


class ProblemsTests(unittest.TestCase):
    def test_a_chained_header_passes(self) -> None:
        names = ['Morrowind.esm', 'Bloodmoon.esm', 'Morrowind (es).esp', 'Tribunal (es).esp']
        self.assertEqual(problems(names, ENGLISH, ['Morrowind (es).esp', 'Tribunal (es).esp']), [])

    def test_names_compare_without_case(self) -> None:
        self.assertEqual(problems(['morrowind.ESM', 'morrowind (ES).esp'], ENGLISH,
                                  ['Morrowind (es).esp']), [])

    def test_a_missing_earlier_plugin_is_reported(self) -> None:
        found = problems(['Morrowind.esm', 'Tribunal.esm'], ENGLISH, ['Morrowind (es).esp'])
        self.assertEqual(found, ["misses ['Morrowind (es).esp'], which load before it"])

    def test_a_later_plugin_is_reported(self) -> None:
        found = problems(['Morrowind.esm', 'Tribunal (es).esp'], ENGLISH, [])
        self.assertEqual(found, ["lists ['Tribunal (es).esp'], which do not load before it"])

    def test_spanish_masters_out_of_order_are_reported(self) -> None:
        found = problems(['Morrowind.esm', 'Tribunal (es).esp', 'Morrowind (es).esp'], ENGLISH,
                         ['Morrowind (es).esp', 'Tribunal (es).esp'])
        self.assertEqual(len(found), 1)
        self.assertIn('out of load order', found[0])

    def test_a_spanish_master_before_an_english_one_is_reported(self) -> None:
        # It would shift the English masters' cell reference indices.
        found = problems(['Morrowind (es).esp', 'Tribunal.esm'], ENGLISH, ['Morrowind (es).esp'])
        self.assertIn('a Spanish master comes before an English one', found)


if __name__ == '__main__':
    unittest.main()
