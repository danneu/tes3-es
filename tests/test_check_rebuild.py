"""plan/261104-2045/D6, I3, PO6: `just check` keeps every mod layer current.
The runner's build jobs are the recorded rebuild of its mod layers
(tools/checks/runner.py#Rebuild): a run after an edit to code a mod build
imports rebuilds the stale layers once and seals their records, a run with
nothing changed rebuilds nothing, and no check reads a failed build."""
from __future__ import annotations

import contextlib
import fcntl
import io
import json
import os
from pathlib import Path
import shutil
from typing import Any
import unittest
from unittest import mock

import mod_fixture as fx
from fixture_layers import Declared, write
from test_build_record import Chain, KidChain
from tools import layout
from tools.build import lock, record
from tools.checks import runner
from tools.layout import TMP
from tools.mods import generate
from tools.tree import english
from tools.voice import rebuild

JsonObject = dict[str, Any]
# The fixture's two mod layers, both on core.
LAYERS = ('ed', 'ed2')
# The checks of each mod layer a run makes: the records chain's two steps,
# the pack, a check that reads the built records and fails on a stale
# build, and one that reads a side file the build writes beside them (the
# draft's placed plugin).
MOD_CHECKS = ('mod-source', 'build', 'pack', 'voice-text', 'load-order')


