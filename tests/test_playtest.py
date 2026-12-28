"""Behavioral coverage for the playtest profile (tools/build/playtest.py)."""

from pathlib import Path
import tempfile
import unittest
from unittest import mock

from tools.build import playtest
from tools.layout import tree
from tools.mods import guard

USER_CFG = """fallback-archive=Morrowind.bsa
user-data="/somewhere/else"
data="/games/Data Files"
content=Morrowind.esm
content=Patch for Purists.esm
content=mine.esp
# --- tes3-es: inicio ---
data="/old/tes3-es"
content=Morrowind (es).esp
fallback=Fonts_Font_0,Old
# --- tes3-es: fin ---
content=after.esp
"""


class OwnLinesTests(unittest.TestCase):
    def test_keeps_the_players_setup_and_drops_our_blocks(self) -> None:
        lines = playtest.own_lines(USER_CFG, {'patch for purists.esm', 'morrowind (es).esp'})
        self.assertEqual(lines, [
            'fallback-archive=Morrowind.bsa',
            'data="/games/Data Files"',
            'content=Morrowind.esm',
            'content=mine.esp',
            'content=after.esp',
        ])

    def test_keeps_content_lines_the_launcher_moved_into_a_block(self) -> None:
        cfg = ('data="/games/Data Files"\n'
               '# --- tes3-es: inicio ---\n'
               'data="/old/tes3-es"\n'
               'content=Morrowind.esm\n'
               'content=Morrowind (es).esp\n'
               'content=mine.esp\n'
               '# --- tes3-es: fin ---\n')
        lines = playtest.own_lines(cfg, {'morrowind (es).esp'})
        self.assertEqual(lines, [
            'data="/games/Data Files"',
            'content=Morrowind.esm',
            'content=mine.esp',
        ])


class ProfileTests(unittest.TestCase):
    """The real layout, install notes and TR warning script:
    tools/checks/cache.py#layer_files keys them (TOOL-0790)."""

    def test_install_order_of_a_player(self) -> None:
        layout = tree()
        text = playtest.profile(layout, USER_CFG, Path('/p'))
        data = [line for line in text.splitlines() if line.startswith('data=')]
        content = [line for line in text.splitlines() if line.startswith('content=')]
        core = layout.ordered()[0]
        mods = playtest.order(layout)
        # The player's order, not the tree's: the TR install's, with
        # Expansion Delay moved below the set (plan/261126-1044/Q7).
        self.assertEqual([m.id for m in mods], [m.id for m in layout.installed('tamriel-data')])
        self.assertEqual(mods[-1].id, 'expansion-delay')
        self.assertEqual(data, ['data="/games/Data Files"']
                         + [f'data="{layout.source(m.id)}"' for m in mods]
                         + [f'data="{layout.path(core.id, "assets")}"',
                            f'data="{layout.out(core.id)}"']
                         + [line for m in mods for line in (
                             [f'data="{layout.place(m.id, "assets")}"']
                             if any(layout.place(m.id, part).is_dir()
                                for part in ('audio', 'l10n', 'pictures')) else []
                         ) + [f'data="{layout.out(m.id)}"'] + (
                             [f'data="/p/guard/{m.id}"'] if guard.ships(layout, m.id) else [])])
        # Each English mod loads before core, the player's own line of it
        # dropped, and its Spanish plugin on it (plan/261111-1152/D1), each
        # layer's errata after its plugins (plan/261111-1730/D2, D3), and
        # the TR set's warning after its head's (plan/261126-1044/D13).
        self.assertEqual(content, ['content=Morrowind.esm', 'content=mine.esp', 'content=after.esp']
                         + [f'content={m.mod}' for m in mods]
                         + [f'content={n}' for n in layout.shipped(core.id)]
                         + [f'content={n}' for m in mods for n in layout.shipped(m.id) + (
                             [guard.omwscripts(layout, m.id)] if guard.ships(layout, m.id)
                             else [])])
        self.assertIn('content=Tamriel_Data (es).omwscripts', content)
        self.assertIn('user-data="/p/userdata"', text)
        self.assertNotIn('Old', text)

    def test_a_set_that_loads_without_bundle_layers_has_its_own_game(self) -> None:
        # Rebirth's player loads no PfP and no Tamriel layer, whatever the
        # player's own lines hold (TOOL-0902).
        layout = tree()
        user = USER_CFG + ('content=Tamriel_Data.esm\ncontent=Tamriel_Data.omwscripts\n'
                           'content=Tamriel_Data (es).omwscripts\n')
        content = [line.removeprefix('content=') for line in playtest.profile(
            layout, user, Path('/p'), layer='rebirth',
            absent=frozenset({'tamriel_data.omwscripts'})).splitlines()
            if line.startswith('content=')]
        mods = layout.installed('rebirth')
        self.assertNotIn('pfp', [m.id for m in mods])
        self.assertEqual(content, ['Morrowind.esm', 'mine.esp', 'after.esp']
                         + [str(m.mod) for m in mods]
                         + layout.shipped(layout.root_id)
                         + [n for m in mods for n in layout.shipped(m.id) + (
                             [guard.omwscripts(layout, m.id)] if guard.ships(layout, m.id)
                             else [])])
        self.assertIn('Morrowind Rebirth [Main] (es).esp', content)
        # The patch's donor is not in this game, so its clips come beside it.
        self.assertIn('data="/p/donor-clips/rebirth-patch"', playtest.profile(
            layout, user, Path('/p'), layer='rebirth').splitlines())

    def test_cores_errata_loads_right_after_cores_plugins(self) -> None:
        # plan/261111-1730/D2: before any mod layer's plugin, whatever the
        # player's own content lines held.
        layout = tree()
        core = layout.ordered()[0]
        stem = layout.errata_plugin(core.id)
        content = [line for line in playtest.profile(
            layout, USER_CFG + f'content={stem}.esp\n', Path('/p')).splitlines()
                   if line.startswith('content=')]
        last = content.index(f'content={layout.content(core.id)[-1]}')
        self.assertEqual(content[last + 1:last + 2], [f'content={stem}.esp'])
        self.assertEqual(content.count(f'content={stem}.esp'), 1)

    def test_core_font_is_the_last_font_line(self) -> None:
        layout = tree()
        fonts = [line for line in playtest.profile(layout, USER_CFG, Path('/p')).splitlines()
                 if line.startswith('fallback=Fonts_Font_0,')]
        self.assertEqual(fonts[-1], f'fallback=Fonts_Font_0,{layout.path(None, "font").stem}')

    def test_the_install_notes_spell_the_font_line_the_release_writes(self) -> None:
        # The launcher route gives the font line inline, for a player who
        # pastes nothing else: a renamed font must not leave it behind.
        layout = tree()
        line = f'fallback=Fonts_Font_0,{layout.path(None, "font").stem}'
        self.assertIn(line, layout.path(None, 'leeme').read_text(encoding='utf-8'))


