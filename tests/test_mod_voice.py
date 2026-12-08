"""Plan D4 of docs/plans/20261023-pfp-replacement-layer.md: a mod's line on
a Spanish clip of core's keeps the clip's text; a new line takes the Spanish
of core's lines on its clip with its English
(docs/plans/impl/261104-1048-pfp-clip-partners.md); and a female twin's
format-only change is cleared by its male line's review."""
from __future__ import annotations

import collections
import copy
import json
import tempfile
import unittest
from pathlib import Path
from typing import Any

import mod_fixture as fx
from fixture_layers import Declared, write
from tools import layout
from tools.checks import check_esm_reverts, player_sex_review as review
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
             store: list[Record] | None = None, clips: tuple[str, ...] = ('a/m/X1.mp3',),
             extra: list[Declared] | None = None) -> layout.Tree:
        tree = fx.make(self.root, records=records, core_files=core, store=store, draft=True,
                       extra=extra)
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

    @staticmethod
    def said_only(*subtitles: str) -> dict[str, list[Record]]:
        """Core with no line on the clip: only scripts' Says play it."""
        core = fx.core()
        core['01_Script.json'] = core['01_Script.json'] + [
            fx.script(f'sayer{n}', f'Say "{CLIP}" "{said}"') for n, said in enumerate(subtitles)]
        return core

    def test_a_clip_only_says_play_takes_their_text(self) -> None:
        # TR's Hello 135151231317999818 "Thank you." plays Flw_DM004, which
        # only core's followers' Says play, each "Gracias.".
        self.make(self.source(k1='Kept one.', new='Thank you.'), self.said_only('Gracias.',
                                                                                'Gracias.'))
        made = self.run_build()
        self.assertEqual(self.strings(made)['n1'], (generate.VOICED, 'Gracias.'))
        self.assertEqual(made.refused, [])

    def test_says_that_disagree_refuse_a_line_on_their_clip(self) -> None:
        self.make(self.source(k1='Kept one.', new='Thank you.'), self.said_only('Gracias.',
                                                                                'Ten cuidado.'))
        made = self.run_build()
        self.assertEqual(self.strings(made)['n1'][0], generate.VOICE_OWNERS)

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


