"""Complete-file publication and snapshot-bound context behavior."""

import csv
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import tempfile
from collections.abc import Iterator
from typing import Any, TextIO
import unittest
from unittest.mock import patch

from fixture_layers import Declared, build
from tools.tree import align
from tools.tree import aligned
from tools.tree import atomic
from tools.edit import ctx


class AtomicAlignmentTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.table = self.root / 'aligned.tsv'
        self.sidecar = self.root / 'aligned.candidates.tsv'
        self.tree = build(self.root / 'tree', Declared('core', masters=['master'],
                                                       plugins=[('es', 'master')]))
        self.master = self.tree.english('master')
        self.master.parent.mkdir(parents=True)
        self.spanish = self.tree.plugin_dirs('core')[0]
        self.spanish.mkdir(parents=True)
        self.inputs('old')
        self.run_align()
        self.old_table = self.table.read_bytes()
        self.old_sidecar = self.sidecar.read_bytes()
        self.inputs('new')

    def inputs(self, generation: str) -> None:
        english: list[dict[str, Any]] = [
            {'type': 'Dialogue', 'id': 'topic', 'dialogue_type': 'Topic'},
            {'type': 'DialogueInfo', 'id': '1', 'speaker_id': 'matched',
             'text': f'{generation} English\nwith\ttabs'},
            {'type': 'DialogueInfo', 'id': '2', 'speaker_id': 'spare',
             'text': f'{generation} spare'},
        ]
        spanish: list[dict[str, Any]] = [english[0],
            {'type': 'DialogueInfo', 'id': '1', 'speaker_id': 'matched',
             'text': f'{generation} espa\u00f1ol'},
            {'type': 'DialogueInfo', 'id': '9', 'speaker_id': 'unmatched',
             'text': 'sin pareja'}]
        self.master.write_text(json.dumps(english), encoding='utf-8')
        (self.spanish / 'topic.json').write_text(json.dumps(spanish), encoding='utf-8')

    def run_align(self) -> None:
        with patch('sys.stderr', new=io.StringIO()):
            align.main(['align.py', str(self.table)], self.tree)

    def assert_old(self) -> None:
        self.assertEqual(self.table.read_bytes(), self.old_table)
        self.assertEqual(self.sidecar.read_bytes(), self.old_sidecar)
        self.assertEqual(list(self.root.glob('.*')), [])

    def test_actual_alignment_publishes_parseable_bound_files(self) -> None:
        self.run_align()
        rows, digest = ctx.read_snapshot(self.table)
        self.assertEqual(digest, hashlib.sha256(self.table.read_bytes()).hexdigest())
        self.assertEqual(rows[0][3], 'new English\nwith\ttabs')
        self.assertEqual(rows[0][4], 'new espa\u00f1ol')
        self.assertEqual(list(aligned.read_aligned(self.table)),
                         list(aligned.parse_aligned(io.StringIO(self.table.read_text()))))
        candidates = ctx.read_candidates(str(self.table), digest)
        self.assertEqual(candidates['topic'][0].english, 'new spare')
        self.assertEqual(candidates['topic'][0].en_sources, [str(self.master.resolve())])
        self.assertEqual(list(self.root.glob('.*')), [])

    def test_visible_destinations_are_complete_during_staging_and_replacement(self) -> None:
        replace = os.replace
        fsync = os.fsync
        snapshots: list[tuple[bytes, bytes]] = []

        def inspect() -> None:
            snapshots.append((self.table.read_bytes(), self.sidecar.read_bytes()))
            self.assertEqual(len(ctx.read_aligned(self.table)), 1)
            with self.sidecar.open() as stream:
                records = list(csv.DictReader(stream, delimiter='\t'))
            self.assertEqual(len(records), 1)
            self.assertNotIn(None, records[0])

        def sync(fd: int) -> None:
            inspect()
            fsync(fd)

        def publish(source: str, destination: str | os.PathLike[str]) -> None:
            inspect()
            replace(source, destination)
            inspect()

        with patch.object(atomic.os, 'fsync', side_effect=sync), \
                patch.object(atomic.os, 'replace', side_effect=publish):
            self.run_align()
        new_table, new_sidecar = self.table.read_bytes(), self.sidecar.read_bytes()
        self.assertGreater(len(snapshots), 3)
        for table, sidecar in snapshots:
            self.assertIn(table, [self.old_table, new_table])
            self.assertIn(sidecar, [self.old_sidecar, new_sidecar])

    def test_fsync_failures_before_publication_preserve_both_files(self) -> None:
        for failure in (1, 2):
            with self.subTest(failure=failure):
                calls = 0
                fsync = os.fsync

                def sync(fd: int) -> None:
                    nonlocal calls
                    calls += 1
                    if calls == failure:
                        raise OSError('injected sync failure')
                    fsync(fd)

                with patch.object(atomic.os, 'fsync', side_effect=sync):
                    with self.assertRaises(OSError):
                        self.run_align()
                self.assert_old()

    def test_second_staging_failure_preserves_both_files(self) -> None:
        mkstemp = tempfile.mkstemp
        calls = 0

        def stage(*args: Any, **kwargs: Any) -> tuple[int, str]:
            nonlocal calls
            calls += 1
            if calls == 2:
                raise OSError('cannot stage sidecar')
            return mkstemp(*args, **kwargs)

        with patch.object(atomic.tempfile, 'mkstemp', side_effect=stage):
            with self.assertRaises(OSError):
                self.run_align()
        self.assert_old()

    def test_serialization_failure_after_partial_staging_preserves_both_files(self) -> None:
        esc = align.esc

        def escape(value: str) -> str:
            if value == 'new spare':
                raise OSError('injected writing failure')
            return esc(value)

        # The products are rendered before any is staged
        # (tools/tree/align.py#render), so align stops with its error.
        with patch.object(align, 'esc', side_effect=escape):
            with self.assertRaises(SystemExit), patch('sys.stderr', new=io.StringIO()):
                self.run_align()
        self.assert_old()

    def test_failed_main_replace_leaves_old_table_and_rejects_new_sidecar(self) -> None:
        replace = os.replace
        _, old_digest = ctx.read_snapshot(self.table)

        def publish(source: str, destination: str | os.PathLike[str]) -> None:
            if Path(destination) == self.table:
                raise OSError('cannot replace main')
            replace(source, destination)

        with patch.object(atomic.os, 'replace', side_effect=publish):
            with self.assertRaises(OSError):
                self.run_align()
        self.assertEqual(self.table.read_bytes(), self.old_table)
        self.assertNotEqual(self.sidecar.read_bytes(), self.old_sidecar)
        with patch('sys.stderr', new=io.StringIO()) as warning:
            self.assertEqual(ctx.read_candidates(str(self.table), old_digest), {})
        self.assertIn('snapshot mismatch', warning.getvalue())
        self.assertEqual(list(self.root.glob('.*')), [])

    def test_held_snapshot_rejects_new_candidate_generation(self) -> None:
        rows, digest = ctx.read_snapshot(self.table)
        self.run_align()
        self.assertEqual(rows[0][3], 'old English\nwith\ttabs')
        with patch('sys.stderr', new=io.StringIO()):
            self.assertEqual(ctx.read_candidates(str(self.table), digest), {})
        self.assertEqual(ctx.read_candidates(str(self.table))['topic'][0].english, 'new spare')

    def test_snapshot_hash_and_rows_share_bytes_across_replacement(self) -> None:
        parse = ctx.parse_aligned

        def parse_after_publication(stream: TextIO, path: str) -> Iterator[aligned.AlignedRow]:
            self.run_align()
            yield from parse(stream, path)

        with patch.object(ctx, 'parse_aligned', side_effect=parse_after_publication):
            rows, digest = ctx.read_snapshot(self.table)
        self.assertEqual(rows[0][3], 'old English\nwith\ttabs')
        self.assertEqual(digest, hashlib.sha256(self.old_table).hexdigest())
        self.assertNotEqual(self.table.read_bytes(), self.old_table)

    def test_legacy_candidates_warn_and_remain_readable(self) -> None:
        self.sidecar.write_text('topic\tid\tspeaker\ten\nTOPIC\t7\tactor\tlegacy\\nline\n')
        with patch('sys.stderr', new=io.StringIO()) as warning:
            candidates = ctx.read_candidates(str(self.table), 'some snapshot')
        self.assertEqual(candidates['topic'][0].english, 'legacy\nline')
        self.assertIn('legacy candidates are unbound', warning.getvalue())

    def test_empty_bound_candidates_are_valid(self) -> None:
        self.sidecar.write_text('topic\tid\tspeaker\ten\tlayer\ten_sources\taligned_sha256\n')
        with patch('sys.stderr', new=io.StringIO()) as warning:
            self.assertEqual(ctx.read_candidates(str(self.table)), {})
        self.assertEqual(warning.getvalue(), '')

    def test_atomic_text_preserves_modes_and_cleans_body_failure(self) -> None:
        self.table.chmod(0o640)
        with atomic.atomic_text(self.table) as stream:
            stream.write('complete')
            self.assertEqual(self.table.read_bytes(), self.old_table)
        self.assertEqual(stat.S_IMODE(self.table.stat().st_mode), 0o640)
        absent = self.root / 'new.txt'
        with self.assertRaises(OSError):
            with atomic.atomic_text(absent) as stream:
                stream.write('partial')
                raise OSError('interrupted')
        self.assertFalse(absent.exists())
        self.assertEqual(list(self.root.glob('.*')), [])

    def twin_rows(self, english: str) -> list[ctx.ContextRow]:
        return [('DialogueInfo', rid, 'text', english, 'texto', 'id', 'topic',
                 'core', 'core', ['master.json'], ['es.json']) for rid in ('1', '2')]

    def test_twin_cache_uses_supplied_rows_despite_identical_file_metadata(self) -> None:
        cache = self.root / 'twins.json'
        metadata = self.table.stat()
        with patch.object(ctx, 'TWIN_CACHE', str(cache)):
            first = ctx.twin_index(str(self.table), self.twin_rows('first'))
            second = ctx.twin_index(str(self.table), self.twin_rows('other'))
            again = ctx.twin_index(str(self.table), self.twin_rows('first'))
        self.assertEqual(set(first), {ctx.digest('first')})
        self.assertEqual(set(second), {ctx.digest('other')})
        self.assertEqual(set(again), set(first))
        self.assertEqual(self.table.stat(), metadata)

    def test_twin_cache_remains_complete_and_cannot_poison_new_snapshot(self) -> None:
        cache = self.root / 'twins.json'
        replace = os.replace
        with patch.object(ctx, 'TWIN_CACHE', str(cache)):
            ctx.twin_index(str(self.table), self.twin_rows('initial'))
            before = cache.read_bytes()

            def publish(source: str, destination: str | os.PathLike[str]) -> None:
                self.assertEqual(cache.read_bytes(), before)
                json.loads(cache.read_text())
                self.table.write_bytes(b'new snapshot')
                replace(source, destination)

            # Simulate alignment advancing between the reader's held rows and
            # its cache publication; the next reader must use its own rows.
            with patch.object(atomic.os, 'replace', side_effect=publish):
                old = ctx.twin_index(str(self.table), self.twin_rows('held'))
            fresh = ctx.twin_index(str(self.table), self.twin_rows('fresh'))
        self.assertEqual(set(old), {ctx.digest('held')})
        self.assertEqual(set(fresh), {ctx.digest('fresh')})
        self.assertEqual(set(json.loads(cache.read_text())['groups']), set(fresh))
        self.assertEqual(list(self.root.glob('.*')), [])


if __name__ == '__main__':
    unittest.main()
