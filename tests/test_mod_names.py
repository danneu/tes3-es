"""A repeated object name takes one Spanish per English name and kind
(plan/261126-1044/D6, plan/261126-1044/PO3; tools/mods/names.py).

Core's master adds two crates core calls "Caja", two chests it calls
"Cofre" and "Baúl", and a male and a female "Vampire". The mod adds new
records of those names, and barrels no core record names.
"""
from __future__ import annotations

import json
from typing import Any

import mod_fixture as fx
import test_mod_chain
from fixture_layers import write
from test_mod_layer import Fixture
from tools import layout
from tools.mods import generate, names, store as mod_store

Record = dict[str, Any]

HEADER = '# ' + '\t'.join(names.COLUMNS) + '\n'


def thing(rid: str, name: str, kind: str = 'Container', **extra: Any) -> Record:
    rec: Record = {'type': kind, 'flags': '', 'id': rid, 'name': name}
    rec.update(extra)
    return rec


def vampire(rid: str, name: str, female: bool) -> Record:
    return fx.npc(rid, name, npc_flags='FEMALE' if female else '')


def core_english() -> list[Record]:
    return fx.english() + [
        thing('crate_a', 'Crate'), thing('crate_b', 'Crate'),
        thing('chest_a', 'Chest'), thing('chest_b', 'Chest'),
        vampire('vamp_m', 'Vampire', False), vampire('vamp_f', 'Vampire', True)]


def core_files() -> dict[str, list[Record]]:
    files = fx.core()
    files['03_Container.json'] = [thing('crate_a', 'Caja'), thing('crate_b', 'Caja'),
                                  thing('chest_a', 'Cofre'), thing('chest_b', 'Baúl')]
    files['03_Npc.json'] = [vampire('vamp_m', 'Vampiro', False),
                            vampire('vamp_f', 'Vampiresa', True)]
    return files


def put_core(tree: layout.Tree) -> None:
    write(tree.english(fx.MASTER), json.dumps(core_english()))
    for inside, recs in core_files().items():
        write(tree.plugin_dirs('core')[0] / inside, json.dumps(recs, ensure_ascii=False))


def barrels() -> list[Record]:
    return [thing('mod_barrel_1', 'Barrel'), thing('mod_barrel_2', 'Barrel')]