class ReleaseTests(unittest.TestCase):
    """`--release`: the folders the zips hold in place of the working ones."""

    def test_release_folders_replace_the_working_ones_in_the_same_order(self) -> None:
        layout = tree()
        mods = playtest.order(layout)
        folders = {layout.root_id: Path('/r/core')}
        folders |= {m.id: Path('/r', m.id) for m in mods if not m.in_parent}
        with mock.patch.object(playtest, 'released', return_value=mods):
            text = playtest.profile(layout, USER_CFG, Path('/p'), folders=folders)
        working = playtest.profile(layout, USER_CFG, Path('/p'))

        def content(found: str) -> list[str]:
            return [line for line in found.splitlines() if line.startswith('content=')]
        self.assertEqual(content(text), content(working))
        data = [line for line in text.splitlines() if line.startswith('data=')]
        self.assertEqual(data, ['data="/games/Data Files"']
                         + [f'data="{layout.source(m.id)}"' for m in mods]
                         + [f'data="{folder}"' for folder in folders.values()])

    def test_a_file_no_release_folder_holds_is_named(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            assets, out, shipped = (Path(temp) / name for name in ('assets', 'out', 'shipped'))
            for path in (assets / 'Sound/a.mp3', assets / 'Sound/b.mp3', assets / '.DS_Store',
                         assets / 'Morrowind.ini', out / 'X (es).esp', out / 'x.bsa',
                         out / 'x.bsa.note.json', shipped / 'sound/A.mp3', shipped / 'X (es).esp'):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text('x', encoding='utf-8')
            self.assertEqual(playtest.left_behind([assets, out], [shipped]), ['Sound/b.mp3'])

    def test_a_paste_block_offers_its_switched_off_plugins_too(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            (Path(temp) / 'pegar-en-openmw.cfg').write_text(
                '# --- x: inicio ---\ndata="/x"\ncontent=A (es).esp\n#content=B (es).esp\n',
                encoding='utf-8')
            self.assertEqual(playtest.offered(Path(temp)), {'A (es).esp', 'B (es).esp'})


if __name__ == '__main__':
    unittest.main()
