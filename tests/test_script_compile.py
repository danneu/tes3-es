"""The script gate (tools/checks/script_compile.py, plan/261104-2045/PO3):
real plugins handed to danmw-inspect, each Spanish record judged against
the English record it came from."""
from __future__ import annotations

import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

import mod_fixture
from fixture_esp import Dialogue, Line, Script, plugin
from fixture_layers import Declared, build, write
from tools import layout as layout_module
from tools.build import inputs
from tools.checks import cache, script_compile
from tools.mods import generate, merge
from tools.mods import source as mod_source
from tools.tree import align

HAVE_TOOL = shutil.which(script_compile.PROGRAM) is not None
SOURCES_HEADER = '\t'.join(align.SOURCES_COLUMNS) + '\n'


def dumped(records: list[Script | Dialogue | Line]) -> list[dict[str, object]]:
    """The tes3conv dump of an English plugin's records, as align writes it."""
    out: list[dict[str, object]] = [mod_fixture.header([], file_type='Esm')]
    for rec in records:
        if isinstance(rec, Script):
            out.append(mod_fixture.script(rec.id, *rec.lines))
        elif isinstance(rec, Dialogue):
            out.append(mod_fixture.topic(rec.id))
        else:
            out.append(mod_fixture.info(rec.id, rec.previous, rec.text, rec.next,
                                        script_text=rec.result))
    return out


def sources(*rows: tuple[str, str, str, str, str]) -> str:
    return SOURCES_HEADER + ''.join('\t'.join((*row, 'core')) + '\n' for row in rows)


class ParseTests(unittest.TestCase):
    def test_a_record_printed_twice_is_an_error_not_an_overwrite(self) -> None:
        line = ('{"type":"result","topic":"%s","info":"1","plugin":"p","status":"%s",'
                '"leniencies":[],"error":null}')
        outcomes = script_compile.parse([json.loads(line % t) for t in (
            ('Ébano', 'refused'), ('ébano', 'compiled'))])
        # The inspector folds ASCII alone: these are two records.
        self.assertEqual(len(outcomes), 2)
        with self.assertRaisesRegex(script_compile.InspectError, 'twice'):
            script_compile.parse([json.loads(line % t) for t in (
                ('Topic', 'refused'), ('topic', 'compiled'))])


