"""Run `just spell` with the hunspell and dictionaries the flake pins, entering
`nix develop` only when the current shell does not already provide them.

Usage: python3 -m tools.checks.spell_env [layer]

`nix develop` costs a second or more per run, and several on a dirty tree,
where nix copies the checkout into the store first. Spelling depends on the
dev shell for exactly two things: the `hunspell` binary and DICPATH, which
finds es_ES. The shell's values for them are cached under tmp/, keyed by the
files that define the shell (flake.nix, flake.lock, nix/); when the current
shell resolves both to the same store paths, spell runs directly. Any
difference, or a cache that does not match the flake files, takes the dev
shell, as before.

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

from tools.layout import TMP, tree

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
    cache.write_text(json.dumps({'key': key, 'shell': shell}) + '\n')
    return shell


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
    direct = here == pinned(layout.root, layout.root / TMP / 'spell-shell.json')
    command = ['just', 'spell', layer] if direct else ['nix', 'develop', '-c', 'just',
                                                         'spell', layer]
    print(f"spell-env: {'the current shell' if direct else 'nix develop'}", file=sys.stderr,
          flush=True)
    if direct:
        code = in_process(layout.root, layer)
        if code is not None:
            return code
    return subprocess.run(command, cwd=layout.root).returncode


if __name__ == '__main__':
    sys.exit(main(sys.argv))
