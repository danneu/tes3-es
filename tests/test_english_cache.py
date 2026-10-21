"""The English dump cache returns what json.load returns, never a stale parse."""
import json
from pathlib import Path
import tempfile
import unittest

from tools.tree import english


class EnglishCacheTest(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dump = Path(temp.name) / 'Morrowind.json'

    def write(self, value: object) -> None:
        self.dump.write_text(json.dumps(value, ensure_ascii=False), encoding='utf-8')

    def plain(self) -> object:
        with open(self.dump, encoding='utf-8') as handle:
            return json.load(handle)

    def entries(self) -> list[Path]:
        return sorted((self.dump.parent / english.FOLDER).glob('*.marshal'))

    def test_a_miss_parses_and_a_hit_returns_the_same_value(self) -> None:
        self.write([{'type': 'Npc', 'id': 'Señor', 'n': 1.5e300, 'big': 2**70,
                     'none': None, 'flag': True, 'list': [1, 'ü', {}]}])
        first = english.load(self.dump)
        self.assertEqual(first, self.plain())
        self.assertEqual(len(self.entries()), 1)
        second = english.load(str(self.dump))
        self.assertEqual(second, self.plain())
        self.assertEqual(list(second[0]), list(self.plain()[0]))  # key order kept
        self.assertIsNot(first, second)

    def test_a_changed_dump_is_never_served_its_old_parse(self) -> None:
        self.write([{'id': 'a'}])
        english.load(self.dump)
        self.write([{'id': 'b'}])
        self.assertEqual(english.load(self.dump), [{'id': 'b'}])
        self.write([{'id': 'a'}])
        self.assertEqual(english.load(self.dump), [{'id': 'a'}])
        self.assertEqual(len(self.entries()), 2)

    def test_a_caller_changing_its_value_changes_no_later_load(self) -> None:
        self.write([{'id': 'a'}])
        english.load(self.dump)[0]['id'] = 'changed'
        self.assertEqual(english.load(self.dump), [{'id': 'a'}])

    def test_a_damaged_entry_is_parsed_again_and_replaced(self) -> None:
        self.write([{'id': 'a'}])
        english.load(self.dump)
        entry = self.entries()[0]
        entry.write_bytes(entry.read_bytes()[:3])
        self.assertEqual(english.load(self.dump), [{'id': 'a'}])
        self.assertEqual(english.load(self.dump), [{'id': 'a'}])

    def test_invalid_json_raises_as_json_load_does(self) -> None:
        self.dump.write_bytes(b'\xef\xbb\xbf[]')  # a BOM, which json.load refuses
        with self.assertRaises(json.JSONDecodeError):
            self.plain()
        with self.assertRaises(json.JSONDecodeError):
            english.load(self.dump)
        self.assertEqual(self.entries(), [])

    def test_old_entries_beyond_the_limit_are_dropped(self) -> None:
        for n in range(english.KEEP + 3):
            self.write([n])
            english.load(self.dump)
        self.assertEqual(len(self.entries()), english.KEEP)
        self.assertEqual(english.load(self.dump), [english.KEEP + 2])

    def test_files_loads_each_path_in_order(self) -> None:
        other = self.dump.with_name('Tribunal.json')
        self.write([1])
        other.write_text('[2]', encoding='utf-8')
        self.assertEqual(list(english.files([self.dump, other])), [[1], [2]])


if __name__ == '__main__':
    unittest.main()
