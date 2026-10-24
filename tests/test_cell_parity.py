"""The cell-parity gate: a Spanish cell filter covers what its English covers."""

from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path
import tempfile
from typing import Any
import unittest

from fixture_layers import Declared, build, write
from tools import layout
from tools.checks import cell_parity  # noqa: E402

# The master each fixture plugin directory translates, as its layer.toml
# declares it (plan/261020-0900/I3).
DECLARED: dict[str, str] = {'Morrowind (es)': 'Morrowind',
                            'Tribunal (es)': 'Tribunal',
                            'Bloodmoon (es)': 'Bloodmoon'}

Record = dict[str, Any]


def ref(obj: str, x: float) -> Record:
    return {'id': obj, 'refr_index': 1, 'translation': [x, 0.0, 0.0]}


def interior(name: str, objs: list[str] | None = None, deleted: bool = False) -> Record:
    return {'type': 'Cell', 'flags': 'DELETED' if deleted else '', 'name': name,
            'data': {'flags': 'IS_INTERIOR', 'grid': [0, 0]},
            'references': [ref(o, i) for i, o in enumerate(objs or [])]}


def exterior(name: str, x: int) -> Record:
    return {'type': 'Cell', 'flags': '', 'name': name,
            'data': {'flags': 'HAS_WATER', 'grid': [x, 0]}}


def topic(tid: str) -> Record:
    return {'type': 'Dialogue', 'flags': '', 'id': tid, 'dialogue_type': 'Topic'}


def info(iid: str, cell: str = '', script: str = '') -> Record:
    return {'type': 'DialogueInfo', 'flags': '', 'id': iid,
            'speaker_cell': cell, 'filters': [], 'script_text': script}


def script(sid: str, text: str) -> Record:
    return {'type': 'Script', 'flags': '', 'id': sid, 'text': text}


# English cell -> the objects inside it, which the renamed Spanish cell keeps.
MINE = {'Raven Rock, Mine': ['ore_a', 'ore_b'],
        'Raven Rock, Mine Entrance': ['door_a'],
        'Raven Rock, Abandoned Mine Shaft': ['root_a', 'root_b']}


def english() -> list[Record]:
    return ([exterior('Raven Rock', 1)] + [interior(n, o) for n, o in MINE.items()]
            + [exterior('Holamayan', 2), interior('Holamayan Monastery', ['altar']),
               interior('Vor Lair, Interior'),
               topic('roots'), info('10', cell='Raven Rock, Mine'),
               topic('lore'), info('11', script='ShowMap "Holamayan"'),
               script('Running', 'if ( GetPCCell "Raven Rock, Mine" == 1 )')])


def spanish(names: dict[str, str], extra: list[Record] | None = None) -> list[Record]:
    """The English cells renamed as `names` says; the renamed topic's info
    has an id no English info has."""
    out: list[Record] = [exterior('Roca del Cuervo', 1), exterior('Holamayan', 2),
                         interior('Holamayan Monastery', deleted=True),
                         interior('Monasterio Holamayan', ['altar']),
                         interior('Vor Lair, Interior', deleted=True),
                         interior('Guarida Vor, Interior')]
    for en, es in names.items():
        out += [interior(en, deleted=True), interior(es, MINE[en])]
    out += [{'type': 'Dialogue', 'flags': 'DELETED', 'id': 'roots'}, topic('raíces'),
            info('99', cell=names['Raven Rock, Mine']),
            topic('lore'), info('11', script='ShowMap "Holamayan"')]
    return out + (extra or [])


def ambiguous() -> list[Record]:
    """english() with a second "roots" info of the same shape as info 10:
    the fallback cannot tell which one the Spanish info 99 translates, so it
    stays on the value pass."""
    out = english()
    at = next(i for i, r in enumerate(out) if r.get('id') == '10')
    return out[:at + 1] + [info('12', cell='Raven Rock, Mine')] + out[at + 1:]


BROKEN = {'Raven Rock, Mine': 'Roca del Cuervo, Mina',
          'Raven Rock, Mine Entrance': 'Roca del Cuervo, Entrada a la Mina',
          'Raven Rock, Abandoned Mine Shaft': 'Roca del Cuervo, Mina abandonada'}
FIXED = {'Raven Rock, Mine': 'Roca del Cuervo, Mina',
         'Raven Rock, Mine Entrance': 'Roca del Cuervo, Mina, Entrada',
         'Raven Rock, Abandoned Mine Shaft': 'Roca del Cuervo, Pozo abandonado'}
