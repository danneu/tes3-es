"""Failure visibility and source binding for the sequential check runner."""
import contextlib
import fcntl
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from typing import Any, TypeAlias
from unittest.mock import patch

from fixture_cache import SLEEPER, interrupt_job
from fixture_layers import Declared, build, checkout, isolated_git_env, write
from tools import layout
from tools.build import lock as build_lock
from tools.layout import TMP
from tools.repo import ROOT
from tools.checks import runner as checks

JsonObject: TypeAlias = dict[str, Any]


class ChecksTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.tree = build(self.root, Declared('core', masters=['M'], plugins=[('core', 'M')]))
        # The fixture is no git checkout and reads no outside input.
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
                    '0 stale, 0 absent forms, 0 non-enforcement',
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

    def test_counts_and_findings_print_their_change_since_head(self) -> None:
        """A run at HEAD's tree is the next run's baseline: a changed count
        prints its change and the finding it adds (tools/checks/since.py)."""
        folder = checks.receipts(self.tree, 'core')
        with patch.object(checks, 'worktree_tree', lambda *_a: 'HEAD-TREE'), \
                patch.object(checks.since, 'head_trees', lambda *_a: {'HEAD-TREE': 0}):
            with contextlib.redirect_stdout(io.StringIO()) as first:
                checks.execute(self.tree, 'core', folder / 'a', self.commands())
            self.assertIn('baseline: none;', first.getvalue())
            self.outputs['typecheck'] = ('typecheck: Npc:x_01 kind\n'
                                         'typecheck: 1 kind mismatches')
            with contextlib.redirect_stdout(io.StringIO()) as second:
                receipt = checks.execute(self.tree, 'core', folder / 'b', self.commands())
        self.assertEqual(receipt['baseline'], {'commit': 'HEAD', 'receipt': str(folder / 'a')})
        lines = second.getvalue().splitlines()
        at = lines.index("typecheck: failed {'kind_mismatches': 1 (+1 since HEAD)}")
        self.assertEqual(lines[at + 1:at + 3],
                         ['  new since HEAD (1):', '    typecheck: Npc:x_01 kind'])
        self.assertIn("spell: passed {'unknown_words': 0}", lines)

    def test_command_failure_cannot_be_hidden_by_later_success(self) -> None:
        receipt, status = self.run_checks(exit_codes={'lint': 7})
        self.assertFalse(status['passed'])
        self.assertEqual(receipt['checks'][0]['exit_code'], 7)
        self.assertTrue(receipt['checks'][-1]['passed'])

    def test_zero_exit_with_findings_fails_thresholds(self) -> None:
        self.outputs.update({
            'lint': json.dumps({'findings': [{'status': 'divergence', 'row': {'field': 'name'}}]}),
            'typecheck': 'typecheck: 2 kind mismatches',
            'spell': 'spell: 1 unknown words, 3 occurrences, 0 accent-only -> report.tsv',
            'variety': 'variety: 1 hits in 1 records (0 records skipped), '
                       '0 stale (0 kept) -> report.tsv',
        })
        receipt, status = self.run_checks()
        self.assertFalse(status['passed'])
        for row in receipt['checks']:
            with self.subTest(name=row['name']):
                self.assertEqual(row['exit_code'], 0)
                self.assertEqual(row['passed'], row['name'] == 'build')
                self.assertIn('metrics', row)

    def test_prose_and_rank_findings_both_block(self) -> None:
        for status, field, metric in (('divergence', 'text', 'prose_issues'),
                                      ('non-enforcement', 'rank_names[0]', 'name_issues'),
                                      ('allowed', 'text', None)):
            with self.subTest(status=status):
                out = json.dumps({'findings': [{'status': status, 'row': {'field': field}}]})
                counts, passed = checks.metrics('lint', out, self.errors['lint'])
                self.assertEqual(passed, metric is None)
                if metric:
                    self.assertEqual(counts[metric], 1)

    def test_twin_drift_groups_are_recorded_and_stale_keep_rows_block(self) -> None:
        # The group count is the ratchet's to hold; a stale keep row fails.
        self.outputs['twins'] = 'ok'
        loose = ('twin-drift speakerless: 3 spoken groups, 9 records; '
                 '40 Voice groups, 99 records -> loose.tsv\n'
                 'twin-drift literals: 4 groups, 11 records -> literals.tsv\n'
                 'twin-drift races: 2 groups, 18 records -> races.tsv\n'
                 'twin-drift formats: 5 groups, 10 records -> formats.tsv')
        self.errors['twins'] = ('twin-drift: 7 groups, 20 records, 0 stale (2 kept) -> out.tsv\n'
                                + loose)
        receipt, status = self.run_checks()
        self.assertTrue(status['passed'])
        row = next(r for r in receipt['checks'] if r['name'] == 'twins')
        self.assertEqual(row['metrics'], {'groups': 7, 'stale': 0,
                                          'speakerless': 3, 'voice': 40, 'literals': 4,
                                          'races': 2, 'formats': 5})
        self.assertFalse(checks.metrics(
            'twins', '', 'twin-drift: 0 groups, 0 records, 1 stale (0 kept) -> out.tsv\n'
            + loose)[1])
        with self.assertRaises(ValueError):   # the speakerless line is required
            checks.metrics('twins', '', 'twin-drift: 0 groups, 0 records, 0 stale (0 kept) -> o')
        with self.assertRaises(ValueError):   # and so is the literals line
            checks.metrics('twins', '', 'twin-drift: 0 groups, 0 records, 0 stale (0 kept) -> o\n'
                           + loose.split('\n')[0])
        with self.assertRaises(ValueError):   # and so is the races line
            checks.metrics('twins', '', 'twin-drift: 0 groups, 0 records, 0 stale (0 kept) -> o\n'
                           + '\n'.join(loose.split('\n')[:2]))
        # A mod layer's run adds its journal groups (TOOL-0733), which gate
        # it at 0 like its other counts; core's run prints none.
        clean = ('twin-drift: 0 groups, 0 records, 0 stale (0 kept) -> o\n'
                 'twin-drift speakerless: 0 spoken groups, 0 records; '
                 '0 Voice groups, 0 records -> o\n'
                 'twin-drift literals: 0 groups, 0 records -> o\n'
                 'twin-drift races: 0 groups, 0 records -> o\n'
                 'twin-drift formats: 0 groups, 0 records -> o')
        self.assertTrue(checks.metrics('mod:twins', '', clean)[1])
        counts, passed = checks.metrics(
            'mod:twins', '', clean + '\ntwin-drift journals: 1 groups, 2 records -> o')
        self.assertEqual((counts['journals'], passed), (1, False))
        counts, passed = checks.metrics(
            'mod:twins', '', clean + '\ntwin-drift books: 1 groups, 2 records -> o')
        self.assertEqual((counts['books'], passed), (1, False))   # TOOL-0758
        self.out = self.root / 'no-summary'
        self.errors['twins'] = ''
        self.assertFalse(self.run_checks()[1]['passed'])

    def test_a_drifting_voice_group_fails_the_core_ratchet(self) -> None:
        # DEC-0455: the twins rule holds in Voice topics, so the Voice count
        # is held at 0 like the other twins counts, and one group fails.
        out = ('twin-drift: 0 groups, 0 records, 0 stale (0 kept) -> out.tsv\n'
               'twin-drift speakerless: 0 spoken groups, 0 records; '
               '1 Voice groups, 2 records -> loose.tsv\n'
               'twin-drift literals: 0 groups, 0 records -> literals.tsv\n'
               'twin-drift races: 0 groups, 0 records -> races.tsv\n'
               'twin-drift formats: 0 groups, 0 records -> formats.tsv')
        counts, passed = checks.metrics('twins', '', out)
        self.assertTrue(passed)
        self.assertEqual(counts['voice'], 1)
        path = layout.tree().place('core', 'ratchet')
        rows = {b.metric: b.value for b in checks.read_ratchet(path) if b.check == 'twins'}
        self.assertEqual({k: v for k, v in rows.items() if k not in ('races', 'formats')},
                         {'groups': 0, 'speakerless': 0, 'voice': 0, 'literals': 0})
        # The races and formats counts are ratcheted at what they found
        # (TOOL-0501, TOOL-0503).
        counts['races'] = rows['races']
        counts['formats'] = rows['formats']
        receipt = {'checks': [{'name': 'twins', 'metrics': counts}]}
        result = checks.ratchet(path, receipt, only={'twins'})
        self.assertEqual(result['problems'], ['ratchet: twins.voice 1 > 0'])
        counts['voice'] = 0
        self.assertTrue(checks.ratchet(path, receipt, only={'twins'})['passed'])

    def test_missing_malformed_and_duplicate_summaries_fail(self) -> None:
        for text in ('', 'typecheck: unknown',
                     'typecheck: 0 kind mismatches\ntypecheck: 0 kind mismatches'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                checks.metrics('typecheck', text, '')
        self.outputs['lint'] = '{}'
        self.assertFalse(self.run_checks()[1]['passed'])

    def test_quick_receipt_lists_deferred_checks_and_cannot_ratchet(self) -> None:
        commands = {'typecheck': self.commands()['typecheck'], 'link-oracle': ['never-run']}
        with patch.object(checks, 'deferred_checks', return_value={'link-oracle'}), \
                contextlib.redirect_stdout(io.StringIO()):
            receipt = checks.execute(self.tree, 'core', self.out, commands,
                                     reuse=True, origin=self.root)
        self.assertTrue(receipt['passed'])
        self.assertEqual(receipt['selection']['skipped'], ['link-oracle'])
        self.assertFalse(checks.inspect(self.tree, self.out, commands)['passed'])
        with self.assertRaisesRegex(ValueError, 'just check'):
            checks.refuse_reused(receipt)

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
        with patch.object(checks, 'ratchets', side_effect=KeyboardInterrupt), \
                contextlib.redirect_stdout(io.StringIO()), self.assertRaises(KeyboardInterrupt):
            checks.execute(self.tree, 'core', self.out, self.commands())
        self.assertFalse(checks.inspect(self.tree, self.out, self.commands())['passed'])
        receipt = json.loads((self.out / 'receipt.json').read_text())
        self.assertEqual(receipt['status'], 'interrupted')
        self.assertEqual([r['name'] for r in receipt['checks'] if r['passed']], list(self.commands()))

    def test_an_interruption_ends_every_running_check(self) -> None:
        # A check still running when the run is interrupted must not keep
        # writing its logs behind an `interrupted` receipt.
        pipe = self.root / 'ready'
        commands = {'build': [sys.executable, '-c', SLEEPER, str(pipe)]}
        with interrupt_job(pipe) as pids, contextlib.redirect_stdout(io.StringIO()), \
                self.assertRaises(KeyboardInterrupt):
            checks.execute(self.tree, 'core', self.out, commands)
        with self.assertRaises(ProcessLookupError):
            os.kill(pids[0], 0)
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

    def test_a_linkmap_runs_after_a_failed_linkmap_below_it(self) -> None:
        # TOOL-0794: the wait is for order only; a build's failure still
        # stops the jobs that read it.
        pool = checks.Pool(Path('.'), Path('.'))
        codes = {'pfp:linkmap': 1, 'pfp:build': 1}
        pool.run = lambda job: codes.get(job.name, 0)  # type: ignore[method-assign]
        ended: dict[str, tuple[int | None, str | None]] = {}

        def done(job: checks.Job, code: int | None, error: str | None) -> bool:
            ended[job.name] = (code, error)
            return code == 0
        pool.all([checks.Job('pfp:build', [], None, ()),
                  checks.Job('pfp:linkmap', [], None, ()),
                  checks.Job('linkmap', [], None, ('pfp:linkmap',)),
                  checks.Job('pfp:twins', [], None, ('pfp:build',))], 2, done)
        self.assertEqual(ended['linkmap'], (0, None))
        self.assertEqual(ended['pfp:twins'], (None, 'not run: pfp:build failed'))

    def test_jobs_wait_for_align_unless_they_run_beside_it(self) -> None:
        jobs = checks.jobs_for(checks.commands_for('core'), ['python3', '-m', 'unittest'])
        self.assertEqual(jobs[0].name, 'align')
        self.assertEqual(jobs[1].name, checks.UNIT)
        for job in jobs[1:]:
            if checks.SEP in job.name or job.name in (checks.ERRATA_BUILD, 'errata',
                                                     checks.ERRATA_BASE, checks.AUDIENCE):
                # tests/test_mod_layer.py#RunnerTests.test_mod_jobs_wait_for_their_inputs
                # and #RunnerTests.test_the_errata_plugin_is_built_after_the_mods
                continue
            if job.name in (checks.SCRIPT_COMPILE, checks.MERGE_ORDER):
                # It reads the built plugins and the errata, which masters every mod.
                self.assertEqual(job.after, ('align', 'build', checks.ERRATA_BUILD))
                continue
            if job.name in ('speaker-sex', checks.LINK_ORACLE):
                # Each reads the built plugins.
                self.assertEqual(job.after, ('align', 'build'))
                continue
            if job.name == checks.LINKMAP:
                # It reads what each mod layer's linkmap wrote (TOOL-0794).
                self.assertEqual(job.after, ('align', 'build', *checks.linkmaps_below('', {
                    j.name: [] for j in jobs})))
                self.assertTrue(job.after[2:])
                continue
            if job.name == checks.PHRASE_FORMS:
                # It reads every mod layer's English dump (TOOL-0837).
                self.assertEqual(job.after, ('align', 'build', *(
                    j.name for j in jobs if checks.base_name(j.name) == 'mod-source')))
                self.assertTrue(job.after[2:])
                continue
            # The build reads the English dumps; any other check may read
            # the joined plugins it writes (TOOL-0837).
            self.assertEqual(job.after, () if job.name in checks.BESIDE_ALIGN | {checks.UNIT}
                             else ('align',) if job.name == 'build'
                             else ('align', 'build'), job.name)
        self.assertNotIn('build', checks.BESIDE_ALIGN)
        self.assertNotIn(checks.PHRASE_FORMS, checks.BESIDE_ALIGN)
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
        # tools.tree.cell_table gives the readers their Spanish cell names
        # (plan/261112-1915/D1); tests/test_cell_table.py runs each of them
        # on a tree with no dump and no aligned table.
        modules = {'bookart': ['tools.build.bookart', 'tools.tree.cell_table'],
                   'glyphs': ['tools.checks.glyphs', 'tools.tree.cell_table'],
                   'digest': ['tools.checks.digest_check'],
                   'doc-paths': ['tools.checks.doc_paths'],
                   'cites': ['tools.checks.cites', 'tools.checks.doc_paths'],
                   'sizes': ['tools.checks.sizes', 'tools.checks.cites'],
                   'orphans': ['tools.checks.orphans', 'tools.checks.cites',
                               'tools.checks.doc_paths'],
                   'spell': ['tools.checks.spell_env', 'tools.checks.spell',
                             'tools.tree.cell_table']}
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

    def test_jobs_at_once_stay_within_the_memory_budget(self) -> None:
        # Intent: the weights of the jobs running at once never pass the
        # budget, a job over it runs alone, and a lighter one that fits
        # does not wait behind it.
        weights = {'huge': 9, 'a': 3, 'b': 3, 'c': 1}
        (self.root / 'pool').mkdir()
        pool = checks.Pool(self.root, self.root / 'pool')
        pool.weight, pool.budget = lambda job: weights[job.name], 4
        lock, live, seen = threading.Lock(), [], []

        def run(job: checks.Job) -> int:
            with lock:
                live.append(job.name)
                seen.append(sorted(live))
            # Until the next job that fits has started, or a hang guard.
            if job.name == 'a':
                together.wait(60)
            if job.name == 'c':
                together.set()
            with lock:
                live.remove(job.name)
            return 0
        together = threading.Event()
        jobs = [checks.Job(name, [], None, ()) for name in ('a', 'b', 'huge', 'c')]
        with patch.object(pool, 'run', run):
            pool.all(jobs, 4, lambda job, code, error: True)
        self.assertTrue(together.is_set())
        self.assertIn(['a', 'c'], seen)
        self.assertIn(['huge'], seen)
        for names in seen:
            self.assertTrue(len(names) == 1 or sum(weights[n] for n in names) <= 4, names)

    def test_a_ready_rebuild_gets_room_before_lighter_checks(self) -> None:
        # The light check fits beside the tests, but starting it could
        # keep the build waiting even after the tests finish.
        weights = {'light': 1, checks.UNIT: 3, 'build': 4}
        jobs = [checks.Job(name, [], None, (), chain=name == 'build') for name in weights]
        pool = checks.Pool(self.root, self.root / 'pool')
        pool.budget = 4
        ended: list[str] = []

        def weight(job: checks.Job) -> int:
            if job.name == 'light':
                self.assertIn(checks.UNIT, ended)
            return weights[job.name]

        def done(job: checks.Job, code: int | None, error: str | None) -> bool:
            ended.append(job.name)
            return code == 0

        pool.weight = weight
        with patch.object(pool, 'run', return_value=0):
            pool.all(jobs, 2, done)
        self.assertEqual(ended, [checks.UNIT, 'build', 'light'])

    def test_a_check_weighs_by_its_chain(self) -> None:
        layout.write_layer(self.root, 'm', 'core', [], [], mod='M.esp')
        tree = layout.Tree(self.root)
        source = tree.source('m') / 'M.esp'
        source.parent.mkdir(parents=True)
        source.write_bytes(b'x' * 1000)
        self.assertEqual(checks.weight(tree, 'm:load-order'),
                         checks.PEAK_BYTES + 1000 * checks.CHAIN_PEAKS['load-order'])
        for name in ('m:typography', 'load-order', 'align', 'none:load-order'):
            self.assertEqual(checks.weight(tree, name), checks.PEAK_BYTES, name)
        known = {checks.base_name(n) for n in checks.commands_for('tamriel-rebuilt')}
        self.assertLessEqual(set(checks.CHAIN_PEAKS), known)

    def test_missing_executable_retains_failure(self) -> None:
        commands = self.commands()
        commands['build'] = [str(self.root / 'missing-command')]
        with contextlib.redirect_stdout(io.StringIO()):
            receipt = checks.execute(self.tree, 'core', self.out, commands)
        self.assertFalse(receipt['passed'])
        self.assertIsNone(receipt['checks'][2]['exit_code'])

    def test_cli_failure_status(self) -> None:
        self.outputs['typecheck'] = 'typecheck: 1 kind mismatches'
        with layout.override(self.tree), \
                patch.object(checks, 'commands_for', lambda layer: self.commands()), \
                contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(checks.main(['--out', str(self.out)]), 1)
            before = (self.out / 'receipt.json').read_bytes()
            self.assertEqual(checks.main(['--status', str(self.out)]), 1)
            self.assertEqual(before, (self.out / 'receipt.json').read_bytes())

    def unheld(self) -> None:
        """No mark of a check run that runs these tests (tools/build/lock.py)."""
        environ = patch.dict(os.environ)
        environ.start()
        self.addCleanup(environ.stop)
        os.environ.pop(build_lock.HELD, None)

    def test_a_second_runner_waits_for_the_first(self) -> None:
        # TOOL-0863: one build lock per checkout, whatever the layer: a run
        # waits for another layer's run, which holds the lock, and starts
        # once it ends.
        self.unheld()
        (self.root / TMP).mkdir(exist_ok=True)
        first = (self.root / TMP / build_lock.LOCK).open('a')
        self.addCleanup(first.close)
        fcntl.flock(first, fcntl.LOCK_EX | fcntl.LOCK_NB)  # another layer's run
        waits = threading.Event()

        class Printed(io.StringIO):
            """The console, which notes the runner's wait notice."""
            def write(self, text: str) -> int:
                if text.startswith('waiting for another build or check run to finish'):
                    waits.set()
                return super().write(text)
        printed = Printed()
        codes: list[int] = []

        def second() -> None:
            codes.append(checks.main(['--out', str(self.out)]))
        with layout.override(self.tree), \
                patch.object(checks, 'commands_for', lambda layer: self.commands()), \
                contextlib.redirect_stdout(printed), \
                contextlib.redirect_stderr(io.StringIO()):
            thread = threading.Thread(target=second)
            thread.start()
            self.assertTrue(waits.wait(60))
            self.assertTrue(thread.is_alive())
            self.assertFalse(self.out.exists())
            fcntl.flock(first, fcntl.LOCK_UN)
            thread.join(120)
        # It ran once the lock was free: its receipt is written.
        self.assertEqual(len(codes), 1)
        self.assertTrue((self.out / 'receipt.json').is_file())
        self.assertIn('waiting for another build or check run to finish', printed.getvalue())

    def test_a_builder_waits_while_a_run_holds_the_lock(self) -> None:
        # TOOL-0863: a hand build started during a run waits for its end.
        self.unheld()
        checkout(self.root)
        inside, release = threading.Event(), threading.Event()

        def running(*_args: Any) -> int:
            inside.set()
            release.wait(60)
            return 0
        env = {k: v for k, v in os.environ.items()
               if k not in (build_lock.HELD, build_lock.STEP)}
        with layout.override(self.tree), \
                patch.object(checks, 'worktree_tree', lambda _root: 'T'), \
                patch.object(checks, 'run_in_snapshot', running), \
                contextlib.redirect_stdout(io.StringIO()):
            thread = threading.Thread(target=checks.main, args=(['--out', str(self.out)],))
            thread.start()
            builder: subprocess.Popen[str] | None = None
            try:
                self.assertTrue(inside.wait(60))
                builder = subprocess.Popen(
                    [sys.executable, '-m', 'tools.build.lock', sys.executable, '-c', 'pass'],
                    cwd=self.root, env=env, stderr=subprocess.PIPE, text=True)
                assert builder.stderr is not None
                self.assertEqual(builder.stderr.readline().strip(),
                                 'waiting for another build or check run to finish')
                self.assertIsNone(builder.poll())
            finally:
                release.set()
                thread.join(60)
                if builder is not None:
                    self.assertEqual(builder.wait(60), 0)
                    assert builder.stderr is not None
                    builder.stderr.close()

    def test_esm_reverts_metric_parses_json_receipt(self) -> None:
        clean = {'reverts': 0, 'drift': 0, 'stale': 0, 'undeclared': 0}
        self.assertEqual(checks.metrics('esm-reverts', json.dumps(clean), ''), (clean, True))
        for bad in ({'reverts': 0, 'drift': 2, 'stale': 0, 'undeclared': 0},
                    {'reverts': 0, 'drift': 0, 'stale': 1, 'undeclared': 0},
                    {'reverts': 0, 'drift': 0, 'stale': 0, 'undeclared': 1}):
            self.assertEqual(checks.metrics('esm-reverts', json.dumps(bad), ''), (bad, False))

    def test_digest_metric_gates_missing_unknown_empty_and_placeholders(self) -> None:
        ok = '{"missing": 0, "unknown": 0, "empty": 0, "placeholders": 0}'
        self.assertEqual(checks.metrics('digest', ok, ''),
                         ({'missing': 0, 'unknown': 0, 'empty': 0, 'placeholders': 0}, True))
        for key in ('missing', 'unknown', 'empty', 'placeholders'):
            with self.subTest(key=key):
                self.assertFalse(checks.metrics('digest', ok.replace(f'"{key}": 0', f'"{key}": 1'),
                                                '')[1])

    def test_doc_paths_and_cites_metrics_gate_problems(self) -> None:
        self.assertEqual(checks.metrics('doc-paths', 'doc-paths: 0 problems\n', ''),
                         ({'problems': 0}, True))
        failing = 'doc-paths: README.md:3 scratch/x.md\ndoc-paths: 1 problems\n'
        self.assertEqual(checks.metrics('doc-paths', failing, ''), ({'problems': 1}, False))
        self.assertEqual(checks.metrics('cites', 'cites: 0 problems\n', ''),
                         ({'problems': 0}, True))
        failing = 'cites: STATUS.md:3 old DECISIONS 1\ncites: 1 problems\n'
        self.assertEqual(checks.metrics('cites', failing, ''), ({'problems': 1}, False))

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

    def test_cell_names_is_a_gate_in_the_check_set(self) -> None:
        commands = checks.commands_for('core')
        self.assertEqual(commands['cell-names'],
                         ['python3', '-m', 'tools.tree.cell_names', 'check', '--layer', 'core'])
        # It reads the English dumps `align` writes, and waits for the
        # build as every check outside BESIDE_ALIGN does (TOOL-0837).
        self.assertEqual(checks.after_of('cell-names', commands), ('align', 'build'))
        self.assertEqual(checks.metrics('cell-names', 'cell-names: 0 problems, 3 rows\n', ''),
                         ({'problems': 0}, True))
        failing = "cell-names: missing 'X' -- no row\ncell-names: 1 problems, 3 rows\n"
        self.assertEqual(checks.metrics('cell-names', failing, ''), ({'problems': 1}, False))
        with self.assertRaises(ValueError):
            checks.metrics('cell-names', 'cell-names: done\n', '')

    def test_errata_is_a_gate_in_the_check_set(self) -> None:
        self.assertEqual(checks.commands_for('core')['errata'],
                         ['python3', '-m', 'tools.checks.errata', '--layer', 'core'])
        self.assertNotIn('errata', checks.BESIDE_ALIGN)
        self.assertEqual(checks.metrics('errata', 'errata: 0 problems, 3 rows, 6 lines\n',
                                        ''), ({'problems': 0}, True))
        self.assertFalse(checks.metrics('errata', 'errata: 1 problems, 3 rows, 4 lines',
                                        '')[1])
        # The build records how the rows fare; a failing row is its gate.
        self.assertEqual(checks.commands_for('core')[checks.ERRATA_BUILD],
                         ['python3', '-m', 'tools.build.errata', 'build', '--layer', 'core'])
        self.assertEqual(checks.metrics(checks.ERRATA_BUILD,
                                        'errata: pfp: 0 stale; 5 same, 0 differs, 2 ours\n'
                                        'errata: lead own: 1 applied, 0 no-op, 0 yielded, '
                                        '0 failing; lead pfp: 1 applied, 5 no-op, 0 yielded, '
                                        '0 failing\n'
                                        'errata: 2 applied, 5 no-op, 0 yielded, 0 failing, '
                                        '7 rows\n', ''),
                         ({'applied': 2, 'no-op': 5, 'yielded': 0, 'failing': 0,
                           'pfp-stale': 0}, True))
        self.assertFalse(checks.metrics(checks.ERRATA_BUILD, 'errata: pfp: 0 stale; no log\n'
                                        'errata: 2 applied, 5 no-op, 0 yielded, 1 failing, '
                                        '8 rows', '')[1])
        # A `pfp` column PfP no longer bears out is a gate too (TOOL-0556).
        self.assertFalse(checks.metrics(checks.ERRATA_BUILD,
                                        'errata: pfp: 1 stale; 5 same, 0 differs, 2 ours\n'
                                        'errata: 2 applied, 5 no-op, 0 yielded, 0 failing, '
                                        '7 rows', '')[1])
        with self.assertRaises(ValueError):
            checks.metrics(checks.ERRATA_BUILD, 'errata: 2 applied, 5 no-op, 0 yielded, '
                           '0 failing, 7 rows', '')
        with self.assertRaises(ValueError):
            checks.metrics(checks.ERRATA_BUILD, 'build: done', '')
        self.assertEqual(checks.metrics(checks.ERRATA_BASE,
                                        'errata-base: 0 problems, 35 records, 5 dials', ''),
                         ({'problems': 0}, True))
        self.assertFalse(checks.metrics(checks.ERRATA_BASE,
                                        'errata-base: 1 problems, 3 records, 0 dials', '')[1])
        self.assertEqual(checks.metrics(checks.AUDIENCE,
                                        'audience: 0 problems, 0 stale (4 kept)', ''),
                         ({'problems': 0, 'stale': 0}, True))
        self.assertFalse(checks.metrics(checks.AUDIENCE,
                                        'audience: 0 problems, 1 stale (4 kept)', '')[1])

    def test_bookart_is_a_gate_in_the_check_set(self) -> None:
        # The real table's check runs here, not in the unit tests.
        self.assertEqual(checks.commands_for('core')['bookart'],
                         ['python3', '-m', 'tools.build.bookart', '--check', '--layer', 'core'])
        self.assertEqual(checks.metrics('bookart', 'bookart: 0 problems, 4 maps\n', ''),
                         ({'problems': 0}, True))
        self.assertFalse(checks.metrics('bookart', '', 'bookart: 2 problems, 4 maps')[1])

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
        self.assertIn(f"  log: {self.out.resolve() / 'lint.stdout.log'}", text)
        self.assertIn(f"  log: {self.out.resolve() / 'lint.stderr.log'}", text)
        self.assertNotIn('typecheck.stdout.log', text)

    def test_typography_is_a_gate_in_the_check_set(self) -> None:
        self.assertEqual(checks.commands_for('core')['typography'],
                         ['python3', '-m', 'tools.checks.typography', '--layer', 'core'])
        names = 'typography names: 2 problems\n'
        self.assertEqual(checks.metrics('typography', 'typography: 0 problems, 0 stale (3 kept)\n'
                                        + names, ''),
                         ({'problems': 0, 'stale': 0, 'names': 2}, True))
        failing = 'typography: stale x.tsv:5 marks Book:b pending\ntypography: 0 problems, 1 stale (3 kept)\n'
        self.assertEqual(checks.metrics('typography', failing + names, ''),
                         ({'problems': 0, 'stale': 1, 'names': 2}, False))
        # A mod layer's name problems fail: its ratchet lifts no gate (TOOL-0500).
        self.assertEqual(checks.metrics('ed:typography', 'typography: 0 problems, 0 stale (0 kept)\n'
                                        + names, ''),
                         ({'problems': 0, 'stale': 0, 'names': 2}, False))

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

    def test_linkmap_metrics_gate_problems(self) -> None:
        clean = ('linkmap: 0 unreachable, 0 undeclared, 0 miscounted, '
                 '0 not-carried, 0 unnoted, 0 stale (9 rows) -> out.tsv')
        self.assertTrue(checks.metrics('linkmap', '', clean)[1])
        self.assertFalse(checks.metrics('linkmap', '', clean.replace('0 stale', '1 stale'))[1])
        counts, ok = checks.metrics('linkmap', '', clean.replace('0 miscounted', '2 miscounted'))
        self.assertEqual((counts['miscounted'], ok), (2, False))
        learn = ('linkmap-learnable: 5 ok, 0 unpaired, 0 lost, '
                 '0 dead-addtopic (5 English-learnable topics) -> out.tsv')
        self.assertTrue(checks.metrics('linkmap-learnable', '', learn)[1])
        self.assertFalse(checks.metrics('linkmap-learnable', '',
                                        learn.replace('0 lost', '1 lost'))[1])
        # The below job judges nothing, but must say what it did.
        self.assertEqual(checks.metrics('td:linkmap-below', "linkmap-below: td's file holds\n",
                                        ''), ({}, True))
        with self.assertRaises(ValueError):
            checks.metrics('td:linkmap-below', '', '')

    def test_keep_freeze_left_with_the_keep_files(self) -> None:
        # The two frozen keep files were deleted, and the check that froze
        # them went with them (TOOLING 344); links.tsv is the one list.
        self.assertNotIn('keep-freeze', checks.commands_for('core'))

    def test_a_linkmap_edit_invalidates_a_saved_receipt(self) -> None:
        manifest = self.tree.place('core', 'links')
        manifest.parent.mkdir(parents=True, exist_ok=True)
        manifest.write_text('# kind\tid\tdialogue\ttopic\tcount\tnote\n')
        before = checks.basis(self.tree, 'core')
        self.assertIn(self.rel(manifest), before)
        manifest.write_text(manifest.read_text() + 'link\t1\t\tx\t\t\n')
        self.assertNotEqual(before, checks.basis(self.tree, 'core'))

    def test_a_rescan_reads_only_files_that_may_have_changed(self) -> None:
        manifest = self.tree.place('core', 'links')
        write(manifest, '# kind\n')
        rel = self.rel(manifest)
        first = checks.scan(self.tree, 'core')
        # A digest no read can give shows which files the rescan took over.
        planted = checks.Scan(dict.fromkeys(first.digests, 'planted'), first.statuses,
                              first.started_ns)
        # Fresh files are read again: their status may hide a write.
        self.assertNotIn('planted', checks.scan(self.tree, 'core', planted).digests.values())
        with patch.object(checks.cache, 'RACY_NS', -10**18):
            # Old enough, and unchanged: kept unread.
            self.assertEqual(checks.scan(self.tree, 'core', planted).digests, planted.digests)
            write(manifest, '# kind\tid\n')
            again = checks.scan(self.tree, 'core', planted)
        self.assertNotEqual(again.digests[rel], 'planted')
        self.assertEqual(first.changed(checks.scan(self.tree, 'core')), [rel])

    def test_a_reused_status_catches_a_replacement_with_identical_bytes(self) -> None:
        path = self.tree.place('core', 'links')
        write(path, '# kind\n')
        before = checks.scan(self.tree, 'core')
        new = path.with_suffix('.new')
        shutil.copyfile(path, new)
        new.replace(path)
        after = checks.scan(self.tree, 'core', before)
        rel = self.rel(path)
        self.assertEqual(before.changed(after), [])
        entry = {'stats': {rel: before.regular[rel]}}
        self.assertEqual(before.changed(after, [entry]), [rel])

    def test_a_basis_file_swapped_for_a_link_to_the_same_bytes_is_a_change(self) -> None:
        # A probe trusts a basis path's kind for the whole run
        # (cache.py#Hashes), so the end of the run must see a kind change.
        manifest = self.tree.place('core', 'links')
        write(manifest, '# kind\n')
        first = checks.scan(self.tree, 'core')
        self.assertIn(self.rel(manifest), first.regular)
        copy = manifest.with_name('links-copy.txt')
        shutil.copyfile(manifest, copy)
        manifest.unlink()
        manifest.symlink_to(copy)
        later = checks.scan(self.tree, 'core')
        self.assertEqual(later.digests[self.rel(manifest)], first.digests[self.rel(manifest)])
        self.assertNotIn(self.rel(manifest), later.regular)
        self.assertEqual(first.changed(later), [self.rel(manifest)])

    def test_the_unit_tests_gate_the_receipt_and_never_see_git_variables(self) -> None:
        # Run inside a git hook, a test that ran `git init` or `git add` in a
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

    def test_the_basis_reads_only_paths_the_receipt_tree_counts_as_inputs(self) -> None:
        # One file of every kind the basis hashes; `is_input` must count each,
        # or an untracked one would stay out of the receipt's tree.
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            fixture = build(root, Declared('core', masters=['M'], plugins=[('core', 'M')]))
            write(fixture.plugin_dirs('core')[0] / '01_Book.json', '[]')
            write(fixture.place('core', 'dupes-keep'), '')
            for name in ('tools/a/b.py', 'tools/c.sh', 'tests/e.py',
                         'flake.nix', 'flake.lock', 'justfile', 'README.md', 'docs/f/g.md',
                         'docs/DECISIONS.md', '.claude/workflows/h.js'):
                write(root / name, '')
            found = checks.basis(fixture, 'core')
            self.assertEqual(len(found), 13)
            for path in found:
                self.assertTrue(checks.is_input(path), path)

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
        # plan/261020-0900/FU2: the build must reach its plugin loop, so a
        # failure before it (a module the fixture lacks) cannot pass the test.
        tree = build(self.root, Declared('core', masters=['M'],
                                         plugins=[('first', 'M'), ('second', 'M')]))
        first, second = tree.plugin_dirs('core')
        write(first / 'records.json', '[]')
        write(second / 'records.json', '[]')
        write(tree.place('core', 'ini-source'), '[]')
        write(tree.place('core', 'ini-built'), '')
        # The recipe runs the layout module and the tools from the fixture
        # root, which tools/repo.py finds by its justfile and .git.
        checkout(self.root)
        converter = self.root / 'failing-tes3conv'
        converter.write_text('#!/bin/sh\nexit 17\n')
        converter.chmod(0o755)
        # plan/261104-1610/PO2: the failure keeps the previous plugins.
        old = write(tree.out('core') / 'first.esp', 'old first')
        # The archive step runs first: a git checkout of the assets and a
        # stand-in archive tool let it pass.
        subprocess.run(['git', 'init', '-q'], cwd=self.root, check=True, env=isolated_git_env())
        write(self.root / 'bin' / 'dream_archivetool',
              '#!/bin/sh\n[ "$1" != create ] || : > "$2"\n').chmod(0o755)
        env = {**os.environ, 'PATH': f"{self.root / 'bin'}{os.pathsep}{os.environ['PATH']}"}
        command = ['just', f'tes3conv={converter}', 'build']
        result = subprocess.run(command, cwd=self.root, capture_output=True, text=True, env=env)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('returned non-zero exit status 17', result.stderr)
        self.assertIn('the previous output is kept', result.stderr)
        self.assertIn('build: first', result.stdout)
        self.assertNotIn('build: second', result.stdout)
        self.assertEqual(old.read_text(), 'old first')
        write(first / 'records.json', 'invalid json')
        result = subprocess.run(command, cwd=self.root, capture_output=True, text=True, env=env)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('build: first', result.stdout)
        self.assertNotIn('build: second', result.stdout)
        self.assertIn('records.json', result.stderr)
        self.assertEqual(old.read_text(), 'old first')

    def test_a_snapshot_run_names_the_checkout_as_its_root(self) -> None:
        origin = self.root / 'checkout'
        asked: list[Path] = []

        def head_trees(root: Path) -> dict[str, int]:
            asked.append(root)
            return {}
        with contextlib.redirect_stdout(io.StringIO()), \
                patch.object(checks.since, 'head_trees', head_trees):
            receipt = checks.execute(self.tree, 'core', self.out, self.commands(),
                                     origin=origin)
        self.assertTrue(receipt['passed'])
        self.assertEqual(receipt['root'], str(origin))
        self.assertEqual(receipt['snapshot'], str(self.root))
        # The baseline is the checkout's HEAD, not the snapshot's commit.
        self.assertEqual(asked, [origin])

    def test_the_cli_runs_a_checkout_in_its_snapshot_under_the_lock(self) -> None:
        # A git checkout's run goes to `run_in_snapshot` with the resolved
        # receipt folder, while this runner holds the build lock and its
        # mark is in the environment the snapshot's runner inherits.
        self.unheld()
        lock_path = self.root / TMP / build_lock.LOCK
        calls: list[tuple[str, str, Path, bool, str | None]] = []

        def recorded(tree: layout.Tree, layer: str, tree_id: str, out: Path,
                     reuse: bool) -> int:
            with lock_path.open('a') as lock, self.assertRaises(BlockingIOError):
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            calls.append((layer, tree_id, out, reuse, os.environ.get(build_lock.HELD)))
            return 3
        with layout.override(self.tree), \
                patch.object(checks, 'worktree_tree', lambda _root: 'T'), \
                patch.object(checks, 'run_in_snapshot', recorded):
            self.assertEqual(checks.main(['--out', str(self.out), '--reuse']), 3)
        self.assertEqual(calls, [('core', 'T', self.out.resolve(), True, '1')])
        self.assertNotIn(build_lock.HELD, os.environ)
        with lock_path.open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)


