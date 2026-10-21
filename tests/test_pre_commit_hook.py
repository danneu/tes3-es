"""The pre-commit hook relays the check runner's decision and nothing else.

What a staged path selects is the runner's to decide (plan/261020-0900/I4;
tests/test_checks.py covers the classification, the accented path
included). Here the hook runs in a throwaway repository against a stub
runner: it calls the runner's staged mode from the top level and returns
its exit status.
"""

from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from tools.repo import ROOT

HOOK = ROOT / '.githooks' / 'pre-commit'


def clean_env(**extra: str) -> dict[str, str]:
    """The environment without GIT_* (a hook runs with GIT_INDEX_FILE and
    GIT_DIR set, which would point the throwaway repo's git at this one)
    and without SKIP_CHECKS; the user's global and system git config are
    kept out so commit.gpgsign cannot stop the throwaway commits."""
    env = {k: v for k, v in os.environ.items()
           if not k.startswith('GIT_') and k != 'SKIP_CHECKS'}
    env['GIT_CONFIG_GLOBAL'] = os.devnull
    env['GIT_CONFIG_NOSYSTEM'] = '1'
    env.update(extra)
    return env


def git(repo: Path, *args: str) -> None:
    subprocess.run(['git', *args], cwd=repo, env=clean_env(), check=True,
                   capture_output=True)


class PreCommitHook(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        git(self.repo, 'init', '-q')
        # The hook runs `python3 -m tools.checks.runner --staged` at the root:
        # the stub records its arguments and exits with STUB_EXIT.
        for package in ('tools', 'tools/checks'):
            (self.repo / package).mkdir(parents=True, exist_ok=True)
            (self.repo / package / '__init__.py').write_text('', encoding='utf-8')
        (self.repo / 'tools' / 'checks' / 'runner.py').write_text(
            'import os, sys\n'
            'print("runner", *sys.argv[1:])\n'
            'sys.exit(int(os.environ.get("STUB_EXIT", "0")))\n', encoding='utf-8')
        self.hook = self.repo / 'sub' / 'pre-commit'
        self.hook.parent.mkdir()
        shutil.copy(HOOK, self.hook)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def run_hook(self, **env: str) -> subprocess.CompletedProcess[str]:
        # Run from a subfolder: the hook must find the top level itself.
        return subprocess.run(['sh', str(self.hook)], cwd=self.hook.parent,
                              env=clean_env(**env), capture_output=True, text=True)

    def test_the_hook_relays_the_runners_staged_mode_and_its_status(self) -> None:
        done = self.run_hook()
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn('runner --staged', done.stdout)
        failed = self.run_hook(STUB_EXIT='1')
        self.assertEqual(failed.returncode, 1)

    def test_skip_checks_bypasses_the_runner(self) -> None:
        done = self.run_hook(SKIP_CHECKS='1')
        self.assertEqual(done.returncode, 0)
        self.assertIn('SKIP_CHECKS=1', done.stdout)
        self.assertNotIn('runner --staged', done.stdout)


class HookEnvironmentTests(unittest.TestCase):
    def test_tests_that_run_git_never_reach_the_hooks_repository(self) -> None:
        # Intent: the unit tests that run git in a throwaway repository
        # leave the repository a hook's GIT_DIR and GIT_INDEX_FILE name
        # untouched. Why: run inside a hook, test_run_loop's `git init` and
        # `git add` staged its fixture files in the real index and left
        # core.bare=true in the shared config. Scenario: those tests run
        # with both variables pointing at a sentinel repository.
        with tempfile.TemporaryDirectory() as temp:
            outer = Path(temp) / 'outer'
            git(outer.parent, 'init', '-q', str(outer))
            config = (outer / '.git' / 'config').read_bytes()
            env = clean_env(GIT_DIR=str(outer / '.git'),
                            GIT_INDEX_FILE=str(outer / '.git' / 'index'),
                            PYTHONPATH=str(ROOT))
            done = subprocess.run(
                [sys.executable, '-m', 'unittest',
                 'test_run_loop.RunLoopTests.test_prepare_writes_workflow_args_with_run_block',
                 'test_run_loop.RunLoopTests.test_prepare_refuses_an_untracked_brief',
                 'test_rename_topic.CaseOnlyTests.test_git_records_the_new_spelling'],
                cwd=ROOT / 'tests', env=env, capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual((outer / '.git' / 'config').read_bytes(), config)
            self.assertFalse((outer / '.git' / 'index').exists())


if __name__ == '__main__':
    unittest.main()
