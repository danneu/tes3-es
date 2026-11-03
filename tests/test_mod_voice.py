"""Plan D4 of docs/plans/20261023-pfp-replacement-layer.md: a mod's line on
a Spanish clip of core's keeps the clip's text; and a female twin's
format-only change is cleared by its male line's review."""
from __future__ import annotations

import collections
import json
import tempfile
import unittest
from pathlib import Path
from typing import Any

import mod_fixture as fx
from fixture_layers import write
from tools import layout
from tools.checks import check_esm_reverts
from tools.mods import generate, store as mod_store, strings as mod_strings
from tools.mods.renames import Maps, clip_key

Record = dict[str, Any]
CLIP = 'Vo\\a\\m\\X1.mp3'


class Fixture(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def make(self, records: list[Record], core: dict[str, list[Record]],
             store: list[Record] | None = None, clips: tuple[str, ...] = ('a/m/X1.mp3',)
             ) -> layout.Tree:
        tree = fx.make(self.root, records=records, core_files=core, store=store, draft=True)
        override = layout.override(tree)
        override.__enter__()
        self.addCleanup(override.__exit__, None, None, None)
        for clip in clips:
            path = tree.place('core', 'audio') / clip
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b'mp3')
        self.tree = tree
        return tree

    def run_build(self) -> generate.Generated:
        return generate.Generator(self.tree, 'ed').run()

    @staticmethod
    def strings(made: generate.Generated, topic: str = 'kept') -> dict[str, tuple[str, str]]:
        return {s.where.id: (s.status, s.spanish) for s in made.strings
                if s.where.type == 'DialogueInfo' and s.where.topic == topic}


