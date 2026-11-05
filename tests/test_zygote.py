"""The loader process: which commands fork, and that a forked check's
logs, exit and end match a subprocess's (tools/checks/zygote.py)."""
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from typing import Any, TypeAlias
from unittest.mock import patch

from fixture_layers import Declared, build, write
from tools.build import outputs
from tools.checks import runner, zygote
from tools.layout import LAYERS_DIR
from tools.tree import shared
from tools.repo import ROOT

JsonObject: TypeAlias = dict[str, Any]

# Fixture modules, importable in the loader because it runs in the root.
HELLO = '''
import sys
print("out", sys.argv[1:])
print("err line", file=sys.stderr)
'''
FAIL = 'import sys\nprint("failing")\nsys.exit(3)\n'
SLEEP = 'import time\ntime.sleep(60)\n'
# Writes its pid to the file its argument names, then sleeps.
PID = 'import os, sys, time\nopen(sys.argv[1], "w").write(str(os.getpid()))\ntime.sleep(60)\n'
# Counts its runs in runs.txt, then exits as its argument says: a number,
# or "kill" to end by SIGKILL.
COUNTED = '''
import os, pathlib, signal, sys
with open("runs.txt", "a") as runs:
    runs.write("run\\n")
print("counted", sys.argv[1])
if sys.argv[1] == "kill":
    os.kill(os.getpid(), signal.SIGKILL)
sys.exit(int(sys.argv[1]))
'''


def gone(pid: int) -> bool:
    """Whether the process has ended and been reaped, within a few seconds
    (an orphan is reaped by init)."""
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        time.sleep(0.05)
    return False


class WordsTests(unittest.TestCase):
    def test_layout_queries_and_arguments_are_filled_in(self) -> None:
        found = zygote.words('python3 -m tools.a "$(python3 -m tools.layout tmp core)" "$@"',
                             ('one', 'two words'), lambda argv: f'tmp/{argv[-1]} "q"')
        self.assertEqual(found, ['python3', '-m', 'tools.a', 'tmp/core "q"', 'one',
                                 'two words'])

    def test_plain_lines(self) -> None:
        self.assertTrue(zygote.plain(['mkdir -p tmp/a', 'python3 -m tools.x --y'], ()))
        self.assertTrue(zygote.plain(['python3 -m tools.x "$(python3 -m tools.layout tmp)"'],
                                     ()))
        for lines in ([], ['python3 -m tools.x | tee log'], ['@python3 -m tools.x'],
                      ['python3 -m tools.x', 'mkdir -p a'], ['python3 -m other.x'],
                      ['rm -rf tmp', 'python3 -m tools.x'], ['python3 -m tools.x $HOME'],
                      ['python3 -m tools.x; true'], ['python3 -m tools.x "unclosed']):
            with self.subTest(lines=lines):
                self.assertFalse(zygote.plain(lines, ()))


