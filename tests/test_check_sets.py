"""`just precommit` checks each set outside the bundle unless the working
tree changes only prose docs (tools/checks/sets.py, TOOL-0887)."""

import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest import mock

from fixture_layers import Declared, build, write

from tools import layout
from tools.checks import sets
from tools.checks.runner import without_git_env


class HeadsTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.tree = build(Path(temp.name), Declared('core'),
                          Declared('pfp', 'core', mod='P.esp'),
                          Declared('td', 'core', mod='T.esm', bundle=False),
                          Declared('tr', 'td', mod='R.esm'))

    def test_only_the_heads_outside_the_bundle(self) -> None:
        self.assertEqual(sets.outside_heads(self.tree), ['td'])

    def test_prose_alone_checks_no_other_set(self) -> None:
        self.assertEqual(sets.heads_to_check(self.tree, []), [])
        self.assertEqual(sets.heads_to_check(self.tree, ['docs/TOOLING.md', 'STATUS.md']), [])

    def test_any_other_input_checks_every_other_set(self) -> None:
        layers = layout.LAYERS_DIR
        for path in (f'{layers}/core/terms/x.tsv', f'{layers}/pfp/layer.toml',
                     f'{layers}/td/DEVIATIONS.md', 'tools/x.py', 'tests/t.py', 'justfile'):
            with self.subTest(path=path):
                self.assertEqual(sets.heads_to_check(self.tree, ['docs/a.md', path]), ['td'])


class ChangedTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        env = mock.patch.dict(os.environ, {'GIT_CONFIG_GLOBAL': os.devnull,
                                           'GIT_CONFIG_NOSYSTEM': '1'})
        env.start()
        self.addCleanup(env.stop)
        write(self.root / layout.LAYERS_DIR / 'a.txt', 'one\n')
        write(self.root / 'docs' / 'b.md', 'one\n')
        self.git('init', '--quiet')
        self.git('add', '.')
        self.git('-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '--quiet', '-m', 'base')

    def git(self, *args: str) -> None:
        subprocess.run(['git', *args], cwd=self.root, env=without_git_env(),
                       capture_output=True, check=True)

    def test_staged_unstaged_and_untracked_inputs(self) -> None:
        self.assertEqual(sets.changed(self.root), [])
        write(self.root / 'docs' / 'b.md', 'two\n')
        self.git('add', 'docs/b.md')
        write(self.root / layout.LAYERS_DIR / 'a.txt', 'two\n')
        write(self.root / 'tools' / 'new.py', '')
        write(self.root / 'junk.txt', 'not an input\n')
        self.assertEqual(sorted(sets.changed(self.root)),
                         ['docs/b.md', f'{layout.LAYERS_DIR}/a.txt', 'tools/new.py'])


if __name__ == '__main__':
    unittest.main()
