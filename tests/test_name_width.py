"""The name width check (tools/checks/name_width.py) and its font table.

The pure parts run everywhere. Regenerating the table needs freetype-py and
fontTools; without them that test skips.
"""
from __future__ import annotations

import hashlib
import importlib.util
from pathlib import Path
import tempfile
import unittest

from tools import layout
from tools.build import font_widths
from tools.checks import name_width
from tools.checks.name_width import MAGIC_SELECTION, REPAIR, FontWidths, NameWidths

HAS_FREETYPE = (importlib.util.find_spec('freetype') is not None
                and importlib.util.find_spec('fontTools') is not None)

OMWFONT = '<Property key="SubstituteCode" value="95"/>\n'


def font(advances: dict[str, int], height: int = 16, size: int = 16,
         substitute: int = 0) -> FontWidths:
    """A font whose advances are given in whole pixels."""
    return FontWidths({ord(char): px * 64 for char, px in advances.items()},
                      height, size, substitute * 64)


def spell(identifier: str, spell_type: str) -> dict[str, object]:
    return {'type': 'Spell', 'id': identifier, 'name': identifier,
            'data': {'spell_type': spell_type}}


def item(kind: str, identifier: str, enchanting: str = '',
         weapon_type: str = 'LongBladeOneHand') -> dict[str, object]:
    data = {'weapon_type': weapon_type} if kind == 'Weapon' else {}
    return {'type': kind, 'id': identifier, 'name': identifier,
            'enchanting': enchanting, 'data': data}


def enchantment(identifier: str, enchant_type: str) -> dict[str, object]:
    return {'type': 'Enchanting', 'id': identifier, 'data': {'enchant_type': enchant_type}}


class WidthTest(unittest.TestCase):
    def test_a_line_sums_its_advances_and_rounds_up_once(self) -> None:
        fixture = FontWidths({ord('a'): 100, ord('b'): 100}, 16, 16, 0)
        self.assertEqual(fixture.width('ab'), 4)    # 200/64 = 3.125
        self.assertEqual(fixture.width(''), 0)

    def test_a_missing_character_takes_the_substitute(self) -> None:
        self.assertEqual(font({'a': 7}, substitute=9).width('a?'), 16)

    def test_the_font_height_scales_the_line(self) -> None:
        # MyGUI scales by FontHeight (the font size) / the font's own height.
        self.assertEqual(font({'a': 10}, height=32).width('aaa'), 15)


