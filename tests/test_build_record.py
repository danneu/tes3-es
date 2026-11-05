"""plan/261104-1800/D1, I1, I2: a mod layer's records are current while
everything their build chain read is unchanged (tools/build/record.py),
whichever entry ran the chain: `just build <mod>` or the voice tools'
rebuild (tools/voice/rebuild.py)."""
from __future__ import annotations

import contextlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from typing import Any, Callable
import unittest
from unittest import mock

import mod_fixture as fx
from fixture_layers import write
from record_fixture import recording
from test_mod_clips import ModLayer
from tools.build import outputs, record
from tools.checks import cache, trace
from tools.mods import generate, overrides as mod_overrides, store as mod_store
from tools.repo import ROOT
from tools.voice import lines, rebuild

Record = dict[str, Any]
# A change and the change that puts it back.
Change = tuple[str, Callable[[], None], Callable[[], None]]


class RecordTests(ModLayer):
    """The record of a chain of one recorded step, the generation, in this
    process (tests/record_fixture.py)."""

    def assert_stale(self, why: str) -> None:
        with self.assertRaisesRegex(lines.StaleBuild, why):
            lines.fresh(self.tree, 'ed')

    def assert_current(self) -> None:
        self.assertEqual(lines.fresh(self.tree, 'ed'), generate.built_json(self.tree, 'ed'))

    def sealed(self) -> Record:
        found = record.load(record.record_path(self.tree, 'ed'))
        assert found is not None
        return found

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

    def test_a_missing_record_is_stale_and_says_so(self) -> None:
        record.record_path(self.tree, 'ed').unlink()
        self.assert_stale('has no record of what its build read')

    def test_records_its_record_does_not_vouch_for_are_stale(self) -> None:
        # The check runner's generation alone rewrites them; other bytes are
        # another build than the one recorded.
        built = generate.built_json(self.tree, 'ed')
        built.write_text(built.read_text(encoding='utf-8') + '\n', encoding='utf-8')
        self.assert_stale('is not the build its record vouches for')

    def test_a_parent_plugin_replaced_by_anything_but_the_chain(self) -> None:
        # PO1: the header lists the parent plugin's size, which a probe
        # records only as a kind (tools/mods/renames.py#parent_size).
        plugin = self.tree.out('core') / f'{fx.PLUGIN_DIR}.esp'
        self.assertEqual(self.sealed()['plugins'],
                         {plugin.relative_to(self.root).as_posix(): fx.CORE_SIZE})
        why, change, undo = self.edit(plugin)
        change()
        self.assert_stale(why)
        undo()
        self.assert_current()
        self.record_build(during=change)
        self.assertIn('changed during the chain', str(self.sealed()['problem']))
        undo()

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

    def test_masters_and_programs_resolve_again_at_each_check(self) -> None:
        # A check takes MW_DATA and TES3CONV from its own environment: the
        # same bytes elsewhere are the same master; a store program is its
        # path (tools/checks/cache.py#program), so another one is a change.
        store = Path(os.path.realpath(self.root)) / 'store'
        old, new = (write(store / f'{h}-tes3conv/bin/tes3conv', '#!/bin/sh\nexec cp "$@"\n')
                    for h in ('aaa', 'bbb'))
        old.chmod(0o755)
        new.chmod(0o755)
        data = self.root / 'mw'
        write(data / f'{fx.MASTER}.esm', 'master')
        other = self.root / 'other'
        write(other / f'{fx.MASTER}.esm', 'master')
        with mock.patch.object(cache, 'STORE', str(store) + os.sep), \
                mock.patch.dict(os.environ, {'MW_DATA': str(data), 'TES3CONV': str(old)}):
            self.record_build()
            self.assertEqual(self.sealed()['programs']['tes3conv'], str(old))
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
        before = os.stat(old)
        traces = record.Traces([traces_dir], max(before.st_ctime_ns,
                                                 int(getattr(before, 'st_birthtime', 0) * 1e9))
                               + 10_000_000)
        self.assertEqual(traces.made, set())
        traces = record.Traces([traces_dir], 0)
        self.assertEqual(traces.made, {str(old), str(self.root / 'new')})


class Chain(ModLayer):
    """The fixture for a chain run by a real entry: a copy of the tools
    under the fixture, and a stand-in `just` on PATH that plays the
    parent's recipes with their real Python steps (the alignment's dump of
    the English master and the plugin build) and logs each to `steps`."""

    def setUp(self) -> None:
        super().setUp()
        shutil.copy(ROOT / 'justfile', self.root / 'justfile')
        (self.root / '.git').mkdir()
        shutil.copytree(ROOT / 'tools', self.root / 'tools', ignore=lambda folder, names: [
            name for name in names if name in ('__pycache__', 'node_modules')
            or not (name.endswith('.py') or (Path(folder) / name).is_dir())])
        bin_dir = self.root / 'bin'
        self.steps = self.root / 'steps.log'
        write(bin_dir / 'just', '#!/bin/sh\n'
              'echo "$1 $2" >> "$STEPS"\n'
              'case "$1 $2" in\n'
              '"align core") python3 -m tools.build.outputs convert "$MW_DATA/M.esm" \\\n'
              '    "$(python3 -m tools.layout english core)" ;;\n'
              '"build core") python3 -m tools.build.outputs plugins --layer core ;;\n'
              'esac\n'
              '[ -z "$PUBLISH" ] || touch "$PUBLISH"\n').chmod(0o755)
        self.converter = write(bin_dir / 'convert', '#!/bin/sh\nexec cp "$@"\n')
        self.converter.chmod(0o755)
        data = self.root / 'mw'
        self.master = write(data / f'{fx.MASTER}.esm', json.dumps(fx.english()))
        self.env = {**os.environ, 'PATH': f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
                    'TES3CONV': str(self.converter), 'MW_DATA': str(data),
                    'STEPS': str(self.steps), 'PUBLISH': ''}
        for name in (outputs.STARTED, trace.BUILD_ENV, 'OPENMW_DATA'):
            self.env.pop(name, None)