@unittest.skipUnless(shutil.which('just'), 'just is required for the runner tests')
class RecordedRebuildTests(Chain):
    """Whole runs of the runner over the fixture (`Chain`) with a second
    mod layer, `ed2`, beside `ed`."""

    def make(self, records: list[JsonObject], core: dict[str, list[JsonObject]],
             store: list[JsonObject] | None = None,
             clips: tuple[str, ...] = ('a/m/X1.mp3',)) -> layout.Tree:
        tree = fx.make(self.root, records=records, core_files=core, store=store, draft=True,
                       extra=[Declared('ed2', parent='core', mod='Other.ESP', draft=True)])
        fx.write_source(tree, 'ed2', records)
        fx.write_store(tree, 'ed2', store if store is not None else [fx.header_own(records)])
        write(tree.place('ed2', 'leeme'), 'Otro mod @VERSION@\n')
        override = layout.override(tree)
        override.__enter__()
        self.addCleanup(override.__exit__, None, None, None)
        for clip in clips:
            path = tree.place('core', 'audio') / clip
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b'mp3')
        self.tree = tree
        return tree

    def setUp(self) -> None:
        super().setUp()
        self.runs = 0
        self.printed = ''

    def commands(self) -> dict[str, list[str]]:
        """Core's alignment and build, and each mod layer's `MOD_CHECKS`,
        as the real check set names them."""
        core = runner.layer_commands('core')
        out = {'align': core['align'], 'build': core['build']}
        for layer in LAYERS:
            mods = runner.mod_commands(layer)
            out.update((f'{layer}:{name}', mods[f'{layer}:{name}']) for name in MOD_CHECKS)
        return out

    def run_checks(self, reuse: bool = False) -> JsonObject:
        """One run of the runner, its loader included, as `just check`
        makes it (`just check-quick` with `reuse`)."""
        self.runs += 1
        self.steps.write_text('')
        out = self.root / 'receipts' / f'run-{self.runs}'
        with mock.patch.dict(os.environ, self.env, clear=True), \
                mock.patch.object(runner, 'worktree_tree', lambda _root: 'fixture'), \
                mock.patch.object(runner, 'fingerprint', lambda _layout, _layer: {}), \
                contextlib.redirect_stdout(io.StringIO()) as printed:
            receipt = runner.execute(self.tree, 'core', out, self.commands(), reuse=reuse,
                                     fork=True)
        self.printed = printed.getvalue()
        return receipt

    def parent_steps(self) -> list[str]:
        """The parent's recipes the last run ran; the loader also asks the
        stand-in `just` for the justfile's recipes."""
        return [line for line in self.steps.read_text().splitlines()
                if not line.startswith('--')]

    def stale(self, kind: str = record.RECORDS) -> dict[str, str]:
        with mock.patch.dict(os.environ, self.env, clear=True):
            return rebuild.why_stale(self.tree, LAYERS, kind)

    def rows(self, receipt: JsonObject) -> dict[str, JsonObject]:
        return {row['name']: row for row in receipt['checks']}

    def built_times(self) -> dict[str, int]:
        """Each layer's built records' change time: a rebuild moves it."""
        return {layer: generate.built_json(self.tree, layer).stat().st_mtime_ns
                for layer in LAYERS}

    def edit_imported_module(self) -> None:
        """An edit to the code of a module the mod build imports and core's
        does not (a comment would leave both current, TOOL-0882)."""
        path = self.root / 'tools/mods/renames.py'
        path.write_text(path.read_text() + '\n_EDITED = 1\n')

    def assert_passed(self, receipt: JsonObject) -> None:
        out = self.root / 'receipts' / f'run-{self.runs}'
        failed = {name: row.get('error') for name, row in self.rows(receipt).items()
                  if not row['passed']}
        logs = ''.join(path.read_text() for name in failed for path in runner.logs(out, name)
                       if path.exists())
        self.assertEqual(failed, {}, self.printed + logs)
        self.assertTrue(receipt['passed'], self.printed)

    def assert_rebuilt_once(self, receipt: JsonObject) -> None:
        """Both layers rebuilt by one chain: the parent aligned and built
        once, each generation run and its record sealed; current after."""
        self.assert_passed(receipt)
        self.assertEqual(list(receipt['rebuild']['stale']), list(LAYERS))
        self.assertEqual(sorted(self.parent_steps()), ['align core', 'build core'])
        rows = self.rows(receipt)
        for name in ('align', 'build', *(f'{layer}:{job}' for layer in LAYERS
                                         for job in ('build', 'pack'))):
            with self.subTest(name):
                # Every step ran, even where `--reuse` holds an entry for it.
                self.assertIsNone(rows[name]['reused_from'])
                self.assertNotIn('current', rows[name])
                self.assertIn('recorded rebuild', str(rows[name].get('stored')))
        for layer in LAYERS:
            folder = Path(receipt['root']) / 'receipts' / f'run-{self.runs}'
            self.assertIn(f'record: {layer} is current',
                          (folder / f'{layer}:build.stdout.log').read_text())
            self.assertIn(f"record: {layer}'s plugin is current",
                          (folder / f'{layer}:pack.stdout.log').read_text())
        self.assertIn(f"rebuilt {', '.join(LAYERS)} in ", self.printed)
        self.assertEqual(self.stale(), {})
        self.assertEqual(self.stale(record.PLUGIN), {})
        # Only the chain's steps record into its traces, the run's loader
        # (tools/checks/zygote.py) never, and each step left its record.
        folder = self.tree.tmp(LAYERS[0]) / record.TRACE
        records = [json.loads(path.read_text()) for path in folder.rglob('*.json')]
        self.assertEqual({path.stem for path in folder.rglob('*.start')},
                         {str(found['pid']) for found in records})
        self.assertFalse([found['argv'] for found in records
                          if any('zygote' in part for part in found['argv'])])

    def assert_rebuilt_nothing(self, receipt: JsonObject, before: dict[str, int]) -> None:
        self.assert_passed(receipt)
        self.assertEqual(receipt['rebuild']['stale'], {})
        rows = self.rows(receipt)
        for layer in LAYERS:
            self.assertIn('not built again', rows[f'{layer}:build']['current'])
            self.assertIn('not packed again', rows[f'{layer}:pack']['current'])
        self.assertEqual(self.built_times(), before)
        self.assertNotIn('rebuilding', self.printed)
        self.assertEqual(self.stale(), {})
        self.assertEqual(self.stale(record.PLUGIN), {})

    def assert_unlocked(self) -> None:
        """The run let go of the build lock."""
        with (self.root / TMP / lock.LOCK).open('a') as handle:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            fcntl.flock(handle, fcntl.LOCK_UN)

    def test_a_run_rebuilds_stale_layers_once_and_then_nothing(self) -> None:
        # `ed2` was never built; `ed`'s record is the fixture's own.
        self.assertIn('ed2', self.stale())
        first = self.run_checks()
        self.assert_passed(first)
        self.assertIn('ed2', first['rebuild']['stale'])
        self.assertEqual(self.stale(), {})
        self.edit_imported_module()
        self.assertEqual(sorted(self.stale()), sorted(LAYERS))
        self.assertIn('tools/mods/renames.py changed', self.stale()['ed'])
        self.assert_rebuilt_once(self.run_checks())
        self.assert_unlocked()
        before = self.built_times()
        self.assert_rebuilt_nothing(self.run_checks(), before)
        self.assertEqual(sorted(self.parent_steps()), ['align core', 'build core'])

    def test_a_cold_run_with_no_source_dump_passes(self) -> None:
        # TOOL-0789: a cold worktree holds no dump of a mod's source. The
        # records' `mod-source` once wrote it after the shared chain's
        # start was taken, and the pack, which reads it through the
        # markup, failed its seal: "<dump> changed during the chain".
        for layer in LAYERS:
            shutil.rmtree(self.tree.tmp(layer) / 'source', ignore_errors=True)
        self.edit_imported_module()
        self.assert_rebuilt_once(self.run_checks())

    def test_a_cold_run_whose_plugin_build_reads_the_english_dump_passes(self) -> None:
        # A cold worktree has no English dump and no parse of it. The
        # records' `align` wrote both after the start the plugin chain
        # shared, and the parent's build, whose markup reads them, made
        # every pack's seal fail: "<parse cache entry> changed
        # during the chain".
        dump = self.tree.english(fx.MASTER)
        shutil.rmtree(dump.parent)
        reader = ('import sys, tools; from tools.tree import english; '
                  'english.load(sys.argv[1])')
        self.env['BEFORE_BUILD'] = f'python3 -c "{reader}" "{dump}"'
        self.edit_imported_module()
        self.assert_rebuilt_once(self.run_checks())
        self.assertTrue((dump.parent / english.FOLDER).is_dir())

    def test_every_parent_step_runs_as_the_build_locks_holder(self) -> None:
        # TOOL-0863: the run holds the build lock while its parent steps
        # run, so each runs as a step of the build, or its own `just build`
        # would take the lock again and its readers would ask records its
        # chain is still making: in a run that rebuilds, and in one that
        # rebuilds nothing, whose parent steps no chain plans.
        held = self.root / 'held.log'
        self.env['HELD_LOG'] = str(held)
        for run in ('rebuilds', 'rebuilds nothing'):
            with self.subTest(run):
                held.write_text('')
                self.assert_passed(self.run_checks())
                # The loader also asks the stand-in `just` for the recipes.
                self.assertEqual(sorted(line for line in held.read_text().splitlines()
                                        if not line.startswith('--')),
                                 ['align core 1', 'build core 1'])
                self.assert_unlocked()

    def test_after_the_voice_tools_rebuild_a_run_only_packs(self) -> None:
        # plan/261105-0615/PO2, PO4: the voice tools' rebuild leaves each
        # plugin file stale; the run packs it onto the parent's build and
        # generates nothing, and the next run rebuilds nothing.
        self.assert_passed(self.run_checks())
        self.edit_imported_module()
        with mock.patch.dict(os.environ, self.env, clear=True):
            self.assertEqual(rebuild.rebuild(self.tree, LAYERS), list(LAYERS))
        self.assertEqual(self.stale(), {})
        self.assertEqual(sorted(self.stale(record.PLUGIN)), sorted(LAYERS))
        before = self.built_times()
        receipt = self.run_checks()
        self.assert_passed(receipt)
        rows = self.rows(receipt)
        for layer in LAYERS:
            self.assertIn('not built again', rows[f'{layer}:build']['current'])
            self.assertNotIn('current', rows[f'{layer}:pack'])
        self.assertEqual(self.built_times(), before)
        self.assertEqual(self.stale(record.PLUGIN), {})
        self.assert_rebuilt_nothing(self.run_checks(), before)

    def test_the_same_holds_with_reuse(self) -> None:
        self.assert_passed(self.run_checks())
        before = self.built_times()
        # The second run saves the entries a fresh copy's byte code kept
        # the first from saving; the third reuses them.
        for _ in range(2):
            quick = self.run_checks(reuse=True)
            self.assert_rebuilt_nothing(quick, before)
        self.assertTrue(any(row['reused_from'] for row in quick['checks']),
                        'the quick run reused nothing')
        self.edit_imported_module()
        rebuilt = self.run_checks(reuse=True)
        self.assert_rebuilt_once(rebuilt)
        rows = self.rows(rebuilt)
        for layer in LAYERS:
            self.assertIsNone(rows[f'{layer}:voice-text']['reused_from'])
        before = self.built_times()
        self.assert_rebuilt_nothing(self.run_checks(reuse=True), before)

    def test_a_run_without_a_layers_pack_rebuilds_only_its_records(self) -> None:
        # A mod layer's run reads the records of a layer its `load-order`
        # reads, never its plugin file, so it has no pack job for it
        # (runner.py#alone). With that layer stale, the run once refused
        # to plan: its pack was "no job of the run".
        self.assertIn('ed2', self.stale(record.PLUGIN))
        commands = {name: command for name, command in self.commands().items()
                    if name != 'ed2:pack'}
        with mock.patch.object(self, 'commands', lambda: commands):
            receipt = self.run_checks()
        self.assert_passed(receipt)
        self.assertIn('ed2', receipt['rebuild']['stale'])
        self.assertNotIn('ed2', receipt['rebuild']['unpacked'])
        self.assertIn('record: ed2 is current',
                      (self.root / 'receipts' / f'run-{self.runs}' / 'ed2:build.stdout.log')
                      .read_text())
        self.assertEqual(self.stale(), {})
        # Its plugin file stays stale until a run that packs it.
        self.assertEqual(list(self.stale(record.PLUGIN)), ['ed2'])
        self.assertNotIn('ed2:pack', self.printed)
        self.assertTrue(self.run_checks()['passed'])
        self.assertEqual(self.stale(record.PLUGIN), {})

    def break_generation(self) -> str:
        """Make every generation fail; return the module's text."""
        path = self.root / 'tools/mods/generate.py'
        text = path.read_text()
        broken = text.replace('        made = generate(layout, name)\n',
                              "        raise GenerateError('broken on purpose')\n", 1)
        self.assertNotEqual(broken, text)
        path.write_text(broken)
        return text

    def side_files(self) -> dict[Path, bytes]:
        """The files each build writes beside its records."""
        return {path: path.read_bytes() for layer in LAYERS
                for path in (generate.strings_report(self.tree, layer),
                             generate.placed_json(self.tree, layer),
                             generate.refusal_report(self.tree, layer))}

    def test_a_failed_build_blocks_readers_until_the_edit_is_undone(self) -> None:
        self.assert_passed(self.run_checks())
        before = self.built_times()
        sides = self.side_files()
        text = self.break_generation()
        receipt = self.run_checks()
        self.assertFalse(receipt['passed'])
        self.assertEqual(receipt['status'], 'failed')
        rows = self.rows(receipt)
        out = self.root / 'receipts' / f'run-{self.runs}'
        for layer in LAYERS:
            with self.subTest(layer):
                self.assertEqual(rows[f'{layer}:build']['status'], 'failed')
                reader = rows[f'{layer}:voice-text']
                self.assertEqual((reader['status'], reader['exit_code'], reader['error']),
                                 ('failed', None, f'not run: {layer}:build failed'))
                self.assertFalse((out / f'{layer}:voice-text.stdout.log').exists())
        # The build's own error, under its failed row.
        self.assertIn('generate: broken on purpose', self.printed)
        self.assertIsNone(receipt['rebuild']['seconds'])
        self.assertEqual(self.built_times(), before)
        self.assertEqual(sorted(self.stale()), sorted(LAYERS))
        self.assert_unlocked()

        self.assertEqual(self.side_files(), sides)
        (self.root / 'tools/mods/generate.py').write_text(text)
        self.assertEqual(self.stale(), {})
        self.assert_passed(self.run_checks())
        self.assertEqual(self.side_files(), sides)


