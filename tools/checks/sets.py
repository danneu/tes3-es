"""The other sets a commit's `just precommit` checks (TOOL-0887).

Core's check run holds the bundle's set alone (TOOL-0647), so a commit
that changes what a set outside the bundle reads would pass precommit
unchecked. Every such set installs on the bundle's, so any check input
can change its results. This prints the head of each set outside the
bundle, one per line, when the working tree (staged, unstaged and
untracked inputs) changes a check input against HEAD beyond prose docs,
and prints nothing otherwise.

Rejected: always checking those sets (a warm run with nothing changed
still costs seconds on every docs-only commit); a hand-kept list of the
paths each set reads (it goes stale; the traced cache already skips what
did not change, tools/checks/cache.py).
"""
from __future__ import annotations

import sys
from pathlib import Path

from tools import layout
from tools.checks.runner import git, is_input, nul_paths, untracked_inputs, without_git_env
from tools.repo import ROOT


def changed(root: Path) -> list[str]:
    """Every check input the working tree changes against HEAD: tracked
    edits, staged or not, both sides of a rename, and untracked inputs."""
    tracked = nul_paths(git(root, 'diff', 'HEAD', '--no-renames', '--name-only', '-z', '--',
                            env=without_git_env()))
    return [path for path in tracked if is_input(path)] + untracked_inputs(root)


def prose(path: str) -> bool:
    """A doc no set outside the bundle needs to recheck: core's run holds
    the checks that read docs (`cites`, `digest`)."""
    return path.startswith('docs/') or ('/' not in path and path.endswith('.md'))


def outside_heads(tree: layout.Tree) -> list[str]:
    """The head of each set outside the bundle, in tree order."""
    heads: list[str] = []
    for item in tree.mods():
        head = tree.head(item.id)
        if head != tree.root_id and head not in heads:
            heads.append(head)
    return heads


def heads_to_check(tree: layout.Tree, paths: list[str]) -> list[str]:
    """The heads `just precommit` checks for a working tree changing
    `paths`: all of them unless every path is prose."""
    if all(prose(path) for path in paths):
        return []
    return outside_heads(tree)


def main() -> int:
    for head in heads_to_check(layout.tree(), changed(ROOT)):
        print(head)
    return 0


if __name__ == '__main__':
    sys.exit(main())
