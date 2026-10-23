"""A mod layer: its declaration, source pin, generator and checks
(docs/plans/20261023-expansion-delay-layer.md, PO1-PO5, PO7)."""
from __future__ import annotations

import contextlib
import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
from typing import Any

import mod_fixture as fx
from fixture_layers import Declared, build, write
from tools import layout
from tools.checks import check_esm_reverts, layer_clash, load_order, mod_coverage, mod_source, runner
from tools.mods import generate, merge, source as mod_source_lib, table
from tools.mods.renames import Maps

Record = dict[str, Any]


class Fixture(unittest.TestCase):
    """A fresh fixture tree per test (tests/mod_fixture.py)."""

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def make(self, **kwargs: Any) -> layout.Tree:
        self.tree = fx.make(self.root, **kwargs)
        override = layout.override(self.tree)
        override.__enter__()
        self.addCleanup(override.__exit__, None, None, None)
        return self.tree

    def generate(self) -> list[Record]:
        return generate.Generator(self.tree, 'ed').run().records

    def write_built(self, records: list[Record]) -> None:
        write(generate.built_json(self.tree, 'ed'), json.dumps(records, ensure_ascii=False))

    def by_id(self, records: list[Record]) -> dict[str, Record]:
        return {str(r.get('id', r['type'])): r for r in records}

    def error(self) -> str:
        with self.assertRaises(generate.GenerateError) as raised:
            self.generate()
        return str(raised.exception)


class LayoutTests(Fixture):
    def test_a_mod_layer_declares_one_generated_plugin_and_no_plugin_directory(self) -> None:
        tree = self.make()
        self.assertEqual(tree.layer('ed').mod, fx.MOD)
        self.assertEqual(tree.content('ed'), [fx.MOD])
        self.assertEqual(tree.plugin_dirs('ed'), [])
        self.assertEqual([item.id for item in tree.mods()], ['ed'])
        self.assertEqual([item.id for item in tree.descendants('core')], ['ed'])
        self.assertEqual(tree.source('ed'), self.root / 'references' / 'mods' / 'ed')
        with self.assertRaises(layout.LayoutError):
            tree.source('core')

    def test_a_mod_layer_with_a_master_or_without_a_parent_is_refused(self) -> None:
        for name, parent, masters in (('a', 'core', ['X']), ('b', None, [])):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as temp:
                layout.write_layer(Path(temp), 'core', None, ['M'], [])
                layout.write_layer(Path(temp), name, parent, masters, [], mod='A.esp')
                with self.assertRaises(layout.LayoutError):
                    layout.Tree(Path(temp))


