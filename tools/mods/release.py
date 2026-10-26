"""Assemble a mod layer's player folder (plan D8).

The folder holds the built plugin, `LEEME.txt` (the layer's player notes,
`@VERSION@` filled in), `VERSION` and `pegar-en-openmw.cfg`: a block with a
`data=` line and the plugin's `content=` line that the player pastes after
the tes3-es block, since the plugin's masters make OpenMW refuse it before
core's plugins. It ships no ini text, font or assets: those are core's.
`just release` checks, assembles, records and zips it
(tools/build/release.py); a draft layer is refused there (plan D6 of
docs/plans/20261023-pfp-replacement-layer.md).
"""
from __future__ import annotations

from pathlib import Path
import shutil

from tools.layout import Tree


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


def assemble(layout: Tree, layer: str, folder: Path) -> None:
    """Write the mod layer's player folder at `folder`, which must not exist;
    a missing build is a ValueError."""
    item = layout.layer(layer)
    if item.mod is None or item.parent is None:
        raise ValueError(f'layer {item.id} is no mod layer')
    built = layout.out(item.id) / item.mod
    if not built.is_file():
        raise ValueError(f'{built.relative_to(layout.root)} is missing; build it first')
    folder.mkdir(parents=True)
    shutil.copyfile(built, folder / item.mod)
    notes = layout.path(item.id, 'leeme').read_text(encoding='utf-8')
    (folder / 'LEEME.txt').write_text(notes.replace('@VERSION@', item.version), encoding='utf-8')
    (folder / 'VERSION').write_text(item.version + '\n', encoding='utf-8')
    (folder / 'pegar-en-openmw.cfg').write_text(
        block(item.release, item.version, item.mod, layout.layer(item.parent).release),
        encoding='utf-8')
