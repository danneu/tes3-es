"""Assemble a mod layer's player folder and zip (plan D8).

The folder `release/<release>/` holds the built plugin, `LEEME.txt` (the
layer's player notes, `@VERSION@` filled in), `VERSION` and
`pegar-en-openmw.cfg`: a block with a `data=` line and the plugin's
`content=` line that the player pastes after the tes3-es block, since the
plugin's masters make OpenMW refuse it before core's plugins. It ships no
ini text, font or assets: those are core's. Run after the build (`just
release <layer>` builds first). A draft layer is refused (plan D6 of
docs/plans/20261023-pfp-replacement-layer.md).

Usage: python3 -m tools.mods.release --layer ID
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys

from tools.layout import Tree, tree


def block(name: str, version: str, plugin: str, parent: str) -> str:
    """The lines a player pastes at the end of openmw.cfg."""
    return '\n'.join([
        f'# --- {name}: inicio ---',
        f'# {name} {version}: un mod en español para {parent}. Instrucciones en LEEME.txt.',
        f'# Pega todo este bloque al final de tu openmw.cfg, después del bloque de {parent},',
        f'# y cambia la ruta de data= por la ruta completa de la carpeta {name}.',
        f'data="/ruta/completa/a/{name}"',
        f'content={plugin}',
        f'# --- {name}: fin ---',
    ]) + '\n'


def release(layout: Tree, layer: str) -> int:
    item = layout.layer(layer)
    if item.mod is None or item.parent is None:
        print(f'release: layer {item.id} is no mod layer', file=sys.stderr)
        return 1
    if item.draft:
        print(f'release: layer {item.id} is a draft ([mod] draft = true in its layer.toml): '
              'its plugin leaves records out and its checks do not gate; finish it and '
              'remove the flag first', file=sys.stderr)
        return 1
    built = layout.out(item.id) / item.mod
    if not built.is_file():
        print(f'release: {built.relative_to(layout.root)} is missing; build it first',
              file=sys.stderr)
        return 1
    base = layout.root / 'release'
    folder = base / item.release
    shutil.rmtree(folder, ignore_errors=True)
    for old in base.glob(f'{item.release}-*.zip'):
        old.unlink()
    folder.mkdir(parents=True)
    shutil.copyfile(built, folder / item.mod)
    notes = layout.path(item.id, 'leeme').read_text(encoding='utf-8')
    (folder / 'LEEME.txt').write_text(notes.replace('@VERSION@', item.version), encoding='utf-8')
    (folder / 'VERSION').write_text(item.version + '\n', encoding='utf-8')
    (folder / 'pegar-en-openmw.cfg').write_text(
        block(item.release, item.version, item.mod, layout.layer(item.parent).release),
        encoding='utf-8')
    archive = f'{item.release}-{item.version}.zip'
    subprocess.run(['zip', '-qr', archive, item.release], cwd=base, check=True)
    print(f'release: release/{archive}')
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--layer', required=True, help='the mod layer')
    args = parser.parse_args(argv)
    layout = tree()
    return release(layout, layout.layer(args.layer).id)


if __name__ == '__main__':
    sys.exit(main())