class ClipPartnerTests(Fixture):
    """Plan D1(a) of docs/plans/impl/261104-1048-pfp-clip-partners.md: a new
    line on the clip of core's lines with its English takes their Spanish
    (PO1 to PO4, PO6, PO9)."""
    OTHER = 'Vo\\a\\m\\X9.mp3'

    @staticmethod
    def core(k1: str = 'Uno.', more: list[Record] | None = None) -> dict[str, list[Record]]:
        """Core's k1 says `k1` on the clip X1; `more` follow k2."""
        core = fx.core()
        core['04_Dialogue/0002_kept.json'] = [
            fx.topic('kept'), fx.info('k1', '', k1, 'k2', sound_path=CLIP),
            fx.info('k2', 'k1', 'Dos.')] + (more or [])
        return core

    @staticmethod
    def source(text: str = 'Kept one.', **extra: Any) -> list[Record]:
        """The mod adds n1, saying `text` on k1's recording."""
        return fx.source() + [fx.info('n1', 'k2', text, **dict(
            {'sound_path': 'vo/a/m/x1.MP3'}, **extra))]

    def other_topic(self, spanish: str) -> None:
        """A second topic `other` whose o1 says k1's English on its clip, in
        core's Spanish `spanish`."""
        english = fx.english() + [fx.topic('other'), fx.info('o1', '', 'Kept one.')]
        write(self.tree.english(fx.MASTER), json.dumps(english))
        write(self.tree.plugin_dirs('core')[0] / '04_Dialogue/0003_other.json', json.dumps(
            [fx.topic('other'), fx.info('o1', '', spanish, sound_path=CLIP)]))
        topics = self.tree.place('core', 'topics')
        write(topics, topics.read_text(encoding='utf-8') + f'{fx.MASTER}\tTopic\tother\tother\t\n')

    def test_a_new_line_on_a_donors_clip_takes_its_spanish(self) -> None:
        # PO1: with and without the clip published, and both ids survive.
        for clips in ((), ('a/m/X1.mp3',)):
            with self.subTest(clips=clips):
                self.make(self.source(), self.core(), clips=clips)
                made = self.run_build()
                found = [s for s in made.strings if s.where.id == 'n1']
                self.assertEqual([(s.status, s.spanish, s.donors) for s in found],
                                 [(generate.INHERITED, 'Uno.', (('kept', 'k1'),))])
                self.assertEqual(found[0].row()['donors'], [['kept', 'k1']])
                lines = {r.get('id'): r for r in made.records}
                self.assertEqual(lines['n1']['text'], 'Uno.')
                self.assertEqual(made.refused, [])
                self.assertEqual(made.problems, [])
                maps = Maps(self.tree, 'ed')
                from tools.checks import load_order
                state = generate.merge.load(maps.english_files + maps.parent_files
                                            + [load_order.plugin_file(fx.MOD, made.records)])
                self.assertEqual([line.record['id'] for line in state.order('kept')],
                                 ['k1', 'k2', 'n1'])

    def test_a_donors_new_spanish_reaches_the_line(self) -> None:
        # PO2: no layer change.
        self.make(self.source(), self.core(k1='Uno, de nuevo.'))
        self.assertEqual(self.strings(self.run_build())['n1'],
                         (generate.INHERITED, 'Uno, de nuevo.'))

    def test_donors_in_two_topics_agree_or_refuse(self) -> None:
        # PO3.
        self.make(self.source(), self.core())
        self.other_topic('Uno.')
        found = [s for s in self.run_build().strings if s.where.id == 'n1']
        self.assertEqual([(s.status, s.donors) for s in found],
                         [(generate.INHERITED, (('kept', 'k1'), ('other', 'o1')))])
        self.other_topic('Otro uno.')
        made = self.run_build()
        self.assertEqual(self.strings(made)['n1'][0], generate.CLIP_PARTNERS)
        detail = [r.detail for r in made.refused if r.record == 'DialogueInfo:kept:n1']
        self.assertEqual(len(detail), 1)
        self.assertIn('kept:k1', detail[0])
        self.assertIn('other:o1', detail[0])

    def test_a_line_with_other_english_or_no_path_keeps_todays_rule(self) -> None:
        # PO3: unmatched lines. The published clip comes last: a fixture's
        # clip stays for the cases after it.
        for records, clips, status in (
                (self.source('Kept one, new.'), (), generate.NEW_STRING),
                (self.source('Kept one'), (), generate.NEW_STRING),
                (self.source(sound_path=''), (), generate.NEW_STRING),
                (self.source(sound_path=self.OTHER), (), generate.NEW_STRING),
                (self.source('Kept one, new.'), ('a/m/X1.mp3',), generate.VOICED)):
            with self.subTest(text=records[-1]['text'], path=records[-1]['sound_path'],
                              clips=clips):
                self.make(records, self.core(), clips=clips)
                self.assertEqual(self.strings(self.run_build())['n1'][0], status)

    def test_a_donors_said_row_and_its_master_text_both_match(self) -> None:
        # PO4: core's said row gives k1's recording other words.
        for text in ('Kept one, as said.', 'Kept one.'):
            with self.subTest(text=text):
                self.make(self.source(text), self.core(), clips=())
                write(self.tree.place('core', 'said'), 'topic\tid\tenglish\tsource\tnote\n'
                      'kept\tk1\tKept one, as said.\tear\t\n')
                self.assertEqual(self.strings(self.run_build())['n1'],
                                 (generate.INHERITED, 'Uno.'))

    def test_donors_by_audience(self) -> None:
        # D3, D4(a): a vanilla PcSex filter on a donor is an audience.
        sir = fx.info('k3', 'k2', 'Sí, señor.', 'k4', sound_path=self.OTHER,
                      filters=[fx.pc_sex(0, 0)])
        madame = fx.info('k4', 'k3', 'Sí, señora.', sound_path=self.OTHER,
                         filters=[fx.pc_sex(1, 0)])
        english = fx.english()
        english[-1]['next_id'] = 'k3'
        english += [fx.info('k3', 'k2', 'Yes?', 'k4', filters=[fx.pc_sex(0, 0)]),
                    fx.info('k4', 'k3', 'Yes?', filters=[fx.pc_sex(1, 0)])]
        for filters, donors, want in (
                ([fx.pc_sex(1, 0)], [sir, madame], (generate.INHERITED, 'Sí, señora.')),
                ([fx.pc_sex(0, 2)], [sir, madame], (generate.INHERITED, 'Sí, señor.')),
                ([], [sir, madame], (generate.CLIP_AUDIENCE, '')),
                ([], [dict(madame, prev_id='k2')], (generate.INHERITED, 'Sí, señora.')),
                ([fx.pc_sex(0, 0)], [dict(madame, prev_id='k2')], (generate.CLIP_AUDIENCE, ''))):
            with self.subTest(filters=filters, donors=[d['id'] for d in donors]):
                self.make(self.source('Yes?', sound_path=self.OTHER, filters=filters),
                          self.core(more=copy.deepcopy(donors)), clips=())
                write(self.tree.english(fx.MASTER), json.dumps(english))
                self.assertEqual(self.strings(self.run_build())['n1'], want)

    def test_a_donor_split_by_speaker_sex_refuses(self) -> None:
        # R6.
        male = dict(fx.info('k1', '', 'Uno.', 'k1x', sound_path=CLIP), data=dict(
            fx.info('k1', '', '')['data'], speaker_sex='Male'))
        female = dict(male, id='k1x', prev_id='k1', next_id='k2', text='Una.',
                      data=dict(male['data'], speaker_sex='Female'))
        core = self.core()
        core['04_Dialogue/0002_kept.json'] = [fx.topic('kept'), male, female,
                                              fx.info('k2', 'k1x', 'Dos.')]
        self.make(self.source(), core, clips=())
        self.assertEqual(self.strings(self.run_build())['n1'][0], generate.CLIP_SPEAKER_SEX)

    def test_the_index_reads_the_parents_live_state(self) -> None:
        # PO9: a later file's record wins, and a deleted donor is no donor.
        later = self.tree_with_later([fx.topic('kept'), fx.info(
            'k1', '', 'Uno, rehecho.', 'k2', sound_path=CLIP)])
        self.assertEqual(self.strings(later)['n1'], (generate.INHERITED, 'Uno, rehecho.'))
        gone = self.tree_with_later([fx.topic('kept'), dict(fx.info(
            'k1', '', 'Uno.', 'k2', sound_path=CLIP), flags='DELETED')])
        self.assertEqual(self.strings(gone)['n1'][0], generate.NEW_STRING)

    def test_a_split_donor_splits_the_line_until_its_twin_goes(self) -> None:
        # PO9: core splits k1, so n1 is split as k1 is; a later file deletes
        # the twin alone, and k1 is an unsplit donor again.
        split = [fx.topic('kept'),
                 fx.info('k1', '', 'Uno.', 'k1F', sound_path=CLIP, filters=[fx.pc_sex(0)]),
                 fx.info('k1F', 'k1', 'Una.', 'k2', sound_path=CLIP, filters=[fx.pc_sex(1)]),
                 fx.info('k2', 'k1F', 'Dos.')]
        core = self.core()
        core['04_Dialogue/0002_kept.json'] = split
        self.make(self.source(), core, clips=())
        found = self.strings(self.run_build())
        self.assertEqual((found['n1'], found['n1F']),
                         ((generate.INHERITED, 'Uno.'), (generate.INHERITED, 'Una.')))
        write(self.tree.plugin_dirs('core')[0] / '04_Dialogue/0003_kept.json', json.dumps(
            [fx.topic('kept'), dict(split[2], flags='DELETED')]))
        # The donor keeps core's PcSex 0, so only a male player hears it.
        self.make(self.source(filters=[fx.pc_sex(0)]), core, clips=())
        write(self.tree.plugin_dirs('core')[0] / '04_Dialogue/0003_kept.json', json.dumps(
            [fx.topic('kept'), dict(split[2], flags='DELETED')]))
        self.assertEqual(self.strings(self.run_build())['n1'], (generate.INHERITED, 'Uno.'))

    def tree_with_later(self, records: list[Record]) -> generate.Generated:
        self.make(self.source(), self.core(), clips=())
        write(self.tree.plugin_dirs('core')[0] / '04_Dialogue/0003_kept.json',
              json.dumps(records))
        return self.run_build()


