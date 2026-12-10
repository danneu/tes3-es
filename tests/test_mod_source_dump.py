"""TOOL-0789: `tools/mods/source.py#dump_each` dumps a mod's source before a
build chain's start, makes nothing when the pinned dump is there, and drops a
dump whose source changed while it was made."""
from __future__ import annotations

import hashlib
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest import mock

import mod_fixture as fx
from tools import layout
from tools.mods import source as mod_source


class DumpEachTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.tree = fx.make(Path(temp.name), records=fx.source())
        override = layout.override(self.tree)
        override.__enter__()
        self.addCleanup(override.__exit__, None, None, None)
        shutil.rmtree(self.tree.tmp('ed') / 'source', ignore_errors=True)
        pin = mod_source.pin_of(self.tree, 'ed')
        self.dump = mod_source.dump_path(self.tree, 'ed', pin.sha256)
        self.source = self.tree.source('ed') / pin.file

    def converted(self, then: str = '') -> mock._patch:  # type: ignore[type-arg]
        """tes3conv stood in for: it writes an empty list, and appends
        `then` to the source after reading it."""
        def tes3conv(source: Path, target: Path) -> str:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(b'[]')
            if then:
                source.write_text(source.read_text() + then)
            return hashlib.sha256(b'[]').hexdigest()
        return mock.patch.object(mod_source, 'tes3conv', side_effect=tes3conv)

    def test_a_missing_dump_is_made_and_a_present_one_left(self) -> None:
        with self.converted() as made:
            mod_source.dump_each(self.tree, ['ed'])
            self.assertTrue(self.dump.is_file())
            mod_source.dump_each(self.tree, ['ed'])
        self.assertEqual(made.call_count, 1)

    def test_a_dump_whose_source_changed_meanwhile_is_dropped(self) -> None:
        with self.converted(then=' '):
            mod_source.dump_each(self.tree, ['ed'])
        self.assertFalse(self.dump.exists())

    def test_a_dump_whose_source_vanished_meanwhile_is_dropped(self) -> None:
        def tes3conv(source: Path, target: Path) -> str:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(b'[]')
            source.unlink()
            return hashlib.sha256(b'[]').hexdigest()
        with mock.patch.object(mod_source, 'tes3conv', side_effect=tes3conv):
            mod_source.dump_each(self.tree, ['ed'])
        self.assertFalse(self.dump.exists())

    def test_a_pinned_file_outside_the_source_folder_is_not_read(self) -> None:
        pin = self.tree.path('ed', 'mod-source')
        text = pin.read_text(encoding='utf-8')
        outside = self.tree.source('ed').parent / 'outside.esp'
        shutil.copy(self.source, outside)
        pin.write_text(text.replace(f'"{self.source.name}"', '"../outside.esp"', 1),
                       encoding='utf-8')
        self.assertNotEqual(pin.read_text(encoding='utf-8'), text)
        with self.converted() as made:
            mod_source.dump_each(self.tree, ['ed'])
        self.assertEqual(made.call_count, 0)

    def test_a_missing_source_is_left_to_mod_source(self) -> None:
        self.source.unlink()
        with self.converted() as made:
            mod_source.dump_each(self.tree, ['ed'])
        self.assertEqual(made.call_count, 0)
        self.assertFalse(self.dump.exists())

    def test_the_pins_head_names_what_the_whole_pin_does(self) -> None:
        pin = mod_source.pin_of(self.tree, 'ed')
        self.assertEqual(mod_source.pinned_dump(self.tree, 'ed'), (pin.file, self.dump))


if __name__ == '__main__':
    unittest.main()