class BudgetTest(unittest.TestCase):
    def test_the_list_widths_follow_their_layouts(self) -> None:
        # files/data/mygui at references/openmw f4bec414: see the module docstring.
        self.assertEqual(REPAIR.pixels, 277)
        self.assertEqual(MAGIC_SELECTION.pixels, 273)

    def test_each_record_lands_in_its_narrowest_list(self) -> None:
        records = [
            enchantment('used', 'CastWhenUsed'), enchantment('once', 'CastOnce'),
            enchantment('strike', 'CastOnStrike'), enchantment('constant', 'ConstantEffect'),
            spell('fire', 'Spell'), spell('power', 'Power'), spell('ability', 'Ability'),
            spell('disease', 'Disease'),
            item('Weapon', 'sword'), item('Weapon', 'arrow', weapon_type='Arrow'),
            item('Weapon', 'struck arrow', 'strike', weapon_type='Arrow'),
            item('Weapon', 'used dart', 'used', weapon_type='MarksmanThrown'),
            item('Weapon', 'used sword', 'used'), item('Armor', 'helm'),
            item('Armor', 'constant helm', 'constant'),
            item('Clothing', 'robe'), item('Clothing', 'used ring', 'used'),
            item('Clothing', 'constant ring', 'constant'),
            item('Clothing', 'strike belt', 'strike'),
            item('Book', 'book'), item('Book', 'scroll', 'ONCE'),
            item('Clothing', 'unknown ring', 'nowhere'),
            item('MiscItem', 'key'),
        ]
        widths = NameWidths.from_records(font({}), records)
        expected = {
            ('Spell', 'fire'): MAGIC_SELECTION, ('Spell', 'power'): MAGIC_SELECTION,
            ('Spell', 'ability'): None, ('Spell', 'disease'): None,
            ('Weapon', 'sword'): REPAIR, ('Weapon', 'arrow'): None,
            ('Weapon', 'struck arrow'): None, ('Weapon', 'used dart'): MAGIC_SELECTION,
            ('Weapon', 'used sword'): MAGIC_SELECTION, ('Armor', 'helm'): REPAIR,
            ('Armor', 'constant helm'): REPAIR, ('Clothing', 'robe'): None,
            ('Clothing', 'used ring'): MAGIC_SELECTION, ('Clothing', 'constant ring'): None,
            ('Clothing', 'strike belt'): REPAIR, ('Book', 'book'): None,
            ('Book', 'scroll'): MAGIC_SELECTION, ('Clothing', 'unknown ring'): MAGIC_SELECTION,
            ('MiscItem', 'key'): None,
        }
        for (kind, identifier), budget in expected.items():
            with self.subTest(kind=kind, identifier=identifier):
                self.assertEqual(widths.budget(kind, identifier.upper()), budget)

    def test_a_later_record_replaces_an_earlier_one(self) -> None:
        records = [enchantment('e', 'ConstantEffect'), item('Clothing', 'ring', 'e'),
                   enchantment('e', 'CastWhenUsed')]
        widths = NameWidths.from_records(font({}), records)
        self.assertEqual(widths.budget('Clothing', 'ring'), MAGIC_SELECTION)
        widths = NameWidths.from_records(font({}), [*records, item('Clothing', 'ring')])
        self.assertIsNone(widths.budget('Clothing', 'ring'))


class TableTest(unittest.TestCase):
    def write(self, folder: Path, ttf: bytes, sha: str) -> tuple[Path, Path]:
        (folder / 'Face.ttf').write_bytes(ttf)
        omwfont = folder / 'Face.omwfont'
        omwfont.write_text(OMWFONT, encoding='utf-8')
        table = folder / 'font-widths.txt'
        table.write_text(
            f'# font: Face.ttf sha256 {sha}\n# size: 16 resolution: 70\n# height: 16\n'
            '0020\t448\n005F\t512\n0061\t500\n', encoding='utf-8')
        return table, omwfont

    def test_the_table_reads_and_names_its_substitute(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            ttf = b'font bytes'
            table, omwfont = self.write(Path(temp), ttf, hashlib.sha256(ttf).hexdigest())
            fixture, problems = name_width.read_widths(table, omwfont)
        self.assertEqual(problems, [])
        self.assertEqual(fixture.substitute, 512)
        self.assertEqual(fixture.width('a a'), 23)    # (500 + 448 + 500) / 64 = 22.6

    def test_a_changed_font_makes_the_table_stale(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            table, omwfont = self.write(Path(temp), b'new font', '0' * 64)
            _, problems = name_width.read_widths(table, omwfont)
        self.assertEqual(len(problems), 1)
        self.assertIn('stale', problems[0])

    def test_the_shipped_table_matches_the_shipped_font(self) -> None:
        tree = layout.checkout()
        _, problems = name_width.read_widths(tree.path(None, 'font-widths'),
                                             tree.path(None, 'font'))
        self.assertEqual(problems, [])

    @unittest.skipUnless(HAS_FREETYPE, 'needs freetype-py and fontTools')
    def test_a_rebuild_is_byte_identical_to_the_shipped_table(self) -> None:
        tree = layout.checkout()
        shipped = tree.path(None, 'font-widths')
        with tempfile.TemporaryDirectory() as temp:
            out = font_widths.build(tree.path(None, 'font'), Path(temp) / shipped.name)
            self.assertEqual(out.read_text(encoding='utf-8'),
                             shipped.read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
