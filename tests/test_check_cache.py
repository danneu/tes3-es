"""Reusing a check's result: every kind of input it read misses when it
changes (tools/checks/cache.py, tools/checks/trace.py)."""
import contextlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from typing import Any
from unittest.mock import patch

from fixture_cache import CHECK, CacheFixture, JsonObject
from fixture_layers import Declared, build, write
from tools.checks import cache, runner
from tools.repo import ROOT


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

    def test_root_listing_follows_the_active_snapshot(self) -> None:
        first, second = self.root / 'slot-1', self.root / 'slot-2'
        first.mkdir()
        second.mkdir()
        log = self.root / 'empty.log'
        log.touch()
        folder = self.root / 'cache'
        command = ['python3', '-c', 'import os; os.listdir()']
        found = cache.Manifest(dirs={str(first)}, files={str(first / 'late.txt')})
        cache.store(folder, 'typecheck', command, found, {}, {}, first, cache.Hashes(first),
                    'run1', log, log, cache.sampled('typecheck', first, {}, command), 0)

        def lookup() -> str:
            return cache.lookup(folder, 'typecheck', command, {}, {}, second,
                                cache.Hashes(second))[1]

        (second / 'shadow.py').touch()
        self.assertEqual(lookup(), 'dir changed: .')
        (second / 'shadow.py').rename(first / 'shadow.py')
        self.assertEqual(lookup(), 'hit')
        # A missing file has a null digest. Its absence from the scan
        # cannot prove it stayed missing in the active snapshot.
        (second / 'late.txt').touch()
        self.assertEqual(lookup(), 'file changed: late.txt')

    def test_only_an_unchanged_generated_input_keeps_its_saved_digest(self) -> None:
        product = self.root / 'tmp/game.json'
        product.write_text('old')
        log = self.root / 'empty.log'
        log.touch()
        folder = self.root / 'cache'
        command = ['python3', '-c', 'pass']
        found = cache.Manifest(files={str(product)})
        with patch.object(cache, 'RACY_NS', -10**18):
            cache.store(folder, 'typecheck', command, found, {}, {}, self.root,
                        cache.Hashes(self.root, still=True), 'run1', log, log,
                        cache.sampled('typecheck', self.root, {}, command), 0)

        def lookup() -> str:
            return cache.lookup(folder, 'typecheck', command, {}, {}, self.root,
                                cache.Hashes(self.root))[1]

        hashed: list[str] = []
        digest = cache.hashlib.file_digest

        def count(handle: Any, algorithm: str) -> Any:
            hashed.append(handle.name)
            return digest(handle, algorithm)

        with patch.object(cache.hashlib, 'file_digest', count):
            self.assertEqual(lookup(), 'hit')
            self.assertNotIn(str(product), hashed)
            path = cache.entry_path(folder, 'typecheck')
            original = path.read_text()
            entry = json.loads(original)
            entry['products']['tmp/game.json'][-1] -= 1  # Only ctime differs.
            path.write_text(json.dumps(entry))
            self.assertEqual(lookup(), 'hit')
            self.assertIn(str(product), hashed)
            hashed.clear()
            del entry['products']
            path.write_text(json.dumps(entry))
            self.assertEqual(lookup(), 'hit')
            self.assertIn(str(product), hashed)
            hashed.clear()
            path.write_text(original)

            before = product.stat()
            other = product.with_suffix('.new')
            other.write_text('new')
            os.utime(other, ns=(before.st_atime_ns, before.st_mtime_ns))
            other.replace(product)
            self.assertEqual(lookup(), 'file changed: tmp/game.json')
            self.assertIn(str(product), hashed)
            product.write_text('old')
            self.assertEqual(lookup(), 'hit')

    def test_a_recent_product_cannot_lend_its_digest_to_a_later_run(self) -> None:
        write(self.root / 'tmp/game.json', 'old')
        hashes = cache.Hashes(self.root, still=True)
        with patch.object(cache, 'RACY_NS', 10**18):
            self.assertIsNotNone(hashes.file('tmp/game.json'))
        self.assertNotIn('tmp/game.json', hashes.products)

    def test_a_missing_read_list_cannot_hide_a_race(self) -> None:
        self.run_checks()
        path = cache.entry_path(runner.cache_dir(self.tree, 'core'), 'typecheck')
        entry = json.loads(path.read_text())
        del entry['files']
        path.write_text(json.dumps(entry))
        self.assertIn('entry unusable', self.row(self.run_checks())['cache'])

    def test_each_input_change_invalidates_the_latest_pass(self) -> None:
        # Each miss must save a fresh entry that sees the next edit.
        first = self.run_checks()
        self.assertTrue(first['passed'])
        self.assertIs(self.row(first)['stored'], True)
        hit = self.row(self.run_checks())
        self.assertEqual((hit['reused_from'], hit['cache']), ('run1', 'hit'))

        def miss(reason: str) -> None:
            row = self.row(self.run_checks())
            self.assertIsNone(row['reused_from'])
            self.assertIn(reason, row['cache'])
            self.assertIs(row['stored'], True)

        plugin = self.plugin.relative_to(self.root)
        for path, text, reason in (
                (plugin / 'dialogue.json', '[{}]', f'file changed: {plugin}/dialogue.json'),
                (plugin / 'new.json', '[]', f'dir changed: {plugin}'),
                ('fixturemod.py', 'COUNT = 0\nMORE = 1\n', 'file changed: fixturemod.py'),
                ('rules/check-keep.tsv', 'x\ty\n', 'file changed: rules/check-keep.tsv'),
                ('rules/optional-keep.tsv', 'x\n', 'probe changed: rules/optional-keep.tsv')):
            with self.subTest(path=path):
                write(self.root / path, text)
                miss(reason)
        # One variable the check read, one on the fixed list it never read.
        for name, value in (('FIXTURE_SETTING', 'b'), ('OPENMW_DATA', '/elsewhere')):
            with self.subTest(variable=name):
                os.environ[name] = value
                miss('environment changed')

    def test_a_module_only_imported_is_keyed_by_its_code(self) -> None:
        # TOOL-0882: a comment or docstring edit to a module the check only
        # imported hits; the same edit to a module it also read as text
        # misses, and so does any change to its code.
        script = CHECK + 'pathlib.Path("readmod.py").read_text()\nimport readmod\n'
        write(self.root / 'readmod.py', 'X = 1\n')
        self.assertIs(self.row(self.run_checks(script=script))['stored'], True)
        entry = json.loads(cache.entry_path(runner.cache_dir(self.tree, 'core'),
                                            'typecheck').read_text())
        self.assertTrue(entry['files']['fixturemod.py'].startswith('code:'))
        self.assertFalse(entry['files']['readmod.py'].startswith('code:'))
        write(self.root / 'fixturemod.py', "'''The count.'''\n# a note\nCOUNT = 0\n")
        self.assertEqual(self.row(self.run_checks(script=script))['cache'], 'hit')
        write(self.root / 'readmod.py', 'X = 1  # a note\n')
        self.assertEqual(self.row(self.run_checks(script=script))['cache'],
                         'file changed: readmod.py')
        write(self.root / 'fixturemod.py', "'''The count.'''\nCOUNT = 0\nMORE = 1\n")
        self.assertEqual(self.row(self.run_checks(script=script))['cache'],
                         'file changed: fixturemod.py')

    def test_build_verification_depends_on_content_across_snapshots(self) -> None:
        from tools.build import inputs, record
        data = self.root / 'rules/input.txt'
        module = self.root / 'rules/source.py'
        write(data, 'first')
        write(module, 'VALUE = 1')
        script = CHECK + 'from tools.build import record\n'
        for path, digest in ((data, record.digest(str(data))),
                             (module, inputs.code_digest(str(module)))):
            sealed = [digest, record.signature(path.stat())]
            script += f"record.file_differs('{path.relative_to(self.root)}', {sealed!r})\n"

        def check() -> str:
            return self.row(self.run_checks(script=script))['cache']

        check()
        write(data, 'first')
        write(module, 'VALUE = 1  # same code')
        self.assertEqual(check(), 'hit')
        write(data, 'other')
        self.assertEqual(check(), 'file changed: rules/input.txt')
        write(module, 'VALUE = 2')
        self.assertEqual(check(), 'file changed: rules/source.py')

    def test_stat_and_existence_respond_differently_to_size_changes(self) -> None:
        # The sizes check reads a file's size by stat alone. A file
        # probed only for existence can grow without changing the result.
        script = CHECK + ('pathlib.Path("rules/sized.txt").stat().st_size\n'
                          'pathlib.Path("rules/flag.txt").exists()\n')
        sized = write(self.root / 'rules' / 'sized.txt', 'x\n')
        flag = write(self.root / 'rules' / 'flag.txt', 'x\n')
        self.run_checks(script=script)
        write(flag, 'longer\n')
        self.assertEqual(self.row(self.run_checks(script=script))['cache'], 'hit')
        write(sized, 'longer\n')
        self.assertEqual(self.row(self.run_checks(script=script))['cache'],
                         'status changed: rules/sized.txt')

    def test_session_settings_do_not_hide_a_tool_path_change(self) -> None:
        path = os.environ['PATH']
        helpers = '/tmp/arg0-macos/codex-arg0abc:/home/me/.codex/releases/v1/codex-path'
        os.environ.update(PATH=f'{helpers}:{path}:{path}',
                          LC_ALL='C', LC_CTYPE='C', TERM='xterm', NO_COLOR='')
        script = CHECK + """
assert os.environ['LC_ALL'] == 'C.UTF-8'
assert os.environ['TERM'] == 'dumb' and os.environ['NO_COLOR'] == '1'
assert '/tmp/arg0-macos/codex-arg0abc' not in os.environ['PATH'].split(':')
"""
        self.assertTrue(self.row(self.run_checks(script=script))['stored'])
        os.environ.update(PATH=path, LC_ALL='C.UTF-8', TERM='dumb', NO_COLOR='1')
        os.environ.pop('LC_CTYPE', None)
        self.assertEqual(self.row(self.run_checks(script=script))['cache'], 'hit')
        os.environ['PATH'] = f'/other/bin:{path}'
        self.assertEqual(self.row(self.run_checks(script=script))['cache'], 'environment changed')

    def test_a_changed_fingerprint_misses(self) -> None:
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

    def scratch_script(self, make: str) -> str:
        """The check, then a file another program writes in a folder
        `make` makes, which the check reads and then removes."""
        return CHECK + ('import shutil, subprocess, tempfile\n' + make + '\n'
                        'subprocess.run(["sh", "-c", "echo x > \\"$0/f\\"", d], check=True)\n'
                        'open(d + "/f").read()\nshutil.rmtree(d)\n')

    def test_a_file_in_the_jobs_own_temporary_folder_is_no_input(self) -> None:
        # The build hashes what tes3conv wrote in a temporary folder before
        # moving it (tools/mods/source.py#tes3conv).
        script = self.scratch_script('d = tempfile.mkdtemp(dir="tmp")')
        with patch.dict(cache.SPAWNS, {'typecheck': frozenset({'sh'})}):
            self.assertEqual(self.row(self.run_checks(script=script))['stored'], True)
            self.assertEqual(self.row(self.run_checks(script=script))['reused_from'], 'run1')

    def test_a_file_in_a_folder_that_may_have_been_there_is_an_input(self) -> None:
        # `os.mkdir` may meet a folder that was already there, with inputs.
        script = self.scratch_script('d = "tmp/made"; os.makedirs(d, exist_ok=True)')
        with patch.dict(cache.SPAWNS, {'typecheck': frozenset({'sh'})}):
            self.assertEqual(self.row(self.run_checks(script=script))['stored'],
                             'tmp/made/f went missing after the check read it')

    def test_byte_code_another_process_writes_beside_a_missing_one_is_no_loss(self) -> None:
        # Regression: Python opens a module's byte code before it falls back
        # to the source, so a module with none left a read of a missing
        # .pyc. Another process writing byte code into the same folder
        # (the parallel unit tests in a fresh checkout) then made it look
        # gone, and the plugin-build test failed under precommit alone.
        write(self.root / 'fixturepkg' / '__init__.py', '')
        write(self.root / 'fixturepkg' / 'mod.py', 'VALUE = 1\n')
        (self.root / 'fixturepkg' / '__pycache__').mkdir()
        script = CHECK + ('import fixturepkg.mod\n'
                          'pathlib.Path("fixturepkg/__pycache__/other.pyc").write_bytes(b"")\n')
        self.assertEqual(self.row(self.run_checks(script=script))['stored'], True)

    def byte_code_module(self) -> tuple[Path, str]:
        """A package module the check imports and prints, with Python
        free to write byte code, its folder made so no listing changes."""
        write(self.root / 'fixturepkg' / '__init__.py', '')
        module = write(self.root / 'fixturepkg' / 'mod.py', 'VALUE = 1\n')
        (self.root / 'fixturepkg' / '__pycache__').mkdir()
        env = patch.dict(os.environ)
        env.start()
        self.addCleanup(env.stop)
        del os.environ['PYTHONDONTWRITEBYTECODE']
        return module, CHECK + 'import fixturepkg.mod\nprint(f"value {fixturepkg.mod.VALUE}")\n'

    def test_a_module_rewritten_at_its_old_time_and_size_runs_its_new_code(self) -> None:
        # Python trusts byte code whose header matches its source's whole
        # second and size, so byte code an earlier run left could run old
        # code under a key that names the new source (Codex review).
        module, script = self.byte_code_module()
        self.assertEqual(self.row(self.run_checks(script=script))['stored'], True)
        before = module.stat()
        write(module, 'VALUE = 2\n')
        os.utime(module, ns=(before.st_atime_ns, before.st_mtime_ns))
        second = self.row(self.run_checks(script=script))
        self.assertEqual(second['cache'], 'file changed: fixturepkg/mod.py')
        log = self.root / 'receipts' / 'run2' / 'typecheck.stdout.log'
        self.assertIn('value 2', log.read_text())

    def test_a_module_recompiled_elsewhere_from_the_same_source_is_reused(self) -> None:
        # Regression: a run in an agent worktree missed 69 of 125 checks on
        # tools/__pycache__/layout.cpython-314.pyc, though layout.py was the
        # same blob: byte code holds its source's time and path.
        module, script = self.byte_code_module()
        self.assertEqual(self.row(self.run_checks(script=script))['stored'], True)
        os.utime(module, (1, 1))
        subprocess.run([sys.executable, '-c', 'import fixturepkg.mod'], cwd=self.root,
                       check=True)
        self.assertEqual(self.row(self.run_checks(script=script))['cache'], 'hit')

    def test_a_check_run_directly_is_reused_after_a_justfile_edit(self) -> None:
        # Every key held the justfile, so any recipe edit missed ~75
        # checks that never run `just`.
        write(self.root / 'justfile', 'a:\n    true\n')
        self.run_checks()
        write(self.root / 'justfile', 'a:\n    false\n')
        self.assertEqual(self.row(self.run_checks())['cache'], 'hit')

    def test_a_check_that_runs_just_keys_the_justfile(self) -> None:
        self.assertEqual(cache.untraced('build', ['just', 'build', 'core']), ('justfile',))
        self.assertEqual(cache.untraced('typecheck', ['just', 'typecheck']),
                         ('justfile', 'tools/commands.just'))
        self.assertEqual(cache.untraced('core:spell', ['python3', '-m', 'tools.x']),
                         ('justfile', 'tools/commands.just'))
        self.assertEqual(cache.untraced('typecheck', ['python3', '-m', 'tools.x']), ())

    def test_the_plugin_build_is_reused_until_a_plugin_file_or_its_program_changes(
            self) -> None:
        # Regression (TOOL-0687): the build listed its stage and out folders,
        # which it writes itself, so it stored nothing and ran every time.
        bin_dir = self.root / 'bin'
        converter = write(bin_dir / 'tes3conv', '#!/bin/sh\ncp "$1" "$2"\n')
        converter.chmod(0o755)
        script = ('import pathlib, tools\nfrom tools.build import outputs\n'
                  'from tools.layout import Tree\n'
                  'outputs.plugins(Tree(pathlib.Path.cwd()), "core")\n')
        commands = {'build': [sys.executable, '-c', script, 'core']}
        out = self.tree.out('core')
        write(out / 'Gone.esp', 'a plugin the layer no longer makes')

        def run() -> JsonObject:
            self.runs += 1
            folder = self.root / 'receipts' / f'run{self.runs}'
            with contextlib.redirect_stdout(io.StringIO()):
                receipt = runner.execute(self.tree, 'core', folder, commands, reuse=True)
            self.assertTrue(receipt['passed'])
            return self.row(receipt)
        # The fixture has no archive assets; DeclaredInputTests key those.
        with patch.dict(os.environ, {'PATH': f"{bin_dir}{os.pathsep}{os.environ['PATH']}"}), \
                patch.object(cache, 'assets', lambda *_args: {'assets': None}):
            self.assertEqual(run()['stored'], True)
            entry = json.loads(cache.entry_path(runner.cache_dir(self.tree, 'core'), 'build')
                               .read_text())
            self.assertIn(str(ROOT / 'tools/build/outputs.py'), entry['files'])
            self.assertIn(str((self.plugin / 'dialogue.json').relative_to(self.root)),
                          entry['files'])
            plugin = out / f'{self.plugin.name}.esp'
            self.assertIn(str(plugin.relative_to(self.root)), entry['outputs'])
            self.assertNotIn(str(out.relative_to(self.root)), entry['dirs'])
            self.assertEqual(run()['reused_from'], 'run1')
            write(self.plugin / 'dialogue.json', '[{}]')
            missed = run()
            self.assertEqual((missed['reused_from'], missed['stored']), (None, True))
            self.assertIn('dialogue.json', missed['cache'])
            self.assertEqual(json.loads(plugin.read_text()), [{}])
            write(converter, '#!/bin/sh\ncp "$1" "$2"\n:\n')
            self.assertEqual(run()['cache'], 'program changed: tes3conv')
            self.assertEqual(run()['reused_from'], 'run4')
        self.assertTrue((out / 'Gone.esp').is_file())

    def test_a_process_without_a_record_saves_nothing(self) -> None:
        script = CHECK + 'sys.stdout.flush(); os._exit(0)\n'
        self.assertEqual(self.row(self.run_checks(script=script))['stored'],
                         'a traced process left no record')

    def test_a_check_reading_what_another_writes_fails_and_saves_nothing(self) -> None:
        reader = ('import tools\n'
                  'try:\n    open("tmp/report.tsv").read()\nexcept OSError:\n    pass\n'
                  'print("spell: 0 unknown words, 0 occurrences, 0 accent-only -> x")\n')
        commands = {**self.commands(), 'spell': [sys.executable, '-c', reader]}
        with contextlib.redirect_stdout(io.StringIO()):
            receipt = runner.execute(self.tree, 'core', self.root / 'receipts' / 'both',
                                     commands, reuse=True)
        rows = {row['name']: row for row in receipt['checks']}
        self.assertEqual(rows['typecheck']['stored'], True)
        # Whichever ran first: a read of the file, there or not yet, races
        # its writer (TOOL-0853).
        self.assertFalse(receipt['passed'])
        self.assertIn('spell read tmp/report.tsv, which typecheck writes', rows['spell']['error'])
        self.assertNotIn('stored', rows['spell'])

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

    def test_resolving_the_build_chains_programs_reads_only_their_variables(self) -> None:
        # A mod layer's voice-text checks its build record, which resolved
        # the chain's programs from a copy of the whole environment: every
        # key held each session's variables, and the check never reused.
        script = ('import pathlib, sys, tools\nfrom tools.build import record\n'
                  'record.programs_now(pathlib.Path(sys.argv[1]))\n')
        folder = self.root / 'trace'
        folder.mkdir()
        subprocess.run([sys.executable, '-c', script, str(ROOT)], cwd=self.root, check=True,
                       env=dict(os.environ, SESSION_ONLY='x', **{cache.TRACE: str(folder)}))
        [record] = [json.loads(p.read_text()) for p in folder.glob('*.json')]
        self.assertNotIn('SESSION_ONLY', record['env'])
        self.assertIn('PATH', record['env'])

    def test_the_build_and_a_mod_layers_checks_are_traced(self) -> None:
        for name in ('build', 'pfp:build', 'pfp:mod-source', 'pfp:twins'):
            self.assertTrue(runner.Job(name, ['true'], None, ()).traced, name)

    def test_a_mod_layers_check_takes_the_programs_of_its_base_check(self) -> None:
        self.assertEqual(cache.SPAWNS[cache.base('pfp:spell')], cache.SPAWNS['spell'])
        self.assertIn('tes3conv', cache.SPAWNS[cache.base('pfp:mod-source')])

    def test_the_unit_tests_run_untraced(self) -> None:
        # Their key is declared instead (UnitReuseTests).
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
        # No git tree, so the run is in place (a snapshot's run takes
        # `--reuse` the same way: test_checks.py pins that it is passed on).
        with patch.object(runner, 'execute', execute), patch.object(runner, 'tree',
                                                                    lambda: self.tree), \
                patch.object(runner, 'worktree_tree', lambda _root: None), \
                contextlib.redirect_stdout(io.StringIO()):
            runner.main(['--out', str(self.root / 'receipts' / 'a')])
            runner.main(['--reuse', '--out', str(self.root / 'receipts' / 'b')])
        self.assertEqual(calls, [False, True])