# The English script is overridden with its Spanish literal.
OVERRIDE = [script('Running', 'if ( GetPCCell "Roca del Cuervo, Mina" == 1 )')]


class CellParityTest(unittest.TestCase):
    def run_gate(self, en: list[Record], es: list[Record],
                 keep: str = '', registry: str = '') -> tuple[int, str]:
        """`registry` holds topics.tsv rows, English -> Spanish, of the
        Morrowind master, which the Spanish plugin directory translates."""
        return self.run_dirs({'Morrowind': en}, {'Morrowind (es)': es}, registry, keep)

    def run_dirs(self, en: dict[str, list[Record]], es: dict[str, list[Record]],
                 registry: str, keep: str = '',
                 declared: dict[str, str] | None = None) -> tuple[int, str]:
        """English masters by name, Spanish plugins by directory name, in
        the order given, declared in one layer; `declared` names the master
        each plugin directory translates (default `DECLARED`)."""
        masters = declared or DECLARED
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plugins = [(name, masters[name]) for name in es]
            names = list(en) + [m for _, m in plugins if m not in en]
            tree = build(root, Declared('core', masters=names, plugins=plugins,
                                        deviations='CORE'))
            write(tree.place('core', 'deviations'),
                  '## DEV-CORE-1. A cell value (2026-10-24)\nSource: a.\nOurs: b.\n'
                  'Records: c.\nWhy: DEC-0001.\n')
            argv = ['cell_parity', '--en']
            for master, records in en.items():
                argv.append(str(write(tree.english(master), json.dumps(records))))
            argv.append('--src')
            for plugin in tree.plugin_dirs('core'):
                write(plugin / 'records.json', json.dumps(es[plugin.name]))
                argv.append(str(plugin))
            if keep:
                (root / 'keep.tsv').write_text('# kind\tvalue\tnote\n' + keep)
            (root / 'topics.tsv').write_text(registry)
            argv += ['--keep', str(root / 'keep.tsv'), '--registry', str(root / 'topics.tsv')]
            out = io.StringIO()
            with contextlib.redirect_stdout(out), layout.override(tree):
                code = cell_parity.main(argv)
        return code, out.getvalue()

    def test_the_master_comes_from_the_layer_declaration(self) -> None:
        # Whatever the directory is called, the renamed topic pairs by its
        # declared master, so the sibling filter is found; a master in no
        # registry row stops.
        en = english() + [topic('door'), info('30', cell='Raven Rock, Mine Entrance')]
        es = spanish(FIXED, OVERRIDE + [topic('raíces'), info('10', cell='Roca del Cuervo, Mina, Entrada'),
                                        topic('door'), info('30', cell='Roca del Cuervo, Mina, Entrada')])
        row = 'Morrowind\tTopic\troots\traíces\t\n'
        code, out = self.run_dirs({'Morrowind': en}, {'Traducción': es}, row,
                                  declared={'Traducción': 'Morrowind'})
        self.assertEqual(code, 1)
        self.assertIn("cell-parity: record 'DialogueInfo 10'", out)
        with self.assertRaises(SystemExit) as stop:
            self.run_dirs({'Morrowind': en}, {'Traducción': es}, row,
                          declared={'Traducción': 'Traducción'})
        self.assertIn("master 'Traducción' is in no row of the topic registry", str(stop.exception))

    def test_the_same_english_topic_pairs_per_master(self) -> None:
        # "my trade" is "mi oficio" in Morrowind and "mi ocupación" in
        # Tribunal: each Spanish topic pairs with the English of its own
        # master, so a sibling filter in either copy is found.
        rows = ('Morrowind\tTopic\tmy trade\tmi oficio\t\n'
                'Tribunal\tTopic\tmy trade\tmi ocupación\t\n')
        en = {'Morrowind': english() + [topic('my trade'), info('50', cell='Raven Rock, Mine')],
              'Tribunal': [topic('my trade'), info('51', cell='Raven Rock, Mine')]}
        for swapped in ('', 'Morrowind (es)', 'Tribunal (es)'):
            cell = {d: ('Roca del Cuervo, Mina, Entrada' if d == swapped else 'Roca del Cuervo, Mina')
                    for d in ('Morrowind (es)', 'Tribunal (es)')}
            stub: Record = {'type': 'Dialogue', 'flags': 'DELETED', 'id': 'my trade'}
            es = {'Morrowind (es)': spanish(FIXED, OVERRIDE + [
                      stub, topic('mi oficio'), info('50', cell=cell['Morrowind (es)'])]),
                  'Tribunal (es)': [
                      stub, topic('mi ocupación'), info('51', cell=cell['Tribunal (es)'])]}
            code, out = self.run_dirs(en, es, rows)
            if not swapped:
                self.assertEqual(code, 0, out)
                continue
            self.assertEqual(code, 1, swapped)
            rid = '50' if swapped == 'Morrowind (es)' else '51'
            self.assertIn(f"cell-parity: record 'DialogueInfo {rid}': covers other cells than "
                          "its English record", out)
            self.assertIn('cell-parity: 1 problems', out)

    def test_a_reided_info_is_compared_with_the_english_its_shape_pairs(self) -> None:
        # The Spanish info 99 has an id no English info has; the fallback
        # pairs it with "roots" 10 by its cell-blind shape.
        code, out = self.run_gate(english(), spanish(BROKEN, OVERRIDE))
        self.assertEqual(code, 1)
        self.assertIn("cell-parity: record 'DialogueInfo 99': covers other cells than its "
                      "English record", out)
        self.assertIn("  english 'Raven Rock, Mine' is spanish 'Roca del Cuervo, Mina'\n"
                      "    LOST   Roca del Cuervo, Entrada a la Mina\n"
                      "    GAINED Roca del Cuervo, Mina abandonada", out)
        self.assertIn('cell-parity: 2 problems, 0 stale (0 kept)', out)

    def test_swapped_reided_infos_are_found_where_the_cell_names_agree(self) -> None:
        # The upstream translation re-created both infos under new ids and
        # swapped their cells, which keep their English names: pairing by
        # info_sig would follow each value to the English that has it.
        places = [exterior('Ald Velothi', 5), exterior('Gnaar Mok', 6)]
        en = english() + places + [topic('rumors'), info('60', cell='Ald Velothi'),
                                   info('61', cell='Gnaar Mok')]
        for swap in (False, True):
            cells = ['Gnaar Mok', 'Ald Velothi'] if swap else ['Ald Velothi', 'Gnaar Mok']
            es = spanish(FIXED, OVERRIDE + places + [
                {'type': 'Dialogue', 'flags': 'DELETED', 'id': 'rumors'}, topic('rumores'),
                info('70', cell=cells[0]), info('71', cell=cells[1])])
            code, out = self.run_gate(en, es)
            if not swap:
                self.assertEqual(code, 0, out)
                continue
            self.assertEqual(code, 1)
            self.assertIn("cell-parity: record 'DialogueInfo 70'", out)
            self.assertIn("  english 'Ald Velothi' is spanish 'Gnaar Mok'", out)
            self.assertIn("cell-parity: record 'DialogueInfo 71'", out)
            self.assertIn('cell-parity: 2 problems, 0 stale (0 kept)', out)

    def test_a_filter_that_lost_and_gained_cells_is_found_without_ids(self) -> None:
        # The Spanish info pairs with no English info: still compared by value.
        code, out = self.run_gate(ambiguous(), spanish(BROKEN, OVERRIDE))
        self.assertEqual(code, 1)
        self.assertIn("cell-parity: spanish 'Roca del Cuervo, Mina': covers what no "
                      "English value covers; nearest 'Raven Rock, Mine'", out)
        self.assertIn('  LOST   Roca del Cuervo, Entrada a la Mina', out)
        self.assertIn('  GAINED Roca del Cuervo, Mina abandonada', out)
        self.assertIn("cell-parity: english 'Raven Rock, Mine': no Spanish value "
                      "covers what it covers", out)
        # The overridden script pairs by id and is compared with its own English.
        self.assertIn("cell-parity: record 'Script Running': covers other cells than its "
                      "English record", out)
        self.assertIn('cell-parity: 3 problems, 0 stale (0 kept)', out)

    def test_names_that_keep_the_english_prefix_pass(self) -> None:
        code, out = self.run_gate(english(), spanish(FIXED, OVERRIDE))
        self.assertEqual(code, 0, out)
        self.assertEqual(out, 'cell-parity: 0 problems, 0 stale (0 kept)\n')

    def test_showmap_sees_only_named_exteriors(self) -> None:
        # ShowMap "Holamayan" passes above although the monastery interior
        # moved; GetPCCell "Holamayan" covers the interior and does not.
        es = spanish(FIXED, OVERRIDE + [topic('lore'), info('12', script='if ( GetPCCell "Holamayan" )')])
        en = english() + [topic('lore'), info('12', script='if ( GetPCCell "Holamayan" )')]
        code, out = self.run_gate(en, es)
        self.assertEqual(code, 1)
        self.assertIn("cell-parity: record 'DialogueInfo 12'", out)
        self.assertIn("  english 'Holamayan' is spanish 'Holamayan'\n"
                      "    LOST   Monasterio Holamayan", out)
        self.assertNotIn('ShowMap Holamayan', out)

    def test_an_english_record_left_running_is_checked_against_its_own_value(self) -> None:
        # Nothing overrides the script: its English literal still names the
        # kept exterior, but no longer the renamed monastery.
        en = english() + [script('Pilgrim', 'if ( GetPCCell "Holamayan" == 1 )')]
        code, out = self.run_gate(en, spanish(FIXED, OVERRIDE))
        self.assertEqual(code, 1)
        self.assertIn("cell-parity: running 'Holamayan': English record left running "
                      "(1 records, e.g. Morrowind.json: Script Pilgrim)", out)
        self.assertIn('  LOST   Monasterio Holamayan', out)
        # A literal that now covers no cell at all is cell_refs.py's to report.
        code, out = self.run_gate(english(), spanish(FIXED))
        self.assertEqual(code, 0, out)

    def test_an_unpairable_cell_matters_only_when_a_value_covers_it(self) -> None:
        # "Vor Lair, Interior" has no references to pair by, and nothing
        # names it: no problem (the passing run above). A filter makes it one.
        en = english() + [topic('vor'), info('13', cell='Vor Lair')]
        es = spanish(FIXED, OVERRIDE + [topic('vor'), info('13', cell='Guarida Vor')])
        code, out = self.run_gate(en, es)
        self.assertEqual(code, 1)
        self.assertIn("cell-parity: 'Vor Lair' covers 'Vor Lair, Interior', which pairs "
                      "with no Spanish cell", out)

    def test_keep_rows_excuse_a_finding_and_go_stale(self) -> None:
        note = 'DEV-CORE-1: test (DEC-0001)'
        keep = (f'spanish\tRoca del Cuervo, Mina\t{note}\n'
                f'english\tRaven Rock, Mine\t{note}\n'
                f'record\tScript Running\t{note}\n')
        code, out = self.run_gate(ambiguous(), spanish(BROKEN, OVERRIDE), keep)
        self.assertEqual(code, 0, out)
        self.assertIn('cell-parity: 0 problems, 0 stale (3 kept)', out)
        code, out = self.run_gate(ambiguous(), spanish(FIXED, OVERRIDE), keep)
        self.assertEqual(code, 1)
        self.assertIn('cell-parity: 0 problems, 3 stale (3 kept)', out)


    def test_a_value_swapped_for_a_sibling_value_is_found_per_record(self) -> None:
        # Every value the Spanish writes is some English value's cover, so
        # only comparing the record with its own English record finds it.
        cells = {'Vivec, Arena Pit': 'Vivec, Coliseo, Foso',
                 'Vivec, Arena Storage': 'Vivec, Coliseo, Almacén'}
        en: list[Record] = [interior(n, [n + ' obj']) for n in cells]
        es: list[Record] = []
        for n, s in cells.items():
            es += [interior(n, deleted=True), interior(s, [n + ' obj'])]
        literals = {'breras': ('Vivec, Arena', 'Vivec, Coliseo, Foso'),
                    'rothis': ('Vivec, Arena', 'Vivec, Coliseo'),
                    'pit': ('Vivec, Arena Pit', 'Vivec, Coliseo, Foso')}
        for sid, (e, s) in literals.items():
            en.append(script(sid, f'if ( GetPCCell "{e}" == 1 )'))
            es.append(script(sid, f'if ( GetPCCell "{s}" == 1 )'))
        code, out = self.run_gate(en, es)
        self.assertEqual(code, 1)
        self.assertIn("cell-parity: record 'Script breras': covers other cells than its "
                      "English record", out)
        self.assertIn("  english 'Vivec, Arena' is spanish 'Vivec, Coliseo, Foso'\n"
                      "    LOST   Vivec, Coliseo, Almacén", out)
        self.assertIn('cell-parity: 1 problems, 0 stale (0 kept)', out)

    def test_showmap_loses_a_named_exterior_whose_name_moved_its_prefix(self) -> None:
        # "Mzahnch Ruin" -> "Ruinas de Mzahnch": ShowMap Mzahnch no longer marks it.
        en = english() + [exterior('Mzahnch Ruin', 3), topic('ruins'),
                          info('20', script='ShowMap "Mzahnch"')]
        es = spanish(FIXED, OVERRIDE + [exterior('Ruinas de Mzahnch', 3),
                                        {'type': 'Dialogue', 'flags': 'DELETED', 'id': 'ruins'},
                                        topic('ruinas'), info('21', script='ShowMap "Mzahnch"')])
        code, out = self.run_gate(en, es)
        self.assertEqual(code, 1)
        # The re-ided "ruinas" 21 pairs with "ruins" 20 by its shape.
        self.assertIn("cell-parity: record 'DialogueInfo 21'", out)
        self.assertIn("  english 'ShowMap Mzahnch' has no Spanish counterpart\n"
                      "    LOST   Ruinas de Mzahnch", out)

    def test_an_exterior_whose_spanish_name_is_emptied_is_lost_to_showmap(self) -> None:
        emptied = {'type': 'Cell', 'flags': '', 'name': '', 'region': 'Costa',
                   'data': {'flags': 'HAS_WATER', 'grid': [2, 0]}}
        region = {'type': 'Region', 'flags': '', 'id': 'Costa', 'name': 'Costa de Azura'}
        code, out = self.run_gate(english(), spanish(FIXED, OVERRIDE + [region, emptied]))
        self.assertEqual(code, 1)
        self.assertIn("cell-parity: record 'DialogueInfo 11'", out)
        self.assertIn("  english 'ShowMap Holamayan' has no Spanish counterpart\n"
                      "    LOST   Costa de Azura", out)

    def test_an_english_bare_argument_is_read_by_its_first_word(self) -> None:
        # The English "ShowMap Dren Plantation" marks what "Dren" marks.
        en = english() + [exterior('Dren Plantation', 4), topic('lore'),
                          info('14', script='ShowMap Dren Plantation')]
        es = spanish(FIXED, OVERRIDE + [exterior('Plantación Dren', 4), topic('lore'),
                                        info('14', script='ShowMap "Plantación Dren"')])
        code, out = self.run_gate(en, es)
        self.assertEqual(code, 0, out)

    def test_a_contested_spanish_interior_goes_to_the_best_scoring_english(self) -> None:
        en, es = cell_parity.World(), cell_parity.World()
        english_cells = [interior('Cave A', ['x']), interior('Cave B', ['x', 'y'])]
        en.load(english_cells)
        es.load(english_cells + [interior('Cave A', deleted=True), interior('Cave B', deleted=True),
                                 interior('Cueva B', ['x', 'y'])])
        pairs, unpaired = cell_parity.pair_cells(en, es)
        self.assertIn(cell_parity.Pair('cave b', 'cueva b', False), pairs)
        self.assertEqual(unpaired, {'Cave A': "'Cave B' shares more references with 'Cueva B'"})
        # A tie leaves both unpaired.
        en, es = cell_parity.World(), cell_parity.World()
        english_cells = [interior('Cave A', ['x']), interior('Cave B', ['x'])]
        en.load(english_cells)
        es.load(english_cells + [interior('Cave A', deleted=True), interior('Cave B', deleted=True),
                                 interior('Cueva', ['x'])])
        pairs, unpaired = cell_parity.pair_cells(en, es)
        self.assertEqual(sorted(unpaired), ['Cave A', 'Cave B'])
        self.assertNotIn('cueva', {p.spanish for p in pairs})
        # An English cell that shares as much with two renamed cells, each
        # through a different reference, pairs with neither; a renamed cell
        # sharing nothing does not count.
        en, es = cell_parity.World(), cell_parity.World()
        en.load([interior('Cave', ['x', 'y'])])
        es.load([interior('Cave', ['x', 'y']), interior('Cave', deleted=True),
                 interior('Cueva 1', ['x']),
                 interior('Cueva 2', ['w', 'y']), interior('Otra', ['z'])])
        pairs, unpaired = cell_parity.pair_cells(en, es)
        self.assertEqual(unpaired, {'Cave': "it shares as many references with 'Cueva 2' "
                                            "as with 'Cueva 1'"})
        self.assertEqual(pairs, [])

    def renamed(self, cell: str, registry: str) -> tuple[int, str]:
        """English "roots" info 10 is filtered on "Raven Rock, Mine"; the
        Spanish topic "raíces" keeps the info id, as rename_topic.py does,
        with the filter `cell`. A sibling topic filters on the entrance in
        both languages."""
        en = english() + [topic('door'), info('30', cell='Raven Rock, Mine Entrance')]
        es = spanish(FIXED, OVERRIDE + [topic('raíces'), info('10', cell=cell), topic('door'),
                                        info('30', cell='Roca del Cuervo, Mina, Entrada')])
        return self.run_gate(en, es, registry=registry)

    def test_an_info_of_a_renamed_topic_pairs_through_the_registry(self) -> None:
        # The entrance's filter in place of the mine's: by value it is the
        # sibling topic's cover, so only the record pass sees it.
        row = 'Morrowind\tTopic\troots\traíces\t\n'
        code, out = self.renamed('Roca del Cuervo, Mina, Entrada', row)
        self.assertEqual(code, 1)
        self.assertIn("cell-parity: record 'DialogueInfo 10': covers other cells than its "
                      "English record", out)
        self.assertIn("  english 'Raven Rock, Mine' is spanish 'Roca del Cuervo, Mina, Entrada'\n"
                      "    LOST   Roca del Cuervo, Mina", out)
        code, out = self.renamed('Roca del Cuervo, Mina, Entrada', '')
        self.assertEqual(code, 0, out)
        # The faithful filter passes.
        code, out = self.renamed('Roca del Cuervo, Mina', row)
        self.assertEqual(code, 0, out)

    def test_a_merged_topic_stays_on_the_value_pass(self) -> None:
        # Two English topics translated by one Spanish topic: no one-to-one
        # pairing, so only the value checks see the swapped filter, and
        # they cannot.
        rows = 'Morrowind\tTopic\troots\traíces\t\nMorrowind\tTopic\tstems\traíces\t\n'
        code, out = self.renamed('Roca del Cuervo, Mina, Entrada', rows)
        self.assertEqual(code, 0, out)
        registry = cell_parity.topics.Registry(
            [cell_parity.topics.Row('Morrowind', 'Topic', en, 'raíces', '')
             for en in ('roots', 'stems')]
            + [cell_parity.topics.Row('Morrowind', 'Topic', 'lore', 'saber', '')])
        self.assertEqual(cell_parity.topic_map(registry), {('Morrowind', 'saber'): 'lore'})

    def test_a_value_moved_to_another_role_is_found_per_record(self) -> None:
        # The same cell, but a speaker_cell became a NotCell filter or a
        # GetPCCell condition: the info plays somewhere else.
        not_cell = info('40')
        not_cell['filters'] = [{'filter_type': 'NotCell', 'id': 'Roca del Cuervo, Mina',
                                'function': 'NotCell', 'comparison': 'Equal', 'value': 0}]
        moved = {'NotCell filter': not_cell,
                 'getpccell': info('40', script='if ( GetPCCell "Roca del Cuervo, Mina" )')}
        for role, es_info in moved.items():
            en = english() + [topic('mine'), info('40', cell='Raven Rock, Mine')]
            es = spanish(FIXED, OVERRIDE + [topic('mine'), es_info])
            code, out = self.run_gate(en, es)
            self.assertEqual(code, 1, role)
            self.assertIn("cell-parity: record 'DialogueInfo 40'", out)
            self.assertIn("  english 'Raven Rock, Mine' is spanish 'Roca del Cuervo, Mina' "
                          f"(role speaker_cell -> {role})", out)

    def test_script_calls_that_trade_values_are_found_in_line_order(self) -> None:
        # Two GetPCCell (or ShowMap) lines whose values trade places: the
        # multiset of covers is the same, the line order is not.
        places = [exterior('Ald Velothi', 5), exterior('Gnaar Mok', 6)]
        pcc = ('if ( GetPCCell "{0}" == 1 )\n  MessageBox "a"\nendif\n'
               'if ( GetPCCell "{1}" == 1 )\n  MessageBox "b"\nendif')
        smap = 'ShowMap "{0}"\nShowMap "{1}"'
        cases = [(pcc, ('Raven Rock, Mine', 'Raven Rock, Mine Entrance'),
                  ('Roca del Cuervo, Mina', 'Roca del Cuervo, Mina, Entrada'),
                  "english 'Raven Rock, Mine' is spanish 'Roca del Cuervo, Mina, Entrada' "
                  "(in line order)\n    LOST   Roca del Cuervo, Mina\n"),
                 (smap, ('Ald Velothi', 'Gnaar Mok'), ('Ald Velothi', 'Gnaar Mok'),
                  "english 'ShowMap Ald Velothi' is spanish 'ShowMap Gnaar Mok' "
                  "(in line order)\n    LOST   Ald Velothi\n    GAINED Gnaar Mok")]
        for text, en_vals, es_vals, finding in cases:
            en = english() + places + [script('Calls', text.format(*en_vals))]
            for swap in (False, True):
                vals = es_vals[::-1] if swap else es_vals
                es = spanish(FIXED, OVERRIDE + places + [script('Calls', text.format(*vals))])
                code, out = self.run_gate(en, es)
                if not swap:
                    self.assertEqual(code, 0, out)
                    continue
                self.assertEqual(code, 1, out)
                self.assertIn("cell-parity: record 'Script Calls'", out)
                self.assertIn(finding, out)
        # With a call more on one side the role is compared as a multiset.
        en = english() + places + [script('Calls', smap.format('Ald Velothi', 'Gnaar Mok'))]
        es = spanish(FIXED, OVERRIDE + places + [script(
            'Calls', smap.format('Gnaar Mok', 'Ald Velothi') + '\nShowMap "Ald Velothi"')])
        code, out = self.run_gate(en, es)
        self.assertIn("  spanish 'ShowMap Ald Velothi' has no English counterpart", out)
        self.assertNotIn('line order', out)

    def test_an_english_bare_multiword_getpccell_is_not_read(self) -> None:
        # Unlike ShowMap, GetPCCell takes one argument: a second bare word
        # stops the script from compiling, so the English matches nothing.
        en = english() + [exterior('Dren Plantation', 4), topic('lore'),
                          info('15', script='if ( GetPCCell Dren Plantation == 1 )')]
        es = spanish(FIXED, OVERRIDE + [exterior('Plantación Dren', 4), topic('lore'),
                                        info('15', script='if ( GetPCCell "Plantación Dren" == 1 )')])
        code, out = self.run_gate(en, es)
        self.assertEqual(code, 1)
        self.assertIn("  spanish 'Plantación Dren' has no English counterpart", out)


    def test_a_call_that_covers_nothing_keeps_its_place_in_line_order(self) -> None:
        # The English first call names no cell (dead in English) and the
        # Spanish last one names none either; the others moved up one line.
        # Dropping the empty covers before pairing would compare Ald Velothi
        # with Ald Velothi and Gnaar Mok with Gnaar Mok and pass.
        places = [exterior('Ald Velothi', 5), exterior('Gnaar Mok', 6)]
        smap = 'ShowMap "{0}"\nShowMap "{1}"\nShowMap "{2}"'
        en = english() + places + [script('Calls', smap.format('Nowhere', 'Ald Velothi', 'Gnaar Mok'))]
        for moved in (False, True):
            vals = (('Ald Velothi', 'Gnaar Mok', 'Ninguna parte') if moved
                    else ('Ninguna parte', 'Ald Velothi', 'Gnaar Mok'))
            es = spanish(FIXED, OVERRIDE + places + [script('Calls', smap.format(*vals))])
            code, out = self.run_gate(en, es)
            if not moved:
                self.assertEqual(code, 0, out)
                continue
            self.assertEqual(code, 1, out)
            self.assertIn("  english 'ShowMap Ald Velothi' is spanish 'ShowMap Gnaar Mok' "
                          "(in line order)", out)
            self.assertIn('cell-parity: 1 problems', out)

    def test_a_spanish_showmap_naming_only_an_interior_is_lost_in_line_order(self) -> None:
        # "Monasterio" starts only an interior's name, so cell_refs.py accepts
        # it, but ShowMap shows named exteriors: it covers nothing where the
        # English "Holamayan" covers the exterior.
        en = english() + [script('Calls', 'ShowMap "Raven Rock"\nShowMap "Holamayan"')]
        for broken in (False, True):
            last = 'Monasterio' if broken else 'Holamayan'
            es = spanish(FIXED, OVERRIDE + [script(
                'Calls', f'ShowMap "Roca del Cuervo"\nShowMap "{last}"')])
            code, out = self.run_gate(en, es)
            if not broken:
                self.assertEqual(code, 0, out)
                continue
            self.assertEqual(code, 1, out)
            self.assertIn("cell-parity: record 'Script Calls'", out)
            self.assertIn("  english 'ShowMap Holamayan' is spanish 'ShowMap Monasterio' "
                          "(in line order)\n    LOST   Holamayan", out)

    def test_every_spanish_copy_of_a_key_is_compared(self) -> None:
        # The Morrowind plugin's copy of info 60 took its sibling's cell; the
        # Bloodmoon plugin's copy of the same id is right. Keeping only the
        # last copy left the first to the value pass, where Gnaar Mok is
        # some English value's cover, so the swap passed.
        places = [exterior('Ald Velothi', 5), exterior('Gnaar Mok', 6)]
        en = {'Morrowind': english() + places + [
                  topic('rumors'), info('60', cell='Ald Velothi'), info('61', cell='Gnaar Mok')],
              'Bloodmoon': [topic('rumors'), info('60', cell='Ald Velothi')]}
        rows = ('Morrowind\tTopic\troots\traíces\t\n'
                'Bloodmoon\tTopic\trumors\trumors\t\n')
        for swap in (False, True):
            es = {'Morrowind (es)': spanish(FIXED, OVERRIDE + places + [
                      topic('rumors'), info('60', cell='Gnaar Mok' if swap else 'Ald Velothi'),
                      info('61', cell='Gnaar Mok')]),
                  'Bloodmoon (es)': [topic('rumors'), info('60', cell='Ald Velothi')]}
            code, out = self.run_dirs(en, es, rows)
            if not swap:
                self.assertEqual(code, 0, out)
                continue
            self.assertEqual(code, 1, out)
            self.assertIn("cell-parity: record 'DialogueInfo 60': covers other cells than "
                          "its English record", out)
            self.assertIn('Morrowind (es)', out)
            self.assertIn("  english 'Ald Velothi' is spanish 'Gnaar Mok'", out)
            self.assertIn('cell-parity: 1 problems', out)


