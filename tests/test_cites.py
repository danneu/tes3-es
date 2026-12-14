"""The cite rename (tools/edit/rename_cites.py) and the cite gate
(tools/checks/cites.py) of plan/261022-1259 (PO2, I1)."""
from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from fixture_layers import Declared, build, write
from tools.checks import cites
from tools.edit import rename_cites as rc

# 41 and 417 head DECISIONS entries, so a cite of one must not touch the
# other; 84 heads an entry in both logs; 325 and 402 are TOOLING's.
DECISIONS = ''.join(f'## {n}. Entry {n} (2026-09-03)\n\nText.\n\n'
                    for n in (6, 25, 41, 84, 152, 153, 155, 157, 225, 390, 399, 417, 418))
TOOLING = ''.join(f'## {n}. Tool {n} (2026-09-03)\n\n' for n in (84, 154, 325, 402))
LOGS = rc.Logs.parse(DECISIONS, TOOLING)
ENTRIES = cites.Entries({'DEC': frozenset({6, 25, 41, 84, 390, 399, 417}),
                         'TOOL': frozenset({84, 325})},
                        items={('DEC', 390): frozenset(range(1, 7)),
                               ('DEC', 399): frozenset({1, 2, 3}),
                               ('DEC', 417): frozenset({1, 3})})


def rewrite(text: str, mode: str = 'doc', log: cites.Kind | None = None) -> tuple[str, rc.Report]:
    report = rc.Report()
    return rc.rewrite(text, LOGS, mode, log, 'f', report), report


class RenameTest(unittest.TestCase):
    def test_every_old_spelling_becomes_its_token(self) -> None:
        cases = {
            'see DECISIONS 417.': 'see DEC-0417.',
            '(DECISIONS 399(3))': '(DEC-0399(3))',
            '(TOOLING 325)': '(TOOL-0325)',
            'DECISIONS 25, 157 and 225 cap it': 'DEC-0025, DEC-0157 and DEC-0225 cap it',
            '(DECISIONS 417, 418)': '(DEC-0417, DEC-0418)',
            'DECISIONS 152-155': 'DEC-0152, DEC-0153, TOOL-0154, DEC-0155',
            '(STATUS A385)': '(RUN-A385)',
            'STATUS A123-A125 swept': 'RUN-A123, RUN-A124, RUN-A125 swept',
            'run ps-p14 (A412); editor A385': 'run ps-p14 (RUN-A412); editor RUN-A385',
            'Status: superseded by 418.': 'Status: superseded by DEC-0418.',
            'neutrally under 390(4)': 'neutrally under DEC-0390(4)',
            'as entry 325 says': 'as entry TOOL-0325 says',
        }
        for old, new in cases.items():
            with self.subTest(old=old):
                self.assertEqual(rewrite(old)[0], new)

    def test_headings_take_their_logs_prefix_and_parentheticals_their_entries(self) -> None:
        text = '## 417. Two (2026-10-22, amends 6, supersedes 41)\n## 84. Shared\n'
        self.assertEqual(rewrite(text, 'log', 'DEC')[0],
                         '## DEC-0417. Two (2026-10-22, amends DEC-0006, supersedes DEC-0041)\n'
                         '## DEC-0084. Shared\n')
        self.assertEqual(rewrite('## 325. Tool\n', 'log', 'TOOL')[0], '## TOOL-0325. Tool\n')

    def test_the_digest_one_letter_cites(self) -> None:
        self.assertEqual(rewrite('rule. (D41, D417, T325, T84(2))', 'digest')[0],
                         'rule. (DEC-0041, DEC-0417, TOOL-0325, TOOL-0084(2))')
        # Outside the digest a plan's own D2 is not an entry.
        self.assertEqual(rewrite('plan/261022-1259/D2 and D41', 'doc')[0],
                         'plan/261022-1259/D2 and D41')

    def test_numbers_outside_a_cite_are_left_alone(self) -> None:
        kept = ['DECISIONS 25 lifts the cap to 38', 'DECISIONS 25, 32 characters otherwise',
                'record 4170 and 417 records', 'a hash 9a417f, the year 2026-10-22',
                'quest A1_1_FindSpymaster, run A7', 'docs/evidence/A380/notes.md',
                'entry 2026 of nothing', 'filters(2) and 4170(3)']
        for text in kept:
            with self.subTest(text=text):
                expected = text.replace('DECISIONS 25', 'DEC-0025')
                self.assertEqual(rewrite(text)[0], expected)

    def test_a_number_that_counts_something_ends_the_list(self) -> None:
        # Regression (review of C2): "and" and an entry verb took counts
        # for entries.
        cases = {'DECISIONS 25 and 32 characters': 'DEC-0025 and 32 characters',
                 'corrects 25 records': 'corrects 25 records',
                 'DECISIONS 417 and 41 more': 'DEC-0417 and 41 more',
                 'DECISIONS 6 and 25 record it': 'DEC-0006 and DEC-0025 record it',
                 'entry 41 names it': 'entry DEC-0041 names it'}
        for old, new in cases.items():
            with self.subTest(old=old):
                self.assertEqual(rewrite(old)[0], new)

    def test_a_cite_no_log_heads_is_left_and_reported(self) -> None:
        text, report = rewrite('DECISIONS 508 point 6; entry 84; extends 999')
        self.assertEqual(text, 'DECISIONS 508 point 6; entry 84; extends 999')
        self.assertEqual(len(report.left), 3)

    def test_a_cite_of_an_entry_that_moved_names_its_log_now(self) -> None:
        text, report = rewrite('DECISIONS 402')
        self.assertEqual(text, 'TOOL-0402')
        self.assertEqual(len(report.moved), 1)

    def test_a_cite_broken_across_lines_moves_up_with_its_closing_marks(self) -> None:
        self.assertEqual(rewrite('the font (TOOLING\n325). MyGUI draws', 'code')[0],
                         'the font (TOOL-0325).\nMyGUI draws')
        self.assertEqual(rewrite('    # sound path (DECISIONS\n    # 399(3)) and', 'code')[0],
                         '    # sound path (DEC-0399(3))\n    # and')

    def test_history_notes_are_left_alone(self) -> None:
        text = 'DECISIONS 417 <!-- history-note -->`DECISIONS 417`, A385<!-- /history-note -->'
        self.assertEqual(rewrite(text)[0],
                         'DEC-0417 <!-- history-note -->`DECISIONS 417`, A385<!-- /history-note -->')

    def test_a_second_run_changes_nothing(self) -> None:
        text = ('## 417. T (2026-10-22, amends 6)\nDECISIONS 25, 157 and 225; STATUS A385; '
                'under 390(4); TOOLING\n325.\n')
        once, _ = rewrite(text, 'log', 'DEC')
        twice, report = rewrite(once, 'log', 'DEC')
        self.assertEqual(twice, once)
        self.assertEqual(sum(report.counts.values()), 0)
        self.assertEqual(rewrite('(D417, T325)', 'digest')[0],
                         rewrite(rewrite('(D417, T325)', 'digest')[0], 'digest')[0])

    def test_term_refs_become_tokens(self) -> None:
        report = rc.Report()
        out = rc.rewrite_terms('{"terms": [{"decision_refs": [417], "rationale": "DECISIONS 6."}]}',
                               LOGS, 'terms.json', report)
        self.assertEqual(out, '{\n  "terms": [\n    {\n      "decision_refs": [\n'
                              '        "DEC-0417"\n      ],\n      "rationale": "DEC-0006."\n'
                              '    }\n  ]\n}\n')


