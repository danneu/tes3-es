"""How wide a display name draws in the narrowest OpenMW list that shows it.

OpenMW clips a name, with no ellipsis, in a few fixed-width lists. The
width of a name is measured with the release's own default font (TOOL-0374):
the layer's `font-widths` table, written by
`tools/build/font_widths.py` from the shipped .ttf, holds each glyph's
advance as MyGUI lays it out. A line is the sum of its advances, rounded up
once, scaled by font size / the font's default height (MyGUI
`TextView::update`); MyGUI applies no kerning. A character the font lacks is
drawn as the .omwfont's SubstituteCode glyph.

The lists and their text widths at GUI scale 1.0 and the default font size
(references/openmw commit f4bec41444214a7903bebd178389ca22ca13f646):

- Repair and recharge (`files/data/mygui/openmw_repair.layout`,
  `openmw_recharge_dialog.layout`): a 330 px MW_Dialog with a 4 px border,
  a VBox with Padding 8, then MW_ItemChargeView's ScrollView inset 3 left
  and 4 right (`openmw_list.skin.xml`), whose client loses the 14 px
  scrollbar once the list scrolls (`openmw_scroll.skin.xml#MW_ScrollView`,
  MyGUI `ScrollViewBase::updateScrollSize`); the name sits at x 8
  (`apps/openmw/mwgui/itemchargeview.cpp#ItemChargeView::layoutWidgets`).
  Repair lists damaged weapons and armor; recharge lists enchanted items
  whose charge is below full (`sortfilteritemmodel.cpp#SortFilterItemModel::filterAccepts`).
- Quick-key magic selection (`openmw_magicselection_dialog.layout`): a
  SpellView 306 px wide, the same 7 px ScrollView inset, then 18 px for the
  scrollbar and 4 px each side for the line
  (`spellview.cpp#SpellView::layoutWidgets`); no cost column
  (`quickkeysmenu.cpp#MagicSelectionDialog::MagicSelectionDialog`). It lists spells and
  powers, and items whose enchantment is cast when used or cast once
  (`spellmodel.cpp#SpellModel::update`).

The spell merchant list and the magic menu are wider at their defaults; the
magic menu is resizable. A name that reaches no list here has no length
limit (DEC-0025).

The widths come from a table, not from the font at check time: that
would need FreeType in every lint, and fontTools reads the unhinted
advances, a few percent narrower than the autohinted ones MyGUI draws. A
character cap per list cannot tell "iiii" from "MMMM".
"""
from __future__ import annotations

import hashlib
import math
import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from tools.layout import Tree
from tools.tree import shared
from tools.tree.english import load as load_english

FONT_LINE = re.compile(r'^# font: (\S+) sha256 ([0-9a-f]{64})$')
HEIGHT_LINE = re.compile(r'^# height: (\d+)$')
SIZE_LINE = re.compile(r'^# size: (\d+) ')
ROW = re.compile(r'^([0-9A-F]{4,6})\t(\d+)$')
SUBSTITUTE = re.compile(r'key="SubstituteCode"\s+value="(\d+)"')


@dataclass(frozen=True)
class NameList:
    """A list that clips a name, and the text width it gives one."""
    label: str
    pixels: int


REPAIR = NameList('repair and recharge', 330 - 2 * 4 - 2 * 8 - 3 - 4 - 14 - 8)
MAGIC_SELECTION = NameList('quick-key magic selection', 306 - 3 - 4 - 18 - 4 - 4)
# The enchantment types an item shows in the magic selection, and the one
# the recharge dialog lists besides those (constant effects never appear).
SELECTED = frozenset({'CastWhenUsed', 'CastOnce'})
RECHARGED = frozenset({'CastOnStrike'})
ITEM_TYPES = frozenset({'Weapon', 'Armor', 'Clothing', 'Book'})
NO_HEALTH = frozenset({'Arrow', 'Bolt', 'MarksmanThrown'})
SPELL_TYPES = frozenset({'Spell', 'Power'})
LIST_TYPES = ITEM_TYPES | {'Spell'}


@dataclass(frozen=True)
class FontWidths:
    """A font's advances in 1/64 px, as MyGUI lays out a line of it."""
    advances: dict[int, int]
    height: int
    size: int
    substitute: int

    def width(self, text: str) -> int:
        total = sum(self.advances.get(ord(char), self.substitute) for char in text)
        return math.ceil(total * self.size / self.height / 64)


def read_widths(table: Path, omwfont: Path) -> tuple[FontWidths, list[str]]:
    """The table's advances, and a problem when the .ttf no longer matches it."""
    advances: dict[int, int] = {}
    problems: list[str] = []
    height = size = 0
    named = False
    for line in table.read_text(encoding='utf-8').splitlines():
        if found := FONT_LINE.match(line):
            named = True
            ttf = omwfont.parent / found.group(1)
            if not ttf.is_file():
                problems.append(f'name width: {found.group(1)} is missing')
            elif hashlib.sha256(ttf.read_bytes()).hexdigest() != found.group(2):
                problems.append(f'name width: {table.name} is stale for {found.group(1)}; '
                                'run `python3 -m tools.build.font_widths` in a Python with '
                                'freetype-py (its docstring has the nix command)')
        elif found := HEIGHT_LINE.match(line):
            height = int(found.group(1))
        elif found := SIZE_LINE.match(line):
            size = int(found.group(1))
        elif line and not line.startswith('#'):
            row = ROW.match(line)
            if row is None:
                raise ValueError(f'{table}: bad row {line!r}')
            advances[int(row.group(1), 16)] = int(row.group(2))
    if not named or not height or not size:
        raise ValueError(f'{table}: missing "# font:", "# size:" or "# height:" line')
    found_code = SUBSTITUTE.search(omwfont.read_text(encoding='utf-8'))
    code = int(found_code.group(1)) if found_code else ord('_')
    return FontWidths(advances, height, size, advances.get(code, 0)), problems