class GeneratorTests(Fixture):
    """PO3: one test per class row of plan D6, and each error row."""

    def test_a_renamed_topic_line_takes_the_parent_topic_id_and_order(self) -> None:
        self.make()
        out = self.generate()
        self.assertEqual([r.get('id') for r in out if r['type'] == 'Dialogue'],
                         ['rumores', 'kept'])
        lines = self.by_id(out)
        self.assertNotIn('a', lines)
        self.assertEqual((lines['A2']['prev_id'], lines['A2']['next_id']), ('', 'b'))
        self.assertEqual((lines['b']['prev_id'], lines['b']['next_id']), ('A2', 'c'))
        self.assertEqual(lines['A2']['text'], 'Rumor A es.')
        # The cell value covers what its English covered: Hallway is Pasillo now.
        self.assertEqual(lines['A2']['filters'][0]['id'], 'Pasillo')
        # Every other field is the mod's.
        self.assertEqual(lines['b']['speaker_race'], 'Imperial')

    def test_a_kept_topic_line_keeps_its_id_and_takes_the_text(self) -> None:
        self.make()
        line = self.by_id(self.generate())['k2']
        self.assertEqual((line['prev_id'], line['next_id'], line['text'], line['speaker_class']),
                         ('k1', '', 'Dos.', 'Scout'))

    def test_a_script_takes_the_mod_logic_and_the_parent_literal(self) -> None:
        self.make()
        out = self.by_id(self.generate())
        self.assertEqual(out['scr']['text'], 'Begin scr\r\nshort x\r\nMessageBox "Hola."\r\n'
                         'PlaceAtPC "thing" 1 1 1\r\nEnd')
        self.assertEqual(out['new'], fx.script('new', 'short y'))  # a new script, whole

    def test_a_new_literal_needs_a_row_and_takes_our_own(self) -> None:
        records = fx.source()
        records[1] = fx.script('scr', 'MessageBox "Hello there."', 'MessageBox "Wake up."')
        found = fx.rows(records)
        self.make(records=records, found=[row for row in found if 'Wake' not in row[2]
                                          and row[2] != table.String('', '', 'Wake up.').key[2]])
        self.assertIn('no row of the text table for \'Wake up.\'', self.error())
        own = [row if row[2] != table.String('', '', 'Wake up.').key[2]
               else (*row[:3], '¡Despierta!', 'ours') for row in found]
        fx.write_rows(self.tree.place('ed', 'mod-text'), own)
        self.assertIn('MessageBox "¡Despierta!"', self.by_id(self.generate())['scr']['text'])

    def test_an_object_takes_the_mod_fields_and_the_parent_name(self) -> None:
        core = fx.core()
        core['02_Npc.json'] = [fx.npc('bob', 'Roberto')]
        self.make(core_files=core)
        bob = self.by_id(self.generate())['bob']
        self.assertEqual((bob['name'], bob['script']), ('Roberto', 'new'))

    def test_the_header_lists_the_parent_plugins_records_come_from_in_order(self) -> None:
        self.make()
        head = self.generate()[0]
        self.assertEqual(head['masters'], [[f'{fx.MASTER}.esm', 100],
                                           [f'{fx.PLUGIN_DIR}.esp', fx.CORE_SIZE]])
        self.assertEqual((head['author'], head['description'], head['num_objects']),
                         ('Ann' + generate.AUTHOR_SUFFIX, 'Un mod.', 8))

    def test_a_stale_core_row_stops_the_build(self) -> None:
        records = fx.source()
        records[5]['text'] = 'Rumor A, changed.'
        self.make(records=records)
        self.assertIn('stale `core` row', self.error())

    def test_a_line_the_parent_splits_by_sex_stops_the_build(self) -> None:
        core = fx.core()
        core['04_Dialogue/0002_kept.json'] = [
            fx.topic('kept'), fx.info('k1', '', 'Uno.', 'k2'),
            fx.info('k2', 'k1', 'Dos.', 'k2F', filters=[fx.pc_sex(0)]),
            fx.info('k2F', 'k2', 'Dos, ella.', filters=[fx.pc_sex(1)])]
        self.make(core_files=core)
        self.assertIn('splits its line k2', self.error())

    def test_an_unknown_class_stops_the_build(self) -> None:
        records = fx.source() + [{'type': 'Static', 'flags': '', 'id': 'rock', 'mesh': 'r.nif'}]
        self.make(records=records)
        self.assertIn('Static:rock: Static records are not supported', self.error())

    def test_a_cell_value_with_no_spanish_cover_stops_the_build(self) -> None:
        records = fx.source()
        records[5]['filters'] = [fx.not_cell('Hal')]
        self.make(records=records)
        self.assertIn("cell value 'Hal': no Spanish value covers the same 2 cells", self.error())

    def test_a_topic_with_no_spanish_id_stops_the_build(self) -> None:
        records = fx.source() + [fx.topic('unknown'), fx.info('u1', '', '')]
        self.make(records=records)
        self.assertIn("topic 'unknown': topics.tsv gives no Spanish id", self.error())

    def test_a_reordered_line_stops_the_build(self) -> None:
        records = fx.source()
        records[6]['prev_id'] = ''
        self.make(records=records)
        self.assertIn('a mod that reorders lines is not supported', self.error())

    def test_a_hidden_topic_id_maps_and_a_row_the_source_lacks_fails(self) -> None:
        records = fx.source()
        records[2] = fx.script('new', 'AddTopic "rumors"')
        found = fx.rows(records) + [('Npc:bob', 'name', '0' * 16, 'Bob', 'ours')]
        self.make(records=records, found=found)
        self.assertIn('names a string the source lacks', self.error())
        fx.write_rows(self.tree.place('ed', 'mod-text'), fx.rows(records))
        self.assertIn('AddTopic "rumores"', self.by_id(self.generate())['new']['text'])


