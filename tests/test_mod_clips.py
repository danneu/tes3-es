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
from test_mod_voice import CLIP, Fixture
from tools.build import outputs
from tools.checks import voice_text
from tools.layout import Tree
from tools.mods import generate, renames
from tools.repo import ROOT
from tools.voice import baseline, clips, lines, rebuild
from tools.voice.ui import server, store

Record = dict[str, Any]
NEW = 'Vo\\a\\m\\X9.mp3'
SAID = 'Vo\\a\\m\\X8.mp3'


class ModLayer(Fixture):
    """The fixture: a mod layer whose lines play paths core's do not."""
    def setUp(self) -> None:
        super().setUp()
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
        made = self.run_build()
        write(generate.built_json(self.tree, 'ed'), json.dumps(made.records, ensure_ascii=False))
        write(generate.placed_json(self.tree, 'ed'), json.dumps(made.placed, ensure_ascii=False))
        self.built = made.records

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
        """Make the layer stale by a core edit after its last build, both
        in the past, so a rebuild now makes it current."""
        built = generate.built_json(self.tree, 'ed')
        old = built.stat().st_mtime - 100
        os.utime(built, (old, old))
        os.utime(self.core_file(), (old + 50, old + 50))

    def core_file(self) -> Path:
        return self.tree.plugin_dirs('core')[0] / '04_Dialogue/0002_kept.json'

    def publish_core(self) -> None:
        """A core edit now, as a twin's move to its own path."""
        stamp = outputs.clock_ns(self.tree.tmp('ed'))
        os.utime(self.core_file(), ns=(stamp, stamp))


class Builds:
    """A stand-in for the rebuild's steps (tools/voice/rebuild.py#Runner):
    it records each command and its environment and runs the mod's
    generation in-process; the parent's steps do nothing. A step whose
    command contains `fail` fails, and `during` runs in the parent's
    alignment, as a publish landing mid-rebuild."""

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
        if 'tools.mods.generate' not in command:
            return 0, ''
        out = io.StringIO()
        with mock.patch.dict(os.environ, {**env, 'TES3CONV': 'cp'}, clear=True), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = generate.build(self.tree, command[-1])
        return code, out.getvalue()

    def commands(self) -> list[str]:
        return [' '.join(command) for command, _env in self.calls]


class ModClipTests(ModLayer):
    def test_a_mod_owns_the_paths_only_its_lines_play(self) -> None:
        self.assertEqual(lines.owned(self.tree, 'ed'), {'a/m/x9', 'a/m/x8'})
        self.assertIsNone(lines.owned(self.tree, 'core'))

    def test_a_stale_build_is_refused(self) -> None:
        later = generate.built_json(self.tree, 'ed').stat().st_mtime + 10
        os.utime(self.tree.plugin_dirs('core')[0] / '04_Dialogue/0002_kept.json', (later, later))
        with self.assertRaises(lines.StaleBuild):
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
        later = generate.built_json(self.tree, 'ed').stat().st_mtime + 10
        clip = self.tree.place('core', 'audio') / 'a/m/X1.mp3'
        os.utime(clip, (later, later))
        with self.assertRaises(lines.StaleBuild):
            lines.record_files(self.tree, 'ed')


