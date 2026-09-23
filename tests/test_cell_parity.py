"""The cell-parity gate: a Spanish cell filter covers what its English covers."""

from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
from typing import Any
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import cell_parity  # noqa: E402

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
    return {'type': 'Dialogue', 'flags': '', 'id': tid}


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
    """The English cells renamed as `names` says; the topic re-ids its info."""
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
                 keep: str = '') -> tuple[int, str]:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'en.json').write_text(json.dumps(en))
            (root / 'es').mkdir()
            (root / 'es' / 'records.json').write_text(json.dumps(es))
            if keep:
                (root / 'keep.tsv').write_text('# kind\tvalue\tnote\n' + keep)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = cell_parity.main(['cell_parity', '--en', str(root / 'en.json'),
                                         '--src', str(root / 'es'),
                                         '--keep', str(root / 'keep.tsv')])
        return code, out.getvalue()

    def test_a_filter_that_lost_and_gained_cells_is_found_without_ids(self) -> None:
        # The Spanish info has another id (a renamed topic): still compared.
        code, out = self.run_gate(english(), spanish(BROKEN, OVERRIDE))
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
                      "(1 records, e.g. en.json: Script Pilgrim)", out)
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
        keep = ('spanish\tRoca del Cuervo, Mina\ttest\n'
                'english\tRaven Rock, Mine\ttest\n'
                'record\tScript Running\ttest\n')
        code, out = self.run_gate(english(), spanish(BROKEN, OVERRIDE), keep)
        self.assertEqual(code, 0, out)
        self.assertIn('cell-parity: 0 problems, 0 stale (3 kept)', out)
        code, out = self.run_gate(english(), spanish(FIXED, OVERRIDE), keep)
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
        self.assertIn("cell-parity: english 'ShowMap Mzahnch': no Spanish value covers "
                      "what it covers", out)
        self.assertIn('  LOST   Ruinas de Mzahnch', out)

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

if __name__ == '__main__':
    unittest.main()