def lists_for(record: dict[str, Any], enchantments: dict[str, str]) -> list[NameList]:
    """The clipping lists a record's name can appear in."""
    kind = record.get('type', '')
    if kind == 'Spell':
        data = record.get('data') or {}
        return [MAGIC_SELECTION] if data.get('spell_type') in SPELL_TYPES else []
    if kind not in ITEM_TYPES:
        return []
    # Ammunition and thrown weapons have no condition, so they never reach
    # the repair dialog (`mwmechanics/weapontype.cpp`, HasHealth), and a
    # strike spends none of their charge, so they never reach the recharge
    # one (`mwmechanics/spellcasting.cpp#CastSpell::cast`).
    ammunition = (kind == 'Weapon'
                  and (record.get('data') or {}).get('weapon_type') in NO_HEALTH)
    found: list[NameList] = []
    if kind == 'Armor' or (kind == 'Weapon' and not ammunition):
        found.append(REPAIR)
    enchanting = record.get('enchanting') or ''
    if enchanting:
        # An enchantment no plugin defines is read as the strictest case.
        enchant_type = enchantments.get(enchanting.lower(), 'CastWhenUsed')
        if enchant_type in SELECTED:
            found.append(MAGIC_SELECTION)
        elif enchant_type in RECHARGED and not ammunition and REPAIR not in found:
            found.append(REPAIR)
    return found


def narrowest(lists: Iterable[NameList]) -> NameList | None:
    return min(lists, key=lambda item: item.pixels, default=None)


def json_records(path: Path) -> list[dict[str, Any]]:
    return dict_records(shared.parsed(path))  # the loader's parse in a forked check


def dict_records(data: Any) -> list[dict[str, Any]]:
    """The records of one parsed content file."""
    return [record for record in (data if isinstance(data, list) else [data])
            if isinstance(record, dict)]


def enchant_types(records: Iterable[dict[str, Any]]) -> dict[str, str]:
    """Each enchantment's type by folded id; a later record replaces an earlier one."""
    return {str(record.get('id', '')).lower(): (record.get('data') or {}).get('enchant_type', '')
            for record in records if record.get('type') == 'Enchanting'}


def release_font(layout: Tree, layer: str | None) -> tuple[FontWidths, list[str]] | None:
    """The font the layer ships or inherits, and `read_widths`' problems;
    None when no layer of the ancestry ships one, as in a fixture tree."""
    home = next((item.id for item in reversed(layout.ancestry(layer))
                 if layout.has(item.id, 'font')), None)
    if home is None:
        return None
    return read_widths(layout.path(home, 'font-widths'), layout.path(home, 'font'))


@dataclass
class NameWidths:
    """The font and the narrowest list of every record a check may meet.

    `holders` names, for a budget a name shares with other records (a mod
    layer's `names` row), the record whose list sets it."""
    font: FontWidths
    budgets: dict[tuple[str, str], NameList]
    problems: list[str]
    holders: dict[tuple[str, str], str] = field(default_factory=dict)

    def budget(self, kind: str, identifier: str) -> NameList | None:
        return self.budgets.get((kind, identifier.lower()))

    def holder(self, kind: str, identifier: str) -> str | None:
        return self.holders.get((kind, identifier.lower()))

    @classmethod
    def from_records(cls, font: FontWidths, records: Iterable[dict[str, Any]],
                     problems: list[str] | None = None) -> NameWidths:
        """Budgets from records in load order: a later record replaces an earlier one."""
        records = list(records)
        enchantments = enchant_types(records)
        latest: dict[tuple[str, str], dict[str, Any]] = {}
        for record in records:
            kind, identifier = record.get('type', ''), str(record.get('id', '')).lower()
            if kind in LIST_TYPES:
                latest[(kind, identifier)] = record
        budgets: dict[tuple[str, str], NameList] = {}
        for key, record in latest.items():
            found = narrowest(lists_for(record, enchantments))
            if found is not None:
                budgets[key] = found
        return cls(font, budgets, problems or [])

    @classmethod
    def load(cls, layout: Tree, english: Iterable[Path], spanish: Iterable[Path],
             layer: str | None = None) -> NameWidths | None:
        """The layer's font (`release_font`) and the records of the given
        dumps and plugin files."""
        found = release_font(layout, layer)
        if found is None:
            return None
        font, problems = found
        records: list[dict[str, Any]] = []
        for path in english:
            records.extend(dict_records(load_english(path)))
        for path in spanish:
            records.extend(json_records(path))
        return cls.from_records(font, records, problems)
