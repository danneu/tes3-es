"""Print a release's player notes from the commits' `Changelog:` trailers
(TOOL-0533).

Usage: python3 -m tools.build.changelog [--since <rev>]

`just changelog` passes its arguments here. It reads the commits from the
last `v*` tag, by version order, or from `--since`, to HEAD; with neither it
stops and asks for `--since`. It writes nothing.

A commit opts in with one trailer per layer in the last paragraph of its
message:

    Changelog: <layer id>: <texto para el jugador en español>

The layer ids are the tree's (`tools.layout.Tree.ordered`). A long text
wraps onto lines that start with a space, or git drops or cuts it.

Stdout is the notes in Markdown: one `## <release name> <version>` section
per layer in tree order, each entry `- <text>` in commit order, oldest
first, and `Sin cambios.` for a layer with none. Stderr names each problem
by commit:
- error: a trailer with no `<layer>:`, an unknown layer id or empty text;
- warning: a `Changelog:` line git did not read as a trailer, or one whose
  text goes on in an unindented line git cut off.
It exits 1 on an error. It is no part of `just check`: a pushed commit
cannot be fixed, so a bad trailer must not fail every later run.
"""
from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
import re
import subprocess
import sys

from tools.layout import Tree, tree

KEY = 'Changelog'
# Separators git never writes in a commit message of ours.
FIELD = '\x1f'
ITEM = '\x1e'
LOG_FORMAT = (f'--format=%H%x1f%s%x1f%B%x1f'
              f'%(trailers:key={KEY},valueonly,unfold,separator=%x1e)')
RAW = re.compile(rf'^{KEY}:', re.IGNORECASE)
# A line git reads as a trailer of its own: `Token: value`.
TRAILER_LINE = re.compile(r'^[A-Za-z0-9-]+:\s')
NONE = 'Sin cambios.'

Run = Callable[[Sequence[str]], subprocess.CompletedProcess[str]]


class ChangelogError(ValueError):
    """A range or git failure that stops the notes."""


def runner(program: str, cwd: Path, env: dict[str, str] | None = None) -> Run:
    """Run `program` with arguments in `cwd`, capturing UTF-8 text."""
    def run(args: Sequence[str]) -> subprocess.CompletedProcess[str]:
        return subprocess.run([program, *args], cwd=cwd, env=env, capture_output=True,
                              encoding='utf-8', errors='replace')
    return run


def output(run: Run, args: Sequence[str]) -> str:
    """The stdout of a command that must succeed."""
    done = run(args)
    if done.returncode != 0:
        raise ChangelogError(f'`{" ".join(args)}` failed: {done.stderr.strip()}')
    return done.stdout


@dataclass(frozen=True)
class Entry:
    commit: str
    layer: str
    text: str


@dataclass(frozen=True)
class Problem:
    commit: str
    subject: str
    message: str

    def shown(self, kind: str) -> str:
        return f'changelog: {kind}: {self.commit[:12]} "{self.subject}": {self.message}'


@dataclass
class Changelog:
    entries: list[Entry] = field(default_factory=list)
    warnings: list[Problem] = field(default_factory=list)
    errors: list[Problem] = field(default_factory=list)


def last_tag(git: Run, skip: str | None = None) -> str | None:
    """The highest `v*` tag by version order, `skip` left out."""
    tags = output(git, ['tag', '--list', 'v*', '--sort=-v:refname']).split()
    return next((tag for tag in tags if tag != skip), None)


def revision_range(git: Run, since: str | None, end: str, skip: str | None = None) -> str:
    start = since or last_tag(git, skip)
    if start is None:
        raise ChangelogError('no v* tag to start from; pass --since <rev>')
    return f'{start}..{end}'


def raw_trailers(body: str) -> list[tuple[str, bool]]:
    """Each `Changelog:` line of a message as git would unfold it, and
    whether an unindented, non-trailer line goes on right after it."""
    lines = body.splitlines()
    found: list[tuple[str, bool]] = []
    for number, line in enumerate(lines):
        if not RAW.match(line):
            continue
        parts = [line[len(KEY) + 1:].strip()]
        after = number + 1
        while after < len(lines) and lines[after][:1] in (' ', '\t') and lines[after].strip():
            parts.append(lines[after].strip())
            after += 1
        wraps = (after < len(lines) and bool(lines[after].strip())
                 and not TRAILER_LINE.match(lines[after]))
        found.append((' '.join(parts), wraps))
    return found


def squeeze(text: str) -> str:
    return ' '.join(text.split())


def read(git: Run, revisions: str, layers: Sequence[str]) -> Changelog:
    """The entries and problems of the commits in `revisions`, oldest first."""
    result = Changelog()
    text = output(git, ['log', '--reverse', '-z', LOG_FORMAT, revisions])
    for record in filter(None, text.split('\0')):
        commit, subject, body, trailers = record.split(FIELD)
        values = [value for value in trailers.split(ITEM) if value.strip()]
        returned = Counter(squeeze(value) for value in values)
        for raw, wraps in raw_trailers(body):
            if returned[squeeze(raw)] > 0:
                returned[squeeze(raw)] -= 1
                if wraps:
                    result.warnings.append(Problem(
                        commit, subject, f'the text of "{KEY}: {raw}" goes on in an '
                        'unindented line, which git cut off'))
            else:
                result.warnings.append(Problem(
                    commit, subject, f'"{KEY}: {raw}" is not read as a trailer; keep it in the '
                    'last paragraph and indent a wrapped line'))
        for value in values:
            layer, colon, said = value.partition(':')
            layer, said = layer.strip(), said.strip()
            if not colon or not layer or ' ' in layer:
                result.errors.append(Problem(commit, subject,
                                             f'"{value.strip()}" names no <layer>:'))
            elif layer not in layers:
                result.errors.append(Problem(
                    commit, subject, f'unknown layer {layer!r}; layers: {", ".join(layers)}'))
            elif not said:
                result.errors.append(Problem(commit, subject, f'{layer}: the text is empty'))
            else:
                result.entries.append(Entry(commit, layer, squeeze(said)))
    return result


def notes(layout: Tree, entries: Sequence[Entry]) -> str:
    """The Markdown notes: a section per layer in tree order."""
    sections: list[str] = []
    for item in layout.ordered():
        lines = [f'- {entry.text}' for entry in entries if entry.layer == item.id]
        sections.append(f'## {item.release} {item.version}\n\n'
                        + ('\n'.join(lines) if lines else NONE))
    return '\n\n'.join(sections) + '\n'


def report(changelog: Changelog) -> None:
    for problem in changelog.warnings:
        print(problem.shown('warning'), file=sys.stderr)
    for problem in changelog.errors:
        print(problem.shown('error'), file=sys.stderr)


def main(argv: list[str] | None = None, git: Run | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0], allow_abbrev=False)
    parser.add_argument('--since', help='the revision to start after (default: the last v* tag)')
    args = parser.parse_args(argv)
    layout = tree()
    git = git or runner('git', layout.root)
    try:
        changelog = read(git, revision_range(git, args.since, 'HEAD'),
                         [item.id for item in layout.ordered()])
    except ChangelogError as error:
        print(f'changelog: {error}', file=sys.stderr)
        return 1
    sys.stdout.write(notes(layout, changelog.entries))
    report(changelog)
    return 1 if changelog.errors else 0


if __name__ == '__main__':
    sys.exit(main())