@unittest.skipUnless(shutil.which('just'), 'just is not installed')
class PlanTests(unittest.TestCase):
    JUSTFILE = '''export FIXTURE_EXPORT := "exported value"

plain:
    mkdir -p tmp/a
    python3 -m tools.layout tmp core

piped:
    python3 -m tools.layout tmp core | cat

quiet:
    @python3 -m tools.layout tmp core

ignored:
    -python3 -m tools.layout tmp core

[no-cd]
elsewhere:
    python3 -m tools.layout tmp core

needs: plain
    python3 -m tools.layout tmp core

shebang:
    #!/bin/sh
    python3 -m tools.layout tmp core

[positional-arguments]
passes *args:
    python3 -m tools.layout "$@"

unpositional *args:
    python3 -m tools.layout {{args}}
'''

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        write(self.root / 'justfile', self.JUSTFILE)
        self.recipes, self.exported = zygote.recipes(self.root)

    def plan(self, *command: str) -> zygote.Plan | None:
        return zygote.plan(list(command), self.root, self.recipes)

    def test_exported_variables_carry_their_values(self) -> None:
        self.assertEqual(self.exported, {'FIXTURE_EXPORT': 'exported value'})

    def test_plain_recipe_forks_with_its_echo(self) -> None:
        self.assertEqual(self.plan('just', 'plain'), zygote.Plan(
            ('mkdir -p tmp/a', 'python3 -m tools.layout tmp core'), (), True))
        self.assertEqual(self.plan('just', 'passes', 'tmp', 'a b'), zygote.Plan(
            ('python3 -m tools.layout "$@"',), ('tmp', 'a b'), True))
        self.assertEqual(self.plan('just', 'unpositional', 'tmp'), zygote.Plan(
            ('python3 -m tools.layout tmp',), (), True))

    def test_python_command_forks_without_echo(self) -> None:
        self.assertEqual(self.plan('python3', '-m', 'tools.x', 'a b'),
                         zygote.Plan(("python3 -m tools.x 'a b'",), (), False))

    def test_other_commands_run_as_subprocesses(self) -> None:
        for command in (('just', 'piped'), ('just', 'quiet'), ('just', 'ignored'),
                        ('just', 'elsewhere'), ('just', 'needs'),
                        ('just', 'shebang'), ('just', 'missing'), ('just',),
                        ('python3', '-m', 'other.x'), ('python3', '-c', 'pass'),
                        ('hunspell', '-l')):
            with self.subTest(command=command):
                self.assertIsNone(self.plan(*command))
        self.assertIsNone(zygote.plan(['just', 'plain'], self.root, None))

    def test_settings_that_change_a_line_stop_forking(self) -> None:
        for setting in ('set quiet', 'set export', 'set dotenv-load', 'set positional-arguments',
                        "set shell := ['python3', '-c']", "set working-directory := 'tmp'"):
            with self.subTest(setting=setting):
                write(self.root / 'justfile', setting + '\n\n' + self.JUSTFILE)
                self.assertEqual(zygote.recipes(self.root), (None, {}))
        write(self.root / 'justfile', "set shell := ['bash', '-euo', 'pipefail', '-c']\n\n"
              + self.JUSTFILE)
        self.assertIsNotNone(zygote.recipes(self.root)[0])

    def test_no_justfile_gives_no_recipes(self) -> None:
        with tempfile.TemporaryDirectory() as empty, \
                patch.object(zygote.subprocess, 'run',
                             side_effect=subprocess.CalledProcessError(1, 'just')):
            self.assertEqual(zygote.recipes(Path(empty)), (None, {}))


class SharedStoreTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name).resolve() / 'plugin.json'
        self.path.write_text('[{"id": "a"}]')
        for patcher in (patch.dict(shared._PLUGINS, clear=True),
                        patch.object(shared, '_TAKEN', set()),
                        patch.object(shared.trace, 'RECORDER', None)):
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_the_first_ask_takes_the_stored_value_and_later_ones_read(self) -> None:
        shared.preload_plugins([str(self.path)])
        first = shared.parsed(self.path)
        self.assertIs(first, shared._PLUGINS[str(self.path)][1])
        first.append('changed by the caller')
        self.assertEqual(shared.parsed(self.path), [{'id': 'a'}])

    def test_a_changed_file_is_read_again(self) -> None:
        shared.preload_plugins([str(self.path)])
        self.path.write_text('[{"id": "b"}]')
        self.assertEqual(shared.parsed(self.path), [{'id': 'b'}])

    def test_a_taken_value_counts_as_a_read(self) -> None:
        shared.preload_plugins([str(self.path)])
        marks: list[tuple[str, str]] = []

        class Recorder:
            def mark(self, kind: str, path: str) -> None:
                marks.append((kind, path))
        with patch.object(shared.trace, 'RECORDER', Recorder()):
            shared.parsed(self.path)
        self.assertEqual(marks, [('reads', str(self.path))])

    def test_a_broken_file_is_left_to_the_check(self) -> None:
        self.path.write_text('[')
        shared.preload_plugins([str(self.path), str(self.path.with_name('missing.json'))])
        self.assertEqual(shared.stored(), [])
        with self.assertRaises(ValueError):
            shared.parsed(self.path)


