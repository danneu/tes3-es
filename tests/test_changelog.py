"""The release notes read from `Changelog:` trailers (tools/build/changelog.py)."""
from __future__ import annotations

import contextlib
import io
from pathlib import Path
import subprocess
import tempfile
import unittest

from fixture_layers import Declared, build, isolated_git_env
from tools import layout
from tools.build import changelog

LAYERS = ['core', 'mod']


class Repo:
    """A throwaway git repository with empty commits."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.env = isolated_git_env()
        self.run = changelog.runner('git', root, self.env)
        self.git('init', '-q', '-b', 'master')

    def git(self, *args: str) -> str:
        return subprocess.run(['git', *args], cwd=self.root, env=self.env, check=True,
                              capture_output=True, text=True).stdout.strip()

    def commit(self, *paragraphs: str) -> str:
        message = [part for paragraph in paragraphs for part in ('-m', paragraph)]
        self.git('commit', '-q', '--allow-empty', *message)
        return self.git('rev-parse', 'HEAD')


class TrailerTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Repo(Path(temp.name))
        self.start = self.repo.commit('start')

    def read(self) -> changelog.Changelog:
        return changelog.read(self.repo.run, f'{self.start}..HEAD', LAYERS)

    def test_two_trailers_on_one_commit_keep_accents_and_quotes(self) -> None:
        first = self.repo.commit('fix: one', 'Why.',
                                 'Changelog: core: El «Señor» de Vivec ya no repite ¿qué?\n'
                                 'Changelog: mod: Añadida la línea de Ajira.')
        second = self.repo.commit('fix: two', 'Changelog: core: Otra corrección.')
        found = self.read()
        self.assertEqual(found.entries, [
            changelog.Entry(first, 'core', 'El «Señor» de Vivec ya no repite ¿qué?'),
            changelog.Entry(first, 'mod', 'Añadida la línea de Ajira.'),
            changelog.Entry(second, 'core', 'Otra corrección.')])
        self.assertEqual((found.warnings, found.errors), ([], []))

    def test_an_indented_continuation_is_one_entry(self) -> None:
        self.repo.commit('fix', 'Changelog: core: Un texto largo\n  que sigue aquí.')
        found = self.read()
        self.assertEqual([e.text for e in found.entries], ['Un texto largo que sigue aquí.'])
        self.assertEqual(found.warnings, [])

    def test_a_wrapped_trailer_git_drops_is_a_warning(self) -> None:
        commit = self.repo.commit('fix: wrapped', 'Changelog: core: Un texto\nque sigue.')
        found = self.read()
        self.assertEqual(found.entries, [])
        self.assertEqual(len(found.warnings), 1)
        self.assertEqual(found.warnings[0].commit, commit)
        self.assertIn('not read as a trailer', found.warnings[0].message)
        self.assertIn(commit[:12], found.warnings[0].shown('warning'))
        self.assertIn('fix: wrapped', found.warnings[0].shown('warning'))

    def test_a_wrapped_trailer_git_cuts_is_a_warning(self) -> None:
        # A Signed-off-by makes git accept the paragraph and keep the
        # first line alone.
        commit = self.repo.commit('fix', 'Changelog: core: Un texto\nque sigue.\n'
                                         'Signed-off-by: t <t@t>')
        found = self.read()
        self.assertEqual([e.text for e in found.entries], ['Un texto'])
        self.assertEqual([w.commit for w in found.warnings], [commit])
        self.assertIn('cut off', found.warnings[0].message)

    def test_unknown_layer_missing_layer_and_empty_text_are_errors(self) -> None:
        commit = self.repo.commit('fix', 'Changelog: other: Algo.\n'
                                         'Changelog: Un texto sin capa\n'
                                         'Changelog: core:\n'
                                         'Changelog: mod: Bien.')
        found = self.read()
        self.assertEqual([e.text for e in found.entries], ['Bien.'])
        messages = [problem.message for problem in found.errors]
        self.assertEqual({problem.commit for problem in found.errors}, {commit})
        self.assertEqual(len(messages), 3)
        self.assertIn("unknown layer 'other'", messages[0])
        self.assertIn('names no <layer>:', messages[1])
        self.assertIn('the text is empty', messages[2])

    def test_the_range_starts_at_the_highest_version_tag(self) -> None:
        self.repo.git('tag', 'v0.0.10')
        self.repo.commit('later')
        self.repo.git('tag', 'v0.0.9')
        self.assertEqual(changelog.last_tag(self.repo.run), 'v0.0.10')
        self.assertEqual(changelog.last_tag(self.repo.run, skip='v0.0.10'), 'v0.0.9')
        self.assertEqual(changelog.revision_range(self.repo.run, None, 'HEAD'), 'v0.0.10..HEAD')
        self.assertEqual(changelog.revision_range(self.repo.run, 'abc', 'HEAD'), 'abc..HEAD')

    def test_no_tag_and_no_since_is_refused(self) -> None:
        with self.assertRaisesRegex(changelog.ChangelogError, '--since'):
            changelog.revision_range(self.repo.run, None, 'HEAD')


class NotesTests(unittest.TestCase):
    def test_a_section_per_layer_in_tree_order(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            tree = build(Path(name), Declared('core', version='1.2.0'),
                         Declared('mod', parent='core', mod='Mod.esp'))
            text = changelog.notes(tree, [changelog.Entry('a', 'core', 'Uno.'),
                                          changelog.Entry('b', 'core', 'Dos.')])
        self.assertEqual(text, '## core 1.2.0\n\n- Uno.\n- Dos.\n\n'
                               '## mod 1.2.0\n\nSin cambios.\n')

    def test_main_prints_the_notes_and_fails_on_an_error(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            tree = build(root, Declared('core', version='1.0.0'),
                         Declared('mod', parent='core', mod='Mod.esp'))
            repo = Repo(root)
            start = repo.commit('start')
            repo.commit('fix', 'Changelog: mod: Arreglado.')
            out, err = io.StringIO(), io.StringIO()
            with layout.override(tree), contextlib.redirect_stdout(out), \
                    contextlib.redirect_stderr(err):
                self.assertEqual(changelog.main(['--since', start], git=repo.run), 0)
            self.assertEqual(out.getvalue(), '## core 1.0.0\n\nSin cambios.\n\n'
                                             '## mod 1.0.0\n\n- Arreglado.\n')
            repo.commit('fix', 'Changelog: nope: X.')
            with layout.override(tree), contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(err):
                self.assertEqual(changelog.main(['--since', start], git=repo.run), 1)
            self.assertIn("error: ", err.getvalue())


if __name__ == '__main__':
    unittest.main()