@unittest.skipUnless(HAVE_TOOL, 'danmw-inspect is not on PATH (nix develop)')
class CoreTests(unittest.TestCase):
    """Core's build: each line traced through align's sources."""

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.tree = build(self.root, Declared('core', masters=['M'], plugins=[('M (es)', 'M')]))
        data = self.root / 'data'
        env = patch.dict(os.environ, {'MW_DATA': str(data)})
        env.start()
        self.addCleanup(env.stop)
        english: list[Script | Dialogue | Line] = [
            Script('talk', ('MessageBox "Hello"',)),
            Script('odd', ('MessageBox "Oops',)),
            Dialogue('rumors'),
            Line('a', next='x', result='ModDisposition 10'),
            Line('x', previous='a', next='y', result='ModDisposition 10'),
            Line('y', previous='x', next='n', result='ModDisposition 5'),
            # A line with no result, which the inspector leaves out.
            Line('n', previous='y'),
            # The id `x` again, in another topic, whose result is refused.
            Dialogue('kept'),
            Line('x', result='ModDisposition 10.5x')]
        plugin(data / 'M.esm', [], english)
        write(self.tree.english('M'), json.dumps(dumped(english)))
        plugin(self.tree.out('core') / 'M (es).esp', ['M.esm'], [
            Script('talk', ('MessageBox "Hola',)),
            Script('odd', ('MessageBox "Uy',)),
            Dialogue('rumores'),
            Line('A2', next='x', result='ModDisposition 1.0x'),
            Line('x', previous='A2', next='y', result='ModDisposition 1.0x'),
            Line('y', previous='x', next='yF', result='ModDisposition 5'),
            Line('yF', previous='y', next='w', result='ModDisposition 5.0x'),
            Line('w', previous='yF', next='zz', result='ModDisposition 2'),
            Line('zz', previous='w', next='q', result='ModDisposition 1'),
            Line('q', previous='zz', next='n', result='ModDisposition 1'),
            Line('n', previous='q', result='ModDisposition 1.0x'),
            Dialogue('kept'),
            Line('x', result='ModDisposition 10.5x'),
            # Two topics only `str.lower` joins, as align's sources do.
            Dialogue('Ébano'), Line('e1', result='ModDisposition 1'),
            Dialogue('ébano'), Line('e1', result='ModDisposition 1')])
        write(Path(align.sources_path(str(self.tree.aligned('core')))), sources(
            ('rumores', 'A2', 'rumors', 'a', 'topic+filters'),
            ('rumores', 'x', 'rumors', 'x', 'id'),
            ('rumores', 'y', 'rumors', 'y', 'id'),
            ('rumores', 'yF', 'rumors', 'y', 'player-sex-copy'),
            ('rumores', 'w', 'rumors', 'x', 'id'),
            ('rumores', 'w', 'kept', 'x', 'id'),
            ('kept', 'x', 'kept', 'x', 'id'),
            # An English line that is not there.
            ('rumores', 'q', 'rumors', 'gone', 'id'),
            ('rumores', 'n', 'rumors', 'n', 'id'),
            ('ébano', 'e1', 'rumors', 'x', 'id')))

    def test_a_break_the_english_lacks_fails_naming_record_and_line(self) -> None:
        problems, reported, judged = script_compile.check(self.tree, 'core')
        self.assertEqual(judged, 13)
        self.assertEqual(problems, [
            'core: Script talk: line 2: MessageBox "Hola: a string is not closed on its line',
            'core: DialogueInfo rumores/A2: line 1: ModDisposition 1.0x: a number is malformed',
            # A reused id is judged against its own topic's English line.
            'core: DialogueInfo rumores/x: line 1: ModDisposition 1.0x: a number is malformed',
            # The female copy alone breaks: its male line's English compiles.
            'core: DialogueInfo rumores/yF: line 1: ModDisposition 5.0x: a number is malformed',
            'core: DialogueInfo rumores/w: two English sources, DialogueInfo kept/x, '
            'DialogueInfo rumors/x',
            'core: DialogueInfo rumores/zz: no English source',
            'core: DialogueInfo rumores/q: its English DialogueInfo rumors/gone is no live '
            'record',
            # Its English line has no result: a broken one is not excused.
            'core: DialogueInfo rumores/n: line 1: ModDisposition 1.0x: a number is malformed',
            'core: DialogueInfo Ébano/e1: another record differs from it only in case',
            'core: DialogueInfo ébano/e1: another record differs from it only in case'])
        self.assertEqual(reported, [
            'core: Script odd: its English Script odd is refused: line 2: '
            'a string is not closed on its line',
            'core: DialogueInfo kept/x: its English DialogueInfo kept/x is refused: line 1: '
            'a number is malformed'])

    def test_the_summary_counts_problems_and_reported_records(self) -> None:
        with patch.object(script_compile, 'tree', lambda: self.tree), \
                patch('builtins.print') as shown:
            self.assertEqual(script_compile.main(['script_compile', '--layer', 'core']), 1)
        self.assertEqual(shown.call_args.args[0],
                         'script-compile: 10 problems, 2 reported, 13 judged')

    def test_a_plugin_the_tool_cannot_read_fails_the_check(self) -> None:
        (self.tree.out('core') / 'M (es).esp').unlink()
        with self.assertRaisesRegex(script_compile.InspectError, 'exited 2'):
            script_compile.check(self.tree, 'core')


class FoldTests(unittest.TestCase):
    def test_a_topic_with_an_accented_capital_meets_its_mapped_source(self) -> None:
        # A mod layer's provenance map is keyed by the mod store's fold
        # (generate.mapped_states), which leaves "É" alone; a Look folded by
        # `str.lower` missed it and read "no English source" (TOOL-0640).
        line = {'type': 'result', 'topic': 'Torre de Ébano', 'info': '7', 'plugin': 'p',
                'status': 'compiled', 'error': None}
        spanish = script_compile.parse([line])
        english = script_compile.parse([dict(line, topic='Ebon Tower')])
        source = ('result', 'ebon tower', '7')
        mapped = ('result', merge.fold('Torre de Ébano'), merge.fold('7'))
        origin = script_compile.Origin({mapped: {source}}, script_compile.by_look(english),
                                       {source: 'Journal x 10'})
        build = script_compile.Build('ed', (), frozenset({'p'}), ('ed',))
        self.assertEqual(script_compile.judge(build, spanish, lambda _look: origin),
                         ([], [], 1))

    def test_a_core_line_meets_align_s_lowered_sources(self) -> None:
        # align's sources lower each id by `str.lower` (align_layer), so
        # core's origin keys by that fold on both sides, the English too.
        line = {'type': 'result', 'topic': 'Ébano', 'info': 'É9', 'plugin': 'p',
                'status': 'compiled', 'error': None}
        spanish = script_compile.parse([line])
        english = script_compile.parse([dict(line, topic='Ebony', info='9')])
        source = ('result', 'ebony', '9')
        origin = script_compile.Origin({('result', 'ébano', 'é9'): {source}},
                                       script_compile.by_look(english), {source: 'Journal x 10'},
                                       script_compile.lowered)
        build = script_compile.Build('core', (), frozenset({'p'}), ('core',))
        self.assertEqual(script_compile.judge(build, spanish, lambda _look: origin),
                         ([], [], 1))

    def test_two_english_records_core_s_fold_joins_are_a_problem(self) -> None:
        line = {'type': 'result', 'topic': 'Ébano', 'info': '9', 'plugin': 'p',
                'status': 'compiled', 'error': None}
        spanish = script_compile.parse([line])
        english = script_compile.parse([dict(line, status='refused'),
                                        dict(line, topic='ébano')])
        source = ('result', 'ébano', '9')
        origin = script_compile.Origin({source: {source}},
                                       script_compile.by_look(english, script_compile.lowered),
                                       {source: 'Journal x 10'}, script_compile.lowered)
        build = script_compile.Build('core', (), frozenset({'p'}), ('core',))
        self.assertEqual(script_compile.judge(build, spanish, lambda _look: origin)[0],
                         ['core: DialogueInfo Ébano/9: its English DialogueInfo ébano/9 is two '
                          'records that differ only in case'])


