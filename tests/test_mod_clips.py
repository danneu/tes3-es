"""plan/261103-1304/D3, D4, I3, I4: a mod layer owns the sound paths only
its lines play, and voice-text holds its clips to its built lines."""
from __future__ import annotations

import contextlib
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import threading
import time
from types import SimpleNamespace
from typing import Any, Callable, cast
import unittest
from unittest import mock

import mod_fixture as fx
from fixture_layers import write
from record_fixture import outside, recording
from test_mod_voice import CLIP, Fixture
from tools.build import outputs, record
from tools.checks import trace, voice_text
from tools.layout import Tree
from tools.mods import generate, pack, renames
from tools.repo import ROOT
from tools.voice import baseline, clips, lines, rebuild, tones, unscripted
from tools.voice.ui import server, store

Record = dict[str, Any]
NEW = 'Vo\\a\\m\\X9.mp3'
SAID = 'Vo\\a\\m\\X8.mp3'


class ModLayer(Fixture):
    """The fixture: a mod layer whose lines play paths core's do not."""
    prebuild = True

    def setUp(self) -> None:
        super().setUp()
        # cp plays tes3conv, in the build and in every check that resolves
        # the chain's programs again (tools/build/record.py#programs_now).
        converter = mock.patch.dict(os.environ, {'TES3CONV': 'cp'})
        converter.start()
        self.addCleanup(converter.stop)
        self.build()

    def build(self, *extra: Record, split: bool = False,
              clips: tuple[str, ...] = ('a/m/X1.mp3',)) -> None:
        """Core's k1 plays X1; the mod adds n1 on X9, which no core line
        plays, and a script that says X8; `extra` are more mod lines after
        n1, each with Spanish, `split` makes n1 a male line by player sex,
        and `clips` are core's Spanish clips."""
        core = fx.core()
        core['04_Dialogue/0002_kept.json'] = [
            fx.topic('kept'), fx.info('k1', '', 'Uno.', 'k2', sound_path=CLIP),
            fx.info('k2', 'k1', 'Dos.')]
        added = [fx.info('n1', 'k2', 'Something new.', str(extra[0]['id']) if extra else '',
                         sound_path=NEW, filters=[fx.pc_sex(0)] if split else []), *extra]
        records = fx.source()[:8] + [
            fx.info('k1', '', 'Kept one.', 'k2', sound_path=CLIP),
            fx.info('k2', 'k1', 'Kept two.', 'n1'), *added]
        records[1] = fx.script('scr', 'short x', f'Say "{SAID}" "Hello there."')
        store = [fx.header_own(records)] + [
            fx.own('DialogueInfo', str(rec['id']), {'text': str(rec['text'])},
                   text=f"Es: {rec['text']}", _topic='kept') for rec in added]
        self.make(records, core, store=store, clips=clips)
        if self.prebuild:
            self.built = self.record_build()

    def record_build(self, during: Callable[[], None] | None = None,
                     started: int | None = None,
                     inside: Callable[[], None] | None = None) -> list[Record]:
        """Build the layer as a chain of one recorded step, the generation,
        and seal its record (tools/build/record.py); return the records.
        `during` runs unrecorded once the generation has read its inputs,
        before it writes, as another process would; `started` is the
        chain's start, by default now; `inside` runs recorded before the
        generation, as more of the step's work."""
        begun = outputs.clock_ns(self.tree.tmp('ed')) if started is None else started
        folder = record.begin(self.tree, 'ed')
        real = generate.generate

        def then(layout: Any, layer: str) -> generate.Generated:
            made = real(layout, layer)
            if during is not None:
                with outside():
                    during()
            return made
        with mock.patch.object(generate, 'generate', side_effect=then), \
                contextlib.redirect_stdout(io.StringIO()):
            with recording(folder):
                if inside is not None:
                    inside()
                self.assertEqual(generate.build(self.tree, 'ed'), 0)
            self.last_seal = record.seal(self.tree, 'ed', [folder], begun)
        if during is None and started is None:
            self.assertIsNone(self.last_seal['problem'])
        return generate.read_built(self.tree, 'ed')

    def record_pack(self, during: Callable[[], None] | None = None) -> Record:
        """Pack the layer's records into its plugin file as a chain of one
        recorded step, and seal the plugin file's record; return it.
        `during` runs unrecorded once the pack has written, as another
        process would."""
        begun = outputs.clock_ns(self.tree.tmp('ed'))
        folder = record.begin(self.tree, 'ed') / 'plugin'
        with recording(folder):
            pack.pack(self.tree, 'ed')
        if during is not None:
            during()
        sealed = record.seal(self.tree, 'ed', [folder], begun, record.PLUGIN)
        if during is None:
            self.assertIsNone(sealed['problem'])
        return sealed

    def text_of(self, iid: str) -> str:
        return next(str(r.get('text')) for r in self.built if r.get('id') == iid)

    def said(self) -> str:
        script = next(r for r in self.built if r.get('type') == 'Script' and r.get('id') == 'scr')
        return lines.catalog.parse_say_lines(str(script['text']))[0][1]

    def provenance(self, entries: dict[str, Record]) -> None:
        write(self.tree.place('ed', 'voice-provenance'), json.dumps(entries, ensure_ascii=False))

    @staticmethod
    def clip(text: str) -> Record:
        return {'tool': 'elevenlabs', 'text': text, 'review': 'approved'}

    def check(self) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = voice_text.main(['--layer', 'ed'])
        return code, out.getvalue()

    def age(self) -> None:
        """Make the layer stale by a core edit after its last build, so a
        rebuild now makes it current."""
        self.publish_core()

    def core_file(self) -> Path:
        return self.tree.plugin_dirs('core')[0] / '04_Dialogue/0002_kept.json'

    def publish_core(self) -> None:
        """A core edit now, as a twin's move to its own path: the file's
        bytes change, its records do not."""
        path = self.core_file()
        path.write_text(path.read_text(encoding='utf-8') + '\n', encoding='utf-8')


class Builds:
    """A stand-in for the rebuild's steps (tools/voice/rebuild.py#Runner):
    it records each command and its environment and runs the mod's
    generation in-process, recorded into the step's trace folder, and the
    seal; the parent's steps do nothing. A step whose command contains
    `fail` fails, and `during` runs in the parent's alignment, as a
    publish landing mid-rebuild."""

    def __init__(self, tree: Tree, fail: str = '',
                 during: Callable[[], None] | None = None) -> None:
        self.tree = tree
        self.fail = fail
        self.during = during
        self.calls: list[tuple[list[str], dict[str, str]]] = []

    def __call__(self, command: list[str], env: dict[str, str], cwd: Path) -> tuple[int, str]:
        self.calls.append((command, env))
        if self.fail and self.fail in ' '.join(command):
            return 1, 'build: boom\nbuild: the previous output is kept\n'
        if self.during is not None and command[:2] == ['just', 'align']:
            self.during()
        out = io.StringIO()
        with mock.patch.dict(os.environ, {**env, 'TES3CONV': 'cp'}, clear=True), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            if 'tools.build.record' in command:
                return record.main(command[3:]), out.getvalue()
            if 'tools.mods.generate' not in command:
                return 0, ''
            with recording(Path(env[trace.BUILD_ENV])):
                code = generate.build(self.tree, command[-1])
        return code, out.getvalue()

    def commands(self) -> list[str]:
        return [' '.join(command) for command, _env in self.calls]


