"""The cell-reference gate and the rename_cell repair mode it points to."""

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
import cell_refs  # noqa: E402
import rename_cell  # noqa: E402

Record = dict[str, Any]


def interior(name: str, deleted: bool = False) -> Record:
    return {'type': 'Cell', 'flags': 'DELETED' if deleted else '', 'name': name,
            'data': {'flags': 'IS_INTERIOR', 'grid': [0, 0]}}


def exterior(name: str, x: int, region: str = '') -> Record:
    rec: Record = {'type': 'Cell', 'flags': '', 'name': name,
                   'data': {'flags': 'HAS_WATER', 'grid': [x, 0]}}
    if region:
        rec['region'] = region
    return rec


def info(iid: str, cell: str = '', notcell: str = '', script: str = '') -> Record:
    filters = [{'filter_type': 'NotCell', 'id': notcell}] if notcell else []
    return {'type': 'DialogueInfo', 'flags': '', 'id': iid,
            'speaker_cell': cell, 'filters': filters, 'script_text': script}


ENGLISH: list[Record] = [
    interior('Mournhold Temple: Basement'),
    interior('Mournhold Temple: Infirmary'),
    interior('Elith-Pal Mine'),
    exterior('Raven Rock', 1),
    exterior('', 2, 'Ash Region'),
    {'type': 'Region', 'flags': '', 'id': 'Ash Region', 'name': 'Ash Region'},
]
SPANISH: list[Record] = [
    interior('Mournhold Temple: Basement', deleted=True),
    interior('Templo de Mournhold: Sótano'),
    interior('Mournhold Temple: Infirmary', deleted=True),
    interior('Templo de Mournhold: Enfermería'),
    interior('Elith-Pal Mine', deleted=True),
    interior('Mina de Elith-Pal'),
    exterior('Roca del Cuervo', 1),
    {'type': 'Region', 'flags': '', 'id': 'Ash Region', 'name': 'Región de Ceniza'},
    info('1', cell='Mournhold Temple'),
    info('2', cell='Elith-Pal Mine'),
    info('3', notcell='elith-pal'),
    info('4', script='"x"->PositionCell 1 2 3 0 "Raven Rock" ; "Raven Rock"'),
    info('5', cell='Región de'),
    info('6', script='if ( GetPCCell "Mina" == 1 )'),
]


