"""A run's copies of one English line, held against each other before apply
(tools/mods/copies.py, TOOL-0733, TOOL-0735, TOOL-0736)."""
from dataclasses import replace
import os
import tempfile
import unittest
from typing import Any

from tools.checks import twin_drift
from tools.mods import copies, generate
from tools.tree import keeps

TOPIC = 'expulsión'


def line(rid: str, en: str, es: str = '', topic: str = TOPIC, kind: str = 'Topic',
         field: str = 'text', twin_of: str = '') -> generate.Resolved:
    """A resolved string of the layer, its record keyed by its id."""
    where = generate.Where(rid, ('DialogueInfo', topic, rid), 'DialogueInfo', rid, topic,
                           kind, twin_of)
    return generate.Resolved(where, field, en, generate.OWN if es else 'new', es, None, None)


def item(found: generate.Resolved, es: str) -> dict[str, Any]:
    return {'type': 'DialogueInfo', 'id': found.where.id, 'field': found.field, 'es_new': es,
            'meta': {'key': ':'.join(found.where.key), 'english': found.english}}


EXPELLED = "You've been expelled from the Fighters Guild."


class CopiesTests(unittest.TestCase):
    def find(self, strings: list[generate.Resolved],
             files: list[tuple[str, list[dict[str, Any]]]],
             speakers: dict[str, str] | None = None,
             keep_rows: str = '', cast: dict[str, str] | None = None,
             records: dict[str, dict[str, Any]] | None = None) -> copies.Copies:
        source = {s.where.record: (records or {}).get(
            s.where.id, {'speaker_id': (speakers or {}).get(s.where.id, '')}) for s in strings}
        kept: list[keeps.Keeps] = []
        if keep_rows:
            with tempfile.NamedTemporaryFile('w', suffix='.tsv', delete=False,
                                             encoding='utf-8') as f:
                f.write('# kind\twho\ten\tvariants\tnote\n' + keep_rows)
            self.addCleanup(os.unlink, f.name)
            kept.append(twin_drift.read_keep(f.name))
        return copies.Copies(strings, source, copies.pending_of(files), kept,
                             twin_drift.SexWords(keeps.read('', twin_drift.SEX_WORD_COLUMNS)),
                             cast)

    def test_one_speakers_line_worded_apart_in_two_chunks_fails_both(self) -> None:
        a, b, c = line('1', EXPELLED), line('2', EXPELLED), line('3', EXPELLED)
        found = self.find([a, b, c], [
            ('w.000', [item(a, 'Te expulsaron del Gremio de Guerreros.')]),
            ('w.001', [item(b, 'Te han expulsado del Gremio de Guerreros.'),
                       item(c, 'Te expulsaron del Gremio de Guerreros.')])],
            {'1': 'micarya', '2': 'micarya', '3': 'micarya'})
        self.assertEqual(len(found.problems('w.000')), 1)
        self.assertEqual(found.problems('w.000'), found.problems('w.001'))
        group = found.problems('w.000')[0]
        self.assertEqual((group.kind, group.who, sorted(group.variants)), (
            'speaker', 'micarya', ['Te expulsaron del Gremio de Guerreros.',
                                   'Te han expulsado del Gremio de Guerreros.']))
        self.assertIn('2 in w.001', group.message())

    def test_a_batch_line_is_held_against_the_layers_own_copy(self) -> None:
        """Drift between waves: the copy written by an earlier run reads
        one way, the new chunk's another."""
        old, new = line('1', EXPELLED, 'Te expulsaron del Gremio.'), line('2', EXPELLED)
        found = self.find([old, new], [('w.000', [item(new, 'Te echaron del Gremio.')])],
                          {'1': 'micarya', '2': 'micarya'})
        self.assertEqual([g.where('1') for g in found.problems('w.000')],
                         ['1 in the layer'])

    def test_two_speakers_and_gender_agreement_are_no_copies(self) -> None:
        a, b, c = line('1', EXPELLED), line('2', EXPELLED), line('3', 'Welcome back.')
        d = line('4', 'Welcome back.')
        found = self.find([a, b, c, d], [('w.000', [
            item(a, 'Te expulsaron.'), item(b, 'Te echaron.'),
            item(c, 'Bienvenido de nuevo.'), item(d, 'Bienvenida de nuevo.')])],
            {'1': 'micarya', '2': 'corter', '3': 'corter', '4': 'corter'})
        self.assertEqual(found.problems('w.000'), [])

    def test_lines_with_no_speaker_group_by_topic(self) -> None:
        a, b = line('1', EXPELLED), line('2', EXPELLED)
        c = line('3', EXPELLED, topic='órdenes')
        found = self.find([a, b, c], [('w.000', [
            item(a, 'Te expulsaron.'), item(b, 'Te echaron.'), item(c, 'Te expulsaron.')])])
        self.assertEqual([(g.kind, g.who, sorted(sum(g.variants.values(), [])))
                          for g in found.problems('w.000')], [('topic', TOPIC, ['1', '2'])])

    def test_a_female_twin_is_compared_with_female_twins_only(self) -> None:
        male, twin = line('1', 'Welcome, friend.'), line('1F', 'Welcome, friend.', twin_of='1')
        found = self.find([male, twin], [('w.000', [
            item(male, 'Bienvenido, amigo.'), item(twin, 'Te doy la bienvenida, amiga.')])],
            {'1': 'micarya', '1F': 'micarya'})
        self.assertEqual(found.problems('w.000'), [])

    def test_the_halves_of_a_split_by_speaker_sex_are_one_line(self) -> None:
        """The mod's own record says no sex, so the halves' sexes come from
        the lines the build places (TOOL-0901); without them the pair is
        two wordings."""
        with tempfile.NamedTemporaryFile('w', suffix='.tsv', delete=False,
                                         encoding='utf-8') as f:
            f.write('# masculine\tfeminine\tnote\nguardián\tcuidadora\tthe two forms\n')
        self.addCleanup(os.unlink, f.name)
        en = 'I am caretaker of the temple.'
        male, half = line('1', en), line('2', en, twin_of='1')
        female = replace(half, where=replace(half.where, speaker=True))
        placed = [{'type': 'DialogueInfo', 'id': '1', 'data': {'speaker_sex': 'Male'}},
                  {'type': 'DialogueInfo', 'id': '2', 'data': {'speaker_sex': 'Female'}},
                  {'type': 'DialogueInfo', 'id': '3', 'data': {'speaker_sex': 'Any'}}]
        sexes = copies.placed_sexes(placed)
        self.assertEqual(sexes, {'1': 'male', '2': 'female'})
        pending = copies.pending_of([('w.000', [item(male, 'Soy guardián del templo.'),
                                                item(female, 'Soy cuidadora del templo.')])])
        source: dict[str, dict[str, Any]] = {s.where.record: {} for s in (male, female)}
        for halves, groups in ((sexes, 0), ({}, 1)):
            found = copies.Copies([male, female], source, pending, [],
                                  twin_drift.read_sex_words(f.name), None, halves)
            self.assertEqual(len(found.problems('w.000')), groups)

    def test_a_button_reads_one_way_whoever_shows_it(self) -> None:
        a = line('1', 'I will pay.', field='script_text:literal')
        b = line('2', 'I will pay.', field='script_text:literal')
        found = self.find([a, b], [('w.000', [item(a, 'Pagaré.')]),
                                   ('w.001', [item(b, 'Te pagaré.')])])
        self.assertEqual([(g.kind, g.who) for g in found.problems('w.001')],
                         [('literal', 'any')])

    def test_one_quest_title_in_two_journals_reads_one_way(self) -> None:
        a = line('1', "Thieves Guild: An Empress' Ransom", topic='TG_3', kind='Journal')
        b = line('2', "Thieves Guild: An Empress' Ransom", topic='TG_3b', kind='Journal')
        found = self.find([a, b], [('w.000', [item(a, 'Un rescate de emperatriz')]),
                                   ('w.001', [item(b, 'El rescate de la emperatriz')])])
        self.assertEqual([(g.kind, g.who) for g in found.problems('w.000')],
                         [('journal', 'any')])

    def test_a_journal_entry_that_extends_another_is_held_to_it(self) -> None:
        a = line('1', 'I found the staff in the ruin.', 'Encontré el bastón en la ruina.',
                 topic='TT_5', kind='Journal')
        b = line('2', 'I found the staff in the ruin. I kept it.', topic='TT_5', kind='Journal')
        found = self.find([a, b], [('w.000', [
            item(b, 'Hallé el bastón en la ruina. Me lo quedé.')])])
        self.assertEqual([(g.kind, g.en) for g in found.problems('w.000')],
                         [('journal', 'I found the staff in the ruin.')])

    def test_a_twins_keep_row_accepts_a_group_until_its_wordings_change(self) -> None:
        a, b = line('1', 'Yes.'), line('2', 'Yes.')
        files = [('w.000', [item(a, 'Sí.'), item(b, 'Sí, sí.')])]
        speakers = {'1': 'x', '2': 'x'}
        row = 'speaker\tx\tYes.\tSí, sí. || Sí.\tthe second answers a doubt\n'
        self.assertEqual(self.find([a, b], files, speakers, row).problems('w.000'), [])
        files = [('w.000', [item(a, 'Sí.'), item(b, 'Claro.')])]
        self.assertEqual(len(self.find([a, b], files, speakers, row).problems('w.000')), 1)

    def test_a_file_with_no_member_has_no_problem(self) -> None:
        a, b = line('1', 'Yes.'), line('2', 'Yes.')
        found = self.find([a, b], [('w.000', [item(a, 'Sí.'), item(b, 'Claro.')]),
                                   ('w.001', [])], {'1': 'x', '2': 'x'})
        self.assertEqual(found.problems('w.001'), [])

    def test_one_character_under_two_speaker_ids_is_one_voice(self) -> None:
        a, b = line('1', EXPELLED), line('2', EXPELLED)
        files = [('w.000', [item(a, 'Te expulsaron del Gremio.')]),
                 ('w.001', [item(b, 'Te echaron del Gremio.')])]
        speakers = {'1': 'treram_a', '2': 'treram_b'}
        self.assertEqual(self.find([a, b], files, speakers).problems('w.000'), [])
        cast = {'treram_a': 'treram varalaryn', 'treram_b': 'treram varalaryn'}
        found = self.find([a, b], files, speakers, cast=cast)
        self.assertEqual([(g.kind, g.who) for g in found.problems('w.000')],
                         [('character', 'treram varalaryn')])

    def test_a_shared_name_is_a_role_not_a_character(self) -> None:
        """TR's largest cast of one person is four records (Antio Florane);
        a name on more is a role ("Guard Captain", five captains)."""
        guards = [{'type': 'Npc', 'id': f'guard_{n}', 'name': 'Guard'} for n in range(5)]
        antio = [{'type': 'Npc', 'id': f'antio_{n}', 'name': 'Antio Florane'} for n in range(4)]
        cast = copies.characters([
            {'type': 'Npc', 'id': 'TR_Treram', 'name': 'Treram Varalaryn'},
            {'type': 'Npc', 'id': 'TR_Treram_2', 'name': 'Treram Varalaryn'}, *guards, *antio])
        self.assertEqual(cast['tr_treram'], cast['tr_treram_2'])
        self.assertEqual({cast[f'antio_{n}'] for n in range(4)}, {'antio florane'})
        self.assertEqual(cast['guard_0'], 'guard_0')

    def test_one_characters_line_differing_only_in_format_reads_one_way(self) -> None:
        """Intent: one character's line whose English differs only in
        punctuation across their speaker ids reads one way.
        Why it exists: w11a's Nalvos Omayn lines 1108219832361226746 and
        6483323793226632 ("Tell you what, ..." against "Tell you what --
        ...") drifted under two speaker ids, and the gate passed them.
        Scenario: two ids of one character, a comma against a dash."""
        a = line('1', "Tell you what, I'll help you out!")
        b = line('2', "Tell you what -- I'll help you out!")
        files = [('w.000', [item(a, 'Te propongo algo: ¡te voy a ayudar!')]),
                 ('w.001', [item(b, 'Mira, ¡te echo una mano!')])]
        speakers = {'1': 'nalvos', '2': 'nalvos2'}
        cast = {'nalvos': 'nalvos omayn', 'nalvos2': 'nalvos omayn'}
        found = self.find([a, b], files, speakers, cast=cast)
        self.assertEqual([(g.kind, g.who) for g in found.problems('w.001')],
                         [('character', 'nalvos omayn')])
        files = [('w.000', [item(a, 'Te propongo algo: ¡te voy a ayudar!')]),
                 ('w.001', [item(b, 'Te propongo algo... ¡te voy a ayudar!')])]
        self.assertEqual(self.find([a, b], files, speakers, cast=cast).problems('w.001'), [])

    def test_speakerless_lines_with_one_speaker_filter_are_one_voice(self) -> None:
        """Intent: lines with no speaker id but the same speaker filters
        read one way across topics.
        Why it exists: w10b's Khalaan ghost lines 665521035490232500 (Taunt
        Fail) and 3063137242337918906 (Bribe Fail) drifted; the gate
        compares speakerless lines only inside one topic.
        Scenario: one cell and local filter in two topics, the filter slots
        apart; then a Function filter alone, which picks no speaker."""
        en = 'You picked a bad place to die, but suit yourself.'
        a, b = line('1', en, topic='Taunt Fail'), line('2', en, topic='Bribe Fail')

        def ghost(index: int, local: str = 'TR_m3_Kha_ghost', cell: str = 'Khalaan'
                  ) -> dict[str, Any]:
            return {'speaker_cell': cell, 'filters': [
                {'index': 0, 'filter_type': 'Local', 'function': 'VariableCompare',
                 'comparison': 'Equal', 'id': local, 'value': {'type': 'Integer', 'data': 1}},
                {'index': index, 'filter_type': 'Function', 'function': 'ShouldAttack',
                 'comparison': 'Equal', 'id': '', 'value': {'type': 'Integer', 'data': 1}}]}

        files = [('w.000', [item(a, 'Escogiste un pésimo lugar para morir, pero allá tú.')]),
                 ('w.001', [item(b, 'Escogiste un pésimo lugar para morir, como quieras.')])]
        found = self.find([a, b], files, records={'1': ghost(1), '2': ghost(2)})
        self.assertEqual(
            [(g.kind, g.who) for g in found.problems('w.001')],
            [('filter', 'cell khalaan; function shouldattack = 1; local tr_m3_kha_ghost = 1')])
        other = self.find([a, b], files, records={'1': ghost(1), '2': ghost(1, 'TR_Other')})
        self.assertEqual(other.problems('w.001'), [])
        anyone = {'filters': ghost(1)['filters'][1:]}
        self.assertEqual(self.find([a, b], files, records={'1': anyone, '2': anyone})
                         .problems('w.001'), [])

    def test_one_characters_sentence_inside_longer_lines_reads_one_way(self) -> None:
        a = line('1', 'Get out of my cornerclub. Now.')
        b = line('2', 'I know your kind. Get out of my cornerclub.')
        files = [('w.000', [item(a, 'Lárgate de mi club. Ya.')]),
                 ('w.001', [item(b, 'Conozco a los de tu calaña. Fuera de mi club.')])]
        found = self.find([a, b], files, {'1': 'llaynu', '2': 'llaynu'})
        self.assertEqual(
            [(g.kind, g.en, sorted(g.variants)) for g in found.problems('w.001')],
            [('sentence', 'Get out of my cornerclub.', ['Fuera de mi club.',
                                                         'Lárgate de mi club.'])])
        other = self.find([a, b], files, {'1': 'llaynu', '2': 'jo_kaar'})
        self.assertEqual(other.problems('w.001'), [])

    def test_a_line_whose_sentences_do_not_pair_is_left_out(self) -> None:
        """Two English sentences the writer joined into one: position
        cannot say which Spanish sentence is which, so no group."""
        a = line('1', 'Get out of my cornerclub. Now.')
        b = line('2', 'I know your kind. Get out of my cornerclub.')
        found = self.find([a, b], [('w.000', [
            item(a, 'Lárgate de mi club. Ya.'),
            item(b, 'Conozco a los de tu calaña, así que fuera de mi club.')])],
            {'1': 'llaynu', '2': 'llaynu'})
        self.assertEqual(found.problems('w.000'), [])

    def test_a_button_counts_as_its_speakers(self) -> None:
        said = line('1', "Fine. I thought we were friends.")
        button = line('1', 'I thought we were friends.', field='script_text:literal')
        found = self.find([said, button], [('w.000', [
            item(said, 'Bien. Creía que éramos amigos.'),
            item(button, 'Pensé que éramos amigos.')])], {'1': 'tattara'})
        self.assertEqual([(g.kind, sorted(g.variants)) for g in found.problems('w.000')],
                         [('sentence', ['Creía que éramos amigos.',
                                        'Pensé que éramos amigos.'])])

    def test_a_quoted_character_is_held_to_their_own_words(self) -> None:
        """Intent: a MessageBox that quotes a character holds each quoted
        sentence to the lines of whoever says it, not of the line's speaker.
        Why it exists: w05a's quotes of Simine on Alvu's lines drifted from
        Simine's own lines unflagged (review rows on 1187715116189593232).
        Scenario: Simine says two sentences; Alvu's line quotes them, one
        worded apart."""
        said = line('1', 'The Daedra taught us to grow. To hold onto vengeance is to rot.')
        quote = line('2', "Simine says, 'The Daedra taught us to grow. "
                          "To hold onto vengeance is to rot.'", field='script_text:literal')
        files = [('w.000', [item(said, 'Los daedra nos enseñaron a crecer. '
                                       'Aferrarse a la venganza es pudrirse.')]),
                 ('w.001', [item(quote, "Simine dice: 'Los daedra nos enseñaron a crecer. "
                                        "Aferrarse a la venganza es corromperse.'")])]
        found = self.find([said, quote], files, {'1': 'simine', '2': 'alvu'})
        self.assertEqual(
            [(g.kind, g.who, g.en, sorted(g.variants)) for g in found.problems('w.001')],
            [('sentence', 'simine', 'To hold onto vengeance is to rot.',
              ['Aferrarse a la venganza es corromperse.', 'Aferrarse a la venganza es pudrirse.'])])

    def test_a_quote_may_read_as_any_one_who_says_it(self) -> None:
        """Two characters word one sentence apart, as each voice may; a
        quote of it fails only when it reads as neither."""
        a = line('1', 'Not everyone would agree with you.')
        b = line('2', 'Well. Not everyone would agree with you.')
        quote = line('3', "Verendes says, 'Not everyone would agree with you.'",
                     field='script_text:literal')
        speakers = {'1': 'verendes', '2': 'alvu', '3': 'simine'}

        def drift(wording: str) -> list[tuple[str, str]]:
            files = [('w.000', [item(a, 'No todos estarían de acuerdo contigo.'),
                                item(b, 'Bueno. No todos coincidirían contigo.'),
                                item(quote, f"Verendes dice: '{wording}'")])]
            return sorted((g.kind, g.who) for g in
                          self.find([a, b, quote], files, speakers).problems('w.000'))

        self.assertEqual(drift('No todos coincidirían contigo.'), [])
        self.assertEqual(drift('No todos estarán de acuerdo contigo.'),
                         [('sentence', 'alvu'), ('sentence', 'verendes')])

    def test_the_message_shows_each_literal_of_a_record_as_stored(self) -> None:
        """A record with several literals once showed one of its other
        literals for each member (w05a, "Olvídalo." on both sides)."""
        a = line('1', 'Forget it.', field='script_text:literal')
        a2 = line('1', 'Continue', field='script_text:literal')
        b = line('2', 'Forget it.', field='script_text:literal')
        b2 = line('2', 'Continue', field='script_text:literal')
        found = self.find([a, a2, b, b2], [('w.000', [
            item(a, 'Olvídalo.'), item(a2, 'Continúa.'),
            item(b, 'Déjalo.'), item(b2, 'Continúa.')])])
        message = found.problems('w.000')[0].message()
        self.assertIn('"Déjalo." (DialogueInfo:2 in w.000) || '
                      '"Olvídalo." (DialogueInfo:1 in w.000)', message)

    def test_the_message_shows_each_text_as_stored_markers_and_all(self) -> None:
        """A fixer once copied a text the message showed without its
        marker and dropped the link (w04b review)."""
        a, b = line('1', 'Talk to Eleanor.'), line('2', 'Talk to Eleanor.')
        c = line('3', 'Talk to Eleanor.')
        found = self.find([a, b, c], [('w.000', [
            item(a, 'Habla con @Eleanor#.'), item(b, 'Habla con Eleanor.'),
            item(c, 'Ve a ver a @Eleanor#.')])], {'1': 'x', '2': 'x', '3': 'x'})
        message = found.problems('w.000')[0].message()
        self.assertIn('"Habla con @Eleanor#." (1 in w.000) | "Habla con Eleanor." (2 in w.000)',
                      message)
        self.assertIn('"Ve a ver a @Eleanor#."', message)


