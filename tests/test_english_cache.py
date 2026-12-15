"""The English dump cache returns what json.load returns, never a stale parse."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import record_fixture
from tools.checks import trace
from tools.repo import ROOT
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


class NoTraceHoldsTheCacheTest(unittest.TestCase):
    """TOOL-0855: a mod layer's lint parses its source dump through this
    cache too, so a trace that held an entry read and then rewrote it on a
    cold run, and a sibling's lint read what it wrote."""

    def test_every_parse_folder_under_the_checkouts_tmp_and_only_those(self) -> None:
        tmp = english.TMP_PREFIX
        name = f'{"0" * 64}-{english.VERSION}.marshal'
        for path in (f'{tmp}en/.parsed', f'{tmp}en/.parsed/', f'{tmp}en/.parsed/{name}',
                     f'{tmp}tamriel-data/source/.parsed/{name}',
                     f'{tmp}tamriel-data/source/.parsed/.{name}.123.tmp',
                     # A test's tree fills its cache too, trying an entry first.
                     f'/elsewhere/tmp/en/.parsed/{name}',
                     f'/elsewhere/tmp/mod/source/.parsed/.{name}.123.tmp'):
            with self.subTest(path):
                self.assertTrue(english.is_cache(path))
                self.assertTrue(trace.ignored(path))
        # tmp/parsed is tools/tree/shared.py#read_json's, which no traced
        # process touches.
        for path in (f'{tmp}parsed/{name}', f'{tmp}en/.parsedx/{name}',
                     f'{tmp}en/.parsed/sub/{name}', f'/elsewhere/tmp/en/.parsed',
                     f'/elsewhere/tmp/en/.parsed/other.json', f'/elsewhere/en/.parsed/{name}',
                     f'{tmp}en/Morrowind.json', f'{tmp}en/.parsed.json'):
            with self.subTest(path):
                self.assertFalse(english.is_cache(path))

    def test_a_cold_parse_of_a_source_dump_leaves_only_the_dump_in_a_check_trace(
            self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            dump = root / 'tmp' / 'mod' / 'source' / 'abc.json'
            dump.parent.mkdir(parents=True)
            dump.write_text('[{"id": "a"}]', encoding='utf-8')
            folder = root / 'trace'
            with patch.object(english, 'TMP_PREFIX', str(root / 'tmp') + os.sep):
                with record_fixture.recording(folder, snap=False) as recorder:
                    self.assertEqual(english.parse(dump), [{'id': 'a'}])
                    self.assertEqual(english.parse(dump), [{'id': 'a'}])
                record = json.loads((folder / f'{recorder.pid}.json').read_text())
            self.assertTrue((dump.parent / english.FOLDER).is_dir())
        held = [p for kind in trace.KINDS for p in record[kind] if english.FOLDER in p]
        self.assertEqual(held, [])
        self.assertIn(str(dump), record['reads'])


class TracerImportsTest(unittest.TestCase):
    """The tracer asks each cache's module whether a path is its cache
    (tools/checks/trace.py#ignored), and imports them before its hook goes
    in, in every traced process: so they stay light."""

    def test_the_tracer_imports_only_the_cache_modules_of_this_repository(self) -> None:
        script = ('import sys; import tools.checks.trace; '
                  'print(sorted(m for m in sys.modules if m.split(".")[0] == "tools"))')
        env = {k: v for k, v in os.environ.items()
               if k not in ('TES3ES_TRACE', 'TES3ES_BUILD_TRACE')}
        found = subprocess.run([sys.executable, '-c', script], cwd=ROOT, env=env,
                               capture_output=True, text=True, check=True).stdout
        self.assertEqual(found.strip(), str(sorted([
            'tools', 'tools.build', 'tools.build.in_place', 'tools.build.inputs',
            'tools.checks', 'tools.checks.trace', 'tools.mods', 'tools.mods.source_cache', 'tools.repo',
            'tools.tree', 'tools.tree.align_cache', 'tools.tree.english'])))
