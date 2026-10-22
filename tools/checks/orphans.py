"""Every tracked evidence file, brief and plan is in use (plan/261022-1259/I5).

A file under the evidence, briefs or plans folder (tools/layout.py) is in
use when it is kept:
- an open plan is kept: one whose "## Commit progress" section has an
  unchecked box. A plan with no such section is not open, since nothing in
  it shows pending work, so it is kept only when cited;
- a file cited by a kept file, or by a live file outside the three
  folders, is kept. Live files are those tools/checks/cites.py#live_files
  lists, so an evidence file or a finished plan keeps nothing. A brief of
  an open run is kept through the STATUS run command that cites it.

A citation is a repository path tools/checks/doc_paths.py#claims finds (a
Markdown link resolved from its doc, or a written path), a written folder
path ending in "/", or a plan id (`plan/<ID>`, the timestamp that starts the
plan's file name). A folder cite keeps the files under it, but the three
folders themselves are cited as places, not as their contents, so they keep
nothing; nor does a path with a placeholder or `*`.

Any orphan fails, so a commit that drops a file's last cite deletes the
file in the same commit (plan/261022-1259/D1, D14). Prints
`orphans: <path>` per orphan, then `orphans: <e> evidence, <b> briefs,
<p> plans`; exits 1 when any count is above 0.
"""
from __future__ import annotations

import argparse
from collections.abc import Iterable
import posixpath
import re
import sys

from tools.checks.cites import live_files, notes
from tools.checks.doc_paths import (
    OPEN_BOX, PATH, PROGRESS, Index, claims, clean, tracked)
from tools.layout import Tree, tree

# The folders checked, by their doc names in tools/layout.py.
FOLDERS: tuple[str, ...] = ('evidence', 'briefs', 'plans')
# A plan's id: the timestamp its file name starts with.
PLAN_ID = re.compile(r'^(\d{6}-\d{4}|\d{8})-')
PLAN_CITE = re.compile(r'(?<![\w/])plan/(\d{6}-\d{4}|\d{8})(?!\d)')
# A line cites nothing here unless it holds one of these, and most lines
# hold none; a substring test is far cheaper than any scan.
HINTS: tuple[str, ...] = ('evidence/', 'briefs/', 'plans/', 'plan/')
HINTS_BYTES: tuple[bytes, ...] = tuple(h.encode() for h in HINTS)


def is_open(text: str) -> bool:
    """Whether a plan's commit checklist has an unchecked box."""
    progress = PROGRESS.search(text)
    return progress is not None and OPEN_BOX.search(progress.group(1)) is not None


def cited(text: str, doc: str, index: Index, plans: dict[str, list[str]],
          every_line: bool) -> set[str]:
    """The repository paths and folders one file's text cites; a plan id is
    read as its plan files. `every_line` reads lines without the HINTS,
    which a link to a sibling file needs."""
    found: set[str] = set()
    for line in text.splitlines():
        if not every_line and not any(h in line for h in HINTS):
            continue
        found.update(path for _, path in claims(line, doc, index))
        for m in PATH.finditer(line):
            if m.group(1).endswith('/'):
                found.add(clean(m.group(1)))
        for m in PLAN_CITE.finditer(line):
            found.update(plans.get(m.group(1), ()))
    return found


def check(layout: Tree, files: Iterable[str]) -> dict[str, list[str]]:
    """The orphans of each folder, sorted."""
    root = layout.root
    files = list(files)
    index = Index(files)
    folders = {name: str(layout.doc(name).relative_to(root)) for name in FOLDERS}
    candidates = {f: name for f in files for name, folder in folders.items()
                  if f.startswith(folder + '/')}
    plans: dict[str, list[str]] = {}
    for f, name in candidates.items():
        m = PLAN_ID.match(posixpath.basename(f))
        if name == 'plans' and m:
            plans.setdefault(m.group(1), []).append(f)
    places = set(folders.values())

    def covered(path: str) -> set[str]:
        if '*' in path or '<' in path or not any(path.startswith(p + '/') for p in places):
            return set()
        if path in candidates:
            return {path}
        return {f for f in candidates if f.startswith(path + '/')}

    live = live_files(layout, files)

    def cites_of(f: str) -> set[str]:
        raw = (root / f).read_bytes()
        if live[f] == 'notes' and b'"_' not in raw:
            return set()
        if f not in candidates and not any(h in raw for h in HINTS_BYTES):
            return set()
        text = raw.decode('utf-8')
        if live[f] == 'notes':
            text = '\n'.join(line for _, line in notes(text))
        out: set[str] = set()
        for path in cited(text, f, index, plans, every_line=f in candidates):
            out |= covered(path)
        return out

    kept = {f for f, name in candidates.items()
            if name == 'plans' and f.endswith('.md')
            and is_open((root / f).read_text(encoding='utf-8'))}
    todo = [f for f in live if f not in candidates] + sorted(kept)
    seen: set[str] = set()
    while todo:
        f = todo.pop()
        if f in seen or f not in live:
            continue
        seen.add(f)
        for target in cites_of(f) - kept:
            kept.add(target)
            todo.append(target)
    orphans: dict[str, list[str]] = {name: [] for name in FOLDERS}
    for f, name in sorted(candidates.items()):
        if f not in kept:
            orphans[name].append(f)
    return orphans


def summary(orphans: dict[str, list[str]]) -> str:
    return 'orphans: ' + ', '.join(f'{len(orphans[name])} {name}' for name in FOLDERS)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.parse_args(argv)
    layout = tree()
    orphans = check(layout, tracked(str(layout.root)))
    for name in FOLDERS:
        for f in orphans[name]:
            print(f'orphans: {f}')
    print(summary(orphans))
    return 1 if any(orphans.values()) else 0


if __name__ == '__main__':
    sys.exit(main())
