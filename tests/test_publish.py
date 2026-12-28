"""The GitHub draft release and its refusals (tools/build/publish.py).

Each test runs real git in a throwaway repository with a bare `origin`
beside it; `gh` is a fake that records its calls.
"""
from __future__ import annotations

import contextlib
from collections.abc import Sequence
import io
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import zipfile

from fixture_layers import Declared, build, isolated_git_env, write
from tools import layout
from tools.build import publish, release

HEADER = '# layer\tversion\tsha256\tnote\n'


class FakeGh:
    """Answers `gh release view` and `gh release create` as scripted."""

    def __init__(self, view: tuple[int, str] = (1, 'release not found'),
                 create: tuple[int, str] = (0, 'https://github.com/o/r/releases/tag/v1')) -> None:
        self.view = view
        self.create = create
        self.calls: list[list[str]] = []
        # What the release holds once `create` ran: None for the zips sent.
        self.held: list[str] | None = None

    def __call__(self, args: Sequence[str]) -> subprocess.CompletedProcess[str]:
        self.calls.append(list(args))
        made = next((call for call in self.calls[:-1] if call[1] == 'create'), None)
        if args[:2] == ['release', 'view'] and made is not None:
            names = [Path(name).name for name in made if name.endswith('.zip')] \
                if self.held is None else self.held
            return subprocess.CompletedProcess(list(args), 0, '\n'.join(names), '')
        code, text = self.view if args[:2] == ['release', 'view'] else self.create
        return subprocess.CompletedProcess(list(args), code, text if code == 0 else '',
                                           '' if code == 0 else text)


def make_base(base: Path, env: dict[str, str]) -> tuple[str, str]:
    """What every test starts from: a repository at `base/repo` whose three
    commits are pushed to a bare `base/origin.git`, a releases table with
    one zipped release per layer built from the middle commit, and release
    notes. Returns the first commit and the middle one."""
    root = base / 'repo'
    root.mkdir(parents=True)
    tree = build(root,
                 Declared('core', masters=['M'], plugins=[('M (es)', 'M')], version='1.0.0'),
                 Declared('mod', parent='core', mod='Mod.esp'))
    table = write(tree.place('core', 'releases'), HEADER)

    def sh(*args: str) -> str:
        return subprocess.run(['git', *args], cwd=root, env=env, check=True,
                              capture_output=True, text=True).stdout.strip()
    sh('init', '-q', '-b', 'master')
    subprocess.run(['git', 'init', '-q', '--bare', str(base / 'origin.git')],
                   env=env, check=True, capture_output=True)
    sh('remote', 'add', 'origin', str(base / 'origin.git'))
    sh('add', '.')
    sh('commit', '-q', '-m', 'start')
    start = sh('rev-parse', 'HEAD')
    sh('commit', '-q', '--allow-empty', '-m', 'fix')
    commit = sh('rev-parse', 'HEAD')
    sh('commit', '-q', '--allow-empty', '-m', 'after')
    sh('push', '-q', 'origin', 'master')
    write(base / 'notes.md', '## core 1.0.0\n\n- Arreglado el «diario».\n')
    for item in tree.ordered():
        # Zip a folder for the layer and record its row, as `just release` does.
        folder = root / 'stage' / item.id / item.release
        write(folder / 'a.txt', f'{item.id} files')
        write(folder / 'sub' / 'b.txt', 'b')
        release.write_zip(folder, tree.releases() / release.archive_name(item.release,
                                                                        item.version))
        with table.open('a', encoding='utf-8') as stream:
            stream.write(f'{item.id}\t{item.version}\t{release.content_hash(folder)}\t'
                         f'{release.BUILT_FROM}{commit[:12]}\n')
    return start, commit


