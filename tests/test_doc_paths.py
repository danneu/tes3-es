"""The doc-path gate (tools/checks/doc_paths.py, plan/261020-0900/I5, PO4).

Fixture trees only: each test writes its docs where tools/layout.py places
them and hands the gate the tracked list, so no git repository is needed.
"""
from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from fixture_layers import Declared, build, write
from tools import layout
from tools.checks import doc_paths


class DocPathsTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.tree = build(self.root, Declared('core', masters=['M'], plugins=[('core-es', 'M')]))
        self.files: list[str] = ['tools/tool.py', 'docs/guide.md', 'README.md',
                                 self.rel(self.tree.place('core', 'links'))]
        for name in list(self.files):
            write(self.root / name, '')
        # The paths the fixture's history once tracked (`once_tracked`).
        self.history: set[str] = set()
        self.asked: list[list[str]] = []

    def rel(self, path: Path) -> str:
        return path.relative_to(self.root).as_posix()

    def doc(self, path: Path | str, text: str) -> None:
        name = path if isinstance(path, str) else self.rel(path)
        write(self.root / name, text)
        self.files.append(name)

    def problems(self) -> list[str]:
        def history(paths: list[str]) -> set[str]:
            self.asked.append(paths)
            return self.history & set(paths)
        return doc_paths.check(self.tree, doc_paths.Index(self.files), history)

    def test_a_live_doc_citing_an_untracked_file_fails(self) -> None:
        self.doc('README.md', 'See `tools/tool.py` and `tools/gone.py`.\n')
        self.assertEqual(self.problems(), ['doc-paths: README.md:1 tools/gone.py'])

    def test_a_retired_root_is_checked_and_its_bare_word_passes(self) -> None:
        self.doc('README.md', 'Drafts go in `scratch/`.\nOld: scratch/x.md and src/a/b.json.\n')
        self.assertEqual(self.problems(), ['doc-paths: README.md:2 scratch/x.md',
                                           'doc-paths: README.md:2 src/a/b.json'])

    def test_output_roots_and_engine_sources_are_not_claims(self) -> None:
        self.doc('README.md', 'Writes `tmp/core/aligned.tsv`, out/core/x.esp; see '
                              'components/vfs/registerarchives.cpp and [it](references/openmw/x).\n')
        self.assertEqual(self.problems(), [])

    def test_placeholders_and_anchors_match_tracked_paths(self) -> None:
        links = self.rel(self.tree.place('core', 'links'))
        pattern = links.replace('/core/', '/<id>/')
        self.doc('README.md', f'`{pattern}`, `{links}#rows`, `tools/tool.py:12`.\n')
        self.assertEqual(self.problems(), [])

    def test_a_code_span_with_spaces_is_one_claim(self) -> None:
        self.doc('tools/Mi plugin/01_Npc.json', '')
        self.doc('README.md', '`tools/Mi plugin/01_Npc.json` and `tools/Mi plugin/02_Gone.json`\n')
        self.assertEqual(self.problems(), ['doc-paths: README.md:1 tools/Mi'])

    def test_a_code_span_naming_a_folder_that_ends_in_a_parenthesis_passes(self) -> None:
        self.doc('tools/Mi plugin (es)/01_Npc.json', '')
        self.doc('README.md', '`tools/Mi plugin (es)` and `tools/Mi plugin (es)/` and '
                              '`tools/Mi plugin (es)/01_Npc.json`.\n')
        self.assertEqual(self.problems(), [])

    def test_a_markdown_link_resolves_from_its_docs_folder(self) -> None:
        self.doc('docs/a.md', '[ok](guide.md) and [bad](tools/tool.py) and [up](../README.md)\n')
        self.assertEqual(self.problems(), ['doc-paths: docs/a.md:1 tools/tool.py'])

    def test_log_entries_up_to_the_cutover_keep_their_paths(self) -> None:
        cutover = doc_paths.CUTOVER
        self.doc(self.tree.doc('tooling'),
                 f'# Tooling\n\n## TOOL-{cutover:04d}. The move\n\nWas `scripts/old.py`.\n\n'
                 f'## TOOL-{cutover + 1:04d}. Later\n\nNow `scripts/old.py`.\n')
        log = self.rel(self.tree.doc('tooling'))
        self.assertEqual(self.problems(), [f'doc-paths: {log}:9 scripts/old.py'])

    def test_a_log_entry_may_cite_a_file_the_history_once_tracked(self) -> None:
        # RUN-A389 deleted two tables that live TOOLING entries name.
        self.history = {'tools/deleted.tsv'}
        cutover = doc_paths.CUTOVER
        self.doc(self.tree.doc('tooling'), f'# Tooling\n\n## TOOL-{cutover + 1:04d}. Later\n\n'
                                           'Reads `tools/deleted.tsv` and `tools/never.tsv`.\n')
        self.doc('README.md', 'Reads `tools/deleted.tsv`.\n')
        log = self.rel(self.tree.doc('tooling'))
        self.assertEqual(self.problems(), ['doc-paths: README.md:1 tools/deleted.tsv',
                                           f'doc-paths: {log}:5 tools/never.tsv'])
        self.assertEqual(self.asked, [['tools/deleted.tsv', 'tools/never.tsv']])

    def test_the_history_is_not_asked_without_a_log_miss(self) -> None:
        self.doc('README.md', 'See `tools/gone.py`.\n')
        self.problems()
        self.assertEqual(self.asked, [])

    def test_frozen_folders_are_not_read(self) -> None:
        self.doc(self.tree.doc('evidence') / '12' / 'notes.md', 'scratch/x.md\n')
        self.doc(self.tree.doc('run-log-archive'), 'scratch/x.md\n')
        self.doc(self.tree.place('core', 'term-ledger') / 'report.md', 'scratch/x.md\n')
        self.assertEqual(self.problems(), [])

    def test_a_finished_plan_is_history_and_an_open_box_makes_it_live(self) -> None:
        plan = self.tree.doc('plans') / 'impl' / 'p.md'
        done = '# Plan\n\nMoves `src/x.json`.\n\n## Commit progress\n\n- [x] C1.\n- [x] C2.\n'
        self.doc(plan, done)
        self.assertEqual(self.problems(), [])
        write(plan, done + '- [ ] C3.\n')
        self.assertEqual(self.problems(), [f'doc-paths: {self.rel(plan)}:3 src/x.json'])
        write(plan, '# Plan\n\nMoves `src/x.json`.\n')
        self.assertEqual(len(self.problems()), 1, 'a plan with no checklist is live')

    def test_the_real_tree_reports_nothing(self) -> None:
        real = layout.checkout()
        self.assertEqual(doc_paths.check(real, doc_paths.Index(doc_paths.tracked(str(real.root)))), [])


if __name__ == '__main__':
    unittest.main()
