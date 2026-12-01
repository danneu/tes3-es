"""A mod layer's cell names as batches (tools/mods/cells.py, TOOL-0686):
listed, extracted, drafted, dry-run and applied into the layer's
`cell-names` table through the commands a `names` wave uses."""
from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path
import tempfile
from typing import Any
import unittest
from unittest.mock import patch

import mod_fixture as fx
from fixture_layers import Declared, build, write
from tools import layout
from tools.edit import batch as edit_batch
from tools.mods import cells, strings
from tools.runs import run_loop
from tools.tree import cell_names

Record = dict[str, Any]
CORE_ROWS = {'Balmora, Guild of Mages': 'Balmora, Gremio de Magos',
             'Ald Velothi, Lower Level': 'Ald Velothi, Nivel Inferior',
             'Gnisis, Lower Level': 'Gnisis, Nivel Inferior',
             'Abaelun Mine': 'Mina Abaelun', 'Koal Mine': 'Mina Koal',
             "Aryni's House": 'Casa de Aryni', "Bero's House": 'Casa de Bero',
             'Abandoned Shipwreck': 'Naufragio Abandonado'}
MAINLAND = ['Narsis, Guild of Mages', 'Narsis, Lower Level', 'Halit Mine', "Fevil's House"]
# The words the stand-in Spanish dictionary knows.
SPANISH = {'general', 'nivel', 'inferior'}


def door(target: str) -> Record:
    return {'id': 'door', 'refr_index': 9, 'translation': [0.0, 0.0, 0.0],
            'destination': {'cell': target}}


