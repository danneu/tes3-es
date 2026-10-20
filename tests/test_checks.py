"""Failure visibility and source binding for the sequential check runner."""
import contextlib
import fcntl
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from typing import Any, TypeAlias
from unittest.mock import patch

from tools.repo import ROOT
from tools.checks import runner as checks

JsonObject: TypeAlias = dict[str, Any]


class ChecksTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / 'src/core').mkdir(parents=True)
        self.source = self.root / 'src/core/dialogue.json'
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
        with patch.object(checks, 'COMMANDS', commands), contextlib.redirect_stdout(io.StringIO()):
            receipt = checks.execute(self.root, self.out)
            status = checks.inspect(self.root, self.out)
        return receipt, status

    def test_production_commands_align_once_then_use_leaf_recipes(self) -> None:
        self.assertEqual(checks.COMMANDS['align'], ['just', 'align'])
        self.assertEqual(list(checks.COMMANDS).count('align'), 1)
        for name in ('lint', 'typecheck', 'topics',
                     'coverage', 'esm-reverts', 'dupes'):
            self.assertTrue(checks.COMMANDS[name][1].startswith('_'))
        # linkmap is the link gate; topic-graph is a diagnostic (TOOLING 323).
        self.assertNotIn('topic-graph', checks.COMMANDS)
        self.assertIn('linkmap', checks.COMMANDS)
        self.assertEqual(checks.metrics('align', '', ''), ({}, True))

    def test_success_retains_full_logs_and_readonly_status(self) -> None:
        receipt, status = self.run_checks()
        self.assertTrue(receipt['passed'])
        self.assertTrue(status['passed'])
        self.assertEqual(len(receipt['checks']), 5)
        self.assertIn('full diagnostic', (self.out / 'lint.stderr.log').read_text())
        before = (self.out / 'receipt.json').read_bytes()
        with patch.object(checks, 'COMMANDS', self.commands()):
            checks.inspect(self.root, self.out)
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
                 '40 Voice groups, 99 records (not ratcheted) -> loose.tsv')
        self.errors['twins'] = ('twin-drift: 7 groups, 20 records, 0 stale (2 kept) -> out.tsv\n'
                                + loose)
        receipt, status = self.run_checks()
        self.assertTrue(status['passed'])
        row = next(r for r in receipt['checks'] if r['name'] == 'twins')
        self.assertEqual(row['metrics'], {'groups': 7, 'stale': 0,
                                          'speakerless': 3, 'voice': 40})
        self.assertFalse(checks.metrics(
            'twins', '', 'twin-drift: 0 groups, 0 records, 1 stale (0 kept) -> out.tsv\n'
            + loose)[1])
        with self.assertRaises(ValueError):   # the speakerless line is required
            checks.metrics('twins', '', 'twin-drift: 0 groups, 0 records, 0 stale (0 kept) -> o')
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
            'from pathlib import Path; Path("src/core/dialogue.json").write_text("[1]"); '})
        self.assertFalse(status['passed'])
        self.assertEqual(receipt['changed_inputs'], ['src/core/dialogue.json'])

    def test_added_deleted_and_changed_rules_invalidate_saved_pass(self) -> None:
        self.run_checks()
        with patch.object(checks, 'COMMANDS', self.commands()):
            added = self.root / 'src/core/new.json'
            added.write_text('[]')
            self.assertFalse(checks.inspect(self.root, self.out)['passed'])
            added.unlink()
            self.source.unlink()
            self.assertFalse(checks.inspect(self.root, self.out)['passed'])
            self.source.write_text('[]')
            (self.root / 'spell-allow.txt').write_text('new-word')
            self.assertFalse(checks.inspect(self.root, self.out)['passed'])

    def test_changed_or_missing_logs_invalidate_saved_pass(self) -> None:
        self.run_checks()
        with patch.object(checks, 'COMMANDS', self.commands()):
            log = self.out / 'build.stdout.log'
            log.write_text('different')
            self.assertFalse(checks.inspect(self.root, self.out)['passed'])
            log.unlink()
            self.assertFalse(checks.inspect(self.root, self.out)['passed'])

    def test_reuse_refused_and_interruption_never_passes(self) -> None:
        self.run_checks()
        before = (self.out / 'receipt.json').read_bytes()
        with self.assertRaises(FileExistsError):
            self.run_checks()
        self.assertEqual(before, (self.out / 'receipt.json').read_bytes())
        self.out = self.root / 'interrupted'
        with patch.object(checks.subprocess, 'run', side_effect=KeyboardInterrupt), \
                contextlib.redirect_stdout(io.StringIO()), self.assertRaises(KeyboardInterrupt):
            checks.execute(self.root, self.out)
        self.assertFalse(checks.inspect(self.root, self.out)['passed'])
        self.assertEqual(json.loads((self.out / 'receipt.json').read_text())['status'], 'interrupted')

    def test_missing_executable_retains_failure(self) -> None:
        commands = self.commands()
        commands['build'] = [str(self.root / 'missing-command')]
        with patch.object(checks, 'COMMANDS', commands), contextlib.redirect_stdout(io.StringIO()):
            receipt = checks.execute(self.root, self.out)
        self.assertFalse(receipt['passed'])
        self.assertIsNone(receipt['checks'][2]['exit_code'])

    def test_cli_failure_status_and_concurrent_runner_refusal(self) -> None:
        self.outputs['typecheck'] = 'typecheck: 1 kind mismatches'
        with patch.object(checks, 'ROOT', self.root), \
                patch.object(checks, 'COMMANDS', self.commands()), \
                contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            with patch.object(sys, 'argv', ['checks', '--out', str(self.out)]):
                self.assertEqual(checks.main(), 1)
            before = (self.out / 'receipt.json').read_bytes()
            with patch.object(sys, 'argv', ['checks', '--status', str(self.out)]):
                self.assertEqual(checks.main(), 1)
            self.assertEqual(before, (self.out / 'receipt.json').read_bytes())
            with (self.root / 'tmp/pass6-checks.lock').open('a') as lock:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                other = self.root / 'other'
                with patch.object(sys, 'argv', ['checks', '--out', str(other)]):
                    self.assertEqual(checks.main(), 1)
                self.assertFalse(other.exists())

    def test_esm_reverts_metric_parses_json_receipt(self) -> None:
        clean = {'reverts': 0, 'drift': 0, 'stale': 0}
        self.assertEqual(checks.metrics('esm-reverts', json.dumps(clean), ''), (clean, True))
        for bad in ({'reverts': 0, 'drift': 2, 'stale': 0}, {'reverts': 0, 'drift': 0, 'stale': 1}):
            self.assertEqual(checks.metrics('esm-reverts', json.dumps(bad), ''), (bad, False))

    def test_esm_reverts_runs_for_staged_cell_file(self) -> None:
        empty: checks.BlobReader = lambda side, name: b'[]'
        for path in ('src/core/30_Cell/0001_Hall.json', 'esm-drift-keep.tsv'):
            self.assertTrue(checks.affects_structure('esm-reverts', [path], empty), path)

    def test_esm_reverts_skipped_for_dialogue_only_staged_set(self) -> None:
        path = 'src/core/31_Dialogue/0001_topic.json'
        before = json.dumps([{'type': 'DialogueInfo', 'id': '1',
                             'text': 'Before', 'speaker_id': 'npc'}]).encode()
        after = json.dumps([{'type': 'DialogueInfo', 'id': '1',
                            'text': 'After', 'speaker_id': 'npc'}]).encode()
        blobs = {('head', path): before, ('index', path): after}
        reader = lambda side, name: blobs.get((side, name))
        self.assertFalse(checks.affects_structure('esm-reverts', [path], reader))

    def test_esm_reverts_runs_for_staged_type_file(self) -> None:
        path = 'src/core/13_MiscItem.json'
        empty: checks.BlobReader = lambda side, name: b'{}'
        self.assertTrue(checks.affects_structure('esm-reverts', [path], empty))

    def test_cell_stubs_runs_for_staged_cell_file(self) -> None:
        empty: checks.BlobReader = lambda side, name: b'[]'
        for path in ('src/core/30_Cell/0001_Hall.json', 'src/core/00_Header.json'):
            self.assertTrue(checks.affects_structure('cell-stubs', [path], empty), path)
        for path in ('src/core/13_MiscItem.json', 'src/core/31_Dialogue/0001_topic.json'):
            self.assertFalse(checks.affects_structure('cell-stubs', [path], empty), path)

    def test_cell_stubs_metric_parses_json_receipt(self) -> None:
        self.assertEqual(checks.metrics('cell-stubs', '{"missing": 0, "orphan": 0}', ''),
                         ({'missing': 0, 'orphan': 0}, True))
        self.assertEqual(checks.metrics('cell-stubs', '{"missing": 3, "orphan": 0}', ''),
                         ({'missing': 3, 'orphan': 0}, False))
        self.assertEqual(checks.metrics('cell-stubs', '{"missing": 0, "orphan": 1}', ''),
                         ({'missing': 0, 'orphan': 1}, False))

    def test_digest_runs_when_a_log_or_the_digest_is_staged(self) -> None:
        empty: checks.BlobReader = lambda side, name: b'[]'
        for path in ('DECISIONS.md', 'TOOLING.md', 'DIGEST.md'):
            self.assertTrue(checks.affects_structure('digest', [path], empty), path)
        for path in ('STATUS.md', 'README.md', 'src/core/13_MiscItem.json'):
            self.assertFalse(checks.affects_structure('digest', [path], empty), path)

    def test_digest_metric_gates_missing_and_unknown(self) -> None:
        self.assertEqual(checks.metrics('digest', '{"missing": 0, "unknown": 0}', ''),
                         ({'missing': 0, 'unknown': 0}, True))
        self.assertFalse(checks.metrics('digest', '{"missing": 1, "unknown": 0}', '')[1])
        self.assertFalse(checks.metrics('digest', '{"missing": 0, "unknown": 2}', '')[1])

    def test_digest_inputs_are_in_the_receipt_basis(self) -> None:
        (self.root / 'DIGEST.md').write_text('- (D1)\n')
        self.assertIn('DIGEST.md', checks.basis(self.root))

    def test_cell_stubs_is_a_structural_gate(self) -> None:
        self.assertIn('cell-stubs', checks.STRUCTURAL_CHECKS)
        self.assertEqual(checks.COMMANDS['cell-stubs'], ['just', '_cell-stubs', '--json'])

    def test_dialogue_prose_does_not_run_structural_checks(self) -> None:
        path = 'src/core/31_Dialogue/0001_topic.json'
        before = json.dumps([{'type': 'Dialogue', 'id': 'topic'},
                             {'type': 'DialogueInfo', 'id': '1',
                              'text': 'Before', 'speaker_id': 'npc'}]).encode()
        after = json.dumps([{'type': 'Dialogue', 'id': 'topic'},
                            {'type': 'DialogueInfo', 'id': '1',
                             'text': 'After', 'speaker_id': 'npc'}]).encode()
        blobs = {('head', path): before, ('index', path): after}
        reader = lambda side, name: blobs.get((side, name))
        self.assertFalse(checks.affects_structure('topics', [path], reader))
        self.assertFalse(checks.affects_structure('dupes', [path], reader))

    def test_linkmap_checks_run_for_dialogue_prose_scripts_and_the_manifest(self) -> None:
        """Any dialogue text can gain or lose a link and a script's AddTopic
        teaches a topic, so prose that skips topics/dupes still runs them."""
        empty: checks.BlobReader = lambda side, name: b'[]'
        for name in ('linkmap', 'linkmap-learnable'):
            for path in ('src/core/31_Dialogue/0001_topic.json',
                         'src/core/08_Script.json', 'linkmap/links.tsv',
                         'topics.tsv'):
                self.assertTrue(checks.affects_structure(name, [path], empty), path)
            self.assertFalse(checks.affects_structure(
                name, ['src/core/16_Npc.json', 'scratch/x.md'], empty))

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
        self.assertNotIn('keep-freeze', checks.COMMANDS)

    def test_a_linkmap_edit_invalidates_a_saved_receipt(self) -> None:
        manifest = self.root / 'linkmap' / 'links.tsv'
        manifest.parent.mkdir()
        manifest.write_text('# kind\tid\tdialogue\ttopic\tword\tnote\n')
        before = checks.basis(self.root)
        self.assertIn('linkmap/links.tsv', before)
        manifest.write_text(manifest.read_text() + 'link\t1\t\tx\t\t\n')
        self.assertNotEqual(before, checks.basis(self.root))

    def test_blank_or_structural_dialogue_edits_fail_safe(self) -> None:
        path = 'src/core/31_Dialogue/0001_topic.json'
        before = json.dumps([{'type': 'DialogueInfo', 'id': '1',
                             'text': '', 'speaker_id': 'npc'}]).encode()
        speaking = json.dumps([{'type': 'DialogueInfo', 'id': '1',
                               'text': 'Now speaks', 'speaker_id': 'npc'}]).encode()
        filtered = json.dumps([{'type': 'DialogueInfo', 'id': '1',
                               'text': '', 'speaker_id': 'other'}]).encode()

        def changed(after: bytes) -> checks.BlobReader:
            blobs = {('head', path): before, ('index', path): after}
            return lambda side, name: blobs.get((side, name))

        self.assertFalse(checks.affects_structure('topics', [path], changed(speaking)))
        self.assertTrue(checks.affects_structure('dupes', [path], changed(speaking)))
        # esm-reverts compares an info's non-text fields with the masters
        # (TOOLING 212 as amended): a speaker change runs it, a text change
        # does not.
        for name in ('topics', 'dupes', 'esm-reverts'):
            self.assertTrue(checks.affects_structure(name, [path], changed(filtered)))
        self.assertFalse(checks.affects_structure('esm-reverts', [path], changed(speaking)))

    def test_registry_checker_and_source_changes_force_their_checks(self) -> None:
        empty: checks.BlobReader = lambda side, path: b'{}'
        self.assertTrue(checks.affects_structure('topics', ['topics.tsv'], empty))
        self.assertTrue(checks.affects_structure('dupes', ['topics.tsv'], empty))
        self.assertFalse(checks.affects_structure('topics', ['dupes-keep.tsv'], empty))
        self.assertTrue(checks.affects_structure('dupes', ['dupes-keep.tsv'], empty))
        path = 'terms/core/collection.json'
        before = json.dumps({'version': 1, 'id': 'core', 'parent': None,
                             'en': ['en'], 'es': ['es'], 'terms': []}).encode()
        term_only = json.dumps({'version': 1, 'id': 'core', 'parent': None,
                                'en': ['en'], 'es': ['es'],
                                'terms': [{'id': 'new'}]}).encode()
        source = json.dumps({'version': 1, 'id': 'core', 'parent': None,
                             'en': ['different'], 'es': ['es'], 'terms': []}).encode()

        def reader(after: bytes) -> checks.BlobReader:
            blobs = {('head', path): before, ('index', path): after}
            return lambda side, name: blobs.get((side, name))

        for name in checks.STRUCTURAL_CHECKS:
            self.assertFalse(checks.affects_structure(name, [path], reader(term_only)))
            self.assertTrue(checks.affects_structure(name, [path], reader(source)))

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
        (self.root / 'src/second').mkdir()
        (self.root / 'src/second/records.json').write_text('[]')
        result = subprocess.run(build, cwd=self.root, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn('build: second', result.stdout)
        self.source.write_text('invalid json')
        result = subprocess.run(build, cwd=self.root, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn('build: second', result.stdout)


if __name__ == '__main__':
    unittest.main()