class ParseCacheTests(unittest.TestCase):
    """TOOL-0590: a plugin file's parse is kept by the sha256 of its bytes,
    so a hit is what `json.loads` of the bytes read gives, and an edit is a
    miss."""

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.path = write(self.root / LAYERS_DIR / 'core/plugins/P/01_A.json',
                          '[{"id": "a", "n": 1.5, "t": "año"}]\n')
        self.cache = self.root / 'tmp/parsed'
        for patcher in (patch.object(shared, 'LAYERS', str(self.root / LAYERS_DIR) + os.sep),
                        patch.dict(os.environ, {shared.trace.BUILD_ENV: ''}),
                        patch.object(shared, 'CACHE', self.cache),
                        patch.object(shared, '_PRUNED', False),
                        patch.object(shared.trace, 'RECORDER', None)):
            patcher.start()
            self.addCleanup(patcher.stop)

    def entries(self) -> list[str]:
        return sorted(p.name for p in self.cache.glob('*.marshal'))

    def test_a_hit_is_the_parse_of_the_bytes_read(self) -> None:
        data = self.path.read_bytes()
        first = shared.read_json(self.path)
        self.assertEqual(self.entries(), [shared.entry(data).name])
        self.assertTrue(shared.entry(data).name.startswith(hashlib.sha256(data).hexdigest()))
        with patch.object(shared.json, 'loads', side_effect=AssertionError('parsed again')):
            again = shared.read_json(self.path)
        self.assertEqual(again, json.loads(data))
        self.assertEqual(again, first)
        # Each call is a fresh object a caller may change.
        again.append('changed by the caller')
        self.assertEqual(shared.read_json(self.path), json.loads(data))

    def test_an_edited_file_misses(self) -> None:
        shared.read_json(self.path)
        self.path.write_text('[{"id": "b"}]')
        self.assertEqual(shared.read_json(self.path), [{'id': 'b'}])
        self.assertEqual(len(self.entries()), 2)

    def test_a_file_outside_the_layers_is_not_kept(self) -> None:
        other = write(self.root / 'elsewhere.json', '[1]')
        self.assertEqual(shared.read_json(other), [1])
        self.assertFalse(self.cache.exists())

    def test_a_broken_entry_is_parsed_again(self) -> None:
        data = self.path.read_bytes()
        shared.read_json(self.path)
        shared.entry(data).write_bytes(b'not marshal')
        self.assertEqual(shared.read_json(self.path), json.loads(data))

    def test_a_broken_file_raises_as_json_load_does(self) -> None:
        self.path.write_text('[')
        with self.assertRaises(ValueError):
            shared.read_json(self.path)
        self.assertEqual(self.entries(), [])

    def test_pruning_keeps_every_entry_a_live_record_names(self) -> None:
        names = []
        for n in range(6):
            data = f'[{n}]'.encode()
            shared.save(shared.entry(data), [n])
            old = time.time() - 1000 + n
            os.utime(shared.entry(data), (old, old))
            names.append(shared.entry(data).name)
        # The oldest is one a mod's record read; the next oldest none is.
        write(self.root / 'tmp/ed/Ed.record.json', json.dumps(
            {'files': {f'tmp/parsed/{names[0]}': ['sha', None]}}))
        with patch.object(shared, 'KEEP', 4):
            self.path.write_text('[{"id": "new"}]')
            shared.read_json(self.path)
        kept = self.entries()
        self.assertIn(names[0], kept)
        self.assertNotIn(names[1], kept)
        self.assertIn(shared.entry(self.path.read_bytes()).name, kept)
        self.assertLessEqual(len(kept), 4)

    def test_a_chain_step_takes_only_an_entry_older_than_the_chain(self) -> None:
        # Regression: the check runner's loader wrote entries beside the
        # build jobs, and a step that read one could not vouch for it
        # (the seal saw a source made during the chain).
        self.assertEqual(shared.STARTED, outputs.STARTED)
        data = self.path.read_bytes()
        expected = json.loads(data)
        shared.read_json(self.path)
        made = shared.entry(data).stat()
        chain = {shared.trace.BUILD_ENV: str(self.root / 'trace')}
        loads = patch.object(shared.json, 'loads', side_effect=shared.json.loads)
        with patch.dict(os.environ, {**chain, shared.STARTED: str(made.st_ctime_ns + 1)}), \
                loads as parsed:
            self.assertEqual(shared.read_json(self.path), expected)
            self.assertEqual(parsed.call_count, 0)
        with patch.dict(os.environ, {**chain, shared.STARTED: str(made.st_ctime_ns)}), \
                loads as parsed:
            self.assertEqual(shared.read_json(self.path), expected)
            self.assertEqual(parsed.call_count, 1)
        after = shared.entry(data).stat()
        self.assertEqual((after.st_ino, after.st_ctime_ns), (made.st_ino, made.st_ctime_ns))

    def test_a_build_step_never_writes_lists_or_prunes_the_cache(self) -> None:
        # Regression (Codex review of TOOL-0590): the build recorder is no
        # `trace.RECORDER`, so a chain step that missed pruned: its record
        # held the cache's listing and, past `KEEP`, every build record.
        for n in range(3):
            shared.save(shared.entry(f'[{n}]'.encode()), [n])
        before = self.entries()
        write(self.root / 'tmp/ed/Ed.record.json', json.dumps({'files': {}}))
        folder = self.root / 'trace'
        folder.mkdir()
        script = ('import sys\nfrom pathlib import Path\nfrom tools.tree import shared\n'
                  'shared.LAYERS, shared.CACHE, shared.KEEP = sys.argv[1], Path(sys.argv[2]), 0\n'
                  'print(shared.read_json(sys.argv[3]))\n')
        env = {**os.environ, shared.trace.BUILD_ENV: str(folder),
               shared.STARTED: str(time.time_ns())}
        env.pop('TES3ES_TRACE', None)
        done = subprocess.run([sys.executable, '-c', script, shared.LAYERS, str(self.cache),
                               str(self.path)], cwd=ROOT, env=env, capture_output=True,
                              text=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.entries(), before)
        (made,) = [json.loads(p.read_text()) for p in folder.glob('*.json')]
        cache = str(self.cache)
        touched = [path for kind in ('listed', 'writes', 'made', 'removed', 'saw')
                   for path in made.get(kind, {}) if path.startswith(cache)]
        self.assertEqual(touched, [])
        self.assertFalse([path for path in made['reads'] if path.endswith('record.json')])

    def test_a_check_process_never_writes_or_prunes(self) -> None:
        for n in range(6):
            shared.save(shared.entry(f'[{n}]'.encode()), [n])
        before = self.entries()

        class Recorder:
            def mark(self, kind: str, path: str) -> None:
                pass
        with patch.object(shared, 'KEEP', 2), \
                patch.object(shared.trace, 'RECORDER', Recorder()):
            self.assertEqual(shared.read_json(self.path), json.loads(self.path.read_bytes()))
        self.assertEqual(self.entries(), before)


