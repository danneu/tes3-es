"""Create the GitHub draft release of the current version (TOOL-0533).

Usage: python3 -m tools.build.publish --notes-file <path>

`just publish` passes its arguments here. The version is the root
layer.toml's. It refuses, naming the reason, unless:
- every layer, and the bundle when the tree has one
  (tools/build/release.py#units), has its `releases` row for the version,
  and every row is
  `built from` one commit, which `git rev-parse` resolves;
- each `release/<name>-<version>.zip` exists and holds the folder its row
  hashes (`tools/build/release.py#zip_hash`); a `-dirty` zip is never
  read or sent;
- `origin/master` holds that commit, so the remote has it;
- no local or remote tag `v<version>` names another commit, and GitHub
  has no release for that tag;
- the notes file can be read. It is written for each release from the
  commits since the previous `v*` tag, Spanish first and the English
  under it (docs/DEVELOPMENT.md#releasing).

Then it copies the notes to the root layer's tmp folder and runs
`gh release create v<version> --draft --target <commit> --title <version>
--notes-file <notes> <zips>`, asks GitHub which files the draft holds and
prints its URL. A failed upload can leave a draft with some of the zips: it
says how to delete that one and deletes nothing itself (TOOL-0924). The
owner publishes the draft by hand; the tag is made then, on that commit.
"""
from __future__ import annotations

import argparse
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
import re
import subprocess
import sys

from tools.build import release
from tools.layout import Tree, tree

BUILT = re.compile(rf'^{release.BUILT_FROM}([0-9a-f]{{7,40}})$')

# How to start over after a draft that lacks a zip.
AGAIN = 'delete it with `gh release delete {tag} --yes`, then run this again'

Run = Callable[[Sequence[str]], subprocess.CompletedProcess[str]]


def runner(program: str, cwd: Path, env: dict[str, str] | None = None) -> Run:
    """Run `program` with arguments in `cwd`, capturing UTF-8 text."""
    def run(args: Sequence[str]) -> subprocess.CompletedProcess[str]:
        return subprocess.run([program, *args], cwd=cwd, env=env, capture_output=True,
                              encoding='utf-8', errors='replace')
    return run


class Refused(Exception):
    """A reason the draft is not created."""


@dataclass(frozen=True)
class Draft:
    """What `gh release create` gets."""
    tag: str
    version: str
    commit: str
    notes: str
    zips: list[Path]

    def argv(self, notes_path: Path) -> list[str]:
        return ['release', 'create', self.tag, '--draft', '--target', self.commit,
                '--title', self.version, '--notes-file', str(notes_path),
                *(str(path) for path in self.zips)]


def recorded_commit(layout: Tree, version: str, git: Run) -> str:
    """The full commit every layer's row for `version` was built from."""
    table = layout.path(layout.root_id, 'releases')
    rows = release.read_table(table)
    keys = [key for key, _ in release.units(layout)]
    missing = [key for key in keys if (key, version) not in rows]
    if missing:
        raise Refused(f'no {table.name} row for {", ".join(missing)} {version}; run '
                      '`just release` and commit its rows')
    shorts: dict[str, str] = {}
    for key in keys:
        note = rows[(key, version)].note
        found = BUILT.match(note)
        if found is None:
            raise Refused(f'the {key} {version} row note {note!r} names no commit')
        shorts[key] = found.group(1)
    if len(set(shorts.values())) > 1:
        named = ', '.join(f'{layer} {short}' for layer, short in shorts.items())
        raise Refused(f'the {version} rows name different commits ({named}); release every '
                      'layer from one commit')
    short = next(iter(shorts.values()))
    done = git(['rev-parse', '--verify', '--quiet', f'{short}^{{commit}}'])
    if done.returncode != 0:
        raise Refused(f'commit {short} of the {version} rows is not in this clone')
    return done.stdout.strip()


def checked_zips(layout: Tree, version: str) -> list[Path]:
    """Each layer's clean zip and the bundle's, its content proved against
    its row."""
    rows = release.read_table(layout.path(layout.root_id, 'releases'))
    zips: list[Path] = []
    for key, name in release.units(layout):
        path = layout.releases() / release.archive_name(name, version)
        shown = f'{layout.releases().name}/{path.name}'
        if not path.is_file():
            raise Refused(f'{shown} is missing; run `just release` from the recorded commit')
        try:
            digest = release.zip_hash(path, name)
        except (OSError, ValueError) as error:
            raise Refused(f'{shown} cannot be read: {error}') from error
        if digest != rows[(key, version)].sha256:
            raise Refused(f'{shown} does not hold what its row records; rebuild it with '
                          '`just release` from the recorded commit')
        zips.append(path)
    return zips


