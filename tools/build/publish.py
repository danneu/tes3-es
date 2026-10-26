"""Create the GitHub draft release of the current version (TOOL-0533).

Usage: python3 -m tools.build.publish [--since <rev>] [--notes-file <path>]

`just publish` passes its arguments here. The version is the root
layer.toml's. It refuses, naming the reason, unless:
- every layer has its `releases` row for the version, and every row is
  `built from` one commit, which `git rev-parse` resolves;
- each `release/<name>-<version>.zip` exists and holds the folder its row
  hashes (`tools/build/release.py#zip_hash`); a `-dirty` zip is never
  read or sent;
- `origin/master` holds that commit, so the remote has it;
- no local or remote tag `v<version>` names another commit, and GitHub
  has no release for that tag;
- the notes can be made: from the commit's `Changelog:` trailers since the
  previous `v*` tag or `--since` (tools/build/changelog.py), with no
  error. `--notes-file` replaces them, for a release whose commits carry
  no trailers; the trailers are then not read.

Then it writes the notes to the root layer's tmp folder and runs
`gh release create v<version> --draft --target <commit> --title <version>
--notes-file <notes> <zips>`, and prints the draft's URL. The owner
publishes the draft by hand; the tag is made then, on that commit.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
import re
import sys

from tools.build import changelog, release
from tools.build.changelog import ChangelogError, Run
from tools.layout import Tree, tree

BUILT = re.compile(rf'^{release.BUILT_FROM}([0-9a-f]{{7,40}})$')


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
    missing = [item.id for item in layout.ordered() if (item.id, version) not in rows]
    if missing:
        raise Refused(f'no {table.name} row for {", ".join(missing)} {version}; run '
                      '`just release` and commit its rows')
    shorts: dict[str, str] = {}
    for item in layout.ordered():
        note = rows[(item.id, version)].note
        found = BUILT.match(note)
        if found is None:
            raise Refused(f'the {item.id} {version} row note {note!r} names no commit')
        shorts[item.id] = found.group(1)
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
    """Each layer's clean zip, its content proved against its row."""
    rows = release.read_table(layout.path(layout.root_id, 'releases'))
    zips: list[Path] = []
    for item in layout.ordered():
        path = layout.releases() / release.archive_name(item.release, version)
        shown = f'{layout.releases().name}/{path.name}'
        if not path.is_file():
            raise Refused(f'{shown} is missing; run `just release` from the recorded commit')
        try:
            digest = release.zip_hash(path, item.release)
        except (OSError, ValueError) as error:
            raise Refused(f'{shown} cannot be read: {error}') from error
        if digest != rows[(item.id, version)].sha256:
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


def release_notes(layout: Tree, commit: str, tag: str, since: str | None,
                  notes_file: Path | None, git: Run) -> str:
    if notes_file is not None:
        try:
            return notes_file.read_text(encoding='utf-8')
        except OSError as error:
            raise Refused(f'cannot read {notes_file}: {error}') from error
    try:
        found = changelog.read(git, changelog.revision_range(git, since, commit, skip=tag),
                               [item.id for item in layout.ordered()])
    except ChangelogError as error:
        raise Refused(str(error)) from error
    changelog.report(found)
    if found.errors:
        raise Refused('the Changelog trailers have errors; fix the text with --notes-file')
    return changelog.notes(layout, found.entries)


def prepare(layout: Tree, since: str | None, notes_file: Path | None, git: Run,
            gh: Run) -> Draft:
    """Every check, then the draft; raises Refused."""
    version = layout.layer().version
    tag = f'v{version}'
    commit = recorded_commit(layout, version, git)
    zips = checked_zips(layout, version)
    check_remote(commit, tag, git, gh)
    notes = release_notes(layout, commit, tag, since, notes_file, git)
    return Draft(tag, version, commit, notes, zips)


def main(argv: list[str] | None = None, git: Run | None = None, gh: Run | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0], allow_abbrev=False)
    parser.add_argument('--since', help='the revision the notes start after (default: the '
                                        'previous v* tag)')
    parser.add_argument('--notes-file', type=Path,
                        help='use this Markdown as the notes instead of the trailers')
    args = parser.parse_args(argv)
    layout = tree()
    git = git or changelog.runner('git', layout.root)
    gh = gh or changelog.runner('gh', layout.root)
    try:
        draft = prepare(layout, args.since, args.notes_file, git, gh)
    except (Refused, OSError, ValueError) as error:
        print(f'publish: refused: {error}', file=sys.stderr)
        return 1
    notes_path = layout.tmp(layout.root_id) / f'release-notes-{draft.tag}.md'
    notes_path.parent.mkdir(parents=True, exist_ok=True)
    notes_path.write_text(draft.notes, encoding='utf-8')
    done = gh(draft.argv(notes_path))
    if done.returncode != 0:
        print(f'publish: gh release create failed: {done.stderr.strip()}', file=sys.stderr)
        return 1
    print(f'publish: draft {draft.tag} for {draft.commit[:12]}: {done.stdout.strip()}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
