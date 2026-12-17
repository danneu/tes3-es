import contextlib
import io
import json
import re
import shutil
import tempfile
import unittest
from collections.abc import Mapping
from pathlib import Path
from unittest import mock

import mod_fixture as fx
from fixture_layers import Declared, build, write
from tools import layout
from tools.checks import link_oracle as check
from tools.checks import cache, runner
from tools.links import link_oracle, markup
from tools.mods import merge
from tools.tree import protect, split

ROOT = layout.tree().root
HAVE_ENGINE = ((ROOT / link_oracle.REFERENCE / link_oracle.ENGINE_SOURCES[0]).is_file()
               and any(shutil.which(name) for name in link_oracle.COMPILERS))
NEEDS = 'needs references/openmw (just fetch-references) and a C++ compiler (nix develop)'

Plain = tuple[int, int, str]


def engine(ids: list[str], texts: list[str], forms: Mapping[str, str] | None = None) -> list[list[Plain]]:
    """What the engine acts on in each text, every id being a live topic."""
    topics = {protect.engine_fold(name) for name in ids}
    found = link_oracle.engine_matches(ids, forms or {}, texts)
    return [[(begin, end, topic) for begin, end, topic, _ in link_oracle.acted_on(matches, topics)]
            for matches in found]


def copy(ids: list[str], texts: list[str], forms: Mapping[str, str] | None = None) -> list[list[Plain]]:
    trie = protect.build_trie(ids)
    return [protect.hyperlinks(text, trie, forms or {}) for text in texts]


@unittest.skipUnless(HAVE_ENGINE, NEEDS)
class EngineMatchesTest(unittest.TestCase):
    """What OpenMW's own matcher answers, through the driver."""

    def test_a_capital_outside_a_to_z_matches_only_itself(self) -> None:
        # Intent: the engine, not our copy of it, says which case links.
        # Why it exists: release 0.0.9 shipped the id "Órdenes" under lines
        # that said "órdenes"; the copy folded "Ó" and every check passed.
        found = link_oracle.engine_matches(
            ['órdenes', 'Columbrete-Élfico'], {},
            ['Discutamos tus órdenes.', 'Órdenes nuevas.',
             'Un COLUMBRETE-Élfico.', 'Un columbrete-élfico.'])
        self.assertEqual(found, [[(15, 22, 'órdenes', False)], [],
                                 [(3, 20, 'columbrete-Élfico', False)], []])

    def test_an_explicit_link_spans_its_marks_in_characters(self) -> None:
        # The engine answers in bytes; "Ó" is two of them and one character.
        found = link_oracle.engine_matches(
            ['órdenes'], {'Órdenes': 'órdenes'}, ['Así: @Órdenes# del capitán.'])
        self.assertEqual(found, [[(5, 14, 'órdenes', True)]])

    def test_an_id_matches_whatever_its_record_type(self) -> None:
        # The engine seeds every Dialogue record, a Voice id like "Alarm"
        # too (DialogueManager::getKeywordSearch). The driver is handed ids,
        # never the copy's notion of a topic (plan/261113-1855/D1).
        self.assertEqual(engine(['Alarm'], ['Suena la alarma.']), [[(9, 14, 'alarm')]])

    def test_a_match_that_names_no_live_topic_is_not_acted_on(self) -> None:
        # The matcher answers for a mark naming nothing and for a Voice id;
        # the engine teaches neither. The Voice id still takes the span of
        # the topic "ala" under it, so that topic is missing, as in the game.
        found = link_oracle.engine_matches(
            ['Alarm', 'ala', 'vivec'], {}, ['Una @marca# de Vivec.', 'Suena la alarma.'])
        self.assertEqual(found, [[(4, 11, 'marca', True), (15, 20, 'vivec', False)],
                                 [(9, 14, 'alarm', False)]])
        topics = {'ala', 'vivec'}
        self.assertEqual([link_oracle.acted_on(matches, topics) for matches in found],
                         [[(15, 20, 'vivec', False)], []])

    def test_a_mrk_keyword_beside_a_content_file_makes_a_topic_link_only_by_marker(self) -> None:
        # DEC-0720: the engine reads `<content>.mrk` (and `.top`) as the game
        # does, in Windows-1252, and seeds the topic with the keyword; the
        # copy, given the same rows, links alike.
        with tempfile.TemporaryDirectory() as folder:
            data = Path(folder)
            (data / 'TR (es).mrk').write_bytes('bebida\t~bebida~\r\nN\u00facleo\t~N\u00facleo~\r\n'
                                               .encode('cp1252'))
            (data / 'TR (es).top').write_bytes(b'bebidas\tbebida\r\n')
            ids = ['bebida', 'Núcleo', 'sanador']
            texts = ['Una bebida y un Núcleo, sanador.', 'Una @bebida#, @bebidas# y @Núcleo#.',
                     'Un ~bebida~ raro.']
            found = link_oracle.engine_matches(ids, {}, texts, loads=[(data, 'TR (es).esp')])
            topics = {protect.engine_fold(name) for name in ids}
            ours = protect.build_trie(ids, {'bebida': '~bebida~', 'Núcleo': '~Núcleo~'})
            self.assertEqual(
                [[(b, e, t) for b, e, t, _ in link_oracle.acted_on(m, topics)] for m in found],
                [protect.hyperlinks(text, ours, {'bebidas': 'bebida'}) for text in texts])
            self.assertEqual([[t for _b, _e, t, _x in m] for m in found],
                             [['sanador'], ['bebida', 'bebida', 'núcleo'], ['bebida']])

    def test_many_texts_are_answered_in_order(self) -> None:
        texts = ['Vivec.', '', 'Nada.', 'Vivec y Vivec.']
        self.assertEqual(engine(['Vivec'], texts),
                         [[(0, 5, 'vivec')], [], [], [(0, 5, 'vivec'), (8, 13, 'vivec')]])

    def test_a_text_may_hold_newlines_and_tabs(self) -> None:
        self.assertEqual(engine(['Vivec'], ['uno\nVivec\tdos\r\nVivec']),
                         [[(4, 9, 'vivec'), (15, 20, 'vivec')]])


