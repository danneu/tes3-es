"""plan/261104-1800/D1, I1, I2: a mod layer's records are current while
everything their build chain read is unchanged (tools/build/record.py),
whichever entry ran the chain: `just build <mod>` or the voice tools'
rebuild (tools/voice/rebuild.py). plan/261105-0615/D1 to D5: its plugin
file has a record of its own, and the records never wait for it."""
from __future__ import annotations

import ast
import contextlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
from typing import Any, Callable
import unittest
from unittest import mock

import mod_fixture as fx
from fixture_layers import REAL_VOUCH, Declared, checkout, write
from record_fixture import outside, recording
from test_mod_clips import ModLayer
from test_mod_voice import CLIP
from tools import layout
from tools.build import inputs, lock, outputs, products, record
from tools.checks import cache, mod_coverage, trace
from tools.mods import (generate, overrides as mod_overrides, pack, source as mod_source,
                        store as mod_store, strings as mod_strings)
from tools.repo import ROOT
from tools.tree import align, align_cache
from tools.voice import lines, rebuild

Record = dict[str, Any]
# A change and the change that puts it back.
Change = tuple[str, Callable[[], None], Callable[[], None]]


class RecordTests(ModLayer):
    """The record of a chain of one recorded step, the generation, in this
    process (tests/record_fixture.py)."""

    def test_coverage_reuses_generation_but_checks_shipped_records(self) -> None:
        self.assertFalse(mod_coverage.verified(self.tree, 'ed'))
        self.tree = fx.make(self.root / 'complete')
        with layout.override(self.tree):
            self.record_build()
        with mock.patch.object(record, 'vouch', REAL_VOUCH), \
                mock.patch.object(generate.Generator, 'run', side_effect=AssertionError):
            self.assertEqual(mod_coverage.problems(self.tree, 'ed')[0], [])
            generate.shipped_json(self.tree, 'ed').write_text('[]')
            self.assertIn('shipped records differ', str(mod_coverage.problems(self.tree, 'ed')[0]))

    def test_the_finders_own_file_stales_nothing(self) -> None:
        # TOOL-0919: a snapshot has no `.DS_Store`, the checkout may.
        folder = mod_store.home(self.tree, 'ed')
        before = record.listing(str(folder))
        write(folder / '.DS_Store', '')
        self.assertEqual(record.listing(str(folder)), before)
        self.assert_current()
        write(folder / 'Zz.json', '[]')
        self.assertNotEqual(record.listing(str(folder)), before)

    def test_a_walk_past_the_finders_file_records_nothing(self) -> None:
        # TOOL-0919: `rglob` then `is_file` asks the kind of every entry.
        folder = str(self.root / 'Vo')
        finder, clip = f'{folder}/.DS_Store', f'{folder}/a.mp3'
        recorder = trace.Recorder(str(self.root / 'record'))
        recorder.events = [('probed', path, 'stat:file') for path in (finder, clip)]
        self.assertEqual(list(recorder.tables()['probed']), [clip])
        recorder.mark('reads', finder)
        self.assertEqual(list(recorder.tables()['reads']), [finder])

    def test_replaced_output_cannot_prove_generation(self) -> None:
        replace = os.replace
        for target in (generate.built_json(self.tree, 'ed'),
                       generate.strings_report(self.tree, 'ed')):
            def swap(src: Path, dst: Path) -> None:
                replace(src, dst)
                if dst == target:
                    with outside():
                        target.write_bytes(target.read_bytes() + b'\n')

            with self.subTest(target.name), mock.patch.object(os, 'replace', side_effect=swap):
                self.record_build(during=lambda: None)
                self.assertIn('between generation and seal', self.last_seal['problem'])

    def assert_stale(self, why: str) -> None:
        with self.assertRaisesRegex(lines.StaleBuild, why):
            lines.fresh(self.tree, 'ed')

    def assert_current(self) -> None:
        self.assertEqual(lines.fresh(self.tree, 'ed'), generate.built_json(self.tree, 'ed'))

    def sealed(self) -> Record:
        found = record.load(record.record_path(self.tree, 'ed'))
        assert found is not None
        return found

    def assert_plugin_current(self) -> None:
        self.assertEqual(record.check(self.tree, 'ed', record.PLUGIN),
                         self.tree.out('ed') / fx.OVERLAY)

    def assert_plugin_stale(self, why: str) -> None:
        with self.assertRaisesRegex(record.StaleBuild, why):
            record.check(self.tree, 'ed', record.PLUGIN)

    # --- what a change does, and putting it back ----------------------------------

    # Each change's `why` is a pattern the stale message matches.

    def edit(self, path: Path) -> Change:
        before = path.read_bytes()
        return (re.escape(f'{path.name} changed'), lambda: path.write_bytes(before + b'\n'),
                lambda: path.write_bytes(before))

    def delete(self, path: Path) -> Change:
        """A file deleted: the file itself, or the folder that listed it."""
        before = path.read_bytes()
        return (f'{re.escape(path.name)} changed, appeared or went missing|'
                f'{re.escape(path.parent.name)} gained, lost', path.unlink,
                lambda: path.write_bytes(before))

    def add(self, path: Path, why: str) -> Change:
        return re.escape(why), lambda: write(path, '[]'), path.unlink

    def rename(self, folder: Path) -> Change:
        """A folder renamed: its parent's listing, or a file it held."""
        aside = folder.with_name(folder.name + '.aside')
        return (re.escape(f'/{folder.name}'), lambda: folder.rename(aside),
                lambda: aside.rename(folder))

    def each(self, changes: list[Change], check: Callable[[str, Callable[[], None]], None]
             ) -> None:
        """`check` each change, then put it back whatever the check found."""
        for why, change, undo in changes:
            with self.subTest(why):
                try:
                    check(why, change)
                finally:
                    with contextlib.suppress(OSError):
                        undo()

    def changes(self) -> list[Change]:
        """PO1's changes to the mod's own files and core's, each a file the
        recorded generation read, a folder it listed or a path it probed."""
        sealed = self.sealed()
        store = mod_store.home(self.tree, 'ed')
        keep = self.tree.layer('ed').home / 'keep'
        shown = keep.relative_to(self.root).as_posix() + '/'
        # The keep files the generation looked for and found missing.
        wanted = sorted(p for p, how in sealed['probes'].items()
                        if p.startswith(shown) and how.endswith('missing'))
        self.assertTrue(wanted, 'the generation looks for no keep file')
        overrides = self.tree.place('ed', 'overrides')
        core = self.core_file()
        own = sorted(store.glob('*.json'))[0]
        return [self.edit(own), self.delete(own),
                self.add(store / 'Zz.json', f'{store.name} gained, lost or renamed an entry'),
                self.add(self.root / wanted[0], f'{Path(wanted[0]).name} changed, appeared'),
                self.add(overrides, f'{overrides.name} changed, appeared'),
                self.edit(core), self.delete(core),
                self.add(core.with_name('0003_new.json'),
                         f'{core.parent.name} gained, lost or renamed an entry'),
                self.rename(core.parent), self.rename(store)]

    def test_each_change_after_the_build_leaves_the_layer_stale_until_put_back(self) -> None:
        # PO1: a changed, a deleted and a new file in the mod's translation,
        # keep and overrides folders and in a core plugin folder, and a
        # removed or renamed folder. Putting the bytes back restores it:
        # the record holds content, not times.
        def check(why: str, change: Callable[[], None]) -> None:
            change()
            self.assert_stale(why)
        self.each(self.changes(), check)
        self.assert_current()

    def test_each_change_during_the_chain_leaves_the_layer_stale(self) -> None:
        # PO1: each change also counts when it lands while the chain runs,
        # after the generation read it.
        def check(_why: str, change: Callable[[], None]) -> None:
            self.record_build(during=change)
            self.assertIn('during the chain', str(self.sealed()['problem']))
            self.assert_stale('is unverified: .*during the chain')
        for change in self.changes():
            self.each([change], check)
            self.record_build()
            self.assert_current()

    def test_an_edit_to_a_donor_leaves_its_taker_stale(self) -> None:
        # TOOL-0904: the taker's build reads its donor's entries, so the
        # trace holds them, and a donor's first override or cell row too.
        self.tree = fx.make(self.root / 'given', donors=['gv'], extra=[
            Declared('gv', parent='core', mod='Giver.esp', deviations='GV')])
        with layout.override(self.tree):
            fx.write_store(self.tree, 'gv', [fx.own('Npc', 'ann', {'name': 'Ann'}, name='Ana')])
            self.record_build()
            self.assert_current()
            store = mod_store.home(self.tree, 'gv')
            overrides = self.tree.place('gv', 'overrides')

            def check(why: str, change: Callable[[], None]) -> None:
                change()
                self.assert_stale(why)
            self.each([self.edit(store / 'Npc.json'),
                       self.add(store / 'Zz.json', f'{store.name} gained, lost or renamed'),
                       self.add(overrides, f'{overrides.name} changed, appeared')], check)
            self.assert_current()

    def test_a_change_to_the_mod_that_shadows_a_layer_leaves_it_stale(self) -> None:
        # plan/261113-1846/D5: the build reads which records the later mod writes.
        self.tree = fx.make(self.root / 'left', leaves_to='bb', extra=[
            Declared('bb', parent='core', mod='B.esp', after=['ed'])])
        with layout.override(self.tree):
            later = [fx.header([]), fx.npc('bob', 'Bob')]
            fx.write_source(self.tree, 'bb', later)
            self.record_build()
            self.assert_current()
            fx.write_source(self.tree, 'bb', [*later, fx.script('scr', 'short x')])
            self.assert_stale('source.toml changed, appeared or went missing')
            fx.write_source(self.tree, 'bb', later)
            self.assert_current()

    def test_a_missing_record_is_stale_and_says_so(self) -> None:
        record.record_path(self.tree, 'ed').unlink()
        self.assert_stale('has no record of what its build read')

    def test_records_its_record_does_not_vouch_for_are_stale(self) -> None:
        # The check runner's generation alone rewrites them; other bytes are
        # another build than the one recorded.
        built = generate.built_json(self.tree, 'ed')
        built.write_text(built.read_text(encoding='utf-8') + '\n', encoding='utf-8')
        self.assert_stale('is not the build its record vouches for')

    def test_the_records_hold_no_parent_size_and_read_no_built_plugin(self) -> None:
        # plan/261105-0615/PO1: the records' header lists the parent plugin
        # with no size, their record names nothing in a built plugin folder,
        # and a records chain that reads one cannot vouch for them.
        self.assertEqual(self.built[0]['masters'][-1], [f'{fx.PLUGIN_DIR}.esp', 0])
        sealed = self.sealed()
        self.assertNotIn('plugins', sealed)
        named = [path for part in ('files', 'dirs', 'imports', 'probes')
                 for path in sealed[part] if path.split('/')[0] == 'out']
        self.assertEqual(named, [])
        plugin = self.tree.out('core') / f'{fx.PLUGIN_DIR}.esp'
        self.record_build(inside=plugin.read_bytes, started=outputs.clock_ns(self.root))
        self.assertIn(f'read out/core/{plugin.name}, in a built plugin folder',
                      str(self.sealed()['problem']))
        self.assert_stale('is unverified: .*built plugin folder')

    def test_no_module_of_the_records_chain_reaches_the_parent_size(self) -> None:
        # plan/261105-0615/PO1: only the pack reads a parent plugin's size.
        probe = ('import sys, tools.mods.generate, tools.checks.mod_source, tools.tree.align; '
                 'print(sorted(m for m in sys.modules if m.endswith("pack")))')
        found = subprocess.run([sys.executable, '-c', probe], cwd=ROOT, capture_output=True,
                               text=True, check=True).stdout
        self.assertEqual(found.strip(), '[]')

    def test_a_parent_plugin_replaced_by_anything_but_the_chain(self) -> None:
        # plan/261105-0615/PO3: the plugin file's header lists the parent
        # plugin's size, so another size stales it, and not the records.
        plugin = self.tree.out('core') / f'{fx.PLUGIN_DIR}.esp'
        self.assertEqual(self.record_pack()['plugins'],
                         {plugin.relative_to(self.root).as_posix(): fx.CORE_SIZE})
        self.assert_plugin_current()
        why, change, undo = self.edit(plugin)
        change()
        self.assert_plugin_stale(why)
        self.assert_current()
        undo()
        self.assert_plugin_current()
        self.assertIn('changed during the chain', str(self.record_pack(during=change)['problem']))
        undo()
        self.assert_plugin_stale('is unverified')
        self.assert_current()

    def test_records_rebuilt_after_a_pack_stale_the_plugin_until_the_next_pack(self) -> None:
        # plan/261105-0615/PO3, D4: the pack holds the records it packed, and
        # packing them again needs no generation.
        self.record_pack()
        self.publish_core()
        self.assert_stale(re.escape(f'{self.core_file().name} changed'))
        self.assert_plugin_stale('its records are|is stale')
        built = generate.built_json(self.tree, 'ed')
        before = built.read_bytes()
        store = sorted(mod_store.home(self.tree, 'ed').glob('*.json'))[0]
        data = json.loads(store.read_text(encoding='utf-8'))
        for rec in data:
            if rec.get('text') == 'Es: Something new.':
                rec['text'] = 'Es: Algo nuevo.'
        store.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
        self.record_build()
        self.assertNotEqual(built.read_bytes(), before)
        self.assert_current()
        self.assert_plugin_stale('packed from other records than the current ones')
        with mock.patch.object(generate, 'generate', side_effect=AssertionError('generated')):
            self.record_pack()
        self.assert_plugin_current()
        packed = json.loads(pack.packed_path(self.tree, 'ed').read_text())
        self.assertEqual(packed['records'], self.sealed()['built'][0])

    def test_ctx_takes_the_report_only_while_its_record_holds(self) -> None:
        # The report stands for a fresh run only when the two are equal: an
        # edited store, and a report that is not the build's, run afresh.
        # Each call is a load of its own, as a process checks only once.
        def current() -> tuple[list[Record], dict[str, Record]]:
            with mock.patch.object(record, 'vouch', REAL_VOUCH), record.one_load():
                got = mod_strings.current(self.tree, 'ed', lambda _row: True)
            return got.rows, got.records
        fresh = [item.row() for item in mod_strings.resolve(self.tree, 'ed')]
        source = mod_source.load(self.tree, 'ed')
        with mock.patch.object(generate, 'Generator', side_effect=AssertionError('ran')):
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                rows, records = current()
            self.assertEqual(err.getvalue(), '')  # the fast path says nothing
            self.assertEqual(json.loads(json.dumps(fresh)), rows)
            self.assertEqual(records, {key: rec for key, rec in mod_source.keyed(source.records)
                                       if key in {row['record'] for row in rows}})
            report = generate.strings_report(self.tree, 'ed')
            before = report.read_bytes()
            report.write_bytes(before.replace(b'Es: Something new.', b'Es: Something old.'))
            self.assert_stale('is not the report its record vouches for')
            with self.assertRaisesRegex(AssertionError, 'ran'), contextlib.redirect_stderr(err):
                current()
            report.write_bytes(before)
            self.assertEqual(current()[0], rows)
        store = sorted(mod_store.home(self.tree, 'ed').glob('*.json'))[0]
        store.write_text(store.read_text(encoding='utf-8').replace(
            'Es: Something new.', 'Es: Algo nuevo.'), encoding='utf-8')
        with contextlib.redirect_stderr(err):
            self.assertIn('Es: Algo nuevo.', [row['spanish'] for row in current()[0]])

    def test_the_pack_writes_the_layers_cel_and_a_table_edit_packs_again(self) -> None:
        # plan/261113-0007/D6, PO4: the pack writes the table's rows beside
        # the plugin and removes them with the rows; its record holds the
        # table, so an edit, a new table or a removed one stales the plugin.
        cel = self.tree.out('ed') / fx.OVERLAY.replace('.esp', '.cel')
        self.record_pack()
        self.assertFalse(cel.exists())
        table = write(self.tree.place('ed', 'cell-names'), 'Hall\tSala\n')
        self.assert_plugin_stale('.')
        self.record_pack()
        self.assertEqual(cel.read_bytes(), b'Hall\tSala\r\n')
        self.assert_plugin_current()
        table.write_text('Hall\tSalón\n', encoding='utf-8')
        self.assert_plugin_stale(re.escape('cell-names.tsv changed'))
        self.record_pack()
        self.assertEqual(cel.read_bytes(), 'Hall\tSalón\r\n'.encode('cp1252'))
        table.unlink()
        self.assert_plugin_stale('.')
        self.record_pack()
        self.assertFalse(cel.exists())
        self.assert_plugin_current()

    def test_a_plugin_replaced_right_after_the_pack_publishes_it_is_not_vouched_for(self) -> None:
        # Regression (review of plan/261105-0615/C1): the pack hashed the
        # target after publishing it, so bytes another writer put there in
        # between were certified as the pack's. It now hashes its own
        # converted file before the rename.
        target = self.tree.out('ed') / fx.OVERLAY
        real = os.replace

        def then_foreign(src: Any, dst: Any) -> None:
            real(src, dst)
            if str(dst) == str(target):
                target.write_bytes(b'foreign plugin')
        with mock.patch.object(pack.os, 'replace', side_effect=then_foreign):
            sealed = self.record_pack(during=lambda: None)
        packed = json.loads(pack.packed_path(self.tree, 'ed').read_text())
        self.assertNotEqual(packed['plugin'], record.digest(str(target)))
        self.assertIn(f'out/ed/{fx.OVERLAY} changed during the chain', str(sealed['problem']))
        self.assert_plugin_stale('is unverified')

    def test_the_pack_writes_the_sizes_and_refuses_a_master_no_parent_builds(self) -> None:
        # plan/261105-0615/D1: the pack is the one reader of a parent size.
        head: Record = {'masters': [[f'{fx.MASTER}.esm', 100], [f'{fx.PLUGIN_DIR}.esp', 0]]}
        plugin = self.tree.out('core') / f'{fx.PLUGIN_DIR}.esp'
        self.assertEqual(pack.fill(self.tree, 'ed', head), {str(plugin): fx.CORE_SIZE})
        self.assertEqual(head['masters'][-1], [f'{fx.PLUGIN_DIR}.esp', fx.CORE_SIZE])
        with self.assertRaisesRegex(pack.PackError, 'no parent of ed builds it'):
            pack.fill(self.tree, 'ed', {'masters': [['Other.esp', 0]]})
        plugin.unlink()
        with self.assertRaisesRegex(pack.PackError, 'is missing; run `just build` first'):
            pack.fill(self.tree, 'ed', {'masters': [[f'{fx.PLUGIN_DIR}.esp', 0]]})

    def test_a_changed_english_master_or_converter(self) -> None:
        # PO1: tes3conv reads the English masters out of every trace's
        # sight; the record holds them and the converter itself.
        data = self.root / 'mw'
        master = write(data / f'{fx.MASTER}.esm', 'master')
        converter = write(self.root / 'bin' / 'convert', '#!/bin/sh\nexec cp "$@"\n')
        converter.chmod(0o755)
        with mock.patch.dict(os.environ, {'MW_DATA': str(data), 'TES3CONV': str(converter)}):
            self.record_build()
            self.assertEqual(list(self.sealed()['masters']), [fx.MASTER])
            for path, why in ((master, f'the English master {fx.MASTER} changed'),
                              (converter, 'the program tes3conv changed')):
                _why, change, undo = self.edit(path)
                with self.subTest(path.name):
                    change()
                    self.assert_stale(why)
                    undo()
                    self.assert_current()
                    self.record_build(during=change)
                    self.assertIn('changed during the chain', str(self.sealed()['problem']))
                    undo()
                    self.record_build()

    def test_a_kept_english_dump_is_a_source_the_record_holds(self) -> None:
        # TOOL-0589: a chain that keeps the parent's dump reads it and its
        # note, so both are sources held by digest, and the master is
        # still held by name alone; a chain that converts writes the dump,
        # its own product.
        data = self.root / 'mw'
        master = write(data / f'{fx.MASTER}.esm', json.dumps(fx.english()))
        dump = self.tree.english(fx.MASTER)
        real = outputs.clock_ns

        def convert() -> None:
            # The master was written just now; the clock reads late enough
            # to trust its stat.
            with mock.patch.object(outputs, 'clock_ns',
                                   lambda folder: real(folder) + 10 * outputs.RACY_NS):
                outputs.convert(master, dump)
        shown = str(dump.relative_to(self.root))
        with mock.patch.dict(os.environ, {'MW_DATA': str(data), 'TES3CONV': 'cp'}):
            self.record_build(inside=convert)
            self.assertNotIn(shown, self.sealed()['files'])
            before = dump.stat().st_ino
            self.record_build(inside=convert)
            self.assertEqual(dump.stat().st_ino, before)
            files = self.sealed()['files']
            self.assertIn(shown, files)
            self.assertTrue(any(f'/{outputs.CONVERTED}/' in path for path in files))
            self.assertFalse(any(path.endswith('.esm') for path in files))
            self.assertEqual(list(self.sealed()['masters']), [fx.MASTER])
            self.assert_current()
            dump.write_text(dump.read_text() + '\n')
            self.assert_stale(f'{re.escape(shown)} changed')

    def test_a_seal_reuses_a_siblings_digests_when_its_own_record_cannot_vouch(self) -> None:
        # TOOL-0591: pfp's seal hashed every source again (3.4 s against
        # ED's 0.4 s) when its last record could not vouch, as after a clip
        # landed during its chain; a sibling's record holds the same
        # parent reads, at the same stats.
        self.make(fx.source(), fx.core(),
                  extra=[Declared('ed2', parent='core', mod='Other.ESP', draft=True)])
        real_clock, real_digest = outputs.clock_ns, record.digest
        hashed: list[str] = []

        def counted(path: str) -> str | None:
            hashed.append(path)
            return real_digest(path)
        core = str(self.tree.plugin_dirs('core')[0])
        # The fixture was written just now; the clock reads late enough to
        # trust its stats.
        with mock.patch.object(outputs, 'clock_ns',
                               lambda folder: real_clock(folder) + 10 * record.RACY_NS):
            self.record_build()
            own = record.record_path(self.tree, 'ed')
            write(record.record_path(self.tree, 'ed2'), own.read_text())
            own.write_text(json.dumps({'version': record.VERSION, 'kind': record.RECORDS,
                                       'layer': 'ed', 'problem': 'x changed during the chain',
                                       'built': None}))
            with mock.patch.object(record, 'digest', counted):
                self.record_build()
        self.assertTrue(hashed)
        self.assertEqual([path for path in hashed if path.startswith(core)], [])
        self.assertIsNone(self.sealed()['problem'])

    def test_masters_and_programs_resolve_again_at_each_check(self) -> None:
        # A check takes MW_DATA and TES3CONV from its own environment: the
        # same bytes elsewhere are the same master; a store program is its
        # path (tools/build/inputs.py#program), so another one is a change.
        store = Path(os.path.realpath(self.root)) / 'store'
        old, new = (write(store / f'{h}-tes3conv/bin/tes3conv', '#!/bin/sh\nexec cp "$@"\n')
                    for h in ('aaa', 'bbb'))
        old.chmod(0o755)
        new.chmod(0o755)
        data = self.root / 'mw'
        write(data / f'{fx.MASTER}.esm', 'master')
        other = self.root / 'other'
        write(other / f'{fx.MASTER}.esm', 'master')
        with mock.patch.object(inputs, 'STORE', str(store) + os.sep), \
                mock.patch.dict(os.environ, {'MW_DATA': str(data), 'TES3CONV': str(old)}):
            self.record_build()
            self.assertEqual(self.sealed()['programs']['tes3conv'], str(old))
            self.assert_current()
            # Video and link checks use these programs outside the mod build.
            for name in ('ffprobe', 'link-oracle', 'clang++', 'c++'):
                (new.parent / name).symlink_to(new)
            path = str(new.parent) + os.pathsep + os.environ['PATH']
            with mock.patch.dict(os.environ, {'PATH': path}):
                self.assert_current()
            with mock.patch.dict(os.environ, {'TES3CONV': str(new)}):
                self.assert_stale('the program tes3conv changed')
            with mock.patch.dict(os.environ, {'MW_DATA': str(other)}):
                self.assert_current()
                write(other / f'{fx.MASTER}.esm', 'another master')
                self.assert_stale(f'the English master {fx.MASTER} changed or moved')
            del os.environ['MW_DATA']
            self.assert_stale('cannot be checked: MW_DATA is not set')

    def test_a_retake_over_a_cores_clip_leaves_the_layer_current(self) -> None:
        # PO2: the chain reads which clips exist, never their bytes. A
        # retake replaces the clip by rename in its folder, as voice-ui
        # publishes one (tools/voice/ui/audio.py), and may land during the
        # chain too.
        clip = self.tree.place('core', 'audio') / 'a/m/X1.mp3'

        def retake() -> None:
            temporary = clip.with_name('.X1.mp3.tmp')
            temporary.write_bytes(os.urandom(64))
            os.replace(temporary, clip)
        retake()
        self.assert_current()
        self.record_build(during=retake)
        self.assertIsNone(self.sealed()['problem'])
        self.assert_current()

    def test_a_new_a_deleted_and_a_twin_clip_leave_the_layer_stale(self) -> None:
        # PO2: a new path of core's, a deleted one, and the female twin clip
        # of a line the mod plays, which moves its twin there
        # (Maps.spanish_clip). The fixture's mod moves no line, so its build
        # never lists its own audio (Maps.own_clips) and a clip there is no input.
        audio = self.tree.place('core', 'audio') / 'a/m'
        twin = audio / 'X1F.mp3'
        def check(why: str, change: Callable[[], None]) -> None:
            change()
            self.assert_stale(why)
        self.each([self.add(audio / 'X5.mp3', 'a/m gained, lost or renamed an entry'),
                   self.delete(audio / 'X1.mp3'), self.add(twin, 'a/m')], check)
        self.assert_current()

    def test_a_change_stamped_at_the_chains_start_counts_as_during_it(self) -> None:
        path = str(self.core_file())
        at = os.stat(path).st_ctime_ns
        for started, problem in ((at, True), (at + 1, False)):
            with self.subTest(started=started):
                sealer = record.Sealer(self.tree, 'ed', record.Traces([], started), started,
                                       None)
                sealer.problem = None  # no process: only the file's rule speaks
                sealer.file(path)
                self.assertEqual(sealer.problem is not None, problem, sealer.problem)

    def test_a_same_size_edit_soon_after_the_seal_is_hashed_again(self) -> None:
        # A stat within RACY_NS of the seal is not trusted: a second edit in
        # the same tick may leave it the same.
        core = self.core_file()
        core.write_bytes(core.read_bytes())
        self.record_build()
        shown = core.relative_to(self.root).as_posix()
        self.assertIsNone(self.sealed()['files'][shown][1])
        before = core.stat()
        data = bytearray(core.read_bytes())
        data[data.index(b'Uno')] = ord('X')
        core.write_bytes(bytes(data))
        os.utime(core, ns=(before.st_atime_ns, before.st_mtime_ns))
        self.assertEqual(core.stat().st_size, before.st_size)
        self.assert_stale(re.escape(f'{core.name} changed'))

    def test_a_changed_or_deleted_keep_or_overrides_file(self) -> None:
        # PO1: the files the generation found and read, not only the ones
        # it looked for.
        kept = write(self.tree.place('ed', 'format-reviewed'),
                     '# ' + '\t'.join(mod_store.REVIEWED_COLUMNS) + '\n')
        overrides = write(self.tree.place('ed', 'overrides'),
                          '# ' + '\t'.join(mod_overrides.COLUMNS) + '\n')
        self.record_build()
        self.assert_current()

        def check(why: str, change: Callable[[], None]) -> None:
            change()
            self.assert_stale(why)
        self.each([self.edit(kept), self.delete(kept), self.delete(overrides)], check)
        self.assert_current()

    def test_a_module_changed_during_the_chain(self) -> None:
        # The code a step imported is an input like any file it read.
        folder = self.root / 'code'
        module = write(folder / 'zz_step.py', 'VALUE = 1\n')
        sys.path.insert(0, str(folder))
        self.addCleanup(sys.path.remove, str(folder))
        self.addCleanup(sys.modules.pop, 'zz_step', None)

        def step() -> None:
            __import__('zz_step')
        self.record_build(inside=step)
        self.assertIn(module.relative_to(self.root).as_posix(), self.sealed()['files'])
        sys.modules.pop('zz_step')
        self.record_build(inside=step, during=lambda: module.write_text('VALUE = 2\n'))
        self.assertIn('zz_step.py changed during the chain', str(self.sealed()['problem']))

    def test_the_built_ini_a_step_reads_and_rewrites_converges(self) -> None:
        # The ini step reads the built ini and packs it in place
        # (tools/build/ini_text.py#pack), a part the record declares it
        # rewrites (record.py#IN_PLACE): the file is the chain's product.
        ini = write(self.tree.place('core', 'ini-built'), '[General]\nkey=old\n')
        for _ in range(2):
            self.record_build(inside=self.packer(ini))
            self.assertIsNone(self.sealed()['problem'])
            self.assert_current()
        ini.write_text('[General]\nkey=old\n')
        self.assert_current()  # a product: the next build packs it again

    def test_any_other_file_a_step_reads_and_rewrites_is_an_input(self) -> None:
        # A step that reads, merges and writes back would hide an edit made
        # before the chain, so only a declared part may.
        merged = write(self.root / 'merged' / 'Morrowind.ini', '[General]\nkey=old\n')
        self.record_build(inside=self.packer(merged), started=outputs.clock_ns(self.root))
        self.assertIn('merged/Morrowind.ini before it rewrote it',
                      str(self.sealed()['problem']))

    @staticmethod
    def packer(path: Path) -> Callable[[], None]:
        def pack() -> None:
            text = path.read_text()
            path.write_text(text.replace('old', 'new'))
        return pack

    def test_one_load_distinguishes_two_records_for_the_same_path(self) -> None:
        path = self.core_file().relative_to(self.root).as_posix()
        stale = self.sealed()
        stale['files'][path] = ['other digest', None]
        with record.one_load():
            self.assert_current()
            with mock.patch.object(record, 'load', return_value=stale):
                self.assert_stale(re.escape(f'{path} changed'))
            self.assert_current()

    def test_plugin_and_records_share_matching_files_in_one_load(self) -> None:
        # Two snapshots can hold the same bytes under different inodes.
        path = self.core_file().relative_to(self.root).as_posix()
        packed = self.record_pack()
        digest, stamp = self.sealed()['files'][path]
        other = None if stamp else record.signature(self.core_file().stat())
        packed['files'][path] = [digest, stamp]
        target = record.record_path(self.tree, 'ed', record.PLUGIN)
        target.write_text(json.dumps(packed))
        with record.one_load(), mock.patch.object(record, 'differs', wraps=record.differs) as check:
            self.assert_plugin_current()
            self.assertEqual(sum(call.args[1:3] == ('file', path)
                                 for call in check.call_args_list), 1)
            packed['files'][path] = [digest, other]
            target.write_text(json.dumps(packed))
            self.assert_plugin_current()
            check.reset_mock()
            self.assert_plugin_current()
            check.assert_not_called()
            packed['files'][path] = ['other digest', None]
            target.write_text(json.dumps(packed))
            self.assert_plugin_stale(re.escape(f'{path} changed'))

    def test_a_layer_checked_twice_in_one_load_checks_each_path_once(self) -> None:
        # PO3: the parent's reads are checked once per catalog load, whichever
        # layer's record names them.
        calls: list[tuple[str, str]] = []
        real = record.differs

        def counted(root: str, part: str, path: str, sealed: Any) -> bool:
            calls.append((part, path))
            return real(root, part, path, sealed)
        with mock.patch.object(record, 'differs', side_effect=counted):
            with record.one_load():
                self.assert_current()
                once = len(calls)
                self.assert_current()
            self.assertEqual(len(calls), once)
            self.assert_current()  # outside a load, each check looks again
            self.assertEqual(len(calls), 2 * once)
        self.assertEqual(len(set(calls)), once)


