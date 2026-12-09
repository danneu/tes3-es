"""How each count of a check run compares with the committed tree.

The baseline is a receipt the layer already keeps: the newest one under
its receipt folder (tools/checks/runner.py#receipts) whose `tree`
(tools/checks/runner.py#worktree_tree) is HEAD's tree. Failing that, it
is the receipt of the nearest first-parent ancestor within `DEPTH`
commits, labelled `HEAD~n`; with none, a run shows no change. A receipt
holds each check's counts, and its folder holds each check's logs, reused
rows included, so nothing new is stored.

A count that differs from the baseline's prints its change
(`annotate`). Under it the runner prints the findings the check's logs
name that the baseline's do not (new) and the reverse (fixed), by `keys`:
a lint finding by its record, field and term; an item of a list in a JSON
report; any other log line. Two lines that differ only in their counts
(`COUNT`) are a changed summary, not a finding. A check whose findings
go only to a report file outside its logs shows its counts alone.

Rejected: a committed per-layer counts file (it holds no finding keys,
churns in every commit, and `just precommit` would rewrite the tree it
checks); reading old receipts by hand (what this replaces).
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import json
from pathlib import Path
import re
import subprocess
from typing import Any, TypeAlias

JsonObject: TypeAlias = dict[str, Any]

# How many first-parent commits back a baseline may come from.
DEPTH = 30
# How many new or fixed findings print per check; the log holds the rest.
SHOWN = 20
# The longest finding key printed.
WIDTH = 200
# A receipt's top-level `tree` key as runner.py#save writes it (indent 2),
# read without parsing the whole receipt: its basis makes it large.
TREE = b'\n  "tree": "'
# A count in a log line: a number of at most nine digits, not inside a word
# or an id (`DialogueInfo:123`, `T_Imp_02`). Dialogue ids are longer.
COUNT = re.compile(r'(?<![\w:])\d{1,9}(?!\w)')


@dataclass(frozen=True)
class Baseline:
    """The receipt a run compares with: its folder, the commit it stands
    for (`HEAD` or `HEAD~n`) and its check rows by name."""
    folder: Path
    label: str
    rows: dict[str, JsonObject]


def head_trees(root: Path, depth: int = DEPTH) -> dict[str, int]:
    """The tree of HEAD and of its first-parent ancestors, each with its
    distance from HEAD; empty outside a git checkout."""
    try:
        out = subprocess.run(['git', 'log', '--first-parent', f'-n{depth}', '--format=%T',
                              'HEAD'], cwd=root, stdout=subprocess.PIPE,
                             stderr=subprocess.DEVNULL, check=True, text=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return {}
    trees: dict[str, int] = {}
    for distance, tree in enumerate(out.split()):
        trees.setdefault(tree, distance)
    return trees


def tree_of(receipt: Path) -> str | None:
    """The tree a receipt verified, or None."""
    data = receipt.read_bytes()
    at = data.find(TREE)
    if at < 0:
        return None
    start = at + len(TREE)
    return data[start:data.find(b'"', start)].decode('ascii', 'replace')


def find(folder: Path, trees: dict[str, int]) -> Baseline | None:
    """The receipt nearest HEAD (`head_trees`) under `folder`, the newest
    of those; None when no receipt holds one of `trees`."""
    dated: list[tuple[float, Path]] = []
    for receipt in folder.glob('*/receipt.json'):
        try:
            dated.append((receipt.stat().st_mtime, receipt))
        except OSError:
            continue
    best: tuple[int, Path] | None = None
    # Newest first: the first receipt of HEAD itself ends the search, so a
    # run after a commit made by `just precommit` reads few receipts.
    for _, receipt in sorted(dated, key=lambda pair: pair[0], reverse=True):
        try:
            tree = tree_of(receipt)
        except OSError:
            continue
        if tree is not None and tree in trees and (best is None or trees[tree] < best[0]):
            best = (trees[tree], receipt)
            if best[0] == 0:
                break
    if best is None:
        return None
    try:
        data = json.loads(best[1].read_text())
    except (OSError, ValueError):
        return None
    rows = {row['name']: row for row in data.get('checks', [])
            if isinstance(row, dict) and isinstance(row.get('name'), str)}
    return Baseline(best[1].parent, 'HEAD' if best[0] == 0 else f'HEAD~{best[0]}', rows)


def annotate(now: dict[str, int], before: JsonObject | None, label: str) -> str:
    """The counts as the runner prints them, each that differs from the
    baseline row's with its change."""
    old = (before or {}).get('metrics')
    if not isinstance(old, dict):
        return str(now)
    parts: list[str] = []
    for key, value in now.items():
        was = old.get(key)
        change = f' ({value - was:+d} since {label})' if isinstance(was, int) and was != value else ''
        parts.append(f'{key!r}: {value}{change}')
    return '{' + ', '.join(parts) + '}'


