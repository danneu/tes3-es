"""The release's decision, record and zip step (tools/build/release.py)."""
from __future__ import annotations

from collections.abc import Iterator
import contextlib
from dataclasses import replace
import io
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from fixture_layers import Declared, build, build_plugins, isolated_git_env, write
import mod_fixture as fx
from tools import layout
from tools.build import playtest, release
from tools.mods import guard, source as mod_source

HEADER = '# layer\tversion\tsha256\tnote\n'


def record(tag: bytes, body: bytes) -> bytes:
    """One plugin record: its tag, its body's size, eight bytes of flags,
    then the body."""
    return tag + len(body).to_bytes(4, 'little') + bytes(8) + body


def english_mod(tree: layout.Tree, layer: str, version: str = '1.0') -> None:
    """Put the layer's English mod in place, pinned at `version`: the
    release asks it for the topics its `.mrk` keys (tools/links/markup.py)."""
    fx.write_source(tree, layer, [fx.header([])])
    pin = mod_source.pin_of(tree, layer)
    mod_source.write_pin(tree.place(layer, 'mod-source'), replace(pin, version=version))


@contextlib.contextmanager
def settled(loose: list[str] | None = None, tagged: bool = False) -> Iterator[None]:
    """Git as `release.main` reads it, for a fixture that is no repository:
    at commit abc, with `loose` uncommitted."""
    with patch.object(release, 'uncommitted', return_value=loose or []), \
            patch.object(release, 'head', return_value='abc'), \
            patch.object(release, 'tagged', return_value=tagged):
        yield


def tes3(count: int) -> bytes:
    """A plugin file: a TES3 header, then `count` records."""
    return record(b'TES3', b'HEDR' + bytes(304)) + record(b'STAT', b'NAME') * count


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

    def test_one_dirty_layer_makes_a_clean_one_dirty(self) -> None:
        # The mod changed since its release; core has no row yet. A clean
        # core row would pin 1.0.0 to content the mod's 1.0.0 row does not
        # go with (as the bundle did beside dirty layers).
        core = self.staged('core', 'x')
        mod = self.staged('mod', 'y')
        self.record(mod, '0' * 64)
        before = self.table.read_text()
        code, shown = self.publish([core, mod], dirty=True)
        self.assertEqual(code, 0)
        self.assertEqual(self.names(), [f'{core.name}-1.0.0-dirty.zip',
                                        f'{mod.name}-1.0.0-dirty.zip'])
        self.assertEqual(self.table.read_text(), before)
        self.assertIn('core 1.0.0 dirty: first release of this version, but another layer '
                      'is dirty', shown)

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

        with layout.override(self.tree), settled(), patch.object(release, 'stage') as stage, \
                contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(release.main([], checks=failing), 1)
            self.assertEqual(release.main(['mod'], checks=failing), 1)
        stage.assert_not_called()
        self.assertEqual(calls, ['core', 'mod'])

    def test_a_dirty_tree_is_refused_before_the_checks_and_its_files_named(self) -> None:
        # TOOL-0924: the checks take minutes, and a new row needs a clean tree.
        shown = io.StringIO()
        with layout.override(self.tree), settled(['a.md']), contextlib.redirect_stderr(shown):
            self.assertEqual(release.main([], checks=lambda _l: self.fail('checked')), 1)
        self.assertIn('core, mod would be new', shown.getvalue())
        self.assertIn('  a.md', shown.getvalue())

    def test_a_commit_made_during_the_run_stops_it(self) -> None:
        shown = io.StringIO()
        with layout.override(self.tree), settled(), \
                patch.object(release, 'head', side_effect=['abc', 'def']), \
                patch.object(release, 'stage', side_effect=lambda _t, name: name), \
                patch.object(release, 'publish') as publish, contextlib.redirect_stderr(shown):
            self.assertEqual(release.main([], checks=lambda _l: 0), 1)
        publish.assert_not_called()
        self.assertIn('made during the run', shown.getvalue())

    def test_an_unchanged_row_moves_to_the_commit_of_a_new_one(self) -> None:
        # A fix to one layer before the release goes out: publish.py sends
        # one commit, and the other layer's content is the same there.
        core, mod = self.staged('core', 'x'), self.staged('mod', 'y')
        for restamp, notes in ((False, ['built from x', 'built from abc']),
                               (True, ['built from abc'] * 2)):
            with self.subTest(restamp=restamp):
                write(self.table, HEADER)
                self.record(core, core.digest)
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(release.publish(self.tree, [core, mod], True, False, 'abc',
                                                     restamp), 0)
                rows = release.read_table(self.table)
                self.assertEqual([row.note for row in rows.values()], notes)
                self.assertEqual([row.sha256 for row in rows.values()],
                                 [core.digest, mod.digest])

    def test_rows_of_one_commit_are_left_as_they_are(self) -> None:
        item = self.staged('core', 'x')
        self.record(item, item.digest)
        before = self.table.read_text()
        with contextlib.redirect_stdout(io.StringIO()):
            release.publish(self.tree, [item], True, False, 'abc', True)
        self.assertEqual(self.table.read_text(), before)

    def test_a_full_release_checks_the_set_of_each_head(self) -> None:
        # plan/261126-1044/D13: core's run leaves the TR set out, so the
        # release runs that set's own.
        tree = build(self.root / 'sets', Declared('core'),
                     Declared('mod', parent='core', mod='Mod.esp'),
                     Declared('td', parent='core', mod='T.esm', bundle=False),
                     Declared('tr', parent='td', mod='R.esm'))
        calls: list[str] = []

        def checks(layer: str) -> int:
            calls.append(layer)
            return 0 if layer == 'core' else 1

        write(tree.place('core', 'releases'), HEADER)
        with layout.override(tree), settled(), patch.object(release, 'stage') as stage, \
                contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(release.main([], checks=checks), 1)
        stage.assert_not_called()
        self.assertEqual(calls, ['core', 'td'])

    def test_the_release_runs_every_check_and_reuses_none(self) -> None:
        # A commit's `just precommit` may reuse stored results; the release's
        # run is the full one that bounds a stale reused pass (TOOL-0440).
        with patch.object(release.subprocess, 'run') as run:
            run.return_value = subprocess.CompletedProcess([], 0)
            self.assertEqual(release.run_checks('core'), 0)
        command: list[str] = run.call_args.args[0]
        self.assertEqual(command[1:], ['-m', 'tools.checks.runner', '--layer', 'core'])
        self.assertNotIn('--reuse', command)

    def test_a_full_release_skips_each_draft_and_names_it(self) -> None:
        # plan/261126-1044/D15: the drafts stay on master, so a full release
        # ships the rest; a layer on a draft masters its plugin, so it waits too.
        tree = build(self.root / 'draft', Declared('core'),
                     Declared('mod', parent='core', mod='Mod.esp'),
                     Declared('wip', parent='core', mod='W.esp', draft=True),
                     Declared('td', parent='core', mod='T.esm', bundle=False, draft=True),
                     Declared('tr', parent='td', mod='R.esm'))
        write(tree.place('core', 'releases'), HEADER)
        self.assertEqual([key for key, _ in release.units(tree)], ['core', 'mod'])
        calls: list[str] = []

        def checks(layer: str) -> int:
            calls.append(layer)
            return 0

        with layout.override(tree), \
                patch.object(release, 'stage', side_effect=lambda _tree, name: name), \
                patch.object(release, 'publish', return_value=0) as publish, \
                settled(), contextlib.redirect_stdout(io.StringIO()) as shown:
            self.assertEqual(release.main([], checks=checks), 0)
        # A draft head's set ships nothing, so its checks do not run.
        self.assertEqual(calls, ['core'])
        self.assertEqual(publish.call_args.args[1], ['core', 'mod'])
        self.assertEqual([line for line in shown.getvalue().splitlines() if 'skipped' in line],
                         ['release: td 0.0.0 skipped: a draft ([mod] draft = true in its '
                          'layer.toml)',
                          'release: tr 0.0.0 skipped: it loads on the draft td',
                          'release: wip 0.0.0 skipped: a draft ([mod] draft = true in its '
                          'layer.toml)'])
        for named in ('wip', 'td', 'tr'):
            with self.subTest(named=named), layout.override(tree), \
                    contextlib.redirect_stdout(io.StringIO()) as shown:
                self.assertEqual(release.main([named], checks=lambda _l: self.fail('checked')), 1)
                self.assertIn(f'{named} 0.0.0 refused', shown.getvalue())
            with self.subTest(staged=named), self.assertRaisesRegex(ValueError, 'draft'):
                release.stage(tree, named)


