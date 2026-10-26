"""The release's decision, record and zip step (tools/build/release.py)."""
from __future__ import annotations

import contextlib
import io
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from fixture_layers import Declared, build, isolated_git_env, write
from tools import layout
from tools.build import release

HEADER = '# layer\tversion\tsha256\tnote\n'


class ReleaseTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.tree = build(self.root,
                          Declared('core', masters=['M'], plugins=[('M (es)', 'M')],
                                   version='1.0.0'),
                          Declared('mod', parent='core', mod='Mod.esp'))
        self.table = write(self.tree.place('core', 'releases'), HEADER)
        self.zips = self.tree.releases()

    def staged(self, layer: str, text: str) -> release.Staged:
        item = self.tree.layer(layer)
        folder = self.root / 'stage' / layer / item.release
        write(folder / 'a.txt', text)
        write(folder / 'sub' / 'b.txt', 'b')
        return release.Staged(layer, item.release, item.version, folder,
                              release.content_hash(folder))

    def record(self, item: release.Staged, digest: str) -> None:
        with self.table.open('a', encoding='utf-8') as stream:
            stream.write(f'{item.layer}\t{item.version}\t{digest}\tbuilt from x\n')

    def publish(self, staged: list[release.Staged], clean: bool = True,
                dirty: bool = False) -> tuple[int, str]:
        shown = io.StringIO()
        with contextlib.redirect_stdout(shown):
            code = release.publish(self.tree, staged, clean, dirty, 'abc')
        return code, shown.getvalue()

    def names(self) -> list[str]:
        return sorted(p.name for p in self.zips.iterdir()) if self.zips.is_dir() else []

    def test_clean_writes_the_zip_and_the_record(self) -> None:
        item = self.staged('core', 'x')
        code, shown = self.publish([item])
        self.assertEqual(code, 0)
        self.assertEqual(self.names(), [f'{item.name}-1.0.0.zip'])
        with zipfile.ZipFile(self.zips / f'{item.name}-1.0.0.zip') as archive:
            self.assertEqual(sorted(archive.namelist()),
                             [f'{item.name}/a.txt', f'{item.name}/sub/b.txt'])
        self.assertEqual(release.read_records(self.table),
                         {('core', '1.0.0'): item.digest})
        self.assertIn('core 1.0.0 clean', shown)

    def test_unchanged_leaves_the_zip_and_writes_a_missing_one(self) -> None:
        item = self.staged('core', 'x')
        self.record(item, item.digest)
        before = self.table.read_text()
        target = write(self.zips / release.zip_name(item), 'old zip')
        code, shown = self.publish([item])
        self.assertEqual((code, target.read_text()), (0, 'old zip'))
        self.assertIn('core 1.0.0 unchanged', shown)
        target.unlink()
        code, _ = self.publish([item])
        self.assertEqual(code, 0)
        self.assertTrue(zipfile.is_zipfile(target))
        self.assertEqual(self.table.read_text(), before)

    def test_a_changed_version_is_refused(self) -> None:
        item = self.staged('core', 'x')
        self.record(item, '0' * 64)
        before = self.table.read_text()
        code, shown = self.publish([item])
        self.assertEqual(code, 1)
        self.assertEqual(self.names(), [])
        self.assertEqual(self.table.read_text(), before)
        self.assertIn('core 1.0.0 refused', shown)
        self.assertIn('bump the version', shown)

    def test_a_changed_version_with_dirty_writes_the_dirty_zip_alone(self) -> None:
        item = self.staged('core', 'x')
        self.record(item, '0' * 64)
        before = self.table.read_text()
        clean = write(self.zips / release.zip_name(item), 'released zip')
        code, shown = self.publish([item], dirty=True)
        self.assertEqual(code, 0)
        self.assertEqual(clean.read_text(), 'released zip')
        self.assertTrue(zipfile.is_zipfile(self.zips / f'{item.name}-1.0.0-dirty.zip'))
        self.assertEqual(self.table.read_text(), before)
        self.assertIn('core 1.0.0 dirty', shown)

    def test_a_dirty_tree_is_refused_and_released_dirty_with_the_flag(self) -> None:
        item = self.staged('core', 'x')
        code, shown = self.publish([item], clean=False)
        self.assertEqual((code, self.names()), (1, []))
        self.assertIn('uncommitted', shown)
        code, _ = self.publish([item], clean=False, dirty=True)
        self.assertEqual((code, self.names()), (0, [f'{item.name}-1.0.0-dirty.zip']))
        self.assertEqual(self.table.read_text(), HEADER)

    def test_one_refusal_writes_nothing_for_any_layer(self) -> None:
        core = self.staged('core', 'x')
        mod = self.staged('mod', 'y')
        self.record(mod, '0' * 64)
        before = self.table.read_text()
        old = write(self.zips / 'tes3-old.zip', 'other release')
        code, shown = self.publish([core, mod])
        self.assertEqual(code, 1)
        self.assertEqual(self.names(), ['tes3-old.zip'])
        self.assertEqual(self.table.read_text(), before)
        self.assertEqual(old.read_text(), 'other release')
        self.assertIn('core 1.0.0 clean', shown)
        self.assertIn('mod 1.0.0 refused', shown)
        self.assertIn('no zip and no record', shown)

    def test_every_layer_released_together(self) -> None:
        core = self.staged('core', 'x')
        mod = self.staged('mod', 'y')
        self.record(mod, mod.digest)
        code, _ = self.publish([core, mod])
        self.assertEqual(code, 0)
        self.assertEqual(self.names(), [f'{core.name}-1.0.0.zip', f'{mod.name}-1.0.0.zip'])
        self.assertEqual(release.read_records(self.table),
                         {('core', '1.0.0'): core.digest, ('mod', '1.0.0'): mod.digest})

    def test_a_written_zip_replaces_the_old_file_without_merging(self) -> None:
        item = self.staged('core', 'x')
        target = self.zips / release.zip_name(item, dirty=True)
        target.parent.mkdir(parents=True)
        with zipfile.ZipFile(target, 'w') as archive:
            archive.writestr(f'{item.name}/stale.txt', 'gone')
        release.write_zip(item.folder, target)
        with zipfile.ZipFile(target) as archive:
            self.assertNotIn(f'{item.name}/stale.txt', archive.namelist())
        self.assertEqual(self.names(), [target.name])

    def test_a_second_row_for_a_version_is_an_error(self) -> None:
        item = self.staged('core', 'x')
        self.record(item, 'a' * 64)
        self.record(item, 'b' * 64)
        with self.assertRaises(ValueError):
            release.read_records(self.table)

    def test_the_hash_reads_paths_and_bytes_not_times(self) -> None:
        item = self.staged('core', 'x')
        path = item.folder / 'a.txt'
        os.utime(path, (0, 0))
        self.assertEqual(release.content_hash(item.folder), item.digest)
        path.write_text('y')
        self.assertNotEqual(release.content_hash(item.folder), item.digest)
        path.write_text('x')
        path.rename(item.folder / 'c.txt')
        self.assertNotEqual(release.content_hash(item.folder), item.digest)

    def test_the_zip_hash_is_the_folder_hash(self) -> None:
        item = self.staged('core', 'x')
        target = self.zips / release.zip_name(item)
        release.write_zip(item.folder, target)
        self.assertEqual(release.zip_hash(target, item.name), item.digest)
        with zipfile.ZipFile(target, 'a') as archive:
            archive.writestr('stray.txt', 'x')
        with self.assertRaisesRegex(ValueError, 'outside'):
            release.zip_hash(target, item.name)

    def test_dirty_is_a_flag_not_the_layer(self) -> None:
        for argv in (['--dirty'], ['--dirty', 'mod'], ['mod', '--dirty']):
            with self.subTest(argv=argv):
                args = release.parse(argv)
                self.assertTrue(args.dirty)
                self.assertEqual(args.layer, '' if argv == ['--dirty'] else 'mod')

    def test_main_checks_once_and_stops_on_a_failed_check(self) -> None:
        calls: list[str] = []

        def failing(layer: str) -> int:
            calls.append(layer)
            return 1

        with layout.override(self.tree), patch.object(release, 'stage') as stage, \
                contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(release.main([], checks=failing), 1)
            self.assertEqual(release.main(['mod'], checks=failing), 1)
        stage.assert_not_called()
        self.assertEqual(calls, ['core', 'mod'])

    def test_a_draft_is_refused_before_any_check(self) -> None:
        tree = build(self.root / 'draft', Declared('core'),
                     Declared('wip', parent='core', mod='W.esp', draft=True))
        with layout.override(tree), contextlib.redirect_stdout(io.StringIO()) as shown:
            self.assertEqual(release.main([], checks=lambda _layer: self.fail('checked')), 1)
        self.assertIn('wip 0.0.0 refused', shown.getvalue())


class CleanTreeTests(unittest.TestCase):
    def test_only_the_release_table_may_be_uncommitted(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            env = isolated_git_env()

            def git(*args: str) -> None:
                subprocess.run(['git', *args], cwd=root, env=env, check=True,
                               capture_output=True)

            git('init', '-q')
            table = write(root / 'record.tsv', HEADER)
            write(root / 'kept.txt', 'a')
            git('add', '.')
            git('commit', '-q', '-m', 'start')
            self.assertTrue(release.tree_is_clean(root, table, env))
            write(table, HEADER + 'core\t1\tx\tn\n')
            self.assertTrue(release.tree_is_clean(root, table, env))
            write(root / 'new' / 'untracked.txt', 'n')
            self.assertFalse(release.tree_is_clean(root, table, env))
            (root / 'new' / 'untracked.txt').unlink()
            write(root / 'kept.txt', 'b')
            self.assertFalse(release.tree_is_clean(root, table, env))


if __name__ == '__main__':
    unittest.main()
