"""TOOL-0792: the archive is packed again exactly when its note no longer
holds: a picked asset, the picked set, the tool or the archive changed."""
from __future__ import annotations

import contextlib
import io
from pathlib import Path
import stat
import tempfile
import unittest
from unittest import mock

from fixture_layers import write
from tools.build import bsa


# A fake archive tool: `create` writes each staged file's path and bytes
# into the archive and logs the run; `verify` passes.
PACKER = '''#!/bin/sh
if [ "$1" = create ]; then
  echo run >> "$(dirname "$0")/runs"
  (cd "$3" && find . -type f | sort | while read -r f; do echo "$f"; cat "$f"; done) > "$2"
fi
exit 0
'''


class PackTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.tool = write(self.root / 'bin/archivetool', PACKER)
        self.tool.chmod(self.tool.stat().st_mode | stat.S_IXUSR)
        self.assets = self.root / 'assets'
        self.archive = self.root / 'out/tes3-es.bsa'
        self.tmp = self.root / 'tmp'
        self.listed = ['Sound/a.mp3', 'Textures/b.dds', 'l10n/x.yaml', 'Bookart/c.tga']
        for name in self.listed:
            write(self.assets / name, name)
        write(self.assets / 'Textures/.DS_Store', 'untracked')

    def pack(self) -> bool:
        listed = b'\0'.join(name.encode() for name in self.listed) + b'\0'
        with contextlib.redirect_stdout(io.StringIO()):
            return bsa.pack(str(self.tool), self.assets, self.archive, self.tmp, listed)

    def runs(self) -> int:
        return len((self.root / 'bin/runs').read_text().split())

    def test_it_packs_the_listed_files_of_the_packed_folders_only(self) -> None:
        self.assertTrue(self.pack())
        packed = self.archive.read_text()
        self.assertEqual(packed, './Bookart/c.tga\nBookart/c.tga./Sound/a.mp3\nSound/a.mp3'
                                 './Textures/b.dds\nTextures/b.dds')
        self.assertEqual(list(self.tmp.iterdir()), [])  # the stage is gone

    def test_nothing_changed_keeps_the_archive(self) -> None:
        self.pack()
        before = self.archive.stat()
        self.assertFalse(self.pack())
        self.assertEqual(self.runs(), 1)
        self.assertEqual(self.archive.stat().st_mtime_ns, before.st_mtime_ns)

    def test_an_unpacked_or_untracked_file_keeps_it(self) -> None:
        self.pack()
        write(self.assets / 'l10n/x.yaml', 'edited')
        write(self.assets / 'Sound/new.mp3', 'untracked')
        self.assertFalse(self.pack())

    def test_each_change_packs_again(self) -> None:
        def edit() -> None:
            write(self.assets / 'Sound/a.mp3', 'edited')

        def add() -> None:
            write(self.assets / 'Textures/d.dds', 'added')
            self.listed.append('Textures/d.dds')

        def remove_from_git() -> None:
            self.listed.remove('Textures/b.dds')

        def delete_from_disk() -> None:  # git still lists it
            (self.assets / 'Textures/b.dds').unlink()

        def delete_archive() -> None:
            self.archive.unlink()

        def edit_archive() -> None:
            write(self.archive, 'tampered')

        def delete_note() -> None:
            bsa.note_path(self.archive).unlink()

        def change_tool() -> None:
            self.tool.write_text(PACKER + '# another build\n')

        for change in (edit, add, remove_from_git, delete_from_disk, delete_archive,
                       edit_archive, delete_note, change_tool):
            with self.subTest(change=change.__name__):
                self.setUp()  # a fresh tree for each change
                self.pack()
                change()
                self.assertTrue(self.pack())
                self.assertFalse(self.pack())
                if change in (remove_from_git, delete_from_disk):
                    self.assertNotIn('b.dds', self.archive.read_text())

    def test_an_input_changed_while_it_packed_leaves_no_note(self) -> None:
        key = bsa.inputs_key
        calls: list[int] = []

        def moving(*args: object) -> str:
            calls.append(1)
            return key(*args) + str(len(calls))  # type: ignore[arg-type]
        with mock.patch.object(bsa, 'inputs_key', side_effect=moving):
            self.assertTrue(self.pack())
        self.assertFalse(bsa.note_path(self.archive).exists())
        self.assertTrue(self.pack())

    def test_a_failed_pack_keeps_the_archive_and_its_note(self) -> None:
        self.pack()
        held = self.archive.read_text()
        write(self.assets / 'Sound/a.mp3', 'edited')
        self.tool.write_text('#!/bin/sh\nexit 1\n')
        listed = io.TextIOWrapper(io.BytesIO('\0'.join(self.listed).encode()))
        with contextlib.redirect_stderr(io.StringIO()), mock.patch('sys.stdin', listed):
            code = bsa.main([str(self.tool), str(self.assets), str(self.archive), str(self.tmp)])
        self.assertEqual(code, 1)
        self.assertEqual(self.archive.read_text(), held)
        self.assertEqual(list(self.tmp.iterdir()), [])

    def test_the_picked_folders_are_the_cache_declared_ones(self) -> None:
        from tools.checks import cache
        self.assertIs(bsa.PACKED, cache.PACKED)
        self.assertEqual(bsa.picked(b'Bookart\0Bookarts/x\0Sound/a\0Textures\0'),
                         ['Bookart', 'Sound/a', 'Textures'])
