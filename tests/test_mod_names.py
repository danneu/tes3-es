"""A repeated object name takes one Spanish per English name and kind
(plan/261126-1044/D6, plan/261126-1044/PO3; tools/mods/names.py).

Core's master adds two crates core calls "Caja", two chests it calls
"Cofre" and "Baúl", and a male and a female "Vampire". The mod adds new
records of those names, and barrels no core record names.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
from typing import Any
from unittest.mock import patch

import mod_fixture as fx
import test_mod_chain
from fixture_layers import build_plugins, write
from test_mod_layer import Fixture
from test_terms_checker import name_row, term
from tools import layout
from tools.checks import name_width
from tools.edit import batch as core_batch
from tools.mods import (batch as mod_batch, generate, names, source as mod_source,
                        store as mod_store, strings, widths as mod_widths)
from tools.terms import glossary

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
    build_plugins(tree, 'core')


def weapon(rid: str, name: str, enchanting: str = '') -> Record:
    return thing(rid, name, 'Weapon', enchanting=enchanting,
                 data={'weapon_type': 'LongBladeOneHand'})


def put_font(tree: layout.Tree) -> None:
    """A release font for core in which every character is 25 px wide."""
    ttf = b'fixture font'
    write(tree.place('core', 'font'), '<Property key="SubstituteCode" value="95"/>\n')
    write(tree.place('core', 'font').parent / 'fixture.ttf', ttf.decode())
    write(tree.place('core', 'font-widths'),
          f'# font: fixture.ttf sha256 {hashlib.sha256(ttf).hexdigest()}\n'
          '# height: 16\n# size: 16 px\n005F\t1600\n')


def barrels() -> list[Record]:
    return [thing('mod_barrel_1', 'Barrel'), thing('mod_barrel_2', 'Barrel')]


class NameFixture(Fixture):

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


class NameTests(NameFixture):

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

    def test_lint_judges_a_record_the_mod_renames_by_its_new_name(self) -> None:
        """TOOL-0916 end to end: `lint` reads the mod's name of each record
        from the last build. The mod renames core's two crates "Barrel" and
        gives that name core's own "Caja"."""
        below = [name_row('Container', 'Crate', 'Caja', rid, 'core')
                 for rid in ('Crate_A', 'crate_b')]
        for case, crate_b, count in (('both renamed', [thing('crate_b', 'Barrel')], 0),
                                     ('one left to core', [], 1),
                                     ('one restated', [thing('crate_b', 'Crate', lock=5)], 1)):
            with self.subTest(case):
                self.names([thing('crate_a', 'Barrel'), *crate_b], 'Container\tBarrel\tCaja\t\n')
                self.write_built()
                write(self.tree.doc('decisions'), '# Decisions\n\n## DEC-0018. A fixture decision\n')
                write(self.tree.place('core', 'terms'), json.dumps(
                    {'version': 1, 'terms': [term('bob', 'Bob', 'Bob')], 'legacy_notes': []}))
                with patch.object(glossary, 'rows_below', return_value=[('core', below)]), \
                        contextlib.redirect_stdout(io.StringIO()), \
                        contextlib.redirect_stderr(io.StringIO()):
                    report = glossary.check(layer='ed')
                self.assertEqual([hit.row['id'] for hit in report.findings
                                  if hit.term_id == glossary.SHARED_NAME_ID],
                                 ['names:Container:Barrel'] * count)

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

    def test_an_unseen_row_keeps_the_english_name_and_no_batch_selects_it(self) -> None:
        unseen = 'Container\tBarrel\tBarrel\tunseen: placed only in the test cell\n'
        self.names(barrels() + [fx.interior('T_Test_Cell', ['mod_barrel_1'])], unseen)
        built = self.by_id(self.passes())
        self.assertEqual(built['mod_barrel_2']['name'], 'Barrel')
        made = generate.Generator(self.tree, 'ed').run()
        kept = [item for item in made.strings if item.field == 'name'
                and item.where.id.startswith('mod_barrel')]
        self.assertEqual({(item.status, item.spanish) for item in kept},
                         {(names.UNSEEN_ROW, 'Barrel')})
        for reasons in (strings.NEEDED, ('name-row', 'ancestor-name-row')):
            selection = strings.Selection(frozenset({'name'}), frozenset(), frozenset(reasons))
            self.assertEqual([item for item in kept if selection.keeps(item)], [])
        # The text gates judge no Spanish of ours in it.
        self.assertEqual([own for own in mod_store.own_texts(self.tree, 'ed')
                          if own.location.startswith('names:')], [])
        # An unseen row that says other than its English is a fault.
        self.names(barrels(), 'Container\tBarrel\tBarril\tunseen: never placed\n', draft=True)
        with self.assertRaises(generate.GenerateError) as raised:
            generate.Generator(self.tree, 'ed').run()
        self.assertIn("Container 'Barrel': an 'unseen:' row keeps the English, so its spanish "
                      "is 'Barrel', not 'Barril'", str(raised.exception))

    def test_an_unseen_name_placed_outside_the_test_cells_stops_the_build(self) -> None:
        unseen = 'Container\tBarrel\tBarrel\tunseen: never placed\n'
        held = [thing('mod_chest', 'Chest', inventory=[[1, 'mod_list']]),
                {'type': 'LeveledItem', 'flags': '', 'id': 'mod_list',
                 'items': [['mod_barrel_2', 1]]}]
        outside = fx.exterior('', (2, 3))
        outside['references'] = [{'id': 'MOD_BARREL_1', 'refr_index': 1,
                                  'translation': [0.0, 0.0, 0.0]}]
        for case, cells, problem in (
                ('in an exterior', [outside], 'exterior 2,3 places MOD_BARREL_1:'),
                ('named by a line', [fx.topic('Odds'), fx.info(
                    'mod_line', '', 'Take it.', script_text='Player->AddItem "Mod_Chest" 1')],
                 'line mod_line names Mod_Chest, which holds mod_barrel_2:'),
                ('placed', [fx.interior('Vivec', ['mod_barrel_1'])],
                 'Vivec places mod_barrel_1:'),
                ('in a placed holder', [fx.interior('Balmora', ['MOD_CHEST'])],
                 'Balmora places MOD_CHEST, which holds mod_barrel_2:'),
                ('twice', [fx.interior('Vivec', ['mod_barrel_1', 'mod_barrel_2'])],
                 'Vivec places mod_barrel_1 (and 1 more):')):
            with self.subTest(case):
                self.names(barrels() + held + cells, unseen, draft=True)
                with self.assertRaises(generate.GenerateError) as raised:
                    generate.Generator(self.tree, 'ed').run()
                self.assertIn("ed/names.tsv:2: the Container name 'Barrel' is kept English as "
                              f"unseen, but {problem} delete the row", str(raised.exception))
        # The test cells and an unplaced holder are no use a player sees.
        self.names(barrels() + held + [fx.interior('T_Test_PC', ['mod_barrel_1', 'mod_chest'])],
                   unseen, draft=True)
        generate.Generator(self.tree, 'ed').run()
        # A record with its own Spanish shows no English name, placed or not.
        own = fx.own('Container', 'mod_barrel_1', {'name': 'Barrel'}, name='Tonel',
                     note='The cellar barrel is a tun in its English book.')
        self.names(barrels() + [fx.interior('Vivec', ['mod_barrel_1'])], unseen, [own],
                   draft=True)
        generate.Generator(self.tree, 'ed').run()

    def test_a_placed_record_of_a_hidden_marker_mesh_stays_unseen(self) -> None:
        # DEC-0662: the game draws no editor-marker mesh, so a cell may place
        # one; a holder of it, or another mesh, still shows the name.
        unseen = 'Book\tplayer\tplayer\tunseen: an editor marker\n'
        marker = thing('mod_mark', 'player', 'Book', mesh='TR/TR_EditorMarker_NPC.nif')
        pin = thing('mod_pin', 'player', 'Book', mesh='tr\\tr_note_pin.nif')
        # The game's own marker too (TOOL-0698); a mesh that only ends in its name does not count.
        vanilla = thing('mod_vanilla', 'player', 'Book', mesh='EditorMarker.NIF')
        other = thing('mod_mark', 'player', 'Book', mesh='x\\EditorMarker.nif')
        # A line's result that names one only in a comment names none.
        moved = fx.info('mod_line', '', 'Go.', script_text='PositionCell 0 0 0 0 "Vivec" ; MOD_MARK')
        self.names([marker, pin, vanilla,
                    fx.interior('Vivec', ['MOD_MARK', 'mod_pin', 'mod_vanilla']),
                    fx.topic('Odds'), moved], unseen, draft=True)
        generate.Generator(self.tree, 'ed').run()
        shelf = thing('mod_shelf', 'Shelf', inventory=[[1, 'mod_mark']])
        for case, extra, problem in (
                ('another mesh', [thing('mod_mark', 'player', 'Book', mesh='tr\\tr_book.nif'),
                                  fx.interior('Vivec', ['mod_mark'])],
                 'Vivec places mod_mark:'),
                ('a mesh in another folder', [other, fx.interior('Vivec', ['mod_mark'])],
                 'Vivec places mod_mark:'),
                ('in a placed holder', [marker, shelf, fx.interior('Vivec', ['mod_shelf'])],
                 'Vivec places mod_shelf, which holds mod_mark:')):
            with self.subTest(case):
                self.names(extra, unseen, draft=True)
                with self.assertRaises(generate.GenerateError) as raised:
                    generate.Generator(self.tree, 'ed').run()
                self.assertIn(f"the Book name 'player' is kept English as unseen, but {problem}",
                              str(raised.exception))

    def test_a_placed_npc_shows_its_class_and_faction(self) -> None:
        for kind, field, rid in (('Class', 'class', 'mod_class'),
                                 ('Faction', 'faction', 'mod_faction')):
            with self.subTest(kind):
                extra = [{'type': kind, 'flags': '', 'id': rid, 'name': '<Deprecated>'},
                         vampire('mod_npc', 'Vampire', True) | {field: rid},
                         fx.interior('Vivec', ['mod_npc'])]
                self.names(extra, f'{kind}\t<Deprecated>\t<Deprecated>\tunseen: no NPC\n',
                           draft=True)
                with self.assertRaises(generate.GenerateError) as raised:
                    generate.Generator(self.tree, 'ed').run()
                self.assertIn(f"the {kind} name '<Deprecated>' is kept English as unseen, but "
                              f'Vivec places mod_npc, which holds {rid}:', str(raised.exception))

    def test_a_playable_class_shows_its_name(self) -> None:
        extra = [{'type': 'Class', 'flags': '', 'id': 'mod_class', 'name': '<Deprecated>',
                  'data': {'flags': 'PLAYABLE'}}]
        self.names(extra, 'Class\t<Deprecated>\t<Deprecated>\tunseen: no NPC\n', draft=True)
        with self.assertRaises(generate.GenerateError) as raised:
            generate.Generator(self.tree, 'ed').run()
        self.assertIn("the Class name '<Deprecated>' is kept English as unseen, but mod_class "
                      'is a class the player can pick', str(raised.exception))

    def test_a_placed_leveled_creature_shows_its_creatures(self) -> None:
        extra = [thing('mod_dremora', '<Template>', 'Creature'),
                 {'type': 'LeveledCreature', 'flags': '', 'id': 'mod_spawn',
                  'creatures': [['mod_dremora', 1]]},
                 fx.interior('Vivec', ['mod_spawn'])]
        self.names(extra, 'Creature\t<Template>\t<Template>\tunseen: never placed\n', draft=True)
        with self.assertRaises(generate.GenerateError) as raised:
            generate.Generator(self.tree, 'ed').run()
        self.assertIn('Vivec places mod_spawn, which holds mod_dremora:', str(raised.exception))

    def test_an_unseen_npc_name_is_kept_by_sex(self) -> None:
        self.names([vampire('mod_t_m', '<Template>', False), vampire('mod_t_f', '<Template>', True)],
                   'Npc:male\t<Template>\t<Template>\tunseen: never placed\n', draft=True)
        found = self.statuses()
        self.assertEqual(found['mod_t_m'], (names.UNSEEN_ROW, '<Template>'))
        self.assertEqual(found['mod_t_f'][0], generate.NEW_STRING)

    def test_an_unseen_record_keeps_its_other_text_in_english(self) -> None:
        rows = ('Book\t<Placeholder>\t<Placeholder>\tunseen: never placed\n'
                'Faction\t<Deprecated>\t<Deprecated>\tunseen: no NPC\n')
        book = thing('mod_slot', '<Placeholder>', 'Book', text='TITLE GOES HERE')
        faction = thing('mod_old', '<Deprecated>', 'Faction', rank_names=['Novice', 'Master'])
        # The same text under a name no row keeps still needs our Spanish.
        live = thing('mod_live', 'News', 'Book', text='TITLE GOES HERE')
        self.names([book, faction, live], rows, draft=True)
        made = generate.Generator(self.tree, 'ed').run()
        found = {(item.where.id, item.field): (item.status, item.spanish)
                 for item in made.strings}
        self.assertEqual(found[('mod_slot', 'text')], (names.UNSEEN_TEXT, 'TITLE GOES HERE'))
        self.assertEqual(found[('mod_old', 'rank_names[1]')], (names.UNSEEN_TEXT, 'Master'))
        self.assertEqual(found[('mod_live', 'text')][0], generate.NEW_STRING)
        self.assertEqual([item.record for item in made.refused], ['Book:mod_live'])
        kept = [item for item in made.strings if item.status == names.UNSEEN_TEXT]
        self.assertEqual(len(kept), 3)
        selection = strings.Selection(frozenset(), frozenset(), frozenset(strings.NEEDED))
        self.assertEqual([item for item in kept if selection.keeps(item)], [])
        self.assertEqual({strings.REASONS[item.status] for item in kept}, {'unseen'})
        # No text gate judges it: it is no Spanish of ours.
        self.assertEqual([own for own in mod_store.own_texts(self.tree, 'ed')
                          if own.spanish in ('TITLE GOES HERE', 'Master')], [])
        # The build still stops on a placed one, and a record whose name
        # takes its own Spanish takes its own text too.
        self.names([book, faction, fx.interior('Vivec', ['mod_slot'])], rows, draft=True)
        with self.assertRaises(generate.GenerateError) as raised:
            generate.Generator(self.tree, 'ed').run()
        self.assertIn('Vivec places mod_slot:', str(raised.exception))
        own = fx.own('Book', 'mod_slot', {'name': '<Placeholder>', 'text': 'TITLE GOES HERE'},
                     name='Gaceta', text='TÍTULO', note='The slot is live in its English.')
        self.names([book, faction], rows.split('\n', 1)[1], [own])
        built = self.by_id(self.passes())
        self.assertEqual((built['mod_slot']['name'], built['mod_slot']['text']),
                         ('Gaceta', 'TÍTULO'))
        self.assertEqual(built['mod_old']['rank_names'], ['Novice', 'Master'])

    def test_a_script_that_names_an_unseen_record_is_pinned(self) -> None:
        unseen = 'Container\tBarrel\tBarrel\tunseen: never placed\n'
        chest = thing('mod_chest', 'Chest', inventory=[[1, 'mod_barrel_2']])
        keep = '# ' + '\t'.join(names.KEEP_COLUMNS) + '\n'

        def run(lines: tuple[str, ...], rows: str = unseen, kept: str = '') -> str:
            self.names(barrels() + [chest, fx.script('mod_news', *lines)], rows, draft=True)
            if kept:
                write(self.tree.place('ed', 'unseen-keep'), keep + kept)
            try:
                generate.Generator(self.tree, 'ed').run()
            except generate.GenerateError as error:
                return str(error)
            return ''

        def digest(lines: tuple[str, ...]) -> str:
            return mod_source.fingerprint(names.code_lines(fx.script('mod_news', *lines)['text']))
        lines = ('if ( x == 9 )', '\tPlayer->AddItem "Mod_Barrel_1" 1 ; slot nine',
                 '\tAddItem MOD_CHEST 1', 'endif', '; AddItem mod_barrel_2 1')
        # The ids it names, a holder too; a comment names nothing.
        carries = {'mod_barrel_1': 'mod_barrel_1', 'mod_chest': 'mod_barrel_2',
                   'mod odd': 'mod odd'}
        self.assertEqual(names.naming('\n'.join(lines), carries), ['mod_barrel_1', 'mod_chest'])
        # A function called on an id and a variable of one name the id.
        for code in ('mod_chest->AddItem gold_001 1', 'if ( MOD_CHEST.state == 1 )',
                     'AddItem "Mod Odd" 1'):
            with self.subTest(code):
                self.assertNotEqual(names.naming(code, carries), [])
        self.assertEqual(names.code_lines(' a ; b\n\n; c\n d '), ['a', 'd'])
        error = run(lines)
        self.assertIn("script mod_news names records kept English as unseen (mod_barrel_1, "
                      "mod_chest): if no value the scripts set reaches those uses, pin the "
                      "script with a row of the layer's unseen-keep file, "
                      f"mod_news<TAB>{digest(lines)}<TAB><why>", error)
        pin = f'MOD_NEWS\t{digest(lines)}\tx is never 9\n'
        self.assertEqual(run(lines, kept=pin), '')
        # A changed condition, with the naming lines as they were, stops the
        # build until a person re-pins.
        changed = ('if ( x == 1 )', *lines[1:])
        error = run(changed, kept=pin)
        self.assertIn("script mod_news names records kept English as unseen (mod_barrel_1, "
                      "mod_chest), and its code is not what unseen-keep.tsv:2 pinned", error)
        self.assertNotIn('delete the row', error)
        # A second row of the script is stale beside the one that pins it.
        other = f'mod_news\t{digest(changed)}\tx was 1\n'
        self.assertIn('unseen-keep.tsv:3: script mod_news names no record',
                      run(lines, kept=pin + other))
        # A row whose script names no kept record is stale, with a row or
        # with none that keeps a name.
        for case, rows in (('the name is translated', 'Container\tBarrel\tBarril\t\n'),
                           ('no unseen row', '')):
            with self.subTest(case):
                self.assertIn('unseen-keep.tsv:2: script MOD_NEWS names no record kept English '
                              'as unseen: delete the row', run(lines, rows, pin))
        # A keep file that cannot be read stops the build.
        self.names(barrels(), unseen, draft=True)
        write(self.tree.place('ed', 'unseen-keep'), keep + 'mod_news\tabc\n')
        with self.assertRaises(generate.GenerateError) as raised:
            generate.Generator(self.tree, 'ed').run()
        self.assertIn('unseen-keep.tsv:2: need script<TAB>code<TAB>note', str(raised.exception))

    def test_the_text_gates_read_each_row_once(self) -> None:
        self.names(barrels(), 'Container\tBarrel\tBarril\t\n')
        rows = [own for own in mod_store.own_texts(self.tree, 'ed')
                if own.location.startswith(mod_store.NAMES_LOCATION)]
        self.assertEqual([(own.location, own.spanish, own.english_text) for own in rows],
                         [('names:Container:Barrel', 'Barril', 'Barrel')])