class GateTest(unittest.TestCase):
    def problems(self, text: str, **kwargs: object) -> list[tuple[str, str]]:
        return [(kind, token) for _, kind, token in
                cites.problems_in(text, ENTRIES, **kwargs)]  # type: ignore[arg-type]

    def test_live_well_formed_tokens_and_placeholders_pass(self) -> None:
        self.assertEqual(self.problems('DEC-0417, DEC-0399(3), TOOL-0325, RUN-A392, '
                                       '`DEC-NNNN`, `RUN-A###`, a `DEC-` token'), [])

    def test_a_dead_token_fails(self) -> None:
        self.assertEqual(self.problems('DEC-0418 and TOOL-0417'),
                         [('dead', 'DEC-0418'), ('dead', 'TOOL-0417')])

    def test_a_token_is_checked_whole(self) -> None:
        # Regression (review of C2): a doubled hyphen read as a bare prefix
        # and a bad sub-item passed on a live entry.
        self.assertCountEqual(self.problems('DEC--0417, DEC-0417(bogus), TOOL-0325(x)'),
                              [('malformed', 'DEC--0417'), ('malformed', 'DEC-0417(bogus)'),
                               ('malformed', 'TOOL-0325(x)')])
        self.assertEqual(self.problems('DEC-0417(3), DEC-0390(4-6), `DEC-NNNN(2)`, (RUN-)'), [])

    def test_a_sub_item_must_be_one_its_entrys_rule_defines(self) -> None:
        """PO13 of docs/plans/impl/261104-1048-pfp-clip-partners.md: a
        missing item, a range with a gap and a reversed range are dead."""
        self.assertEqual(self.problems('DEC-0390(4), DEC-0390(1-6), DEC-0399(2–3)'), [])
        self.assertCountEqual(self.problems('DEC-0390(7), DEC-0390(5-7), DEC-0417(1-3), '
                                            'DEC-0390(4-2), DEC-0006(1), TOOL-0325(1)'),
                              [('dead', 'DEC-0390(7)'), ('dead', 'DEC-0390(5-7)'),
                               ('dead', 'DEC-0417(1-3)'), ('dead', 'DEC-0390(4-2)'),
                               ('dead', 'DEC-0006(1)'), ('dead', 'TOOL-0325(1)')])

    def test_rule_items_are_the_numbers_that_open_the_rule_or_a_sentence(self) -> None:
        log = ('## DEC-0390. Rulings (2026-10-21)\n\n'
               'Rule: (1) One. (2) Two, reworded neutrally (DEC-0265), as (9) says;\n'
               '(3) three.\n- (4) A list item. "Quoted." (5) Five.\n\n'
               'Why: (6) not a rule item.\n\nRejected: (7) nor this.\n\n'
               '## DEC-0265. Plain (2026-10-01)\n\nRule: No items (1) here.\n')
        entries = cites.Entries.parse({'DEC': log, 'TOOL': ''})
        self.assertEqual(entries.items, {('DEC', 390): frozenset({1, 2, 3, 4, 5}),
                                         ('DEC', 265): frozenset()})

    def test_bare_runs_and_sub_items_fail_where_the_rename_reads_them(self) -> None:
        # Regression (review of C2): the spellings the rename converts
        # passed the gate.
        self.assertCountEqual(self.problems('editor A385; under 417(3); 84(2)'),
                              [('old', 'A385'), ('old', '417(3)')])
        self.assertEqual(self.problems('docs/evidence/A380/x, A1_1, 9A385, A7, 4170(3)'), [])
        self.assertEqual(self.problems('step 417(3)', bare_items=False), [])

    def test_a_malformed_token_fails(self) -> None:
        self.assertCountEqual(self.problems('DEC-417, TOOL-00325, RUN-385, RUN-Ax'),
                              [('malformed', 'DEC-417'), ('malformed', 'TOOL-00325'),
                               ('malformed', 'RUN-385'), ('malformed', 'RUN-Ax')])

    def test_old_spellings_fail(self) -> None:
        self.assertEqual(self.problems('DECISIONS 417; TOOLING\n# 325; STATUS A385'),
                         [('old', 'DECISIONS 417'), ('old', 'TOOLING # 325'),
                          ('old', 'STATUS A385')])
        self.assertEqual(self.problems('(D417, T325) and plan/x/D2', digest=True),
                         [('old', 'D417'), ('old', 'T325')])
        self.assertEqual(self.problems('a plan D2 and task T58'), [])

    def test_a_log_heading_must_carry_its_own_prefix(self) -> None:
        text = '## DEC-0417. One\n## 6. Old\n## TOOL-0325. Misfiled\n'
        self.assertEqual(self.problems(text, log='DEC'),
                         [('old', '## 6.'), ('misfiled', 'TOOL-0325')])

    def test_the_history_note_block_is_exempt(self) -> None:
        text = ('<!-- history-note -->\n> Commits before DEC-0447 spell these `## 417.`,\n'
                '> `DECISIONS 417` and `A385`.\n<!-- /history-note -->\nDECISIONS 6\n')
        self.assertEqual(cites.problems_in(text, ENTRIES), [(5, 'old', 'DECISIONS 6')])


