"""The other sets a commit's `just precommit` checks (TOOL-0887).

Core's check run holds the bundle's set alone (TOOL-0647), so a commit
that changes what a set outside the bundle reads would pass precommit
unchecked. Every such set installs on the bundle's, so any check input
can change its results. This prints the head of each set outside the
bundle, one per line, when the working tree (staged, unstaged and
untracked inputs) changes a check input against HEAD beyond prose docs.

Otherwise it prints nothing and rebuilds those sets' stale records
itself (`refresh`): core's linkmap reads their games, which go stale
whenever core changes, even on a commit that touches only docs. When the
records are current this only checks them.

Rejected: always checking those sets (a warm run with nothing changed
still costs seconds on every docs-only commit); a hand-kept list of the
paths each set reads (it goes stale; the traced cache already skips what
did not change, tools/checks/cache.py).
"""
from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
import sys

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


def outside_games(tree: layout.Tree) -> list[str]:
    """Each mod layer of a set outside the bundle, heads first: the games
    core's linkmap may read (tools/links/linkmap.py#needed_below)."""
    out: list[str] = []
    for head in outside_heads(tree):
        out += [item.id for item in [tree.layer(head), *tree.below(head)]
                if item.mod is not None and item.id not in out]
    return out


def refresh(tree: layout.Tree, rebuild: Callable[[layout.Tree, list[str]], list[str]]) -> int:
    """Rebuild the stale records of every game outside the bundle with
    `rebuild` (tools/voice/rebuild.py#rebuild), as `just build-records
    <head>` does; return 1, saying why on stderr, if that fails."""
    from tools.voice.rebuild import RebuildError
    try:
        rebuild(tree, outside_games(tree))
    except (RebuildError, OSError) as error:
        print(f'precommit: cannot refresh the games core reads: {error}', file=sys.stderr)
        return 1
    return 0


def main() -> int:
    tree = layout.tree()
    heads = heads_to_check(tree, changed(ROOT))
    for head in heads:
        print(head)
    if heads:
        return 0
    from tools.voice import rebuild
    return refresh(tree, lambda t, layers: rebuild.rebuild(
        t, layers, note=lambda text: print(f'precommit: {text}', file=sys.stderr)))


if __name__ == '__main__':
    sys.exit(main())