class DonorSplitTests(Fixture):
    """Plan D4 of docs/plans/impl/261104-1048-pfp-clip-partners.md: a new
    line over donors core splits by player sex is split as they are (PO5)."""
    CLIP_F = 'Vo\\a\\m\\X1F.mp3'

    @staticmethod
    def core(twin_sound: str = CLIP_F, more: list[Record] | None = None,
             twin: str = 'Una.') -> dict[str, list[Record]]:
        """Core splits k1 ("Uno." on the clip X1) by player sex: its twin
        k1F says `twin` on `twin_sound`. `more` follow k2."""
        core = fx.core()
        core['04_Dialogue/0002_kept.json'] = [
            fx.topic('kept'),
            fx.info('k1', '', 'Uno.', 'k1F', sound_path=CLIP, filters=[fx.pc_sex(0)]),
            fx.info('k1F', 'k1', twin, 'k2', sound_path=twin_sound, filters=[fx.pc_sex(1)]),
            fx.info('k2', 'k1F', 'Dos.')] + (more or [])
        return core

    @staticmethod
    def lines(made: generate.Generated) -> dict[str, Record]:
        return {str(r.get('id')): r for r in made.records if str(r.get('id')).startswith('n1')}

    def test_an_unrestricted_line_is_split_as_its_donors_are(self) -> None:
        # The twin plays path plus F where core's twin has its own clip,
        # else the male path, before and after either clip is published.
        source = ClipPartnerTests.source(filters=[fx.not_cell('Hallway', 0)],
                                         script_text='Journal "q" 10')
        for twin_sound, path in ((self.CLIP_F, 'vo/a/m/x1F.MP3'), (CLIP, 'vo/a/m/x1.MP3')):
            for clips in ((), ('a/m/X1.mp3', 'a/m/X1F.mp3')):
                with self.subTest(twin_sound=twin_sound, clips=clips):
                    self.make(copy.deepcopy(source), self.core(twin_sound), clips=clips)
                    made = self.run_build()
                    self.assertEqual((made.refused, made.problems), ([], []))
                    found = [(s.where.id, s.where.twin_of, s.status, s.spanish, s.donors)
                             for s in made.strings if s.where.id.startswith('n1')]
                    self.assertEqual(found, [
                        ('n1', '', generate.INHERITED, 'Uno.', (('kept', 'k1'),)),
                        ('n1F', 'n1', generate.INHERITED, 'Una.', (('kept', 'k1F'),))])
                    lines = self.lines(made)
                    # The mod's other filters, script and flags stay.
                    for rid, value, sound in (('n1', 0, 'vo/a/m/x1.MP3'), ('n1F', 1, path)):
                        self.assertEqual(
                            (lines[rid]['filters'], lines[rid]['sound_path'],
                             lines[rid]['script_text'], lines[rid]['flags']),
                            ([fx.not_cell('Hallway', 0), fx.pc_sex(value)], sound,
                             'Journal "q" 10', ''))
                    maps = Maps(self.tree, 'ed')
                    from tools.checks import load_order
                    state = generate.merge.load(maps.english_files + maps.parent_files
                                                + [load_order.plugin_file(fx.MOD, made.records)])
                    self.assertEqual([line.record['id'] for line in state.order('kept')],
                                     ['k1', 'k1F', 'k2', 'n1', 'n1F'])

    def test_a_line_for_one_sex_takes_that_half(self) -> None:
        for value, want, path in ((1, 'Una.', 'vo/a/m/x1F.MP3'), (0, 'Uno.', 'vo/a/m/x1.MP3')):
            with self.subTest(value=value):
                self.make(ClipPartnerTests.source(filters=[fx.pc_sex(value, 2)]), self.core(),
                          clips=())
                made = self.run_build()
                self.assertEqual(self.strings(made)['n1'], (generate.INHERITED, want))
                lines = self.lines(made)
                self.assertEqual(sorted(lines), ['n1'])
                self.assertEqual((lines['n1']['sound_path'], lines['n1']['filters']),
                                 (path, [fx.pc_sex(value, 2)]))

    def test_donors_whose_halves_or_twin_sounds_differ_refuse(self) -> None:
        # R1 and R2: core's o1 in a second topic says k1's English on the clip.
        for twin, sound, reason in (('Una.', CLIP, generate.CLIP_AUDIENCE),
                                    ('Otra una.', self.CLIP_F, generate.CLIP_PARTNERS)):
            with self.subTest(twin=twin, sound=sound):
                self.make(ClipPartnerTests.source(), self.core(), clips=())
                english = fx.english() + [fx.topic('other'), fx.info('o1', '', 'Kept one.')]
                write(self.tree.english(fx.MASTER), json.dumps(english))
                write(self.tree.plugin_dirs('core')[0] / '04_Dialogue/0003_other.json',
                      json.dumps([fx.topic('other'),
                                  fx.info('o1', '', 'Uno.', 'o1F', sound_path=CLIP,
                                          filters=[fx.pc_sex(0)]),
                                  fx.info('o1F', 'o1', twin, sound_path=sound,
                                          filters=[fx.pc_sex(1)])]))
                topics = self.tree.place('core', 'topics')
                write(topics, topics.read_text(encoding='utf-8')
                      + f'{fx.MASTER}\tTopic\tother\tother\t\n')
                made = self.run_build()
                self.assertEqual(self.strings(made)['n1'][0], reason)
                detail = [r.detail for r in made.refused if r.record == 'DialogueInfo:kept:n1']
                self.assertIn('kept:k1, other:o1', detail[0])
                self.assertNotIn('n1F', self.lines(made))

    def test_a_pc_sex_test_other_than_equal_or_a_taken_twin_id_refuses(self) -> None:
        # R3 and R5.
        other = dict(fx.pc_sex(1, 2), comparison='NotEqual')
        taken = [fx.info('n1F', 'k2', 'Ya.')]
        for source, core, reason in (
                (ClipPartnerTests.source(filters=[other]), self.core(), generate.SPLIT_CLASH),
                (ClipPartnerTests.source(), self.core(more=taken), generate.CLIP_TWIN_ID),
                (ClipPartnerTests.source() + [fx.info('n1F', 'n1', 'Gone.')], self.core(),
                 generate.CLIP_TWIN_ID)):
            with self.subTest(reason=reason, ids=[r.get('id') for r in source[-2:]]):
                self.make(source, core, clips=())
                made = self.run_build()
                self.assertIn(('DialogueInfo:kept:n1', reason),
                              [(r.record, r.reason) for r in made.refused])


    def test_an_own_text_row_keeps_no_text_over_a_refused_pc_sex_test(self) -> None:
        # Own-text bypasses only a string refusal, never SPLIT_CLASH.
        other = dict(fx.pc_sex(1, 2), comparison='NotEqual')
        ours = fx.own('DialogueInfo', 'n1', {'text': 'Kept one.'}, text='Uno, nuestro.',
                      _topic='kept')
        records = ClipPartnerTests.source(filters=[other])
        self.make(records, self.core(), store=[fx.header_own(records), ours], clips=())
        write(self.tree.place('ed', 'deviations'), '# Deviations\n\n## DEV-ED-1. A change '
              '(2026-10-24)\nSource: a.\nOurs: b.\nRecords: n1.\nWhy: c.\n')
        from tools.mods import overrides
        write(self.tree.place('ed', 'overrides'), '# ' + '\t'.join(overrides.COLUMNS) + '\n'
              + '\t'.join(('DialogueInfo:kept:n1', 'own-text',
                           overrides.filters_fingerprint([other]), 'DEV-ED-1: ours')) + '\n')
        made = self.run_build()
        self.assertIn(('DialogueInfo:kept:n1', generate.SPLIT_CLASH),
                      [(r.record, r.reason) for r in made.refused])
        self.assertNotIn('n1', self.lines(made))