class MergeTests(unittest.TestCase):
    """PO1: the engine's merge as tools/mods/merge.py models it."""

    def load(self, *files: tuple[str, list[str], list[Record]]) -> merge.State:
        return merge.load([merge.File(n, m, r) for n, m, r in files])

    def ids(self, state: merge.State, topic: str) -> list[str]:
        return [str(line.record['id']) for line in state.order(topic)]

    def test_a_deleted_dial_erases_its_infos(self) -> None:
        state = self.load(('M.esm', [], [fx.topic('t'), fx.info('a', '', 'A')]),
                          ('P.esp', ['M.esm'], [fx.topic('t', deleted=True)]),
                          ('Q.esp', ['M.esm'], [fx.topic('t'), fx.info('b', '', 'B')]))
        self.assertEqual(self.ids(state, 't'), ['b'])
        self.assertEqual(state.problems, [])

    def test_an_info_after_a_deleted_dial_joins_the_topic_before_and_is_reported(self) -> None:
        state = self.load(('M.esm', [], [fx.topic('s'), fx.topic('t'), fx.info('a', '', 'A')]),
                          ('P.esp', ['M.esm'], [fx.topic('s'), fx.topic('t', deleted=True),
                                                fx.info('b', '', 'B')]))
        self.assertEqual(self.ids(state, 's'), ['b'])
        self.assertNotIn('t', state.topics)
        self.assertEqual(len(state.problems), 1)
        self.assertIn("follows the DELETED DIAL 't'", state.problems[0])

    def test_same_prev_replaces_in_place_and_another_prev_moves(self) -> None:
        base = ('M.esm', [], [fx.topic('t'), fx.info('a', '', 'A'), fx.info('b', 'a', 'B'),
                              fx.info('c', 'b', 'C')])
        same = self.load(base, ('P.esp', ['M.esm'], [fx.topic('t'), fx.info('b', 'a', 'B2')]))
        self.assertEqual(self.ids(same, 't'), ['a', 'b', 'c'])
        self.assertEqual(same.order('t')[1].record['text'], 'B2')
        moved = self.load(base, ('P.esp', ['M.esm'], [fx.topic('t'), fx.info('a', 'c', 'A2')]))
        self.assertEqual(self.ids(moved, 't'), ['b', 'c', 'a'])
        first = self.load(base, ('P.esp', ['M.esm'], [fx.topic('t'), fx.info('c', '', 'C2')]))
        self.assertEqual(self.ids(first, 't'), ['c', 'a', 'b'])
        unknown = self.load(base, ('P.esp', ['M.esm'], [fx.topic('t'), fx.info('d', 'x', 'D')]))
        self.assertEqual(self.ids(unknown, 't'), ['a', 'b', 'c', 'd'])

    def test_a_master_that_loads_later_or_twice_is_refused(self) -> None:
        state = self.load(('M.esm', [], []), ('P.esp', ['M.esm', 'Q.esp'], []),
                          ('Q.esp', ['m.ESM'], []), ('q.esp', [], []))
        self.assertEqual(len(state.problems), 2)
        self.assertIn('P.esp is refused: its master Q.esp', state.problems[0])
        self.assertIn('q.esp is listed twice', state.problems[1])


class LoadOrderTests(Fixture):
    """PO1, PO7: the `load-order` check over the fixture's real content order."""

    def setUp(self) -> None:
        super().setUp()
        self.make()
        self.built = self.generate()
        self.write_built(self.built)
        self.maps = Maps(self.tree, 'ed')

    def check(self, plugin: list[Record], before_core: bool = False) -> list[str]:
        keys = [generate.mapped_key(self.maps, r, d)
                for r, d in generate.with_dialogue(fx.source())]
        by = {generate.emitted_key(r, d): r for r, d in generate.with_dialogue(self.built)}
        mine = load_order.plugin_file(fx.MOD, plugin)
        files = ([*self.maps.english_files, mine, *self.maps.parent_files] if before_core
                 else [*self.maps.english_files, *self.maps.parent_files, mine])
        return load_order.check(files, fx.MOD, keys, self.maps.erased_topics,
                                self.maps.parent_state, by)

    def test_the_generated_plugin_after_core_passes(self) -> None:
        self.assertEqual(self.check(self.built), [])
        self.assertEqual(load_order.problems(self.tree, 'ed')[0], [])

    def test_the_english_plugin_after_core_resurrects_the_topic_and_its_english(self) -> None:
        found = self.check(fx.source())
        self.assertIn("the topic 'rumors', which the parent erases, is live again from Mod.ESP",
                      found)
        self.assertIn('DialogueInfo:rumores:a2 is live from M (es).esp, not Mod.ESP', found)
        self.assertIn('DialogueInfo:kept:k2 is live with other values than Mod.ESP holds', found)

    def test_the_spanish_plugin_before_core_is_refused(self) -> None:
        found = self.check(self.built, before_core=True)
        self.assertIn('Mod.ESP is refused: its master M (es).esp is missing or loads later',
                      found)

    def test_a_plugin_that_writes_the_english_topic_id_fails(self) -> None:
        plugin = copy.deepcopy(self.built)
        plugin[5] = fx.topic('rumors')
        found = self.check(plugin)
        self.assertTrue(any('rumors' in line and 'live again' in line for line in found), found)


