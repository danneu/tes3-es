"""The legacy term ledger's rules (tools/terms/ledger.py), on a fixture.

The real ledger is the root layer's `lint` check's (TOOL-0523, TOOL-0790):
this test reads no real file.
"""

from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
import tempfile
from typing import Any
import unittest

from fixture_layers import Declared, build, write
from tools.terms import ledger

GLOSSARY = 'Bell\tcampana\tTopic\told note\n'
RESERVED = 'ebony\tébano\tx\ty\treserved note\n'
FIX = 'Fargoth\tFargoth\tx\tfix note\n'
PROSE = 'a\tb\tc\td\te\n'


def fixture() -> tuple[dict[str, Any], dict[str, bytes], dict[str, dict[str, Any]]]:
    """A ledger whose four files, report and live terms agree."""
    archives = {'glossary.tsv': GLOSSARY.encode(), 'reserved.tsv': RESERVED.encode(),
                'glossary-fix.tsv': FIX.encode(), 'prose-ok.tsv': PROSE.encode()}
    ids = {'glossary.tsv': 'bell', 'reserved.tsv': 'ebony', 'glossary-fix.tsv': 'fargoth',
           'prose-ok.tsv': 'a'}
    rows = [{'source': name, 'kind': 'row', 'raw': data.decode().rstrip('\n'),
             'disposition': 'migrated', 'term_ids': [ids[name]]}
            for name, data in archives.items()]
    # The rest of the 306 migrated terms, from a source no rule reads.
    rows += [{'source': 'history', 'kind': 'history', 'raw': '', 'disposition': 'kept',
              'term_ids': [f'old{n}' for n in range(ledger.TOTALS['terms'] - 4)]}]
    report = {'sources': {name: {'sha256': hashlib.sha256(data).hexdigest()}
                          for name, data in archives.items()},
              'ledger': rows, 'totals': dict(ledger.TOTALS), 'blockers': []}
    definitions: dict[str, dict[str, Any]] = {
        'bell': {'legacy_notes': ['old note'],
                 'matching': {'forward_english_forms': ['Bell']}},
        'ebony': {'legacy_notes': ['reserved note']},
        'fargoth': {'legacy_notes': ['fix note']}, 'a': {}}
    definitions.update({f'old{n}': {} for n in range(ledger.TOTALS['terms'] - 4)})
    return report, archives, definitions


class LedgerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.report, self.archives, self.definitions = fixture()

    def problems(self) -> list[str]:
        return ledger.problems(self.report, self.archives, self.definitions)

    def test_an_agreeing_ledger_has_no_problem(self) -> None:
        self.assertEqual(self.problems(), [])

    def test_a_term_may_change_its_spanish_freely(self) -> None:
        self.definitions['bell']['matching']['forward_spanish_forms'] = ['carillón']
        self.assertEqual(self.problems(), [])

    def test_changed_archive_bytes_fail(self) -> None:
        self.archives['reserved.tsv'] += b'x\n'
        found = self.problems()
        self.assertIn("reserved.tsv: its bytes do not match the report's hash", found)
        self.assertIn("reserved.tsv: its lines are not the report's ledger rows", found)

    def test_a_row_without_a_disposition_fails(self) -> None:
        self.report['ledger'][0]['disposition'] = ''
        self.assertEqual(self.problems(), ["glossary.tsv: 'Bell\\tcampana\\tTopic\\told note' "
                                           'has no disposition'])

    def test_a_gone_term_fails(self) -> None:
        del self.definitions['ebony']
        self.assertEqual(self.problems(), ["reserved.tsv: 'ebony\\tébano\\tx\\ty\\treserved note' "
                                           'names ebony, no live term'])

    def test_a_lost_note_or_english_form_fails(self) -> None:
        self.definitions['fargoth']['legacy_notes'] = []
        self.definitions['bell']['matching']['forward_english_forms'] = ['Bells']
        self.assertEqual(sorted(self.problems()),
                         ["glossary-fix.tsv: fargoth lost the row's note",
                          "glossary.tsv: bell lost the English form 'Bell'"])

    def test_a_row_naming_no_term_fails(self) -> None:
        self.report['ledger'][2]['term_ids'] = []
        self.definitions['old0'] = {}
        self.report['ledger'][-1]['term_ids'].append('fargoth')
        self.assertEqual(self.problems(), ["glossary-fix.tsv: 'Fargoth\\tFargoth\\tx\\tfix note' "
                                           'names no term'])

    def test_changed_totals_or_blockers_fail(self) -> None:
        self.report['totals']['exceptions'] += 1
        self.report['blockers'] = ['x']
        self.assertEqual(self.problems(), ["the report's exceptions total is not 288",
                                           'the report lists blockers'])

    def test_the_check_reads_the_root_layers_ledger(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            layout = build(Path(temp), Declared('core'))
            self.assertEqual(ledger.check(layout, self.definitions), [])
            folder = layout.place('core', 'term-ledger')
            for name, data in self.archives.items():
                (folder / name).parent.mkdir(parents=True, exist_ok=True)
                (folder / name).write_bytes(data)
            self.assertEqual(ledger.check(layout, self.definitions),
                             ['legacy ledger: the migration report is missing'])
            write(layout.place('core', 'migration-report'), json.dumps(self.report))
            self.assertEqual(ledger.check(layout, self.definitions), [])
            gone = copy.deepcopy(self.definitions)
            del gone['a']
            self.assertEqual(ledger.check(layout, gone),
                             ["legacy ledger: prose-ok.tsv: 'a\\tb\\tc\\td\\te' names a, "
                              'no live term'])


if __name__ == '__main__':
    unittest.main()
