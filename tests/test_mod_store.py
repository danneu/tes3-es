"""A mod layer's own records: the store, its batches, ctx, runs and text gates
(plan D2, D3, I5 of docs/plans/20261023-pfp-replacement-layer.md)."""
from __future__ import annotations

import argparse
import contextlib
import gc
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from typing import Any
from unittest.mock import patch

import mod_fixture as fx
from fixture_layers import write
from tools import layout
from tools.checks import glyphs, notes, runner, typography, variety
from tools.edit import batch as core_batch, ctx as core_ctx
from tools.links import linkmap
from tools.mods import (batch as mod_batch, generate, overrides, source as mod_source,
                        store as mod_store, strings as mod_strings)
from tools.runs import run_loop, spell_batch
from tools.terms import glossary
from test_terms_checker import term

Record = dict[str, Any]


class Fixture(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        # The fixture has no term store; ctx and extract ask it for reasons.
        patcher = patch('tools.terms.glossary.term_reasons', lambda *_a: [])
        patcher.start()
        self.addCleanup(patcher.stop)

    def make(self, records: list[Record] | None = None, **kwargs: Any) -> layout.Tree:
        self.tree = fx.make(self.root, records=records, draft=True, **kwargs)
        override = layout.override(self.tree)
        override.__enter__()
        self.addCleanup(override.__exit__, None, None, None)
        return self.tree

    def records(self) -> list[Record]:
        """The fixture source with a new named object, a new literal and a
        changed line."""
        records = fx.source() + [fx.npc('ann', 'Ann')]
        records[1] = fx.script('scr', 'MessageBox "Hello there."', 'MessageBox "Wake up."')
        records[8]['text'] = 'Kept two, fixed.'
        return records

    def run_quiet(self, call: Any, *args: Any) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = call(*args)
        return code, out.getvalue(), err.getvalue()


class StoreTests(Fixture):
    def test_a_bad_store_record_is_refused(self) -> None:
        self.make()
        home = mod_store.home(self.tree, 'ed')
        cases = {
            'Npc.json': ([{'type': 'Npc', 'id': 'bob', 'name': 'Bob'}], 'owns nothing'),
            'Script.json': ([{'type': 'Npc', 'id': 'bob', 'name': 'B',
                              '_english': {'name': '0' * 16}}], 'belongs in Npc.json'),
            'Book.json': ([{'type': 'Book', 'id': 'b', 'name': 'L', 'weight': 1,
                            '_english': {'name': '0' * 16}}], 'unowned keys'),
        }
        for name, (records, message) in cases.items():
            with self.subTest(name=name):
                for path in home.glob('*.json'):
                    path.unlink()
                write(home / name, json.dumps(records))
                with self.assertRaises(mod_store.StoreError) as raised:
                    mod_store.read(self.tree, 'ed')
                self.assertIn(message, str(raised.exception))

    def test_the_note_command_writes_a_store_record_s_note(self) -> None:
        """Regression: `notes set --layer <mod layer>` looked for the line in
        the layer's plugin directories, which a mod layer has none of, and
        answered "no DialogueInfo" for every line its store holds."""
        from tools.edit import notes as edit_notes
        records = self.records()
        self.make(records, store=[fx.header_own(records), fx.own(
            'DialogueInfo', 'k2', {'text': 'Kept two, fixed.'}, text='Dos.', _topic='kept')])
        topic, rid = 'kept', 'k2'
        code, _out, err = self.run_quiet(edit_notes.main, [
            'set', 'DialogueInfo', rid, 'Why it reads so.', '--topic', topic.upper(),
            '--layer', 'ed'])
        self.assertEqual((code, err), (0, ''))
        key = ('DialogueInfo', topic.lower(), rid.lower())
        self.assertEqual(mod_store.read(self.tree, 'ed').notes[key], 'Why it reads so.')
        self.assertEqual(self.run_quiet(edit_notes.main, [
            'drop', 'DialogueInfo', rid, '--layer', 'ed'])[0], 0)
        self.assertNotIn(key, mod_store.read(self.tree, 'ed').notes)
        code, _out, err = self.run_quiet(edit_notes.main, [
            'set', 'DialogueInfo', 'nobody', 'x', '--layer', 'ed'])
        self.assertEqual(code, 1)
        self.assertIn("store holds no DialogueInfo nobody", err)

    def test_the_strings_report_lists_how_each_string_resolves(self) -> None:
        self.make(self.records())
        found = {(r.where.shown, r.field, r.english): r.status
                 for r in mod_strings.resolve(self.tree, 'ed')}
        self.assertEqual(found[('Npc:ann', 'name', 'Ann')], generate.NEW_STRING)
        self.assertEqual(found[('Script:scr', 'text:literal', 'Wake up.')], generate.NEW_STRING)
        self.assertEqual(found[('Script:scr', 'text:literal', 'Hello there.')], generate.CORE)
        self.assertEqual(found[('DialogueInfo:kept:k2', 'text', 'Kept two, fixed.')],
                         generate.CHANGED_STRING)
        self.assertEqual(found[('Header', 'description', 'A mod.')], generate.OWN)
        counts = mod_strings.counts(mod_strings.resolve(self.tree, 'ed'))
        self.assertIn('flat+scripts\tname\tnew\t1', counts)
        self.assertIn('flat+scripts\tliteral\tnew\t1', counts)


class BatchTests(Fixture):
    def extract(self, kinds: str, reasons: str = 'new,changed') -> list[Record]:
        selection = mod_strings.selection_of(argparse.Namespace(
            kinds=kinds, types=None, reasons=reasons))
        report = self.root / 'strings.tsv'
        report.write_text(mod_strings.tsv(mod_strings.selected(self.tree, 'ed', selection)))
        out = self.root / 'batch.json'
        code, _out, _err = self.run_quiet(core_batch.main, [
            'extract', str(report), str(out), '--layer', 'ed', '--chunk', '40'])
        self.assertEqual(code, 0)
        return json.loads(out.read_text())

    def apply(self, items: list[Record], dry: bool = False) -> tuple[int, str, str]:
        path = self.root / 'batch.out.json'
        path.write_text(json.dumps(items, ensure_ascii=False))
        return self.run_quiet(core_batch.main, ['apply', str(path), '--layer', 'ed']
                              + (['--dry-run'] if dry else []))

    def answer(self, item: Record, es: str, **extra: Any) -> Record:
        return {'type': item['type'], 'id': item['id'], 'field': item['field'],
                'es_new': es, 'note': '', 'meta': item['meta'], **extra}

    def test_an_item_carries_the_mods_english_and_cores_spanish(self) -> None:
        self.make(self.records())
        scopes: list[str] = []
        with patch('tools.terms.glossary.term_reasons',
                   lambda _english, _field, scope: scopes.append(scope) or []):
            items = {(i['id'], i['field']): i for i in self.extract('name,line,literal')}
        # The reasons are the terms the layer's `lint` holds the string to.
        self.assertEqual(set(scopes), {'ed'})
        # A name no partner gives is one item of its name and kind (FU12).
        ann, line = items[('Npc:male:Ann', 'name')], items[('k2', 'text')]
        self.assertEqual((ann['type'], ann['en'], ann['es'], ann['flags']),
                         ('names', 'Ann', '', ['new']))
        self.assertEqual([(r['id'], r['context']['source']['race']) for r in ann['records']],
                         [('ann', 'Breton')])
        self.assertEqual((line['en'], line['es'], line['meta']['core_en'], line['meta']['topic']),
                         ('Kept two, fixed.', 'Dos.', 'Kept two.', 'kept'))
        literal = items[('scr', 'text:literal')]
        self.assertEqual((literal['en'], literal['meta']['english']), ('Wake up.', 'Wake up.'))
        # The script's text is in the sidecar once, not in the item.
        self.assertEqual(literal['context']['source'], {'type': 'Script', 'id': 'scr'})
        side = json.loads(mod_batch.sidecar(self.root / 'batch.json').read_text())
        self.assertIn('Wake up.', side['scripts']['scr'])

    def test_a_scripts_text_counts_once_per_chunk(self) -> None:
        """Why it exists: each literal item carried its script's whole text,
        so TD's 1,346 literals took 86 chunks and 11 MB."""
        text = 'x' * 500
        items = [{'type': 'Script', 'id': f's{n // 3}', 'field': 'text:literal',
                  'en': str(n), 'meta': {'record': f'Script:s{n // 3}'},
                  mod_batch.SHARED: {'scripts': {f's{n // 3}': text}}} for n in range(6)]
        one = mod_batch.item_bytes(items[0])
        script = mod_batch.shared_scripts(items[:1])['s0']
        # Room for one script and its three items, not for a second script.
        with patch.object(mod_batch, 'CHUNK_BYTES',
                          mod_batch.FRAME_BYTES + 3 * one + script + 1):
            self.assertEqual([len(p) for p in mod_batch.packed(items, 40)], [3, 3])
        side = mod_batch.shared_of(items[:3])
        self.assertEqual(side, {'scripts': {'s0': text}})

    def test_apply_writes_the_store_and_the_build_takes_it(self) -> None:
        self.make(self.records())
        items = self.extract('name,line,literal')
        answers = [self.answer(i, {'name': 'Ana', 'text': 'Dos, arreglado.'}.get(
            i['field'], '¡Despierta!'), rationale='Ann is Ana in core.' if i['field'] == 'name'
            else None) for i in items]
        for item in answers:
            if item['rationale'] is None:
                del item['rationale']
        code, out, _err = self.apply(answers, dry=True)
        self.assertEqual(code, 0)
        self.assertIn('names.tsv: + Npc:male\tAnn\tAna\tAnn is Ana in core.', out)
        self.assertIn('batch apply: 3 items would change, 0 no-ops, 0 warnings, '
                      'links.tsv -0 +0 rows (dry run)', out)
        self.assertEqual(list(mod_store.read(self.tree, 'ed').owned())[1:], [])
        self.assertFalse(self.tree.place('ed', 'names').exists())
        self.assertEqual(self.apply(answers)[0], 0)
        # The name is a row of the layer's `names` table, not an own entry.
        store = mod_store.read(self.tree, 'ed')
        self.assertIsNone(store.field(('Npc', 'ann'), 'name'))
        self.assertNotIn(('Npc', 'ann'), store.notes)
        self.assertEqual(self.tree.place('ed', 'names').read_text(),
                         '# type\tenglish\tspanish\tnote\nNpc:male\tAnn\tAna\tAnn is Ana in core.\n')
        made = {str(r.get('id')): r for r in generate.Generator(self.tree, 'ed').run().records}
        self.assertEqual(made['ann']['name'], 'Ana')
        self.assertEqual(made['k2']['text'], 'Dos, arreglado.')
        self.assertIn('MessageBox "¡Despierta!"', made['scr']['text'])
        self.assertIn('MessageBox "Hola."', made['scr']['text'])
        # The dialogue file holds the topic record before its line.
        dialogue = json.loads((mod_store.home(self.tree, 'ed') / 'Dialogue.json').read_text())
        self.assertEqual([r['type'] for r in dialogue], ['Dialogue', 'DialogueInfo'])
        self.assertEqual(self.apply(answers, dry=True)[1].splitlines()[-1],
                         'batch apply: 0 items would change, 3 no-ops, 0 warnings, '
                         'links.tsv -0 +0 rows (dry run)')

    def test_a_lines_links_are_judged_and_its_new_rows_go_to_the_layers_manifest(self) -> None:
        """tools/mods/batch.py#links_of: a new link needs `links_new`, its row
        goes into the layer's own links.tsv, and a parent `link` row stays."""
        self.make(self.records())
        manifest = '# ' + '\t'.join(linkmap.COLUMNS) + '\n'
        write(self.tree.place('core', 'links'), manifest + 'link\tk1\t\trumores\t\t\n')
        items = {i['id']: i for i in self.extract('line')}
        self.assertEqual(items['k2']['links'],
                         {'link': [], 'en': [], 'english': []})
        code, _out, err = self.apply([self.answer(items['k2'], 'Dos, y @rumores#.')], dry=True)
        self.assertEqual(code, 1)
        self.assertIn('undeclared k2 rumores', err)
        declared = self.answer(items['k2'], 'Dos, y @rumores#.',
                               links_new={'link': [['rumores', 'the line names them']]})
        code, out, _err = self.apply([declared])
        self.assertEqual(code, 0)
        self.assertIn('links.tsv -0 +1 rows', out)
        own = linkmap.read_map(str(self.tree.place('ed', 'links')))
        self.assertEqual([r.shown() for r in own], ['link k2 rumores'])
        self.assertEqual(len(linkmap.read_map(str(self.tree.place('core', 'links')))), 1)
        items = {i['id']: i for i in self.extract('line', 'own')}
        self.assertEqual(items['k2']['links']['link'], ['rumores'])
        code, _out, err = self.apply([self.answer(items['k2'], 'Dos.',
                                                  unprotect=['rumores'])], dry=True)
        self.assertEqual(code, 0, err)

    def test_a_mod_line_drops_a_parent_link_row_only_with_a_note(self) -> None:
        """Why it exists: PfP's English drops links vanilla's makes ("of
        Mournhold" for "of Almalexia"), and the layer could not drop core's
        row, so the faithful Spanish could not land."""
        self.make(self.records())
        manifest = '# ' + '\t'.join(linkmap.COLUMNS) + '\n'
        core_links = self.tree.place('core', 'links')
        write(core_links, manifest + 'link\tk2\t\trumores\t\t\n')
        items = {i['id']: i for i in self.extract('line')}
        self.assertEqual(items['k2']['links']['link'], ['rumores'])
        code, _out, err = self.apply([self.answer(items['k2'], 'Dos, arreglado.')], dry=True)
        self.assertEqual(code, 1)
        self.assertIn('unreachable', err)
        code, _out, err = self.apply([self.answer(items['k2'], 'Dos, arreglado.',
                                                  unprotect=['rumores'])], dry=True)
        self.assertEqual(code, 1)
        self.assertIn('drops it only with a note', err)
        why = "the mod's English names no rumors"
        code, out, err = self.apply([self.answer(items['k2'], 'Dos, arreglado.',
                                                 unprotect=[['rumores', why]])])
        self.assertEqual(code, 0, err)
        self.assertIn('links.tsv: + drop k2 rumores -- ' + why, out)
        own = linkmap.read_map(str(self.tree.place('ed', 'links')), layered=True)
        self.assertEqual([(r.shown(), r.note) for r in own], [('drop k2 rumores', why)])
        self.assertEqual(core_links.read_text(), manifest + 'link\tk2\t\trumores\t\t\n')
        with self.assertRaises(ValueError):
            linkmap.read_map(str(self.tree.place('ed', 'links')))
        items = {i['id']: i for i in self.extract('line', 'own')}
        self.assertEqual(items['k2']['links']['link'], [])
        # A line that links the topic again takes the drop row out.
        code, out, err = self.apply([self.answer(items['k2'], 'Dos, y @rumores#.',
                                                 links_new={'link': ['rumores']})])
        self.assertEqual(code, 0, err)
        self.assertIn('links.tsv: - drop k2 rumores', out)
        self.assertEqual(linkmap.read_map(str(self.tree.place('ed', 'links')), layered=True), [])

    def test_a_line_that_links_a_dropped_parent_topic_twice_keeps_its_count(self) -> None:
        """Rule M: taking the drop out brings back the parent's row of one
        marker, so a new count stays the layer's own row (Codex review)."""
        self.make(self.records())
        manifest = '# ' + '\t'.join(linkmap.COLUMNS) + '\n'
        write(self.tree.place('core', 'links'), manifest + 'link\tk2\t\trumores\t\t\n')
        items = {i['id']: i for i in self.extract('line')}
        why = "the mod's English names no rumors"
        code, _out, err = self.apply([self.answer(items['k2'], 'Dos, arreglado.',
                                                  unprotect=[['rumores', why]])])
        self.assertEqual(code, 0, err)
        items = {i['id']: i for i in self.extract('line', 'own')}
        code, out, err = self.apply([self.answer(
            items['k2'], 'Dos, @rumores# y más @rumores#.',
            links_new={'link': ['rumores'], 'count': {'rumores': 2}})])
        self.assertEqual(code, 0, err)
        self.assertIn('links.tsv: - drop k2 rumores', out)
        own = linkmap.read_map(str(self.tree.place('ed', 'links')), layered=True)
        self.assertEqual([r.shown() for r in own], ['link k2 rumores x2'])

    def test_a_mod_line_notes_a_parent_link_and_declares_an_en_row(self) -> None:
        """Why it exists: a mod's English can stop making a link the parent's
        line made while the Spanish keeps it on purpose, or link a topic the
        Spanish cannot carry; a batch had no way to write either row
        (plan/261126-1044/C11)."""
        self.make(self.records())
        manifest = '# ' + '\t'.join(linkmap.COLUMNS) + '\n'
        core_links = self.tree.place('core', 'links')
        write(core_links, manifest + 'link\tk2\t\trumores\t\t\n')
        items = {i['id']: i for i in self.extract('line')}
        why = 'the line still talks of the rumors'
        code, out, err = self.apply([self.answer(items['k2'], 'Dos, y @rumores#.',
                                                 links_new={'link': [['rumores', why]]})])
        self.assertEqual(code, 0, err)
        own = linkmap.read_map(str(self.tree.place('ed', 'links')), layered=True)
        self.assertEqual([(r.kind, r.topic, r.note) for r in own], [('link', 'rumores', why)])
        self.assertEqual(core_links.read_text(), manifest + 'link\tk2\t\trumores\t\t\n')
        items = {i['id']: i for i in self.extract('line', 'own')}
        self.assertEqual(items['k2']['links']['link'], ['rumores'])
        # The same answer again changes no row.
        code, out, err = self.apply([self.answer(items['k2'], 'Dos, y @rumores#.',
                                                 links_new={'link': [['rumores', why]]})],
                                    dry=True)
        self.assertEqual(code, 0, err)
        self.assertIn('links.tsv -0 +0 rows', out)
        # An en row: on a known English topic, and only one the line does not carry.
        en = {'en': [['rumors', 'en-drop', 'no room for the rumors']]}
        code, _out, err = self.apply([self.answer(items['k2'], 'Dos, y @rumores#.',
                                                  links_new=en)], dry=True)
        self.assertEqual(code, 1)
        self.assertIn('carries it', err)
        code, _out, err = self.apply([self.answer(
            items['k2'], 'Dos, arreglado.', unprotect=[['rumores', 'gone']],
            links_new={'en': [['gossip', 'en-drop', 'no such topic']]})], dry=True)
        self.assertEqual(code, 1)
        self.assertIn('not an English topic', err)
        code, out, err = self.apply([self.answer(items['k2'], 'Dos, arreglado.',
                                                 unprotect=[['rumores', 'gone']],
                                                 links_new=en)])
        self.assertEqual(code, 0, err)
        self.assertIn('links.tsv: + en-drop k2 rumors -- no room for the rumors', out)
        own = linkmap.read_map(str(self.tree.place('ed', 'links')), layered=True)
        self.assertIn(('en-drop', 'rumors', 'no room for the rumors'),
                      {(r.kind, r.topic, r.note) for r in own})

    def test_a_reviewed_string_keeps_core_unless_reworded_and_then_loses_its_review(self) -> None:
        """Why it exists: C11's batch wrote own copies of reviewed strings it
        kept, and left the review rows of the ones it reworded, which the
        next build refused as stale (plan/261126-1044/C11)."""
        records = fx.source()
        records[6]['text'] = 'Rumor  B'
        self.make(records)
        reviews = self.tree.place('ed', 'format-reviewed')
        write(reviews, '# record\tfield\tenglish\tnote\n'
              f'DialogueInfo:rumores:b\ttext\t{mod_store.fingerprint("Rumor  B")}\tformat\n')
        item, = [i for i in self.extract('line', 'reviewed') if i['id'] == 'b']
        # A store file the batch does not touch keeps its bytes, order included.
        npcs = mod_store.home(self.tree, 'ed') / 'Npc.json'
        npcs.write_text(json.dumps([
            fx.own('Npc', 'zed', {'name': 'Zed'}, name='Zeta'),
            fx.own('Npc', 'ann', {'name': 'Ann'}, name='Ana')], ensure_ascii=False))
        before = npcs.read_bytes()
        code, out, err = self.apply([self.answer(item, 'Rumor B es.')])
        self.assertEqual(code, 0, err)
        self.assertIn('0 records in the store of ed, 1 no-ops', out)
        self.assertIn('DialogueInfo:rumores:b', reviews.read_text())
        code, out, err = self.apply([self.answer(item, 'Rumor B, otro.')], dry=True)
        self.assertEqual(code, 0, err)
        self.assertIn('format-reviewed: - DialogueInfo:rumores:b text', out)
        self.assertIn('DialogueInfo:rumores:b', reviews.read_text())
        code, out, err = self.apply([self.answer(item, 'Rumor B, otro.')])
        self.assertEqual(code, 0, err)
        self.assertNotIn('DialogueInfo:rumores:b', reviews.read_text())
        self.assertEqual(npcs.read_bytes(), before)
        found = {(r.where.id, r.field): r for r in mod_strings.resolve(self.tree, 'ed')}
        self.assertEqual((found[('b', 'text')].status, found[('b', 'text')].spanish),
                         (generate.OWN, 'Rumor B, otro.'))

    def test_apply_each_loads_once_and_judges_each_file_after_the_last_write(self) -> None:
        """Why it exists: `just run finish` dry-ran each chunk in its own
        process, which read the English source three times and ran the
        generator once per chunk (about 45 s of a names chunk), and again
        per chunk with --apply. One process must still judge each file
        against the files the one before it wrote."""
        self.make(self.records())
        item = next(i for i in self.extract('line') if i['id'] == 'k2')
        paths = [self.root / 'a.verified.json', self.root / 'b.verified.json']
        for path in paths:
            path.write_text(json.dumps([self.answer(item, 'Dos, arreglado.')]))
        loads: list[str] = []
        real = mod_source.load

        def counted(*args: Any, **kwargs: Any) -> mod_source.Source:
            loads.append('load')
            return real(*args, **kwargs)

        def each(*extra: str) -> tuple[int, dict[str, run_loop.Proc]]:
            with patch('tools.mods.source.load', counted):
                code, out, err = self.run_quiet(core_batch.main, [
                    'apply-each', *map(str, paths), '--layer', 'ed', *extra])
            # Outside the sections, stderr holds only progress lines (TOOL-0732).
            self.assertEqual([line for line in err.splitlines()
                              if not line.startswith(run_loop.PROGRESS)], [])
            return code, run_loop.sections(out)

        code, found = each('--dry-run')
        self.assertEqual(code, 0)
        self.assertEqual(len(loads), 1)
        for path in paths:
            self.assertEqual(found[str(path)].code, 0)
            self.assertIn('batch apply: 1 items would change, 0 no-ops', found[str(path)].out)
        loads.clear()
        code, found = each()
        self.assertEqual(code, 0)
        self.assertEqual(len(loads), 1)
        self.assertIn('batch apply: 1 records in the store of ed, 0 no-ops',
                      found[str(paths[0])].out)
        # The second file sees the first one's write: its item is a no-op now.
        self.assertIn('batch apply: 0 records in the store of ed, 1 no-ops',
                      found[str(paths[1])].out)
        own = mod_store.read(self.tree, 'ed').field(('DialogueInfo', 'kept', 'k2'), 'text')
        self.assertEqual(own.spanish if own else None, 'Dos, arreglado.')

    def test_apply_each_fails_a_copy_another_file_words_apart(self) -> None:
        """Why it exists: wave w01 of C17 gave each chunk its own writer,
        and one speaker's English line came out worded several ways across
        chunks, found only by a whole-wave review (TOOL-0733)."""
        records = self.records()
        records[8]['speaker_id'] = 'bob'
        records.insert(9, fx.info('n1', 'k2', 'Kept two, fixed.', speaker_id='bob'))
        self.make(records)
        items = {i['id']: i for i in self.extract('line')}
        first, second = self.root / 'a.verified.json', self.root / 'b.verified.json'

        def each(one: str, other: str) -> dict[str, run_loop.Proc]:
            first.write_text(json.dumps([self.answer(items['k2'], one)]))
            second.write_text(json.dumps([self.answer(items['n1'], other)]))
            _code, out, _err = self.run_quiet(core_batch.main, [
                'apply-each', str(first), str(second), '--layer', 'ed', '--dry-run'])
            return run_loop.sections(out)

        found = each('Dos, arreglado.', 'Dos, corregido.')
        for path in (first, second):
            self.assertEqual(found[str(path)].code, 1)
            self.assertIn('copies: speaker bob: "Kept two, fixed." reads 2 ways',
                          found[str(path)].out)
        self.assertIn(f'n1 in {second}', found[str(first)].out)
        found = each('Dos, arreglado.', 'Dos, arreglado.')
        self.assertEqual([found[str(p)].code for p in (first, second)], [0, 0])

    def test_apply_each_reports_each_file_and_stops_a_real_apply_at_a_failure(self) -> None:
        self.make(self.records())
        item = next(i for i in self.extract('line') if i['id'] == 'k2')
        bad, good = self.root / 'bad.verified.json', self.root / 'good.verified.json'
        bad.write_text(json.dumps([self.answer(item, '')]))
        good.write_text(json.dumps([self.answer(item, 'Dos, arreglado.')]))
        for extra, sections in (('--dry-run', 2), ('--from-finish', 1)):
            code, out, _err = self.run_quiet(core_batch.main, [
                'apply-each', str(bad), str(good), '--layer', 'ed', extra])
            self.assertEqual(code, 1)
            found = run_loop.sections(out)
            self.assertEqual(len(found), sections, out)
            self.assertEqual(found[str(bad)].code, 1)
            self.assertIn('nothing written', found[str(bad)].out)
        # The real apply stopped at the failing file: the good one was never written.
        self.assertIsNone(mod_store.read(self.tree, 'ed').field(('DialogueInfo', 'kept', 'k2'),
                                                                'text'))

    def each_file(self, files: dict[str, list[Record]], order: list[str]
                  ) -> tuple[int, dict[str, run_loop.Proc], int]:
        """A real `apply-each` of the files `order` names, as finish runs
        it: its code, each file's section and how often the layer's state
        loaded (a generator run each)."""
        for name, entries in files.items():
            (self.root / f'{name}.verified.json').write_text(json.dumps(entries,
                                                                         ensure_ascii=False))
        loads: list[int] = []
        real = mod_batch.load

        def counted(*args: Any, **kwargs: Any) -> mod_batch.Loaded:
            loads.append(1)
            return real(*args, **kwargs)
        with patch('tools.mods.batch.load', counted):
            code, out, _err = self.run_quiet(core_batch.main, [
                'apply-each', *(str(self.root / f'{name}.verified.json') for name in order),
                '--layer', 'ed', '--from-finish'])
        return code, {Path(path).name.split('.')[0]: proc
                      for path, proc in run_loop.sections(out).items()}, len(loads)

    def shown(self) -> dict[str, str]:
        """The Spanish the build gives the fixture's line, literal and name."""
        found = mod_strings.resolve(self.tree, 'ed')
        return {'line': next(r.spanish for r in found if r.where.id == 'k2'),
                'literal': next(r.spanish for r in found if r.english == 'Wake up.'),
                'name': next(r.spanish for r in found if r.where.id == 'ann')}

    def test_apply_each_writes_the_files_no_other_touches_at_once(self) -> None:
        """Why it exists: a real apply-each loaded the layer's state again
        after each file that wrote, one generator run per file, so the 118
        chunks of Mainland's people took about an hour (TOOL-0690). Files
        that touch no other file's records, strings or table keys are judged
        against one state and written together; the rest go one by one."""
        self.make(self.records())
        items = {i['type']: i for i in self.extract('name,line,literal')}
        files = {'line': [self.answer(items['DialogueInfo'], 'Dos, arreglado.')],
                 'literal': [self.answer(items['Script'], 'Despierta.')],
                 'name': [self.answer(items['names'], 'Ana')],
                 'again': [self.answer(items['DialogueInfo'], 'Dos, otra vez.')]}
        code, found, loads = self.each_file(files, ['line', 'literal', 'name'])
        self.assertEqual(code, 0, found)
        self.assertEqual(loads, 1)
        self.assertEqual({name: proc.code for name, proc in found.items()},
                         {'line': 0, 'literal': 0, 'name': 0})
        self.assertIn('batch apply: 1 records in the store of ed, 0 no-ops',
                      found['line'].out)
        self.assertIn('names.tsv -0 +1 rows', found['name'].out)
        self.assertEqual(self.shown(), {'line': 'Dos, arreglado.', 'literal': 'Despierta.',
                                        'name': 'Ana'})
        # "again" and "line" answer one string: they go in turn, in order,
        # each judged after the one before wrote; "literal" is a no-op now.
        code, found, loads = self.each_file(files, ['again', 'literal', 'line'])
        self.assertEqual(code, 0, found)
        self.assertEqual(loads, 2)
        self.assertIn('0 records in the store of ed, 1 no-ops', found['literal'].out)
        self.assertIn('1 records in the store of ed, 0 no-ops', found['again'].out)
        self.assertIn('1 records in the store of ed, 0 no-ops', found['line'].out)
        self.assertEqual(self.shown()['line'], 'Dos, arreglado.')

    def test_apply_each_keeps_no_links_of_a_judged_file(self) -> None:
        """Why it exists: a real apply-each kept each judged file's links,
        a copy of the layer's spoken lines and manifest, until it wrote;
        over 226 chunks of Tamriel Rebuilt that took 40 GB (TOOL-0732).
        `commit` judges the links of the files it writes again."""
        self.make(self.records())
        items = {i['type']: i for i in self.extract('name,line,literal')}
        files = {'line': [self.answer(items['DialogueInfo'], 'Dos, arreglado.')],
                 'literal': [self.answer(items['Script'], 'Despierta.')]}
        kept: list[Any] = []
        real = mod_batch.partition

        def seen(paths: Any, judged: Any) -> Any:
            kept.extend(judged.values())
            return real(paths, judged)
        with patch('tools.mods.batch.partition', seen):
            code, found, _loads = self.each_file(files, ['line', 'literal'])
        self.assertEqual(code, 0, found)
        self.assertEqual(len(kept), 2)
        self.assertEqual([judged.links for judged in kept], [None, None])
        self.assertEqual(self.shown()['line'], 'Dos, arreglado.')

    def test_apply_each_writes_nothing_when_one_file_fails(self) -> None:
        self.make(self.records())
        items = {i['type']: i for i in self.extract('name,line,literal')}
        files = {'good': [self.answer(items['DialogueInfo'], 'Dos, arreglado.')],
                 'bad': [self.answer(items['Script'], '')]}
        code, found, _loads = self.each_file(files, ['good', 'bad'])
        self.assertEqual(code, 1)
        # Only the failing file has a section: the good one was never written.
        self.assertEqual(list(found), ['bad'])
        self.assertIn('nothing written', found['bad'].out)
        self.assertNotEqual(self.shown()['line'], 'Dos, arreglado.')

    def test_two_batches_meet_on_a_record_a_string_or_a_table_key(self) -> None:
        def touched(records: set[Any] = set(), strings: set[Any] = set(),
                    tables: set[Any] = set()) -> mod_batch.Touched:
            return mod_batch.Touched(set(records), set(strings), set(tables))
        key = ('DialogueInfo', 'kept', 'k2')
        self.assertTrue(touched({key}).meets(touched({key})))
        self.assertTrue(touched(strings={(key, 'text', 'A')}).meets(
            touched(strings={(key, 'text', 'A')})))
        self.assertTrue(touched(tables={('names', 'Npc:male', 'Ann')}).meets(
            touched(tables={('names', 'Npc:male', 'Ann')})))
        self.assertFalse(touched({key}, tables={('names', 'Npc', 'A')}).meets(
            touched({('Npc', '', 'ann')}, tables={('names', 'Npc', 'B')})))
        judged = {'a': mod_batch.Judged(0, [], {}, [], None, 0, 0, '', touched({key})),
                  'b': mod_batch.Judged(0, [], {}, [], None, 0, 0, '', touched()),
                  'c': mod_batch.Judged(0, [], {}, [], None, 0, 0, '', touched({key})),
                  'cells': None}
        self.assertEqual(mod_batch.partition(['a', 'b', 'cells', 'c'], judged),
                         (['b'], ['a', 'cells', 'c']))

    def test_a_mod_layers_apply_refuses_a_file_with_verdicts_unless_finish_runs_it(self) -> None:
        """Why it exists: core's apply refused such a file, but a mod layer's
        went through and dropped C11's verdicts (plan/261126-1044/C11)."""
        self.make(self.records())
        item = next(i for i in self.extract('line') if i['id'] == 'k2')
        answer = self.answer(item, 'Dos, arreglado.', player_sex={'verdict': 'none'})
        code, _out, err = self.apply([answer])
        self.assertEqual(code, 1)
        self.assertIn('carry a player-sex verdict', err)
        self.assertEqual(self.apply([answer], dry=True)[0], 0)
        path = self.root / 'batch.out.json'
        code, _out, err = self.run_quiet(core_batch.main, [
            'apply', str(path), '--layer', 'ed', '--from-finish'])
        self.assertEqual(code, 0, err)

    def test_a_drop_row_that_names_no_parent_row_is_an_error(self) -> None:
        rows = [linkmap.Row('link', 'k2', '', 'rumores', '', '')]
        drop = linkmap.Row('drop', 'k1', '', 'rumores', '', 'gone')
        with self.assertRaises(ValueError):
            linkmap.layer_rows(rows, [drop], {})
        found = linkmap.layer_rows(rows, [drop], {'k2': 'k1'})
        self.assertEqual((found.parent, found.drops), ([], [drop]))

    def test_a_text_gained_in_another_topic_needs_no_speaker_lookup(self) -> None:
        strings: list[Record] = [
            {'type': 'DialogueInfo', 'field': 'text', 'dialogue_type': 'Topic',
             'topic': topic, 'id': rid, 'english': text, 'core_en': old}
            for topic, rid, text, old in (('Advice', 'a', 'New.', 'Old.'),
                                         ('Rumors', 'b', 'Old.', None))]
        with patch.object(generate, 'read_placed') as read:
            self.assertEqual(linkmap.text_moves(strings, linkmap.ancestor_records('ed')), {})
            read.assert_not_called()

    def test_a_parent_rows_follow_a_text_the_mod_moves_to_another_line(self) -> None:
        """Why it exists: PfP swaps the texts of two lines of one speaker
        (Arrille's advice, the Dagoth greetings), and core's rows, keyed by
        INFO id, stayed on the id the text left."""
        records = self.records()
        records[8] = fx.info('k2', 'k1', 'Kept one.')
        records.insert(8, fx.info('k1', '', 'Kept two.', 'k2'))
        core = fx.core()
        core['04_Dialogue/0002_kept.json'] = [
            fx.topic('kept'), fx.info('k1', '', 'Uno, @rumores#.', 'k2'),
            fx.info('k2', 'k1', 'Dos.')]
        self.make(records, core_files=core)
        manifest = '# ' + '\t'.join(linkmap.COLUMNS) + '\n'
        write(self.tree.place('core', 'links'), manifest + 'link\tk1\t\trumores\t\t\n')
        items = {i['id']: i for i in self.extract('line')}
        self.assertEqual((items['k1']['links']['link'], items['k2']['links']['link']),
                         ([], ['rumores']))
        code, out, err = self.apply([self.answer(items['k1'], 'Dos.'),
                                     self.answer(items['k2'], 'Uno, @rumores#.')], dry=True)
        self.assertEqual(code, 0, err)
        self.assertIn('links.tsv -0 +0 rows', out)
        strings = [{'type': 'DialogueInfo', 'field': 'text', 'dialogue_type': 'Topic',
                    'topic': 'kept', 'id': rid, 'twin_of': twin, 'english': en,
                    'core_en': core_en} for rid, twin, en, core_en in (
                        ('k1', '', 'Kept two.', 'Kept one.'),
                        ('k1F', 'k1', 'Kept two.', 'Kept one.'),
                        ('k2', '', 'Kept one.', 'Kept two.'),
                        ('k3', '', 'Kept one.', 'Kept three.'))]
        speaker = [{'type': 'DialogueInfo', 'id': rid, 'speaker_id': who}
                   for rid, who in (('k1', 'ann'), ('k2', 'ann'), ('k3', 'bob'))]
        self.assertEqual(linkmap.text_moves(strings, speaker),
                         {'k1': 'k2', 'k2': 'k1', 'k1f': 'k2'})
        # Two lines that gained k1's text leave its rows where they are.
        speaker[2]['speaker_id'] = 'ann'
        self.assertEqual(linkmap.text_moves(strings, speaker), {'k2': 'k1'})

    def test_both_halves_of_a_split_line_are_items_and_apply_writes_both(self) -> None:
        core = fx.core()
        core['04_Dialogue/0002_kept.json'] = [
            fx.topic('kept'), fx.info('k1', '', 'Uno.', 'k2'),
            fx.info('k2', 'k1', 'Dos.', 'k2F', filters=[fx.pc_sex(0)]),
            fx.info('k2F', 'k2', 'Dos, ella.', filters=[fx.pc_sex(1)])]
        self.make(self.records(), core_files=core)
        items = {i['id']: i for i in self.extract('line')}
        male, twin = items['k2'], items['k2F']
        self.assertEqual((twin['en'], twin['es'], twin['twin_of'], twin['meta']['key']),
                         ('Kept two, fixed.', 'Dos, ella.', 'k2', 'DialogueInfo:kept:k2F'))
        self.assertEqual(twin['pair'], {'half': 'female', 'other_id': 'k2', 'other_es': 'Dos.'})
        self.assertEqual(male['pair'], {'half': 'male', 'other_id': 'k2F',
                                        'other_es': 'Dos, ella.'})
        self.assertNotIn('twin_of', male)
        self.assertEqual(self.apply([self.answer(male, 'Dos, arreglado.'),
                                     self.answer(twin, 'Dos, arreglada.')])[0], 0)
        twin_own = mod_store.read(self.tree, 'ed').field(('DialogueInfo', 'kept', 'k2f'), 'text')
        assert twin_own is not None
        self.assertEqual(twin_own.english, mod_store.fingerprint('Kept two, fixed.'))
        made = {str(r.get('id')): r for r in generate.Generator(self.tree, 'ed').run().records}
        self.assertEqual((made['k2']['text'], made['k2F']['text']),
                         ('Dos, arreglado.', 'Dos, arreglada.'))

    def test_a_twin_carries_its_verdict_and_items_it_need_not_change_are_prewritten(
            self) -> None:
        """Why it exists: a mod twin's items lacked its male line's verdict,
        which core's carry (`player_sex_scan --report`), and every Choice
        label of a split line went to a writer, though most only copy the
        male line's: 949 such items in TR's split run."""
        from tools.checks import player_sex_review as review
        records = fx.source()
        records[8]['script_text'] = 'Choice "Sure" 1 "I am a traveler" 2'
        entry = ('## DEV-ED-1. A declared change (2026-10-24)\nSource: a.\nOurs: b.\n'
                 'Records: k2.\nWhy: c.\n')
        male = fx.own('DialogueInfo', 'k2', {'text': 'Kept two.'}, text='Dos.', literals={
            'script_text': {'Sure': 'Claro', 'I am a traveler': 'Soy viajero'}}, _topic='kept')

        def setup(shape: str) -> None:
            self.make(records, store=[fx.header_own(records), male])
            write(self.tree.place('ed', 'deviations'), '# Deviations\n\n' + entry)
            write(self.tree.place('ed', 'overrides'), '# ' + '\t'.join(overrides.COLUMNS)
                  + '\n' + '\t'.join(('DialogueInfo:kept:k2', 'split',
                                      overrides.filters_fingerprint(None), 'DEV-ED-1: a row'))
                  + '\n')
            digest = review.review_hash('Dos.', ['Claro', 'Soy viajero'], 'Topic')
            write(self.tree.place('ed', 'player-sex-reviewed'), '\n'.join(review.HEAD) + '\n'
                  + '\t'.join((fx.MOD, 'k2', 'kept', 'Topic', digest, 'twin', 'sweep',
                               'viajero', shape, 'she is a traveler')) + '\n')

        for shape, copied in (('address', {'Sure'}), (review.CHOICE_SHAPE, {'Dos.'})):
            with self.subTest(shape=shape):
                setup(shape)
                items = [i for i in self.extract('line,literal') if i['id'] == 'k2F']
                self.assertEqual({i['en'] if i['field'] != 'text' else 'Dos.'
                                  for i in items if 'prewritten' in i}, copied)
                for item in items:
                    self.assertIn(f'player-sex:verdict:viajero [{shape}] why: she is a traveler',
                                  item['flags'])
                # The prewritten items come last, in a chunk of their own,
                # with its answer; `prepare` hands that chunk to no writer.
                chunks = sorted(self.root.glob('batch.[0-9][0-9][0-9].json'))
                self.assertEqual([run_loop.prewritten(path) for path in chunks],
                                 [False, True])
                answer = json.loads(chunks[-1].with_suffix('.out.json').read_text())
                self.assertEqual({(a['field'], a['es_new']) for a in answer},
                                 {('text', 'Dos.')} if 'Dos.' in copied
                                 else {('script_text:literal', 'Claro')})
                self.assertFalse(chunks[0].with_suffix('.out.json').exists())
                code, _out, err = self.apply(answer, dry=True)
                self.assertEqual(code, 0, err)
        # A twin whose male line has no current verdict gets no flag.
        setup('address')
        write(self.tree.place('ed', 'player-sex-reviewed'), '\n'.join(review.HEAD) + '\n')
        self.assertFalse([i for i in self.extract('line,literal')
                          if any(str(f).startswith('player-sex:') for f in i['flags'])])

    def speaker_copy_items(self, change: str, line: str, fingerprint: str, store: list[Record],
                           verdict: bool) -> tuple[dict[str, Record], str]:
        """Extract the line items of a layer that splits `line` by speaker
        sex with a `change` row and owns `store`, with a current
        choice-label twin verdict on the line when `verdict`; the items by
        id, and extract's stderr."""
        from tools.checks import player_sex_review as review
        records = fx.source()
        self.make(records, store=[fx.header_own(records)] + store)
        write(self.tree.place('ed', 'deviations'), '# Deviations\n\n'
              '## DEV-ED-1. A declared change (2026-10-24)\nSource: a.\nOurs: b.\n'
              f'Records: {line}.\nWhy: c.\n')
        write(self.tree.place('ed', 'overrides'), '# ' + '\t'.join(overrides.COLUMNS) + '\n'
              + '\t'.join((f'DialogueInfo:kept:{line}', change, fingerprint,
                           'DEV-ED-1: a row')) + '\n')
        digest = review.review_hash({'k1': 'Uno.', 'k2': 'Dos.'}[line], [], 'Topic')
        write(self.tree.place('ed', 'player-sex-reviewed'), '\n'.join(review.HEAD) + '\n'
              + ('\t'.join((fx.MOD, line, 'kept', 'Topic', digest, 'twin', 'sweep',
                            'viajero', review.CHOICE_SHAPE, 'she is a traveler')) + '\n'
                 if verdict else ''))
        selection = mod_strings.selection_of(argparse.Namespace(
            kinds='line', types=None, reasons='new,changed,own'))
        report = self.root / 'strings.tsv'
        report.write_text(mod_strings.tsv(mod_strings.selected(self.tree, 'ed', selection)))
        out = self.root / 'batch.json'
        code, _out, err = self.run_quiet(core_batch.main, [
            'extract', str(report), str(out), '--layer', 'ed', '--chunk', '40'])
        self.assertEqual(code, 0, err)
        return {i['id']: i for i in json.loads(out.read_text())}, err

    def test_a_speaker_sex_copy_takes_no_player_sex_verdict(self) -> None:
        """Intent: only a player-sex twin takes its line's player-sex verdict.
        Why it exists: Codex's review of TOOL-0895 found that `add_verdicts`
        read every item with `twin_of` as a player-sex twin, so a speaker-sex
        copy `<id>W` was named as missing a verdict it never needs, and a
        choice-label verdict on its line marked the copy `prewritten` with
        the Male line's wording. Scenario: the mod's own line k2 split by
        `own-speaker-split`, and core's line k1 split by `speaker-split`
        (TOOL-0783), each with and without such a verdict on the line."""
        core_k1 = fx.core()['04_Dialogue/0002_kept.json'][1]
        # The `speaker-split` copy needs our Spanish to build at all.
        una = fx.own('DialogueInfo', 'k1W', {'text': 'Kept one.'}, text='Una.', _topic='kept')
        cases = (
            (overrides.OWN_SPEAKER_SPLIT, 'k2',
             overrides.filters_fingerprint(fx.source()[8].get('filters')), [], ''),
            (overrides.SPEAKER_SPLIT, 'k1', overrides.line_fingerprint(core_k1), [una], 'Una.'))
        for change, line, fingerprint, store, es in cases:
            for verdict in (True, False):
                with self.subTest(change=change, verdict=verdict):
                    items, err = self.speaker_copy_items(change, line, fingerprint, store,
                                                         verdict)
                    copy_ = items[line + 'W']
                    self.assertEqual((copy_['twin_of'], copy_.get('speaker_copy'), copy_['es']),
                                     (line, True, es))
                    if change == overrides.OWN_SPEAKER_SPLIT:
                        # The pair `copy_only` reads: the Male line's
                        # "Dos.", which a player twin would copy.
                        self.assertEqual(copy_['pair'], {'half': 'female', 'other_id': 'k2',
                                                         'other_es': 'Dos.'})
                    self.assertFalse([f for f in copy_['flags']
                                      if str(f).startswith('player-sex:')])
                    self.assertNotIn('prewritten', copy_)
                    self.assertNotIn('no current twin verdict', err)

    def test_a_bad_item_fails_and_nothing_is_written(self) -> None:
        self.make(self.records())
        items = {i['field']: i for i in self.extract('name,literal')}
        stale = dict(items['name'], meta=dict(items['name']['meta'], english='Anne'))
        cases = [(self.answer(items['text:literal'], 'Di "hola"'), 'no double quote'),
                 (self.answer(items['name'], 'Ana ă'), 'Windows-1252'),
                 (self.answer(items['name'], 'Ana “la”'), 'typography: quotes'),
                 (self.answer(stale, 'Ana'), "no record of the source takes the shared "
                                             "Npc:male name 'Anne' now")]
        for item, message in cases:
            with self.subTest(message=message):
                code, _out, err = self.apply([item])
                self.assertEqual(code, 1)
                self.assertIn(message, err)
        self.assertEqual(len(list(mod_store.read(self.tree, 'ed').owned())), 1)
        self.assertFalse(self.tree.place('ed', 'names').exists())

    def test_a_typography_keep_row_of_the_layer_excuses_its_finding(self) -> None:
        """Why it exists: the apply ran the typography rules alone, so a
        line kept as written in-world tongue (DEC-0012) failed the batch
        that the layer's `typography` check passes by its keep row."""
        self.make(self.records())
        item = self.answer({i['id']: i for i in self.extract('line')}['k2'], 'Skai? Dos.')
        code, _out, err = self.apply([item], dry=True)
        self.assertEqual(code, 1)
        self.assertIn('typography: marks DialogueInfo:k2', err)
        write(self.tree.place('ed', 'typography-keep'),
              '# rule\trecord\tnote\nmarks\tDialogueInfo:k2\tTa\'agra as written.\n')
        code, _out, err = self.apply([item], dry=True)
        self.assertEqual(code, 0, err)

    def test_a_header_keep_row_names_the_record_as_the_check_does(self) -> None:
        """Why it exists: the apply named a header `Header:` (its empty id
        after a colon), so the layer's `numbers  Header` row, which the
        `typography` check reads for a Nexus page id, excused nothing and
        C21's Mainland header failed its dry run."""
        self.make(self.records())
        item = self.answer(self.extract('description', 'own')[0], 'Un mod. Página 60800.')
        code, _out, err = self.apply([item], dry=True)
        self.assertEqual(code, 1)
        self.assertIn('typography: numbers Header', err)
        write(self.tree.place('ed', 'typography-keep'),
              '# rule\trecord\tnote\nnumbers\tHeader\tthe id of the Nexus page\n')
        code, _out, err = self.apply([item], dry=True)
        self.assertEqual(code, 0, err)

    def aligned(self) -> None:
        """Core's aligned table: two names whose English differs from the
        mod's Ann only in format, one the very same, one other."""
        write(self.tree.aligned('core'),
              'type\tid\tfield\ten\tes\tmatch\ttopic\n'
              'Npc\tann2\tname\tAnn \tAna B\t\t\n'
              'Npc\tann1\tname\tAnn\tAna A\t\t\n'
              'Npc\tann3\tname\tann.\tAna C\t\t\n'
              'Npc\tanna\tname\tAnna\tAnna\t\t\n')

    def test_twins_match_cores_english_of_the_same_words_the_very_same_first(self) -> None:
        """Why it exists: twins matched only the very English, so a core line
        that differed by a double space (BM_WolfGiver) was no twin."""
        self.make(self.records())
        self.aligned()
        ann = {i['id']: i for i in self.extract('name')}['Npc:male:Ann']
        self.assertEqual(ann['twins'], [
            {'type': 'Npc', 'id': 'ann1', 'topic': '', 'es': 'Ana A'},
            {'type': 'Npc', 'id': 'ann2', 'topic': '', 'en': 'Ann ', 'es': 'Ana B'},
            {'type': 'Npc', 'id': 'ann3', 'topic': '', 'en': 'ann.', 'es': 'Ana C'}])
        code, out, _err = self.run_quiet(core_ctx.main, ['Npc', 'ann', '--layer', 'ed'])
        self.assertEqual(code, 0)
        self.assertIn('  Npc:ann3: Ana C  (en: ann.)', out)
        self.assertNotIn('Npc:anna', out)

    def test_a_line_carries_who_hears_it_in_each_build_the_layer_reaches(self) -> None:
        self.make(self.records())
        asked: list[tuple[str, set[tuple[str, str]]]] = []

        class Hearing:
            def line(self, topic: str, iid: str) -> str | None:
                return f'ed: female; core: its own text ({topic} {iid})'

        def hearing_of(layer: str, lines: set[tuple[str, str]]) -> Hearing:
            asked.append((layer, lines))
            return Hearing()
        with patch.object(core_batch, 'hearing_of', hearing_of):
            items = {(i['id'], i['field']): i for i in self.extract('line')}
        self.assertEqual(items[('k2', 'text')]['context']['audience'],
                         'ed: female; core: its own text (kept k2)')
        self.assertEqual(asked, [('ed', {('kept', 'k2')})])

    def test_a_strings_shown_spanish_is_what_the_build_resolved(self) -> None:
        """tools/mods/batch.py#shown_es: an inherited or voiced string has no
        `core_es`, yet the plugin ships its Spanish."""
        where = generate.Where('DialogueInfo', ('Hello', 'n1'), 'DialogueInfo', 'n1', 'Hello')
        def found(status: str, spanish: str) -> generate.Resolved:
            return generate.Resolved(where, 'text', 'One.', status, spanish, None, None)
        self.assertEqual(mod_batch.shown_es(found(generate.INHERITED, 'Uno.')), 'Uno.')
        self.assertEqual(mod_batch.shown_es(found(generate.VOICED, 'Uno.')), 'Uno.')
        self.assertEqual(mod_batch.shown_es(found(generate.NEW_STRING, '')), '')

    def test_a_literal_carries_the_parents_literals_of_its_english(self) -> None:
        """Why it exists: a literal's `twins` were empty, yet the `twins`
        check holds a mod literal to core's literal of the same English."""
        records = self.records()
        records[2] = fx.script('new', 'short y', 'MessageBox "Hello there."')
        self.make(records)
        items = {(i['id'], i['en']): i for i in self.extract('literal')}
        self.assertEqual(items[('new', 'Hello there.')]['twins'],
                         [{'type': 'Script', 'id': 'scr', 'es': 'Hola.'}])
        # A literal no parent record shows has none.
        self.assertEqual(items[('scr', 'Wake up.')]['twins'], [])

    def test_a_books_text_carries_its_name(self) -> None:
        """Why it exists: `context_of` drops the text fields, so a book's
        writer could not see its title."""
        book = {'type': 'Book', 'flags': '', 'id': 'tome', 'name': 'Old Tome',
                'text': 'Once upon a time.', 'mesh': 'm.nif', 'icon': 'i.dds', 'script': '',
                'enchanting': '', 'data': {'weight': 1.0, 'value': 1, 'flags': 0,
                                           'skill': 'None', 'enchantment': 0}}
        self.make(self.records() + [book])
        items = {(i['id'], i['field']): i for i in self.extract('book')}
        self.assertEqual(items[('tome', 'text')]['context']['name'],
                         {'en': 'Old Tome', 'es': ''})
        write(self.tree.place('ed', 'names'),
              '# type\tenglish\tspanish\tnote\nBook\tOld Tome\tTomo viejo\t\n')
        items = {(i['id'], i['field']): i for i in self.extract('book')}
        self.assertEqual(items[('tome', 'text')]['context']['name'],
                         {'en': 'Old Tome', 'es': 'Tomo viejo'})

    def book(self, bid: str, name: str, text: str) -> Record:
        return {'type': 'Book', 'flags': '', 'id': bid, 'name': name, 'text': text,
                'mesh': 'm.nif', 'icon': 'i.dds', 'script': '', 'enchanting': '',
                'data': {'weight': 1.0, 'value': 1, 'flags': 0, 'skill': 'None',
                         'enchantment': 0}}

    def test_books_of_one_english_are_one_item_and_apply_writes_each(self) -> None:
        """Why it exists: TD has 373 books whose English repeats another's,
        each written apart, and nothing held their Spanish together."""
        records = self.records() + [self.book('tome', 'Old Tome', 'Once upon a time.'),
                                    self.book('other', 'Other', 'Something else.'),
                                    self.book('tome2', 'Old Tome, Copy', 'Once upon a time.'),
                                    self.book('tome3', 'Old Tome, Done', 'Once upon a time.')]
        self.make(records, store=[fx.header_own(records), fx.own(
            'Book', 'tome3', {'text': 'Once upon a time.'}, text='Había una vez.')])
        items = [i for i in self.extract('book') if i['type'] == 'Book']
        # A book of the layer that shows the English in Spanish already is a twin.
        self.assertEqual(items[0]['twins'], [
            {'type': 'Book', 'id': 'tome3', 'layer': 'ed', 'es': 'Había una vez.'}])
        self.assertEqual([i['id'] for i in items], ['tome', 'other'])
        tome = items[0]
        self.assertEqual(tome['meta']['copies'], [
            {'type': 'Book', 'id': 'tome2', 'key': 'Book:tome2', 'record': 'Book:tome2'}])
        self.assertEqual(tome['context']['copies'], [
            {'id': 'tome2', 'es': '', 'name': {'en': 'Old Tome, Copy', 'es': ''}}])
        # The selection holds each record once: the copy through its item.
        rows = mod_strings.rows_of(mod_strings.selected(self.tree, 'ed', mod_strings.selection_of(
            argparse.Namespace(kinds='book', types=None, reasons=None))))
        self.assertEqual(mod_strings.extract_problems(rows, [items]), [])
        # The gate holds the item's books to the layer's book of that text.
        code, _out, err = self.apply([self.answer(tome, 'Érase una vez.')], dry=True)
        self.assertEqual(code, 1)
        self.assertIn('copies: book any: "Once upon a time." reads 2 ways', err)
        code, _out, err = self.apply([self.answer(tome, 'Había una vez.')])
        self.assertEqual(code, 0, err)
        store = mod_store.read(self.tree, 'ed')
        self.assertEqual([store.field(('Book', key), 'text').spanish for key in ('tome', 'tome2')],
                         ['Había una vez.', 'Había una vez.'])

    def test_literal_twins_show_each_wording_once_the_most_common_first(self) -> None:
        found = {'Yes': [{'type': 'Script', 'id': f's{n}', 'es': 'Sí'} for n in range(3)]
                 + [{'type': 'Script', 'id': 'odd', 'es': 'Si'},
                    {'type': 'Script', 'id': 'mine', 'es': 'Vale'}]}
        self.assertEqual(mod_batch.literal_twins_of(found, ' Yes ', 'script:MINE'), [
            {'type': 'Script', 'id': 's0', 'es': 'Sí', 'records': 3},
            {'type': 'Script', 'id': 'odd', 'es': 'Si'}])

    def test_a_text_without_words_is_its_own_twin_key(self) -> None:
        self.assertEqual(mod_batch.twin_key('...'), ('', '...'))
        self.assertNotEqual(mod_batch.twin_key('...'), mod_batch.twin_key('!!!'))
        self.assertEqual(mod_batch.twin_key('Hello,  there'), mod_batch.twin_key('hello there.'))


class CtxTests(Fixture):
    def test_ctx_shows_the_mods_english_and_cores_line(self) -> None:
        self.make(self.records())
        code, out, _err = self.run_quiet(core_ctx.main, ['DialogueInfo', 'k2', '--layer', 'ed'])
        self.assertEqual(code, 0)
        self.assertIn('== DialogueInfo:kept:k2', out)
        self.assertIn("status: own Spanish needed: English differs from core's", out)
        self.assertIn('en (mod): Kept two, fixed.', out)
        self.assertIn('en (core): Kept two.', out)
        self.assertIn('es (core): Dos.', out)
        self.assertIn('core: just ctx DialogueInfo k2', out)

    def test_ctx_shows_who_hears_a_line_from_the_mod_layer(self) -> None:
        self.make(self.records())
        seen: list[tuple[str, set[tuple[str, str]]]] = []

        class Hearing:
            def __init__(self, layer: str, lines: set[tuple[str, str]]) -> None:
                seen.append((layer, lines))

            def line(self, _topic: str, _iid: str) -> str:
                return 'ed: male; core: its own text'
        with patch('tools.checks.audience.Hearing', Hearing):
            code, out, _err = self.run_quiet(core_ctx.main,
                                             ['DialogueInfo', 'k2', '--layer', 'ed'])
        self.assertEqual(code, 0)
        self.assertIn('audience: ed: male; core: its own text', out)
        self.assertEqual(seen, [('ed', {('kept', 'k2')})])

    def test_several_records_print_as_their_own_calls_from_one_run(self) -> None:
        self.make(self.records())
        pairs = [['DialogueInfo', 'k2'], ['Npc', 'ann'], ['script', 'SCR']]
        alone = [self.run_quiet(core_ctx.main, pair + ['--layer', 'ed'])[1] for pair in pairs]
        self.assertTrue(all(alone))
        runs: list[bool] = []
        real = generate.Generator.run

        def run(generator: generate.Generator) -> generate.Generated:
            runs.append(gc.isenabled())
            return real(generator)
        with patch.object(generate.Generator, 'run', run), \
                patch.dict(os.environ, {'MW_DATA': '/data'}):
            code, out, err = self.run_quiet(core_ctx.main, sum(pairs, []) + ['--layer', 'ed'])
        # No build, so the slow run says on stderr how to make it fast.
        self.assertEqual((code, out), (0, ''.join(alone)))
        self.assertEqual(err, 'strings: ed has no current build, so this is a slow fresh run; '
                         'run `just build ed` once\n')
        with patch.dict(os.environ):
            os.environ.pop('MW_DATA', None)
            err = self.run_quiet(core_ctx.main, pairs[0] + ['--layer', 'ed'])[2]
        self.assertIn('; set MW_DATA, then run `just build ed` once', err)
        self.assertEqual(runs, [False])  # one load, the collector paused (TOOL-0685)
        self.assertTrue(gc.isenabled())

    def test_a_record_that_matches_nothing_is_named_and_the_rest_print(self) -> None:
        self.make(self.records())
        alone = self.run_quiet(core_ctx.main, ['Npc', 'ann', '--layer', 'ed'])[1]
        code, out, err = self.run_quiet(
            core_ctx.main, ['Npc', 'nobody', 'Npc', 'ann', 'Book', 'ann', '--layer', 'ed'])
        self.assertEqual((code, out), (1, alone))
        self.assertIn("matching 'nobody' in layer ed", err)
        self.assertIn("matching 'ann' in layer ed", err)
        self.assertIn('read as the pairs Npc nobody, Npc ann, Book ann; quote an id', err)

    def test_a_held_line_that_got_no_string_is_a_tool_fault(self) -> None:
        """A line the mod holds and that owes a string, but which this run
        gave none, exits 2 and says so; it is no "no record" miss."""
        self.make(self.records())
        real = mod_strings.current

        def current(*args: Any, **kwargs: Any) -> mod_strings.Current:
            got = real(*args, **kwargs)
            return mod_strings.Current([row for row in got.rows if row['id'] != 'k2'],
                                       got.records, got.held, got.fresh)
        with patch.object(mod_strings, 'current', current):
            code, out, err = self.run_quiet(core_ctx.main,
                                            ['DialogueInfo', 'k2', '--layer', 'ed'])
        self.assertEqual((code, out), (2, ''))
        self.assertIn('the mod holds DialogueInfo:kept:k2, but this run gave it no visible '
                      'string (fresh run: yes)', err)
        self.assertNotIn('no visible string of a record matching', err)

    def test_a_line_deleted_or_emptied_since_the_report_owes_no_string(self) -> None:
        """Codex's review: an older report's row for a line the mod has since
        deleted or emptied is no proof the line owes a string."""
        from tools.mods import ctx as mod_ctx
        key = 'DialogueInfo:kept:k2'
        line = {'type': 'DialogueInfo', 'id': 'k2', 'text': 'Kept two.'}
        for rec, owed, why in (
                (dict(line, deleted=True), False, 'a deleted line'),
                (dict(line, text=''), False, 'its text is empty'),
                (line, True, 'no visible string (fresh run: yes)'),
                ({'type': 'Npc', 'id': 'k2'}, True, 'no visible string (fresh run: yes)')):
            with self.subTest(rec=rec):
                got = mod_ctx.no_string(key, rec, True, lambda: {key})
                self.assertEqual(got[0], owed)
                self.assertIn(why, got[1])
        self.assertFalse(mod_ctx.no_string(key, {'type': 'Npc', 'id': 'k2'}, True, set)[0])

    def test_list_counts_the_strings_it_matches_on_stderr(self) -> None:
        """An empty list comes with a count line, so nothing to do never
        looks like a broken run."""
        self.make(self.records())
        code, out, err = self.run_quiet(mod_strings.main, [
            'list', '--layer', 'ed', '--counts', '--reasons', 'voice'])
        self.assertEqual((code, out), (0, '\n'))
        self.assertRegex(err, r'strings: 0 of \d+ visible strings match \(reasons: voice\)')


class RunTests(Fixture):
    def test_prepare_on_a_mod_layer_extracts_the_selected_strings(self) -> None:
        self.make(self.records())
        seen: list[list[str]] = []

        def runner_(cmd: list[str]) -> run_loop.Proc:
            seen.append(cmd)
            return run_loop.Proc(0, '"tmp/batches/p1.000.json",\n', '')
        with patch.object(run_loop, 'tracked', lambda *_a: True):
            code, out, _err = self.run_quiet(run_loop.main, [
                'prepare', 'p1', '1', '2', '--brief', 'b.md', '--what', 'names',
                '--layer', 'ed', '--kinds', 'name,literal', '--journal', 'Q one',
                '--topic', "a'b", '--topic', 'c', '--chunk', '20', '--words', '900'],
                runner_, self.root)
        self.assertEqual(code, 0)
        self.assertEqual(seen[0][:4], ['python3', '-m', 'tools.mods.strings', 'units'])
        self.assertIn('name,literal', seen[0])
        self.assertEqual(seen[0][-10:], ['--journal', 'Q one', '--topic', "a'b", '--topic', 'c',
                                         '--chunk', '20', '--words', '900'])
        args = json.loads((self.root / 'tmp/runs/p1-1-2.args.json').read_text())
        self.assertEqual((args['layer'], args['chunks'], args['run']['units']),
                         ('ed', ['tmp/batches/p1.000.json'], ['p1']))

    def test_an_id_list_keeps_only_its_records(self) -> None:
        """Why it exists: a run could not take a hand-picked set of records."""
        records = self.records()
        records[2] = fx.script('new', 'short y', 'MessageBox "Hello there."')
        self.make(records)
        ids = self.root / 'ids.txt'
        ids.write_text('# a comment\nscript:NEW\nann\n')
        selection = mod_strings.selection_of(argparse.Namespace(
            kinds='name,literal', types=None, reasons=None, ids=str(ids)))
        self.assertEqual(sorted(s.where.shown for s in
                                mod_strings.selected(self.tree, 'ed', selection)),
                         ['Npc:ann', 'Script:new'])
        ids.write_text('# nothing\n')
        with self.assertRaises(ValueError):
            mod_strings.selection_of(argparse.Namespace(
                kinds=None, types=None, reasons=None, ids=str(ids)))
        seen: list[list[str]] = []

        def runner_(cmd: list[str]) -> run_loop.Proc:
            seen.append(cmd)
            return run_loop.Proc(0, '"tmp/batches/p1.000.json",\n', '')
        with patch.object(run_loop, 'tracked', lambda *_a: True):
            self.run_quiet(run_loop.main, [
                'prepare', 'p1', '1', '2', '--brief', 'b.md', '--what', 'books',
                '--layer', 'ed', '--ids', 'ids.txt'], runner_, self.root)
        self.assertIn(['--ids', 'ids.txt'], [seen[0][i:i + 2] for i in range(len(seen[0]))])

    def test_units_writes_chunks_of_the_selection(self) -> None:
        self.make(self.records())
        with patch.object(self.tree, 'root', self.root):
            code, out, _err = self.run_quiet(mod_strings.main, [
                'units', '--layer', 'ed', '--prefix', 'p1', '--kinds', 'name,literal'])
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines()[-1], '"tmp/batches/p1.000.json",')
        items = json.loads((self.root / 'tmp/batches/p1.000.json').read_text())
        self.assertEqual(sorted(i['field'] for i in items), ['name', 'text:literal'])

    def test_units_cuts_chunks_first_to_last_by_size(self) -> None:
        """Why it exists: a chunk of 40 `names` items, each with every record
        of its name, could outgrow a writer's context (plan/261126-1044/FU27);
        chunks first..last must be the size-cut ones."""
        self.make(self.records())
        batches = self.root / 'tmp/batches'
        runs: list[tuple[str, str, list[Any]]] = []
        for first, last in ((1, 2), (2, 2)):
            with patch.object(self.tree, 'root', self.root), \
                    patch.object(mod_batch, 'CHUNK_BYTES', 1):
                code, out, err = self.run_quiet(mod_strings.main, [
                    'units', '--layer', 'ed', '--prefix', 'p1', '--kinds', 'name,literal',
                    '--first', str(first), '--last', str(last)])
            self.assertEqual(code, 0)
            runs.append((out, err, [json.loads(p.read_text())
                                    for p in sorted(batches.glob('p1.[0-9][0-9][0-9].json'))]))
        (out, err, both), (_out, _err, second) = runs
        self.assertIn('2 selected in 2 chunks', out)
        self.assertEqual([len(c) for c in both], [1, 1])
        self.assertEqual(second, both[1:])
        self.assertIn('p1.000.json holds ', err)

    def test_packed_keeps_count_chunks_of_small_items(self) -> None:
        items = [{'type': 'Npc', 'id': f'n{i}', 'en': 'Guard'} for i in range(85)]
        self.assertEqual([len(p) for p in mod_batch.packed(items, 40)], [40, 40, 5])

    def test_packed_stops_a_chunk_at_the_byte_budget(self) -> None:
        """A chunk file holds at most CHUNK_BYTES, unless one item alone is
        larger: that item is a chunk of its own, whole."""
        sizes = [250, 250, 250, 2000, 100, 100]
        items = [{'type': 'names', 'id': f'Book:b{i}', 'en': 'x' * n}
                 for i, n in enumerate(sizes)]
        err = io.StringIO()
        with patch.object(mod_batch, 'CHUNK_BYTES', 1000), contextlib.redirect_stderr(err):
            pieces = mod_batch.packed(items, 40)
            paths = mod_batch.write_pieces(self.root / 'b.json', items, pieces)
        self.assertEqual(err.getvalue().splitlines(),
                         ['batch extract: b.001.json holds names:Book:b3 alone, 2 kB, '
                          'over the 1 kB budget'])
        self.assertEqual([[i['id'][5:] for i in p] for p in pieces],
                         [['b0', 'b1', 'b2'], ['b3'], ['b4', 'b5']])
        for part, path in zip(pieces, paths):
            size = path.stat().st_size
            self.assertEqual(size, mod_batch.FRAME_BYTES + sum(map(mod_batch.item_bytes, part)))
            self.assertTrue(size <= 1000 or len(part) == 1)
        self.assertEqual(json.loads(paths[1].read_text()), [items[3]])
        # The budget alone closes a chunk of small items.
        small = [{'type': 'names', 'id': f'Book:b{i}', 'en': 'x' * 400} for i in range(3)]
        with patch.object(mod_batch, 'CHUNK_BYTES', 1000):
            self.assertEqual([[i['id'][5:] for i in p] for p in mod_batch.packed(small, 40)],
                             [['b0', 'b1'], ['b2']])

    def test_packed_never_cuts_a_group(self) -> None:
        """A run of one group starts the next chunk when it does not fit,
        and one larger than a chunk is a chunk of its own, whole."""
        items = [{'type': 'names', 'id': f'Book:{en}', 'en': en}
                 for en in ['a', 'b', 'v1', 'v2', 'v3', 'c', 'w1 ', 'w2', 'w3', 'w4', 'd']]
        together = {'v1': 'V', 'v2': 'V', 'v3': 'V', 'w1': 'W', 'w2': 'W', 'w3': 'W', 'w4': 'W'}

        def ids(pieces: list[list[dict[str, Any]]]) -> list[list[str]]:
            return [[i['en'].strip() for i in p] for p in pieces]
        self.assertEqual(ids(mod_batch.packed(items, 4)),
                         [['a', 'b', 'v1', 'v2'], ['v3', 'c', 'w1', 'w2'], ['w3', 'w4', 'd']])
        self.assertEqual(ids(mod_batch.packed(items, 4, together)),
                         [['a', 'b'], ['v1', 'v2', 'v3', 'c'], ['w1', 'w2', 'w3', 'w4'], ['d']])
        self.assertEqual(ids(mod_batch.packed(items, 3, together)),
                         [['a', 'b'], ['v1', 'v2', 'v3'], ['c'], ['w1', 'w2', 'w3', 'w4'], ['d']])
        # The byte budget holds a group whole too.
        with patch.object(mod_batch, 'CHUNK_BYTES', mod_batch.FRAME_BYTES + 3 * max(
                map(mod_batch.item_bytes, items))):
            self.assertEqual(ids(mod_batch.packed(items[:6], 40, together)),
                             [['a', 'b'], ['v1', 'v2', 'v3'], ['c']])

    def test_packed_by_words_keeps_each_book_whole(self) -> None:
        """Why it exists: books were cut by item count (`--chunk 6`) and a
        byte budget, so a chunk held anything from 600 to 11,000 words."""
        lengths = [400, 300, 200, 1500, 100, 100]
        items = [{'type': 'Book', 'id': f'b{n}', 'field': 'text', 'en': ' '.join(['w'] * size),
                  'meta': {'record': f'Book:b{n}'}} for n, size in enumerate(lengths)]
        pieces = mod_batch.packed(items, 40, words=1000)
        # The 1,500-word book is a chunk alone; no chunk passes 1,000 words otherwise.
        self.assertEqual([[i['id'] for i in p] for p in pieces],
                         [['b0', 'b1', 'b2'], ['b3'], ['b4', 'b5']])
        # The item count still binds.
        self.assertEqual([len(p) for p in mod_batch.packed(items, 2, words=10_000)], [2, 2, 2])

    def test_gathered_moves_a_group_to_its_first_item(self) -> None:
        items = [{'en': en} for en in ['v2', 'a', 'w1', 'v1', 'b', 'w2']]
        together = {'v1': 'V', 'v2': 'V', 'w1': 'W', 'w2': 'W'}
        self.assertEqual([i['en'] for i in mod_batch.gathered(items, together)],
                         ['v2', 'v1', 'a', 'w1', 'w2', 'b'])

    def test_read_together_refuses_a_title_in_two_groups(self) -> None:
        path = self.root / 'series.tsv'
        path.write_text('# group\tenglish\nKing Edward\tKing Edward, Part I\n\n'
                        'King Edward\tKing Edward, Part II \n')
        self.assertEqual(mod_batch.read_together(path),
                         {'King Edward, Part I': 'King Edward',
                          'King Edward, Part II': 'King Edward'})
        path.write_text('A\tx\nB\tx\n')
        with self.assertRaises(ValueError) as raised:
            mod_batch.read_together(path)
        self.assertIn("series.tsv:2: 'x' is in two groups", str(raised.exception))

    def test_spell_batch_tells_two_literals_of_one_script_apart(self) -> None:
        items = [{'type': 'Script', 'id': 's', 'field': 'text:literal', 'es_new': es,
                  'meta': {'english': en}} for en, es in (('A.', 'Uno.'), ('B.', 'Dos.'))]
        path = self.root / 'b.json'
        path.write_text(json.dumps(items))
        with patch.object(spell_batch.spell, 'hunspell', lambda words: {}):
            self.assertEqual(spell_batch.inspect([], [], [path])['items'], 2)

    def test_spell_batch_reads_a_names_items_own_entries_at_their_records(self) -> None:
        items = [{'type': 'names', 'id': 'Container:Barrel', 'field': 'name', 'es_new': 'Barril',
                  'own': [{'key': 'Container:b2', 'es_new': 'Tonnel', 'rationale': 'r'}]}]
        path = self.root / 'b.json'
        path.write_text(json.dumps(items))
        with patch.object(spell_batch.spell, 'hunspell',
                          lambda words: {w: [] for w in words if w == 'Tonnel'}):
            found = spell_batch.inspect([], [], [path])
        [row] = found['unknown']
        self.assertEqual((row['word'], [t['target']['id'] for t in row['targets']]),
                         ('Tonnel', ['b2']))

    def test_spell_batch_reads_a_dialogue_lines_literal_whole(self) -> None:
        """Why it exists: a mod layer's Choice literal of a result script
        (`script_text:literal`) and its header item, which has no id, failed
        the target check, so a run's spelling went unchecked."""
        items = [{'type': 'DialogueInfo', 'id': 'i', 'field': 'script_text:literal',
                  'es_new': 'Olvidalo.', 'meta': {'english': 'Nevermind.', 'topic': 't'}},
                 {'type': 'Header', 'id': '', 'field': 'description', 'es_new': 'Un mod.',
                  'meta': {'english': 'A mod.'}}]
        path = self.root / 'b.json'
        path.write_text(json.dumps(items))
        seen: list[list[str]] = []

        def hunspell(words: list[str]) -> dict[str, list[str]]:
            seen.append(words)
            return {}
        with patch.object(spell_batch.spell, 'hunspell', hunspell):
            self.assertEqual(spell_batch.inspect([], [], [path])['items'], 2)
        self.assertEqual(seen, [['Olvidalo', 'Un', 'mod']])


