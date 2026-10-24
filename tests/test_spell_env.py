"""Spell runs outside `nix develop` only when the shell already is the pinned one."""
import contextlib
import io
from pathlib import Path
import subprocess
import tempfile
import unittest
from typing import Any
from unittest.mock import patch

from fixture_layers import Declared, build, write
from tools import layout
from tools.checks import spell_env, zygote

DICT = '/nix/store/aaa-hunspell-dict-es-es/share/hunspell'


class SpellEnvTest(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.tree = build(self.root, Declared('core', masters=['M'], plugins=[('core', 'M')]))
        write(self.root / 'flake.nix', '{ }\n')
        write(self.root / 'flake.lock', '{}\n')
        self.hunspell = write(self.root / 'store' / 'hunspell', '')
        self.shell = {'hunspell': str(self.hunspell), 'dicpath': DICT}
        self.calls: list[list[str]] = []

    def fake_run(self, command: list[str], **_kwargs: Any) -> subprocess.CompletedProcess[str]:
        self.calls.append(command)
        out = f"{self.shell['hunspell']}\n{self.shell['dicpath']}"
        return subprocess.CompletedProcess(command, 0, stdout=out)

    def run_spell(self, hunspell: Path, dicpath: str) -> list[str]:
        """The command spell_env runs last, with the shell's own values."""
        with layout.override(self.tree), \
                patch.object(spell_env.subprocess, 'run', self.fake_run), \
                patch.object(spell_env.shutil, 'which', lambda _name: str(hunspell)), \
                patch.dict(spell_env.os.environ, {'DICPATH': dicpath}), \
                patch.object(zygote, 'recipes', lambda _root: (None, {})), \
                contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(spell_env.main(['spell_env', 'core']), 0)
        return self.calls[-1]

    def test_the_pinned_shell_runs_spell_directly_and_probes_once(self) -> None:
        self.assertEqual(self.run_spell(self.hunspell, DICT), ['just', 'spell', 'core'])
        self.assertEqual(self.run_spell(self.hunspell, DICT), ['just', 'spell', 'core'])
        probes = [c for c in self.calls if c[:2] == ['nix', 'develop']]
        self.assertEqual(len(probes), 1)

    def test_another_hunspell_or_dictionary_path_enters_the_dev_shell(self) -> None:
        other = write(self.root / 'other' / 'hunspell', '')
        nix = ['nix', 'develop', '-c', 'just', 'spell', 'core']
        self.assertEqual(self.run_spell(other, DICT), nix)
        self.assertEqual(self.run_spell(self.hunspell, DICT + ':/usr/share/hunspell'), nix)

    def test_a_changed_flake_probes_the_shell_again(self) -> None:
        self.run_spell(self.hunspell, DICT)
        self.shell = {'hunspell': str(self.hunspell), 'dicpath': '/nix/store/bbb/share/hunspell'}
        write(self.root / 'flake.lock', '{"changed": true}\n')
        self.assertEqual(self.run_spell(self.hunspell, DICT)[:2], ['nix', 'develop'])
        probes = [c for c in self.calls if c[:3] == ['nix', 'develop', '-c'] and 'sh' in c]
        self.assertEqual(len(probes), 2)

    def test_a_plain_recipe_runs_in_this_process(self) -> None:
        # A forked check keeps the loader's parse: no `just` subprocess.
        steps = zygote.Plan(('python3 -m tools.checks.spell x.tsv --layer "core"',), (), True)
        ran: list[zygote.Plan] = []

        def perform(plan: zygote.Plan) -> int:
            ran.append(plan)
            self.assertEqual(spell_env.os.environ.get('EXPORTED'), 'yes')
            return 3

        with layout.override(self.tree), \
                patch.object(spell_env.subprocess, 'run', self.fake_run), \
                patch.object(spell_env.shutil, 'which', lambda _name: str(self.hunspell)), \
                patch.dict(spell_env.os.environ, {'DICPATH': DICT}), \
                patch.object(spell_env.os, 'chdir', lambda _path: None), \
                patch.object(zygote, 'recipes', lambda _root: ({}, {'EXPORTED': 'yes'})), \
                patch.object(zygote, 'plan', lambda command, _root, _recipes:
                             steps if command == ['just', 'spell', 'core'] else None), \
                patch.object(zygote, 'perform', perform), \
                contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(spell_env.main(['spell_env', 'core']), 3)
        self.assertEqual(ran, [steps])
        self.assertNotIn(['just', 'spell', 'core'], self.calls)


if __name__ == '__main__':
    unittest.main()