@unittest.skipUnless(HAVE_TOOL, 'danmw-inspect is not on PATH (nix develop)')
class ModTests(unittest.TestCase):
    """A replacement mod: its built plugin shares the English mod's file
    name, and each record is traced to the source record its build maps."""

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        records = mod_fixture.source()
        records[1] = mod_fixture.script('scr', 'short x', 'MessageBox "Hello there."')
        # The mod repairs `c`, which the vanilla master refuses.
        records.insert(7, mod_fixture.info('c', 'b', 'Rumor C.'))
        for rec in records:
            if rec['type'] == 'DialogueInfo':
                rec['script_text'] = {'a': 'ModDisposition 10', 'b': 'ModDisposition 10.5x',
                                      'c': 'ModDisposition 1',
                                      'k2': 'ModDisposition 3'}[rec['id']]
        self.tree = mod_fixture.make(self.root, records=records)
        data = self.root / 'data'
        env = patch.dict(os.environ, {'MW_DATA': str(data)})
        env.start()
        self.addCleanup(env.stop)
        plugin(data / 'M.esm', [], [
            Script('scr', ('MessageBox "Hello there."',)),
            Dialogue('rumors'), Line('a', next='b'), Line('b', previous='a', next='c'),
            Line('c', previous='b', result='ModDisposition 1.0x'),
            Dialogue('kept'), Line('k1', next='k2'), Line('k2', previous='k1')])
        plugin(self.tree.out('core') / 'M (es).esp', ['M.esm'], [
            Script('scr', ('MessageBox "Hola."',)),
            Dialogue('rumores'), Line('A2', next='b'), Line('b', previous='A2', next='c'),
            Line('c', previous='b'),
            Dialogue('kept'), Line('k1', next='k2'), Line('k2', previous='k1')])
        # The English mod, in place under its pin, with its dump.
        english = plugin(self.tree.source('ed') / mod_fixture.MOD, ['M.esm'], [
            Script('scr', ('short x', 'MessageBox "Hello there."')),
            Script('new', ('short y',)),
            Dialogue('rumors'),
            Line('a', next='b', result='ModDisposition 10'),
            Line('b', previous='a', next='c', result='ModDisposition 10.5x'),
            Line('c', previous='b', result='ModDisposition 1'),
            Dialogue('kept'), Line('k2', previous='k1', result='ModDisposition 3')])
        sha = hashlib.sha256(english.read_bytes()).hexdigest()
        write(mod_source.dump_path(self.tree, 'ed', sha), json.dumps(records))
        mod_source.write_pin(self.tree.place('ed', 'mod-source'), mod_source.Pin(
            mod_fixture.MOD, 'https://example.org/mod', '1.0', sha,
            english.stat().st_size, '', mod_source.fingerprints(copy.deepcopy(records))))
        plugin(self.tree.out('ed') / mod_fixture.OVERLAY, ['M.esm', 'M (es).esp', mod_fixture.MOD], [
            Script('scr', ('short x', 'MessageBox "Hola.')),
            Script('new', ('short y',)),
            Dialogue('rumores'),
            Line('A2', next='b', result='ModDisposition 1.0x'),
            Line('b', previous='A2', next='c', result='ModDisposition 10.5x'),
            Line('c', previous='b', result='ModDisposition 1'),
            Dialogue('kept'), Line('k2', previous='k1', result='ModDisposition 3')])

    def test_each_record_is_judged_against_its_source_record(self) -> None:
        self.assertEqual([str(p) for p in script_compile.english_order(
                             self.tree, 'ed', str(self.root / 'data'))],
                         [str(self.root / 'data/M.esm'),
                          str(self.tree.source('ed') / mod_fixture.MOD)])
        problems, reported, judged = script_compile.check(self.tree, 'ed')
        # The mod's own records only: core's in the load order are not its.
        self.assertEqual(judged, 6)
        self.assertEqual(problems, [
            'ed: Script scr: line 3: MessageBox "Hola.: a string is not closed on its line',
            # A renamed topic and an id core regenerated reach the source's line.
            'ed: DialogueInfo rumores/A2: line 1: ModDisposition 1.0x: a number is malformed'])
        self.assertEqual(reported, [
            'ed: DialogueInfo rumores/b: its English DialogueInfo rumors/b is refused: '
            'line 1: a number is malformed'])


    def test_an_errata_record_a_mod_defines_is_judged_as_the_mods(self) -> None:
        # The mod's errata copies `c` from the mod, which repairs the master's
        # refused result; the copy's break is the errata's, not vanilla's.
        write(self.tree.place('core', 'errata'), '')
        write(generate.built_json(self.tree, 'ed'), json.dumps(
            [mod_fixture.topic('rumores'), mod_fixture.info('c', 'b', 'Rumor C es.')]))
        write(Path(align.sources_path(str(self.tree.aligned('core')))),
              sources(('rumores', 'c', 'rumors', 'c', 'id')))
        # Core's errata loads right after core's plugin; the mod's carries
        # the copy (plan/261111-1730/D2).
        core_errata = f'{self.tree.errata_plugin("core")}.esp'
        plugin(self.tree.out('core') / core_errata, ['M.esm', 'M (es).esp'], [])
        plugin(self.tree.out('ed') / f'{self.tree.errata_plugin("ed")}.esp',
               ['M.esm', 'M (es).esp', core_errata, mod_fixture.MOD, mod_fixture.OVERLAY],
               [Dialogue('rumores'), Line('c', previous='b', result='ModDisposition 1.0x')])
        problems, reported, _judged = script_compile.check(self.tree, 'core')
        self.assertEqual(problems, ['errata: DialogueInfo rumores/c: line 1: '
                                    'ModDisposition 1.0x: a number is malformed'])
        self.assertEqual(reported, [])