@unittest.skipUnless(shutil.which('just'), 'just is required for the entry tests')
class EntryTests(Chain):
    """Both entries run real Python steps in the fixture (`Chain`): `just
    build ed` from the justfile, and the voice tools' rebuild with its own
    runner."""

    def by_hand(self, **extra: str) -> str:
        """Run `just build ed` as the owner would, its own `bsa` aside."""
        self.steps.write_text('')
        result = subprocess.run([str(shutil.which('just')), '--no-deps', 'build', 'ed'],
                                cwd=self.root, capture_output=True, text=True,
                                env={**self.env, **extra})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.steps.read_text().split(), ['align', 'core', 'build', 'core'])
        return result.stderr

    def by_rebuild(self) -> list[str]:
        """The voice tools' rebuild of ed, its steps run for real."""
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

    def sealed(self) -> Record:
        found = record.load(record.record_path(self.tree, 'ed'))
        assert found is not None
        return found

    def test_an_unchanged_rebuild_converges_through_both_entries(self) -> None:
        # PO1: each entry's own intermediate files, stage folder and temp
        # folders are its work, so a rebuild with nothing changed reads as
        # current afterwards, by hand, by the voice tools, and in turn.
        self.by_hand()
        self.assertIsNone(self.sealed()['problem'])
        self.assert_current()
        self.by_hand()
        self.assert_current()
        record.record_path(self.tree, 'ed').unlink()
        self.assertEqual(self.by_rebuild(), ['ed'])
        self.assert_current()
        self.by_hand()
        self.assertEqual(self.by_rebuild(), [])
        self.assert_current()

    def test_the_parent_steps_and_the_code_of_every_step_are_in_the_record(self) -> None:
        # PO1: a changed generator module, a changed module only the
        # parent's plugin build imports, the English master the parent's
        # alignment dumps and the converter make the layer stale.
        self.by_hand()
        files = self.sealed()['files']
        parent_only = self.root / 'tools/build/master_sizes.py'
        for path, why in ((self.root / 'tools/mods/generate.py', 'tools/mods/generate.py changed'),
                          (parent_only, 'tools/build/master_sizes.py changed'),
                          (self.master, f'the English master {fx.MASTER} changed'),
                          (self.converter, 'the program tes3conv changed')):
            with self.subTest(path.name):
                before = path.read_bytes()
                path.write_bytes(before + b'\n# changed\n')
                self.assert_stale(f'is stale: {why}')
                path.write_bytes(before)
                self.assert_current()
        # Only the parent's step read it: the mod's own steps never import it.
        self.assertIn('tools/build/master_sizes.py', files)
        own = [json.loads(p.read_text()) for p in (self.tree.tmp('ed') / record.TRACE).glob('*.json')
               if 'tools.mods.generate' in ' '.join(json.loads(p.read_text())['argv'])
               or 'mod_source' in ' '.join(json.loads(p.read_text())['argv'])]
        self.assertTrue(own)
        self.assertFalse(any(str(parent_only) in step['modules'] for step in own))

    def test_a_change_during_the_hand_run_chain_leaves_the_layer_stale(self) -> None:
        # PO1: a core edit while the parent's steps run.
        err = self.by_hand(PUBLISH=str(self.core_file()))
        self.assertIn('0002_kept.json changed during the chain', err)
        self.assert_stale('is unverified')
        self.by_hand()
        self.assert_current()

    def test_only_a_name_that_could_shadow_a_module_changes_the_root(self) -> None:
        # The import system lists the root; a Finder file or a new folder
        # there is no input, a module that could shadow one imported is.
        self.by_hand()
        self.assertIn('.', self.sealed()['imports'])
        write(self.root / '.DS_Store', '')
        (self.root / 'artifacts').mkdir()
        self.assert_current()
        write(self.root / 'json.py', '')
        self.assert_stale('the repository root gained or lost an entry that could shadow')

    def test_a_name_that_could_shadow_a_module_landing_mid_chain(self) -> None:
        # The root, tools and tools/checks are listed before a step's
        # recorder goes in (trace.py#import_caches): the names the import
        # system saw then are the step's view. outputs.py at the root could
        # shadow tools.build.outputs' name, and lands after the alignment.
        err = self.by_hand(PUBLISH=str(self.root / 'outputs.py'))
        self.assertIn('the repository root changed during the chain', err)
        self.assert_stale('is unverified')
        (self.root / 'outputs.py').unlink()
        self.by_hand()
        self.assert_current()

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
        self.assertEqual([d['recipe'] for d in recipes['build']['dependencies']], ['bsa'])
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


if __name__ == '__main__':
    unittest.main()