class ReaderTests(ModLayer):
    """TOOL-0854: every reader of a mod layer's built products asks its
    record first (tools/mods/generate.py#current), so none reads a build
    older than its inputs; a build step reads unchecked."""

    def setUp(self) -> None:
        super().setUp()
        vouch = mock.patch.object(record, 'vouch', REAL_VOUCH)
        vouch.start()
        self.addCleanup(vouch.stop)

    def stale(self) -> None:
        """An edit to the store with no build, as `batch-apply` makes."""
        own = sorted(mod_store.home(self.tree, 'ed').glob('*.json'))[0]
        own.write_bytes(own.read_bytes() + b'\n')

    def readers(self) -> dict[str, Callable[[], object]]:
        return {'read_built': lambda: generate.read_built(self.tree, 'ed'),
                'read_shipped': lambda: generate.read_shipped(self.tree, 'ed'),
                'read_placed': lambda: generate.read_placed(self.tree, 'ed', world=False),
                'read_strings': lambda: generate.read_strings(self.tree, 'ed'),
                'quest_name_keys': lambda: generate.quest_name_keys(self.tree, 'ed')}

    def test_a_fresh_build_reads_in_each_reader(self) -> None:
        for name, read in self.readers().items():
            with self.subTest(name), record.one_load():
                read()
        self.assertTrue(generate.read_built(self.tree, 'ed'))

    def test_a_stale_build_raises_in_each_reader(self) -> None:
        # Regression: an apply agent's `linkmap check` read the build made
        # before its `batch-apply`, so its edits looked missing.
        self.stale()
        for name, read in self.readers().items():
            with self.subTest(name), record.one_load(), \
                    self.assertRaisesRegex(generate.StaleBuild,
                                           r'is stale: .* changed.*run `just build ed`'):
                read()
        # One error for each kind of caller: the build's, a missing build's
        # and a stale record's.
        self.assertTrue(issubclass(generate.StaleBuild, generate.MissingBuild))
        self.assertTrue(issubclass(generate.StaleBuild, record.StaleBuild))

    def test_a_build_step_reads_with_no_check(self) -> None:
        self.stale()
        with mock.patch.dict(os.environ, {lock.STEP: '1'}), \
                mock.patch.object(record, 'check', side_effect=AssertionError('checked')):
            self.assertTrue(generate.read_built(self.tree, 'ed'))
            generate.read_strings(self.tree, 'ed')

    def test_a_check_under_a_runs_build_lock_still_checks(self) -> None:
        # TOOL-0863: a check run holds the build lock and marks every job
        # with `HELD`; its checks are no build's steps, so they still stop
        # on a stale build.
        self.stale()
        with mock.patch.dict(os.environ, {lock.HELD: '1'}), record.one_load(), \
                self.assertRaises(generate.StaleBuild):
            os.environ.pop(lock.STEP, None)
            generate.read_built(self.tree, 'ed')

    def test_a_process_checks_once_and_each_load_again(self) -> None:
        real = record.check
        calls: list[str] = []

        def counted(layout: Any, layer: str, kind: str = record.RECORDS) -> Path:
            calls.append(layer)
            return real(layout, layer, kind)
        with mock.patch.object(record, 'check', side_effect=counted), \
                mock.patch.dict(record._VOUCHED, clear=True):
            generate.read_built(self.tree, 'ed')
            generate.read_strings(self.tree, 'ed')
            self.assertEqual(calls, ['ed'])
            self.stale()
            with record.one_load():  # a long process's next load sees the edit
                with self.assertRaises(generate.StaleBuild):
                    generate.read_built(self.tree, 'ed')
            self.assertEqual(calls, ['ed', 'ed'])


