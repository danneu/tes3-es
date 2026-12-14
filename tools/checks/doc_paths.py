"""No live doc cites a repository path that git does not track (plan/261020-0900/I5).

A live doc is every tracked `*.md` except the frozen ones: the evidence
folder, each layer's plugins and frozen term ledger, and a finished plan: a file in the plans folder whose
"## Commit progress" section has no open `- [ ]` box. A plan is history
once its last commit lands; an open box makes it live again. Where those
live is asked of tools/layout.py.

Draft plans can describe paths that do not exist yet.

A token is checked when it claims a repository path:
- a Markdown link target, resolved from the folder of the doc that holds
  it (web links and in-page anchors are skipped);
- a path of at least two segments whose first segment is a tracked
  top-level entry or a retired one (RETIRED), and that ends in a name, not
  a bare folder (`scratch/` as a word passes).
Generated or ignored roots (OUTPUTS) are output locations and pass, and
so does an OpenMW source path, which names no top-level entry here.

A claimed path passes when git tracks it as a file or a folder. A `<name>`
placeholder or a `*` matches any one segment. A `#anchor`, `:line` suffix
or trailing punctuation is not part of the path. A deleted path fails
everywhere, the DECISIONS and TOOLING entries included: they hold only
live rules (DEC-0447), and git keeps the file they once named.

Prints `doc-paths: <file>:<line> <path>` per problem, then
`doc-paths: N problems`; exits 1 when N > 0.
"""
from __future__ import annotations

import argparse
from collections.abc import Iterable
import fnmatch
import os
import posixpath
import re
import subprocess
import sys

from tools.layout import Tree, tree

# Top-level entries the layer-first layout retired. A cite of one is a
# claim on a path that no longer exists, so it is checked like a live root.
RETIRED: frozenset[str] = frozenset({
    'src', 'data', 'scripts', 'scratch', 'original', 'terms', 'tables', 'voice',
    'ini', 'linkmap', 'dist'})
# Generated or ignored roots: a path under one names an output, not a file.
OUTPUTS: frozenset[str] = frozenset({'tmp', 'out', 'release', 'references'})
PROGRESS = re.compile(r'^## Commit progress\s*$(.*?)(?=^## |\Z)', re.MULTILINE | re.DOTALL)
OPEN_BOX = re.compile(r'^\s*- \[ \]', re.MULTILINE)
LINK = re.compile(r'\]\(([^)\s]+)\)')
SEGMENT = r'(?:[\w.@-]|<[^<>/\s]+>|\*)+'
PATH = re.compile(r'(?<![\w./@:<-])(' + SEGMENT + r'(?:/' + SEGMENT + r')+/?)')
CODE = re.compile(r'`([^`]+)`')
PLACEHOLDER = re.compile(r'<[^<>/\s]+>')


def tracked(root: str) -> list[str]:
    """The files the next commit holds: tracked or new and not ignored, less
    the tracked ones the working tree deleted. A commit stages the whole
    working tree (AGENTS.md), so this is what a gate on that commit sees."""
    out = subprocess.run(['git', '-c', 'core.quotepath=false', 'ls-files', '-z', '--cached',
                          '--others', '--exclude-standard'], cwd=root,
                         capture_output=True, check=True).stdout.decode()
    return [p for p in dict.fromkeys(out.split('\0'))
            if p and os.path.lexists(os.path.join(root, p))]


class Index:
    """The tracked files and folders, for exact and pattern lookups."""

    def __init__(self, files: list[str]) -> None:
        self.files: set[str] = set(files)
        # String slicing, not PurePosixPath: the tree tracks thousands of
        # files, and a folder seen once has had all its parents added.
        self.folders: set[str] = set()
        for f in files:
            cut = f.rfind('/')
            while cut > 0 and f[:cut] not in self.folders:
                self.folders.add(f[:cut])
                cut = f.rfind('/', 0, cut)
        self.tops: set[str] = {f.split('/', 1)[0] for f in files}
        self.everything: list[str] = sorted(self.files | self.folders)

    def has(self, path: str) -> bool:
        if '*' not in path:
            return path in self.files or path in self.folders
        depth = path.count('/')
        return any(p.count('/') == depth and fnmatch.fnmatchcase(p, path)
                   for p in self.everything)


def finished(text: str) -> bool:
    """Whether a plan's commit checklist exists and has no open box."""
    progress = PROGRESS.search(text)
    return progress is not None and not OPEN_BOX.search(progress.group(1))


def live_docs(layout: Tree, files: Iterable[str]) -> list[str]:
    """The tracked Markdown files the gate reads, frozen ones left out."""
    root = layout.root
    frozen = [str(layout.doc('evidence').relative_to(root))]
    for layer in layout.ordered():
        frozen.append(str(layout.place(layer.id, 'plugins').relative_to(root)))
        frozen.append(str(layout.place(layer.id, 'term-ledger').relative_to(root)))
    plans = str(layout.doc('plans').relative_to(root)) + '/'
    return sorted(f for f in files if f.endswith('.md')
                  and not any(f == x or f.startswith(x + '/') for x in frozen)
                  and not (f.startswith(plans)
                           and finished((root / f).read_text(encoding='utf-8'))))


def clean(token: str, closers: str = '.,;:)') -> str:
    """`token` without its anchor, line number, trailing slash and the
    `closers` that end the prose around it. A code span passes no closers:
    its text is the whole path, and a plugin folder ends in ")"."""
    token = token.split('#', 1)[0]
    token = re.sub(r':\d[\d-]*$', '', token)
    return token.rstrip(closers).rstrip('/')


def claims(line: str, doc: str, index: Index) -> list[tuple[str, str]]:
    """(as written, repository path) for each path the line claims."""
    found: list[tuple[str, str]] = []
    linked: set[str] = set()
    for m in LINK.finditer(line):
        target = m.group(1)
        if re.match(r'^[a-z][\w+.-]*:', target) or target.startswith('#'):
            continue
        linked.add(target)
        path = clean(target)
        if not path:
            continue
        path = posixpath.normpath(posixpath.join(posixpath.dirname(doc), path))
        if path.split('/', 1)[0] not in OUTPUTS:
            found.append((target, path))
    # A code span that names a tracked path with spaces in it (a plugin
    # folder) is one claim, and a true one; its pieces are not claims.
    for m in CODE.finditer(line):
        span = clean(m.group(1), '')
        if ' ' in span and index.has(PLACEHOLDER.sub('*', span)):
            line = line.replace(m.group(0), '')
    for m in PATH.finditer(line):
        raw = m.group(1)
        if raw in linked or raw.endswith('/'):
            continue
        path = clean(raw)
        top = path.split('/', 1)[0]
        if '/' not in path or top in OUTPUTS:
            continue
        if top in index.tops or top in RETIRED:
            found.append((path, path))
    return found


def check(layout: Tree, index: Index) -> list[str]:
    """The problem lines."""
    root = layout.root
    problems: list[str] = []
    drafts = (layout.doc('plans') / 'wip').relative_to(root).as_posix() + '/'
    for doc in live_docs(layout, index.files):
        if doc.startswith(drafts):
            continue
        for number, line in enumerate((root / doc).read_text(encoding='utf-8').splitlines(), 1):
            for raw, path in claims(line, doc, index):
                if not index.has(PLACEHOLDER.sub('*', path)):
                    problems.append(f'doc-paths: {doc}:{number} {raw}')
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.parse_args(argv)
    layout = tree()
    problems = check(layout, Index(tracked(str(layout.root))))
    for problem in problems:
        print(problem)
    print(f'doc-paths: {len(problems)} problems')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