class NameTests(Fixture):

    def names(self, extra: list[Record], rows: str = '', store: list[Record] | None = None,
              draft: bool = False) -> list[Record]:
        records = fx.source() + extra
        self.make(records=records, draft=draft, store=[fx.header_own(records), *(store or [])])
        put_core(self.tree)
        self.tree.place('ed', 'names').unlink(missing_ok=True)
        if rows:
            write(self.tree.place('ed', 'names'), HEADER + rows)
        return records

    def statuses(self) -> dict[str, tuple[str, str]]:
        """Record id -> (status, Spanish) of each name the build resolved."""
        made = generate.Generator(self.tree, 'ed').run()
        return {item.where.id: (item.status, item.spanish) for item in made.strings
                if item.field == 'name'}

    def test_a_repeated_name_takes_its_row_once(self) -> None:
        self.names(barrels(), 'Container\tBarrel\tBarril\t\n')
        built = self.by_id(self.passes())
        self.assertEqual([built[rid]['name'] for rid in ('mod_barrel_1', 'mod_barrel_2')],
                         ['Barril', 'Barril'])
        self.assertEqual(self.statuses()['mod_barrel_1'], (names.ROW, 'Barril'))
        # With no row and no core record of the name, a draft refuses each.
        self.names(barrels(), draft=True)
        made = generate.Generator(self.tree, 'ed').run()
        self.assertEqual(sorted((item.record, item.reason) for item in made.refused),
                         [(f'Container:mod_barrel_{n}', generate.NEW_STRING) for n in (1, 2)])

    def test_a_name_core_renders_one_way_takes_it_by_kind_and_sex(self) -> None:
        self.names([thing('mod_crate', 'Crate'), vampire('mod_vamp_m', 'Vampire', False),
                    vampire('mod_vamp_f', 'Vampire', True),
                    # A misc item named as core's crates is another kind.
                    thing('mod_misc', 'Crate', 'MiscItem')], draft=True)
        found = self.statuses()
        self.assertEqual(found['mod_crate'], (names.CORE_NAME, 'Caja'))
        self.assertEqual(found['mod_vamp_m'], (names.CORE_NAME, 'Vampiro'))
        self.assertEqual(found['mod_vamp_f'], (names.CORE_NAME, 'Vampiresa'))
        self.assertEqual(found['mod_misc'][0], generate.NEW_STRING)

    def test_two_core_renderings_need_a_row_and_a_partner_keeps_its_own(self) -> None:
        # The mod restates chest_b (a lock) and adds a chest of its own.
        extra = [thing('chest_b', 'Chest', lock=50), thing('mod_chest', 'Chest')]
        self.names(extra, draft=True)
        made = generate.Generator(self.tree, 'ed').run()
        self.assertEqual([(item.record, item.reason) for item in made.refused],
                         [('Container:mod_chest', names.RENDERINGS)])
        self.assertIn("core gives the Container name 'Chest' 2 Spanish names (Baúl, Cofre)",
                      made.refused[0].detail)
        self.names(extra, 'Container\tChest\tCofre\tthe chests of the mod are wooden\n')
        built = self.by_id(self.passes())
        self.assertEqual((built['chest_b']['name'], built['mod_chest']['name']), ('Baúl', 'Cofre'))

    def test_an_entry_with_a_note_is_the_one_exception_to_its_row(self) -> None:
        tun = fx.own('Container', 'mod_barrel_2', {'name': 'Barrel'}, name='Tonel',
                     note='The cellar barrel is a tun in the English book that names it.')
        self.names(barrels(), 'Container\tBarrel\tBarril\t\n', [tun])
        built = self.by_id(self.passes())
        self.assertEqual((built['mod_barrel_1']['name'], built['mod_barrel_2']['name']),
                         ('Barril', 'Tonel'))
        # Without the note the entry is drift, and so is one against core's.
        bare = dict(tun)
        del bare[mod_store.NOTE]
        self.names(barrels(), 'Container\tBarrel\tBarril\t\n', [bare])
        self.assertIn("the Container name 'Barrel' is 'Tonel', and names.tsv:2 gives 'Barril': "
                      'say why in a `_note`', self.error())
        self.names([thing('mod_crate', 'Crate')], store=[
            fx.own('Container', 'mod_crate', {'name': 'Crate'}, name='Cajón')])
        self.assertIn("is 'Cajón', and core gives 'Caja'", self.error())
        # An entry that says what the shared source says needs no note.
        self.names([thing('mod_crate', 'Crate')], store=[
            fx.own('Container', 'mod_crate', {'name': 'Crate'}, name='Caja')])
        self.passes()

    def test_an_entry_that_repeats_its_partner_needs_no_note(self) -> None:
        # Each chest's entry says what its own core record says, though core
        # renders the name two ways and a row names it a third.
        self.names([thing('chest_a', 'Chest', lock=5), thing('chest_b', 'Chest', lock=5),
                    thing('mod_chest', 'Chest')],
                   'Container\tChest\tArcón\tthe mod\'s chests are big\n', [
            fx.own('Container', 'chest_a', {'name': 'Chest'}, name='Cofre'),
            fx.own('Container', 'chest_b', {'name': 'Chest'}, name='Baúl')])
        built = self.by_id(self.passes())
        self.assertEqual([built[r]['name'] for r in ('chest_a', 'chest_b', 'mod_chest')],
                         ['Cofre', 'Baúl', 'Arcón'])
        # One that departs from its partner is held to it.
        self.names([thing('chest_a', 'Chest', lock=5)], store=[
            fx.own('Container', 'chest_a', {'name': 'Chest'}, name='Arcón')])
        self.assertIn("is 'Arcón', and its parent partner gives 'Cofre'", self.error())

    def test_a_record_the_mod_renames_takes_its_new_name_s_shared_spanish(self) -> None:
        # The mod renames core's crate_a "Barrel" and chest_a "Crate".
        self.names([thing('crate_a', 'Barrel'), thing('chest_a', 'Crate')],
                   'Container\tBarrel\tBarril\t\n')
        built = self.by_id(self.passes())
        self.assertEqual((built['crate_a']['name'], built['chest_a']['name']), ('Barril', 'Caja'))
        found = self.statuses()
        self.assertEqual((found['crate_a'][0], found['chest_a'][0]), (names.ROW, names.CORE_NAME))
        # A format-only change with no review takes the shared Spanish too.
        self.names([thing('crate_a', 'CRATE')], 'Container\tCRATE\tCaja grande\t\n')
        self.assertEqual(self.by_id(self.passes())['crate_a']['name'], 'Caja grande')

    def test_entries_on_one_name_with_no_shared_source_must_agree(self) -> None:
        store = [fx.own('Container', 'mod_barrel_1', {'name': 'Barrel'}, name='Barril'),
                 fx.own('Container', 'mod_barrel_2', {'name': 'Barrel'}, name='Tonel')]
        self.names(barrels(), store=store)
        self.assertIn("the own entries on the Container name 'Barrel' disagree: 'Barril' "
                      "(Container.json record 1 (Container mod_barrel_1)); 'Tonel'", self.error())
        store[1] = dict(store[1], name='Barril')
        self.names(barrels(), store=store)
        self.passes()

    def test_a_row_fault_stops_even_a_draft(self) -> None:
        for case, extra, rows, problem in (
                ('no record takes it', barrels(), 'Container\tBarrel\tBarril\t\n'
                                                  'Container\tKeg\tBarrica\t\n',
                 "names.tsv:3: Container 'Keg': no record takes it"),
                ('a partner takes the name', [thing('chest_b', 'Chest', lock=50)],
                 'Container\tChest\tCofre\tn\n', "Container 'Chest': no record takes it"),
                ('repeats core', [thing('mod_crate', 'Crate')], 'Container\tCrate\tCaja\t\n',
                 "Container 'Crate': core gives 'Caja' already; delete the row"),
                ('departs from core with no note', [thing('mod_crate', 'Crate')],
                 'Container\tCrate\tCajón\t\n',
                 "Container 'Crate': 'Cajón' departs from core's 'Caja'; a note says why"),
                ('twice', barrels(), 'Container\tBarrel\tBarril\t\nContainer\tBarrel\tTonel\t\n',
                 "names.tsv:3: Container 'Barrel': a second row (the first is names.tsv:2)"),
                ('no kind', barrels(), 'Npc\tBarrel\tBarril\t\n', "'Npc' is no kind of named"),
                ('no spanish', barrels(), 'Container\tBarrel\t\t\n', 'spanish are required')):
            with self.subTest(case):
                self.names(extra, rows, draft=True)
                with self.assertRaises(generate.GenerateError) as raised:
                    generate.Generator(self.tree, 'ed').run()
                self.assertIn(problem, str(raised.exception))
        # A row that departs from core says why.
        self.names([thing('mod_crate', 'Crate')], 'Container\tCrate\tCajón\tthe mod\'s '
                   'crates are drawers in its English descriptions\n')
        self.assertEqual(self.by_id(self.passes())['mod_crate']['name'], 'Cajón')

    def test_the_text_gates_read_each_row_once(self) -> None:
        self.names(barrels(), 'Container\tBarrel\tBarril\t\n')
        rows = [own for own in mod_store.own_texts(self.tree, 'ed')
                if own.location.startswith(mod_store.NAMES_LOCATION)]
        self.assertEqual([(own.location, own.spanish, own.english_text) for own in rows],
                         [('names:Container:Barrel', 'Barril', 'Barrel')])