class SentencePairsTests(unittest.TestCase):
    def test_sentences_pair_by_position(self) -> None:
        self.assertEqual(copies.sentence_pairs(
            'Well... no. Is it %PCName? Go!', 'Bueno... no. ¿Eres %PCName? ¡Vete!'),
            [('Well... no.', 'Bueno... no.'), ('Is it %PCName?', '¿Eres %PCName?'),
             ('Go!', '¡Vete!')])

    def test_an_ellipsis_never_breaks_a_sentence(self) -> None:
        """Spanish opens a question after the dots where English goes on
        in lower case (w04b, Neras Hardil's reward line)."""
        self.assertEqual(copies.sentence_pairs(
            'Wait... you met him? Fine... I see. Go.',
            'Espera... ¿lo conociste? Bueno... Ya veo. Vete.'),
            [('Wait... you met him?', 'Espera... ¿lo conociste?'),
             ('Fine... I see.', 'Bueno... Ya veo.'), ('Go.', 'Vete.')])

    def test_counts_or_closing_marks_apart_pair_nothing(self) -> None:
        self.assertIsNone(copies.sentence_pairs('Yes. Go.', 'Sí, vete.'))
        self.assertIsNone(copies.sentence_pairs('Yes. Go.', '¿Sí? Vete.'))


