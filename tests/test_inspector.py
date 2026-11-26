"""The door to danmw-inspect (tools/checks/inspector.py#run): what the tool
writes to stderr reaches the check's log and never changes what it parsed."""
from __future__ import annotations

import contextlib
import io
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

from tools.checks import inspector

ORDER = (Path('Morrowind.esm'), Path('Tamriel_Data.esm'), Path('Tamriel_Data (es).esp'))
WARNING = 'danmw-inspect: warning: Tamriel_Data.esm: INFO 123 names no topic'


def ran(stdout: str, stderr: str, code: int = 0) -> list[dict[str, object]]:
    """`inspector.run` over a faked process, with our stderr captured."""
    done = subprocess.CompletedProcess(args=[], returncode=code, stdout=stdout, stderr=stderr)
    with patch.object(inspector.subprocess, 'run', return_value=done):
        return inspector.run('locals', ORDER)


class RunTests(unittest.TestCase):
    def test_a_clean_exit_shows_its_warnings_and_parses_stdout_as_before(self) -> None:
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            out = ran('{"id":"a","locals":[]}\n', f'{WARNING}\n\n')
        self.assertEqual(out, [{'id': 'a', 'locals': []}])
        self.assertEqual(err.getvalue().splitlines(), [
            'danmw-inspect locals over 3 files ending in Tamriel_Data (es).esp:',
            f'  {WARNING}'])

    def test_a_clean_exit_with_nothing_on_stderr_prints_nothing(self) -> None:
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            ran('', '')
        self.assertEqual(err.getvalue(), '')

    def test_a_failed_exit_still_raises_with_its_stderr(self) -> None:
        with self.assertRaisesRegex(inspector.InspectError, 'exited 2: bad master'):
            ran('', 'bad master\n', code=2)


if __name__ == '__main__':
    unittest.main()