class VoiceTests(Fixture):
    @staticmethod
    def core(second: str = 'Uno.') -> dict[str, list[Record]]:
        """Core's k1 says its Spanish clip; with `second`, k2 shares it."""
        core = fx.core()
        core['04_Dialogue/0002_kept.json'] = [
            fx.topic('kept'), fx.info('k1', '', 'Uno.', 'k2', sound_path=CLIP),
            fx.info('k2', 'k1', 'Dos.', sound_path=CLIP if second != 'Uno.' else '')]
        if second != 'Uno.':
            core['04_Dialogue/0002_kept.json'][2]['text'] = second
        return core

    @staticmethod
    def source(k1: str = 'Kept one, fixed.', new: str | None = None) -> list[Record]:
        records = fx.source()
        out = records[:8] + [fx.info('k1', '', k1, 'k2', sound_path=CLIP)] + records[8:]
        if new is not None:
            out.append(fx.info('n1', 'k2', new, sound_path='vo/a/m/x1.MP3'))
        return out

    def test_the_clip_key_folds_the_path(self) -> None:
        self.assertEqual(clip_key('Vo\\A\\m\\X1.mp3'), 'a/m/x1.mp3')
        self.assertEqual(clip_key('vo/a/m/x1.mp3'), 'a/m/x1.mp3')

    def test_a_changed_or_new_line_on_a_spanish_clip_keeps_the_clip_text(self) -> None:
        self.make(self.source(new='Something new.'), self.core())
        self.assertEqual(Maps(self.tree, 'ed').spanish_clip(CLIP), 'a/m/x1.mp3')
        made = self.run_build()
        found = self.strings(made)
        self.assertEqual(found['k1'], (generate.VOICED, 'Uno.'))
        self.assertEqual(found['n1'], (generate.VOICED, 'Uno.'))
        lines = {r.get('id'): r for r in made.records}
        self.assertEqual((lines['k1']['text'], lines['n1']['text']), ('Uno.', 'Uno.'))
        self.assertNotIn('DialogueInfo:kept:k1', {r.record for r in made.refused})

    def test_an_unchanged_line_on_a_clip_takes_core_as_ever(self) -> None:
        self.make(self.source(k1='Kept one.'), self.core())
        self.assertEqual(self.strings(self.run_build())['k1'], (generate.CORE, 'Uno.'))

    def test_a_line_on_no_spanish_clip_still_needs_our_text(self) -> None:
        self.make(self.source(), self.core(), clips=())
        self.assertEqual(self.strings(self.run_build())['k1'][0], generate.CHANGED_STRING)

    def test_a_line_core_says_the_mods_words_for_takes_core(self) -> None:
        # Core's said row gives k1 the mod's fixed transcript, so core's
        # Spanish translates the mod's English and the layer needs none.
        self.make(self.source(), self.core(), clips=())
        write(self.tree.place('core', 'said'), 'topic\tid\tenglish\tsource\tnote\n'
              'kept\tk1\tKept one, fixed.\tpfp\t\n')
        self.assertEqual(self.strings(self.run_build())['k1'], (generate.CORE, 'Uno.'))

    def test_a_line_the_mod_left_as_the_master_takes_core_whatever_core_says(self) -> None:
        # The owner heard k1's recording (an `ear` row) and the mod kept the
        # master's text: it is core's line unchanged, so core's Spanish holds.
        self.make(self.source(k1='Kept one.'), self.core(), clips=())
        write(self.tree.place('core', 'said'), 'topic\tid\tenglish\tsource\tnote\n'
              'kept\tk1\tSomething else.\tear\t\n')
        self.assertEqual(self.strings(self.run_build())['k1'], (generate.CORE, 'Uno.'))

    def test_owners_that_disagree_refuse_a_new_line(self) -> None:
        self.make(self.source(new='Something new.'), self.core(second='Dos.'))
        made = self.run_build()
        self.assertEqual(self.strings(made)['n1'][0], generate.VOICE_OWNERS)
        self.assertIn(('DialogueInfo:kept:n1', generate.VOICE_OWNERS),
                      {(r.record, r.reason) for r in made.refused})

    def test_our_own_text_for_a_voiced_line_is_a_problem(self) -> None:
        records = self.source()
        self.make(records, self.core(), store=[fx.header_own(records), fx.own(
            'DialogueInfo', 'k1', {'text': 'Kept one, fixed.'}, text='Uno, arreglado.',
            _topic='kept')])
        made = self.run_build()
        self.assertEqual(self.strings(made)['k1'], (generate.VOICED, 'Uno.'))
        self.assertEqual(len(made.problems), 1)
        self.assertIn("keeps the clip's text (plan D4)", made.problems[0])
        self.assertIn("'Uno, arreglado.'", made.problems[0])

    def test_our_own_text_that_says_the_clip_is_no_problem(self) -> None:
        # An entry written before the line was voiced, with the clip's words,
        # agrees with plan D4; refusing it broke the build after each take.
        records = self.source()
        self.make(records, self.core(), store=[fx.header_own(records), fx.own(
            'DialogueInfo', 'k1', {'text': 'Kept one, fixed.'}, text='Uno.', _topic='kept')])
        made = self.run_build()
        self.assertEqual(self.strings(made)['k1'], (generate.VOICED, 'Uno.'))
        self.assertEqual(made.problems, [])

    def test_a_line_kept_whole_on_a_spanish_clip_keeps_the_clip_text(self) -> None:
        # PfP's Hello 2417221022352131888, which the layer keeps whole
        # (DEV-PFP-3), moves onto a clip the owner has voiced; refusing it
        # for want of our own Spanish broke the build after the take.
        class NoStore:
            @staticmethod
            def field(key: Any, name: str) -> None:
                return None

        texts = generate.Texts(NoStore(), None)  # type: ignore[arg-type]
        at = generate.Where('DialogueInfo:kept:k1', ('DialogueInfo', 'kept', 'k1'),
                            'DialogueInfo', 'k1', 'kept', 'Voice', unsplit='DEV-X-1')
        self.assertEqual(texts.spanish(at, 'text', 'Kept one, fixed.', None,
                                       voice=lambda: 'Uno.'), 'Uno.')
        self.assertEqual(texts.strings[-1].status, generate.VOICED)
        with self.assertRaises(generate.MapError) as raised:
            texts.spanish(at, 'text', 'Kept one, fixed.', None)
        self.assertEqual(raised.exception.reason, generate.UNSPLIT_STRING)

    def test_the_strings_list_names_the_voiced_lines(self) -> None:
        self.make(self.source(), self.core())
        listed = mod_strings.selected(self.tree, 'ed', mod_strings.Selection(
            frozenset(), frozenset(), frozenset({'voiced'})))
        self.assertEqual([(s.where.id, s.english) for s in listed], [('k1', 'Kept one, fixed.')])