class FixtureRoot(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.tree = build(self.root, Declared('core', masters=['M'], plugins=[('core', 'M')]))
        write(self.tree.plugin_dirs('core')[0] / 'dialogue.json', '[]')
        for name, source in (('fixhello', HELLO), ('fixfail', FAIL), ('fixsleep', SLEEP),
                             ('fixcounted', COUNTED), ('fixpid', PID)):
            write(self.root / f'{name}.py', source)
        self.env = dict(os.environ, PYTHONPATH=str(ROOT), TES3ES_NO_GC='1')
        self.env.pop(runner.cache.TRACE, None)


class LoaderTests(FixtureRoot):
    def setUp(self) -> None:
        super().setUp()
        self.loader = zygote.Loader(self.root, 'core', self.env, self.root / 'loader.log')
        self.addCleanup(self.loader.stop)

    def run_child(self, name: str, steps: zygote.Plan) -> zygote.Child:
        return self.loader.run(name, steps, self.root / f'{name}.out', self.root / f'{name}.err',
                               self.env, english_needed=False)

    def logs(self, name: str) -> tuple[bytes, bytes]:
        return (self.root / f'{name}.out').read_bytes(), (self.root / f'{name}.err').read_bytes()

    def test_a_forked_check_writes_the_logs_a_subprocess_writes(self) -> None:
        child = self.run_child('hello', zygote.Plan(('python3 -m fixhello a "b c"',), (), False))
        self.assertEqual(child.wait(), 0)
        plain = subprocess.run(['python3', '-m', 'fixhello', 'a', 'b c'], cwd=self.root,
                               env=self.env, capture_output=True)
        self.assertEqual(self.logs('hello'), (plain.stdout, plain.stderr))

    def test_a_recipe_echoes_its_lines_and_makes_its_folders(self) -> None:
        steps = zygote.Plan(('mkdir -p tmp/made', 'python3 -m fixhello "$@"'), ('x',), True)
        self.assertEqual(self.run_child('recipe', steps).wait(), 0)
        out, err = self.logs('recipe')
        self.assertEqual(out, b"out ['x']\n")
        self.assertEqual(err, b'mkdir -p tmp/made\npython3 -m fixhello "$@"\nerr line\n')
        self.assertTrue((self.root / 'tmp' / 'made').is_dir())

    def test_exit_codes_and_signals_come_back(self) -> None:
        self.assertEqual(self.run_child('fail', zygote.Plan(('python3 -m fixfail',), (),
                                                            False)).wait(), 3)
        missing = self.run_child('missing', zygote.Plan(('python3 -m fixmissing',), (), False))
        self.assertEqual(missing.wait(), 1)
        self.assertIn(b'fixmissing', self.logs('missing')[1])
        child = self.run_child('sleep', zygote.Plan(('python3 -m fixsleep',), (), False))
        assert child.pid is not None
        os.kill(child.pid, signal.SIGKILL)
        self.assertEqual(child.wait(), -signal.SIGKILL)

    def test_stop_ends_every_child(self) -> None:
        child = self.run_child('sleep', zygote.Plan(('python3 -m fixsleep',), (), False))
        assert child.pid is not None
        self.loader.stop()
        self.assertIsNone(child.wait())
        self.assertTrue(gone(child.pid))
        with self.assertRaises(OSError):
            self.run_child('late', zygote.Plan(('python3 -m fixhello',), (), False))

    def test_a_dead_loader_ends_its_waiters(self) -> None:
        child = self.run_child('sleep', zygote.Plan(('python3 -m fixsleep',), (), False))
        assert child.pid is not None and self.loader.process is not None
        os.kill(self.loader.process.pid, signal.SIGKILL)
        self.assertIsNone(child.wait())
        self.assertIsNotNone(self.loader.failed)
        # The orphaned child is ended by `stop`.
        self.loader.stop()
        self.assertTrue(gone(child.pid))


class ForkedRunTests(FixtureRoot):
    """The runner with the loader: a forked failure reruns as a
    subprocess, a forked crash fails its row without a rerun."""

    def setUp(self) -> None:
        super().setUp()
        for name, value in (('worktree_tree', 'tree'), ('fingerprint', {})):
            patcher = patch.object(runner, name, lambda *_a, v=value: v)
            patcher.start()
            self.addCleanup(patcher.stop)
        # Fixture modules fork as tools modules would.
        real = zygote.plan

        def plan(command: list[str], root: Path, recipes: JsonObject | None) -> Any:
            if command[:3] in (['python3', '-m', 'fixcounted'], ['python3', '-m', 'fixpid']):
                return zygote.Plan((' '.join(command),), (), False)
            return real(command, root, recipes)
        patcher = patch.object(runner.zygote, 'plan', plan)
        patcher.start()
        self.addCleanup(patcher.stop)
        env = patch.dict(os.environ, {'PYTHONPATH': str(ROOT)})
        env.start()
        self.addCleanup(env.stop)

    def run_checks(self, argument: str) -> JsonObject:
        out = self.root / 'receipts' / argument
        with contextlib.redirect_stdout(io.StringIO()):
            return runner.execute(self.tree, 'core', out,
                                  {'typecheck': ['python3', '-m', 'fixcounted', argument]},
                                  fork=True)

    def runs(self) -> int:
        return (self.root / 'runs.txt').read_text().count('run')

    def test_a_forked_pass_runs_once(self) -> None:
        receipt = self.run_checks('0')
        self.assertEqual(receipt['checks'][0]['exit_code'], 0)
        self.assertEqual(self.runs(), 1)

    def test_a_forked_failure_runs_again_as_a_subprocess(self) -> None:
        receipt = self.run_checks('2')
        row = receipt['checks'][0]
        self.assertFalse(receipt['passed'])
        self.assertEqual((row['status'], row['exit_code']), ('failed', 2))
        self.assertEqual(self.runs(), 2)
        stdout, _ = runner.logs(self.root / 'receipts' / '2', 'typecheck')
        self.assertEqual(stdout.read_text(), 'counted 2\n')

    def test_a_crashed_child_fails_its_row(self) -> None:
        receipt = self.run_checks('kill')
        row = receipt['checks'][0]
        self.assertFalse(receipt['passed'])
        self.assertEqual((row['status'], row['exit_code']), ('failed', -signal.SIGKILL))
        self.assertEqual(self.runs(), 1)

    def test_an_interruption_ends_every_forked_check(self) -> None:
        pid = self.root / 'pid'
        commands = {'build': ['python3', '-m', 'fixpid', str(pid)],
                    'typecheck': [sys.executable, '-c',
                                  f'import os, time\nwhile not os.path.exists({str(pid)!r}): '
                                  'time.sleep(0.01)\nprint("typecheck: 0 kind mismatches")']}
        real = runner.metrics

        def interrupt(name: str, stdout: str, stderr: str) -> tuple[dict[str, int], bool]:
            if name == 'typecheck':
                raise KeyboardInterrupt
            return real(name, stdout, stderr)
        out = self.root / 'receipts' / 'interrupted'
        with patch.object(runner, 'metrics', interrupt), \
                patch.object(runner, 'workers', lambda: 2), \
                contextlib.redirect_stdout(io.StringIO()), self.assertRaises(KeyboardInterrupt):
            runner.execute(self.tree, 'core', out, commands, fork=True)
        self.assertTrue(gone(int(pid.read_text())))
        self.assertEqual(json.loads((out / 'receipt.json').read_text())['status'], 'interrupted')
        self.assertFalse(runner.inspect(self.tree, out, commands)['passed'])

    def test_a_dead_loader_fails_the_run(self) -> None:
        def broken(*_args: Any, **_kwargs: Any) -> None:
            raise OSError('the loader process ended')
        with patch.object(zygote.Loader, 'run', broken):
            receipt = self.run_checks('0')
        self.assertFalse(receipt['passed'])
        self.assertEqual(receipt['checks'][0]['status'], 'failed')
        self.assertFalse((self.root / 'runs.txt').exists())


if __name__ == '__main__':
    unittest.main()