class ModBuildTests(ModLayer):
    """plan/261104-1610/PO2: a failed or interrupted mod build keeps the
    last complete records and plugin, and the layer stays stale."""

    def setUp(self) -> None:
        super().setUp()
        self.json = generate.built_json(self.tree, 'ed')
        self.plugin = self.tree.out('ed') / fx.MOD
        write(self.plugin, 'old plugin')
        # A core clip published after the last build: the layer is stale.
        old = self.json.stat().st_mtime - 100
        os.utime(self.json, (old, old))
        clip = self.tree.place('core', 'audio') / 'a/m/X1.mp3'
        os.utime(clip, (old + 50, old + 50))
        self.old_json = self.json.read_bytes()

    def run_generate(self, converter: str, started: int | None = None) -> tuple[int, str]:
        """Run the mod's generation alone, or as the last step of a chain
        that began at `started` (plan/261104-1610/D4)."""
        err = io.StringIO()
        env = {'TES3CONV': converter}
        if started is not None:
            env[outputs.STARTED] = str(started)
        with mock.patch.dict(os.environ, env), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            if started is None:
                os.environ.pop(outputs.STARTED, None)
            code = generate.build(self.tree, 'ed')
        return code, err.getvalue()

    def now(self) -> int:
        return outputs.clock_ns(self.tree.tmp('ed'))

    def touch_core(self, ns: int | None = None) -> None:
        """A core clip published at `ns`, or now."""
        clip = self.tree.place('core', 'audio') / 'a/m/X1.mp3'
        stamp = self.now() if ns is None else ns
        os.utime(clip, ns=(stamp, stamp))

    def test_a_failed_conversion_keeps_the_old_records_and_plugin(self) -> None:
        code, err = self.run_generate('false')
        self.assertEqual(code, 1)
        self.assertIn('the previous plugin is kept', err)
        self.assertEqual(self.json.read_bytes(), self.old_json)
        self.assertEqual(self.plugin.read_text(), 'old plugin')
        self.assertEqual(sorted(p.name for p in self.json.parent.iterdir()
                                if p.name.startswith('tmp')), [])
        with self.assertRaises(lines.StaleBuild):
            lines.fresh(self.tree, 'ed')

    def test_an_interruption_before_the_records_move_leaves_the_layer_stale(self) -> None:
        real = os.replace

        def interrupt(src: Any, dst: Any) -> None:
            if str(dst) == str(self.json):
                raise KeyboardInterrupt
            real(src, dst)
        with mock.patch('os.replace', side_effect=interrupt), \
                self.assertRaises(KeyboardInterrupt):
            self.run_generate('cp')
        # The plugin is the new one, whole; the records are the old ones.
        self.assertNotEqual(self.plugin.read_text(), 'old plugin')
        json.loads(self.plugin.read_text())
        self.assertEqual(self.json.read_bytes(), self.old_json)
        with self.assertRaises(lines.StaleBuild):
            lines.fresh(self.tree, 'ed')

    def test_a_finished_build_replaces_both_and_is_fresh(self) -> None:
        self.assertEqual(self.run_generate('cp')[0], 0)
        self.assertEqual(self.plugin.read_text(), self.json.read_text())
        self.assertEqual(lines.fresh(self.tree, 'ed'), self.json)

    def test_a_chain_with_no_change_after_its_start_is_fresh_and_stamped_with_it(self) -> None:
        # plan/261104-1610/D4: the records carry the chain's start, not
        # their write time.
        started = self.now()
        self.assertEqual(self.run_generate('cp', started)[0], 0)
        self.assertEqual(self.json.stat().st_mtime_ns, started)
        self.assertEqual(lines.fresh(self.tree, 'ed'), self.json)

    def test_a_core_change_after_the_chain_began_leaves_the_layer_stale(self) -> None:
        # plan/261104-1610/PO1: a publish while the parent aligned or built,
        # before the mod's generation started.
        started = self.now()
        self.touch_core()
        self.assertEqual(self.run_generate('cp', started)[0], 0)
        with self.assertRaises(lines.StaleBuild):
            lines.fresh(self.tree, 'ed')

    def test_a_core_change_while_generation_runs_leaves_the_layer_stale(self) -> None:
        # plan/261104-1610/PO1: a publish after the generator read its
        # inputs, before it wrote the records; no chain start is passed.
        real = generate.generate

        def then_publish(layout: Any, layer: str) -> generate.Generated:
            made = real(layout, layer)
            self.touch_core()
            return made
        with mock.patch.object(generate, 'generate', side_effect=then_publish):
            self.assertEqual(self.run_generate('cp')[0], 0)
        with self.assertRaises(lines.StaleBuild):
            lines.fresh(self.tree, 'ed')

    def test_a_core_change_stamped_at_the_start_counts_as_after_it(self) -> None:
        # The clock cannot order the two, so the layer is stale (lines.fresh).
        started = self.now()
        self.touch_core(started)
        self.assertEqual(self.run_generate('cp', started)[0], 0)
        with self.assertRaises(lines.StaleBuild):
            lines.fresh(self.tree, 'ed')

    def test_a_start_that_is_no_time_builds_nothing(self) -> None:
        with mock.patch.dict(os.environ, {outputs.STARTED: 'soon'}), \
                contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(generate.build(self.tree, 'ed'), 1)
        self.assertIn("BUILD_STARTED_NS='soon'", err.getvalue())
        self.assertEqual(self.json.read_bytes(), self.old_json)

    @unittest.skipUnless(shutil.which('just'), 'just is required for the recipe test')
    def test_the_recipe_stamps_the_records_with_the_start_before_the_parent_steps(self) -> None:
        # plan/261104-1610/PO1 for the hand-run recipe: `just build ed`
        # takes the start once, its nested `just align` and `just build` of
        # the parent inherit it, and a core publish during them leaves the
        # layer stale. A stand-in `just` on PATH plays the parent's steps.
        shutil.copy(ROOT / 'justfile', self.root / 'justfile')
        (self.root / '.git').mkdir()
        shutil.copytree(ROOT / 'tools', self.root / 'tools', ignore=lambda folder, names: [
            name for name in names if name in ('__pycache__', 'node_modules')
            or not (name.endswith('.py') or (Path(folder) / name).is_dir())])
        bin_dir = self.root / 'bin'
        steps = self.root / 'steps.log'
        write(bin_dir / 'just', '#!/bin/sh\n'
              'echo "$1 $2 $BUILD_STARTED_NS" >> "$STEPS"\n'
              '[ -z "$PUBLISH" ] || touch "$PUBLISH"\n').chmod(0o755)
        clip = self.tree.place('core', 'audio') / 'a/m/X1.mp3'
        env = {**os.environ, 'PATH': f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
               'TES3CONV': 'cp', 'MW_DATA': str(self.root), 'STEPS': str(steps)}
        env.pop(outputs.STARTED, None)
        command = [str(shutil.which('just')), '--no-deps', 'build', 'ed']

        def run(**extra: str) -> list[str]:
            steps.write_text('')
            result = subprocess.run(command, cwd=self.root, capture_output=True, text=True,
                                    env={**env, **extra})
            self.assertEqual(result.returncode, 0, result.stderr)
            found = steps.read_text().split()
            self.assertEqual(found[0::3], ['align', 'build'])
            self.assertEqual(found[1::3], ['core', 'core'])
            self.assertEqual(found[2], found[5])
            self.assertEqual(self.json.stat().st_mtime_ns, int(found[2]))
            return found
        run(PUBLISH=str(clip))
        with self.assertRaises(lines.StaleBuild):
            lines.fresh(self.tree, 'ed')
        run(PUBLISH='')
        self.assertEqual(lines.fresh(self.tree, 'ed'), self.json)
        # A caller that began the chain itself keeps its own start.
        self.assertEqual(run(PUBLISH='', BUILD_STARTED_NS='123')[2], '123')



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

    def test_a_mod_parent_is_refused_before_any_step(self) -> None:
        # plan/261104-1610/OOS5: the refusal of tools/mods/renames.py#Maps.
        self.age()
        builds = Builds(self.tree)
        refused = renames.MapError('layer ed: its parent x is a mod layer, which a mod layer '
                                   'cannot build on yet')
        with mock.patch.object(rebuild.renames, 'Maps', side_effect=refused), \
                self.assertRaisesRegex(rebuild.RebuildError, 'cannot rebuild ed: .*mod layer'):
            rebuild.rebuild(self.tree, ['ed'], run=builds)
        self.assertEqual(builds.calls, [])

    def test_two_mods_share_one_parent_build_and_one_start_and_never_install(self) -> None:
        # plan/261104-1610/D3, PO6: every step runs with no install folder
        # and the chain's start, taken once before the parent's steps.
        root = self.root / 'stub'
        stub = cast(Tree, SimpleNamespace(
            root=root, tmp=lambda name: root / 'tmp' / name,
            layer=lambda name: SimpleNamespace(id=name, parent='core')))
        calls: list[tuple[list[str], dict[str, str]]] = []

        def record(command: list[str], env: dict[str, str], _cwd: Path) -> tuple[int, str]:
            calls.append((command, env))
            return 0, ''
        outside = self.root / 'Data Files'
        with mock.patch.dict(os.environ, {'OPENMW_DATA': str(outside)}), \
                mock.patch.object(rebuild, 'stale', side_effect=[['pfp', 'ed'], []]), \
                mock.patch.object(rebuild.renames, 'Maps'):
            before = outputs.clock_ns(self.tree.tmp('ed'))
            self.assertEqual(rebuild.rebuild(stub, ['pfp', 'ed'], run=record), ['pfp', 'ed'])
        self.assertEqual([' '.join(command) for command, _env in calls], [
            'just align core', 'just build core',
            'python3 -m tools.checks.mod_source --layer pfp',
            'python3 -m tools.mods.generate build --layer pfp',
            'python3 -m tools.checks.mod_source --layer ed',
            'python3 -m tools.mods.generate build --layer ed'])
        envs = [env for _command, env in calls]
        self.assertTrue(all('OPENMW_DATA' not in env for env in envs))
        self.assertEqual(len({env[outputs.STARTED] for env in envs}), 1)
        self.assertGreaterEqual(int(envs[0][outputs.STARTED]), before)
        self.assertFalse(outside.exists())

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
    mod layer at once, the PO8 cases of the voice UI."""

    def state(self) -> server.State:
        mw_data = self.root / 'mw'
        for name in ('X1.mp3', 'X7.mp3', 'X8.mp3', 'X9.mp3'):
            write(mw_data / 'Sound/Vo/a/m' / name, '')
        if not self.tree.place('core', 'voices').exists():
            write(self.tree.place('core', 'voices'), json.dumps(
                {'groups': {'a/m': {'voice_id': 'CORE', 'voice_name': 'Argonian'}}}))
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
        self.assertEqual(sorted(baseline.bank_ratios(state, 'a/m')), [1.1, 1.3])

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
        later = generate.built_json(self.tree, 'ed').stat().st_mtime + 10
        os.utime(self.tree.plugin_dirs('core')[0] / '04_Dialogue/0002_kept.json', (later, later))

    def test_a_stale_build_lists_its_cached_lines_read_only(self) -> None:
        self.state().catalog()  # the layer's catalog cache, from a current build
        self.stale()
        state = self.state()
        entry = state.entry('a/m/X9.mp3')
        self.assertEqual((entry['layer'], entry['spanish']), ('ed', self.text_of('n1')))
        self.assertIn('run `just build ed`', state.file_json(entry, with_duration=False)['read_only'])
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
        self.assertEqual((ed.store.voice_for('a/m') or {}).get('voice_id'), 'CORE')
        self.assertEqual(ed.pronunciations.respell('Algo nuevo.'), 'Algo nuevvo.')
        write(self.tree.place('ed', 'voices'), json.dumps(
            {'groups': {'a/m': {'voice_id': 'OWN', 'voice_name': 'Argonian'}}}))
        self.assertEqual((ed.store.voice_for('a/m') or {}).get('voice_id'), 'OWN')

    def test_a_banks_sample_and_clone_go_to_core(self) -> None:
        # A bank's voice is core's, whichever layer's lines make its sample
        # (plan/261103-1304/D5, D10).
        self.stub_audio()
        self.enterContext(mock.patch.object(
            server.audio, 'concat_with_gaps', side_effect=lambda _src, out, _gap: write(out, 'mp3')))
        write(self.tree.place('core', 'voices'), json.dumps({'groups': {}}))
        state = self.state()
        state.client = mock.MagicMock()
        state.client.add_voice.return_value = {'voice_id': 'NEW', 'requires_verification': False}
        state.client.voices.return_value = []
        sample = state.build_sample('a/m', ['a/m/X9.mp3', 'a/m/X1.mp3'])
        self.assertEqual(state.bundles['ed'].store.samples('a/m'), [])
        state.create_voice('a/m', str(sample['sample']), 'Argonian')
        self.assertEqual(state.core().layer, 'core')
        self.assertEqual((state.core().store.voice_for('a/m') or {}).get('voice_id'), 'NEW')
        self.assertFalse(self.tree.place('ed', 'voices').exists())
        with self.assertRaisesRegex(ValueError, "voices are core's"):
            state.bundles['ed'].store.set_voice('a/m', {'voice_id': 'OTHER'})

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
        self.assertEqual(builds.commands()[-1], 'python3 -m tools.mods.generate build --layer ed')
        self.assertEqual(lines.fresh(self.tree, 'ed'), generate.built_json(self.tree, 'ed'))
        self.assertEqual(report.layers, {'a/m': {'core': 1, 'ed': 2}})
        self.assertIn('voice-ui: rebuilt ed', out)
        self.assertEqual(self.takes(state, 'ed'), ['a/m/X8.mp3', 'a/m/X9.mp3'])

    def assert_nothing_spent(self, state: server.State, ed: dict[str, str]) -> None:
        state.client.text_to_speech.assert_not_called()
        self.assertEqual((self.takes(state, 'core'), self.takes(state, 'ed')), ([], []))
        self.assertEqual(self.parts('ed'), ed)

    def test_a_failing_rebuild_stops_the_fill_before_spending(self) -> None:
        state = self.stale_filler(Builds(self.tree, fail='just build core'))
        before = self.parts('ed')
        with self.assertRaisesRegex(rebuild.RebuildError,
                                    r'rebuilding ed: `just build core` failed \(exit 1\):\n'
                                    r'build: boom') as caught:
            self.fill(state)
        self.assertEqual(caught.exception.layers, ['ed'])
        self.assert_nothing_spent(state, before)

    def test_a_publish_during_the_rebuild_stops_the_fill_before_spending(self) -> None:
        state = self.stale_filler(Builds(self.tree, during=self.publish_core))
        before = self.parts('ed')
        with self.assertRaisesRegex(rebuild.StillStale, 'ed went stale again'):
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
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        self.addCleanup(httpd.server_close)
        self.addCleanup(httpd.shutdown)
        port = httpd.server_address[1]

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
        state.catalog()
        self.age()
        state.catalog(reload=True)
        self.enterContext(mock.patch.object(rebuild, 'run_step', run))
        return state, self.serve(state)

    def test_rebuild_mods_makes_a_stale_layers_lines_writable_with_no_restart(self) -> None:
        # plan/261104-1610/PO4: refused once stale, accepted after the
        # action, in one running server.
        builds = Builds(self.tree)
        _state, call = self.published(builds)
        status, refused = call('POST', '/api/skip', {'path': 'a/m/X9.mp3'})
        self.assertEqual(status, 409)
        self.assertIn('run `just build ed`, or use Rebuild mods', refused['error'])
        self.assertEqual(call('GET', '/api/rebuild')[1]['read_only'].keys(), {'ed'})
        status, started = call('POST', '/api/rebuild')
        self.assertEqual(status, 200)
        job = self.finished(call, started['job_id'])
        self.assertEqual((job['running'], job['error'], job['layers'], job['rebuilt']),
                         (False, None, ['ed'], ['ed']))
        self.assertEqual(builds.commands()[-1], 'python3 -m tools.mods.generate build --layer ed')
        self.assertEqual(call('GET', '/api/rebuild')[1]['read_only'], {})
        status, marked = call('POST', '/api/skip', {'path': 'a/m/X9.mp3'})
        self.assertEqual((status, marked['skipped'], marked['read_only']), (200, True, None))
        self.assertTrue(self.tree.place('ed', 'voice-provenance').is_file())

    def test_a_failed_rebuild_shows_its_error_and_keeps_the_lines_read_only(self) -> None:
        # plan/261104-1610/PO4: the job carries the build's error.
        _state, call = self.published(Builds(self.tree, fail='just build core'))
        before = self.parts('ed')
        job = self.finished(call, call('POST', '/api/rebuild')[1]['job_id'])
        self.assertFalse(job['running'])
        self.assertRegex(job['error'], r'rebuilding ed: `just build core` failed \(exit 1\):\n'
                                       r'build: boom')
        self.assertEqual(call('GET', '/api/rebuild')[1]['job']['error'], job['error'])
        status, refused = call('POST', '/api/skip', {'path': 'a/m/X9.mp3'})
        self.assertEqual(status, 409)
        self.assertIn('run `just build ed`', refused['error'])
        self.assertEqual(call('POST', f"/api/jobs/{job['id']}/cancel")[0], 409)
        self.assertEqual(self.parts('ed'), before)

    def test_core_lines_stay_writable_while_the_rebuild_runs(self) -> None:
        # plan/261104-1610/D2: the build runs off the request thread and
        # holds no catalog lock; a second click joins the running job.
        entered, go = threading.Event(), threading.Event()
        self.addCleanup(go.set)
        builds = Builds(self.tree)

        def hold(command: list[str], env: dict[str, str], cwd: Path) -> tuple[int, str]:
            entered.set()
            go.wait(10)
            return builds(command, env, cwd)
        _state, call = self.published(hold)
        job_id = call('POST', '/api/rebuild')[1]['job_id']
        self.assertTrue(entered.wait(10))
        status, marked = call('POST', '/api/skip', {'path': 'a/m/X7.mp3'})
        self.assertEqual((status, marked['layer'], marked['skipped']), (200, 'core', True))
        status, refused = call('POST', '/api/skip', {'path': 'a/m/X9.mp3'})
        self.assertEqual(status, 409)
        self.assertIn('read-only while it is rebuilding', refused['error'])
        self.assertEqual(call('POST', '/api/rebuild')[1]['job_id'], job_id)
        shown = call('GET', '/api/rebuild')[1]
        self.assertEqual((shown['job']['running'], list(shown['read_only'])), (True, ['ed']))
        go.set()
        self.assertIsNone(self.finished(call, job_id)['error'])
        self.assertEqual(len(builds.calls), 4)
        self.assertEqual(call('POST', '/api/skip', {'path': 'a/m/X9.mp3'})[0], 200)

    def test_clone_with_a_layer_is_refused(self) -> None:
        err = io.StringIO()
        with mock.patch.object(server, 'State') as made, contextlib.redirect_stderr(err):
            code = baseline.main(['clone', 'a/m', '--layer', 'ed'])
        self.assertEqual(code, 1)
        self.assertIn("voices are core's", err.getvalue())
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
        made = self.run_build()
        write(generate.built_json(self.tree, 'ed'), json.dumps(made.records, ensure_ascii=False))
        write(generate.placed_json(self.tree, 'ed'), json.dumps(made.placed, ensure_ascii=False))
        self.provenance({'b/m/X9F.mp3': self.clip('Una.')})
        clips_store = store.Store(self.tree.tmp('ed'), self.tree.place('ed', 'voices'),
                                  self.tree.place('ed', 'voice-provenance'))
        found = clips.voiced_lines(lines.record_files(self.tree, 'ed'))
        done = clips.drop('b/m/X9F.mp3', found, self.tree.place('ed', 'audio'), clips_store)
        self.assertEqual([line.id for line in done.rebuilt], ['k1F'])
        self.assertFalse((self.tree.place('ed', 'audio') / 'b/m/X9F.mp3').exists())
        self.assertEqual(twin(), moved)