class MovedTwinTests(Fixture):
    @staticmethod
    def core() -> dict[str, list[Record]]:
        """Core's k1 and k2 each split by player sex, every half on its own
        Spanish clip: X1, X1F, X2, X2F."""
        core = fx.core()
        core['04_Dialogue/0002_kept.json'] = [
            fx.topic('kept'),
            fx.info('k1', '', 'Uno.', 'k1F', sound_path=CLIP, filters=[fx.pc_sex(0)]),
            fx.info('k1F', 'k1', 'Una.', 'k2', sound_path='Vo\\a\\m\\X1F.mp3',
                    filters=[fx.pc_sex(1)]),
            fx.info('k2', 'k1F', 'Dos.', 'k2F', sound_path='Vo\\a\\m\\X2.mp3',
                    filters=[fx.pc_sex(0)]),
            fx.info('k2F', 'k2', 'Dos, ella.', sound_path='Vo\\a\\m\\X2F.mp3',
                    filters=[fx.pc_sex(1)])]
        return core

    def test_a_twin_follows_its_line_onto_another_recording(self) -> None:
        # PfP moves the male Breton Hello 306018952344118575 from Hlo_BM050
        # to Hlo_BM049, which says the same (kept since by own_clip, as its
        # words stay). A twin on its own clip follows its line to the new
        # path plus F and, where the English changes, says what it says.
        records = fx.source()
        records[8].update(sound_path=CLIP, text='Kept two, fixed.')
        clips = ('a/m/X1.mp3', 'a/m/X1F.mp3', 'a/m/X2.mp3', 'a/m/X2F.mp3')
        self.make(records, self.core(), clips=clips)
        made = self.run_build()
        lines = {r.get('id'): r for r in made.records}
        self.assertEqual(lines['k2F']['sound_path'], 'Vo\\a\\m\\X1F.mp3')
        self.assertEqual((lines['k2']['text'], lines['k2F']['text']), ('Uno.', 'Una.'))
        self.assertEqual([r.reason for r in made.refused], [])

    def test_a_twin_with_no_clip_on_the_new_recording_is_refused(self) -> None:
        records = fx.source()
        records[8]['sound_path'] = CLIP
        self.make(records, self.core(), clips=('a/m/X1.mp3', 'a/m/X2.mp3', 'a/m/X2F.mp3'))
        self.assertIn(generate.SPLIT_SOUND, [r.reason for r in self.run_build().refused])


