"""The pre-wave family shortlist (tools/mods/families.py)."""
from __future__ import annotations

import unittest

from tools.mods import families

KNOWN = families.vocabulary(['Staff', 'Axe', 'Iron', 'Rod', 'Pick', 'Shard', 'Eater'])


class MembersTests(unittest.TestCase):
    def test_a_stem_holds_alone_joined_to_a_known_word_or_hyphenated(self) -> None:
        for family, english, held in (
                ('leech', 'Iron Leech', (True, False)),
                ('leech', 'Iron Leechstaff', (True, True)),
                ('leech', 'Iron Leechaxe', (True, True)),
                # "ning" is no word, so lightning is not of the family "light".
                ('light', 'Lightning Rod', (False, False)),
                ('armor', 'Steel Armor-Eater Pick', (True, True)),
                ('of wasting shard', 'Glass Dagger of Wasting Shard', (True, False)),
                ('of shard', 'Glass Dagger of Wasting Shard', (False, False))):
            with self.subTest(family=family, english=english):
                self.assertEqual(families.members(family, english, KNOWN), held)

    def test_the_index_finds_the_joined_names_of_a_family(self) -> None:
        index = families.Index(['Iron Leechstaff', 'Leech Ring', 'Lightning Rod'], KNOWN)
        self.assertEqual(index.held('leech'), {'Iron Leechstaff': True, 'Leech Ring': False})


class CheckTests(unittest.TestCase):
    """Intent: an extracted item of an approved family that lacks the
    family's term fails, so a joined form the term's forms miss is found
    before the wave runs.
    Why it exists: TD's `leech.weapon` lists each joined form ("Leechstaff",
    "Leechsword"), so a new one gets no term in its chunk."""

    def test_an_item_of_an_approved_family_without_its_term_fails(self) -> None:
        items = [('c.000 Weapon:Iron Leechstaff', 'Iron Leechstaff', {'leech.weapon'}),
                 ('c.001 Weapon:Iron Leechaxe', 'Iron Leechaxe', set()),
                 ('c.002 Weapon:Leech Ring', 'Leech Ring', set()),
                 ('c.003 Weapon:Iron Axe', 'Iron Axe', set())]
        # A sense rule of the term leaves "Leech Ring" out on purpose.
        excluded = {'Leech Ring': {'leech.weapon'}}
        misses = families.check({'leech': 'leech.weapon'}, items, KNOWN,
                                lambda english: excluded.get(english, set()))
        self.assertEqual(len(misses), 1)
        self.assertIn("c.001 Weapon:Iron Leechaxe: 'Iron Leechaxe' is of the family 'leech'",
                      misses[0])


if __name__ == '__main__':
    unittest.main()