class QuoteBodyTests(unittest.TestCase):
    def test_an_attributed_quote_gives_its_words(self) -> None:
        self.assertEqual(copies.quote_body("Alvu says, 'They did not MURDER him!'"),
                         'They did not MURDER him!')
        self.assertEqual(copies.quote_body("Luego Verendes se vuelve hacia ti: 'Vete.'"),
                         'Vete.')
        self.assertEqual(copies.quote_body('Alvu dice: «¿Y tú qué sabes?»'), '¿Y tú qué sabes?')

    def test_other_literals_are_no_quotes(self) -> None:
        for text in ('Continue', "I'll keep it, thanks.", "Simine says, 'Go on",
                     "Wait. Simine says, 'Go.'", "'Go,' says Simine."):
            self.assertIsNone(copies.quote_body(text), text)


class JournalGroupsTests(unittest.TestCase):
    def test_markers_and_gender_agreement_do_not_split_a_group(self) -> None:
        rows: list[Any] = [
            {'topic': 'TT_5', 'id': '1', 'en': 'I met the wise woman.', 'es': 'Conocí a la @mujer sabia#.'},
            {'topic': 'TT_5', 'id': '2', 'en': 'I met the  wise woman.', 'es': 'Conocí a la mujer sabia.'},
            {'topic': 'TT_5', 'id': '3', 'en': 'Done.', 'es': 'Hecho.'},
            {'topic': 'TT_5', 'id': '4', 'en': 'Done.', 'es': 'Hecha.'},
        ]
        self.assertEqual(twin_drift.journal_groups(rows), [])

    def test_two_wordings_are_one_group(self) -> None:
        rows: list[Any] = [{'topic': 'TT_5', 'id': '1', 'en': 'Done.', 'es': 'Hecho.'},
                           {'topic': 'TT_5', 'id': '2', 'en': 'Done.', 'es': 'Listo.'}]
        self.assertEqual(twin_drift.journal_groups(rows), [
            ('any', 'Done.', {'Hecho.': ['1'], 'Listo.': ['2']})])

    # A later stage that repeats an earlier entry and adds a sentence
    # (TR_m7_HO_TT_05 110 and 120, TOOL-0891).
    RAVIRO = 'Gethis Raviro was executed by the Camonna Tong.'
    EXPELLED = 'He expelled me from the Temple.'

    def test_an_entry_that_extends_another_is_held_to_its_shared_sentences(self) -> None:
        rows: list[Any] = [
            {'topic': 'TT_5', 'id': '110', 'en': f'{self.RAVIRO} {self.EXPELLED}',
             'es': 'La @Camonna Tong# ejecutó a Gethis Raviro. Me expulsó del Templo.'},
            {'topic': 'TT_5', 'id': '120', 'en': f'{self.RAVIRO} {self.EXPELLED} I complied.',
             'es': 'La Camonna Tong ejecutó a Gethis Raviro. Me echó del Templo. Y lo hice.'},
        ]
        self.assertEqual(twin_drift.journal_groups(rows), [
            ('any', self.EXPELLED, {'Me echó del Templo.': ['120'],
                                    'Me expulsó del Templo.': ['110']})])

    def test_a_sentence_inside_another_entry_groups_after_the_same_sentence(self) -> None:
        rows: list[Any] = [
            {'topic': 'TT_5', 'id': '1', 'en': f'{self.RAVIRO} {self.EXPELLED}',
             'es': 'La Camonna Tong ejecutó a Gethis Raviro. Me expulsó del Templo.'},
            {'topic': 'TT_5', 'id': '2',
             'en': f'I came back to Hlan Oek.  {self.RAVIRO} {self.EXPELLED} I refused.',
             'es': 'Volví a Hlan Oek. La Camonna Tong mató a Gethis Raviro. '
                   'Me echó del Templo. Me negué.'},
        ]
        self.assertEqual(twin_drift.journal_groups(rows), [
            ('any', self.EXPELLED, {'Me echó del Templo.': ['2'],
                                    'Me expulsó del Templo.': ['1']})])

    def test_a_one_sentence_entry_groups_with_an_entry_it_opens(self) -> None:
        rows: list[Any] = [
            {'topic': 'TT_5', 'id': '1', 'en': self.EXPELLED, 'es': 'Me expulsó del Templo.'},
            {'topic': 'TT_5', 'id': '2', 'en': f'{self.EXPELLED} I refused.',
             'es': 'Me echó del Templo. Me negué.'},
        ]
        self.assertEqual(twin_drift.journal_groups(rows), [
            ('any', self.EXPELLED, {'Me echó del Templo.': ['2'],
                                    'Me expulsó del Templo.': ['1']})])

    def test_a_sentence_after_another_sentence_may_point_back(self) -> None:
        """TR_m0_HH_TholerAndas 20 and 21: "In his letter" opens one entry
        and follows "carrying a letter" in the other ("En ella")."""
        letter = 'In his letter, Tholer Andas congratulated me.'
        rows: list[Any] = [
            {'topic': 'TT_5', 'id': '20', 'en': letter,
             'es': 'En su carta, Tholer Andas me felicitó.'},
            {'topic': 'TT_5', 'id': '21', 'en': f'A stranger brought me a letter. {letter}',
             'es': 'Un extraño me trajo una carta. En ella, Tholer Andas me felicitó.'},
        ]
        self.assertEqual(twin_drift.journal_groups(rows), [])

    def test_short_sentences_and_entries_that_do_not_pair_are_left_out(self) -> None:
        rows: list[Any] = [
            {'topic': 'TT_5', 'id': '1', 'en': f'{self.RAVIRO} I complied.',
             'es': 'La Camonna Tong ejecutó a Gethis Raviro. Y lo hice.'},
            {'topic': 'TT_5', 'id': '2', 'en': f'{self.RAVIRO} I complied. I left.',
             'es': 'La Camonna Tong ejecutó a Gethis Raviro. Obedecí. Me fui.'},
            # Merged into one Spanish sentence: position cannot pair it.
            {'topic': 'TT_5', 'id': '3', 'en': f'{self.RAVIRO} I refused.',
             'es': 'Tras la ejecución de Gethis Raviro a manos de la Camonna Tong, me negué.'},
        ]
        self.assertEqual(twin_drift.journal_groups(rows), [])

    def test_a_sentence_two_journals_share_is_no_group(self) -> None:
        """Across quests a sentence follows other sentences, which may
        name what it leaves out."""
        rows: list[Any] = [
            {'topic': 'TT_5', 'id': '1', 'en': f'{self.RAVIRO} {self.EXPELLED}',
             'es': 'La Camonna Tong ejecutó a Gethis Raviro. Me expulsó del Templo.'},
            {'topic': 'TT_6', 'id': '2', 'en': f'{self.EXPELLED} I left.',
             'es': 'Me echó del Templo. Me fui.'},
        ]
        self.assertEqual(twin_drift.journal_groups(rows), [])


