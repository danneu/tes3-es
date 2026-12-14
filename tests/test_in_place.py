"""A product is written only when its bytes change (tools/build/in_place.py)."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from tools.build import in_place
from tools.checks import trace
from tools.repo import ROOT


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class WriteTests(unittest.TestCase):
    def setUp(self) -> None:
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.folder = Path(scratch.name) / 'tmp' / 'core'
        self.folder.mkdir(parents=True)
        self.path = self.folder / 'Morrowind (es).json'
        self.enterContext(mock.patch.object(in_place, 'RACY_NS', 0))

    def test_the_same_bytes_leave_the_file_and_new_ones_replace_it(self) -> None:
        self.assertTrue(in_place.write(self.path, b'one\n'))
        first = in_place.status(self.path)
        self.assertFalse(in_place.write(self.path, b'one\n'))
        self.assertEqual(in_place.status(self.path), first)
        self.assertTrue(in_place.write(self.path, b'two\n'))
        self.assertEqual(self.path.read_bytes(), b'two\n')

    def test_a_file_changed_since_its_note_is_written_again(self) -> None:
        in_place.write(self.path, b'one\n')
        self.path.write_bytes(b'by hand\n')
        self.assertTrue(in_place.write(self.path, b'one\n'))
        self.assertEqual(self.path.read_bytes(), b'one\n')

    def test_a_file_outside_a_layers_tmp_folder_gets_no_note(self) -> None:
        elsewhere = self.folder.parent.parent / 'out.tsv'
        self.assertTrue(in_place.write(elsewhere, b'one\n'))
        self.assertTrue(in_place.write(elsewhere, b'one\n'))
        self.assertEqual(sorted(p.name for p in elsewhere.parent.iterdir()), ['out.tsv', 'tmp'])

    def test_a_status_too_new_to_trust_is_written_again(self) -> None:
        in_place.write(self.path, b'one\n')
        with mock.patch.object(in_place, 'RACY_NS', 10**18):
            self.assertTrue(in_place.write(self.path, b'one\n'))

    def test_a_file_reached_through_a_link_shares_its_note(self) -> None:
        # A check snapshot reaches the tmp folder through a link.
        in_place.write(self.path, b'one\n')
        link = self.folder.parent / 'snapshot'
        link.symlink_to(self.folder)
        self.assertIsNotNone(in_place.held(link / self.path.name, sha(b'one\n')))
        self.assertIsNone(in_place.held(link / self.path.name, sha(b'two\n')))

    def test_a_file_replaced_before_the_note_is_not_noted(self) -> None:
        # Another process may replace the file between the rename and the
        # note; the note is then dropped, so the next step writes it.
        real = in_place.note

        def replaced(*args: object, **kwargs: object) -> None:
            self.path.unlink()
            self.path.write_bytes(b'theirs\n')
            real(*args, **kwargs)  # type: ignore[arg-type]
        with mock.patch.object(in_place, 'note', side_effect=replaced):
            in_place.write(self.path, b'one\n')
        self.assertFalse(in_place.note_path(self.path).exists())
        self.assertIsNone(in_place.held(self.path, sha(b'theirs\n')))


class NoTraceHoldsANoteTests(unittest.TestCase):
    def test_a_note_folder_and_its_files_and_only_those(self) -> None:
        name = f'{"0" * 32}.json'
        for root in (str(ROOT), '/elsewhere/tree'):
            folder = f'{root}/tmp/core/{in_place.FOLDER}'
            for path in (folder + '/' + name, f'{folder}/.{name}.12.tmp', f'{folder}/.clock.12'):
                with self.subTest(path):
                    self.assertTrue(in_place.is_cache(path))
                    self.assertTrue(trace.ignored(path))
            for path in (f'{root}/layers/{in_place.FOLDER}/{name}',
                         f'{folder}/sub/{name}', f'{root}/tmp/core/{name}'):
                with self.subTest(path):
                    self.assertFalse(in_place.is_cache(path))
                    self.assertFalse(trace.ignored(path))
        self.assertTrue(in_place.TMP_PREFIX.startswith(os.fspath(ROOT)))


if __name__ == '__main__':
    unittest.main()