class BatchTests(NameFixture):
    """A batch translates a shared name once: one item per English name and
    kind, written as the layer's row (plan/261126-1044/FU12;
    tools/mods/batch.py#name_item, #name_answer)."""

    def setUp(self) -> None:
        super().setUp()
        # The fixture has no term store; extract asks it for reasons.
        patcher = patch('tools.terms.glossary.term_reasons', lambda *_a: [])
        patcher.start()
        self.addCleanup(patcher.stop)

    def quiet(self, call: Any, *args: Any) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = call(*args)
        return code, out.getvalue(), err.getvalue()

    def extract(self, reasons: str = 'new,changed,format,renderings,core-name,name-row'
                ) -> dict[str, Record]:
        selection = strings.selection_of(argparse.Namespace(kinds='name', types=None,
                                                            reasons=reasons))
        report = self.root / 'strings.tsv'
        report.write_text(strings.tsv(strings.selected(self.tree, 'ed', selection)))
        out = self.root / 'batch.json'
        code, _out, _err = self.quiet(core_batch.main, [
            'extract', str(report), str(out), '--layer', 'ed'])
        self.assertEqual(code, 0)
        return {i['id']: i for i in json.loads(out.read_text())}

    def apply(self, answers: list[Record], dry: bool = False) -> tuple[int, str, str]:
        path = self.root / 'batch.out.json'
        path.write_text(json.dumps(answers, ensure_ascii=False))
        return self.quiet(core_batch.main, ['apply', str(path), '--layer', 'ed']
                          + (['--dry-run'] if dry else []))

    def answer(self, item: Record, es: str, **extra: Any) -> Record:
        return {'type': item['type'], 'id': item['id'], 'field': item['field'],
                'es_new': es, 'note': '', 'meta': item['meta'], **extra}

    def built(self) -> dict[str, Record]:
        """The draft's records by id, once nothing is refused and the
        store and its rows break no rule."""
        made = generate.Generator(self.tree, 'ed').run()
        self.assertEqual((made.refused, made.problems), ([], []))
        return self.by_id(made.records)

    def rows(self) -> str:
        path = self.tree.place('ed', 'names')
        return path.read_text() if path.exists() else ''

    def test_one_item_per_name_and_kind_carries_every_record(self) -> None:
        # chest_b keeps its partner's name; the female vampire is another kind.
        self.names(barrels() + [thing('chest_b', 'Chest', lock=50), thing('mod_chest', 'Chest'),
                                vampire('mod_vamp_m', 'Vampire', False),
                                vampire('mod_vamp_f', 'Vampire', True)], draft=True)
        items = self.extract('new,changed,format,renderings,core-name,core')
        self.assertEqual(sorted(items), ['Container:Barrel', 'Container:Chest', 'Npc:female:Vampire',
                                         'Npc:male:Vampire', 'bob', 'chest_b'])
        barrel = items['Container:Barrel']
        self.assertEqual((barrel['type'], barrel['en'], barrel['es'], barrel['flags']),
                         ('names', 'Barrel', '', ['new']))
        self.assertEqual([(r['id'], r['key'], r['context']['source']['id'])
                          for r in barrel['records']],
                         [('mod_barrel_1', 'Container:mod_barrel_1', 'mod_barrel_1'),
                          ('mod_barrel_2', 'Container:mod_barrel_2', 'mod_barrel_2')])
        self.assertNotIn('shared', barrel)
        chest = items['Container:Chest']
        self.assertEqual(chest['shared'], {'renderings': ['Baúl', 'Cofre']})
        self.assertEqual([r['id'] for r in chest['records']], ['mod_chest'])
        # The record whose partner names it is shown, and keeps its own item.
        self.assertEqual(chest['others'], [{'type': 'Container', 'id': 'chest_b',
                                            'key': 'Container:chest_b', 'reason': 'core',
                                            'es': 'Baúl'}])
        self.assertEqual(items['Npc:female:Vampire']['shared'],
                         {'es': 'Vampiresa', 'from': 'core'})
        # A run's chunks count the name once.
        selected = strings.selected(self.tree, 'ed', strings.selection_of(argparse.Namespace(
            kinds='name', types=None, reasons='new')))
        self.assertEqual(len(selected), 2)
        self.assertEqual(len(strings.once_per_name(selected)), 1)

    def test_apply_writes_one_row_the_build_takes_for_every_record(self) -> None:
        self.names(barrels(), draft=True)
        barrel = self.extract()['Container:Barrel']
        code, out, err = self.apply([self.answer(barrel, 'Barril')], dry=True)
        self.assertEqual((code, err), (0, ''))
        self.assertIn('names.tsv: + Container\tBarrel\tBarril\t\n', out)
        self.assertIn('batch apply: 1 items would change, 0 no-ops', out)
        self.assertEqual(self.rows(), '')
        code, out, _err = self.apply([self.answer(barrel, 'Barril')])
        self.assertEqual(code, 0)
        self.assertIn('0 records in the store of ed', out)
        self.assertIn('names.tsv -0 +1 rows', out)
        self.assertEqual(self.rows(), HEADER + 'Container\tBarrel\tBarril\t\n')
        self.assertEqual(list(mod_store.read(self.tree, 'ed').owned())[1:], [])
        self.assertEqual({rid: found for rid, found in self.statuses().items()
                          if rid.startswith('mod_barrel')},
                         {'mod_barrel_1': (names.ROW, 'Barril'),
                          'mod_barrel_2': (names.ROW, 'Barril')})
        # Again, it is a no-op; a new answer changes the row in place.
        barrel = self.extract()['Container:Barrel']
        self.assertEqual((barrel['es'], barrel['row']['es']), ('Barril', 'Barril'))
        self.assertIn('0 items would change, 1 no-ops', self.apply(
            [self.answer(barrel, 'Barril')], dry=True)[1])
        self.assertEqual(self.apply([self.answer(barrel, 'Tonel', rationale='tuns')])[0], 0)
        self.assertEqual(self.rows(), HEADER + 'Container\tBarrel\tTonel\ttuns\n')

    def test_an_answer_the_lookup_gives_without_a_row_writes_nothing(self) -> None:
        self.names([thing('mod_crate', 'Crate')], draft=True)
        crate = self.extract()['Container:Crate']
        self.assertEqual((crate['es'], crate['shared'], crate['flags']),
                         ('Caja', {'es': 'Caja', 'from': 'core'}, ['core-name']))
        code, out, _err = self.apply([self.answer(crate, 'Caja')])
        self.assertEqual(code, 0)
        self.assertIn('1 no-ops', out)
        self.assertEqual(self.rows(), '')
        # One that departs from core says why, as the row must.
        code, _out, err = self.apply([self.answer(crate, 'Cajón')])
        self.assertEqual(code, 1)
        self.assertIn("'Cajón' departs from core's 'Caja': a rationale says why", err)
        self.assertEqual(self.apply([self.answer(crate, 'Cajón', rationale='drawers')])[0], 0)
        self.assertEqual(self.rows(), HEADER + 'Container\tCrate\tCajón\tdrawers\n')
        # Answering core's again deletes the row that departed.
        crate = self.extract()['Container:Crate']
        code, out, _err = self.apply([self.answer(crate, 'Caja')])
        self.assertEqual(code, 0)
        self.assertIn('names.tsv -1 +0 rows', out)
        self.assertEqual(self.rows(), HEADER)
        self.assertEqual(self.statuses()['mod_crate'], (names.CORE_NAME, 'Caja'))

    def test_two_core_renderings_take_a_row_with_no_note(self) -> None:
        self.names([thing('mod_chest', 'Chest')], draft=True)
        chest = self.extract()['Container:Chest']
        self.assertEqual(chest['flags'], ['renderings'])
        self.assertEqual(self.apply([self.answer(chest, 'Cofre')])[0], 0)
        self.assertEqual(self.rows(), HEADER + 'Container\tChest\tCofre\t\n')
        self.assertEqual(self.built()['mod_chest']['name'], 'Cofre')

    def test_a_record_that_must_differ_declares_an_own_entry_with_its_reason(self) -> None:
        self.names(barrels(), draft=True)
        barrel = self.extract()['Container:Barrel']
        tun = {'key': 'Container:mod_barrel_2', 'es_new': 'Tonel',
               'rationale': 'The cellar barrel is a tun in the English book that names it.'}
        code, out, err = self.apply([self.answer(barrel, 'Barril', own=[tun])], dry=True)
        self.assertEqual((code, err), (0, ''))
        self.assertIn('+++ Container:mod_barrel_2 name (own entry): Tonel', out)
        self.assertIn('batch apply: 1 items would change', out)
        self.assertEqual(self.apply([self.answer(barrel, 'Barril', own=[tun])])[0], 0)
        store = mod_store.read(self.tree, 'ed')
        own = store.field(('Container', 'mod_barrel_2'), 'name')
        assert own is not None
        self.assertEqual((own.spanish, store.notes[('Container', 'mod_barrel_2')]),
                         ('Tonel', tun['rationale']))
        self.assertEqual(self.rows(), HEADER + 'Container\tBarrel\tBarril\t\n')
        built = self.built()
        self.assertEqual((built['mod_barrel_1']['name'], built['mod_barrel_2']['name']),
                         ('Barril', 'Tonel'))
        # The tun is now one of the name's others; the same answer again is a no-op.
        barrel = self.extract()['Container:Barrel']
        self.assertEqual(([r['id'] for r in barrel['records']], barrel['others'][0]['es']),
                         (['mod_barrel_1'], 'Tonel'))
        self.assertIn('0 items would change, 1 no-ops', self.apply(
            [self.answer(barrel, 'Barril', own=[tun])], dry=True)[1])

    def test_an_own_entry_needs_a_reason_and_a_record_that_takes_the_row(self) -> None:
        self.names(barrels(), draft=True)
        barrel = self.extract()['Container:Barrel']
        both = [{'key': f'Container:mod_barrel_{n}', 'es_new': 'Tonel', 'rationale': 'tuns'}
                for n in (1, 2)]
        for case, own, problem in (
                ('no reason', [{'key': 'Container:mod_barrel_2', 'es_new': 'Tonel'}],
                 'an own entry departs from the row only with a rationale'),
                ('no such record', [dict(both[0], key='Container:chest_a')],
                 'no record of the item has that key'),
                ('the row\'s words', [dict(both[0], es_new='Barril')],
                 'says what the row says'),
                ('every record', both, 'every record departs from the shared name')):
            with self.subTest(case):
                code, _out, err = self.apply([self.answer(barrel, 'Barril', own=own)])
                self.assertEqual(code, 1)
                self.assertIn(problem, err)
        self.assertEqual(self.rows(), '')
        self.assertEqual(list(mod_store.read(self.tree, 'ed').owned())[1:], [])

    def test_a_name_with_a_space_at_its_end_keeps_it_in_its_row(self) -> None:
        """Why it exists: the table stripped the English, so a row for TD's
        'Copper Vase ' named no record and a second apply wrote it again."""
        self.names([thing('mod_vase_1', 'Vase '), thing('mod_vase_2', 'Vase ')], draft=True)
        vase = self.extract()['Container:Vase ']
        self.assertEqual(self.apply([self.answer(vase, 'Jarrón')])[0], 0)
        self.assertEqual(self.rows(), HEADER + 'Container\tVase \tJarrón\t\n')
        self.assertEqual(self.built()['mod_vase_2']['name'], 'Jarrón')
        vase = self.extract()['Container:Vase ']
        self.assertIn('1 no-ops', self.apply([self.answer(vase, 'Jarrón')])[1])
        self.assertEqual(self.rows(), HEADER + 'Container\tVase \tJarrón\t\n')

    def test_rows_change_in_place_and_other_lines_stay(self) -> None:
        self.names(barrels() + [thing('mod_crate', 'Crate'), thing('mod_chest', 'Chest')],
                   '# kept comment\nContainer\tBarrel\tBarril\t\n\n'
                   'Container\tCrate\tCajón\tdrawers\nContainer\tChest\tArca\t\n',
                   draft=True)
        names.update(self.tree, 'ed', {('Container', 'Crate'): None,
                                       ('Container', 'Chest'): ('Cofre', ''),
                                       ('Container', 'Keg'): ('Barrica', 'n')})
        self.assertEqual(self.rows(), HEADER + '# kept comment\nContainer\tBarrel\tBarril\t\n\n'
                         'Container\tChest\tCofre\t\nContainer\tKeg\tBarrica\tn\n')
        # An empty file gets its header.
        self.tree.place('ed', 'names').write_text('')
        names.update(self.tree, 'ed', {('Container', 'Barrel'): ('Barril', '')})
        self.assertEqual(self.rows(), HEADER + 'Container\tBarrel\tBarril\t\n')

    def test_a_new_answer_to_a_noted_row_keeps_or_rewrites_its_note(self) -> None:
        self.names([thing('mod_crate', 'Crate')], 'Container\tCrate\tCajón\tdrawers\n',
                   draft=True)
        crate = self.extract()['Container:Crate']
        code, _out, err = self.apply([self.answer(crate, 'Arcón')])
        self.assertEqual(code, 1)
        self.assertIn("the row's note ('drawers') explains 'Cajón'", err)
        self.assertEqual(self.apply([self.answer(crate, 'Arcón', rationale='chests')])[0], 0)
        self.assertEqual(self.rows(), HEADER + 'Container\tCrate\tArcón\tchests\n')

    def test_force_writes_no_failing_name_item_and_a_name_twice_fails(self) -> None:
        self.names([thing('mod_crate', 'Crate')], draft=True)
        crate = self.extract()['Container:Crate']
        path = self.root / 'batch.out.json'
        path.write_text(json.dumps([self.answer(crate, 'Cajón')], ensure_ascii=False))
        code, _out, _err = self.quiet(core_batch.main, ['apply', str(path), '--layer', 'ed',
                                                        '--force'])
        self.assertEqual(code, 0)
        self.assertEqual(self.rows(), '')
        # Two items of one name fail, though the first changes nothing.
        code, _out, err = self.apply([self.answer(crate, 'Caja'), self.answer(crate, 'Caja')])
        self.assertEqual(code, 1)
        self.assertIn('a second item of the name', err)

    def test_a_records_own_item_on_a_shared_name_needs_a_reason(self) -> None:
        """An item of one record (an older extract) would write an own entry
        where the row decides the name; only a stated exception may."""
        self.names(barrels(), draft=True)
        barrel = self.extract()['Container:Barrel']
        record = barrel['records'][0]
        item = {'type': 'Container', 'id': 'mod_barrel_1', 'field': 'name', 'es_new': 'Barril',
                'meta': {'key': record['key'], 'english': 'Barrel'}}
        code, _out, err = self.apply([item])
        self.assertEqual(code, 1)
        self.assertIn('a shared name is a row of the `names` table', err)
        self.assertEqual(self.apply([dict(item, rationale='a reason')])[0], 0)

    def test_a_shared_name_fits_the_narrowest_list_of_the_records_that_take_it(self) -> None:
        """Intent: a `names` row fits the narrowest clipping list among the
        records that take it, and an own entry fits its own record's list,
        in the dry run and in `lint` alike (tools/mods/widths.py).
        Why it exists: wave 2 of C14 applied eight TD names wider than their
        list; nothing measured a mod layer's names (plan/261126-1044/FU17).
        Scenario: two "Sword" weapons, the second enchanted to cast when
        used, so the quick-key list (273 px) shows it besides repair
        (277 px); every letter is 25 px, so 11 letters are 275 px."""
        self.names([weapon('mod_sword_1', 'Sword'), weapon('mod_sword_2', 'Sword', 'mod_spark'),
                    {'type': 'Enchanting', 'flags': '', 'id': 'mod_spark',
                     'data': {'enchant_type': 'CastWhenUsed'}}], draft=True)
        put_font(self.tree)
        sword = self.extract()['Weapon:Sword']
        code, _out, err = self.apply([self.answer(sword, 'Espada mala')], dry=True)
        self.assertEqual(code, 1)
        self.assertIn("'Espada mala' is 275 px, wider than the 273 px the quick-key magic "
                      'selection list gives Weapon:mod_sword_2; shorten it', err)
        short = {'key': 'Weapon:mod_sword_2', 'es_new': 'Espada', 'rationale': 'It casts.'}
        code, _out, err = self.apply([self.answer(sword, 'Espada mala', own=[
            dict(short, es_new='Espada rota')])], dry=True)
        self.assertEqual(code, 1)
        self.assertIn("own 'Weapon:mod_sword_2': 'Espada rota' is 275 px", err)
        code, _out, err = self.apply([self.answer(sword, 'Espada mala', own=[short])])
        self.assertEqual((code, err), (0, ''))
        self.write_built()
        found = mod_widths.lint_widths(self.tree, 'ed')
        assert found is not None
        row = ('Weapon', 'names:Weapon:Sword')
        self.assertEqual((found.budget(*row), found.holder(*row)),
                         (name_width.REPAIR, 'Weapon:mod_sword_1'))
        self.assertEqual(found.budget('Weapon', 'mod_sword_2'), name_width.MAGIC_SELECTION)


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

    def test_a_child_keeps_an_ancestor_s_unseen_record_and_pins_its_own_scripts(self) -> None:
        write(self.tree.place('td', 'names'),
              HEADER + 'Container\tBarrel\tBarril\t\n'
              'Book\t<Placeholder>\t<Placeholder>\tunseen: TD places none\n')
        slot = thing('td_slot', '<Placeholder>', 'Book', text='TITLE GOES HERE')
        self.put('td', test_mod_chain.td_source() + [thing('td_barrel', 'Barrel'),
                                                     thing('crate_a', 'Crate'), slot], [
            fx.own('Npc', 'td_guard', {'name': 'Guard'}, name='Guardia'),
            fx.own('DialogueInfo', 'n1', {'text': 'News.'}, text='Noticias.',
                   _topic=test_mod_chain.NEWS),
            fx.own('Container', 'crate_a', {'name': 'Crate'}, name='Cajón',
                   note='The crate in the TD quest is a drawer.')])
        self.build('td')
        news = fx.own('DialogueInfo', 'n2', {'text': 'More news.'}, text='Más noticias.',
                      _topic=test_mod_chain.NEWS)
        # A child that restates the record with new text: its name takes
        # the parent's English, so the record still shows the kept name.
        script = fx.script('tr_news', 'if ( x == 9 )', 'AddItem td_slot 1', 'endif')
        self.put('tr', test_mod_chain.tr_source() + [
            dict(slot, text='HEADLINE GOES HERE'), script], [news])
        self.tree.place('tr', 'names').unlink(missing_ok=True)
        with self.assertRaises(generate.GenerateError) as raised:
            generate.Generator(self.tree, 'tr').run()
        # The child's script needs the child's own pin; TD's file has none.
        self.assertIn('script tr_news names records kept English as unseen (td_slot)',
                      str(raised.exception))
        code = mod_source.fingerprint(names.code_lines(script['text']))
        write(self.tree.place('tr', 'unseen-keep'),
              '# ' + '\t'.join(names.KEEP_COLUMNS) + f'\ntr_news\t{code}\tx is never 9\n')
        found = {(item.where.id, item.field): (item.status, item.spanish)
                 for item in generate.Generator(self.tree, 'tr').run().strings}
        self.assertEqual(found[('td_slot', 'name')][1], '<Placeholder>')
        self.assertEqual(found[('td_slot', 'text')],
                         (names.UNSEEN_TEXT, 'HEADLINE GOES HERE'))

    def test_a_child_that_places_an_ancestor_s_unseen_name_stops(self) -> None:
        write(self.tree.place('td', 'names'),
              HEADER + 'Container\tBarrel\tBarrel\tunseen: TD places none\n')
        self.build('td')
        self.assertEqual(self.built('td')['td_barrel']['name'], 'Barrel')
        # A child's own record of the name takes the ancestor's unseen row.
        self.put('tr', test_mod_chain.tr_source() + [thing('tr_barrel', 'Barrel')], [
            fx.own('DialogueInfo', 'n2', {'text': 'More news.'}, text='Más noticias.',
                   _topic=test_mod_chain.NEWS)])
        self.tree.place('tr', 'names').unlink(missing_ok=True)
        statuses = {item.where.id: (item.status, item.spanish)
                    for item in generate.Generator(self.tree, 'tr').run().strings}
        self.assertEqual(statuses['tr_barrel'], (names.UNSEEN_ROW, 'Barrel'))
        self.put('tr', test_mod_chain.tr_source() + [fx.interior('T_Test_TR', ['td_barrel'])], [
            fx.own('DialogueInfo', 'n2', {'text': 'More news.'}, text='Más noticias.',
                   _topic=test_mod_chain.NEWS)])
        self.build('tr')
        self.put('tr', test_mod_chain.tr_source() + [fx.interior('Ebonheart', ['td_barrel'])], [
            fx.own('DialogueInfo', 'n2', {'text': 'More news.'}, text='Más noticias.',
                   _topic=test_mod_chain.NEWS)])
        with self.assertRaises(generate.GenerateError) as raised:
            generate.Generator(self.tree, 'tr').run()
        self.assertIn("td/names.tsv:2: the Container name 'Barrel' is kept English as unseen, "
                      'but Ebonheart places td_barrel', str(raised.exception))
        # A child's own row, and its own record under a real name, keep its
        # records off the ancestor's unseen row.
        self.put('tr', test_mod_chain.tr_source() + [
            thing('tr_barrel', 'Barrel'), thing('td_barrel', 'Cask'),
            fx.interior('Ebonheart', ['tr_barrel', 'td_barrel'])], [
            fx.own('DialogueInfo', 'n2', {'text': 'More news.'}, text='Más noticias.',
                   _topic=test_mod_chain.NEWS)])
        write(self.tree.place('tr', 'names'), HEADER + 'Container\tBarrel\tBarril\tTR shows '
              'its barrels\nContainer\tCask\tTonel\t\n')
        generate.Generator(self.tree, 'tr').run()
        # A child that fills a holder its ancestor places is caught too.
        self.put('td', test_mod_chain.td_source() + [
            thing('td_barrel', 'Barrel'), thing('crate_a', 'Crate'), thing('td_box', 'Box'),
            fx.interior('Seyda Neen', ['td_box'])], [
            fx.own('Npc', 'td_guard', {'name': 'Guard'}, name='Guardia'),
            fx.own('DialogueInfo', 'n1', {'text': 'News.'}, text='Noticias.',
                   _topic=test_mod_chain.NEWS),
            fx.own('Container', 'crate_a', {'name': 'Crate'}, name='Cajón',
                   note='The crate in the TD quest is a drawer.'),
            fx.own('Container', 'td_box', {'name': 'Box'}, name='Caja de madera')])
        self.build('td')
        self.put('tr', test_mod_chain.tr_source() + [
            thing('td_box', 'Box', inventory=[[1, 'td_barrel']])], [
            fx.own('DialogueInfo', 'n2', {'text': 'More news.'}, text='Más noticias.',
                   _topic=test_mod_chain.NEWS)])
        self.tree.place('tr', 'names').unlink(missing_ok=True)
        with self.assertRaises(generate.GenerateError) as raised:
            generate.Generator(self.tree, 'tr').run()
        self.assertIn('Seyda Neen places td_box, which holds td_barrel', str(raised.exception))
        # But TD's record still shows the English when the child restates
        # it as it is, or places it unrestated under a row of its own.
        news = fx.own('DialogueInfo', 'n2', {'text': 'More news.'}, text='Más noticias.',
                      _topic=test_mod_chain.NEWS)
        for case, records in (
                ('restated', [thing('td_barrel', 'Barrel'), fx.interior('Ebonheart', ['td_barrel'])]),
                ('under its own row', [thing('tr_barrel', 'Barrel'),
                                       fx.interior('Ebonheart', ['td_barrel'])])):
            with self.subTest(case):
                self.put('tr', test_mod_chain.tr_source() + records, [news])
                write(self.tree.place('tr', 'names'), HEADER + 'Container\tBarrel\tBarril\t'
                      'TR shows its barrels\n' if case != 'restated' else HEADER)
                with self.assertRaises(generate.GenerateError) as raised:
                    generate.Generator(self.tree, 'tr').run()
                self.assertIn("td/names.tsv:2: the Container name 'Barrel' is kept English as "
                              'unseen, but Ebonheart places td_barrel', str(raised.exception))

    def test_a_batch_answer_that_an_ancestor_s_row_gives_writes_nothing(self) -> None:
        self.tr()
        self.build('td')
        rows = [{'key': 'Container:tr_barrel', 'field': 'name', 'english': 'Barrel'}]
        out = self.root / 'batch.json'
        with patch('tools.terms.glossary.term_reasons', lambda *_a: []), \
                contextlib.redirect_stdout(io.StringIO()):
            mod_batch.extract_items(self.tree, 'tr', rows, out, None)
        [item] = json.loads(out.read_text())
        self.assertEqual((item['es'], item['shared']), ('Barril', {'es': 'Barril',
                                                                   'from': 'names.tsv:2'}))
        answer = self.root / 'batch.out.json'
        answer.write_text(json.dumps([{**{k: item[k] for k in ('type', 'id', 'field', 'meta')},
                                       'es_new': 'Barril'}]))
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            code = core_batch.main(['apply', str(answer), '--layer', 'tr'])
        self.assertEqual(code, 0)
        self.assertIn('1 no-ops', stdout.getvalue())
        self.assertFalse(self.tree.place('tr', 'names').exists())

    def apply_td_barrel(self, spanish: str) -> str:
        """Apply TD's new answer for its "Barrel" name, which its row gave
        as "Cuba" before; the apply's output."""
        write(self.tree.place('td', 'names'), HEADER + 'Container\tBarrel\tCuba\t\n')
        rows = [{'key': 'Container:td_barrel', 'field': 'name', 'english': 'Barrel'}]
        out = self.root / 'batch.json'
        with patch('tools.terms.glossary.term_reasons', lambda *_a: []), \
                contextlib.redirect_stdout(io.StringIO()):
            mod_batch.extract_items(self.tree, 'td', rows, out, None)
        [item] = json.loads(out.read_text())
        answer = self.root / 'batch.out.json'
        answer.write_text(json.dumps([{**{k: item[k] for k in ('type', 'id', 'field', 'meta')},
                                       'es_new': spanish}]))
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            code = core_batch.main(['apply', str(answer), '--layer', 'td'])
        self.assertEqual(code, 0, stdout.getvalue())
        self.assertEqual(self.tree.place('td', 'names').read_text(),
                         HEADER + f'Container\tBarrel\t{spanish}\t\n')
        return stdout.getvalue()

    def test_an_apply_deletes_the_descendants_rows_that_now_repeat_its_row(self) -> None:
        """Why it exists: a TD apply of 755 names left 79 TR rows that
        repeated them, each a build failure deleted by hand."""
        self.tr('Container\tBarrel\tBarril\tTR names it before TD does\n'
                'Container\tCrate\tCajón\tTR\'s crates are drawers\n')
        write(self.tree.place('fa', 'names'), HEADER + 'Container\tBarrel\tBarril\t\n')
        said = self.apply_td_barrel('Barril')
        # Fa's row repeated TR's and now repeats TD's: parents go first.
        self.assertIn(f"{names.PRUNED}tr/names.tsv:2: Container 'Barrel': "
                      "td/names.tsv:2 gives 'Barril' already\n", said)
        self.assertIn(f"{names.PRUNED}fa/names.tsv:2: Container 'Barrel': "
                      "td/names.tsv:2 gives 'Barril' already\n", said)
        self.assertTrue(said.rstrip().splitlines()[-1].startswith('batch apply: '))
        # A key the apply did not write stays, as does every other line.
        self.assertEqual(self.tree.place('tr', 'names').read_text(),
                         HEADER + 'Container\tCrate\tCajón\tTR\'s crates are drawers\n')
        self.assertEqual(self.tree.place('fa', 'names').read_text(), HEADER)

    def test_an_apply_keeps_a_descendant_row_whose_spanish_differs(self) -> None:
        tr_rows = HEADER + 'Container\tBarrel\tTonel\tTR\'s barrels are tuns\n'
        fa_rows = HEADER + 'Container\tBarrel\tBarril\tFa\'s are barrels again\n'
        self.tr(tr_rows.removeprefix(HEADER))
        write(self.tree.place('fa', 'names'), fa_rows)
        # Fa's row repeats TD's new one, but Fa reads TR's row first.
        said = self.apply_td_barrel('Barril')
        self.assertNotIn(names.PRUNED, said)
        self.assertEqual(self.tree.place('tr', 'names').read_text(), tr_rows)
        self.assertEqual(self.tree.place('fa', 'names').read_text(), fa_rows)

    def test_prune_deletes_the_layer_s_rows_the_build_refuses_as_repeats(self) -> None:
        """`generate prune` uses the build's test: a row that repeats an
        ancestor's row or core goes; one that departs stays."""
        self.tr('Container\tBarrel\tBarril\t\nContainer\tCrate\tCaja\t\n'
                'Container\tChest\tArca\tcore says it two ways\n')
        self.build('td')
        with self.assertRaises(generate.GenerateError) as raised:
            generate.Generator(self.tree, 'tr').run()
        refused = str(raised.exception)
        self.assertIn("names.tsv:2 gives 'Barril' already; delete the row", refused)
        self.assertIn("core gives 'Caja' already; delete the row", refused)
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(io.StringIO()):
            code = generate.main(['prune', '--layer', 'tr'])
        self.assertEqual(code, 0)
        self.assertIn(f"{names.PRUNED}tr/names.tsv:2: Container 'Barrel': "
                      "td/names.tsv:2 gives 'Barril' already\n", stdout.getvalue())
        self.assertIn(f"{names.PRUNED}tr/names.tsv:3: Container 'Crate': "
                      "core gives 'Caja' already\n", stdout.getvalue())
        self.assertIn('2 names rows that repeat what gives them', stdout.getvalue())
        self.assertEqual(self.tree.place('tr', 'names').read_text(),
                         HEADER + 'Container\tChest\tArca\tcore says it two ways\n')

    def test_a_name_item_shows_the_names_its_chain_applied_that_it_builds_on(self) -> None:
        """Why it exists: C14's wave 4 needed wave 3's "Mariposa nube" for
        "Cloud Butterfly Wing", and its prep copied a list into the brief by
        hand (TOOL-0670). TD's barrel row and core's crate reach TR's item;
        TD's crate_a shows its own entry."""
        layout.write_layer(self.root, 'tr', 'td', [], [], mod=test_mod_chain.TR, draft=True)
        self.tree = layout.Tree(self.root)
        self.put('tr', test_mod_chain.tr_source() + [
            thing('tr_lid', 'Barrel Lid', 'MiscItem'), thing('tr_box', 'Crate of Barrel Lids')], [
            fx.own('DialogueInfo', 'n2', {'text': 'More news.'}, text='Más noticias.',
                   _topic=test_mod_chain.NEWS)])
        self.build('td')
        rows = [{'key': f'{kind}:{rid}', 'field': 'name', 'english': english}
                for kind, rid, english in (('MiscItem', 'tr_lid', 'Barrel Lid'),
                                           ('Container', 'tr_box', 'Crate of Barrel Lids'))]
        out = self.root / 'batch.json'
        with patch('tools.terms.glossary.term_reasons', lambda *_a: []), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            mod_batch.extract_items(self.tree, 'tr', rows, out, None)
        lid, box = json.loads(out.read_text())
        self.assertEqual(lid['applied_names'],
                         [{'type': 'Container', 'id': 'td_barrel', 'en': 'Barrel', 'es': 'Barril'}])
        self.assertEqual([(found['id'], found['es']) for found in box['applied_names']],
                         [('crate_a', 'Cajón'), ('crate_b', 'Caja'), ('td_barrel', 'Barril')])
        # Without context, as `units` extracts, an item carries none.
        with patch('tools.terms.glossary.term_reasons', lambda *_a: []), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            mod_batch.extract_items(self.tree, 'tr', rows, out, None, context=False)
        self.assertNotIn('applied_names', json.loads(out.read_text())[0])

    def test_a_name_item_shows_the_cell_rows_it_relates_to(self) -> None:
        """Why it exists: C14's keys and banners had to follow their cells'
        Spanish names, and a scratch script gave the items the rows by hand
        (TOOL-0695). TR's key opens a door of its hall into its vault, which
        has a row; its banner hangs in TD's hall, which has none."""
        layout.write_layer(self.root, 'tr', 'td', [], [], mod=test_mod_chain.TR, draft=True)
        self.tree = layout.Tree(self.root)
        hall =fx.interior('Narsis Hall', [])
        hall['references'] = [{'id': 'door', 'refr_index': 1, 'translation': [0.0, 0.0, 0.0],
                               'key': 'TR_Key', 'destination': {'cell': 'Narsis Vault'}}]
        source = test_mod_chain.tr_source()
        next(rec for rec in source if rec.get('name') == 'TD Hall')['references'].append(
            {'id': 'tr_banner', 'refr_index': 7, 'translation': [1.0, 0.0, 0.0]})
        self.put('tr', source + [
            thing('tr_key', 'Vault Key', 'MiscItem'), thing('tr_banner', 'Narsis Banner'),
            hall, fx.interior('Narsis Vault', [])], [
            fx.own('DialogueInfo', 'n2', {'text': 'More news.'}, text='Más noticias.',
                   _topic=test_mod_chain.NEWS)])
        write(self.tree.place('tr', 'cell-names'), 'Narsis Vault\tBóveda de Narsis\n')
        self.build('td')
        rows = [{'key': f'{kind}:{rid}', 'field': 'name', 'english': english}
                for kind, rid, english in (('MiscItem', 'tr_key', 'Vault Key'),
                                           ('Container', 'tr_banner', 'Narsis Banner'))]
        out = self.root / 'batch.json'
        with patch('tools.terms.glossary.term_reasons', lambda *_a: []), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            mod_batch.extract_items(self.tree, 'tr', rows, out, None)
        key, banner = json.loads(out.read_text())
        self.assertEqual(key['cell_rows'], [
            {'cell': 'Narsis Vault', 'es': 'Bóveda de Narsis', 'why': 'opens'},
            {'cell': 'Narsis Hall', 'es': None, 'why': 'lock is in', 'note': 'own cell, no row'}])
        self.assertEqual(banner['cell_rows'], [
            {'cell': 'Narsis Vault', 'es': 'Bóveda de Narsis', 'why': 'shares narsis'},
            {'cell': 'TD Hall', 'es': None, 'why': 'placed in', 'note': 'no row in the chain'}])


# Chain's own tests run in tests/test_mod_chain.py, not again here.
for _name in [n for n in vars(test_mod_chain.Chain) if n.startswith('test_')]:
    setattr(ChainTests, _name, None)


if __name__ == '__main__':
    import unittest
    unittest.main()
