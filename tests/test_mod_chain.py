"""A mod layer on a mod layer: three levels built and packed from clean
inputs (plan/261126-1044/PO1, D1, D2).

The chain mirrors Tamriel Rebuilt's: `td` (English `TD.esm`) on core,
`tr` (`TR.esm`) on `td`, and `fa` (`Fa.esp`) on `tr`, whose records take
no text at all. The entry test of the same chain, `just build` by hand
after an ancestor edit, is tests/test_build_record.py#ChainEntryTests.
"""
from __future__ import annotations

import contextlib
import io
import json
import os
from pathlib import Path
import tempfile
from typing import Any
import unittest
from unittest import mock

import mod_fixture as fx
from fixture_layers import Declared, build, build_plugins, write
from tools import layout
from tools.mods import generate, merge, pack
from tools.mods.renames import Maps

Record = dict[str, Any]

TD, TR, FA = 'TD.esm', 'TR.esm', 'Fa.esp'
TD_SIZE, TR_SIZE = 200, 300
NEWS = 'noticias de td'


def td_source() -> list[Record]:
    """TD adds a guard, a topic of its own and a cell where it places the
    guard, and changes core's line b's logic alone, so the line keeps
    core's Spanish."""
    return [fx.header([[f'{fx.MASTER}.esm', 100]], author='Td', description='TD.'),
            fx.npc('td_guard', 'Guard'),
            fx.interior('TD Hall', ['td_guard']),
            fx.topic('rumors'), fx.info('b', 'a', 'Rumor B.', 'c', speaker_class='Scout'),
            fx.topic('td news'), fx.info('n1', '', 'News.')]


def tr_source(edge: bool = True) -> list[Record]:
    """TR, on TD's English (`edge`): it gives TD's guard a script, so his
    name is one only TD translates; adds a line under TD's topic; changes
    core's line a, which core's alignment pairs with A2; and moves the
    guard TD placed in TD's cell (his reference is TD's, its second
    master)."""
    masters = [[f'{fx.MASTER}.esm', 100]] + ([[TD, TD_SIZE]] if edge else [])
    hall = fx.interior('TD Hall', ['td_guard'])
    hall['references'][0].update(mast_index=2, translation=[5.0, 0.0, 0.0])
    return [fx.header(masters, author='Tr', description='TR.'),
            fx.npc('td_guard', 'Guard', script='scr'),
            hall,
            fx.topic('rumors'), fx.info('a', '', 'Rumor A.', 'b', speaker_class='Scout'),
            fx.topic('td news'), fx.info('n2', 'n1', 'More news.')]


def fa_source() -> list[Record]:
    """Fa adds a rock, a record with no text: it inherits none."""
    return [fx.header([[f'{fx.MASTER}.esm', 100], [TD, TD_SIZE], [TR, TR_SIZE]], author='Fa'),
            {'type': 'Static', 'flags': '', 'id': 'fa_rock', 'mesh': 'r.nif'}]


