"""Reusing a check's result: every kind of input it read misses when it
changes (tools/checks/cache.py, tools/checks/trace.py)."""
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import py_compile
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from typing import Any, TypeAlias
from unittest.mock import patch

from fixture_layers import Declared, build, write
from tools.checks import cache, runner, zygote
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


class CacheFixture(unittest.TestCase):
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
        # No bytecode folders: a first run creating one changes a directory
        # the import system searched, which stores nothing.
        env = patch.dict(os.environ, {'PYTHONPATH': str(ROOT), 'FIXTURE_SETTING': 'a',
                                      'PYTHONDONTWRITEBYTECODE': '1'})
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



class CacheTests(CacheFixture):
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

    def test_the_build_and_a_mod_layers_checks_are_traced(self) -> None:
        for name in ('build', 'pfp:build', 'pfp:mod-source', 'pfp:twins'):
            self.assertTrue(runner.Job(name, ['true'], None, ()).traced, name)
            self.assertIsNone(cache.never(name), name)

    def test_a_mod_layers_check_takes_the_programs_of_its_base_check(self) -> None:
        self.assertEqual(cache.SPAWNS[cache.base('pfp:spell')], cache.SPAWNS['spell'])
        self.assertIn('tes3conv', cache.SPAWNS[cache.base('pfp:mod-source')])

    def test_the_unit_tests_run_untraced_and_never_reused(self) -> None:
        jobs = runner.jobs_for({}, ['python3', '-m', 'unittest'])
        self.assertEqual([job.name for job in jobs], [runner.UNIT])
        self.assertFalse(jobs[0].traced)
        with patch.dict(os.environ, {cache.TRACE: '/x'}):
            env = runner.jobs_for({}, ['python3'])[0].env or {}
        self.assertNotIn(cache.TRACE, env)

    def test_the_runner_reuses_only_when_asked(self) -> None:
        calls: list[bool] = []

        def execute(*_args: Any, reuse: bool = False, **_kwargs: Any) -> JsonObject:
            calls.append(reuse)
            return {'status': 'passed', 'passed': True}
        with patch.object(runner, 'execute', execute), patch.object(runner, 'tree',
                                                                    lambda: self.tree), \
                contextlib.redirect_stdout(io.StringIO()):
            runner.main(['--out', str(self.root / 'receipts' / 'a')])
            runner.main(['--reuse', '--out', str(self.root / 'receipts' / 'b')])
        self.assertEqual(calls, [False, True])


# A check module run as `python3 -m fixcheck`: forked by the loader in
# `ReviewFindingTests.test_a_forked_checks_own_module_is_in_its_key`.
FIXCHECK = """import pathlib, sys
import tools


def main() -> int:
    for path in sorted(pathlib.Path(sys.argv[1]).glob("*.json")):
        path.read_text()
    print("typecheck: 0 kind mismatches")
    return 0


if __name__ == "__main__":
    sys.exit(main())
"""


