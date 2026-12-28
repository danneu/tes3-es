"""A mod layer: its declaration, source pin, generator and checks
(docs/plans/20261023-expansion-delay-layer.md, PO1-PO5, PO7)."""
from __future__ import annotations

import collections
import contextlib
import copy
import dataclasses
import io
import json
import marshal
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from typing import Any
from unittest.mock import patch
import zipfile

import fixture_esp as esp
import mod_fixture as fx
from fixture_layers import Declared, build, write
from tools import layout
from tools.checks import inspector, publication
from tools.checks import (audience, check_esm_reverts, layer_clash, link_oracle, load_order,
                          merge_order, mod_coverage, mod_source, player_sex,
                          player_sex_review as review, player_sex_scan as scan, runner,
                          script_compile, speaker_sex)
from tools.links import linkmap, phrase_forms
from tools.build import errata, release
from tools.mods import (batch, catalogs, cells, dialogue, generate, merge, overrides, pack,
                        renames, source as mod_source_lib, source_cache, store as mod_store)
from tools.mods import release as mod_release
from tools.mods.renames import Maps
from tools.terms import glossary
from tools.repo import ROOT
from tools.tree import cel_files, cell_names, cell_table, keeps, shared
from tools.tree.literals import quoted_choices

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

    def write_built(self, records: list[Record] | None = None) -> list[Record]:
        """Write the generated records and their strings report together.
        Tests of broken plugins can supply their own records even when
        the store fails to generate."""
        try:
            made = generate.Generator(self.tree, 'ed').run()
        except generate.GenerateError:
            if records is None:
                raise
            strings: list[generate.Resolved] = []
        else:
            strings = made.strings
            if records is None:
                records = made.records
        write(generate.built_json(self.tree, 'ed'), json.dumps(records, ensure_ascii=False))
        fx.write_shipped(self.tree, 'ed', records)
        write(generate.strings_report(self.tree, 'ed'), generate.strings_text(strings))
        return records

    def by_id(self, records: list[Record]) -> dict[str, Record]:
        return {str(r.get('id', r['type'])): r for r in records}

    def error(self) -> str:
        with self.assertRaises(generate.GenerateError) as raised:
            self.generate()
        return str(raised.exception)

    def order(self, records: list[Record], topic: str) -> list[str]:
        """The ids the engine leaves under `topic` after core and the
        plugin `records`."""
        maps = Maps(self.tree, 'ed')
        state = merge.load(maps.english_files + maps.parent_files
                           + [merge.plugin_file(fx.MOD, records)])
        return [str(line.record['id']) for line in state.order(topic)]

    def passes(self) -> list[Record]:
        """Generate, write the plugin and check it: load-order, mod-coverage
        and esm-reverts find nothing."""
        built = self.write_built()
        self.assertEqual(load_order.problems(self.tree, 'ed')[0], [])
        self.assertEqual(mod_coverage.problems(self.tree, 'ed')[0], [])
        self.assertEqual([f.line() for f in check_esm_reverts.mod_findings('ed')], [])
        return built