class ModClipTests(ModLayer):
    def test_a_mod_owns_the_paths_only_its_lines_play(self) -> None:
        self.assertEqual(lines.owned(self.tree, 'ed'), {'a/m/x9', 'a/m/x8'})
        self.assertIsNone(lines.owned(self.tree, 'core'))

    def test_no_played_paths_need_no_parent_game(self) -> None:
        with mock.patch.object(lines, 'english_played') as english, \
                mock.patch.object(lines, 'record_files') as records:
            self.assertEqual(lines.owned(self.tree, 'ed', []), set())
        english.assert_not_called()
        records.assert_not_called()

    def test_a_stale_build_is_refused(self) -> None:
        self.publish_core()
        with self.assertRaisesRegex(lines.StaleBuild, '0002_kept.json changed'):
            lines.record_files(self.tree, 'ed')
        self.assertEqual(self.check()[0], 1)

    def test_a_clip_saying_its_lines_text_passes(self) -> None:
        self.provenance({'a/m/X9.mp3': self.clip(self.text_of('n1')),
                         'a/m/X8.mp3': self.clip(self.said())})
        self.assertEqual(self.check(), (0, 'voice-text: 0 problems, 0 stale (0 kept)\n'))

    def test_a_clip_of_other_words_fails(self) -> None:
        self.provenance({'a/m/X9.mp3': self.clip('Otra cosa.')})
        code, out = self.check()
        self.assertEqual(code, 1)
        self.assertIn('n1 a/m/X9.mp3', out)

    def test_a_say_clip_of_other_words_fails(self) -> None:
        self.provenance({'a/m/X8.mp3': self.clip('Otra cosa.')})
        code, out = self.check()
        self.assertEqual(code, 1)
        self.assertIn('scr a/m/X8.mp3', out)

    def test_a_clip_on_a_cores_path_fails(self) -> None:
        self.provenance({'a/m/X1.mp3': self.clip(self.text_of('k1'))})
        code, out = self.check()
        self.assertEqual(code, 1)
        self.assertIn('the layer owns no line on this path', out)

    def test_a_no_speech_mark_passes(self) -> None:
        self.provenance({'a/m/X9.mp3': {'tool': 'none', 'reason': 'grunt; keeps the English'}})
        self.assertEqual(self.check()[0], 0)

    def test_a_mods_twin_owns_its_twin_path(self) -> None:
        self.build(fx.info('n1F', 'n1', 'Something new, her.', sound_path=NEW,
                           filters=[fx.pc_sex(1)]), split=True)
        self.assertIn('a/m/x9f', lines.owned(self.tree, 'ed') or set())

    def test_a_mod_line_on_a_cores_clip_is_held_to_it(self) -> None:
        core = self.tree.place('core', 'voice-provenance')
        write(core, json.dumps({'a/m/X1.mp3': self.clip(self.text_of('k1'))}))
        self.assertEqual(self.check()[0], 0)
        write(core, json.dumps({'a/m/X1.mp3': self.clip('Otra cosa.')}))
        code, out = self.check()
        self.assertEqual(code, 1)
        self.assertIn('run `just build ed`', out)

    def test_lines_on_an_owned_path_read_alike_whatever_cores_marks(self) -> None:
        self.build(fx.info('n3', 'n1', 'Something else.', sound_path=NEW))
        write(self.tree.place('core', 'voice-provenance'),
              json.dumps({'a/m/X9.mp3': {'tool': 'none', 'reason': 'no text; keeps the English'}}))
        code, out = self.check()
        self.assertEqual(code, 1)
        self.assertIn('the lines on a/m/X9.mp3 say different things', out)
        self.provenance({'a/m/X9.mp3': {'tool': 'none', 'reason': 'grunt; keeps the English'}})
        self.assertEqual(self.check()[0], 0)

    def test_a_new_clip_of_cores_makes_the_build_stale(self) -> None:
        write(self.tree.place('core', 'audio') / 'a/m/X5.mp3', 'mp3')
        with self.assertRaisesRegex(lines.StaleBuild, 'a/m gained, lost or renamed an entry'):
            lines.record_files(self.tree, 'ed')


class ModBuildTests(ModLayer):
    """plan/261104-1610/PO2: a failed or interrupted mod build keeps the
    last complete records and plugin, and the layer stays stale; the
    generation alone, as the check runner runs it, keeps the layer current
    only while it writes the records the last chain's record vouches for
    (plan/261104-1800/D1). The generation writes no plugin file; a failed
    pack keeps the old one (plan/261105-0615/D1)."""

    def setUp(self) -> None:
        super().setUp()
        self.json = generate.built_json(self.tree, 'ed')
        self.plugin = self.tree.out('ed') / fx.OVERLAY
        write(self.plugin, 'old plugin')
        self.age()  # a core edit after the last build: the layer is stale
        self.old_json = self.json.read_bytes()

    def run_generate(self) -> tuple[int, str]:
        """Run the mod's generation alone, as the check runner does."""
        err = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            code = generate.build(self.tree, 'ed')
        return code, err.getvalue()

    def test_a_failed_pack_keeps_the_old_plugin_and_the_records(self) -> None:
        self.assertEqual(self.run_generate()[0], 0)
        records = self.json.read_bytes()
        err = io.StringIO()
        with mock.patch.dict(os.environ, {'TES3CONV': 'false'}), \
                contextlib.redirect_stderr(err):
            self.assertEqual(pack.main(['--layer', 'ed']), 1)
        self.assertIn('the previous plugin is kept', err.getvalue())
        self.assertEqual(self.json.read_bytes(), records)
        self.assertEqual(self.plugin.read_text(), 'old plugin')
        self.assertFalse(pack.packed_path(self.tree, 'ed').exists())
        self.assertEqual(sorted(p.name for p in self.json.parent.iterdir()
                                if p.name.startswith('tmp')), [])

    def test_an_interruption_before_the_records_move_leaves_the_layer_stale(self) -> None:
        real = os.replace

        def interrupt(src: Any, dst: Any) -> None:
            if str(dst) == str(self.json):
                raise KeyboardInterrupt
            real(src, dst)
        with mock.patch('os.replace', side_effect=interrupt), \
                self.assertRaises(KeyboardInterrupt):
            self.run_generate()
        # The records are the old ones, and the plugin file is untouched.
        self.assertEqual(self.plugin.read_text(), 'old plugin')
        self.assertEqual(self.json.read_bytes(), self.old_json)
        with self.assertRaises(lines.StaleBuild):
            lines.fresh(self.tree, 'ed')

    def test_a_generation_alone_keeps_a_current_layer_current_and_a_stale_one_stale(self) -> None:
        self.assertEqual(self.run_generate()[0], 0)
        self.assertEqual(self.plugin.read_text(), 'old plugin')
        with self.assertRaises(lines.StaleBuild):
            lines.fresh(self.tree, 'ed')  # no chain recorded what it read
        self.record_build()
        self.assertEqual(self.run_generate()[0], 0)  # the same records again
        self.assertEqual(lines.fresh(self.tree, 'ed'), self.json)

    def test_a_seal_with_a_start_that_is_no_time_writes_nothing(self) -> None:
        before = record.record_path(self.tree, 'ed').read_bytes()
        with mock.patch.dict(os.environ, {outputs.STARTED: 'soon'}), \
                contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(record.main(['seal', '--layer', 'ed', '--trace',
                                          str(self.root / 'none')]), 1)
        self.assertIn("BUILD_STARTED_NS='soon'", err.getvalue())
        self.assertEqual(record.record_path(self.tree, 'ed').read_bytes(), before)