class GateTests(Fixture):
    """Plan I5: core's text gates read the layer's own strings."""

    def own(self) -> None:
        fx.write_store(self.tree, 'ed', [fx.header_own(fx.source()), fx.own(
            'Npc', 'bob', {'name': 'Bob'}, name='Coged  “Bob”',
            note='x' * 400)])

    def test_the_gates_read_own_strings(self) -> None:
        self.make()
        self.own()
        self.assertIn(('Npc:bob name', 'Coged  “Bob”'), list(glyphs.texts('ed')))
        problems, count = notes.mod_problems(self.tree, 'ed')
        self.assertEqual(count, 1)
        self.assertEqual(len(problems), 1)
        self.assertIn('notes: Npc:bob: long', problems[0])
        write(generate.strings_report(self.tree, 'ed'), generate.strings_text(
            generate.Generator(self.tree, 'ed').run().strings))
        found = {(t.record, t.field): t for t in typography.mod_texts('ed')}
        self.assertEqual(found[('Npc:bob', 'name')].en, 'Bob')
        rules = {p.rule for p in typography.problems_of(found[('Npc:bob', 'name')])}
        self.assertIn('quotes', rules)
        report = self.root / 'variety.tsv'
        write(self.tree.place('core', 'variety-lexicon'), '# peninsular\tneutral\tnote\n')
        code, out, _err = self.run_quiet(variety.main, [str(report), '--layer', 'ed'])
        self.assertIn('Npc\tbob\tname\tvosotros', report.read_text())

    def test_the_build_names_its_quest_names_by_store_key(self) -> None:
        """Why it exists: the store keeps no quest state, so the text gates
        ask the build which journal line is a quest name, shown verbatim
        (tools/mods/generate.py#quest_name_keys)."""
        self.make()
        name = fx.info('Q1', '', 'La @Casa#', quest_state='Name')
        entry = fx.info('E1', 'Q1', 'Me uní a la @Casa#.', quest_state='')
        other = fx.info('Q2', '', 'Charla', quest_state='Name')
        write(generate.built_json(self.tree, 'ed'), json.dumps([
            {'type': 'Dialogue', 'flags': '', 'id': 'MS_Quest', 'dialogue_type': 'Journal'},
            name, entry, fx.topic('Charla'), other]))
        self.assertEqual(generate.quest_name_keys(self.tree, 'ed'),
                         {('DialogueInfo', 'ms_quest', 'q1'), ('DialogueInfo', 'charla', 'q2')})

    def test_lint_holds_the_own_strings_to_the_ancestry_s_terms(self) -> None:
        """Why it exists: a mod layer's own Spanish was held to no term
        (plan/261126-1044/E10); its run's `lint` gates it as core's does."""
        self.make()
        fx.write_store(self.tree, 'ed', [fx.header_own(fx.source()),
                                         fx.own('Npc', 'bob', {'name': 'Bob'}, name='Bobby')])
        write(generate.strings_report(self.tree, 'ed'), generate.strings_text(
            generate.Generator(self.tree, 'ed').run().strings))
        write(self.tree.doc('decisions'), '# Decisions\n\n## DEC-0018. A fixture decision\n')
        write(self.tree.place('core', 'terms'), json.dumps(
            {'version': 1, 'terms': [term('bob', 'Bob', 'Roberto')], 'legacy_notes': []}))
        code, out, err = self.run_quiet(glossary.main, ['glossary.py', 'check', '--layer', 'ed',
                                                        '--json'])
        self.assertEqual(code, 0)
        found = [(item['row']['type'], item['row']['id'], item['term_id'], item['status'])
                 for item in json.loads(out)['findings']]
        self.assertEqual(found, [('Npc', 'bob', 'bob', 'divergence')])
        self.assertEqual(runner.metrics('ed:lint', out, err),
                         ({'name_issues': 1, 'prose_issues': 0, 'stale': 0, 'absent': 0}, False))

    def test_the_mod_set_runs_the_text_gates(self) -> None:
        self.make()
        names = {runner.base_name(n) for n in runner.mod_commands('ed')}
        self.assertTrue({'lint', 'spell', 'typography', 'glyphs', 'variety', 'notes'} <= names)


if __name__ == '__main__':
    unittest.main()
