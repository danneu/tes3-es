"""plan/261104-1610/PO2, PO4: a failed or interrupted build step keeps its
previous output, and a reader never sees a partly written one."""
from __future__ import annotations

import contextlib
import io
import json
import os
from pathlib import Path
import stat
import tempfile
import unittest
from typing import Any
from unittest import mock

from fixture_layers import Declared, build, write
from tools.build import outputs


def tool(path: Path, body: str) -> str:
    """A fake command line tool at `path` running the shell `body`."""
    write(path, '#!/bin/sh\n' + body + '\n')
    path.chmod(path.stat().st_mode | stat.S_IXUSR)
    return str(path)


class Temp(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def quiet(self, run: Any, *args: Any) -> Any:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return run(*args)


class PluginTests(Temp):
    """The parent's plugins: each converted before any is published."""

    def setUp(self) -> None:
        super().setUp()
        self.tree = build(self.root / 'tree', Declared(
            'core', masters=['one', 'two'], plugins=[('One', 'one'), ('Two', 'two')]))
        first, second = self.tree.plugin_dirs('core')
        write(first / '00_header.json', json.dumps([{'type': 'Header', 'masters': []}]))
        write(second / '00_header.json', json.dumps(
            [{'type': 'Header', 'masters': [['One.esp', 0]]}]))
        self.out = self.tree.out('core')
        write(self.out / 'One.esp', 'old one')
        write(self.out / 'Two.esp', 'old two')
        write(self.out / 'Gone.esp', 'a plugin the layer no longer makes')
        write(self.out / 'One.000.esp', 'a tes3conv backup')

    def convert(self, body: str) -> None:
        converter = tool(self.root / 'bin/tes3conv', body)
        with mock.patch.dict(os.environ, {'TES3CONV': converter}):
            self.quiet(outputs.plugins, self.tree, 'core')

    def test_a_failed_conversion_keeps_every_previous_plugin(self) -> None:
        with self.assertRaises(outputs.mod_source.SourceError):
            self.convert('case "$1" in *Two*) exit 1;; esac; cp "$1" "$2"')
        self.assertEqual({p.name: p.read_text() for p in self.out.iterdir()},
                         {'One.esp': 'old one', 'Two.esp': 'old two',
                          'Gone.esp': 'a plugin the layer no longer makes',
                          'One.000.esp': 'a tes3conv backup'})

    def test_a_finished_build_replaces_the_plugins_and_drops_the_rest(self) -> None:
        self.convert('cp "$1" "$2"')
        self.assertEqual(sorted(p.name for p in self.out.iterdir()), ['One.esp', 'Two.esp'])
        one = self.out / 'One.esp'
        self.assertEqual(json.loads(one.read_text())[0]['masters'], [])
        # A later plugin's master size is the new master's, not the old one's.
        self.assertEqual(json.loads((self.out / 'Two.esp').read_text())[0]['masters'],
                         [['One.esp', one.stat().st_size]])

    def test_an_interrupted_publication_leaves_each_plugin_whole(self) -> None:
        real = os.replace

        def interrupt(src: Any, dst: Any) -> None:
            if Path(dst) == self.out / 'Two.esp':
                raise KeyboardInterrupt
            real(src, dst)
        with mock.patch('os.replace', side_effect=interrupt), \
                self.assertRaises(KeyboardInterrupt):
            self.convert('cp "$1" "$2"')
        self.assertEqual(json.loads((self.out / 'One.esp').read_text())[0]['type'], 'Header')
        self.assertEqual((self.out / 'Two.esp').read_text(), 'old two')


class ArchiveTests(Temp):
    """The parent's archive: packed and verified before it replaces the old."""

    def setUp(self) -> None:
        super().setUp()
        write(self.root / 'data/Sound/a.mp3', 'mp3')
        self.archive = write(self.root / 'out/tes3-es.bsa', 'old archive')

    def pack(self, body: str) -> int:
        packer = tool(self.root / 'bin/archivetool', body)
        return self.quiet(outputs.main, ['archive', packer, str(self.root / 'data'),
                                         str(self.archive)])

    def test_a_failed_pack_or_verify_keeps_the_old_archive(self) -> None:
        for body in ('exit 1',
                     '[ "$1" = create ] && echo partial > "$2"; exit 1',
                     '[ "$1" = create ] && echo new > "$2"; [ "$1" = verify ] && exit 1; exit 0'):
            with self.subTest(body=body):
                self.assertEqual(self.pack(body), 1)
                self.assertEqual(self.archive.read_text(), 'old archive')
                self.assertEqual(sorted(p.name for p in self.archive.parent.iterdir()),
                                 ['tes3-es.bsa'])

    def test_a_verified_pack_replaces_it(self) -> None:
        self.assertEqual(self.pack('[ "$1" = create ] && echo new > "$2"; exit 0'), 0)
        self.assertEqual(self.archive.read_text(), 'new\n')
        self.assertEqual(stat.S_IMODE(self.archive.stat().st_mode), 0o644)


class DumpTests(Temp):
    """An English dump the alignment rewrites (PO4, I5)."""

    def setUp(self) -> None:
        super().setUp()
        self.master = write(self.root / 'mw/Morrowind.esm', '[{"new": true}]')
        self.dump = write(self.root / 'dumps/Morrowind.json', '[{"old": true}]')

    def test_a_reader_during_the_rewrite_sees_the_whole_old_dump(self) -> None:
        # The converter writes half a dump, and a reader opens the target
        # while it runs; then the conversion fails.
        converter = tool(self.root / 'bin/tes3conv',
                         f'printf "[{{" > "$2"; "{self.root}/bin/read"; exit 1')
        tool(self.root / 'bin/read', f'cat "{self.dump}" > "{self.root}/seen"')
        with mock.patch.dict(os.environ, {'TES3CONV': converter}):
            code = self.quiet(outputs.main, ['convert', str(self.master), str(self.dump)])
        self.assertEqual(code, 1)
        self.assertEqual(json.loads((self.root / 'seen').read_text()), [{'old': True}])
        self.assertEqual(json.loads(self.dump.read_text()), [{'old': True}])
        self.assertEqual(sorted(p.name for p in self.dump.parent.iterdir()), ['Morrowind.json'])

    def test_the_new_dump_replaces_it_by_rename_with_its_json_name(self) -> None:
        converter = tool(self.root / 'bin/tes3conv',
                         'case "$2" in *.json) cp "$1" "$2";; *) exit 1;; esac')
        old_inode = self.dump.stat().st_ino
        with mock.patch.dict(os.environ, {'TES3CONV': converter}):
            self.assertEqual(self.quiet(outputs.main, ['convert', str(self.master),
                                                       str(self.dump)]), 0)
        self.assertEqual(json.loads(self.dump.read_text()), [{'new': True}])
        # A rename: a reader that opened the old file keeps reading it whole.
        self.assertNotEqual(self.dump.stat().st_ino, old_inode)


if __name__ == '__main__':
    unittest.main()
