"""Behavioral coverage for the playtest profile (tools/build/playtest.py)."""

from pathlib import Path
import unittest

from tools.build import playtest
from tools.layout import tree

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


class ProfileTests(unittest.TestCase):
    def test_install_order_of_a_player(self) -> None:
        layout = tree()
        text = playtest.profile(layout, USER_CFG, Path('/p'))
        data = [line for line in text.splitlines() if line.startswith('data=')]
        content = [line for line in text.splitlines() if line.startswith('content=')]
        core = layout.ordered()[0]
        mods = layout.mods()
        self.assertEqual(data, ['data="/games/Data Files"']
                         + [f'data="{layout.source(m.id)}"' for m in mods]
                         + [f'data="{layout.path(core.id, "assets")}"',
                            f'data="{layout.out(core.id)}"']
                         + [line for m in mods for line in (
                             [f'data="{layout.place(m.id, "assets")}"']
                             if layout.place(m.id, 'audio').is_dir() else []
                         ) + [f'data="{layout.out(m.id)}"']])
        # Each English mod loads before core, the player's own line of it
        # dropped, and its Spanish plugin on it (plan/261111-1152/D1).
        self.assertEqual(content, ['content=Morrowind.esm', 'content=mine.esp', 'content=after.esp']
                         + [f'content={m.mod}' for m in mods]
                         + [f'content={n}' for n in layout.content(core.id)]
                         + [f'content={n}' for m in mods for n in layout.content(m.id)]
                         + ['content=Fe de erratas (es).esp'])
        self.assertIn('user-data="/p/userdata"', text)
        self.assertNotIn('Old', text)

    def test_the_errata_loads_after_every_mod_and_no_release_lists_it(self) -> None:
        # DEC-0534: it masters the whole set; only the bundle ships it.
        layout = tree()
        content = [line for line in playtest.profile(layout, USER_CFG, Path('/p')).splitlines()
                   if line.startswith('content=')]
        self.assertEqual(content[-1], 'content=Fe de erratas (es).esp')
        self.assertFalse(any('erratas' in n for layer in layout.ordered()
                             for n in layout.content(layer.id)))

    def test_core_font_is_the_last_font_line(self) -> None:
        layout = tree()
        fonts = [line for line in playtest.profile(layout, USER_CFG, Path('/p')).splitlines()
                 if line.startswith('fallback=Fonts_Font_0,')]
        self.assertEqual(fonts[-1], f'fallback=Fonts_Font_0,{layout.path(None, "font").stem}')


if __name__ == '__main__':
    unittest.main()
