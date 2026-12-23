"""Fixture layer trees: tests declare throwaway layers through tools.layout.

A test that needs layers builds them the way the real tree does, with a
layer.toml each (plan/261020-0900/PO2), and writes every part where
`Tree.place` says, so a change of the layout's convention moves the
fixtures with it.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import os
from pathlib import Path
import shutil

from tools import layout
from tools.build import record

# A fixture tree's mod layers are built by hand, and seal no record, so
# the readers' check (tools/build/record.py#vouch) passes on the trees
# `build` made (`FIXTURES`) and runs on any other. Its own tests call
# `REAL_VOUCH` on a fixture tree.
REAL_VOUCH = record.vouch
FIXTURES: set[Path] = set()


def unchecked(tree: layout.Tree, layer: str) -> None:
    """`record.vouch`, except on a fixture tree, whose every build vouches."""
    if Path(tree.root).resolve() not in FIXTURES:
        REAL_VOUCH(tree, layer)


setattr(record, 'vouch', unchecked)


@dataclass
class Declared:
    """One layer of a fixture tree."""
    id: str
    parent: str | None = None
    masters: list[str] = field(default_factory=list)
    plugins: list[tuple[str, str]] = field(default_factory=list)
    version: str = '0.0.0'
    mod: str | None = None
    draft: bool = False
    deviations: str | None = None
    after: list[str] = field(default_factory=list)
    author: str | None = None
    in_parent: bool = False
    bundle: bool = True
    before: list[str] = field(default_factory=list)
    plain_links: bool = False
    without: list[str] = field(default_factory=list)
    joins: str | None = None
    donors: list[str] = field(default_factory=list)
    leaves_to: str | None = None


def build(root: Path, *layers: Declared, decisions: str | None = None) -> layout.Tree:
    """Declare `layers` under `root` and parse them; `decisions` is written
    where the layout places the decision log."""
    for layer in layers:
        layout.write_layer(root, layer.id, layer.parent, layer.masters, layer.plugins,
                           version=layer.version, mod=layer.mod,
                           draft=layer.draft, deviations=layer.deviations,
                           after=layer.after, author=layer.author,
                           in_parent=layer.in_parent, bundle=layer.bundle,
                           before=layer.before, plain_links=layer.plain_links,
                           without=layer.without, joins=layer.joins, donors=layer.donors,
                           leaves_to=layer.leaves_to)
    tree = layout.Tree(root)
    FIXTURES.add(Path(root).resolve())
    if decisions is not None:
        path = tree.doc('decisions')
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(decisions, encoding='utf-8')
    return tree


def build_plugins(tree: layout.Tree, layer: str) -> None:
    """What `just build` leaves for a translation layer's game to be read
    (tools/checks/merge_order.py#files), so tools/links/markup.py#rows can
    key its topics: an English dump of each master, empty when the test
    wrote none, and each plugin of the ancestry joined from its split
    folder, empty when the folder is missing. Call it again after the
    test edits those plugins."""
    from tools.tree import split
    for master in tree.masters(layer):
        dump = tree.english(master)
        if not dump.exists():
            write(dump, '[]')
    for item in tree.ancestry(layer):
        for plugin, folder in zip(item.plugins, tree.plugin_dirs(item.id)):
            joined = tree.tmp(item.id) / f'{plugin.directory}.json'
            joined.parent.mkdir(parents=True, exist_ok=True)
            if folder.is_dir():
                split.join(str(folder), str(joined))
            else:
                joined.write_text('[]', encoding='utf-8')


def write(path: Path, text: str) -> Path:
    """Write a fixture file, making its folders."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')
    return path


def checkout(root: Path) -> Path:
    """Make `root` a checkout for a recipe or a tool process to run in:
    the real justfile, a `.git` folder and a copy of the tools and recipes, so
    `tools/repo.py#ROOT` is `root` and every path the layout gives is the
    fixture's, never the real tree's. Returns `root`."""
    from tools.repo import ROOT
    root.mkdir(parents=True, exist_ok=True)
    shutil.copy(ROOT / 'justfile', root / 'justfile')
    (root / '.git').mkdir(exist_ok=True)
    # Python and recipes only: tools/voice holds a web app's packages.
    shutil.copytree(ROOT / 'tools', root / 'tools', ignore=lambda folder, names: [
        name for name in names if name in ('__pycache__', 'node_modules')
        or not (name.endswith(('.py', '.just')) or (Path(folder) / name).is_dir())])
    return root


def isolated_git_env() -> dict[str, str]:
    """The environment for git in a throwaway repository: no GIT_* variable
    (git exports GIT_INDEX_FILE and GIT_DIR to a hook it runs, which would point
    a test's `git init` or `git add` at the real repository) and no global
    or system config. Automatic maintenance is off: git runs it detached
    after a commit, and its lock files come and go while a test copies the
    repository (shutil.copytree then fails on a vanished
    objects/maintenance.lock)."""
    env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1',
               GIT_AUTHOR_NAME='t', GIT_AUTHOR_EMAIL='t@t',
               GIT_COMMITTER_NAME='t', GIT_COMMITTER_EMAIL='t@t',
               GIT_CONFIG_COUNT='2',
               GIT_CONFIG_KEY_0='maintenance.auto', GIT_CONFIG_VALUE_0='false',
               GIT_CONFIG_KEY_1='gc.auto', GIT_CONFIG_VALUE_1='0')
    return env