class ChainTests(test_mod_chain.Chain):
    """TD's row names TR's record of the name; TR's own row comes first and
    says why it departs; core's renderings count core's records alone."""

    def setUp(self) -> None:
        super().setUp()
        put_core(self.tree)
        # TD restates core's crate_a under a name of its own, with why.
        self.put('td', test_mod_chain.td_source() + [thing('td_barrel', 'Barrel'),
                                                     thing('crate_a', 'Crate')], [
            fx.own('Npc', 'td_guard', {'name': 'Guard'}, name='Guardia'),
            fx.own('DialogueInfo', 'n1', {'text': 'News.'}, text='Noticias.',
                   _topic=test_mod_chain.NEWS),
            fx.own('Container', 'crate_a', {'name': 'Crate'}, name='Cajón',
                   note='The crate in the TD quest is a drawer.')])
        write(self.tree.place('td', 'names'), HEADER + 'Container\tBarrel\tBarril\t\n')

    def tr(self, rows: str = '') -> None:
        self.put('tr', test_mod_chain.tr_source() + [thing('tr_barrel', 'Barrel'),
                                                     thing('tr_crate', 'Crate')], [
            fx.own('DialogueInfo', 'n2', {'text': 'More news.'}, text='Más noticias.',
                   _topic=test_mod_chain.NEWS)])
        if rows:
            write(self.tree.place('tr', 'names'), HEADER + rows)

    def test_a_child_takes_its_ancestor_s_row_then_its_own(self) -> None:
        self.tr()
        self.build('td', 'tr')
        tr = self.built('tr')
        self.assertEqual((tr['tr_barrel']['name'], tr['tr_crate']['name']), ('Barril', 'Caja'))
        statuses = {item.where.id: item.status
                    for item in generate.Generator(self.tree, 'tr').run().strings}
        self.assertEqual((statuses['tr_barrel'], statuses['tr_crate']),
                         (names.ANCESTOR_ROW, names.CORE_NAME))
        self.tr('Container\tBarrel\tBarril\t\n')
        with self.assertRaises(generate.GenerateError) as raised:
            generate.Generator(self.tree, 'tr').run()
        self.assertIn("Container 'Barrel': names.tsv:2 gives 'Barril' already", str(raised.exception))
        self.tr('Container\tBarrel\tTonel\tTR\'s barrels are tuns in its English books\n')
        self.build('tr')
        self.assertEqual(self.built('tr')['tr_barrel']['name'], 'Tonel')


# Chain's own tests run in tests/test_mod_chain.py, not again here.
for _name in [n for n in vars(test_mod_chain.Chain) if n.startswith('test_')]:
    setattr(ChainTests, _name, None)


if __name__ == '__main__':
    import unittest
    unittest.main()