class MovedLineTests(Fixture):
    """Plan D1(b) and D4(b) of docs/plans/impl/261104-1048-pfp-clip-partners.md:
    a line paired by id whose English moves to that of core's line on its
    new clip takes that line's Spanish, and follows its split, not its
    partner's (PO11)."""
    CLIP_2 = 'Vo\\a\\m\\X2.mp3'

    @staticmethod
    def core(k1_split: bool, k2_split: bool, k2_twin_sound: str = 'Vo\\a\\m\\X2F.mp3',
             k2_twin: Record | None = None, k2_script: str = '') -> dict[str, list[Record]]:
        """Core's k1 says "Uno." on X1 and k2 "Dos." on X2 with the result
        script `k2_script`; each split by player sex as asked, k1's twin on
        its own clip, k2's on `k2_twin_sound`. `k2_twin` replaces k2's twin
        record."""
        core = fx.core()
        lines = [fx.topic('kept')]
        if k1_split:
            lines += [fx.info('k1', '', 'Uno.', 'k1F', sound_path=CLIP, filters=[fx.pc_sex(0)]),
                      fx.info('k1F', 'k1', 'Una.', 'k2', sound_path='Vo\\a\\m\\X1F.mp3',
                              filters=[fx.pc_sex(1)])]
        else:
            lines += [fx.info('k1', '', 'Uno.', 'k2', sound_path=CLIP)]
        prev = 'k1F' if k1_split else 'k1'
        if k2_split:
            lines += [fx.info('k2', prev, 'Dos.', 'k2F', sound_path=MovedLineTests.CLIP_2,
                              filters=[fx.pc_sex(0)], script_text=k2_script),
                      k2_twin or fx.info('k2F', 'k2', 'Dos, ella.', sound_path=k2_twin_sound,
                                         filters=[fx.pc_sex(1)])]
        else:
            lines += [fx.info('k2', prev, 'Dos.', sound_path=MovedLineTests.CLIP_2)]
        core['04_Dialogue/0002_kept.json'] = lines
        return core

    @staticmethod
    def source(text: str = 'Kept one.') -> list[Record]:
        """The mod moves k2 onto k1's recording with k1's English."""
        records = fx.source()
        records[-1] = fx.info('k2', 'k1', text, sound_path='vo/a/m/x1.MP3',
                              speaker_class='Scout')
        return records

    def lines(self, made: generate.Generated) -> dict[str, Record]:
        return {str(r.get('id')): r for r in made.records if str(r.get('id')).startswith('k2')}

    def found(self, made: generate.Generated) -> list[tuple[str, str, str]]:
        return [(s.where.id, s.status, s.spanish) for s in made.strings
                if s.where.id.startswith('k2') and s.field == 'text']

    def test_a_moved_line_inherits_before_and_after_publication(self) -> None:
        for clips in ((), ('a/m/X1.mp3',)):
            with self.subTest(clips=clips):
                self.make(self.source(), self.core(False, False), clips=clips)
                made = self.run_build()
                self.assertEqual((made.refused, made.problems), ([], []))
                self.assertEqual(self.found(made), [('k2', generate.INHERITED, 'Uno.')])
                self.assertEqual([s.donors for s in made.strings if s.where.id == 'k2'],
                                 [(('kept', 'k1'),)])
                line = self.lines(made)['k2']
                # The partner's logic stays: the mod's speaker class, and its path.
                self.assertEqual((line['speaker_class'], line['sound_path']),
                                 ('Scout', 'vo/a/m/x1.MP3'))

    def test_english_its_partners_in_format_only_keeps_todays_rule(self) -> None:
        self.make(self.source('Kept one'), self.core(False, False), clips=())
        self.assertNotEqual(self.found(self.run_build())[0][1], generate.INHERITED)

    def test_a_split_partner_over_split_donors_takes_their_halves(self) -> None:
        for clips in ((), ('a/m/X1.mp3', 'a/m/X1F.mp3')):
            with self.subTest(clips=clips):
                self.make(self.source(), self.core(True, True), clips=clips)
                made = self.run_build()
                self.assertEqual((made.refused, made.problems), ([], []))
                self.assertEqual(self.found(made), [('k2', generate.INHERITED, 'Uno.'),
                                                    ('k2F', generate.INHERITED, 'Una.')])
                lines = self.lines(made)
                self.assertEqual([(lines[r]['sound_path'], lines[r]['filters'])
                                  for r in ('k2', 'k2F')],
                                 [('vo/a/m/x1.MP3', [fx.pc_sex(0)]),
                                  ('vo/a/m/x1F.MP3', [fx.pc_sex(1)])])

    def test_a_split_partner_over_donors_with_another_twin_sound_refuses(self) -> None:
        # R2: k2's twin plays its male line's clip, k1's its own.
        self.make(self.source(), self.core(True, True, k2_twin_sound=self.CLIP_2), clips=())
        made = self.run_build()
        self.assertIn(('DialogueInfo:kept:k2', generate.CLIP_AUDIENCE),
                      [(r.record, r.reason) for r in made.refused])

    def test_an_unsplit_partner_over_split_donors_splits(self) -> None:
        self.make(self.source(), self.core(True, False), clips=())
        made = self.run_build()
        self.assertEqual((made.refused, made.problems), ([], []))
        self.assertEqual(self.found(made), [('k2', generate.INHERITED, 'Uno.'),
                                            ('k2F', generate.INHERITED, 'Una.')])
        lines = self.lines(made)
        self.assertEqual([(lines[r]['sound_path'], lines[r]['filters']) for r in ('k2', 'k2F')],
                         [('vo/a/m/x1.MP3', [fx.pc_sex(0)]), ('vo/a/m/x1F.MP3', [fx.pc_sex(1)])])

    def test_a_split_partner_over_unsplit_donors_stays_whole(self) -> None:
        self.make(self.source(), self.core(False, True), clips=())
        made = self.run_build()
        self.assertEqual((made.refused, made.problems), ([], []))
        self.assertEqual(self.found(made), [('k2', generate.INHERITED, 'Uno.')])
        lines = self.lines(made)
        self.assertEqual((lines['k2']['filters'], lines['k2F']['flags']), ([], 'DELETED'))

    def test_a_twin_that_changes_more_than_player_sex_refuses(self) -> None:
        # R2b: a later core file replaces the twin alone with a script of its
        # own, or the twin's Choice labels differ.
        twin = fx.info('k2F', 'k2', 'Dos, ella.', sound_path='Vo\\a\\m\\X2F.mp3',
                       filters=[fx.pc_sex(1)])
        labels = dict(twin, script_text='Choice "Sí, ella" 1')
        for later, record, script in ((dict(twin, script_text='Journal "q" 10'), None, ''),
                                      (None, labels, 'Choice "Sí" 1')):
            with self.subTest(later=later is not None):
                self.make(self.source(), self.core(False, True, k2_twin=record,
                                                   k2_script=script), clips=())
                if later is not None:
                    write(self.tree.plugin_dirs('core')[0] / '04_Dialogue/0003_kept.json',
                          json.dumps([fx.topic('kept'), later]))
                made = self.run_build()
                detail = [r for r in made.refused if r.record == 'DialogueInfo:kept:k2']
                self.assertEqual([r.reason for r in detail], [generate.LIVE_TWIN])
                self.assertIn('result script', detail[0].detail)