class DraftTests(CacheFixture):
    """A draft layer's check ends non-zero when it finds problems, which
    gates nothing (runner.py#is_draft); its result is stored and reused
    like a pass, with its exit code."""

    # The fake check with one finding, ending as a draft's check does.
    FINDING = CHECK.replace('fixturemod.COUNT', '1') + 'sys.exit(1)\n'

    def setUp(self) -> None:
        super().setUp()
        self.draft = True
        patcher = patch.object(runner, 'is_draft', lambda _layout, _name: self.draft)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_a_draft_with_findings_is_reused_with_its_exit_code_until_an_input_changes(
            self) -> None:
        first = self.row(self.run_checks(script=self.FINDING))
        self.assertEqual((first['status'], first['exit_code'], first['stored']),
                         ('draft', 1, True))
        second = self.row(self.run_checks(script=self.FINDING))
        self.assertEqual((second['reused_from'], second['status'], second['exit_code']),
                         ('run1', 'draft', 1))
        self.assertEqual(second['metrics'], {'kind_mismatches': 1})
        write(self.root / 'rules' / 'check-keep.tsv', 'x\ty\n')
        third = self.row(self.run_checks(script=self.FINDING))
        self.assertIsNone(third['reused_from'])
        self.assertEqual(third['cache'], 'file changed: rules/check-keep.tsv')
        self.assertEqual((third['exit_code'], third['stored']), (1, True))

    def test_a_reused_draft_exit_fails_once_the_layer_is_no_draft(self) -> None:
        self.run_checks(script=self.FINDING)
        self.draft = False
        row = self.row(self.run_checks(script=self.FINDING))
        self.assertEqual((row['reused_from'], row['exit_code'], row['status']),
                         ('run1', 1, 'failed'))
        self.assertEqual(row['error'], 'command exited 1')

    def test_a_draft_that_crashed_saves_nothing(self) -> None:
        crash = CHECK.replace('print(', 'raise SystemExit(2)\nprint(')
        row = self.row(self.run_checks(script=crash))
        self.assertEqual((row['status'], row.get('stored')), ('failed', None))