class ReviewFindingTests(CacheFixture):
    """Stale passes the review of the reuse cache found (TOOLING
    440): each change here must make the next run execute."""

    def run_forked(self) -> JsonObject:
        self.runs += 1
        out = self.root / 'receipts' / f'run{self.runs}'
        real = zygote.plan

        def plan(command: list[str], root: Path, recipes: Any) -> Any:
            if command[:3] == ['python3', '-m', 'fixcheck']:
                return zygote.Plan((' '.join(command),), (), False)
            return real(command, root, recipes)
        commands = {'typecheck': ['python3', '-m', 'fixcheck', str(self.plugin)]}
        with patch.object(runner.zygote, 'plan', plan), \
                contextlib.redirect_stdout(io.StringIO()):
            return runner.execute(self.tree, 'core', out, commands, reuse=True, fork=True)

    def test_a_forked_checks_own_module_is_in_its_key(self) -> None:
        write(self.root / 'fixcheck.py', FIXCHECK)
        first = self.row(self.run_forked())
        self.assertEqual(first['stored'], True)
        self.assertEqual(self.row(self.run_forked())['cache'], 'hit')
        write(self.root / 'fixcheck.py', FIXCHECK.replace('sys.exit(main())',
                                                          'sys.exit(main() or 0)'))
        third = self.row(self.run_forked())
        self.assertIsNone(third['reused_from'])
        self.assertIn('fixcheck.py', third['cache'])

    def test_a_module_dropped_from_sys_modules_stays_in_the_key(self) -> None:
        script = CHECK.replace('fixturemod.COUNT', 'count').replace(
            'import fixturemod\n',
            'import fixturemod\ncount = fixturemod.COUNT\ndel sys.modules["fixturemod"]\n')
        self.run_checks(script=script)
        self.assertEqual(self.row(self.run_checks(script=script))['cache'], 'hit')
        write(self.root / 'fixturemod.py', 'COUNT = 0  # changed\n')
        self.assertIn('fixturemod.py', self.row(self.run_checks(script=script))['cache'])

    def test_a_directory_symlink_swapped_for_a_real_directory_misses(self) -> None:
        # `rglob` does not descend into a directory symlink; a real
        # directory in its place is scanned.
        script = CHECK + ('for path in sorted(pathlib.Path("scan").rglob("*.txt")):\n'
                          '    path.read_text()\n')
        write(self.root / 'elsewhere' / 'bad.txt', 'x\n')
        (self.root / 'scan').mkdir()
        (self.root / 'scan' / 'sub').symlink_to(self.root / 'elsewhere',
                                                 target_is_directory=True)
        self.run_checks(script=script)
        self.assertEqual(self.row(self.run_checks(script=script))['cache'], 'hit')
        (self.root / 'scan' / 'sub').unlink()
        write(self.root / 'scan' / 'sub' / 'bad.txt', 'x\n')
        third = self.row(self.run_checks(script=script))
        self.assertIsNone(third['reused_from'])

    def test_a_probed_symlink_swapped_for_its_target_kind_misses(self) -> None:
        script = CHECK + 'pathlib.Path("probe").exists()\n'
        (self.root / 'target').mkdir()
        (self.root / 'probe').symlink_to(self.root / 'target', target_is_directory=True)
        self.run_checks(script=script)
        self.assertEqual(self.row(self.run_checks(script=script))['cache'], 'hit')
        (self.root / 'probe').unlink()
        (self.root / 'probe').mkdir()
        self.assertIsNone(self.row(self.run_checks(script=script))['reused_from'])

    def test_a_new_package_shadowing_an_imported_module_misses(self) -> None:
        self.run_checks()
        self.assertEqual(self.row(self.run_checks())['cache'], 'hit')
        write(self.root / 'fixturemod' / '__init__.py', 'COUNT = 1\n')
        third = self.row(self.run_checks())
        self.assertIsNone(third['reused_from'])

    def test_a_shell_startup_file_stops_reuse(self) -> None:
        self.run_checks()
        startup = self.root / 'startup.sh'
        write(startup, 'true\n')
        with patch.dict(os.environ, {'BASH_ENV': str(startup)}):
            row = self.row(self.run_checks())
            self.assertIsNone(row['reused_from'])
            self.assertIn('BASH_ENV', row['cache'])
            self.assertIn('BASH_ENV', str(row['stored']))

    def test_a_changed_program_outside_the_store_misses(self) -> None:
        bin_dir = self.root / 'bin'
        program = bin_dir / 'tes3conv'
        write(program, '#!/bin/sh\nexit 0\n')
        program.chmod(0o755)
        with patch.dict(os.environ, {'PATH': f"{bin_dir}{os.pathsep}{os.environ['PATH']}"}):
            self.run_checks()
            self.assertEqual(self.row(self.run_checks())['cache'], 'hit')
            write(program, '#!/bin/sh\nexit 1\n')
            third = self.row(self.run_checks())
            self.assertIsNone(third['reused_from'])
            self.assertIn('tes3conv', third['cache'])

    def test_a_path_outside_the_inputs_that_appears_after_its_probe_saves_nothing(self) -> None:
        # The kind of a probed path is measured at the end of the run; one
        # that appeared after the check looked would bind its old result.
        script = CHECK + 'pathlib.Path("tmp/flag").exists()\n'
        real = runner.remember

        def remember(*args: Any, **kwargs: Any) -> None:
            write(self.root / 'tmp' / 'flag', 'x\n')
            real(*args, **kwargs)
        with patch.object(runner, 'remember', remember):
            row = self.row(self.run_checks(script=script))
        self.assertEqual(row['stored'], 'tmp/flag changed after the check probed it')

    def test_an_output_changed_after_the_check_ended_saves_nothing(self) -> None:
        real = runner.remember

        def remember(*args: Any, **kwargs: Any) -> None:
            write(self.root / 'tmp' / 'report.tsv', 'someone else\n')
            real(*args, **kwargs)
        with patch.object(runner, 'remember', remember):
            row = self.row(self.run_checks())
        self.assertEqual(row['stored'], 'tmp/report.tsv changed after the check ended')

    def test_a_declared_input_is_sampled_while_the_check_runs(self) -> None:
        # doc-paths keys on `git ls-files`; staging a file between the
        # check's end and the end of the run must not bind the old result
        # to the new index.
        from fixture_layers import isolated_git_env
        env = isolated_git_env()
        patcher = patch.dict(os.environ, env)
        patcher.start()
        self.addCleanup(patcher.stop)
        subprocess.run(['git', 'init', '-q'], cwd=self.root, check=True)
        write(self.root / 'docs' / 'a.md', 'a\n')
        subprocess.run(['git', 'add', 'docs/a.md'], cwd=self.root, check=True)
        script = CHECK.replace('print(f"typecheck: {fixturemod.COUNT} kind mismatches")',
                               'print("doc-paths: 0 problems")')
        commands = {'doc-paths': [sys.executable, '-c', script, str(self.plugin)]}
        real = runner.remember
        staged = []

        def remember(*args: Any, **kwargs: Any) -> None:
            if not staged:
                write(self.root / 'docs' / 'b.md', 'b\n')
                subprocess.run(['git', 'add', 'docs/b.md'], cwd=self.root, check=True)
                staged.append(True)
            real(*args, **kwargs)

        def run(name: str) -> JsonObject:
            with patch.object(runner, 'remember', remember), \
                    contextlib.redirect_stdout(io.StringIO()):
                receipt = runner.execute(self.tree, 'core', self.root / 'receipts' / name,
                                         commands, reuse=True)
            return receipt['checks'][0]
        self.assertEqual(run('one')['stored'], True)
        second = run('two')
        self.assertIsNone(second['reused_from'])
        self.assertEqual(second['cache'], 'declared inputs changed')



