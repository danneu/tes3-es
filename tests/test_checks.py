"""Failure visibility and source binding for the sequential check runner."""
import contextlib
import fcntl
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

from fixture_layers import Declared, build, isolated_git_env, write
from tools import layout
from tools.repo import ROOT
from tools.checks import runner as checks

JsonObject: TypeAlias = dict[str, Any]


class ChecksTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.tree = build(self.root, Declared('core', masters=['M'], plugins=[('core', 'M')]))
        # The fixture is no git checkout and reads no outside input; the
        # commit gate's tests below exercise both for real.
        for name, value in (('worktree_tree', None), ('fingerprint', {})):
            patcher = patch.object(checks, name, lambda *_a, v=value: v)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.plugin = self.tree.plugin_dirs('core')[0]
        self.plugin.mkdir(parents=True)
        self.source = self.plugin / 'dialogue.json'
        self.source.write_text('[]')
        self.out = self.root / 'receipt'
        self.outputs = {
            'lint': json.dumps({'findings': []}),
            'typecheck': 'typecheck: 0 kind mismatches',
            'build': 'built successfully',
            'spell': 'spell: 0 unknown words, 0 occurrences, 0 accent-only -> report.tsv',
            'variety': 'variety: 0 hits in 0 records (0 records skipped), '
                       '0 stale (0 kept) -> report.tsv',
        }
        # `lint` keeps a JSON stdout, so its summary line -- and the stale
        # count the runner reads from it -- arrives on stderr.
        self.errors = {
            'lint': 'check: 0 divergences, 0 reserved-word misuses, '
                    '0 allowed by term exceptions, 0 allowed by sense rules, '
                    '0 stale, 0 non-enforcement',
        }

    def commands(self, exit_codes: dict[str, int] | None = None,
                 extra: dict[str, str] | None = None) -> dict[str, list[str]]:
        return {name: [sys.executable, '-c',
                       f'import sys; print({text!r}); '
                       'print("full diagnostic", file=sys.stderr); '
                       f'print({self.errors.get(name, "")!r}, file=sys.stderr); '
                       + (extra or {}).get(name, '')
                       + f'sys.exit({(exit_codes or {}).get(name, 0)})']
                for name, text in self.outputs.items()}

    def run_checks(self, exit_codes: dict[str, int] | None = None,
                   extra: dict[str, str] | None = None) -> tuple[JsonObject, JsonObject]:
        commands = self.commands(exit_codes=exit_codes, extra=extra)
        with contextlib.redirect_stdout(io.StringIO()):
            receipt = checks.execute(self.tree, 'core', self.out, commands)
            status = checks.inspect(self.tree, self.out, commands)
        return receipt, status

    def rel(self, path: Path) -> str:
        """A fixture path as git stages it, relative to the tree's root."""
        return path.relative_to(self.root).as_posix()

    def plugin_file(self, inside: str) -> str:
        return self.rel(self.plugin / inside)

    def part(self, name: str) -> str:
        return self.rel(self.tree.place('core', name))

    def test_production_commands_align_once_then_use_leaf_recipes(self) -> None:
        commands = checks.commands_for('core')
        self.assertEqual(commands['align'], ['just', 'align', 'core'])
        self.assertEqual(list(commands).count('align'), 1)
        for name in ('lint', 'typecheck', 'topics',
                     'coverage', 'esm-reverts', 'dupes'):
            self.assertTrue(commands[name][1].startswith('_'))
            self.assertIn('core', commands[name])
        # linkmap is the link gate; topic-graph is a diagnostic (TOOLING 323).
        self.assertNotIn('topic-graph', commands)
        self.assertIn('linkmap', commands)
        self.assertEqual(checks.metrics('align', '', ''), ({}, True))

    def test_success_retains_full_logs_and_readonly_status(self) -> None:
        receipt, status = self.run_checks()
        self.assertTrue(receipt['passed'])
        self.assertTrue(status['passed'])
        self.assertEqual(len(receipt['checks']), 5)
        self.assertIn('full diagnostic', (self.out / 'lint.stderr.log').read_text())
        before = (self.out / 'receipt.json').read_bytes()
        checks.inspect(self.tree, self.out, self.commands())
        self.assertEqual(before, (self.out / 'receipt.json').read_bytes())

    def test_command_failure_cannot_be_hidden_by_later_success(self) -> None:
        receipt, status = self.run_checks(exit_codes={'lint': 7})
        self.assertFalse(status['passed'])
        self.assertEqual(receipt['checks'][0]['exit_code'], 7)
        self.assertTrue(receipt['checks'][-1]['passed'])

    def test_zero_exit_with_findings_fails_thresholds(self) -> None:
        failures = {
            'lint': json.dumps({'findings': [{'status': 'divergence', 'row': {'field': 'name'}}]}),
            'typecheck': 'typecheck: 2 kind mismatches',
            'spell': 'spell: 1 unknown words, 3 occurrences, 0 accent-only -> report.tsv',
            'variety': 'variety: 1 hits in 1 records (0 records skipped) -> report.tsv',
        }
        for name, text in failures.items():
            with self.subTest(name=name):
                self.out = self.root / name
                original = self.outputs[name]
                self.outputs[name] = text
                receipt, status = self.run_checks()
                self.outputs[name] = original
                self.assertFalse(status['passed'])
                row = next(r for r in receipt['checks'] if r['name'] == name)
                self.assertEqual(row['exit_code'], 0)
                self.assertFalse(row['passed'])

    def test_prose_and_rank_findings_both_block(self) -> None:
        self.outputs['lint'] = json.dumps({'findings': [
            {'status': 'divergence', 'row': {'field': 'text'}}]})
        receipt, status = self.run_checks()
        self.assertFalse(status['passed'])
        self.assertEqual(receipt['checks'][0]['metrics']['prose_issues'], 1)
        self.out = self.root / 'rank'
        self.outputs['lint'] = json.dumps({'findings': [
            {'status': 'non-enforcement', 'row': {'field': 'rank_names[0]'}}]})
        self.assertFalse(self.run_checks()[1]['passed'])
        self.out = self.root / 'allowed'
        self.outputs['lint'] = json.dumps({'findings': [
            {'status': 'allowed', 'row': {'field': 'text'}}]})
        self.assertTrue(self.run_checks()[1]['passed'])

    def test_twin_drift_groups_are_recorded_and_stale_keep_rows_block(self) -> None:
        # The group count is the ratchet's to hold; a stale keep row fails.
        self.outputs['twins'] = 'ok'
        loose = ('twin-drift speakerless: 3 spoken groups, 9 records; '
                 '40 Voice groups, 99 records (not ratcheted) -> loose.tsv\n'
                 'twin-drift literals: 4 groups, 11 records -> literals.tsv')
        self.errors['twins'] = ('twin-drift: 7 groups, 20 records, 0 stale (2 kept) -> out.tsv\n'
                                + loose)
        receipt, status = self.run_checks()
        self.assertTrue(status['passed'])
        row = next(r for r in receipt['checks'] if r['name'] == 'twins')
        self.assertEqual(row['metrics'], {'groups': 7, 'stale': 0,
                                          'speakerless': 3, 'voice': 40, 'literals': 4})
        self.assertFalse(checks.metrics(
            'twins', '', 'twin-drift: 0 groups, 0 records, 1 stale (0 kept) -> out.tsv\n'
            + loose)[1])
        with self.assertRaises(ValueError):   # the speakerless line is required
            checks.metrics('twins', '', 'twin-drift: 0 groups, 0 records, 0 stale (0 kept) -> o')
        with self.assertRaises(ValueError):   # and so is the literals line
            checks.metrics('twins', '', 'twin-drift: 0 groups, 0 records, 0 stale (0 kept) -> o\n'
                           + loose.split('\n')[0])
        self.out = self.root / 'no-summary'
        self.errors['twins'] = ''
        self.assertFalse(self.run_checks()[1]['passed'])

    def test_cell_parity_problems_and_stale_rows_block(self) -> None:
        self.assertEqual(checks.metrics('cell-parity', 'cell-parity: 0 problems, 0 stale (3 kept)', ''),
                         ({'problems': 0, 'stale': 0}, True))
        for text in ('cell-parity: 1 problems, 0 stale (0 kept)',
                     'cell-parity: 0 problems, 1 stale (1 kept)'):
            self.assertFalse(checks.metrics('cell-parity', text, '')[1])
        with self.assertRaises(ValueError):
            checks.metrics('cell-parity', 'cell-parity: done', '')

    def test_missing_malformed_and_duplicate_summaries_fail(self) -> None:
        for n, text in enumerate(['', 'typecheck: unknown',
                                  'typecheck: 0 kind mismatches\ntypecheck: 0 kind mismatches']):
            self.out = self.root / str(n)
            self.outputs['typecheck'] = text
            self.assertFalse(self.run_checks()[1]['passed'])
        self.out = self.root / 'bad-json'
        self.outputs['lint'] = '{}'
        self.assertFalse(self.run_checks()[1]['passed'])

    def test_source_change_during_execution_invalidates_receipt(self) -> None:
        receipt, status = self.run_checks(extra={'build':
            f'from pathlib import Path; Path({str(self.source)!r}).write_text("[1]"); '})
        self.assertFalse(status['passed'])
        self.assertEqual(receipt['changed_inputs'], [self.rel(self.source)])

    def test_added_deleted_and_changed_rules_invalidate_saved_pass(self) -> None:
        self.run_checks()
        commands = self.commands()
        added = self.plugin / 'new.json'
        added.write_text('[]')
        self.assertFalse(checks.inspect(self.tree, self.out, commands)['passed'])
        added.unlink()
        self.source.unlink()
        self.assertFalse(checks.inspect(self.tree, self.out, commands)['passed'])
        self.source.write_text('[]')
        self.assertTrue(checks.inspect(self.tree, self.out, commands)['passed'])
        write(self.tree.place('core', 'spell-allow'), 'new-word')
        self.assertFalse(checks.inspect(self.tree, self.out, commands)['passed'])

    def test_changed_or_missing_logs_invalidate_saved_pass(self) -> None:
        self.run_checks()
        commands = self.commands()
        log = self.out / 'build.stdout.log'
        log.write_text('different')
        self.assertFalse(checks.inspect(self.tree, self.out, commands)['passed'])
        log.unlink()
        self.assertFalse(checks.inspect(self.tree, self.out, commands)['passed'])

    def test_reuse_refused_and_interruption_never_passes(self) -> None:
        self.run_checks()
        before = (self.out / 'receipt.json').read_bytes()
        with self.assertRaises(FileExistsError):
            self.run_checks()
        self.assertEqual(before, (self.out / 'receipt.json').read_bytes())
        self.out = self.root / 'interrupted'
        with patch.object(checks.subprocess, 'Popen', side_effect=KeyboardInterrupt), \
                contextlib.redirect_stdout(io.StringIO()), self.assertRaises(KeyboardInterrupt):
            checks.execute(self.tree, 'core', self.out, self.commands())
        self.assertFalse(checks.inspect(self.tree, self.out, self.commands())['passed'])
        self.assertEqual(json.loads((self.out / 'receipt.json').read_text())['status'], 'interrupted')

    def test_an_interruption_ends_every_running_check(self) -> None:
        # A check still running when the run is interrupted must not keep
        # writing its logs behind an `interrupted` receipt.
        pid = self.root / 'pid'
        commands = self.commands()
        commands['build'] = [sys.executable, '-c',
                             f'import os, time; open({str(pid)!r}, "w").write(str(os.getpid())); '
                             'time.sleep(60)']
        commands['typecheck'] = [sys.executable, '-c',
                                 f'import os, time\nwhile not os.path.exists({str(pid)!r}): '
                                 'time.sleep(0.01)\nprint("typecheck: 0 kind mismatches")']
        real = checks.metrics

        def interrupt(name: str, stdout: str, stderr: str) -> tuple[dict[str, int], bool]:
            if name == 'typecheck':
                raise KeyboardInterrupt
            return real(name, stdout, stderr)
        with patch.object(checks, 'metrics', interrupt), \
                patch.object(checks, 'workers', lambda: 5), \
                contextlib.redirect_stdout(io.StringIO()), self.assertRaises(KeyboardInterrupt):
            checks.execute(self.tree, 'core', self.out, commands)
        with self.assertRaises(ProcessLookupError):
            os.kill(int(pid.read_text()), 0)
        receipt = json.loads((self.out / 'receipt.json').read_text())
        self.assertEqual(receipt['status'], 'interrupted')
        self.assertFalse(checks.inspect(self.tree, self.out, commands)['passed'])

    def test_checks_after_align_start_once_it_ended_and_rows_keep_order(self) -> None:
        aligned = self.root / 'aligned'
        commands = {'align': [sys.executable, '-c', 'import time; time.sleep(0.5); '
                              f'open({str(aligned)!r}, "w").write("x")'],
                    **self.commands()}
        # typecheck reads the aligned table; it fails if align has not ended.
        commands['typecheck'] = [sys.executable, '-c',
                                 f'import os, sys\nif not os.path.exists({str(aligned)!r}): '
                                 'sys.exit(1)\nprint("typecheck: 0 kind mismatches")']
        with patch.object(checks, 'workers', lambda: 6), \
                contextlib.redirect_stdout(io.StringIO()):
            receipt = checks.execute(self.tree, 'core', self.out, commands)
        self.assertEqual([r['name'] for r in receipt['checks']], list(commands))
        self.assertTrue(receipt['passed'], receipt['checks'])

    def test_jobs_wait_for_align_unless_they_run_beside_it(self) -> None:
        jobs = checks.jobs_for(checks.commands_for('core'), ['python3', '-m', 'unittest'])
        self.assertEqual(jobs[0].name, 'align')
        self.assertEqual(jobs[1].name, checks.UNIT)
        for job in jobs[1:]:
            self.assertEqual(job.after, () if job.name in checks.BESIDE_ALIGN | {checks.UNIT}
                             else ('align',), job.name)
        self.assertLessEqual(checks.BESIDE_ALIGN, set(checks.commands_for('core')))
        self.assertNotIn('align', checks.BESIDE_ALIGN)
        # The checks run without the cyclic collector; the unit tests keep it.
        for job in jobs:
            self.assertEqual(job.env is not None and job.env.get(checks.NO_GC),
                             None if job.name == checks.UNIT else '1', job.name)

    def test_the_no_gc_variable_turns_the_collector_off_in_tools(self) -> None:
        probe = 'import gc, tools; print(gc.isenabled())'
        for value, enabled in (('1', 'False'), (None, 'True'), ('0', 'True')):
            env = {k: v for k, v in os.environ.items() if k != checks.NO_GC}
            if value is not None:
                env[checks.NO_GC] = value
            with self.subTest(value=value):
                out = subprocess.run([sys.executable, '-c', probe], cwd=ROOT, env=env,
                                     capture_output=True, text=True, check=True).stdout
                self.assertEqual(out.strip(), enabled)

    def test_the_checks_beside_align_read_nothing_it_writes(self) -> None:
        # A check beside `align` must not read the English dumps or the
        # aligned table: it would race their rewrite. Direct readers name
        # the layout helpers for them; a new one must leave BESIDE_ALIGN.
        modules = {'variety': ['tools.checks.variety'], 'digest': ['tools.checks.digest_check'],
                   'doc-paths': ['tools.checks.doc_paths'],
                   'build': ['tools.links.phrase_forms', 'tools.build.ini_text',
                             'tools.build.corrections'],
                   'spell': ['tools.checks.spell_env', 'tools.checks.spell']}
        for name in sorted(checks.BESIDE_ALIGN):
            command = checks.commands_for('core')[name]
            for module in modules.get(name) or [command[command.index('-m') + 1]]:
                source = (ROOT / (module.replace('.', '/') + '.py')).read_text()
                for reader in ('.aligned(', '.english(', 'tmp/en'):
                    self.assertNotIn(reader, source, f'{name} ({module})')

    def test_workers_are_capped_by_cores_and_memory(self) -> None:
        gib = 2**30
        for cores, memory, expected in ((10, 32 * gib, 8), (4, 64 * gib, 4),
                                        (16, 8 * gib, 1), (16, 2 * gib, 1),
                                        (None, 64 * gib, 1)):
            values = {'SC_PAGE_SIZE': 4096, 'SC_PHYS_PAGES': memory // 4096}
            with self.subTest(cores=cores, memory=memory), \
                    patch.object(checks.os, 'cpu_count', lambda c=cores: c), \
                    patch.object(checks.os, 'sysconf', lambda key: values[key]):
                self.assertEqual(checks.workers(), expected)

    def test_missing_executable_retains_failure(self) -> None:
        commands = self.commands()
        commands['build'] = [str(self.root / 'missing-command')]
        with contextlib.redirect_stdout(io.StringIO()):
            receipt = checks.execute(self.tree, 'core', self.out, commands)
        self.assertFalse(receipt['passed'])
        self.assertIsNone(receipt['checks'][2]['exit_code'])

    def test_cli_failure_status_and_concurrent_runner_refusal(self) -> None:
        self.outputs['typecheck'] = 'typecheck: 1 kind mismatches'
        with layout.override(self.tree), \
                patch.object(checks, 'commands_for', lambda layer: self.commands()), \
                contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(checks.main(['--out', str(self.out)]), 1)
            before = (self.out / 'receipt.json').read_bytes()
            self.assertEqual(checks.main(['--status', str(self.out)]), 1)
            self.assertEqual(before, (self.out / 'receipt.json').read_bytes())
            lock_path = self.tree.tmp('core') / 'checks.lock'
            with lock_path.open('a') as lock:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                other = self.root / 'other'
                self.assertEqual(checks.main(['--out', str(other)]), 1)
                self.assertFalse(other.exists())

    def test_esm_reverts_metric_parses_json_receipt(self) -> None:
        clean = {'reverts': 0, 'drift': 0, 'stale': 0}
        self.assertEqual(checks.metrics('esm-reverts', json.dumps(clean), ''), (clean, True))
        for bad in ({'reverts': 0, 'drift': 2, 'stale': 0}, {'reverts': 0, 'drift': 0, 'stale': 1}):
            self.assertEqual(checks.metrics('esm-reverts', json.dumps(bad), ''), (bad, False))

    def test_cell_stubs_metric_parses_json_receipt(self) -> None:
        self.assertEqual(checks.metrics('cell-stubs', '{"missing": 0, "orphan": 0}', ''),
                         ({'missing': 0, 'orphan': 0}, True))
        self.assertEqual(checks.metrics('cell-stubs', '{"missing": 3, "orphan": 0}', ''),
                         ({'missing': 3, 'orphan': 0}, False))
        self.assertEqual(checks.metrics('cell-stubs', '{"missing": 0, "orphan": 1}', ''),
                         ({'missing': 0, 'orphan': 1}, False))

    def test_digest_metric_gates_missing_and_unknown(self) -> None:
        self.assertEqual(checks.metrics('digest', '{"missing": 0, "unknown": 0}', ''),
                         ({'missing': 0, 'unknown': 0}, True))
        self.assertFalse(checks.metrics('digest', '{"missing": 1, "unknown": 0}', '')[1])
        self.assertFalse(checks.metrics('digest', '{"missing": 0, "unknown": 2}', '')[1])

    def test_doc_paths_metric_gates_problems(self) -> None:
        self.assertEqual(checks.metrics('doc-paths', 'doc-paths: 0 problems\n', ''),
                         ({'problems': 0}, True))
        failing = 'doc-paths: README.md:3 scratch/x.md\ndoc-paths: 1 problems\n'
        self.assertEqual(checks.metrics('doc-paths', failing, ''), ({'problems': 1}, False))

    def test_glyphs_is_a_gate_in_the_check_set(self) -> None:
        self.assertEqual(checks.commands_for('core')['glyphs'],
                         ['python3', '-m', 'tools.checks.glyphs', '--layer', 'core'])
        self.assertEqual(checks.metrics('glyphs', 'glyphs: 0 problems\n', ''),
                         ({'problems': 0}, True))
        failing = "glyphs: x.json Book b U+00AA 'ª'\nglyphs: 1 problems\n"
        self.assertEqual(checks.metrics('glyphs', failing, ''), ({'problems': 1}, False))

    def test_phrase_forms_is_a_gate_in_the_check_set(self) -> None:
        self.assertEqual(checks.commands_for('core')['phrase-forms'],
                         ['python3', '-m', 'tools.links.phrase_forms', 'check', '--layer', 'core'])
        self.assertEqual(checks.metrics('phrase-forms', 'phrase-forms: 0 problems, 0 stale (2 kept)\n', ''),
                         ({'problems': 0, 'stale': 0}, True))
        self.assertFalse(checks.metrics('phrase-forms', 'phrase-forms: 0 problems, 1 stale (2 kept)', '')[1])

    def test_corrections_is_a_gate_in_the_check_set(self) -> None:
        self.assertEqual(checks.commands_for('core')['corrections'],
                         ['python3', '-m', 'tools.checks.corrections', '--layer', 'core'])
        self.assertNotIn('corrections', checks.BESIDE_ALIGN)
        self.assertEqual(checks.metrics('corrections', 'corrections: 0 problems, 3 rows, 6 lines\n',
                                        ''), ({'problems': 0}, True))
        self.assertFalse(checks.metrics('corrections', 'corrections: 1 problems, 3 rows, 4 lines',
                                        '')[1])

    def test_player_sex_is_a_gate_in_the_check_set(self) -> None:
        self.assertEqual(checks.commands_for('core')['player-sex'],
                         ['python3', '-m', 'tools.checks.player_sex', 'check', '--layer', 'core'])
        self.assertEqual(checks.metrics('player-sex', 'player-sex: 0 problems, 4 pairs\n', ''),
                         ({'problems': 0, 'pairs': 4}, True))
        failing = 'player-sex: changed x -- the male line changed alone\nplayer-sex: 1 problems, 4 pairs\n'
        self.assertFalse(checks.metrics('player-sex', failing, '')[1])
        with self.assertRaises(ValueError):
            checks.metrics('player-sex', 'player-sex: done', '')

    def test_voice_text_is_a_gate_in_the_check_set(self) -> None:
        self.assertEqual(checks.commands_for('core')['voice-text'],
                         ['python3', '-m', 'tools.checks.voice_text', '--layer', 'core'])
        self.assertEqual(checks.metrics('voice-text', 'voice-text: 0 problems, 0 stale (8 kept)\n', ''),
                         ({'problems': 0, 'stale': 0}, True))
        self.assertFalse(checks.metrics('voice-text', 'voice-text: 1 problems, 0 stale (8 kept)', '')[1])

    def test_the_candidates_are_ratcheted_and_an_unreviewed_line_fails(self) -> None:
        # STATUS A385: a ratchet let the unreviewed count rise to 4 and hid a
        # hand-typed row with the wrong topic.
        self.assertIn('player-sex-scan', checks.commands_for('core'))
        out = ('player-sex-scan: 1017 candidates in 163 topics -> tmp/core/c.tsv\n'
               '  by kind: Voice 492\n'
               'player-sex-scan: 0 unreviewed lines ()\n')
        self.assertEqual(checks.metrics('player-sex-scan', out, ''),
                         ({'candidates': 1017, 'unreviewed': 0}, True))
        out = out.replace('0 unreviewed lines ()', '6111 unreviewed lines (Topic 3512, Voice 2599)')
        self.assertEqual(checks.metrics('player-sex-scan', out, ''),
                         ({'candidates': 1017, 'unreviewed': 6111}, False))
        with self.assertRaises(ValueError):
            checks.metrics('player-sex-scan', 'player-sex-scan: done', '')

    def test_a_failed_check_prints_its_logs_and_the_scan_its_lines(self) -> None:
        # STATUS A386: a failed player-sex-scan showed only its metrics; the
        # lines were in its log alone.
        stdout_path, stderr_path = Path('r/x.stdout.log'), Path('r/x.stderr.log')
        self.assertEqual(checks.failure_lines('lint', {}, stdout_path, stderr_path, 'anything'),
                         ['  log: r/x.stdout.log', '  log: r/x.stderr.log'])
        named = [f'player-sex-scan: unreviewed Morrowind (es)|{n}|Hello (Voice)'
                 for n in range(20)]
        out = '\n'.join(['player-sex-scan: 7 candidates in 5 topics -> c.tsv',
                         'player-sex-scan: 26 unreviewed lines (Voice 26)', *named,
                         '  ... and 6 more (--unreviewed-out writes them all)',
                         '  judge them: ...'])
        row = {'metrics': {'candidates': 7, 'unreviewed': 26}}
        lines = checks.failure_lines('player-sex-scan', row, stdout_path, stderr_path, out)
        self.assertEqual(lines[2:], [f'  {line}' for line in named[:checks.SHOWN_PROBLEMS]]
                         + [f'  ... and {26 - checks.SHOWN_PROBLEMS} more (see the log)'])
        # A stale row counts beside the unreviewed lines; with few, no tail.
        out = ('player-sex-scan: 7 candidates in 5 topics -> c.tsv\n'
               'player-sex-scan: 1 unreviewed lines (Topic 1)\n'
               'player-sex-scan: unreviewed T (es)|1|a (Topic)\n'
               'player-sex-scan: stale player-sex-reviewed:9 T (es) 2 (a): names no line\n')
        lines = checks.failure_lines('player-sex-scan', {'metrics': {'unreviewed': 1}},
                                     stdout_path, stderr_path, out)
        self.assertEqual(lines[2:], ['  player-sex-scan: unreviewed T (es)|1|a (Topic)',
                                     '  player-sex-scan: stale player-sex-reviewed:9 T (es) 2 '
                                     '(a): names no line'])
        # A scan that exited 1 has no metrics: the lines it printed still show.
        self.assertEqual(len(checks.failure_lines('player-sex-scan', {}, stdout_path,
                                                  stderr_path, out)), 4)

    def test_execute_prints_the_logs_of_a_failed_check_only(self) -> None:
        printed = io.StringIO()
        commands = self.commands(exit_codes={'lint': 3})
        with contextlib.redirect_stdout(printed):
            checks.execute(self.tree, 'core', self.out, commands)
        text = printed.getvalue()
        self.assertIn(f"  log: {self.out / 'lint.stdout.log'}", text)
        self.assertIn(f"  log: {self.out / 'lint.stderr.log'}", text)
        self.assertNotIn('typecheck.stdout.log', text)

    def test_typography_is_a_gate_in_the_check_set(self) -> None:
        self.assertEqual(checks.commands_for('core')['typography'],
                         ['python3', '-m', 'tools.checks.typography', '--layer', 'core'])
        self.assertEqual(checks.metrics('typography', 'typography: 0 problems, 0 stale (3 kept)\n', ''),
                         ({'problems': 0, 'stale': 0}, True))
        failing = 'typography: stale x.tsv:5 marks Book:b pending\ntypography: 0 problems, 1 stale (3 kept)\n'
        self.assertEqual(checks.metrics('typography', failing, ''),
                         ({'problems': 0, 'stale': 1}, False))

    def test_l10n_is_a_gate_in_the_check_set(self) -> None:
        self.assertEqual(checks.commands_for('core')['l10n'],
                         ['python3', '-m', 'tools.checks.l10n_check', '--layer', 'core'])
        self.assertEqual(checks.metrics('l10n', 'l10n: 0 errors, 12 warnings in 8 file(s)\n', ''),
                         ({'errors': 0, 'warnings': 12}, True))
        failing = 'a.yaml: k: missing: x\nl10n: 1 errors, 0 warnings in 8 file(s)\n'
        self.assertEqual(checks.metrics('l10n', failing, ''), ({'errors': 1, 'warnings': 0}, False))
        self.assertEqual(checks.metrics('l10n', 'l10n: layer pfp has no l10n assets, '
                                                'nothing to check\n', ''),
                         ({'errors': 0, 'warnings': 0}, True))

    def test_the_l10n_files_are_in_the_receipt_basis(self) -> None:
        # The l10n YAML is read by `l10n`, `typography` and `glyphs`: a
        # receipt goes stale when it changes.
        l10n = self.tree.place('core', 'l10n') / 'OMWEngine' / 'es.yaml'
        write(l10n, 'Confirm: "Sí"\n')
        self.assertIn(self.rel(l10n), checks.basis(self.tree, 'core'))

    def test_digest_inputs_are_in_the_receipt_basis(self) -> None:
        digest = self.tree.doc('digest')
        write(digest, '- (D1)\n')
        self.assertIn(self.rel(digest), checks.basis(self.tree, 'core'))

    def test_cell_stubs_is_a_structural_gate(self) -> None:
        self.assertEqual(checks.commands_for('core')['cell-stubs'],
                         ['just', '_cell-stubs', 'core', '--json'])

    def test_linkmap_metrics_gate_problems_but_not_accident_only(self) -> None:
        clean = ('linkmap: 0 unreachable, 0 undeclared, 0 new-accident, '
                 '0 not-carried, 0 unnoted, 0 stale (9 rows) -> out.tsv')
        self.assertTrue(checks.metrics('linkmap', '', clean)[1])
        self.assertFalse(checks.metrics('linkmap', '', clean.replace('0 stale', '1 stale'))[1])
        learn = ('linkmap-learnable: 5 ok, 2 accident-only, 0 unpaired, 0 lost, '
                 '0 dead-addtopic (7 English-learnable topics) -> out.tsv')
        self.assertTrue(checks.metrics('linkmap-learnable', '', learn)[1])
        self.assertFalse(checks.metrics('linkmap-learnable', '',
                                        learn.replace('0 lost', '1 lost'))[1])

    def test_keep_freeze_left_with_the_keep_files(self) -> None:
        # The two frozen keep files were deleted, and the check that froze
        # them went with them (TOOLING 344); links.tsv is the one list.
        self.assertNotIn('keep-freeze', checks.commands_for('core'))

    def test_a_linkmap_edit_invalidates_a_saved_receipt(self) -> None:
        manifest = self.tree.place('core', 'links')
        manifest.parent.mkdir(parents=True, exist_ok=True)
        manifest.write_text('# kind\tid\tdialogue\ttopic\tword\tnote\n')
        before = checks.basis(self.tree, 'core')
        self.assertIn(self.rel(manifest), before)
        manifest.write_text(manifest.read_text() + 'link\t1\t\tx\t\t\n')
        self.assertNotEqual(before, checks.basis(self.tree, 'core'))

    def test_the_unit_tests_gate_the_receipt_and_never_see_git_variables(self) -> None:
        # Run inside a hook, a test that ran `git init` or `git add` in a
        # throwaway directory reached this repository through GIT_DIR and
        # GIT_INDEX_FILE: it staged fixture files and set core.bare.
        probe = ('import os, sys; '
                 'sys.exit(int(any(k.startswith("GIT_") for k in os.environ)) + {})')
        for extra, passed in ((0, True), (1, False)):
            with self.subTest(exit=extra), \
                    patch.dict(os.environ, {'GIT_INDEX_FILE': '/x/index', 'GIT_DIR': '/x'}), \
                    contextlib.redirect_stdout(io.StringIO()):
                out = self.root / f'tests-{extra}'
                receipt = checks.execute(self.tree, 'core', out, self.commands(),
                                         [sys.executable, '-c', probe.format(extra)])
            self.assertEqual(receipt['unit_tests']['passed'], passed)
            self.assertEqual(receipt['passed'], passed)

    def test_a_keep_file_or_a_log_edit_invalidates_a_saved_receipt(self) -> None:
        # plan/261020-0900/PO9: the basis follows the layout module.
        keep = self.tree.place('core', 'dupes-keep')
        write(keep, '# kind\ttopic\tid\tnote\n')
        log = self.tree.doc('tooling')
        write(log, '# Tooling\n')
        self.run_checks()
        commands = self.commands()
        self.assertTrue(checks.inspect(self.tree, self.out, commands)['passed'])
        for changed in (keep, log):
            with self.subTest(changed=changed.name):
                before = changed.read_text()
                changed.write_text(before + 'x\n')
                status = checks.inspect(self.tree, self.out, commands)
                self.assertFalse(status['passed'])
                self.assertEqual(status['stale_inputs'], [self.rel(changed)])
                changed.write_text(before)

    @unittest.skipUnless(shutil.which('just'), 'just is required for build failure fixture')
    def test_existing_build_recipe_stops_on_first_plugin_failure(self) -> None:
        repo = ROOT
        shutil.copy(repo / 'justfile', self.root / 'justfile')
        # The build recipe runs `python3 -m tools.tree.split` from the root.
        for name in ('tools/__init__.py', 'tools/tree/__init__.py', 'tools/tree/split.py'):
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(repo / name, self.root / name)
        converter = self.root / 'failing-tes3conv'
        converter.write_text('#!/bin/sh\nexit 17\n')
        converter.chmod(0o755)
        build = ['just', f'tes3conv={converter}', 'build']
        (self.plugin.parent / 'second').mkdir()
        (self.plugin.parent / 'second' / 'records.json').write_text('[]')
        result = subprocess.run(build, cwd=self.root, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn('build: second', result.stdout)
        self.source.write_text('invalid json')
        result = subprocess.run(build, cwd=self.root, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn('build: second', result.stdout)



class JobOrderTests(unittest.TestCase):
    """The checks start longest first, by the times of past receipts."""

    def test_jobs_after_align_go_longest_first_and_unknown_first(self) -> None:
        active = {name: ['true'] for name in ('align', 'lint', 'spell', 'dupes', 'twins')}
        times = {'lint': 1.0, 'spell': 5.0, 'dupes': 1.0, checks.UNIT: 3.0}
        names = [job.name for job in checks.jobs_for(active, ['python3'], times)]
        self.assertEqual(names, ['align', 'twins', 'spell', checks.UNIT, 'lint', 'dupes'])
        # Without times, the order of the commands.
        self.assertEqual([job.name for job in checks.jobs_for(active, ['python3'])],
                         ['align', checks.UNIT, 'lint', 'spell', 'dupes', 'twins'])

    def test_past_times_take_the_newest_executed_row(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            tree = build(Path(temp), Declared('core', masters=['M'], plugins=[('core', 'M')]))
            base = checks.receipts(tree, 'core')
            rows = {'20260101T000000Z': [{'name': 'lint', 'seconds': 4.0, 'reused_from': None},
                                         {'name': 'spell', 'seconds': 2.0, 'reused_from': None}],
                    '20260102T000000Z': [{'name': 'lint', 'seconds': 0.1,
                                          'reused_from': '20260101T000000Z'},
                                         {'name': 'spell', 'seconds': 3.0, 'reused_from': None}]}
            for name, checked in rows.items():
                write(base / name / 'receipt.json',
                      json.dumps({'checks': checked, 'unit_tests': {'seconds': 6.0}}))
            write(base / '20260103T000000Z' / 'receipt.json', '{')
            self.assertEqual(checks.past_times(tree, 'core'),
                             {'lint': 4.0, 'spell': 3.0, checks.UNIT: 6.0})
            shutil.rmtree(base)
            self.assertEqual(checks.past_times(tree, 'core'), {})

class CommitGateTests(unittest.TestCase):
    """The pre-commit hook runs no check: a commit passes only when a saved
    full receipt verified exactly the index's tree under the same outside
    inputs, and the working tree is the index."""

    def receipt(self, tree: str = 'T1', outside: JsonObject | None = None,
                tests: bool = True) -> JsonObject:
        return {'selection': {'mode': 'full'}, 'status': 'passed', 'passed': True,
                'unit_tests': {'passed': tests}, 'tree': tree,
                'fingerprint': outside if outside is not None else {'masters': {'M': 'a'}}}

    def decide(self, receipts: list[JsonObject], tree: str = 'T1',
               outside: JsonObject | None = None, changed: list[str] | None = None,
               untracked: list[str] | None = None) -> tuple[Path | None, list[str]]:
        rows = [(Path(f'r{n}'), r) for n, r in enumerate(receipts)]
        return checks.gate(rows, tree, outside if outside is not None else {'masters': {'M': 'a'}},
                           changed or [], untracked or [])

    def test_a_receipt_of_the_same_tree_and_inputs_vouches_for_the_commit(self) -> None:
        self.assertEqual(self.decide([self.receipt()]), (Path('r0'), []))
        # An older receipt of the same tree still counts (a change undone).
        self.assertEqual(self.decide([self.receipt('T2'), self.receipt()])[0], Path('r1'))

    def test_another_tree_or_changed_outside_inputs_refuse(self) -> None:
        found, reasons = self.decide([self.receipt('T0')])
        self.assertIsNone(found)
        self.assertIn('verified another tree', reasons[0])
        moved = {'masters': {'M': 'b'}}
        found, reasons = self.decide([self.receipt()], outside=moved)
        self.assertIsNone(found)
        self.assertEqual(reasons, ['outside inputs changed since the newest passing receipt: '
                                   'masters'])

    def test_failed_partial_or_untested_runs_never_vouch(self) -> None:
        failed = dict(self.receipt(), passed=False, status='failed')
        staged = dict(self.receipt(), selection={'mode': 'staged'})
        for receipt in (failed, staged, self.receipt(tests=False), {}):
            with self.subTest(receipt=receipt):
                self.assertEqual(self.decide([receipt]),
                                 (None, ['no passing full `just check` receipt']))

    def test_a_working_tree_unlike_the_index_refuses(self) -> None:
        found, reasons = self.decide([self.receipt()], changed=['a.json'],
                                     untracked=['tools/new.py'])
        self.assertIsNone(found)
        self.assertEqual(len(reasons), 2)

    def test_the_basis_reads_only_paths_the_gate_counts_as_inputs(self) -> None:
        # One file of every kind the basis hashes; the gate must count each
        # as a check input, or an untracked one would slip past it.
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            fixture = build(root, Declared('core', masters=['M'], plugins=[('core', 'M')]))
            write(fixture.plugin_dirs('core')[0] / '01_Book.json', '[]')
            write(fixture.place('core', 'dupes-keep'), '')
            for name in ('tools/a/b.py', 'tools/c.sh', 'scripts/d.sh', 'tests/e.py',
                         'flake.nix', 'flake.lock', 'justfile', 'README.md', 'docs/f/g.md',
                         'docs/DECISIONS.md'):
                write(root / name, '')
            found = checks.basis(fixture, 'core')
            self.assertEqual(len(found), 13)
            for path in found:
                self.assertTrue(checks.is_input(path), path)


class CommitGateRepositoryTests(unittest.TestCase):
    """The gate end to end in a throwaway repository: `just check` (here
    `execute` with stub checks) writes a receipt, the hook (`main
    --staged`) reads it."""

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.tree = build(self.root, Declared('core', masters=['M'], plugins=[('core', 'M')]))
        self.plugin = self.tree.plugin_dirs('core')[0]
        write(self.plugin / '01_Book.json', '[]')
        write(self.plugin / '02_Misc.json', '[]')
        self.data = self.root / 'data'
        write(self.data / 'M.esm', 'master')
        write(self.root / '.gitignore', '/tmp/\n/data/\n')
        env = isolated_git_env()
        env['MW_DATA'] = str(self.data)
        patcher = patch.dict(os.environ, env, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.git('init', '-q')
        self.git('add', '-A')
        self.git('commit', '-q', '-m', 'init')
        self.commands = {'typecheck': [sys.executable, '-c',
                                       'print("typecheck: 0 kind mismatches")']}

    def git(self, *args: str) -> str:
        return subprocess.run(['git', *args], cwd=self.root, check=True, text=True,
                              capture_output=True).stdout

    def check(self) -> JsonObject:
        """`just check`: every check and the unit tests, into a new receipt."""
        self.runs = getattr(self, 'runs', 0) + 1
        out = checks.receipts(self.tree, 'core') / f'2026010{self.runs}'
        with contextlib.redirect_stdout(io.StringIO()):
            return checks.execute(self.tree, 'core', out, self.commands,
                                  [sys.executable, '-c', 'pass'])

    def hook(self) -> tuple[int, str]:
        err = io.StringIO()
        with layout.override(self.tree), \
                patch.object(checks, 'commands_for', lambda layer: self.commands), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            code = checks.main(['--staged'])
        return code, err.getvalue()

    def test_a_checked_tree_commits_once_staged(self) -> None:
        write(self.plugin / '01_Book.json', '[1]')
        receipt = self.check()
        self.assertTrue(receipt['passed'])
        self.assertIsNotNone(receipt['tree'])
        code, err = self.hook()   # checked, not yet staged
        self.assertEqual(code, 1)
        self.assertIn('01_Book.json', err)
        self.git('add', '-A')
        self.assertEqual(self.hook(), (0, ''))

    def test_a_file_changed_after_the_check_refuses(self) -> None:
        self.check()
        write(self.plugin / '01_Book.json', '[2]')
        self.git('add', '-A')
        code, err = self.hook()
        self.assertEqual(code, 1)
        self.assertIn('verified another tree', err)

    def test_partial_staging_refuses(self) -> None:
        write(self.plugin / '01_Book.json', '[1]')
        write(self.plugin / '02_Misc.json', '[1]')
        self.check()
        self.git('add', self.plugin.relative_to(self.root).as_posix() + '/01_Book.json')
        code, err = self.hook()
        self.assertEqual(code, 1)
        self.assertIn('the working tree differs from the index in', err)
        self.assertIn('02_Misc.json', err)

    def test_an_untracked_input_is_verified_and_must_be_staged(self) -> None:
        added = write(self.plugin / '03_Npc.json', '[]')
        self.check()
        self.assertIn('untracked files', self.hook()[1])
        self.git('add', added.relative_to(self.root).as_posix())
        self.assertEqual(self.hook(), (0, ''))

    def test_receipts_come_newest_first_whatever_their_names(self) -> None:
        # The run loop names a receipt after its run (tools/runs/run_loop.py).
        base = checks.receipts(self.tree, 'core')
        for n, name in enumerate(('zz-run', '20260101T000000Z')):
            write(base / name / 'receipt.json', '{}')
            os.utime(base / name / 'receipt.json', (1000 + n, 1000 + n))
        self.assertEqual([d.name for d, _r in checks.full_receipts(self.tree, 'core')],
                         ['20260101T000000Z', 'zz-run'])

    def test_a_changed_master_refuses(self) -> None:
        self.check()
        self.assertEqual(self.hook()[0], 0)
        write(self.data / 'M.esm', 'patched master')
        code, err = self.hook()
        self.assertEqual(code, 1)
        self.assertIn('outside inputs changed', err)
        self.assertIn('masters', err)


if __name__ == '__main__':
    unittest.main()