@unittest.skipUnless(shutil.which('just'), 'just is required for the runner tests')
class ChainRunTests(KidChain):
    """plan/261126-1044/D2: a run over `kid` on the mod layer `ed`
    (tests/test_build_record.py#KidChain) rebuilds both, each in
    chains of its own: kid's start once ed's last write is done, and no
    parent step of kid's but the jobs the run already has."""

    def commands(self) -> dict[str, list[str]]:
        core = runner.layer_commands('core')
        out = {'align': core['align'], 'build': core['build']}
        for layer in ('ed', 'kid'):
            mods = runner.mod_commands(layer)
            out.update((f'{layer}:{name}', mods[f'{layer}:{name}']) for name in MOD_CHECKS)
        return out

    def run_checks(self) -> JsonObject:
        out = self.root / 'receipts' / f'run-{len(list(self.root.glob("receipts/*")))}'
        self.steps.write_text('')
        with mock.patch.dict(os.environ, self.env, clear=True), \
                mock.patch.object(runner, 'worktree_tree', lambda _root: 'fixture'), \
                mock.patch.object(runner, 'fingerprint', lambda _layout, _layer: {}), \
                contextlib.redirect_stdout(io.StringIO()) as printed:
            receipt = runner.execute(self.tree, 'core', out, self.commands())
        failed = {row['name']: row.get('error') for row in receipt['checks']
                  if not row['passed']}
        logs = ''.join(path.read_text() for name in failed for path in runner.logs(out, name)
                       if path.exists())
        self.assertEqual(failed, {}, printed.getvalue() + logs)
        self.assertTrue(receipt['passed'], printed.getvalue())
        return receipt

    def parent_steps(self) -> list[str]:
        return [line for line in self.steps.read_text().splitlines()
                if not line.startswith('--')]

    def test_a_run_rebuilds_a_chain_and_an_ancestor_edit_reaches_the_leaf(self) -> None:
        first = self.run_checks()
        self.assertEqual(list(first['rebuild']['stale']), ['ed', 'kid'])
        self.assertEqual(sorted(self.parent_steps()), ['align core', 'build core'])
        for layer in ('ed', 'kid'):
            self.check(layer, record.PLUGIN)
        self.edit_ed('Es: Algo nuevo.')
        second = self.run_checks()
        self.assertEqual(list(second['rebuild']['stale']), ['ed', 'kid'])
        self.assertEqual(self.n1(), 'Es: Algo nuevo.')
        self.check('kid', record.PLUGIN)
        third = self.run_checks()
        self.assertEqual(third['rebuild']['stale'], {})
        rows = {row['name']: row for row in third['checks']}
        for layer in ('ed', 'kid'):
            self.assertIn('not built again', rows[f'{layer}:build']['current'])
            self.assertIn('not packed again', rows[f'{layer}:pack']['current'])

    def test_build_records_refreshes_the_set_below_without_packing(self) -> None:
        with mock.patch.dict(os.environ, self.env, clear=True), \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(rebuild.main(['ed']), 0)
            self.assertEqual(rebuild.stale(self.tree, ['kid']), [])
            self.assertEqual(set(rebuild.why_stale(self.tree, ['ed', 'kid'], record.PLUGIN)),
                             {'ed', 'kid'})

    def test_a_layer_on_a_mod_parent_waits_for_its_parents_products(self) -> None:
        active = self.commands()
        self.assertEqual(runner.after_of('kid:mod-source', active), ('ed:build',))
        self.assertIn('ed:build', runner.after_of('kid:build', active))
        self.assertIn('ed:pack', runner.after_of('kid:pack', active))
        self.assertEqual(runner.after_of('ed:mod-source', active), ())


if __name__ == '__main__':
    unittest.main()
