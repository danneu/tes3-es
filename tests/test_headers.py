import unittest

from tools.checks.headers import problems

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


if __name__ == '__main__':
    unittest.main()
