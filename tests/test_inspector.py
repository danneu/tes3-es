"""The door to danmw-inspect (tools/checks/inspector.py#run): what the tool
writes to stderr reaches the check's log and never changes what it parsed,
and a topic type it refuses is taken out of the copy it reads (`mended`)."""
from __future__ import annotations

import contextlib
import io
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import fixture_esp as esp
from tools.checks import inspector

HAVE_TOOL = shutil.which(inspector.PROGRAM) is not None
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


def topic(*fields: tuple[bytes, bytes]) -> esp.Raw:
    """A DIAL of `news` with the subrecords `fields` after its name."""
    return esp.Raw(esp.record(b'DIAL', esp.sub(b'NAME', esp.z('news'))
                              + b''.join(esp.sub(tag, body) for tag, body in fields)))


DELE = (b'DELE', bytes(4))
LONG = topic((b'DATA', bytes(4)), DELE)  # as Morrowind Rebirth deletes a topic
# Other records whose DATA is longer than a byte.
OTHERS = [esp.Dialogue('rumors'), esp.Line('1', text='DIAL DATA'), esp.Text('s', 'Begin s\r\nEnd')]


class MendedTests(unittest.TestCase):
    """A DIAL whose DATA is not one byte (tools/checks/inspector.py#mended)."""

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def plugin(self, name: str, *records: esp.Plugged, masters: tuple[str, ...] = ()) -> Path:
        return esp.plugin(self.root / name, list(masters), list(records))

    def test_only_the_odd_topic_type_is_dropped(self) -> None:
        for odd in (b'', bytes(2), bytes(4)):
            with self.subTest(size=len(odd)):
                path = self.plugin('a.esp', *OTHERS, topic((b'DATA', odd), DELE), *OTHERS)
                want = self.plugin('b.esp', *OTHERS, topic(DELE), *OTHERS).read_bytes()
                self.assertEqual(inspector.mended(path.read_bytes()), want)

    def test_a_plugin_without_one_is_handed_over_itself(self) -> None:
        good = self.plugin('good.esp', *OTHERS, esp.Dialogue('news', deleted=True))
        torn = self.root / 'torn.esp'
        torn.write_bytes(self.plugin('odd.esp', *OTHERS, LONG).read_bytes()[:-3])
        empty = self.root / 'empty.esp'
        empty.write_bytes(b'')
        order = (good, torn, empty, self.root / 'missing.esp')
        copies = self.root / 'copies'
        copies.mkdir()
        self.assertEqual(inspector.handed(order, copies), list(order))
        self.assertEqual(list(copies.iterdir()), [])

    @unittest.skipUnless(HAVE_TOOL, 'danmw-inspect is not on PATH (nix develop)')
    def test_the_tool_deletes_the_topic_and_the_file_stays(self) -> None:
        base = self.plugin('Base.esm', esp.Dialogue('rumors'), esp.Line('1'),
                           esp.Dialogue('news'), esp.Line('2'))
        mod = self.plugin('Mod.ESP', LONG, masters=('Base.esm',))
        later = self.plugin('Later.esp', masters=('Mod.ESP',))
        before = mod.read_bytes()
        rows = inspector.run('order', (base, mod, later))
        self.assertIn('rumors', str(rows))
        self.assertNotIn('news', str(rows))
        self.assertEqual(mod.read_bytes(), before)

    @unittest.skipUnless(HAVE_TOOL, 'danmw-inspect is not on PATH (nix develop)')
    def test_the_pinned_tool_still_needs_it(self) -> None:
        # When this fails, danmw reads such a file: delete `mended`.
        mod = self.plugin('Mod.ESP', LONG)
        done = subprocess.run([inspector.PROGRAM, 'order', str(mod)], capture_output=True)
        self.assertNotEqual(done.returncode, 0)


if __name__ == '__main__':
    unittest.main()