class LayoutTests(Fixture):
    def test_a_mod_layer_declares_one_generated_plugin_and_no_plugin_directory(self) -> None:
        tree = self.make()
        self.assertEqual(tree.layer('ed').mod, fx.MOD)
        self.assertEqual(tree.content('ed'), [fx.OVERLAY])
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


    def test_draft_is_an_optional_boolean_of_mod(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            layout.write_layer(Path(temp), 'core', None, ['M'], [])
            path = layout.write_layer(Path(temp), 'a', 'core', [], [], mod='A.esp', draft=True)
            self.assertTrue(layout.Tree(Path(temp)).layer('a').draft)
            path.write_text(path.read_text().replace('draft = true', 'draft = "yes"'))
            with self.assertRaises(layout.LayoutError):
                layout.Tree(Path(temp))
        self.assertFalse(self.make().layer('ed').draft)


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
        # A cell value keeps its English name (DEC-0634).
        self.assertEqual(lines['A2']['filters'][0]['id'], 'Hallway')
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

    def test_a_new_literal_needs_our_own_spanish_and_takes_it(self) -> None:
        records = fx.source()
        records[1] = fx.script('scr', 'MessageBox "Hello there."', 'MessageBox "Wake up."')
        self.make(records=records)
        self.assertIn("Script:scr: text:literal: no Spanish of ours for 'Wake up.'", self.error())
        fx.write_store(self.tree, 'ed', [fx.header_own(records), fx.own(
            'Script', 'scr', literals={'text': {'Wake up.': '¡Despierta!'}})])
        text = self.by_id(self.generate())['scr']['text']
        self.assertIn('MessageBox "¡Despierta!"', text)
        self.assertIn('MessageBox "Hola."', text)  # the other literal is still core's

    def test_a_blank_literal_needs_no_spanish(self) -> None:
        # A Say line's " " subtitle: a blank Spanish is refused by the
        # batch apply, so asking for one left the line unbuilt (RUN-A454).
        records = fx.source()
        records[1] = fx.script('scr', 'MessageBox "Hello there."', 'MessageBox " "')
        self.make(records=records)
        self.assertIn('MessageBox " "', self.by_id(self.generate())['scr']['text'])

    def test_an_object_takes_the_mod_fields_and_the_parent_name(self) -> None:
        core = fx.core()
        core['02_Npc.json'] = [fx.npc('bob', 'Roberto')]
        self.make(core_files=core)
        bob = self.by_id(self.generate())['bob']
        self.assertEqual((bob['name'], bob['script']), ('Roberto', 'new'))

    def test_the_header_lists_the_parent_plugins_records_come_from_in_order(self) -> None:
        # The records list a parent plugin with no size; the pack writes it
        # (plan/261105-0615/D1).
        self.make()
        head = self.generate()[0]
        self.assertEqual(head['masters'], [[f'{fx.MASTER}.esm', 100],
                                           [f'{fx.PLUGIN_DIR}.esp', 0]])
        pack.fill(self.tree, 'ed', head)
        self.assertEqual(head['masters'], [[f'{fx.MASTER}.esm', 100],
                                           [f'{fx.PLUGIN_DIR}.esp', fx.CORE_SIZE]])
        self.assertEqual((head['author'], head['description'], head['num_objects']),
                         ('Ann' + generate.AUTHOR_SUFFIX, 'Un mod.', 8))

    def test_a_layer_author_replaces_the_mod_author_and_credit(self) -> None:
        self.make(author='Ann, traducido por Bo')
        self.assertEqual(self.generate()[0]['author'], 'Ann, traducido por Bo')

    def test_a_layer_author_must_be_a_nonempty_string(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            layout.write_layer(Path(temp), 'core', None, ['M'], [])
            layout.write_layer(Path(temp), 'a', 'core', [], [], mod='A.esp', author='')
            with self.assertRaises(layout.LayoutError):
                layout.Tree(Path(temp))

    def test_an_own_string_whose_english_moved_is_stale(self) -> None:
        records = fx.source()
        self.make(records=records, store=[fx.header_own(records), fx.own(
            'DialogueInfo', 'k2', {'text': 'Kept two, as an older pin read it.'},
            text='Dos.', _topic='kept')])
        self.assertIn('DialogueInfo:kept:k2: text: stale own string', self.error())

    def test_an_unsupported_class_stops_the_build(self) -> None:
        records = fx.source() + [fx.unsupported()]
        self.make(records=records)
        self.assertIn('Unknown:None: Unknown records are not supported', self.error())

    def test_land_is_copied_through_under_its_grid(self) -> None:
        land = fx.land((0, 0))
        self.make(records=fx.source() + [land])
        self.assertIn(land, self.generate())
        self.assertEqual(generate.mapped_key(Maps(self.tree, 'ed'), land, None),
                         ('Landscape', '0,0'))

    def test_a_session_reload_finds_its_shared_records_unchanged(self) -> None:
        # Intent: a record the plugin emits as the source has it is the
        # source's own object (generate.py#json_copy), so nothing that reads
        # the plugin's records may change it.
        # Why it exists: a batch session keeps the English source and the
        # parent's maps across reloads (batch.py#Session); a change made
        # through a shared record would reach every later batch's verdict.
        # Scenario: every kind the generator emits uncopied, and an INFO and
        # an object it copies; two loads, then each reader of the plugin.
        sound = {'type': 'SoundGen', 'flags': '', 'id': 'bob0001', 'sound_gen_type': 'Moan',
                 'creature': 'bob', 'sound': 'moan'}
        records = fx.source() + [fx.interior('Hall', ['rock']), fx.path_grid('Hall', (0, 0)),
                                 fx.land((0, 0)), sound]
        written = copy.deepcopy(records)
        self.make(records=records)
        session = batch.Session(self.tree, 'ed')
        first = session.state()
        assert session.english is not None and session.maps is not None
        self.assertEqual(session.english.records, written)
        shared = copy.deepcopy([[loaded.records for loaded in session.maps.parent_files],
                                [loaded.records for loaded in session.maps.english_files]])
        emitted = copy.deepcopy(first.made.records)
        session.loaded = None
        again = session.state()
        self.write_built(again.made.records)
        load_order.problems(self.tree, 'ed')
        mod_coverage.problems(self.tree, 'ed')
        linkmap.mod_spoken('ed', again.made.placed, [s.row() for s in again.made.strings],
                           session.maps)
        self.assertEqual(again.made.records, emitted)
        self.assertEqual(session.english.records, written)
        self.assertEqual([[loaded.records for loaded in session.maps.parent_files],
                          [loaded.records for loaded in session.maps.english_files]], shared)

    def test_a_new_journal_keeps_its_id_and_needs_no_topic_row(self) -> None:
        quest = dict(fx.topic('q_new'), dialogue_type='Journal')
        entry = fx.info('q1', '', 'I did it.')
        entry['data'] = dict(entry['data'], dialogue_type='Journal', disposition=10)
        records = fx.source() + [quest, entry]
        self.make(records=records)
        self.assertIn("DialogueInfo:q_new:q1: text: no Spanish of ours for 'I did it.'",
                      self.error())
        fx.write_store(self.tree, 'ed', [fx.header_own(records), fx.own(
            'DialogueInfo', 'q1', {'text': 'I did it.'}, text='Lo hice.', _topic='q_new')],
            topics={'q_new': 'Journal'})
        out = self.generate()
        self.assertIn(quest, out)
        self.assertEqual(self.by_id(out)['q1']['text'], 'Lo hice.')
        self.passes()

    def test_a_textless_record_the_parent_lacks_is_copied_through(self) -> None:
        sound = {'type': 'SoundGen', 'flags': '', 'id': 'bob0001', 'sound_gen_type': 'Moan',
                 'creature': 'bob', 'sound': 'moan'}
        rock = {'type': 'Static', 'flags': '', 'id': 'rock', 'mesh': 'r.nif'}
        self.make(records=fx.source() + [sound, rock])
        out = self.by_id(self.generate())
        self.assertEqual((out['bob0001'], out['rock']), (sound, rock))

    def test_a_new_object_with_a_name_needs_our_own_spanish(self) -> None:
        records = fx.source() + [fx.npc('ann', 'Ann')]
        self.make(records=records)
        self.assertIn("Npc:ann: name: no Spanish of ours for 'Ann'", self.error())
        fx.write_store(self.tree, 'ed', [fx.header_own(records),
                                         fx.own('Npc', 'ann', {'name': 'Ann'}, name='Ana')])
        self.assertEqual(self.by_id(self.generate())['ann']['name'], 'Ana')

    def test_a_topic_with_no_spanish_id_stops_the_build(self) -> None:
        records = fx.source() + [fx.topic('unknown'), fx.info('u1', '', '')]
        self.make(records=records)
        self.assertIn("topic 'unknown': neither the parent's topics.tsv nor the layer's "
                      '(topics.tsv) gives it a Spanish id; the owner names a new topic',
                      self.error())

    def test_a_hidden_topic_id_maps_and_an_own_record_the_source_lacks_fails(self) -> None:
        records = fx.source()
        records[2] = fx.script('new', 'AddTopic "rumors"')
        self.make(records=records, store=[fx.header_own(records),
                                          fx.own('Npc', 'ghost', {'name': 'Ghost'}, name='Fantasma')])
        self.assertIn('Npc.json record 1 (Npc ghost): name names no string of the source',
                      self.error())
        fx.write_store(self.tree, 'ed', [fx.header_own(records)])
        self.assertIn('AddTopic "rumores"', self.by_id(self.generate())['new']['text'])

class ImplicitTextTests(Fixture):
    """A string with no own Spanish takes the parent partner's while their
    English is equal; own Spanish is needed only where it differs."""

    def test_changed_english_without_own_spanish_is_refused(self) -> None:
        records = fx.source()
        records[5]['text'] = 'Rumor A, changed.'
        self.make(records=records)
        error = self.error()
        self.assertIn("DialogueInfo:rumors:a: text: no Spanish of ours for "
                      "'Rumor A, changed.'", error)
        self.assertIn("the parent partner's English is 'Rumor A.'", error)

    def test_our_own_spanish_overrides_the_parent(self) -> None:
        records = fx.source()
        self.make(records=records, store=[fx.header_own(records), fx.own(
            'DialogueInfo', 'k2', {'text': 'Kept two.'}, text='Dos, a nuestro modo.',
            _topic='kept')])
        self.assertEqual(self.by_id(self.generate())['k2']['text'], 'Dos, a nuestro modo.')

    def test_an_info_is_owned_under_the_parent_topic_and_id(self) -> None:
        records = fx.source()
        records[5]['text'] = 'Rumor A, changed.'
        self.make(records=records, store=[fx.header_own(records), fx.own(
            'DialogueInfo', 'A2', {'text': 'Rumor A, changed.'}, text='Rumor A, cambiado.',
            _topic='rumores')])
        self.assertEqual(self.by_id(self.generate())['A2']['text'], 'Rumor A, cambiado.')

    def test_an_empty_store_has_no_own_spanish(self) -> None:
        self.make(store=[])
        self.assertEqual(list(mod_store.read(self.tree, 'ed').owned()), [])
        self.assertIn("Header: description: no Spanish of ours for 'A mod.'", self.error())


class FormatOnlyTests(Fixture):
    """Plan D3: a format-only change takes core's Spanish once reviewed."""

    def records(self) -> list[Record]:
        records = fx.source()
        records[6]['text'] = 'Rumor  B'           # spaces and punctuation only
        return records

    def review(self, english: str, note: str = 'the period is only format') -> None:
        write(self.tree.place('ed', 'format-reviewed'),
              '# record\tfield\tenglish\tnote\n'
              f'DialogueInfo:rumores:b\ttext\t{mod_store.fingerprint(english)}\t{note}\n')

    def test_the_normalization(self) -> None:
        self.assertTrue(mod_store.format_only('Rumor B.', 'Rumor  B'))
        self.assertTrue(mod_store.format_only("I dont know", "I don't know."))
        self.assertTrue(mod_store.format_only('well-known', 'well known'))
        self.assertTrue(mod_store.format_only('Come Again', 'come again'))    # case aside
        self.assertFalse(mod_store.format_only('to heavy', 'too heavy'))
        self.assertFalse(mod_store.format_only('Same.', 'Same.'))

    def test_an_unreviewed_format_change_is_refused(self) -> None:
        self.make(records=self.records())
        self.assertIn('DialogueInfo:rumors:b: text:', self.error())
        self.assertIn('only in format, and the format-reviewed file does not list it',
                      self.error())

    def test_a_reviewed_format_change_takes_core(self) -> None:
        self.make(records=self.records())
        self.review('Rumor  B')
        self.assertEqual(self.by_id(self.generate())['b']['text'], 'Rumor B es.')

    def test_a_review_row_whose_english_changed_is_stale(self) -> None:
        self.make(records=self.records())
        self.review('Rumor B!')
        error = self.error()
        self.assertIn('format-reviewed.tsv:2: names no format-only string of the source', error)

    def test_a_literal_that_differs_only_in_format_pairs_with_cores_and_takes_review(self) -> None:
        """Why it exists: a literal paired only by its very English, so the
        mod's "Hello there" (core's "Hello there.") had no partner and asked
        for new Spanish instead of the format review."""
        records = fx.source()
        records[1] = fx.script('scr', 'MessageBox "Hello  there"', 'PlaceAtPC "thing" 1 1 1')
        self.make(records=records)
        error = self.error()
        self.assertIn("Script:scr: text:literal: no Spanish of ours for 'Hello  there'", error)
        self.assertIn("parent partner's 'Hello there.' only in format", error)
        write(self.tree.place('ed', 'format-reviewed'),
              '# record\tfield\tenglish\tnote\n'
              f'Script:scr\ttext:literal\t{mod_store.fingerprint("Hello  there")}\tonly format\n')
        self.assertIn('MessageBox "Hola."', self.by_id(self.generate())['scr']['text'])

    def test_bare_choice_words_of_one_version_pair_with_the_other_s_strings(self) -> None:
        self.assertEqual(generate.literal_pairs('Journal "q" 1\r\nChoice Yes 1 No 2',
                                                'Journal "q" 1\r\nChoice "Sí" 1 "No" 2'),
                         {'Yes': 'Sí', 'No': 'No'})
        for text in ('Choice "Give it\' 1 "Keep it" 2', '; Choice Yes 1', 'Choice 1 2',
                     'MessageBox Yes'):
            with self.subTest(text=text):
                self.assertEqual(quoted_choices(text), text)
        self.assertEqual(quoted_choices('Choice, Yes, 1 ; or No'), 'Choice, "Yes", 1 ; or No')

    def test_a_literal_pairs_by_format_only_with_one_parent_literal(self) -> None:
        found = {'Read Charter.': 'Leer los estatutos.', 'Yes.': 'Sí.', 'Yes!': '¡Sí!'}
        self.assertEqual(generate.parent_literal(found, 'Yes.'), ('Yes.', 'Sí.'))
        self.assertEqual(generate.parent_literal(found, 'Read Charter'),
                         ('Read Charter.', 'Leer los estatutos.'))
        for english in ('Yes', 'Read the Charter'):    # two partners, or none
            with self.subTest(english=english), self.assertRaises(generate.MapError) as raised:
                generate.parent_literal(found, english)
            self.assertEqual(raised.exception.reason, generate.NEW_STRING)

    def test_the_review_list_shows_both_englishes_and_core_spanish(self) -> None:
        from tools.mods import strings as mod_strings
        self.make(records=self.records(), draft=True)
        found = mod_strings.review_items(mod_strings.resolve(self.tree, 'ed'))
        self.assertEqual(len(found), 1)
        self.assertEqual((found[0]['core_en'], found[0]['english'], found[0]['core_es']),
                         ('Rumor B.', 'Rumor  B', 'Rumor B es.'))
        self.assertTrue(found[0]['keep_row'].startswith('DialogueInfo:rumores:b\ttext\t'))


class PinKeyTests(Fixture):
    """Plan G0: every source record has its own pin key."""

    def test_exteriors_key_by_grid_and_path_grids_by_their_cell(self) -> None:
        key = mod_source_lib.record_key
        self.assertEqual(key(fx.exterior('', (1, -2)), ''), 'Cell:1,-2')
        self.assertEqual(key(fx.exterior('Balmora', (-3, -2)), ''), 'Cell:-3,-2')
        self.assertEqual(key(fx.interior('Hall', []), ''), 'Cell:Hall')
        self.assertEqual(key(fx.path_grid('Hall', (0, 0)), ''), 'PathGrid:Hall')
        self.assertEqual(key(fx.path_grid('Sadrith Mora', (17, 4)), ''), 'PathGrid:17,4')
        found = mod_source_lib.fingerprints([fx.exterior('', (1, 2)), fx.exterior('', (2, 1))])
        self.assertEqual(set(found), {'Cell:1,2', 'Cell:2,1'})

    def test_a_duplicate_key_is_refused(self) -> None:
        self.make()
        records = fx.source() + [fx.exterior('', (1, 2)), fx.exterior('Here', (1, 2))]
        path = fx.write_source(self.tree, 'ed', records, pin=False)
        with self.assertRaises(mod_source_lib.SourceError) as raised:
            mod_source.problems(self.tree, 'ed')
        self.assertIn("two records share the key 'Cell:1,2'", str(raised.exception))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(mod_source.main(['--layer', 'ed']), 1)
        self.assertIn('mod-source: 1 problems', out.getvalue())
        with self.assertRaises(mod_source_lib.SourceError):
            mod_source_lib.repin(self.tree, 'ed', path, None, None, None)


class DraftTests(Fixture):
    """Plan D6: a draft layer emits what it can, reports the rest, gates
    nothing and is not released."""

    def records(self) -> list[Record]:
        """The fixture source with land (an unsupported kind) and a line
        the parent lacks (a new INFO)."""
        source = fx.source()
        return (source[:4] + [fx.unsupported()] + source[4:]
                + [fx.info('k3', 'k2', 'Kept three.')])

    def build(self) -> tuple[int, str]:
        err = io.StringIO()
        with patch.dict(os.environ, {'TES3CONV': 'cp'}), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            code = generate.build(self.tree, 'ed')
        return code, err.getvalue()

    def test_a_draft_build_emits_what_it_can_and_reports_the_rest(self) -> None:
        self.make(records=self.records(), draft=True)
        with patch.object(mod_source_lib, 'load', wraps=mod_source_lib.load) as load:
            self.assertEqual(self.build()[0], 0)
        load.assert_called_once()
        self.assertFalse((self.tree.out('ed') / fx.MOD).exists())  # the pack's to write
        built = generate.read_built(self.tree, 'ed')
        self.assertNotIn('Unknown', [r['type'] for r in built])
        ids = [r.get('id', r.get('name')) for r in built]
        self.assertNotIn('k3', ids)
        self.assertIn('k2', ids)
        self.assertEqual(built[0]['num_objects'], len(built) - 1)
        report = generate.refusal_report(self.tree, 'ed').read_text()
        self.assertIn('2 of 10.', report)
        self.assertIn('# kind not supported: Unknown\t1\n', report)
        # A new line is placed and waits only for its Spanish (plan G3).
        self.assertIn(f'# {generate.NEW_STRING}\t1\n', report)
        self.assertIn(f"\nDialogueInfo:kept:k3\t{generate.NEW_STRING}\ttext: no Spanish of "
                      "ours for 'Kept three.'", report)
        self.assertEqual(generate.read_refused(self.tree, 'ed'),
                         {'Unknown:None': 'kind not supported: Unknown',
                          'DialogueInfo:kept:k3': generate.NEW_STRING})
        placed = self.by_id(generate.read_placed(self.tree, 'ed'))
        self.assertEqual((placed['k2']['next_id'], placed['k3']['prev_id']), ('k3', 'k2'))
        self.assertEqual(placed['k3']['text'], '')

    def test_a_layer_that_is_not_a_draft_still_fails_on_a_refusal(self) -> None:
        self.make(records=self.records())
        code, err = self.build()
        self.assertEqual(code, 1)
        self.assertIn('generate: Unknown:None: Unknown records are not supported', err)
        self.assertIn('generate: nothing built', err)
        self.assertFalse(generate.refusal_report(self.tree, 'ed').exists())

    def test_the_checks_read_a_partial_plugin(self) -> None:
        self.make(records=self.records(), draft=True)
        self.build()
        self.assertEqual(sorted(mod_coverage.problems(self.tree, 'ed')[0]),
                         [f'refused DialogueInfo:kept:k3: {generate.NEW_STRING}',
                          'refused Unknown:None: kind not supported: Unknown'])
        self.assertEqual(load_order.problems(self.tree, 'ed')[0], [])
        self.assertEqual(check_esm_reverts.mod_findings('ed'), [])
        self.assertNotIn(('DialogueInfo', 'kept', 'k3'), layer_clash.emitted(self.tree, 'ed'))
        # A stale report is a problem: the checks read it.
        generate.refusal_report(self.tree, 'ed').write_text('# nothing refused\n')
        self.assertIn('the refusal report differs from what the generator refuses; '
                      'run the build', mod_coverage.problems(self.tree, 'ed')[0])

    def test_release_refuses_a_draft(self) -> None:
        self.make(records=self.records(), draft=True)
        self.build()
        out = io.StringIO()
        with layout.override(self.tree), contextlib.redirect_stdout(out):
            self.assertEqual(release.main(['ed'], checks=lambda _layer: self.fail('checked')), 1)
        self.assertIn('release: ed 0.0.0 refused: a draft', out.getvalue())
        self.assertFalse(self.tree.releases().exists())

    def run_checks(self, commands: dict[str, list[str]]) -> tuple[Any, Any]:
        for name, value in (('worktree_tree', None), ('fingerprint', {})):
            patcher = patch.object(runner, name, lambda *_a, v=value: v)
            patcher.start()
            self.addCleanup(patcher.stop)
        out = self.root / 'receipt'
        with contextlib.redirect_stdout(io.StringIO()) as printed:
            receipt = runner.execute(self.tree, 'core', out, commands)
            status = runner.inspect(self.tree, out, commands)
        self.printed = printed.getvalue()
        return receipt, status

    def command(self, text: str, code: int) -> list[str]:
        return [sys.executable, '-c', f'import sys; print({text!r}); sys.exit({code})']

    def test_a_draft_layers_checks_count_but_do_not_gate(self) -> None:
        self.make(draft=True)
        commands = {'ed:mod-coverage': self.command('mod-coverage: 3 problems, 0 own strings', 1)}
        receipt, status = self.run_checks(commands)
        row = receipt['checks'][0]
        self.assertEqual((row['status'], row['metrics'], row['draft']),
                         ('draft', {'problems': 3}, True))
        self.assertTrue(receipt['passed'])
        self.assertTrue(status['passed'])
        self.assertIn("ed:mod-coverage: draft {'problems': 3}", self.printed)

    def test_a_draft_check_that_crashes_or_a_failed_draft_build_fails(self) -> None:
        self.make(draft=True)
        for name, command in (('ed:mod-coverage', self.command('Traceback', 1)),
                              ('ed:build', self.command('generate: nothing built', 1))):
            with self.subTest(name=name):
                shutil.rmtree(self.root / 'receipt', ignore_errors=True)
                receipt, status = self.run_checks({name: command})
                self.assertEqual(receipt['checks'][0]['status'], 'failed')
                self.assertFalse(receipt['passed'])
                self.assertFalse(status['passed'])

    def test_a_program_that_fails_fails_a_drafts_check(self) -> None:
        # Intent: a draft's counts never gate, but a check whose program
        # read nothing has no count to give.
        self.make(draft=True)
        for module in (script_compile, merge_order, link_oracle):
            name = module.__name__.rpartition('.')[2]
            with self.subTest(name=name):
                shown = io.StringIO()
                with patch.object(module, 'check', side_effect=inspector.InspectError('bad file')), \
                        contextlib.redirect_stdout(shown), \
                        contextlib.redirect_stderr(io.StringIO()) as told:
                    code = module.main([name, '--layer', 'ed'])
                self.assertIn('bad file', told.getvalue())
                shutil.rmtree(self.root / 'receipt', ignore_errors=True)
                receipt, _status = self.run_checks(
                    {f'ed:{name.replace("_", "-")}': self.command(shown.getvalue(), code)})
                self.assertEqual(receipt['checks'][0]['status'], 'failed')
                self.assertFalse(receipt['passed'])

    def test_the_same_counts_fail_a_layer_that_is_not_a_draft(self) -> None:
        self.make()
        receipt, status = self.run_checks(
            {'ed:mod-coverage': self.command('mod-coverage: 3 problems, 0 own strings', 1)})
        self.assertEqual(receipt['checks'][0]['status'], 'failed')
        self.assertFalse(receipt['passed'])


class CollectorTests(unittest.TestCase):
    """TOOL-0683: a load pauses the cyclic collector and leaves it as it was."""

    def test_the_pause_restores_the_collector_s_state(self) -> None:
        import gc
        self.addCleanup(gc.enable)
        for enabled in (True, False):
            with self.subTest(enabled=enabled):
                (gc.enable if enabled else gc.disable)()
                with self.assertRaises(KeyError):
                    with generate.collector_paused():
                        self.assertFalse(gc.isenabled())
                        raise KeyError('a load that breaks off')
                self.assertEqual(gc.isenabled(), enabled)

    def test_the_build_loads_with_the_collector_paused(self) -> None:
        import gc
        seen: list[bool] = []

        def generated(layout: Any, layer: str) -> Any:
            seen.append(gc.isenabled())
            raise generate.GenerateError('stop here')
        with tempfile.TemporaryDirectory() as temp:
            tree = build(Path(temp), Declared('core', masters=['M'], plugins=[('core', 'M')]),
                         Declared('mod', parent='core', mod='Mod.esp'))
            with patch.object(generate, 'generate', generated), \
                    contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(generate.build(tree, 'mod'), 1)
        self.assertEqual(seen, [False])
        self.assertTrue(gc.isenabled())


class MergeTests(unittest.TestCase):
    """PO1: the engine's merge as tools/mods/merge.py models it."""

    def load(self, *files: tuple[str, list[str], list[Record]]) -> merge.State:
        return merge.load([merge.File(n, m, r) for n, m, r in files])

    def ids(self, state: merge.State, topic: str) -> list[str]:
        return [str(line.record['id']) for line in state.order(topic)]

    def test_plugin_file_takes_masters_from_the_first_header_and_keeps_body_order(self) -> None:
        body = [fx.topic('t'), fx.info('a', '', 'A')]
        for kind in ('Header', 'TES3'):
            with self.subTest(kind=kind):
                head = {'type': kind, 'masters': [['B.esm', 30], ['A.esm', 20]]}
                records = [head, body[0], {'type': 'Header', 'masters': []}, body[1]]
                self.assertEqual(merge.plugin_file('P.esp', records),
                                 merge.File('P.esp', ['B.esm', 'A.esm'], body))
        self.assertEqual(merge.plugin_file('P.esp', body), merge.File('P.esp', [], body))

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
        self.built = self.write_built()
        self.maps = Maps(self.tree, 'ed')

    def check(self, plugin: list[Record], before_core: bool = False) -> list[str]:
        keys = [(key, merge.deleted(r)) for r, d in generate.with_dialogue(fx.source())
                for key in generate.mapped_keys(self.maps, r, d)]
        by = {generate.emitted_key(r, d): r for r, d in generate.with_dialogue(self.built)}
        mine = merge.plugin_file(fx.MOD, plugin)
        files = ([*self.maps.english_files, mine, *self.maps.parent_files] if before_core
                 else [*self.maps.english_files, *self.maps.parent_files, mine])
        targets, problems = load_order.target_orders(self.maps, fx.source(), {})
        self.assertEqual(problems, [])
        return load_order.check(files, fx.MOD, keys, self.maps.erased_topics,
                                self.maps.parent_state, by, targets)

    def test_the_generated_plugin_after_core_passes(self) -> None:
        self.assertEqual(self.check(self.built), [])
        self.assertEqual(load_order.problems(self.tree, 'ed')[0], [])

    def test_a_world_record_the_build_changes_is_still_caught(self) -> None:
        # Intent: the records a check shares with the English source
        # (tools/mods/source.py#held) are only those the build holds alike.
        # Scenario: the build moves a reference, drops a path grid and
        # changes land; each check that reads the world names each one.
        grid = dict(fx.path_grid('Hall', (0, 0)), points=[{'x': 1}], connections=[0])
        records = fx.source() + [fx.interior('Hall', ['rock', 'tree']), grid, fx.land((0, 0))]
        fx.write_source(self.tree, 'ed', records)
        built = self.write_built()
        self.assertEqual(load_order.problems(self.tree, 'ed')[0], [])
        self.assertEqual(mod_coverage.problems(self.tree, 'ed')[0], [])
        with mod_source_lib.held():
            source = mod_source_lib.load(self.tree, 'ed').records
            again = generate.read_built(self.tree, 'ed')
        self.assertEqual(again, built)
        self.assertEqual([any(rec is theirs for theirs in source) for rec in again
                          if rec['type'] in mod_source_lib.WORLD_FIELDS], [True] * 3)
        moved = copy.deepcopy(built)
        cell = next(r for r in moved if r['type'] == 'Cell')
        cell['references'][1]['translation'][0] = 9.0
        sunk = copy.deepcopy(built)
        next(r for r in sunk if r['type'] == 'Landscape')['landscape_flags'] = 'HAS_WATER'
        bare = [r for r in built if r['type'] != 'PathGrid']
        for plugin, key in ((moved, 'Cell:int:hall'), (sunk, 'Landscape:0,0'),
                            (bare, 'PathGrid:int:hall')):
            write(generate.built_json(self.tree, 'ed'), json.dumps(plugin, indent=2))
            with self.subTest(key=key):
                with self.assertRaisesRegex(ValueError, key):
                    load_order.problems(self.tree, 'ed')
                self.assertTrue(any(key in line for line in
                                    mod_coverage.problems(self.tree, 'ed')[0]))
                with mod_source_lib.held():
                    found = check_esm_reverts.mod_findings('ed')
                self.assertEqual(bool(found), plugin is not bare)  # it reads what is there

    def test_a_path_grid_is_judged_as_the_engine_loads_it(self) -> None:
        """TOOL-0917. Intent: a grid the mod empties is meant to be gone, and
        a 0,0 grid is an interior's only when an interior has its name.
        Why it exists: Rebirth empties grids of cells it rebuilt and names
        the grid of the exterior 0,0 by its region, "Ashlands Region"; the
        check called each of them not live."""
        points = {'points': [{'location': [0, 0, 0]}], 'connections': [0]}
        records = fx.source() + [
            fx.exterior('', (0, 0)), dict(fx.path_grid('Ashlands Region', (0, 0)), **points),
            fx.path_grid('Hall', (0, 0)),
            dict(fx.path_grid('Hallway', (0, 0)), points=points['points'])]
        fx.write_source(self.tree, 'ed', records)
        self.write_built()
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


class DialogueOrderTests(Fixture):
    """Plan G3-G5: new, moved and deleted lines, topics renamed per master
    and new topics, each proven by `load-order` against the mod's English
    order mapped to the parent (tools/mods/topic_order.py)."""

    def test_a_moved_line_takes_its_new_place_under_the_parent_ids(self) -> None:
        records = fx.source()
        records[6]['prev_id'] = ''  # b moves before a, whose id core regenerated as A2
        self.make(records=records)
        built = self.passes()
        lines = self.by_id(built)
        self.assertEqual((lines['b']['prev_id'], lines['b']['next_id']), ('', 'A2'))
        self.assertEqual((lines['A2']['prev_id'], lines['A2']['next_id']), ('b', 'c'))
        self.assertEqual(self.order(built, 'rumores'), ['b', 'A2', 'c'])
        # A line out of its target place fails.
        lines['b']['prev_id'] = 'c'
        maps = Maps(self.tree, 'ed')
        found = load_order.check(
            maps.english_files + maps.parent_files + [merge.plugin_file(fx.MOD, built)],
            fx.MOD, [], set(), maps.parent_state, {},
            load_order.target_orders(maps, records, {})[0])
        self.assertEqual(len(found), 1, found)
        self.assertIn("the topic 'rumores' is not in its target order (the mod's English "
                      'order mapped to the parent)', found[0])

    def test_a_line_moves_though_core_stores_the_prev_id_the_mod_gives_it(self) -> None:
        # Regression: core's file gives c the prev_id A2 and then puts b
        # between them, so an INFO with that prev_id leaves c where it is.
        # Rebirth's patch moves a line of "work" so; the shipped plugin
        # writes each line twice and moves it, the build's proof did not.
        core = fx.core()
        core['04_Dialogue/0001_rumores.json'] = [
            fx.topic('rumores'), fx.info('A2', '', 'Rumor A es.', 'b'),
            fx.info('c', 'A2', 'Rumor C es.'), fx.info('b', 'A2', 'Rumor B es.', 'c')]
        # The mod leaves b, which stands in the way, to core.
        records = [fx.source()[0], fx.topic('rumors'), fx.info('c', 'a', 'Rumor C.', 'b')]
        self.make(records=records, core_files=core, store=[fx.header_own(records)])
        maps = Maps(self.tree, 'ed')
        self.assertEqual([line.record['id'] for line in maps.parent_order('rumores')[0]],
                         ['A2', 'b', 'c'])
        self.passes()
        live = dialogue.live_dialogue(self.tree, 'ed').records
        self.assertEqual([r['id'] for r in live if r['type'] == 'DialogueInfo'],
                         ['A2', 'c', 'b'])

    def test_a_new_line_goes_after_the_sex_twin_core_added(self) -> None:
        core = fx.core()
        core['04_Dialogue/0002_kept.json'] = [
            fx.topic('kept'), fx.info('k1', '', 'Uno.', 'k1F', filters=[fx.pc_sex(0)]),
            fx.info('k1F', 'k1', 'Una.', 'k2', filters=[fx.pc_sex(1)]),
            fx.info('k2', 'k1F', 'Dos.')]
        records = fx.source() + [fx.info('k3', 'k1', 'Kept three.')]
        self.make(records=records, core_files=core, store=[fx.header_own(records), fx.own(
            'DialogueInfo', 'k3', {'text': 'Kept three.'}, text='Tres.', _topic='kept')])
        built = self.passes()
        lines = self.by_id(built)
        self.assertEqual((lines['k3']['prev_id'], lines['k3']['next_id']), ('k1F', 'k2'))
        self.assertEqual((lines['k2']['prev_id'], lines['k3']['text']), ('k3', 'Tres.'))
        self.assertEqual(self.order(built, 'kept'), ['k1', 'k1F', 'k3', 'k2'])

    def test_a_draft_places_a_new_line_that_waits_for_its_spanish(self) -> None:
        records = fx.source() + [fx.info('k3', '', 'Kept three.')]
        self.make(records=records, draft=True)
        made = generate.Generator(self.tree, 'ed').run()
        self.assertNotIn('k3', self.by_id(made.records))
        placed = self.by_id(made.placed)
        self.assertEqual((placed['k3']['prev_id'], placed['k3']['next_id']), ('', 'k1'))
        self.assertEqual(self.order(made.placed, 'kept'), ['k3', 'k1', 'k2'])

    def test_a_deleted_line_deletes_the_parent_line_in_place(self) -> None:
        records = fx.source()
        records[6] = dict(records[6], flags='DELETED')
        self.make(records=records)
        built = self.passes()
        line = self.by_id(built)['b']
        self.assertEqual((line['flags'], line['prev_id'], line['next_id'], line['text']),
                         ('DELETED', 'A2', 'c', 'Rumor B es.'))
        self.assertEqual(self.order(built, 'rumores'), ['A2', 'c'])
        # A plugin that leaves the line live fails both checks.
        line['flags'] = ''
        self.write_built(built)
        self.assertIn(f'DialogueInfo:rumores:b is live from {fx.OVERLAY}; {fx.OVERLAY} deletes it',
                      load_order.problems(self.tree, 'ed')[0])
        self.assertIn('the plugin holds DialogueInfo:rumores:b live, which its source record '
                      'deletes', mod_coverage.record_problems(
                          Maps(self.tree, 'ed'), records, built))

    def test_a_deleted_topic_leaves_the_spanish_game_with_its_lines(self) -> None:
        # The DATA of a deleted DIAL may hold no type, so the record can
        # name the wrong one.
        for kind in ('Topic', 'Greeting'):
            with self.subTest(kind=kind):
                records = fx.source()[:4] + [dict(fx.topic('rumors', deleted=True),
                                                  dialogue_type=kind)]
                self.make(records=records)
                built = self.passes()
                self.assertEqual([(r['id'], r['flags']) for r in built
                                  if r['type'] in ('Dialogue', 'DialogueInfo')],
                                 [('rumores', 'DELETED')])
                self.assertEqual(self.order(built, 'rumores'), [])
                # A plugin that leaves the topic live fails both checks.
                built[-1]['flags'] = ''
                self.write_built(built)
                self.assertIn(f'Dialogue:rumores is live from {fx.OVERLAY}; {fx.OVERLAY} '
                              'deletes it', load_order.problems(self.tree, 'ed')[0])
                self.assertIn('the plugin holds Dialogue:rumores live, which its source record '
                              'deletes', mod_coverage.record_problems(
                                  Maps(self.tree, 'ed'), records, built))

    def test_a_deleted_topic_core_renames_per_master_leaves_no_half(self) -> None:
        records = fx.source()[:7] + [fx.topic('kept', deleted=True)]
        self.make(records=records, core_files=self.per_master())
        write(self.tree.place('core', 'topics'),
              '# master\tkind\ttopic_en\ttopic_es\tnote\n'
              f'{fx.MASTER}\tTopic\tkept\tguardado\t\n{fx.MASTER}\tTopic\tkept\tconservado\t\n'
              f'{fx.MASTER}\tTopic\trumors\trumores\t\n')
        built = self.passes()
        self.assertEqual([r['id'] for r in built if merge.deleted(r)], ['conservado', 'guardado'])
        for topic in ('conservado', 'guardado'):
            self.assertEqual(self.order(built, topic), [])

    def test_to_delete_a_topic_no_master_holds_changes_nothing(self) -> None:
        self.make(records=fx.source() + [fx.topic('nowhere', deleted=True)])
        built = self.passes()
        self.assertEqual(self.order(built, 'rumores'), ['A2', 'b', 'c'])
        self.assertEqual(self.order(built, 'kept'), ['k1', 'k2'])

    def test_a_line_after_a_deleted_topic_is_refused(self) -> None:
        records = fx.source()
        records[7] = fx.topic('kept', deleted=True)
        self.make(records=records)
        self.assertIn('it follows a DELETED dialogue', self.error())

    def test_a_marker_that_names_a_deleted_topic_is_reported(self) -> None:
        # Intent: a reader of the built game holds a deleted topic for gone
        # (tools/links/phrase_forms.py#mod_check).
        # Scenario: k2, which the mod changes, marks `rumores`, and the mod
        # deletes that topic; without the deletion the marker is good.
        core = fx.core()
        core['04_Dialogue/0002_kept.json'][-1]['text'] = 'Dos, @rumores#.'
        for deleted, kinds in ((False, []), (True, ['unmapped'])):
            with self.subTest(deleted=deleted):
                records = fx.source()[:4] + [fx.topic('rumors', deleted=deleted)] + fx.source()[7:]
                self.make(records=records, core_files=core)
                self.write_built()
                self.assertEqual([p.kind for p in phrase_forms.mod_check('ed', [])[0]], kinds)

    def per_master(self) -> dict[str, list[Record]]:
        """Core renames `kept` per master: k1 under `guardado`, k2 under
        `conservado`."""
        core = fx.core()
        # No Scout: no NPC answers both of kept's ids (k2 is a Scout's).
        core['02_Npc.json'] = [fx.npc('bob', 'Bob')]
        core['04_Dialogue/0002_kept.json'] = [fx.topic('kept', deleted=True)]
        core['04_Dialogue/0003_guardado.json'] = [fx.topic('guardado'),
                                                  fx.info('k1', '', 'Uno.')]
        core['04_Dialogue/0004_conservado.json'] = [fx.topic('conservado'),
                                                    fx.info('k2', '', 'Dos.')]
        return core

    def test_a_topic_core_renames_per_master_splits_by_the_line_s_master(self) -> None:
        records = fx.source()
        self.make(records=records, core_files=self.per_master())
        write(self.tree.place('core', 'topics'),
              '# master\tkind\ttopic_en\ttopic_es\tnote\n'
              f'{fx.MASTER}\tTopic\tkept\tguardado\t\n{fx.MASTER}\tTopic\tkept\tconservado\t\n'
              f'{fx.MASTER}\tTopic\trumors\trumores\t\n')
        built = self.passes()
        self.assertEqual([r['id'] for r in built if r['type'] == 'Dialogue'],
                         ['rumores', 'conservado', 'guardado'])
        line = self.by_id(built)['k2']
        self.assertEqual((line['prev_id'], line['text'], line['speaker_class']),
                         ('', 'Dos.', 'Scout'))
        self.assertEqual(self.order(built, 'conservado'), ['k2'])

    def test_two_english_topics_core_merges_keep_both_mods_changes(self) -> None:
        core = fx.core()
        core['04_Dialogue/0002_kept.json'] = [fx.topic('kept', deleted=True)]
        core['04_Dialogue/0001_rumores.json'] += [fx.info('k1', 'c', 'Uno.'),
                                                  fx.info('k2', 'k1', 'Dos.')]
        records = fx.source()[:7] + [fx.info('r4', 'c', 'Rumor four.'), fx.topic('kept'),
                                     fx.info('k3', 'k2', 'Kept three.')]
        self.make(records=records, core_files=core, store=[
            fx.header_own(records),
            fx.own('DialogueInfo', 'r4', {'text': 'Rumor four.'}, text='Cuatro.',
                   _topic='rumores'),
            fx.own('DialogueInfo', 'k3', {'text': 'Kept three.'}, text='Tres.',
                   _topic='rumores')])
        write(self.tree.place('core', 'topics'),
              '# master\tkind\ttopic_en\ttopic_es\tnote\n'
              f'{fx.MASTER}\tTopic\tkept\trumores\t\n{fx.MASTER}\tTopic\trumors\trumores\t\n')
        built = self.passes()
        # Each mod line follows its English line before it; a parent line of
        # the other English topic stays right after the line before it, so
        # r4 lands after the kept lines that followed c.
        self.assertEqual(self.order(built, 'rumores'), ['A2', 'b', 'c', 'k1', 'k2', 'r4', 'k3'])

    def test_a_line_of_a_topic_core_folds_within_a_master_takes_the_fold_s_id(self) -> None:
        # The master ships `kept` again as the typo `kpet`, as Morrowind
        # ships "pilgrimage" as "pligrimage"; core holds the lines once
        # under `guardado`, and `kept`'s row has no Spanish id of its own.
        core = fx.core()
        core['04_Dialogue/0002_kept.json'] = [fx.topic('kept', deleted=True)]
        core['04_Dialogue/0003_kpet.json'] = [fx.topic('kpet', deleted=True)]
        core['04_Dialogue/0004_guardado.json'] = [
            fx.topic('guardado'), fx.info('k1', '', 'Uno.', 'k2'), fx.info('k2', 'k1', 'Dos.')]
        records = fx.source() + [fx.info('k3', 'k2', 'Kept three.')]
        store = [fx.header_own(records), fx.own(
            'DialogueInfo', 'k3', {'text': 'Kept three.'}, text='Tres.', _topic='guardado')]

        def make(note: str, draft: bool = False) -> None:
            self.make(records=records, core_files=core, store=store, draft=draft)
            english = fx.english() + [fx.topic('kpet'), fx.info('k1', '', 'Kept one.', 'k2'),
                                      fx.info('k2', 'k1', 'Kept two.')]
            write(self.tree.english(fx.MASTER), json.dumps(english))
            write(self.tree.place('core', 'topics'),
                  '# master\tkind\ttopic_en\ttopic_es\tnote\n'
                  f'{fx.MASTER}\tTopic\tkept\t\t{note}\n'
                  f'{fx.MASTER}\tTopic\tkpet\tguardado\tDEV-CORE-6: the typo (DEC-0176)\n'
                  f'{fx.MASTER}\tTopic\trumors\trumores\t\n')

        # A plain note declares no fold: the line waits for a new topic's id.
        make('a second name of kpet', draft=True)
        made = generate.Generator(self.tree, 'ed').run()
        self.assertEqual({item.record: item.reason for item in made.refused}.get(
            'DialogueInfo:kept:k3'), 'new topic')
        make('DEV-CORE-6: the typo holds its lines (DEC-0176)')
        self.assertEqual(Maps(self.tree, 'ed').topics_of('kept'), ['guardado'])
        built = self.passes()
        self.assertEqual([r['id'] for r in built if r['type'] == 'Dialogue'],
                         ['rumores', 'guardado'])
        self.assertEqual(self.order(built, 'guardado'), ['k1', 'k2', 'k3'])
        self.assertEqual(self.by_id(built)['k3']['text'], 'Tres.')

    # The master ships k1 under `kept` and under its typo `kpet`, which
    # differ in one filter, as Morrowind ships "pilgrimage"; core holds the
    # `kept` copy alone, under `guardado`.
    def one_line_twice(self, topic: str, line: Record | None, held: Record | None = None,
                       gone: bool = False) -> None:
        core = fx.core()
        core['04_Dialogue/0002_kept.json'] = [fx.topic('kept', deleted=True)]
        core['04_Dialogue/0003_kpet.json'] = [fx.topic('kpet', deleted=True)]
        core['04_Dialogue/0004_guardado.json'] = [fx.topic('guardado'), held or fx.info(
            'k1', '', 'Uno.', filters=[fx.not_cell('Hall')])]
        records = [fx.source()[0], fx.topic(topic, deleted=gone)]
        records += [line] if line is not None else []
        self.make(records=records, core_files=core, store=[fx.header_own(records)])
        english = fx.english()
        english = english[:-3] + [
            fx.topic('kept'), fx.info('k1', '', 'Kept one.', filters=[fx.not_cell('Hall')]),
            fx.topic('kpet'), fx.info('k1', '', 'Kept one.')]
        write(self.tree.english(fx.MASTER), json.dumps(english))
        write(self.tree.place('core', 'topics'), '# master\tkind\ttopic_en\ttopic_es\tnote\n'
              f'{fx.MASTER}\tTopic\tkept\t\tDEV-CORE-6: the line (DEC-0176)\n'
              f'{fx.MASTER}\tTopic\tkpet\tguardado\tDEV-CORE-6: the typo (DEC-0176)\n'
              f'{fx.MASTER}\tTopic\trumors\trumores\t\n')

    def test_an_edit_of_the_copy_core_dropped_leaves_core_s_line_alone(self) -> None:
        # Regression: Rebirth's patch turns off the "pligrimage" copy, and
        # the build turned off the one Spanish line, so no one answered.
        for line in (fx.info('k1', '', 'Kept one.', speaker_id='dialog placeholder'),
                     fx.info('k1', '', 'Kept one.', flags='DELETED')):
            with self.subTest(flags=line['flags']):
                self.one_line_twice('kpet', line)
                built = self.passes()
                self.assertNotIn('k1', [r.get('id') for r in built])
                maps = Maps(self.tree, 'ed')
                state = merge.load(maps.english_files + maps.parent_files
                                   + [merge.plugin_file(fx.MOD, built)])
                [found] = state.order('guardado')
                self.assertEqual((found.record['text'], found.record['speaker_id']), ('Uno.', ''))
                self.assertEqual(maps.english_of('guardado', 'k1'), ('kept', 'k1'))

    def test_a_change_of_only_the_copy_core_holds_is_reported(self) -> None:
        # In English the other copy still answers; the Spanish has no other.
        self.one_line_twice('kept', fx.info('k1', '', 'Kept one.', speaker_id='bob'))
        self.assertIn("leaves the copy under 'kpet', which the Spanish game then lacks",
                      self.error())
        self.one_line_twice('kept', fx.info('k1', '', 'Kept one.', flags='DELETED'))
        self.assertIn("leaves the copy under 'kpet'", self.error())
        # New words for the same people change what the line says, no more.
        self.one_line_twice('kept', fx.info('k1', '', 'Kept one!',
                                            filters=[fx.not_cell('Hall')]))
        self.assertNotIn('leaves the copy', self.error())

    def test_a_deleted_topic_whose_partner_stays_is_reported(self) -> None:
        self.one_line_twice('kpet', None, gone=True)
        self.assertIn("the mod deletes the topic, and the parent holds 'kept' in the same "
                      'Spanish topic', self.error())

    def test_a_copy_core_s_line_does_not_name_is_refused(self) -> None:
        self.one_line_twice('kpet', fx.info('k1', '', 'Kept one.', speaker_id='bob'),
                            held=fx.info('k1', '', 'Uno.', speaker_id='ana'))
        self.assertIn('does not say whose copy it is', self.error())

    def new_topic(self) -> list[Record]:
        return fx.source() + [fx.topic('cursed'), fx.info('n1', '', 'The cursed ones.'),
                              fx.script('teach', 'AddTopic "cursed"')]

    def test_a_new_topic_waits_for_the_layer_s_row_then_takes_it(self) -> None:
        records = self.new_topic()
        store = [fx.header_own(records), fx.own(
            'DialogueInfo', 'n1', {'text': 'The cursed ones.'}, text='Los malditos.',
            _topic='maldito')]
        self.make(records=records, store=store, draft=True)
        made = generate.Generator(self.tree, 'ed').run()
        self.assertEqual({item.record: item.reason for item in made.refused
                          if item.record != 'Header'},
                         {'Dialogue:cursed': 'new topic', 'DialogueInfo:cursed:n1': 'new topic',
                          'Script:teach': 'new topic'})
        self.make(records=records, store=store)
        write(self.tree.place('ed', 'topics'), '# master\tkind\ttopic_en\ttopic_es\tnote\n'
              'Mod\tTopic\tcursed\tmaldito\t\n')
        built = self.passes()
        lines = self.by_id(built)
        self.assertEqual((lines['maldito']['type'], lines['n1']['text']),
                         ('Dialogue', 'Los malditos.'))
        self.assertIn('AddTopic "maldito"', lines['teach']['text'])
        self.assertEqual(self.order(built, 'maldito'), ['n1'])

    def test_a_layer_row_may_name_only_a_new_topic(self) -> None:
        self.make(records=self.new_topic())
        write(self.tree.place('ed', 'topics'), '# master\tkind\ttopic_en\ttopic_es\tnote\n'
              'Mod\tTopic\tcursed\tkept\t\nMod\tTopic\trumors\trumores2\t\n')
        error = self.error()
        self.assertIn("the topic 'rumors' is the parent's", error)
        self.assertIn("the Spanish id 'kept' of 'cursed' is already a topic of the parent",
                      error)
        self.assertIn("Dialogue:cursed: the layer names the new topic 'cursed' 'kept', which "
                      'the parent already carries', error)

    # The mod gives lines to `kept` and to `cursed`, a second English id of
    # the topic core holds as `kept`.
    FOLD_NOTE = 'DEV-ED-1: the mod mends the id'

    def folded(self, note: str = FOLD_NOTE, spanish: str = 'kept', first: bool = False,
               line: str = 'n1', draft: bool = False) -> None:
        records = fx.source()
        mine = [fx.topic('cursed'), fx.info(line, '', 'The cursed ones.', 'n2'),
                fx.info('n2', line, 'More of them.')]
        at = 1 if first else len(records)
        records = records[:at] + mine + records[at:] + [fx.script('teach', 'AddTopic "cursed"')]
        self.make(records=records, draft=draft, store=[
            fx.header_own(records),
            fx.own('DialogueInfo', line, {'text': 'The cursed ones.'}, text='Los malditos.',
                   _topic=spanish),
            fx.own('DialogueInfo', 'n2', {'text': 'More of them.'}, text='Más.',
                   _topic=spanish)])
        write(self.tree.place('ed', 'topics'), '# master\tkind\ttopic_en\ttopic_es\tnote\n'
              f'Mod\tTopic\tcursed\t{spanish}\t{note}\n')
        write(self.tree.place('ed', 'deviations'), '## DEV-ED-1. One topic (2026-12-23)\n'
              'Source: two.\nOurs: one.\nRecords: cursed.\nWhy: one id.\n')

    def test_a_declared_fold_puts_the_mod_s_topic_in_the_parent_s(self) -> None:
        for first in (False, True):
            with self.subTest(first=first):
                self.folded(first=first)
                built = self.passes()
                self.assertEqual([r['id'] for r in built if r['type'] == 'Dialogue'
                                  and r['id'] in ('kept', 'cursed')], ['kept'])
                # Core's lines, which the mod leaves on, would hide its
                # own if they came first.
                order = self.order(built, 'kept')
                self.assertEqual(order[:2], ['n1', 'n2'])
                self.assertEqual([rid for rid in order if rid in ('k1', 'k2')], ['k1', 'k2'])
                self.assertIn('AddTopic "kept"', self.by_id(built)['teach']['text'])

    def test_a_declared_fold_pairs_both_english_topics_with_the_spanish_one(self) -> None:
        self.folded()
        maps = Maps(self.tree, 'ed')
        self.assertEqual(linkmap.registry_pairs(linkmap.ancestry_registry(maps))['kept'],
                         {'kept', 'cursed'})
        self.assertIn('cursed', maps.es_to_en['kept'])

    def test_a_fold_needs_a_live_entry_of_its_own_layer(self) -> None:
        for note in ('', 'the mod mends the id', 'DEV-ED-2: no such entry',
                     'DEV-CORE-6: another layer\'s entry'):
            with self.subTest(note=note):
                self.folded(note)
                self.assertIn("the Spanish id 'kept' of 'cursed' is already a topic of the "
                              'parent', self.error())

    def test_a_fold_names_a_topic_of_the_parent_as_it_spells_it(self) -> None:
        self.folded(spanish='maldito')
        self.assertIn("'maldito' of 'cursed' is no topic of the parent", self.error())
        self.folded(spanish='Kept')
        self.assertIn("folds into the parent's 'kept'", self.error())

    def test_a_folded_line_may_not_take_the_id_of_the_parent_s_line(self) -> None:
        # Both would be one record of the Spanish topic.
        self.folded(line='k1', draft=True)
        made = generate.Generator(self.tree, 'ed').run()
        self.assertEqual({item.record: item.reason for item in made.refused}.get(
            'DialogueInfo:cursed:k1'), renames.FOLD_CLASH)


class SexSplitTests(Fixture):
    """Plan G6 and I4: a line core splits by player or speaker sex stays
    split, each half with the mod's logic, core's sex filter and its own
    text (tools/mods/generate.py#Generator.info)."""

    @staticmethod
    def core(speaker: bool = False) -> dict[str, list[Record]]:
        """Core splits `kept`'s k2 by player sex (a twin k2F), or with
        `speaker` by speaker sex (a Female copy k2c)."""
        core = fx.core()
        if speaker:
            male = fx.info('k2', 'k1', 'Dos.', 'k2c')
            male['data'] = dict(male['data'], speaker_sex='Male')
            copy_ = fx.info('k2c', 'k2', 'Dos, ella.')
            copy_['data'] = dict(copy_['data'], speaker_sex='Female')
            lines = [male, copy_]
        else:
            lines = [fx.info('k2', 'k1', 'Dos.', 'k2F', filters=[fx.pc_sex(0)]),
                     fx.info('k2F', 'k2', 'Dos, ella.', filters=[fx.pc_sex(1)])]
        core['04_Dialogue/0002_kept.json'] = [fx.topic('kept'), fx.info('k1', '', 'Uno.', 'k2'),
                                              *lines]
        return core

    def test_a_split_line_keeps_both_halves_with_the_mods_filters(self) -> None:
        records = fx.source()
        records[8]['filters'] = [fx.not_cell('Hallway', 0)]
        self.make(records=records, core_files=self.core())
        built = self.passes()
        lines = self.by_id(built)
        for rid, value, text in (('k2', 0, 'Dos.'), ('k2F', 1, 'Dos, ella.')):
            with self.subTest(rid=rid):
                line = lines[rid]
                self.assertEqual((line['text'], line['speaker_class']), (text, 'Scout'))
                self.assertEqual(line['filters'], [dict(fx.not_cell('Hallway', 0)),
                                                   fx.pc_sex(value)])
        self.assertEqual((lines['k2']['next_id'], lines['k2F']['prev_id']), ('k2F', 'k2'))
        self.assertEqual(self.order(built, 'kept'), ['k1', 'k2', 'k2F'])
        self.assertEqual(generate.mapped_keys(Maps(self.tree, 'ed'), records[8], records[7]),
                         [('DialogueInfo', 'kept', 'k2'), ('DialogueInfo', 'kept', 'k2f')])

    def test_a_speaker_sex_copy_takes_the_mods_logic_and_its_sex(self) -> None:
        self.make(core_files=self.core(speaker=True))
        lines = self.by_id(self.passes())
        self.assertEqual([(lines[r]['text'], lines[r]['data']['speaker_sex'],
                           lines[r]['speaker_class']) for r in ('k2', 'k2c')],
                         [('Dos.', 'Male', 'Scout'), ('Dos, ella.', 'Female', 'Scout')])
        self.assertEqual(lines['k2c']['prev_id'], 'k2')

    def test_esm_reverts_holds_each_half_to_the_parents_speaker_sex(self) -> None:
        self.make(core_files=self.core(speaker=True))
        built = self.passes()
        swapped = copy.deepcopy(built)
        for rec in swapped:
            if rec.get('id') in ('k2', 'k2c'):
                sex = rec['data']['speaker_sex']
                rec['data']['speaker_sex'] = 'Female' if sex == 'Male' else 'Male'
        write(generate.built_json(self.tree, 'ed'), json.dumps(swapped, indent=2))
        with mod_source_lib.held():
            found = check_esm_reverts.mod_findings('ed')
        self.assertEqual(sorted((f.id, f.field, f.ours, f.master) for f in found),
                         [('k2', '.data.speaker_sex', '"Female"', '"Male"'),
                          ('k2c', '.data.speaker_sex', '"Male"', '"Female"')])

    def test_two_english_lines_that_differ_only_in_sex_are_no_split(self) -> None:
        english = fx.english()
        female = fx.info('k3', 'k2', 'Kept two.')
        female['data'] = dict(female['data'], speaker_sex='Female')
        english.append(female)
        english[-2]['data'] = dict(english[-2]['data'], speaker_sex='Male')
        core = fx.core()
        core['04_Dialogue/0002_kept.json'] += [dict(female, text='Dos.')]
        core['04_Dialogue/0002_kept.json'][2]['data'] = dict(english[-2]['data'])
        records = fx.source()
        records[8]['data'] = dict(records[8]['data'], speaker_sex='Male')
        self.make(records=records, core_files=core)
        write(self.tree.english(fx.MASTER), json.dumps(english))
        self.assertEqual(Maps(self.tree, 'ed').copies('kept', 'k2'), [])
        self.assertNotIn('k3', self.by_id(self.passes()))

    def test_a_moved_split_line_carries_its_twin(self) -> None:
        records = fx.source()
        records[8]['prev_id'] = ''  # k2 moves before k1
        self.make(records=records, core_files=self.core())
        built = self.passes()
        self.assertEqual(self.order(built, 'kept'), ['k2', 'k2F', 'k1'])
        lines = [r for r in built if str(r.get('id')).startswith('k2')]
        # The engine moves only a line whose prev_id changed, so the twin
        # takes the male line's and comes first (Generator.carry).
        self.assertEqual([(r['id'], r['prev_id']) for r in lines], [('k2F', ''), ('k2', '')])

    def test_a_changed_english_waits_for_both_halves_own_text(self) -> None:
        records = fx.source()
        records[8]['text'] = 'Kept two, fixed.'
        self.make(records=records, core_files=self.core(), draft=True)
        made = generate.Generator(self.tree, 'ed').run()
        self.assertEqual([(r.record, r.reason) for r in made.refused if r.record != 'Header'],
                         [('DialogueInfo:kept:k2', generate.CHANGED_STRING)])
        self.assertEqual([(s.where.id, s.where.twin_of, s.status) for s in made.strings
                          if s.where.type == 'DialogueInfo' and s.where.topic == 'kept'],
                         [('k2', '', generate.CHANGED_STRING),
                          ('k2F', 'k2', generate.CHANGED_STRING)])
        self.assertFalse({'k2', 'k2F'} & set(self.by_id(made.records)))
        self.assertEqual(self.order(made.placed, 'kept'), ['k1', 'k2', 'k2F'])
        male = fx.own('DialogueInfo', 'k2', {'text': 'Kept two, fixed.'}, text='Dos, arreglado.',
                      _topic='kept')
        twin = fx.own('DialogueInfo', 'k2F', {'text': 'Kept two, fixed.'},
                      text='Dos, arreglada.', _topic='kept')
        # One half's Spanish alone refuses the other, even where it could
        # take core's: here the English is core's again.
        records[8]['text'] = 'Kept two.'
        fx.write_source(self.tree, 'ed', records)
        fx.write_store(self.tree, 'ed', [fx.header_own(records), dict(
            twin, _english={'text': mod_store.fingerprint('Kept two.')})])
        made = generate.Generator(self.tree, 'ed').run()
        self.assertEqual([r.reason for r in made.refused], [generate.HALF_OWNED])
        records[8]['text'] = 'Kept two, fixed.'
        fx.write_source(self.tree, 'ed', records)
        fx.write_store(self.tree, 'ed', [fx.header_own(records), male, twin])
        self.make(records=records, core_files=self.core(), store=[fx.header_own(records), male,
                                                                  twin])
        lines = self.by_id(self.passes())
        self.assertEqual((lines['k2']['text'], lines['k2F']['text']),
                         ('Dos, arreglado.', 'Dos, arreglada.'))

    def test_a_deleted_split_line_deletes_both_halves(self) -> None:
        records = fx.source()
        records[8] = dict(records[8], flags='DELETED')
        self.make(records=records, core_files=self.core())
        built = self.passes()
        lines = self.by_id(built)
        self.assertEqual([(lines[r]['flags'], lines[r]['prev_id'], lines[r]['text'])
                          for r in ('k2', 'k2F')],
                         [('DELETED', 'k1', 'Dos.'), ('DELETED', 'k2', 'Dos, ella.')])
        self.assertEqual(self.order(built, 'kept'), ['k1'])

    def test_a_split_line_whose_filters_fill_every_slot_is_refused(self) -> None:
        records = fx.source()
        records[8]['filters'] = [dict(fx.pc_sex(0, n), function='PcLevel', comparison='Greater')
                                 for n in range(6)]
        self.make(records=records, core_files=self.core(), draft=True)
        made = generate.Generator(self.tree, 'ed').run()
        refused = [r for r in made.refused if r.record != 'Header']
        self.assertEqual([(r.record, r.reason) for r in refused],
                         [('DialogueInfo:kept:k2', generate.SPLIT_FULL)])
        self.assertIn('fill all 6 slots, so PcSex has none (0: Function PcLevel Greater 0; ',
                      refused[0].detail)
        self.assertFalse({'k2', 'k2F'} & set(self.by_id(made.placed)))


class OverrideTests(Fixture):
    """A layer's declared changes to the mod's logic (tools/mods/overrides.py),
    each naming a live entry of its DEVIATIONS.md."""

    ENTRY = ('## DEV-ED-1. A declared change (2026-10-24)\nSource: a.\nOurs: b.\n'
             'Records: k2.\nWhy: c.\n')
    SIX = [dict(fx.pc_sex(0, n), function='PcLevel', comparison='Greater') for n in range(6)]

    def declare(self, change: str, filters: list[Record] | None, note: str = 'DEV-ED-1: a test row',
                record: str = 'DialogueInfo:kept:k2') -> None:
        write(self.tree.place('ed', 'deviations'), '# Deviations\n\n' + self.ENTRY)
        digest = overrides.filters_fingerprint(filters)
        write(self.tree.place('ed', 'overrides'), '# ' + '\t'.join(overrides.COLUMNS) + '\n'
              + '\t'.join((record, change, digest, note)) + '\n')

    def test_a_dropped_slot_frees_it_for_the_split(self) -> None:
        records = fx.source()
        records[8]['filters'] = copy.deepcopy(self.SIX)
        self.make(records=records, core_files=SexSplitTests.core())
        self.declare('drop-filter 5', self.SIX)
        lines = self.by_id(self.passes())
        for rid, value in (('k2', 0), ('k2F', 1)):
            with self.subTest(rid=rid):
                self.assertEqual(lines[rid]['filters'], self.SIX[:5] + [fx.pc_sex(value)])

    def test_a_row_refuses_when_the_mods_filters_change(self) -> None:
        records = fx.source()
        records[8]['filters'] = copy.deepcopy(self.SIX)
        self.make(records=records, core_files=SexSplitTests.core())
        self.declare('drop-filter 5', self.SIX[:5])
        self.assertIn('check DEV-ED-1 again', self.error())

    def test_a_row_needs_a_live_entry_a_filled_slot_and_a_record(self) -> None:
        records = fx.source()
        records[8]['filters'] = copy.deepcopy(self.SIX[:4])
        self.make(records=records, core_files=SexSplitTests.core())
        for kwargs, wanted in (({'note': 'DEV-ED-2: a reason'}, 'DEV-ED-2 is no live entry'),
                               ({'note': 'see DEV-ED-1'}, 'must be `<DEV id>: <why>`'),
                               ({'note': 'DEV-ED-1'}, 'must be `<DEV id>: <why>`'),
                               ({}, 'no filter in slot 5'),
                               ({'record': 'DialogueInfo:kept:k9'}, 'names no record')):
            with self.subTest(kwargs=kwargs):
                self.declare('drop-filter 5', self.SIX[:4], **kwargs)
                self.assertIn(wanted, self.error())

    def test_an_unsplit_line_is_one_line_with_our_text_and_its_twin_deleted(self) -> None:
        records = fx.source()
        records[8]['filters'] = copy.deepcopy(self.SIX)
        self.make(records=records, core_files=SexSplitTests.core(), draft=True)
        self.declare('unsplit', self.SIX)
        made = generate.Generator(self.tree, 'ed').run()
        self.assertEqual([(r.record, r.reason) for r in made.refused if r.record != 'Header'],
                         [('DialogueInfo:kept:k2', generate.UNSPLIT_STRING)])
        self.assertEqual([(s.where.id, s.status) for s in made.strings
                          if s.where.topic == 'kept'], [('k2', generate.UNSPLIT_STRING)])
        whole = fx.own('DialogueInfo', 'k2', {'text': 'Kept two.'}, text='Dos, para todos.',
                       _topic='kept')
        self.make(records=records, core_files=SexSplitTests.core(),
                  store=[fx.header_own(records), whole])
        self.declare('unsplit', self.SIX)
        write(self.tree.place('core', 'player-sex-pairs'), '\n'.join(
            player_sex.HEAD + [f'{fx.PLUGIN_DIR}\tk2\t\tm\tf\taccepted\tSplit for "ella".'])
            + '\n')
        built = self.passes()
        lines = self.by_id(built)
        self.assertEqual((lines['k2']['text'], lines['k2']['filters']),
                         ('Dos, para todos.', self.SIX))
        self.assertEqual(lines['k2F']['flags'], 'DELETED')
        self.assertEqual(self.order(built, 'kept'), ['k1', 'k2'])
        table, index = player_sex.mod_pairs('ed')
        self.assertEqual(table.rows, [])
        self.assertEqual(player_sex.mod_unsplit('ed', index), [])
        # Text that one half of core's split says and the other does not
        # still genders the player.
        lines['k2']['text'] = 'Dos, ella.'
        self.write_built(built)
        table, index = player_sex.mod_pairs('ed')
        self.assertEqual([p.detail for p in player_sex.mod_unsplit('ed', index)],
                         ["it says 'Dos ella', which one half of the parent's split says and "
                          'the other does not'])

    def full_slots_line(self, text: str) -> list[Record]:
        """The unsplit k2 with six filters in slots 0 to 5, voiced, saying
        `text`; core's clip on its path says `text` too, and the layer's
        `full-slots` verdict is current. Returns the built plugin."""
        records = fx.source()
        records[8]['filters'] = copy.deepcopy(self.SIX)
        whole = fx.own('DialogueInfo', 'k2', {'text': 'Kept two.'}, text='Dos, para todos.',
                       _topic='kept')
        self.make(records=records, core_files=SexSplitTests.core(),
                  store=[fx.header_own(records), whole])
        self.declare('unsplit', self.SIX)
        write(self.tree.place('core', 'player-sex-pairs'), '\n'.join(
            player_sex.HEAD + [f'{fx.PLUGIN_DIR}\tk2\t\tm\tf\taccepted\tSplit for "ella".'])
            + '\n')
        built = self.passes()
        line = self.by_id(built)['k2']
        line['text'], line['sound_path'] = text, 'Vo\\x\\k2.mp3'
        self.write_built(built)
        self.clip(text)
        write(self.tree.place('ed', 'player-sex-reviewed'), '\n'.join(
            review.HEAD + ['\t'.join((fx.MOD, 'k2', 'kept', 'Topic',
                                      review.review_hash(text, [], 'Topic'), review.FULL_SLOTS,
                                      'editor', '', '', 'DEC-0390(4)'))]) + '\n')
        return built

    def clip(self, text: str | None) -> None:
        """Core's published clip on k2's path saying `text`, or none."""
        write(self.tree.place('core', 'voice-provenance'),
              json.dumps({} if text is None else {'x/k2.mp3': {'text': text}}))

    def full_slots_problems(self) -> list[str]:
        found = scan.scan('ed', set())
        if not found.full_slots:
            self.assertEqual(found.classes[scan.FULL_SLOTS], 1)
        return found.full_slots

    def test_a_full_slots_verdict_holds_only_on_full_slots_and_a_clip_that_says_it(
            self) -> None:
        """PO12 of docs/plans/impl/261104-1048-pfp-clip-partners.md: slot
        indices count, not filters, and the verdict is checked before a
        PcSex line is passed by, so a slot that frees fails it again."""
        built = self.full_slots_line('Dos, ella.')
        self.assertEqual(self.full_slots_problems(), [])
        line = self.by_id(built)['k2']
        where = f'{fx.MOD}|k2|kept: '
        for filters, why in (
                (self.SIX[:5] + [dict(self.SIX[5], index=4)],
                 'filter slot 5 is free, so the line can be split'),
                (self.SIX[:5], 'filter slot 5 is free, so the line can be split'),
                (self.SIX[:5] + [fx.pc_sex(0)], 'it tests PcSex')):
            with self.subTest(why=why, filters=len(filters)):
                line['filters'] = filters
                self.write_built(built)
                self.assertEqual(self.full_slots_problems(), [where + why])
        line['filters'] = self.SIX
        self.write_built(built)
        self.clip(None)
        self.assertEqual(self.full_slots_problems(),
                         [where + f"no published clip on {line['sound_path']!r}"])
        self.clip('Dos, para todos.')
        self.assertEqual(self.full_slots_problems(), [where + "its clip says 'Dos, para todos.'"])

    def test_the_full_slots_tool_refuses_a_line_the_verdict_does_not_hold_for(self) -> None:
        self.full_slots_line('Dos, ella.')
        # The build written by hand is the current one (player_sex_review.current_build).
        current = patch('tools.voice.rebuild.stale', return_value=[])
        current.start()
        self.addCleanup(current.stop)
        self.clip(None)
        with contextlib.redirect_stderr(io.StringIO()) as err, \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(review.main(['full-slots', '--ids', 'k2@kept', '--source', 'editor',
                                          '--note', 'DEC-0390(4)', '--layer', 'ed']), 1)
        self.assertIn('no published clip', err.getvalue())
        self.clip('Dos, ella.')
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(review.main(['full-slots', '--ids', 'k2@kept', '--source', 'editor',
                                          '--note', 'DEC-0390(4)', '--layer', 'ed']), 0)
        rows = review.read(str(self.tree.place('ed', 'player-sex-reviewed'))).rows
        self.assertEqual([(r.id, r.verdict, r.note) for r in rows],
                         [('k2', review.FULL_SLOTS, 'DEC-0390(4)')])

    def test_a_valid_full_slots_verdict_excuses_words_that_tell_the_halves_apart(
            self) -> None:
        """PO12: `mod_unsplit` fails "ella" in a line kept whole, unless a
        current full-slots verdict holds for it."""
        self.full_slots_line('Dos, ella.')
        _table, index = player_sex.mod_pairs('ed')
        self.assertEqual(player_sex.mod_unsplit('ed', index), [])
        failing = ["it says 'Dos ella', which one half of the parent's split says and the "
                   'other does not']
        self.clip(None)
        self.assertEqual([p.detail for p in player_sex.mod_unsplit('ed', index)], failing)
        self.clip('Dos, ella.')
        write(self.tree.place('ed', 'player-sex-reviewed'), '\n'.join(review.HEAD) + '\n')
        self.assertEqual([p.detail for p in player_sex.mod_unsplit('ed', index)], failing)

    def test_unsplit_refuses_a_line_the_parent_does_not_split(self) -> None:
        self.make()
        self.declare('unsplit', [])
        self.assertIn('the parent does not split', self.error())

    def test_a_split_row_splits_a_line_the_parent_does_not(self) -> None:
        """Regression (the PfP "Master?" line): a line core never split
        could not be split, so she heard "¿Amo?". The twin waits for our
        text, then both halves follow core's shape and pass every gate."""
        records = fx.source()
        self.make(records=records, draft=True)
        self.declare('split', None)
        made = generate.Generator(self.tree, 'ed').run()
        self.assertEqual([(s.where.id, s.where.twin_of, s.status) for s in made.strings
                          if s.where.topic == 'kept'],
                         [('k2', '', generate.CORE), ('k2F', 'k2', generate.NEW_STRING)])
        self.assertEqual(self.order(made.placed, 'kept'), ['k1', 'k2', 'k2F'])
        male = fx.own('DialogueInfo', 'k2', {'text': 'Kept two.'}, text='Dos, viajero.',
                      _topic='kept')
        twin = fx.own('DialogueInfo', 'k2F', {'text': 'Kept two.'}, text='Dos, viajera.',
                      _topic='kept')
        # Our twin alone refuses core's male text: the halves move together.
        self.make(records=records, draft=True, store=[fx.header_own(records), twin])
        self.declare('split', None)
        made = generate.Generator(self.tree, 'ed').run()
        self.assertEqual([r.reason for r in made.refused if r.record != 'Header'],
                         [generate.HALF_OWNED])
        self.make(records=records, store=[fx.header_own(records), male, twin])
        self.declare('split', None)
        built = self.passes()
        lines = self.by_id(built)
        self.assertEqual([(lines[r]['text'], lines[r]['filters']) for r in ('k2', 'k2F')],
                         [('Dos, viajero.', [fx.pc_sex(0)]), ('Dos, viajera.', [fx.pc_sex(1)])])
        self.assertEqual((lines['k2']['next_id'], lines['k2F']['prev_id']), ('k2F', 'k2'))
        self.assertEqual(self.order(built, 'kept'), ['k1', 'k2', 'k2F'])
        self.assertEqual(generate.mapped_keys(Maps(self.tree, 'ed'), records[8], records[7]),
                         [('DialogueInfo', 'kept', 'k2'), ('DialogueInfo', 'kept', 'k2f')])
        table, index = player_sex.mod_pairs('ed')
        self.assertEqual([(row.male_id, row.state) for row in table.rows], [('k2', 'accepted')])
        self.assertEqual(player_sex.check(table, index), [])
        tally: collections.Counter[str] = collections.Counter()
        self.assertEqual(check_esm_reverts.mod_findings('ed', tally), [])
        self.assertEqual((tally['override DEV-ED-1'], tally['sex-split']), (1, 0))
        # A twin that says what its male line says fails as core's would.
        lines['k2F']['text'] = 'Dos, viajero.'
        self.write_built(built)
        table, index = player_sex.mod_pairs('ed')
        self.assertEqual([p.kind for p in player_sex.check(table, index)], ['identical'])

    def test_unsplit_deletes_a_split_row_and_its_twin(self) -> None:
        """Regression: `player_sex unsplit` refused a mod layer, though
        `just run finish` names it as the step that undoes a run's pairs.
        A run's list names a line once per item of it."""
        records = fx.source()
        male = fx.own('DialogueInfo', 'k2', {'text': 'Kept two.'}, text='Dos, viajero.',
                      _topic='kept')
        twin = fx.own('DialogueInfo', 'k2F', {'text': 'Kept two.'}, text='Dos, viajera.',
                      _topic='kept')
        self.make(records=records, store=[fx.header_own(records), male, twin])
        self.declare('split', None)
        listed = write(self.root / 'unsplit.txt', 'k2F@kept\nk2F@kept\nK2F@Kept\n')
        place = self.tree.place('ed', 'overrides')
        before = (place.read_text(encoding='utf-8'), self.store_ids())
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            # An id the layer splits nothing under refuses the whole list.
            self.assertEqual(player_sex.main(['unsplit', '--layer', 'ed', 'k1', 'k2F']), 1)
            self.assertEqual((place.read_text(encoding='utf-8'), self.store_ids()), before)
            self.assertEqual(player_sex.main(['unsplit', '--layer', 'ed', '--dry-run',
                                              '--ids-file', str(listed)]), 0)
            self.assertEqual((place.read_text(encoding='utf-8'), self.store_ids()), before)
            self.assertEqual(player_sex.main(['unsplit', '--layer', 'ed',
                                              '--ids-file', str(listed)]), 0)
        self.assertIn('k1: names no line ed splits itself', out.getvalue())
        self.assertIn('player-sex: 1 splits undone', out.getvalue())
        self.assertFalse(overrides.read(self.tree, 'ed'))
        self.assertTrue(place.read_text(encoding='utf-8').startswith('# record\t'))
        self.assertEqual(self.store_ids(), ['k2'])
        lines = self.by_id(self.passes())
        self.assertNotIn('k2F', lines)
        self.assertEqual((lines['k2']['text'], lines['k2']['filters']), ('Dos, viajero.', []))
        table, _index = player_sex.mod_pairs('ed')
        self.assertEqual(table.rows, [])

    def store_ids(self) -> list[str]:
        """The ids of the INFOs in ed's store."""
        return [str(rec['id']) for _path, _topic, rec in mod_store.read(self.tree, 'ed').records
                if rec['type'] == 'DialogueInfo']

    def test_split_refuses_a_line_the_parent_splits(self) -> None:
        self.make(core_files=SexSplitTests.core())
        self.declare('split', None)
        self.assertIn('the parent splits the line by sex already', self.error())

    def test_an_own_split_twin_plays_a_feminine_clip_the_parent_publishes(self) -> None:
        """Regression (TD's Hello on Hlo_KF101): the twin of a split row
        played its male line's clip, so a woman heard the masculine though
        core publishes the feminine on that path plus F. Core splits k1 on
        X1 (twin on X1F); the mod's new n2 plays X1 and is split by a row."""
        clip, twin_clip = 'Vo\\a\\m\\X1.mp3', 'Vo\\a\\m\\X1F.mp3'
        core = fx.core()
        core['04_Dialogue/0002_kept.json'] = [
            fx.topic('kept'),
            fx.info('k1', '', 'Uno.', 'k1F', sound_path=clip, filters=[fx.pc_sex(0)]),
            fx.info('k1F', 'k1', 'Una.', 'k2', sound_path=twin_clip, filters=[fx.pc_sex(1)]),
            fx.info('k2', 'k1F', 'Dos.')]
        records = fx.source() + [fx.info('n2', 'k2', 'Kept new.', sound_path=clip)]

        def publish(*names: str, layer: str = 'core') -> None:
            for name in names:
                found = self.tree.place(layer, 'audio') / 'a/m' / name
                found.parent.mkdir(parents=True, exist_ok=True)
                found.write_bytes(b'mp3')

        self.make(records=records, core_files=core, store=[fx.header_own(records)])
        self.declare('split', None, record='DialogueInfo:kept:n2')
        publish('X1.mp3', 'X1F.mp3')
        lines = self.by_id(self.passes())
        # Each half says what its clip says: k1's and its twin's Spanish.
        self.assertEqual([(lines[r]['sound_path'], lines[r]['text']) for r in ('n2', 'n2F')],
                         [(clip, 'Uno.'), (twin_clip, 'Una.')])
        # With no feminine clip, the twin stays on X1 and waits for our text;
        # with one of the layer's own, it plays that and still waits.
        for own, path in ((False, clip), (True, twin_clip)):
            with self.subTest(own=own):
                shutil.rmtree(self.root)
                self.make(records=records, core_files=core, store=[fx.header_own(records)],
                          draft=True)
                self.declare('split', None, record='DialogueInfo:kept:n2')
                publish('X1.mp3')
                if own:
                    publish('X1F.mp3', layer='ed')
                made = generate.Generator(self.tree, 'ed').run()
                self.assertEqual([(s.where.id, s.status) for s in made.strings
                                  if s.where.topic == 'kept' and s.where.id != 'k2'],
                                 [('n2', generate.VOICED), ('n2F', generate.NEW_STRING)])
                self.assertEqual(self.by_id(made.placed)['n2F']['sound_path'], path)

    # The mod's script `new` with two Says; an empty subtitle needs no Spanish.
    SAYS = ('short y', 'Say "Vo\\x\\a.mp3" ""', 'Say "Vo\\x\\old.mp3" ""')

    def declare_say(self, change: str, sound: str, record: str = 'Script:new') -> None:
        """One `say-sound` row written against the mod's Say playing `sound`."""
        write(self.tree.place('ed', 'deviations'), '# Deviations\n\n' + self.ENTRY)
        write(self.tree.place('ed', 'overrides'), '# ' + '\t'.join(overrides.COLUMNS) + '\n'
              + '\t'.join((record, change, overrides.sound_fingerprint(sound),
                           'DEV-ED-1: a test row')) + '\n')

    def say_source(self) -> list[Record]:
        records = fx.source()
        records[2] = fx.script('new', *self.SAYS)
        return records

    def test_a_say_sound_row_plays_another_file_and_passes_esm_reverts(self) -> None:
        self.make(records=self.say_source())
        self.declare_say('say-sound 2 Vo\\x\\new.mp3', 'Vo\\x\\old.mp3')
        built = self.passes()
        self.assertEqual(self.by_id(built)['new']['text'].split('\r\n')[2:4],
                         ['Say "Vo\\x\\a.mp3" ""', 'Say "Vo\\x\\new.mp3" ""'])
        tally: collections.Counter[str] = collections.Counter()
        self.assertEqual(check_esm_reverts.mod_findings('ed', tally), [])
        self.assertEqual(tally['override DEV-ED-1'], 1)

    def test_a_say_sound_row_needs_its_say_its_old_sound_and_a_script(self) -> None:
        self.make(records=self.say_source())
        for change, sound, record, wanted in (
                ('say-sound 2 Vo\\x\\new.mp3', 'Vo\\x\\a.mp3', 'Script:new',
                 "the mod's Say 2 now plays 'Vo\\\\x\\\\old.mp3'"),
                ('say-sound 3 Vo\\x\\new.mp3', 'Vo\\x\\old.mp3', 'Script:new',
                 "the mod's script has 2 Say lines, no Say 3"),
                ('say-sound 1 Vo\\x\\new.mp3', 'Vo\\x\\a.mp3', 'Script:gone',
                 'Script:gone names no record of the source'),
                ('say-sound 1 Vo\\x\\new.mp3', 'Vo\\x\\a.mp3', 'DialogueInfo:kept:k2',
                 '`say-sound` changes a Script')):
            with self.subTest(change=change, record=record):
                self.declare_say(change, sound, record)
                self.assertIn(wanted, self.error())

    def test_rows_takes_a_scripts_say_sound_from_the_mod(self) -> None:
        records = self.say_source()
        note = 'DEV-ED-1: a test row'
        self.assertEqual(overrides.new_rows(records, 'say-sound 2 b.mp3', note, ['NEW']), [
            '\t'.join(('Script:new', 'say-sound 2 b.mp3',
                       overrides.sound_fingerprint('Vo\\x\\old.mp3'), note))])
        for spec, change, wanted in (('gone', 'say-sound 1 b.mp3', 'no script of the mod'),
                                     ('new', 'say-sound 3 b.mp3', 'no Say 3')):
            with self.subTest(spec=spec), self.assertRaises(overrides.OverrideError) as caught:
                overrides.new_rows(records, change, note, [spec])
            self.assertIn(wanted, str(caught.exception))

    def test_rows_takes_the_pin_key_and_fingerprint_from_the_mod(self) -> None:
        records = fx.source()
        records[8]['filters'] = [fx.not_cell('Hallway', 0)]
        note = 'DEV-ED-1: a test row'
        self.assertEqual(overrides.new_rows(records, 'split', note, ['k2', 'k2@kept']), [
            '\t'.join(('DialogueInfo:kept:k2', 'split',
                       overrides.filters_fingerprint(records[8]['filters']), note))] * 2)
        for spec, wanted in (('k9', 'no INFO of the mod'), ('k2@rumors', 'no INFO of the mod')):
            with self.subTest(spec=spec), self.assertRaises(overrides.OverrideError) as caught:
                overrides.new_rows(records, 'split', note, [spec])
            self.assertIn(wanted, str(caught.exception))
        # The checks name a line by the parent's id; the resolver maps it.
        def parent_id(topic: str, kind: str, rec: dict[str, object]) -> str:
            return 'core-k2' if rec.get('id') == 'k2' else ''
        self.assertEqual(overrides.new_rows(records, 'split', note, ['core-k2'], parent_id),
                         overrides.new_rows(records, 'split', note, ['k2']))


class SplitCheckTests(Fixture):
    """Plan G6: `player-sex`, `speaker-sex` and `phrase-forms` on a mod
    layer judge the lines its plugin writes, as the engine holds them."""

    def inspectable(self) -> None:
        """The plugin files danmw-inspect reads, with the scripts of the
        English dump, core's plugin directory and the mod's built JSON:
        `speaker-sex` takes each build's locals from them. Core's keeps
        the size its header entries list."""
        if shutil.which(inspector.PROGRAM) is None:
            self.skipTest('danmw-inspect is not on PATH (nix develop)')
        data = self.root / 'data'
        env = patch.dict(os.environ, {'MW_DATA': str(data)})
        env.start()
        self.addCleanup(env.stop)
        english = json.loads(self.tree.english(fx.MASTER).read_text(encoding='utf-8'))
        esp.plugin(data / f'{fx.MASTER}.esm', [], esp.scripts(english))
        core = [rec for path in sorted(self.tree.plugin_dirs('core')[0].rglob('*.json'))
                for rec in json.loads(path.read_text(encoding='utf-8'))]
        esp.plugin(self.tree.out('core') / f'{fx.PLUGIN_DIR}.esp', [f'{fx.MASTER}.esm'],
                   esp.scripts(core), size=fx.CORE_SIZE)
        fx.plugin_source(self.tree, 'ed', esp.scripts(mod_source_lib.load(self.tree, 'ed').records))
        built = json.loads(generate.built_json(self.tree, 'ed').read_text(encoding='utf-8'))
        esp.plugin(self.tree.out('ed') / fx.OVERLAY,
                   [f'{fx.MASTER}.esm', f'{fx.PLUGIN_DIR}.esp', fx.MOD], esp.scripts(built))

    def speaker_findings(self) -> list[speaker_sex.Finding]:
        self.inspectable()
        return speaker_sex.mod_findings('ed')

    def test_player_sex_holds_the_parents_pairs_in_the_plugin(self) -> None:
        records = fx.source()
        records[8]['filters'] = [fx.not_cell('Hallway', 0)]
        self.make(records=records, core_files=SexSplitTests.core())
        write(self.tree.place('core', 'player-sex-pairs'), '\n'.join(
            player_sex.HEAD + [f'{fx.PLUGIN_DIR}\tk2\t\tm\tf\taccepted\tSplit for "ella".'])
            + '\n')
        built = self.passes()
        table, index = player_sex.mod_pairs('ed')
        self.assertEqual([row.male_id for row in table.rows], ['k2'])
        self.assertEqual(player_sex.check(table, index), [])
        # A twin whose filters drift from its male line's fails.
        twin = self.by_id(built)['k2F']
        twin['filters'] = [fx.pc_sex(1)]
        self.write_built(built)
        table, index = player_sex.mod_pairs('ed')
        self.assertEqual([p.kind for p in player_sex.check(table, index)], ['filters'])

    def test_speaker_sex_judges_a_parent_line_the_mod_gives_a_woman(self) -> None:
        core = fx.core()
        core['02_Npc.json'] = [fx.npc('bob', 'Bob'), fx.npc('ann', 'Ana', npc_flags='FEMALE')]
        core['04_Dialogue/0002_kept.json'] = [
            # "capitana" elsewhere: the check knows the feminine it would want.
            fx.topic('kept'), fx.info('k1', '', 'Uno, capitana.', 'k2'),
            fx.info('k2', 'k1', 'Soy el capitán.', speaker_id='bob')]
        records = fx.source()
        records[8].update(speaker_id='ann', speaker_class='')
        self.make(records=records, core_files=core)
        self.write_built()
        found = self.speaker_findings()
        self.assertEqual([(f.id, f.topic, f.words) for f in found],
                         [('k2', 'kept', ('Soy el capitán',))])

    def reached(self, bob: Record, lines: list[Record], records: list[Record],
                english: list[Record] | None = None) -> list[tuple[str, str, str]]:
        """The speaker-sex findings of a fresh tree whose core holds the NPC
        `bob` and the topic `kept` with `lines`, and whose mod is `records`
        (fx.source's records but its line of `kept`); `english`, more
        records of the English master."""
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        core = fx.core()
        core['02_Npc.json'] = [bob]
        core['04_Dialogue/0002_kept.json'] = [fx.topic('kept'), *lines]
        self.make(records=records, core_files=core)
        if english:
            write(self.tree.english(fx.MASTER), json.dumps(fx.english() + english))
        self.write_built()
        return [(f.id, f.topic, f.why) for f in self.speaker_findings()]

    def test_speaker_sex_judges_a_parent_line_the_mods_records_let_a_woman_reach(self) -> None:
        """plan/261104-1800/PO5: each change is the mod's only change to
        `kept` or its speakers, and the line it lets a woman say is core's."""
        woman = fx.npc('bob', 'Bob', npc_flags='FEMALE')
        captain = 'Soy el capitán.'
        # "capitana" elsewhere: the check knows the feminine it would want.
        first = fx.info('k1', '', 'Uno, capitana.', 'k2')
        local = {'index': 0, 'filter_type': 'Local', 'function': 'Local',
                 'comparison': 'Equal', 'id': 'z', 'value': {'type': 'Integer', 'data': 0}}
        female = fx.info('k1', '', 'Soy la capitana.', 'k2')
        female['data'] = dict(female['data'], speaker_sex='Female')
        cases: dict[str, tuple[Record, list[Record], Record, list[Record]]] = {
            # (core's bob, core's lines, the mod's bob, the mod's other records)
            'sex': (fx.npc('bob', 'Bob'),
                    [first, fx.info('k2', 'k1', captain, speaker_id='bob')], woman, []),
            'race': (woman, [first, fx.info('k2', 'k1', captain, speaker_race='Imperial')],
                     dict(woman, race='Imperial'), []),
            'faction': (woman, [first, fx.info('k2', 'k1', captain, speaker_faction='Guild')],
                        dict(woman, faction='Guild'), []),
            'local': (dict(woman, script='scr'),
                      [first, fx.info('k2', 'k1', captain, filters=[local])],
                      dict(woman, script='scr'),
                      [fx.script('scr', 'short z', 'MessageBox "Hello there."',
                                 'PlaceAtPC "thing" 1 1 1')]),
            'shadow': (woman, [female, fx.info('k2', 'k1', captain)], woman,
                       [fx.topic('kept'), fx.info('k1', '', 'Kept one.', 'k2', flags='DELETED')]),
        }
        for name, (bob, lines, mods_bob, more) in cases.items():
            with self.subTest(name=name):
                records = fx.source()[:7]
                records[3] = copy.deepcopy(mods_bob)
                for rec in more:
                    if rec['type'] == 'Script':
                        records[1] = rec
                    else:
                        records.append(rec)
                found = self.reached(copy.deepcopy(bob), copy.deepcopy(lines), records)
                self.assertEqual([(rid, topic) for rid, topic, _why in found], [('k2', 'kept')])
                self.assertIn('no woman reaches it in core; with Mod.ESP: bob', found[0][2])
                # The same lines with the parent's records: no finding.
                records = fx.source()[:7]
                records[3] = copy.deepcopy(bob)
                self.assertEqual(self.reached(copy.deepcopy(bob), copy.deepcopy(lines), records),
                                 [])

    def test_speaker_sex_leaves_a_line_a_woman_says_in_the_parent_to_the_parent(self) -> None:
        """plan/261104-1800/RI3: core's check judges it; the mod's does not
        judge it again, though the mod changes its speaker."""
        woman = fx.npc('bob', 'Bob', npc_flags='FEMALE')
        lines = [fx.info('k1', '', 'Uno, capitana.', 'k2'),
                 fx.info('k2', 'k1', 'Soy el capitán.')]
        records = fx.source()[:7]
        records[3] = dict(woman, race='Imperial')
        self.assertEqual(self.reached(woman, lines, records), [])
        self.assertEqual([f.id for f in speaker_sex.layer_findings(self.tree, 'core')], ['k2'])

    def test_speaker_sex_reads_a_local_only_an_english_masters_script_declares(self) -> None:
        """plan/261104-2045/PO4: core carries no `talker`, the master's
        script that declares `z`. Core's check judges the line its Local
        filter lets a woman reach; the mod's does not count it as new when
        the mod saves `talker` again."""
        talker = fx.script('talker', 'short z')
        woman = fx.npc('bob', 'Bob', npc_flags='FEMALE', script='talker')
        local = {'index': 0, 'filter_type': 'Local', 'function': 'Local',
                 'comparison': 'Equal', 'id': 'z', 'value': {'type': 'Integer', 'data': 0}}
        lines = [fx.info('k1', '', 'Uno, capitana.', 'k2'),
                 fx.info('k2', 'k1', 'Soy el capitán.', filters=[local])]
        records = fx.source()[:7]
        records[3] = copy.deepcopy(woman)
        records.insert(2, copy.deepcopy(talker))
        self.assertEqual(self.reached(woman, lines, records, english=[talker]), [])
        self.assertEqual([f.id for f in speaker_sex.layer_findings(self.tree, 'core')], ['k2'])

    def test_phrase_forms_maps_a_twins_marker_through_the_parents_rows(self) -> None:
        core = SexSplitTests.core()
        core['04_Dialogue/0002_kept.json'][-1]['text'] = 'Dos, @forastera#.'
        self.make(core_files=core)
        write(self.tree.place('core', 'phrase-forms'),
              '# phrase\ttopic\tnote\nforastera\tkept\tthe twin\n')
        self.passes()
        rows = phrase_forms.layer_rows('ed')
        self.assertEqual(phrase_forms.mod_check('ed', rows), ([], []))
        write(self.tree.place('core', 'phrase-forms'), '# phrase\ttopic\tnote\n')
        self.assertEqual([p.kind for p in phrase_forms.mod_check('ed', [])[0]], ['unmapped'])


class LearnableTests(Fixture):
    """`linkmap-learnable` over a mod layer's game (tools/links/linkmap.py#mod_game):
    a new topic the English mod teaches must stay learnable in Spanish. The
    layer links its topics by plain matching (`plain_links`, DEC-0720)."""

    def statuses(self, spanish: str) -> dict[str, str]:
        """English topic -> status, with k2's Spanish `spanish`."""
        records = fx.source() + [fx.topic('cursed'), fx.info('n1', '', 'The cursed ones.')]
        records[8]['text'] = 'Kept two, about the cursed.'
        self.make(records=records, plain_links=True, store=[
            fx.header_own(records),
            fx.own('DialogueInfo', 'k2', {'text': 'Kept two, about the cursed.'},
                   text=spanish, _topic='kept'),
            fx.own('DialogueInfo', 'n1', {'text': 'The cursed ones.'}, text='Los malditos.',
                   _topic='maldito')])
        write(self.tree.english(fx.MASTER), json.dumps(fx.english() + [fx.SCOUT]))
        write(self.tree.place('ed', 'topics'), '# master\tkind\ttopic_en\ttopic_es\tnote\n'
              'Mod\tTopic\tcursed\tmaldito\t\n')
        write(self.tree.aligned('core'), '\t'.join(
            ['type', 'id', 'field', 'en', 'es', 'match', 'topic', 'layer', 'scope',
             'en_sources', 'es_sources']) + '\n')
        self.write_built()
        # Placement and keyword lookup share the dialogue scan's masters.
        with patch.object(shared, 'english', wraps=shared.english) as load:
            learned = linkmap.mod_learnable('ed')
        self.assertEqual([call.args[0] for call in load.call_args_list],
                         [self.tree.english(fx.MASTER)])
        return {item.topic_en: item.status for item in learned}

    def test_a_new_topic_no_spanish_line_names_is_lost(self) -> None:
        self.assertEqual(self.statuses('Dos, de los condenados.')['cursed'], 'lost')

    def test_a_new_topic_a_spanish_line_names_is_ok(self) -> None:
        self.assertEqual(self.statuses('Dos, del maldito.')['cursed'], 'ok')

    def test_the_run_holds_the_layer_s_link_checks(self) -> None:
        for command in ('check', 'learnable'):
            name = 'linkmap' + ('-learnable' if command == 'learnable' else '')
            self.assertEqual(runner.mod_commands('ed')['ed' + runner.SEP + name],
                             ['python3', '-m', 'tools.links.linkmap', command, '--layer', 'ed'])


class LinkCheckTests(Fixture):
    """`linkmap check` over a mod layer's game (tools/links/linkmap.py#mod_check,
    plan/261126-1044/PO14): every spoken line of the game, the parent's
    included, against the English game's text and topics. The mod adds the
    topic "cursed" ("maldito") and rewrites k2's English to name it. The
    layer links its topics by plain matching (`plain_links`), as pfp does,
    unless a test says otherwise (DEC-0720)."""

    HEADER = '# ' + '\t'.join(linkmap.COLUMNS) + '\n'

    def messages(self, en_k1: str = 'Kept one.', es_k1: str = 'Uno.',
                 es_k2: str = 'Dos, del maldito.', core_rows: str = '',
                 own_rows: str = 'link\tk2\t\tmaldito\t\t\n',
                 en_a: str = 'Rumor A.', es_n1: str = 'Los malditos.',
                 draft: bool = False, plain_links: bool = True) -> list[str]:
        records = fx.source() + [fx.topic('cursed'), fx.info('n1', '', 'The cursed ones.')]
        records[8]['text'] = 'Kept two, about the cursed.'
        records[5]['text'] = en_a
        core_files = fx.core()
        core_files['04_Dialogue/0002_kept.json'][1]['text'] = es_k1
        # k1 answers men only, so k2 after it is said: the engine takes a
        # topic's first INFO that passes (tools/links/topic_graph.py#Line.shadowed).
        core_files['04_Dialogue/0002_kept.json'][1]['data']['speaker_sex'] = 'Male'
        store = [fx.header_own(records),
                 fx.own('DialogueInfo', 'k2', {'text': 'Kept two, about the cursed.'},
                        text=es_k2, _topic='kept')]
        if es_n1:
            store.append(fx.own('DialogueInfo', 'n1', {'text': 'The cursed ones.'},
                                text=es_n1, _topic='maldito'))
        self.make(records=records, core_files=core_files, store=store, draft=draft,
                  plain_links=plain_links)
        english = fx.english()
        english[10]['text'] = en_k1
        english[6]['text'] = en_a
        # The game's cells place Bob and the Scout: an actor no reference
        # places says nothing (tools/links/topic_collisions.py#Actors.can_say).
        write(self.tree.english(fx.MASTER), json.dumps(
            english + [fx.SCOUT, fx.interior('Barracks', ['bob', 'scout'])]))
        write(self.tree.place('ed', 'topics'), '# master\tkind\ttopic_en\ttopic_es\tnote\n'
              'Mod\tTopic\tcursed\tmaldito\t\n')
        write(self.tree.aligned('core'), '\t'.join(
            ['type', 'id', 'field', 'en', 'es', 'match', 'topic', 'layer', 'scope',
             'en_sources', 'es_sources']) + '\n')
        write(self.tree.place('core', 'links'), self.HEADER + core_rows)
        write(self.tree.place('ed', 'links'), self.HEADER + own_rows)
        made = generate.Generator(self.tree, 'ed').run()
        self.write_built(made.records)
        if draft:
            write(generate.placed_json(self.tree, 'ed'), json.dumps(made.placed))
        problems, _rows = linkmap.mod_check('ed', str(self.root / 'check.tsv'))
        return [problem.message() for problem in problems]

    def test_a_declared_mod_line_that_carries_the_english_passes(self) -> None:
        self.assertEqual(self.messages(), [])

    def test_a_draft_link_to_a_topic_whose_answers_wait_for_spanish_is_reachable(self) -> None:
        """The draft build refuses n1, maldito's one answer, until it has its
        Spanish, so the built game has no response on it
        (tools/links/linkmap.py#Tree.links)."""
        self.assertEqual(self.messages(es_n1='', draft=True), [])

    def test_a_markup_layer_s_topic_links_only_where_a_line_marks_it(self) -> None:
        """DEC-0720: with no `plain_links`, "maldito" links only through
        its `.mrk` keyword; a plain mention links nothing, and the line
        that lost its marker is caught."""
        rows = 'link\tk2\t\tmaldito\t\t\n'
        self.assertEqual(self.messages(es_k2='Dos, del @maldito#.', es_k1='Uno, maldito.',
                                       plain_links=False), [])
        self.assertEqual(self.messages(plain_links=False), [
            'linkmap: unreachable k2 maldito -- a topic its game\'s .mrk names links only by '
            'its marker (DEC-0720): write @maldito# or a form phrase-forms.tsv maps to it'])
        self.assertEqual(self.messages(es_k2='Dos, del @maldito#.',
                                       es_k1='Uno, @maldito#.', plain_links=False), [
            'linkmap: undeclared k1 maldito "maldito" -- a marker is an intentional link: '
            'declare it as a link row'])

    def test_a_mod_line_is_held_to_the_mod_s_english(self) -> None:
        self.assertEqual(self.messages(es_k2='Dos, de los condenados.', own_rows=''), [
            'linkmap: not-carried k2 cursed -- English link; Spanish maldito: '
            'the Spanish does not link it'])

    def test_a_new_spanish_id_in_a_parent_line_must_be_declared(self) -> None:
        """The parent's own check cannot see it: "maldito" is no topic there."""
        self.assertEqual(self.messages(es_k1='Uno, maldito.'), [
            'linkmap: undeclared k1 maldito "maldito" -- a marker is an intentional link: '
            'declare it as a link row'])
        self.assertEqual(self.messages(es_k1='Uno, maldito.', own_rows=(
            'link\tk2\t\tmaldito\t\t\nlink\tk1\t\tmaldito\t\tthe line names them\n')), [])

    def test_a_new_english_topic_in_a_parent_line_must_be_carried(self) -> None:
        self.assertEqual(self.messages(en_k1='Kept one, cursed.'), [
            'linkmap: not-carried k1 cursed -- English link; Spanish maldito: '
            'the Spanish does not link it'])
        self.assertEqual(self.messages(en_k1='Kept one, cursed.', own_rows=(
            'link\tk2\t\tmaldito\t\t\nen-drop\tk1\t\tcursed\t\tthe line says it otherwise\n')),
            [])

    def test_a_parent_line_align_paired_by_another_id_takes_that_line_s_english(self) -> None:
        """Core's A2 translates the master's `a` (aligned.ids.tsv); no English
        line has A2's id."""
        self.assertEqual(self.messages(en_a='Rumor A, cursed.'), [
            'linkmap: not-carried A2 cursed -- English link; Spanish maldito: '
            'the Spanish does not link it'])

    def test_a_twin_the_mod_rewrites_shares_its_male_line_s_rows(self) -> None:
        """The twin no longer reads as a copy in the merged game; the
        build's `twin_of` still names its line (TOOL-0276)."""
        self.make_twins()
        problems, _rows = linkmap.mod_check('ed', str(self.root / 'check.tsv'))
        self.assertEqual([problem.message() for problem in problems], [])

    def make_twins(self, k2f: str = 'Dos, @rumores#, ella.') -> None:
        """Core splits k2 by player sex, both halves linking "rumores" by
        k2's row; the mod rewrites k2's logic, so it writes both halves."""
        english = fx.english()
        english[11]['text'] = 'Kept two, rumors.'
        records = fx.source()
        records[8]['text'] = 'Kept two, rumors.'
        core = fx.core()
        core['04_Dialogue/0002_kept.json'] = [
            fx.topic('kept'), fx.info('k1', '', 'Uno.', 'k2'),
            fx.info('k2', 'k1', 'Dos, @rumores#.', 'k2F', filters=[fx.pc_sex(0)]),
            fx.info('k2F', 'k2', k2f, filters=[fx.pc_sex(1)])]
        self.make(records=records, core_files=core)
        write(self.tree.english(fx.MASTER), json.dumps(english + [fx.SCOUT]))
        write(self.tree.aligned('core'), '\t'.join(
            ['type', 'id', 'field', 'en', 'es', 'match', 'topic', 'layer', 'scope',
             'en_sources', 'es_sources']) + '\n')
        write(self.tree.place('core', 'links'), self.HEADER + 'link\tk2\t\trumores\t\t\n')
        self.write_built()

    def test_a_copy_that_loses_a_parent_row_s_keyword_is_a_finding(self) -> None:
        """k2 still links "rumores" by core's row, so the row stays; the
        mod game's k2F lost the word, a text fault the mod check reports
        though the row is the parent's (`text_fault`)."""
        self.make_twins(k2f='Dos, ella.')
        with patch.object(linkmap, 'descendants', lambda layer: []):
            problems, _rows = linkmap.mod_check('ed', str(self.root / 'check.tsv'))
        self.assertEqual([(p.problem, p.view.where if p.view else '', p.topic)
                          for p in problems], [('unreachable', 'k2F', 'rumores')])

    def test_a_parent_row_the_mod_s_own_text_loses_is_a_finding(self) -> None:
        """Core's row links k2 to "rumores"; the mod writes k2's text without
        the word, and no other line links the topic. The parent's check
        never sees the mod's text, so the loss is the mod's (`own_loss`).
        The same row on k1, whose text is core's, stays core's to judge."""
        core = 'link\tk2\t\trumores\t\tcore marks it\n'
        with patch.object(linkmap, 'descendants', lambda layer: []):
            self.assertEqual(self.messages(core_rows=core), [
                "linkmap: unreachable k2 rumores -- a topic its game's .mrk names links only "
                "by its marker (DEC-0720): write @rumores# or a form phrase-forms.tsv maps to "
                "it"])
            self.assertEqual(self.messages(core_rows='link\tk1\t\trumores\t\tcore\n'), [])

    def test_the_english_of_an_id_two_topics_reuse_follows_the_topic(self) -> None:
        game = linkmap.GameEnglish([[fx.topic('one'), fx.info('x', '', 'First.'),
                                     fx.topic('two'), fx.info('x', '', 'Second.')]])
        self.assertEqual([game.text('x', 'dos', {'two'}, ''), game.text('x', 'uno', {'one'}, ''),
                          game.text('x', 'otro', {'other'}, '')], ['Second.', 'First.', None])
        self.assertEqual(game.text('xF', 'dos', {'two'}, 'x'), 'Second.')
        # A copy of a line align paired with another English id.
        paired = linkmap.GameEnglish([[fx.topic('one'), fx.info('a', '', 'First.')]],
                                     {('uno', 'a2'): ('one', 'a')})
        self.assertEqual(paired.text('A2F', 'uno', {'one'}, 'A2'), 'First.')

    def test_a_line_with_no_english_stops_the_check(self) -> None:
        """Rule 5 would skip it unseen; in a mod game every line has English."""
        with patch.object(linkmap.GameEnglish, 'text', return_value=None):
            with self.assertRaisesRegex(ValueError, 'have no English'):
                self.messages()

    def test_the_batch_path_shares_a_twin_s_rows_too(self) -> None:
        """tools/links/linkmap.py#mod_spoken: a batch judges a twin the mod
        splits with its male line's rows, as `check` does."""
        self.make_twins()
        made = generate.Generator(self.tree, 'ed').run()
        game = linkmap.mod_spoken('ed', made.placed, [s.row() for s in made.strings])
        self.assertEqual(game.spoken.rows(game.manifest(), 'k2F', 'kept'),
                         game.spoken.rows(game.manifest(), 'k2', 'kept'))
        self.assertEqual([r.topic for r in game.spoken.rows(game.manifest(), 'k2F', 'kept')],
                         ['rumores'])

    def test_only_the_layer_s_own_rows_can_be_stale(self) -> None:
        """A parent's row the game no longer uses is the parent's run's to judge."""
        self.assertEqual(self.messages(
            core_rows='link\tzz8\t\trumores\t\t\n',
            own_rows='link\tk2\t\tmaldito\t\t\nlink\tzz9\t\trumores\t\t\n'), [
            'linkmap: stale links.tsv:3 link zz9 rumores'])

    def test_an_own_row_replaces_the_parents_and_a_mere_repeat_is_stale(self) -> None:
        """A layer notes a parent's row with its own row of the same key (a
        drop row would share the key); one that changes nothing is stale."""
        rows = 'link\tk2\t\tmaldito\t\t\n'
        parent = 'link\tk1\t\tmaldito\t\tthe adjective\n'
        self.assertEqual(self.messages(es_k1='Uno, maldito.', core_rows=parent,
                                       own_rows=rows + parent), [
            'linkmap: stale links.tsv:3 link k1 maldito [repeats the parent\'s row] '
            '-- the adjective'])
        self.assertEqual(self.messages(
            es_k1='Uno, maldito.', core_rows=parent,
            own_rows=rows + 'link\tk1\t\tmaldito\t\tthe adjective, kept\n'), [])
        found = linkmap.layer_rows(
            [linkmap.Row('link', 'k2', '', 'rumores', '', '')],
            [linkmap.Row('link', 'k2', '', 'rumores', '', 'kept on purpose')], {})
        self.assertEqual((found.parent, [r.note for r in found.own], found.repeats),
                         ([], ['kept on purpose'], []))

    def test_a_drop_naming_no_parent_link_is_stale_in_check_and_prune(self) -> None:
        """A parent's prune can delete the link row a drop names. The check
        loads the game without the orphan and reports it stale, and prune
        deletes it: one rule (tools/links/linkmap.py#mod_problems)."""
        rows = 'link\tk2\t\tmaldito\t\t\ndrop\tk1\t\trumores\t\twhy\n'
        found = self.messages(own_rows=rows)
        self.assertEqual(len(found), 1)
        self.assertIn('stale links.tsv:3', found[0])
        self.assertIn(linkmap.ORPHAN, found[0])
        path = str(self.tree.place('ed', 'links'))
        with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(linkmap.prune_main('ed', True, path, '', [], [], None, None), 0)
        self.assertEqual([(r.kind, r.id) for r in linkmap.read_map(path, layered=True)],
                         [('link', 'k2')])

    def journal_with(self, es_pp: str, es_core: str = 'Se fue el @maldito#.',
                     rows: str | None = None, journal: bool = True,
                     core_rows: str = '') -> list[str]:
        """Core's journal entry j1, `es_core`, marks the mod's topic
        "maldito" (DEC-0814), under the mod's link `rows` (by default one
        link row); not `journal`, core's spoken line k1 of "kept", which
        every NPC says, does. The layer `pp`, which the mod loads after,
        rewrites that record's English and writes its own Spanish: `es_pp`.
        The mod's check, over its game with pp
        (tools/links/linkmap.py#with_findings)."""
        iid, tid = ('j1', 'MS_Quest') if journal else ('k1', 'kept')

        def entry(text: str) -> list[Record]:
            if not journal:
                return [fx.topic('kept'), fx.info('k1', '', text, 'k2')]
            return [{**fx.topic('MS_Quest'), 'dialogue_type': 'Journal'},
                    fx.info('j1', '', text, data={'dialogue_type': 'Journal', 'disposition': 0,
                                                  'speaker_rank': -1, 'speaker_sex': 'Any',
                                                  'player_rank': -1})]
        records = fx.source() + [fx.topic('cursed'), fx.info('n1', '', 'The cursed one.')]
        core_files = fx.core()
        if journal:
            core_files['04_Dialogue/0003_MS_Quest.json'] = entry(es_core)
        else:
            core_files['04_Dialogue/0002_kept.json'] = [
                *entry(es_core), fx.info('k2', 'k1', 'Dos.')]
        store = [fx.header_own(records),
                 fx.own('DialogueInfo', 'k2', {'text': 'Kept two.'}, text='Dos.',
                        _topic='kept'),
                 fx.own('DialogueInfo', 'n1', {'text': 'The cursed one.'},
                        text='El maldito.', _topic='maldito')]
        self.make(records=records, core_files=core_files, store=store, plain_links=journal,
                  after=['pp'], extra=[Declared('pp', 'core', mod='P.esm')])
        if journal:
            english = fx.english() + entry('The cursed one left.')
        else:
            english = [rec if rec.get('id') != 'k1'
                       else {**rec, 'text': 'The cursed one left.'} for rec in fx.english()]
        write(self.tree.english(fx.MASTER), json.dumps(
            english + [fx.SCOUT, fx.interior('Barracks', ['bob', 'scout'])]))
        write(self.tree.place('ed', 'topics'), '# master\tkind\ttopic_en\ttopic_es\tnote\n'
              'Mod\tTopic\tcursed\tmaldito\t\n')
        write(self.tree.aligned('core'), '\t'.join(
            ['type', 'id', 'field', 'en', 'es', 'match', 'topic', 'layer', 'scope',
             'en_sources', 'es_sources']) + '\n')
        write(self.tree.place('core', 'links'), self.HEADER + core_rows)
        if rows is None:
            rows = f'link\t{iid}\t\tmaldito\t\tcore marks it (DEC-0814)\n'
        write(self.tree.place('ed', 'links'), self.HEADER + rows)
        pp = [fx.header([[f'{fx.MASTER}.esm', 100]], author='Pat', description='A patch.'),
              *entry('The cursed one left!')]
        fx.write_source(self.tree, 'pp', pp)
        fx.write_store(self.tree, 'pp', [
            fx.header_own(pp),
            fx.own('DialogueInfo', iid, {'text': 'The cursed one left!'}, text=es_pp,
                   _topic=tid)], topics={tid: 'Journal' if journal else 'Topic'})
        write(self.tree.place('pp', 'leeme'), 'Parche @VERSION@\n')
        made = generate.Generator(self.tree, 'pp').run()
        write(generate.built_json(self.tree, 'pp'), json.dumps(made.records, ensure_ascii=False))
        fx.write_shipped(self.tree, 'pp', made.records)
        write(generate.strings_report(self.tree, 'pp'), generate.strings_text(made.strings))
        self.write_built()
        problems, _rows = linkmap.mod_check('ed', str(self.root / 'check.tsv'))
        # A spoken line's finding there answers to the baseline, a journal
        # entry's to the gate (`Problem.spoken_with`).
        there = [p for p in problems if p.detail.startswith('in the game with')]
        self.assertEqual({p.spoken_with for p in there}, set() if not there else {not journal})
        return [problem.message() for problem in problems]

    def test_a_journal_copy_of_a_layer_loaded_before_owes_the_mod_s_topic(self) -> None:
        """In the mod's own game j1 is core's and marks "maldito"; with pp
        loaded, pp's copy is the entry the player reads, and its English
        still links "cursed" (tools/layout.py#Tree.loaded_with)."""
        self.assertEqual(self.journal_with('Se fue el maldito.'), [
            'linkmap: not-carried j1 cursed -- in the game with pp: journal MS_Quest: 1 '
            'whole-word English links of it, 0 markers of Spanish maldito: mark them, or '
            'excuse it with a noted en-drop or en-accident row'])
        with patch.object(linkmap, 'text_moves', wraps=linkmap.text_moves) as moves:
            self.assertEqual(self.journal_with('¡Se fue el @maldito#!'), [])
        # The two games share the mod's moves. Only the second loads pp.
        self.assertEqual(moves.call_count, 2)

    def test_a_row_of_one_copy_counts_that_copy_alone(self) -> None:
        """Core's j1 marks "maldito" twice and pp's once: the plain row
        counts core's copy, and a `pp:j1` row pp's, in the game with pp
        (TOOL-0881; tools/links/linkmap.py#Manifest.for_line)."""
        es_core = 'Se fue el @maldito#, el @maldito#.'
        core = 'link\tj1\t\tmaldito\t2\tcore marks it twice (DEC-0814)\n'
        self.assertEqual(self.journal_with('¡Se fue el @maldito#!', es_core, core), [
            'linkmap: miscounted j1 maldito -- in the game with pp: journal MS_Quest: 1 '
            'markers of it; the row link j1 maldito x2 declares 2'])
        self.assertEqual(self.journal_with(
            '¡Se fue el @maldito#!', es_core,
            core + 'link\tpp:j1\t\tmaldito\t\tpp\'s copy marks it once\n'), [])
        # A copy's row the game does not use is stale, as any row is.
        self.assertEqual(self.journal_with(
            '¡Se fue el @maldito#!', es_core,
            core + 'link\tpp:j1\t\tmaldito\t\tpp marks it\n'
            'en-drop\tpp:j1\t\tcursed\t\tnot needed\n'), [
            'linkmap: stale links.tsv:4 en-drop pp:j1 cursed -- not needed'])

    def test_a_spoken_copy_of_a_layer_loaded_before_owes_the_mod_s_topic(self) -> None:
        """TOOL-0884: as for a journal entry, pp's copy of a spoken line is
        the line the player hears in the game with pp, and its English
        still links "cursed"."""
        self.assertEqual(self.journal_with('Se fue el maldito.', journal=False), [
            "linkmap: unreachable k1 maldito -- in the game with pp: a topic its game's .mrk "
            "names links only by its marker (DEC-0720): write @maldito# or a form "
            "phrase-forms.tsv maps to it"])
        self.assertEqual(self.journal_with('¡Se fue el @maldito#!', journal=False), [])

    def test_a_row_of_the_game_with_a_layer_holds_there_alone(self) -> None:
        """TOOL-0885: core's k1 marks "maldito" once and pp's copy twice. A
        `+pp:k1` row in the mod's file counts it in the game with pp alone,
        where it replaces the plain row (owner, 2026-12-15), and is stale
        when that game does not use it."""
        core = 'link\tk1\t\tmaldito\t\tcore marks it (DEC-0814)\n'
        twice = '¡El @maldito#, el @maldito#!'
        self.assertEqual(self.journal_with(twice, rows=core, journal=False), [
            'linkmap: miscounted k1 maldito -- in the game with pp: 2 markers of it; the row '
            'link k1 maldito declares 1: mark it that often, or give the row the line\'s count'])
        with_pp = 'link\t+pp:k1\t\tmaldito\t2\tpp\'s copy marks it twice\n'
        self.assertEqual(self.journal_with(twice, rows=core + with_pp, journal=False), [])
        # A journal entry reads such rows too.
        self.assertEqual(self.journal_with(
            '¡Se fue el @maldito#!',
            rows='link\tj1\t\tmaldito\t\tcore marks it\nen-drop\t+pp:j1\t\tcursed\t\tnot needed\n'),
            ['linkmap: stale links.tsv:3 en-drop +pp:j1 cursed -- not needed'])

    def test_a_drop_row_of_the_game_with_a_layer_hides_the_row_there_alone(self) -> None:
        """TOOL-0886 (owner, 2026-12-15): `drop +pp:k1` hides the mod's link
        row in the game with pp alone. Here pp's copy still marks the topic,
        so that game calls the marker undeclared; the mod's own game keeps
        the row. A drop that hides no row there is stale."""
        core = 'link\tk1\t\tmaldito\t\tcore marks it (DEC-0814)\n'
        drop = 'drop\t+pp:k1\t\tmaldito\t\tpp\'s speaker answers none\n'
        self.assertEqual(self.journal_with('¡Se fue el @maldito#!', rows=core + drop,
                                           journal=False), [
            'linkmap: undeclared k1 maldito "maldito" -- in the game with pp: a marker is an '
            'intentional link: declare it as a link row',
            'linkmap: not-carried k1 cursed -- in the game with pp: English link; Spanish '
            'maldito: the Spanish links it with no link row'])
        # A journal entry reads such rows too.
        self.assertEqual(self.journal_with(
            '¡Se fue el @maldito#!', rows='link\tj1\t\tmaldito\t\tcore marks it\n'
            'drop\t+pp:j1\t\tcontrabando\t\thides nothing\n'),
            ["linkmap: stale links.tsv:3 drop +pp:j1 contrabando -- hides nothing"])

    def test_a_standalone_text_fault_stands_though_the_game_with_pp_links(self) -> None:
        """Codex's review of e8d47716: core's k1 lost the marker the mod's
        row declares, and pp's copy keeps it. Players without pp still see
        the broken line, so the game with pp linking the row does not
        excuse it, as `layer_findings` keeps a text fault."""
        self.assertEqual(self.journal_with('¡Se fue el @maldito#!', es_core='Se fue el maldito.',
                                           journal=False), [
            "linkmap: unreachable k1 maldito -- a topic its game's .mrk names links only by its "
            "marker (DEC-0720): write @maldito# or a form phrase-forms.tsv maps to it"])

    def test_an_inherited_link_pp_s_copy_loses_is_a_finding(self) -> None:
        """Codex's review of e8d47716: a parent's row links k1 in the mod's
        own game; pp's copy drops the marker. When pp's own game lacks the
        row (a Tamriel Data row on a core line PfP rewrote, in TR's game),
        only this game can see the loss, so it is a finding here, though
        no other line makes the link. Here the row is core's, which pp's
        own game holds and judges, so it is pp's alone."""
        core = 'link\tk1\t\tmaldito\t\tcore marks it (DEC-0814)\n'
        self.assertEqual(self.journal_with('Se fue el maldito.', rows='', core_rows=core,
                                           journal=False), [])
        with patch.object(linkmap, 'copy_judges', return_value=False):
            self.assertEqual(self.journal_with('Se fue el maldito.', rows='', core_rows=core,
                                               journal=False), [
                "linkmap: unreachable k1 maldito -- in the game with pp: a topic its game's "
                ".mrk names links only by its marker (DEC-0720): write @maldito# or a form "
                "phrase-forms.tsv maps to it"])
            self.assertEqual(self.journal_with('¡Se fue el @maldito#!', rows='',
                                               core_rows=core, journal=False), [])

    def test_a_row_of_one_spoken_copy_counts_that_copy_alone(self) -> None:
        """Codex's review of e8d47716: as for a journal entry (TOOL-0881), a
        `pp:k1` row counts pp's copy of a spoken line in the game with pp,
        where it replaces the plain row."""
        core = 'link\tk1\t\tmaldito\t\tcore marks it (DEC-0814)\n'
        twice = '¡El @maldito#, el @maldito#!'
        self.assertEqual(self.journal_with(
            twice, rows=core + 'link\tpp:k1\t\tmaldito\t2\tpp\'s copy marks it twice\n',
            journal=False), [])

    def test_a_game_below_marks_the_rows_the_full_check_marks(self) -> None:
        """With `below_only` (a parent's check reading this game), the walk
        with pp marks the rows the full check marks and adds no finding
        (tools/links/linkmap.py#with_findings)."""
        for text, lost in (('Se fue el maldito.', True), ('¡Se fue el @maldito#!', False)):
            self.journal_with(text, journal=False)
            full, manifest, _own = linkmap.mod_problems('ed')
            cheap, below, _own = linkmap.mod_problems('ed', below_only=True)
            self.assertEqual(linkmap.below_of(below), linkmap.below_of(manifest))
            self.assertEqual(any(p.spoken_with for p in full), lost)
            self.assertFalse(any(p.spoken_with for p in cheap))

    def test_a_mod_that_changes_no_dialogue_or_speaker_has_only_stale_rows(self) -> None:
        """Its game's links are the parent's, which the parent's run judges
        (tools/links/linkmap.py#speaks)."""
        self.make(records=fx.source()[:1])
        out = str(self.root / 'check.tsv')
        self.assertEqual(linkmap.mod_check('ed', out), ([], 0))
        write(self.tree.place('ed', 'links'),
              self.HEADER + 'link\tk1\t\trumores\t\t\n')
        problems, rows = linkmap.mod_check('ed', out)
        self.assertEqual(([p.message() for p in problems], rows), (
            ['linkmap: stale links.tsv:2 link k1 rumores'], 1))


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
        with patch.object(mod_source_lib, 'fingerprints', side_effect=AssertionError('rescanned')):
            self.assertEqual(self.run_check(), ([], len(fx.source())))

    def test_a_changed_pin_still_names_the_record_after_a_pass(self) -> None:
        self.make()
        self.assertEqual(self.run_check()[0], [])
        path = self.tree.place('ed', 'mod-source')
        pin = mod_source_lib.read_pin(path)
        pin.records['Script:scr'] = 'wrong'
        mod_source_lib.write_pin(path, pin)
        self.assertEqual(self.run_check()[0], ['changed Script:scr'])

    def test_a_missing_file_fails_with_the_fetch_text(self) -> None:
        self.make()
        (self.tree.source('ed') / fx.MOD).unlink()
        found = self.run_check()[0]
        self.assertEqual(len(found), 1)
        self.assertIn('is missing; download Mod.ESP version 1.0 from https://example.org/mod',
                      found[0])
        with self.assertRaises(mod_source_lib.SourceError):
            mod_source_lib.load(self.tree, 'ed')

    def test_a_text_that_names_another_version_than_the_pin_fails(self) -> None:
        # TOOL-0616: the README and the Nexus description type the version.
        self.make()
        root = self.tree.ordered()[0].id
        page = self.tree.place(root, 'nexus') / 'description.bbcode'
        page.parent.mkdir(parents=True, exist_ok=True)
        page.write_text('para [url=https://example.org/mod]Mod[/url] 1.0.\n', encoding='utf-8')
        readme = self.root / 'README.md'
        readme.write_text('| [Mod](https://example.org/mod) 1.0 | Mod is a mod |\n',
                          encoding='utf-8')
        self.assertEqual(self.run_check()[0], [])
        self.assertEqual(publication.versions(self.tree, page, page.read_text()), [])
        page.write_text('uno\npara [url=https://example.org/mod]Mod[/url] 0.9.\n',
                        encoding='utf-8')
        readme.write_text('Mod 1.0 and Mod v1.1\n', encoding='utf-8')
        self.assertEqual(self.run_check()[0], [])
        self.assertEqual(publication.versions(self.tree, page, page.read_text()), [
            'README.md:1 names Mod 1.1, the pin 1.0',
            f'{page.relative_to(self.root)}:2 names Mod 0.9, the pin 1.0'])

    def with_base(self, off: int) -> int:
        """A tree whose mod `Mod.ESP` lists the master `B.esm`, the English
        mod of layer `bb` pinned at version 2.0, at `bb`'s pinned size plus
        `off`; return that pinned size."""
        self.make(extra=[Declared('bb', 'core', mod='B.esm')])
        fx.write_source(self.tree, 'bb', [fx.header([[f'{fx.MASTER}.esm', 100]])])
        pin = mod_source_lib.pin_of(self.tree, 'bb')
        mod_source_lib.write_pin(self.tree.place('bb', 'mod-source'),
                                 dataclasses.replace(pin, version='2.0'))
        size = pin.size
        records = fx.source()
        records[0]['masters'].append(['B.esm', size + off])
        fx.write_source(self.tree, 'ed', records)
        return size

    def test_a_master_at_its_pins_size_passes(self) -> None:
        # TOOL-0876: the size the header records is the master's pin's.
        self.with_base(0)
        self.assertEqual(self.run_check()[0], [])

    def test_a_master_at_another_size_than_its_pin_names_both_versions(self) -> None:
        size = self.with_base(-1)
        self.assertEqual(self.run_check()[0], [
            f'Mod.ESP 1.0 lists the master B.esm at {size - 1} bytes, the bb pin at {size} '
            '(version 2.0)'])

    def test_a_base_master_is_checked_against_mw_data_and_skipped_without_it(self) -> None:
        self.make()
        data = self.root / 'Data Files'
        data.mkdir()
        (data / f'{fx.MASTER}.esm').write_bytes(b'x' * 100)
        with patch.dict(os.environ, {'MW_DATA': str(data)}):
            self.assertEqual(self.run_check()[0], [])
            (data / f'{fx.MASTER}.esm').write_bytes(b'x' * 99)
            self.assertEqual(self.run_check()[0], [
                f'Mod.ESP 1.0 lists the master {fx.MASTER}.esm at 100 bytes, MW_DATA holds '
                'it at 99'])
            (data / f'{fx.MASTER}.esm').unlink()
            self.assertEqual(self.run_check()[0], [])
        with patch.dict(os.environ, {'MW_DATA': ''}):
            self.assertEqual(self.run_check()[0], [])

    def download(self) -> Path:
        """A download whose data folder holds the plugin and a mesh, with
        the readme in a Docs folder beside it."""
        plugin = self.tree.source('ed') / fx.MOD
        folder = self.root / 'download'
        (folder / 'Data' / 'Meshes').mkdir(parents=True)
        (folder / 'Docs').mkdir()
        shutil.copyfile(plugin, folder / 'Data' / fx.MOD)
        (folder / 'Data' / 'Meshes' / 'x.nif').write_bytes(b'nif')
        (folder / 'Docs' / 'Read Me.txt').write_text('readme', encoding='utf-8')
        plugin.unlink()
        return folder

    def test_a_zip_download_places_the_plugin_and_its_data_folder(self) -> None:
        self.make()
        folder = self.download()
        archive = self.root / 'mod.zip'
        with zipfile.ZipFile(archive, 'w') as zipped:
            for path in folder.rglob('*'):
                zipped.write(path, path.relative_to(folder))
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(mod_source_lib.fetch(self.tree, 'ed', archive, None), 0)
        home = self.tree.source('ed')
        self.assertEqual(self.run_check()[0], [])
        self.assertEqual((home / 'Meshes' / 'x.nif').read_bytes(), b'nif')
        self.assertFalse((home / 'Data').exists())

    def test_an_unpacked_folder_works_and_finds_the_pinned_readme(self) -> None:
        self.make()
        pin = mod_source_lib.pin_of(self.tree, 'ed')
        mod_source_lib.write_pin(self.tree.place('ed', 'mod-source'),
                                 dataclasses.replace(pin, readme='Read Me.txt'))
        folder = self.download()
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(mod_source_lib.fetch(self.tree, 'ed', folder, None), 0)
        self.assertEqual((self.tree.source('ed') / 'Read Me.txt').read_text(encoding='utf-8'),
                         'readme')

    def test_a_download_without_the_plugin_places_nothing(self) -> None:
        self.make()
        folder = self.download()
        (folder / 'Data' / fx.MOD).unlink()
        with contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(mod_source_lib.fetch(self.tree, 'ed', folder, None), 1)
        self.assertIn('holds no Mod.ESP', err.getvalue())
        self.assertFalse((self.tree.source('ed') / 'Meshes').exists())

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
        self.assertTrue(found[0].startswith('Mod.ESP has sha256'))
        with self.assertRaises(mod_source_lib.SourceError):
            mod_source_lib.load(self.tree, 'ed')

    def test_the_records_asked_for_are_the_pinned_ones(self) -> None:
        self.make()
        keyed = dict(mod_source_lib.keyed(fx.source()))
        keys = {'Script:scr', 'DialogueInfo:kept:k2'}
        self.assertEqual(mod_source_lib.load_records(self.tree, 'ed', keys),
                         {key: keyed[key] for key in keys})
        with self.assertRaisesRegex(mod_source_lib.SourceError, 'Script:none of Mod.ESP'):
            mod_source_lib.load_records(self.tree, 'ed', {'Script:none'})

    def test_a_changed_source_or_dump_record_is_refused(self) -> None:
        # Intent: the cheap read keeps the pin check for what it returns.
        self.make()
        self.assertEqual(self.run_check()[0], [])
        records = fx.source()
        records[1]['text'] += '\r\n'
        pin = mod_source_lib.pin_of(self.tree, 'ed')
        dump = mod_source_lib.dump_path(self.tree, 'ed', pin.sha256)
        dump.write_text(json.dumps(records, indent=2), encoding='utf-8')
        self.assertEqual(self.run_check()[0], ['changed Script:scr'])
        with self.assertRaisesRegex(mod_source_lib.SourceError, 'Script:scr of Mod.ESP'):
            mod_source_lib.load_records(self.tree, 'ed', {'Script:scr'})
        fx.write_source(self.tree, 'ed', records, pin=False)
        with self.assertRaisesRegex(mod_source_lib.SourceError, 'has sha256'):
            mod_source_lib.load_records(self.tree, 'ed', {'Script:new'})

    def test_records_of_some_types_are_read_however_the_list_is_written(self) -> None:
        # A string that spells a record's end, a nested "type", a record
        # whose type is not its first key and an empty list.
        records: list[Record] = [
            {'type': 'Cell', 'name': 'a\n  },\n  {\n    "type": "Npc"', 'references': [{'type': 'Npc'}]},
            fx.npc('bob', 'Bob'), {'id': 'late', 'type': 'Npc'}, fx.script('scr', 'x'),
            {'type': 'Npc', 'id': 'añil', 'list': [], 'map': {}}]
        path = self.root / 'list.json'
        for found in (records, records[:1], records[1:2], []):
            for text in (json.dumps(found, indent=2, ensure_ascii=False) + '\n',
                         json.dumps(found, indent=2), json.dumps(found), json.dumps(found, indent=1)):
                with self.subTest(text=text[:20], count=len(found)):
                    path.write_text(text, encoding='utf-8')
                    with patch.object(mod_source_lib, 'BATCH_BYTES', 1):
                        self.assertEqual(mod_source_lib.read_records(path), found)
                    self.assertEqual(mod_source_lib.read_kinds(path, {'Npc'}),
                                     [r for r in found if r['type'] == 'Npc'])

    def test_a_list_read_without_the_world_holds_the_rest_and_refuses_its_fields(self) -> None:
        # Intent: every record and every other field is there, and a field
        # left out raises on any use, so no reader sees it as empty.
        ground = dict(fx.land((2, 3)), vertex_heights={'offset': 1.0}, texture_indices=[1, 2])
        grid = dict(fx.path_grid('Hall', (0, 0)), points=[{'x': 1}], connections=[0])
        last = {'type': 'Cell', 'references': [{'id': 'a'}], 'name': 'x "references": [\n    "'}
        records = [fx.interior('Hall', ['rock']), fx.npc('bob', 'Bob'), last, grid, ground]
        path = self.root / 'list.json'
        for indent in (2, None):
            path.write_text(json.dumps(records, indent=indent), encoding='utf-8')
            found = mod_source_lib.read_records(path, world=False)
            self.assertEqual(mod_source_lib.read_records(path), records)
            for rec, whole in zip(found, records, strict=True):
                left = set(mod_source_lib.WORLD_FIELDS.get(whole['type'], ())) & set(whole)
                self.assertEqual({k: v for k, v in rec.items() if k not in left},
                                 {k: v for k, v in whole.items() if k not in left})
                for name in left:
                    for use in (bool, list, len, str, json.dumps, lambda v: v == []):
                        with self.subTest(name=name, use=use), self.assertRaises(TypeError):
                            use(rec[name])

    def test_a_source_read_without_the_world_is_still_held_to_its_pin(self) -> None:
        records = fx.source() + [fx.interior('Hall', ['rock'])]
        self.make(records=records)
        found = mod_source_lib.load(self.tree, 'ed', world=False).records
        self.assertEqual(found[:-1], records[:-1])
        with self.assertRaises(TypeError):
            list(found[-1]['references'])
        records[-1]['references'][0]['id'] = 'stone'
        pin = mod_source_lib.pin_of(self.tree, 'ed')
        mod_source_lib.dump_path(self.tree, 'ed', pin.sha256).write_text(
            json.dumps(records), encoding='utf-8')
        with self.assertRaisesRegex(mod_source_lib.SourceError, 'do not match the pin'):
            mod_source_lib.load(self.tree, 'ed', world=False)


class KeptSourceTests(Fixture):
    """TOOL-0791: a checked load is kept, and an entry serves only the pin,
    dump and code it was made from."""

    POISON: list[Record] = [{'type': 'Poison'}]

    def setUp(self) -> None:
        super().setUp()
        self.records = fx.source() + [fx.interior('Hall', ['rock'])]
        self.make(records=self.records)

    def entries(self) -> list[Path]:
        return sorted((self.tree.tmp('ed') / source_cache.FOLDER).glob('*.marshal'))

    def poison(self) -> None:
        """Replace the records of every entry, its digest made to match, so
        a load that takes one returns `POISON`."""
        for path in self.entries():
            keys, held, _records = marshal.loads(path.read_bytes().partition(b'\n')[2])
            source_cache.write(path, marshal.dumps((keys, held, self.POISON)))

    def test_a_load_keeps_its_records_and_the_next_load_takes_them(self) -> None:
        first = mod_source_lib.load(self.tree, 'ed')
        self.assertEqual(first.records, self.records)
        self.assertEqual(len(self.entries()), 2)  # whole and lean
        self.assertEqual(mod_source_lib.load(self.tree, 'ed'), first)
        self.poison()
        self.assertEqual(mod_source_lib.load(self.tree, 'ed').records, self.POISON)

    def test_a_damaged_entry_misses(self) -> None:
        # Codex: an entry whose bytes changed after it was written is
        # refused by its digest, though it still parses.
        mod_source_lib.load(self.tree, 'ed')
        for path in self.entries():
            noted, _line, body = path.read_bytes().partition(b'\n')
            keys, held, _records = marshal.loads(body)
            path.write_bytes(noted + b'\n' + marshal.dumps((keys, held, self.POISON)))
        self.assertEqual(mod_source_lib.load(self.tree, 'ed').records, self.records)

    def test_an_unusable_cache_folder_still_loads(self) -> None:
        # Codex: the cache only saves time, so failing to write it loses nothing.
        folder = self.tree.tmp('ed') / source_cache.FOLDER
        folder.parent.mkdir(parents=True, exist_ok=True)
        folder.write_text('not a folder', encoding='utf-8')
        for world in (True, False):
            self.assertEqual(len(mod_source_lib.load(self.tree, 'ed', world=world).records),
                             len(self.records))

    def test_a_lean_miss_keeps_only_the_lean_entry(self) -> None:
        # Codex: a lean read strips each record as it checks it, so it
        # never holds the whole dump; the next whole read keeps the rest.
        lean = mod_source_lib.load(self.tree, 'ed', world=False).records
        with self.assertRaises(TypeError):
            list(lean[-1]['references'])
        self.assertEqual(len(self.entries()), 1)
        self.assertEqual(mod_source_lib.load(self.tree, 'ed').records, self.records)
        self.assertEqual(len(self.entries()), 2)
        self.poison()
        self.assertEqual(mod_source_lib.load(self.tree, 'ed', world=False).records, self.POISON)

    def test_no_trace_records_the_folder_and_only_that_folder(self) -> None:
        # Codex: the same name outside this checkout's layer tmp folders,
        # a checkout's own path included, is traced, but for an entry's
        # name: a test's tree fills its cache too, trying an entry first.
        from tools.checks import trace
        folder = f'{ROOT}/tmp/ed/{source_cache.FOLDER}'
        entry = f'{"0" * 32}.marshal'
        for path in (folder, folder + '/x.marshal', folder + '/.x.marshal.1.tmp',
                     str(self.tree.tmp('ed') / source_cache.FOLDER / entry),
                     str(self.tree.tmp('ed') / source_cache.FOLDER / f'.{entry}.12.tmp'),
                     f'/elsewhere/tmp/ed/{source_cache.FOLDER}/{entry}'):
            self.assertTrue(trace.ignored(path), path)
        for path in ('/home/me/mod-source-cache/layers/ed/mod/source.toml',
                     '/tmp/work/mod-source-cache/layers/ed/mod/source.toml',
                     f'/elsewhere/tmp/ed/{source_cache.FOLDER}/x.marshal',
                     str(self.tree.tmp('ed') / source_cache.FOLDER / 'x.marshal'),
                     f'{ROOT}/tmp/ed/sub/{source_cache.FOLDER}/x', folder + 'd/x.marshal',
                     folder + '/sub/x.marshal', str(self.tree.tmp('ed') / source_cache.FOLDER),
                     f'/elsewhere/ed/{source_cache.FOLDER}/{entry}',
                     f'/tmp/work/{source_cache.FOLDER}/justfile'):
            self.assertFalse(trace.ignored(path), path)
        self.assertEqual(source_cache.TMP_PREFIX, f'{ROOT}/{layout.TMP}/')

    def test_a_miss_hashes_the_dump_once_unless_it_changed_status(self) -> None:
        # Codex: one hash of the dump keys the entry and vouches for the
        # parse after a miss, while the file keeps the status the hash saw.
        from tools.build import products
        digest = products.digest_of
        with patch.object(products, 'digest_of', side_effect=digest) as hashed:
            self.assertEqual(mod_source_lib.load(self.tree, 'ed').records, self.records)
        self.assertEqual(hashed.call_count, 1)
        for path in self.entries():
            path.unlink()
        real = mod_source_lib.mapped_file
        shifts = iter([0, 1])

        @contextlib.contextmanager
        def moved(path: Path) -> Any:
            # The dump's second mapping sees another file than the hash read.
            shift = next(shifts, 0) if path.suffix == '.json' else 0
            with real(path) as (text, status):
                yield text, (status[0] + shift, *status[1:])

        with patch.object(products, 'digest_of', side_effect=digest) as hashed, \
                patch.object(mod_source_lib, 'mapped_file', moved):
            self.assertEqual(mod_source_lib.load(self.tree, 'ed').records, self.records)
        self.assertEqual(hashed.call_count, 2)

    def test_a_pin_with_crlf_line_ends_takes_its_entry(self) -> None:
        # Codex: the head is read as `parse_pin` reads the whole pin.
        place = self.tree.place('ed', 'mod-source')
        place.write_bytes(place.read_bytes().replace(b'\n', b'\r\n'))
        self.assertEqual(mod_source_lib.load(self.tree, 'ed').records, self.records)
        self.poison()
        self.assertEqual(mod_source_lib.load(self.tree, 'ed').records, self.POISON)

    def test_a_changed_pin_misses(self) -> None:
        mod_source_lib.load(self.tree, 'ed')
        self.poison()
        place = self.tree.place('ed', 'mod-source')
        pin = mod_source_lib.read_pin(place)
        mod_source_lib.write_pin(place, dataclasses.replace(pin, version='1.0b'))
        found = mod_source_lib.load(self.tree, 'ed')
        self.assertEqual((found.records, found.pin.version), (self.records, '1.0b'))
        self.assertEqual(len(self.entries()), 4)

    def test_a_changed_dump_misses(self) -> None:
        mod_source_lib.load(self.tree, 'ed')
        self.poison()
        pin = mod_source_lib.pin_of(self.tree, 'ed')
        dump = mod_source_lib.dump_path(self.tree, 'ed', pin.sha256)
        dump.write_text(json.dumps(self.records, indent=2), encoding='utf-8')
        self.assertEqual(mod_source_lib.load(self.tree, 'ed').records, self.records)
        changed = copy.deepcopy(self.records)
        changed[1]['text'] += '\r\n'
        dump.write_text(json.dumps(changed), encoding='utf-8')
        with self.assertRaisesRegex(mod_source_lib.SourceError, 'do not match the pin'):
            mod_source_lib.load(self.tree, 'ed')

    def test_a_changed_code_stamp_misses(self) -> None:
        mod_source_lib.load(self.tree, 'ed')
        self.poison()
        with patch.object(mod_source_lib, '_STAMP', ['another code']):
            self.assertEqual(mod_source_lib.load(self.tree, 'ed').records, self.records)
        with patch.object(mod_source_lib, '_STAMP', [None]):
            self.assertEqual(mod_source_lib.load(self.tree, 'ed').records, self.records)
        self.assertEqual(len(self.entries()), 4)  # none kept without a stamp

    def test_a_kept_source_still_checks_the_file_in_place(self) -> None:
        mod_source_lib.load(self.tree, 'ed')
        (self.tree.source('ed') / fx.MOD).write_bytes(b'other')
        with self.assertRaisesRegex(mod_source_lib.SourceError, 'has sha256'):
            mod_source_lib.load(self.tree, 'ed')

    def test_a_lean_read_leaves_the_shared_records_whole(self) -> None:
        # Codex: without_world changes records in place, so a lean read
        # must never reach the records a held block shares.
        with mod_source_lib.held():
            whole = mod_source_lib.load(self.tree, 'ed').records
            for kept in (False, True):  # a miss, then a kept entry
                if not kept:
                    for path in self.entries():
                        path.unlink()
                lean = mod_source_lib.load(self.tree, 'ed', world=False).records
                with self.assertRaises(TypeError):
                    list(lean[-1]['references'])
                self.assertEqual(whole, self.records)
                self.assertIs(mod_source_lib.load(self.tree, 'ed').records, whole)
        again = mod_source_lib.load(self.tree, 'ed').records
        self.assertEqual(again, self.records)
        self.assertEqual(again[-1]['references'], self.records[-1]['references'])


class RecordListTests(Fixture):
    """TOOL-0791: a built list is read once per process while its file holds."""

    def test_a_list_is_read_once_until_its_file_changes(self) -> None:
        self.make()
        path = self.root / 'built.json'
        path.write_text(json.dumps([fx.npc('bob', 'Bob')], indent=2), encoding='utf-8')
        first = generate.record_list(self.tree, 'ed', path)
        with patch.object(mod_source_lib, 'read_batches') as read:
            second = generate.record_list(self.tree, 'ed', path)
        read.assert_not_called()
        self.assertEqual(second, first)
        self.assertIsNot(second, first)
        path.write_text(json.dumps([fx.npc('ann', 'Ann')], indent=2), encoding='utf-8')
        self.assertEqual(generate.record_list(self.tree, 'ed', path), [fx.npc('ann', 'Ann')])

    def test_a_list_read_under_another_trace_is_read_again(self) -> None:
        # Codex: a memo never serves a trace that did not see its file read.
        from tools.checks import trace
        self.make()
        path = self.root / 'built.json'
        path.write_text(json.dumps([fx.npc('bob', 'Bob')], indent=2), encoding='utf-8')
        first = generate.record_list(self.tree, 'ed', path)
        with patch.object(trace, 'RECORDER', object()):
            self.assertIsNot(generate.record_list(self.tree, 'ed', path)[0], first[0])
        with patch.dict(os.environ, {trace.BUILD_ENV: str(self.root)}):
            self.assertIsNot(generate.record_list(self.tree, 'ed', path)[0], first[0])
        self.assertIs(generate.record_list(self.tree, 'ed', path)[0], first[0])

    def test_a_held_block_keeps_its_lists_only_while_it_is_open(self) -> None:
        # Codex: a block's lists share its sources' records, so they go with it.
        self.make()
        path = self.root / 'built.json'
        path.write_text(json.dumps([fx.npc('bob', 'Bob')], indent=2), encoding='utf-8')
        outside = generate.record_list(self.tree, 'ed', path)
        with mod_source_lib.held():
            first = generate.record_list(self.tree, 'ed', path)
            self.assertIsNot(first[0], outside[0])
            self.assertIs(generate.record_list(self.tree, 'ed', path)[0], first[0])
            self.assertEqual(len(mod_source_lib.HELD_LISTS or {}), 1)
        self.assertIsNone(mod_source_lib.HELD_LISTS)
        self.assertIs(generate.record_list(self.tree, 'ed', path)[0], outside[0])


class CatalogTests(Fixture):
    """plan/261126-1044/D11: a Lua context's English catalog joins the pin,
    and the build holds the layer's Spanish catalog to it."""

    CATALOG = 'l10n/Ctx/en.yaml'
    ENGLISH = 'Hello: "Hello, {name}"\nBye: "Bye"\n'

    def pin_catalog(self, folder: str = '') -> Path:
        """Put the English catalog in the source folder, under `folder`
        when given (an unpacked download), and pin it."""
        path = self.tree.source('ed') / folder / self.CATALOG
        write(path, self.ENGLISH)
        pin = mod_source_lib.pin_of(self.tree, 'ed')
        mod_source_lib.write_pin(self.tree.place('ed', 'mod-source'), dataclasses.replace(
            pin, files={self.CATALOG: mod_source_lib.file_sha(path)}))
        return path

    def spanish(self, text: str, context: str = 'Ctx') -> None:
        write(self.tree.place('ed', 'l10n') / context / 'es.yaml', text)

    def build(self) -> tuple[int, str]:
        err = io.StringIO()
        with patch.dict(os.environ, {'TES3CONV': 'cp'}), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            code = generate.build(self.tree, 'ed')
        return code, err.getvalue()

    def test_a_pinned_catalog_is_held_to_its_sha256_as_the_plugin_is(self) -> None:
        self.make()
        path = self.pin_catalog('Data Files')
        self.assertEqual(mod_source_lib.pin_of(self.tree, 'ed').files,
                         {self.CATALOG: mod_source_lib.file_sha(path)})
        self.assertEqual(mod_source_lib.catalogs(self.tree, 'ed'), {'Ctx': path})
        self.assertEqual(mod_source.problems(self.tree, 'ed')[0], [])
        mod_source_lib.load(self.tree, 'ed')
        write(path, self.ENGLISH + 'New: "New"\n')
        self.assertIn('has sha256', mod_source.problems(self.tree, 'ed')[0][0])
        with self.assertRaisesRegex(mod_source_lib.SourceError, 'en.yaml has sha256'):
            mod_source_lib.load(self.tree, 'ed')
        self.assertEqual(self.build()[0], 1)
        path.unlink()
        with self.assertRaisesRegex(mod_source_lib.SourceError,
                                    'l10n/Ctx/en.yaml of Mod.ESP 1.0 is missing'):
            mod_source_lib.load(self.tree, 'ed')

    def test_two_copies_under_unpacked_folders_are_refused(self) -> None:
        # The pin could not say which one it checks; a copy at the data
        # path itself, where `fetch` puts it, is the one.
        self.make()
        self.pin_catalog('A')
        write(self.tree.source('ed') / 'B' / self.CATALOG, self.ENGLISH)
        with self.assertRaisesRegex(mod_source_lib.SourceError, '2 copies of l10n/Ctx/en.yaml'):
            mod_source_lib.catalogs(self.tree, 'ed')
        write(self.tree.source('ed') / self.CATALOG, self.ENGLISH)
        self.assertEqual(mod_source_lib.catalogs(self.tree, 'ed'),
                         {'Ctx': self.tree.source('ed') / self.CATALOG})

    def test_a_repin_adds_a_file_and_hashes_each_from_the_new_plugins_folder(self) -> None:
        self.make()
        plugin = self.tree.source('ed') / fx.MOD
        catalog = write(self.tree.source('ed') / self.CATALOG, self.ENGLISH)
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(mod_source_lib.repin(self.tree, 'ed', plugin, None, None, None,
                                                  files=[self.CATALOG]), 0)
        self.assertIn(f'file added {self.CATALOG}', out.getvalue())
        self.assertEqual(mod_source_lib.pin_of(self.tree, 'ed').files,
                         {self.CATALOG: mod_source_lib.file_sha(catalog)})
        write(catalog, self.ENGLISH + 'New: "New"\n')
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(mod_source_lib.repin(self.tree, 'ed', plugin, None, None, None), 0)
        self.assertIn(f'file changed {self.CATALOG}', out.getvalue())
        self.assertEqual(mod_source_lib.pin_of(self.tree, 'ed').files,
                         {self.CATALOG: mod_source_lib.file_sha(catalog)})
        catalog.unlink()
        with contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(mod_source_lib.repin(self.tree, 'ed', plugin, None, None, None), 1)
        self.assertIn('the pin holds l10n/Ctx/en.yaml', err.getvalue())

    def test_the_build_fails_on_a_catalog_whose_keys_or_placeholders_differ(self) -> None:
        # A draft too: OpenMW drops a context whose catalog does not load.
        self.make(draft=True)
        self.pin_catalog()
        code, err = self.build()
        self.assertEqual(code, 1)
        self.assertIn('Ctx/es.yaml: -: missing: the pin holds the English catalog of Ctx', err)
        self.spanish('Hello: "Hola, {nombre}"\nAdios: "Adiós"\n')
        self.spanish('Key: "Valor"\n', 'Other')
        problems = {(Path(p.path).parent.name, p.key, p.kind)
                    for p in catalogs.problems(self.tree, 'ed')}
        self.assertEqual(problems, {('Ctx', 'Bye', 'missing'), ('Ctx', 'Adios', 'extra'),
                                    ('Ctx', 'Hello', 'placeholder'), ('Other', '', 'extra')})
        self.assertEqual(self.build()[0], 1)
        (self.tree.place('ed', 'l10n') / 'Other' / 'es.yaml').unlink()
        # A renamed argument alone fails: the script supplies only `name`.
        self.spanish('Hello: "Hola, {nombre}"\nBye: "Bye"\n')
        code, err = self.build()
        self.assertEqual(code, 1)
        self.assertIn('Hello: placeholder: an argument is renamed', err)
        self.spanish('Hello: "Hola, {name}"\nBye: "Bye"\n')
        code, err = self.build()
        self.assertEqual(code, 0, err)
        self.assertIn('Bye: english: identical to the English', err)

    def test_a_download_places_its_pinned_catalog_and_refuses_another(self) -> None:
        # The catalog is checked in the download, before anything is placed.
        self.make()
        catalog = self.pin_catalog()
        plugin = self.tree.source('ed') / fx.MOD
        folder = self.root / 'download' / 'Data'
        write(folder / self.CATALOG, self.ENGLISH + 'New: "New"\n')
        shutil.copyfile(plugin, folder / fx.MOD)
        shutil.rmtree(self.tree.source('ed'))
        with contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(mod_source_lib.fetch(self.tree, 'ed', folder.parent, None), 1)
        self.assertIn('l10n/Ctx/en.yaml of the download is not the pinned one', err.getvalue())
        self.assertFalse(self.tree.source('ed').exists())
        write(folder / self.CATALOG, self.ENGLISH)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(mod_source_lib.fetch(self.tree, 'ed', folder.parent, None), 0)
        self.assertEqual(catalog.read_text(encoding='utf-8'), self.ENGLISH)
        self.assertEqual(mod_source.problems(self.tree, 'ed')[0], [])

    def test_lint_pairs_a_catalog_key_with_the_mods_own_english(self) -> None:
        # FU18: not OpenMW's catalogs, which hold no mod context.
        self.make()
        self.pin_catalog()
        self.spanish('Hello: "Hola, {name}"\nBye: "Adiós"\n')
        rows = glossary.l10n_rows(self.tree, ['ed'], str(self.root / 'no-openmw'))
        self.assertEqual([(row['id'], row['en'], row['es']) for row in rows],
                         [('Ctx:Hello', 'Hello,  ', 'Hola,  '), ('Ctx:Bye', 'Bye', 'Adiós')])
        self.spanish('Key: "Valor"\n', 'Other')
        with self.assertRaisesRegex(ValueError, 'no English l10n for Other: ed pins none'):
            glossary.l10n_rows(self.tree, ['ed'])

    def test_a_context_of_the_layers_own_is_held_to_its_own_english(self) -> None:
        # The text of the layer's own Lua (tools/mods/guard.py): its English
        # sits beside its Spanish, never over a pinned context's.
        self.make()
        self.pin_catalog()
        self.spanish('Hello: "Hola, {name}"\nBye: "Adiós"\n')
        own = write(self.tree.place('ed', 'l10n') / 'Mine' / 'en.yaml', 'Warn: "Hi {file}"\n')
        self.assertEqual(catalogs.english(self.tree, 'ed'),
                         {'Ctx': self.tree.source('ed') / self.CATALOG, 'Mine': own})
        problems = {(Path(p.path).parent.name, p.key, p.kind)
                    for p in catalogs.problems(self.tree, 'ed')}
        self.assertEqual(problems, {('Mine', '', 'missing')})
        self.spanish('Warn: "Hola {archivo}"\n', 'Mine')
        problems = {(Path(p.path).parent.name, p.key, p.kind)
                    for p in catalogs.problems(self.tree, 'ed')}
        self.assertEqual(problems, {('Mine', 'Warn', 'placeholder')})
        self.spanish('Warn: "Hola {file}"\n', 'Mine')
        self.assertEqual(catalogs.problems(self.tree, 'ed'), [])
        rows = glossary.l10n_rows(self.tree, ['ed'], str(self.root / 'no-openmw'))
        self.assertIn(('Mine:Warn', 'Hi  ', 'Hola  '),
                      [(row['id'], row['en'], row['es']) for row in rows])
        write(self.tree.place('ed', 'l10n') / 'Ctx' / 'en.yaml', self.ENGLISH)
        problems = {(Path(p.path).parent.name, p.kind)
                    for p in catalogs.problems(self.tree, 'ed')}
        self.assertEqual(problems, {('Ctx', 'shadow')})


class CoverageTests(Fixture):
    """PO5: every visible string has one row and the plugin is exactly the source's."""

    def run_check(self) -> list[str]:
        return mod_coverage.problems(self.tree, 'ed')[0]

    def test_the_fixture_is_covered(self) -> None:
        self.make()
        self.write_built()
        self.assertEqual(self.run_check(), [])

    def test_a_string_with_neither_own_nor_partner_and_an_own_with_no_string_fail(
            self) -> None:
        self.make(store=[fx.own('Npc', 'ghost', {'name': 'Ghost'}, name='Fantasma')])
        self.write_built([])
        problems = self.run_check()
        self.assertIn("Header: description: no Spanish of ours for 'A mod.' (english "
                      f"{mod_store.fingerprint('A mod.')}) and the parent has no partner",
                      problems)
        self.assertIn('Npc.json record 1 (Npc ghost): name names no string of the source '
                      f"(english {mod_store.fingerprint('Ghost')})", problems)

    def test_a_store_file_out_of_canonical_order_fails_until_normalized(self) -> None:
        """Why it exists: a topic rename and a hand edit left TR's and PfP's
        Dialogue.json out of the order every store writer gives, and no
        check saw it, so the next canonical write moved hundreds of lines."""
        self.make(store=[fx.own('Npc', 'b', {'name': 'B'}, name='Be'),
                         fx.own('Npc', 'a', {'name': 'A'}, name='A')])
        path = self.tree.place('ed', 'plugins') / 'Npc.json'
        records = json.loads(path.read_text(encoding='utf-8'))
        self.assertEqual([r['id'] for r in records], ['a', 'b'])
        problem = ('store: Npc.json is not in canonical order; run python3 -m '
                   'tools.mods.store normalize --layer ed')
        self.assertNotIn(problem, self.run_check())
        write(path, json.dumps(records[::-1], indent=2, ensure_ascii=False) + '\n')
        self.assertIn(problem, self.run_check())
        with patch('sys.stdout', new=io.StringIO()):
            mod_store.normalize(self.tree, 'ed')
        self.assertNotIn(problem, self.run_check())

    def test_a_repin_that_changes_an_owned_english_makes_it_stale(self) -> None:
        self.make(draft=True, store=[fx.header_own(fx.source()), fx.own(
            'DialogueInfo', 'k2', {'text': 'Kept two.'}, text='Dos.', _topic='kept')])
        records = fx.source()
        records[8]['text'] = 'Kept two, fixed.'
        fx.write_source(self.tree, 'ed', records)
        self.assertIn('refused DialogueInfo:kept:k2: stale own string', self.run_check())

    def test_a_core_row_whose_english_moved_fails(self) -> None:
        self.make()
        self.write_built()
        english = fx.english()
        english[7]['text'] = 'Rumor B, as core now reads it.'
        write(self.tree.english(fx.MASTER), json.dumps(english))
        self.assertTrue(any("DialogueInfo:rumors:b: text: no Spanish of ours" in line
                            and 'Rumor B, as core now reads it.' in line
                            for line in self.run_check()))

    def test_an_extra_record_in_the_plugin_fails(self) -> None:
        self.make()
        built = self.generate() + [fx.script('stray')]
        self.write_built(built)
        problems = self.run_check()
        self.assertIn('the plugin holds Script:stray, which no source record maps to', problems)


class RestoreFilterTests(Fixture):
    """tools/mods/overrides.py `restore-filter` (TOOL-0918): the plugin puts
    the parent's filter back in one slot of a line the mod changes. Why it
    exists: Rebirth's patch turns PcSex 1 into PcSex 0 on three greetings,
    so men hear "¿Sí, señora?"."""

    LEVEL = dict(fx.pc_sex(3, 1), function='PcLevel', comparison='Greater')
    HERS = [fx.pc_sex(1, 0), LEVEL]
    MODS = [fx.pc_sex(0, 0), fx.not_cell('Hallway', 2)]

    def setup(self, change: str = 'restore-filter 0', mods: list[Record] | None = None,
              theirs: list[Record] | None = None, line: str = 'k2',
              digest: str | None = None, core: dict[str, list[Record]] | None = None,
              **extra: Any) -> list[Record]:
        """Core's k2 with the filters `theirs`, the mod's with `mods`, and a
        row on the mod's INFO `line`, pinned to both unless `digest` is given."""
        mods = self.MODS if mods is None else mods
        theirs = self.HERS if theirs is None else theirs
        records = fx.source()
        records[8].update(copy.deepcopy({'filters': mods, **extra}))
        if core is None:
            core = fx.core()
            core['04_Dialogue/0002_kept.json'][2]['filters'] = copy.deepcopy(theirs)
        if line != 'k2':
            records.append(fx.info(line, 'k2', 'New.', filters=copy.deepcopy(mods)))
        self.make(records=records, core_files=core)
        slot = [f for f in theirs if f['index'] == int(change[-1])]
        write(self.tree.place('ed', 'deviations'), '# Deviations\n\n' + OverrideTests.ENTRY)
        write(self.tree.place('ed', 'overrides'), '# ' + '\t'.join(overrides.COLUMNS) + '\n'
              + '\t'.join((f'DialogueInfo:kept:{line}', change,
                           digest or overrides.restore_fingerprint(mods, slot),
                           'DEV-ED-1: a test row')) + '\n')
        return records

    def test_the_parents_filter_returns_and_the_mods_others_stay(self) -> None:
        records = self.setup()
        built = self.passes()
        line = self.by_id(built)['k2']
        self.assertEqual(line['filters'], [fx.pc_sex(1, 0), fx.not_cell('Hallway', 2)])
        self.assertEqual((line['text'], line['speaker_class']), ('Dos.', 'Scout'))
        nobody = audience.Npcs(frozenset(), frozenset())
        self.assertEqual([audience.shown(audience.audience(rec, nobody))
                          for rec in (records[8], line)], ['male', 'female'])
        tally: collections.Counter[str] = collections.Counter()
        self.assertEqual(check_esm_reverts.mod_findings('ed', tally), [])
        self.assertEqual(tally['override DEV-ED-1'], 1)
        # The declared filter is held: the mod's own in its place is a finding.
        line['filters'] = copy.deepcopy(self.MODS)
        self.write_built(built)
        self.assertEqual([(f.id, f.field) for f in check_esm_reverts.mod_findings('ed')],
                         [('k2', '.filters')])

    def test_a_slot_the_mod_empties_takes_the_parents_filter_in_its_place(self) -> None:
        self.setup('restore-filter 1')
        self.assertEqual(self.by_id(self.passes())['k2']['filters'],
                         [fx.pc_sex(0, 0), self.LEVEL, fx.not_cell('Hallway', 2)])

    def test_a_row_with_nothing_to_restore_stops_the_build(self) -> None:
        for name, kwargs, wanted in (
                ('new line', {'line': 'n1'}, 'the parent has no such line'),
                ('empty slot', {'change': 'restore-filter 3'}, 'the parent has no filter in slot 3'),
                ('same filter', {'mods': self.HERS}, "is the parent's already"),
                ('deleted line', {'flags': 'DELETED'}, 'the mod deletes the line'),
                ('no such slot', {'change': 'restore-filter 6'}, 'change must be'),
                ('no such record', {'line': 'k9'}, '')):
            with self.subTest(name):
                self.setup(**kwargs)
                if name == 'no such record':
                    fx.write_source(self.tree, 'ed', fx.source())
                    wanted = 'names no record'
                self.assertIn(wanted, self.error())

    def test_a_change_of_either_side_refuses_the_row(self) -> None:
        written = overrides.restore_fingerprint(self.MODS, [fx.pc_sex(1, 0)])
        for name, kwargs in (('mod', {'mods': self.MODS[:1]}),
                             ('parent', {'theirs': [fx.pc_sex(2, 0)]})):
            with self.subTest(name):
                self.setup(digest=written, **kwargs)
                self.assertIn('check DEV-ED-1 again', self.error())

    def test_two_rows_never_change_one_slot(self) -> None:
        self.setup()
        path = self.tree.place('ed', 'overrides')
        write(path, path.read_text(encoding='utf-8') + '\t'.join((
            'DialogueInfo:kept:k2', 'drop-filter 0', overrides.filters_fingerprint(self.MODS),
            'DEV-ED-1: a test row')) + '\n')
        self.assertIn('another row changes slot 0', self.error())

    def test_the_filter_of_the_parents_own_split_is_none_to_restore(self) -> None:
        # The build gives each half its PcSex itself (Generator.split).
        self.setup('restore-filter 5', theirs=[fx.pc_sex(0)], core=SexSplitTests.core())
        self.assertIn('the parent has no filter in slot 5', self.error())

    def test_the_keys_follow_the_declared_filters(self) -> None:
        """The mod's PcSex keeps its line whole over split donors; with the
        parent's filter back the line tests none, so the build splits it as
        its donors, and the checks must expect the twin."""
        clip = DonorSplitTests.CLIP
        core = fx.core()
        level = [dict(self.LEVEL, index=0)]
        core['04_Dialogue/0002_kept.json'] = [
            fx.topic('kept'),
            fx.info('k1', '', 'Uno.', 'k1F', sound_path=clip, filters=[fx.pc_sex(0)]),
            fx.info('k1F', 'k1', 'Una.', 'k2', sound_path='Vo\\a\\m\\X1F.mp3',
                    filters=[fx.pc_sex(1)]),
            fx.info('k2', 'k1F', 'Dos.', filters=level)]
        self.setup(mods=[fx.pc_sex(1, 0)], theirs=level, core=core,
                   text='Kept one.', sound_path=clip)
        built = self.passes()
        lines = self.by_id(built)
        self.assertEqual([(lines[r]['text'], lines[r]['filters']) for r in ('k2', 'k2F')],
                         [('Uno.', level + [fx.pc_sex(0)]), ('Una.', level + [fx.pc_sex(1)])])
        self.assertEqual(self.order(built, 'kept'), ['k1', 'k1F', 'k2', 'k2F'])

    def test_the_rows_command_writes_a_row_the_build_takes(self) -> None:
        self.setup()
        path = self.tree.place('ed', 'overrides')
        written = path.read_text(encoding='utf-8')
        write(path, written.splitlines()[0] + '\n')
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(overrides.main([
                'overrides', 'rows', '--layer', 'ed', '--change', 'restore-filter 0',
                '--note', 'DEV-ED-1: a test row', '--write', 'k2']), 0)
        self.assertEqual(path.read_text(encoding='utf-8'), written)


class InheritedTests(Fixture):
    """docs/plans/impl/261104-1048-pfp-clip-partners.md: the checks on a new
    line that takes the Spanish of core's lines on its clip with its English
    (PO7 and PO10 without splits)."""
    CLIP = 'Vo\\a\\m\\X1.mp3'
    ENTRY = OverrideTests.ENTRY

    def setup_line(self, text: str = 'Kept one.', k1: str = 'Uno.', choice: bool = False,
                   store: list[Record] | None = None, filters: list[Record] | None = None,
                   o1: str | None = None) -> list[Record]:
        """Core's k1 says `k1` on CLIP; the mod adds n1 on that recording,
        saying `text`, with a Choice "Sure" when `choice` and our Spanish
        literal for it. With `o1`, core's o1 of a topic `other` says k1's
        English on CLIP in `o1`."""
        core = fx.core()
        core['04_Dialogue/0002_kept.json'] = [
            fx.topic('kept'), fx.info('k1', '', k1, 'k2', sound_path=self.CLIP),
            fx.info('k2', 'k1', 'Dos.')]
        if o1 is not None:
            core['04_Dialogue/0003_other.json'] = [
                fx.topic('other'), fx.info('o1', '', o1, sound_path=self.CLIP)]
        records = fx.source() + [fx.info('n1', 'k2', text, sound_path=self.CLIP,
                                         filters=filters or [],
                                         script_text='Choice "Sure" 1' if choice else '')]
        own = [fx.own('DialogueInfo', 'n1', literals={'script_text': {'Sure': 'Claro'}},
                      _topic='kept')] if choice else []
        self.make(records=records, core_files=core,
                  store=[fx.header_own(records)] + own + (store or []))
        if o1 is not None:
            english = fx.english() + [fx.topic('other'), fx.info('o1', '', 'Kept one.')]
            write(self.tree.english(fx.MASTER), json.dumps(english))
            topics = self.tree.place('core', 'topics')
            write(topics, topics.read_text(encoding='utf-8')
                  + f'{fx.MASTER}\tTopic\tother\tother\t\n')
        return records

    def verdicts(self, rows: list[tuple[str, str, str, str]]) -> None:
        """Core's verdict rows: (id, topic, text, verdict)."""
        write(self.tree.place('core', 'player-sex-reviewed'), '\n'.join(review.HEAD) + '\n' + ''.join(
            f'{fx.PLUGIN_DIR}\t{iid}\t{topic}\tTopic\t{review.review_hash(text, [], "Topic")}\t{verdict}'
            '\tsweep\t' + ('ella\taddress noun\tfor her' if verdict == review.TWIN else '\t\t')
            + '\n' for iid, topic, text, verdict in rows))

    CORE_ROWS = [('k2', 'kept', 'Dos.', review.NONE), ('A2', 'rumores', 'Rumor A es.', review.NONE),
                 ('b', 'rumores', 'Rumor B es.', review.NONE)]

    def scanned(self) -> scan.Scan:
        self.passes()
        return scan.scan('ed', set())

    def test_the_line_passes_the_checks_and_takes_its_donors_verdict(self) -> None:
        self.setup_line()
        self.verdicts(self.CORE_ROWS + [('k1', 'kept', 'Uno.', review.NONE)])
        found = self.scanned()
        self.assertEqual((found.classes[scan.NONE], found.unreviewed), (4, []))
        # The line has no row of its own: one is stale.
        write(self.tree.place('ed', 'player-sex-reviewed'), '\n'.join(review.HEAD) + '\n'
              + f'{fx.MOD}\tn1\tkept\tTopic\t{review.review_hash("Uno.", [], "Topic")}\tnone\tsweep'
              '\t\t\t\n')
        self.assertEqual([row.id for row in scan.scan('ed', set()).stale_reviewed], ['n1'])

    def own_row(self, text: str) -> None:
        """The layer's own none row on n1, for `text`."""
        write(self.tree.place('ed', 'player-sex-reviewed'), '\n'.join(review.HEAD) + '\n'
              + f'{fx.MOD}\tn1\tkept\tTopic\t{review.review_hash(text, [], "Topic")}\tnone\tsweep'
              '\t\t\t\n')

    def test_a_line_whose_donors_give_no_verdict_takes_its_own_current_row(self) -> None:
        # A donor with no row, as one in a layer with no table.
        self.setup_line()
        self.verdicts(self.CORE_ROWS)
        self.own_row('Uno.')
        found = self.scanned()
        self.assertEqual((found.classes[scan.NONE], found.unreviewed, found.stale_reviewed),
                         (4, [], []))

    def test_an_own_row_for_another_text_judges_no_donor_line(self) -> None:
        self.setup_line()
        self.verdicts(self.CORE_ROWS)
        self.own_row('Uno, antes.')
        found = self.scanned()
        self.assertEqual([u.rec['id'] for u in found.unreviewed], ['n1'])
        self.assertEqual([row.id for row in found.stale_reviewed], ['n1'])

    def test_the_donors_verdict_wins_over_the_lines_own_row(self) -> None:
        self.setup_line()
        self.verdicts(self.CORE_ROWS + [('k1', 'kept', 'Uno.', review.TWIN)])
        self.own_row('Uno.')
        found = self.scanned()
        self.assertEqual((found.classes[scan.NONE], found.classes[scan.CANDIDATE]), (3, 1))
        self.assertEqual([row.id for row in found.stale_reviewed], ['n1'])

    def test_the_scan_asks_again_when_the_donor_or_the_labels_change(self) -> None:
        self.setup_line(k1='Uno, otra vez.')
        self.verdicts(self.CORE_ROWS + [('k1', 'kept', 'Uno.', review.NONE)])
        self.assertEqual([u.rec['id'] for u in self.scanned().unreviewed], ['n1'])
        self.setup_line(choice=True)
        self.verdicts(self.CORE_ROWS + [('k1', 'kept', 'Uno.', review.NONE)])
        self.assertEqual([u.rec['id'] for u in self.scanned().unreviewed], ['n1'])

    def test_the_donors_must_agree_on_the_verdict(self) -> None:
        for verdict, unreviewed in ((review.NONE, []), (review.TWIN, ['n1'])):
            with self.subTest(verdict=verdict):
                self.setup_line(o1='Uno.')
                self.verdicts(self.CORE_ROWS + [('k1', 'kept', 'Uno.', review.NONE),
                                                ('o1', 'other', 'Uno.', verdict)])
                self.assertEqual([u.rec['id'] for u in self.scanned().unreviewed], unreviewed)

    def test_a_donor_s_verdict_is_its_winning_plugin_s(self) -> None:
        # Two successive versions of one donor id: the strings report names
        # the file the live record wins from, and only that plugin's row
        # counts, stale or with another verdict in the earlier plugin.
        self.setup_line()
        self.write_built()
        rows = [r for r in generate.read_strings(self.tree, 'ed') if r['id'] == 'n1']
        self.assertEqual(rows[0]['donor_files'], [f'{fx.PLUGIN_DIR}.esp'])
        current = review.review_hash('Uno.', [], 'Topic')

        def row(plugin: str, digest: str, verdict: str) -> review.Row:
            return review.Row(plugin, 'k1', 'kept', 'Topic', digest, verdict, 'sweep', '', '', '')
        donors = [('kept', 'k1', 'Later (es).esp')]
        plugins = ['Earlier (es)', 'Later (es)']
        # A file that names no plugin leaves the line unreviewed.
        both = review.Reviewed('', [row('Earlier (es)', current, review.NONE)])
        self.assertIsNone(scan.donor_verdict(both, plugins, [('kept', 'k1', 'Other.esp')],
                                             current))
        for earlier, verdict in ((row('Earlier (es)', 'stale', review.NONE), review.NONE),
                                 (row('Earlier (es)', current, review.TWIN), review.NONE)):
            with self.subTest(earlier=earlier.hash, verdict=earlier.verdict):
                table = review.Reviewed('', [earlier, row('Later (es)', current, review.NONE)])
                found = scan.donor_verdict(table, plugins, donors, current)
                self.assertEqual((found.plugin, found.verdict) if found else None,
                                 ('Later (es)', verdict))

    def declare(self, *rows: tuple[str, str, list[Record] | None]) -> None:
        """The layer's overrides: (change, filters, note) rows of n1."""
        write(self.tree.place('ed', 'deviations'), '# Deviations\n\n' + self.ENTRY)
        write(self.tree.place('ed', 'overrides'), '# ' + '\t'.join(overrides.COLUMNS) + '\n'
              + ''.join('\t'.join(('DialogueInfo:kept:n1', change,
                                   overrides.filters_fingerprint(filters), note)) + '\n'
                        for change, filters, note in rows))

    OURS = fx.own('DialogueInfo', 'n1', {'text': 'Kept one.'}, text='Uno, nuestro.',
                  _topic='kept')

    def test_an_own_text_row_keeps_our_spanish(self) -> None:
        # PO10: no D6 problem, and prune leaves it.
        self.setup_line(store=[self.OURS])
        self.declare(('own-text', None, 'DEV-ED-1: our words for it'))
        self.assertEqual(self.by_id(self.passes())['n1']['text'], 'Uno, nuestro.')
        done = generate.prune(self.tree, 'ed')
        self.assertEqual((done.fields, done.records), ([], []))
        self.assertIn((('DialogueInfo', 'kept', 'n1'), 'text'),
                      mod_store.read(self.tree, 'ed').fields)

    def test_an_own_text_row_with_no_donors_is_unused_beside_another_row(self) -> None:
        # PO10: the drop-filter row of the same record is used; this one is not.
        six = [dict(fx.pc_sex(0, 0), function='PcLevel', comparison='Greater')]
        ours = dict(self.OURS, _english={'text': mod_store.fingerprint('Something new.')})
        self.setup_line(text='Something new.', store=[ours], filters=six)
        self.declare(('drop-filter 0', six, 'DEV-ED-1: a test row'),
                     ('own-text', six, 'DEV-ED-1: our words for it'))
        error = self.error()
        self.assertIn('DialogueInfo:kept:n1 has no donors', error)
        self.assertNotIn('names no record', error)

    def test_an_own_text_row_needs_a_live_entry_and_current_english(self) -> None:
        self.setup_line(store=[self.OURS])
        self.declare(('own-text', None, 'DEV-ED-2: our words for it'))
        self.assertIn('DEV-ED-2 is no live entry', self.error())
        stale = dict(self.OURS, _english={'text': mod_store.fingerprint('Kept one, once.')})
        self.setup_line(store=[stale])
        self.declare(('own-text', None, 'DEV-ED-1: our words for it'))
        self.assertIn('stale own string', self.error())

    def test_once_the_clip_is_published_its_words_win(self) -> None:
        self.setup_line(store=[self.OURS])
        self.declare(('own-text', None, 'DEV-ED-1: our words for it'))
        clip = self.tree.place('core', 'audio') / 'a/m/X1.mp3'
        clip.parent.mkdir(parents=True, exist_ok=True)
        clip.write_bytes(b'mp3')
        error = self.error()
        self.assertIn("keeps the clip's text (plan D4), 'Uno.'", error)


class DonorSplitTests(Fixture):
    """docs/plans/impl/261104-1048-pfp-clip-partners.md D4 to D6: the checks
    on a new line split as core splits its donors (PO5 to PO7, PO12)."""
    CLIP = InheritedTests.CLIP
    SIX = OverrideTests.SIX

    def setup_line(self, filters: list[Record] | None = None,
                   store: list[Record] | None = None, split: bool = True,
                   donor: bool = False) -> list[Record]:
        """Core splits k1 ("Uno." / "Una." on CLIP, the twin on its own
        clip), or with `split` False has k1 alone; the mod adds n1 on that
        recording with k1's English, and with `donor` carries k1 too, so its
        plugin writes core's twin k1F."""
        core = fx.core()
        core['04_Dialogue/0002_kept.json'] = [
            fx.topic('kept'),
            fx.info('k1', '', 'Uno.', 'k1F', sound_path=self.CLIP, filters=[fx.pc_sex(0)]),
            fx.info('k1F', 'k1', 'Una.', 'k2', sound_path='Vo\\a\\m\\X1F.mp3',
                    filters=[fx.pc_sex(1)]),
            fx.info('k2', 'k1F', 'Dos.')] if split else [
            fx.topic('kept'), fx.info('k1', '', 'Uno.', 'k2', sound_path=self.CLIP),
            fx.info('k2', 'k1', 'Dos.')]
        records = fx.source() + [fx.info('n1', 'k2', 'Kept one.', sound_path=self.CLIP,
                                         filters=copy.deepcopy(filters or []))]
        if donor:
            records.insert(8, fx.info('k1', '', 'Kept one.', 'k2', sound_path=self.CLIP))
        self.make(records=records, core_files=core,
                  store=[fx.header_own(records)] + (store or []))
        return records

    def declare(self, change: str, filters: list[Record] | None) -> None:
        write(self.tree.place('ed', 'deviations'), '# Deviations\n\n' + OverrideTests.ENTRY)
        write(self.tree.place('ed', 'overrides'), '# ' + '\t'.join(overrides.COLUMNS) + '\n'
              + '\t'.join(('DialogueInfo:kept:n1', change,
                           overrides.filters_fingerprint(filters), 'DEV-ED-1: a test row'))
              + '\n')

    def test_the_split_passes_the_checks(self) -> None:
        # PO7: mapped_keys, load-order, esm-reverts and mod_pairs.
        records = self.setup_line()
        built = self.passes()
        lines = self.by_id(built)
        self.assertEqual([(lines[r]['text'], lines[r]['filters']) for r in ('n1', 'n1F')],
                         [('Uno.', [fx.pc_sex(0)]), ('Una.', [fx.pc_sex(1)])])
        self.assertEqual(generate.mapped_keys(Maps(self.tree, 'ed'), records[-1], records[7]),
                         [('DialogueInfo', 'kept', 'n1'), ('DialogueInfo', 'kept', 'n1f')])
        self.assertEqual(self.order(built, 'kept'), ['k1', 'k1F', 'k2', 'n1', 'n1F'])
        tally: collections.Counter[str] = collections.Counter()
        self.assertEqual(check_esm_reverts.mod_findings('ed', tally), [])
        # Each half's PcSex, and the twin's path plus F.
        self.assertEqual(tally['sex-split'], 3)
        table, index = player_sex.mod_pairs('ed')
        self.assertEqual([(row.male_id, row.state, row.note) for row in table.rows],
                         [('n1', 'accepted', 'split as its donors are (kept:k1F)')])
        self.assertEqual(player_sex.check(table, index), [])

    def test_the_twin_of_an_added_line_says_its_male_lines_english(self) -> None:
        # Regression: twin_drift read the twin n1F's English by its own id,
        # which no English record holds, so it left every female twin of a
        # line the mod adds out of its groups and their keep rows went stale.
        from tools.checks import twin_drift
        self.setup_line()
        self.passes()
        write(self.tree.aligned('core'), '\t'.join(
            ['type', 'id', 'field', 'en', 'es', 'match', 'topic', 'layer', 'scope',
             'en_sources', 'es_sources']) + '\n')
        table = twin_drift.mod_rows('ed')[0]
        self.assertEqual({row['id']: row['en'] for row in table if row['id'] in ('n1', 'n1F')},
                         {'n1': 'Kept one.', 'n1F': 'Kept one.'})

    def test_full_slots_refuse_unless_the_line_is_kept_whole(self) -> None:
        # R4, and an `unsplit` row lifts it: one line with the male half.
        self.setup_line(self.SIX)
        error = self.error()
        self.assertIn("its donors (kept:k1) are split by player sex, but the mod's filters fill "
                      'all 6 slots', error)
        self.assertIn('an `unsplit` row', error)
        self.declare('unsplit', self.SIX)
        built = self.passes()
        lines = self.by_id(built)
        self.assertNotIn('n1F', lines)
        self.assertEqual((lines['n1']['text'], lines['n1']['filters']), ('Uno.', self.SIX))
        strings = [s for s in generate.Generator(self.tree, 'ed').run().strings
                   if s.where.id == 'n1']
        self.assertEqual([(s.status, s.donors) for s in strings],
                         [(generate.INHERITED, (('kept', 'k1'),))])

    def test_a_line_kept_whole_needs_its_full_slots_verdict(self) -> None:
        # PO12: `mod_unsplit` takes core's split of the donors as the split
        # given up, and passes "Uno." only under a valid full-slots verdict.
        # The donor's twin, live in the plugin too, is core's, not the line's.
        self.setup_line(self.SIX, donor=True)
        self.declare('unsplit', self.SIX)
        self.passes()
        failing = ["it says 'Uno', which one half of the parent's split says and the other "
                   'does not']
        _table, index = player_sex.mod_pairs('ed')
        self.assertEqual([p.detail for p in player_sex.mod_unsplit('ed', index)], failing)
        write(self.tree.place('core', 'voice-provenance'),
              json.dumps({'a/m/X1.mp3': {'text': 'Uno.'}}))
        write(self.tree.place('ed', 'player-sex-reviewed'), '\n'.join(
            review.HEAD + ['\t'.join((fx.MOD, 'n1', 'kept', 'Topic',
                                      review.review_hash('Uno.', [], 'Topic'), review.FULL_SLOTS,
                                      'editor', '', '', 'DEC-0390(4)'))]) + '\n')
        self.assertEqual(player_sex.mod_unsplit('ed', index), [])
        # A live twin of the line's own would split it after all.
        built = self.generate()
        at = next(n for n, r in enumerate(built) if r.get('id') == 'n1')
        built.insert(at + 1, dict(copy.deepcopy(built[at]), id='n1F', prev_id='n1'))
        self.write_built(built)
        _table, twinned = player_sex.mod_pairs('ed')
        self.assertIn('its twin n1F is live',
                      [p.detail for p in player_sex.mod_unsplit('ed', twinned)])
        self.write_built()
        # The scan reads the line's own row, which prune keeps.
        found = scan.scan('ed', set())
        self.assertNotIn('n1', [u.rec['id'] for u in found.unreviewed])
        self.assertEqual((found.full_slots, found.classes[scan.FULL_SLOTS]), ([], 1))
        self.assertEqual(generate.prune(self.tree, 'ed').verdicts, [])

    def test_a_split_row_is_redundant_over_split_donors_and_refused_over_others(
            self) -> None:
        # D6, R7 and prune: the row goes, with our twin's entry.
        twin = fx.own('DialogueInfo', 'n1F', {'text': 'Kept one.'}, text='Una, nuestra.',
                      _topic='kept')
        self.setup_line(store=[twin])
        self.declare('split', None)
        error = self.error()
        self.assertIn('the split row is redundant', error)
        self.assertIn("takes the Spanish of the parent's lines on its clip", error)
        done = generate.prune(self.tree, 'ed')
        self.assertEqual((done.splits, done.fields), (['DialogueInfo:kept:n1'],
                                                      ['DialogueInfo:kept:n1f text']))
        self.assertEqual(overrides.read(self.tree, 'ed').rows, {})
        self.assertEqual(self.by_id(self.passes())['n1F']['text'], 'Una.')
        again = generate.prune(self.tree, 'ed')
        self.assertEqual((again.splits, again.fields), ([], []))
        # An own-text row is refused over split donors, naming them.
        self.setup_line(store=[twin])
        self.declare('own-text', None)
        error = self.error()
        self.assertIn('an own-text row, but the parent splits its donors (kept:k1)', error)
        self.assertNotIn('has no donors', error)
        # Over donors core does not split, the row is refused.
        self.setup_line(split=False)
        self.declare('split', None)
        self.assertIn('a split row, but the parent does not split its donors (kept:k1)',
                      self.error())


class MovedLineCheckTests(Fixture):
    """docs/plans/impl/261104-1048-pfp-clip-partners.md D4(b): the checks on a
    line paired by id that follows its donors' split, not its partner's
    (PO11)."""

    def setup_line(self, k1_split: bool, k2_split: bool, change: str = '',
                   store: list[Record] | None = None) -> list[Record]:
        """Core as tests/test_mod_voice.py#MovedLineTests has it; the mod
        moves k2 onto k1's clip with k1's English, and `change` declares an
        override row on it."""
        import test_mod_voice as voice
        records = voice.MovedLineTests.source()
        self.make(records=records, core_files=voice.MovedLineTests.core(k1_split, k2_split),
                  store=[fx.header_own(records)] + (store or []))
        if k2_split:
            write(self.tree.place('core', 'player-sex-pairs'), '\n'.join(
                player_sex.HEAD + [f'{fx.PLUGIN_DIR}\tk2\t\tm\tf\taccepted\tSplit for "ella".'])
                + '\n')
        if change:
            write(self.tree.place('ed', 'deviations'), '# Deviations\n\n' + OverrideTests.ENTRY)
            write(self.tree.place('ed', 'overrides'), '# ' + '\t'.join(overrides.COLUMNS) + '\n'
                  + '\t'.join(('DialogueInfo:kept:k2', change, overrides.filters_fingerprint([]),
                               'DEV-ED-1: a test row')) + '\n')
        return records

    def test_an_unsplit_partner_over_split_donors_splits_and_passes(self) -> None:
        records = self.setup_line(True, False)
        built = self.passes()
        lines = self.by_id(built)
        self.assertEqual([(lines[r]['text'], lines[r]['filters']) for r in ('k2', 'k2F')],
                         [('Uno.', [fx.pc_sex(0)]), ('Una.', [fx.pc_sex(1)])])
        self.assertEqual(generate.mapped_keys(Maps(self.tree, 'ed'), records[8], records[7]),
                         [('DialogueInfo', 'kept', 'k2'), ('DialogueInfo', 'kept', 'k2f')])
        self.assertEqual(self.order(built, 'kept'), ['k1', 'k1F', 'k2', 'k2F'])
        table, index = player_sex.mod_pairs('ed')
        self.assertEqual([(row.male_id, row.state, row.note) for row in table.rows],
                         [('k2', 'accepted', 'split as its donors are (kept:k1F)')])
        self.assertEqual(player_sex.check(table, index), [])

    def test_its_own_split_row_is_redundant_and_pruned(self) -> None:
        twin = fx.own('DialogueInfo', 'k2F', {'text': 'Kept one.'}, text='Una, nuestra.',
                      _topic='kept')
        self.setup_line(True, False, 'split', [twin])
        self.assertIn('the split row is redundant', self.error())
        done = generate.prune(self.tree, 'ed')
        self.assertEqual((done.splits, done.fields),
                         (['DialogueInfo:kept:k2'], ['DialogueInfo:kept:k2f text']))
        self.assertEqual(overrides.read(self.tree, 'ed').rows, {})
        self.assertEqual(self.by_id(self.passes())['k2F']['text'], 'Una.')
        again = generate.prune(self.tree, 'ed')
        self.assertEqual((again.splits, again.fields), ([], []))

    def test_a_split_partner_over_unsplit_donors_stays_whole_and_passes(self) -> None:
        # Its copy goes as under an `unsplit` row, and core's pair row for it
        # asks for no twin.
        records = self.setup_line(False, True)
        built = self.passes()
        lines = self.by_id(built)
        self.assertEqual((lines['k2']['text'], lines['k2']['filters'], lines['k2F']['flags']),
                         ('Uno.', [], 'DELETED'))
        self.assertEqual(generate.mapped_states(Maps(self.tree, 'ed'), records[8], records[7]),
                         [(('DialogueInfo', 'kept', 'k2'), False),
                          (('DialogueInfo', 'kept', 'k2f'), True)])
        self.assertEqual(self.order(built, 'kept'), ['k1', 'k2'])
        table, index = player_sex.mod_pairs('ed')
        self.assertEqual(table.rows, [])
        self.assertEqual(player_sex.check(table, index), [])

    def test_its_unsplit_row_is_redundant_and_pruned(self) -> None:
        self.setup_line(False, True, 'unsplit')
        self.assertIn('the unsplit row is redundant', self.error())
        done = generate.prune(self.tree, 'ed')
        self.assertEqual(done.splits, ['DialogueInfo:kept:k2'])
        self.assertEqual(overrides.read(self.tree, 'ed').rows, {})
        self.passes()
        self.assertEqual(generate.prune(self.tree, 'ed').splits, [])

    def test_a_split_partner_over_split_donors_keeps_one_pair_row(self) -> None:
        self.setup_line(True, True)
        built = self.passes()
        lines = self.by_id(built)
        self.assertEqual([lines[r]['text'] for r in ('k2', 'k2F')], ['Uno.', 'Una.'])
        table, index = player_sex.mod_pairs('ed')
        self.assertEqual([(row.male_id, row.state, row.note) for row in table.rows],
                         [('k2', 'accepted', 'split as its donors are (kept:k1F)')])
        self.assertEqual(player_sex.check(table, index), [])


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
        self.assertEqual(list(runner.commands_for('ed')), ['align', 'build', 'publication', *mods])

    def test_the_root_run_holds_the_bundles_set_and_a_head_run_its_own(self) -> None:
        # plan/261126-1044/D5, D13: the TR layers are checked as a set of
        # their own, never in core's run, nor read by core's errata. Core's
        # run only writes what each of their games makes of its rows, which
        # its linkmap reads (TOOL-0836).
        self.make(extra=[Declared('td', parent='core', mod='T.esm', bundle=False),
                         Declared('tr', parent='td', mod='R.esm')])
        self.assertEqual(list(runner.commands_for('core')),
                         [*runner.layer_commands('core'), *runner.mod_commands('ed'),
                          'td:linkmap-below', 'tr:linkmap-below'])
        head = runner.commands_for('td')
        self.assertLessEqual({*runner.mod_commands('td'), *runner.mod_commands('tr')}, set(head))
        # It builds the bundle's layers its clash check reads, and checks none
        # (plan/261126-1044/D14).
        self.assertEqual([name for name in head if name.startswith('ed' + runner.SEP)],
                         ['ed:mod-source', 'ed:build'])
        # A layer's own run still holds only its set below it.
        self.assertFalse([name for name in runner.commands_for('tr')
                          if name.startswith('td' + runner.SEP)
                          and runner.base_name(name) not in runner.CHAIN_JOBS])
        # Core's basis keeps every layer's files: its tree-wide checks
        # (`deviations`, `reasons`, `cites`) read them all.
        declared = {(self.tree.layer(name).home / layout.DECLARATION)
                    .relative_to(self.tree.root).as_posix() for name in ('td', 'tr')}
        self.assertLessEqual(declared, set(runner.basis(self.tree, 'core')))
        self.assertLessEqual(declared, set(runner.basis(self.tree, 'td')))
        self.assertEqual(set(runner.fingerprint(self.tree, 'core')['sources']), {'ed'})
        self.assertEqual(set(runner.fingerprint(self.tree, 'td')['sources']), {'ed', 'td', 'tr'})
        # Core's errata and its whole-set builds read `ed` and no layer of
        # the TR set.
        write(generate.built_json(self.tree, 'ed'), '[]')
        self.assertEqual([name for name, _records in errata.mod_plugins('core')], ['ed'])
        write(self.tree.place('core', 'errata'), '')
        outside = {str(self.tree.out(name)) for name in ('td', 'tr')}
        self.assertEqual({str(Path(p).parent) for p in runner.declared_outputs(
            self.tree, 'core', runner.ERRATA_BUILD)} & outside, set())
        self.assertEqual({str(p.parent) for p in inspector.with_erratas(
            self.tree, 'core', str(self.root))} & outside, set())
        self.assertEqual([build.origins for build in script_compile.builds(
            self.tree, 'core', str(self.root))], [('core',), ('core', 'ed')])

    def test_a_head_run_builds_and_judges_its_sets_erratas(self) -> None:
        # plan/261126-1044/FU9: core's run builds the bundle's erratas alone,
        # so the head's run builds its set's, and core's, which they master.
        self.make(extra=[Declared('td', parent='core', mod='T.esm', bundle=False),
                         Declared('tr', parent='td', mod='R.esm')])
        self.assertNotIn('td:errata-build', runner.commands_for('td'))
        write(self.tree.place('core', 'errata'), '')
        active = runner.commands_for('td')
        jobs = [runner.ERRATA_BUILD, runner.ERRATA_BASE, runner.AUDIENCE]
        self.assertLessEqual({f'td{runner.SEP}{job}' for job in jobs}, set(active))
        self.assertFalse([name for name in active if runner.base_name(name) in jobs
                          and not name.startswith('td' + runner.SEP)])
        self.assertEqual(active['td:errata-build'][-2:], ['--layer', 'td'])
        built = set(runner.after_of('td:errata-build', active))
        self.assertLessEqual({'build', 'td:build', 'td:pack', 'tr:build', 'tr:pack'}, built)
        for name in ('td:errata-base', 'td:audience', 'td:merge-order', 'td:script-compile',
                     'td:load-order', 'tr:load-order'):
            with self.subTest(name=name):
                self.assertIn('td:errata-build', runner.after_of(name, active))
        # It packs the bundle's overlays, whose sizes their erratas master.
        self.assertIn('ed:pack', built)
        # A member's own builds hold no errata.
        self.assertNotIn('td:errata-build', runner.after_of('tr:merge-order', active))
        # A member's own run builds the erratas its load-order replays.
        member = runner.commands_for('tr')
        self.assertEqual([name for name in member if runner.base_name(name) == runner.ERRATA_BUILD],
                         ['td:errata-build'])
        self.assertIn('td:errata-build', runner.after_of('tr:load-order', member))
        self.assertLessEqual({'ed:pack', 'td:pack', 'tr:build', 'tr:pack'},
                             set(runner.after_of('td:errata-build', member)))
        self.assertEqual([item.id for item in self.tree.errata_set('td')], ['td', 'tr'])
        for name in ('td', 'tr', 'ed'):
            write(generate.built_json(self.tree, name), '[]')
        self.assertEqual([name for name, _records in errata.mod_plugins('td')], ['td', 'tr'])
        # It writes the bundle's too, which its load-order replays.
        self.assertEqual({Path(p).parent.name for p in runner.declared_outputs(
            self.tree, 'td', 'td:errata-build')}, {'core', 'ed', 'td', 'tr'})
        self.assertEqual([item.id for item in errata.errata_layers(self.tree, 'td')],
                         ['ed', 'td', 'tr'])
        self.assertEqual([item.id for item in errata.errata_layers(self.tree, 'core')], ['ed'])
        # A member that heads nothing has no errata build of its own.
        with contextlib.redirect_stderr(io.StringIO()) as said:
            self.assertEqual(errata.build('tr'), 1)
        self.assertIn('heads no set', said.getvalue())

    def test_a_line_outside_the_bundles_set_is_heard_among_its_own_builds(self) -> None:
        # plan/261126-1044/D13: `just ctx` and a batch item still show who
        # hears a TR line; a bundle layer's lines never see a TR build.
        self.make(extra=[Declared('td', parent='core', mod='T.esm', bundle=False),
                         Declared('tr', parent='td', mod='R.esm')])
        write(generate.built_json(self.tree, 'ed'), '[]')
        write(generate.built_json(self.tree, 'tr'), '[]')
        write(generate.built_json(self.tree, 'td'), json.dumps(
            [fx.topic('kept'), fx.info('k2', 'k1', 'Dos, de td.')]))
        key = {('kept', 'k2')}
        heard = audience.Hearing('td', key)
        self.assertEqual(heard.error, '')
        self.assertIn('td', heard.line('kept', 'k2') or '')
        self.assertNotIn('td', [build.name for build in audience.Hearing('ed', key).builds])

    def test_mod_jobs_wait_for_their_inputs(self) -> None:
        self.make()
        active = runner.commands_for('core')
        self.assertEqual(runner.after_of('ed:mod-source', active), ())
        # The records wait for the parent's alignment, not its plugin build;
        # the pack for both products it joins (plan/261105-0615/D3).
        self.assertEqual(runner.after_of('ed:build', active), ('align', 'ed:mod-source'))
        self.assertEqual(runner.after_of('ed:pack', active), ('build', 'ed:build'))
        for name in active:
            if name.startswith('ed:') and name not in ('ed:mod-source', 'ed:build', 'ed:pack'):
                reads = runner.base_name(name) in runner.PACK_READERS
                # Each mod layer's load-order replays the erratas.
                errata = runner.base_name(name) == 'load-order'
                # link-oracle reads the parent's built plugins.
                parent = runner.base_name(name) == runner.LINK_ORACLE
                # Every one waits for core's build, whose joined plugins
                # the mod's game loads (TOOL-0837).
                self.assertEqual(runner.after_of(name, active),
                                 ('align', 'build', 'ed:build',
                                  *(['ed:pack'] if reads else []),
                                  # It reads the English voice cache core's
                                  # box-says writes (TOOL-0838).
                                  *(['box-says'] if runner.base_name(name) == 'voice-text'
                                    else []),
                                  *([runner.ERRATA_BUILD] if errata else []),
                                  *(['ed:mod-source'] if runner.base_name(name)
                                    == runner.PHRASE_FORMS else [])), name)

    def test_every_mod_check_that_reads_the_plugin_file_waits_for_the_pack(self) -> None:
        # plan/261105-0615/PO4: a check reads the plugin file through
        # tools/checks/inspector.py, or a `.mrk` the pack writes through
        # tools/checks/link_oracle.py#loads (TOOL-0728); one that names
        # their helpers must wait. The modules' sources are the evidence,
        # as for BESIDE_ALIGN.
        self.make()
        readers = set()
        for name, command in runner.mod_commands('ed').items():
            if '-m' not in command or runner.base_name(name) in ('build', 'pack'):
                continue
            module = command[command.index('-m') + 1]
            source = (ROOT / (module.replace('.', '/') + '.py')).read_text()
            if any(word in source for word in ('spanish_order', 'mod_plugin', 'markup.SUFFIX')):
                readers.add(runner.base_name(name))
        self.assertEqual(readers, set(runner.PACK_READERS))

    def test_a_pack_reader_waits_for_its_mod_ancestors_packs(self) -> None:
        # TOOL-0728: RUN-A441's link-oracle on TR_Factions read the `.mrk`
        # before its pack rewrote it. Each pack reader of a layer on a mod
        # parent loads both layers' products, so it waits for both packs.
        self.make(extra=[Declared('td', parent='core', mod='T.esm', bundle=False),
                         Declared('tr', parent='td', mod='R.esm')])
        active = runner.commands_for('tr')
        for check in sorted(runner.PACK_READERS):
            after = runner.after_of(f'tr{runner.SEP}{check}', active)
            self.assertIn('td:pack', after, check)
            self.assertIn('tr:pack', after, check)

    def test_a_linkmap_waits_for_the_linkmaps_below_its_layer(self) -> None:
        # TOOL-0794: a layer's linkmap reads the file each game below it
        # writes (tools/links/linkmap.py#needed_below).
        self.make(extra=[Declared('td', parent='core', mod='T.esm', bundle=False),
                         Declared('tr', parent='td', mod='R.esm')])
        self.assertIn('ed:linkmap', runner.after_of('linkmap', runner.commands_for('core')))
        active = runner.commands_for('td')
        self.assertIn('tr:linkmap', runner.after_of('td:linkmap', active))
        for other in ('ed:linkmap', 'td:linkmap', 'linkmap'):
            self.assertNotIn(other, runner.after_of('td:linkmap', active))
        self.assertFalse({'td:linkmap', 'linkmap'} & set(runner.after_of('tr:linkmap', active)))

    def test_a_linkmap_waits_for_what_its_game_with_the_layers_it_loads_after_reads(
            self) -> None:
        # TOOL-0869: TD's set loads after `pp`; its games with pp read pp's
        # dump and build (tools/links/linkmap.py#with_orders).
        self.make(extra=[Declared('pp', parent='core', mod='P.esm'),
                         Declared('td', parent='core', mod='T.esm', bundle=False,
                                  after=['pp']),
                         Declared('tr', parent='td', mod='R.esm')])
        active = runner.commands_for('td')
        for job in ('td:linkmap', 'tr:linkmap'):
            self.assertLessEqual({'pp:mod-source', 'pp:build'},
                                 set(runner.after_of(job, active)), job)
        self.assertFalse({'pp:mod-source', 'pp:build'}
                         & set(runner.after_of('ed:linkmap', runner.commands_for('core'))))
        core = runner.commands_for('core')
        self.assertIn('pp:build', runner.after_of('tr:linkmap-below', core))

    def test_a_root_run_writes_each_game_outside_its_set_for_its_linkmap(self) -> None:
        # TOOL-0836: core's linkmap read TR's games one after another when
        # their files could not vouch. Its run writes each at once, each
        # job beside the others, and its linkmap reads them.
        self.make(extra=[Declared('td', parent='core', mod='T.esm', bundle=False),
                         Declared('tr', parent='td', mod='R.esm')])
        active = runner.commands_for('core')
        # One early hint for the whole missing set. Its records are
        # still outside core's rebuild.
        with contextlib.redirect_stdout(io.StringIO()) as output:
            plan = runner.Rebuild(self.tree, active)
        self.assertEqual(output.getvalue().count('just build-records td'), 1)
        self.assertEqual(plan.rebuilt(), ['ed'])
        jobs = ['td:linkmap-below', 'tr:linkmap-below']
        self.assertEqual([name for name in active
                          if runner.base_name(name) == runner.LINKMAP_BELOW], jobs)
        self.assertEqual(active['tr:linkmap-below'],
                         ['python3', '-m', 'tools.links.linkmap', 'below', '--layer', 'tr'])
        after = runner.after_of('linkmap', active)
        self.assertLessEqual({'ed:linkmap', *jobs}, set(after))
        for job in jobs:
            # Each reads core's alignment and build alone.
            self.assertEqual(runner.after_of(job, active), ('align', 'build'))
            # Core's linkmap runs though one failed: it computes that game.
            self.assertTrue(runner.order_only('linkmap', job))
        # A run that checks a game's own linkmap writes no such job for it.
        self.assertFalse([name for name in runner.commands_for('td')
                          if runner.base_name(name) == runner.LINKMAP_BELOW])
        self.assertFalse([name for name in runner.commands_for('ed')
                          if runner.base_name(name) == runner.LINKMAP_BELOW])

    def test_the_errata_plugin_is_built_after_the_mods(self) -> None:
        # DEC-0534: core's build, then the mod builds, then the errata's
        # build, which reads their plugins, then the errata checks.
        self.make()
        active = runner.commands_for('core')
        self.assertEqual(runner.after_of('ed:build', active), ('align', 'ed:mod-source'))
        self.assertEqual(runner.after_of(runner.ERRATA_BUILD, active),
                         ('build', 'ed:build', 'ed:pack'))
        self.assertEqual(runner.after_of('errata', active),
                         ('align', runner.ERRATA_BUILD))
        self.assertEqual(runner.after_of(runner.ERRATA_BASE, active),
                         (runner.ERRATA_BUILD,))
        self.assertEqual(runner.after_of(runner.AUDIENCE, active), (runner.ERRATA_BUILD,))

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

    def test_load_orders_and_fingerprints_share_only_an_unchanged_pin(self) -> None:
        self.make()
        path = self.tree.path('ed', 'mod-source')
        pin = mod_source_lib.read_pin(path)
        with patch.object(mod_source_lib, 'parse_pin', wraps=mod_source_lib.parse_pin) as parse:
            self.assertEqual(inspector.english_mod(self.tree, 'ed'), self.tree.source('ed') / fx.MOD)
            self.assertIsNotNone(runner.fingerprint(self.tree, 'core')['sources']['ed'])
            parse.assert_called_once()
        mod_source_lib.write_pin(path, dataclasses.replace(pin, file='New.ESP',
                                                          files={'extra/en.yaml': 'sha'}))
        self.assertEqual(inspector.english_mod(self.tree, 'ed'), self.tree.source('ed') / 'New.ESP')
        self.assertEqual(runner.fingerprint(self.tree, 'core')['sources'],
                         {'ed': None, 'ed:extra/en.yaml': None})
        with path.open('a') as handle:
            handle.write('bad = 1\n')
        with self.assertRaisesRegex(mod_source_lib.SourceError, 'fingerprints'):
            inspector.english_mod(self.tree, 'ed')

    def test_the_fingerprint_names_the_mod_source(self) -> None:
        self.make()
        before = runner.fingerprint(self.tree, 'core')['sources']
        self.assertEqual(set(before), {'ed'})
        self.assertIsNotNone(before['ed'])
        (self.tree.source('ed') / fx.MOD).write_bytes(b'changed')
        self.assertNotEqual(runner.fingerprint(self.tree, 'core')['sources'], before)
        (self.tree.source('ed') / fx.MOD).unlink()
        self.assertEqual(runner.fingerprint(self.tree, 'core')['sources'], {'ed': None})


class DonorTests(Fixture):
    """TOOL-0904 (docs/plans/impl/261113-1846-rebirth-layers.md D4, PO3):
    `ed` takes the own Spanish of its donor `gv`, a sibling on core, for a
    string neither its store nor core gives."""

    CHANGED = 'Kept two, changed.'
    ENTRY = '## DEV-{0}-1. A split (2026-12-23)\nSource: a.\nOurs: b.\nRecords: k2.\nWhy: c.\n'

    def line(self, text: str = 'Dos, donado.', english: str = CHANGED, rid: str = 'k2') -> Record:
        return fx.own('DialogueInfo', rid, {'text': english}, text=text, _topic='kept')

    def make_pair(self, given: list[Record], own: list[Record] | None = None,
                  records: list[Record] | None = None, back: bool = False,
                  **kwargs: Any) -> layout.Tree:
        """`ed` changes k2's English; its store holds `own` and its donor's
        `given`. With `back`, `ed` donates to `gv` too. The donor's English
        file is not in place: a build of the taker never needs it."""
        self.root = Path(tempfile.mkdtemp(dir=self.root))
        if records is None:
            records = fx.source()
            records[8]['text'] = self.CHANGED
        self.make(records=records, store=[fx.header_own(records), *(own or [])], donors=['gv'],
                  extra=[Declared('gv', parent='core', mod='Giver.esp', deviations='GV',
                                  donors=['ed'] if back else [])], **kwargs)
        fx.write_store(self.tree, 'gv', given)
        return self.tree

    def strings(self, layer: str = 'ed') -> dict[tuple[str, str], tuple[str, str]]:
        return {(s.where.id, s.field): (s.status, s.spanish)
                for s in generate.Generator(self.tree, layer).run().strings}

    def split(self, layer: str, change: str = 'split') -> None:
        tag = 'ED' if layer == 'ed' else 'GV'
        write(self.tree.place(layer, 'deviations'), '# Deviations\n\n' + self.ENTRY.format(tag))
        write(self.tree.place(layer, 'overrides'), '# ' + '\t'.join(overrides.COLUMNS) + '\n'
              + '\t'.join(('DialogueInfo:kept:k2', change, overrides.filters_fingerprint([]),
                           f'DEV-{tag}-1: a test row')) + '\n')

    def test_a_donors_entry_of_the_same_key_field_and_english_gives_its_spanish(self) -> None:
        records = fx.source()
        records[1] = fx.script('scr', 'MessageBox "Wake up."')
        records[8]['text'] = self.CHANGED
        records.insert(4, fx.npc('ann', 'Ann'))
        self.make_pair([self.line(), fx.own('Npc', 'ann', {'name': 'Ann'}, name='Ana'), fx.own(
            'Script', 'scr', literals={'text': {'Wake up.': '¡Despierta!'}})], records=records)
        built = self.by_id(self.passes())
        self.assertEqual((built['k2']['text'], built['ann']['name']), ('Dos, donado.', 'Ana'))
        self.assertIn('MessageBox "¡Despierta!"', built['scr']['text'])
        found = self.strings()
        for key in (('k2', 'text'), ('ann', 'name'), ('scr', 'text:literal')):
            self.assertEqual(found[key][0], generate.DONATED, key)
        # Its text is judged in this game, which the donor's checks never see.
        self.assertIn('k2', linkmap.own_texts(generate.read_strings(self.tree, 'ed')))

    def test_a_donors_clip_ships_where_our_lines_say_its_words(self) -> None:
        # TOOL-0922. Without `absent` the two load in one game, so the
        # player has the donor's clip already.
        def ships(recorded: str, ours: bool = False, tracked: bool = True,
                  absent: bool = True) -> list[str]:
            records = fx.source()
            records[8].update(text=self.CHANGED, sound_path='Vo\\a\\m\\X9.mp3')
            self.make_pair([self.line()], records=records)
            self.passes()
            clip = self.tree.place('gv', 'audio') / 'a/m/x9.mp3'
            write(clip, 'donor')
            if ours:
                write(self.tree.place('ed', 'audio') / 'a/m/X9.mp3', 'own')
            write(self.tree.place('gv', 'voice-provenance'), json.dumps(
                {'a/m/x9.mp3': {'tool': 'elevenlabs', 'text': recorded}}))
            subprocess.run(['git', 'init', '-q'], cwd=self.tree.root, check=True)
            if tracked:
                subprocess.run(['git', 'add', '.'], cwd=self.tree.root, check=True,
                               capture_output=True)
            folder = self.tree.root / 'folder'
            with (patch.object(mod_release, 'absent_donors', return_value=['gv'])
                  if absent else contextlib.nullcontext()):
                mod_release.copy_audio(self.tree, 'ed', folder)
            return sorted(p.read_text() for p in folder.rglob('*') if p.is_file())
        self.assertEqual(ships('Dos, donado.'), ['donor'])
        self.assertEqual(ships('Otra cosa.'), [])
        self.assertEqual(ships('Dos, donado.', ours=True), ['own'])
        self.assertEqual(ships('Dos, donado.', tracked=False), [])
        self.assertEqual(ships('Dos, donado.', absent=False), [])

    def test_another_english_key_or_field_gives_nothing(self) -> None:
        for given in (self.line(english='Kept two, otherwise.'), self.line(rid='k1'),
                      fx.own('DialogueInfo', 'k2', literals={'script_text': {self.CHANGED: 'No.'}},
                             _topic='kept')):
            with self.subTest(given):
                self.make_pair([given])
                self.assertIn('DialogueInfo:kept:k2: text: no Spanish of ours', self.error())

    def test_our_entry_wins_and_then_the_parents(self) -> None:
        self.make_pair([self.line()], [self.line('Dos, nuestro.')])
        self.assertEqual(self.strings()[('k2', 'text')], (generate.OWN, 'Dos, nuestro.'))
        self.make_pair([self.line(english='Kept two.')], records=fx.source())
        self.assertEqual(self.strings()[('k2', 'text')], (generate.CORE, 'Dos.'))

    def test_a_donors_entry_for_a_record_wins_over_the_shared_name(self) -> None:
        core = fx.core()
        core['02_Npc.json'] = [fx.npc('bob', 'Roberto'), fx.SCOUT]
        records = fx.source() + [fx.npc('bob2', 'Bob')]
        given = [fx.own('Npc', 'bob2', {'name': 'Bob'}, name='Beto')]
        self.make_pair(given, records=records, core_files=core)
        self.assertEqual(self.strings()[('bob2', 'name')], (generate.DONATED, 'Beto'))
        # As with a partner's Spanish, our `names` row decides only the
        # records nothing gives a Spanish of their own.
        write(self.tree.place('ed', 'names'), '# type\tenglish\tspanish\tnote\n'
              'Npc:male\tBob\tRober\ta row of ours\n')
        self.assertIn("Npc:male 'Bob'", self.error())
        fx.write_store(self.tree, 'gv', [])
        self.assertEqual(self.strings()[('bob2', 'name')][1], 'Rober')

    def test_a_line_the_donor_splits_is_taken_only_where_we_split_it(self) -> None:
        given = [self.line('Dos, amigo.'), self.line('Dos, amiga.', rid='k2F')]
        self.make_pair(given)
        self.split('gv')
        self.assertIn('DialogueInfo:kept:k2: text: no Spanish of ours', self.error())
        self.split('ed')
        built = self.by_id(self.generate())
        self.assertEqual((built['k2']['text'], built['k2F']['text']), ('Dos, amigo.', 'Dos, amiga.'))
        # Nor does a line the donor leaves whole say either of our halves.
        self.tree.place('gv', 'overrides').unlink()
        self.assertIn('no Spanish of ours', self.error())

    def test_a_twin_that_takes_a_donors_text_takes_its_excuse(self) -> None:
        """Regression (TOOL-0913): Rebirth's patch takes pfp's reworded twin
        of a greeting, and the check asked for the reason pfp's store holds."""
        twin = self.line('Dos, y de sobra ya para ti, amiga.', rid='k2F')
        noted = {**twin, '_note': 'reworded: a test'}
        self.make_pair([self.line('Dos, amigo.'), noted])
        self.split('gv')
        self.split('ed')

        def judged() -> tuple[str, list[str]]:
            self.passes()
            table, index = player_sex.mod_pairs('ed')
            [row] = table.rows
            return row.note, [p.kind for p in player_sex.check(table, index)]

        self.assertEqual(judged(), ('reworded: a test', []))
        # A donor whose text the twin does not take excuses nothing: our own does.
        fx.write_store(self.tree, 'ed', [
            fx.header_own(fx.source()),
            self.line('Dos, y de sobra ya para ti, mi amiga.', rid='k2F')])
        note, kinds = judged()
        self.assertTrue(note.startswith('split by '), note)
        self.assertEqual(kinds, ['reworded'])

    def test_phrase_forms_judges_only_what_the_layer_answers_for(self) -> None:
        """Regression (TOOL-0914): no order holds Rebirth and Tamriel
        Rebuilt, so the markers and rows core and pfp keep for a topic only
        that mod has failed on the Rebirth layers. Here `tr` heads a set
        without `ed`; core's k1 and the donor's k2 mark its topic."""
        core = fx.core()
        core['04_Dialogue/0002_kept.json'][1]['text'] = 'Uno, las @ruinas#.'

        def kinds(k2: str, rows: str = '', own_k2: str = '', own_rows: str = '') -> list[str]:
            records = fx.source()
            records[8]['text'] = self.CHANGED
            records.insert(8, fx.info('k1', '', 'Kept one.', 'k2', speaker_class='Scout'))
            self.root = Path(tempfile.mkdtemp(dir=self.root))
            self.make(records=records, core_files=core, donors=['gv'], store=[
                fx.header_own(records), *([self.line(own_k2)] if own_k2 else [])],
                extra=[Declared('gv', parent='core', mod='Giver.esp'),
                       Declared('tr', parent='core', mod='Land.esm', bundle=False,
                                without=['ed'])])
            fx.write_store(self.tree, 'gv', [self.line(k2)])
            fx.write_source(self.tree, 'gv', [fx.header([[f'{fx.MASTER}.esm', 100]]),
                                              fx.topic('Gift')])
            fx.write_source(self.tree, 'tr', [fx.header([[f'{fx.MASTER}.esm', 100]]),
                                              fx.topic('Bal Ur')])
            write(self.tree.place('tr', 'links'), '# kind\tid\tdialogue\ttopic\tcount\tnote\n'
                  'link\tk1\t\tBal Ur\t\tn\nlink\tk2\t\tBal Ur\t\tn\n')
            write(self.tree.place('core', 'phrase-forms'), '# phrase\ttopic\tnote\n'
                  'ruinas\tBal Ur\tthe land mod\n' + rows)
            write(self.tree.place('ed', 'phrase-forms'), '# phrase\ttopic\tnote\n' + own_rows)
            self.passes()
            found = phrase_forms.mod_check('ed', phrase_forms.layer_rows('ed'))[0]
            return [f'{p.kind} {p.where}' for p in found]

        self.assertEqual(kinds('Dos, @Bal Ur#.'), [])
        self.assertEqual(kinds('Dos.', rows='nada\tNada\tcore answers for it\n'), [])
        # A marker its giver could not excuse, one the giver's game alone
        # opens, and one in our own text or row are ours to answer for.
        k2 = ['unmapped DialogueInfo k2']
        self.assertEqual(kinds('Dos, @Bal Urr#.'), k2)
        self.assertEqual(kinds('Dos, @Gift#.'), k2)
        self.assertEqual(kinds('Dos.', own_k2='Dos, @Bal Ur#.'), k2)
        self.assertEqual(kinds('Dos.', own_k2='Dos, las @ruinas#.'), k2)
        self.assertEqual(kinds('Dos.', own_rows='tierra\tBal Ur\tn\n'),
                         ['dead phrase-forms.tsv:2'])

    def test_a_donated_string_is_not_passed_on(self) -> None:
        # `gv` has no entry of its own: it takes the line from `hv`.
        self.make_pair([])
        layout.write_layer(self.root, 'hv', 'core', [], [], mod='Third.esp')
        layout.write_layer(self.root, 'gv', 'core', [], [], mod='Giver.esp', donors=['hv'])
        self.tree = layout.Tree(self.root)
        fx.write_store(self.tree, 'hv', [self.line()])
        self.assertIn('DialogueInfo:kept:k2: text: no Spanish of ours', self.error())

    def test_prune_deletes_an_entry_its_donor_gives_alike_and_the_other_side_keeps_it(self) -> None:
        records = fx.source()
        records[1] = fx.script('scr', 'MessageBox "Wake up."', 'MessageBox "Stop."')
        records[8]['text'] = self.CHANGED
        both = [self.line(), fx.own('Script', 'scr', literals={'text': {'Wake up.': '¡Despierta!'}})]
        mine = [self.line(), fx.own('Script', 'scr', literals={
            'text': {'Wake up.': '¡Despierta!', 'Stop.': '¡Alto!'}})]
        self.make_pair(both, mine, records, back=True)
        fx.write_source(self.tree, 'gv', records)
        self.assertIn('DialogueInfo k2): text says \'Dos, donado.\', which the donor layer entry '
                      'gv/Dialogue.json', self.error())
        done = generate.prune(self.tree, 'ed')
        self.assertEqual(sorted(done.fields), ['DialogueInfo:kept:k2 text', 'Script:scr text:literal'])
        self.assertEqual(done.records, ['DialogueInfo:k2'])
        store = mod_store.read(self.tree, 'ed')
        self.assertEqual([own.spanish for own in store.owned() if own.field != 'description'],
                         ['¡Alto!'])
        found = self.strings()
        self.assertEqual(found[('k2', 'text')], (generate.DONATED, 'Dos, donado.'))
        self.assertEqual(generate.prune(self.tree, 'ed').fields, [])
        # The donor is now the only owner, so its own prune deletes nothing,
        # though we donate to it too.
        self.assertEqual(self.strings('gv')[('k2', 'text')], (generate.OWN, 'Dos, donado.'))
        self.assertEqual(generate.prune(self.tree, 'gv').fields, [])

    def test_prune_keeps_an_entry_that_the_parent_or_another_spanish_would_replace(self) -> None:
        # Without our entry the string would take core's "Dos.", not the donor's.
        kept = self.line(english='Kept two.')
        self.make_pair([kept], [kept], fx.source())
        self.assertEqual(self.strings()[('k2', 'text')], (generate.OWN, 'Dos, donado.'))
        self.assertEqual(generate.prune(self.tree, 'ed').fields, [])

    def test_a_donors_cell_row_shows_a_cell_our_mod_names_alike(self) -> None:
        records = fx.source() + [fx.interior(name, []) for name in (
            'Fort Ash', 'Fort Ash, Attic', 'Fort Ash, Cellar', 'Fort Ash, Well')]
        self.make_pair([], records=records)
        write(self.tree.place('gv', 'cell-names'),
              'Fort Ash\tFuerte Ash\nFort Ash, Attic\tFuerte Ash, desván\n'
              'Fort Ash, Cellar\tFuerte Ash, bodega\nFort Ash, Moat\tFuerte Ash, foso\n')
        write(self.tree.place('ed', 'cell-names'), 'Fort Ash, Attic\tFuerte Ash, altillo\n')
        write(self.tree.place('ed', 'cell-names-kept'),
              '# cell\tnote\nFort Ash, Cellar\tkept: a test\n')
        [path] = cel_files.write(cell_table.rows_of('ed'), 'ed', self.tree.out('ed'))
        self.assertEqual(path.read_text(encoding='cp1252').splitlines(),
                         ['Fort Ash\tFuerte Ash', 'Fort Ash, Attic\tFuerte Ash, altillo'])
        self.assertEqual(cell_table.shown_names('ed', ['Fort Ash', 'Fort Ash, Moat']),
                         ['Fuerte Ash', 'Fort Ash, Moat'])
        chain = cells.load_chain(self.tree, 'ed')
        self.assertEqual({row['english']: row['reason'] for row in cells.listing(
            chain, ('new', 'own', 'kept', 'donor'), ())}, {
                'Fort Ash': 'donor', 'Fort Ash, Attic': 'own', 'Fort Ash, Cellar': 'kept',
                'Fort Ash, Well': 'new'})

    def gate(self) -> str:
        with contextlib.redirect_stdout(io.StringIO()) as out:
            cell_names.main(['check', '--layer', 'ed'])
        return out.getvalue()

    def test_the_cell_gate_judges_donated_names_and_refuses_a_row_a_donor_repeats(self) -> None:
        records = fx.source() + [fx.interior(name, []) for name in ('Ash Fort', 'Ash Inn')]
        self.make_pair([], records=records)
        given = self.tree.place('gv', 'cell-names')
        write(given, 'Ash Fort\tFuerte Ash\n')
        self.assertIn('cell-names: 0 problems, 0 rows', self.gate())
        write(given, 'Ash Fort\tAsh Inn\n')
        self.assertIn("shown gv/cell-names.tsv:1 -- 'Ash Inn' is also the mod's", self.gate())
        write(given, 'Ash Fort\tFuerte Ash\n')
        own = self.tree.place('ed', 'cell-names')
        write(own, '# ours\nAsh Fort\tFuerte Ash\nAsh Inn\tPosada Ash\n')
        self.assertIn('donor cell-names.tsv:2', self.gate())
        self.assertEqual(generate.prune(self.tree, 'ed').cells, ['Ash Fort'])
        self.assertEqual(own.read_text(encoding='utf-8'), '# ours\nAsh Inn\tPosada Ash\n')
        self.assertIn('cell-names: 0 problems, 1 rows', self.gate())

    # Core's "Kept two." with other marks: only a format review clears it.
    MARKS = 'Kept two!'

    def review(self, layer: str, *rows: tuple[str, str], rid: str = 'k2') -> None:
        head = '# record\tfield\tenglish\tnote\n'
        write(self.tree.place(layer, 'format-reviewed'), head + ''.join(
            f'DialogueInfo:kept:{rid}\t{name}\t{mod_store.fingerprint(english)}\tformat\n'
            for name, english in rows))

    def marks(self, given: list[Record] | None = None, own: list[Record] | None = None) -> None:
        records = fx.source()
        records[8]['text'] = self.MARKS
        self.make_pair(given or [], own, records=records)

    def test_a_donors_format_review_clears_the_same_string(self) -> None:
        self.marks()
        self.assertIn('the format-reviewed file does not list it', self.error())
        self.review('gv', ('text', self.MARKS))
        self.assertEqual(self.by_id(self.passes())['k2']['text'], 'Dos.')
        self.assertEqual(self.strings()[('k2', 'text')], (generate.REVIEWED, 'Dos.'))
        # Another English, field or line is not the string it read.
        for rows, rid in (((('text', 'Kept two?'),), 'k2'),
                          ((('script_text:literal', self.MARKS),), 'k2'),
                          ((('text', self.MARKS),), 'k1')):
            with self.subTest(rows=rows, rid=rid):
                self.review('gv', *rows, rid=rid)
                self.assertIn('the format-reviewed file does not list it', self.error())

    def test_a_donors_format_review_is_for_a_line_neither_layer_splits(self) -> None:
        # Its male half has the line's id. One we split needs Spanish for
        # both halves, which core's one line does not give.
        for layers, why in ((('gv',), 'the format-reviewed file does not list it'),
                            (('ed',), 'no Spanish of ours'), (('gv', 'ed'), 'no Spanish of ours')):
            with self.subTest(layers):
                self.marks()
                self.review('gv', ('text', self.MARKS))
                for layer in layers:
                    self.split(layer)
                self.assertIn(why, self.error())

    def test_a_donors_own_words_come_before_its_review(self) -> None:
        self.marks([self.line(english=self.MARKS)])
        self.review('gv', ('text', self.MARKS))
        self.assertEqual(self.strings()[('k2', 'text')], (generate.DONATED, 'Dos, donado.'))
        # Our own row then says something the donor does not: core's words.
        self.review('ed', ('text', self.MARKS))
        self.assertEqual(self.strings()[('k2', 'text')], (generate.REVIEWED, 'Dos.'))
        self.assertEqual(generate.prune(self.tree, 'ed').reviews, [])

    def test_an_own_format_review_that_repeats_a_donors_is_refused_and_pruned(self) -> None:
        self.marks()
        for layer in ('gv', 'ed'):
            self.review(layer, ('text', self.MARKS))
        self.assertIn('format-reviewed.tsv:2: the donor layer row', self.error())
        self.assertEqual(len(generate.prune(self.tree, 'ed').reviews), 1)
        self.assertEqual(self.strings()[('k2', 'text')], (generate.REVIEWED, 'Dos.'))
        self.assertEqual(len(mod_store.reviewed(self.tree, 'ed')), 0)
        self.assertEqual(len(mod_store.reviewed(self.tree, 'gv')), 1)
        self.assertEqual(generate.prune(self.tree, 'ed').reviews, [])

    def test_a_check_run_of_the_taker_hashes_the_donors_files(self) -> None:
        self.make_pair([self.line()])
        path = mod_store.home(self.tree, 'gv') / 'Dialogue.json'
        self.assertIn(str(path.relative_to(self.root)), runner.basis(self.tree, 'ed'))


class ClashTests(Fixture):
    """PO9 of the Expansion Delay plan, and plan/261104-1800/PO4: two
    sibling mod layers that emit one record, `ed` first, and the pin that
    binds a `clash-keep` row to the changes it judged."""

    KEY = ('DialogueInfo', 'kept', 'k2')

    def later(self) -> list[Record]:
        """The later layer's source: its own change to `kept`'s k2."""
        return [fx.header([]), fx.topic('kept'),
                fx.info('k2', 'k1', 'Kept two.', speaker_class='Guard')]

    def make_two(self, core_files: dict[str, list[Record]] | None = None) -> layout.Tree:
        """A fresh tree of core, `ed` and `ed2`, in its own folder, so a
        test's subtests each start over."""
        self.root = Path(tempfile.mkdtemp(dir=self.root))
        tree = self.make(core_files=core_files,
                         extra=[Declared('ed2', parent='core', mod='Two.esp',
                                         deviations='EDB')])
        fx.write_source(tree, 'ed2', self.later())
        return tree

    def ship(self) -> None:
        """Write, as each layer's shipped records, a stand-in that writes
        every key its source emits, as an overlay restating them all would
        (plan/261113-0850/D7): the check reads only their keys, and some of
        these trees do not build."""
        for layer in ('ed', 'ed2'):
            records: list[Record] = []
            for key in sorted(layer_clash.emitted(self.tree, layer)):
                if key[0] == 'DialogueInfo':
                    records += [{'type': 'Dialogue', 'id': key[1]},
                                {'type': 'DialogueInfo', 'id': key[2]}]
                else:
                    records.append({'type': key[0], 'id': key[1]})
            write(generate.shipped_json(self.tree, layer), json.dumps(records))

    def clashes(self, layer: str) -> list[tuple[str, generate.Key, str]]:
        self.ship()
        return layer_clash.clashes(self.tree, layer)

    def run_check(self) -> tuple[int, str]:
        self.ship()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = layer_clash.main(['--layer', 'ed2'])
        return code, out.getvalue()

    def pin(self) -> str:
        """Today's pin of the clash, with the `also` of the row that judges
        it, if any."""
        self.ship()
        kept = keeps.read(str(self.tree.place('ed2', 'clash-keep')),
                          layer_clash.KEEP_COLUMNS, pinned=('pin',))
        (other, key, pin), = layer_clash.clashes(self.tree, 'ed2', kept)
        self.assertEqual((other, key), ('ed', self.KEY))
        return pin

    def write_row(self, also: str, pin: str) -> None:
        write(self.tree.place('ed2', 'clash-keep'),
              '# layer\trecord\talso\tpin\tnote\n'
              f'ed\tDialogueInfo:kept:k2\t{also}\t{pin}\tthe same line\n')

    def judge(self, also: str = '-') -> str:
        """Write the row that excuses today's clash, resting also on the
        records `also` names, and return its pin."""
        self.write_row(also, '0' * layer_clash.PIN_LENGTH)
        pin = self.pin()
        self.write_row(also, pin)
        self.assertEqual(self.run_check()[0], 0)
        return pin

    def assert_outgrown(self, old: str) -> None:
        """The row no longer excuses the clash: both fail, and the check
        prints the new pin."""
        new = self.pin()
        self.assertNotEqual(new, old)
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn('layer-clash: 1 clashes, 1 stale (1 kept)', out)
        self.assertIn(f'judged it at pin {old}: re-judge the clash, and write pin {new}', out)

    def edit_source(self, layer: str, change: Any) -> None:
        """Rewrite a layer's source with `change` applied to its k2."""
        records = fx.source() if layer == 'ed' else self.later()
        line = next(r for r in records if r.get('id') == 'k2')
        change(line)
        fx.write_source(self.tree, layer, records)

    def edit_earlier_script(self) -> None:
        """The earlier layer's own script `new` declares another local."""
        records = fx.source()
        new = next(r for r in records if r.get('id') == 'new')
        new['text'] = str(new['text']).replace('short y', 'short z')
        fx.write_source(self.tree, 'ed', records)

    def test_two_layers_that_make_the_same_change_do_not_clash(self) -> None:
        tree = self.make_two()
        self.assertEqual(len(self.clashes('ed2')), 1)  # control
        same = next(r for r in fx.source() if r.get('id') == 'k2')
        fx.write_source(tree, 'ed2', [fx.header([]), fx.topic('kept'), same])
        self.assertEqual(self.clashes('ed2'), [])

    def test_a_record_one_layer_leaves_to_its_english_mod_does_not_clash(self) -> None:
        # plan/261113-0850/D7: a key only the English mods write is theirs.
        self.make_two()
        self.assertEqual(len(self.clashes('ed2')), 1)  # control
        path = generate.shipped_json(self.tree, 'ed')
        records = json.loads(path.read_text(encoding='utf-8'))
        write(path, json.dumps([r for r in records if r.get('id') != 'k2']))
        self.assertEqual(layer_clash.clashes(self.tree, 'ed2'), [])

    def test_a_clash_fails_unless_the_later_layer_names_it(self) -> None:
        self.make_two()
        self.assertEqual(self.clashes('ed'), [])
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn(f'ed2 and ed both emit DialogueInfo:kept:k2 (pin {self.pin()})', out)
        self.assertIn('layer-clash: 1 clashes, 0 stale (0 kept)', out)
        self.judge()

    def test_a_row_without_its_clash_is_stale(self) -> None:
        self.make_two()
        self.judge()
        fx.write_source(self.tree, 'ed2', [fx.header([]), fx.topic('kept')])
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn('layer-clash: stale clash-keep.tsv:2', out)
        self.assertIn('layer-clash: 0 clashes, 1 stale (1 kept)', out)

    def test_a_logic_only_change_by_the_earlier_layer_outgrows_the_row(self) -> None:
        for name, change in (
                ('filter', lambda r: r.update(filters=[fx.not_cell('Hallway')])),
                ('script', lambda r: r.update(script_text='Journal BM_Rumors 50'))):
            with self.subTest(name):
                self.make_two()
                old = self.judge()
                self.edit_source('ed', change)
                self.assert_outgrown(old)

    def test_a_change_by_the_later_layer_outgrows_the_row(self) -> None:
        self.make_two()
        old = self.judge()
        self.edit_source('ed2', lambda r: r.update(speaker_class='Noble'))
        self.assert_outgrown(old)

    def test_an_overrides_row_of_either_layer_outgrows_the_row(self) -> None:
        for layer, tag in (('ed', 'ED'), ('ed2', 'EDB')):
            with self.subTest(layer):
                self.make_two()
                old = self.judge()
                write(self.tree.place(layer, 'deviations'),
                      f'# Deviations\n\n## DEV-{tag}-1. A declared change (2026-10-24)\n'
                      'Source: a.\nOurs: b.\nRecords: k2.\nWhy: c.\n')
                write(self.tree.place(layer, 'overrides'),
                      '# ' + '\t'.join(overrides.COLUMNS) + '\n'
                      f'DialogueInfo:kept:k2\tunsplit\t-\tDEV-{tag}-1: a test row\n')
                self.assert_outgrown(old)

    def test_a_changed_half_outgrows_the_row(self) -> None:
        """Another half (a speaker-sex copy for the twin), or the same
        halves splitting in another slot."""
        moved = SexSplitTests.core()
        for rec in moved['04_Dialogue/0002_kept.json']:
            if rec.get('filters'):
                rec['filters'] = [dict(rec['filters'][0], index=4)]
        for name, core in (('another half', SexSplitTests.core(speaker=True)),
                           ('another slot', moved)):
            with self.subTest(name):
                self.make_two(core_files=SexSplitTests.core())
                old = self.judge()
                for inside, recs in core.items():
                    write(self.tree.plugin_dirs('core')[0] / inside, json.dumps(recs))
                self.assert_outgrown(old)

    def test_a_remapped_key_outgrows_the_row(self) -> None:
        self.make_two()
        self.judge()
        write(self.tree.place('core', 'topics'),
              '# master\tkind\ttopic_en\ttopic_es\tnote\n'
              f'{fx.MASTER}\tTopic\tkept\tguardado\t\n{fx.MASTER}\tTopic\trumors\trumores\t\n')
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn('ed2 and ed both emit DialogueInfo:guardado:k2 (pin ', out)
        self.assertIn('layer-clash: 1 clashes, 1 stale (1 kept)', out)

    def test_inherited_wording_and_a_neighbours_link_leave_the_row_standing(self) -> None:
        self.make_two(core_files=SexSplitTests.core())
        old = self.judge()
        core = SexSplitTests.core()
        for rec in core['04_Dialogue/0002_kept.json']:
            if rec.get('id') in ('k2', 'k2F'):
                rec['text'] = str(rec['text']) + ' Otra vez.'
        for inside, recs in core.items():
            write(self.tree.plugin_dirs('core')[0] / inside, json.dumps(recs))
        self.edit_source('ed', lambda r: r.update(prev_id='', next_id='k3'))
        self.assertEqual(self.pin(), old)
        self.assertEqual(self.run_check()[0], 0)

    def test_an_edit_to_a_record_the_row_also_rests_on_outgrows_it(self) -> None:
        """plan/261104-1800/FU1: the earlier layer's script (Expansion
        Delay's h11_Beauchamp), a line of the parent's and a master's script
        neither layer changes: an edit by either layer to any of them
        stales the row; one to a record it does not name leaves it."""
        lore = fx.script('lore', 'short NoLore')
        cases: list[tuple[str, str, Any]] = [
            ('the earlier layer edits its script', 'Script:new', self.edit_earlier_script),
            ('the later layer edits a parent line', 'DialogueInfo:kept:k1',
             lambda: fx.write_source(self.tree, 'ed2', self.later() + [
                 fx.info('k1', '', 'Kept one.', 'k2', speaker_class='Scout')])),
            ('the later layer edits a master script', 'Script:LORE',
             lambda: fx.write_source(self.tree, 'ed2', self.later() + [
                 fx.script('lore', 'short NoLore', 'short more')])),
        ]
        for name, also, edit in cases:
            with self.subTest(name):
                self.make_two()
                write(self.tree.english(fx.MASTER), json.dumps(fx.english() + [lore]))
                plain = self.pin()
                old = self.judge(also)
                self.assertNotEqual(old, plain)
                edit()
                self.assert_outgrown(old)
        with self.subTest('the later layer edits its script'):
            self.make_two()
            fx.write_source(self.tree, 'ed2', self.later() + [fx.script('own', 'short NoLore')])
            old = self.judge('Script:own')
            fx.write_source(self.tree, 'ed2', self.later() + [fx.script('own', 'short Other')])
            self.assert_outgrown(old)
        with self.subTest('a record the row does not name'):
            self.make_two()
            old = self.judge('Npc:bob')
            self.edit_earlier_script()
            self.assertEqual(self.pin(), old)
            self.assertEqual(self.run_check()[0], 0)

    def test_a_row_rests_on_records_by_key_in_any_order_and_case(self) -> None:
        self.make_two()
        old = self.judge('Script:new + Npc:bob')
        self.write_row('npc:BOB+script:New', old)
        self.assertEqual(self.run_check()[0], 0)

    def test_a_bad_also_fails(self) -> None:
        for also, problem in (
                ('Script:nothing', "also names 'Script:nothing', which neither layer emits"),
                ('DialogueInfo:kept:k2', "also names 'DialogueInfo:kept:k2', which the pin binds"),
                ('Npc:bob + npc:BOB', "also names 'npc:BOB' twice")):
            with self.subTest(also):
                self.make_two()
                self.write_row(also, '0' * layer_clash.PIN_LENGTH)
                code, out = self.run_check()
                self.assertEqual(code, 1)
                self.assertIn(problem, out)
                self.assertIn('layer-clash: 1 clashes, 0 stale (0 kept)', out)

    @staticmethod
    def k1_split(index: int = 5, text: str = 'Uno.') -> dict[str, list[Record]]:
        """Core's files with `kept`'s k1, a line no layer's clash is on,
        split by player sex into k1 and its twin k1F."""
        core = fx.core()
        core['04_Dialogue/0002_kept.json'] = [
            fx.topic('kept'), fx.info('k1', '', text, 'k1F', filters=[fx.pc_sex(0, index)]),
            fx.info('k1F', 'k1', 'Una.', 'k2', filters=[fx.pc_sex(1, index)]),
            fx.info('k2', 'k1F', 'Dos.')]
        return core

    def write_core(self, core: dict[str, list[Record]]) -> None:
        for inside, recs in core.items():
            write(self.tree.plugin_dirs('core')[0] / inside, json.dumps(recs))

    def test_an_edit_to_an_inherited_record_the_row_rests_on_outgrows_it(self) -> None:
        """A record neither layer emits pins as the parent's live record
        decides it: an edit to its logic, in the parent's plugin or a
        master, stales the row; a rewording leaves it."""
        lore = fx.script('lore', 'short NoLore', 'MessageBox "Lore."')
        core_lore = fx.script('lore', 'short NoLore', 'MessageBox "Saber."')
        cases: list[tuple[str, str, Any, bool]] = [
            ('a master edits its script', 'Script:lore',
             lambda: write(self.tree.english(fx.MASTER), json.dumps(
                 fx.english() + [fx.script('lore', 'short Other', 'MessageBox "Lore."')])),
             True),
            ('the parent edits a master script', 'Script:lore',
             lambda: write(self.tree.plugin_dirs('core')[0] / '01_Script.json', json.dumps(
                 fx.core()['01_Script.json'] + [fx.script('lore', 'short Other')])),
             True),
            ('the parent rewords a master script', 'Script:lore',
             lambda: write(self.tree.plugin_dirs('core')[0] / '01_Script.json', json.dumps(
                 fx.core()['01_Script.json'] + [core_lore])),
             False),
            ('the parent edits a line', 'DialogueInfo:kept:k1',
             lambda: self.write_core({**fx.core(), '04_Dialogue/0002_kept.json': [
                 fx.topic('kept'), fx.info('k1', '', 'Uno.', 'k2', speaker_class='Scout'),
                 fx.info('k2', 'k1', 'Dos.')]}),
             True),
            ('the parent rewords a line', 'DialogueInfo:kept:k1',
             lambda: self.write_core({**fx.core(), '04_Dialogue/0002_kept.json': [
                 fx.topic('kept'), fx.info('k1', '', 'Uno otra vez.', 'k2'),
                 fx.info('k2', 'k1', 'Dos.')]}),
             False),
        ]
        for name, also, edit, stales in cases:
            with self.subTest(name):
                self.make_two()
                write(self.tree.english(fx.MASTER), json.dumps(fx.english() + [lore]))
                old = self.judge(also)
                edit()
                if stales:
                    self.assert_outgrown(old)
                else:
                    self.assertEqual(self.pin(), old)
                    self.assertEqual(self.run_check()[0], 0)

    def test_a_split_filter_of_a_record_the_row_rests_on_outgrows_it(self) -> None:
        """The parent's sex split of an `also` line is pinned as the clash's
        own line's is, whether a layer emits the line or not; its half,
        named directly, is the line's key."""
        for name, later in (('no layer emits it', self.later()),
                            ('the later layer emits it', self.later() + [
                                fx.info('k1', '', 'Kept one.', 'k2', speaker_class='Scout')])):
            with self.subTest(name):
                self.make_two(core_files=self.k1_split())
                fx.write_source(self.tree, 'ed2', later)
                old = self.judge('DialogueInfo:kept:k1')
                self.write_row('DialogueInfo:kept:K1F', old)
                self.assertEqual(self.pin(), old)
                self.write_core(self.k1_split(index=4))
                self.assert_outgrown(old)

    def test_a_clash_on_a_world_record_pins_its_bulk(self) -> None:
        # Intent: the check reads its layers without the world's bulk
        # (tools/mods/source.py#WORLD_FIELDS), yet a pin binds all of it.
        # Scenario: a row rests on a world record of one layer, or both
        # layers ship one; then its bulk alone changes.
        hall = fx.interior('Hall', ['rock'])
        grid = dict(fx.path_grid('Hall', (0, 0)), points=[{'x': 1}], connections=[0])
        ground = dict(fx.land((2, 3)), vertex_heights={'offset': 1.0})
        stone = copy.deepcopy(hall)
        stone['references'][0]['translation'] = [9.0, 0.0, 0.0]
        for also, rec, moved in (
                ('Cell:int:hall', hall, stone),
                ('PathGrid:int:hall', grid, dict(grid, points=[{'x': 2}])),
                ('Landscape:2,3', ground, dict(ground, vertex_heights={'offset': 2.0}))):
            with self.subTest(also, clash=False):
                self.make_two()
                fx.write_source(self.tree, 'ed', fx.source() + [rec])
                old = self.judge(also)
                fx.write_source(self.tree, 'ed', fx.source() + [moved])
                self.assert_outgrown(old)
            with self.subTest(also, clash=True):
                self.make_two()
                found = []
                for theirs in (rec, moved, dict(moved, flags='PERSISTENT')):
                    for layer, records in (('ed', fx.source() + [rec]),
                                           ('ed2', self.later() + [theirs])):
                        fx.write_source(self.tree, layer, records)
                        write(generate.shipped_json(self.tree, layer), json.dumps(records))
                    found.append([pin for _, key, pin in layer_clash.clashes(self.tree, 'ed2')
                                  if generate.show_key(key) == also])
                self.assertEqual([len(pins) for pins in found], [0, 1, 1])
                self.assertNotEqual(found[1], found[2])

    def test_two_rows_for_one_clash_fail(self) -> None:
        self.make_two()
        pin = self.judge()
        with open(self.tree.place('ed2', 'clash-keep'), 'a', encoding='utf-8') as stream:
            stream.write(f'ed\tDialogueInfo:kept:k2\tNpc:bob\t{pin}\tagain\n')
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn('clash-keep.tsv:2 already judges ed DialogueInfo:kept:k2', out)


if __name__ == '__main__':
    unittest.main()


class QuestStateTests(unittest.TestCase):
    """tools/mods/generate.py#carry_quest_state: a journal flag the parent
    fixed carries over where the mod keeps the masters' flag."""

    def carried(self, mod: str | None, english: str | None, parent: str | None) -> str | None:
        def rec(value: str | None) -> Record:
            return {'id': 'j'} if value is None else {'id': 'j', 'quest_state': value}
        out = rec(mod)
        generate.carry_quest_state(out, rec(mod), rec(english), rec(parent))
        return out.get('quest_state')

    def test_the_parents_fix_carries_over_the_masters_flag(self) -> None:
        self.assertIsNone(self.carried('Name', 'Name', None))
        self.assertEqual(self.carried(None, None, 'Finished'), 'Finished')

    def test_the_mods_own_flag_stays(self) -> None:
        self.assertEqual(self.carried('Finished', None, None), 'Finished')
        self.assertEqual(self.carried('Restart', 'Name', None), 'Restart')


class SpeakerSplitRowTests(Fixture):
    """tools/mods/overrides.py `speaker-split`: a parent line the mod does
    not write, which a woman reaches once the mod loads (the TR Mainland's
    female Apothecaries and core's "Soy apotecario"), is split by speaker sex
    in the mod layer as core splits its own: the line filtered Male, then a
    Female copy `<id>W` with our own Spanish (DEC-0274)."""

    TWIN = fx.own('DialogueInfo', 'k1W', {'text': 'Kept one.'}, text='Una.', _topic='kept')

    def setup(self, store: list[Record] | None = None, written: str | None = None,
              line: str = 'k1', extra: list[Declared] | None = None) -> None:
        records = fx.source()
        self.make(records=records, store=[fx.header_own(records)] + (
            [self.TWIN] if store is None else store), extra=extra)
        found = {str(r.get('id')): r for r in fx.core()['04_Dialogue/0002_kept.json']}
        write(self.tree.place('ed', 'deviations'), '# Deviations\n\n' + OverrideTests.ENTRY)
        write(self.tree.place('ed', 'overrides'), '# ' + '\t'.join(overrides.COLUMNS) + '\n'
              + '\t'.join((f'DialogueInfo:kept:{line}', overrides.SPEAKER_SPLIT,
                           written or overrides.line_fingerprint(found[line]),
                           'DEV-ED-1: a test row')) + '\n')

    def test_the_line_goes_male_and_its_female_copy_follows_with_our_text(self) -> None:
        self.setup()
        built = self.passes()
        lines = self.by_id(built)
        self.assertEqual([(lines[r]['text'], lines[r]['data']['speaker_sex'])
                          for r in ('k1', 'k1W')], [('Uno.', 'Male'), ('Una.', 'Female')])
        self.assertEqual((lines['k1']['prev_id'], lines['k1']['next_id'],
                          lines['k1W']['prev_id'], lines['k1W']['next_id']),
                         ('', 'k1W', 'k1', 'k2'))
        self.assertEqual(self.order(built, 'kept'), ['k1', 'k1W', 'k2'])
        maps = Maps(self.tree, 'ed')
        self.assertEqual([key for key, _row in generate.speaker_split_keys(maps)],
                         [('DialogueInfo', 'kept', 'k1'), ('DialogueInfo', 'kept', 'k1w')])
        tally: collections.Counter[str] = collections.Counter()
        self.assertEqual(check_esm_reverts.mod_findings('ed', tally), [])
        self.assertEqual(tally['override DEV-ED-1'], 2)
        # The copy is a speaker-sex copy of its line, as align reads core's.
        from tools.tree import align
        self.assertEqual(align.speaker_sex_copy_of(lines['k1W'], lines['k1']), 'k1')
        # The row excuses only each line's speaker sex: a PcSex filter on
        # the copy, or the wrong sex on the line, is a finding.
        lines['k1W']['filters'] = [fx.pc_sex(1)]
        lines['k1']['data'] = dict(lines['k1']['data'], speaker_sex='Female')
        self.write_built(built)
        self.assertEqual(sorted((f.id, f.field) for f in check_esm_reverts.mod_findings('ed')),
                         [('k1', '.data.speaker_sex'), ('k1W', '.filters')])

    def test_the_phrase_forms_gate_gives_the_copy_its_lines_declared_rows(self) -> None:
        """Regression: the `ed:phrase-forms` check gave a copy only the F
        twin of a line another layer's links.tsv row declares, so the
        speaker-split half k1W failed a marker its line k1's row excuses,
        though linkmap gives k1W the rows of k1 (linkmap.py#mod_spoken).
        A real run: the mod layer `pfp`, outside ed's game, defines the
        topic Bal Ur and declares that k1 links it."""
        twin = fx.own('DialogueInfo', 'k1W', {'text': 'Kept one.'},
                      text='Una de @Bal Ur#.', _topic='kept')
        self.setup(store=[twin], extra=[Declared('pfp', parent='core', mod='PfP.esp')])
        fx.write_source(self.tree, 'pfp', [fx.header([[f'{fx.MASTER}.esm', 100]]),
                                           fx.topic('Bal Ur')])
        write(self.tree.place('pfp', 'links'), '# kind\tid\tdialogue\ttopic\tcount\tnote\n'
              'link\tk1\t\tBal Ur\t\tn\n')
        self.passes()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = phrase_forms.main(['check', '--layer', 'ed'])
        self.assertEqual((code, out.getvalue()),
                         (0, 'phrase-forms: 0 problems, 0 stale (0 kept)\n'))
        # A batch reads the freshly placed plugin's game: the same rows.
        made = generate.Generator(self.tree, 'ed').run()
        game = linkmap.mod_spoken('ed', made.placed, [s.row() for s in made.strings])
        declared = phrase_forms.Declared(
            phrase_forms.conditional_targets('ed', set(game.spoken.spanish.names)),
            game.spoken.owners)
        self.assertEqual(declared.topics('k1W', 'kept'), {'bal ur'})
        # Another line's marker of the topic still fails.
        fx.write_store(self.tree, 'ed', [
            fx.header_own(fx.source()), twin,
            fx.own('DialogueInfo', 'k2', {'text': 'Kept two.'}, text='Dos de @Bal Ur#.',
                   _topic='kept')])
        self.passes()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = phrase_forms.main(['check', '--layer', 'ed'])
        self.assertEqual(code, 1)
        self.assertIn('unmapped DialogueInfo k2 ', out.getvalue())

    def current(self, fresh: bool, rows: list[dict[str, Any]] | None = None
                ) -> Any:
        """`strings.current` on the build path (the report given as `rows`)
        or the fresh one."""
        from tools.mods import strings as mod_strings
        stale = generate.StaleBuild('no build')
        with patch.object(generate, 'read_strings', return_value=rows or [],
                          side_effect=stale if fresh else None), \
                contextlib.redirect_stderr(io.StringIO()):
            return mod_strings.current(self.tree, 'ed', lambda _row: True)

    def test_current_takes_the_copy_on_both_paths(self) -> None:
        """Regression: a speaker-split copy's row names the parent's English
        line, not a record of the mod, and `current` failed on its join:
        KeyError on the fresh path, SourceError on the build path."""
        from tools.mods import strings as mod_strings
        self.setup()
        self.passes()
        rows = json.loads(json.dumps([item.row() for item in mod_strings.resolve(self.tree, 'ed')]))
        for fresh in (True, False):
            with self.subTest(fresh=fresh):
                got = self.current(fresh, rows)
                copy = [row for row in got.rows if row['id'] == 'k1W']
                self.assertEqual([row['record'] for row in copy], ['DialogueInfo:kept:k1'])
                self.assertNotIn('DialogueInfo:kept:k1', got.records)
                self.assertEqual(got.fresh, fresh)

    def test_a_row_outside_the_pin_and_the_rows_fails(self) -> None:
        from tools.mods import strings as mod_strings
        self.setup()
        self.passes()
        rows = json.loads(json.dumps([item.row() for item in mod_strings.resolve(self.tree, 'ed')]))
        stray = dict(next(row for row in rows if row['id'] == 'k1W'), id='k9W')
        with self.assertRaisesRegex(generate.GenerateError, 'names no record of the mod'):
            self.current(False, rows + [stray])

    def test_the_copy_waits_for_our_spanish_and_the_row_for_the_parents_line(self) -> None:
        self.setup(store=[])
        self.assertIn('its Female copy k1W needs our Spanish', self.error())
        self.setup(written='0000000000000000')
        self.assertIn('check DEV-ED-1 again', self.error())

    def test_a_row_on_a_line_the_mod_writes_is_refused(self) -> None:
        self.setup(line='k2')
        self.assertIn('the mod writes the line', self.error())

    def test_the_rows_command_writes_the_row(self) -> None:
        self.setup()
        maps = Maps(self.tree, 'ed')
        self.assertEqual(overrides.parent_rows(maps, 'DEV-ED-1: a test row', ['k1@kept']),
                         [self.tree.place('ed', 'overrides').read_text(
                             encoding='utf-8').splitlines()[1]])
        with self.assertRaises(overrides.OverrideError):
            overrides.parent_rows(maps, 'DEV-ED-1: a test row', ['k1'])


class OwnSpeakerSplitTests(Fixture):
    """tools/mods/overrides.py `own-speaker-split` (TOOL-0895): a line the
    mod writes, which a woman says (Tamriel_Data's crusader line), is split
    by speaker sex as core splits its own: the line filtered Male, then a
    Female copy `<id>W`, the same record with our own Spanish alone
    (DEC-0274)."""

    MALE = fx.own('DialogueInfo', 'n1', {'text': 'Kept one.'}, text='Soy un cruzado.',
                  _topic='kept')
    FEMALE = fx.own('DialogueInfo', 'n1W', {'text': 'Kept one.'}, text='Soy una cruzada.',
                    _topic='kept')

    def setup(self, store: list[Record] | None = None, line: str = 'n1',
              change: str = overrides.OWN_SPEAKER_SPLIT, more: str = '',
              draft: bool = False, **fields: Any) -> list[Record]:
        """The mod adds n1 after k2 in "kept" (with `fields`), and the
        layer declares `change` on `line`, then the rows of `more`."""
        added = fx.info('n1', 'k2', 'Kept one.')
        added.update(fields)
        records = fx.source() + [added]
        self.make(records=records, draft=draft, store=[fx.header_own(records)] + (
            [self.MALE, self.FEMALE] if store is None else store))
        found = {str(r.get('id')): r for r in records if r.get('type') == 'DialogueInfo'}
        write(self.tree.place('ed', 'deviations'), '# Deviations\n\n' + OverrideTests.ENTRY)
        write(self.tree.place('ed', 'overrides'), '# ' + '\t'.join(overrides.COLUMNS) + '\n'
              + '\t'.join((f'DialogueInfo:kept:{line}', change,
                           overrides.filters_fingerprint(found[line].get('filters')),
                           'DEV-ED-1: a test row')) + '\n' + more)
        return records

    def test_the_line_goes_male_and_its_copy_follows_with_our_text(self) -> None:
        records = self.setup()
        built = self.passes()
        lines = self.by_id(built)
        self.assertEqual([(lines[r]['text'], lines[r]['data']['speaker_sex'])
                          for r in ('n1', 'n1W')],
                         [('Soy un cruzado.', 'Male'), ('Soy una cruzada.', 'Female')])
        self.assertEqual(lines['n1']['next_id'], 'n1W')
        self.assertEqual(self.order(built, 'kept'), ['k1', 'k2', 'n1', 'n1W'])
        maps = Maps(self.tree, 'ed')
        self.assertEqual(generate.mapped_keys(maps, records[-1], records[7]),
                         [('DialogueInfo', 'kept', 'n1'), ('DialogueInfo', 'kept', 'n1w')])
        from tools.tree import align
        # The copy of a new line is carried before it in the file with its
        # prev_id (Generator.carry); where the engine places it, it is a
        # speaker-sex copy of the line.
        self.assertEqual(align.speaker_sex_copy_of(dict(lines['n1W'], prev_id='n1'),
                                                   lines['n1']), 'n1')
        tally: collections.Counter[str] = collections.Counter()
        self.assertEqual(check_esm_reverts.mod_findings('ed', tally), [])
        self.assertEqual((tally['override DEV-ED-1'], tally['sex-split']), (1, 0))
        # layer-clash reads the copy as one of the line's keys.
        emits = layer_clash.change(maps, [(records[-1], records[7])])[0]['emits']
        self.assertEqual([shown for shown, _gone in emits],
                         ['DialogueInfo:kept:n1', 'DialogueInfo:kept:n1w'])
        # No player-sex pair: the split is by the speaker's sex.
        table, _index = player_sex.mod_pairs('ed')
        self.assertEqual(table.rows, [])

    def test_the_copy_is_a_speaker_copy_and_no_player_twin(self) -> None:
        """Intent: a reader of `twin_of` that means a player-sex twin reads
        `Where.player_twin_of`, or `speaker_copy` in a row or item, and so
        skips a speaker-sex copy. Why it exists: Codex's review of
        TOOL-0895 found `add_verdicts` taking the copy for a player twin;
        `donor_twins` and the copy-drift check read `twin_of` the same way.
        Scenario: the copy's string, its row, and a parent half of each kind."""
        self.setup()
        made = generate.Generator(self.tree, 'ed').run()
        found = {s.where.id: s for s in made.strings if s.where.id in ('n1', 'n1W')}
        self.assertEqual([(s.where.twin_of, s.where.speaker, s.where.player_twin_of)
                          for s in (found['n1'], found['n1W'])],
                         [('', False, ''), ('n1', True, '')])
        self.assertNotIn('speaker_copy', found['n1'].row())
        row = dict(found['n1W'].row(), donors=[['kept', 'd1']])
        self.assertTrue(row['speaker_copy'])
        self.assertEqual(player_sex.donor_twins([row]), [])
        del row['speaker_copy']
        self.assertEqual(player_sex.donor_twins([row]), [('kept', 'n1', 'kept:d1')])
        # A parent's copy is a speaker copy unless its id is the line's twin id.
        self.assertEqual([generate.Half({'id': rid}, of, None, None).speaker
                          for rid, of in (('k1', ''), ('k1F', 'k1'), ('k1W', 'k1'))],
                         [False, False, True])

    def test_esm_reverts_holds_each_half_to_its_sex(self) -> None:
        self.setup()
        built = self.passes()
        cases: list[tuple[str, dict[str, Any], dict[str, Any]]] = [
            ('Any line', {'n1': 'Any'}, {}),
            ('Any copy', {'n1W': 'Any'}, {}),
            ('reversed', {'n1': 'Female', 'n1W': 'Male'}, {}),
            ('both Male', {'n1W': 'Male'}, {}),
            ('a PcSex on the copy', {}, {'n1W': [fx.pc_sex(1)]}),
            ('a filter on the line', {}, {'n1': [fx.not_cell('Hall')]}),
        ]
        for name, sexes, filters in cases:
            with self.subTest(name):
                broken = copy.deepcopy(built)
                lines = self.by_id(broken)
                for rid, sex in sexes.items():
                    lines[rid]['data'] = dict(lines[rid]['data'], speaker_sex=sex)
                for rid, added in filters.items():
                    lines[rid]['filters'] = added
                self.write_built(broken)
                found = {f.id for f in check_esm_reverts.mod_findings('ed')}
                self.assertEqual(found, set(sexes) | set(filters))

    def test_twin_drift_gives_the_copy_its_lines_english(self) -> None:
        # Regression: twin_drift read the copy n1W's English by its own id,
        # which no English record holds, and left it out of its groups.
        from tools.checks import twin_drift
        from tools.tree import align
        self.setup()
        self.passes()
        write(self.tree.aligned('core'), '\t'.join(
            ['type', 'id', 'field', 'en', 'es', 'match', 'topic', 'layer', 'scope',
             'en_sources', 'es_sources']) + '\n')
        table = twin_drift.mod_rows('ed')[0]
        self.assertEqual({row['id']: (row['en'], row['match']) for row in table
                          if row['id'] in ('n1', 'n1W')},
                         {'n1': ('Kept one.', ''), 'n1W': ('Kept one.', align.MATCH_SEX_COPY)})

    def test_twin_drift_gives_an_ancestors_copy_its_lines_english(self) -> None:
        # The same for a child layer, which reads ed's built lines.
        from tools.checks import twin_drift
        from tools.tree import align
        records = fx.source() + [fx.info('n1', 'k2', 'Kept one.')]
        self.make(records=records, store=[fx.header_own(records), self.MALE, self.FEMALE],
                  extra=[Declared('ch', parent='ed', mod='Child.esp')])
        write(self.tree.place('ed', 'deviations'), '# Deviations\n\n' + OverrideTests.ENTRY)
        write(self.tree.place('ed', 'overrides'), '# ' + '\t'.join(overrides.COLUMNS) + '\n'
              + '\t'.join(('DialogueInfo:kept:n1', overrides.OWN_SPEAKER_SPLIT,
                           overrides.filters_fingerprint([]), 'DEV-ED-1: a test row')) + '\n')
        self.passes()
        child = [fx.header([[f'{fx.MASTER}.esm', 100], [fx.MOD, 100]], author='C',
                           description='A child.')]
        fx.write_source(self.tree, 'ch', child)
        fx.write_store(self.tree, 'ch', [fx.own('Header', '', {'description': 'A child.'},
                                                description='Un hijo.')])
        made = generate.Generator(self.tree, 'ch').run()
        write(generate.built_json(self.tree, 'ch'), json.dumps(made.records, ensure_ascii=False))
        fx.write_shipped(self.tree, 'ch', made.records)
        write(generate.strings_report(self.tree, 'ch'), generate.strings_text(made.strings))
        write(self.tree.aligned('core'), '\t'.join(
            ['type', 'id', 'field', 'en', 'es', 'match', 'topic', 'layer', 'scope',
             'en_sources', 'es_sources']) + '\n')
        table = twin_drift.mod_rows('ch')[0]
        self.assertEqual({row['id']: (row['en'], row['match']) for row in table
                          if row['id'] in ('n1', 'n1W')},
                         {'n1': ('Kept one.', ''), 'n1W': ('Kept one.', align.MATCH_SEX_COPY)})

    def test_a_line_over_the_parents_keeps_its_text_and_the_copy_needs_ours(self) -> None:
        # The mod writes k2 over core's unsplit k2, with its English: the
        # Male half takes core's "Dos.", and the copy never inherits it.
        self.setup(store=[self.MALE], line='k2')
        self.assertIn("DialogueInfo:kept:k2: text: no Spanish of ours for 'Kept two.'",
                      self.error())
        self.setup(store=[self.MALE], line='k2', draft=True)
        made = generate.Generator(self.tree, 'ed').run()
        self.assertEqual([(s.where.id, s.where.twin_of, s.status) for s in made.strings
                          if s.where.topic == 'kept' and s.where.id.startswith('k2')],
                         [('k2', '', generate.CORE), ('k2W', 'k2', generate.NEW_STRING)])
        self.assertEqual(self.order(made.placed, 'kept'), ['k1', 'k2', 'k2W', 'n1'])
        copy_ = fx.own('DialogueInfo', 'k2W', {'text': 'Kept two.'}, text='Dos, ella.',
                       _topic='kept')
        self.setup(store=[self.MALE, copy_], line='k2', speaker_class='')
        lines = self.by_id(self.passes())
        self.assertEqual([(lines[r]['text'], lines[r]['data']['speaker_sex'])
                          for r in ('k2', 'k2W')], [('Dos.', 'Male'), ('Dos, ella.', 'Female')])

    def test_a_result_script_is_the_lines_on_both_halves(self) -> None:
        script = 'Journal "q" 10\r\nMessageBox "Hello there."'
        male = fx.own('DialogueInfo', 'n1', {'text': 'Kept one.'}, text='Soy un cruzado.',
                      literals={'script_text': {'Hello there.': 'Hola.'}}, _topic='kept')
        self.setup(store=[male, self.FEMALE], script_text=script)
        lines = self.by_id(self.passes())
        self.assertEqual(lines['n1W']['script_text'], lines['n1']['script_text'])
        self.assertIn('Hola.', lines['n1']['script_text'])

    def test_a_line_splits_by_one_sex_only(self) -> None:
        records = fx.source() + [fx.info('n1', 'k2', 'Kept one.')]
        digest = overrides.filters_fingerprint([])
        for other in (overrides.SPLIT, overrides.UNSPLIT):
            with self.subTest(other):
                self.setup(more='\t'.join(('DialogueInfo:kept:n1', other, digest,
                                           'DEV-ED-1: a test row')) + '\n')
                self.assertIn(f'an `{other}` row too', self.error())
                with self.assertRaises(overrides.OverrideError):
                    generate.mapped_keys(Maps(self.tree, 'ed'), records[-1], records[7])

    def test_each_line_it_cannot_split_is_refused(self) -> None:
        cases: list[tuple[str, dict[str, Any], str]] = [
            ('voiced', {'sound_path': 'Vo\\a\\m\\X9.mp3'}, 'plays a recording'),
            ('Male already', {'data': dict(fx.info('x', '', '')['data'], speaker_sex='Male')},
             "the mod's speaker sex is Male"),
            ('no text', {'text': ''}, 'has no text'),
            ('a journal', {'data': dict(fx.info('x', '', '')['data'], dialogue_type='Journal')},
             'not a spoken line'),
            ('deleted', {'flags': 'DELETED'}, 'the mod deletes the line'),
        ]
        for name, fields, message in cases:
            with self.subTest(name):
                self.setup(**fields)
                self.assertIn(message, self.error())

    def test_a_line_the_parent_splits_or_a_taken_copy_id_is_refused(self) -> None:
        core = fx.core()
        core['04_Dialogue/0002_kept.json'] = [
            fx.topic('kept'), fx.info('k1', '', 'Uno.', 'k2'),
            fx.info('k2', 'k1', 'Dos.', 'k2W', data=dict(fx.info('x', '', '')['data'],
                                                         speaker_sex='Male')),
            fx.info('k2W', 'k2', 'Dos, ella.', data=dict(fx.info('x', '', '')['data'],
                                                        speaker_sex='Female'))]
        records = fx.source()
        self.make(records=records, core_files=core, store=[fx.header_own(records)])
        write(self.tree.place('ed', 'deviations'), '# Deviations\n\n' + OverrideTests.ENTRY)
        for line, message in (('k2', 'the parent splits the line by sex already'),):
            with self.subTest(line):
                write(self.tree.place('ed', 'overrides'), '# ' + '\t'.join(overrides.COLUMNS)
                      + '\n' + '\t'.join((f'DialogueInfo:kept:{line}',
                                          overrides.OWN_SPEAKER_SPLIT,
                                          overrides.filters_fingerprint([]),
                                          'DEV-ED-1: a test row')) + '\n')
                self.assertIn(message, self.error())

    def test_a_copy_id_the_mod_holds_is_refused(self) -> None:
        records = fx.source() + [fx.info('n1', 'k2', 'Kept one.', 'n1W'),
                                 fx.info('n1W', 'n1', 'Kept one, too.')]
        self.make(records=records, store=[fx.header_own(records), self.MALE, self.FEMALE])
        write(self.tree.place('ed', 'deviations'), '# Deviations\n\n' + OverrideTests.ENTRY)
        write(self.tree.place('ed', 'overrides'), '# ' + '\t'.join(overrides.COLUMNS) + '\n'
              + '\t'.join(('DialogueInfo:kept:n1', overrides.OWN_SPEAKER_SPLIT,
                           overrides.filters_fingerprint([]), 'DEV-ED-1: a test row')) + '\n')
        self.assertIn('the copy id n1W is taken', self.error())

    def test_full_slots_and_a_dropped_filter_reach_both_halves(self) -> None:
        six = OverrideTests.SIX
        self.setup(filters=copy.deepcopy(six))
        lines = self.by_id(self.passes())
        self.assertEqual((lines['n1']['filters'], lines['n1W']['filters']), (six, six))
        self.setup(filters=copy.deepcopy(six), more='\t'.join((
            'DialogueInfo:kept:n1', 'drop-filter 5', overrides.filters_fingerprint(six),
            'DEV-ED-1: a test row')) + '\n')
        lines = self.by_id(self.passes())
        self.assertEqual((lines['n1']['filters'], lines['n1W']['filters']), (six[:5], six[:5]))

    def test_a_changed_filter_refuses_the_row(self) -> None:
        self.setup()
        path = self.tree.place('ed', 'overrides')
        text = path.read_text(encoding='utf-8')
        path.write_text(text.replace(overrides.filters_fingerprint([]), '0000000000000000'),
                        encoding='utf-8')
        self.assertIn('check DEV-ED-1 again', self.error())

    def test_a_speaker_split_row_on_the_mods_line_names_the_kind(self) -> None:
        records = self.setup()
        core_k2 = next(r for r in fx.core()['04_Dialogue/0002_kept.json'] if r.get('id') == 'k2')
        write(self.tree.place('ed', 'overrides'), '# ' + '\t'.join(overrides.COLUMNS) + '\n'
              + '\t'.join(('DialogueInfo:kept:k2', overrides.SPEAKER_SPLIT,
                           overrides.line_fingerprint(core_k2), 'DEV-ED-1: a test row')) + '\n')
        self.assertIn('own-speaker-split', self.error())
        with self.assertRaisesRegex(overrides.OverrideError, 'own-speaker-split'):
            overrides.mod_writes(records, ['n1@kept'])