class TraceRuleTests(ModLayer):
    """The seal's rules for what a trace can vouch for, on a recorded
    generation and one more process record written by hand."""

    def seal_with(self, *more: Record, fresh: tuple[Path, ...] = (), **extra: Any) -> str | None:
        """Seal the generation's trace beside a process that did `extra`,
        and one more process per record in `more`; the folders `fresh`
        are made anew once the chain has begun."""
        started = outputs.clock_ns(self.tree.tmp('ed'))
        for made in fresh:
            shutil.rmtree(made, ignore_errors=True)
            made.mkdir()
        folder = record.begin(self.tree, 'ed')
        with mock.patch.dict(os.environ, {'TES3CONV': 'cp'}), \
                contextlib.redirect_stdout(io.StringIO()):
            with recording(folder):
                self.assertEqual(generate.build(self.tree, 'ed'), 0)
            process: Record = {
                'pid': 1, 'ppid': 0, 'argv': [], 'cwd': str(self.root), 'reads': {},
                'writes': {}, 'removed': {}, 'listed': {}, 'probed': {}, 'made': {},
                'spawned': [], 'env': [], 'modules': [], 'problems': [], 'saw': {}}
            process.update(extra)
            for pid, done in enumerate([process, *({**process, **m} for m in more)], 1):
                done['pid'] = pid
                trace.start(str(folder), pid)
                trace.save(str(folder), done)
            return record.seal(self.tree, 'ed', [folder], started)['problem']

    def test_a_process_with_no_record_cannot_vouch(self) -> None:
        folder = record.begin(self.tree, 'ed')
        trace.start(str(folder), 2)
        problem = record.seal(self.tree, 'ed', [folder], 0)['problem']
        self.assertEqual(problem, 'a process of the chain left no record')
        with self.assertRaisesRegex(lines.StaleBuild, 'left no record'):
            lines.fresh(self.tree, 'ed')

    def test_a_program_no_record_declares_cannot_vouch(self) -> None:
        self.assertEqual(self.seal_with(spawned=[['rsync', '-a']]),
                         'the chain started rsync, which no record declares')
        self.assertEqual(self.seal_with(spawned=[['python3', '-c', '']]),
                         'a Python child of the chain was not recorded')

    def test_a_file_read_before_the_chain_rewrote_it_cannot_vouch(self) -> None:
        # Unless it is a part the build rewrites in place (record.py#IN_PLACE)
        # and the process that read it first rewrote it, as the ini step
        # packs the built ini.
        ini = str(write(self.tree.place('core', 'ini-built'), ''))
        other = str(write(self.root / 'rewritten', ''))
        for path in (ini, other):
            self.assertIn('before it rewrote it', str(self.seal_with(
                {'reads': {}, 'writes': {path: 2}}, reads={path: 1})))
            self.assertIsNone(self.seal_with(reads={path: 2}, writes={path: 1}))  # its own
        self.assertIsNone(self.seal_with(reads={ini: 1}, writes={ini: 2}))
        self.assertIn('before it rewrote it',
                      str(self.seal_with(reads={other: 1}, writes={other: 2})))

    def test_a_file_the_chain_found_missing_and_then_wrote_cannot_vouch(self) -> None:
        # The check manifest refused it, and the seal did not.
        # The step hung on whether the file was there, and its probe of
        # the path is dropped as the chain's own. The read rule's
        # exception holds alike: a part rewritten in place, tried first by
        # its rewriter.
        ini = str(write(self.tree.place('core', 'ini-built'), ''))
        other = str(write(self.root / 'appeared', ''))
        for path in (ini, other):
            self.assertIn('found no', str(self.seal_with(
                {'tried': {}, 'writes': {path: 2}}, tried={path: 1})))
            self.assertIsNone(self.seal_with(writes={path: 1}))  # never tried
        self.assertIsNone(self.seal_with(tried={ini: 1}, writes={ini: 2}))
        self.assertIn('the chain found no appeared and then wrote it',
                      str(self.seal_with(tried={other: 1}, writes={other: 2})))

    def test_a_folder_the_chain_changed_differs_only_by_its_own_entries(self) -> None:
        # The chain's own writes, made folders and removals in a folder it
        # listed are its work; an entry anything else adds or removes is not.
        folder = self.root / 'work'
        write(folder / 'old', '')
        write(folder / 'mine', '')
        listed = {'listed': {str(folder): 1},
                  'saw': {str(folder): [['gone', 'file', ''], ['old', 'file', '']]},
                  'writes': {str(folder / 'mine'): 1}, 'made': {str(folder / 'made'): 1},
                  'removed': {str(folder / 'gone'): 1}}
        self.assertIsNone(self.seal_with(fresh=(folder / 'made',), **listed))
        write(folder / 'theirs', '')
        self.assertIn('work/theirs appeared during the chain', str(self.seal_with(fresh=(folder / 'made',), **listed)))
        (folder / 'theirs').unlink()
        (folder / 'old').unlink()
        self.assertIn('work/old was removed during the chain', str(self.seal_with(fresh=(folder / 'made',), **listed)))

    def test_a_folder_there_before_the_chain_is_none_it_made(self) -> None:
        # `mkdir(exist_ok=True)` raises the audit event before it finds the
        # folder there: such a folder may not excuse a change beside it.
        old = self.root / 'old'
        old.mkdir()
        traces_dir = self.root / 'traces'
        traces_dir.mkdir()
        trace.start(str(traces_dir), 1)
        trace.save(str(traces_dir), {'pid': 1, 'ppid': 0, 'argv': [], 'cwd': str(self.root),
                                     'reads': {}, 'writes': {}, 'removed': {}, 'listed': {},
                                     'probed': {}, 'made': {str(old): 1, str(self.root / 'new'): 2},
                                     'spawned': [], 'env': [], 'modules': [], 'problems': []})
        (self.root / 'new').mkdir()
        # A chain that began after both folders were made, on the file
        # system's clock, past `record.born`'s float allowance of 1 ms:
        # however slow the steps above, neither is a folder it made.
        traces = record.Traces([traces_dir], outputs.clock_ns(self.root) + 2_000_000)
        self.assertEqual(traces.made, set())
        traces = record.Traces([traces_dir], 0)
        self.assertEqual(traces.made, {str(old), str(self.root / 'new')})

    def product_chain(self, read: Callable[[Path], None]) -> record.Traces:
        """A chain of two recorded steps in one trace folder: one writes a
        product and notes its bytes (tools/build/products.py), the next
        reads it through `read`."""
        traced = self.root / 'chain' / 'records'
        product = self.root / 'tmp' / 'core' / 'made.tsv'
        product.parent.mkdir(parents=True, exist_ok=True)
        with mock.patch.dict(os.environ, {trace.BUILD_ENV: str(traced)}):
            with recording(traced):
                product.write_bytes(b'mine\n')
                products.made(product, products.digest_of(b'mine\n'))
            with recording(traced):
                read(product)
        return record.Traces([traced], 0)

    def test_a_step_reads_a_noted_product_only_through_its_check(self) -> None:
        # TOOL-0592: a product another step wrote is held by no digest, so a
        # step that reads it unchecked could take another writer's bytes.
        checked = self.product_chain(lambda path: products.bound(
            path, products.digest_of(path.read_bytes())))
        self.assertIsNone(checked.problem)
        unchecked = self.product_chain(lambda path: path.read_bytes() and None)
        self.assertIn('without checking it holds the bytes written', str(unchecked.problem))
        # The chain's notes are its own, like its traces: no record holds one.
        shelf = str(self.root / 'chain' / products.PRODUCTS)
        seen = [*checked.reads, *checked.writes, *checked.made, *checked.listed,
                *(p for p, _how in checked.probed)]
        self.assertTrue(seen)
        self.assertFalse([p for p in seen if p.startswith(shelf)])

    def test_a_product_another_writer_replaced_fails_its_reader(self) -> None:
        def read(path: Path) -> None:
            with outside():
                path.write_bytes(b'theirs\n')
            products.bound(path, products.digest_of(path.read_bytes()))
        with self.assertRaisesRegex(products.Replaced, 'another process replaced it'):
            self.product_chain(read)


