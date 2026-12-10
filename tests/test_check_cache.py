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

    def test_a_file_the_check_only_stated_misses_when_its_size_changes(self) -> None:
        # The sizes check read STATUS.md's size by stat alone and was
        # reused after the file grew: a stat's fields are an input.
        script = CHECK + 'pathlib.Path("rules/sized.txt").stat().st_size\n'
        write(self.root / 'rules' / 'sized.txt', 'x\n')
        self.run_checks(script=script)
        self.assertEqual(self.row(self.run_checks(script=script))['cache'], 'hit')
        write(self.root / 'rules' / 'sized.txt', 'longer\n')
        self.assertEqual(self.row(self.run_checks(script=script))['cache'],
                         'status changed: rules/sized.txt')

    def test_a_file_the_check_only_asked_exists_keeps_on_a_new_size(self) -> None:
        script = CHECK + 'pathlib.Path("rules/flag.txt").exists()\n'
        write(self.root / 'rules' / 'flag.txt', 'x\n')
        self.run_checks(script=script)
        write(self.root / 'rules' / 'flag.txt', 'longer\n')
        self.assertEqual(self.row(self.run_checks(script=script))['cache'], 'hit')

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
                                     str(layout.tmp('core') / 'bsa-data/Textures/a.dds')})
            self.assertEqual(runner.declared_outputs(layout, 'core', 'typecheck'), set())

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