def check_remote(commit: str, tag: str, git: Run, gh: Run) -> None:
    """origin/master holds the commit; no tag or release says otherwise."""
    done = git(['merge-base', '--is-ancestor', commit, 'origin/master'])
    if done.returncode == 1:
        raise Refused(f'origin/master does not hold {commit[:12]}; push it (or fetch) first')
    if done.returncode != 0:
        raise Refused(f'cannot compare {commit[:12]} with origin/master: {done.stderr.strip()}')
    done = git(['rev-parse', '--verify', '--quiet', f'refs/tags/{tag}^{{commit}}'])
    if done.returncode == 0 and done.stdout.strip() != commit:
        raise Refused(f'the local tag {tag} names {done.stdout.strip()[:12]}, not '
                      f'{commit[:12]}')
    ref = f'refs/tags/{tag}'
    done = git(['ls-remote', '--exit-code', 'origin', ref, f'{ref}^{{}}'])
    if done.returncode == 0:
        named: dict[str, str] = {}
        for line in filter(None, done.stdout.splitlines()):
            sha, _, name = line.partition('\t')
            named[name] = sha
        # An annotated tag's peeled line names its commit.
        remote = named.get(f'{ref}^{{}}', named.get(ref, ''))
        if remote != commit:
            raise Refused(f'the remote tag {tag} names {remote[:12]}, not {commit[:12]}')
    elif done.returncode != 2:
        raise Refused(f'cannot read the remote tags: {done.stderr.strip()}')
    done = gh(['release', 'view', tag])
    if done.returncode == 0:
        raise Refused(f'GitHub has a release for {tag} already')
    if 'not found' not in done.stderr.lower():
        raise Refused(f'cannot ask GitHub for the release {tag}: {done.stderr.strip()}')


def prepare(layout: Tree, notes_file: Path, git: Run, gh: Run) -> Draft:
    """Every check, then the draft; raises Refused."""
    version = layout.layer().version
    tag = f'v{version}'
    commit = recorded_commit(layout, version, git)
    zips = checked_zips(layout, version)
    check_remote(commit, tag, git, gh)
    try:
        notes = notes_file.read_text(encoding='utf-8')
    except OSError as error:
        raise Refused(f'cannot read {notes_file}: {error}') from error
    return Draft(tag, version, commit, notes, zips)


def main(argv: list[str] | None = None, git: Run | None = None, gh: Run | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0], allow_abbrev=False)
    parser.add_argument('--notes-file', type=Path, required=True,
                        help='the release notes in Markdown')
    args = parser.parse_args(argv)
    layout = tree()
    git = git or runner('git', layout.root)
    gh = gh or runner('gh', layout.root)
    try:
        draft = prepare(layout, args.notes_file, git, gh)
    except (Refused, OSError, ValueError) as error:
        print(f'publish: refused: {error}', file=sys.stderr)
        return 1
    notes_path = layout.tmp(layout.root_id) / f'release-notes-{draft.tag}.md'
    notes_path.parent.mkdir(parents=True, exist_ok=True)
    notes_path.write_text(draft.notes, encoding='utf-8')
    done = gh(draft.argv(notes_path))
    if done.returncode != 0:
        print(f'publish: gh release create failed: {done.stderr.strip()}', file=sys.stderr)
        if gh(['release', 'view', draft.tag]).returncode == 0:
            print(f'publish: GitHub kept a part of the draft; {AGAIN.format(tag=draft.tag)}',
                  file=sys.stderr)
        return 1
    held = gh(['release', 'view', draft.tag, '--json', 'assets', '--jq', '.assets[].name'])
    sent = sorted(path.name for path in draft.zips)
    if held.returncode != 0 or sorted(held.stdout.split()) != sent:
        print(f'publish: the draft {done.stdout.strip()} does not show the {len(sent)} zips '
              f'sent: {held.stdout.split() or held.stderr.strip()}. Look at it; if a zip is '
              f'missing, {AGAIN.format(tag=draft.tag)}', file=sys.stderr)
        return 1
    print(f'publish: draft {draft.tag} for {draft.commit[:12]}: {done.stdout.strip()}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
