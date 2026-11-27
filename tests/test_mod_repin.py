"""A mod layer's re-pin against the outgoing English (plan/261126-1044/D12,
PO13): a changed literal, an addition, a removal, a unique move and two
identical strings on different records."""
from __future__ import annotations

import contextlib
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from typing import Any
from unittest.mock import patch

import mod_fixture as fx
from fixture_layers import write
from tools import layout
from tools.mods import (batch as mod_batch, generate, repin, source as mod_source,
                        strings as mod_strings)

Record = dict[str, Any]


def outgoing() -> list[Record]:
    """The pinned source, with an NPC Ann who is a Ghost."""
    return fx.source() + [fx.npc('ann', 'Ghost')]


def incoming() -> list[Record]:
    """The next version: the script's literal reworded, a new script with a
    literal (an addition), the line k2 gone and its words said by a new
    line k9 (a unique move), Ann gone and two new Ghosts (two identical
    strings on different records), and Rumor B reworded."""
    records = fx.source()
    records[1] = fx.script('scr', 'short x', 'MessageBox "Hello, friend."',
                           'PlaceAtPC "thing" 1 1 1')
    records[6]['text'] = 'Rumor B, fixed.'
    records[8] = fx.info('k9', 'k1', 'Kept two.', speaker_class='Scout')
    return records + [fx.script('extra', 'MessageBox "Wake up."'),
                      fx.npc('cid', 'Ghost'), fx.npc('dan', 'Ghost')]


