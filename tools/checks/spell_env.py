"""Run `just spell` with the hunspell and dictionaries the flake pins, and
fail when the current shell does not provide them.

Usage: python3 -m tools.checks.spell_env [layer]

Spelling depends on the dev shell for exactly two things: the `hunspell`
binary and DICPATH, which finds es_ES. The shell's values for them are
cached in the layer's tmp/ folder, keyed by the files that define the shell
(flake.nix, flake.lock, nix/); a cache that does not match them probes the
dev shell once. Each layer's spell keeps its own copy, so no other job of a
check run writes the file it reads (tools/checks/runner.py#races), and it
replaces the file whole, so a reader never sees half of it. When the
current shell resolves both to those store paths, and they still exist,
spell runs; otherwise it fails and says to enter the dev shell.

Rejected: entering `nix develop` for the run. A shell that lacks the pinned
tools lacks the build's too, so the run fails anyway; and when garbage
collection had deleted the shell's tools, each spell check rebuilt the whole
dev shell from source, in parallel, for many minutes.

In the current shell, the `just spell` recipe runs in this process, the way
the check runner's loader runs a plain recipe (tools/checks/zygote.py#plan):
a forked check then reads the loader's parse of the plugins instead of a new
interpreter parsing them again. A recipe that is not plain runs through
`just`, as before.
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from tools.layout import tree

# The dev-shell values spelling reads, printed by a probe run inside it.
PROBE = 'command -v hunspell; printf "%s" "$DICPATH"'


def shell_key(root: Path) -> str:
    """The sha256 of every file that defines the dev shell, and the platform."""
    digest = hashlib.sha256(sys.platform.encode())
    files = [root / 'flake.nix', root / 'flake.lock', *sorted((root / 'nix').rglob('*'))]
    for path in files:
        if path.is_file():
            digest.update(path.relative_to(root).as_posix().encode() + b'\0')
            digest.update(path.read_bytes() + b'\0')
    return digest.hexdigest()


def resolved(hunspell: str | None, dicpath: str) -> dict[str, str | None]:
    return {'hunspell': os.path.realpath(hunspell) if hunspell else None,
            'dicpath': dicpath}


def pinned(root: Path, cache: Path) -> dict[str, str | None]:
    """The dev shell's hunspell and DICPATH, from the cache or a probe."""
    key = shell_key(root)
    try:
        saved = json.loads(cache.read_text())
        if saved.get('key') == key:
            return saved['shell']
    except (OSError, ValueError, KeyError):
        pass
    out = subprocess.run(['nix', 'develop', '-c', 'sh', '-c', PROBE], cwd=root, text=True,
                         stdout=subprocess.PIPE, check=True).stdout
    hunspell, _, dicpath = out.partition('\n')
    shell = resolved(hunspell.strip() or None, dicpath)
    cache.parent.mkdir(parents=True, exist_ok=True)
    temporary = cache.with_name(f'{cache.name}.{os.getpid()}.tmp')
    temporary.write_text(json.dumps({'key': key, 'shell': shell}) + '\n')
    os.replace(temporary, cache)
    return shell


def missing(shell: dict[str, str | None]) -> list[str]:
    """The pinned paths that no longer exist, as garbage collection leaves them."""
    paths = [shell['hunspell'] or 'hunspell', *(shell['dicpath'] or '').split(':')]
    return [path for path in paths if path and not os.path.exists(path)]


def in_process(root: Path, layer: str) -> int | None:
    """`just spell layer` run here, echoing its lines as `just` would; None
    when the recipe is not one the loader may run itself."""
    from tools.checks import zygote
    recipes, exported = zygote.recipes(root)
    steps = zygote.plan(['just', 'spell', layer], root, recipes)
    if steps is None:
        return None
    os.chdir(root)
    os.environ.update(exported)
    return zygote.perform(steps)


def main(argv: list[str]) -> int:
    layout = tree()
    layer = layout.layer(argv[1] if len(argv) > 1 and argv[1] else None).id
    here = resolved(shutil.which('hunspell'), os.environ.get('DICPATH', ''))
    shell = pinned(layout.root, layout.tmp(layer) / 'spell-shell.json')
    gone = missing(shell)
    if here != shell or gone:
        why = (f'{", ".join(gone)} no longer exist' if gone and here == shell
               else f'this shell has hunspell {here["hunspell"]} and DICPATH '
                    f'{here["dicpath"]!r}, not the dev shell\'s')
        print(f'spell-env: {why}; enter `nix develop` (docs/DEVELOPMENT.md#setup)',
              file=sys.stderr, flush=True)
        return 1
    code = in_process(layout.root, layer)
    if code is not None:
        return code
    return subprocess.run(['just', 'spell', layer], cwd=layout.root).returncode


if __name__ == '__main__':
    sys.exit(main(sys.argv))