class ModRebuildTests(ModLayer):
    """plan/261104-1610/D3, D6: the voice tools' rebuild step."""

    def test_two_rebuilds_at_once_run_one_after_the_other(self) -> None:
        # plan/261104-1610/PO5: the second waits for the first, then finds
        # nothing left to build.
        self.age()
        first_in, go, second_waits = threading.Event(), threading.Event(), threading.Event()
        builds = Builds(self.tree)

        def hold(command: list[str], env: dict[str, str], cwd: Path) -> tuple[int, str]:
            if not first_in.is_set():
                first_in.set()
                go.wait(10)
            return builds(command, env, cwd)

        def waiting(text: str) -> None:
            if text.startswith('waiting'):
                second_waits.set()
        done: dict[str, list[str]] = {}
        first = threading.Thread(target=lambda: done.update(
            first=rebuild.rebuild(self.tree, ['ed'], run=hold)))
        second = threading.Thread(target=lambda: done.update(
            second=rebuild.rebuild(self.tree, ['ed'], run=builds, note=waiting)))
        first.start()
        self.assertTrue(first_in.wait(10))
        second.start()
        self.assertTrue(second_waits.wait(10))
        self.assertEqual(len(builds.calls), 0)  # the first is held in its first step
        go.set()
        first.join(10)
        second.join(10)
        self.assertEqual(done, {'first': ['ed'], 'second': []})
        self.assertEqual(len(builds.calls), 4)
        self.assertEqual(lines.fresh(self.tree, 'ed'), generate.built_json(self.tree, 'ed'))

    def test_a_current_layer_is_not_rebuilt(self) -> None:
        builds = Builds(self.tree)
        self.assertEqual(rebuild.rebuild(self.tree, ['ed'], run=builds), [])
        self.assertEqual(builds.calls, [])

    def test_a_map_refusal_is_refused_before_any_step(self) -> None:
        # plan/261104-1610/OOS5: a refusal of tools/mods/renames.py#Maps.
        self.age()
        builds = Builds(self.tree)
        refused = renames.MapError('tmp/core/aligned.ids.tsv is missing; run `just align` first')
        with mock.patch.object(rebuild.renames, 'Maps', side_effect=refused), \
                self.assertRaisesRegex(rebuild.RebuildError, 'cannot rebuild ed: .*just align'):
            rebuild.rebuild(self.tree, ['ed'], run=builds)
        self.assertEqual(builds.calls, [])

    def test_two_mods_share_one_alignment_and_one_start_and_never_install(self) -> None:
        # plan/261104-1610/D3, PO6: every step runs with no install folder
        # and the chain's start, taken once before the parent's steps. The
        # parent's steps record into one folder both layers' seals read
        # (plan/261104-1800/PO3), each layer's own steps into its own.
        # plan/261105-0615/PO4: the voice tools rebuild the records alone,
        # so no step builds the parent's plugin.
        root = self.root / 'stub'
        stub = cast(Tree, SimpleNamespace(
            root=root, tmp=lambda name: root / 'tmp' / name,
            layer=lambda name: SimpleNamespace(id=name, parent='core'),
            translation=lambda name: name,
            ancestry=lambda name: [SimpleNamespace(id='core', mod=None),
                                   SimpleNamespace(id=name, mod='x')]))
        calls: list[tuple[list[str], dict[str, str]]] = []

        def played(command: list[str], env: dict[str, str], _cwd: Path) -> tuple[int, str]:
            calls.append((command, env))
            return 0, ''
        outside = self.root / 'Data Files'
        with mock.patch.dict(os.environ, {'OPENMW_DATA': str(outside)}), \
                mock.patch.object(rebuild, 'why_stale',
                                  side_effect=[{'pfp': 'stale', 'ed': 'stale'}, {}]), \
                mock.patch.object(rebuild.renames, 'Maps'):
            before = outputs.clock_ns(self.tree.tmp('ed'))
            self.assertEqual(rebuild.rebuild(stub, ['pfp', 'ed'], run=played), ['pfp', 'ed'])
        traces = root / 'tmp' / 'pfp' / record.TRACE
        shared, pfp, ed = (str(traces / name) for name in ('parent-core', 'pfp', 'ed'))
        self.assertEqual([' '.join(command) for command, _env in calls], [
            'just align core',
            'python3 -m tools.checks.mod_source --layer pfp',
            'python3 -m tools.mods.generate build --layer pfp',
            f'python3 -m tools.build.record seal --layer pfp --trace {shared} --trace {pfp}',
            'python3 -m tools.checks.mod_source --layer ed',
            'python3 -m tools.mods.generate build --layer ed',
            f'python3 -m tools.build.record seal --layer ed --trace {shared} --trace {ed}'])
        envs = [env for _command, env in calls]
        self.assertTrue(all('OPENMW_DATA' not in env for env in envs))
        self.assertEqual(len({env[outputs.STARTED] for env in envs}), 1)
        self.assertGreaterEqual(int(envs[0][outputs.STARTED]), before)
        self.assertEqual([env.get(trace.BUILD_ENV) for env in envs],
                         [shared, pfp, pfp, None, ed, ed, None])
        self.assertFalse(outside.exists())

    def test_the_plugin_chain_builds_the_parent_once_and_packs_each_layer(self) -> None:
        # plan/261105-0615/D3: the check runner's steps add the plugin
        # chain, recorded apart from the records' chain.
        stub = cast(Tree, SimpleNamespace(layer=lambda name: SimpleNamespace(id=name,
                                                                             parent='core'),
                                          translation=lambda name: name))
        traces = Path('t')
        found = [(' '.join(command), str(traced)) for command, _waiting, traced
                 in rebuild.steps(stub, ['ed'], traces, ['pfp', 'ed'])]
        built = str(traces / 'parent-core-build')
        self.assertEqual(found, [
            ('just align core', 't/parent-core'), ('just build core', built),
            ('python3 -m tools.checks.mod_source --layer ed', 't/ed'),
            ('python3 -m tools.mods.generate build --layer ed', 't/ed'),
            ('python3 -m tools.build.record seal --layer ed --trace t/parent-core --trace t/ed',
             'None'),
            ('python3 -m tools.mods.pack --layer ed', 't/ed-plugin'),
            (f'python3 -m tools.build.record seal --layer ed --kind plugin --trace {built} '
             '--trace t/ed-plugin', 'None'),
            ('python3 -m tools.mods.pack --layer pfp', 't/pfp-plugin'),
            (f'python3 -m tools.build.record seal --layer pfp --kind plugin --trace {built} '
             '--trace t/pfp-plugin', 'None')])

    @unittest.skipUnless(shutil.which('just'), 'just is required for the recipe test')
    def test_the_justfile_installs_nothing_in_a_rebuilds_environment(self) -> None:
        # plan/261104-1610/PO6: `just build` installs only when OPENMW_DATA
        # is set, and a rebuild's steps see it empty.
        with mock.patch.dict(os.environ, {'OPENMW_DATA': str(self.root / 'Data Files')}):
            env = rebuild.child_env(1)
        shown = subprocess.run([str(shutil.which('just')), '--justfile', str(ROOT / 'justfile'),
                                '--evaluate', 'OPENMW_DATA'], cwd=ROOT, env=env,
                               capture_output=True, text=True, check=True)
        self.assertEqual(shown.stdout, '')

    def test_a_step_returns_its_exit_and_its_whole_output(self) -> None:
        code, output = rebuild.run_step(['sh', '-c', 'echo out; echo "$X" >&2; exit 3'],
                                        {**os.environ, 'X': 'err'}, self.root)
        self.assertEqual((code, output), (3, 'out\nerr\n'))
        self.assertEqual(rebuild.run_step([str(self.root / 'none')], {}, self.root)[0], 127)