class CellRefsTest(unittest.TestCase):
    def run_gate(self, root: Path) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cell_refs.main(['cell_refs', '--en', str(root / 'en.json'),
                                   '--src', str(root / 'es'),
                                   '--keep', str(root / 'keep.tsv')])
        return code, out.getvalue()

    def write(self, root: Path) -> None:
        (root / 'en.json').write_text(json.dumps(ENGLISH))
        (root / 'es').mkdir()
        (root / 'es' / 'records.json').write_text(json.dumps(SPANISH))

    def test_english_names_left_behind_are_reported(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.write(root)
            code, out = self.run_gate(root)
        self.assertEqual(code, 1)
        self.assertIn("DialogueInfo 1: no cell starts with 'Mournhold Temple'", out)
        self.assertIn("DialogueInfo 2: no cell starts with 'Elith-Pal Mine'", out)
        self.assertIn("DialogueInfo 3: no cell starts with 'elith-pal'", out)
        self.assertIn("DialogueInfo 4: no cell named 'Raven Rock'", out)
        self.assertNotIn('DialogueInfo 5', out)  # a region name is a cell name
        self.assertNotIn('DialogueInfo 6', out)  # a prefix of a live name
        self.assertIn('cell-refs: 4 problems, 0 stale (0 kept)', out)

    def test_repair_fixes_them_and_a_keep_row_goes_stale(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.write(root)
            (root / 'keep.tsv').write_text(
                '# record\tvalue\tnote\nDialogueInfo 2\tElith-Pal Mine\tstale once fixed\n')
            corpus = rename_cell.load_corpus([str(root / 'es')])
            names = rename_cell.runtime_names([str(root / 'en.json')], [str(root / 'es')], corpus)
            changed: set[str] = set()
            with contextlib.redirect_stdout(io.StringIO()):
                # A prefix that matched both temple cells may not narrow to one.
                self.assertFalse(rename_cell.rename(corpus, 'Mournhold Temple',
                                                    'Templo de Mournhold: Sótano',
                                                    False, changed, repair=True, names=names))
                # Without the English masters a repair is refused.
                self.assertFalse(rename_cell.rename(corpus, 'Raven Rock', 'Roca del Cuervo',
                                                    False, changed, repair=True))
                for old, new in [('Mournhold Temple', 'Templo de Mournhold'),
                                 ('Elith-Pal Mine', 'Mina de Elith-Pal'),
                                 ('Elith-Pal', 'Mina de Elith-Pal'),
                                 ('Raven Rock', 'Roca del Cuervo')]:
                    self.assertTrue(rename_cell.rename(corpus, old, new, False,
                                                       changed, repair=True, names=names))
                # A live cell still has the name: that is a rename, not a repair.
                self.assertFalse(rename_cell.rename(corpus, 'Mina de Elith-Pal', 'X',
                                                    False, changed, repair=True, names=names))
                # Nothing live starts with the new name.
                self.assertFalse(rename_cell.rename(corpus, 'Raven Rock', 'Nada',
                                                    False, changed, repair=True, names=names))
            for path in changed:
                rename_cell.dump(corpus[path], path)
            code, out = self.run_gate(root)
            records = json.loads((root / 'es' / 'records.json').read_text())
        self.assertEqual(code, 1)
        self.assertIn('cell-refs: 0 problems, 1 stale (1 kept)', out)
        script = next(r for r in records if r.get('id') == '4')['script_text']
        # The call's literal is repaired; the comment is a cell function line
        # too, and rename_cell renames every equal literal on it.
        self.assertIn('PositionCell 1 2 3 0 "Roca del Cuervo"', script)
        # The English deleted records keep their names.
        self.assertIn('Elith-Pal Mine', [r.get('name') for r in records])

    def test_bare_arguments_and_every_call_on_a_line(self) -> None:
        extra: list[Record] = [
            # Unquoted, the engine reads "Región" alone: flagged as such.
            info('7', script='ShowMap Región de Ceniza'),
            # The second call on the line names nothing live.
            info('8', script='if ( GetPCCell "Mina" == 1 ) || ( GetPCCell "Nada" == 1 )'),
            # A bare single word is checked as a prefix too.
            info('9', script='ShowMap Nada'),
            info('10', script='ShowMap Mina\r\nif ( GetPCCell Roca )'),
            # The cell argument, not the actor, of a quoted escort.
            info('11', script='"guar"->AiEscortCell "guar" "Mina de Elith-Pal" 0 1 2 3'),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'en.json').write_text(json.dumps(ENGLISH))
            (root / 'es').mkdir()
            (root / 'es' / 'records.json').write_text(json.dumps(SPANISH[:8] + extra))
            code, out = self.run_gate(root)
        self.assertEqual(code, 1)
        self.assertIn('DialogueInfo 7: unquoted multi-word cell argument: ShowMap Región de Ceniza', out)
        self.assertIn("DialogueInfo 8: no cell starts with 'Nada'", out)
        self.assertIn("DialogueInfo 9: no cell starts with 'Nada'", out)
        self.assertNotIn('DialogueInfo 10', out)
        self.assertNotIn('DialogueInfo 11', out)
        self.assertIn('cell-refs: 3 problems', out)


    def test_english_scripts_left_running_are_checked(self) -> None:
        def script(sid: str, text: str) -> Record:
            return {'type': 'Script', 'flags': '', 'id': sid, 'text': text}

        def topic(tid: str, deleted: bool = False) -> Record:
            return {'type': 'Dialogue', 'flags': 'DELETED' if deleted else '', 'id': tid}

        english = ENGLISH + [
            # Runs in Spanish with its English literal: reported.
            script('Stale', 'if ( GetPCCell "Elith-Pal Mine" == 0 )'),
            # Replaced by a Spanish record of the same id: not reported.
            script('Replaced', 'GetPCCell "Elith-Pal Mine"'),
            # Names no English cell either, or only in a comment: not ours.
            script('Typo', 'if ( GetPCCell "Elith Pal" == 1 )\r\n; GetPCCell "Raven Rock"'),
            topic('renamed'),
            info('20', script='ShowMap "Raven Rock"'),
            topic('kept'),
            info('21', script='ShowMap "Raven Rock"'),
            info('22', cell='Elith-Pal Mine'),
        ]
        spanish = SPANISH[:8] + [
            script('Replaced', 'GetPCCell "Mina de Elith-Pal"'),
            # The English topic is erased (DECISIONS 180): its infos go too.
            topic('renamed', deleted=True),
            topic('kept'),
            info('22', cell='Mina de Elith-Pal'),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'en.json').write_text(json.dumps(english))
            (root / 'es').mkdir()
            (root / 'es' / 'records.json').write_text(json.dumps(spanish))
            code, out = self.run_gate(root)
            (root / 'keep.tsv').write_text(
                '# record\tvalue\tnote\nScript Stale\tElith-Pal Mine\tnever started\n')
            kept_code, kept_out = self.run_gate(root)
        self.assertEqual(code, 1)
        self.assertIn("en.json: Script Stale: no cell starts with 'Elith-Pal Mine'", out)
        self.assertIn("en.json: DialogueInfo 21: no cell starts with 'Raven Rock'", out)
        for gone in ('Script Replaced', 'Script Typo', 'DialogueInfo 20', 'DialogueInfo 22'):
            self.assertNotIn(gone, out)
        self.assertIn('cell-refs: 2 problems', out)
        # The keep file excuses an English record the way it does a Spanish one.
        self.assertIn('cell-refs: 1 problems, 0 stale (1 kept)', kept_out)
        self.assertEqual(kept_code, 1)

    def test_english_bare_multiword_arguments(self) -> None:
        def script(sid: str, text: str) -> Record:
            return {'type': 'Script', 'flags': '', 'id': sid, 'text': text}

        english = ENGLISH + [
            # ShowMap reads "Raven" and discards "Rock": no Spanish cell
            # starts with "Raven", so the running record is reported.
            script('Map', 'ShowMap Raven Rock'),
            # A multi-word GetPCCell does not compile in English either:
            # its first word is not read, so nothing is reported.
            script('Dead', 'if ( GetPCCell Elith-Pal Mine == 1 )'),
            # Single-word control: "Elith-Pal" is read and names nothing live.
            script('Live', 'if ( GetPCCell Elith-Pal == 1 )'),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'en.json').write_text(json.dumps(english))
            (root / 'es').mkdir()
            (root / 'es' / 'records.json').write_text(json.dumps(SPANISH[:8]))
            code, out = self.run_gate(root)
        self.assertEqual(code, 1)
        self.assertIn("en.json: Script Map: no cell starts with 'Raven'", out)
        self.assertIn("en.json: Script Live: no cell starts with 'Elith-Pal'", out)
        self.assertNotIn('Script Dead', out)
        self.assertIn('cell-refs: 2 problems', out)

    def test_which_english_records_are_left_running(self) -> None:
        def script(sid: str, text: str, deleted: bool = False) -> Record:
            return {'type': 'Script', 'flags': 'DELETED' if deleted else '',
                    'id': sid, 'text': text}

        def topic(tid: str, deleted: bool = False) -> Record:
            return {'type': 'Dialogue', 'flags': 'DELETED' if deleted else '', 'id': tid}

        stale = 'if ( GetPCCell "Elith-Pal Mine" == 0 )'
        tribunal: list[Record] = [
            # A later master replaces an earlier master's script.
            script('Later', 'GetPCCell "Mina de Elith-Pal"'),
            # A DELETED English record runs in no language.
            script('Gone', stale, deleted=True),
        ]
        english = ENGLISH + [
            script('Later', stale),
            script('Gone', stale),
            script('SpanishDeleted', stale),
            # An exact literal: the whole English name is gone in Spanish.
            script('Moves', '"x"->PositionCell 1 2 3 0 "Elith-Pal Mine"'),
            topic('redeclared'),
            info('30', cell='Elith-Pal Mine'),
            topic('other'),
            info('31', cell='Elith-Pal Mine'),
        ]
        spanish = SPANISH[:8] + [
            script('SpanishDeleted', '', deleted=True),
            # Deleted, then declared again by a later plugin: the master
            # infos went with the DELETE and do not come back.
            topic('redeclared', deleted=True),
            topic('redeclared'),
            # Same id as the English info, but another topic: no override.
            topic('elsewhere'),
            info('31', cell='Mina de Elith-Pal'),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'en.json').write_text(json.dumps(english))
            (root / 'tr.json').write_text(json.dumps(tribunal))
            (root / 'es').mkdir()
            (root / 'es' / 'records.json').write_text(json.dumps(spanish))
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = cell_refs.main(['cell_refs', '--en', str(root / 'en.json'),
                                       str(root / 'tr.json'), '--src', str(root / 'es'),
                                       '--keep', str(root / 'keep.tsv')])
        text = out.getvalue()
        self.assertEqual(code, 1)
        self.assertIn("en.json: Script Moves: no cell named 'Elith-Pal Mine'", text)
        self.assertIn("en.json: DialogueInfo 31: no cell starts with 'Elith-Pal Mine'", text)
        for gone in ('Script Later', 'Script Gone', 'Script SpanishDeleted', 'DialogueInfo 30'):
            self.assertNotIn(gone, text)
        self.assertIn('cell-refs: 2 problems', text)


if __name__ == '__main__':
    unittest.main()
