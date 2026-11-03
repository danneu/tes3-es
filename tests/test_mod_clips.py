"""plan/261103-1304/D3, D4, I3, I4: a mod layer owns the sound paths only
its lines play, and voice-text holds its clips to its built lines."""
from __future__ import annotations

import contextlib
import io
import json
import os
from typing import Any

import mod_fixture as fx
from fixture_layers import write
from test_mod_voice import CLIP, Fixture
from tools.checks import voice_text
from tools.mods import generate
from tools.voice import lines

Record = dict[str, Any]
NEW = 'Vo\\a\\m\\X9.mp3'
SAID = 'Vo\\a\\m\\X8.mp3'


class ModClipTests(Fixture):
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