class Chain(ModLayer):
    """The fixture for a chain run by a real entry: a copy of the tools
    under the fixture, and a stand-in `just` on PATH that plays the
    parent's recipes with their real Python steps (the alignment's dump of
    the English master and the plugin build) and logs each to `steps`.
    With `REAL_JUST` naming the real `just`, any other `build` runs its
    real recipe, as a mod parent's does. With `REAL_ALIGN` set, the alignment also runs tools/tree/align.py, as
    the recipe does; `BEFORE_ALIGN` and `AFTER_ALIGN` are shell commands
    run before the recipe and once it ends, as another process would.
    `BEFORE_BUILD` is a shell command the plugin build runs first, as a
    step of the recipe (the real one's markup reads the English dumps). With
    `ALIGN_CHECK_TRACE` set, tools/tree/align.py also runs under a check's
    recorder into that folder, as the check runner runs it, and its start
    is written beside it."""

    def setUp(self) -> None:
        super().setUp()
        checkout(self.root)
        bin_dir = self.root / 'bin'
        self.steps = self.root / 'steps.log'
        write(bin_dir / 'just', '#!/bin/sh\n'
              # A mod layer's archive step packs nothing (the real `bsa`
              # exits first), so the stand-in skips it and logs no step.
              '[ "$1" != bsa ] || exit 0\n'
              'echo "$1 $2" >> "$STEPS"\n'
              # Whether the step runs as a step of the build (tools/build/lock.py#STEP).
              '[ -z "$HELD_LOG" ] || echo "$1 $2 ${TES3ES_BUILD_STEP:-unheld}" >> "$HELD_LOG"\n'
              'case "$1 $2" in\n'
              '"align core") [ -z "$BEFORE_ALIGN" ] || sh -c "$BEFORE_ALIGN"\n'
              '    python3 -m tools.build.outputs convert "$MW_DATA/M.esm" \\\n'
              f'    "{self.tree.english(fx.MASTER).relative_to(self.root)}"\n'
              f'    out="{self.tree.aligned("core").relative_to(self.root)}"\n'
              '    [ -z "$ALIGN_CHECK_TRACE" ] || python3 -c "import time; print(time.time_ns())" \\\n'
              '        > "$ALIGN_CHECK_TRACE.started"\n'
              '    [ -z "$REAL_ALIGN" ] || TES3ES_TRACE="$ALIGN_CHECK_TRACE" \\\n'
              '        python3 -m tools.tree.align "$out" --layer core\n'
              '    [ -z "$AFTER_ALIGN" ] || sh -c "$AFTER_ALIGN" ;;\n'
              '"build core") [ -z "$BEFORE_BUILD" ] || sh -c "$BEFORE_BUILD"\n'
              '    python3 -m tools.build.outputs plugins --layer core ;;\n'
              # A mod parent's build is the real recipe's, given `REAL_JUST`.
              '*) if [ -n "$REAL_JUST" ] && [ "$1" = build ]; then\n'
              '    "$REAL_JUST" --no-deps build "$2" || exit 1; fi ;;\n'
              'esac\n'
              '[ -z "$PUBLISH" ] || touch "$PUBLISH"\n').chmod(0o755)
        self.converter = write(bin_dir / 'convert', '#!/bin/sh\nexec cp "$@"\n')
        self.converter.chmod(0o755)
        data = self.root / 'mw'
        self.master = write(data / f'{fx.MASTER}.esm', json.dumps(fx.english()))
        # The headers record the stand-in masters' sizes, as `mod-source` checks.
        fx.sized_masters(self.tree, data)
        self.env = {**os.environ, 'PATH': f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
                    'TES3CONV': str(self.converter), 'MW_DATA': str(data),
                    'STEPS': str(self.steps), 'PUBLISH': ''}
        # Nor the marks of a check run that runs these tests (tools/build/lock.py).
        for name in (outputs.STARTED, trace.BUILD_ENV, 'OPENMW_DATA', lock.HELD, lock.STEP):
            self.env.pop(name, None)