class Chain(unittest.TestCase):
    """A fresh three-level tree per test, the converter played by `cp`."""

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        converter = mock.patch.dict(os.environ, {'TES3CONV': 'cp'})
        converter.start()
        self.addCleanup(converter.stop)
        self.tree = build(
            self.root, Declared('core', masters=[fx.MASTER], plugins=[(fx.PLUGIN_DIR, fx.MASTER)]),
            Declared('td', parent='core', mod=TD), Declared('tr', parent='td', mod=TR),
            Declared('fa', parent='tr', mod=FA))
        override = layout.override(self.tree)
        override.__enter__()
        self.addCleanup(override.__exit__, None, None, None)
        tree = self.tree
        write(tree.english(fx.MASTER), json.dumps(fx.english()))
        for inside, recs in fx.core().items():
            write(tree.plugin_dirs('core')[0] / inside, json.dumps(recs, ensure_ascii=False))
        write(tree.place('core', 'topics'),
              '# master\tkind\ttopic_en\ttopic_es\tnote\n'
              f'{fx.MASTER}\tTopic\tkept\tkept\t\n{fx.MASTER}\tTopic\trumors\trumores\t\n')
        write(tree.aligned('core').with_name('aligned.ids.tsv'),
              'topic\tid\ten_topic\ten_id\tlayer\nrumores\tA2\trumors\ta\tcore\n')
        core = tree.out('core') / f'{fx.PLUGIN_DIR}.esp'
        core.parent.mkdir(parents=True, exist_ok=True)
        core.write_bytes(b'x' * fx.CORE_SIZE)
        build_plugins(tree, 'core')
        write(tree.place('td', 'topics'),
              '# master\tkind\ttopic_en\ttopic_es\tnote\n'
              f'{TD}\tTopic\ttd news\t{NEWS}\t\n')
        self.put('td', td_source(), [
            fx.own('Npc', 'td_guard', {'name': 'Guard'}, name='Guardia'),
            fx.own('DialogueInfo', 'n1', {'text': 'News.'}, text='Noticias.', _topic=NEWS)])
        self.put('tr', tr_source(), [
            fx.own('DialogueInfo', 'n2', {'text': 'More news.'}, text='Más noticias.',
                   _topic=NEWS)])
        self.put('fa', fa_source(), [])

    def put(self, layer: str, records: list[Record], store: list[Record]) -> None:
        """The layer's pinned English mod and its own Spanish, the header's
        description among it when the mod has one."""
        fx.write_source(self.tree, layer, records)
        head = [fx.own('Header', '', {'description': str(records[0]['description'])},
                       description=f"{records[0]['description']} es")
                ] if records[0]['description'] else []
        fx.write_store(self.tree, layer, head + store)

    def build(self, *layers: str) -> None:
        """Build and pack each layer, as `just build` does in turn."""
        for layer in layers:
            with contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(io.StringIO()) as err:
                self.assertEqual(generate.build(self.tree, layer), 0, err.getvalue())
            pack.pack(self.tree, layer)

    def built(self, layer: str) -> dict[str, Record]:
        return {str(r.get('id', r.get('name', r['type']))): r
                for r in generate.read_built(self.tree, layer)}

    def packed(self, layer: str) -> list[list[Any]]:
        """The packed plugin's masters (the converter is `cp`, so the
        plugin file is the shipped records' JSON)."""
        plugin = self.tree.out(layer) / str(self.tree.layer(layer).overlay)
        return json.loads(plugin.read_text(encoding='utf-8'))[0]['masters']

    def test_each_level_takes_its_ancestors_text_ids_and_order(self) -> None:
        self.build('td', 'tr', 'fa')
        td = self.built('td')
        self.assertEqual((td['td_guard']['name'], td['n1']['text'], td['b']['text']),
                         ('Guardia', 'Noticias.', 'Rumor B es.'))
        tr = self.built('tr')
        # A name only TD translates, on TR's record with its own logic.
        self.assertEqual((tr['td_guard']['name'], tr['td_guard']['script']), ('Guardia', 'scr'))
        # A line under TD's new topic lands on TD's Spanish id, after TD's line.
        topics = [r['id'] for r in generate.read_built(self.tree, 'tr')
                  if r['type'] == 'Dialogue']
        self.assertEqual(topics, ['rumores', NEWS])
        self.assertEqual((tr['n2']['text'], tr['n2']['prev_id']), ('Más noticias.', 'n1'))
        # The line core's alignment pairs keeps core's id and Spanish.
        self.assertNotIn('a', tr)
        self.assertEqual((tr['A2']['text'], tr['A2']['speaker_class']), ('Rumor A es.', 'Scout'))
        # The reference TD placed keeps its owner, TR's second master, and
        # the shipped plugin leaves the cell to TR's English mod (DEC-0634).
        self.assertEqual(tr['TD Hall']['references'][0]['mast_index'], 2)
        shipped = generate.read_shipped(self.tree, 'tr')
        self.assertNotIn('Cell', {r['type'] for r in shipped})
        self.assertEqual(set(self.built('fa')), {'Header', 'fa_rock'})

    def test_a_topic_a_mod_deletes_is_gone_for_the_mods_on_it(self) -> None:
        self.put('td', td_source() + [fx.topic('kept', deleted=True)], [
            fx.own('Npc', 'td_guard', {'name': 'Guard'}, name='Guardia'),
            fx.own('DialogueInfo', 'n1', {'text': 'News.'}, text='Noticias.', _topic=NEWS)])
        self.build('td', 'tr')
        maps = Maps(self.tree, 'tr')
        self.assertNotIn('kept', maps.parent_state.topics)
        self.assertEqual(maps.holders(['kept'], 'k1'), [])

    def test_the_packed_masters_name_each_english_file_and_each_mod_ancestor(self) -> None:
        # D1, I1: a mod parent's plugin is a master even of a layer that
        # takes no text from it; core's only when a record comes from it.
        self.build('td', 'tr', 'fa')
        size = {layer: (self.tree.out(layer) / str(self.tree.layer(layer).overlay)).stat().st_size
                for layer in ('td', 'tr')}
        core = [f'{fx.PLUGIN_DIR}.esp', fx.CORE_SIZE]
        source = {layer: (self.tree.source(layer) / str(self.tree.layer(layer).mod)).stat().st_size
                  for layer in ('td', 'tr', 'fa')}
        self.assertEqual(self.packed('td'), [[f'{fx.MASTER}.esm', 100], core,
                                             [TD, source['td']]])
        self.assertEqual(self.packed('tr'), [[f'{fx.MASTER}.esm', 100], [TD, TD_SIZE], core,
                                             ['TD (es).esp', size['td']], [TR, source['tr']]])
        self.assertEqual(self.packed('fa'), [
            [f'{fx.MASTER}.esm', 100], [TD, TD_SIZE], [TR, TR_SIZE],
            ['TD (es).esp', size['td']], ['TR (es).esp', size['tr']], [FA, source['fa']]])

    def test_the_pack_writes_the_keywords_of_each_layers_own_topics(self) -> None:
        # DEC-0720: TD's topic links only by markup; TR and Fa add none.
        self.build('td', 'tr', 'fa')
        self.assertEqual((self.tree.out('td') / 'TD (es).mrk').read_bytes(),
                         f'{NEWS}\t~{NEWS}~\r\n'.encode('cp1252'))
        for layer in ('tr', 'fa'):
            self.assertEqual(list(self.tree.out(layer).glob('*.mrk')), [], layer)

    def test_only_the_requested_parent_view_reads_a_mod_product(self) -> None:
        self.build('td')
        with mock.patch.object(generate, 'read_built', wraps=generate.read_built) as built, \
                mock.patch.object(generate, 'read_shipped', wraps=generate.read_shipped) as shipped:
            game = Maps(self.tree, 'tr')
            files = game.parent_files
            built.assert_not_called()
            shipped.assert_called_once()
            plugins = game.parent_plugins
            built.assert_called_once()
            self.assertIs(files[0].records, plugins[0].records)
            shipped.reset_mock()
            self.assertEqual(Maps(self.tree, 'tr').parent_plugins, plugins)
            shipped.assert_not_called()

    def test_td_loads_alone_and_tr_only_after_it(self) -> None:
        # D1: TD's Spanish plugin needs no TR file; TR's is refused without
        # TD's, as the engine refuses it alone or out of order.
        self.build('td', 'tr')
        maps = Maps(self.tree, 'tr')
        self.assertEqual([f.name for f in maps.english_files], [f'{fx.MASTER}.esm', TD])
        self.assertEqual([f.name for f in maps.parent_files],
                         [f'{fx.PLUGIN_DIR}.esp', 'TD (es).esp'])
        alone = maps.english_files + maps.parent_files
        self.assertEqual(merge.loadable(alone)[1], [])
        tr = merge.File('TR (es).esp', [m[0] for m in self.packed('tr')], [])
        english = merge.File(TR, [f'{fx.MASTER}.esm', TD], [])
        self.assertEqual(merge.loadable(alone + [english, tr])[1], [])
        refused = merge.loadable(alone[:-1] + [english, tr])[1]
        self.assertEqual(len(refused), 1)
        self.assertIn('TD (es).esp is missing or loads later', refused[0])

    def test_a_mod_that_does_not_master_its_parents_english_mod_is_refused(self) -> None:
        # D2: the English parent edge is the child's actual header's, even
        # in a draft, whose header errors always stop the build.
        self.build('td')
        fx.write_source(self.tree, 'tr', tr_source(edge=False))
        for draft in (False, True):
            with self.subTest(draft=draft):
                layout.write_layer(self.root, 'tr', 'td', [], [], mod=TR, draft=draft)
                tree = layout.Tree(self.root)
                with self.assertRaisesRegex(generate.GenerateError,
                                            f'does not master {TD}, the English mod of its '
                                            'parent layer td'):
                    generate.Generator(tree, 'tr').run()

    def test_an_english_file_outside_the_ancestry_is_refused(self) -> None:
        self.build('td')
        records = tr_source()
        records[0]['masters'].append(['Other.esm', 1])
        fx.write_source(self.tree, 'tr', records)
        with self.assertRaisesRegex(generate.GenerateError, r"masters \['Other.esm'\] are not "
                                    "the English files of the parent's ancestry"):
            generate.Generator(self.tree, 'tr').run()

    def test_an_ancestor_edit_reaches_the_leaf_on_its_next_build(self) -> None:
        # PO1: no record of an ancestor is stored in a child, so the next
        # build of each level carries the edit down.
        self.build('td', 'tr')
        fx.write_store(self.tree, 'td', [
            fx.own('Header', '', {'description': 'TD.'}, description='TD. es'),
            fx.own('Npc', 'td_guard', {'name': 'Guard'}, name='Centinela'),
            fx.own('DialogueInfo', 'n1', {'text': 'News.'}, text='Noticias.', _topic=NEWS)])
        self.build('td', 'tr')
        self.assertEqual(self.built('tr')['td_guard']['name'], 'Centinela')

    def test_a_mod_ancestors_line_is_walked_once_from_its_built_records(self) -> None:
        # The shipped plugin restates each line twice (tools/mods/overlay.py),
        # so the walks read the built records: TD's line on its own Spanish
        # clip owns it once, and is a line of TD's topic.
        records = td_source()
        records[-1]['sound_path'] = 'Vo\\t\\n1.mp3'
        fx.write_source(self.tree, 'td', records)
        write(self.tree.place('td', 'audio') / 't' / 'n1.mp3', 'mp3')
        self.build('td')
        maps = Maps(self.tree, 'tr')
        self.assertEqual([r['id'] for r in maps.clip_owners['t/n1.mp3']], ['n1'])
        self.assertIn('n1', maps.parent_lines[merge.fold(NEWS)])

    def test_a_mod_ancestors_renamed_english_topic_stays_dead(self) -> None:
        # A mod ancestor loads as its shipped records, whose overlay deletes
        # the English topic it renames; its built records hold only the
        # Spanish id, so loading them would leave TD's English topic live.
        self.build('td')
        maps = Maps(self.tree, 'tr')
        self.assertIn(merge.fold('td news'), maps.erased_topics)
        self.assertNotIn(merge.fold('td news'), maps.parent_state.topics)

    def test_a_line_on_a_clip_takes_both_halves_of_donors_a_mod_ancestor_splits(self) -> None:
        # Core splits k1 by player sex. TD's new line t1 on k1's clip with
        # its English is split as k1 is, and TD's build, which moves t1,
        # writes the twin t1F before it (generate.py#Generator.carry). TR's
        # new line r1 on that clip has core's k1 and TD's t1 as donors, both
        # split: it takes both halves.
        clip = 'Vo\\a\\m\\X1.mp3'
        write(self.tree.plugin_dirs('core')[0] / '04_Dialogue/0002_kept.json', json.dumps([
            fx.topic('kept'),
            fx.info('k1', '', 'Uno.', 'k1F', sound_path=clip, filters=[fx.pc_sex(0)]),
            fx.info('k1F', 'k1', 'Una.', 'k2', sound_path=clip, filters=[fx.pc_sex(1)]),
            fx.info('k2', 'k1F', 'Dos.')]))
        english = fx.english()
        english[-2]['sound_path'] = clip
        write(self.tree.english(fx.MASTER), json.dumps(english))
        self.put('td', td_source() + [fx.topic('kept'), fx.info(
            't1', 'k2', 'Kept one.', sound_path=clip)], [
            fx.own('Npc', 'td_guard', {'name': 'Guard'}, name='Guardia'),
            fx.own('DialogueInfo', 'n1', {'text': 'News.'}, text='Noticias.', _topic=NEWS)])
        self.build('td')
        kept = [(r['id'], r['prev_id']) for r in generate.read_built(self.tree, 'td')
                if r['type'] == 'DialogueInfo' and r['id'].startswith('t1')]
        self.assertEqual(kept, [('t1F', 'k2'), ('t1', 'k2')])
        maps = Maps(self.tree, 'tr')
        self.assertEqual([(r['id'], of) for r, of in maps.copies('kept', 't1')], [('t1F', 't1')])
        self.put('tr', tr_source() + [fx.topic('kept'), fx.info(
            'r1', 't1', 'Kept one.', sound_path=clip)], [
            fx.own('DialogueInfo', 'n2', {'text': 'More news.'}, text='Más noticias.',
                   _topic=NEWS)])
        made = generate.Generator(self.tree, 'tr').run()
        found = [(s.where.id, s.status, s.spanish, s.donors) for s in made.strings
                 if s.where.id.startswith('r1')]
        self.assertEqual(found, [
            ('r1', generate.INHERITED, 'Uno.', (('kept', 'k1'), ('kept', 't1'))),
            ('r1F', generate.INHERITED, 'Una.', (('kept', 'k1F'), ('kept', 't1F')))])

    def test_a_missing_parent_build_is_a_map_error_naming_it(self) -> None:
        with self.assertRaisesRegex(generate.GenerateError,
                                    'layer td: tmp/td/TD.json is missing; run the build first'):
            generate.Generator(self.tree, 'tr').run()

    def test_a_missing_parent_build_is_read_once_and_stops_the_run(self) -> None:
        """Regression: the failed load of the parent's Spanish was never
        kept, and each record's refusal loaded it again: `just ctx --layer
        tamriel-rebuilt` with no tamriel-data build re-read core's plugin
        per record for hours. The failure now stops the run, naming the
        build once, and a second read of the map raises it again unread."""
        from tools.mods import renames
        maps = renames.Maps(self.tree, 'tr')
        with mock.patch.object(generate, 'require_file', wraps=generate.require_file) as reads:
            with self.assertRaises(generate.GenerateError) as raised:
                generate.Generator(self.tree, 'tr', maps).run()
            self.assertEqual(str(raised.exception).count('run the build first'), 1)
            with self.assertRaises(renames.InputError):
                maps.parent_state
        reads.assert_called_once_with(self.tree, generate.built_json(self.tree, 'td'))


if __name__ == '__main__':
    unittest.main()