FIXTURE_IDS = ['órdenes', 'Columbrete-Élfico', 'gremio de luchadores', 'maestro del gremio',
               'sanador', 'entrega', 'vivec']
FIXTURE_FORMS = {'Órdenes': 'órdenes', 'sanadora': 'sanador'}
FIXTURE_TEXTS = [
    'Discutamos tus órdenes.',
    'Órdenes nuevas.',
    '@Órdenes# del capitán, y más órdenes.',
    'Un Columbrete-Élfico y un columbrete-élfico.',
    'Me ascendió a maestro del Gremio de Luchadores.',
    'Habla con la sanadora, o con la @sanadora#.',
    'Sjoring Corazón-de-Vivec, el sanador.',
    'dijo "Vivec" (Vivec) [Vivec] \'Vivec\'\nVivec\tVivec',
    'Una @marca# que no nombra nada, y la entrega.',
    '',
]


@unittest.skipUnless(HAVE_ENGINE, NEEDS)
class CopyAgainstEngineTest(unittest.TestCase):
    """The Python copy answers as the engine does, and a wrong copy shows."""

    def test_the_copy_agrees_with_the_engine(self) -> None:
        self.assertEqual(copy(FIXTURE_IDS, FIXTURE_TEXTS, FIXTURE_FORMS),
                         engine(FIXTURE_IDS, FIXTURE_TEXTS, FIXTURE_FORMS))

    def planted(self) -> None:
        self.assertNotEqual(copy(FIXTURE_IDS, FIXTURE_TEXTS, FIXTURE_FORMS),
                            engine(FIXTURE_IDS, FIXTURE_TEXTS, FIXTURE_FORMS))

    def test_a_copy_that_folds_every_capital_differs(self) -> None:
        # The 0.0.9 fault, planted (plan/261113-1855/PO2).
        with mock.patch.object(protect, 'engine_fold', str.lower):
            self.planted()

    def test_a_copy_that_resolves_overlaps_leftmost_first_differs(self) -> None:
        def leftmost(matches: list[Plain], _text: str | None = None) -> list[Plain]:
            out: list[Plain] = []
            for match in matches:
                if not out or match[0] >= out[-1][1]:
                    out.append(match)
            return out
        with mock.patch.object(protect, 'resolve_overlaps', leftmost):
            self.planted()

    def test_the_longest_overlap_is_measured_in_bytes(self) -> None:
        # Why it exists: the copy measured an overlap in characters, the
        # engine in UTF-8 bytes, where "ñ" counts two (plan/261113-1855/D7).
        ids, texts = ['ññ b', 'b cde'], ['ññ b cde']
        self.assertEqual(engine(ids, texts), [[(0, 4, 'ññ b')]])
        self.assertEqual(copy(ids, texts), engine(ids, texts))

    def test_a_copy_that_misses_a_separator_differs(self) -> None:
        missing = protect.LINK_SEPARATORS.replace('[', '')
        with mock.patch.object(protect, 'SEPARATOR', re.compile('[' + re.escape(missing) + ']')):
            self.planted()


class BuildTest(unittest.TestCase):
    def test_a_missing_reference_tree_is_an_error_not_a_skip(self) -> None:
        # plan/261113-1855/D4: a check that skips the engine is how a wrong
        # copy ships.
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaisesRegex(link_oracle.OracleError, 'fetch-references'):
                link_oracle.binary(Path(folder))

    def test_an_answer_out_of_form_is_an_error(self) -> None:
        with self.assertRaises(link_oracle.OracleError):
            link_oracle.parsed(b'1\nnot a match\n', [b'x'])
        with self.assertRaises(link_oracle.OracleError):
            link_oracle.parsed(b'0\n0\n', [b'x'])


