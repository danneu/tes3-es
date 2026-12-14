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
from tools.build import in_place, outputs
from tools.checks import cache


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

    def test_a_finished_build_replaces_the_plugins_it_makes(self) -> None:
        self.convert('cp "$1" "$2"')
        one = self.out / 'One.esp'
        self.assertEqual(json.loads(one.read_text())[0]['masters'], [])
        # A later plugin's master size is the new master's, not the old one's.
        self.assertEqual(json.loads((self.out / 'Two.esp').read_text())[0]['masters'],
                         [['One.esp', one.stat().st_size]])

    def test_a_plugin_whose_bytes_are_unchanged_keeps_its_file(self) -> None:
        # A check that stats a plugin (errata, TOOL-0679) reuses only while
        # its inode and times hold, so an unchanged plugin is not replaced.
        self.convert('cp "$1" "$2"')
        before = {p.name: p.stat() for p in self.out.iterdir()}
        write(self.tree.plugin_dirs('core')[1] / '10_more.json',
              json.dumps([{'type': 'Book', 'id': 'b'}]))
        self.convert('cp "$1" "$2"')
        after = {p.name: p.stat() for p in self.out.iterdir()}
        same = [(s.st_ino, s.st_mtime_ns) for s in (before['One.esp'], after['One.esp'])]
        self.assertEqual(same[0], same[1])
        self.assertNotEqual(before['Two.esp'].st_ino, after['Two.esp'].st_ino)
        self.assertEqual(json.loads((self.out / 'Two.esp').read_text())[-1]['id'], 'b')

    def test_no_stage_folder_outlives_the_build(self) -> None:
        # The stage is the job's own scratch (TOOL-0678), so the check
        # runner keys nothing on it; none may be left for a later run.
        self.convert('cp "$1" "$2"')
        with self.assertRaises(outputs.mod_source.SourceError):
            self.convert('case "$1" in *Two*) exit 1;; esac; cp "$1" "$2"')
        self.assertEqual(sorted(p.name for p in self.tree.tmp('core').iterdir()),
                         [in_place.FOLDER, 'One.json', 'Two.json'])

    def test_a_joined_plugin_whose_bytes_are_unchanged_keeps_its_file(self) -> None:
        # The linkmap check holds the joined plugins by their status
        # (tools/checks/merge_order.py#files), so a rebuild with the same
        # bytes must not replace them.
        joined = self.tree.tmp('core') / 'One.json'
        with mock.patch.object(in_place, 'RACY_NS', 0):
            self.convert('cp "$1" "$2"')
            before = in_place.status(joined)
            write(self.tree.plugin_dirs('core')[1] / '10_more.json',
                  json.dumps([{'type': 'Book', 'id': 'b'}]))
            self.convert('cp "$1" "$2"')
        self.assertEqual(in_place.status(joined), before)
        self.assertEqual(json.loads((self.tree.tmp('core') / 'Two.json').read_text())[-1]['id'],
                         'b')

    def test_a_reader_of_the_joined_plugin_keeps_its_old_bytes(self) -> None:
        # TOOL-XXXX: the joined plugin is joined and filled in the stage,
        # then renamed into place, so a reader that opened it before a
        # rebuild reads the old file whole, never a partly written one.
        self.convert('cp "$1" "$2"')
        joined = self.tree.tmp('core') / 'Two.json'
        old = joined.read_bytes()
        with joined.open('rb') as reader:
            write(self.tree.plugin_dirs('core')[1] / '10_more.json',
                  json.dumps([{'type': 'Book', 'id': 'b'}]))
            self.convert('cp "$1" "$2"')
            self.assertEqual(reader.read(), old)
        self.assertEqual(json.loads(joined.read_text())[-1]['id'], 'b')

    def test_a_plugin_the_build_does_not_make_stays_as_it_was(self) -> None:
        # Regression: the build deleted the errata, which the errata build
        # writes after it, so that check's stored output never held. It
        # lists no out folder at all, so `build` can be reused (TOOL-0687).
        write(self.tree.place('core', 'errata'), '')
        errata = self.out / f"{self.tree.errata_plugin('core')}.esp"
        write(errata, 'errata')
        others = [errata, self.out / 'Gone.esp', self.out / 'One.000.esp']
        before = [p.stat() for p in others]
        self.convert('cp "$1" "$2"')
        self.assertEqual(sorted(p.name for p in self.out.iterdir()),
                         sorted(['One.esp', 'Two.esp', *(p.name for p in others)]))
        for path, was in zip(others, before):
            now = path.stat()
            self.assertEqual((now.st_ino, now.st_mtime_ns), (was.st_ino, was.st_mtime_ns))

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