class CellBatch(unittest.TestCase):
    """Core's masters name the cells of CORE_ROWS, which its table renders;
    `td` adds one cell, and `tr`, on `td`, adds MAINLAND, an exterior named
    "Narsis" whose door leads into its guild, a region, a test cell and
    two holding cells, one with a door into the other."""

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)
        self.tree = build(self.dir / 'tree',
                          Declared('core', masters=[fx.MASTER], plugins=[(fx.PLUGIN_DIR, fx.MASTER)]),
                          Declared('td', parent='core', mod='TD.esm'),
                          Declared('tr', parent='td', mod='TR.esm'))
        override = layout.override(self.tree)
        override.__enter__()
        self.addCleanup(override.__exit__, None, None, None)
        # The fixture has no term store.
        for name, value in (('tools.terms.glossary.term_reasons', lambda *_a: []),
                            ('tools.mods.cells.term_forms', lambda *_a: {}),
                            ('tools.checks.spell.ask', lambda words: {
                                w for w in words if w.lower() not in SPANISH})):
            patcher = patch(name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        write(self.tree.english(fx.MASTER), json.dumps(
            [*fx.english(), *(fx.interior(name, []) for name in CORE_ROWS)]))
        write(self.tree.place('core', 'cell-names'), ''.join(
            f'{en}\t{es}\n' for en, es in sorted(CORE_ROWS.items())))
        head = fx.header([[f'{fx.MASTER}.esm', 100]])
        fx.write_source(self.tree, 'td', [head, fx.interior('TD Keep', [])])
        outside = dict(fx.exterior('Narsis', (1, 2)), region='TR Region',
                       references=[door('Narsis, Guild of Mages')])
        self.head = head
        self.mainland = [
            head, {'type': 'Region', 'flags': '', 'id': 'tr_region', 'name': 'TR Region'},
            fx.npc('ann', 'Ann', npc_flags='FEMALE', **{'class': 'Mage'}),
            outside, fx.interior('Narsis, Guild of Mages', ['ann']),
            *(fx.interior(name, []) for name in MAINLAND[1:]),
            fx.interior('TD Keep', []), fx.interior('T_Test_Room', []),
            dict(fx.interior('TR_HOLD_Narsis, Lower Level', []),
                 references=[door('TR_HOLD_Store')]),
            fx.interior('TR_HOLD_Store', [])]
        fx.write_source(self.tree, 'tr', self.mainland)

    def quiet(self, call: Any, *args: Any) -> tuple[Any, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            result = call(*args)
        return result, out.getvalue()

    def listed(self, *extra: str) -> Path:
        path = self.dir / 'cells.tsv'
        code, said = self.quiet(strings.main, ['list', '--layer', 'tr', '--kinds', 'cell',
                                               '--out', str(path), *extra])
        self.assertEqual(code, 0, said)
        return path

    def extracted(self, *extra: str) -> list[Record]:
        out = self.dir / 'batches' / 'c.json'
        listed = self.listed('--reasons', 'new,own,kept')
        code, said = self.quiet(edit_batch.main, ['extract', str(listed), str(out),
                                                  '--layer', 'tr', *extra])
        self.assertEqual(code, 0, said)
        items: list[Record] = json.loads(out.read_text(encoding='utf-8'))
        return items

    def answered(self, answers: dict[str, str], **extra: Any) -> Path:
        """An output file answering the extracted cells `answers` names."""
        entries = [dict({'type': i['type'], 'id': i['id'], 'field': i['field'],
                         'es_new': answers[i['id']], 'note': '', 'meta': i['meta']}, **extra)
                   for i in self.extracted('--no-context') if i['id'] in answers]
        path = self.dir / 'batches' / 'c.out.json'
        path.write_text(json.dumps(entries, ensure_ascii=False), encoding='utf-8')
        return path

    def apply(self, path: Path, *extra: str) -> tuple[int, str]:
        code, said = self.quiet(edit_batch.main, ['apply', str(path), '--layer', 'tr', *extra])
        return int(code), said

    def table(self) -> str:
        return self.tree.place('tr', 'cell-names').read_text(encoding='utf-8')

    def test_the_list_holds_the_layers_own_cells_and_no_test_cell(self) -> None:
        rows = strings.read_tsv(self.listed())
        self.assertEqual([(r['type'], r['english'], r['reason']) for r in rows],
                         [('Cell', "Fevil's House", 'new'), ('Cell', 'Halit Mine', 'new'),
                          ('Cell', 'Narsis', 'new'), ('Cell', 'Narsis, Guild of Mages', 'new'),
                          ('Cell', 'Narsis, Lower Level', 'new'), ('Region', 'TR Region', 'new')])
        code, said = self.quiet(strings.main, ['list', '--layer', 'tr', '--kinds', 'cell,name'])
        self.assertEqual(code, 1)
        self.assertIn('lists alone', said)

    def test_an_item_carries_the_chains_parts_and_who_uses_the_cell(self) -> None:
        items = {i['id']: i for i in self.extracted()}
        self.assertEqual(items['Narsis']['context'], {'kind': 'exterior',
                                                      'doors_out': ['Narsis, Guild of Mages']})
        guild = items['Narsis, Guild of Mages']
        self.assertEqual(guild['type'], cells.CELLS_TYPE)
        self.assertEqual(guild['meta'], {'layer': 'tr', 'key': 'cells:Narsis, Guild of Mages',
                                         'english': 'Narsis, Guild of Mages', 'cell': 'interior'})
        self.assertEqual(guild['parts'], [{'en': 'Guild of Mages', 'es': ['Gremio de Magos']}])
        self.assertIn('Balmora, Gremio de Magos', [n['es'] for n in guild['applied_names']])
        self.assertEqual(guild['context'], {
            'kind': 'interior', 'doors_in': ['Narsis, exterior 1,2 (TR Region)'],
            'npcs': [{'id': 'ann', 'name': 'Ann', 'sex': 'female', 'class': 'Mage'}]})

    def test_a_site_stays_in_one_chunk_until_it_outgrows_one(self) -> None:
        items = [{'type': cells.CELLS_TYPE, 'en': name} for name in
                 ('Narsis', 'Narsis, Arena', 'Narsis, Arena: Pit', 'Narsis, Docks', 'Koal Cave')]
        self.assertEqual(set(cells.sites(items, 5).values()), {'Narsis', 'Koal Cave'})
        cut = cells.sites(items, 3)
        self.assertEqual(cut['Narsis, Arena'], cut['Narsis, Arena: Pit'])
        self.assertNotEqual(cut['Narsis, Arena'], cut['Narsis, Docks'])

    def test_a_dry_run_judges_the_parts_its_answers_touch(self) -> None:
        good = {'Narsis, Guild of Mages': 'Narsis, Gremio de Magos', 'Halit Mine': 'Mina Halit'}
        code, said = self.apply(self.answered(good), '--dry-run')
        self.assertEqual(code, 0, said)
        # Untranslated "Narsis, Lower Level" shows English yet fails nothing:
        # it is no answer of this batch.
        match = run_loop.DRY_LINE.search(said)
        assert match is not None, said
        self.assertEqual(match.group(1, 2), ('2', '0'))
        self.assertFalse(self.tree.place('tr', 'cell-names').exists())
        code, said = self.apply(self.answered({**good, 'Narsis, Lower Level':
                                               'Narsis, Nivel Bajo'}), '--dry-run')
        self.assertEqual(code, 1)
        self.assertIn("the part 'Lower Level' shows 'Nivel Bajo'", said)

    def test_two_cells_shown_alike_and_a_rationale_fail(self) -> None:
        code, said = self.apply(self.answered({'Halit Mine': 'Mina Abaelun'}), '--dry-run')
        self.assertEqual(code, 1)
        self.assertIn('shown', said)
        code, said = self.apply(self.answered({'Halit Mine': 'Mina Halit'}, rationale='why'),
                                '--dry-run')
        self.assertEqual(code, 1)
        self.assertIn('no note', said)

    def test_apply_writes_sorted_rows_and_an_english_answer_deletes_one(self) -> None:
        answers = {'Narsis, Guild of Mages': 'Narsis, Gremio de Magos',
                   'Narsis, Lower Level': 'Narsis, Nivel Inferior', 'Halit Mine': 'Mina Halit',
                   "Fevil's House": 'Casa de Fevil', 'TR Region': 'Región de TR'}
        path = self.answered(answers)
        self.assertEqual(self.apply(path)[0], 0)
        body = [line for line in self.table().splitlines() if not line.startswith('#')]
        self.assertEqual(body, [f'{en}\t{answers[en]}' for en in sorted(answers)])
        self.assertIn('TR (es).cel', self.table())
        code, said = self.apply(path)
        self.assertIn('0 cells in the table of tr, 5 no-ops', said)
        # The whole chain now passes the gate the dry run stands for.
        self.assertEqual(self.quiet(cell_names.main, ['check', '--layer', 'tr'])[0], 0)
        code, said = self.apply(self.answered({'Halit Mine': 'Halit Mine'},
                                              note='kept: a name'))
        self.assertEqual(code, 0, said)
        self.assertNotIn('Halit Mine', self.table())

    def test_apply_each_reads_the_keys_once_and_judges_each_batch_after_the_last(self) -> None:
        # `answered` writes one path, so the second batch is moved aside.
        second = self.answered({"Fevil's House": 'Mina Halit'}).rename(
            self.dir / 'batches' / 'd.out.json')
        first = self.answered({'Halit Mine': 'Mina Halit'})
        with patch.object(cell_names.Keys, 'of', wraps=cell_names.Keys.of) as keys:
            code, said = self.quiet(edit_batch.main, ['apply-each', str(first), str(second),
                                                      '--layer', 'tr'])
        self.assertEqual(keys.call_count, 1)
        # The second batch is judged against the row the first would write,
        # and as it fails, neither writes (TOOL-0694).
        self.assertEqual(code, 1, said)
        self.assertIn("'Mina Halit' is also the value", said)
        self.assertFalse(self.tree.place('tr', 'cell-names').exists())

    def split(self) -> tuple[Path, Path]:
        """Two chunks that pass alone and show the part "Narsis" two ways."""
        second = self.answered({'Narsis, Lower Level': 'Nársis, Nivel Inferior'}).rename(
            self.dir / 'batches' / 'd.out.json')
        return self.answered({'Narsis, Guild of Mages': 'Narsis, Gremio de Magos'}), second

    def test_a_dry_run_judges_a_runs_cell_chunks_against_each_other(self) -> None:
        first, second = self.split()
        for path in (first, second):
            self.assertEqual(self.apply(path, '--dry-run')[0], 0)
        code, said = self.quiet(edit_batch.main, ['apply-each', str(first), str(second),
                                                  '--layer', 'tr', '--dry-run'])
        self.assertEqual(code, 1, said)
        found = run_loop.sections(said)
        self.assertEqual([found[str(p)].code for p in (first, second)], [0, 1], said)
        self.assertIn("the part 'Narsis'", found[str(second)].out)
        self.assertFalse(self.tree.place('tr', 'cell-names').exists())
        # A dry run leaves nothing staged for the next call.
        self.assertEqual(self.quiet(edit_batch.main, ['apply-each', str(second), '--layer',
                                                      'tr', '--dry-run'])[0], 0)

    def test_a_real_apply_each_writes_no_cell_chunk_if_one_fails(self) -> None:
        first, second = self.split()
        code, said = self.quiet(edit_batch.main, ['apply-each', str(first), str(second),
                                                  '--layer', 'tr'])
        self.assertEqual(code, 1, said)
        self.assertEqual(list(run_loop.sections(said)), [str(second)], said)
        self.assertFalse(self.tree.place('tr', 'cell-names').exists())
        # Agreeing chunks still write in order, each after the one before.
        agreeing = self.answered({'Narsis, Lower Level': 'Narsis, Nivel Inferior'}).rename(
            self.dir / 'batches' / 'e.out.json')
        first = self.answered({'Narsis, Guild of Mages': 'Narsis, Gremio de Magos'})
        code, said = self.quiet(edit_batch.main, ['apply-each', str(first), str(agreeing),
                                                  '--layer', 'tr'])
        self.assertEqual(code, 0, said)
        self.assertIn('Narsis, Lower Level\tNarsis, Nivel Inferior', self.table())
        self.assertIn('Narsis, Guild of Mages\tNarsis, Gremio de Magos', self.table())

    def gate(self, *kinds: str) -> list[str]:
        """The gate's findings of `kinds` (`hold`, `stale`, `key`); the
        part rule fails every untranslated cell, so it is not read here."""
        said = self.quiet(cell_names.main, ['check', '--layer', 'tr'])[1]
        return [line for line in said.splitlines()
                if line.startswith('cell-names: ') and line.split(' ')[1] in kinds]

    def kept(self) -> str:
        path = self.tree.place('tr', cells.KEPT_PART)
        return path.read_text(encoding='utf-8') if path.exists() else ''

    def test_a_holding_cell_takes_no_row(self) -> None:
        # The door between the two holding cells reaches no player.
        self.assertEqual(self.gate('hold', 'key', 'stale'), [])
        write(self.tree.place('tr', 'cell-names'), 'TR_HOLD_Store\tAlmacén\n')
        found = self.gate('key')
        self.assertEqual(len(found), 1, found)
        self.assertIn("cell-names.tsv:1 -- 'TR_HOLD_Store' is a test or holding cell", found[0])

    def test_what_reaches_a_holding_cell_fails_the_gate_save_a_pinned_script(self) -> None:
        moving = fx.script('mover', 'Player->PositionCell, 0, 0, 0, 0, "TR_HOLD_Store"',
                           '; PositionCell, 0, 0, 0, 0, "TR_HOLD_Narsis, Lower Level"')
        reaching: list[Record] = [
            dict(fx.interior('Halit Shed', []), references=[door('TR_HOLD_Store')]),
            fx.npc('guide', 'Guide', travel_destinations=[{'cell': 'TR_HOLD_Store'}],
                   ai_packages=[{'type': 'Escort', 'cell': 'TR_Hold_Store'}]),
            fx.info('1', '', 'Hi.', speaker_cell='TR_HOLD_Store',
                    filters=[fx.not_cell('TR_HOLD_Store')],
                    script_text='Player->PositionCell, 0, 0, 0, 0, "TR_HOLD_Store"'),
            moving]
        fx.write_source(self.tree, 'tr', [*self.mainland, *reaching])
        hold = self.gate('hold')
        said = '\n'.join(hold)
        # The NotCell filter and the comment reach nothing.
        self.assertEqual(len(hold), 6, said)
        self.assertIn("hold 'Halit Shed' -- the door door leads into the holding cell "
                      "'TR_HOLD_Store'", said)
        self.assertIn('Npc:guide -- a travel line', said)
        self.assertIn('Npc:guide -- its Escort package', said)
        self.assertIn('line 1 -- its cell filter', said)
        self.assertIn('line 1 -- its result script', said)
        line = next(line for line in hold if 'script mover' in line)
        digest = line.split('mover<TAB>')[1].split('<TAB>')[0]
        # Only the script stays once its row pins its code; a comment counts for nothing.
        fx.write_source(self.tree, 'tr', [*self.mainland, moving])
        keep = '# script\tcode\tnote\n'
        write(self.tree.place('tr', cells.HOLD_KEEP), keep + f'mover\t{digest}\tstores no one\n')
        self.assertEqual(self.gate('hold', 'stale'), [])
        # A changed script, or none, leaves the row stale.
        fx.write_source(self.tree, 'tr', [*self.mainland, fx.script(
            'mover', 'PlaceItemCell, "x", "TR_HOLD_Store", 0, 0, 0, 0')])
        self.assertIn("its code is not what hold-keep.tsv:2 pinned", '\n'.join(self.gate('hold')))
        fx.write_source(self.tree, 'tr', self.mainland)
        self.assertEqual([line.split(' -- ')[1] for line in self.gate('hold', 'stale')],
                         ['script mover names no holding cell with that code: delete the row'])

    def test_an_english_answer_is_kept_with_its_note_and_listed_as_kept(self) -> None:
        for note in ('', 'a Dunmer name'):
            code, said = self.apply(self.answered({'Halit Mine': 'Halit Mine'}, note=note))
            self.assertEqual(code, 1)
            self.assertIn('says why in a note starting "kept: <why>"', said)
        code, said = self.apply(self.answered({'Halit Mine': 'Halit Mine'},
                                              note='kept: a Dunmer name'))
        self.assertEqual(code, 0, said)
        self.assertIn('Halit Mine\ta Dunmer name\n', self.kept())
        self.assertIn('# cell\tnote', self.kept())
        self.assertFalse(self.tree.place('tr', 'cell-names').exists())
        rows = {r['english']: r['reason'] for r in strings.read_tsv(
            self.listed('--reasons', 'new,own,kept'))}
        self.assertEqual(rows['Halit Mine'], cells.KEPT)
        self.assertNotIn('Halit Mine', [r['english'] for r in strings.read_tsv(self.listed())])
        self.assertEqual(self.gate('stale'), [])
        # The same answer again changes nothing; a held one waits, writing neither.
        code, said = self.apply(self.answered({'Halit Mine': 'Halit Mine'},
                                              note='kept: a Dunmer name'))
        self.assertIn('0 cells in the table of tr, 1 no-ops', said)
        self.assertEqual(self.apply(self.answered({'Halit Mine': 'Halit Mine'},
                                                  note='held: ask the owner'))[0], 0)
        self.assertEqual(self.kept(), '')
        # A Spanish answer drops the kept row.
        self.apply(self.answered({'Halit Mine': 'Halit Mine'}, note='kept: a name'))
        self.assertEqual(self.apply(self.answered({'Halit Mine': 'Mina Halit'}))[0], 0)
        self.assertEqual(self.kept(), '')

    def test_a_kept_row_whose_cell_is_gone_or_has_a_row_is_stale(self) -> None:
        write(self.tree.place('tr', cells.KEPT_PART),
              '# cell\tnote\nHalit Mine\ta name\nGone Cell\tonce\n')
        write(self.tree.place('tr', 'cell-names'), 'Halit Mine\tMina Halit\n')
        said = '\n'.join(self.gate('stale'))
        self.assertIn("stale cell-names-kept.tsv:2 -- 'Halit Mine' has a Spanish row", said)
        self.assertIn("stale cell-names-kept.tsv:3 -- 'Gone Cell' names no cell", said)

    def test_an_english_word_left_past_the_first_part_fails(self) -> None:
        fx.write_source(self.tree, 'tr', [*self.mainland, fx.interior('Narsis, Lower Deck', [])])
        # The rows drop "Lower" twice and never keep it; no row has "Deck".
        code, said = self.apply(self.answered({'Narsis, Lower Deck': 'Narsis, Cubierta Lower'}),
                                '--dry-run')
        self.assertEqual(code, 1)
        self.assertIn("cells:'Narsis, Lower Deck': 'Lower' stays English past the first part", said)
        code, said = self.apply(self.answered({'Narsis, Lower Deck': 'Narsis, Lower Deck'},
                                              note='kept: a name'), '--dry-run')
        self.assertIn("'Lower' stays English", said)
        for answer in ('Narsis, Cubierta Inferior', 'Narsis, Cubierta Deck'):
            code, said = self.apply(self.answered({'Narsis, Lower Deck': answer}), '--dry-run')
            self.assertEqual(code, 0, said)
        # A held answer waits; a word Spanish has too passes.
        self.assertEqual(self.apply(self.answered({'Narsis, Lower Deck': 'Narsis, Lower Deck'},
                                                  note='held: ask'), '--dry-run')[0], 0)
        SPANISH.add('lower')
        self.addCleanup(SPANISH.discard, 'lower')
        code, said = self.apply(self.answered({'Narsis, Lower Deck': 'Narsis, Cubierta Lower'}),
                                '--dry-run')
        self.assertEqual(code, 0, said)

    def test_a_named_holding_cell_takes_no_row_and_its_reach_is_gated(self) -> None:
        mover = fx.script('saylenus', 'PositionCell 0 0 0 0 SaylenusHoldingCell')
        fx.write_source(self.tree, 'tr', [*self.mainland, fx.interior('SaylenusHoldingCell', []),
                                          mover])
        self.assertNotIn('SaylenusHoldingCell',
                         [r['english'] for r in strings.read_tsv(self.listed())])
        self.assertTrue(cells.no_row('SaylenusHoldingCell'))
        self.assertFalse(cells.held('SaylenusHoldingCell, Annex'))
        hold = self.gate('hold')
        self.assertEqual(len(hold), 1, hold)
        self.assertIn('script saylenus -- names a holding cell', hold[0])

    def test_a_batch_mixing_cells_and_records_is_refused(self) -> None:
        path = self.dir / 'mixed.json'
        path.write_text(json.dumps([{'type': cells.CELLS_TYPE, 'id': 'Halit Mine'},
                                    {'type': 'Npc', 'id': 'ann'}]), encoding='utf-8')
        code, said = self.apply(path, '--dry-run')
        self.assertEqual(code, 1)
        self.assertIn('holds nothing else', said)

    def test_prewrite_drafts_from_the_rows_and_names_what_it_left(self) -> None:
        items = self.extracted('--no-context')
        chunk = self.dir / 'batches' / 'c.000.json'
        chunk.write_text(json.dumps(items), encoding='utf-8')
        self.assertEqual(self.quiet(cells.main, ['prewrite', '--layer', 'tr', str(chunk)])[0], 0)
        drafts = {e['id']: e for e in json.loads(
            chunk.with_name('c.000.out.json').read_text(encoding='utf-8'))}
        self.assertEqual(drafts['Narsis, Guild of Mages']['es_new'], 'Narsis, Gremio de Magos')
        self.assertEqual(drafts['Halit Mine']['es_new'], 'Mina Halit')
        self.assertEqual(drafts["Fevil's House"]['es_new'], 'Casa de Fevil')
        self.assertIn("first part left English, a name if the brief keeps it, else to "
                      "translate: 'Narsis'", drafts['Narsis']['note'])
        # A writer's file is never replaced unasked.
        self.assertEqual(self.quiet(cells.main, ['prewrite', '--layer', 'tr', str(chunk)])[0], 1)
        # An untouched draft fails: someone must own each answer and its note.
        out = chunk.with_name('c.000.out.json')
        code, said = self.apply(out, '--dry-run')
        self.assertEqual(code, 1)
        self.assertIn("cells:'Halit Mine': the note is still the prewrite's", said)
        self.assertIn("cells:'Narsis': an answer that keeps the English says why", said)
        owned = [dict(e, note='kept: a Dunmer town' if e['es_new'] == e['id'] else '')
                 for e in json.loads(out.read_text(encoding='utf-8'))]
        out.write_text(json.dumps(owned), encoding='utf-8')
        self.assertEqual(self.apply(out, '--dry-run')[0], 0)

    def test_a_pattern_takes_a_name_not_a_word_the_rows_translate(self) -> None:
        drafter = cells.Drafter(CORE_ROWS)
        self.assertEqual(drafter.draft('Abandoned Mine').open, ['Abandoned Mine'])
        self.assertEqual(drafter.draft("Ulemis' House").spanish, 'Casa de Ulemis')
        # "Guard" is no match inside "Guardia".
        self.assertNotIn(('', 'tower'), cells.Drafter({'Guard Tower': 'Torre de Guardia',
                                                       'Old Tower': 'Torre de Guardiana'}).templates)


class CellRows(unittest.TestCase):
    """The cell rows a name item relates to (TOOL-0695), on rows alone."""

    def test_locks_come_first_then_the_rarest_words_then_placements(self) -> None:
        shown = {'Narsis, Vault': 'Narsis, Bóveda', 'Narsis, Hall': 'Narsis, Sala',
                 **{f'Mine {n}': f'Mina {n}' for n in range(cells.ROW_RARE + 1)}}
        lockless = dict(fx.interior('Narsis, Hall', ['banner']))
        lockless['references'] += [{'id': 'chest', 'key': 'key', 'refr_index': 2},
                                   {'id': 'door', 'key': 'KEY', 'refr_index': 3,
                                    'destination': {'cell': 'Narsis, Vault'}}]
        rows = cells.CellRows(shown, {"Fevil's Shack": 'a name'}, {'Halit Mine'},
                              [lockless, fx.interior('Halit Mine', ['banner'])])
        self.assertEqual(rows.of('Key to the Vault', ['Key']), [
            {'cell': 'Narsis, Hall', 'es': 'Narsis, Sala', 'why': 'opens a lock in'},
            {'cell': 'Narsis, Vault', 'es': 'Narsis, Bóveda', 'why': 'opens'}])
        # "Mine" is in more rows than ROW_RARE, so relates nothing; the
        # cells sharing the most rare words win, a kept row among them.
        self.assertEqual(rows.of("Fevil's Narsis Mine Banner", ['banner']), [
            {'cell': "Fevil's Shack", 'es': "Fevil's Shack", 'why': 'shares fevil',
             'kept': 'a name'},
            {'cell': 'Narsis, Hall', 'es': 'Narsis, Sala', 'why': 'shares narsis'},
            {'cell': 'Narsis, Vault', 'es': 'Narsis, Bóveda', 'why': 'shares narsis'},
            {'cell': 'Halit Mine', 'es': None, 'why': 'placed in', 'note': 'own cell, no row'}])
        self.assertEqual(rows.of('Narsis Hall Banner', []),
                         [{'cell': 'Narsis, Hall', 'es': 'Narsis, Sala',
                           'why': 'shares hall, narsis'}])
        self.assertEqual(len(rows.of('Narsis', [])), 2)
        self.assertEqual(rows.of('Iron Dagger', ['dagger']), [])


if __name__ == '__main__':
    unittest.main()