class Fixture(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        patcher = patch('tools.terms.glossary.term_reasons', lambda *_a: [])
        patcher.start()
        self.addCleanup(patcher.stop)
        store = [fx.header_own(outgoing()),
                 fx.own('DialogueInfo', 'b', {'text': 'Rumor B.'}, text='Rumor B mía.',
                        _topic='rumores'),
                 fx.own('DialogueInfo', 'k2', {'text': 'Kept two.'}, text='Dos, del mod.',
                        _topic='kept'),
                 fx.own('Npc', 'ann', {'name': 'Ghost'}, name='Fantasma'),
                 fx.own('Script', 'scr', literals={'text': {'Hello there.': 'Hola, tú.'}})]
        self.tree = fx.make(self.root, records=outgoing(), store=store, draft=True)
        override = layout.override(self.tree)
        override.__enter__()
        self.addCleanup(override.__exit__, None, None, None)

    def new_file(self, records: list[Record], name: str = 'next') -> Path:
        """A download of `records` outside the source folder, its dump where
        tools/mods/source.py looks for one."""
        data = json.dumps(records, sort_keys=True).encode('utf-8')
        path = self.root / name / fx.MOD
        path.parent.mkdir(parents=True)
        path.write_bytes(data)
        sha = hashlib.sha256(data).hexdigest()
        write(mod_source.dump_path(self.tree, 'ed', sha), json.dumps(records))
        return path

    def pin(self, path: Path, *extra: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = mod_source.main(['pin', '--layer', 'ed', str(path), '--version', '2.0',
                                    *extra])
        return code, out.getvalue(), err.getvalue()

    def place(self, path: Path) -> None:
        """Put the new file in place of the outgoing one, as `fetch` does."""
        target = self.tree.source('ed') / fx.MOD
        target.write_bytes(path.read_bytes())

    def report(self) -> dict[tuple[str, str], repin.Entry]:
        paths = list(repin.report_dir(self.tree, 'ed').glob('*.json'))
        self.assertEqual(len(paths), 1)
        data = json.loads(paths[0].read_text(encoding='utf-8'))
        return {(e.record, e.field): e for e in repin.entries_of(data)}

    def items(self) -> dict[str, dict[str, Any]]:
        """Batch items of every string of the current pin, by key and field."""
        strings = mod_strings.resolve(self.tree, 'ed')
        rows = [{'key': mod_source_key(s), 'field': s.field, 'english': s.english}
                for s in strings]
        out = self.root / 'items.json'
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            mod_batch.extract_items(self.tree, 'ed', rows, out, None, context=False)
        items = json.loads(out.read_text(encoding='utf-8'))
        return {f'{i["meta"]["key"]} {i["field"]} {i["meta"]["english"]}': i for i in items}


def mod_source_key(found: generate.Resolved) -> str:
    return found.where.shown


class CompareTests(Fixture):
    def test_the_report_holds_each_kind_of_change_with_the_outgoing_spanish(self) -> None:
        code, out, err = self.pin(self.new_file(incoming()))
        self.assertEqual(code, 0, err)
        found = self.report()
        literal = found[('Script:scr', 'text:literal')]
        self.assertEqual((literal.change, literal.english_old, literal.spanish, literal.status,
                          literal.english_new),
                         (repin.CHANGED, 'Hello there.', 'Hola, tú.', 'own', 'Hello, friend.'))
        line = found[('DialogueInfo:rumors:b', 'text')]
        self.assertEqual((line.change, line.english_old, line.spanish, line.english_new),
                         (repin.CHANGED, 'Rumor B.', 'Rumor B mía.', 'Rumor B, fixed.'))
        added = found[('Script:extra', 'text:literal')]
        self.assertEqual((added.change, added.english_new, added.moved_from),
                         (repin.ADDED, 'Wake up.', ()))
        moved = found[('DialogueInfo:kept:k9', 'text')]
        self.assertEqual((moved.change, moved.moved_from, moved.unique_from),
                         (repin.ADDED, ('DialogueInfo:kept:k2',), True))
        gone = found[('DialogueInfo:kept:k2', 'text')]
        self.assertEqual((gone.change, gone.spanish, gone.moved_to, gone.unique_to),
                         (repin.REMOVED, 'Dos, del mod.', ('DialogueInfo:kept:k9',), True))
        self.assertEqual(gone.context['source']['speaker_class'], 'Scout')
        ann = found[('Npc:ann', 'name')]
        self.assertEqual((ann.change, ann.spanish, ann.moved_to, ann.unique_to),
                         (repin.REMOVED, 'Fantasma', ('Npc:cid', 'Npc:dan'), False))
        for ghost in ('Npc:cid', 'Npc:dan'):
            self.assertEqual(found[(ghost, 'name')].moved_from, ('Npc:ann',))
            self.assertFalse(found[(ghost, 'name')].unique_from)
        self.assertIn("pin:   was 'Hello there.'\npin:   es  'Hola, tú.' (own)\n"
                      "pin:   now 'Hello, friend.'\n", out)
        self.assertIn('pin: added Npc:cid name; moved from Npc:ann (ambiguous)\n', out)
        self.assertIn('2 changed, 4 added, 2 removed; move candidates: 1 unique, 2 ambiguous',
                      out)
        self.assertEqual(mod_source.pin_of(self.tree, 'ed').version, '2.0')

    def test_a_literal_that_only_moves_in_its_script_is_no_change(self) -> None:
        old = [fx.script('s', 'MessageBox "A."', 'MessageBox "B."')]
        new = [fx.script('s', 'MessageBox "B."', 'MessageBox "A."', 'MessageBox "C."')]
        entries = repin.compare(old, new, {})
        self.assertEqual([(e.change, e.english_old, e.english_new) for e in entries],
                         [(repin.ADDED, None, 'C.')])

    def test_literals_pair_only_one_for_one(self) -> None:
        old = [fx.script('s', 'MessageBox "One."', 'MessageBox "Two."', 'MessageBox "Three."')]
        new = [fx.script('s', 'MessageBox "Two."', 'MessageBox "Three, reworded."')]
        entries = repin.compare(old, new, {('Script:s', 'text:literal', 'One.'): ('Uno.', 'own')})
        self.assertEqual([(e.change, e.english_old, e.english_new, e.spanish) for e in entries],
                         [(repin.REMOVED, 'One.', None, 'Uno.'),
                          (repin.REMOVED, 'Three.', None, None),
                          (repin.ADDED, None, 'Three, reworded.', None)])

    def test_a_changed_string_is_a_move_source_too(self) -> None:
        old = [fx.topic('t'), fx.info('k1', '', 'Old words.')]
        new = [fx.topic('t'), fx.info('k1', '', 'New words.'), fx.info('k5', 'k1', 'Old words.')]
        found = {e.record: e for e in repin.compare(old, new, {})}
        self.assertEqual((found['DialogueInfo:t:k1'].change, found['DialogueInfo:t:k1'].moved_to),
                         (repin.CHANGED, ('DialogueInfo:t:k5',)))
        self.assertEqual((found['DialogueInfo:t:k5'].moved_from,
                          found['DialogueInfo:t:k5'].unique_from), (('DialogueInfo:t:k1',), True))

    def test_a_string_may_move_into_a_changed_record(self) -> None:
        old = [fx.topic('t'), fx.info('k1', '', 'A.'), fx.info('k2', 'k1', 'B.')]
        new = [fx.topic('t'), fx.info('k1', '', 'B.')]
        found = {e.record: e for e in repin.compare(old, new, {})}
        k1 = found['DialogueInfo:t:k1']
        self.assertEqual((k1.change, k1.moved_from, k1.unique_from),
                         (repin.CHANGED, ('DialogueInfo:t:k2',), True))
        self.assertEqual(found['DialogueInfo:t:k2'].moved_to, ('DialogueInfo:t:k1',))

    def test_an_unchanged_record_with_the_english_makes_a_move_ambiguous(self) -> None:
        old = [fx.npc('ann', 'Ghost'), fx.npc('bob', 'Ghost')]
        new = [fx.npc('bob', 'Ghost'), fx.npc('cid', 'Ghost')]
        found = {e.record: e for e in repin.compare(old, new, {})}
        self.assertEqual((found['Npc:cid'].moved_from, found['Npc:cid'].unique_from),
                         (('Npc:ann',), False))

    def test_two_removed_strings_make_a_move_ambiguous(self) -> None:
        old = [fx.npc('a', 'Ghost'), fx.npc('b', 'Ghost')]
        new = [fx.npc('c', 'Ghost')]
        found = {e.record: e for e in repin.compare(old, new, {})}
        self.assertEqual((found['Npc:c'].moved_from, found['Npc:c'].unique_from),
                         (('Npc:a', 'Npc:b'), False))
        self.assertFalse(found['Npc:a'].unique_to)

    def test_the_pinned_file_again_compares_nothing(self) -> None:
        code, out, err = self.pin(self.tree.source('ed') / fx.MOD)
        self.assertEqual(code, 0, err)
        self.assertIn('is the pinned file; nothing to compare', out)
        self.assertFalse(repin.report_dir(self.tree, 'ed').exists())

    def test_an_outgoing_build_that_fails_pins_nothing(self) -> None:
        pinned = self.tree.place('ed', 'mod-source').read_text(encoding='utf-8')

        def fails(*_args: Any) -> list[Any]:
            raise generate.GenerateError('broken')
        with patch.object(mod_strings, 'resolve', fails):
            code, _out, err = self.pin(self.new_file(incoming()))
        self.assertEqual(code, 1)
        self.assertIn('the outgoing build fails', err)
        self.assertEqual(self.tree.place('ed', 'mod-source').read_text(encoding='utf-8'), pinned)

    def test_a_dry_run_writes_nothing(self) -> None:
        pinned = self.tree.place('ed', 'mod-source').read_text(encoding='utf-8')
        code, out, err = self.pin(self.new_file(incoming()), '--dry-run')
        self.assertEqual(code, 0, err)
        self.assertIn('would pin Mod.ESP', out)
        self.assertIn('changed Script:scr text:literal', out)
        self.assertEqual(self.tree.place('ed', 'mod-source').read_text(encoding='utf-8'), pinned)
        self.assertFalse(repin.report_dir(self.tree, 'ed').exists())

    def test_no_outgoing_file_in_place_pins_nothing(self) -> None:
        pinned = self.tree.place('ed', 'mod-source').read_text(encoding='utf-8')
        path = self.new_file(incoming())
        self.place(path)
        code, _out, err = self.pin(path)
        self.assertEqual(code, 1)
        self.assertIn('the pin', err)
        self.assertEqual(self.tree.place('ed', 'mod-source').read_text(encoding='utf-8'), pinned)


class EvidenceTests(Fixture):
    def repinned(self) -> dict[str, dict[str, Any]]:
        path = self.new_file(incoming())
        self.assertEqual(self.pin(path)[0], 0)
        self.place(path)
        return self.items()

    def test_a_changed_string_carries_its_outgoing_english_and_spanish(self) -> None:
        items = self.repinned()
        stale = items['DialogueInfo:rumores:b text Rumor B, fixed.']
        self.assertEqual(stale['flags'], ['stale'])
        self.assertEqual(stale['repin'], {'from': '1.0', 'en_old': 'Rumor B.',
                                          'es_old': 'Rumor B mía.', 'status_old': 'own'})
        literal = items['Script:scr text:literal Hello, friend.']
        self.assertEqual(literal['repin'], {'from': '1.0', 'en_old': 'Hello there.',
                                            'es_old': 'Hola, tú.', 'status_old': 'own'})
        self.assertNotIn('repin', items['Script:extra text:literal Wake up.'])

    def test_only_a_unique_move_shows_its_spanish(self) -> None:
        items = self.repinned()
        moved = items['DialogueInfo:kept:k9 text Kept two.']
        self.assertEqual(moved['es'], '')
        evidence = moved['repin']['moved_from']
        self.assertEqual((moved['repin']['from'], evidence['records'], evidence['unique'],
                          evidence['es'], evidence['status']),
                         ('1.0', ['DialogueInfo:kept:k2'], True, 'Dos, del mod.', 'own'))
        self.assertEqual(evidence['context']['source']['id'], 'k2')
        # The two ghosts share one item of their name (FU12), each with its evidence.
        item = items['names:Npc:male:Ghost name Ghost']
        self.assertEqual(item['es'], '')    # no ghost acquires Ann's Spanish
        self.assertEqual([r['id'] for r in item['records']], ['cid', 'dan'])
        for record in item['records']:
            self.assertEqual(record['repin'], {'from': '1.0', 'moved_from': {
                'records': ['Npc:ann'], 'unique': False}})

    def test_a_string_its_own_spanish_translates_again_has_no_evidence(self) -> None:
        self.repinned()
        store = [fx.header_own(incoming()),
                 fx.own('DialogueInfo', 'b', {'text': 'Rumor B, fixed.'}, text='Rumor B arreglada.',
                        _topic='rumores'),
                 fx.own('Script', 'scr', literals={'text': {'Hello, friend.': 'Hola, amigo.'}})]
        fx.write_store(self.tree, 'ed', store)
        items = self.items()
        self.assertNotIn('repin', items['DialogueInfo:rumores:b text Rumor B, fixed.'])
        self.assertNotIn('repin', items['Script:scr text:literal Hello, friend.'])

    def test_a_second_repin_keeps_the_first_ones_evidence(self) -> None:
        self.repinned()
        records = incoming()
        records[0]['description'] = 'A mod, again.'
        path = self.new_file(records, 'later')
        self.assertEqual(self.pin(path)[0], 0)
        self.place(path)
        items = self.items()
        stale = items['DialogueInfo:rumores:b text Rumor B, fixed.']
        self.assertEqual(stale['repin'], {'from': '1.0', 'en_old': 'Rumor B.',
                                          'es_old': 'Rumor B mía.', 'status_old': 'own'})
        literal = items['Script:scr text:literal Hello, friend.']
        self.assertEqual(literal['repin']['en_old'], 'Hello there.')
        self.assertTrue(items['DialogueInfo:kept:k9 text Kept two.']['repin']['moved_from']['unique'])
        header = items['Header description A mod, again.']
        self.assertEqual(header['repin']['en_old'], 'A mod.')
        self.assertEqual(header['repin']['from'], '2.0')

    def test_a_stale_own_string_finds_its_english_off_a_broken_chain(self) -> None:
        self.repinned()
        records = incoming()
        records[0]['description'] = 'A mod, again.'
        path = self.new_file(records, 'later')
        self.assertEqual(self.pin(path)[0], 0)
        self.place(path)
        old = mod_source.pin_of(self.tree, 'ed')
        for report in repin.report_dir(self.tree, 'ed').glob(f'*-{old.sha256[:16]}.json'):
            report.unlink()     # the second report is lost: no chain reaches the pin
        items = self.items()
        self.assertEqual(items['DialogueInfo:rumores:b text Rumor B, fixed.']['repin'],
                         {'from': '1.0', 'en_old': 'Rumor B.', 'es_old': 'Rumor B mía.',
                          'status_old': 'own'})
        self.assertNotIn('repin', items['Script:scr text:literal Hello, friend.'])

    def test_a_repin_that_changes_no_string_keeps_the_chain(self) -> None:
        self.repinned()
        records = incoming() + [fx.npc('eve', 'Eve')]
        records[-1]['name'] = ''        # a record with no visible string
        path = self.new_file(records, 'quiet')
        code, out, _err = self.pin(path)
        self.assertEqual(code, 0)
        self.assertIn('0 changed, 0 added, 0 removed', out)
        self.place(path)
        items = self.items()
        self.assertEqual(items['Script:scr text:literal Hello, friend.']['repin']['en_old'],
                         'Hello there.')
        self.assertTrue(items['DialogueInfo:kept:k9 text Kept two.']['repin']['moved_from']['unique'])

    def test_a_string_changed_twice_shows_the_last_spanish_it_had(self) -> None:
        self.repinned()
        records = incoming()
        records[6]['text'] = 'Rumor B, fixed twice.'
        records[1] = fx.script('scr', 'short x', 'MessageBox "Hello, again."',
                               'PlaceAtPC "thing" 1 1 1')
        path = self.new_file(records, 'twice')
        self.assertEqual(self.pin(path)[0], 0)
        self.place(path)
        items = self.items()
        self.assertEqual(items['DialogueInfo:rumores:b text Rumor B, fixed twice.']['repin'],
                         {'from': '1.0', 'en_old': 'Rumor B.', 'es_old': 'Rumor B mía.',
                          'status_old': 'own'})
        self.assertEqual(items['Script:scr text:literal Hello, again.']['repin'],
                         {'from': '1.0', 'en_old': 'Hello there.', 'es_old': 'Hola, tú.',
                          'status_old': 'own'})


if __name__ == '__main__':
    unittest.main()