class OwnClipTests(Fixture):
    """plan/261103-1304/D1: a line the mod moves onto another recording of
    one voice, keeping its words, keeps its own clip."""
    X2 = 'Vo\\a\\m\\X2.mp3'

    def make_swap(self, k1: str = 'Kept one.', k1_path: str = X2) -> generate.Generated:
        # The master's k1 and k2 play X1 and X2; the mod swaps them, as PfP
        # swaps Hlo_KF101 and Hlo_KF102 because vanilla's English is crossed.
        core = fx.core()
        core['04_Dialogue/0002_kept.json'] = [
            fx.topic('kept'), fx.info('k1', '', 'Uno.', 'k2', sound_path=CLIP),
            fx.info('k2', 'k1', 'Dos.', sound_path=self.X2)]
        records = fx.source()[:8] + [
            fx.info('k1', '', k1, 'k2', sound_path=k1_path),
            fx.info('k2', 'k1', 'Kept two.', sound_path=CLIP)]
        self.make(records, core, clips=('a/m/X1.mp3', 'a/m/X2.mp3'))
        english = fx.english()
        english[-2]['sound_path'], english[-1]['sound_path'] = CLIP, self.X2
        write(self.tree.english(fx.MASTER), json.dumps(english))
        return self.run_build()

    @staticmethod
    def played(made: generate.Generated) -> dict[str, tuple[str, str]]:
        return {str(r.get('id')): (str(r.get('sound_path')), str(r.get('text')))
                for r in made.records if r.get('type') == 'DialogueInfo'
                and str(r.get('id')) in ('k1', 'k2')}

    def test_a_swap_that_keeps_the_words_keeps_each_line_on_its_own_clip(self) -> None:
        made = self.make_swap()
        self.assertEqual(self.played(made), {'k1': (CLIP, 'Uno.'), 'k2': (self.X2, 'Dos.')})
        write(generate.built_json(self.tree, 'ed'), json.dumps(made.records, ensure_ascii=False))
        write(generate.refusal_report(self.tree, 'ed'),
              generate.report_text(fx.MOD, len(made.records), made.refused, made.problems))
        tally: collections.Counter[str] = collections.Counter()
        self.assertEqual(check_esm_reverts.mod_findings('ed', tally), [])
        self.assertEqual(tally['own-clip'], 2)
        # With no entry behind it, the excuse fails.
        self.assertTrue(check_esm_reverts.undeclared('ED', tally, frozenset()))

    def test_a_move_with_new_words_takes_the_other_clip(self) -> None:
        # Plan D4: the line says what the clip it moved onto says.
        self.assertEqual(self.played(self.make_swap(k1='Kept two.'))['k1'], (self.X2, 'Dos.'))

    def test_a_move_to_another_voice_keeps_the_mods_path(self) -> None:
        # A speaker fix: the line belongs in the other voice.
        other = 'Vo\\b\\m\\X1.mp3'
        self.assertEqual(self.played(self.make_swap(k1_path=other))['k1'][0], other)

    def test_a_voice_is_its_folder_and_file_stem(self) -> None:
        self.assertEqual(generate.voice_of('vo\\k\\f\\Hlo_KF101.mp3'), ('vo/k/f', 'hlo_kf'))
        self.assertEqual(generate.voice_of('Vo\\i\\m\\Hlo_IM000d.mp3'), ('vo/i/m', 'hlo_im'))
        self.assertNotEqual(generate.voice_of('vo/v/cratk_vhm001.mp3'),
                            generate.voice_of('vo/v/cratk_vdm001.mp3'))


class TwinReviewTests(Fixture):
    def test_a_twin_takes_core_once_its_male_lines_format_change_is_reviewed(self) -> None:
        core = fx.core()
        core['04_Dialogue/0002_kept.json'] = [
            fx.topic('kept'), fx.info('k1', '', 'Uno.', 'k2'),
            fx.info('k2', 'k1', 'Dos.', 'k2F', filters=[fx.pc_sex(0)]),
            fx.info('k2F', 'k2', 'Dos, ella.', filters=[fx.pc_sex(1)])]
        records = fx.source()
        records[8]['text'] = 'Kept  two'
        self.make(records, core, clips=())
        found = self.strings(self.run_build())
        self.assertEqual((found['k2'][0], found['k2F'][0]),
                         (generate.FORMAT_ONLY, generate.FORMAT_ONLY))
        write(self.tree.place('ed', 'format-reviewed'),
              '# record\tfield\tenglish\tnote\n'
              f'DialogueInfo:kept:k2\ttext\t{mod_store.fingerprint("Kept  two")}\tspacing\n')
        made = self.run_build()
        self.assertEqual(self.strings(made)['k2'], (generate.REVIEWED, 'Dos.'))
        self.assertEqual(self.strings(made)['k2F'], (generate.REVIEWED, 'Dos, ella.'))
        self.assertEqual(made.problems, [])


if __name__ == '__main__':
    unittest.main()
