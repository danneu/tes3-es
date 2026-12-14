"""Spell runs only when the shell already is the pinned one, and never enters `nix develop` to run."""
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

class SpellEnvTest(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.tree = build(self.root, Declared('core', masters=['M'], plugins=[('core', 'M')]))
        write(self.root / 'flake.nix', '{ }\n')
        write(self.root / 'flake.lock', '{}\n')
        self.hunspell = write(self.root / 'store' / 'hunspell', '')
        self.dict = str(self.root / 'store' / 'dict')
        Path(self.dict).mkdir()
        self.shell = {'hunspell': str(self.hunspell), 'dicpath': self.dict}
        self.calls: list[list[str]] = []

    def fake_run(self, command: list[str], **_kwargs: Any) -> subprocess.CompletedProcess[str]:
        self.calls.append(command)
        out = f"{self.shell['hunspell']}\n{self.shell['dicpath']}"
        return subprocess.CompletedProcess(command, 0, stdout=out)

    def run_spell(self, hunspell: Path, dicpath: str, code: int = 0) -> str:
        """spell_env's stderr, run with the shell's own values."""
        err = io.StringIO()
        with layout.override(self.tree), \
                patch.object(spell_env.subprocess, 'run', self.fake_run), \
                patch.object(spell_env.shutil, 'which', lambda _name: str(hunspell)), \
                patch.dict(spell_env.os.environ, {'DICPATH': dicpath}), \
                patch.object(zygote, 'recipes', lambda _root: (None, {})), \
                contextlib.redirect_stderr(err):
            self.assertEqual(spell_env.main(['spell_env', 'core']), code)
        return err.getvalue()

    def probes(self) -> int:
        return len([c for c in self.calls if c[:2] == ['nix', 'develop']])

    def test_the_pinned_shell_runs_spell_directly_and_probes_once(self) -> None:
        self.run_spell(self.hunspell, self.dict)
        self.run_spell(self.hunspell, self.dict)
        self.assertEqual(self.calls[-1], ['just', 'spell', 'core'])
        self.assertEqual(self.probes(), 1)
        # The layer's own copy, replaced whole: no other layer's spell
        # writes the file this one reads (TOOL-0853).
        folder = self.tree.tmp('core')
        self.assertEqual(sorted(p.name for p in folder.iterdir()), ['spell-shell.json'])

    def test_another_hunspell_or_dictionary_path_fails_without_nix_develop(self) -> None:
        other = write(self.root / 'other' / 'hunspell', '')
        self.assertIn('enter `nix develop`', self.run_spell(other, self.dict, 1))
        self.run_spell(self.hunspell, self.dict + ':/usr/share/hunspell', 1)
        self.assertEqual(self.probes(), 1)
        self.assertNotIn(['just', 'spell', 'core'], self.calls)

    def test_a_collected_store_path_fails(self) -> None:
        # Garbage collection deleted the pinned dictionary the shell still names.
        Path(self.dict).rmdir()
        self.assertIn('no longer exist', self.run_spell(self.hunspell, self.dict, 1))
        self.assertNotIn(['just', 'spell', 'core'], self.calls)

    def test_a_changed_flake_probes_the_shell_again(self) -> None:
        self.run_spell(self.hunspell, self.dict)
        new = str(self.root / 'store' / 'dict2')
        Path(new).mkdir()
        self.shell = {'hunspell': str(self.hunspell), 'dicpath': new}
        write(self.root / 'flake.lock', '{"changed": true}\n')
        self.run_spell(self.hunspell, new)
        self.assertEqual(self.probes(), 2)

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
                patch.dict(spell_env.os.environ, {'DICPATH': self.dict}), \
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
