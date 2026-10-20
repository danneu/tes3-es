"""The pre-commit hook runs the check set for a staged path with accents."""

from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from tools.repo import ROOT

HOOK = ROOT / '.githooks' / 'pre-commit'
MARKER = 'stub checks ran'


def clean_env() -> dict[str, str]:
    """The environment without GIT_* (a hook runs with GIT_INDEX_FILE and
    GIT_DIR set, which would point the throwaway repo's git at this one)
    and without SKIP_CHECKS. The user's global and system git config are
    kept out too: a global core.quotePath=false would hide the fault the
    test guards, and commit.gpgsign would stop the throwaway commits."""
    env = {k: v for k, v in os.environ.items()
           if not k.startswith('GIT_') and k != 'SKIP_CHECKS'}
    env['GIT_CONFIG_GLOBAL'] = os.devnull
    env['GIT_CONFIG_NOSYSTEM'] = '1'
    return env


def git(repo: Path, *args: str) -> None:
    subprocess.run(['git', *args], cwd=repo, env=clean_env(), check=True,
                   capture_output=True)


class PreCommitHook(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        git(self.repo, 'init', '-q')
        git(self.repo, 'config', 'user.email', 'test@example.invalid')
        git(self.repo, 'config', 'user.name', 'test')
        # The hook runs `python3 -m tools.checks.runner --staged` at the root.
        stub = self.repo / 'tools' / 'checks' / 'runner.py'
        stub.parent.mkdir(parents=True)
        for package in ('tools', 'tools/checks'):
            (self.repo / package / '__init__.py').write_text('', encoding='utf-8')
        stub.write_text(f'print("{MARKER}")\n', encoding='utf-8')
        (self.repo / 'README.md').write_text('x\n', encoding='utf-8')
        git(self.repo, 'add', 'README.md')
        git(self.repo, 'commit', '-q', '--no-verify', '-m', 'init')
        shutil.copy(HOOK, self.repo / 'pre-commit')

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def run_hook(self) -> str:
        done = subprocess.run(['sh', str(self.repo / 'pre-commit')],
                              cwd=self.repo, env=clean_env(), check=True,
                              capture_output=True, text=True)
        return done.stdout

    def stage(self, rel: str) -> None:
        path = self.repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('[]\n', encoding='utf-8')
        git(self.repo, 'add', rel)

    def test_accented_src_path_runs_the_checks(self) -> None:
        # git quotes this path by default (core.quotePath), which hid it
        # from the hook's "^src/" filter in commit ae7abea6.
        self.stage('src/Espanol - Tribunal/22_Dialogue/'
                   '0700_extraños_mecanismos.json')
        out = self.run_hook()
        self.assertIn(MARKER, out)
        self.assertNotIn('skipping the check set', out)

    def test_accented_docs_path_skips_the_checks(self) -> None:
        self.stage('scratch/notas-extraños.md')
        out = self.run_hook()
        self.assertIn('skipping the check set', out)
        self.assertNotIn(MARKER, out)


    def test_the_link_manifest_runs_the_checks_and_its_readme_does_not(self) -> None:
        self.stage('linkmap/links.tsv')
        self.assertIn(MARKER, self.run_hook())
        git(self.repo, 'reset', '-q')
        (self.repo / 'linkmap' / 'links.tsv').unlink()
        self.stage('linkmap/README.md')
        self.assertIn('skipping the check set', self.run_hook())

    def test_a_root_exception_file_runs_the_checks(self) -> None:
        # A root *.tsv is an exception file a check reads (dupes, coverage,
        # twins) or the ratchet, so a commit that stages only one of them
        # must reach the check set.
        for name in ('dupes-keep.tsv', 'ratchet.tsv'):
            self.stage(name)
            self.assertIn(MARKER, self.run_hook())
            git(self.repo, 'reset', '-q')


if __name__ == '__main__':
    unittest.main()