class EsmRevertsTests(Fixture):
    """PO2: the generalized `esm-reverts` over the source and the plugin."""

    def findings(self, change: Any = None) -> list[str]:
        built = self.generate()
        if change is not None:
            change(self.by_id(built))
        self.write_built(built)
        return [f.line() for f in check_esm_reverts.mod_findings('ed')]

    def test_the_generated_plugin_has_no_drift(self) -> None:
        self.make()
        self.assertEqual(self.findings(), [])

    def test_a_changed_filter_speaker_or_disposition_fails(self) -> None:
        self.make()
        changes = {
            '.filters': lambda r: r['A2']['filters'].append(dict(fx.pc_sex(1), index=3)),
            '.speaker_class': lambda r: r['k2'].update(speaker_class='Agent'),
            '.data.disposition': lambda r: r['b']['data'].update(disposition=30)}
        for field, change in changes.items():
            with self.subTest(field=field):
                found = self.findings(change)
                self.assertEqual(len(found), 1, found)
                self.assertIn(field, found[0])

    def test_a_translated_hidden_id_fails_and_a_mapped_topic_passes(self) -> None:
        records = fx.source()
        records[2] = fx.script('new', 'AddTopic "rumors"', 'PlaceAtPC "thing" 1 1 1')
        self.make(records=records)
        self.assertEqual(self.findings(), [])  # AddTopic "rumores" is a mapped rename
        found = self.findings(lambda r: r['new'].update(
            text=r['new']['text'].replace('"thing"', '"cosa"')))
        self.assertEqual(len(found), 1, found)
        self.assertIn('.text(ids)', found[0])


class SourceTests(Fixture):
    """PO4: the source is the pinned one, or the check says what changed."""

    def run_check(self) -> tuple[list[str], int]:
        return mod_source.problems(self.tree, 'ed')

    def test_the_pinned_source_passes_and_loads(self) -> None:
        self.make()
        self.assertEqual(self.run_check()[0], [])
        self.assertEqual(len(mod_source_lib.load(self.tree, 'ed').records), len(fx.source()))

    def test_a_missing_file_fails_with_the_fetch_text(self) -> None:
        self.make()
        (self.tree.source('ed') / fx.MOD).unlink()
        found = self.run_check()[0]
        self.assertEqual(len(found), 1)
        self.assertIn('is missing; download Mod.ESP version 1.0 from https://example.org/mod',
                      found[0])
        with self.assertRaises(mod_source_lib.SourceError):
            mod_source_lib.load(self.tree, 'ed')

    def test_a_changed_source_names_its_records_and_the_rows_it_makes_stale(self) -> None:
        self.make()
        records = fx.source()
        records[1]['text'] += '\r\n'          # changed
        del records[2]                        # removed: Script:new
        records.append(fx.script('extra'))    # added
        fx.write_source(self.tree, 'ed', records, pin=False)
        found = self.run_check()[0]
        self.assertIn('added Script:extra', found)
        self.assertIn('removed Script:new', found)
        self.assertIn('changed Script:scr', found)
        self.assertTrue(any(line.startswith('stale row Script:scr text:literal')
                            for line in found), found)
        self.assertTrue(found[0].startswith('Mod.ESP has sha256'))
        with self.assertRaises(mod_source_lib.SourceError):
            mod_source_lib.load(self.tree, 'ed')


class CoverageTests(Fixture):
    """PO5: every visible string has one row and the plugin is exactly the source's."""

    def run_check(self) -> list[str]:
        return mod_coverage.problems(self.tree, 'ed')[0]

    def test_the_fixture_is_covered(self) -> None:
        self.make()
        self.write_built(self.generate())
        self.assertEqual(self.run_check(), [])

    def test_a_string_with_no_row_and_a_row_with_no_string_fail(self) -> None:
        found = fx.rows(fx.source())
        self.make(found=found[1:] + [('Npc:bob', 'name', '0' * 16, 'Bob', 'ours')])
        self.write_built([])
        problems = self.run_check()
        self.assertIn("no row for Header description 'A mod.' (english "
                      f"{table.String('', '', 'A mod.').key[2]})", problems)
        self.assertIn(f'line {len(found) + 1} names a string the source lacks: Npc:bob name '
                      '(english 0000000000000000)', problems)

    def test_a_core_row_whose_english_moved_fails(self) -> None:
        self.make()
        self.write_built(self.generate())
        english = fx.english()
        english[7]['text'] = 'Rumor B, as core now reads it.'
        write(self.tree.english(fx.MASTER), json.dumps(english))
        self.assertTrue(any('DialogueInfo:rumors:b: text: stale `core` row' in line
                            for line in self.run_check()))

    def test_an_extra_record_in_the_plugin_fails(self) -> None:
        self.make()
        built = self.generate() + [fx.script('stray')]
        self.write_built(built)
        problems = self.run_check()
        self.assertIn('the plugin holds Script:stray, which no source record maps to', problems)


