"""Reusing a check's result: the stale passes the reviews of the cache
found (tools/checks/cache.py). Apart from tests/test_check_cache.py so the
two run in parallel."""
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import py_compile
import subprocess
import sys
import unittest
from typing import Any
from unittest.mock import patch

from fixture_cache import CHECK, CacheFixture, JsonObject
from fixture_layers import write
import record_fixture
from tools.build import inputs
from tools.checks import cache, runner, zygote
from tools.repo import ROOT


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

    # A writer of tmp/<name>.txt, and a reader of tmp/a.txt and tmp/b.txt.
    WRITER = ('import pathlib, tools\n'
              'pathlib.Path("tmp/{0}.txt").write_text("{0}\\n")\n'
              'print("{1}")\n')
    READER = ('import pathlib, tools\n'
              'pathlib.Path("tmp/a.txt").read_text()\n'
              'pathlib.Path("tmp/b.txt").read_text()\n'
              'print("typecheck: 0 kind mismatches")\n')

    def run_race(self, commands: dict[str, list[str]], waits: tuple[str, ...] = (),
                 reuse: bool = True, tree: str | None = 'tree') -> JsonObject:
        """One run of `commands`, one job at a time in their order, with
        `typecheck` waiting for `waits`; `tree` None shuts the cache's gate
        (the run cannot name its tree)."""
        write(self.root / 'tmp' / 'a.txt', 'a\n')
        write(self.root / 'tmp' / 'b.txt', 'b\n')
        self.runs += 1

        def after_of(name: str, _active: dict[str, list[str]]) -> tuple[str, ...]:
            return waits if name == 'typecheck' else ()
        with contextlib.redirect_stdout(io.StringIO()), \
                patch.object(runner, 'workers', lambda: 1), \
                patch.object(runner, 'after_of', after_of), \
                patch.object(runner, 'past_times', lambda *_a: None), \
                patch.object(runner, 'worktree_tree', lambda *_a: tree):
            return runner.execute(self.tree, 'core', self.root / 'receipts' / f'race{self.runs}',
                                  commands, reuse=reuse)

    def test_a_check_names_every_writer_it_did_not_wait_for(self) -> None:
        # TOOL-0837: PO9's receipts named only the first racing writer, so
        # each missing wait took a run of its own to find.
        commands = {
            'glyphs': [sys.executable, '-c', self.WRITER.format('a', 'glyphs: 0 problems')],
            'reasons': [sys.executable, '-c',
                        self.WRITER.format('b', 'reasons: 0 problems, 0 rows')],
            'typecheck': [sys.executable, '-c', self.READER]}
        row = next(r for r in self.run_race(commands)['checks'] if r['name'] == 'typecheck')
        self.assertEqual(row['raced'], [
            'typecheck read tmp/a.txt, which glyphs writes, without waiting for it; '
            'add the wait in tools/checks/runner.py#after_of',
            'typecheck read tmp/b.txt, which reasons writes, without waiting for it; '
            'add the wait in tools/checks/runner.py#after_of'])

    def test_an_unordered_read_of_a_written_file_fails_the_run_cached_or_not(self) -> None:
        # TOOL-0853: a raced read only kept the check out of the cache, so
        # the run passed though its result hung on timing; and the cache's
        # gate (a known tree) hid it from a run that cannot use the cache.
        commands = {
            'glyphs': [sys.executable, '-c', self.WRITER.format('a', 'glyphs: 0 problems')],
            'typecheck': [sys.executable, '-c', self.READER]}
        for reuse, tree in ((True, 'tree'), (False, None)):
            with self.subTest(reuse=reuse, tree=tree):
                unordered = self.run_race(commands, reuse=reuse, tree=tree)
                rows = {r['name']: r for r in unordered['checks']}
                self.assertFalse(unordered['passed'])
                self.assertEqual(rows['typecheck']['status'], 'failed')
                self.assertIn('typecheck read tmp/a.txt, which glyphs writes',
                              rows['typecheck']['error'])
                self.assertTrue(rows['glyphs']['passed'])
                ordered = self.run_race(commands, ('glyphs',), reuse=reuse, tree=tree)
                self.assertTrue(ordered['passed'])
                self.assertNotIn('raced', ordered['checks'][1])
                if reuse:
                    self.assertIsNotNone(ordered['checks'][0]['reused_from'])
                    self.assertIsNone(ordered['checks'][1]['reused_from'])
                    # Both saved by the ordered run: reused, the pair still races.
                    again = self.run_race(commands)['checks']
                    self.assertIsNotNone(again[1]['reused_from'])
                    self.assertIn('which glyphs writes', again[1]['error'])
                    # The failed reader runs again beside the cached writer.
                    mixed = self.run_race(commands)['checks']
                    self.assertIsNotNone(mixed[0]['reused_from'])
                    self.assertIsNone(mixed[1]['reused_from'])
                    self.assertEqual(mixed[1]['error'], again[1]['error'])

    def test_a_failed_open_of_a_file_an_unordered_job_writes_races(self) -> None:
        # TOOL-0856: a probe that found no file hung on whether its writer
        # ran first, as a read does; reused, its entry's probe still races.
        commands = {
            'typecheck': [sys.executable, '-c',
                          'import pathlib, tools\n'
                          'try:\n    pathlib.Path("tmp/c.txt").read_text()\n'
                          'except OSError:\n    pass\n'
                          'print("typecheck: 0 kind mismatches")\n'],
            'glyphs': [sys.executable, '-c', self.WRITER.format('c', 'glyphs: 0 problems')]}
        expected = 'typecheck read tmp/c.txt, which glyphs writes'
        traced = {r['name']: r for r in self.run_race(commands)['checks']}
        self.assertIsNone(traced['typecheck']['reused_from'])
        self.assertIn(expected, traced['typecheck']['error'])
        # Alone, it saves its probe; with the writer again, reused, it races.
        (self.root / 'tmp' / 'c.txt').unlink()
        alone = self.run_race({'typecheck': commands['typecheck']})['checks'][0]
        self.assertEqual(alone['stored'], True)
        reused = {r['name']: r for r in self.run_race(commands)['checks']}
        self.assertIsNotNone(reused['typecheck']['reused_from'])
        self.assertIn(expected, reused['typecheck']['error'])

    def test_a_writer_that_cannot_vouch_still_counts_as_one(self) -> None:
        # TOOL-0837: a writer whose own trace cannot vouch (it read and
        # then rewrote its file, as `box-says` did) still wrote what the
        # reader read.
        commands = {
            'glyphs': [sys.executable, '-c',
                       'import pathlib, tools\n'
                       'path = pathlib.Path("tmp/a.txt")\n'
                       'path.write_text(path.read_text())\n'
                       'print("glyphs: 0 problems")\n'],
            'typecheck': [sys.executable, '-c', self.READER]}
        rows = {r['name']: r for r in self.run_race(commands)['checks']}
        self.assertEqual(rows['glyphs']['stored'], 'read and then rewrote tmp/a.txt')
        self.assertFalse(rows['typecheck']['passed'])
        self.assertIn('typecheck read tmp/a.txt, which glyphs writes', rows['typecheck']['error'])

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
        write(self.root / 'fixturemod.py', 'COUNT = 0\nMORE = 1\n')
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

    def test_replacing_a_program_after_reuse_fails_the_run(self) -> None:
        tool = write(self.root / 'bin' / 'tes3conv', '#!/bin/sh\nexit 0\n')
        tool.chmod(0o755)
        lookup = cache.lookup

        def replace(*args: Any, **kwargs: Any) -> tuple[JsonObject | None, str]:
            result = lookup(*args, **kwargs)
            write(tool, '#!/bin/sh\nexit 1\n')
            return result

        with patch.dict(os.environ, PATH=f"{tool.parent}{os.pathsep}{os.environ['PATH']}"):
            self.run_checks()
            with patch.object(cache, 'lookup', replace):
                receipt = self.run_checks()
            self.assertEqual(self.row(receipt)['cache'], 'hit')
            self.assertFalse(receipt['passed'])
            self.assertIn('program tes3conv', receipt['changed_inputs'])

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
        self.assertEqual(second['cache'], 'declared inputs changed: git ls-files')