class SecondReviewTests(CacheFixture):
    """Stale passes a second review found (TOOLING 440). The
    commit gate never accepts a reused row, so these only keep
    `just check-quick` from misleading."""

    def test_a_module_imported_from_its_bytecode_is_keyed_by_its_source(self) -> None:
        source = self.root / 'fixturemod.py'
        # A timestamp pyc, as Python writes them (py_compile would check the
        # source's hash under the nix shell's SOURCE_DATE_EPOCH).
        py_compile.compile(str(source), cfile=importlib.util.cache_from_source(str(source)),
                           invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP)
        script = CHECK.replace('fixturemod.COUNT', 'count').replace(
            'import fixturemod\n',
            'import fixturemod\ncount = fixturemod.COUNT\ndel sys.modules["fixturemod"]\n')
        self.run_checks(script=script)
        self.assertEqual(self.row(self.run_checks(script=script))['cache'], 'hit')
        write(source, 'COUNT = 0  # changed\n')
        self.assertIsNone(self.row(self.run_checks(script=script))['reused_from'])

    def test_a_missing_search_directory_that_appears_misses(self) -> None:
        # The missing directory sits in one no check lists.
        write(self.root / 'lib' / 'libmod.py', 'COUNT = 0\n')
        (self.root / 'ext').mkdir()
        override = self.root / 'ext' / 'override'
        path = os.pathsep.join([str(override), str(self.root / 'lib'), str(ROOT)])
        script = CHECK.replace('import fixturemod\n', 'import fixturemod, libmod\n')
        with patch.dict(os.environ, {'PYTHONPATH': path}):
            self.run_checks(script=script)
            self.assertEqual(self.row(self.run_checks(script=script))['cache'], 'hit')
            write(override / 'libmod.py', 'COUNT = 1\n')
            self.assertIsNone(self.row(self.run_checks(script=script))['reused_from'])

    def test_a_listing_tells_a_link_from_a_name_with_an_at_sign(self) -> None:
        script = CHECK + ('for path in sorted(pathlib.Path("scan").glob("*.json")):\n'
                          '    path.read_text()\n')
        (self.root / 'scan').mkdir()
        (self.root / 'scan' / 'x').symlink_to('y.json')
        self.run_checks(script=script)
        self.assertEqual(self.row(self.run_checks(script=script))['cache'], 'hit')
        (self.root / 'scan' / 'x').unlink()
        write(self.root / 'scan' / 'x@y.json', '[]')
        self.assertIsNone(self.row(self.run_checks(script=script))['reused_from'])

    def remembering(self, change: Any, script: str = CHECK) -> JsonObject:
        real = runner.remember

        def remember(*args: Any, **kwargs: Any) -> None:
            change()
            real(*args, **kwargs)
        with patch.object(runner, 'remember', remember):
            return self.row(self.run_checks(script=script))

    def test_an_output_deleted_after_the_check_ended_saves_nothing(self) -> None:
        row = self.remembering(lambda: (self.root / 'tmp' / 'report.tsv').unlink())
        self.assertEqual(row['stored'], 'tmp/report.tsv changed after the check ended')

    def test_an_output_replaced_with_its_old_time_saves_nothing(self) -> None:
        report = self.root / 'tmp' / 'report.tsv'

        def replace() -> None:
            st = report.stat()
            report.write_text('someone else\n')
            os.utime(report, ns=(st.st_atime_ns, st.st_mtime_ns))
        row = self.remembering(replace)
        self.assertEqual(row['stored'], 'tmp/report.tsv changed after the check ended')

    def test_an_input_deleted_after_the_check_read_it_saves_nothing(self) -> None:
        write(self.root / 'extra' / 'data.txt', 'x\n')
        script = CHECK + 'pathlib.Path("extra/data.txt").read_text()\n'
        row = self.remembering(lambda: (self.root / 'extra' / 'data.txt').unlink(), script)
        self.assertEqual(row['stored'], 'extra/data.txt went missing after the check read it')

    def test_an_input_missing_all_along_still_saves(self) -> None:
        script = CHECK + ('try:\n    open("extra-missing.txt").read()\n'
                          'except OSError:\n    pass\n')
        self.run_checks(script=script)
        self.assertEqual(self.row(self.run_checks(script=script))['cache'], 'hit')
        write(self.root / 'extra-missing.txt', 'x\n')
        self.assertIsNone(self.row(self.run_checks(script=script))['reused_from'])

    def test_a_shebang_interpreter_is_keyed(self) -> None:
        write(self.root / 'justfile', 'a:\n    #!/usr/bin/env bash\n    true\n')
        found = cache.programs(dict(os.environ), self.root)
        self.assertIn('/usr/bin/env', found)
        self.assertIn('env bash', found)
        # The repository's own recipes: every interpreter they name is keyed.
        keyed = cache.programs(dict(os.environ), ROOT)
        for line in (ROOT / 'justfile').read_text().splitlines():
            if line.strip().startswith('#!'):
                self.assertIn(line.strip()[2:].split()[0], keyed, line)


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

    def test_build_keys_on_the_assets_git_lists_and_their_content(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            from fixture_layers import isolated_git_env
            env = isolated_git_env()
            build(root, Declared('core', masters=['M'], plugins=[('core', 'M')]))
            subprocess.run(['git', 'init', '-q'], cwd=root, env=env, check=True)
            art = root / 'layers' / 'core' / 'assets'
            write(art / 'Textures' / 'a.dds', 'a')
            subprocess.run(['git', 'add', '-A'], cwd=root, env=env, check=True)
            command = ['just', 'build', 'core']
            before = cache.declared('build', root, env, command)
            self.assertEqual(list(before['assets']), ['Textures/a.dds'])
            write(art / 'Textures' / 'b.dds', 'b')  # untracked: rsync skips it
            self.assertEqual(cache.declared('build', root, env, command), before)
            write(art / 'Textures' / 'a.dds', 'changed')
            changed = cache.declared('build', root, env, command)
            self.assertNotEqual(changed, before)
            subprocess.run(['git', 'add', 'Textures/b.dds'], cwd=art, env=env, check=True)
            self.assertNotEqual(cache.declared('build', root, env, command), changed)

    def test_build_outputs_are_the_out_folder_the_staged_assets_and_the_copies(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            layout = build(root, Declared('core', masters=['M'], plugins=[('core', 'M')]))
            write(layout.out('core') / 'core.esp', 'x')
            write(layout.tmp('core') / 'bsa-data' / 'Textures' / 'a.dds', 'a')
            with patch.dict(os.environ, {'OPENMW_DATA': '/data'}):
                found = runner.declared_outputs(layout, 'core', 'build')
            self.assertEqual(found, {str(layout.out('core') / 'core.esp'), '/data/core.esp',
                                     str(layout.tmp('core') / 'bsa-data/Textures/a.dds')})
            self.assertEqual(runner.declared_outputs(layout, 'core', 'typecheck'), set())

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
    # The build's: tes3conv reads what its job wrote; rsync the assets
    # `cache.declared` lists; the archive tool what rsync staged; and its
    # outputs are declared (tools/checks/runner.py#declared_outputs).
    DECLARED: dict[str, frozenset[str]] = {
        'align': frozenset({'tes3conv'}),
        'build': frozenset({'tes3conv', 'rsync', 'dream_archivetool', 'git', 'rm', 'chmod',
                            'cp', 'basename', 'tail', 'head'})}
    # Shell words that lead into a command, and builtins that start none.
    WORDS = frozenset({'if', 'then', 'else', 'fi', 'while', 'do', 'done', 'for', 'in',
                       '!', '{', '}'})
    BUILTINS = frozenset({'set', 'read', 'echo', 'exit', '[', 'test', 'true', 'local',
                          'export', 'shopt', 'printf', 'cd', 'command'})

    def programs(self, body: list[Any], variables: dict[str, str]) -> set[str]:
        text = ''
        for line in body:
            if line and isinstance(line[0], str) and line[0].lstrip().startswith('# '):
                continue  # a comment
            for part in line:
                if isinstance(part, str):
                    text += part
                else:
                    text += variables.get(part[0][1], 'VALUE')
            text += '\n'
        found: set[str] = set()
        text = re.sub(r"'[^'\n]*'", "''", text)  # a quoted message starts nothing
        for piece in text.replace('\\\n', ' ').replace('$(', '\n').replace('<(', '\n') \
                .replace('|', '\n').replace(';', '\n').replace('&&', '\n').splitlines():
            words = piece.strip().lstrip('@(').split()
            while words and (words[0] in self.WORDS or '=' in words[0].split('"')[0]
                             or words[0].startswith(('#', '-', '"$', '$', '>', '2>', '<'))):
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

    def test_every_program_a_recipe_may_start_is_keyed(self) -> None:
        allowed = self.PLAIN.union(*self.DECLARED.values(), *cache.SPAWNS.values())
        self.assertLessEqual(allowed, set(cache.PROGRAMS))

    def test_the_parser_sees_a_new_program(self) -> None:
        body = [['rsync -a "$x" "$y"'], ['L=$(', [['variable', 'layout']], ' layer "a")'],
                ['echo done; set -e'], ['python3 scripts/x.py']]
        self.assertEqual(self.programs(body, {'layout': 'python3 -m tools.layout'}),
                         {'rsync', 'python3', 'python3 outside tools'})


if __name__ == '__main__':
    unittest.main()
