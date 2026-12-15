"""TOOL-0794: a mod layer's `linkmap check` writes what its game makes of
the rows above it (tools/links/linkmap.py#write_below), with a record of
what the check read (tools/build/record.py#seal_check); a parent's check
reads that file only while the record holds, and computes the game
itself otherwise (tools/links/linkmap.py#needed_below)."""
from __future__ import annotations

import contextlib
import io
import os
from pathlib import Path
import tempfile
import time
from typing import Iterator
import unittest
from unittest import mock

from fixture_layers import Declared, build, write

from tools import layout
from tools.build import record
from tools.checks import trace
from tools.links import linkmap as L

BELOW = L.Below(needed={("/p/links.tsv", 3)}, seen={("/p/links.tsv", 3), ("/p/links.tsv", 4)},
                spoken={("/p/links.tsv", 4)})


class BelowFileTests(unittest.TestCase):
    """A mod layer `mod` under core, and an input file its check reads."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.tree = build(self.root, Declared('core', masters=['M'], plugins=[('M (es)', 'M')]),
                          Declared('mod', parent='core', mod='M2.esp'))
        self.enterContext(layout.override(self.tree))
        # A file stamped at or after its first read cannot vouch; the
        # check's reads here come within a moment of the input's write.
        self.enterContext(mock.patch.object(record, 'RACY_NS', 0))
        self.enterContext(mock.patch.object(record, 'SINCE_NS', 0))
        write(self.root / 'justfile', '')  # every record holds it
        self.input = self.root / 'input.txt'
        write(self.input, 'one\n')  # the last file the tree gets

    @contextlib.contextmanager
    def traced(self) -> Iterator[trace.Recorder]:
        """A check runner's recorder for this process, which read the input.

        The seal maps the read's stamp to just after the input's last
        change. Measured, the mapping errs early by any pause between the
        seal's two clock reads (tools/build/record.py#clock_offset_ns),
        which under load held the input from before its own write."""
        folder = self.root / 'trace'
        folder.mkdir(exist_ok=True)
        recorder = trace.Recorder(str(folder))
        trace.start(str(folder), recorder.pid)
        recorder.mark('reads', str(self.input))
        offset = os.stat(self.input).st_ctime_ns + 1 - recorder.events[-1][2]
        with mock.patch.object(trace, 'RECORDER', recorder), \
                mock.patch.object(record, 'clock_offset_ns', lambda folder: offset):
            yield recorder

    def test_the_file_vouches_while_what_the_check_read_holds(self) -> None:
        with self.traced():
            L.write_below('mod', BELOW)
        self.assertEqual(L.read_below('mod'), BELOW)
        self.input.write_text('two\n')
        found = L.read_below('mod')
        self.assertIsInstance(found, str)
        self.assertIn('input.txt changed', str(found))

    def test_the_file_keeps_paths_in_the_tree_relative_to_its_root(self) -> None:
        # Each check run works in its own copy of the tree.
        inside = str(self.root / 'some' / 'links.tsv')
        below = L.Below(needed={(inside, 2), ("/p/links.tsv", 3)})
        with self.traced():
            L.write_below('mod', below)
        text = record.product(self.tree, 'mod', record.BELOW).read_text()
        self.assertIn('"some/links.tsv"', text)
        self.assertNotIn(str(self.root), text)
        self.assertEqual(L.read_below('mod'), below)

    def test_an_input_changed_after_the_check_read_it_cannot_vouch(self) -> None:
        with self.traced():
            time.sleep(0.01)
            self.input.write_text('two\n')
            L.write_below('mod', BELOW)
        self.assertIn('input.txt changed during', str(L.read_below('mod')))

    def test_a_module_is_held_from_the_stat_taken_before_its_import(self) -> None:
        # TOOL-0799: a verified module written after the trace's stamp for
        # it (as a fresh tree copy is, just before its loader imports
        # `tools`) still vouches while its stat is the one
        # `tools/__init__.py` took before Python read it. An unverified one
        # may have run from a stale byte code file: the read-time rule.
        import tools
        # A same-tick edit can keep the whole stat, so the bytes must also
        # be the ones that compiled ('other bytes').
        for case in ('none', 'same', 'unverified', 'other bytes', 'older', 'twice'):
            with self.subTest(case=case), self.traced():
                time.sleep(0.01)
                self.input.write_text(case)
                st = os.stat(self.input)
                then = (st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns)
                loaded = {'none': {}, 'same': {str(self.input): then},
                          'unverified': {str(self.input): then},
                          'other bytes': {str(self.input): then},
                          'older': {str(self.input): then[:3] + (then[3] - 1,)},
                          'twice': {str(self.input): None}}[case]
                compiled = record.digest(str(self.input))
                verified = {} if case == 'unverified' else {
                    str(self.input): '0' * 64 if case == 'other bytes' else compiled}
                with mock.patch.object(tools, 'LOADED', loaded), \
                        mock.patch.object(tools, 'VERIFIED', verified):
                    L.write_below('mod', BELOW)
            found = L.read_below('mod')
            if case == 'same':
                self.assertEqual(found, BELOW)
            else:
                self.assertIn('input.txt changed during', str(found))

    def test_the_tools_package_keeps_its_stat_only_for_the_code_that_runs(self) -> None:
        # TOOL-0799: Python reads `tools/__init__.py` before it can stat
        # itself, so its stat counts only while its bytes compile to the
        # code running.
        import tools
        where = os.path.abspath(tools.__file__)
        self.assertIsNotNone(tools.LOADED[where])
        self.assertEqual(tools.VERIFIED[where], record.digest(where))
        with mock.patch.dict(tools.LOADED), mock.patch.dict(tools.VERIFIED), \
                mock.patch.object(tools, '_CODE', compile('X = 1', 'other', 'exec')):
            tools._ran_as_noted()
            self.assertIsNone(tools.LOADED[where])
            self.assertNotIn(where, tools.VERIFIED)
        self.assertIsNotNone(tools.LOADED[where])

    def test_a_file_rewritten_after_its_seal_cannot_vouch(self) -> None:
        with self.traced():
            L.write_below('mod', BELOW)
        path = record.product(self.tree, 'mod', record.BELOW)
        path.write_text(path.read_text().replace('3', '5'))
        self.assertIn('is not the build its record vouches for', str(L.read_below('mod')))

    def test_a_seal_of_another_process_s_bytes_cannot_vouch(self) -> None:
        with self.traced():
            L.write_below('mod', BELOW)
            record.seal_check(self.tree, 'mod', '0' * 64)
        self.assertIn('another process rewrote', str(L.read_below('mod')))

    def test_the_recorder_sees_the_record_written_and_nothing_else_of_the_seal(self) -> None:
        # The job's trace folder changes until the job ends; a listing of
        # it, or of the seal's scratch, would keep the job from the cache.
        with self.traced() as recorder:
            before = len(recorder.events)
            L.write_below('mod', BELOW)
        # (This recorder's hook is not installed: only what the seal marks
        # itself, and the import folders its `record` lists, reach it.)
        seen = [(kind, str(path)) for kind, path, _stamp in recorder.events[before:]
                if str(path).startswith(str(self.root))]
        self.assertEqual(seen, [('writes', str(record.record_path(self.tree, 'mod', record.BELOW)))])

    def test_an_untraced_check_leaves_no_record(self) -> None:
        with self.traced():
            L.write_below('mod', BELOW)
        with mock.patch.object(trace, 'RECORDER', None):
            L.write_below('mod', BELOW)
        self.assertIn('has no record', str(L.read_below('mod')))

    def test_a_check_that_started_a_program_cannot_vouch(self) -> None:
        with self.traced() as recorder:
            recorder.spawned.append(['tes3conv', 'x'])
            L.write_below('mod', BELOW)
        self.assertIn('started a program', str(L.read_below('mod')))

    def test_an_environment_variable_the_check_read_is_held(self) -> None:
        with mock.patch.dict(os.environ, {'TES3ES_TEST_BELOW': 'a'}), self.traced() as recorder:
            recorder.env.add('TES3ES_TEST_BELOW')
            L.write_below('mod', BELOW)
        with mock.patch.dict(os.environ, {'TES3ES_TEST_BELOW': 'a'}):
            self.assertEqual(L.read_below('mod'), BELOW)
        with mock.patch.dict(os.environ, {'TES3ES_TEST_BELOW': 'b'}):
            self.assertIn('TES3ES_TEST_BELOW changed', str(L.read_below('mod')))

    def test_a_game_with_no_build_stops_the_check_in_one_line(self) -> None:
        # TOOL-0798: judging the rows without that game could delete a row
        # it needs, so the check stops, naming the run that builds it.
        from tools.mods import generate
        from tools.mods.renames import MapError

        def problems(layer: str, *, below_only: bool) -> tuple[list[L.Problem], object, list[L.Row]]:
            generate.read_placed(self.tree, layer, world=False)  # never built here
            raise AssertionError('unreachable')

        def ancestor(layer: str, *, below_only: bool) -> tuple[list[L.Problem], object, list[L.Row]]:
            # A mod ancestor's build, read as `Maps.spanish` reads it.
            try:
                generate.read_built(self.tree, layer, world=False)
            except generate.GenerateError as error:
                raise MapError(f'layer {layer}: {error}') from error
            raise AssertionError('unreachable')

        def unrelated(layer: str, *, below_only: bool) -> tuple[list[L.Problem], object, list[L.Row]]:
            raise MapError('layer mod has no parent')

        def broken(layer: str, *, below_only: bool) -> tuple[list[L.Problem], object, list[L.Row]]:
            raise generate.GenerateError('tmp/mod/M2.strings.json: not a list')
        with mock.patch.object(L, 'descendants', lambda layer: ['mod']), \
                contextlib.redirect_stderr(io.StringIO()):
            for missing in (problems, ancestor):
                with mock.patch.object(L, 'mod_problems', missing), \
                        self.assertRaisesRegex(L.MissingGame, r"core's check reads mod's game, "
                                               r"whose build is missing or stale "
                                               r"\(tmp/mod/.* is missing; run the build "
                                               r"first\).*`just build-records mod`"):
                    L.needed_below('core')
            with mock.patch.object(L, 'mod_problems', unrelated), \
                    self.assertRaisesRegex(MapError, 'has no parent'):
                L.needed_below('core')
            # A product that is there but broken keeps its own diagnosis.
            with mock.patch.object(L, 'mod_problems', broken), \
                    self.assertRaisesRegex(generate.GenerateError, 'not a list'):
                L.needed_below('core')
        # Through `main`, the whole of stderr is that one line.
        err = io.StringIO()
        with mock.patch.object(L, 'descendants', lambda layer: ['mod']), \
                mock.patch.object(L, 'mod_problems', problems), \
                mock.patch.object(L, 'run_main', lambda argv: len(L.needed_below('core'))), \
                contextlib.redirect_stderr(err):
            self.assertEqual(L.main(['check']), 2)
        self.assertEqual(err.getvalue().count('\n'), 1, err.getvalue())
        self.assertRegex(err.getvalue(), r"^linkmap: core's check reads mod's game, whose build "
                         r"is missing or stale \(tmp/mod/.* is missing; run the build "
                         r"first\); run `just build-records mod` first\n$")

    def test_a_parent_computes_a_game_whose_file_cannot_vouch(self) -> None:
        computed = L.Below(needed={("/p/links.tsv", 9)})
        calls: list[str] = []

        def problems(layer: str, *, below_only: bool) -> tuple[list[L.Problem], object, list[L.Row]]:
            self.assertTrue(below_only)
            calls.append(layer)
            return [], object(), []
        err = io.StringIO()
        with mock.patch.object(L, 'descendants', lambda layer: ['mod']), \
                mock.patch.object(L, 'mod_problems', problems), \
                mock.patch.object(L, 'below_of', lambda manifest: computed), \
                contextlib.redirect_stderr(err):
            self.assertEqual(L.needed_below('core'), {'mod': computed})
            self.assertEqual(calls, ['mod'])
            self.assertIn("computed mod's game here", err.getvalue())
            with self.traced():
                L.write_below('mod', BELOW)
            self.assertEqual(L.needed_below('core'), {'mod': BELOW})
            self.assertEqual(calls, ['mod'])

    def test_the_below_job_keeps_a_file_that_vouches_and_rewrites_one_that_cannot(self) -> None:
        # TOOL-0836: a translation layer's run writes each game outside its
        # set with this job, so its own `linkmap` reads the files.
        computed = L.Below(needed={("/p/links.tsv", 9)})
        calls: list[str] = []

        def game(layer: str, child: str) -> L.Below:
            calls.append(child)
            return computed
        with self.traced():
            L.write_below('mod', BELOW)
        out = io.StringIO()
        with mock.patch.object(L, 'game_below', game), contextlib.redirect_stdout(out):
            self.assertEqual(L.main(['below', '--layer', 'mod']), 0)
            self.assertEqual(calls, [])
            self.assertIn("mod's file holds", out.getvalue())
            self.input.write_text('two\n')
            # The runner's hook sees the job read the file and its record
            # before it rewrites them; neither is an input of the new seal.
            with self.traced() as recorder:
                for path in (record.product(self.tree, 'mod', record.BELOW),
                             record.record_path(self.tree, 'mod', record.BELOW)):
                    recorder.mark('reads', str(path))
                self.assertEqual(L.main(['below', '--layer', 'mod']), 0)
        self.assertEqual(calls, ['mod'])
        self.assertIn("wrote mod's game", out.getvalue())
        self.assertEqual(L.read_below('mod'), computed)

    def test_the_below_job_leaves_a_game_with_no_build_to_its_reader(self) -> None:
        # It judges nothing: the reading check stops on the game (TOOL-0798).
        from tools.mods import generate

        def problems(layer: str, *, below_only: bool) -> tuple[list[L.Problem], object, list[L.Row]]:
            generate.read_placed(self.tree, layer, world=False)  # never built here
            raise AssertionError('unreachable')
        out = io.StringIO()
        with mock.patch.object(L, 'mod_problems', problems), contextlib.redirect_stdout(out):
            self.assertEqual(L.main(['below', '--layer', 'mod']), 0)
        self.assertRegex(out.getvalue(), r"mod's game cannot load \(tmp/mod/.* is missing")
        self.assertIsInstance(L.read_below('mod'), str)


if __name__ == '__main__':
    unittest.main()