class SecondReviewTests(CacheFixture):
    """Stale passes a second review found (TOOLING 440). A full
    `just check` never reuses a row, so these keep `just check-quick`,
    which a commit runs, from passing a stale result."""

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
        write(source, 'COUNT = 0\nMORE = 1\n')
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

    MISSING = CHECK + ('try:\n    open("tmp/missing.txt").read()\n'
                       'except OSError:\n    pass\n')

    def test_an_input_missing_all_along_still_saves(self) -> None:
        # TOOL-0856: an open of a missing file is a probe that saw none, so
        # the file appearing later misses.
        self.assertEqual(self.row(self.run_checks(script=self.MISSING))['stored'], True)
        self.assertEqual(self.row(self.run_checks(script=self.MISSING))['cache'], 'hit')
        write(self.root / 'tmp' / 'missing.txt', 'x\n')
        self.assertEqual(self.row(self.run_checks(script=self.MISSING))['cache'],
                         'probe changed: tmp/missing.txt')

    def test_a_check_that_found_no_file_and_then_wrote_it_saves_nothing(self) -> None:
        # Codex: the probe of a path the check writes is dropped as its
        # own, so a failed open needs its time; its next run would read
        # the file. A check that writes a file it never tried still saves.
        tries = self.MISSING + 'pathlib.Path("tmp/missing.txt").write_text("x\\n")\n'
        self.assertEqual(self.row(self.run_checks(script=tries))['stored'],
                         'found no tmp/missing.txt and then wrote it')
        (self.root / 'tmp' / 'missing.txt').unlink()
        writes = CHECK + 'pathlib.Path("tmp/missing.txt").write_text("x\\n")\n'
        self.assertEqual(self.row(self.run_checks(script=writes))['stored'], True)

    def test_a_file_that_appears_after_a_failed_open_saves_nothing(self) -> None:
        row = self.remembering(lambda: write(self.root / 'tmp' / 'missing.txt', 'x\n'),
                               self.MISSING)
        self.assertEqual(row['stored'], 'tmp/missing.txt changed after the check probed it')

    def test_the_check_recorder_keeps_a_failed_open_as_a_probe(self) -> None:
        # TOOL-0856: the build recorder did; the check recorder kept a read
        # and guessed from the folder's time whether the file was there.
        folder = self.root / 'trace-unit'
        missing = self.root / 'tmp' / 'missing.txt'
        with record_fixture.recording(folder, snap=False) as recorder:
            with self.assertRaises(OSError):
                open(missing).close()
        record = json.loads((folder / f'{recorder.pid}.json').read_text())
        self.assertNotIn(str(missing), record['reads'])
        self.assertEqual(record['probed'][str(missing)], 'stat:missing')

    def test_a_shebang_interpreter_is_keyed(self) -> None:
        write(self.root / 'justfile', 'a:\n    #!/usr/bin/env bash\n    true\n')
        found = inputs.programs(os.environ.get('PATH'), self.root, cache.PROGRAMS)
        self.assertIn('/usr/bin/env', found)
        self.assertIn('env bash', found)
        # Imported commands must use an interpreter the root already keys.
        keyed = inputs.interpreters(ROOT)
        for line in (ROOT / 'tools/commands.just').read_text().splitlines():
            if line.strip().startswith('#!'):
                self.assertIn(line.strip()[2:].split(), keyed)