class StoreTest(unittest.TestCase):
    """The ids the engine's Dialogue store holds after a load order
    (plan/261113-1855/D6)."""

    def test_a_deleted_record_erases_its_id_and_a_later_one_makes_it_again(self) -> None:
        voice = {'type': 'Dialogue', 'id': 'Alarm', 'dialogue_type': 'Voice'}
        master = [fx.topic('Rumors'), fx.topic('Orders'), voice, fx.info('a', '', 'Text.')]
        plugin = [fx.topic('rumors', deleted=True), fx.topic('rumores'), fx.topic('ORDERS'),
                  fx.topic('Órdenes'), fx.topic('órdenes')]
        self.assertEqual(check.store([master]), {
            'rumors': ('Rumors', 'Topic'), 'orders': ('Orders', 'Topic'), 'alarm': ('Alarm', 'Voice')})
        # A record of a known id keeps the first spelling; two ids apart
        # only by a capital outside A to Z are two records.
        self.assertEqual(check.store([master, plugin]), {
            'orders': ('Orders', 'Topic'), 'alarm': ('Alarm', 'Voice'),
            'rumores': ('rumores', 'Topic'), 'Órdenes': ('Órdenes', 'Topic'),
            'órdenes': ('órdenes', 'Topic')})
        again = [fx.topic('RUMORS')]
        self.assertEqual(check.store([master, plugin, again])['rumors'], ('RUMORS', 'Topic'))


class DifferencesTest(unittest.TestCase):
    def test_an_engine_answer_unlike_the_copys_is_a_difference(self) -> None:
        # plan/261113-1855/PO6, with a stub for the engine.
        lines = [('i1', 'Tus órdenes.'), ('i2', 'Órdenes nuevas.'), ('i3', 'Nada.')]
        link = (4, 11, 'órdenes', False)
        stray = (0, 7, 'órdenes', False)
        self.assertEqual(check.differences(lines, [[link], [], []], [[link], [], []]), [])
        self.assertEqual(check.differences(lines, [[link], [], []], [[], [stray], []]), [
            "i1: OpenMW only 'órdenes' at 4 -> órdenes",
            "i2: copy only 'Órdenes' at 0 -> órdenes"])

    def test_the_runner_fails_a_difference_and_a_run_that_compared_nothing(self) -> None:
        self.assertEqual(runner.metrics('link-oracle', 'link-oracle: 0 differences, 7 lines\n', ''),
                         ({'differences': 0, 'lines': 7}, True))
        self.assertFalse(runner.metrics('pfp:link-oracle',
                                        'link-oracle: 1 differences, 7 lines\n', '')[1])
        self.assertFalse(runner.metrics('link-oracle', 'link-oracle: 0 differences, 0 lines\n',
                                        '')[1])


