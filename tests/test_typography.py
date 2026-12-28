"""The typography check: marks, spaces, invisible characters, quotes, dashes,
"Magicka", member nouns and the Dunmer honorifics, with the cases the
2026-10-20 sweep fixed as fixtures."""
from __future__ import annotations

import json
import re
from pathlib import Path
import tempfile
import unittest

from fixture_layers import Declared, build, write
from tools import layout
from tools.checks import typography
from tools.checks.typography import Text, marks, problems_of


def rules(es: str, en: str | None = None) -> list[str]:
    return [p.rule for p in problems_of(Text('Book:b', 'text', es, en))]


def calques(es: str, en: str | None = None) -> list[str]:
    """The ids of the core `calque-lexicon` rows the text meets."""
    return [p.snippet.split()[0] for p in problems_of(Text('Book:b', 'text', es, en))
            if p.rule == 'calque']


def choice(es: str, en: str | None = None, record: str = 'DialogueInfo:1') -> bool:
    found = problems_of(Text(record, 'script_text:script[0]', es, en))
    return 'choice-infinitive' in [p.rule for p in found]


class ChoiceInfinitiveTest(unittest.TestCase):
    def test_a_choice_that_opens_with_an_infinitive_fails(self) -> None:
        for line in ('Unirme al Templo', 'Pagar 500 de oro.', 'No pagar', 'Negarse',
                     'Oír la doctrina', '(Mentir) Encontré el cuerpo.', 'Mostrarle el anillo'):
            self.assertTrue(choice(line), line)

    def test_speech_acts_and_kept_menus_pass(self) -> None:
        for line in ('Quiero unirme al Templo', 'Pagas 500 de oro.', 'No pagas',
                     'Resistirse al arresto.', 'Pagar el oro.', 'Ir a la cárcel.',
                     'Abrir las esposas de esclavo.', 'Abrirle las esposas.',
                     'Restaurar suerte, por favor.', '[Dialogar] En Bosmora sospechan.',
                     'Afer Flaccus.', 'Advierte a Bedal Alen, y déjalo escapar.',
                     'Suerte con eso.', '¡Muerte al Imperio!', '¿Recordarte qué?'):
            self.assertFalse(choice(line), line)

    def test_an_infinitive_as_the_subject_passes(self) -> None:
        self.assertFalse(choice('Liberar a una vampira es mala idea.',
                                'Freeing a vampire is a bad idea.'))
        self.assertTrue(choice('Liberar a la vampira.', 'Free the vampire.'))

    def test_a_name_that_opens_both_texts_passes(self) -> None:
        self.assertFalse(choice('Nerevar sigue fuerte.', 'Nerevar remains strong.'))
        self.assertFalse(choice('¡Zenithar te maldecirá!', 'Zenithar will curse you!'))

    def test_only_a_line_of_dialogue_is_read(self) -> None:
        self.assertFalse(choice('Continuar', record='Script:x'))


class MarksTest(unittest.TestCase):
    def test_the_fixed_lines_pass(self) -> None:
        for line in ('¿Y quién eres tú? Hice algo terrible. ¿Puedes...? ¡Cuidado! ¡Detrás de ti!',
                     '¿Por qué estás...? Espera. ¡¿Eso es un ejemplar de "Secretos"?!',
                     '*Hipo*... ¿Qué fue eso? ¿Quién...? *hipo* ¿Quién anda ahí?',
                     '¡¡¡¡¡¡AAAAAAAUUUUUUGGGGHHHHHH!!!!!',
                     'Buen tiempo, ¿verdad?'):
            self.assertEqual(marks(line), [], line)

    def test_the_old_lines_fail(self) -> None:
        self.assertEqual([w for w, _ in marks('Hice algo terrible. ¿Puedes... ¡Cuidado! ¡Detrás de ti!')],
                         ['¿ not closed'])
        self.assertEqual([w for w, _ in marks('¿Por qué estás... Espera. ¡¿Eso es?!')],
                         ['¿ not closed'])
        self.assertEqual([w for w, _ in marks('¿Quién... *hipo* ¿Quién anda ahí?')],
                         ['¿ not closed'])
        self.assertEqual([w for w, _ in marks('AAAAAAARRRRRRGGGG!!!!!!')], ['! not opened'])

    def test_a_line_break_does_not_end_a_sentence_but_a_blank_line_does(self) -> None:
        verse = '¿Cuánto tiempo, bajo nubes rojas,<BR>\r\nDeben arder las hogueras?<BR>\r\n<BR>\r\n'
        self.assertEqual(marks(verse), [])
        self.assertEqual([w for w, _ in marks('¿Cuánto tiempo<BR>\r\n<BR>\r\nDeben arder?')],
                         ['¿ not closed', '? not opened'])

    def test_a_format_placeholder_is_no_sentence_end(self) -> None:
        self.assertEqual(marks('¿Te gustaría donar %.0f y recibir una bendición?'), [])


class SpacesTest(unittest.TestCase):
    def test_a_double_space_the_english_lacks(self) -> None:
        self.assertEqual(rules('Esta palanca no  puede ser usada.',
                               'This lever cannot be used.'), ['spaces'])

    def test_sentence_spacing_copied_from_the_english_passes(self) -> None:
        self.assertEqual(rules('Fin.  Otra frase.  Y otra.', 'End.  Another.'), [])

    def test_a_double_space_after_a_word_needs_one_in_the_english(self) -> None:
        self.assertEqual(rules('Fin.  Una no  frase.', 'End.  Another.'), ['spaces'])
        self.assertEqual(rules('Una no  frase.', None), ['spaces'])
        self.assertEqual(rules('Fin.  Otra.', None), [])

    def test_invisible_characters(self) -> None:
        self.assertEqual(rules('Sym­machus'), ['invisible'])
        self.assertEqual(rules('armero: —¿Y de quién era?'), ['invisible'])


