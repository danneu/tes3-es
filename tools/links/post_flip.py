#!/usr/bin/env python3
"""PO6's frozen post-flip links, and the check that holds every line to them.

Usage:
    python3 -m tools.links.post_flip write [--layer ID] [--built]
    python3 -m tools.links.post_flip check [--layer ID]

Scaffolding for C8 to C10 of docs/plans/impl/261210-2200-core-markup-links.md
(PO6): it goes with C10. Those commits reword lines that were bent to make
or dodge a plain link. A reworded line must keep the links it showed after
the flip unless its batch declares the change.

The baseline is each spoken line's displayed links in the dialogue window
of the layer's game (tools/links/displayed.py): per line, the shown text
and each link's span text and target, every group taken in its view with
all its topics held. It is read from the commit `FROZEN`, the tree after
C7 and before C8, and cached in the checkouts' shared cache under its
commit (`cache_path`). `write` aligns and builds the layer, then makes it
from the tree, and refuses a tree whose layers differ from `FROZEN`
(`--built` skips the build, for a caller that just ran it); `check`, which
the check runner starts after the layer's build, makes it the same way when
it is missing, or from a worktree of `FROZEN` once the layers moved on
(`frozen_build`).

`check` computes the same links for the tree and compares each line with
the baseline. Span text may change: un-bending moves a marker onto the
plain word ("@fe#" for "fe verdadera"). How many times a line links each
target may not, unless the change is declared: the line's `link` or `drop`
rows for that target, in the links.tsv of any layer of the game, differ
from those at `FROZEN` (`Declared.allows`). That is what a batch's
`links_new` and `unprotect` write (tools/edit/batch.py). A new link row
allows a link where there was none, a removed one no link where there was
one; a line that links a kept target more or less often than before
declares it by changing the row's note. A row with a dialogue applies to
that dialogue's line alone. A speaker-sex copy (`<id>F`) shares its line's rows
(`family`); one gone with its pair undone, its line still spoken, changes
nothing; a new copy is held to its line's baseline and rows (`baseline_key`). A line
whose dialogue was renamed one to one, its id in one dialogue at the baseline,
is held to its old key's baseline and rows (`renamed_keys`). A mod that moves a parent's text to another INFO takes the
text's rows with it, as its build does (`moved_rows`). Every line whose text or links changed is listed in
tmp/<layer>/post-flip-links/report.tsv.

Prints `post-flip-links: <id> <dialogue>: <target> <before> -> <after>`
per undeclared change, then
`post-flip-links <layer>: N problems, R lines changed, L lines`.
"""
from __future__ import annotations

import argparse
import collections
import fcntl
import json
import os
import shutil
import subprocess
import sys
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path

from tools.layout import LAYERS_DIR, Tree, tree
from tools.links import displayed
from tools.links import link_oracle as oracle
from tools.tree import align
from tools.tree.fold import engine_fold

# The commit after C7 and before C8: master when C8 began, whose layers
# hold C7's text.
FROZEN = '3b113aaeca82d1634a1d89f00398834fa726e0a4'
# The cache entry's format; a new one makes every cache again.
FORMAT = 1
# The link kinds whose rows declare a line's links (docs/links.md#data-format-linkstsv).
DECLARING = frozenset({'link', 'drop'})
# PO1's tables, which the commit after `FROZEN` deletes: no part of the game.
SCAFFOLDING = frozenset({'links-verdicts.tsv', 'link-forms.tsv'})
NAME = 'post-flip-links'

# A line's key: its id and dialogue, folded as the engine folds them.
Key = tuple[str, str]
# One link: its span text and its target, folded.
Link = tuple[str, str]


@dataclass(frozen=True)
class Line:
    """A spoken line as the dialogue window shows it."""
    id: str
    dialogue: str
    shown: str
    links: tuple[Link, ...]

    def targets(self) -> collections.Counter[str]:
        return collections.Counter(target for _span, target in self.links)


