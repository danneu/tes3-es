"""Reusing a check's result: every kind of input it read misses when it
changes (tools/checks/cache.py, tools/checks/trace.py)."""
import contextlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from typing import Any, TypeAlias
from unittest.mock import patch

from fixture_layers import Declared, build, write
from tools.checks import cache, runner
from tools.repo import ROOT

JsonObject: TypeAlias = dict[str, Any]

# A fake `typecheck`: imports `tools` (which starts the recorder), a module
# of the fixture, reads every plugin file it lists, a keep file, an
# optional keep file it only probes, and one environment variable.
CHECK = '''
import os, pathlib, sys
import tools
import fixturemod
for path in sorted(pathlib.Path(sys.argv[1]).glob("*.json")):
    path.read_text()
pathlib.Path("rules/check-keep.tsv").read_text()
optional = pathlib.Path("rules/optional-keep.tsv")
if optional.exists():
    optional.read_text()
os.environ.get("FIXTURE_SETTING")
pathlib.Path("tmp/report.tsv").write_text("report\\n")
print(f"typecheck: {fixturemod.COUNT} kind mismatches")
'''


class CacheTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.tree = build(self.root, Declared('core', masters=['M'], plugins=[('core', 'M')]))
        self.plugin = self.tree.plugin_dirs('core')[0]
        write(self.plugin / 'dialogue.json', '[]')
        write(self.root / 'rules' / 'check-keep.tsv', 'id\tnote\n')
        write(self.root / 'fixturemod.py', 'COUNT = 0\n')
        (self.root / 'tmp').mkdir(exist_ok=True)
        # The fixture is no git checkout: the tree is a constant, and there
        # is no outside input.
        for name, value in (('worktree_tree', 'tree'), ('fingerprint', {})):
            patcher = patch.object(runner, name, lambda *_a, v=value: v)
            patcher.start()
            self.addCleanup(patcher.stop)
        env = patch.dict(os.environ, {'PYTHONPATH': str(ROOT), 'FIXTURE_SETTING': 'a'})
        env.start()
        self.addCleanup(env.stop)
        self.runs = 0

    def commands(self, script: str = CHECK) -> dict[str, list[str]]:
        return {'typecheck': [sys.executable, '-c', script, str(self.plugin)]}

    def run_checks(self, reuse: bool = True, script: str = CHECK) -> JsonObject:
        self.runs += 1
        out = self.root / 'receipts' / f'run{self.runs}'
        with contextlib.redirect_stdout(io.StringIO()):
            return runner.execute(self.tree, 'core', out, self.commands(script), reuse=reuse)

    def row(self, receipt: JsonObject) -> JsonObject:
        return receipt['checks'][0]

    def assert_misses(self, change: Any, reason: str) -> None:
        """A first run saves an entry, a second reuses it; after `change`,
        the third runs the check again and says why."""
        first = self.run_checks()
        self.assertTrue(first['passed'])
        self.assertEqual(self.row(first)['stored'], True)
        second = self.row(self.run_checks())
        self.assertEqual((second['reused_from'], second['cache']), ('run1', 'hit'))
        change()
        third = self.row(self.run_checks())
        self.assertIsNone(third['reused_from'])
        self.assertIn(reason, third['cache'])
        self.assertEqual(third['stored'], True)

    def test_a_reused_row_names_the_run_that_executed_and_keeps_its_logs(self) -> None:
        self.run_checks()
        (self.root / 'tmp' / 'report.tsv').unlink()
        missed = self.row(self.run_checks())
        self.assertEqual(missed['cache'], 'output changed: tmp/report.tsv')
        third = self.run_checks()
        fourth = self.run_checks()
        self.assertEqual(self.row(third)['reused_from'], 'run2')
        self.assertEqual(self.row(fourth)['reused_from'], 'run2')
        self.assertNotIn('stored', self.row(fourth))
        self.assertEqual(self.row(fourth)['metrics'], {'kind_mismatches': 0})
        for kind in ('stdout', 'stderr'):
            name = f'typecheck.{kind}.log'
            self.assertEqual((self.root / 'receipts/run4' / name).read_bytes(),
                             (self.root / 'receipts/run2' / name).read_bytes())
        status = runner.inspect(self.tree, self.root / 'receipts/run4', self.commands())
        self.assertTrue(status['passed'])

    def test_a_changed_record_file_misses(self) -> None:
        self.assert_misses(lambda: write(self.plugin / 'dialogue.json', '[{}]'),
                           'file changed: ' + str((self.plugin / 'dialogue.json')
                                                  .relative_to(self.root)))

    def test_a_new_file_in_a_listed_directory_misses(self) -> None:
        self.assert_misses(lambda: write(self.plugin / 'new.json', '[]'),
                           'dir changed: ' + str(self.plugin.relative_to(self.root)))

    def test_a_changed_tool_module_misses(self) -> None:
        self.assert_misses(lambda: write(self.root / 'fixturemod.py', 'COUNT = 0  # x\n'),
                           'file changed: fixturemod.py')

    def test_a_changed_keep_file_misses(self) -> None:
        self.assert_misses(lambda: write(self.root / 'rules' / 'check-keep.tsv', 'x\ty\n'),
                           'file changed: rules/check-keep.tsv')

    def test_a_new_keep_file_the_check_only_probed_misses(self) -> None:
        self.assert_misses(lambda: write(self.root / 'rules' / 'optional-keep.tsv', 'x\n'),
                           'probe changed: rules/optional-keep.tsv')

    def test_an_environment_variable_the_check_read_misses(self) -> None:
        self.assert_misses(lambda: os.environ.update(FIXTURE_SETTING='b'),
                           'environment changed')

    def test_a_variable_on_the_fixed_list_misses_unread(self) -> None:
        self.assert_misses(lambda: os.environ.update(OPENMW_DATA='/elsewhere'),
                           'environment changed')

    def test_a_changed_command_or_fingerprint_misses(self) -> None:
        self.run_checks()
        with patch.object(runner, 'fingerprint', lambda *_a: {'python': 'other'}):
            self.assertEqual(self.row(self.run_checks())['cache'], 'outside inputs changed')

    def test_fresh_runs_execute_and_still_save(self) -> None:
        self.run_checks()
        fresh = self.row(self.run_checks(reuse=False))
        self.assertIsNone(fresh['reused_from'])
        self.assertNotIn('cache', fresh)
        self.assertEqual(fresh['stored'], True)
        self.assertEqual(self.row(self.run_checks())['reused_from'], 'run2')

    def test_a_failed_check_saves_nothing(self) -> None:
        failing = CHECK.replace('fixturemod.COUNT', '1')
        self.assertEqual(self.row(self.run_checks(script=failing)).get('stored'), None)
        self.assertFalse(cache.entry_path(runner.cache_dir(self.tree, 'core'),
                                          'typecheck').exists())

    def test_a_moving_tree_saves_nothing(self) -> None:
        trees = iter(['before', 'after'])
        with patch.object(runner, 'worktree_tree', lambda *_a: next(trees)):
            self.assertNotIn('stored', self.row(self.run_checks()))

    def test_an_untraced_check_saves_nothing(self) -> None:
        row = self.row(self.run_checks(script=CHECK.replace('import tools\n', '')
                                       .replace('import fixturemod', 'import fixturemod, os')))
        # `fixturemod` alone does not import tools, so nothing is recorded.
        self.assertEqual(row['stored'], 'no Python process was traced')

    def test_an_undeclared_program_saves_nothing(self) -> None:
        script = CHECK + 'import subprocess; subprocess.run(["true"])\n'
        self.assertEqual(self.row(self.run_checks(script=script))['stored'],
                         'started true, which has no declared inputs')

    def test_a_file_read_then_rewritten_saves_nothing(self) -> None:
        script = CHECK + ('p = pathlib.Path("rules/check-keep.tsv"); '
                          'p.write_text(p.read_text())\n')
        self.assertEqual(self.row(self.run_checks(script=script))['stored'],
                         'read and then rewrote rules/check-keep.tsv')

    def test_a_process_without_a_record_saves_nothing(self) -> None:
        script = CHECK + 'sys.stdout.flush(); os._exit(0)\n'
        self.assertEqual(self.row(self.run_checks(script=script))['stored'],
                         'a traced process left no record')

    def test_a_check_reading_what_another_writes_saves_nothing(self) -> None:
        reader = ('import tools\n'
                  'try:\n    open("tmp/report.tsv").read()\nexcept OSError:\n    pass\n'
                  'print("spell: 0 unknown words, 0 occurrences, 0 accent-only -> x")\n')
        commands = {**self.commands(), 'spell': [sys.executable, '-c', reader]}
        with contextlib.redirect_stdout(io.StringIO()):
            receipt = runner.execute(self.tree, 'core', self.root / 'receipts' / 'both',
                                     commands, reuse=True)
        rows = {row['name']: row for row in receipt['checks']}
        self.assertEqual(rows['typecheck']['stored'], True)
        # Refused as a file another check writes, or as one that changed
        # while it ran, whichever the timing shows.
        self.assertIsInstance(rows['spell']['stored'], str)
        self.assertIn('tmp/report.tsv', rows['spell']['stored'])

    def test_the_recorder_follows_the_working_directory_and_refuses_descriptors(self) -> None:
        script = ('import os, tools\nos.chdir("rules")\nopen("check-keep.tsv").read()\n'
                  'fd = os.open(".", os.O_RDONLY)\nos.listdir(fd)\n')
        folder = self.root / 'trace'
        folder.mkdir()
        subprocess.run([sys.executable, '-c', script], cwd=self.root, check=True,
                       env=dict(os.environ, **{cache.TRACE: str(folder)}))
        [record] = [json.loads(p.read_text()) for p in folder.glob('*.json')]
        self.assertIn(str(self.root / 'rules' / 'check-keep.tsv'), record['reads'])
        self.assertEqual(record['problems'], ['os.listdir of a descriptor'])

    def test_build_is_never_traced_or_reused(self) -> None:
        job = runner.Job('build', ['true'], None, ())
        self.assertFalse(job.traced)
        entry, why = cache.lookup(self.root, 'build', ['true'], {}, {}, self.root,
                                  cache.Hashes(self.root))
        self.assertEqual((entry, why), (None, 'never reused'))

    def test_the_unit_tests_run_untraced_and_never_reused(self) -> None:
        jobs = runner.jobs_for({}, ['python3', '-m', 'unittest'])
        self.assertEqual([job.name for job in jobs], [runner.UNIT])
        self.assertFalse(jobs[0].traced)
        with patch.dict(os.environ, {cache.TRACE: '/x', cache.NO_REUSE: '1'}):
            env = runner.jobs_for({}, ['python3'])[0].env or {}
        self.assertNotIn(cache.TRACE, env)
        self.assertNotIn(cache.NO_REUSE, env)