class PruneTests(Fixture):
    """Plan D6 and D9: an own entry on an inherited string is unused, even
    one that says the same, and `prune` deletes it (PO6)."""

    def build_tree(self, store: list[Record], verdicts: str = '') -> list[Record]:
        records = ClipPartnerTests.source(script_text='Choice "Sure" 1')
        self.make(records, ClipPartnerTests.core(), store=[fx.header_own(records)] + store,
                  clips=())
        write(self.tree.place('ed', 'player-sex-reviewed'), '\n'.join(review.HEAD) + '\n'
              + verdicts)
        return records

    @staticmethod
    def text(made: generate.Generated) -> tuple[str, str]:
        found = [s for s in made.strings if s.where.id == 'n1' and s.field == 'text']
        return found[0].status, found[0].spanish

    def test_an_entry_saying_the_donors_words_is_still_unused(self) -> None:
        self.build_tree([fx.own('DialogueInfo', 'n1', {'text': 'Kept one.'}, text='Uno.',
                                _topic='kept')])
        made = self.run_build()
        self.assertEqual(self.text(made), (generate.INHERITED, 'Uno.'))
        self.assertEqual(len(made.problems), 1)
        self.assertIn('kept:k1', made.problems[0])
        self.assertIn('prune', made.problems[0])

    def test_prune_deletes_the_entry_and_keeps_literals_notes_and_others(self) -> None:
        mine = fx.own('DialogueInfo', 'n1', {'text': 'Kept one.'}, text='Uno, mío.',
                      literals={'script_text': {'Sure': 'Claro'}}, note='Why n1 reads so.',
                      _topic='kept')
        alone = fx.own('DialogueInfo', 'k2', {'text': 'Kept two.'}, text='Dos, mío.',
                       note='A note that goes with its record.', _topic='kept')
        row = f'{fx.MOD}\tn1\tkept\tTopic\tabc\tnone\tsweep\t\t\t\n' \
              f'{fx.MOD}\tk2\tkept\tTopic\tabc\tnone\tsweep\t\t\t\n'
        self.build_tree([mine, alone], row)
        before = mod_store.read(self.tree, 'ed')
        self.assertEqual(before.fields[(('DialogueInfo', 'kept', 'k2'), 'text')].spanish,
                         'Dos, mío.')
        done = generate.prune(self.tree, 'ed')
        self.assertEqual(done.fields, ['DialogueInfo:kept:n1 text'])
        self.assertEqual(done.records, [])
        self.assertEqual(done.kept_notes, ['DialogueInfo:n1: Why n1 reads so.'])
        self.assertEqual(done.verdicts, ['n1 (kept)'])
        after = mod_store.read(self.tree, 'ed')
        key = ('DialogueInfo', 'kept', 'n1')
        self.assertNotIn((key, 'text'), after.fields)
        self.assertEqual(after.literals[(key, 'script_text')]['Sure'].spanish, 'Claro')
        self.assertEqual(after.notes[key], 'Why n1 reads so.')
        # k2 is paired by id, so its entry is no inherited string's.
        self.assertIn((('DialogueInfo', 'kept', 'k2'), 'text'), after.fields)
        rows = review.read(str(self.tree.place('ed', 'player-sex-reviewed'))).rows
        self.assertEqual([row.id for row in rows], ['k2'])
        made = self.run_build()
        self.assertEqual(made.problems, [])
        self.assertEqual(self.text(made), (generate.INHERITED, 'Uno.'))
        dialogue = mod_store.home(self.tree, 'ed') / 'Dialogue.json'
        text = dialogue.read_text(encoding='utf-8')
        again = generate.prune(self.tree, 'ed')
        self.assertEqual((again.fields, again.records, again.verdicts), ([], [], []))
        self.assertEqual(dialogue.read_text(encoding='utf-8'), text)

    def test_prune_drops_a_record_left_owning_nothing_and_its_topic(self) -> None:
        self.build_tree([fx.own('DialogueInfo', 'n1', {'text': 'Kept one.'}, text='Uno.',
                                note='Goes with it.', _topic='kept')])
        done = generate.prune(self.tree, 'ed')
        self.assertEqual((done.records, done.kept_notes), (['DialogueInfo:n1'], []))
        self.assertFalse((mod_store.home(self.tree, 'ed') / 'Dialogue.json').exists())
        self.assertEqual(self.run_build().problems, [])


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