def lines_of(found: Iterable[displayed.Shown]) -> dict[Key, list[Line]]:
    """Each dialogue text's links, every group in its fullest view: a
    window that holds all the group's topics. Plugin copies of one line
    are one key; their distinct texts are kept."""
    out: dict[Key, list[Line]] = {}
    for shown in found:
        item = shown.item
        if item.context != displayed.DIALOGUE:
            continue
        fullest: dict[displayed.Group, displayed.View] = {}
        for view in shown.views:
            best = fullest.get(view.group)
            if best is None or len(view.seeded) > len(best.seeded):
                fullest[view.group] = view
        links = tuple(sorted(((shown.shown[b:e], engine_fold(t))
                              for view in fullest.values() for b, e, t in view.spans),
                             key=lambda link: (link[1], link[0])))
        line = Line(item.id, item.topic, shown.shown, links)
        known = out.setdefault((engine_fold(item.id), engine_fold(item.topic)), [])
        if line not in known:
            known.append(line)
    return out


def family(iid: str) -> str:
    """The id a speaker-sex copy shares its rows with: its line's, without
    the copy's trailing F (tools/checks/player_sex.py names copies so)."""
    folded = engine_fold(iid)
    return folded[:-1] if folded.endswith('f') and len(folded) > 1 else folded


# --- the cache ---------------------------------------------------------------


def cache_path(layout: Tree, layer: str) -> Path:
    """The layer's baseline in the shared cache, keyed by `FROZEN`."""
    return layout.shared() / NAME / f'{FROZEN[:12]}-v{FORMAT}' / f'{layer}.json'


def dump(lines: Mapping[Key, list[Line]]) -> str:
    return json.dumps([[line.id, line.dialogue, line.shown, [list(link) for link in line.links]]
                       for key in sorted(lines) for line in lines[key]],
                      ensure_ascii=False, indent=0) + '\n'


def load(text: str) -> dict[Key, list[Line]]:
    out: dict[Key, list[Line]] = {}
    for iid, dialogue, shown, links in json.loads(text):
        line = Line(iid, dialogue, shown, tuple((span, target) for span, target in links))
        out.setdefault((engine_fold(iid), engine_fold(dialogue)), []).append(line)
    return out


def drift(layout: Tree) -> list[str]:
    """The layer files that differ from `FROZEN`, untracked ones
    included, PO1's deleted tables (`SCAFFOLDING`) left out."""
    done = subprocess.run(['git', 'diff', '--name-only', FROZEN, '--', LAYERS_DIR],
                          cwd=layout.root, capture_output=True, text=True, check=True)
    others = subprocess.run(['git', 'ls-files', '--others', '--exclude-standard', '--', LAYERS_DIR],
                            cwd=layout.root, capture_output=True, text=True, check=True)
    return sorted(path for path in set(done.stdout.split()) | set(others.stdout.split())
                  if Path(path).name not in SCAFFOLDING)


def write(layout: Tree, layer: str) -> Path:
    """Write the layer's baseline from the tree, which must equal `FROZEN`."""
    moved = drift(layout)
    if moved:
        raise oracle.OracleError(f'the layers differ from {FROZEN[:12]}: ' + ', '.join(moved[:5]))
    path = cache_path(layout, layer)
    lines = lines_of(displayed.build(layout, layer, frozenset({displayed.DIALOGUE})))
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(f'.{os.getpid()}.part')
    part.write_text(dump(lines), encoding='utf-8')
    part.replace(path)
    return path


def baseline(layout: Tree, layer: str) -> dict[Key, list[Line]]:
    """The layer's baseline: the cache, else `write` while the layers
    equal `FROZEN`, else `frozen_build`."""
    path = cache_path(layout, layer)
    if not path.exists():
        if drift(layout):
            frozen_build(layout, layer)
        else:
            write(layout, layer)
    return load(path.read_text(encoding='utf-8'))


