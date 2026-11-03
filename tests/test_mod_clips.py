"""plan/261103-1304/D3, D4, I3, I4: a mod layer owns the sound paths only
its lines play, and voice-text holds its clips to its built lines."""
from __future__ import annotations

import contextlib
import io
import json
import os
from typing import Any
from unittest import mock

import mod_fixture as fx
from fixture_layers import write
from test_mod_voice import CLIP, Fixture
from tools.checks import voice_text
from tools.mods import generate
from tools.voice import baseline, clips, lines
from tools.voice.ui import server, store

Record = dict[str, Any]
NEW = 'Vo\\a\\m\\X9.mp3'
SAID = 'Vo\\a\\m\\X8.mp3'


class ModLayer(Fixture):
    """The fixture: a mod layer whose lines play paths core's do not."""
    def setUp(self) -> None:
        super().setUp()
        self.build()

    def build(self, *extra: Record, split: bool = False) -> None:
        """Core's k1 plays X1; the mod adds n1 on X9, which no core line
        plays, and a script that says X8; `extra` are more mod lines after
        n1, each with Spanish, and `split` makes n1 a male line by player sex."""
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
        self.make(records, core, store=store)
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



class ModVoiceUiTests(ModLayer):
    """plan/261103-1304/D4, D5, D6: the voice tools on a mod layer."""

    def state(self) -> server.State:
        mw_data = self.root / 'mw'
        for name in ('X1.mp3', 'X8.mp3', 'X9.mp3'):
            write(mw_data / 'Sound/Vo/a/m' / name, '')
        write(self.tree.place('core', 'voices'), json.dumps(
            {'groups': {'a/m': {'voice_id': 'CORE', 'voice_name': 'Argonian'}}}))
        write(self.tree.place('core', 'voice-pronunciations'),
              'written\tspoken\tsource\nnuevo\tnuevvo\tcore\n')
        with mock.patch.object(server.eleven, 'api_key', return_value=None):
            return server.State(self.root, mw_data, 'ed')

    def test_the_catalog_lists_only_the_owned_paths_with_the_built_spanish(self) -> None:
        state = self.state()
        files = {entry['path']: entry['spanish'] for entry in state.catalog().files}
        self.assertEqual(files, {'a/m/X8.mp3': self.said(), 'a/m/X9.mp3': self.text_of('n1')})

    def test_a_mod_layer_speaks_with_cores_voice_and_respellings(self) -> None:
        ed = self.state().bundles['ed']
        self.assertEqual((ed.store.voice_for('a/m') or {}).get('voice_id'), 'CORE')
        self.assertEqual(ed.pronunciations.respell('Algo nuevo.'), 'Algo nuevvo.')
        write(self.tree.place('ed', 'voices'), json.dumps(
            {'groups': {'a/m': {'voice_id': 'OWN', 'voice_name': 'Argonian'}}}))
        self.assertEqual((ed.store.voice_for('a/m') or {}).get('voice_id'), 'OWN')

    def test_only_core_clones_or_changes_a_voice(self) -> None:
        state = self.state()
        state.client = mock.MagicMock()
        with self.assertRaisesRegex(baseline.BaselineError, "voices are core's"):
            baseline.clone(state, 'a/m')
        with self.assertRaisesRegex(ValueError, "voices are core's"):
            state.bundles['ed'].store.set_voice('a/m', {'voice_id': 'NEW'})
        state.client.add_voice.assert_not_called()

    def test_fill_takes_only_the_owned_lines(self) -> None:
        state = self.state()
        report = baseline.Report()
        found = baseline.unfilled(state, baseline.bank_entries(state, 'a/m'), report)
        self.assertEqual(sorted(entry['path'] for entry in found), ['a/m/X8.mp3', 'a/m/X9.mp3'])

    def test_a_stale_build_stops_the_voice_tools(self) -> None:
        later = generate.built_json(self.tree, 'ed').stat().st_mtime + 10
        os.utime(self.tree.plugin_dirs('core')[0] / '04_Dialogue/0002_kept.json', (later, later))
        with self.assertRaises(lines.StaleBuild):
            self.state().catalog()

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