class BelowRecordReuseTests(CacheFixture):
    """A mod layer's check that seals a below record its parent reads
    (tools/build/record.py#seal_check) is reused only while that record
    can vouch: a run that reused one that cannot left every later parent
    run computing the game itself."""

    # Writes the mod layer's below file and a record whose problem is argv[2].
    SEALS = '''
import json, pathlib, sys
import tools
folder = pathlib.Path("tmp/mod/linkmap")
folder.mkdir(parents=True, exist_ok=True)
(folder / "below.json").write_text("{}\\n")
problem = sys.argv[2] or None
(folder / "below.record.json").write_text(json.dumps({"version": 3, "problem": problem}))
print("typecheck: 0 kind mismatches")
'''

    def setUp(self) -> None:
        super().setUp()
        self.tree = build(self.root, Declared('mod', parent='core', mod='M2.esp'))
        self.problem = ''

    def commands(self, script: str = CHECK) -> dict[str, list[str]]:
        return {'mod:typecheck': [sys.executable, '-c', self.SEALS, str(self.plugin),
                                  self.problem]}

    def test_a_check_whose_below_record_cannot_vouch_runs_again(self) -> None:
        self.problem = 'the repository root changed during the chain'
        first = self.row(self.run_checks())
        self.assertEqual(first['stored'], True)
        second = self.row(self.run_checks())
        self.assertIsNone(second['reused_from'])
        self.assertEqual(second['cache'], 'its below record cannot vouch: '
                                          'the repository root changed during the chain')

    def test_a_check_whose_below_record_vouches_is_reused(self) -> None:
        self.run_checks()
        second = self.row(self.run_checks())
        self.assertEqual((second['reused_from'], second['cache']), ('run1', 'hit'))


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

    def test_topics_keys_the_latest_registry_as_git_reads_it(self) -> None:
        from fixture_layers import isolated_git_env
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            env = isolated_git_env()
            layout = build(root, Declared('core', masters=['M'], plugins=[('core', 'M')]))
            path = layout.place('core', 'topics')
            command = ['just', '_topics', 'core']

            def git(*args: str) -> str:
                return subprocess.check_output(['git', *args], cwd=root, env=env,
                                               text=True).strip()

            git('init', '-q')
            write(path, 'first\n')
            git('add', '.')
            git('commit', '-qm', 'release')
            commit = git('rev-parse', 'HEAD')
            # A moving name lets Git return another file without a table edit;
            # only the last release's registry is read.
            write(layout.place('core', 'releases'), '# layer\tversion\tsha256\tnote\n'
                  f'core\t1\taa\tbuilt from {commit}\n'
                  'core\t2\tbb\tbuilt from HEAD\n')
            latest = cache.declared('topics', root, env, command)
            self.assertEqual(list(latest['shipped topics']),
                             [f'HEAD:{path.relative_to(root).as_posix()}'])
            write(path, 'second\n')
            self.assertEqual(cache.declared('topics', root, env, command), latest)
            git('commit', '-qam', 'another registry')
            self.assertNotEqual(cache.declared('topics', root, env, command), latest)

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
            write(art / 'Textures' / 'b.dds', 'b')  # untracked: the archive skips it
            self.assertEqual(cache.declared('build', root, env, command), before)
            write(art / 'Textures' / 'a.dds', 'changed')
            changed = cache.declared('build', root, env, command)
            self.assertNotEqual(changed, before)
            subprocess.run(['git', 'add', 'Textures/b.dds'], cwd=art, env=env, check=True)
            self.assertNotEqual(cache.declared('build', root, env, command), changed)

    def test_build_outputs_are_its_files_the_staged_assets_and_the_copies(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            layout = build(root, Declared('core', masters=['M'], plugins=[('core', 'M')]))
            write(layout.out('core') / 'core.esp', 'x')
            write(layout.out('core') / 'core.cel', 'x')
            # A file the build does not make, which another job may write.
            write(layout.out('core') / 'Gone.esp', 'x')
            write(layout.tmp('core') / 'bsa-data' / 'Textures' / 'a.dds', 'a')
            # The errata build's plugin, which it writes after the build.
            write(layout.place('core', 'errata'), '')
            errata = layout.out('core') / f"{layout.errata_plugin('core')}.esp"
            write(errata, 'x')
            self.assertEqual(runner.declared_outputs(layout, 'core', runner.ERRATA_BUILD),
                             {str(errata)})
            with patch.dict(os.environ, {'OPENMW_DATA': '/data'}):
                found = runner.declared_outputs(layout, 'core', 'build')
            made = ['core.esp', 'core.top', 'core.cel', 'core.mrk',
                    f"{layout.layer('core').release}.bsa"]
            self.assertEqual(found, {*(str(layout.out('core') / n) for n in made),
                                     *(f'/data/{n}' for n in made),
                                     str(layout.tmp('core') / 'bsa-data/Textures/a.dds'),
                                     # A joined plugin the build may leave in place.
                                     str(layout.tmp('core') / 'core.json')})
            self.assertEqual(runner.declared_outputs(layout, 'core', 'typecheck'), set())

    def test_align_outputs_are_the_dumps_and_every_product_it_may_keep(self) -> None:
        # A run leaves a product whose bytes are there already unwritten
        # (tools/tree/align.py#publish), so only the declaration holds it.
        from tools.tree import align
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            layout = build(root, Declared('core', masters=['M'], plugins=[('core', 'M')]))
            aligned = str(layout.aligned('core'))
            self.assertEqual(runner.declared_outputs(layout, 'core', 'align'),
                             {str(layout.english('M')),
                              *(align.product_path(aligned, n) for n in align.PRODUCTS)})

    def test_only_hits_that_use_a_changed_tool_invalidate_the_run(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            tool = write(root / 'bin' / 'ffprobe', '#!/bin/sh\nexit 0\n')
            tool.chmod(0o755)
            env = {'PATH': str(tool.parent)}
            hashes = cache.Hashes(root)
            with patch.object(cache, 'declared', return_value={}):
                for name in ('typecheck', 'videos', 'mod:spell', cache.UNIT):
                    sample = cache.sampled(name, root, env, [], hashes)
                    with patch.object(cache, 'programs', wraps=cache.programs) as resolve:
                        self.assertEqual(cache.sampled(name, root, env, []), sample)
                    self.assertEqual(set(resolve.call_args.args[2]),
                                     set(sample['programs']) & set(cache.PROGRAMS))
                    tools = sample['programs']
                    self.assertEqual('ffprobe' in tools, name in ('videos', cache.UNIT))
                    self.assertEqual('hunspell' in tools, name in ('mod:spell', cache.UNIT))
            write(tool, '#!/bin/sh\nexit 1\n')
            hits = {'typecheck': env['PATH']}
            self.assertEqual(hashes.changed_programs(hits), [])
            hits['videos'] = env['PATH']
            self.assertEqual(hashes.changed_programs(hits), ['program ffprobe'])

    def test_videos_keys_on_the_videos_its_table_names(self) -> None:
        # ffprobe reads each named video out of every trace's sight.
        self.assertIn('ffprobe', cache.SPAWNS['videos'])
        self.assertIn('ffprobe', cache.PROGRAMS)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            layout = build(root, Declared('core', masters=['M'], plugins=[('core', 'M')]))
            row = 'a.bik\t1\t0\tHi\tHola\tsource\t25\t'
            write(layout.place('core', 'video') / 'videos.tsv',
                  '\t'.join(('video', 'line', 'start', 'english', 'spanish',
                             'english_source', 'character', 'note')) + f'\n{row}\n')
            data = root / 'data'
            write(data / 'Video' / 'a.bik', 'a')
            write(data / 'Video' / 'b.bik', 'b')
            env = {'MW_DATA': str(data)}
            command = ['python3', '-m', 'tools.checks.videos', '--layer', 'core']
            before = cache.declared('videos', root, env, command)
            write(data / 'Video' / 'b.bik', 'unnamed')
            self.assertEqual(cache.declared('videos', root, env, command), before)
            write(data / 'Video' / 'a.bik', 'changed')
            self.assertNotEqual(cache.declared('videos', root, env, command), before)

    def test_spell_keys_on_dictionaries_outside_the_store(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            env = {'PATH': os.environ.get('PATH', ''), 'DICPATH': str(root / 'dicts'),
                   'HOME': str(root / 'home')}
            before = cache.declared('spell', root, env)
            self.assertEqual(cache.declared('spell', root / 'slot-1', env),
                             cache.declared('spell', root / 'slot-2', env))
            write(root / 'dicts' / 'es_ES.dic', '1\nhola\n')
            after = cache.declared('spell', root, env)
            self.assertNotEqual(after, before)
            write(root / 'home' / '.hunspell_es_ES', 'palabra\n')
            spanish = cache.declared('spell', root, env)
            self.assertNotEqual(spanish, after)
            # A mod layer's run asks en_US too (TOOL-0779).
            write(root / 'dicts' / 'en_US.dic', '1\nhello\n')
            english = cache.declared('spell', root, env)
            self.assertNotEqual(english, spanish)
            write(root / 'home' / '.hunspell_en_US', 'Remyn\n')
            self.assertNotEqual(cache.declared('spell', root, env), english)


class RecipeProgramTests(unittest.TestCase):
    """A program a check's recipe starts from its shell is out of every
    trace's sight: only the ones whose inputs the key holds may appear."""

    # Beyond these, the programs each recipe may start; their inputs are in
    # every key through the fingerprint (tes3conv and the masters).
    PLAIN = frozenset({'python3', 'mkdir', 'just', 'dirname', 'paste'})
    # The build's: tes3conv reads what its job wrote; the archive tool
    # what tools/build/bsa.py staged from the assets `cache.declared`
    # lists; and its outputs are declared
    # (tools/checks/runner.py#declared_outputs).
    DECLARED: dict[str, frozenset[str]] = {
        'align': frozenset({'tes3conv'}),
        'build': frozenset({'tes3conv', 'dream_archivetool', 'git', 'rm', 'chmod',
                            'cp', 'mv', 'basename', 'tail', 'head'})}
    # Shell words that lead into a command, and builtins that start none.
    WORDS = frozenset({'if', 'then', 'else', 'fi', 'while', 'do', 'done', 'for', 'in',
                       '!', '{', '}', 'exec'})
    BUILTINS = frozenset({'set', 'read', 'echo', 'exit', '[', 'test', 'true', 'local',
                          'export', 'shopt', 'printf', 'cd', 'command', 'unset',
                          'declare'})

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

    @unittest.skipUnless(shutil.which('just'), 'just is not installed')
    def test_imported_commands_only_add_recipes(self) -> None:
        # Build records key the root file alone. An imported setting or
        # variable could change a build without changing that file.
        def dump(root: Path) -> JsonObject:
            data: JsonObject = json.loads(subprocess.check_output(
                ['just', '--dump', '--dump-format', 'json'], cwd=root))
            data.pop('source', None)
            return data

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            shutil.copy(ROOT / 'justfile', root)
            write(root / 'tools/commands.just', '')
            build = dump(root)
        full = dump(ROOT)
        for recipe, body in build['recipes'].items():
            self.assertEqual(full['recipes'][recipe], body)
        self.assertEqual({**full, 'recipes': build['recipes']}, build)

    def test_check_recipes_start_only_programs_the_key_covers(self) -> None:
        if shutil.which('just') is None:
            self.skipTest('just is not installed')
        dump = json.loads(subprocess.run(['just', '--dump', '--dump-format', 'json'],
                                         cwd=ROOT, capture_output=True, check=True).stdout)
        recipes = dump['recipes']
        variables = {name: value['value'] for name, value in dump['assignments'].items()}
        for name, command in runner.commands_for('core').items():
            if command[0] != 'just':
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
        recipes = self.PLAIN.union(*self.DECLARED.values())
        self.assertLessEqual(recipes, set(cache.SHARED_PROGRAMS))
        for name, tools in cache.SPAWNS.items():
            for tool in tools:
                self.assertIn(tool, cache.PROGRAMS)
                self.assertTrue(cache.uses_program(name, tool))
                self.assertTrue(cache.uses_program(cache.UNIT, tool))

    def test_the_parser_sees_a_new_program(self) -> None:
        body = [['rsync -a "$x" "$y"'], ['L=$(', [['variable', 'layout']], ' layer "a")'],
                ['echo done; set -e'], ['python3 scripts/x.py']]
        self.assertEqual(self.programs(body, {'layout': 'python3 -m tools.layout'}),
                         {'rsync', 'python3', 'python3 outside tools'})


class UnitReuseTests(CacheFixture):
    """TOOL-0790: a passing unit-test result is reused under its declared
    key by `--reuse` alone; a failing one never is."""

    TESTS = ('import pathlib; pathlib.Path("tmp/units.log").open("a").write("ran\\n"); '
             'print("Ran 1 test")')

    def setUp(self) -> None:
        super().setUp()
        write(self.root / 'tools' / 'driver.cpp', 'int main() {}\n')

    def units(self, reuse: bool = True, exit_code: int = 0, layer: str = 'core') -> JsonObject:
        self.runs += 1
        out = self.root / 'receipts' / f'run{self.runs}'
        script = self.TESTS + (f'; raise SystemExit({exit_code})' if exit_code else '')
        with contextlib.redirect_stdout(io.StringIO()):
            return runner.execute(self.tree, layer, out, self.commands(),
                                  [sys.executable, '-c', script], reuse=reuse)

    def ran(self) -> int:
        return (self.root / 'tmp' / 'units.log').read_text().count('ran')

    def test_replacing_ffprobe_reruns_units_but_keeps_typecheck(self) -> None:
        tool = write(self.root / 'bin' / 'ffprobe', '#!/bin/sh\nexit 0\n')
        tool.chmod(0o755)
        with patch.dict(os.environ, PATH=f"{tool.parent}{os.pathsep}{os.environ['PATH']}"):
            self.units()
            write(tool, '#!/bin/sh\nexit 1\n')
            result = self.units()
        self.assertEqual(result['unit_tests']['cache'], 'program changed: ffprobe')
        self.assertEqual(self.row(result)['cache'], 'hit')

    def test_a_passing_run_is_reused_and_names_its_receipt(self) -> None:
        first = self.units()
        self.assertEqual(first['unit_tests']['stored'], True)
        second = self.units()
        row = second['unit_tests']
        self.assertEqual((row['reused_from'], row['cache']), ('core/run1', 'hit'))
        self.assertTrue(row['passed'])
        self.assertTrue(second['passed'])
        self.assertEqual(self.ran(), 1)
        self.assertNotIn('seconds', row)
        self.assertEqual((self.root / 'receipts/run2/unit-tests.stdout.log').read_text(),
                         'Ran 1 test\n')
        # A ratchet refuses it, as it refuses a reused check.
        self.assertEqual(runner.reused(second), 2)

    def test_unit_key_keeps_fingerprints_and_files_after_records(self) -> None:
        from tools.mods import source
        tree = build(self.root, Declared('core', masters=['M'], plugins=[('core', 'M')]),
                     Declared('ed', parent='core', mod='Mod.esp'))
        path = tree.place('ed', 'mod-source')
        source.write_pin(path, source.Pin('Mod.esp', 'page', '1', 'hash', 1, 'notes.txt',
                                         {'Header': 'first'}))
        before = cache.declared(cache.UNIT, self.root, dict(os.environ))['layer files']
        path.write_text(path.read_text().replace('first', 'other'))
        after = cache.declared(cache.UNIT, self.root, dict(os.environ))['layer files']
        self.assertNotEqual(before, after)
        extra = write(tree.source('ed') / 'Data/title.txt', 'title')
        path.write_text(path.read_text() + '\n[files]\n"Data/title.txt" = "sha"\n')
        self.assertIn(str(extra.relative_to(self.root)), cache.layer_files(self.root))

    def test_layers_share_one_pass_and_a_failure_expires_it_for_both(self) -> None:
        from tools.mods import source
        self.tree = build(self.root, Declared('core', masters=['M'], plugins=[('core', 'M')]),
                          Declared('ed', parent='core', mod='Mod.esp'))
        pin = source.Pin('Mod.esp', 'page', '1', 'hash', 1, 'notes.txt')
        source.write_pin(self.tree.place('ed', 'mod-source'), pin)
        home = self.tree.source('ed')
        write(home / pin.file, 'a')
        with patch.object(runner, 'fingerprint', return_value={'sources': {'ed': 'a'}}):
            self.units(layer='ed')
        self.assertEqual(self.units()['unit_tests']['reused_from'], 'ed/run1')
        write(home / pin.readme, 'new title')
        self.assertIsNone(self.units()['unit_tests']['reused_from'])
        write(home / pin.file, 'b')
        self.assertIsNone(self.units(layer='ed')['unit_tests']['reused_from'])
        failed = self.units(layer='ed', exit_code=1)
        self.assertEqual(failed['unit_tests']['cache'], 'command changed')
        self.assertFalse(failed['unit_tests']['passed'])
        self.assertFalse(failed['passed'])
        self.assertFalse(cache.entry_path(runner.cache_dir(self.tree, 'core'),
                                          runner.UNIT).exists())
        self.assertEqual(self.units()['unit_tests']['cache'], 'no entry')

    def test_core_link_edits_leave_the_unit_pass_current(self) -> None:
        self.units()
        write(self.tree.place('core', 'links'), '# changed manifest\n')
        self.assertEqual(self.units()['unit_tests']['cache'], 'hit')
        self.assertEqual(self.ran(), 1)

    def test_a_tool_file_of_any_suffix_misses(self) -> None:
        self.units()
        write(self.root / 'tools' / 'driver.cpp', 'int main() { return 0; }\n')
        row = self.units()['unit_tests']
        self.assertIsNone(row['reused_from'])
        self.assertEqual(row['cache'], 'declared inputs changed: files/tools/driver.cpp')
        self.assertEqual(self.ran(), 2)

    def test_a_new_test_file_misses(self) -> None:
        self.units()
        write(self.root / 'tests' / 'test_new.py', '')
        self.assertEqual(self.units()['unit_tests']['cache'],
                         'declared inputs changed: files/tests/test_new.py')

    def test_a_full_run_always_executes_them(self) -> None:
        self.units()
        row = self.units(reuse=False)['unit_tests']
        self.assertIsNone(row['reused_from'])
        self.assertNotIn('cache', row)
        self.assertEqual(self.ran(), 2)

    def test_a_pass_cannot_be_saved_if_a_tool_changes_during_the_suite(self) -> None:
        self.TESTS += '; pathlib.Path("tools/driver.cpp").write_text("changed")'
        row = self.units()['unit_tests']
        self.assertTrue(row['passed'])
        self.assertIn('moved', row['stored'])
        self.assertEqual(self.units()['unit_tests']['cache'], 'no entry')

    def test_a_changed_fingerprint_misses(self) -> None:
        self.units()
        with patch.object(runner, 'fingerprint', lambda *_a: {'python': 'other'}):
            self.assertEqual(self.units()['unit_tests']['cache'], 'outside inputs changed')


class UnitKeyTests(unittest.TestCase):
    """The real files the unit tests' key holds (cache.py#UNIT_PATHS,
    cache.py#layer_files) are there to read."""

    def test_every_key_path_names_a_tracked_file(self) -> None:
        listed = cache.unit_files(ROOT, dict(os.environ))
        for spec in cache.UNIT_PATHS:
            with self.subTest(spec=spec):
                self.assertTrue(any(p == spec or p.startswith(spec + '/') for p in listed),
                                spec)

    def test_the_real_layer_files_a_test_reads_are_there(self) -> None:
        from tools.layout import tree
        from tools.mods import guard
        layout, core = tree(), tree().root_id
        found = cache.declared(cache.UNIT, ROOT, dict(os.environ))['layer files']
        self.assertIsInstance(found, dict)
        present = {path for path, digest in found.items() if digest is not None}
        for path in (layout.place(core, 'buttons'), layout.place(core, 'leeme'),
                     layout.place(core, 'nexus') / 'description.bbcode',
                     layout.place(core, 'font').with_suffix('.ttf'),
                     layout.place(core, 'ratchet'), layout.place(core, 'deviations')):
            with self.subTest(path=path):
                self.assertIn(str(path.relative_to(layout.root)), present)
        self.assertTrue(any(path.endswith(guard.MENU) for path in present))
        self.assertTrue(any(path.endswith('.dds') for path in present))

    def test_new_button_art_changes_the_key(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            layout = build(root, Declared('core'))
            before = cache.declared(cache.UNIT, root, dict(os.environ))['layer files']
            write(layout.place('core', 'assets') / 'Textures' / 'menu_new.dds', 'x')
            after = cache.declared(cache.UNIT, root, dict(os.environ))['layer files']
        self.assertEqual(set(after) - set(before),
                         {str(Path(layout.place('core', 'assets') / 'Textures' / 'menu_new.dds')
                              .relative_to(root))})

    def test_the_link_oracle_inputs_count_a_local_engine_edit(self) -> None:
        from tools.links import link_oracle
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for name in link_oracle.ENGINE_SOURCES + link_oracle.ENGINE_HEADERS:
                write(root / link_oracle.REFERENCE / name, 'x\n')
            before = cache.oracle_inputs(root)
            if before is None:
                self.skipTest('no C++ compiler on PATH')
            write(root / link_oracle.REFERENCE / link_oracle.ENGINE_SOURCES[0], 'y\n')
            self.assertNotEqual(cache.oracle_inputs(root), before)
        self.assertIsNone(cache.oracle_inputs(Path('/nonexistent')))


if __name__ == '__main__':
    unittest.main()