def book(rid: str, en: str, es: str = '') -> generate.Resolved:
    """A resolved Book text of the layer."""
    where = generate.Where(f'Book:{rid}', ('Book', rid), 'Book', rid)
    return generate.Resolved(where, 'text', en, generate.OWN if es else 'new', es, None, None)


def book_item(rid: str, en: str, es: str) -> dict[str, Any]:
    return {'type': 'Book', 'id': rid, 'field': 'text', 'es_new': es,
            'meta': {'key': f'Book:{rid}', 'english': en}}


class BookCopiesTests(CopiesTests):
    TEXT = 'The Wolf Queen, book one.'

    def test_two_books_of_one_english_must_read_alike(self) -> None:
        """Why it exists: the copy gate held dialogue and literals only, so
        two books of one text could take two Spanish texts (TOOL-0758)."""
        old, new = book('a', self.TEXT, 'La reina loba, libro uno.'), book('b', self.TEXT)
        files = [('w.000', [book_item('b', self.TEXT, 'La Reina Loba, tomo I.')])]
        group = self.find([old, new], files).problems('w.000')[0]
        self.assertEqual((group.kind, group.who), ('book', 'any'))
        self.assertIn('Book:a in the layer', group.message())
        kept = self.find([old, new], files, keep_rows=(
            f'book\tany\t{self.TEXT}\tLa Reina Loba, tomo I. || La reina loba, libro uno.'
            '\tone is a later edition\n'))
        self.assertEqual(kept.problems('w.000'), [])

    def test_two_books_of_one_english_that_agree_are_no_problem(self) -> None:
        found = self.find([book('a', self.TEXT, 'Uno.'), book('b', self.TEXT, 'Uno.')], [])
        self.assertEqual(found.groups, [])

    def test_the_twins_check_groups_book_texts_whatever_the_book(self) -> None:
        groups = twin_drift.book_groups([('Book:a', 'One  text.', 'Un texto.'),
                                         ('Book:b', 'One text.', 'Un texto.'),
                                         ('Book:c', 'One text.', 'Otro texto.')])
        self.assertEqual(groups, [('any', 'One text.', {'Un texto.': ['Book:a', 'Book:b'],
                                                        'Otro texto.': ['Book:c']})])

    def test_book_twins_differ_not_by_carriage_returns_alone(self) -> None:
        # TOOL-0772: OpenMW drops every "\r" in a book, so each copy may keep
        # its own English line endings; a real "\n" or space still counts.
        texts = [('Book:a', 'One<BR>\r\ntext.', 'Un<BR>\r\ntexto.'),
                 ('Book:b', 'One<BR>\ntext.', 'Un<BR>\ntexto.')]
        self.assertEqual(twin_drift.book_groups(texts), [])
        groups = twin_drift.book_groups(texts + [('Book:c', 'One<BR> text.', 'Un<BR> texto.')])
        self.assertEqual(groups, [('any', 'One<BR> text.', {'Un<BR>\ntexto.': ['Book:a', 'Book:b'],
                                                            'Un<BR> texto.': ['Book:c']})])


if __name__ == '__main__':
    unittest.main()