def lint_key(finding: JsonObject) -> str:
    row = finding['row']
    return (f"{row['type']}:{row['id']} {row['field']}: {finding['term']} -> "
            f"{finding['expected']} ({finding['status']})")


def keys(name: str, stdout: str, stderr: str) -> tuple[list[str], list[str]]:
    """The findings a check's logs name, in log order: (the keys of a JSON
    report's findings, the log's other lines)."""
    exact: list[str] = []
    text = stdout
    if stdout.lstrip().startswith('{'):
        try:
            report = json.loads(stdout)
        except ValueError:
            report = None
        if isinstance(report, dict):
            text = ''
            if name.rpartition(':')[2] == 'lint':
                exact += [lint_key(f) for f in report.get('findings', [])
                          if isinstance(f, dict) and f.get('status') != 'allowed']
            else:
                for key, value in report.items():
                    if isinstance(value, list):
                        exact += [f'{key}: {item_key(item)}' for item in value]
    lines = [line.rstrip() for log in (text, stderr) for line in log.splitlines()
             if line.strip()]
    return exact, lines


def item_key(item: Any) -> str:
    return item if isinstance(item, str) else json.dumps(item, ensure_ascii=False,
                                                         sort_keys=True)


def diff(before: list[str], now: list[str], counts: bool = False) -> tuple[list[str], list[str]]:
    """(new, fixed): the keys only `now` holds and those only `before`
    holds, counted as multisets, each in its own log's order. With
    `counts`, a new and a fixed key that differ only in their counts
    (`COUNT`) pair off: a summary changed, not a finding."""
    added = Counter(now) - Counter(before)
    removed = Counter(before) - Counter(now)
    cancel: Counter[str] = Counter()
    if counts:
        cancel = (Counter(COUNT.sub('#', k) for k in added.elements())
                  & Counter(COUNT.sub('#', k) for k in removed.elements()))

    def kept(order: list[str], left: Counter[str]) -> list[str]:
        out: list[str] = []
        drop = Counter(cancel)
        for key in order:
            if left[key] <= 0:
                continue
            left[key] -= 1
            shape = COUNT.sub('#', key)
            if drop[shape] > 0:
                drop[shape] -= 1
                continue
            out.append(key)
        return out
    return kept(now, added), kept(before, removed)


def read(folder: Path, name: str) -> tuple[str, str]:
    return ((folder / f'{name}.stdout.log').read_text(errors='replace'),
            (folder / f'{name}.stderr.log').read_text(errors='replace'))


def changes(name: str, out: Path, row: JsonObject, baseline: Baseline) -> list[str]:
    """The lines the runner prints under a check's status line: its new and
    fixed findings since the baseline, the first `SHOWN` of each. None when
    the baseline has no such row or the logs are byte-identical."""
    before = baseline.rows.get(name)
    if before is None or not row.get('metrics') or not before.get('metrics'):
        return []  # no counts (`align`, `build`) or no parsed summary
    if before.get('logs') == row.get('logs'):
        return []
    try:
        (old_exact, old_lines), (exact, lines) = (keys(name, *read(baseline.folder, name)),
                                                  keys(name, *read(out, name)))
        added, removed = diff(old_exact, exact)
        more, less = diff(old_lines, lines, counts=True)
        added, removed = added + more, removed + less
    except (OSError, ValueError, KeyError, TypeError):
        return []
    lines: list[str] = []
    for title, items in (('new', added), ('fixed', removed)):
        if not items:
            continue
        lines.append(f'  {title} since {baseline.label} ({len(items)}):')
        lines += [f'    {short(item)}' for item in items[:SHOWN]]
        if len(items) > SHOWN:
            lines.append(f'    ... and {len(items) - SHOWN} more')
    return lines


def short(key: str) -> str:
    return key if len(key) <= WIDTH else key[:WIDTH - 3] + '...'