class DeclaredInputTests(unittest.TestCase):
    """danmw-inspect reads the plugin files out of every trace's sight, so
    the cache keys each load order it is handed, in order (PO2)."""

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.declare(['M', 'N'])
        self.data = self.root / 'data'
        for name in ('M.esm', 'N.esm'):
            write(self.data / name, name)
        self.built = write(self.root / 'out/core/M (es).esp', 'es')
        self.env = {'PATH': os.environ.get('PATH', ''), 'MW_DATA': str(self.data)}

    def declare(self, masters: list[str]) -> None:
        layout_module.write_layer(self.root, 'core', None, masters, [('M (es)', 'M')])

    def declared(self) -> object:
        return cache.declared('script-compile', self.root, self.env,
                              ['python3', '-m', 'tools.checks.script_compile', '--layer', 'core'])

    def test_lookups_share_plugin_hashes_until_replacement(self) -> None:
        hashes = cache.Hashes(self.root)
        command = ['python3', '-m', 'tools.checks.script_compile', '--layer', 'core']

        def lookup() -> cache.JsonObject:
            return cache.declared('script-compile', self.root, self.env, command, hashes)

        before = lookup()
        with patch.object(hashlib, 'file_digest', side_effect=AssertionError):
            self.assertEqual(lookup(), before)
        old = self.built.stat()
        other = write(self.built.with_suffix('.new'), 'ES')
        os.utime(other, ns=(old.st_atime_ns, old.st_mtime_ns))
        other.replace(self.built)
        self.assertNotEqual(lookup(), before)

    def test_bytes_order_and_a_missing_plugin_each_change_the_key(self) -> None:
        before = self.declared()
        self.assertEqual(self.declared(), before)
        write(self.data / 'N.esm', 'changed')
        changed = self.declared()
        self.assertNotEqual(changed, before)
        self.declare(['N', 'M'])
        reordered = self.declared()
        self.assertNotEqual(reordered, changed)
        self.built.unlink()
        self.assertNotEqual(self.declared(), reordered)

    def test_the_tool_is_a_keyed_program_the_check_may_start(self) -> None:
        self.assertIn(script_compile.PROGRAM, cache.SPAWNS[cache.base('pfp:script-compile')])
        tool = write(self.root / 'bin' / script_compile.PROGRAM, '#!/bin/sh\n')
        tool.chmod(0o755)
        env = dict(self.env, PATH=f'{tool.parent}{os.pathsep}{self.env["PATH"]}')
        before = inputs.programs(env.get('PATH'), self.root, cache.PROGRAMS)[script_compile.PROGRAM]
        write(tool, '#!/bin/sh\nexit 0\n')
        after = inputs.programs(env.get('PATH'), self.root, cache.PROGRAMS)[script_compile.PROGRAM]
        self.assertNotEqual(after, before)


if __name__ == '__main__':
    unittest.main()
