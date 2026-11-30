"""A names item sees the names its chain already applied that it builds on
or shares a rare word with (tools/mods/applied.py, TOOL-0670)."""
from __future__ import annotations

import unittest

from tools.mods import applied
from tools.mods.applied import Applied, Index


def name(kind: str, english: str, spanish: str, rid: str = '') -> Applied:
    return Applied(kind, english, spanish, kind.split(':')[0], rid or english.lower())


def shown(found: list[Applied]) -> list[str]:
    return [f'{item.kind} {item.english}' for item in found]


class IndexTests(unittest.TestCase):

    def test_a_name_s_base_comes_first_then_a_rare_shared_word(self) -> None:
        index = Index([name('Creature', 'Cloud Flutterling', 'Mariposa nube'),
                       name('Ingredient', 'Cloud Butterfly Wing', 'Ala de mariposa nube'),
                       name('Weapon', 'Iron Dagger', 'Daga de hierro')])
        self.assertEqual(shown(index.related('Ingredient', 'Cloud Flutterling Wing')),
                         ['Creature Cloud Flutterling', 'Ingredient Cloud Butterfly Wing'])
        self.assertEqual(shown(index.related('Weapon', 'Iron Dagger of Flame')),
                         ['Weapon Iron Dagger'])

    def test_a_common_word_or_a_stop_word_relates_nothing(self) -> None:
        common = [name('Weapon', f'Kind{n} Dagger', f'Daga {n}') for n in range(applied.RARE + 1)]
        index = Index([*common, name('Book', 'Lord of the Rings', 'Señor de los anillos')])
        self.assertEqual(index.related('Weapon', 'Glass Dagger of the Sea'), [])
        # The same word under the threshold relates.
        index = Index(common[:applied.RARE])
        self.assertEqual(len(index.related('Weapon', 'Glass Dagger')), min(applied.RARE, applied.MOST))

    def test_the_item_s_own_name_is_left_out_but_another_kind_s_stays(self) -> None:
        index = Index([name('Creature', 'Devourer', 'Engullidor'),
                       name('Spell', 'Summon Devourer', 'Invocar engullidor'),
                       name('Creature', 'Hunger', 'Devorador')])
        self.assertEqual(shown(index.related('Creature', 'devourer ')), ['Spell Summon Devourer'])
        self.assertEqual(shown(index.related('Spell', 'Devourer')),
                         ['Creature Devourer', 'Spell Summon Devourer'])

    def test_one_name_shows_once_with_its_first_record_and_the_list_is_capped(self) -> None:
        index = Index([name('Container', 'Barrel', 'Barril', 'a'),
                       name('Container', 'Barrel', 'Barril', 'b'),
                       name('Container', 'Barrel', 'Tonel', 'c')])
        self.assertEqual([(item.spanish, item.id) for item in index.related('MiscItem', 'Barrel Lid')],
                         [('Barril', 'a'), ('Tonel', 'c')])
        many = Index([name('Book', f'Ossuary Volume {n}', f'Osario {n}')
                      for n in range(applied.MOST + 1)])
        self.assertEqual(len(many.related('Book', 'Ossuary Index')), applied.MOST)

    def test_an_entry_shows_its_record(self) -> None:
        self.assertEqual(name('Npc:female', 'Guard', 'Guardia', 'td_guard').shown(),
                         {'type': 'Npc', 'id': 'td_guard', 'en': 'Guard', 'es': 'Guardia'})


if __name__ == '__main__':
    unittest.main()
