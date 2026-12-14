"""plan/261105-1316: the alignment reuses its computation while the bytes
of its inputs and code are unchanged (tools/tree/align_cache.py), and
writes the same products as a cold run."""
from __future__ import annotations

import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import textwrap
from typing import Any
import unittest
from unittest import mock

from fixture_layers import Declared, build, write
from tools import layout
from tools.build import in_place
from tools.repo import ROOT
from tools.tree import align, align_cache

# The products' sidecar names (tools/tree/align.py#PRODUCTS).
NAMES = ('candidates', 'coverage', 'ids', 'sources')


class CacheTests(unittest.TestCase):
    """The command line's run (`main` with `cache`) on a small tree."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.tree = self.declare(['M'])
        # In a layer's tmp folder, where a product gets a note
        # (tools/build/in_place.py#placed).
        self.out = self.tree.tmp('core') / 'aligned.tsv'
        self.out.parent.mkdir(parents=True, exist_ok=True)
        self.english([{'type': 'Dialogue', 'id': 'topic', 'dialogue_type': 'Topic'},
                      {'type': 'DialogueInfo', 'id': '1', 'speaker_id': 'a', 'text': 'Hello.'},
                      {'type': 'DialogueInfo', 'id': '2', 'speaker_id': 'b', 'text': 'Spare.'}])
        self.spanish('topic.json', [
            {'type': 'Dialogue', 'id': 'topic', 'dialogue_type': 'Topic'},
            {'type': 'DialogueInfo', 'id': '1', 'speaker_id': 'a', 'text': 'Hola.'}])

    def declare(self, masters: list[str], owner: str | None = None) -> layout.Tree:
        return build(self.root / 'tree', Declared('core', masters=masters,
                                                   plugins=[('es', owner or masters[0])]))

    def english(self, records: list[dict[str, Any]], master: str = 'M') -> None:
        write(self.tree.english(master), json.dumps(records))

    def spanish(self, name: str, records: list[dict[str, Any]]) -> Path:
        return write(self.tree.plugin_dirs('core')[0] / name, json.dumps(records))

    def run_align(self, cache: bool = True) -> str:
        """Align into `out`; return what it said."""
        said = io.StringIO()
        with contextlib.redirect_stderr(said):
            align.main(['align', str(self.out), '--layer', 'core'], self.tree, cache=cache)
        return said.getvalue()

    def products(self) -> dict[str, bytes]:
        return {name: Path(align.product_path(str(self.out), name)).read_bytes()
                for name in align.PRODUCTS}

    def cold(self) -> dict[str, bytes]:
        """What an uncached run writes for the inputs as they are now."""
        said = self.run_align(cache=False)
        self.assertNotIn('reused', said)
        return self.products()

    def entries(self) -> list[Path]:
        return sorted(align_cache.folder(self.tree.root).glob('*.entry'))

    def test_a_warm_run_writes_the_cold_bytes_and_computes_nothing(self) -> None:
        # PO10 (I7).
        self.assertNotIn('reused', self.run_align())
        cold = self.products()
        self.assertEqual(len(self.entries()), 1)
        for path in align.PRODUCTS:
            Path(align.product_path(str(self.out), path)).unlink()
        with mock.patch.object(align, 'align_layer', side_effect=AssertionError('computed')):
            self.assertIn('reused the computation', self.run_align())
        self.assertEqual(self.products(), cold)

    def statuses(self) -> dict[str, list[int] | None]:
        return {name: in_place.status(align.product_path(str(self.out), name))
                for name in align.PRODUCTS}

    def test_a_run_leaves_a_product_whose_bytes_are_there_in_place(self) -> None:
        # A rewrite with the same bytes gave each product a new
        # status, so a check that held one by its status (a mod's lint,
        # through its linkmap record) missed on the next run.
        with mock.patch.object(in_place, 'RACY_NS', 0):
            self.run_align()
            first, cold = self.statuses(), self.products()
            self.run_align()
            self.assertEqual(self.statuses(), first)
            self.assertEqual(self.products(), cold)
            # A product changed by hand since is written again; the rest stay.
            ids = Path(align.product_path(str(self.out), 'ids'))
            ids.write_bytes(b'by hand\n')
            self.run_align()
            self.assertEqual(self.products(), cold)
            now = self.statuses()
            self.assertNotEqual(now['ids'], first['ids'])
            self.assertEqual({n: s for n, s in now.items() if n != 'ids'},
                             {n: s for n, s in first.items() if n != 'ids'})
            # New bytes are written.
            self.spanish('topic.json', [
                {'type': 'Dialogue', 'id': 'topic', 'dialogue_type': 'Topic'},
                {'type': 'DialogueInfo', 'id': '1', 'speaker_id': 'a', 'text': 'Buenas.'}])
            self.run_align()
            self.assertNotEqual(self.products()['table'], cold['table'])
            self.assertEqual(self.products(), self.cold())
        # A status too new to trust is written again.
        before = self.statuses()
        self.run_align()
        self.assertNotEqual(self.statuses()['table'], before['table'])

    def test_each_input_change_misses(self) -> None:
        # PO11 (I12): every input of the computation is in the key.
        self.run_align()
        said = self.tree.place('core', 'said')
        changes = [
            ('a plugin file', lambda: self.spanish('topic.json', [
                {'type': 'Dialogue', 'id': 'topic', 'dialogue_type': 'Topic'},
                {'type': 'DialogueInfo', 'id': '1', 'speaker_id': 'a', 'text': 'Buenas.'}])),
            ('a dump', lambda: self.english([
                {'type': 'Dialogue', 'id': 'topic', 'dialogue_type': 'Topic'},
                {'type': 'DialogueInfo', 'id': '1', 'speaker_id': 'a', 'text': 'Hi.'}])),
            ('the topic registry', lambda: write(
                self.tree.place('core', 'topics'),
                '# master\tkind\ttopic_en\ttopic_es\tnote\nM\tTopic\ttopic\ttema\t\n')),
            ('the said table', lambda: write(
                said, 'topic\tid\tenglish\tsource\tnote\ntopic\t1\tHey.\tear\t\n')),
            ('an added plugin file', lambda: self.spanish('more.json', [
                {'type': 'Dialogue', 'id': 'other', 'dialogue_type': 'Topic'}])),
            ('a renamed plugin file', lambda: os.replace(
                self.tree.plugin_dirs('core')[0] / 'more.json',
                self.tree.plugin_dirs('core')[0] / 'most.json')),
        ]
        for what, change in changes:
            with self.subTest(what):
                change()
                warm = self.run_align()
                self.assertNotIn('reused', warm)
                self.assertEqual(self.products(), self.cold())

    def test_a_new_master_misses(self) -> None:
        # PO11: a layer.toml that names another master, its dump the same bytes.
        self.run_align()
        data = self.tree.english('M').read_bytes()
        self.tree = self.declare(['N'])
        write(self.tree.english('N'), data.decode('utf-8'))
        self.assertNotIn('reused', self.run_align())
        self.assertEqual(self.products(), self.cold())

    def test_a_plugin_file_given_another_master_misses(self) -> None:
        # PO11: only the files' ownership changes; every path, identity and
        # byte stays.
        write(self.tree.english('N'), json.dumps([]))
        self.tree = self.declare(['M', 'N'])
        self.run_align()
        self.tree = self.declare(['M', 'N'], owner='N')
        self.assertNotIn('reused', self.run_align())
        self.assertEqual(self.products(), self.cold())

    def test_a_master_another_layer_declares_misses(self) -> None:
        # PO11: the registry sorts its rows by every layer's masters
        # (tools/links/topics.py#master_key), so they are in the key.
        self.run_align()
        self.tree = build(self.root / 'tree', Declared('other', parent='core', masters=['X']))
        self.assertNotIn('reused', self.run_align())
        self.assertEqual(self.products(), self.cold())

    def test_a_broken_or_foreign_entry_is_a_miss(self) -> None:
        # PO17 (D10): only a whole entry, its digest over all it gives, hits.
        self.run_align()
        cold = self.products()
        [entry] = self.entries()
        good = entry.read_bytes()
        held = align_cache.marshal.loads(good)
        products = held['products']

        def sealed(**change: Any) -> bytes:
            """An entry changed by `change`, its digest made to fit it."""
            found = dict(held, **change)
            found['digest'] = align_cache.entry_digest(
                align_cache.Entry(found['products'], found['summary']))
            return align_cache.marshal.dumps(found)
        foreign = dict(held, key=held['key'] + b' ')
        swapped = dict(held, products=[(n, b'x') for n, _d in products])
        recounted = dict(held, summary=(0, 0, 0))
        for what, data in (('broken', b'not marshal'), ('truncated', good[:len(good) // 2]),
                           ('another key', align_cache.marshal.dumps(foreign)),
                           ('bytes off their digest', align_cache.marshal.dumps(swapped)),
                           ('counts off their digest', align_cache.marshal.dumps(recounted)),
                           ('counts as text', sealed(summary='[1, 0, 0]')),
                           ('too few counts', sealed(summary=(1, 0))),
                           ('a count of another type', sealed(summary=(1, 0, True))),
                           ('a product twice', sealed(products=products + products[:1])),
                           ('a product missing', sealed(products=products[:-1])),
                           ('a product renamed', sealed(products=[('tables', products[0][1])]
                                                        + products[1:])),
                           ('products reordered', sealed(products=products[::-1]))):
            with self.subTest(what):
                entry.write_bytes(data)
                self.assertNotIn('reused', self.run_align())
                self.assertEqual(self.products(), cold)
        self.assertIn('reused', self.run_align())

    def test_a_computation_that_reaches_outside_its_key_keeps_nothing(self) -> None:
        # PO12 (D13): here the computation reads a file no key names.
        outside = write(self.root / 'outside.txt', 'one')
        real = align.align_layer

        def reading(*args: Any, **kwargs: Any) -> Any:
            found = real(*args, **kwargs)
            if outside.read_text() == 'two':
                found[0][0]['es'] = 'changed'
            return found

        with mock.patch.object(align, 'align_layer', side_effect=reading):
            said = self.run_align()
        self.assertIn('not kept for reuse: the computation reached open', said)
        self.assertEqual(self.entries(), [])

    def test_pruning_keeps_the_newest_entries(self) -> None:
        for number in range(align_cache.KEEP + 2):
            self.spanish('topic.json', [
                {'type': 'Dialogue', 'id': 'topic', 'dialogue_type': 'Topic'},
                {'type': 'DialogueInfo', 'id': '1', 'speaker_id': 'a', 'text': f'Hola {number}.'}])
            self.run_align()
        self.assertEqual(len(self.entries()), align_cache.KEEP)
        self.assertIn('reused', self.run_align())


# The real alignment of a small tree, its stage `{target}` (module,
# attribute) made to open a file no key names first; None changes nothing.
REAL_REACH = textwrap.dedent('''
    import json, sys, tempfile
    from pathlib import Path
    sys.path.insert(0, {tests!r})
    from fixture_layers import Declared, build, write
    from tools.links import topics
    from tools.tree import align, align_cache, said
    root = Path(tempfile.mkdtemp(dir={scratch!r}))
    tree = build(root / 'tree', Declared('core', masters=['M'], plugins=[('es', 'M')]))
    write(tree.english('M'), json.dumps([
        {{'type': 'Dialogue', 'id': 'topic', 'dialogue_type': 'Topic'}},
        {{'type': 'DialogueInfo', 'id': '1', 'speaker_id': 'a', 'text': 'Hello.'}}]))
    write(tree.plugin_dirs('core')[0] / 'topic.json', json.dumps([
        {{'type': 'Dialogue', 'id': 'topic', 'dialogue_type': 'Topic'}},
        {{'type': 'DialogueInfo', 'id': '1', 'speaker_id': 'a', 'text': 'Hola.'}}]))
    write(tree.place('core', 'topics'),
          '# master\\tkind\\ttopic_en\\ttopic_es\\tnote\\nM\\tTopic\\ttopic\\ttema\\t\\n')
    write(tree.place('core', 'said'),
          'topic\\tid\\tenglish\\tsource\\tnote\\ntopic\\t1\\tHey.\\tear\\t\\n')
    target = {target!r}
    if target is not None:
        module = {{'json': json, 'align': align, 'topics': topics, 'said': said}}[target[0]]
        real = getattr(module, target[1])

        def reaching(*args, **kwargs):
            open({outside!r}).read()
            return real(*args, **kwargs)
        setattr(module, target[1], reaching)
    align.main(['align', str(root / 'out.tsv'), '--layer', 'core'], tree, cache=True)
    print('ENTRIES', len(list(align_cache.folder(tree.root).glob('*.entry'))))
''')

# The stages of the computation: parsing (every JSON parse), the topic
# registry's and the `said` tables' parse, the alignment and the rendering.
STAGES: tuple[tuple[str, str] | None, ...] = (
    ('json', 'loads'), ('topics', 'registry_text'), ('said', 'from_texts'),
    ('align', 'align_layer'), ('align', 'render'))


def recorded(folder: Path, recorders: tuple[str, ...]) -> dict[str, str]:
    """An environment with `recorders` installed, their traces in `folder`,
    compiling into a byte code folder of its own as a check run does
    (tools/checks/cache.py#private_byte_code)."""
    env = {k: v for k, v in os.environ.items()
           if k not in ('TES3ES_TRACE', 'TES3ES_BUILD_TRACE')}
    env['PYTHONPATH'] = str(ROOT)
    env['PYTHONPYCACHEPREFIX'] = os.path.realpath(folder / 'byte-code')
    for kind in recorders:
        traced = folder / f'{kind}-{len(recorders)}'
        traced.mkdir(exist_ok=True)
        env['TES3ES_BUILD_TRACE' if kind == 'build' else 'TES3ES_TRACE'] = str(traced)
    return env


RECORDERS: tuple[tuple[str, ...], ...] = ((), ('build',), ('build', 'check'))


# A computation that reaches outside its arguments one way; `{what}` names it.
REACH = textwrap.dedent('''
    import os, sys
    sys.path.insert(0, {extra!r})
    from tools.tree import align_cache
    with align_cache.guard() as notes:
        what = {what!r}
        if what == 'open':
            open({file!r}).read()
        elif what == 'list':
            os.listdir({folder!r})
        elif what == 'probe':
            os.path.exists({file!r})
        elif what == 'environment':
            os.environ.get('HOME')
        elif what == 'import':
            import outside_module
    print('NOTES', notes)
''')


class NoTraceHoldsTheCacheTests(unittest.TestCase):
    """Both recorders leave out a tree's cache folder and its entries, as
    this module names them (`align_cache.is_cache`), and nothing else."""

    def test_the_folder_and_its_entries_of_any_tree_and_only_those(self) -> None:
        from tools.checks import trace
        self.assertEqual(align_cache.TMP, layout.TMP)
        name = f'{"0" * 64}.entry'
        for root in (str(ROOT), '/elsewhere/tree'):
            folder = str(align_cache.folder(Path(root)))
            for path in (folder, folder + '/', f'{folder}/{name}', f'{folder}/.{name}.12.tmp'):
                with self.subTest(path):
                    self.assertTrue(align_cache.is_cache(path))
                    self.assertTrue(trace.ignored(path))
            for path in (f'{folder}/sub/{name}', f'{folder}x/{name}', f'{folder}/justfile',
                         f'{root}/align-cache/{name}', f'{root}/tmp/en/align-cache/{name}'):
                with self.subTest(path):
                    self.assertFalse(align_cache.is_cache(path))
                    self.assertFalse(trace.ignored(path))


class GuardTests(unittest.TestCase):
    """PO12 (D15): the guard sees each reach in a process with no recorder,
    with the build recorder alone and with both recorders."""

    def test_a_reach_in_any_stage_of_a_real_run_keeps_nothing(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            folder = Path(scratch)
            outside = write(folder / 'outside.txt', 'x')
            for recorders in RECORDERS:
                env = recorded(folder, recorders)
                for target in (None,) + STAGES:
                    with self.subTest(recorders=recorders, stage=target):
                        script = REAL_REACH.format(tests=str(ROOT / 'tests'), scratch=scratch,
                                                   target=target, outside=str(outside))
                        done = subprocess.run([sys.executable, '-c', script], cwd=ROOT,
                                              env=env, capture_output=True, text=True)
                        self.assertEqual(done.returncode, 0, done.stderr)
                        if target is None:
                            self.assertIn('ENTRIES 1', done.stdout, done.stderr)
                        else:
                            self.assertIn('ENTRIES 0', done.stdout, done.stderr)
                            self.assertIn('not kept for reuse: the computation reached ',
                                          done.stderr)

    def test_one_module_under_two_names_keeps_the_cache(self) -> None:
        # A spawned worker holds its main module as `__main__` and
        # `__mp_main__` (tools/checks/unit_tests.py runs so): one load,
        # one object, not two versions of the code.
        with tempfile.TemporaryDirectory() as scratch:
            script = REAL_REACH.format(tests=str(ROOT / 'tests'), scratch=scratch,
                                       target=None, outside='')
            script = script.replace("align.main(", "sys.modules['__mp_main__'] = align\nalign.main(")
            done = subprocess.run([sys.executable, '-c', script], cwd=ROOT,
                                  env=recorded(Path(scratch), ()), capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertIn('ENTRIES 1', done.stdout, done.stderr)

    def test_the_guard_sees_every_reach_under_any_recorder(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            folder = Path(scratch)
            target = write(folder / 'file.txt', 'x')
            extra = folder / 'extra'
            write(extra / 'outside_module.py', 'VALUE = 1\n')
            for recorders in RECORDERS:
                env = recorded(folder, recorders)
                for what in ('open', 'list', 'probe', 'environment', 'import'):
                    with self.subTest(recorders=recorders, what=what):
                        script = REACH.format(extra=str(extra), what=what, file=str(target),
                                              folder=str(folder))
                        done = subprocess.run([sys.executable, '-c', script], cwd=ROOT, env=env,
                                              capture_output=True, text=True, check=True)
                        line = [part for part in done.stdout.splitlines()
                                if part.startswith('NOTES')][0]
                        self.assertNotEqual(line, 'NOTES []', done.stderr)


if __name__ == '__main__':
    unittest.main()
