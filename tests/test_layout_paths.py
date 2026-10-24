"""Only the layout module spells a layer path (plan/261020-0900/I1, PO1).

The scan reads the tools, the justfile, the hook and the workflow, and the
tests for paths of the real tree, with path-shaped patterns only: where a
layer's part lives (its folders, its multi-part files, its keep files), the
quoted names of the real tree's masters and plugin directories, `layers/`
and the shared English dumps. A match outside tools/layout.py, a
layer.toml and the scripts/ alias fails.
"""
from __future__ import annotations

from pathlib import PurePosixPath
import re
import subprocess
import unittest

from tools import layout

# Files that may spell layer paths: the module that owns them, the alias it
# outlives (plan/261020-0900/FU1), and this test, which names the patterns.
EXEMPT: frozenset[str] = frozenset({'tools/layout.py', 'scripts/pass6/checks.sh',
                                    'tests/test_layout_paths.py'})
SCANNED: tuple[str, ...] = ('tools', 'justfile', '.githooks', '.claude')
# In tests a fixture names its own masters and plugins and builds its layers
# through the module; only the real tree's layout paths are refused there.
TESTS: tuple[str, ...] = ('tests',)


def tokens(tree: layout.Tree, real_names: bool) -> set[str]:
    """The path-shaped spellings of where the real tree's parts live; with
    `real_names`, also the keep files' names and the quoted names of the real
    tree's masters and plugin directories, which a test fixture may reuse
    for its own files."""
    found: set[str] = {layout.LAYERS_DIR + '/', layout.ENGLISH + '/'}
    for part, spec in layout.PARTS.items():
        if layout.is_directory(part):
            found.add(spec.path + '/')
            found.add(spec.path.split('/')[0] + '/')
        elif '/' in spec.path:
            found.add(spec.path)
        if spec.path.startswith('keep/'):
            found.add(spec.path.split('/')[0] + '/')
            if real_names:
                found.add(PurePosixPath(spec.path).name)
    if real_names:
        for item in tree.ordered():
            for name in [*item.masters, *(plugin.directory for plugin in item.plugins)]:
                found.add(f'"{name}"')
                found.add(f"'{name}'")
    return found


def matches(paths: tuple[str, ...], spellings: set[str]) -> list[str]:
    root = layout.checkout().root
    pattern = re.compile(r'(?<![\w./-])(' + '|'.join(
        re.escape(token) for token in sorted(spellings, key=len, reverse=True)) + ')')
    # The tracked files and the new ones a commit would add; a tracked file
    # the working tree deleted is not scanned.
    listed = subprocess.run(['git', 'ls-files', '-z', '--cached', '--others',
                             '--exclude-standard', '--', *paths], cwd=root,
                            capture_output=True, check=True).stdout.decode().split('\0')
    found: list[str] = []
    for name in listed:
        if not name or name in EXEMPT or name.startswith(layout.LAYERS_DIR + '/'):
            continue
        if not (root / name).is_file():
            continue
        try:
            text = (root / name).read_text(encoding='utf-8')
        except UnicodeDecodeError:
            continue
        for number, line in enumerate(text.splitlines(), 1):
            found += [f'{name}:{number}: {m.group(1)}' for m in pattern.finditer(line)]
    return found


class LayoutPathsTest(unittest.TestCase):
    def test_only_the_layout_module_spells_a_layer_path(self) -> None:
        tree = layout.checkout()
        self.assertEqual(matches(SCANNED, tokens(tree, real_names=True)), [])
        self.assertEqual(matches(TESTS, tokens(tree, real_names=False)), [])

    def test_a_planted_spelling_is_found(self) -> None:
        tree = layout.checkout()
        spellings = tokens(tree, real_names=True)
        pattern = re.compile(r'(?<![\w./-])(' + '|'.join(
            re.escape(token) for token in sorted(spellings, key=len, reverse=True)) + ')')
        dupes_keep = layout.PARTS['dupes-keep'].path
        for planted in (f'open("{dupes_keep}")', "x = 'tmp/en/a.json'",
                        f'"{tree.layer().masters[0]}"', 'see layers/core'):
            with self.subTest(planted=planted):
                self.assertIsNotNone(pattern.search(planted))
        for allowed in ('tools/terms/term.py', 'the tmp/english dump', 'tools/edit/ctx.py'):
            with self.subTest(allowed=allowed):
                self.assertIsNone(pattern.search(allowed))


if __name__ == '__main__':
    unittest.main()