class KeptDumpTests(Temp):
    """TOOL-0589: a dump whose master and converter are the ones it was
    converted from is kept, so its time and inode hold for every reader
    that keys a cache on them."""

    def setUp(self) -> None:
        super().setUp()
        self.master = write(self.root / 'mw/Morrowind.esm', '[{"id": "master"}]')
        self.dump = self.root / 'dumps/Morrowind.json'
        self.runs = self.root / 'runs'
        self.converter = tool(self.root / 'bin/tes3conv', f'echo x >> "{self.runs}"; cp "$1" "$2"')
        # By default the clock reads far enough ahead that every input's
        # stat is old enough to trust (`steady`).
        self.ahead = 10 * outputs.RACY_NS

    def convert(self) -> int:
        """Run `convert` and return how many times tes3conv has run in all."""
        real = outputs.clock_ns
        with mock.patch.dict(os.environ, {'TES3CONV': self.converter}), \
                mock.patch.object(outputs, 'clock_ns', lambda folder: real(folder) + self.ahead):
            self.assertEqual(self.quiet(outputs.main, ['convert', str(self.master),
                                                       str(self.dump)]), 0)
        return len(self.runs.read_text().splitlines())

    def test_the_racy_window_is_the_cache_one(self) -> None:
        self.assertEqual(outputs.RACY_NS, cache.RACY_NS)
        self.assertEqual(outputs.STORE, cache.STORE)

    def test_an_unchanged_master_keeps_the_dump_untouched(self) -> None:
        self.assertEqual(self.convert(), 1)
        before = self.dump.stat()
        self.assertEqual(self.convert(), 1)
        after = self.dump.stat()
        self.assertEqual((after.st_ino, after.st_mtime_ns, after.st_ctime_ns),
                         (before.st_ino, before.st_mtime_ns, before.st_ctime_ns))

    def test_each_input_of_the_dump_converts_it_again(self) -> None:
        self.assertEqual(self.convert(), 1)
        changes = {
            'the master': lambda: self.master.write_text('[{"id": "patched"}]'),
            'the converter': lambda: tool(Path(self.converter),
                                          f'echo x >> "{self.runs}"; cp "$1" "$2"; :'),
            'the dump': lambda: self.dump.write_text('[{"id": "edited"}]'),
            'a missing dump': self.dump.unlink,
        }
        runs = 1
        for name, change in changes.items():
            with self.subTest(name):
                change()
                runs += 1
                self.assertEqual(self.convert(), runs)
                self.assertEqual(json.loads(self.dump.read_text()),
                                 json.loads(self.master.read_text()))
                self.assertEqual(self.convert(), runs)

    def test_a_dump_whose_bytes_left_its_note_is_converted_again(self) -> None:
        # Every stat trusted, as when a rewrite keeps the dump's size and
        # times: the note's digest still tells.
        with mock.patch.object(outputs, 'steady', lambda path, now: [0]), \
                mock.patch.object(os, 'stat', self.frozen(os.stat)):
            self.assertEqual(self.convert(), 1)
            self.dump.write_text('[{"id": "MASTER"}]')
            self.assertEqual(self.convert(), 2)
            self.assertEqual(json.loads(self.dump.read_text()), [{'id': 'master'}])

    def test_a_master_changed_while_it_converts_leaves_no_note(self) -> None:
        # Regression (Codex review of TOOL-0589): the master changes after
        # tes3conv read it, and the conversion ends after the racy window,
        # so the new stat already looks trusted. A note would tie the old
        # dump to the new master for good.
        tool(Path(self.converter),
             f'echo x >> "{self.runs}"; cp "$1" "$2"; echo \'[{{"id": "new"}}]\' > "$1"')
        self.assertEqual(self.convert(), 1)
        self.assertEqual(json.loads(self.dump.read_text()), [{'id': 'master'}])
        self.assertFalse((self.dump.parent / outputs.CONVERTED).exists())
        tool(Path(self.converter), f'echo x >> "{self.runs}"; cp "$1" "$2"')
        self.assertEqual(self.convert(), 2)
        self.assertEqual(json.loads(self.dump.read_text()), [{'id': 'new'}])

    def test_an_input_changed_just_now_is_not_trusted_by_its_stat(self) -> None:
        self.ahead = 0
        self.assertEqual(self.convert(), 1)
        self.assertEqual(self.convert(), 2)
        self.assertFalse((self.dump.parent / outputs.CONVERTED).exists())

    def test_one_note_per_dump_is_left(self) -> None:
        self.convert()
        self.master.write_text('[{"id": "patched"}]')
        self.convert()
        notes = sorted(p.name for p in (self.dump.parent / outputs.CONVERTED).iterdir())
        self.assertEqual(len(notes), 1)
        self.assertTrue(notes[0].startswith('Morrowind.json.'))

    def frozen(self, real: Any) -> Any:
        """`os.stat` with the dump's identity fixed, as if no rewrite showed."""
        dump = str(self.dump)

        def stat_of(path: Any, *args: Any, **kwargs: Any) -> os.stat_result:
            found = real(path, *args, **kwargs)
            if os.fspath(path) != dump:
                return found
            values = list(found)
            values[stat.ST_INO] = values[stat.ST_SIZE] = 1
            values[stat.ST_MTIME] = values[stat.ST_CTIME] = 1
            return os.stat_result(values, {'st_mtime_ns': 1, 'st_ctime_ns': 1})
        return stat_of


if __name__ == '__main__':
    unittest.main()