class MarkupTest(unittest.TestCase):
    def test_curly_and_angle_quotes(self) -> None:
        self.assertEqual(rules('dijo fue “castillo” y «Xen».'), ['quotes'] * 4)
        self.assertEqual(rules("dijo fue 'castillo' y \"Xen\"."), [])

    def test_double_hyphen_but_not_a_separator(self) -> None:
        self.assertEqual(rules('que desperdiciaste -- es un pecado.'), ['dashes'])
        self.assertEqual(rules('corazón.\r\n----------\r\nEn un tiempo'), [])

    def test_magicka_mid_sentence(self) -> None:
        self.assertEqual(rules('impide al objetivo regenerar Magicka al dormir.'), ['magicka'])
        self.assertEqual(rules('Magicka al dormir. ¿Magicka? "Magicka"'), [])
        self.assertEqual(rules('regenerar magicka al dormir.'), [])

    def test_member_nouns_mid_sentence(self) -> None:
        self.assertEqual(rules('acabar con un cubil de Nigromantes conocido'), ['member'])
        self.assertEqual(rules('Templo: Nigromante en Mawia. Nigromante, no.'), [])
        self.assertEqual(rules('sacar a los nigromantes de las ruinas'), [])

    def test_single_quotes(self) -> None:
        self.assertEqual(rules("Él dijo:<BR>'Abajo te llevo ahora mismo.'"), ['single-quotes'])
        self.assertEqual(rules("—Abajo te llevo ahora mismo."), [])
        # Short spans are nicknames or quoted words; apostrophes open none.
        self.assertEqual(rules("'Diez-Lenguas' Weerhat vive en Ald'ruhn con M'aiq."), [])
        # An apostrophe inside a word may stand inside the span.
        self.assertEqual(rules("Dijo: 'Nos vemos en Ald'ruhn mañana.'"), ['single-quotes'])
        # Nested in a double quote.
        self.assertEqual(rules("Leyó: \"y dijo 'que esto te alcance pronto' al final\"."), [])
        # A line's text too, but never a script literal or a name.
        line = "'¡Qué seco estoy... nadie lo sabe...!' ¡OYE!"
        self.assertEqual([p.rule for p in problems_of(Text('DialogueInfo:1', 'text', line, None))],
                         ['single-quotes'])
        for field in ('script_text:script[0]', 'name'):
            self.assertEqual(problems_of(Text('DialogueInfo:1', field, line, None)), [])

    def test_breeds(self) -> None:
        self.assertEqual(rules('los Cathay-raht son grandes'), ['breed'])
        self.assertEqual(rules('los grandes Tigre-Senche.'), ['breed'])
        self.assertEqual(rules('Cathay-raht, dagi y alfiq. —Ohmes, dijo.'), [])
        # The "-Raht" half is lower case even where the sentence starts.
        self.assertEqual(rules('—Cathay-Raht —gimió.'), ['breed'])
        self.assertEqual(rules('los cathay-Raht'), ['breed'])
        # One finding for one word, not one per pattern.
        self.assertEqual(rules('los Cathay-Raht'), ['breed'])
        # A quote is a start only after a start.
        self.assertEqual(rules('conocidos como "Alfiq" en'), ['breed'])
        self.assertEqual(rules('Dijo: "Alfiq, ven."'), [])
        # A word after a closing quote is no sentence start.
        self.assertEqual(rules('los "hombres jaguar" cathay-raht'), [])
        self.assertEqual(rules('los "hombres jaguar" Cathay-raht'), ['breed'])

    def test_class_words(self) -> None:
        self.assertEqual(rules('la torre estaría plagada de Daedra.'), ['daedra'])
        self.assertEqual(rules('los Príncipes Daedra y los Aedra'), ['daedra', 'daedra'])
        self.assertEqual(rules('una armadura Daédrica, un yelmo Aédrico'), ['daedra', 'daedra'])
        # A link marker is no start; a sentence start keeps the capital.
        self.assertEqual(rules('a manos de los @Daedra#.'), ['daedra'])
        self.assertEqual(rules('[El Daedra habla.]'), ['daedra'])
        self.assertEqual(rules('Daedra y aedra. ¿Aedra? —Daédrico, dijo.'), [])
        self.assertEqual(rules('los aedra y los daedra, un arma daédrica'), [])
        # A quoted title or word keeps its capital.
        self.assertEqual(rules('el libro "Aedra y daedra" dice'), [])
        # A kept name keeps it; a creature name is another word.
        self.assertEqual(rules('en la Posada del Daedra Muerto.'), [])
        self.assertEqual(rules('un Daedroth y un Anhaedra'), [])

    def test_honorifics(self) -> None:
        self.assertEqual(rules('¿Qué pasa, Muthsera?'), ['honorific'])
        self.assertEqual(rules('que el Muthsera Rovone Arvel ha vendido'), ['honorific'])
        self.assertEqual(rules('Sí, Serjo. Disculpe, Kena.'), ['honorific', 'honorific'])
        self.assertEqual(rules('Muthsera Velanda firma. ¿Serjo?'), [])

    def test_honorifics_before_a_name(self) -> None:
        # DECISIONS 378: lower case before a name too, as alone.
        self.assertEqual(rules('habla con Serjo Avon Oran, y con Kena Gafrisi.'),
                         ['honorific', 'honorific'])
        self.assertEqual(rules('Y saluda de mi parte a Sera Synnolian.'), ['honorific'])
        # DECISIONS 379: "sedura" follows the same rule.
        self.assertEqual(rules('Va dirigida a Sedura Iachilla Xyr. Sí, Sedura.'),
                         ['honorific', 'honorific'])
        self.assertEqual(rules('Mi señor, sedura kena Telvanni Hordalf Xyr. —Sedura, antes.'), [])
        self.assertEqual(rules('habla con serjo Avon Oran, y con kena Gafrisi.'), [])
        self.assertEqual(rules('saluda a sera Synnolian. Sera es otra palabra aquí: la Sera.'), [])
        # DEC-0378: the male "ser" too; only its capital is found, since
        # the lower-case title reads as the verb.
        self.assertEqual(rules('Sí, Ser %PCName. Donde Ser Ralen murió.'),
                         ['honorific', 'honorific'])
        self.assertEqual(rules('Sí, ser %PCName. Ser Ralen murió. Debes de ser Ralen.'), [])

    def test_numbers(self) -> None:
        # DECISIONS 217: four digits bare, five or more grouped by a plain space.
        self.assertEqual(rules('Pagó 1.000 septims, luego 2,500 y al final 30000 de oro.'),
                         ['numbers'] * 3)
        self.assertEqual(rules('Cuesta 1 000 de oro.'), ['numbers'])
        self.assertEqual(rules('Cuesta 1000 de oro, 30 000 de oro o 1 000 000; el año 2920, '
                               'la era 3E 427, 3.5 kilos.'), [])
        self.assertEqual(rules('<FONT COLOR="000000" SIZE="3">Texto'), [])

    def test_a_web_address_is_no_prose(self) -> None:
        # TOOL-0772: an address's digits, points, "?" and "--" are not prose.
        self.assertEqual(rules('Versión 5.0.7\r\n\r\nhttps://www.nexusmods.com/morrowind/mods/60800'), [])
        self.assertEqual(rules('¿Has visto https://example.com/a--b?id=12345&Magicka=1?'), [])
        self.assertEqual(rules('Mira http://example.com/60800. Cuesta 30000 de oro.'), ['numbers'])
        self.assertEqual(rules('¿Has visto https://example.com/60800?'), [])
        self.assertEqual(rules('Has visto https://example.com/60800?'), ['marks'])
        self.assertEqual(marks('Ver https://example.com</FONT>¿Vienes ahora?'), [])

    def test_gold(self) -> None:
        # DECISIONS 60, 151: a digit sum of gold is "N de oro".
        self.assertEqual(rules('Te doy 500 monedas de oro y 20 piezas de oro.'), ['gold'] * 2)
        self.assertEqual(rules('Te doy 500 de oro; cincuenta monedas de oro.'), [])

    def test_months(self) -> None:
        # DECISIONS 143: the sMonth capitals, where the English names a month.
        self.assertEqual(rules('el 3 de Caída de la escarcha', "3 Frostfall"), ['months'])
        self.assertEqual(rules('el 3 de caída de la escarcha', None), ['months'])
        self.assertEqual(rules('el 3 de Caída de la Escarcha', "3 Frostfall"), [])
        self.assertEqual(rules('la maza y el lucero del alba', 'the mace and the morningstar'), [])
        self.assertEqual(rules('el tamaño medio', None), [])

    def test_lord(self) -> None:
        self.assertEqual(rules('mata a Raynasa Rethan, la nueva Lord Hlaalu.'), ['lord'])
        self.assertEqual(rules('que ofendió a un Lord Redoran. Y el Lord Brinne.'),
                         ['lord', 'lord'])
        self.assertEqual(rules('la torre del Lord-mago Telvanni, consejero y Lord-mago.'),
                         ['lord', 'lord'])
        self.assertEqual(rules('Habla con Lord Brinne, el lord Telvanni de mayor rango. '
                               'Sirve al Lord Loco y a la Madre, el Lord y el Mago; mi Lord Dagoth; '
                               'la reencarnación de Lord Indoril Nerevar.'), [])

    def test_a_mod_line_reads_its_markers_as_names(self) -> None:
        """Intent: a mod layer's line is read as the window draws it, as
        core's lines are (tools/checks/spell.py#record_texts).
        Why it exists: C3 and C5 put markers in TR's lines; "Lord Indoril
        @Nerevar# renacido" read as a house rank, since "@" is no capital.
        Scenario: the marked title passes; a marked article before "Lord"
        still fails; a pseudo-asterisk is no character; a script literal and
        a Voice subtitle, which draw their marks, keep them (Codex review)."""
        from types import SimpleNamespace
        from unittest import mock
        from tools.mods import store
        line = ('DialogueInfo', 'topic', 'i')
        own = [store.OwnText('DialogueInfo:i', line, 'text', es, 'x') for es in (
            'tan caballero como yo soy Lord Indoril @Nerevar# renacido.',
            'Y @el Lord# Brinne.', 'Tu @premio\x7f# y más.')]
        own.append(store.OwnText('DialogueInfo:i', line, 'script_text:literal',
                                 'yo soy Lord Indoril @Nerevar#.', 'x'))
        own.append(store.OwnText('DialogueInfo:v', ('DialogueInfo', 'hello', 'v'), 'text',
                                 'yo soy Lord Indoril @Nerevar#.', 'x'))
        records = [('p', '', {'type': 'Dialogue', 'id': 'Topic', 'dialogue_type': 'Topic'}),
                   ('p', '', {'type': 'Dialogue', 'id': 'Hello', 'dialogue_type': 'Voice'})]
        with mock.patch.object(typography.cell_table, 'texts', return_value=[]), \
                mock.patch.object(typography, 'tree'), \
                mock.patch.object(store, 'read', return_value=SimpleNamespace(records=records)), \
                mock.patch.object(store, 'own_texts', return_value=own), \
                mock.patch.object(store, 'own_english', return_value=[(o, None) for o in own]):
            found = [(t.field, t.es, [p.rule for p in problems_of(t)])
                     for t in typography.mod_texts('mod')]
        self.assertEqual(found, [
            ('text', 'tan caballero como yo soy Lord Indoril Nerevar renacido.', []),
            ('text', 'Y el Lord Brinne.', ['lord']),
            ('text', 'Tu premio y más.', []),
            ('script_text:literal', 'yo soy Lord Indoril @Nerevar#.', ['lord']),
            ('text', 'yo soy Lord Indoril @Nerevar#.', ['lord'])])

    def test_a_mod_quest_name_reads_its_markers_literally(self) -> None:
        """Intent: a mod layer's quest name is read as the journal shows it,
        verbatim (tools/tree/protect.py#links_text).
        Why it exists: the store keeps no quest state, so `mod_texts` read
        every journal line with its markers as names; the build names the
        quest names (tools/mods/generate.py#quest_name_keys).
        Scenario: a quest name keeps its marks, the journal's entry loses
        them, and a journal with no marker never asks the build."""
        from types import SimpleNamespace
        from unittest import mock
        from tools.mods import generate, store
        own = [store.OwnText('DialogueInfo:q', ('DialogueInfo', 'j', 'q'), 'text',
                             'La @Casa Indoril#', 'x'),
               store.OwnText('DialogueInfo:e', ('DialogueInfo', 'j', 'e'), 'text',
                             'Me uní a la @Casa Indoril#.', 'x')]
        records = [('p', '', {'type': 'Dialogue', 'id': 'J', 'dialogue_type': 'Journal'})]

        def read(lines: list[store.OwnText]) -> list[str]:
            with mock.patch.object(typography.cell_table, 'texts', return_value=[]), \
                    mock.patch.object(typography, 'tree'), \
                    mock.patch.object(store, 'read',
                                      return_value=SimpleNamespace(records=records)), \
                    mock.patch.object(store, 'own_texts', return_value=lines), \
                    mock.patch.object(store, 'own_english',
                                      return_value=[(o, None) for o in lines]):
                return [t.es for t in typography.mod_texts('mod')]
        with mock.patch.object(generate, 'quest_name_keys',
                               return_value={('DialogueInfo', 'j', 'q')}) as asked:
            self.assertEqual(read(own), ['La @Casa Indoril#', 'Me uní a la Casa Indoril.'])
            self.assertEqual(asked.call_count, 1)
            plain = [store.OwnText('DialogueInfo:q', ('DialogueInfo', 'j', 'q'), 'text',
                                   'La Casa Indoril', 'x')]
            self.assertEqual(read(plain), ['La Casa Indoril'])
            self.assertEqual(asked.call_count, 1)

    def test_placeholders_match_the_english(self) -> None:
        # DECISIONS 86; the engine reads the name without case.
        self.assertEqual(rules('Hola.', 'Hi, %PCName.'), ['placeholders'])
        self.assertEqual(rules('Hola, %PCName, %PCRank.', 'Hi, %PCName.'), ['placeholders'])
        self.assertEqual(rules('Hola, %PCName.', 'Hi, %Pcname.'), [])
        self.assertEqual(rules('Donas %.0f de oro.', 'Donate %.0f gold?'), [])
        self.assertEqual(rules('Donas %d de oro.', 'Donate %.0f gold?'), ['placeholders'])
        self.assertEqual(rules('Hola, %PCName.', None), [])
        self.assertEqual(rules('El 50% de nada.', '50% of nothing.'), [])

    def test_letters_after_a_builtin_name_are_no_part_of_the_token(self) -> None:
        # The engine prints "%PCRaces" as the race and a letter "s".
        self.assertEqual(typography.token_parts('%PCRaces'), ('%pcrace', 's'))
        self.assertEqual(typography.token_parts('%PCNames'), ('%pcname', 's'))
        self.assertEqual(typography.token_parts('%Names'), ('%name', 's'))
        self.assertEqual(typography.token_parts('%PCRank'), ('%pcrank', ''))
        self.assertEqual(typography.token_parts('%CrimeGoldDiscount'), ('%crimegolddiscount', ''))
        self.assertEqual(typography.token_parts('%.0f'), ('%.0f', ''))
        self.assertEqual(rules('Más gente como tú, %PCRace.', 'More %PCRaces like you.'), [])

    def test_a_spanish_line_may_not_glue_letters_to_a_placeholder(self) -> None:
        self.assertEqual(rules('Más %PCRaces como tú.', 'More %PCRaces like you.'), ['glued'])
        self.assertEqual(rules('Más %PCRaces como tú.'), ['glued'])
        self.assertEqual(rules('%PCName, %PCRank. %CrimeGoldDiscount de oro.'), [])

    def test_tags_and_placeholders_on_only_one_side_still_count(self) -> None:
        self.assertEqual(rules('Hola.', 'Hi, %PCName.<BR>'), ['placeholders', 'markup'])
        self.assertEqual(rules('Hola, %PCName.<BR>', 'Hi.'), ['placeholders', 'markup'])
        self.assertEqual(rules('Hola.<BR>', 'Hi.'), ['markup'])

    def test_book_tags_match_the_english(self) -> None:
        en = '<DIV ALIGN="CENTER"><FONT SIZE="3">Title<BR>\r\n<IMG SRC="x.tga"><P>Body</FONT>'
        self.assertEqual(rules('<DIV ALIGN="LEFT"><FONT SIZE="3">Título<BR>'
                               '<IMG SRC="x.tga"><P>Cuerpo</FONT>', en), [])
        self.assertEqual(rules('<DIV ALIGN="CENTER"><FONT SIZE="3">Título<BR>\r\n'
                               '<P>Cuerpo</FONT>', en), ['markup'])

    def test_honorifics_at_a_start_or_signature_keep_the_capital(self) -> None:
        self.assertEqual(rules('Serjo Athyn Sarethi me pidió algo. Sera Synnolian también.'), [])
        self.assertEqual(rules('—Kena Warfel Tomasin —respondió Yakin.'), [])
        self.assertEqual(rules('Atentamente,<BR>\r\nSerjo Hlaalu Dram Bero'), [])

    def test_ah_stays_outside_the_question(self) -> None:
        # DEC-0841: "Ah, ¿sí?", never "¿Ah, sí?".
        self.assertEqual(rules('¿Ah, sí? Hmpf. —¿ah, no?'), ['ah-question', 'ah-question'])
        self.assertEqual(rules('Ah, ¿sí? —Ah, ¿no? ¡Ah, sí!'), [])
        # A tag question after a comma is another shape and passes.
        self.assertEqual(rules('¿Qué tal el frío?, ¿eh?'), [])

    def test_y_and_o_go_by_sound(self) -> None:
        # DEC-0384.
        for text in ('Padre y hijo.', 'La sala. Y @Ivul Hleryn# paga.', 'siete o ocho',
                     'dice "kana", o "Hoja de Revis"', 'Vino y (Ibar)'):
            with self.subTest(text=text):
                self.assertEqual(rules(text), ['conjunction'])
        for text in ('Padre e hijo.', '¿Y invocó un scrib?', 'agua y hielo', 'y Ius te lo dará',
                     'volúmenes I, II y III', 'siete u ocho', 'uno o dos', '¿Uno o...?'):
            with self.subTest(text=text):
                self.assertEqual(rules(text), [])

    def test_an_ellipsis_takes_a_space_before_the_next_word(self) -> None:
        self.assertEqual(rules('Ah...hola. Ah…hola.'), ['glued-ellipsis'] * 2)
        self.assertEqual(rules('Ah... hola. ...hola. ¿Puedes...?'), [])

    def test_a_signature_takes_a_colon(self) -> None:
        # The English "Signed," before the signer's line (TR_m3_OE_DukePermission).
        self.assertEqual(rules('Firmado,<BR>\r\n<BR>\r\nSu Excelencia Phyrios Mattimus'),
                         ['signed'])
        self.assertEqual(rules('FIRMADO, <br>\r\nJada'), ['signed'])
        self.assertEqual(rules('Firmado,\r\nLlaerusi Varith'), ['signed'])
        # A script literal writes its break escaped.
        self.assertEqual(rules('Firmado,\\nUlmon'), ['signed'])
        self.assertEqual(rules('Sello.\\nFirmado,\\nUlmon'), ['signed'])
        self.assertEqual(rules('Firmado:<BR>\r\nNethan<BR>'), [])
        self.assertEqual(rules('Firmado<BR>\r\n<BR>\r\nC. Magius'), [])
        self.assertEqual(rules('Firmado, sellado y lacrado. Y ahora, vete.'), [])

    def test_a_signature_takes_the_raya_not_a_hyphen(self) -> None:
        # DEC-0313(4): the English "-K" (sc_sjobalnote), "- Ernil"
        # (bk_notefromernil) and "-LD " before a list (bk_letterfromllaalam).
        self.assertEqual(rules('no vas a fallarme.<BR>\r\n<BR>\r\n-K<BR>\r\n<BR>'),
                         ['signature'])
        self.assertEqual(rules('¿me entiendes?<BR>\r\n<BR>\r\n- Ernil<BR>\r\n'), ['signature'])
        self.assertEqual(rules('previo pago. <p>\r\n\r\n-LD <p>\r\n\r\nTextiles - +13 % <p>'),
                         ['signature'])
        self.assertEqual(rules('Hecho.\\n-Ulmon'), ['signature'])
        self.assertEqual(rules('no vas a fallarme.<BR>\r\n<BR>\r\n—K<BR>\r\n<BR>'), [])
        # A quote's source after a spaced hyphen (bk_leaflet_false).
        self.assertEqual(rules('"Tomé poción y enfermé." - Grugbob G.<BR>\r\n"Viejos." - Daren O.'),
                         ['signature', 'signature'])
        self.assertEqual(rules('"Tomé poción y enfermé." —Grugbob G.<BR>'), [])
        # List items pass: a hyphen line next to another, a line of
        # lower-case words, a heading that ends in a colon.
        self.assertEqual(rules('Factura:<BR>\r\n<BR>\r\n-350 de oro\r\n<BR>\r\n-Gemas variadas'
                               '\r\n<BR>\r\n<BR>\r\n—R<BR>'), [])
        self.assertEqual(rules('[Santuario]\r\n- vivec\r\n- Boethiah\r\n- nuevo camino\r\n'), [])
        self.assertEqual(rules('Notas.<BR>\r\n-Publicado en el 26 3E<BR>'), [])
        self.assertEqual(rules('Testigos:<BR>\r\n- Golveso Darys:<BR>\r\nNada.'), [])
        # A spaced hyphen inside a quote, or in a ledger, is no source.
        self.assertEqual(rules('Dijo: "Ven - Ahora mismo." Y se fue.'), [])
        self.assertEqual(rules('Bienes duraderos - +15% <p>\r\nArmas - +8% <p>'), [])

    def test_another_noun_or_two_is_a_calque(self) -> None:
        # "Complete another assignment or two" (core 2818394611675938), now
        # the `or-two` row of core's calque-lexicon.tsv.
        self.assertEqual(calques('Completa otra @asignación# o dos y luego hablamos.'), ['or-two'])
        self.assertEqual(calques('Tras otro minuto o dos, por fin habló.'), ['or-two'])
        self.assertEqual(rules('Completa una o dos @asignaciones# más y luego hablamos.'), [])
        self.assertEqual(rules('Pasó un día, y otro, o dos más.'), [])
        self.assertEqual(rules('Elige uno u otro o dos de ellos.'), [])
        self.assertEqual(calques('OTRA NOCHE O DOS'), ['or-two'])
        self.assertEqual(calques('Quédate otra noche o dos más.'), ['or-two'])
        self.assertEqual(calques('completa otra @asignación# o dos antes de que piense'),
                         ['or-two'])
        # A script literal's escaped break before the phrase.
        self.assertEqual(calques('Pasa.\\notra noche o dos'), ['or-two'])
        # A choice between two things, not the calque.
        self.assertEqual(rules('Trae otras pociones o dos pergaminos.'), [])
        self.assertEqual(rules('Trae otra poción o dos pergaminos.'), [])

    def test_the_core_calque_rows_hit_and_miss(self) -> None:
        # One hit and one near miss for each row of core's table.
        for es, en, row in (
                ('Bueno, reglas son reglas.', None, 'rules-are-rules'),
                ('una @guardia rojo# que entrena', None, 'redguard-woman'),
                ('la @mercader# @guardia rojo# @Jeanne#', None, 'redguard-woman'),
                ('Aquí, toma estos 500 draques.', None, 'here-take'),
                ('¡Muere nigromante!', None, 'vocative-comma'),
                ('Bien. Gracias %PCName.', None, 'vocative-comma'),
                ('Si cae en manos equivocadas, ardemos.', None, 'wrong-hands'),
                ('Afirmó haberla logrado con éxito, sobre todo.', None, 'success-redundant'),
                ('La cama es tuya por el día.', 'The bed is yours for the day.', 'for-the-day'),
                ('¿Pero qué...? Es decir, ¡ese tipo!', 'What the -- I mean, that guy!',
                 'i-mean'),
                ('Sus seguidores lo sirven de pies y manos.', None, 'hand-and-foot'),
                ('Se hablaba a sí mismo.', None, 'talk-to-oneself'),
                ('Muchos desprecian las armas en favor de sus garras.',
                 'Many disdain weapons in favor of their claws.', 'in-favor-of'),
                ('Un hombre en mi @línea de trabajo# tiene que vivir.', None, 'line-of-work'),
                ('Quizá quieras hablar con el @archimago#.', None, 'quiza-quieras'),
                ('¿O quizás quieres saber más?', None, 'quiza-quieras'),
                ('Tal vez quieras @preguntarle# a Hasphat.', None, 'quiza-quieras'),
                ('Pero a lo mejor quieres volver más tarde.', None, 'quiza-quieras'),
                ('Nos vemos de vuelta en la oficina.', "I'll see you back at the office.",
                 'see-you-back'),
                ('Soy una herrera. Hago y reparo armas.', None, 'article-trade'),
                ('Solo soy un @escriba#.', None, 'article-trade'),
                ('"Eres un altmer. Llevas túnica."', None, 'article-trade'),
                ('Prefiero morir antes que volver a ser un esclavo.', None, 'article-trade'),
                ('Sigo siendo una esclava, pero al menos como.', None, 'article-trade'),
                ('¿Yo? Solo soy un cantinero.', None, 'article-trade'),
                ('En vida fui un Boyante Armiger, un gallardo guerrero-poeta.', None,
                 'article-trade'),
                ('Soy una lord-maga.', None, 'article-trade'),
                ('Solo soy un miembro.', None, 'article-trade'),
                ('Vaya. Eres un Telvanni, pero has hecho justicia.', None, 'article-trade'),
                ('Soy una redoran.', None, 'article-trade'),
                ('Eres un %PCRank de la @Casa Redoran#.', None, 'article-rank'),
                ('Ahora eres un %NextPCRank del Gremio.', None, 'article-rank'),
                ('Lleva el sigilo de su casa.', 'He bears the sigil of his house.',
                 'sigil-sigilo'),
                ('Iba camino de @Caldera# cuando la conocí.', None, 'camino-de'),
                ('Se rumorea que iba camino de @Gnaar Mok#.', None, 'camino-de'),
                ('Lo vieron por última vez camino de Maelkashishi.', None, 'camino-de'),
                ('Tengo un barco de leche camino de Elsweyr.', None, 'camino-de'),
                ('Casi todos los nórdicos andan demasiado ocupados.', 'Most Nords are too busy.',
                 'most-casi'),
                ('Conozco estas montañas mejor que casi nadie.',
                 'I know these mountains better than most.', 'most-casi'),
                ('Casi ninguna sede de gremio está bajo tierra.',
                 "Most guildhalls aren't underground.", 'most-casi'),
                ('Paso casi todo el tiempo reparando barcos.',
                 'I spend most of my time repairing ships.', 'most-casi'),
                ('Casi toda la actividad del pueblo pasa por la taberna.',
                 'Most local affairs are conducted at the tavern.', 'most-casi'),
                ('Casi todos los @asuntos# pasan por su vocal.',
                 'Most business goes through his mouth.', 'most-casi')):
            self.assertEqual(calques(es, en), [row], es)
        for es, en in (
                ('Bueno, las reglas son las reglas.', None),
                ('Sus agentes son agentes del rey.', None),
                ('Si cae en malas manos, ardemos.', None),
                ('Terminó con éxito.', None),
                ('Cumpliste con éxito la tarea.', None),
                ('Ardo por el día en que vuelva.', 'I burn for the day when he returns.'),
                ('La cama es tuya por el día.', 'The bed is yours by day.'),
                ('Busca dónde estuvo, es decir, qué le pasó.', 'Find where he was, I mean, what '
                 'happened.'),
                ('Es decir, la ciudad.', 'That is, the city.'),
                ('Lo ataron de pies y manos.', None),
                ('Hablaba consigo mismo.', None),
                ('Perdió su poder en favor de la Casa Hlaalu.',
                 'It lost its power to House Hlaalu.'),
                ('Abdicó en favor de su hija.', 'He abdicated in favor of his daughter.'),
                ('Un hombre de mi @oficio# tiene que vivir.', None),
                ('Deberías hablar con el @archimago#.', None),
                ('Quizá quiera unirse a nuestra familia.', None),
                ('O tal vez quieras tareas especiales.', None),
                ('Nos vemos de vuelta en la oficina.', 'Back at the office, we meet.'),
                ('Nos vemos en la oficina.', "I'll see you back at the office."),
                ('Soy herrera.', None),
                ('Eres un forastero.', None),
                ('Aún no eres un vampiro.', None),
                ('De esto estoy seguro: no soy un khajiita.', None),
                ('Soy un elfo del bosque, no un khajiita.', None),
                ('Soy un mercader de paso.', None),
                ('Eres buena gente, para ser un elfo oscuro.', None),
                ('Solo soy un miembro de bajo rango.', None),
                ('Eres un miembro ejemplar de nuestra comunidad.', None),
                ('Sigo siendo una Redoran orgullosa.', None),
                ('Luchas bien para ser un Redoran.', None),
                ('Eres %PCRank de la Casa Redoran.', None),
                ('No tengo tareas para un %PCRank.', None),
                ('No eres un %PCRank, sino un %NextPCRank.', None),
                ('Avanzó con sigilo.', 'He crept forward.'),
                ('Avanzó con sigilo.', None),
                ('Lleva el emblema de su casa.', 'He bears the sigil of his house.'),
                ('Iba rumbo a @Caldera#.', None),
                ('Toma el camino de la derecha.', None),
                ('El camino de la astucia es la anticipación.', None),
                ('Ábrelo a un día de camino de la Torre de Cristal.', None),
                ('Queda de camino de aquí a Narsis.', None),
                ('Emprendió el lento camino de regreso a la cueva.', None),
                ('Deja que siga el sagrado Camino de Veloth.', None),
                ('Vas camino de perder mi confianza.', None),
                ('Usó el shehai, o "camino de la espada".', None),
                ('Antes de ponerse en camino de nuevo, habló.', None),
                ('Encontró camino de vuelta a casa.', None),
                ('Conozco a casi todo el mundo en la ciudad.', 'I know most everyone in town.'),
                ('Casi todas las aldeas tienen un santuario.', 'Almost every village has a shrine.'),
                # A field that says "nearly" anywhere is skipped whole: a known limit.
                ('Casi todos huyeron; la mayoría volvió.', 'Nearly all fled; most came back.'),
                ('Pasa casi todo el día fuera.', 'He is away most of the time.'),
                ('Hunding pasaba casi todo el tiempo fuera.', 'Hunding was away most of the time.'),
                ('La provincia estaba casi toda tierra adentro.',
                 'The province was largely land-locked.'),
                ('Casi todos lo admiran.', 'He is the most admired man in town.'),
                ('Casi todos los guardias le son leales.', 'The guards are most loyal to him.'),
                ('Casi todos están de acuerdo.', 'At most, three agree.'),
                ('Casi todos los días voy al mercado.', 'Most likely I go to the market.'),
                ('La mayoría de los nórdicos andan demasiado ocupados.', 'Most Nords are too busy.'),
                ('Casi todos los nórdicos andan ocupados.', None)):
            self.assertEqual(calques(es, en), [], es)

    def test_a_row_with_an_english_pattern_needs_that_english(self) -> None:
        row = typography.Calque('day', re.compile(r'por el día'), re.compile(r'for the day'), 'n')
        bare = typography.Calque('hands', re.compile(r'manos equivocadas'), None, 'n')

        def found(es: str, en: str | None) -> list[str]:
            return [p.snippet.split()[0] for p in problems_of(Text('Book:b', 'text', es, en),
                                                              [row, bare])]
        self.assertEqual(found('Tuya por el día.', 'Yours for the day.'), ['day'])
        self.assertEqual(found('Tuya por el día.', 'Yours by day.'), [])
        # A text with no English never meets a row that names one.
        self.assertEqual(found('Tuya por el día.', None), [])
        self.assertEqual(found('Tuya por el día.', ''), [])
        # A row with no English pattern reads any text, English or none.
        self.assertEqual(found('En manos equivocadas.', None), ['hands'])
        self.assertEqual(found('En manos equivocadas.', 'In the wrong hands.'), ['hands'])
        # The markers are dropped before the match.
        self.assertEqual(found('En @manos# equivocadas.', None), ['hands'])

    def test_lake_and_river_before_a_name_are_lower_case(self) -> None:
        # DEC-0840: the generic word before a name that stands alone.
        self.assertEqual(rules('en la orilla norte del Lago Amaya, rumbo a Pelagiad.'),
                         ['lake-river'])
        self.assertEqual(rules('desde el Río Thirr hasta los Ríos Kanit y Pryai'),
                         ['lake-river', 'lake-river'])
        self.assertEqual(rules('en la orilla norte del lago Amaya y el río Thirr.'), [])
        # A sentence start, a heading after a tag and a name after "de" pass.
        self.assertEqual(rules('Lago Coronati, Morrowind<BR>\r\nVivec miró. Río Thirr arriba.'), [])
        self.assertEqual(rules('el Río de la Plata'), [])
        # The other generics follow ("el monte Kand", "las islas Dellese").
        self.assertEqual(rules('al pie del Monte Kand, cerca de la @Cueva Koal# y las Islas Dellese'),
                         ['lake-river', 'lake-river', 'lake-river'])
        self.assertEqual(rules('la Bahía Iliac, el Mar Abeceano, las Montañas Moesring, el Valle '
                               'Nibenay, el Cabo Percar, el Bosque Vorndgad y el Pantano Dasek'),
                         ['lake-river'] * 7)
        self.assertEqual(rules('al pie del monte Kand, cerca de la @cueva Koal#'), [])
        # A kept name passes: a describing name, a province, a larger name,
        # and no place at all; the generic after it is still read.
        self.assertEqual(rules('la Montaña Roja, el Mar Interior, las Islas Ascadian, la Costa '
                               'Amarga, las Montañas Cola de Dragón, la Isla Summerset, las Islas '
                               'Telvanni, la Compañía de la Bahía Zafirbel, la Compañía del Río '
                               'Bjoulsae, el Río Avaro, un tratado de Mar Bekorithi'), [])
        self.assertEqual(rules('desde la Montaña Roja hasta el Monte Kand'), ['lake-river'])
        # A kept word in another name is no kept name.
        self.assertEqual(rules('la Montaña Interior y la Isla Roja'), ['lake-river', 'lake-river'])
        # A label keeps its capitals: a name, a topic id, a cell name.
        for record, field in (('Book:b', 'name'), ('Dialogue:Lago Andaram', 'id'),
                              ('Cell:Campamento del Río Narus', 'name')):
            self.assertEqual(problems_of(Text(record, field, 'Campamento del Río Narus', None)),
                             [])


