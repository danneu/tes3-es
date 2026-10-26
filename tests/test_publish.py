"""The GitHub draft release and its refusals (tools/build/publish.py).

Each test runs real git in a throwaway repository with a bare `origin`
beside it; `gh` is a fake that records its calls.
"""
from __future__ import annotations

import contextlib
from collections.abc import Sequence
import io
from pathlib import Path
import subprocess
import tempfile
import unittest
import zipfile

from fixture_layers import Declared, build, isolated_git_env, write
from tools import layout
from tools.build import changelog, publish, release

HEADER = '# layer\tversion\tsha256\tnote\n'


class FakeGh:
    """Answers `gh release view` and `gh release create` as scripted."""

    def __init__(self, view: tuple[int, str] = (1, 'release not found'),
                 create: tuple[int, str] = (0, 'https://github.com/o/r/releases/tag/v1')) -> None:
        self.view = view
        self.create = create
        self.calls: list[list[str]] = []

    def __call__(self, args: Sequence[str]) -> subprocess.CompletedProcess[str]:
        self.calls.append(list(args))
        code, text = self.view if args[:2] == ['release', 'view'] else self.create
        return subprocess.CompletedProcess(list(args), code, text if code == 0 else '',
                                           '' if code == 0 else text)


class PublishTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name)
        self.root = base / 'repo'
        self.root.mkdir()
        self.env = isolated_git_env()
        self.git = changelog.runner('git', self.root, self.env)
        self.tree = build(self.root,
                          Declared('core', masters=['M'], plugins=[('M (es)', 'M')],
                                   version='1.0.0'),
                          Declared('mod', parent='core', mod='Mod.esp'))
        self.table = write(self.tree.place('core', 'releases'), HEADER)
        self.sh('init', '-q', '-b', 'master')
        subprocess.run(['git', 'init', '-q', '--bare', str(base / 'origin.git')],
                       env=self.env, check=True, capture_output=True)
        self.sh('remote', 'add', 'origin', str(base / 'origin.git'))
        self.sh('add', '.')
        self.sh('commit', '-q', '-m', 'start')
        self.start = self.sh('rev-parse', 'HEAD')
        self.sh('commit', '-q', '--allow-empty', '-m', 'fix', '-m',
                'Changelog: core: Arreglado el «diario».')
        self.commit = self.sh('rev-parse', 'HEAD')
        self.sh('commit', '-q', '--allow-empty', '-m', 'after', '-m',
                'Changelog: mod: No va en estas notas.')
        self.sh('push', '-q', 'origin', 'master')
        self.zips: dict[str, Path] = {}
        for item in self.tree.ordered():
            self.release(item.id, f'{item.id} files', self.commit)

    def sh(self, *args: str) -> str:
        return subprocess.run(['git', *args], cwd=self.root, env=self.env, check=True,
                              capture_output=True, text=True).stdout.strip()

    def release(self, layer: str, text: str, commit: str) -> None:
        """Zip a folder for the layer and record its row, as `just release` does."""
        item = self.tree.layer(layer)
        folder = self.root / 'stage' / layer / item.release
        write(folder / 'a.txt', text)
        write(folder / 'sub' / 'b.txt', 'b')
        target = self.tree.releases() / release.archive_name(item.release, item.version)
        release.write_zip(folder, target)
        self.zips[layer] = target
        with self.table.open('a', encoding='utf-8') as stream:
            stream.write(f'{layer}\t{item.version}\t{release.content_hash(folder)}\t'
                         f'{release.BUILT_FROM}{commit[:12]}\n')

    def rewrite_rows(self, old: str, new: str) -> None:
        self.table.write_text(self.table.read_text().replace(old, new))

    def main(self, *argv: str, gh: FakeGh | None = None) -> tuple[int, str, str, FakeGh]:
        fake = gh or FakeGh()
        out, err = io.StringIO(), io.StringIO()
        with layout.override(self.tree), contextlib.redirect_stdout(out), \
                contextlib.redirect_stderr(err):
            code = publish.main(list(argv), git=self.git, gh=fake)
        return code, out.getvalue(), err.getvalue(), fake

    def refused(self, *argv: str, gh: FakeGh | None = None) -> str:
        code, _, err, fake = self.main(*argv, gh=gh)
        self.assertEqual(code, 1, err)
        self.assertNotIn(['release', 'create'], [call[:2] for call in fake.calls])
        self.assertIn('publish: refused: ', err)
        return err

    def test_success_creates_the_draft_with_the_exact_argv(self) -> None:
        code, out, err, fake = self.main('--since', self.start)
        self.assertEqual(code, 0, err)
        notes = self.tree.tmp('core') / 'release-notes-v1.0.0.md'
        self.assertEqual(fake.calls, [
            ['release', 'view', 'v1.0.0'],
            ['release', 'create', 'v1.0.0', '--draft', '--target', self.commit,
             '--title', '1.0.0', '--notes-file', str(notes),
             str(self.zips['core']), str(self.zips['mod'])]])
        self.assertEqual(notes.read_text(encoding='utf-8'),
                         '## core 1.0.0\n\n- Arreglado el «diario».\n\n'
                         '## mod 1.0.0\n\nSin cambios.\n')
        self.assertIn('https://github.com/o/r/releases/tag/v1', out)

    def test_the_range_starts_at_the_previous_tag(self) -> None:
        self.sh('tag', 'v0.9.0', self.start)
        code, _, err, fake = self.main()
        self.assertEqual(code, 0, err)
        notes = self.tree.tmp('core') / 'release-notes-v1.0.0.md'
        self.assertIn('Arreglado', notes.read_text(encoding='utf-8'))

    def test_a_tag_on_the_commit_is_no_refusal_and_no_start(self) -> None:
        self.sh('tag', '-a', '-m', 'v', 'v1.0.0', self.commit)
        self.sh('push', '-q', 'origin', 'v1.0.0')
        self.assertIn('--since', self.refused())
        code, _, err, _ = self.main('--since', self.start)
        self.assertEqual(code, 0, err)

    def test_notes_file_replaces_the_trailers(self) -> None:
        given = write(self.root / 'notes.md', '## Notas a mano\n')
        code, _, err, fake = self.main('--notes-file', str(given))
        self.assertEqual(code, 0, err)
        notes = self.tree.tmp('core') / 'release-notes-v1.0.0.md'
        self.assertEqual(notes.read_text(encoding='utf-8'), '## Notas a mano\n')
        self.assertEqual(fake.calls[-1][:2], ['release', 'create'])

    def test_no_tag_and_no_since_is_refused(self) -> None:
        self.assertIn('pass --since', self.refused())

    def test_a_missing_row_is_refused(self) -> None:
        self.table.write_text(''.join(line for line in self.table.read_text().splitlines(True)
                                      if not line.startswith('mod\t')))
        self.assertIn('no releases.tsv row for mod 1.0.0', self.refused('--since', self.start))

    def test_rows_naming_two_commits_are_refused(self) -> None:
        text = self.table.read_text()
        last = text.rindex(self.commit[:12])
        self.table.write_text(text[:last] + self.start[:12] + text[last + 12:])
        self.assertIn('different commits', self.refused('--since', self.start))

    def test_an_unknown_commit_is_refused(self) -> None:
        self.rewrite_rows(self.commit[:12], 'deadbeef0000')
        self.assertIn('not in this clone', self.refused('--since', self.start))

    def test_a_missing_zip_is_refused_and_a_dirty_one_is_not_read(self) -> None:
        dirty = self.zips['mod'].with_name('mod-1.0.0-dirty.zip')
        self.zips['mod'].rename(dirty)
        self.assertIn('mod-1.0.0.zip is missing', self.refused('--since', self.start))

    def test_a_zip_with_other_content_is_refused(self) -> None:
        item = self.tree.layer('mod')
        folder = self.root / 'other' / item.release
        write(folder / 'a.txt', 'changed')
        release.write_zip(folder, self.zips['mod'])
        self.assertIn('does not hold what its row records',
                      self.refused('--since', self.start))

    def test_a_commit_origin_lacks_is_refused(self) -> None:
        self.sh('commit', '-q', '--allow-empty', '-m', 'unpushed')
        local = self.sh('rev-parse', 'HEAD')
        self.rewrite_rows(self.commit[:12], local[:12])
        self.assertIn('push it (or fetch) first', self.refused('--since', self.start))

    def test_a_note_naming_no_commit_is_refused(self) -> None:
        self.rewrite_rows(f'built from {self.commit[:12]}\n', 'built from nope\n')
        self.assertIn('names no commit', self.refused('--since', self.start))

    def test_a_missing_origin_master_is_refused(self) -> None:
        self.sh('update-ref', '-d', 'refs/remotes/origin/master')
        self.assertIn('cannot compare', self.refused('--since', self.start))

    def test_an_unreachable_remote_is_refused(self) -> None:
        self.sh('remote', 'set-url', 'origin', str(self.root / 'missing.git'))
        self.assertIn('cannot read the remote tags', self.refused('--since', self.start))

    def test_a_zip_with_a_stray_entry_is_refused(self) -> None:
        with zipfile.ZipFile(self.zips['mod'], 'a') as archive:
            archive.writestr('stray.txt', 'x')
        self.assertIn('cannot be read', self.refused('--since', self.start))

    def test_an_unreadable_notes_file_is_refused(self) -> None:
        self.assertIn('cannot read', self.refused('--notes-file', str(self.root / 'none.md')))

    def test_a_local_tag_elsewhere_is_refused(self) -> None:
        self.sh('tag', 'v1.0.0', self.start)
        self.assertIn('the local tag v1.0.0 names', self.refused('--since', self.start))

    def test_a_remote_tag_elsewhere_is_refused(self) -> None:
        self.sh('tag', '-a', '-m', 'v', 'v1.0.0', self.start)
        self.sh('push', '-q', 'origin', 'v1.0.0')
        self.sh('tag', '-d', 'v1.0.0')
        self.assertIn('the remote tag v1.0.0 names ' + self.start[:12],
                      self.refused('--since', self.start))

    def test_an_existing_release_is_refused(self) -> None:
        self.assertIn('has a release for v1.0.0',
                      self.refused('--since', self.start, gh=FakeGh(view=(0, 'v1.0.0'))))

    def test_a_gh_failure_other_than_not_found_is_refused(self) -> None:
        err = self.refused('--since', self.start, gh=FakeGh(view=(1, 'HTTP 401: Bad creds')))
        self.assertIn('HTTP 401', err)

    def test_changelog_errors_are_refused(self) -> None:
        self.sh('commit', '-q', '--allow-empty', '-m', 'bad', '-m', 'Changelog: nope: X.')
        bad = self.sh('rev-parse', 'HEAD')
        self.sh('push', '-q', 'origin', 'master')
        self.rewrite_rows(self.commit[:12], bad[:12])
        err = self.refused('--since', self.start)
        self.assertIn("unknown layer 'nope'", err)
        self.assertIn('trailers have errors', err)

    def test_a_failed_create_fails(self) -> None:
        code, _, err, _ = self.main('--since', self.start, gh=FakeGh(create=(1, 'boom')))
        self.assertEqual(code, 1)
        self.assertIn('gh release create failed: boom', err)


if __name__ == '__main__':
    unittest.main()
