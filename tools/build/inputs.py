"""File and program identities shared by build records and check results.

A build records every module it imports. Keep check-only code out of
this module so changes to check reuse leave built layers current.
"""
import hashlib
import os
from pathlib import Path
import shutil

STORE = '/nix/store/'

# Programs covered by a mod build record. Checks add their own programs
# in tools/checks/cache.py#PROGRAMS.
CHAIN_PROGRAMS: tuple[str, ...] = (
    'bash', 'sh', 'python3', 'just', 'tes3conv', 'mkdir', 'dirname', 'paste',
    'cp', 'mv', 'basename', 'tail', 'head', 'clang++', 'c++', 'link-oracle', 'ffprobe',
)
# The asset folders the `bsa` recipe lists (justfile#bsa).
PACKED: tuple[str, ...] = ('Bookart', 'Sound', 'Textures')


def relative(root: Path, path: str) -> str:
    """A path as an entry keeps it: relative to the root when inside it.
    Both are normalized absolute paths (the traces' and the runner's), so a
    prefix test answers; `Path.relative_to` cost seconds per run."""
    prefix = str(root).rstrip(os.sep) + os.sep
    return path[len(prefix):] if path.startswith(prefix) else path


def program(where: str | None) -> str | None:
    """A program file as a key holds it: its store path, or the content
    digest of a file outside the store; None when there is none."""
    if where is None:
        return None
    real = os.path.realpath(where)
    if real.startswith(STORE):
        return real
    try:
        with open(real, 'rb') as handle:
            return f'{real} sha256:' + hashlib.file_digest(handle, 'sha256').hexdigest()
    except OSError:
        return f'{real} unreadable'


def interpreters(root: Path) -> list[list[str]]:
    """The interpreter of each shebang recipe in the root's justfile: its
    path and the program `env` looks up, if it names one."""
    found: list[list[str]] = []
    try:
        lines = (root / 'justfile').read_text().splitlines()
    except OSError:
        return found
    for line in lines:
        words = line.strip()[2:].split() if line.strip().startswith('#!') else []
        if words and words not in found:
            found.append(words)
    return found


def programs(path: str | None, root: Path, names: tuple[str, ...]) -> dict[str, str | None]:
    """Each program in `names` as the job's PATH finds it, and each
    interpreter a shebang recipe names (`interpreters`): `/usr/bin/env`
    by its path, and `env bash` as the PATH finds bash."""
    found: dict[str, str | None] = {name: program(shutil.which(name, path=path))
                                    for name in names}
    for words in interpreters(root):
        found[words[0]] = program(words[0] if os.path.isabs(words[0])
                                  else shutil.which(words[0], path=path))
        if os.path.basename(words[0]) == 'env' and len(words) > 1:
            found[f'env {words[1]}'] = program(shutil.which(words[1], path=path))
    return found