def frozen_build(layout: Tree, layer: str) -> None:
    """Write the cache from a worktree of `FROZEN` (tmp/frozen/<ref>/),
    made once: this module and the displayed report it calls are copied
    in, `references/` linked to the checkout's, the game built there
    (`just align`, then `just build <layer>`, which needs MW_DATA) and
    `write` run there. The worktree shares this checkout's cache. One lock
    holds it all, so parallel checks neither make the worktree twice nor
    build in it at once."""
    frozen = layout.root / 'tmp' / 'frozen'
    frozen.mkdir(parents=True, exist_ok=True)
    work = frozen / FROZEN[:12]
    with open(frozen / f'{FROZEN[:12]}.lock', 'w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if cache_path(layout, layer).exists():
            return
        if not (work / '.git').exists():
            subprocess.run(['git', 'worktree', 'add', '--force', '--detach', str(work), FROZEN],
                           cwd=layout.root, check=True)
        references = layout.root / 'references'
        link = work / 'references'
        if references.exists() and not link.exists():
            link.symlink_to(references.resolve())
        for module in (Path(__file__), Path(displayed.__file__)):
            shutil.copyfile(module, work / 'tools' / 'links' / module.name)
        env = quiet_env()
        build(work, layer, env)
        subprocess.run([sys.executable, '-m', 'tools.links.post_flip', 'write', '--layer', layer,
                        '--built'], cwd=work, env=env, check=True)


def build(root: Path, layer: str, env: Mapping[str, str]) -> None:
    """Align and build the layer, so the files `displayed.build` reads
    beside the layer files (the joined plugins, the oracle's companions)
    are this tree's."""
    subprocess.run(['just', 'align'], cwd=root, env=env, check=True)
    subprocess.run(['just', 'build', layer], cwd=root, env=env, check=True)


def quiet_env() -> dict[str, str]:
    """The environment with no install: OPENMW_DATA would copy the build
    over the game, and the build lock is the caller's."""
    return {k: v for k, v in os.environ.items() if k not in ('TES3ES_BUILD_LOCK', 'OPENMW_DATA')}


# --- the declarations ----------------------------------------------------------


# A declaration's key: the line's family, the row's dialogue (empty for
# every dialogue of the id) and the target, folded.
DeclKey = tuple[str, str, str]
# Its rows: (kind, note) of each `link` and `drop` row.
Rows = frozenset[tuple[str, str]]


Moves = list[dict[str, str]]
# Each step of `Moves` with its folded targets, computed once per file.
Steps = list[tuple[dict[str, str], frozenset[str]]]


def steps_of(moves: Moves) -> Steps:
    return [(step, frozenset(engine_fold(new) for new in step.values())) for step in moves]


def moved_rows(iid: str, steps: Steps) -> str | None:
    """The id a parent row of `iid` sits on in the game, after each mod
    below its layer moved texts (tools/links/linkmap.py#layer_rows): a
    moved text's id becomes its target, and a target's own row goes
    (None) unless its text moved too."""
    rid = engine_fold(iid)
    for step, targets in steps:
        if rid in step:
            rid = engine_fold(step[rid])
        elif rid in targets:
            return None
    return rid


def declarations(texts: Iterable[str], moves: Iterable[Moves] | None = None
                 ) -> dict[DeclKey, Rows]:
    """The `link` and `drop` rows of links.tsv texts, by `DeclKey`; each
    text's rows moved by its entry of `moves` (`moved_rows`), if given."""
    found: dict[DeclKey, set[tuple[str, str]]] = collections.defaultdict(set)
    texts = list(texts)
    steps = list(moves) if moves is not None else [[] for _ in texts]
    for text, step in zip(texts, steps, strict=True):
        prepared = steps_of(step)
        for raw in text.splitlines():
            # Comments and the header ("# kind ...") hold no row kind.
            # Stripped as tools/links/linkmap.py#read_map reads them, so
            # a whitespace edit declares nothing.
            fields = [field.strip() for field in raw.split('\t')]
            if len(fields) < 6 or fields[0] not in DECLARING:
                continue
            kind, iid, dialogue, topic, _word, note = fields[:6]
            moved = moved_rows(iid, prepared)
            if moved is None:
                continue
            found[(family(moved), engine_fold(dialogue), engine_fold(topic))].add((kind, note))
    return {key: frozenset(rows) for key, rows in found.items()}


def links_files(layout: Tree, layer: str) -> list[str]:
    """The repository paths of the links.tsv of each layer of the game."""
    return [str(layout.place(item.id, 'links').relative_to(layout.root))
            for item in layout.ancestry(layer)]


def frozen_text(layout: Tree, path: str) -> str:
    """The file at `FROZEN`, or "" when that commit has no such file.
    An unreadable commit raises: reading it as empty would declare every
    current row new."""
    def git(*args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(['git', *args], cwd=layout.root, capture_output=True, text=True)
    if git('cat-file', '-e', f'{FROZEN}^{{commit}}').returncode != 0:
        raise oracle.OracleError(f'git cannot read the frozen commit {FROZEN[:12]}')
    if git('cat-file', '-e', f'{FROZEN}:{path}').returncode != 0:
        return ''
    done = git('show', f'{FROZEN}:{path}')
    if done.returncode != 0:
        raise oracle.OracleError(f'git show {FROZEN[:12]}:{path}: {done.stderr.strip()}')
    return done.stdout


@dataclass(frozen=True)
class Declared:
    """The rows at `FROZEN` and now of every key whose rows changed."""
    before: Mapping[DeclKey, Rows]
    after: Mapping[DeclKey, Rows]

    def rows(self, table: Mapping[DeclKey, Rows], key: Key, target: str) -> Rows:
        """The rows that apply to a line: its dialogue's and every dialogue's."""
        fam = family(key[0])
        return table.get((fam, '', target), frozenset()) | table.get((fam, key[1], target),
                                                                       frozenset())

    def allows(self, key: Key, target: str, was: int, now: int, held: Key | None = None) -> bool:
        """Whether the line's rows declare its change from `was` to `now`
        links of `target`; its old rows are those of `held`, the key it is
        held to (`baseline_key`), when given. A row that starts or stops
        declaring a link allows only that: from no link, or to none. A row
        that keeps its state but changes its note allows any count."""
        old = self.rows(self.before, held or key, target)
        new = self.rows(self.after, key, target)
        if old == new:
            return False
        linked_before = any(kind == 'link' for kind, _ in old) and not any(
            kind == 'drop' for kind, _ in old)
        linked_now = any(kind == 'link' for kind, _ in new) and not any(
            kind == 'drop' for kind, _ in new)
        if linked_before != linked_now:
            return was == 0 if linked_now else now == 0
        return True


def layer_moves(layout: Tree, layer: str) -> list[Moves]:
    """For each links.tsv of `links_files`, the text moves of every mod
    layer below it in the game, nearest first. The moves come from the
    tree's builds and serve both sides: they follow the mods' English,
    which C8 to C10 do not change."""
    from tools.links import linkmap  # noqa: E402
    from tools.mods import generate  # noqa: E402
    chain = layout.ancestry(layer)
    steps: list[dict[str, str]] = [
        linkmap.text_moves(generate.read_strings(layout, item.id),
                           generate.read_placed(layout, item.id, world=False))
        if item.mod is not None and item.parent is not None else {}
        for item in chain]
    return [[step for step in steps[i + 1:] if step] for i in range(len(chain))]


def changed_declarations(layout: Tree, layer: str) -> Declared:
    """The rows of the game's links.tsv files at `FROZEN` and now, kept
    for every (line, target) some of whose rows differ: all of them, any
    dialogue's, since `Declared.rows` merges a line's dialogue and
    every-dialogue rows."""
    paths = links_files(layout, layer)
    moves = layer_moves(layout, layer)
    before = declarations((frozen_text(layout, path) for path in paths), moves)
    now = [(path, step) for path, step in zip(paths, moves, strict=True)
           if (layout.root / path).is_file()]
    after = declarations(((layout.root / path).read_text(encoding='utf-8') for path, _ in now),
                         [step for _, step in now])
    return restricted(before, after)


def restricted(before: Mapping[DeclKey, Rows], after: Mapping[DeclKey, Rows]) -> Declared:
    """The rows of every (line, target) some of whose rows differ, all
    of its dialogues' (`changed_declarations`)."""
    changed = {(key[0], key[2]) for key in before.keys() | after.keys()
               if before.get(key) != after.get(key)}
    return Declared({k: v for k, v in before.items() if (k[0], k[2]) in changed},
                    {k: v for k, v in after.items() if (k[0], k[2]) in changed})


# --- the check -----------------------------------------------------------------


@dataclass(frozen=True)
class Change:
    """A line whose text or links differ from the baseline."""
    key: Key
    before: list[Line]
    after: list[Line]
    problems: list[str]


def counts(lines: Iterable[Line]) -> collections.Counter[str]:
    """How many times the line links each target: the most any copy does."""
    out: collections.Counter[str] = collections.Counter()
    for line in lines:
        out |= line.targets()
    return out


def renamed_keys(before: Mapping[Key, list[Line]], after: Mapping[Key, list[Line]]
                 ) -> dict[Key, Key]:
    """Each new key to its old one where the line's dialogue was renamed:
    its id held one dialogue at the baseline, that key is gone, and the id
    has one new key. Any other shape is no rename."""
    def by_id(keys: Iterable[Key]) -> dict[str, list[Key]]:
        out: dict[str, list[Key]] = collections.defaultdict(list)
        for key in keys:
            out[key[0]].append(key)
        return out
    was, new = by_id(before), by_id(after.keys() - before.keys())
    return {keys[0]: was[iid][0] for iid, keys in new.items()
            if len(keys) == 1 and len(was.get(iid, [])) == 1 and was[iid][0] not in after}


def baseline_key(key: Key, before: Mapping[Key, list[Line]], renamed: Mapping[Key, Key]
                 ) -> Key | None:
    """The key whose baseline and rows a line is held to: its own, its old
    key under a renamed dialogue, or for a new speaker-sex copy its line's
    (`family`), itself perhaps renamed. None for a line new to the tree."""
    if key in before:
        return key
    if key in renamed:
        return renamed[key]
    fam = (family(key[0]), key[1])
    if fam[0] == key[0]:
        return None
    old = renamed.get(fam, fam)
    return old if old in before else None


def compare(before: Mapping[Key, list[Line]], after: Mapping[Key, list[Line]],
            declared: Declared) -> list[Change]:
    """Each line whose shown text or links changed, with a problem per
    target it links a changed number of times undeclared (module doc)."""
    renamed = renamed_keys(before, after)
    out: list[Change] = []
    for key in sorted((before.keys() - renamed.values()) | after.keys()):
        held = baseline_key(key, before, renamed)
        old, new = (before[held] if held else []), after.get(key, [])
        if old == new:
            continue
        was, now = counts(old), counts(new)
        # An undone player-sex pair (`player_sex unsplit`) leaves its line
        # to both sexes; the line is held to its own baseline.
        merged = not new and family(key[0]) != key[0] and (family(key[0]), key[1]) in after
        problems = [] if merged else [
            f'{target} {was[target]} -> {now[target]}'
            for target in sorted(was.keys() | now.keys())
            if was[target] != now[target]
            and not declared.allows(key, target, was[target], now[target], held)]
        out.append(Change(key, old, new, problems))
    return out


def report(path: Path, changes: Iterable[Change]) -> None:
    """Every changed line: its key, status, links and shown text before and
    after, escaped as aligned.tsv."""
    def links(lines: list[Line]) -> str:
        return ' | '.join('; '.join(f'{span}={target}' for span, target in line.links)
                          for line in lines)

    def shown(lines: list[Line]) -> str:
        return align.esc(' | '.join(line.shown for line in lines))

    path.parent.mkdir(parents=True, exist_ok=True)
    rows = ['\t'.join(('id', 'dialogue', 'status', 'before', 'after', 'shown_before',
                       'shown_after'))]
    for change in changes:
        status = 'problem: ' + ', '.join(change.problems) if change.problems else 'ok'
        rows.append('\t'.join((change.key[0], change.key[1], status, links(change.before),
                               links(change.after), shown(change.before), shown(change.after))))
    path.write_text('\n'.join(rows) + '\n', encoding='utf-8')


def check(layout: Tree, layer: str) -> tuple[list[Change], int]:
    """(the changed lines, the lines of the tree) of the layer's game."""
    before = baseline(layout, layer)
    after = lines_of(displayed.build(layout, layer, frozenset({displayed.DIALOGUE})))
    changes = compare(before, after, changed_declarations(layout, layer))
    report(layout.tmp(layer) / NAME / 'report.tsv', changes)
    return changes, len(after)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or '').split('\n')[0])
    parser.add_argument('command', choices=('write', 'check'))
    parser.add_argument('--layer', default='', help='the layer (default: the root layer)')
    parser.add_argument('--built', action='store_true',
                        help='write: the layer was just aligned and built; skip that')
    args = parser.parse_args(argv)
    layout = tree()
    layer = layout.layer(args.layer or None).id
    if args.command == 'write':
        try:
            if not args.built and not drift(layout):
                build(layout.root, layer, quiet_env())
            path = write(layout, layer)
        except (oracle.OracleError, subprocess.CalledProcessError) as error:
            print(f'{NAME} write {layer}: {error}', file=sys.stderr)
            return 1
        print(f'{NAME} write {layer}: -> {path}')
        return 0
    try:
        changes, total = check(layout, layer)
    except (oracle.OracleError, subprocess.CalledProcessError) as error:
        print(f'{NAME}: {layer}: {error}')
        print(f'{NAME} {layer}: 1 problems, 0 lines changed, 0 lines')
        return 1
    problems = [(change, problem) for change in changes for problem in change.problems]
    for change, problem in problems:
        print(f'{NAME}: {change.key[0]} {change.key[1]}: {problem}')
    print(f'{NAME} {layer}: {len(problems)} problems, {len(changes)} lines changed, '
          f'{total} lines')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
