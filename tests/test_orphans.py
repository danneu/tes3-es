"""The orphan check (tools/checks/orphans.py, plan/261022-1259/I5).

Fixture trees only: each test writes its files where tools/layout.py places
them and hands the check the tracked list, so no git repository is needed.
"""
from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from fixture_layers import Declared, build, write
from tools.checks import orphans, runner

OPEN = '# Plan\n\n## Commit progress\n\n- [x] C1.\n- [ ] C2.\n'
CLOSED = '# Plan\n\n## Commit progress\n\n- [x] C1.\n- [x] C2.\n'


class OrphansTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.tree = build(self.root, Declared('core', masters=['M'], plugins=[('core-es', 'M')]))
        self.files: list[str] = []
        self.put('README.md', '')

    def put(self, name: str, text: str = '') -> str:
        write(self.root / name, text)
        self.files.append(name)
        return name

    def orphans(self) -> list[str]:
        found = orphans.check(self.tree, self.files)
        return [f for name in orphans.FOLDERS for f in found[name]]

    def test_a_cited_file_is_kept_and_an_uncited_one_is_an_orphan(self) -> None:
        self.put('docs/evidence/12/notes.md')
        self.put('docs/evidence/13/notes.md')
        self.put('docs/ROADMAP.md', 'See [the notes](evidence/12/notes.md#top).\n')
        self.assertEqual(self.orphans(), ['docs/evidence/13/notes.md'])

    def test_a_folder_cite_keeps_the_files_under_it_but_a_root_keeps_nothing(self) -> None:
        self.put('docs/evidence/A256/a.json')
        self.put('docs/evidence/A256/deep/b.md')
        self.put('docs/evidence/A257/c.md')
        self.put('README.md', 'Evidence goes in `docs/evidence/`; this run is in '
                              '`docs/evidence/A256/`, see also `docs/` and `docs/evidence/<n>/`.\n')
        self.assertEqual(self.orphans(), ['docs/evidence/A257/c.md'])

    def test_code_and_record_notes_cite_too(self) -> None:
        self.put('docs/evidence/1/a.md')
        self.put('docs/evidence/2/b.md')
        self.put('docs/evidence/3/c.md')
        self.put('tools/tool.py', '# Measured in docs/evidence/1/a.md.\n')
        plugin = self.tree.place('core', 'plugins').relative_to(self.root).as_posix()
        self.put(f'{plugin}/core-es/01_Book.json',
                 '[{\n  "_note": "see docs/evidence/2/b.md",\n  "text": "docs/evidence/3/c.md"\n}]\n')
        self.assertEqual(self.orphans(), ['docs/evidence/3/c.md'])

    def test_an_open_plan_is_kept_and_keeps_what_it_cites(self) -> None:
        self.put('docs/plans/261022-1259-open.md', OPEN + '\nBrief: docs/briefs/b.md\n')
        self.put('docs/briefs/b.md')
        self.assertEqual(self.orphans(), [])

    def test_a_closed_plan_is_kept_only_when_cited_and_keeps_nothing(self) -> None:
        self.put('docs/plans/261020-0900-done.md', CLOSED + '\nBrief: docs/briefs/b.md\n')
        self.put('docs/plans/impl/261021-0800-cited.md', CLOSED)
        self.put('docs/plans/20261015-design.md', '# A design with no checklist\n')
        self.put('docs/briefs/b.md')
        self.put('tools/tool.py', '# The layout of plan/261021-0800/D3.\n')
        self.assertEqual(self.orphans(), ['docs/briefs/b.md', 'docs/plans/20261015-design.md',
                                          'docs/plans/261020-0900-done.md'])

    def test_an_uncited_brief_is_an_orphan_and_keeps_nothing(self) -> None:
        self.put('docs/briefs/20260904-base.md')
        self.put('docs/briefs/20260904-addendum.md', 'Extends [the base](20260904-base.md).\n')
        self.put('docs/briefs/20261022-current.md', 'Read [the base](20260904-base.md).\n')
        self.assertEqual(self.orphans(), ['docs/briefs/20260904-addendum.md',
                                          'docs/briefs/20260904-base.md',
                                          'docs/briefs/20261022-current.md'])
        self.put('STATUS.md', 'just run prepare x --brief docs/briefs/20261022-current.md\n')
        self.assertEqual(self.orphans(), ['docs/briefs/20260904-addendum.md'])

    def test_a_single_orphan_fails_the_gate(self) -> None:
        none: dict[str, list[str]] = {'evidence': [], 'briefs': [], 'plans': []}
        self.assertEqual(runner.metrics('orphans', orphans.summary(none) + '\n', ''),
                         ({'evidence': 0, 'briefs': 0, 'plans': 0}, True))
        one = dict(none, briefs=['docs/briefs/x.md'])
        out = 'orphans: docs/briefs/x.md\n' + orphans.summary(one) + '\n'
        self.assertEqual(runner.metrics('orphans', out, ''),
                         ({'evidence': 0, 'briefs': 1, 'plans': 0}, False))


if __name__ == '__main__':
    unittest.main()
