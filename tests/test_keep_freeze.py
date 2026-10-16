"""keep_freeze.py: the two topic-graph exception files may lose rows, never
gain one, and every row they keep must stay carried by linkmap/links.tsv."""

from __future__ import annotations

import contextlib
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import keep_freeze  # noqa: E402

KEEP_HEAD = '# topic_en\tid\tnote\n'
OK_HEAD = '# topic_es\tid\tnote\n'
MAP_HEAD = '# kind\tid\tdialogue\ttopic\tword\tnote\n'
# One manifest row per keep row below: the `*` rule, the English drop and
# the accepted accident.
MAP_ROWS = ('en-accident\t*\t\tTalk\t\tnote\n'
            'en-drop\t12\t\tduty\t\tnote\n'
            'accident\t34\t\tlanza\tlanzado\t\n')


def git(repo: Path, *args: str) -> str:
    env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
    env['GIT_CONFIG_GLOBAL'] = os.devnull
    env['GIT_CONFIG_NOSYSTEM'] = '1'
    done = subprocess.run(['git', *args], cwd=repo, env=env, check=True,
                          capture_output=True, text=True)
    return done.stdout.strip()


class KeepFreezeTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.repo = Path(temporary.name)
        git(self.repo, 'init', '-q')
        git(self.repo, 'config', 'user.email', 'test@example.invalid')
        git(self.repo, 'config', 'user.name', 'test')
        self.keep = self.repo / 'topic-graph-keep.tsv'
        self.ok = self.repo / 'topic-collisions-ok.tsv'
        self.keep.write_text(KEEP_HEAD + 'Talk\t*\tnote\nduty\t12\tnote\n',
                             encoding='utf-8')
        self.ok.write_text(OK_HEAD + 'lanza\t34\tnote\n', encoding='utf-8')
        self.manifest = self.repo / 'linkmap' / 'links.tsv'
        self.manifest.parent.mkdir()
        self.manifest.write_text(MAP_HEAD + MAP_ROWS, encoding='utf-8')
        git(self.repo, 'add', '.')
        git(self.repo, 'commit', '-q', '--no-verify', '-m', 'frozen')
        self.commit = git(self.repo, 'rev-parse', 'HEAD')

    def run_freeze(self) -> tuple[int, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = keep_freeze.main(['keep_freeze.py', '--root', str(self.repo),
                                     '--commit', self.commit])
        return code, out.getvalue() + err.getvalue()

    def test_the_frozen_files_pass(self) -> None:
        code, out = self.run_freeze()
        self.assertEqual(code, 0)
        self.assertIn('keep-freeze: 0 added, 0 uncarried (topic-graph-keep.tsv '
                      '2 rows, topic-collisions-ok.tsv 1 rows; frozen at', out)

    def test_an_added_row_fails_in_either_file(self) -> None:
        with self.ok.open('a', encoding='utf-8') as stream:
            stream.write('guar\t56\tnote\n')
        code, out = self.run_freeze()
        self.assertEqual(code, 1)
        self.assertIn('keep-freeze: added topic-collisions-ok.tsv:3 guar 56', out)
        self.assertIn('keep-freeze: 1 added', out)

    def test_a_swapped_key_fails_though_the_count_holds(self) -> None:
        self.keep.write_text(KEEP_HEAD + 'Talk\t*\tnote\nduty\t99\tnote\n',
                             encoding='utf-8')
        code, out = self.run_freeze()
        self.assertEqual(code, 1)
        self.assertIn('duty 99', out)

    def test_removed_rows_edited_notes_and_deleted_files_pass(self) -> None:
        self.keep.write_text(KEEP_HEAD + 'TALK\t*\ta new note\n', encoding='utf-8')
        self.ok.unlink()
        code, out = self.run_freeze()
        self.assertEqual(code, 0, out)
        self.assertIn('keep-freeze: 0 added, 0 uncarried', out)

    def test_a_keep_row_whose_manifest_row_is_gone_is_uncarried(self) -> None:
        # The ok row needs a link or accident row, the keep rows an en-* row
        # with the same topic and id; the wrong kind does not carry it.
        self.manifest.write_text(
            MAP_HEAD + 'en-accident\t*\t\tTalk\t\tnote\n'
            'link\t12\t\tduty\t\t\n', encoding='utf-8')
        code, out = self.run_freeze()
        self.assertEqual(code, 1)
        self.assertIn('keep-freeze: uncarried topic-graph-keep.tsv:'
                      '3 duty 12', out)
        self.assertIn('keep-freeze: uncarried topic-collisions-ok.tsv:2 lanza 34', out)
        self.assertIn('keep-freeze: 0 added, 2 uncarried', out)

    def test_deleted_keep_files_need_no_manifest_rows(self) -> None:
        self.keep.unlink()
        self.ok.unlink()
        self.manifest.write_text(MAP_HEAD, encoding='utf-8')
        code, out = self.run_freeze()
        self.assertEqual(code, 0, out)

    def test_an_unreadable_baseline_is_an_error(self) -> None:
        self.commit = '0' * 40
        with self.assertRaises(SystemExit):
            self.run_freeze()


if __name__ == '__main__':
    unittest.main()