class DeclaredInputTests(unittest.TestCase):
    """The inputs of programs no trace sees."""

    def test_doc_paths_keys_on_the_files_git_tracks(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            from fixture_layers import isolated_git_env
            env = isolated_git_env()
            subprocess.run(['git', 'init', '-q'], cwd=root, env=env, check=True)
            write(root / 'a.md', 'a')
            subprocess.run(['git', 'add', 'a.md'], cwd=root, env=env, check=True)
            before = cache.declared('doc-paths', root, env)
            write(root / 'b.md', 'b')
            self.assertEqual(cache.declared('doc-paths', root, env), before)
            subprocess.run(['git', 'add', 'b.md'], cwd=root, env=env, check=True)
            self.assertNotEqual(cache.declared('doc-paths', root, env), before)
            # The history doc_paths.py#once_tracked reads: a commit misses.
            staged = cache.declared('doc-paths', root, env)
            subprocess.run(['git', 'commit', '-q', '-m', 'x'], cwd=root, env=env, check=True)
            self.assertNotEqual(cache.declared('doc-paths', root, env), staged)

    def test_spell_keys_on_dictionaries_outside_the_store(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            env = {'PATH': os.environ.get('PATH', ''), 'DICPATH': str(root / 'dicts'),
                   'HOME': str(root / 'home')}
            before = cache.declared('spell', root, env)
            write(root / 'dicts' / 'es_ES.dic', '1\nhola\n')
            after = cache.declared('spell', root, env)
            self.assertNotEqual(after, before)
            write(root / 'home' / '.hunspell_es_ES', 'palabra\n')
            self.assertNotEqual(cache.declared('spell', root, env), after)


class RecipeProgramTests(unittest.TestCase):
    """A program a check's recipe starts from its shell is out of every
    trace's sight: only the ones whose inputs the key holds may appear."""

    # Beyond these, the programs each recipe may start; their inputs are in
    # every key through the fingerprint (tes3conv and the masters).
    PLAIN = frozenset({'python3', 'mkdir', 'just', 'dirname', 'paste'})
    DECLARED: dict[str, frozenset[str]] = {'align': frozenset({'tes3conv'})}
    # Shell words that lead into a command, and builtins that start none.
    WORDS = frozenset({'if', 'then', 'else', 'fi', 'while', 'do', 'done', 'for', 'in',
                       '!', '{', '}'})
    BUILTINS = frozenset({'set', 'read', 'echo', 'exit', '[', 'test', 'true', 'local',
                          'export', 'shopt', 'printf', 'cd'})

    def programs(self, body: list[Any], variables: dict[str, str]) -> set[str]:
        text = ''
        for line in body:
            for part in line:
                if isinstance(part, str):
                    text += part
                else:
                    text += variables.get(part[0][1], 'VALUE')
            text += '\n'
        found: set[str] = set()
        for piece in text.replace('\\\n', ' ').replace('$(', '\n').replace('<(', '\n') \
                .replace('|', '\n').replace(';', '\n').replace('&&', '\n').splitlines():
            words = piece.strip().lstrip('@').split()
            while words and (words[0] in self.WORDS or '=' in words[0].split('"')[0]
                             or words[0].startswith(('#', '-', '"$', '$', '>', '2>'))):
                if words[0].startswith('#'):
                    words = []
                    break
                words = words[1:]
            if words and words[0] not in self.BUILTINS:
                program = os.path.basename(words[0].strip('"\')'))
                # A Python process is traced only when it imports tools.
                if program == 'python3' and not (
                        len(words) > 2 and words[1] == '-m' and words[2].startswith('tools.')):
                    program = 'python3 outside tools'
                found.add(program)
        return found

    def test_check_recipes_start_only_programs_the_key_covers(self) -> None:
        if shutil.which('just') is None:
            self.skipTest('just is not installed')
        dump = json.loads(subprocess.run(['just', '--dump', '--dump-format', 'json'],
                                         cwd=ROOT, capture_output=True, check=True).stdout)
        recipes = dump['recipes']
        variables = {name: value['value'] for name, value in dump['assignments'].items()}
        for name, command in runner.commands_for('core').items():
            if command[0] != 'just' or name in cache.NEVER:
                continue
            pending, seen = [command[1]], set()
            while pending:
                recipe = pending.pop()
                if recipe in seen:
                    continue
                seen.add(recipe)
                pending += [d['recipe'] for d in recipes[recipe]['dependencies']]
                started = self.programs(recipes[recipe]['body'], variables)
                allowed = self.PLAIN | self.DECLARED.get(name, frozenset())
                self.assertLessEqual(started, allowed, f'{name}: recipe {recipe}')

    def test_the_parser_sees_a_new_program(self) -> None:
        body = [['rsync -a "$x" "$y"'], ['L=$(', [['variable', 'layout']], ' layer "a")'],
                ['echo done; set -e'], ['python3 scripts/x.py']]
        self.assertEqual(self.programs(body, {'layout': 'python3 -m tools.layout'}),
                         {'rsync', 'python3', 'python3 outside tools'})


if __name__ == '__main__':
    unittest.main()