class LayerTest(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.tree = build(self.root, Declared('core', masters=['M'], plugins=[('core', 'M')]))
        self.plugin = self.tree.plugin_dirs('core')[0]

    def run_check(self) -> tuple[list[str], list[str]]:
        with layout.override(self.tree):
            left, stale, _ = typography.check('core')
        return [p.line() for p in left], [r.shown() for r in stale]

    def test_script_literals_pair_with_the_english_script(self) -> None:
        write(self.tree.english('M'), json.dumps([
            {'type': 'Script', 'id': 's', 'text': 'MessageBox "End.  Next."'}]))
        write(self.plugin / '01_Script.json', json.dumps([
            {'type': 'Script', 'id': 's', 'text': 'MessageBox "Fin.  Luego."\r\n'
                                                  'MessageBox "AAARGH!!"'}]))
        left, _ = self.run_check()
        self.assertEqual(left, ["typography: marks Script:s text:script[1]: ! not opened 'AAARGH!!'"])

    def test_aligned_english_explains_book_spacing(self) -> None:
        write(self.tree.aligned('core'),
              'type\tid\tfield\ten\tes\n' 'Book\tb\ttext\tEnd.  Next.\tFin.  Luego.\n'
              'Book\tc\ttext\tEnd. Next.\tFin.  Luego.\n')
        write(self.plugin / '01_Book.json', json.dumps([
            {'type': 'Book', 'id': 'b', 'name': 'B', 'text': 'Fin.  Luego.'},
            {'type': 'Book', 'id': 'c', 'name': 'C', 'text': 'Fin.  Luego.'}]))
        left, _ = self.run_check()
        self.assertEqual(left, ["typography: spaces Book:c text: 'Fin.  Luego.'"])

    def test_a_reused_info_id_pairs_with_the_english_of_its_own_topic(self) -> None:
        # DECISIONS 45: one INFO id under two topics; each copy pairs with
        # its own topic's English, so neither reports a placeholder change.
        write(self.tree.aligned('core'),
              'type\tid\tfield\ten\tes\tmatch\ttopic\n'
              'DialogueInfo\ti\ttext\tHi, %PCName.\tHola, %PCName.\tid\tuno\n'
              'DialogueInfo\ti\ttext\tBye.\tAdiós.\tid\tdos\n')
        write(self.plugin / '01_Dialogue' / '0001_uno.json', json.dumps([
            {'type': 'Dialogue', 'id': 'uno'},
            {'type': 'DialogueInfo', 'id': 'i', 'text': 'Hola, %PCName.'}]))
        write(self.plugin / '01_Dialogue' / '0002_dos.json', json.dumps([
            {'type': 'Dialogue', 'id': 'dos'},
            {'type': 'DialogueInfo', 'id': 'i', 'text': 'Adiós, %pcname.'}]))
        left, _ = self.run_check()
        self.assertEqual(left, ['typography: placeholders DialogueInfo:i text: added %pcname'])

    def test_l10n_values_are_read_strictly(self) -> None:
        write(self.tree.place('core', 'l10n') / 'OMWEngine' / 'es.yaml',
              'Confirm: "Esto cambiará.  ¿Quieres continuar?"\n# x:  "a  b"\n')
        left, _ = self.run_check()
        self.assertEqual(len(left), 1)
        self.assertIn('spaces l10n:OMWEngine/Confirm value', left[0])

    def test_a_keep_row_excuses_its_rule_and_a_stale_row_is_reported(self) -> None:
        write(self.plugin / '01_Book.json', json.dumps([
            {'type': 'Book', 'id': 'b', 'name': 'B', 'text': '“Sí”, dijo.'}]))
        write(self.tree.place('core', 'typography-keep'),
              '# rule\trecord\tnote\nquotes\tBook:b\tpending\nmarks\tBook:b\tnothing\n')
        left, stale = self.run_check()
        self.assertEqual(left, [])
        self.assertEqual(stale, ['marks Book:b'])

    def test_a_calque_row_is_read_and_a_calque_keep_row_excuses_it(self) -> None:
        write(self.tree.place('core', 'calque-lexicon'),
              '# a comment\nid\tpattern\tenglish\tnote\n'
              'wrong-hands\t(?i)\\bmanos equivocadas\\b\t\ten malas manos\n')
        write(self.plugin / '01_Book.json', json.dumps([
            {'type': 'Book', 'id': 'b', 'name': 'B', 'text': 'En @manos# equivocadas.'},
            {'type': 'Book', 'id': 'c', 'name': 'C', 'text': 'En manos equivocadas.'}]))
        write(self.tree.place('core', 'typography-keep'),
              '# rule\trecord\tnote\ncalque\tBook:c\ta quoted English speaker\n')
        left, stale = self.run_check()
        self.assertEqual(left, ["typography: calque Book:b text: wrong-hands 'En manos equivocadas.'"])
        self.assertEqual(stale, [])

    def test_a_bad_calque_row_fails_with_its_id(self) -> None:
        write(self.tree.place('core', 'calque-lexicon'),
              'id\tpattern\tenglish\tnote\nbroken\t(?i)manos (\t\tnote\n')
        with self.assertRaisesRegex(ValueError, 'row broken'):
            self.run_check()


class ModLexiconTest(unittest.TestCase):
    """A mod layer's own `calque-lexicon` rows join its parents' in the
    check and in the mod batch apply alike (tools/mods/batch.py#typography_problems)."""

    def test_a_mod_row_counts_in_the_batch_apply_too(self) -> None:
        from tools.mods import batch as mod_batch
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        tree = build(Path(temp.name), Declared('core', masters=['M'], plugins=[('core', 'M')]),
                     Declared('tr', parent='core', mod='TR.esm'))
        write(tree.place('core', 'calque-lexicon'),
              'id\tpattern\tenglish\tnote\nwrong-hands\tmanos equivocadas\t\ten malas manos\n')
        write(tree.place('tr', 'calque-lexicon'),
              'id\tpattern\tenglish\tnote\nfor-the-day\tpor el día\t\tpor hoy\n')
        with layout.override(tree):
            rows = typography.calque_rows('tr')
            self.assertEqual([row.id for row in rows], ['wrong-hands', 'for-the-day'])
            self.assertEqual([row.id for row in typography.calque_rows('core')], ['wrong-hands'])
            found = mod_batch.typography_problems('Book:b', 'text', 'Tuya por el día.',
                                                  'Yours for the day.', None, rows)
        self.assertEqual(len(found), 1)
        self.assertIn('calque Book:b text: for-the-day', found[0])


if __name__ == '__main__':
    unittest.main()