# The fixture's erratas (plan/261111-1730/D8): its root's first master is M.
CORE_ERRATA = 'M - correcciones extra (es).esp'
PFP_ERRATA = 'P - correcciones extra (es).esp'
# What core's zip tells a player who installs zip by zip about its riders:
# below the zips of P and E, which the bundle loads before them.
MOVED = ('- ¿Usas P o E en español? Estos archivos van debajo de los suyos:\n'
         '  arrástralos en el lanzador, o mueve sus líneas en tu openmw.cfg. Si\n'
         '  quedan encima, pueden perder objetos.\n')
ZIP_MOVED = '# Si usas P o E en español, mueve estas líneas debajo de las suyas.'


class BundleTests(unittest.TestCase):
    """The bundle: every layer's plugins and erratas in one folder, in the
    set's order."""

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.tree = build(self.root,
                          Declared('core', masters=['M'], plugins=[('M (es)', 'M')],
                                   version='1.0.0'),
                          Declared('pfp', parent='core', mod='P.esm'),
                          Declared('ed', parent='core', mod='E.ESP', after=['pfp']))
        self.table = write(self.tree.place('core', 'releases'), HEADER)
        write(self.tree.place('core', 'errata'), '')
        for layer in ('core', 'pfp', 'ed'):
            write(self.tree.place(layer, 'leeme'), f'{layer} @VERSION@\n')
        # Core's notes tell a zip player where its riders go (`riders_below`).
        write(self.tree.place('core', 'leeme'), 'core @VERSION@\n@BELOW@\n')
        write(self.tree.place('core', 'leeme-bundle'), 'completo @VERSION@\n')
        for layer, version in (('pfp', '5.0'), ('ed', '1.3')):
            english_mod(self.tree, layer, version)
        # The font ships as an asset; the ini is read by fallback.lines,
        # which the test replaces.
        write(self.tree.place('core', 'ini-built'), '')
        write(self.tree.place('core', 'font'), '')
        for layer, plugin in (('core', 'M (es).esp'), ('core', CORE_ERRATA),
                              ('pfp', 'P (es).esp'), ('pfp', PFP_ERRATA),
                              ('ed', 'E (es).esp')):
            write(self.tree.out(layer) / plugin, plugin)
        # Core's `.mrk` rows key its game's topics (tools/links/markup.py#rows).
        build_plugins(self.tree, 'core')
        env = isolated_git_env()
        for args in (['init', '-q'], ['add', '.']):
            subprocess.run(['git', *args], cwd=self.root, env=env, check=True,
                           capture_output=True)
        self.enterContext(patch.dict(os.environ, env, clear=True))
        self.enterContext(patch.object(release.fallback, 'lines', return_value=['fallback=x']))

    def test_the_bundle_is_named_after_the_root_release(self) -> None:
        self.assertEqual(self.tree.bundle(), 'core-completo')
        self.tree.place('core', 'errata').unlink()
        self.assertIsNone(self.tree.bundle())
        self.assertEqual([key for key, _ in release.units(self.tree)], ['core', 'pfp', 'ed'])

    def test_the_folder_holds_every_zips_content_in_their_blocks_order(self) -> None:
        # plan/261111-1730/D5: each layer's errata right after its plugins.
        # plan/261112-1826/I3: a plugin's companion files ship beside it.
        for companion in ('M (es).cel', 'M (es).top'):
            write(self.tree.out('core') / companion, companion)
        core = release.stage(self.tree, 'core').folder
        self.assertLessEqual({'M (es).cel', 'M (es).top'}, {p.name for p in core.iterdir()})
        item = release.stage_bundle(self.tree, 'core-completo')
        self.assertEqual((item.layer, item.name, item.version),
                         ('core-completo', 'core-completo', '1.0.0'))
        files = sorted(p.relative_to(item.folder).as_posix()
                       for p in item.folder.rglob('*') if p.is_file())
        self.assertEqual(files, ['E (es).esp', 'Fonts/TES3ES_Cards.omwfont', 'LEEME.txt',
                                 'M (es).cel', 'M (es).esp', 'M (es).top', CORE_ERRATA,
                                 'P (es).esp', PFP_ERRATA, 'VERSION', 'pegar-en-openmw.cfg'])
        self.assertEqual((item.folder / 'LEEME.txt').read_text(), 'completo 1.0.0\n')
        block = (item.folder / 'pegar-en-openmw.cfg').read_text().splitlines()
        self.assertEqual([line for line in block if line.startswith('content=')],
                         ['content=M (es).esp', f'content={CORE_ERRATA}', 'content=P (es).esp',
                          f'content={PFP_ERRATA}', 'content=E (es).esp'])
        self.assertIn('data="/ruta/completa/a/core-completo"', block)
        self.assertEqual(block[0], '# --- core-completo: inicio ---')

    def test_each_install_loads_the_layers_in_the_order_its_checks_judge(self) -> None:
        # The block the bundle writes is the order the bundle's checks judge
        # (tools/layout.py#Tree.installed): the rider `ab` before `ed`, which
        # a set loads before; the TR install is that block with the set's
        # lines before `ed`'s (plan/261126-1044/Q7), so both keep one order.
        layout.write_layer(self.root, 'ab', 'core', [], [], mod='A.esp', after=['pfp'],
                           in_parent=True)
        layout.write_layer(self.root, 'td', 'core', [], [], mod='T.esm', bundle=False,
                           after=['pfp'], before=['ed'])
        tree = layout.Tree(self.root)
        english_mod(tree, 'ab')
        write(tree.out('ab') / 'A (es).esp', 'a')
        with layout.override(tree):
            folder = release.stage_bundle(tree, 'core-completo').folder
        owner = {str(item.overlay): item.id for item in tree.mods()}
        pasted = [owner[line.split('=', 1)[1]]
                  for line in (folder / 'pegar-en-openmw.cfg').read_text().splitlines()
                  if line.lstrip('#').startswith('content=') and line.split('=', 1)[1] in owner]
        self.assertEqual(pasted, ['pfp', 'ab', 'ed'])
        self.assertEqual([item.id for item in tree.installed('core')], pasted)
        late = {item.id for item in tree.late('td')}
        self.assertEqual([item.id for item in tree.installed('td')],
                         [n for n in pasted if n not in late] + ['td']
                         + [n for n in pasted if n in late])
        # A zip player pastes `ed`'s block after core's, so the riders go
        # below PfP's alone.
        self.assertEqual(release.riders_below(tree, 'core'), ['P'])

    def test_a_set_s_folder_lists_each_rider_where_its_install_loads_it(self) -> None:
        # plan/261113-1846/I7: Rebirth's patch plugin loads before the main
        # plugin that ships it, so its switched-off line comes first.
        layout.write_layer(self.root, 'zp', 'core', [], [], mod='Z.esm', in_parent=True,
                           joins='rb')
        layout.write_layer(self.root, 'rb', 'core', [], [], mod='B.esp', bundle=False,
                           after=['zp'])
        layout.write_layer(self.root, 'ad', 'core', [], [], mod='A.esp', in_parent=True,
                           joins='rb', after=['rb'])
        tree = layout.Tree(self.root)
        for layer in ('zp', 'rb', 'ad'):
            english_mod(tree, layer)
            write(tree.out(layer) / str(tree.layer(layer).overlay), layer)
        write(tree.place('rb', 'leeme'), 'rb\n@OPTIONAL@\n')
        folder = release.stage(tree, 'rb').folder
        block = (folder / 'pegar-en-openmw.cfg').read_text().splitlines()
        self.assertEqual([line for line in block if 'content=' in line],
                         ['#content=Z (es).esp', 'content=B (es).esp', '#content=A (es).esp'])

    def test_a_set_s_folder_says_which_of_core_s_riders_go_below_it(self) -> None:
        # TOOL-0915: core's block, pasted first, lists the official plugins'
        # lines above Rebirth's block, but its set loads before them.
        for name, draft in (('off', False), ('raw', True)):
            layout.write_layer(self.root, name, 'core', [], [], mod=f'{name}.esp', draft=draft,
                               in_parent=True)
        layout.write_layer(self.root, 'rb', 'core', [], [], mod='B.esp', bundle=False,
                           before=['off', 'raw'], without=['pfp', 'ed'])
        tree = layout.Tree(self.root)
        for name in ('off', 'raw', 'rb'):
            english_mod(tree, name)
            write(tree.out(name) / str(tree.layer(name).overlay), name)
        write(tree.place('rb', 'leeme'), 'rb\n')
        with self.assertRaisesRegex(ValueError, "need a line @LATE@.*put off below this folder's"):
            release.stage(tree, 'rb')
        write(tree.place('rb', 'leeme'), 'rb\n@LATE@\n')
        folder = release.stage(tree, 'rb').folder
        self.assertIn('- ¿Usas off en español? Esos archivos van debajo de los de esta',
                      (folder / 'LEEME.txt').read_text())
        self.assertIn('# Si usas off en español, mueve sus líneas debajo de este bloque.',
                      (folder / 'pegar-en-openmw.cfg').read_text().splitlines())

    def test_core_s_notes_must_say_where_a_zip_player_puts_its_riders(self) -> None:
        layout.write_layer(self.root, 'off', 'core', [], [], mod='O.esp', after=['pfp'],
                           in_parent=True)
        tree = layout.Tree(self.root)
        english_mod(tree, 'off')
        write(tree.out('off') / 'O (es).esp', 'o')
        write(tree.place('core', 'leeme'), 'usa:\n@OPTIONAL@\n')
        with self.assertRaisesRegex(ValueError, 'need a line @BELOW@.*below P, E'):
            release.stage(tree, 'core')

    def test_a_layer_outside_the_bundles_set_has_its_zip_and_no_place_in_the_bundle(self) -> None:
        # plan/261126-1044/D13 (Q2): the TR layers stay out of the bundle.
        layout.write_layer(self.root, 'td', 'core', [], [], mod='T.esm', bundle=False)
        tree = layout.Tree(self.root)
        write(tree.out('td') / 'T (es).esp', 'T (es).esp')
        self.assertEqual([key for key, _ in release.units(tree)],
                         ['core', 'pfp', 'ed', 'td', 'core-completo'])
        with layout.override(tree):
            folder = release.stage_bundle(tree, 'core-completo').folder
        block = (folder / 'pegar-en-openmw.cfg').read_text()
        self.assertNotIn('T (es)', block)
        self.assertFalse((folder / 'T (es).esp').exists())

    def test_the_notes_name_the_english_version_each_mod_layer_pins(self) -> None:
        # plan/261111-1152/AR7: an overlay is built for one English version.
        write(self.tree.place('pfp', 'leeme'), 'pfp @VERSION@ para P @MOD_VERSION:pfp@\n')
        write(self.tree.place('core', 'leeme-bundle'),
              'completo @VERSION@: P @MOD_VERSION:pfp@, E @MOD_VERSION:ed@\n')
        folder = release.stage(self.tree, 'pfp').folder
        self.assertEqual((folder / 'LEEME.txt').read_text(), 'pfp 1.0.0 para P 5.0\n')
        self.assertIn('# pfp 1.0.0: P 5.0 en español, para core. Instrucciones en LEEME.txt.',
                      (folder / 'pegar-en-openmw.cfg').read_text().splitlines())
        folder = release.stage_bundle(self.tree, 'core-completo').folder
        self.assertEqual((folder / 'LEEME.txt').read_text(), 'completo 1.0.0: P 5.0, E 1.3\n')

    def test_the_notes_list_the_pasted_lines_a_player_removes(self) -> None:
        # The launcher moves content= lines out of a block, so the notes
        # list the lines, from what the block holds.
        release.fallback.lines.return_value = ['fallback=Level_Up,texto',
                                               'fallback=Fonts_Font_0,F']
        write(self.tree.place('pfp', 'leeme'), 'borra:\n@LINES@\n')
        write(self.tree.place('core', 'leeme'), 'borra:\n@LINES@\n')
        folder = release.stage(self.tree, 'pfp').folder
        self.assertEqual((folder / 'LEEME.txt').read_text().splitlines(),
                         ['borra:', '  data="C:\\Mods\\pfp"', '  content=P (es).esp',
                          f'  content={PFP_ERRATA}'])
        folder = release.stage(self.tree, 'core').folder
        self.assertEqual((folder / 'LEEME.txt').read_text().splitlines(),
                         ['borra:', '  data="C:\\Mods\\core"', '  content=M (es).esp',
                          f'  content={CORE_ERRATA}', '  fallback=Fonts_Font_0,F'])

    def test_a_placeholder_the_notes_cannot_fill_is_an_error(self) -> None:
        for text, error in (('@MOD_VERSION:core@', 'names no mod layer'),
                            ('@MOD_VERSION@', 'unknown placeholder @MOD_VERSION@'),
                            ('@VERSIONS@', 'unknown placeholder')):
            with self.subTest(text=text):
                write(self.tree.place('pfp', 'leeme'), f'pfp {text}\n')
                with self.assertRaisesRegex(ValueError, error):
                    release.stage(self.tree, 'pfp')

    def add_clip(self, layer: str, clip: str = 'a/m/X9.mp3') -> None:
        write(self.tree.place(layer, 'audio') / clip, clip)
        subprocess.run(['git', 'add', '.'], cwd=self.root, check=True, capture_output=True)

    def test_a_mod_layers_clips_ship_in_its_folder_the_bundle_and_play(self) -> None:
        # plan/261103-1304/D6: the clips only the layer's lines play.
        self.add_clip('pfp')
        clip = 'Sound/Vo/a/m/X9.mp3'
        self.assertTrue((release.stage(self.tree, 'pfp').folder / clip).is_file())
        self.assertTrue((release.stage_bundle(self.tree, 'core-completo').folder / clip).is_file())
        with patch.object(playtest.fallback, 'lines', return_value=[]):
            data = [line for line in playtest.profile(self.tree, '', self.root / 'p').splitlines()
                    if line.startswith('data=')]
        self.assertLess(data.index(f'data="{self.tree.place("core", "assets")}"'),
                        data.index(f'data="{self.tree.place("pfp", "assets")}"'))
        self.assertNotIn(f'data="{self.tree.place("ed", "assets")}"', data)

    def test_a_mod_layers_lua_catalogs_ship_in_its_folder_and_the_bundle(self) -> None:
        # plan/261126-1044/D11: OpenMW finds l10n/<Context>/es.yaml in any
        # data folder, so it ships loose under that path.
        write(self.tree.place('pfp', 'l10n') / 'PfpLua' / 'es.yaml', 'Key: "Valor"\n')
        write(self.tree.place('pfp', 'l10n') / 'PfpLua' / 'untracked.yaml', 'x')
        tracked = self.tree.place('pfp', 'l10n') / 'PfpLua' / 'es.yaml'
        subprocess.run(['git', 'add', str(tracked)], cwd=self.root, check=True,
                       capture_output=True)
        catalog = 'l10n/PfpLua/es.yaml'
        folder = release.stage(self.tree, 'pfp').folder
        self.assertEqual((folder / catalog).read_text(), 'Key: "Valor"\n')
        self.assertFalse((folder / 'l10n/PfpLua/untracked.yaml').exists())
        self.assertTrue((release.stage_bundle(self.tree, 'core-completo').folder
                         / catalog).is_file())

    def test_a_mod_layers_book_pictures_ship_in_its_folder_the_bundle_and_play(self) -> None:
        # TOOL-0921: the tracked pictures ship; a stray one does not.
        picture = write(self.tree.place('pfp', 'pictures') / 'TIC' / 'a_es.dds', 'dds')
        write(self.tree.place('pfp', 'pictures') / 'stray.dds', 'x')
        subprocess.run(['git', 'add', str(picture)], cwd=self.root, check=True,
                       capture_output=True)
        folder = release.stage(self.tree, 'pfp').folder
        self.assertTrue((folder / 'Bookart/TIC/a_es.dds').is_file())
        self.assertFalse((folder / 'Bookart/stray.dds').exists())
        self.assertTrue((release.stage_bundle(self.tree, 'core-completo').folder
                         / 'Bookart/TIC/a_es.dds').is_file())
        with patch.object(playtest.fallback, 'lines', return_value=[]):
            self.assertIn(f'data="{self.tree.place("pfp", "assets")}"',
                          playtest.profile(self.tree, '', self.root / 'p').splitlines())

    def test_a_folder_that_holds_an_english_mods_plugin_name_is_refused(self) -> None:
        # plan/261111-1152/I5: it would take the English file's place.
        self.assertTrue((release.stage(self.tree, 'pfp').folder / 'P (es).esp').is_file())
        with patch.object(release.mod_release, 'assemble',
                          lambda layout, layer, folder: write(folder / 'P.esm', 'x')):
            with self.assertRaisesRegex(ValueError, 'P.esm, the name of an English mod'):
                release.stage(self.tree, 'pfp')

    def test_a_clip_two_layers_ship_stops_the_bundle(self) -> None:
        self.add_clip('core')
        self.add_clip('pfp')
        with self.assertRaisesRegex(ValueError, 'shipped by layer pfp and another'):
            release.stage_bundle(self.tree, 'core-completo')

    def test_the_built_videos_ship_loose_without_their_records_or_line_clips(self) -> None:
        # plan/261107-1250/PO6: the release and the bundle hold each built
        # video under Video/, and neither its record nor its line clips.
        out = self.tree.out('core')
        write(out / 'Video' / 'mw_intro.bik', 'video')
        write(out / '.videos' / 'mw_intro.bik.json', '{}')
        write(self.tree.place('core', 'video') / 'mw_intro' / '1.mp3', 'clip')
        subprocess.run(['git', 'add', '.'], cwd=self.root, check=True, capture_output=True)
        for item in (release.stage(self.tree, 'core'),
                     release.stage_bundle(self.tree, 'core-completo')):
            with self.subTest(folder=item.name):
                files = {p.relative_to(item.folder).as_posix()
                         for p in item.folder.rglob('*') if p.is_file()}
                self.assertIn('Video/mw_intro.bik', files)
                self.assertEqual((item.folder / 'Video' / 'mw_intro.bik').read_text(), 'video')
                self.assertEqual([f for f in files if f.endswith(('.json', '.mp3', '.wav'))], [])

    def test_the_bundle_leaves_out_a_draft_and_a_layer_on_one(self) -> None:
        # plan/261126-1044/D15: a full release ships the bundle beside a draft.
        layout.write_layer(self.root, 'wip', 'core', [], [], mod='W.esp', draft=True)
        layout.write_layer(self.root, 'onwip', 'wip', [], [], mod='O.esp')
        tree = layout.Tree(self.root)
        write(tree.out('wip') / 'W (es).esp', 'w')
        write(tree.out('onwip') / 'O (es).esp', 'o')
        item = release.stage_bundle(tree, 'core-completo')
        self.assertFalse({'W (es).esp', 'O (es).esp'} & {p.name for p in item.folder.iterdir()})
        block = (item.folder / 'pegar-en-openmw.cfg').read_text().splitlines()
        self.assertEqual([line for line in block if line.startswith('content=')],
                         ['content=M (es).esp', f'content={CORE_ERRATA}', 'content=P (es).esp',
                          f'content={PFP_ERRATA}', 'content=E (es).esp'])

    def test_each_zip_ships_its_layers_errata_after_its_plugins(self) -> None:
        # plan/261111-1730/D2, D3; Expansion Delay carries none (D1).
        for layer, content in (('core', ['M (es).esp', CORE_ERRATA]),
                               ('pfp', ['P (es).esp', PFP_ERRATA]), ('ed', ['E (es).esp'])):
            with self.subTest(layer=layer):
                folder = release.stage(self.tree, layer).folder
                block = (folder / 'pegar-en-openmw.cfg').read_text().splitlines()
                self.assertEqual([line.removeprefix('content=') for line in block
                                  if line.startswith('content=')], content)
                self.assertEqual([(folder / name).is_file() for name in content],
                                 [True] * len(content))

    def test_a_layer_that_ships_in_its_parent_is_switched_off_there(self) -> None:
        # plan/261112-1236/PO2: the plugin is in core's folder and the
        # bundle, named only in a commented line; a draft is in neither.
        layout.write_layer(self.root, 'off', 'core', [], [], mod='O.esp', after=['pfp'],
                           in_parent=True)
        layout.write_layer(self.root, 'wip', 'core', [], [], mod='W.esp', draft=True,
                           in_parent=True)
        tree = layout.Tree(self.root)
        english_mod(tree, 'off')
        write(tree.out('off') / 'O (es).esp', 'o')
        write(tree.out('wip') / 'W (es).esp', 'w')
        write(tree.place('core', 'leeme'), 'usa:\n@OPTIONAL@\n@BELOW@\n')
        self.assertEqual(tree.layer('off').release, 'core')
        self.assertEqual([key for key, _ in release.units(tree)],
                         ['core', 'pfp', 'ed', 'core-completo'])
        for item in (release.stage(tree, 'core'), release.stage_bundle(tree, 'core-completo')):
            with self.subTest(folder=item.name):
                self.assertTrue((item.folder / 'O (es).esp').is_file())
                self.assertFalse((item.folder / 'W (es).esp').exists())
                block = (item.folder / 'pegar-en-openmw.cfg').read_text().splitlines()
                named = [line for line in block if 'O (es).esp' in line]
                self.assertEqual(named, ['#content=O (es).esp'])
                self.assertEqual([line for line in block if 'W (es)' in line], [])
                # After every live content= line, so after a mod layer it follows.
                self.assertGreater(block.index(named[0]),
                                   max(i for i, line in enumerate(block)
                                       if line.startswith('content=')))
                self.assertEqual(block[block.index(release.mod_release.OPTIONAL_NOTE) + 1:
                                       block.index(named[0])],
                                 [ZIP_MOVED] if item.name == 'core' else [])
        self.assertEqual((release.stage(tree, 'core').folder / 'LEEME.txt').read_text(),
                         'usa:\n  O.esp: content=O (es).esp\n' + MOVED)
        with self.assertRaisesRegex(ValueError, 'ships inside the folder of core'):
            release.stage(tree, 'off')
        with layout.override(tree), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(release.main(['off'], checks=lambda _layer: self.fail('checked')), 1)
            # The draft rider does not stop the bare form.
            with settled(), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(release.main([], checks=lambda _layer: 0), 0)
        self.assertNotIn('off', [key for key, _ in release.read_records(self.table)])

    def test_a_switched_off_layers_errata_ships_under_its_plugin(self) -> None:
        # The errata's line follows its plugin's, both off; the notes name
        # the English plugin once, so the two read as one plugin's lines.
        layout.write_layer(self.root, 'off', 'core', [], [], mod='O.esp', after=['pfp'],
                           in_parent=True)
        tree = layout.Tree(self.root)
        english_mod(tree, 'off')
        errata = 'O - correcciones extra (es).esp'
        write(tree.out('off') / 'O (es).esp', 'o')
        write(tree.out('off') / errata, 'e')
        write(tree.place('core', 'leeme'), 'usa:\n@OPTIONAL@\n@BELOW@\n')
        for item in (release.stage(tree, 'core'), release.stage_bundle(tree, 'core-completo')):
            with self.subTest(folder=item.name):
                self.assertTrue((item.folder / errata).is_file())
                block = (item.folder / 'pegar-en-openmw.cfg').read_text().splitlines()
                at = block.index(release.mod_release.OPTIONAL_NOTE) \
                    + (item.name == 'core')
                self.assertEqual(block[at + 1:at + 3],
                                 ['#content=O (es).esp', f'#content={errata}'])
                self.assertNotIn(f'content={errata}', block)
        self.assertEqual((release.stage(tree, 'core').folder / 'LEEME.txt').read_text(),
                         f'usa:\n  O.esp: content=O (es).esp\n         content={errata}\n'
                         + MOVED)

    def test_a_block_with_no_such_layer_has_no_commented_line(self) -> None:
        block = (release.stage(self.tree, 'core').folder / 'pegar-en-openmw.cfg').read_text()
        self.assertNotIn('#content=', block)
        self.assertNotIn(release.mod_release.OPTIONAL_NOTE, block)

    def test_the_launcher_paste_file_holds_the_blocks_fallback_lines_alone(self) -> None:
        # A player who set the folder and ticked the plugins in the launcher
        # pastes this file: a data= or content= line in it would repeat one,
        # and OpenMW quits on a repeated content= line.
        folder = release.stage(self.tree, 'core').folder
        block = (folder / 'pegar-en-openmw.cfg').read_text().splitlines()
        texts = (folder / release.TEXTS_FILE).read_text().splitlines()
        live = [line for line in texts if not line.startswith('#')]
        self.assertTrue(live)
        self.assertEqual(live, [line for line in block if line.startswith('fallback=')])

    def test_a_mod_layer_with_cell_rows_ships_its_cel_or_stops_the_release(self) -> None:
        # plan/261113-0007/PO5: the player would read English names with no
        # `.cel`, so a rider and a standalone layer with rows need theirs.
        layout.write_layer(self.root, 'off', 'core', [], [], mod='O.esp', in_parent=True)
        tree = layout.Tree(self.root)
        english_mod(tree, 'off')
        write(tree.out('off') / 'O (es).esp', 'o')
        for layer in ('off', 'pfp'):
            write(tree.place(layer, 'cell-names'), 'Hall\tSala\n')
        cels = {'pfp': 'P (es).cel', 'off': 'O (es).cel'}
        for layer, stage in (('pfp', lambda: release.stage(tree, 'pfp')),
                             ('off', lambda: release.stage(tree, 'core')),
                             ('pfp', lambda: release.stage_bundle(tree, 'core-completo'))):
            with self.subTest(layer=layer), self.assertRaisesRegex(
                    ValueError, re.escape(f'out/{layer}/{cels[layer]} is missing; build it first')):
                stage()
        for layer, cel in cels.items():
            write(tree.out(layer) / cel, 'Hall\tSala\r\n')
        for folder, names in ((release.stage(tree, 'pfp').folder, ['P (es).cel']),
                              (release.stage(tree, 'core').folder, ['O (es).cel']),
                              (release.stage_bundle(tree, 'core-completo').folder,
                               list(cels.values()))):
            for name in names:
                self.assertEqual((folder / name).read_bytes(), b'Hall\tSala\r\n')
        # A layer whose table has no rows needs none.
        write(tree.place('pfp', 'cell-names'), '# none yet\n')
        (tree.out('pfp') / 'P (es).cel').unlink()
        self.assertFalse((release.stage(tree, 'pfp').folder / 'P (es).cel').exists())

    def test_a_mod_layer_with_markup_rows_ships_its_mrk_or_stops_the_release(self) -> None:
        # DEC-0720: without the `.mrk`, its topics would link wherever their
        # word appears.
        write(self.tree.place('pfp', 'topics'),
              '# master\tkind\ttopic_en\ttopic_es\tnote\nP\tTopic\tdrink\tbebida\t\n')
        with self.assertRaisesRegex(ValueError, re.escape(
                'out/pfp/P (es).mrk is missing; build it first')):
            release.stage(self.tree, 'pfp')
        write(self.tree.out('pfp') / 'P (es).mrk', 'bebida\t~bebida~\r\n')
        self.assertEqual((release.stage(self.tree, 'pfp').folder / 'P (es).mrk').read_bytes(),
                         b'bebida\t~bebida~\r\n')

    def test_a_mod_layer_whose_plugin_would_do_nothing_ships_none(self) -> None:
        # plan/261113-0850/D13, PO10: no file, no line, no notes row, no clip.
        layout.write_layer(self.root, 'off', 'core', [], [], mod='O.esp', after=['pfp'],
                           in_parent=True)
        tree = layout.Tree(self.root)
        english_mod(tree, 'off')
        write(tree.place('core', 'leeme'), 'usa:\n@OPTIONAL@\n@BELOW@\n')
        write(tree.place('off', 'audio') / 'a/m/O1.mp3', 'clip')
        subprocess.run(['git', 'add', '.'], cwd=self.root, check=True, capture_output=True)
        plugin = tree.out('off') / 'O (es).esp'
        plugin.parent.mkdir(parents=True)
        plugin.write_bytes(tes3(1))
        shipping = [release.stage(tree, 'core'), release.stage_bundle(tree, 'core-completo')]
        self.assertEqual([(i.folder / 'O (es).esp').is_file() for i in shipping], [True, True])
        plugin.write_bytes(tes3(0))
        for item in (release.stage(tree, 'core'), release.stage_bundle(tree, 'core-completo')):
            with self.subTest(folder=item.name):
                # Staged afresh, so the earlier copy is gone.
                self.assertFalse((item.folder / 'O (es).esp').exists())
                self.assertFalse((item.folder / 'Sound/Vo/a/m/O1.mp3').exists())
                text = (item.folder / 'pegar-en-openmw.cfg').read_text()
                self.assertNotIn('O (es)', text)
                self.assertNotIn(release.mod_release.OPTIONAL_NOTE, text)
        self.assertEqual((release.stage(tree, 'core').folder / 'LEEME.txt').read_text(),
                         'usa:\n\n')
        # The description's example may not list it.
        page = tree.place('core', 'nexus') / 'description.bbcode'
        lines = [f'content={name}' for name in
                 ['M.esm', 'P.esm', 'E.ESP', 'O.esp', 'M (es).esp', CORE_ERRATA, 'P (es).esp',
                  PFP_ERRATA, 'E (es).esp']]
        write(page, '\n'.join(lines + ['#content=O (es).esp']) + '\n')
        release.stage_bundle(tree, 'core-completo')
        write(page, '\n'.join(lines + ['content=O (es).esp']) + '\n')
        with self.assertRaisesRegex(ValueError, r'no layer ships O \(es\)\.esp'):
            release.stage_bundle(tree, 'core-completo')
        page.unlink()
        # A cell-names row or an errata keeps the header-only plugin: the
        # `.cel` loads only beside it, and the errata masters it.
        write(tree.place('off', 'cell-names'), 'Hall\tSala\n')
        write(tree.out('off') / 'O (es).cel', 'Hall\tSala\r\n')
        self.assertTrue((release.stage(tree, 'core').folder / 'O (es).esp').is_file())
        tree.place('off', 'cell-names').unlink()
        (tree.out('off') / 'O (es).cel').unlink()
        errata = 'O - correcciones extra (es).esp'
        write(tree.out('off') / errata, 'e')
        folder = release.stage(tree, 'core').folder
        self.assertEqual([(folder / name).is_file() for name in ('O (es).esp', errata)],
                         [True, True])

    def test_a_standalone_mod_layer_whose_plugin_would_do_nothing_is_refused(self) -> None:
        # Its zip would hold no plugin (plan/261113-0850/D13).
        (self.tree.out('ed') / 'E (es).esp').write_bytes(tes3(0))
        with self.assertRaisesRegex(ValueError, r'layer ed: E \(es\)\.esp would hold no record'):
            release.stage(self.tree, 'ed')
        self.assertNotIn('E (es).esp', (release.stage_bundle(self.tree, 'core-completo').folder
                                        / 'pegar-en-openmw.cfg').read_text())

    def test_a_missing_errata_build_is_an_error(self) -> None:
        (self.tree.out('core') / CORE_ERRATA).unlink()
        for stage in (lambda: release.stage(self.tree, 'core'),
                      lambda: release.stage_bundle(self.tree, 'core-completo')):
            with self.assertRaisesRegex(ValueError, 'M - correcciones extra'):
                stage()

    def test_a_description_whose_example_is_not_the_bundles_block_is_refused(self) -> None:
        # TOOL-0616: the page's example load order is typed by hand.
        page = self.tree.place('core', 'nexus') / 'description.bbcode'
        english = ['M.esm', 'P.esm', 'E.ESP']
        ours = ['M (es).esp', CORE_ERRATA, 'P (es).esp', PFP_ERRATA, 'E (es).esp']

        def stage(plugins: list[str]) -> None:
            lines = [f'content={plugin}' for plugin in english + plugins]
            write(page, '\n'.join(['[code]data="x"', *lines]) + '[/code]\n')
            release.stage_bundle(self.tree, 'core-completo')

        stage(ours)
        with self.assertRaisesRegex(ValueError, f'it lacks {re.escape(PFP_ERRATA)}'):
            stage([plugin for plugin in ours if plugin != PFP_ERRATA])
        with self.assertRaisesRegex(ValueError, r'no layer ships X \(es\)\.esp'):
            stage([*ours, 'X (es).esp'])
        with self.assertRaisesRegex(ValueError, 'the order differs'):
            stage(ours[::-1])

    def test_the_example_is_the_install_of_every_set(self) -> None:
        # TOOL-0616: the page shows a player of every set, as Tamriel
        # Rebuilt's beside the bundle's: that set loads after the bundle's
        # riders and before the layer its head loads before
        # (tools/layout.py#Tree.installed), its head's warning after the
        # head's plugins, and an English file no layer translates, such as
        # a mod's own `.omwscripts`, is the player's.
        layout.write_layer(self.root, 'off', 'core', [], [], mod='O.esp', after=['pfp'],
                           in_parent=True)
        layout.write_layer(self.root, 'td', 'core', [], [], mod='T.esm', after=['pfp'],
                           bundle=False, before=['ed'])
        layout.write_layer(self.root, 'tr', 'td', [], [], mod='R.esm')
        layout.write_layer(self.root, 'trf', 'tr', [], [], mod='F.esp', in_parent=True)
        tree = layout.Tree(self.root)
        for layer in ('off', 'td', 'tr', 'trf'):
            english_mod(tree, layer)
            write(tree.out(layer) / str(tree.layer(layer).overlay), 'x')
        write(tree.place('td', 'l10n') / 'Tes3EsT' / 'en.yaml', '')
        write(tree.place('core', 'leeme'), 'core @VERSION@\n@OPTIONAL@\n@BELOW@\n')
        page = tree.place('core', 'nexus') / 'description.bbcode'
        english = ['M.esm', 'O.esp', 'P.esm', 'T.esm', 'R.esm', 'F.esp', 'T.omwscripts',
                   'E.ESP']
        ours = ['M (es).esp', CORE_ERRATA, 'P (es).esp', PFP_ERRATA, 'O (es).esp',
                'T (es).esp', 'T (es).omwscripts', 'R (es).esp', 'F (es).esp', 'E (es).esp']
        self.assertEqual(release.installed_files(tree), ours)

        def stage(plugins: list[str]) -> None:
            write(page, '\n'.join(f'content={name}' for name in english + plugins) + '\n')
            release.stage_bundle(tree, 'core-completo')

        stage(ours)
        # The bundle's own block, which loads E before the riders, is not it.
        bundle = ['M (es).esp', CORE_ERRATA, 'P (es).esp', PFP_ERRATA, 'E (es).esp',
                  'O (es).esp']
        with self.assertRaisesRegex(ValueError, re.escape(
                'it lacks T (es).esp, T (es).omwscripts, R (es).esp, F (es).esp')):
            stage(bundle)
        with self.assertRaisesRegex(ValueError, 'the order differs'):
            stage([name for name in ours if name != 'E (es).esp'][:4] + ['E (es).esp']
                  + [name for name in ours if name != 'E (es).esp'][4:])
        # A set that loads on a draft ships nothing, so the page may not list it.
        layout.write_layer(self.root, 'td', 'core', [], [], mod='T.esm', after=['pfp'],
                           bundle=False, before=['ed'], draft=True)
        tree = layout.Tree(self.root)
        with self.assertRaisesRegex(ValueError, re.escape(
                'no layer ships T (es).esp, T (es).omwscripts, R (es).esp, F (es).esp')):
            stage(ours)

    def test_no_game_of_the_bundle_holds_a_set_that_loads_without_one_of_its_layers(self) -> None:
        with patch.object(playtest.fallback, 'lines', return_value=[]):
            ours, played = release.installed_files(self.tree), playtest.profile(
                self.tree, '', self.root / 'p')
            layout.write_layer(self.root, 'rb', 'core', [], [], mod='B.esp', bundle=False,
                               without=['pfp'])
            tree = layout.Tree(self.root)
            english_mod(tree, 'rb')
            write(tree.out('rb') / 'B (es).esp', 'x')
            self.assertEqual(release.installed_files(tree), ours)
            # The player's own line of its English mod is not kept either.
            self.assertEqual(playtest.profile(tree, 'content=B.esp\n', self.root / 'p'), played)

    def test_a_file_of_ours_must_carry_the_mark_the_example_reads(self) -> None:
        # Else the check would take it for the player's English line.
        write(self.tree.place('core', 'nexus') / 'description.bbcode', 'content=M.esm\n')
        with patch.object(release, 'installed_files', return_value=['M.esp']), \
                self.assertRaisesRegex(ValueError, r'M\.esp lack " \(es\)"'):
            release.example(self.tree)

    def test_the_bare_form_releases_the_bundle_with_its_own_row(self) -> None:
        with layout.override(self.tree), settled(), \
                contextlib.redirect_stdout(io.StringIO()) as shown:
            self.assertEqual(release.main([], checks=lambda _layer: 0), 0)
            self.assertEqual(release.main(['core'], checks=lambda _layer: 0), 0)
        self.assertEqual(sorted(p.name for p in self.tree.releases().iterdir()),
                         ['core-1.0.0.zip', 'core-completo-1.0.0.zip', 'ed-1.0.0.zip',
                          'pfp-1.0.0.zip'])
        self.assertEqual(sorted(key for key, _ in release.read_records(self.table)),
                         ['core', 'core-completo', 'ed', 'pfp'])
        self.assertEqual(shown.getvalue().count('core-completo 1.0.0'), 1)

    def test_a_bundle_with_other_content_is_refused(self) -> None:
        item = release.stage_bundle(self.tree, 'core-completo')
        with self.table.open('a', encoding='utf-8') as stream:
            stream.write(f'core-completo\t1.0.0\t{"0" * 64}\tbuilt from x\n')
        with contextlib.redirect_stdout(io.StringIO()) as shown:
            self.assertEqual(release.publish(self.tree, [item], True, False, 'abc'), 1)
        self.assertIn('core-completo 1.0.0 refused', shown.getvalue())