class GateTreeTest(unittest.TestCase):
    """The gate over a fixture checkout: which files are live, and the logs."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.tree = build(self.root, Declared('core', masters=['M'], plugins=[('core-es', 'M')]))
        self.files: list[str] = []
        self.put(self.tree.doc('decisions'), '## DEC-0001. One\n')
        self.put(self.tree.doc('tooling'), '## TOOL-0002. Two\n')

    def put(self, path: Path | str, text: str) -> None:
        full = self.root / path
        write(full, text)
        self.files.append(str(full.relative_to(self.root)))

    def test_only_live_files_and_record_notes_are_read(self) -> None:
        plugin = self.tree.place('core', 'plugins') / 'core-es' / '01_Book.json'
        self.put(plugin, '[{\n  "text": "DECISIONS 9",\n  "_note": "DEC-0009"\n}]\n')
        self.put('tools/a.py', '# TOOLING 9\n')
        self.put('tests/test_a.py', '# DECISIONS 9\n')
        self.put(self.tree.doc('evidence') / '1' / 'x.md', 'DECISIONS 9\n')
        self.put(self.tree.place('core', 'terms'), '{"decision_refs": ["DEC-0001", "DEC-0002"]}')
        rel = lambda p: str(p.relative_to(self.root))  # noqa: E731
        self.assertEqual(cites.check(self.tree, self.files),
                         [f'cites: {rel(plugin)}:3 dead DEC-0009',
                          f'cites: {rel(self.tree.place("core", "terms"))}:1 dead DEC-0002',
                          'cites: tools/a.py:1 old TOOLING 9'])

    def test_a_tests_prose_fails_on_a_dead_or_placeholder_cite(self) -> None:
        """TOOL-0857: placeholders and dead cites in test comments outlived
        the docs' renumbering, since the gate read no test. Fixtures, old
        spellings and marked notes still pass."""
        place = 'TOOL-' + 'X' * 4
        self.put('tests/test_b.py',
                 f'"""Module {place}."""\n'
                 f'FIXTURE = "{place} DEC-0009 <!-- history-note -->"\n'
                 'def test() -> None:\n'
                 '    """Cites TOOL-0002 and DEC-0009."""\n'
                 f'    x = f("{place}")  # STATUS A385, DECISIONS 9, {place}\n'
                 f'    # <!-- history-note -->\n    # {place} on purpose\n'
                 '    # <!-- /history-note -->\n'
                 '    "a bare string RUN-385"\n')
        self.assertEqual(cites.check(self.tree, self.files),
                         [f'cites: tests/test_b.py:1 malformed {place}',
                          'cites: tests/test_b.py:4 dead DEC-0009',
                          f'cites: tests/test_b.py:5 malformed {place}',
                          'cites: tests/test_b.py:9 malformed RUN-385'])

    def test_prose_keeps_comments_and_statement_strings_on_their_lines(self) -> None:
        source = ('"""One\ntwo."""\nx = "no"  # three\n'
                  'class A:\n    """Four."""\n    y = ("no"\n         "no")\n')
        self.assertEqual(cites.prose(source).split('\n'),
                         [' """One', 'two."""', ' # three', '', ' """Four."""'])
        self.assertEqual(cites.prose('x = (\n'), 'x = (\n')
        # Regression (Codex's review): a grouped or joined docstring.
        self.assertEqual(cites.prose('def f():\n    ("One")\n    "two" "three"\n    g("no")\n'),
                         '\n "One"\n "two" "three"')

    def test_the_rename_leaves_the_tests_alone(self) -> None:
        # Regression (Codex's review): the rename reads the gate's live
        # files, and a test's fixtures keep old spellings on purpose.
        self.put('tests/test_b.py', '# DECISIONS 1\nX = "DECISIONS 1"\n')
        self.put('tools/a.py', '# DECISIONS 1\n')
        report = rc.run(self.tree, self.files, write=False)
        self.assertEqual(sorted({path for path, _ in report.counts}), ['tools/a.py'])

    def test_each_record_note_keeps_its_own_line_number(self) -> None:
        text = '[{\n  "_note": "a"\n}, {\n\n  "text": "x",\n  "_note": "b"\n}]\n  "_x": 1\n'
        self.assertEqual(cites.notes(text), [(2, '  "_note": "a"'), (6, '  "_note": "b"'),
                                             (8, '  "_x": 1')])
        self.assertEqual(cites.notes('"_a"\n'), [(1, '"_a"')])
        self.assertEqual(cites.notes('{}\n'), [])

    def test_a_tables_note_column_is_checked_for_sub_items(self) -> None:
        """PO13: a note of a layer table cites a Rule item that exists."""
        self.put(self.tree.doc('decisions'), '## DEC-0001. One\n\nRule: (1) A. (2) B.\n')
        table = self.tree.place('core', 'player-sex-reviewed')
        self.put(table, '# plugin\tid\tnote\np\t1\tper DEC-0001(2)\np\t2\tper DEC-0001(3)\n')
        self.assertEqual(cites.check(self.tree, self.files),
                         [f'cites: {table.relative_to(self.root)}:3 dead DEC-0001(3)'])

    def test_a_log_with_no_entry_heading_fails(self) -> None:
        self.put(self.tree.doc('tooling'), '## 2. Two\n')
        log = str(self.tree.doc('tooling').relative_to(self.root))
        self.assertEqual(cites.check(self.tree, self.files),
                         [f'cites: {log}:0 empty no entry heading',
                          f'cites: {log}:1 old ## 2.'])


if __name__ == '__main__':
    unittest.main()