@unittest.skipUnless(HAVE_ENGINE, NEEDS)
class CheckTest(unittest.TestCase):
    """The check over a layer's build: a master with the Voice id "Alarm"
    and a plugin that renames the topic "orders" to "órdenes"."""

    def make(self, *lines: str, topics: tuple[str, ...] = ()) -> layout.Tree:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name).resolve()
        core = fx.core()
        said = [fx.info(f'o{n}', f'o{n - 1}' if n else '', text) for n, text in enumerate(lines)]
        core['04_Dialogue/0003_orders.json'] = [fx.topic('orders', deleted=True)]
        core['04_Dialogue/0004_órdenes.json'] = [fx.topic('órdenes'), *said]
        for n, name in enumerate(topics):
            core[f'04_Dialogue/001{n}_{name}.json'] = [fx.topic(name)]
        tree = fx.make(root, core_files=core)
        override = layout.override(tree)
        override.__enter__()
        self.addCleanup(override.__exit__, None, None, None)
        english = fx.english() + [fx.topic('orders'), fx.info('o0', '', 'Your orders.'),
                                  {'type': 'Dialogue', 'id': 'Alarm', 'dialogue_type': 'Voice'}]
        write(tree.english(fx.MASTER), json.dumps(english))
        # The engine reads the reference tree of the real checkout.
        (root / link_oracle.REFERENCE).parent.mkdir(parents=True, exist_ok=True)
        (root / link_oracle.REFERENCE).symlink_to(ROOT / link_oracle.REFERENCE)
        # And reuses its built driver: a build per fixture costs seconds.
        built = ROOT / layout.TMP / 'link-oracle'
        built.mkdir(parents=True, exist_ok=True)
        (root / layout.TMP).mkdir(exist_ok=True)
        (root / layout.TMP / 'link-oracle').symlink_to(built)
        split.join(str(tree.plugin_dirs('core')[0]), str(tree.tmp('core') / f'{fx.PLUGIN_DIR}.json'))
        # The build's `.mrk`, which the engine side reads (`loads`).
        markup.write('core', tree.out('core'))
        return tree

    def test_matching_all_texts_needs_no_speaker_filters(self) -> None:
        tree = self.make('Tus @órdenes#.', 'Más @órdenes#.')
        displayed, lines = check.copy_game(tree, 'core')
        matcher, texts = check.copy_side(tree, 'core')
        self.assertTrue(displayed.responses['órdenes'])
        self.assertFalse(matcher.responses['órdenes'])
        self.assertEqual(texts, [(line.id, line.text) for line in lines if line.text])
        for _, text in texts:
            self.assertEqual(check.copy_matches(matcher, text), check.copy_matches(displayed, text))

    def test_a_build_the_copy_reads_as_the_engine_does_passes(self) -> None:
        tree = self.make('Tus @órdenes#, y más rumores.', 'Suena la alarma.')
        found, lines = check.check(tree, 'core')
        self.assertEqual(found, [])
        # The fixture's own lines and the two here.
        self.assertGreaterEqual(lines, 2)

    def test_a_copy_that_folds_every_capital_fails_naming_the_line(self) -> None:
        tree = self.make('Tus @órdenes#.', '@Órdenes# nuevas.')
        self.assertEqual(check.check(tree, 'core')[0], [])
        with mock.patch.object(protect, 'engine_fold', str.lower):
            found, _lines = check.check(tree, 'core')
        self.assertEqual(found, ["o1: copy only '@Órdenes#' at 0 -> órdenes"])

    def test_a_voice_id_of_the_master_takes_a_topics_span(self) -> None:
        # The engine seeds every Dialogue id of the load order, the
        # master's "Alarm" too; the link checks' side holds topics only
        # and links "ala", which the game never does. Plain matching
        # needs a game with no `.mrk`, as before the flip.
        with mock.patch.object(markup, 'TRANSLATION', False):
            tree = self.make('Suena la alarma.', topics=('ala',))
            found, _lines = check.check(tree, 'core')
        self.assertEqual(found, ["o0: copy only 'ala' at 9 -> ala"])

    def test_a_layer_with_no_spoken_line_fails(self) -> None:
        self.make()
        out = io.StringIO()
        with mock.patch.object(check, 'check', return_value=([], 0)), \
                contextlib.redirect_stdout(out):
            self.assertEqual(check.main(['link_oracle', '--layer', 'core']), 1)
        self.assertIn('link-oracle: 1 differences, 0 lines', out.getvalue())


class CompanionTest(unittest.TestCase):
    def test_an_unnamed_mod_topic_still_requires_its_companion(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tree = fx.make(Path(tmp).resolve())
            mod = merge.File(fx.MOD.lower(), [], [fx.topic('unlisted')])
            with layout.override(tree), mock.patch.object(markup, 'TRANSLATION', False), \
                    mock.patch.object(markup, 'english_topics', side_effect=AssertionError):
                with self.assertRaisesRegex(link_oracle.OracleError, 'mrk is missing'):
                    check.loads(tree, 'ed', [mod])
                write(tree.out('ed') / 'Mod (es).mrk', 'unlisted\t~unlisted~\n')
                self.assertEqual(check.loads(tree, 'ed', [mod]), [(tree.out('ed'), 'Mod (es).esp')])


class DeclaredInputTest(unittest.TestCase):
    """TOOL-0728: the engine's driver reads the companion files out of the
    trace's sight, so the cache keys each one by content."""

    def test_a_rewritten_mrk_misses_the_cache(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            build(root, Declared('core', masters=['M'], plugins=[('M (es)', 'M')]),
                  Declared('ed', parent='core', mod='Mod.ESP'),
                  Declared('kid', parent='ed', mod='Kid.ESP'))
            parent = write(root / 'out/ed/Mod (es).mrk', 'old')
            own = write(root / 'out/kid/Kid (es).mrk', 'old')
            env = {'PATH': ''}
            command = ['python3', '-m', 'tools.checks.link_oracle', '--layer', 'kid']
            before = cache.declared('kid:link-oracle', root, env, command)
            self.assertIn([str(own.relative_to(root)), cache.Hashes(root).file(str(own))],
                          before['link-oracle'])
            self.assertEqual(cache.declared('kid:link-oracle', root, env, command), before)
            write(own, 'new')
            changed = cache.declared('kid:link-oracle', root, env, command)
            self.assertNotEqual(changed, before)
            write(parent, 'new')
            self.assertNotEqual(cache.declared('kid:link-oracle', root, env, command), changed)


if __name__ == '__main__':
    unittest.main()