class ModVoiceUiTests(ModLayer):
    """plan/261103-1304/D4, D5, D6, D8 to D10: the voice tools on core and a
    mod layer at once, the PO8 cases of the voice UI; plan/261106-1010/PO1
    to PO6: a mod layer rebuilds only on Rebuild mods."""

    def state(self) -> server.State:
        mw_data = self.root / 'mw'
        for name in ('X1.mp3', 'X7.mp3', 'X8.mp3', 'X9.mp3'):
            write(mw_data / 'Sound/Vo/a/m' / name, '')
        if not self.tree.place('core', 'characters').exists():
            write(self.tree.place('core', 'characters'), json.dumps(
                {'characters': {'1': {'name': 'Argonian, male', 'voice_id': 'CORE',
                                      'voice_name': 'Argonian'}},
                 'groups': {'a/m': 1}}))
        write(self.tree.place('core', 'voice-pronunciations'),
              'written\tspoken\tsource\nnuevo\tnuevvo\tcore\n')
        with mock.patch.object(server.eleven, 'api_key', return_value=None):
            state = server.State(self.root, mw_data)
        state.run_voice_progress = mock.MagicMock()  # type: ignore[method-assign]
        return state

    def stub_audio(self) -> None:
        """No ffmpeg: every clip lasts a second at one loudness, and a
        normalized take is written where the real one would be."""
        self.enterContext(mock.patch.object(server.audio.AudioCache, 'duration', return_value=1.0))
        self.enterContext(mock.patch.object(server.audio.AudioCache, 'loudness', return_value=-20.0))
        self.enterContext(mock.patch.object(server.audio.AudioCache, 'warm_durations'))
        self.enterContext(mock.patch.object(server.audio, 'probe_duration', return_value=1.0))
        self.enterContext(mock.patch.object(
            server.audio, 'normalize', side_effect=lambda _raw, out, _target: write(out, 'mp3')))

    def parts(self, layer: str) -> dict[str, str]:
        """A layer's line parts, as their files hold them."""
        found: dict[str, str] = {}
        for part in ('voice-provenance', 'voice-tones'):
            path = self.tree.place(layer, part)
            found[part] = path.read_text(encoding='utf-8') if path.exists() else ''
        audio = self.tree.place(layer, 'audio')
        found['audio'] = ' '.join(sorted(str(p.relative_to(audio)) for p in audio.rglob('*.mp3'))
                                  if audio.is_dir() else [])
        return found

    def bank(self, state: server.State) -> list[Record]:
        handler = object.__new__(server.Handler)
        handler.state = state
        return list(handler.group_json('a/m')['files'])

    def test_the_catalog_lists_only_the_owned_paths_with_the_built_spanish(self) -> None:
        state = self.state()
        files = {entry['path']: entry['spanish'] for entry in state.catalog().files
                 if entry['layer'] == 'ed'}
        self.assertEqual(files, {'a/m/X8.mp3': self.said(), 'a/m/X9.mp3': self.text_of('n1')})

    def test_one_bank_lists_both_layers_lines_with_their_layer(self) -> None:
        self.stub_audio()
        shown = [(entry['path'], entry['layer'], entry['spanish'])
                 for entry in self.bank(self.state())]
        self.assertEqual(shown, [('a/m/X1.mp3', 'core', 'Uno.'),
                                 ('a/m/X7.mp3', 'core', None),
                                 ('a/m/X8.mp3', 'ed', self.said()),
                                 ('a/m/X9.mp3', 'ed', self.text_of('n1'))])

    def test_a_mod_twin_follows_its_male_line(self) -> None:
        self.build(fx.info('n1F', 'n1', 'Something new, her.', sound_path=NEW,
                           filters=[fx.pc_sex(1)]), split=True)
        paths = [(entry['path'], entry['layer']) for entry in self.state().catalog().files]
        self.assertEqual(paths[-2:], [('a/m/X9.mp3', 'ed'), ('a/m/X9F.mp3', 'ed')])

    def test_a_mod_lines_actions_write_only_the_mod_layers_parts(self) -> None:
        self.stub_audio()
        state = self.state()
        state.client = mock.MagicMock()
        state.client.text_to_speech.return_value = b'mp3'
        core = self.parts('core')
        take = state.generate('a/m/X9.mp3', direction='slow')
        state.promote('a/m/X9.mp3', str(take['candidate']))
        state.mark_skip('a/m/X8.mp3', None)
        self.assertEqual(self.parts('core'), core)
        ed = self.parts('ed')
        self.assertIn('a/m/X9.mp3', ed['voice-provenance'])
        self.assertIn('a/m/X8.mp3', ed['voice-provenance'])
        self.assertIn('slow', ed['voice-tones'])
        self.assertEqual(ed['audio'], 'a/m/X9.mp3')
        self.assertEqual(state.bundles['ed'].store.candidates('a/m/X9.mp3')[0]['candidate'],
                         take['candidate'])

    def test_a_core_lines_actions_write_only_cores_parts(self) -> None:
        self.stub_audio()
        state = self.state()
        state.client = mock.MagicMock()
        state.client.text_to_speech.return_value = b'mp3'
        take = state.generate('a/m/X1.mp3', direction='slow')
        state.promote('a/m/X1.mp3', str(take['candidate']))
        state.mark_skip('a/m/X7.mp3', None)
        self.assertEqual(self.parts('ed'), {'voice-provenance': '', 'voice-tones': '', 'audio': ''})
        core = self.parts('core')
        self.assertIn('a/m/X1.mp3', core['voice-provenance'])
        self.assertIn('a/m/X7.mp3', core['voice-provenance'])
        self.assertIn('slow', core['voice-tones'])

    def test_a_banks_history_counts_both_layers_clips(self) -> None:
        def made(direction: str, ratio: float) -> Record:
            return {'tool': 'elevenlabs', 'candidate': store.uuid7(), 'direction': direction,
                    'checks': {'ratio': ratio}}
        write(self.tree.place('core', 'voice-provenance'),
              json.dumps({'a/m/X1.mp3': made('slow,calm', 1.1)}))
        self.provenance({'a/m/X9.mp3': made('Calm,slow', 1.3)})
        state = self.state()
        files, provenance = state.catalog().files, state.provenance()
        self.assertEqual(server.tag_combos(files, provenance, 'a/m', 5),
                         [{'direction': 'slow,calm', 'count': 2}])
        self.assertEqual(server.tag_counts(files, provenance, 'a/m', 5),
                         [{'tag': 'calm', 'count': 2}, {'tag': 'slow', 'count': 2}])
        entries = baseline.character_entries(state, baseline.character_id(state, 'a/m'))
        self.assertEqual(sorted(baseline.recorded_ratios(state, entries)), [1.1, 1.3])

    def test_cores_mark_on_a_mod_path_is_neither_shown_nor_rewritten(self) -> None:
        # n3 says a grunt on X7, a path only the mod plays; core marked X7
        # no speech before the mod owned it (plan/261103-1304/D9).
        self.build(fx.info('n3', 'n1', 'Hmph.', sound_path='Vo\\a\\m\\X7.mp3'))
        core_marks = self.tree.place('core', 'voice-provenance')
        write(core_marks, json.dumps({'a/m/X7.mp3': {
            'tool': 'none', 'reason': 'no text; keeps the English', 'review': 'auto'}}))
        before = core_marks.read_text(encoding='utf-8')
        state = self.state()
        entry = state.entry('a/m/X7.mp3')
        self.assertEqual(entry['layer'], 'ed')
        self.assertFalse(state.file_json(entry, with_duration=False)['skipped'])
        self.assertNotIn('a/m/X7.mp3', state.skipped_paths())
        self.assertNotIn('a/m/X7.mp3', state.provenance())
        self.assertEqual([item['path'] for item in state.review_queue()], [])
        self.assertEqual(state.skip_group('a/m', None, grunts=True), 1)
        self.assertEqual(core_marks.read_text(encoding='utf-8'), before)
        self.assertTrue(state.bundles['ed'].store.is_skipped('a/m/X7.mp3'))
        self.assertTrue(state.file_json(entry, with_duration=False)['skipped'])

    def edit_core_line(self, text: str) -> None:
        """Rewrite k1's Spanish on disk, as an edit outside voice-ui would,
        a second later than now so no clock tick hides it."""
        path = self.tree.plugin_dirs('core')[0] / '04_Dialogue/0002_kept.json'
        records = json.loads(path.read_text(encoding='utf-8'))
        next(rec for rec in records if rec.get('id') == 'k1')['text'] = text
        write(path, json.dumps(records))
        later = time.time() + 1
        os.utime(path, (later, later))

    def test_a_bank_reads_a_core_line_edited_outside_voice_ui(self) -> None:
        # State.refresh_core: the catalog loaded at start lists the old text.
        self.stub_audio()
        state = self.state()
        self.assertEqual(state.entry('a/m/X1.mp3')['spanish'], 'Uno.')
        self.edit_core_line('Una.')
        self.assertEqual(self.bank(state)[0]['spanish'], 'Una.')

    def test_generate_sends_a_core_line_edited_outside_voice_ui(self) -> None:
        self.stub_audio()
        state = self.state()
        state.client = mock.MagicMock()
        state.client.text_to_speech.return_value = b'mp3'
        state.catalog()
        self.edit_core_line('Una.')
        take = state.generate('a/m/X1.mp3')
        self.assertEqual(take['text'], 'Una.')

    def test_an_unchanged_core_is_not_read_again(self) -> None:
        state = self.state()
        state.catalog()
        with mock.patch.object(server.State, 'load_layers', side_effect=AssertionError('loaded')):
            state.refresh_core()

    def test_a_bank_reads_an_unscripted_row_written_outside_voice_ui(self) -> None:
        # TOOL-0598: core's voice-unscripted table is an input of its
        # catalog, so a row written while voice-ui runs shows on the next
        # bank load, on X7, which no line plays.
        self.stub_audio()
        state = self.state()
        self.assertIsNone(state.entry('a/m/X7.mp3')['spanish'])
        table = self.tree.place('core', 'voice-unscripted')
        unscripted.write(table, [unscripted.Row('a/m/X7.mp3', 'Seven.', 'Siete.', 'owner',
                                                'unused')])
        later = time.time() + 1
        os.utime(table, (later, later))
        shown = next(entry for entry in self.bank(state) if entry['path'] == 'a/m/X7.mp3')
        self.assertEqual((shown['english'], shown['spanish']), ('Seven.', 'Siete.'))
        self.assertTrue(shown['unscripted'])

    def test_reloading_only_a_rebuilt_layer_equals_a_full_load(self) -> None:
        # The pass after ed's rebuild loads ed's catalog alone and merges it
        # with core's of the last load (State.load_layers).
        state = self.state()
        before = state.catalog().as_json()
        # ed gains a line on X7, core's textless path, and is built again.
        self.build(fx.info('n3', 'n1', 'Hmph.', sound_path='Vo\\a\\m\\X7.mp3'))
        with mock.patch.object(server.Bundle, 'load_catalog', autospec=True,
                               side_effect=server.Bundle.load_catalog) as loads:
            partial = state.catalog(reload=True, layers={'ed'}).as_json()
        self.assertEqual([call.args[0].layer for call in loads.call_args_list], ['ed'])
        self.assertEqual(partial, self.state().catalog().as_json())
        self.assertNotEqual(partial, before)
        self.assertEqual(state.entry('a/m/X7.mp3')['layer'], 'ed')

    def test_two_mod_layers_owning_one_path_are_refused(self) -> None:
        def listing(*paths: str) -> server.catalog.Catalog:
            return server.catalog.Catalog(files=[
                {'path': path, 'key': server.catalog.join_key(path), 'group': 'a/m'}
                for path in paths], groups=[{'key': 'a/m', 'label': 'A', 'kind': 'bank'}])
        core = listing('a/m/X1.mp3', 'a/m/X9.mp3')
        with self.assertRaisesRegex(server.catalog.LayerConflict, 'both ed and other'):
            server.catalog.merge('core', core, [('ed', listing('a/m/X9.mp3')),
                                                ('other', listing('a/m/X9.mp3'))])

    def stale(self) -> None:
        self.publish_core()

    def test_a_stale_build_lists_its_cached_lines_read_only(self) -> None:
        self.state().catalog()  # the layer's catalog cache, from a current build
        self.stale()
        state = self.state()
        entry = state.entry('a/m/X9.mp3')
        self.assertEqual((entry['layer'], entry['spanish']), ('ed', self.text_of('n1')))
        shown = state.file_json(entry, with_duration=False)['read_only']
        self.assertIn('0002_kept.json changed', shown)  # the record says why
        self.assertIn('run `just build ed`', shown)
        before = self.parts('ed')
        with self.assertRaisesRegex(server.ApiError, 'run `just build ed`'):
            state.mark_skip('a/m/X9.mp3', None)
        # Core's lines keep working: the bank's no speech marks core's
        # textless X7 and leaves the layer's lines as they are.
        self.assertEqual(state.skip_group('a/m', None, grunts=False), 1)
        self.assertTrue(state.bundles['core'].store.is_skipped('a/m/X7.mp3'))
        self.assertEqual(self.parts('ed'), before)

    def test_a_stale_build_with_no_cache_stops_the_voice_tools(self) -> None:
        # Without the layer's lines core's entries would stand on its paths,
        # and a fill would mark them in core (owner's choice, 2026-11-03).
        self.stale()
        refused = "ed's lines cannot be read and have no cached catalog.*run `just build ed`"
        with self.assertRaisesRegex(server.LayerUnreadable, refused):
            self.state().catalog()
        with mock.patch.object(server, 'State', return_value=self.state()), \
                mock.patch.object(server, 'mw_data_dir'), \
                mock.patch.object(server.sys, 'argv', ['voice-ui']), \
                self.assertRaisesRegex(SystemExit, 'voice-ui: ' + refused):
            server.main()
        core = self.parts('core')
        err = io.StringIO()
        with mock.patch.object(server, 'State', return_value=self.filler()), \
                mock.patch.object(server, 'mw_data_dir'), contextlib.redirect_stderr(err), \
                contextlib.redirect_stdout(io.StringIO()):
            # A dry run rebuilds nothing (a run would rebuild first).
            code = baseline.main(['fill', 'a/m', '--dry-run'])
        self.assertEqual(code, 1)
        self.assertRegex(err.getvalue(), 'voice-fill: ' + refused)
        self.assertEqual(self.parts('core'), core)

    def test_search_returns_each_hits_layer(self) -> None:
        files = self.state().catalog().files
        found = server.find_lines(files, 'a/m/X', 50)['matches']
        self.assertEqual({hit['path']: hit['layer'] for hit in found},
                         {'a/m/X1.mp3': 'core', 'a/m/X7.mp3': 'core', 'a/m/X8.mp3': 'ed',
                          'a/m/X9.mp3': 'ed'})

    def test_a_mod_layer_speaks_with_cores_voice_and_respellings(self) -> None:
        ed = self.state().bundles['ed']
        self.assertEqual((ed.store.group_character('a/m') or {}).get('voice_id'), 'CORE')
        self.assertEqual(ed.pronunciations.respell('Algo nuevo.'), 'Algo nuevvo.')
        write(self.tree.place('ed', 'characters'), json.dumps(
            {'characters': {'1': {'name': 'Argonian, male', 'voice_id': 'OWN',
                                  'voice_name': 'Argonian'}}}))
        self.assertEqual((ed.store.group_character('a/m') or {}).get('voice_id'), 'OWN')

    def test_a_banks_sample_and_clone_go_to_core(self) -> None:
        # A bank's voice is core's, whichever layer's lines make its sample
        # (plan/261103-1304/D5, D10).
        self.stub_audio()
        self.enterContext(mock.patch.object(
            server.audio, 'concat_with_gaps', side_effect=lambda _src, out, _gap: write(out, 'mp3')))
        write(self.tree.place('core', 'characters'), json.dumps({'characters': {}, 'groups': {}}))
        state = self.state()
        state.client = mock.MagicMock()
        state.client.add_voice.return_value = {'voice_id': 'NEW', 'requires_verification': False}
        state.client.voices.return_value = []
        sample = state.build_sample('a/m', ['a/m/X9.mp3', 'a/m/X1.mp3'])
        self.assertEqual(state.bundles['ed'].store.samples('a/m'), [])
        state.create_voice('a/m', str(sample['sample']), 'Argonian')
        self.assertEqual(state.core().layer, 'core')
        self.assertEqual((state.core().store.group_character('a/m') or {}).get('voice_id'), 'NEW')
        self.assertFalse(self.tree.place('ed', 'characters').exists())
        with self.assertRaisesRegex(ValueError, "characters are core's"):
            state.bundles['ed'].store.set_group_voice('a/m', {'voice_id': 'OTHER'})

    def without_cores_clip(self) -> None:
        """Delete core's clip on X1 and build again, so core's k1 waits for
        a take too."""
        (self.tree.place('core', 'audio') / 'a/m/X1.mp3').unlink()
        self.build(clips=())

    def filler(self) -> server.State:
        """A state for voice-fill: the API and ffmpeg stubbed, a month of
        credits to spend."""
        self.stub_audio()
        self.enterContext(mock.patch.object(
            baseline.audio, 'silence_profile', return_value=(0.0, -20.0)))
        state = self.state()
        state.client = mock.MagicMock()
        state.client.has_key = True
        state.client.subscription.return_value = {'character_count': 0,
                                                  'character_limit': 100000}
        state.client.text_to_speech.return_value = b'mp3'
        return state

    @staticmethod
    def fill(state: server.State, **options: Any) -> tuple[baseline.Report, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            report = baseline.fill(state, ['a/m'], **options)
        return report, out.getvalue()

    def takes(self, state: server.State, layer: str) -> list[str]:
        """The paths with a take in a layer's store."""
        return sorted(path for path in ('a/m/X1.mp3', 'a/m/X7.mp3', 'a/m/X8.mp3', 'a/m/X9.mp3')
                      if state.bundles[layer].store.candidates(path))

    def test_fill_takes_every_layers_lines_each_into_its_own_layer(self) -> None:
        self.without_cores_clip()
        state = self.filler()
        _report, out = self.fill(state, dry_run=True)
        self.assertIn('a/m: 1 to mark no speech (core 1), 3 lines to take (core 1, ed 2)', out)
        report, out = self.fill(state)
        self.assertEqual((report.filled, report.layers), ({'a/m': 3}, {'a/m': {'core': 1, 'ed': 2}}))
        self.assertIn('3 lines taken (core 1, ed 2)', out)
        self.assertEqual(self.takes(state, 'core'), ['a/m/X1.mp3'])
        self.assertEqual(self.takes(state, 'ed'), ['a/m/X8.mp3', 'a/m/X9.mp3'])
        self.assertTrue(state.bundles['core'].store.is_skipped('a/m/X7.mp3'))
        # Every take speaks with core's voice for the bank (D5).
        self.assertEqual({call.args[0] for call in state.client.text_to_speech.call_args_list},
                         {'CORE'})

    def test_fill_with_a_layer_takes_only_its_lines(self) -> None:
        self.without_cores_clip()
        state = self.filler()
        core = self.parts('core')
        report, _out = self.fill(state, layer='ed')
        self.assertEqual(report.layers, {'a/m': {'ed': 2}})
        self.assertEqual(self.takes(state, 'core'), [])
        self.assertEqual(self.takes(state, 'ed'), ['a/m/X8.mp3', 'a/m/X9.mp3'])
        self.assertEqual(self.parts('core'), core)
        with self.assertRaisesRegex(baseline.BaselineError, 'no voice lines of its own'):
            self.fill(state, layer='nope')

    def test_fill_by_character_takes_every_layers_lines(self) -> None:
        # plan/261109-1221/PO8: a character's lines in both layers, the
        # layer filter included; a line that picks another character is left.
        self.without_cores_clip()
        state = self.filler()
        core = state.core().store
        other = core.create_character('Other')
        core.set_voice(other, {'voice_id': 'OTHER'})
        tones.set_override(state.bundles['ed'].tones_path, 'a/m/X8.mp3',
                           character=str(other), known=core.characters())
        cid = str(core.characters().groups['a/m'])
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            report = baseline.fill(state, [cid], layer='ed')
        self.assertEqual(report.layers, {cid: {'ed': 1}})
        self.assertEqual(self.takes(state, 'ed'), ['a/m/X9.mp3'])
        with contextlib.redirect_stdout(out):
            report = baseline.fill(state, [cid])
        self.assertEqual(report.layers, {cid: {'core': 1}})
        self.assertEqual(self.takes(state, 'core'), ['a/m/X1.mp3'])
        self.assertEqual({call.args[0] for call in state.client.text_to_speech.call_args_list},
                         {'CORE'})

    def stale_filler(self, builds: Builds) -> server.State:
        """A voice-fill state over a stale layer with a catalog cache from
        its last build, the rebuild's steps played by `builds`."""
        self.without_cores_clip()
        self.state().catalog()
        self.age()
        self.enterContext(mock.patch.object(rebuild, 'run_step', builds))
        return self.filler()

    def test_fill_rebuilds_a_stale_layer_and_takes_its_lines(self) -> None:
        # plan/261104-1610/PO3; a dry run only names the rebuild.
        builds = Builds(self.tree)
        state = self.stale_filler(builds)
        report, out = self.fill(state, dry_run=True)
        self.assertEqual((builds.calls, report.rebuilt), ([], ['ed']))
        self.assertIn('a run would rebuild ed first', out)
        self.assertIn('3 lines to take (core 1, ed 2)', out)
        with self.assertRaises(lines.StaleBuild):
            lines.fresh(self.tree, 'ed')
        # The same state: the run reloads the catalog the dry run read.
        report, out = self.fill(state)
        self.assertEqual(report.rebuilt, ['ed'])
        self.assertEqual(builds.commands()[-2], 'python3 -m tools.mods.generate build --layer ed')
        self.assertTrue(builds.commands()[-1].startswith(
            'python3 -m tools.build.record seal --layer ed'))
        self.assertEqual(lines.fresh(self.tree, 'ed'), generate.built_json(self.tree, 'ed'))
        self.assertEqual(report.layers, {'a/m': {'core': 1, 'ed': 2}})
        self.assertIn('voice-ui: rebuilt ed', out)
        self.assertEqual(self.takes(state, 'ed'), ['a/m/X8.mp3', 'a/m/X9.mp3'])

    def assert_nothing_spent(self, state: server.State, ed: dict[str, str]) -> None:
        state.client.text_to_speech.assert_not_called()
        self.assertEqual((self.takes(state, 'core'), self.takes(state, 'ed')), ([], []))
        self.assertEqual(self.parts('ed'), ed)

    def test_a_failing_rebuild_stops_the_fill_before_spending(self) -> None:
        state = self.stale_filler(Builds(self.tree, fail='just align core'))
        before = self.parts('ed')
        with self.assertRaisesRegex(rebuild.RebuildError,
                                    r'rebuilding ed: `just align core` failed \(exit 1\):\n'
                                    r'build: boom') as caught:
            self.fill(state)
        self.assertEqual(caught.exception.layers, ['ed'])
        self.assert_nothing_spent(state, before)

    def test_a_publish_during_the_rebuild_stops_the_fill_before_spending(self) -> None:
        state = self.stale_filler(Builds(self.tree, during=self.publish_core))
        before = self.parts('ed')
        with self.assertRaisesRegex(rebuild.StillStale,
                                    'ed went stale again: .*0002_kept.json changed during '
                                    'the chain'):
            self.fill(state)
        self.assert_nothing_spent(state, before)

    def test_a_publish_after_the_rebuild_stops_the_fill_before_spending(self) -> None:
        # The catalog finds the layer read-only once the rebuild is done.
        state = self.stale_filler(Builds(self.tree))
        before = self.parts('ed')
        with mock.patch.object(rebuild, 'rebuild', return_value=['ed']), \
                self.assertRaisesRegex(baseline.BaselineError,
                                       "ed's lines are read-only, so nothing was spent"):
            self.fill(state)
        self.assert_nothing_spent(state, before)

    def test_fill_of_core_alone_rebuilds_nothing(self) -> None:
        builds = Builds(self.tree)
        state = self.stale_filler(builds)
        before = self.parts('ed')
        report, _out = self.fill(state, layer='core')
        self.assertEqual((builds.calls, report.rebuilt), ([], []))
        self.assertEqual(report.layers, {'a/m': {'core': 1}})
        self.assertEqual(self.takes(state, 'core'), ['a/m/X1.mp3'])
        self.assertEqual((self.takes(state, 'ed'), self.parts('ed')), ([], before))

    def serve(self, state: server.State) -> Callable[..., tuple[int, Any]]:
        """Serve `state` over HTTP as voice-ui does; returns a caller of
        its JSON API, as the page calls it."""
        self.enterContext(mock.patch.object(server.Handler, 'state', state, create=True))
        self.enterContext(mock.patch.object(server.Handler, 'log_message'))
        httpd = ThreadingHTTPServer(('127.0.0.1', 0), server.Handler)
        # `shutdown` waits up to one poll interval; the default half second
        # idled each test's process.
        threading.Thread(target=httpd.serve_forever, kwargs={'poll_interval': 0.01},
                         daemon=True).start()
        self.addCleanup(httpd.server_close)
        self.addCleanup(httpd.shutdown)
        port = httpd.server_address[1]
        self.port = port

        def call(method: str, path: str, body: Record | None = None) -> tuple[int, Any]:
            connection = HTTPConnection('127.0.0.1', port, timeout=10)
            try:
                connection.request(method, path, json.dumps(body) if body is not None else None,
                                   {'Content-Type': 'application/json'})
                response = connection.getresponse()
                return response.status, json.loads(response.read() or b'null')
            finally:
                connection.close()
        return call

    @staticmethod
    def finished(call: Callable[..., tuple[int, Any]], job_id: str) -> Record:
        """Poll a job as the page does until it stops running."""
        deadline = time.monotonic() + 10
        while True:
            status, job = call('GET', f'/api/jobs/{job_id}')
            if status != 200 or not job['running'] or time.monotonic() > deadline:
                return cast(Record, job)
            time.sleep(0.02)

    def published(self, run: Callable[[list[str], dict[str, str], Path], tuple[int, str]]
                  ) -> tuple[server.State, Callable[..., tuple[int, Any]]]:
        """A running voice-ui whose ed layer went stale with a core publish
        after its catalog loaded, then had its catalog reloaded; the
        rebuild's steps are played by `run`."""
        self.stub_audio()
        state = self.state()
        state.client = mock.MagicMock()
        state.client.text_to_speech.return_value = b'mp3'
        state.catalog()
        self.age()
        state.catalog(reload=True)
        self.enterContext(mock.patch.object(rebuild, 'run_step', run))
        return state, self.serving_until_settled(state)

    def serving(self, run: Callable[[list[str], dict[str, str], Path], tuple[int, str]]
                ) -> tuple[server.State, Callable[..., tuple[int, Any]]]:
        """A running voice-ui over a current ed layer, the rebuild's steps
        played by `run`. Promoting a core take (`publish`), and setting a
        core line's tone (`stale_unpublished`), also edit core's plugin
        JSON, as promoting a twin does, so each stales ed."""
        self.stub_audio()
        state = self.state()
        state.client = mock.MagicMock()
        state.client.text_to_speech.return_value = b'mp3'
        state.catalog()
        real_tone, real_promote = state.set_tone, state.promote

        def set_tone(path: str, tone: str) -> dict[str, Any]:
            self.publish_core()
            return real_tone(path, tone)

        def promote(path: str, candidate_id: str) -> dict[str, Any]:
            self.publish_core()
            return real_promote(path, candidate_id)
        self.enterContext(mock.patch.object(state, 'set_tone', side_effect=set_tone))
        self.enterContext(mock.patch.object(state, 'promote', side_effect=promote))
        self.enterContext(mock.patch.object(rebuild, 'run_step', run))
        return state, self.serving_until_settled(state)

    def serving_until_settled(self, state: server.State) -> Callable[..., tuple[int, Any]]:
        """`serve`, and at the end let the rebuild worker settle while the
        test's build stand-in is still in place, so no pass of it runs a
        real build step in a later test."""
        call = self.serve(state)

        def settle() -> None:
            try:
                self.quiet(call)
            except TimeoutError:
                pass  # a held step; the test's own cleanup releases it
        self.addCleanup(settle)
        return call

    @staticmethod
    def publish(call: Callable[..., tuple[int, Any]]) -> None:
        """A core take and its promote, which stales ed (`serving`); only
        the promote counts toward ed's pending publishes."""
        status, take = call('POST', '/api/generate', {'path': 'a/m/X1.mp3'})
        assert status == 200, take
        status, _shown = call('POST', '/api/promote',
                              {'path': 'a/m/X1.mp3', 'candidate': take['candidate']})
        assert status == 200, _shown

    @staticmethod
    def stale_unpublished(call: Callable[..., tuple[int, Any]]) -> None:
        """A core write that stales ed but publishes no clip (`serving`)."""
        status, _shown = call('PUT', '/api/tone', {'path': 'a/m/X1.mp3', 'tone': ''})
        assert status == 200, _shown

    @staticmethod
    def quiet(call: Callable[..., tuple[int, Any]]) -> Record:
        """Poll the rebuild status as the page does until no check, reload
        or rebuild is asked or running; return it."""
        deadline = time.monotonic() + 10
        while True:
            _status, shown = call('GET', '/api/rebuild')
            if not shown['checking'] and not (shown['job'] or {}).get('running'):
                return cast(Record, shown)
            if time.monotonic() > deadline:
                raise TimeoutError(f'the rebuild never settled: {shown}')
            time.sleep(0.02)

    @staticmethod
    def rebuild_jobs(state: server.State) -> list[server.RebuildJob]:
        return [job for job in state.jobs.values() if isinstance(job, server.RebuildJob)]

    @staticmethod
    def pending(call: Callable[..., tuple[int, Any]]) -> int | None:
        """ed's pending writes, as the sidebar reads them."""
        return cast(int | None, call('GET', '/api/rebuild')[1]['stale']['ed']['pending'])

    def test_writes_that_stale_a_mod_rebuild_nothing(self) -> None:
        # plan/261106-1010/PO1: core review runs with no rebuild behind it.
        builds = Builds(self.tree)
        state, call = self.serving(builds)
        for _ in range(3):
            self.publish(call)
        self.assertEqual(call('POST', '/api/skip', {'path': 'a/m/X7.mp3'})[0], 200)
        shown = self.quiet(call)
        self.assertEqual((self.rebuild_jobs(state), builds.calls, shown['job']), ([], [], None))
        self.assertEqual(shown['read_only'].keys(), {'ed'})

    def test_a_layer_stale_at_start_is_shown_stale_and_left_alone(self) -> None:
        # plan/261106-1010/PO1, PO4: voice-ui's own start, then a core write.
        self.stub_audio()
        self.state().catalog()  # the layer's catalog cache, from a current build
        self.stale()
        builds = Builds(self.tree)
        self.enterContext(mock.patch.object(rebuild, 'run_step', builds))
        state = self.state()
        self.enterContext(mock.patch.object(state, 'redraw_progress'))
        self.enterContext(mock.patch.object(state, 'warm_all_durations'))
        served = mock.MagicMock()
        served.return_value.serve_forever.side_effect = KeyboardInterrupt
        with mock.patch.object(server, 'State', return_value=state), \
                mock.patch.object(server, 'ThreadingHTTPServer', served), \
                mock.patch.object(server, 'mw_data_dir', return_value=self.root / 'mw'), \
                mock.patch.object(server.Handler, 'state', None, create=True), \
                mock.patch.object(server.sys, 'argv', ['server']), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            server.main()
        call = self.serving_until_settled(state)
        self.stale_unpublished(call)
        shown = self.quiet(call)
        self.assertEqual((self.rebuild_jobs(state), builds.calls, shown['job']), ([], [], None))
        self.assertIn('0002_kept.json changed', shown['read_only']['ed'])
        self.assertEqual(shown['stale'], {'ed': {'reason': shown['read_only']['ed'],
                                                 'pending': None, 'at_start': True}})

    def test_a_mod_write_is_refused_at_once_until_its_record_checks_current(self) -> None:
        # plan/261106-1010/PO2: refused with the layer and why, by the
        # write's own check of the record, never after a wait or a reload.
        state, call = self.serving(Builds(self.tree))
        self.publish(call)
        with mock.patch.object(server.State, 'load_layers', side_effect=AssertionError('loaded')):
            status, refused = call('POST', '/api/skip', {'path': 'a/m/X9.mp3'})
        self.assertEqual(status, 409)
        self.assertRegex(refused['error'], r"a/m/X9.mp3 is ed's, read-only until its build is "
                                           r"current: .*0002_kept.json changed.*; use Rebuild mods")
        job = self.finished(call, call('POST', '/api/rebuild')[1]['job_id'])
        self.assertEqual((job['error'], job['rebuilt']), (None, ['ed']))
        status, marked = call('POST', '/api/skip', {'path': 'a/m/X9.mp3'})
        self.assertEqual((status, marked['skipped'], marked['read_only']), (200, True, None))
        # A core edit outside voice-ui: no check has seen it, the write's own does.
        self.publish_core()
        status, refused = call('DELETE', '/api/skip', {'path': 'a/m/X9.mp3'})
        self.assertEqual(status, 409)
        self.assertIn('0002_kept.json changed', refused['error'])
        self.assertTrue(state.bundles['ed'].store.is_skipped('a/m/X9.mp3'))

    def test_the_status_lists_a_staled_layer_with_why_and_its_pending_publishes(self) -> None:
        # plan/261106-1010/PO4: read as soon as each write answers; only a
        # published clip counts, not a retake, a tone or a mark.
        _state, call = self.serving(Builds(self.tree))
        self.assertEqual(call('GET', '/api/rebuild')[1]['stale'], {})
        self.publish(call)
        shown = call('GET', '/api/rebuild')[1]
        why = shown['read_only']['ed']
        self.assertIn('0002_kept.json changed', why)
        self.assertEqual(shown['stale'], {'ed': {'reason': why, 'pending': 1, 'at_start': False}})
        self.assertEqual(call('GET', '/api/file?path=a/m/X9.mp3')[1]['read_only'], why)
        self.publish(call)
        self.assertEqual(call('POST', '/api/generate', {'path': 'a/m/X1.mp3'})[0], 200)
        self.stale_unpublished(call)
        self.assertEqual(call('POST', '/api/skip', {'path': 'a/m/X7.mp3'})[0], 200)
        self.assertEqual(call('POST', '/api/skip', {'path': 'a/m/X9.mp3'})[0], 409)  # lands nothing
        self.assertEqual(self.pending(call), 2)
        self.finished(call, call('POST', '/api/rebuild')[1]['job_id'])
        self.assertEqual(self.quiet(call)['stale'], {})
        self.publish(call)
        self.assertEqual(self.pending(call), 1)

    def test_a_layer_built_or_staled_outside_voice_ui_follows_at_the_next_check(self) -> None:
        # plan/261106-1010/PO4, PO5: `just build ed` by hand makes it
        # writable, its count gone; a core edit by hand makes it read-only
        # with no count.
        state, call = self.serving(Builds(self.tree))
        self.publish(call)
        self.publish(call)
        self.assertEqual(self.pending(call), 2)
        self.record_build()
        status, shown = call('POST', '/api/rebuild/check')
        self.assertEqual((status, shown['read_only'], shown['stale']), (200, {}, {}))
        self.assertIsNone(call('GET', '/api/file?path=a/m/X9.mp3')[1]['read_only'])
        self.publish_core()
        shown = call('POST', '/api/rebuild/check')[1]
        self.assertEqual(shown['stale']['ed']['pending'], 0)
        self.assertIn('0002_kept.json changed', shown['read_only']['ed'])
        self.assertEqual(self.rebuild_jobs(state), [])

    def test_rebuild_mods_makes_a_stale_layers_lines_writable_with_no_restart(self) -> None:
        # plan/261104-1610/PO4, plan/261106-1010/PO6: the one way to
        # rebuild, in one running server.
        builds = Builds(self.tree)
        _state, call = self.published(builds)
        self.assertEqual(call('GET', '/api/rebuild')[1]['read_only'].keys(), {'ed'})
        status, started = call('POST', '/api/rebuild')
        self.assertEqual(status, 200)
        job = self.finished(call, started['job_id'])
        self.assertEqual((job['running'], job['error'], job['layers'], job['rebuilt']),
                         (False, None, ['ed'], ['ed']))
        self.assertEqual(job['progress'], {'ed': {'done': 4, 'total': 4, 'step': 'done'}})
        self.assertEqual(builds.commands()[-2], 'python3 -m tools.mods.generate build --layer ed')
        self.assertEqual(self.quiet(call)['read_only'], {})
        status, marked = call('POST', '/api/skip', {'path': 'a/m/X9.mp3'})
        self.assertEqual((status, marked['skipped'], marked['read_only']), (200, True, None))
        self.assertTrue(self.tree.place('ed', 'voice-provenance').is_file())

    def test_a_failed_rebuild_shows_its_error_and_keeps_the_lines_read_only(self) -> None:
        # plan/261104-1610/PO4, plan/261106-1010/PO5, PO6: the job carries
        # the build's error; the lines and the pending count stay.
        _state, call = self.published(Builds(self.tree, fail='just align core'))
        before = self.parts('ed')
        self.publish(call)
        self.assertEqual(self.pending(call), 1)
        job = self.finished(call, call('POST', '/api/rebuild')[1]['job_id'])
        self.assertFalse(job['running'])
        failed = r'rebuilding ed: `just align core` failed \(exit 1\):\nbuild: boom'
        self.assertRegex(job['error'], failed)
        shown = self.quiet(call)
        self.assertRegex(shown['job']['error'], failed)
        self.assertEqual(shown['stale']['ed']['pending'], 1)
        status, refused = call('POST', '/api/skip', {'path': 'a/m/X9.mp3'})
        self.assertEqual(status, 409)
        self.assertRegex(refused['error'], "a/m/X9.mp3 is ed's, read-only until its build is "
                                           "current: .*; use Rebuild mods")
        self.assertEqual(call('POST', f"/api/jobs/{job['id']}/cancel")[0], 409)
        self.assertEqual(self.parts('ed'), before)

    def test_writes_during_a_rebuild_land_and_leave_the_layer_stale_with_no_second_pass(
            self) -> None:
        # plan/261106-1010/PO3, PO5, PO6: the owner keeps promoting core
        # lines while the rebuild runs.
        entered, go = threading.Event(), threading.Event()
        self.addCleanup(go.set)
        builds = Builds(self.tree)

        def hold(command: list[str], env: dict[str, str], cwd: Path) -> tuple[int, str]:
            if command[:2] == ['just', 'align']:
                entered.set()
                go.wait(10)
            return builds(command, env, cwd)
        state, call = self.serving(hold)
        self.publish(call)
        job_id = call('POST', '/api/rebuild')[1]['job_id']
        self.assertTrue(entered.wait(10))
        self.assertEqual(call('POST', '/api/rebuild')[1]['job_id'], job_id)  # joins it
        status, marked = call('POST', '/api/skip', {'path': 'a/m/X7.mp3'})
        self.assertEqual((status, marked['layer'], marked['skipped']), (200, 'core', True))
        self.publish(call)
        status, refused = call('POST', '/api/skip', {'path': 'a/m/X9.mp3'})
        self.assertEqual(status, 409)
        self.assertIn('rebuilding', refused['error'])
        go.set()
        job = self.finished(call, job_id)
        shown = self.quiet(call)
        self.assertEqual((job['error'], job['superseded']), (None, True))
        self.assertEqual(len(self.rebuild_jobs(state)), 1)
        self.assertIn('0002_kept.json changed', shown['read_only']['ed'])
        self.assertEqual(shown['stale']['ed']['pending'], 2)  # the skip mark publishes no clip

    def test_a_pass_staled_with_no_write_behind_it_is_reported_and_not_retried(self) -> None:
        # Something outside voice-ui changes core under the build
        # (plan/261106-1010/D7 covers only voice-ui's writes).
        state, call = self.published(Builds(self.tree, during=self.publish_core))
        job = self.finished(call, call('POST', '/api/rebuild')[1]['job_id'])
        self.assertIn('ed went stale again', job['error'])
        self.assertFalse(job['superseded'])
        self.assertEqual(len(self.rebuild_jobs(state)), 1)
        self.assertEqual(self.quiet(call)['read_only'].keys(), {'ed'})

    def test_requests_answer_while_the_catalog_reloads(self) -> None:
        # The owner's freeze (2026-11-05): a reload after each rebuild held
        # the catalog lock for seconds, so Use, the card and the audio all
        # waited on it. They now read the catalog they have.
        entered, go = threading.Event(), threading.Event()
        self.addCleanup(go.set)
        state, call = self.serving(Builds(self.tree))
        real = server.State.load_layers

        def slow(this: server.State, *args: Any) -> server.catalog.Catalog:
            if threading.current_thread() is this._worker:
                entered.set()
                go.wait(20)
            return real(this, *args)
        self.enterContext(mock.patch.object(server.State, 'load_layers', slow))
        self.publish(call)
        call('POST', '/api/rebuild')
        self.assertTrue(entered.wait(10))
        # `call` gives up after 10 s, the guard: each answers at once.
        self.assertEqual(call('GET', '/audio/en/a/m/X1.mp3')[0], 200)
        self.assertEqual(call('GET', '/api/file?path=a/m/X1.mp3')[0], 200)
        self.assertEqual(call('GET', '/api/rebuild')[0], 200)
        self.assertEqual(call('POST', '/api/skip', {'path': 'a/m/X7.mp3'})[0], 200)
        go.set()
        self.assertEqual(self.quiet(call)['read_only'], {})

    def test_the_rebuild_event_stream_pushes_each_change_and_ends_with_the_page(self) -> None:
        # plan/261106-1010/PO4 by the stream: the staled layer and its
        # count, then the click's steps.
        rebuilding, go = threading.Event(), threading.Event()
        self.addCleanup(go.set)
        builds = Builds(self.tree)

        def hold(command: list[str], env: dict[str, str], cwd: Path) -> tuple[int, str]:
            if 'tools.mods.generate' in command:
                rebuilding.set()
                go.wait(10)
            return builds(command, env, cwd)
        state, call = self.serving(hold)
        # Meant to fire: an idle stream's keep-alive, and how soon it sees
        # the page close.
        self.enterContext(mock.patch.object(server, 'STREAM_KEEPALIVE', 0.05))
        stream = HTTPConnection('127.0.0.1', self.port, timeout=10)
        self.addCleanup(stream.close)
        stream.request('GET', '/api/rebuild/events')
        response = stream.getresponse()
        self.assertEqual((response.status, response.getheader('content-type')),
                         (200, 'text/event-stream; charset=utf-8'))

        def event() -> Record:
            """The next event's data, past any keep-alive comment."""
            data = ''
            while True:
                line = response.readline().decode('utf-8')
                if not line:
                    raise EOFError('the stream ended')
                if line.startswith('data: '):
                    data = line[len('data: '):]
                elif line == '\n' and data:
                    return cast(Record, json.loads(data))

        self.assertEqual(event(), {'read_only': {}, 'stale': {}, 'job': None, 'checking': False})
        self.publish(call)
        shown = event()
        while not shown['stale']:
            shown = event()
        self.assertEqual(shown['stale']['ed']['pending'], 1)
        call('POST', '/api/rebuild')
        self.assertTrue(rebuilding.wait(10))
        while (shown['job'] or {}).get('progress', {}).get('ed', {}).get('step') != 'generating':
            shown = event()
        self.assertEqual(shown['job']['progress']['ed'], {'done': 2, 'total': 4,
                                                          'step': 'generating'})
        go.set()
        while shown['checking'] or shown['job']['running']:
            shown = event()
        self.assertEqual((shown['job']['rebuilt'], shown['job']['error'], shown['stale']),
                         (['ed'], None, {}))
        line = ''
        while not line.startswith(':'):  # idle now: a keep-alive comes
            line = response.readline().decode('utf-8')
        self.assertEqual(line, ': keep-alive\n')
        self.assertEqual(state.streams, 1)
        response.close()  # the page goes away
        stream.close()
        deadline = time.monotonic() + 10
        while state.streams:
            if time.monotonic() > deadline:
                raise TimeoutError('the stream outlived its page')
            time.sleep(0.02)

    def test_a_pass_that_rebuilds_a_layer_then_fails_reloads_the_catalog(self) -> None:
        # ed rebuilds, then a later layer's step fails, so `rebuild` raises
        # with no list of what it rebuilt. ed's lines must still be read
        # again.
        state, call = self.serving(Builds(self.tree))
        real = rebuild.rebuild

        def then_fail(*args: Any, **kwargs: Any) -> list[str]:
            real(*args, **kwargs)
            raise rebuild.RebuildError('rebuilding other: `just align other` failed', ['other'])
        self.enterContext(mock.patch.object(rebuild, 'rebuild', then_fail))
        self.publish(call)
        before = state.catalog()
        call('POST', '/api/rebuild')
        shown = self.quiet(call)
        self.assertIn('`just align other` failed', shown['job']['error'])
        self.assertEqual(shown['read_only'], {})
        self.assertIsNot(state.catalog(), before)

    def test_clone_with_a_layer_is_refused(self) -> None:
        err = io.StringIO()
        with mock.patch.object(server, 'State') as made, contextlib.redirect_stderr(err):
            code = baseline.main(['clone', 'a/m', '--layer', 'ed'])
        self.assertEqual(code, 1)
        self.assertIn("characters are core's", err.getvalue())
        made.assert_not_called()

    def test_the_build_moves_a_twin_onto_the_layers_own_clip(self) -> None:
        # Core splits k1 by player sex on X1; the mod moves k1 to another
        # voice's X9, a path only it plays (plan/261103-1304/D1 keeps a move
        # within one voice). Its twin follows to X9F once the layer holds it.
        core = fx.core()
        core['04_Dialogue/0002_kept.json'] = [
            fx.topic('kept'),
            fx.info('k1', '', 'Uno.', 'k1F', sound_path=CLIP, filters=[fx.pc_sex(0)]),
            fx.info('k1F', 'k1', 'Una.', 'k2', sound_path=CLIP, filters=[fx.pc_sex(1)]),
            fx.info('k2', 'k1F', 'Dos.')]
        moved = 'Vo\\b\\m\\X9.mp3'
        records = fx.source()[:8] + [fx.info('k1', '', 'Kept one.', 'k2', sound_path=moved)]
        self.make(records, core)
        english = fx.english()
        english[-2]['sound_path'] = CLIP
        write(self.tree.english(fx.MASTER), json.dumps(english))

        def twin() -> str:
            return next(str(r.get('sound_path')) for r in self.run_build().records
                        if r.get('id') == 'k1F')
        self.assertEqual(twin(), moved)
        write(self.tree.place('ed', 'audio') / 'b/m/X9F.mp3', 'mp3')
        self.assertEqual(twin(), 'Vo\\b\\m\\X9F.mp3')

        # Deleting that clip leaves the twin to the next build, which puts
        # it back on its male line's path.
        self.record_build()
        self.provenance({'b/m/X9F.mp3': self.clip('Una.')})
        clips_store = store.Store(self.tree.tmp('ed'), self.tree.place('ed', 'characters'),
                                  self.tree.place('ed', 'voice-provenance'))
        found = clips.voiced_lines(lines.record_files(self.tree, 'ed'))
        done = clips.drop('b/m/X9F.mp3', found, self.tree.place('ed', 'audio'), clips_store)
        self.assertEqual([line.id for line in done.rebuilt], ['k1F'])
        self.assertFalse((self.tree.place('ed', 'audio') / 'b/m/X9F.mp3').exists())
        self.assertEqual(twin(), moved)
