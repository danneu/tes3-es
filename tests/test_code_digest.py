"""A module only imported is keyed by its code, not its bytes
(tools/build/inputs.py#code_digest, tools/checks/trace.py#import_read)."""
from __future__ import annotations

import hashlib
import importlib
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

from record_fixture import recording
from tools.build import inputs

BASE = b'''"""A module."""
# A note.
import os


class Thing:
    """A thing."""

    def run(self) -> int:
        """Run it."""
        if os.sep:
            def inner() -> int:
                """Inner."""
                return 1
            return inner()
        return 2
'''


class CodeDigestTests(unittest.TestCase):
    def test_comments_docstrings_and_blank_lines_are_no_code(self) -> None:
        base = inputs.code_text_digest(BASE)
        self.assertTrue(inputs.is_code(base))
        for edited in (BASE.replace(b'A module.', b'A module, TOOL-0001.'),
                       BASE.replace(b'# A note.', b'# Another note.\n\n'),
                       BASE.replace(b'"""Inner."""', b'"""Inner,\n   on two lines."""'),
                       BASE.replace(b'        """Run it."""\n', b''),
                       BASE.replace(b'import os', b'import os  # the separator')):
            with self.subTest(edited=edited):
                self.assertEqual(inputs.code_text_digest(edited), base)

    def test_any_code_change_is_another_digest(self) -> None:
        base = inputs.code_text_digest(BASE)
        for edited in (BASE.replace(b'return 1', b'return 3'),
                       BASE.replace(b'return 2', b'return "2"'),
                       BASE.replace(b'import os', b'import sys as os'),
                       BASE + b'X = 1\n',
                       # A string that is no docstring is code.
                       BASE.replace(b'return 2', b'"no doc"\n        return 2')):
            with self.subTest(edited=edited):
                self.assertNotEqual(inputs.code_text_digest(edited), base)

    def test_a_source_that_does_not_parse_keeps_its_bytes(self) -> None:
        broken = b'def f(:\n'
        found = inputs.code_text_digest(broken)
        self.assertFalse(inputs.is_code(found))
        self.assertEqual(found, hashlib.sha256(broken).hexdigest())
        self.assertNotEqual(inputs.code_text_digest(broken + b'# x\n'), found)

    def test_a_file_digest_follows_an_edit(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'mod.py')
            Path(path).write_bytes(BASE)
            first = inputs.code_digest(path)
            self.assertEqual(first, inputs.code_text_digest(BASE))
            Path(path).write_bytes(BASE + b'Y = 2\n')
            self.assertNotEqual(inputs.code_digest(path), first)
            self.assertIsNone(inputs.code_digest(os.path.join(folder, 'missing.py')))

    def test_a_recent_stat_is_not_trusted(self) -> None:
        """An edit within the clock's tick may keep the whole stat, so a
        file changed within `RACY_NS` is read again (record.py#steady)."""
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'mod.py')
            Path(path).write_bytes(BASE)
            same = os.stat(path)
            with mock.patch.object(inputs, 'code_stat', return_value=same):
                first = inputs.code_digest(path)
                edited = BASE.replace(b'return 1', b'return 3')
                Path(path).write_bytes(edited)
                self.assertNotEqual(inputs.code_digest(path), first)


class ImportReadTests(unittest.TestCase):
    def test_only_a_module_the_import_system_alone_read_is_code(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in ('only_imported', 'also_read'):
                (root / f'{name}.py').write_text('X = 1\n')
            traces = root / 'trace'
            traces.mkdir()
            sys.path.insert(0, folder)
            try:
                with recording(traces) as recorder:
                    importlib.import_module('only_imported')
                    importlib.import_module('also_read')
                    (root / 'also_read.py').read_text()
                found = recorder.record()
            finally:
                sys.path.remove(folder)
                for name in ('only_imported', 'also_read'):
                    sys.modules.pop(name, None)
            imported = str(root / 'only_imported.py')
            read = str(root / 'also_read.py')
            self.assertIn(imported, found['code'])
            self.assertNotIn(read, found['code'])
            self.assertIn(read, found['reads'])
            self.assertEqual(inputs.code_paths([found]) & {imported, read}, {imported})


if __name__ == '__main__':
    unittest.main()