class RealOrderTests(unittest.TestCase):
    """The shipped notes against the order the real tree's checks
    judge (tools/layout.py#Tree.installed)."""

    def test_each_zip_the_riders_go_below_tells_its_player_so(self) -> None:
        # Core's notes name them through @BELOW@; each one's own notes say to
        # move the riders' lines below its block (plan/261126-1044/C26).
        tree = layout.checkout()
        self.assertIn('@BELOW@\n', tree.path(tree.root_id, 'leeme').read_text(encoding='utf-8'))
        below = release.riders_below(tree, tree.root_id)
        self.assertEqual(below, ['Patch for Purists'])
        for item in tree.mods():
            if Path(str(item.mod)).stem in below:
                with self.subTest(layer=item.id):
                    notes = tree.path(item.id, 'leeme').read_text(encoding='utf-8')
                    self.assertIn('Si tienes líneas de plugins oficiales en español, muévelas '
                                  'debajo de\n   las de este bloque.', notes)


class RealSetNotesTests(unittest.TestCase):
    """The notes of each folder of a set outside the bundle's against what
    its block loads and its install's order (plan/261126-1044/C24)."""

    def test_each_folder_of_a_set_tells_its_player_what_the_install_needs(self) -> None:
        tree = layout.checkout()
        heads = [item.id for item in tree.mods()
                 if item.id == tree.head(item.id) and not item.bundle]
        self.assertTrue(heads)
        for head in heads:
            for item in tree.members(head):
                # A draft ships nothing, so it needs no notes yet (TOOL-0648).
                if item.in_parent or release.unreleased(tree, item.id):
                    continue
                with self.subTest(layer=item.id):
                    notes = tree.path(item.id, 'leeme').read_text(encoding='utf-8')
                    # Q7, FU26: the bundle's layers after the set move below it.
                    for late in tree.late(head):
                        self.assertIn(f'content={late.overlay}', notes)
                    # The warning's line, which the block loads (D13, C23).
                    if guard.ships(tree, item.id):
                        self.assertIn(f'"{guard.omwscripts(tree, item.id)}"', notes)
                    # Its switched-off plugins (D13, AR5).
                    if [rider for rider in tree.members(head)
                            if rider.in_parent and tree.host(rider.id) == item.id]:
                        self.assertIn('@OPTIONAL@\n', notes)
                    # E1: the title the pinned readme gives its build.
                    pin = mod_source.pin_of(tree, item.id)
                    readme = tree.source(item.id) / pin.readme if pin.readme else None
                    if readme is not None and readme.is_file():
                        title = next(line for line in readme.read_text(
                            encoding='utf-8-sig').splitlines() if ':: BUILD ' in line)
                        cited = ' '.join(notes.split())
                        self.assertIn(f'"{title.split(":: ", 1)[1]}"', cited)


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
            self.assertEqual(release.uncommitted(root, table, env), [])
            write(table, HEADER + 'core\t1\tx\tn\n')
            self.assertEqual(release.uncommitted(root, table, env), [])
            write(root / 'new' / 'untracked.txt', 'n')
            self.assertEqual(release.uncommitted(root, table, env), ['new/untracked.txt'])
            (root / 'new' / 'untracked.txt').unlink()
            write(root / 'kept.txt', 'b')
            self.assertEqual(release.uncommitted(root, table, env), ['kept.txt'])


if __name__ == '__main__':
    unittest.main()
