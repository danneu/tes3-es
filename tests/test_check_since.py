"""Comparing a check run's counts and findings with HEAD's receipt
(tools/checks/since.py)."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from typing import Any

from tools.checks import since

JsonObject = dict[str, Any]


def lint_finding(record: str, status: str = 'divergence') -> JsonObject:
    return {'status': status, 'term': 'Bracer', 'expected': 'Brazal',
            'row': {'type': 'Armor', 'id': record, 'field': 'name'}}


class SinceTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def receipt(self, name: str, tree: str | None, rows: list[JsonObject],
                mtime: float) -> Path:
        folder = self.root / 'checks' / name
        folder.mkdir(parents=True)
        path = folder / 'receipt.json'
        # As runner.py#save writes it: indent 2, the basis before the tree.
        path.write_text(json.dumps({'version': 1, 'basis': {'tools/tree/x.py': 'a'},
                                    'tree': tree, 'checks': rows}, indent=2) + '\n')
        os.utime(path, (mtime, mtime))
        return folder

    def test_the_baseline_is_the_newest_receipt_of_the_nearest_commit(self) -> None:
        rows = [{'name': 'lint', 'metrics': {'name_issues': 1}}]
        self.receipt('old-head', 'aaa', rows, 100)
        self.receipt('new-head', 'aaa', rows, 200)
        self.receipt('parent', 'bbb', rows, 300)
        self.receipt('dirty', 'ccc', rows, 400)
        self.receipt('interrupted', None, rows, 500)
        found = since.find(self.root / 'checks', {'aaa': 0, 'bbb': 1})
        assert found is not None
        self.assertEqual((found.folder.name, found.label), ('new-head', 'HEAD'))
        self.assertEqual(found.rows['lint']['metrics'], {'name_issues': 1})
        found = since.find(self.root / 'checks', {'bbb': 1, 'ddd': 0})
        assert found is not None
        self.assertEqual((found.folder.name, found.label), ('parent', 'HEAD~1'))
        self.assertIsNone(since.find(self.root / 'checks', {'ddd': 0}))
        self.assertIsNone(since.find(self.root / 'missing', {'aaa': 0}))

    def test_head_trees_walk_first_parents_and_are_empty_outside_git(self) -> None:
        self.assertEqual(since.head_trees(self.root), {})
        env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
        env.update(GIT_AUTHOR_NAME='t', GIT_AUTHOR_EMAIL='t@t', GIT_COMMITTER_NAME='t',
                   GIT_COMMITTER_EMAIL='t@t')

        def git(*args: str) -> str:
            return subprocess.run(['git', *args], cwd=self.root, env=env, check=True,
                                  stdout=subprocess.PIPE, text=True).stdout.strip()
        git('init', '-q')
        (self.root / 'a').write_text('1')
        git('add', 'a')
        git('commit', '-qm', 'one')
        first = git('rev-parse', 'HEAD^{tree}')
        (self.root / 'a').write_text('2')
        git('commit', '-qam', 'two')
        self.assertEqual(since.head_trees(self.root),
                         {git('rev-parse', 'HEAD^{tree}'): 0, first: 1})

    def test_annotate_marks_each_changed_count(self) -> None:
        before = {'metrics': {'name_issues': 44, 'stale': 0}}
        self.assertEqual(since.annotate({'name_issues': 48, 'stale': 0, 'absent': 0},
                                        before, 'HEAD'),
                         "{'name_issues': 48 (+4 since HEAD), 'stale': 0, 'absent': 0}")
        now = {'name_issues': 48}
        self.assertEqual(since.annotate(now, None, 'HEAD'), str(now))
        self.assertEqual(since.annotate(now, {'error': 'x'}, 'HEAD'), str(now))

    def test_lint_findings_are_keyed_by_record_field_and_term(self) -> None:
        report = json.dumps({'findings': [lint_finding('A_01'),
                                          lint_finding('B_01', 'allowed')]})
        exact, lines = since.keys('tamriel-data:lint', report, 'check: 1 divergences\n')
        self.assertEqual(exact, ['Armor:A_01 name: Bracer -> Brazal (divergence)'])
        self.assertEqual(lines, ['check: 1 divergences'])

    def test_a_json_report_s_lists_are_its_findings(self) -> None:
        exact, lines = since.keys('digest', json.dumps(
            {'missing': 1, 'missing_entries': ['TOOL-0001'], 'unknown_cites': [{'a': 1}]}), '')
        self.assertEqual(exact, ['missing_entries: TOOL-0001', 'unknown_cites: {"a": 1}'])
        self.assertEqual(lines, [])

    def test_a_changed_summary_is_no_finding_but_a_changed_id_is(self) -> None:
        before = ['typography: 1 problems, 0 stale (0 kept)',
                  'typography: case DialogueInfo:111111111111 text: x',
                  'linkmap: undeclared 222222222222222 santos',
                  'same']
        now = ['typography: 2 problems, 0 stale (0 kept)',
               'typography: case DialogueInfo:333333333333 text: x',
               'linkmap: undeclared 444444444444444 santos',
               'same', 'same']
        added, removed = since.diff(before, now, counts=True)
        self.assertEqual(added, ['typography: case DialogueInfo:333333333333 text: x',
                                 'linkmap: undeclared 444444444444444 santos', 'same'])
        self.assertEqual(removed, ['typography: case DialogueInfo:111111111111 text: x',
                                   'linkmap: undeclared 222222222222222 santos'])
        # Keys of a report never pair off: two records of one term differ
        # only in their ids.
        self.assertEqual(since.diff(['Armor:A_1 name'], ['Armor:A_2 name']),
                         (['Armor:A_2 name'], ['Armor:A_1 name']))

    def test_changes_name_new_and_fixed_findings_up_to_a_cap(self) -> None:
        def write(folder: Path, records: list[str]) -> JsonObject:
            folder.mkdir(parents=True, exist_ok=True)
            report = json.dumps({'findings': [lint_finding(r) for r in records]})
            (folder / 'lint.stdout.log').write_text(report)
            (folder / 'lint.stderr.log').write_text(f'check: {len(records)} divergences\n')
            return {'name': 'lint', 'metrics': {'name_issues': len(records)},
                    'logs': {'lint.stdout.log': report}}
        old = [f'OLD_{n}' for n in range(3)]
        new = ['OLD_0'] + [f'NEW_{n}' for n in range(since.SHOWN + 2)]
        before = write(self.root / 'base', old)
        row = write(self.root / 'now', new)
        baseline = since.Baseline(self.root / 'base', 'HEAD~2', {'lint': before})
        lines = since.changes('lint', self.root / 'now', row, baseline)
        self.assertEqual(lines[0], f'  new since HEAD~2 ({since.SHOWN + 2}):')
        self.assertEqual(lines[1], '    Armor:NEW_0 name: Bracer -> Brazal (divergence)')
        self.assertEqual(lines[since.SHOWN + 1], '    ... and 2 more')
        self.assertEqual(lines[since.SHOWN + 2:], [
            '  fixed since HEAD~2 (2):',
            '    Armor:OLD_1 name: Bracer -> Brazal (divergence)',
            '    Armor:OLD_2 name: Bracer -> Brazal (divergence)'])
        # Identical logs are not read again.
        self.assertEqual(since.changes('lint', self.root / 'missing', before, baseline), [])
        # A check with no counts, or none parsed, shows no findings.
        self.assertEqual(since.changes('lint', self.root / 'now', {**row, 'metrics': {}},
                                       baseline), [])


if __name__ == '__main__':
    unittest.main()