@unittest.skipUnless(shutil.which('just'), 'just is required for the entry tests')
class EntryTests(Chain):
    """Both entries run real Python steps in the fixture (`Chain`): `just
    build ed` from the justfile, and the voice tools' rebuild with its own
    runner. Leave the first build to the entry so it runs both chains."""
    prebuild = False

    # The parent's recipes each chain runs.
    BOTH = ('align core', 'build core')

    def by_hand(self, steps: tuple[str, ...] | None = BOTH, **extra: str) -> str:
        """Run `just build ed` as the owner would, its own `bsa` aside;
        `steps` are the parent's recipes it must run, if given."""
        self.steps.write_text('')
        result = subprocess.run([str(shutil.which('just')), '--no-deps', 'build', 'ed'],
                                cwd=self.root, capture_output=True, text=True,
                                env={**self.env, **extra})
        self.assertEqual(result.returncode, 0, result.stderr)
        if steps is not None:
            self.assertEqual(self.steps.read_text().splitlines(), list(steps))
        return result.stderr

    def by_rebuild(self) -> list[str]:
        """The voice tools' rebuild of ed, its steps run for real."""
        self.steps.write_text('')
        with mock.patch.dict(os.environ, self.env, clear=True):
            return rebuild.rebuild(self.tree, ['ed'])

    def fresh(self) -> Path:
        """The check, in the environment the chain ran in: it resolves the
        programs and masters again."""
        with mock.patch.dict(os.environ, self.env, clear=True):
            return lines.fresh(self.tree, 'ed')

    def assert_current(self) -> None:
        self.assertEqual(self.fresh(), generate.built_json(self.tree, 'ed'))

    def assert_stale(self, why: str) -> None:
        with self.assertRaisesRegex(lines.StaleBuild, why):
            self.fresh()

    def assert_plugin_current(self) -> None:
        with mock.patch.dict(os.environ, self.env, clear=True):
            self.assertEqual(record.check(self.tree, 'ed', record.PLUGIN),
                             self.tree.out('ed') / fx.OVERLAY)

    def assert_plugin_stale(self, why: str) -> None:
        with mock.patch.dict(os.environ, self.env, clear=True), \
                self.assertRaisesRegex(record.StaleBuild, why):
            record.check(self.tree, 'ed', record.PLUGIN)

    def sealed(self, kind: str = record.RECORDS) -> Record:
        found = record.load(record.record_path(self.tree, 'ed', kind))
        assert found is not None
        return found

    def test_an_unchanged_rebuild_converges_through_both_entries(self) -> None:
        # PO1: each entry's own intermediate files, stage folder and temp
        # folders are its work, so a rebuild with nothing changed reads as
        # current afterwards, by hand, by the voice tools, and in turn. A
        # hand build of current products runs nothing (plan/261105-0615/D4).
        # TOOL-0789: a cold worktree holds no dump of the mod's source. Its
        # `mod-source` once wrote it after the build's one start, and the
        # pack, which reads it, failed its seal.
        shutil.rmtree(self.tree.tmp('ed') / 'source', ignore_errors=True)
        err = self.by_hand()
        self.assertNotIn('changed during the chain', err)
        self.assertIsNone(self.sealed()['problem'])
        self.assertIsNone(self.sealed(record.PLUGIN)['problem'])
        self.assert_current()
        self.assert_plugin_current()
        self.by_hand(steps=())
        self.assert_current()
        # TOOL-0590: a chain never touches the parse cache. Regression: a
        # chain's miss was a probe, so an untraced reader (the voice UI)
        # that then filled the cache staled both mods.
        cache = self.root / 'tmp/parsed'
        self.assertFalse(cache.exists())
        subprocess.run([sys.executable, '-c',
                        'from tools.layout import tree\nfrom tools.tree import shared\n'
                        "[shared.read_json(p) for d in tree().plugin_dirs('core') "
                        "for p in sorted(d.rglob('*.json'))]"],
                       cwd=self.root, env=self.env, check=True)
        self.assertTrue(any(cache.iterdir()))
        self.assert_current()
        record.record_path(self.tree, 'ed').unlink()
        self.assertEqual(self.by_rebuild(), ['ed'])
        self.assert_current()
        sealed = self.sealed()
        self.assertFalse([path for part in ('files', 'probes', 'dirs') for path in sealed[part]
                          if path.startswith('tmp/parsed')])
        # The same records again: the plugin packed from them still holds.
        self.assert_plugin_current()
        self.by_hand(steps=())
        self.assertEqual(self.by_rebuild(), [])
        self.assert_current()

    def test_the_parent_steps_and_the_code_of_every_step_are_in_the_record(self) -> None:
        # PO1: a changed generator module, the English master the parent's
        # alignment dumps and the converter make both products stale; a
        # changed module only the parent's plugin build imports, the plugin
        # file alone (plan/261105-0615/I3).
        page = write(self.tree.place('core', 'nexus') / 'description.bbcode', 'Mod 1.0')
        readme = write(self.root / 'README.md', 'Mod 1.0')
        self.by_hand()
        page.write_text('Mod 0.9')
        readme.write_text('Mod 0.9')
        # A comment would leave even a generator module current. Change
        # executable code in the checks that inspect the finished build.
        for check in ('cache', 'mod_coverage'):
            with (self.root / f'tools/checks/{check}.py').open('a') as f:
                f.write('\n_CHANGED = 1\n')
        self.assert_current()
        self.assert_plugin_current()
        parent_only = self.root / 'tools/build/master_sizes.py'
        for path, why, records in (
                (self.root / 'tools/mods/generate.py', 'tools/mods/generate.py changed', True),
                (self.root / 'tools/mods/overlay.py', 'tools/mods/overlay.py changed', True),
                (self.root / 'tools/build/inputs.py', 'tools/build/inputs.py changed', True),
                (parent_only, 'tools/build/master_sizes.py changed', False),
                (self.master, f'the English master {fx.MASTER} changed', True),
                (self.converter, 'the program tes3conv changed', True)):
            with self.subTest(path.name):
                before = path.read_bytes()
                path.write_bytes(before + b'\n_CHANGED = 1\n')
                self.assert_plugin_stale(f'is stale: {why}')
                if records:
                    self.assert_stale(f'is stale: {why}')
                else:
                    self.assert_current()
                path.write_bytes(before)
                self.assert_current()
                self.assert_plugin_current()
        # TOOL-0882: a module the chain only imported is held by its code,
        # so a comment or docstring edit leaves both products current, and
        # a changed constant does not.
        module = self.root / 'tools/checks/mod_source.py'
        held = self.sealed()['files']['tools/checks/mod_source.py'][0]
        self.assertTrue(held.startswith('code:'))
        before = module.read_text()
        tree = ast.parse(before)
        doc = ast.get_docstring(tree, clean=False)
        assert doc is not None
        for edited in (before.replace(doc, doc + ' TOOL-0001 renumbered', 1),
                       before + '\n# a comment\n\n'):
            module.write_text(edited)
            self.assert_current()
            self.assert_plugin_current()
        module.write_text(before + '\n_CHANGED = 1\n')
        self.assert_stale('is stale: tools/checks/mod_source.py changed')
        module.write_text(before)
        self.assert_current()
        shown = 'tools/build/master_sizes.py'
        self.assertNotIn(shown, self.sealed()['files'])
        self.assertIn(shown, self.sealed(record.PLUGIN)['files'])
        self.assertIn('tools/mods/pack.py', self.sealed(record.PLUGIN)['files'])
        self.assertNotIn('tools/mods/pack.py', self.sealed()['files'])
        # The mod's own records steps never import the parent's.
        own = [found for p in (self.tree.tmp('ed') / record.TRACE).rglob('*.json')
               if 'tools.mods.generate' in ' '.join((found := json.loads(p.read_text()))['argv'])
               or 'mod_source' in ' '.join(found['argv'])]
        self.assertTrue(own)
        self.assertFalse(any(str(parent_only) in step['modules'] for step in own))

    def test_a_twin_move_stales_both_and_the_voice_tools_rebuild_only_the_records(self) -> None:
        # plan/261105-0615/PO2, PO4: a `sound_path` edit to a core dialogue
        # file, as a female twin's promotion makes, stales both products.
        # The voice tools' rebuild never builds the parent's plugin and
        # leaves the plugin file stale; the next hand build only packs.
        self.by_hand()
        core = self.core_file()
        text = core.read_text(encoding='utf-8')
        moved = text.replace(json.dumps(CLIP)[1:-1], json.dumps(CLIP.replace('X1', 'X1F'))[1:-1])
        self.assertNotEqual(moved, text)
        core.write_text(moved, encoding='utf-8')
        why = re.escape(f'{core.name} changed')
        self.assert_stale(why)
        self.assert_plugin_stale('is stale')
        self.assertEqual(self.by_rebuild(), ['ed'])
        self.assertEqual(self.steps.read_text().splitlines(), ['align core'])
        self.assert_current()
        self.assert_plugin_stale('is stale')
        built = generate.built_json(self.tree, 'ed')
        before = built.stat().st_mtime_ns
        self.by_hand(steps=('build core',))
        self.assertEqual(built.stat().st_mtime_ns, before)  # no generation
        self.assertFalse((self.tree.tmp('ed') / record.TRACE / 'records').exists())
        self.assert_current()
        self.assert_plugin_current()
        core.write_text(moved.replace('Uno.', 'Una.'), encoding='utf-8')
        self.assert_stale(why)
        self.assert_plugin_stale('is stale')

    def test_a_change_during_the_hand_run_chain_leaves_the_layer_stale(self) -> None:
        # PO1: a core edit while the parent's steps run, in each chain.
        err = self.by_hand(PUBLISH=str(self.core_file()))
        core = self.core_file().relative_to(self.root).as_posix()
        for kind in ('records', 'plugin file'):
            self.assertIn(f"ed's {kind} cannot be vouched for, so it reads as stale: "
                          f'{core} changed during the chain', err)
        self.assert_stale('is unverified')
        self.assert_plugin_stale('is unverified')
        self.by_hand()
        self.assert_current()
        self.assert_plugin_current()

    def test_a_parent_plugin_the_chain_rebuilds_to_the_same_size_is_vouched_for(self) -> None:
        # TOOL-0863: the parent's build compares each built plugin with the
        # new one before it replaces it (tools/build/outputs.py#publish),
        # and reads it only when the sizes match. Regression: that read
        # left the plugin's record unverified ("the chain read out/core/...
        # before it rewrote it") whenever another build had left a parent
        # plugin of the same size but other bytes.
        self.by_hand()
        built = self.tree.out('core') / f'{self.tree.plugin_dirs("core")[0].name}.esp'
        before = built.read_bytes()
        core = self.core_file()
        text = core.read_text(encoding='utf-8')
        self.assertIn('Uno.', text)
        core.write_text(text.replace('Uno.', 'Una.'), encoding='utf-8')
        self.by_hand(steps=None)
        after = built.read_bytes()
        self.assertEqual(len(after), len(before))
        self.assertNotEqual(after, before)
        self.assertIsNone(self.sealed(record.PLUGIN)['problem'])
        self.assert_plugin_current()

    def test_an_older_alignment_replacing_the_chains_fails_both_entries(self) -> None:
        """TOOL-0592: after a build with the real alignment, a core edit
        that changes its id pairs, and an older hand-run `just align` that
        puts the pairs of the old core back over the chain's own once its
        alignment has written them, before the generation reads them."""
        self.env['REAL_ALIGN'] = '1'
        self.by_hand(steps=None)
        self.assert_current()
        ids = Path(align.id_pairs_path(str(self.tree.aligned('core'))))
        older = self.root / 'older.ids.tsv'
        shutil.copy(ids, older)
        rumores = self.tree.plugin_dirs('core')[0] / '04_Dialogue' / '0001_rumores.json'
        rumores.write_text(rumores.read_text().replace('"A2"', '"A7"'))
        self.env['AFTER_ALIGN'] = f'cp "{older}" "{ids}.part" && mv "{ids}.part" "{ids}"'

        done = subprocess.run([str(shutil.which('just')), '--no-deps', 'build', 'ed'],
                              cwd=self.root, capture_output=True, text=True, env=self.env)
        self.assertNotEqual(done.returncode, 0)
        self.assertIn('another process replaced it during the chain', done.stderr)
        self.assert_stale('0001_rumores.json changed')

        with self.assertRaisesRegex(rebuild.RebuildError, 'another process replaced it'):
            self.by_rebuild()
        self.assert_stale('0001_rumores.json changed')

        # With no other writer, the next build aligns the new core.
        self.env['AFTER_ALIGN'] = ''
        self.by_hand(steps=None)
        self.assert_current()
        self.assertIn('rumores\ta7\t', ids.read_text())

    def test_a_source_dump_replaced_after_the_source_check_fails_a_rebuild(self) -> None:
        # TOOL-0592: the source check dumps the mod's pinned file once
        # (tools/mods/source.py#dumped) and the generation reads that dump.
        # Another writer, say a hand-run source check with another
        # tes3conv, replaces it in between with other bytes. The pin's
        # record fingerprints catch other records, not other bytes for the
        # same ones, so only the chain's note can tell these apart.
        self.assertEqual(self.by_rebuild(), ['ed'])
        dumps = sorted((self.tree.tmp('ed') / 'source').glob('*.json'))
        self.assertEqual(len(dumps), 1)
        dump = dumps[0]
        theirs = json.dumps(json.loads(dump.read_text()), indent=2)
        self.assertNotEqual(theirs, dump.read_text())
        dump.unlink()

        def run(command: list[str], env: dict[str, str], cwd: Path) -> tuple[int, str]:
            done = rebuild.run_step(command, env, cwd)
            if 'tools.checks.mod_source' in command:
                part = dump.with_name(dump.name + '.part')
                part.write_text(theirs)
                os.replace(part, dump)
            return done

        self.steps.write_text('')
        with mock.patch.dict(os.environ, self.env, clear=True), \
                self.assertRaisesRegex(rebuild.RebuildError, 'another process replaced it'):
            rebuild.rebuild(self.tree, ['ed'], run=run)
        self.assert_stale('went missing|changed')
        dump.unlink()
        self.assertEqual(self.by_rebuild(), ['ed'])
        self.assert_current()
        self.assertNotEqual(theirs, dump.read_text())

    # --- the alignment's cache (plan/261105-1316, TOOL-0594) ----------------------

    def entries(self) -> list[Path]:
        return sorted(align_cache.folder(self.root).glob('*.entry'))

    def assert_no_cache_path(self, rec: Record) -> None:
        held = [p for part in ('files', 'dirs', 'probes', 'imports') for p in rec.get(part, {})]
        self.assertTrue(held)
        self.assertFalse([p for p in held if align_cache.FOLDER in p])

    def untraced_align(self, out: Path) -> str:
        """An align run by hand, outside any chain; returns what it said."""
        done = subprocess.run(
            [sys.executable, '-m', 'tools.tree.align', str(out),
             '--layer', 'core'], cwd=self.root, env=self.env, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stderr

    def stale_records(self) -> None:
        """Make the records' chain run again, with no input changed."""
        record.record_path(self.tree, 'ed').unlink()

    def check_manifest(self, checked: Path) -> cache.Manifest:
        """The check manifest of the align that ran under a check's recorder
        into `checked`, as the runner makes it (tools/checks/cache.py#manifest)."""
        records = [json.loads(p.read_text()) for p in checked.glob('*.json')]
        self.assertTrue(records)
        writes = {p for rec in records for p in rec['writes']}
        found = cache.manifest(
            'align', checked, self.root,
            int((checked.parent / f'{checked.name}.started').read_text()), set(), set(),
            {p: cache.digest(p) for p in writes}, cache.digest)
        self.assertIsInstance(found, cache.Manifest, found)
        assert isinstance(found, cache.Manifest)
        return found

    def measured(self, found: cache.Manifest) -> dict[str, dict[str, Any]]:
        """What a stored check entry holds of `found` and checks on reuse
        (tools/checks/cache.py#store, #holds), measured now."""
        hashes = cache.Hashes(self.root)

        def rel(paths: set[str]) -> list[str]:
            return sorted(cache.relative(self.root, p) for p in paths)
        return {'files': {p: hashes.file(p) for p in rel(found.files)},
                'dirs': {p: hashes.listing(p) for p in rel(found.dirs)},
                'probes': {p: hashes.kind(p) for p in rel(found.probes)},
                'outputs': {p: hashes.file(p) for p in rel(found.outputs)}}

    def test_both_recorders_hold_no_cache_path_through_fill_hit_and_prune(self) -> None:
        # PO13 under Q4: align run as the check runner runs it, under the
        # chain's recorder and a check's. Each run's trace folder sits in a
        # folder of its own, as the runner's do: the manifest drops every
        # path beside it as the run's own trace files.
        self.env['REAL_ALIGN'] = '1'
        runs = self.root / 'check-runs'
        runs.mkdir()
        # Another process's fills write here, a folder the check saw.
        fills = self.root / 'fills'
        fills.mkdir()
        earlier: dict[str, dict[str, Any]] | None = None
        cold: cache.Manifest | None = None
        rebuilt: dict[bool, Record] = {}
        for phase, reused in (('cold fill', False), ('warm hit', True), ('prune', False)):
            with self.subTest(phase):
                if phase != 'cold fill':
                    self.stale_records()
                    # Force conversion on both rebuilds so only alignment reuse differs.
                    shutil.rmtree(self.root / 'tmp' / 'en' / outputs.CONVERTED, ignore_errors=True)
                if phase == 'prune':
                    with mock.patch.object(align_cache, 'KEEP', 0):
                        align_cache.prune(self.root)
                    self.assertEqual(self.entries(), [])
                checked = runs / phase.replace(' ', '-')
                checked.mkdir()
                said = self.by_hand(steps=None, ALIGN_CHECK_TRACE=str(checked))
                self.assertEqual('reused the computation' in said, reused, said)
                self.assert_current()
                sealed = self.sealed()
                self.assert_no_cache_path(sealed)
                if phase != 'cold fill':
                    rebuilt[reused] = sealed
                found = self.check_manifest(checked)
                every = found.files | found.dirs | found.probes | found.outputs
                self.assertTrue(every)
                self.assertFalse([p for p in every if align_cache.FOLDER in p])
                if cold is None:
                    # The cold fill's check stays reusable through another
                    # process's fill and a prune, and every later phase.
                    cold, earlier = found, self.measured(found)
                    self.assertEqual(len(self.entries()), 1)
                    for entry in self.entries():
                        entry.unlink()
                    self.assertNotIn('reused', self.untraced_align(fills / 'a.tsv'))
                    self.assertEqual(len(self.entries()), 1)
                    self.assert_current()
                    self.assert_holds(cold, earlier, 'after a fill')
                    with mock.patch.object(align_cache, 'KEEP', 0):
                        align_cache.prune(self.root)
                    self.assert_holds(cold, earlier, 'after a prune')
                    self.untraced_align(fills / 'b.tsv')
                    self.wait_for_steady_master()
        self.assert_same_inputs(rebuilt[True], rebuilt[False])

    def wait_for_steady_master(self) -> None:
        # tools/build/outputs.py#note_path probes the real path only for a
        # steady master. Both rebuilds must see the same probes.
        deadline = time.monotonic() + 10
        while outputs.steady(self.master, outputs.clock_ns(self.root / 'tmp' / 'en')) is None:
            if time.monotonic() > deadline:
                raise TimeoutError('the English master never left the racy window')
            time.sleep(0.05)

    def assert_same_inputs(self, hit: Record, missed: Record) -> None:
        # PO18. Compare paths and input digests across rebuilds. The
        # conversion notes depend on file times and can differ each run.
        self.assertEqual(sorted(missed), sorted(hit))

        def paths(held: Any) -> set[str]:
            found = ({json.dumps(item) for item in held} if isinstance(held, (dict, list))
                     else {json.dumps(held)})
            return {item for item in found if f'/{outputs.CONVERTED}/' not in item}
        self.assertEqual({part: sorted(paths(held) ^ paths(hit[part]))
                          for part, held in missed.items()
                          if part not in ('built', 'report', 'started_ns')
                          and paths(held) != paths(hit[part])}, {})
        self.assertEqual({p: v[0] for p, v in missed['files'].items()},
                         {p: v[0] for p, v in hit['files'].items()})

    def assert_holds(self, found: cache.Manifest, earlier: dict[str, dict[str, Any]],
                     when: str) -> None:
        now = self.measured(found)
        self.assertEqual([(part, path) for part, held in earlier.items()
                          for path, value in held.items() if now[part][path] != value],
                         [], when)

    def test_alignment_reuse_after_clip_and_text_edits(self) -> None:
        # PO16 (finding 3): a new clip stales the mod through its clip
        # listings; its rebuild reuses the alignment.
        self.env['REAL_ALIGN'] = '1'
        self.by_hand(steps=None)
        self.assert_current()
        write(self.tree.place('core', 'audio') / 'a' / 'm' / 'X7.mp3', 'new clip')
        self.assert_stale('gained, lost or renamed an entry')
        self.assertIn('reused the computation', self.by_hand(steps=None))
        self.assert_current()

        # PO14 (D11): a hand run fills the key after the chain's start and
        # before its align; the chain reuses it and stays current.
        self.core_file().write_text(self.core_file().read_text().replace('Uno.', 'Una.'))
        # Only the chain's own hit counts. The hand run must miss.
        log = self.root / 'hand.log'
        fill = (f'env -u {trace.BUILD_ENV} -u {outputs.STARTED} '
                f'{sys.executable} -m tools.tree.align '
                f'"{self.root / "hand.tsv"}" --layer core 2>"{log}"')
        said = self.by_hand(steps=None, BEFORE_ALIGN=fill)
        self.assertNotIn('reused the computation', log.read_text())
        self.assertIn('reused the computation', said)
        self.assert_current()

    def test_a_change_before_or_during_the_chain_holds_on_hit_and_miss(self) -> None:
        # PO15 (I13): the record's own rules, whether align reused or not.
        self.env['REAL_ALIGN'] = '1'
        self.by_hand(steps=None)
        folder = self.core_file().parent
        for path, reused in (('hit', True), ('miss', False)):
            with self.subTest(path):
                self.stale_records()
                if not reused:
                    self.core_file().write_text(
                        self.core_file().read_text().replace('Dos.', f'Dos {path}.'))
                said = self.by_hand(steps=None, PUBLISH=str(self.core_file()))
                self.assertEqual('reused the computation' in said, reused, said)
                self.assert_stale('is unverified')
                added = folder / f'0009_added_{path}.json'
                if not reused:
                    # A key no run has seen: this align misses too.
                    self.core_file().write_text(
                        self.core_file().read_text().replace(f'Dos {path}.', f'Dos {path} 2.'))
                said = self.by_hand(steps=None, AFTER_ALIGN=f'cp "{self.core_file()}" "{added}"')
                self.assertEqual('reused the computation' in said, reused, said)
                self.assert_stale('is unverified')
                added.unlink()
        self.by_hand(steps=None)
        self.assert_current()

    OLD_PROCESS = ('import sys\n'
                   'from tools.tree import align\n'
                   'print("ready", flush=True)\n'
                   'sys.stdin.readline()\n'
                   'align.main(["align", sys.argv[1], "--layer", "core"], cache=True)\n')
    # The code edit: a change to what the candidates sidecar says.
    EDIT = ('aligned_sha256\\n"]', 'aligned_sha256 B\\n"]')

    def old_process(self, out: Path, **extra: str) -> subprocess.Popen[str]:
        """A process that has imported the alignment's code and waits."""
        process = subprocess.Popen([sys.executable, '-c', self.OLD_PROCESS, str(out)],
                                   cwd=self.root, env={**self.env, **extra},
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, text=True)
        assert process.stdout is not None
        self.assertEqual(process.stdout.readline().strip(), 'ready')
        return process

    def edit_code(self) -> None:
        source = self.root / 'tools' / 'tree' / 'align.py'
        text = source.read_text()
        self.assertEqual(text.count(self.EDIT[0]), 1)
        source.write_text(text.replace(*self.EDIT))

    def finish(self, process: subprocess.Popen[str]) -> str:
        _out, said = process.communicate('go\n')
        self.assertEqual(process.returncode, 0, said)
        return said

    def test_code_edited_after_its_import_publishes_nothing(self) -> None:
        # PO20 (I14): a process runs code A after its file became B; a later
        # fresh process, running B, must not take A's products.
        traced = self.root / 'old-trace'
        traced.mkdir()
        source = self.root / 'tools' / 'tree' / 'align.py'
        code_a = source.read_text()
        for how, extra in (('untraced', {}),
                           ('in a chain', {trace.BUILD_ENV: str(traced),
                                           outputs.STARTED: str(outputs.clock_ns(self.root))})):
            with self.subTest(how):
                source.write_text(code_a)
                shutil.rmtree(align_cache.folder(self.root), ignore_errors=True)
                old = self.old_process(self.root / f'old-{len(extra)}.tsv', **extra)
                self.edit_code()
                said = self.finish(old)
                self.assertIn('computing without the cache: tools/tree/align.py changed after '
                              'this process imported it', said)
                self.assertEqual(self.entries(), [])
                fresh = self.root / f'fresh-{len(extra)}.tsv'
                self.assertNotIn('reused', self.untraced_align(fresh))
                self.assertIn('aligned_sha256 B\n', Path(align.product_path(
                    str(fresh), 'candidates')).read_text())

    # A process that loads the alignment's code under a second name, as
    # `python -m tools.tree.align` does, then by its own name after an edit;
    # `{first}` runs before that first load.
    TWO_NAMES = ('import importlib.util, sys\n'
                 '{first}\n'
                 'spec = importlib.util.spec_from_file_location("first", "tools/tree/align.py")\n'
                 'first = sys.modules["first"] = importlib.util.module_from_spec(spec)\n'
                 'spec.loader.exec_module(first)\n'
                 'print("ready", flush=True)\n'
                 'sys.stdin.readline()\n'
                 'from tools.tree import align\n'
                 'align.main(["align", sys.argv[1], "--layer", "core"], cache=True)\n')

    def test_code_loaded_twice_around_an_edit_turns_the_cache_off(self) -> None:
        # PO20 (I14), finding 1: the first load runs A, the second B; no
        # one digest names both.
        self.assertNotIn('reused', self.untraced_align(self.root / 'a.tsv'))
        self.assertEqual(len(self.entries()), 1)
        source = self.root / 'tools' / 'tree' / 'align.py'
        code_a = source.read_text()
        for first, why in (('import tools', 'was loaded twice, changed in between'),
                           ('', 'was loaded before its stat could be noted')):
            with self.subTest(first=first):
                source.write_text(code_a)
                process = subprocess.Popen(
                    [sys.executable, '-c', self.TWO_NAMES.replace('{first}', first),
                     str(self.root / 'twice.tsv')],
                    cwd=self.root, env=self.env, stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                assert process.stdout is not None
                self.assertEqual(process.stdout.readline().strip(), 'ready')
                self.edit_code()
                said = self.finish(process)
                self.assertIn(f'computing without the cache: tools/tree/align.py {why}', said)
                self.assertEqual(len(self.entries()), 1)

    def test_an_old_process_bypasses_an_entry_fresh_code_published(self) -> None:
        # PO20 (I14), the other half: the old process holds A, a fresh one
        # publishes B's entry, then the old one aligns.
        old = self.old_process(self.root / 'old.tsv')
        self.edit_code()
        fresh = self.root / 'fresh.tsv'
        self.assertNotIn('reused', self.untraced_align(fresh))
        self.assertEqual(len(self.entries()), 1)
        said = self.finish(old)
        self.assertIn('computing without the cache', said)
        self.assertNotIn('reused', said)
        self.assertEqual(len(self.entries()), 1)
        self.assertIn('aligned_sha256\n', Path(align.product_path(
            str(self.root / 'old.tsv'), 'candidates')).read_text())
        self.assertIn('aligned_sha256 B\n', Path(align.product_path(
            str(fresh), 'candidates')).read_text())

    def test_a_module_shadowed_during_and_after_a_build(self) -> None:
        # The root, tools and tools/checks are listed before a step's
        # recorder goes in (trace.py#import_caches): the names the import
        # system saw then are the step's view. outputs.py at the root could
        # shadow tools.build.outputs' name, and lands after the alignment.
        err = self.by_hand(PUBLISH=str(self.root / 'outputs.py'))
        self.assertIn('the repository root changed during the chain', err)
        self.assert_stale('is unverified')
        (self.root / 'outputs.py').unlink()
        self.by_hand(steps=None)
        self.assert_current()
        self.assert_plugin_current()
        # After recovery, only a name that could shadow an import matters.
        self.assertIn('.', self.sealed()['imports'])
        write(self.root / '.DS_Store', '')
        (self.root / 'artifacts').mkdir()
        self.assert_current()
        write(self.root / 'json.py', '')
        self.assert_stale('the repository root gained or lost an entry that could shadow')

    def test_a_callers_own_start_wins(self) -> None:
        self.by_hand(BUILD_STARTED_NS='123')
        self.assertEqual(self.sealed()['started_ns'], 123)

    def test_the_archive_step_records_nothing_on_either_entry(self) -> None:
        # D1: `build` runs `bsa` first, on the hand-run recipe and on the
        # voice tools' `just build <parent>` alike; the step drops the
        # trace, so no process of it enters the mod's record.
        recipes = json.loads(subprocess.run(
            [str(shutil.which('just')), '--dump', '--dump-format', 'json'], cwd=ROOT,
            capture_output=True, check=True).stdout)['recipes']
        # TOOL-0863: run from the body, under the build's hold of the lock.
        self.assertIn('just bsa "{{layer}}"', (ROOT / 'justfile').read_text().split(
            '\nbuild layer="":', 1)[1].split('\n\n', 1)[0])
        self.assertEqual(recipes['build']['dependencies'], [])
        subprocess.run(['git', 'init', '-q'], cwd=self.root, check=True)
        write(self.root / 'bin' / 'dream_archivetool',
              '#!/bin/sh\n[ "$1" != create ] || : > "$2"\n').chmod(0o755)
        folder = self.root / 'traces'
        folder.mkdir()
        result = subprocess.run([str(shutil.which('just')), 'bsa', 'core'], cwd=self.root,
                                capture_output=True, text=True,
                                env={**self.env, trace.BUILD_ENV: str(folder)})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((self.tree.out('core') / f"{self.tree.layer('core').release}.bsa").is_file())
        self.assertEqual(list(folder.iterdir()), [])



KID = 'Kid.esp'


class KidChain(Chain):
    """A mod layer `kid` on the mod layer `ed` (plan/261126-1044/D2). Kid
    changes the logic alone of ed's own line n1, so the line takes ed's
    own Spanish."""

    def make(self, records: list[Record], core: dict[str, list[Record]],
             store: list[Record] | None = None, clips: tuple[str, ...] = ('a/m/X1.mp3',),
             extra: list[Declared] | None = None) -> Any:
        tree = super().make(records, core, store, clips,
                            [*(extra or []), Declared('kid', parent='ed', mod=KID)])
        n1 = next(r for r in records if r.get('id') == 'n1')
        fx.write_source(tree, 'kid', [
            fx.header([[f'{fx.MASTER}.esm', 100], [fx.MOD, 10]], author='Kid'),
            fx.topic('kept'), dict(n1, speaker_class='Scout')])
        fx.write_store(tree, 'kid', [])
        return tree

    def setUp(self) -> None:
        super().setUp()
        self.env['REAL_JUST'] = str(shutil.which('just'))
        self.spanish = 'Es: Something new.'

    def by_hand(self) -> list[str]:
        """Run `just build kid` as the owner would; return the recipes the
        stand-in played."""
        self.steps.write_text('')
        result = subprocess.run([str(shutil.which('just')), '--no-deps', 'build', 'kid'],
                                cwd=self.root, capture_output=True, text=True, env=self.env)
        self.assertEqual(result.returncode, 0, result.stderr)
        return self.steps.read_text().splitlines()

    def check(self, layer: str, kind: str = record.RECORDS) -> Path:
        with mock.patch.dict(os.environ, self.env, clear=True):
            return record.check(self.tree, layer, kind)

    def n1(self) -> str:
        return next(str(r['text']) for r in generate.read_built(self.tree, 'kid')
                    if r.get('id') == 'n1')

    def edit_ed(self, spanish: str) -> None:
        """Give ed's own line n1 new Spanish, in ed's store."""
        edited = 0
        for path in mod_store.home(self.tree, 'ed').glob('*.json'):
            text = path.read_text(encoding='utf-8')
            if self.spanish in text:
                path.write_text(text.replace(self.spanish, spanish), encoding='utf-8')
                edited += 1
        self.assertEqual(edited, 1)
        self.spanish = spanish


@unittest.skipUnless(shutil.which('just'), 'just is required for the entry tests')
class ChainEntryTests(KidChain):
    """plan/261126-1044/PO1: kid built through both entries. An edit of
    ed's translation reaches kid's records through `just build kid` and
    the voice tools' rebuild, each of which builds a stale ed first."""

    def test_a_child_refuses_a_replaced_parent_alignment(self) -> None:
        ids = Path(align.id_pairs_path(str(self.tree.aligned('core'))))

        def replace_before_child(command: list[str], env: dict[str, str],
                                 cwd: Path) -> tuple[int, str]:
            if 'tools.mods.generate' in command and command[-1] == 'kid':
                ids.write_bytes(ids.read_bytes() + b'\n')
            return rebuild.run_step(command, env, cwd)

        with mock.patch.dict(os.environ, {**self.env, 'REAL_ALIGN': '1'}, clear=True):
            with self.assertRaisesRegex(rebuild.RebuildError, 'another process replaced it'):
                rebuild.rebuild(self.tree, ['kid'], run=replace_before_child)
            # A new request for the child alone needs a fresh alignment.
            self.steps.write_text('')
            self.assertEqual(rebuild.rebuild(self.tree, ['kid']), ['kid'])
            self.assertEqual(self.steps.read_text().splitlines(), ['align core'])
        self.check('kid')

    def test_an_ancestor_edit_reaches_the_leaf_through_both_entries(self) -> None:
        # A mod parent is built once, before kid's chains, never in them.
        self.assertEqual(self.by_hand(), ['build ed', 'align core', 'build core',
                                          'align core'])
        self.assertEqual(self.n1(), 'Es: Something new.')
        for layer in ('ed', 'kid'):
            self.check(layer, record.PLUGIN)
        # A hand build of a current chain only checks its parent.
        self.assertEqual(self.by_hand(), ['build ed'])
        self.edit_ed('Es: Algo nuevo.')
        for kind in record.KINDS:
            with self.assertRaisesRegex(record.StaleBuild, 'is stale: its parent ed is'):
                self.check('kid', kind)
        self.by_hand()
        self.assertEqual(self.n1(), 'Es: Algo nuevo.')
        self.check('kid', record.PLUGIN)
        self.edit_ed('Es: Otra cosa.')
        with mock.patch.dict(os.environ, self.env, clear=True):
            # A dry run names what the run then rebuilds, the parent too.
            self.assertEqual(rebuild.stale(self.tree, ['kid']), ['ed', 'kid'])
            self.steps.write_text('')
            self.assertEqual(rebuild.rebuild(self.tree, ['kid']), ['ed', 'kid'])
            self.assertEqual(self.steps.read_text().splitlines(), ['align core'])
        self.assertEqual(self.n1(), 'Es: Otra cosa.')
        self.check('kid')


if __name__ == '__main__':
    unittest.main()