class SnapshotTests(unittest.TestCase):
    """A run checks a git worktree holding the tree as the run began
    (`snapshot`), so an edit to the checkout during the run changes nothing
    it reads."""

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve() / 'repo'
        self.root.mkdir()
        env = patch.dict(os.environ, {'GIT_CONFIG_GLOBAL': os.devnull,
                                      'GIT_CONFIG_NOSYSTEM': '1'})
        env.start()
        self.addCleanup(env.stop)
        write(self.root / '.gitignore', (ROOT / '.gitignore').read_text())
        write(self.root / 'layers' / 'a.txt', 'one\n')
        write(self.root / 'tools' / 'x.py', '')
        for name in checks.LINKED:
            (self.root / name).mkdir()
        self.git(self.root, 'init', '--quiet')
        self.git(self.root, 'add', '.')
        self.git(self.root, '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '--quiet',
                 '-m', 'base')

    def git(self, where: Path, *args: str) -> str:
        return subprocess.run(['git', *args], cwd=where, env=checks.without_git_env(),
                              capture_output=True, text=True, check=True).stdout

    def take(self) -> Path:
        tree_id = checks.worktree_tree(self.root)
        assert tree_id is not None
        with checks.snapshot(self.root, tree_id) as (place, _):
            return place

    def test_slots_follow_checkouts_without_rewriting_unchanged_files(self) -> None:
        other = self.root.parent / 'other'
        self.git(self.root, 'worktree', 'add', '-q', '--detach', str(other))
        write(other / layout.LAYERS_DIR / 'a.txt', 'changed')
        sentinel = write(self.root / checks.TMP / 'keep', 'mine')
        place = self.take()
        kept = place / 'tools/x.py'
        before = kept.stat()
        write(place / 'tools/__pycache__/junk.pyc', 'old')
        gitdir = Path(self.git(place, 'rev-parse', '--absolute-git-dir').strip())
        write(gitdir / 'index.lock', '')
        tree_id = checks.worktree_tree(other)
        assert tree_id is not None
        with checks.snapshot(other, tree_id) as (second, _):
            self.assertEqual(second, place)
            self.assertEqual((place / layout.LAYERS_DIR / 'a.txt').read_text(), 'changed')
            self.assertEqual((kept.stat().st_ino, kept.stat().st_mtime_ns),
                             (before.st_ino, before.st_mtime_ns))
            self.assertFalse((place / 'tools/__pycache__/junk.pyc').exists())
            self.assertEqual((place / checks.TMP).readlink(), other / checks.TMP)
            self.assertFalse((place / 'references').is_symlink())
            self.assertEqual(sentinel.read_text(), 'mine')
            with checks.snapshot(self.root, tree_id) as (third, _):
                self.assertNotEqual(third, place)
                self.assertNotIn(self.take(), (place, third))

    def test_a_job_keeps_its_slot_after_the_caller_closes_it(self) -> None:
        tree_id = checks.worktree_tree(self.root)
        assert tree_id is not None
        with checks.snapshot(self.root, tree_id) as (place, fd):
            job = subprocess.Popen([sys.executable, '-c', 'import sys; sys.stdin.read()'],
                                   cwd=place, stdin=subprocess.PIPE, pass_fds=(fd,),
                                   start_new_session=True)
        with job:
            self.assertNotEqual(self.take(), place)
        self.assertEqual(self.take(), place)

    def test_a_foreign_folder_is_never_cleaned(self) -> None:
        foreign = self.root / checks.SNAPSHOTS / 'slot-1'
        sentinel = write(foreign / 'mine', 'keep')
        self.assertNotEqual(self.take(), foreign)
        self.assertEqual(sentinel.read_text(), 'keep')

    def test_quick_checks_follow_the_snapshot_edit(self) -> None:
        layer = self.root / layout.LAYERS_DIR / 'core'
        write(layer / layout.PARTS['links'].path, 'changed')
        self.assertIn('script-compile', checks.deferred_checks(self.take()))
        write(layer / layout.PARTS['plugins'].path / 'M/01_Dialogue/01_hi.json', '[]')
        write(layer / layout.PARTS['player-sex-reviewed'].path, 'reviewed')
        self.assertEqual(checks.deferred_checks(self.take()),
                         {'link-oracle', 'merge-order', 'load-order', 'layer-clash'})
        pairs = write(layer / layout.PARTS['player-sex-pairs'].path, 'changed')
        self.assertEqual(checks.deferred_checks(self.take()), set())
        pairs.unlink()
        write(layer / layout.PARTS['overrides'].path, 'new')
        self.assertEqual(checks.deferred_checks(self.take()), set())

    def test_the_snapshot_holds_the_tree_and_no_later_edit(self) -> None:
        (self.root / 'layers' / 'a.txt').write_text('two\n')
        write(self.root / 'docs' / 'new.md', 'new\n')
        write(self.root / 'junk.txt', 'not an input\n')
        place = self.take()
        self.assertEqual((place / 'layers' / 'a.txt').read_text(), 'two\n')
        self.assertEqual((place / 'docs' / 'new.md').read_text(), 'new\n')
        self.assertFalse((place / 'junk.txt').exists())
        for name in checks.LINKED:
            self.assertEqual((place / name).readlink(), self.root / name)
        # The links are ignored: the snapshot's status is clean, and the
        # checkout does not list its snapshot.
        self.assertEqual(self.git(place, 'status', '--porcelain'), '')
        self.assertNotIn('tmp', self.git(self.root, 'status', '--porcelain'))
        (self.root / 'layers' / 'a.txt').write_text('three\n')
        self.assertEqual((place / 'layers' / 'a.txt').read_text(), 'two\n')

    def test_a_new_snapshot_follows_the_tree_exactly(self) -> None:
        place = self.take()
        head = self.git(place, 'rev-parse', 'HEAD')
        self.assertEqual(self.take(), place)
        self.assertEqual(self.git(place, 'rev-parse', 'HEAD'), head, 'same tree, same commit')
        write(place / 'layers' / 'stray.txt', 'left by a check\n')
        (self.root / 'tools' / 'x.py').unlink()
        (self.root / 'layers' / 'a.txt').write_text('two\n')
        self.take()
        self.assertFalse((place / 'layers' / 'stray.txt').exists())
        self.assertFalse((place / 'tools' / 'x.py').exists())
        self.assertEqual((place / 'layers' / 'a.txt').read_text(), 'two\n')
        self.assertTrue((place / checks.TMP).is_symlink())
        # A snapshot whose folder went is made again.
        shutil.rmtree(place)
        self.assertEqual((self.take() / 'layers' / 'a.txt').read_text(), 'two\n')

    def test_a_checkout_without_out_gets_one_that_its_snapshot_links(self) -> None:
        # A build writes `out` mid-run: a private folder made then changed
        # the snapshot's root under every below record sealed in that run,
        # and no two layers' runs shared their plugins.
        shutil.rmtree(self.root / checks.OUT)
        shutil.rmtree(self.root / 'references')
        place = self.take()
        self.assertTrue((self.root / checks.OUT).is_dir())
        self.assertEqual((place / checks.OUT).readlink(), self.root / checks.OUT)
        self.assertFalse((place / 'references').exists(), 'the references stay optional')
        # A private folder an earlier run left gives way to the link.
        (place / checks.OUT).unlink()
        write(place / checks.OUT / 'stale.esp', 'x')
        self.take()
        self.assertEqual((place / checks.OUT).readlink(), self.root / checks.OUT)
        self.assertFalse((self.root / checks.OUT / 'stale.esp').exists())

    def test_the_tree_holds_an_edit_racily_clean_in_the_index(self) -> None:
        # A same-size edit in the second the index was written leaves
        # stat data git cannot tell apart, so git compares content for an
        # entry no older than its index. Setting the mtimes, and ignoring
        # ctime, which no call can set, stands in for that second.
        self.git(self.root, 'config', 'core.trustctime', 'false')
        a, index = self.root / 'layers' / 'a.txt', self.root / '.git' / 'index'
        past = int(os.stat(index).st_mtime) - 100
        os.utime(a, (past, past))
        rel = a.relative_to(self.root).as_posix()
        self.git(self.root, 'add', rel)
        a.write_text('two\n')
        os.utime(a, (past, past))
        os.utime(index, (past, past))
        tree_id = checks.worktree_tree(self.root)
        assert tree_id is not None
        self.assertEqual(self.git(self.root, 'cat-file', '-p', f'{tree_id}:{rel}'),
                         'two\n')

    def test_a_snapshot_receipt_names_its_baseline_in_the_checkout(self) -> None:
        # Every path the receipt saves names the checkout, not the snapshot
        # it ran in, so the receipt still points at the right files after
        # the snapshot's links go elsewhere (plan I5).
        origin = build(self.root, Declared('core', masters=['M'], plugins=[('core', 'M')]))
        self.git(self.root, 'add', '.')
        self.git(self.root, '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '--quiet',
                 '-m', 'layer')
        head = self.git(self.root, 'rev-parse', 'HEAD^{tree}').strip()
        before = checks.receipts(origin, 'core') / 'a'
        write(before / 'receipt.json', json.dumps({'tree': head, 'checks': []}, indent=2))
        place = self.take()
        snap = layout.Tree(place)
        out = checks.receipts(snap, 'core') / 'b'
        commands = {'typecheck': [sys.executable, '-c',
                                  'print("typecheck: 0 kind mismatches")']}
        with contextlib.redirect_stdout(io.StringIO()) as shown, \
                patch.object(checks, 'fingerprint', lambda *_a: {}):
            receipt = checks.execute(snap, 'core', out, commands, origin=self.root)
        self.assertTrue(receipt['passed'])
        self.assertEqual(receipt['root'], str(self.root))
        self.assertEqual(receipt['baseline'], {'commit': 'HEAD', 'receipt': str(before)})
        self.assertIn(f'baseline: HEAD, {before}', shown.getvalue())
        other = self.root.parent / 'other'
        self.git(self.root, 'worktree', 'add', '-q', '--detach', str(other))
        with checks.snapshot(other, head) as (borrowed, _):
            self.assertEqual(borrowed, place)
            self.assertEqual((borrowed / checks.TMP).readlink(), other / checks.TMP)
            self.assertTrue((Path(receipt['baseline']['receipt']) / 'receipt.json').exists())
        # The receipt landed in the checkout's tmp, through the link.
        self.assertTrue((checks.receipts(origin, 'core') / 'b' / 'receipt.json').is_file())

    def test_a_receipt_path_in_a_linked_folder_goes_through_the_link(self) -> None:
        place = self.root / checks.SNAPSHOTS / 'core'
        receipt = self.root / checks.TMP / 'core' / 'checks' / 'r'
        self.assertEqual(checks.in_snapshot(self.root, place, receipt),
                         place / checks.TMP / 'core' / 'checks' / 'r')
        for elsewhere in (self.root / 'layers' / 'r', Path('/elsewhere/r')):
            self.assertEqual(checks.in_snapshot(self.root, place, elsewhere), elsewhere)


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