class RunnerTests(Fixture):
    """PO9 and PO4: the root run holds each mod layer's set, in order, and
    a receipt vouches for the mod source it read."""

    def test_the_root_set_ends_with_each_mod_layer_set_prefixed(self) -> None:
        self.make()
        every = list(runner.commands_for('core'))
        own = list(runner.layer_commands('core'))
        mods = list(runner.mod_commands('ed'))
        self.assertEqual(every, own + mods)
        self.assertTrue(all(name.startswith('ed' + runner.SEP) for name in mods))
        self.assertEqual(runner.base_name(mods[0]), 'mod-source')
        self.assertEqual(list(runner.commands_for('ed')), ['align', 'build', *mods])

    def test_mod_jobs_wait_for_their_inputs(self) -> None:
        self.make()
        active = runner.commands_for('core')
        self.assertEqual(runner.after_of('ed:mod-source', active), ())
        self.assertEqual(runner.after_of('ed:build', active),
                         ('align', 'build', 'ed:mod-source'))
        for name in active:
            if name.startswith('ed:') and name not in ('ed:mod-source', 'ed:build'):
                self.assertEqual(runner.after_of(name, active), ('align', 'ed:build'), name)

    def test_a_receipt_without_the_mod_checks_does_not_stand(self) -> None:
        self.make()
        own = runner.layer_commands('core')
        out = self.root / 'receipt'
        out.mkdir()
        rows = [{'name': name, 'command': command, 'passed': True, 'exit_code': 0,
                 'status': 'passed', 'logs': {}} for name, command in own.items()]
        (out / 'receipt.json').write_text(json.dumps({
            'version': 1, 'root': str(self.tree.root), 'layer': 'core', 'passed': True,
            'status': 'passed', 'checks': rows, 'basis': runner.basis(self.tree, 'core'),
            'selection': {'mode': 'full', 'checks': list(own), 'skipped': []}}))
        self.assertTrue(runner.inspect(self.tree, out, own)['passed'])  # control
        self.assertFalse(runner.inspect(self.tree, out)['passed'])

    def test_the_fingerprint_names_the_mod_source(self) -> None:
        self.make()
        before = runner.fingerprint(self.tree)['sources']
        self.assertEqual(set(before), {'ed'})
        self.assertIsNotNone(before['ed'])
        (self.tree.source('ed') / fx.MOD).write_bytes(b'changed')
        self.assertNotEqual(runner.fingerprint(self.tree)['sources'], before)
        (self.tree.source('ed') / fx.MOD).unlink()
        self.assertEqual(runner.fingerprint(self.tree)['sources'], {'ed': None})


class ClashTests(unittest.TestCase):
    """PO9: two sibling mod layers that emit one record."""

    def test_a_clash_fails_unless_the_later_layer_names_it(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            tree = fx.make(Path(temp), extra=[Declared('ed2', parent='core', mod='Two.esp')])
            with layout.override(tree):
                fx.write_source(tree, 'ed2', [fx.header([]), fx.topic('kept'),
                                              fx.info('k2', 'k1', 'Kept two.')])
                self.assertEqual(layer_clash.clashes(tree, 'ed'), [])
                self.assertEqual(layer_clash.clashes(tree, 'ed2'),
                                 [('ed', ('DialogueInfo', 'kept', 'k2'))])
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    self.assertEqual(layer_clash.main(['--layer', 'ed2']), 1)
                self.assertIn('layer-clash: 1 clashes, 0 stale (0 kept)', out.getvalue())
                write(tree.place('ed2', 'clash-keep'),
                      '# layer\trecord\tnote\ned\tDialogueInfo:kept:k2\tthe same line\n')
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(layer_clash.main(['--layer', 'ed2']), 0)


if __name__ == '__main__':
    unittest.main()