if __name__ == '__main__':
    unittest.main()


class HashesTests(unittest.TestCase):
    """What `cache.Hashes` remembers within one run."""

    def setUp(self) -> None:
        import tempfile
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        write(self.root / 'scan' / 'a.json', '[]')

    def test_a_listing_is_remembered_by_its_directory_stat(self) -> None:
        hashes = cache.Hashes(self.root)
        with patch.object(cache, 'RACY_NS', -10**18):
            first = hashes.listing('scan')
            with patch.object(cache.Hashes, '_listing', side_effect=AssertionError):
                self.assertEqual(hashes.listing('scan'), first)
            write(self.root / 'scan' / 'b.json', '[]')
            self.assertNotEqual(hashes.listing('scan'), first)

    def test_a_directory_changed_just_now_is_listed_again(self) -> None:
        hashes = cache.Hashes(self.root)
        first = hashes.listing('scan')
        with patch.object(cache.Hashes, '_listing', return_value='again') as listed:
            self.assertEqual(hashes.listing('scan'), 'again')
        self.assertNotEqual(first, 'again')
        listed.assert_called_once()

    def test_a_seeded_kind_stands_and_others_are_measured(self) -> None:
        (self.root / 'link').symlink_to('scan/a.json')
        status = 'stat:file:1:2:3:4'
        hashes = cache.Hashes(self.root, regular={'seeded': status})
        self.assertEqual(hashes.status('seeded', status), status)
        self.assertEqual(hashes.status('seeded', 'l' + status), 'l' + status)
        self.assertEqual(hashes.status('link', 'l' + status), 'lstat:link')
        self.assertEqual(hashes.kind('seeded'), 'file')
        self.assertEqual(hashes.kind('scan'), 'dir')
        self.assertEqual(hashes.kind('scan/a.json'), 'file')
        self.assertEqual(hashes.kind('link'), 'link:scan/a.json:file')
        self.assertIsNone(hashes.kind('absent'))
        (self.root / 'dangling').symlink_to('absent')
        self.assertEqual(hashes.kind('dangling'), 'link:absent:missing')