class PrefixIndexTest(unittest.TestCase):
    """Cover's sorted prefix runs give what a scan of every name gives."""

    names = ['', 'a', 'ab', 'abc', 'abd', 'b', 'balmora', 'balmora, casa', 'balmorb',
             'caldera', 'ébano', 'zz', 'á']

    def test_starting_is_every_name_with_the_prefix(self) -> None:
        names = sorted(self.names)
        for prefix in ['', 'a', 'ab', 'abc', 'abz', 'b', 'balmora', 'balmora,', 'c', 'é',
                       'á', 'zzz', 'y']:
            with self.subTest(prefix=prefix):
                self.assertEqual([names[n] for n in cell_parity.starting(names, prefix)],
                                 [name for name in names if name.startswith(prefix)])

    def test_cover_lookups_match_a_full_scan(self) -> None:
        pairs = [cell_parity.Pair(e, s, m) for e, s, m in (
            ('balmora', 'balmora', True), ('balmora, casa', 'balmora, la casa', False),
            ('balmorb', 'otra', False), ('caldera', 'caldera', True), ('ébano', 'ébano', False))]
        cover = cell_parity.Cover.__new__(cell_parity.Cover)
        cover.pairs = pairs
        cover.all = {'balmora', 'balmora, la casa', 'caldera', 'otra', 'ébano'}
        cover.map = {'balmora', 'caldera'}
        cover.by_english = sorted(pairs, key=lambda p: p.english)
        cover.english_names = [p.english for p in cover.by_english]
        cover.sorted_all, cover.sorted_map = sorted(cover.all), sorted(cover.map)
        for value in [(False, 'Balmora'), (True, 'Balmora'), (False, ''), (True, ''),
                      (False, 'É'), (False, 'Gnisis')]:
            with self.subTest(value=value):
                low = value[1].lower()
                self.assertEqual(cover.english(value), frozenset(
                    p.spanish for p in pairs if p.english.startswith(low)
                    and (p.mapped or not value[0])))
                self.assertEqual(cover.runtime(value), frozenset(
                    s for s in (cover.map if value[0] else cover.all) if s.startswith(low)))



class KeepNoteTests(unittest.TestCase):
    def test_a_keep_row_names_a_live_entry_and_its_cite(self) -> None:
        from tools.tree import keeps
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tree = build(root, Declared('core', masters=['Morrowind'],
                                        plugins=[('Morrowind (es)', 'Morrowind')],
                                        deviations='CORE'))
            write(tree.place('core', 'deviations'),
                  '## DEV-CORE-1. A cell value (2026-10-24)\nSource: a.\nOurs: b.\n'
                  'Records: c.\nWhy: DEC-0001.\n')
            keep = write(root / 'keep.tsv', '# kind\tvalue\tnote\n'
                         'record\tA\tDEV-CORE-1: why (DEC-0001)\n'
                         'record\tB\tDEC-0001: why\n'
                         'record\tC\tDEV-CORE-2: why (DEC-0001)\n')
            kept = keeps.read(str(keep), cell_parity.KEEP_COLUMNS, choices={'kind': cell_parity.KINDS})
            found = cell_parity.keep_notes(tree, 'core', kept)
        self.assertEqual(len(found), 2)
        self.assertIn('the note must be', found[0])
        self.assertIn('DEV-CORE-2 is no live entry', found[1])


if __name__ == '__main__':
    unittest.main()
