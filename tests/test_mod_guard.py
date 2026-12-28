"""A set head's in-game warning: the pins it reads and where it ships
(tools/mods/guard.py, plan/261126-1044/Q1, Q7, Q8)."""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import zlib

from fixture_layers import Declared, build, isolated_git_env, write
import mod_fixture as fx
from tools import layout
from tools.build import playtest
from tools.mods import guard, release as mod_release, source as mod_source


def record(tag: bytes, body: bytes) -> bytes:
    """One plugin record: its tag, its body's size, eight bytes of flags,
    then the body."""
    return tag + len(body).to_bytes(4, 'little') + bytes(8) + body


def plugin(description: bytes, count: int) -> bytes:
    """A plugin file: a header that holds `description`, then `count`
    records."""
    return record(b'TES3', b'HEDR' + description.ljust(300, b'\0')) \
        + record(b'STAT', b'NAME') * count


class GuardTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.tree = build(self.root,
                          Declared('core', masters=['M'], plugins=[('M (es)', 'M')],
                                   version='1.0.0'),
                          Declared('pfp', parent='core', mod='P.esm'),
                          Declared('ed', parent='core', mod='E.ESP', after=['pfp']),
                          Declared('td', parent='core', mod='T.esm', bundle=False,
                                   after=['pfp'], before=['ed']),
                          Declared('tr', parent='td', mod='R.esm'))
        self.catalog = self.pin('td', plugin(b'T v1', 2), {'l10n/TCtx/en.yaml': 'K: "k"\n'})
        self.pin('tr', plugin(b'R v1', 3))
        self.warn('td')
        env = isolated_git_env()
        for args in (['init', '-q'], ['add', '.']):
            subprocess.run(['git', *args], cwd=self.root, env=env, check=True,
                           capture_output=True)
        self.enterContext(patch.dict(os.environ, env, clear=True))

    def warn(self, layer: str, name: str = 'Tes3EsT') -> None:
        """Give the layer a warning's text, which makes it ship one."""
        for language in ('en', 'es'):
            write(self.tree.place(layer, 'l10n') / name / f'{language}.yaml', 'Title: "T"\n')

    def pin(self, layer: str, data: bytes, files: dict[str, str] | None = None,
            version: str = '1.0') -> Path:
        """Put the layer's English plugin and `files` in place and pin them;
        return the plugin's path."""
        name = str(self.tree.layer(layer).mod)
        path = self.tree.source(layer) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        pinned = {key: mod_source.file_sha(write(self.tree.source(layer) / key, text))
                  for key, text in (files or {}).items()}
        sha = mod_source.file_sha(path)
        mod_source.write_pin(self.tree.place(layer, 'mod-source'), mod_source.Pin(
            name, 'https://example.org', version, sha, len(data), '', {}, pinned))
        # Its records, as tes3conv would dump them: the folder's companions
        # read its topics (tools/links/markup.py).
        write(mod_source.dump_path(self.tree, layer, sha), json.dumps([fx.header([])]))
        return path

    def test_a_plugins_marker_is_its_header_and_size(self) -> None:
        # A record after the header changes the size alone; a description
        # of the same length changes the header alone (TR 26.11.01 against
        # 26.11.19's Mainland, plan/261126-1044/E1).
        path = self.root / 'p.esm'
        path.write_bytes(plugin(b'v. 26.11', 2))
        first = guard.markers(path, 'p.esm', True)
        head = plugin(b'v. 26.11', 0)
        self.assertEqual(first, guard.Marked('p.esm', True, len(plugin(b'v. 26.11', 2)),
                                             zlib.adler32(head)))
        path.write_bytes(plugin(b'v. 26.11', 3))
        self.assertEqual(guard.markers(path, 'p.esm', True).adler, first.adler)
        path.write_bytes(plugin(b'v. 26.1a', 2))
        moved = guard.markers(path, 'p.esm', True)
        self.assertEqual(moved.size, first.size)
        self.assertNotEqual(moved.adler, first.adler)
        path.write_bytes(b'{"json": true}')
        with self.assertRaisesRegex(ValueError, 'starts with no TES3 header'):
            guard.markers(path, 'p.esm', True)
        # Any other pinned file is summed whole.
        path.write_bytes(b'K: "k"\n')
        self.assertEqual(guard.markers(path, 'l10n/C/en.yaml', False),
                         guard.Marked('l10n/C/en.yaml', False, 7, zlib.adler32(b'K: "k"\n')))

    def test_the_pins_name_each_member_its_files_and_the_installs_order(self) -> None:
        text = guard.pins_text(self.tree, 'td')
        self.assertEqual(
            [(m.english, m.spanish, m.mod, [f.path for f in m.files])
             for m in guard.members(self.tree, 'td')],
            [('T.esm', 'T (es).esp', 'T 1.0', ['T.esm', 'l10n/TCtx/en.yaml']),
             ('R.esm', 'R (es).esp', 'R 1.0', ['R.esm'])])
        head = plugin(b'T v1', 0)
        self.assertIn(f'{{ path = "T.esm", header = true, size = {len(plugin(b"T v1", 2))}, '
                      f'adler = {zlib.adler32(head)} }},', text)
        catalog = zlib.adler32(b'K: "k"\n')
        self.assertIn('{ path = "l10n/TCtx/en.yaml", header = false, size = 7, '
                      f'adler = {catalog} }},', text)
        # The install's order: the bundle's, the set, then what loads after it.
        order = text[text.index('order = {'):].splitlines()[1:-2]
        self.assertEqual([line.strip() for line in order],
                         ['"P (es).esp",', '"T (es).esp",', '"R (es).esp",', '"E (es).esp",'])

    def test_a_file_that_is_not_the_pinned_one_writes_no_pins(self) -> None:
        self.catalog.write_bytes(plugin(b'T v2', 2))
        with self.assertRaisesRegex(mod_source.SourceError, 'has sha256'):
            guard.pins_text(self.tree, 'td')

    def test_a_lua_string_escapes_what_lua_would_misread(self) -> None:
        self.assertEqual(guard.lua_string('a "b" \\ ñ'), '"a \\034b\\034 \\092 \\195\\177"')

    def test_the_head_ships_the_scripts_the_pins_and_the_omwscripts(self) -> None:
        folder = self.root / 'folder'
        written = guard.write(self.tree, 'td', folder)
        self.assertEqual(sorted(p.relative_to(folder).as_posix() for p in written),
                         sorted([*(f'scripts/tes3es/Tes3EsT/{name}' for name in
                                   (guard.MENU, guard.GUARD, guard.PINS)), 'T (es).omwscripts']))
        self.assertEqual((folder / 'T (es).omwscripts').read_text(),
                         'MENU: scripts/tes3es/Tes3EsT/menu.lua\n')
        home = folder / guard.script_dir('Tes3EsT')
        self.assertTrue((home / guard.PINS).read_text().startswith('-- The pins'))
        # The shared script asks for this head's own files and text.
        menu = (home / guard.MENU).read_text()
        self.assertIn("require('scripts.tes3es.Tes3EsT.pins')", menu)
        self.assertIn("core.l10n('Tes3EsT')", menu)
        self.assertNotIn(guard.CONTEXT_MARK, menu)

    def test_only_a_set_head_with_one_warning_text_ships_it(self) -> None:
        self.assertEqual([item.id for item in self.tree.mods()
                          if guard.ships(self.tree, item.id)], ['td'])
        self.warn('pfp')
        with self.assertRaisesRegex(ValueError, 'heads no set outside the bundle'):
            guard.write(self.tree, 'pfp', self.root / 'a')
        with self.assertRaisesRegex(ValueError, 'holds no warning text'):
            guard.write(self.tree, 'tr', self.root / 'b')
        self.warn('td', 'Tes3EsU')
        with self.assertRaisesRegex(ValueError, 'two warning texts: Tes3EsT, Tes3EsU'):
            guard.ships(self.tree, 'td')

    def test_the_folders_block_loads_the_omwscripts_after_the_plugin(self) -> None:
        # plan/261126-1044/D13: enabled through the documented install.
        write(self.tree.out('td') / 'T (es).esp', 'x')
        write(self.tree.place('td', 'leeme'), 'td\n@LINES@\n')
        folder = self.root / 'td-folder'
        mod_release.assemble(self.tree, 'td', folder)
        block = (folder / 'pegar-en-openmw.cfg').read_text().splitlines()
        self.assertEqual([line for line in block if line.startswith('content=')],
                         ['content=T (es).esp', 'content=T (es).omwscripts'])
        self.assertIn('  content=T (es).omwscripts', (folder / 'LEEME.txt').read_text())
        for name in (guard.MENU, guard.GUARD, guard.PINS):
            self.assertTrue((folder / guard.script_dir('Tes3EsT') / name).is_file(), name)
        # A member below the head ships none of it.
        write(self.tree.out('tr') / 'R (es).esp', 'x')
        write(self.tree.place('tr', 'leeme'), 'tr\n')
        mod_release.assemble(self.tree, 'tr', self.root / 'tr-folder')
        self.assertFalse((self.root / 'tr-folder' / 'scripts').exists())

    def test_a_members_folder_ships_its_rider_switched_off(self) -> None:
        # plan/261126-1044/D13: Factions in Mainland's folder, its line
        # commented out after the live ones and listed where the notes say;
        # a draft rider ships nothing.
        layout.write_layer(self.root, 'fac', 'tr', [], [], mod='F.esp', in_parent=True)
        self.tree = tree = layout.Tree(self.root)
        self.pin('fac', plugin(b'F v1', 1))
        write(tree.out('tr') / 'R (es).esp', 'x')
        write(tree.out('fac') / 'F (es).esp', 'f')
        write(tree.place('tr', 'leeme'), 'tr\n@OPTIONAL@\n')
        folder = self.root / 'tr-folder'
        mod_release.assemble(tree, 'tr', folder)
        self.assertEqual((folder / 'F (es).esp').read_text(), 'f')
        block = (folder / 'pegar-en-openmw.cfg').read_text().splitlines()
        self.assertEqual(block[block.index('content=R (es).esp') + 1:-1],
                         [mod_release.MODULE_NOTE, '#content=F (es).esp'])
        self.assertEqual((folder / 'LEEME.txt').read_text(), 'tr\n  F.esp: content=F (es).esp\n')
        # Notes that would not list it are refused.
        write(tree.place('tr', 'leeme'), 'tr\n')
        with self.assertRaisesRegex(ValueError, 'the notes need @OPTIONAL@'):
            mod_release.assemble(tree, 'tr', self.root / 'tr-again')
        layout.write_layer(self.root, 'fac', 'tr', [], [], mod='F.esp', in_parent=True,
                           draft=True)
        tree = layout.Tree(self.root)
        folder = self.root / 'tr-draft'
        mod_release.assemble(tree, 'tr', folder)
        self.assertFalse((folder / 'F (es).esp').exists())
        self.assertNotIn('F (es)', (folder / 'pegar-en-openmw.cfg').read_text())

    def test_play_loads_the_warning_written_afresh(self) -> None:
        out = self.root / 'profile'
        write(self.tree.place('core', 'ini-built'), '')
        write(self.tree.place('core', 'font'), '')
        with patch.object(playtest.fallback, 'lines', return_value=[]), \
                layout.override(self.tree):
            lines = playtest.profile(self.tree, '', out).splitlines()
        held = playtest.guarded(out, self.tree.layer('td'))
        self.assertIn(f'data="{held}"', lines)
        self.assertLess(lines.index('content=T (es).esp'),
                        lines.index('content=T (es).omwscripts'))
        # A released block already pasted: its warning line is dropped, as
        # OpenMW refuses a content file listed twice.
        pasted = ('# --- td-es: inicio ---\ncontent=T (es).esp\n'
                  'content=T (es).omwscripts\n# --- td-es: fin ---\n')
        with patch.object(playtest.fallback, 'lines', return_value=[]), \
                layout.override(self.tree):
            lines = playtest.profile(self.tree, pasted, out).splitlines()
        self.assertEqual(lines.count('content=T (es).omwscripts'), 1)
        write(held / 'stale.lua', 'x')
        guard.rewrite(self.tree, 'td', held)
        self.assertFalse((held / 'stale.lua').exists())
        self.assertTrue((held / guard.script_dir('Tes3EsT') / guard.PINS).is_file())

    def test_play_loads_the_folder_an_unpacked_download_keeps_its_files_in(self) -> None:
        # The pins hold a catalog under `Data/`, as `00 Data Files/`; without
        # that folder the warning would call the pinned catalog wrong.
        (self.tree.source('td') / 'l10n/TCtx/en.yaml').unlink()
        self.pin('td', plugin(b'T v1', 2), {'Data/l10n/TCtx/en.yaml': 'K: "k"\n'})
        pin = mod_source.pin_of(self.tree, 'td')
        mod_source.write_pin(self.tree.place('td', 'mod-source'), mod_source.Pin(
            pin.file, pin.page, pin.version, pin.sha256, pin.size, '', {},
            {'l10n/TCtx/en.yaml': pin.files['Data/l10n/TCtx/en.yaml']}))
        nested = {'td': playtest.nested_folders(self.tree, 'td'),
                  'tr': playtest.nested_folders(self.tree, 'tr')}
        self.assertEqual(nested, {'td': [self.tree.source('td') / 'Data'], 'tr': []})
        write(self.tree.place('core', 'ini-built'), '')
        write(self.tree.place('core', 'font'), '')
        with patch.object(playtest.fallback, 'lines', return_value=[]), \
                layout.override(self.tree):
            lines = playtest.profile(self.tree, '', self.root / 'p', nested).splitlines()
        source = lines.index(f'data="{self.tree.source("td")}"')
        self.assertEqual(lines[source + 1], f'data="{self.tree.source("td") / "Data"}"')


if __name__ == '__main__':
    unittest.main()