class PublishTests(unittest.TestCase):
    template: Path
    start: str
    commit: str

    @classmethod
    def setUpClass(cls) -> None:
        # Made once and copied for each test: making it runs git about ten
        # times, which was most of a test's time.
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.template = Path(temp.name) / 'base'
        cls.start, cls.commit = make_base(cls.template, isolated_git_env())

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name) / 'base'
        shutil.copytree(self.template, base, symlinks=True)
        # The copy's origin is the copied bare repository.
        config = base / 'repo' / '.git' / 'config'
        text = config.read_text(encoding='utf-8')
        self.assertIn(str(self.template / 'origin.git'), text)
        config.write_text(text.replace(str(self.template / 'origin.git'),
                                       str(base / 'origin.git')), encoding='utf-8')
        self.root = base / 'repo'
        self.env = isolated_git_env()
        self.git = publish.runner('git', self.root, self.env)
        self.tree = layout.Tree(self.root)
        self.table = self.tree.place('core', 'releases')
        self.notes = str(base / 'notes.md')
        self.zips = {item.id: self.tree.releases() / release.archive_name(item.release,
                                                                          item.version)
                     for item in self.tree.ordered()}

    def sh(self, *args: str) -> str:
        return subprocess.run(['git', *args], cwd=self.root, env=self.env, check=True,
                              capture_output=True, text=True).stdout.strip()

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
        code, out, err, fake = self.main('--notes-file', self.notes)
        self.assertEqual(code, 0, err)
        notes = self.tree.tmp('core') / 'release-notes-v1.0.0.md'
        self.assertEqual(fake.calls, [
            ['release', 'view', 'v1.0.0'],
            ['release', 'create', 'v1.0.0', '--draft', '--target', self.commit,
             '--title', '1.0.0', '--notes-file', str(notes),
             str(self.zips['core']), str(self.zips['mod'])],
            ['release', 'view', 'v1.0.0', '--json', 'assets', '--jq', '.assets[].name']])
        self.assertEqual(notes.read_text(encoding='utf-8'),
                         '## core 1.0.0\n\n- Arreglado el «diario».\n')
        self.assertIn('https://github.com/o/r/releases/tag/v1', out)

    def test_the_bundle_needs_its_row_and_is_uploaded_last(self) -> None:
        write(self.tree.place('core', 'errata'), '')
        self.assertIn('no releases.tsv row for core-completo 1.0.0',
                      self.refused('--notes-file', self.notes))
        folder = self.root / 'stage' / 'bundle' / 'core-completo'
        write(folder / 'a.txt', 'every layer')
        bundle = self.tree.releases() / release.archive_name('core-completo', '1.0.0')
        release.write_zip(folder, bundle)
        with self.table.open('a', encoding='utf-8') as stream:
            stream.write(f'core-completo\t1.0.0\t{"0" * 64}\t'
                         f'{release.BUILT_FROM}{self.commit[:12]}\n')
        self.assertIn('core-completo-1.0.0.zip does not hold what its row records',
                      self.refused('--notes-file', self.notes))
        self.rewrite_rows('0' * 64, release.content_hash(folder))
        code, _, err, fake = self.main('--notes-file', self.notes)
        self.assertEqual(code, 0, err)
        self.assertEqual(fake.calls[-2][-3:],
                         [str(self.zips['core']), str(self.zips['mod']), str(bundle)])

    def test_a_tag_on_the_commit_is_no_refusal(self) -> None:
        self.sh('tag', '-a', '-m', 'v', 'v1.0.0', self.commit)
        self.sh('push', '-q', 'origin', 'v1.0.0')
        code, _, err, _ = self.main('--notes-file', self.notes)
        self.assertEqual(code, 0, err)

    def test_a_missing_row_is_refused(self) -> None:
        self.table.write_text(''.join(line for line in self.table.read_text().splitlines(True)
                                      if not line.startswith('mod\t')))
        self.assertIn('no releases.tsv row for mod 1.0.0', self.refused('--notes-file', self.notes))

    def test_rows_naming_two_commits_are_refused(self) -> None:
        text = self.table.read_text()
        last = text.rindex(self.commit[:12])
        self.table.write_text(text[:last] + self.start[:12] + text[last + 12:])
        self.assertIn('different commits', self.refused('--notes-file', self.notes))

    def test_an_unknown_commit_is_refused(self) -> None:
        self.rewrite_rows(self.commit[:12], 'deadbeef0000')
        self.assertIn('not in this clone', self.refused('--notes-file', self.notes))

    def test_a_missing_zip_is_refused_and_a_dirty_one_is_not_read(self) -> None:
        dirty = self.zips['mod'].with_name('mod-1.0.0-dirty.zip')
        self.zips['mod'].rename(dirty)
        self.assertIn('mod-1.0.0.zip is missing', self.refused('--notes-file', self.notes))

    def test_a_zip_with_other_content_is_refused(self) -> None:
        item = self.tree.layer('mod')
        folder = self.root / 'other' / item.release
        write(folder / 'a.txt', 'changed')
        release.write_zip(folder, self.zips['mod'])
        self.assertIn('does not hold what its row records',
                      self.refused('--notes-file', self.notes))

    def test_a_commit_origin_lacks_is_refused(self) -> None:
        self.sh('commit', '-q', '--allow-empty', '-m', 'unpushed')
        local = self.sh('rev-parse', 'HEAD')
        self.rewrite_rows(self.commit[:12], local[:12])
        self.assertIn('push it (or fetch) first', self.refused('--notes-file', self.notes))

    def test_a_note_naming_no_commit_is_refused(self) -> None:
        self.rewrite_rows(f'built from {self.commit[:12]}\n', 'built from nope\n')
        self.assertIn('names no commit', self.refused('--notes-file', self.notes))

    def test_a_missing_origin_master_is_refused(self) -> None:
        self.sh('update-ref', '-d', 'refs/remotes/origin/master')
        self.assertIn('cannot compare', self.refused('--notes-file', self.notes))

    def test_an_unreachable_remote_is_refused(self) -> None:
        self.sh('remote', 'set-url', 'origin', str(self.root / 'missing.git'))
        self.assertIn('cannot read the remote tags', self.refused('--notes-file', self.notes))

    def test_a_zip_with_a_stray_entry_is_refused(self) -> None:
        with zipfile.ZipFile(self.zips['mod'], 'a') as archive:
            archive.writestr('stray.txt', 'x')
        self.assertIn('cannot be read', self.refused('--notes-file', self.notes))

    def test_an_unreadable_notes_file_is_refused(self) -> None:
        self.assertIn('cannot read', self.refused('--notes-file', str(self.root / 'none.md')))

    def test_a_local_tag_elsewhere_is_refused(self) -> None:
        self.sh('tag', 'v1.0.0', self.start)
        self.assertIn('the local tag v1.0.0 names', self.refused('--notes-file', self.notes))

    def test_a_remote_tag_elsewhere_is_refused(self) -> None:
        self.sh('tag', '-a', '-m', 'v', 'v1.0.0', self.start)
        self.sh('push', '-q', 'origin', 'v1.0.0')
        self.sh('tag', '-d', 'v1.0.0')
        self.assertIn('the remote tag v1.0.0 names ' + self.start[:12],
                      self.refused('--notes-file', self.notes))

    def test_an_existing_release_is_refused(self) -> None:
        self.assertIn('has a release for v1.0.0',
                      self.refused('--notes-file', self.notes, gh=FakeGh(view=(0, 'v1.0.0'))))

    def test_a_gh_failure_other_than_not_found_is_refused(self) -> None:
        err = self.refused('--notes-file', self.notes, gh=FakeGh(view=(1, 'HTTP 401: Bad creds')))
        self.assertIn('HTTP 401', err)

    def test_a_failed_create_fails(self) -> None:
        code, _, err, _ = self.main('--notes-file', self.notes, gh=FakeGh(create=(1, 'boom')))
        self.assertEqual(code, 1)
        self.assertIn('gh release create failed: boom', err)
        self.assertIn('gh release delete v1.0.0 --yes', err)

    def test_a_draft_that_lacks_a_zip_fails(self) -> None:
        # TOOL-0924: the owner would publish it with a file missing.
        fake = FakeGh()
        fake.held = [self.zips['core'].name]
        code, _, err, _ = self.main('--notes-file', self.notes, gh=fake)
        self.assertEqual(code, 1)
        self.assertIn('does not show the 2 zips sent', err)
        self.assertNotIn('delete', [call[1] for call in fake.calls])


if __name__ == '__main__':
    unittest.main()