class ChecksDocTests(unittest.TestCase):
    """docs/checks.md has one entry per check name of the set, and no other:
    an agent meeting a failure finds its fix and keep path there."""

    ENTRY = re.compile(r'^### `([^`]+)`$', re.MULTILINE)
    # An entry may leave out the last three: the guide says a missing field
    # means none.
    REQUIRED: tuple[str, ...] = ('Guards', 'Fix')
    LABELS: tuple[str, ...] = (*REQUIRED, 'Report', 'Keep', 'Rule')

    def entries(self) -> dict[str, str]:
        text = (ROOT / 'docs' / 'checks.md').read_text(encoding='utf-8')
        parts = self.ENTRY.split(text)
        names, bodies = parts[1::2], parts[2::2]
        self.assertEqual(len(names), len(set(names)), 'an entry is repeated')
        return dict(zip(names, bodies))

    def test_every_check_has_one_entry_and_every_entry_a_check(self) -> None:
        # A mod layer's checks are its own names with the layer's prefix;
        # mod_commands names them even where no mod layer is declared.
        names = {checks.base_name(name) for name in
                 [*checks.commands_for('core'), *checks.mod_commands('mod')]}
        documented = set(self.entries())
        self.assertEqual(sorted(names - documented), [], 'checks with no entry')
        self.assertEqual(sorted(documented - names), [], 'entries naming no check')

    def test_every_entry_gives_the_required_labels_and_no_unknown_one(self) -> None:
        for name, body in self.entries().items():
            with self.subTest(check=name):
                found = re.findall(r'(?m)^- (\w+): ', body)
                self.assertEqual(set(self.REQUIRED) - set(found), set(), 'missing')
                self.assertEqual(set(found) - set(self.LABELS), set(), 'unknown')
                self.assertEqual(len(found), len(set(found)), 'a label is repeated')


if __name__ == '__main__':
    unittest.main()
