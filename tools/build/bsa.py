"""Pack a layer's tracked game assets into its TES3 BSA, or keep the
archive when a note says it already holds them (TOOL-0792).

The `bsa` recipe pipes `git ls-files -z` of the layer's assets folder in,
then an empty name (one more NUL) only once git has succeeded: a listing
without that end is refused before anything is packed (`listing`), so a
failed or cut-off git never packs a partial archive. This module picks the files the archive packs from that list: those under
the folders `tools/checks/cache.py#PACKED` names, the one definition the
check cache also declares as the build's inputs (`cache.assets`). A listed
file missing from the working tree is left out, as git still lists a
file deleted but not yet staged.

The note beside the archive (`NOTE`) holds two digests. `inputs` covers
the working-tree bytes of each picked file by path, the archive tool as
it resolves (a store path, or else its bytes) and this module's and
tools/build/outputs.py's own bytes. `archive` is the archive's digest
this run packed, taken before it replaced the old one
(tools/build/outputs.py#archive). When both still hold, nothing is staged or packed. The
archive is hashed only when `inputs` holds: a rebuild then never reads
the archive it replaces, which the check cache would refuse as a read
followed by a rewrite (`tools/checks/cache.py#manifest`).

A rebuild stages the picked files by hard link (a copy where a link
fails) in a new `tempfile.mkdtemp` folder under the layer's tmp folder,
the job's own scratch for the check cache (TOOL-0678), packs it with
tools/build/outputs.py#archive and removes it. The note is written only
when the picked files hash the same after the pack as before it, so a file
edited while the archive was made forces the next build to pack again.

Usage:
    (git ls-files -z && printf '\0') | python3 -m tools.build.bsa <tool> <assets> <archive> <tmp>
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

from tools.build import outputs
from tools.checks.cache import PACKED

# The note's format; a new one packs every archive once.
VERSION = 1
# The note's name beside the archive: `<archive name><NOTE>`.
NOTE = '.note.json'
# The prefix of a rebuild's stage folder under the layer's tmp folder.
STAGE = 'bsa-stage-'


class NoteFailed(OSError):
    """The archive was packed and replaced, but its note was not written."""


def listing(stream: bytes) -> bytes:
    """The NUL-separated names of a whole `git ls-files -z` listing that
    ends with an empty name; a listing without that end is refused."""
    names = stream[:-1]
    if not stream.endswith(b'\0') or (names and not names.endswith(b'\0')):
        raise outputs.StepFailed('the asset listing did not end: git ls-files failed')
    return names


def picked(listed: bytes) -> list[str]:
    """The paths of `listed` (NUL-separated, relative to the assets
    folder) that the archive packs, sorted."""
    names = {os.fsdecode(name) for name in listed.split(b'\0') if name}
    return sorted(name for name in names
                  if any(name == folder or name.startswith(folder + '/') for folder in PACKED))


def content(path: Path) -> str | None:
    """A file's digest, a symbolic link's target, or None when missing."""
    if path.is_symlink():
        return 'link:' + os.readlink(path)
    try:
        return outputs.file_sha(path)
    except FileNotFoundError:
        return None


def program(tool: str) -> str:
    """The archive tool as it resolves: its store path, or its path and
    bytes' digest."""
    found = shutil.which(tool)
    if found is None:
        raise outputs.StepFailed(f'missing {tool}')
    real = os.path.realpath(found)
    if real.startswith(outputs.STORE):
        return real
    return f'{real} {outputs.file_sha(Path(real))}'


def inputs_key(tool: str, assets: Path, names: list[str]) -> str:
    """The digest of everything an archive packed from `names` depends on."""
    code = [outputs.file_sha(Path(module.__file__ or ''))
            for module in (sys.modules[__name__], outputs)]
    files = [[name, content(assets / name)] for name in names]
    key = json.dumps([VERSION, program(tool), code, files])
    return hashlib.sha256(key.encode('utf-8', 'surrogateescape')).hexdigest()


def note_path(archive: Path) -> Path:
    return archive.with_name(archive.name + NOTE)


def held(archive: Path, key: str) -> bool:
    """Whether the note says `archive` is what `key`'s inputs pack into."""
    try:
        note = json.loads(note_path(archive).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return False
    if not isinstance(note, dict) or note.get('inputs') != key:
        return False
    try:
        return outputs.file_sha(archive) == note.get('archive')
    except OSError:
        return False


def stage(assets: Path, names: list[str], folder: Path) -> None:
    """Put each picked file that exists into `folder` at its path."""
    for name in names:
        source, target = assets / name, folder / name
        if not source.is_symlink() and not source.exists():
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        if source.is_symlink():
            os.symlink(os.readlink(source), target)
            continue
        try:
            os.link(source, target)
        except OSError:
            shutil.copy2(source, target)


def pack(tool: str, assets: Path, archive: Path, tmp: Path, listed: bytes) -> bool:
    """Bring `archive` up to date with the assets `listed` names; return
    whether it was packed."""
    names = picked(listed)
    key = inputs_key(tool, assets, names)
    if held(archive, key):
        return False
    tmp.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(dir=tmp, prefix=STAGE))
    try:
        stage(assets, names, folder)
        made = outputs.archive(tool, folder, archive)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    # The old note no longer holds: its archive digest is the replaced one's.
    note = note_path(archive)
    try:
        if inputs_key(tool, assets, names) != key:
            return True  # an input changed while it packed: the next build packs again
        part = note.with_name(f'.{note.name}.{os.getpid()}.tmp')
        part.write_text(json.dumps({'inputs': key, 'archive': made}) + '\n', encoding='utf-8')
        os.replace(part, note)
    except (OSError, outputs.StepFailed) as error:
        raise NoteFailed(str(error)) from error
    return True


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('tool', help='the archive tool (dream_archivetool)')
    parser.add_argument('assets', type=Path, help="the layer's assets folder")
    parser.add_argument('archive', type=Path, help='the BSA to write')
    parser.add_argument('tmp', type=Path, help="the layer's tmp folder")
    args = parser.parse_args(argv)
    try:
        made = pack(args.tool, args.assets, args.archive, args.tmp,
                    listing(sys.stdin.buffer.read()))
    except NoteFailed as error:
        print(f'bsa: {error}', file=sys.stderr)
        print(f'bsa: packed {args.archive.name}, but wrote no note: the next build packs again',
              file=sys.stderr)
        return 1
    except (OSError, outputs.StepFailed) as error:
        print(f'bsa: {error}', file=sys.stderr)
        print('bsa: the previous archive is kept', file=sys.stderr)
        return 1
    print(f"bsa: {'packed' if made else 'kept'} {args.archive.name}", flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
