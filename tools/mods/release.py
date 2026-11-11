"""Assemble a mod layer's player folder (plan D8).

The folder holds the built plugin, which loads on the English mod under
its own name (plan/261111-1152/D1), `LEEME.txt` (the layer's player notes,
`@VERSION@` filled in), `VERSION` and `pegar-en-openmw.cfg`: a block with a
`data=` line and the plugin's `content=` line that the player pastes after
the tes3-es block, since the plugin's masters make OpenMW refuse it
before core's plugins or the English mod, and the layer's own voice
clips, the tracked files of its `audio` part (plan/261103-1304/D6): each
sits on a path only the layer's
lines play, so none shadows one of core's (tools/checks/voice_text.py).
It ships no ini text, font or other assets: those are core's.
`just release` checks, assembles, records and zips it
(tools/build/release.py); a draft layer is refused there (plan D6 of
docs/plans/20261023-pfp-replacement-layer.md).
"""
from __future__ import annotations

from pathlib import Path
import shutil
import subprocess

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
    if item.overlay is None or item.parent is None:
        raise ValueError(f'layer {item.id} is no mod layer')
    built = layout.out(item.id) / item.overlay
    if not built.is_file():
        raise ValueError(f'{built.relative_to(layout.root)} is missing; build it first')
    folder.mkdir(parents=True)
    shutil.copyfile(built, folder / item.overlay)
    notes = layout.path(item.id, 'leeme').read_text(encoding='utf-8')
    (folder / 'LEEME.txt').write_text(notes.replace('@VERSION@', item.version), encoding='utf-8')
    (folder / 'VERSION').write_text(item.version + '\n', encoding='utf-8')
    (folder / 'pegar-en-openmw.cfg').write_text(
        block(item.release, item.version, item.overlay, layout.layer(item.parent).release),
        encoding='utf-8')
    copy_audio(layout, item.id, folder)


def copy_audio(layout: Tree, layer: str, folder: Path) -> list[Path]:
    """Copy the layer's tracked voice clips into `folder` under their data
    path (`Sound/Vo/...`) and return them. A file already there is a
    ValueError: in the bundle, which copies every layer into one folder, it
    would silently replace another layer's clip."""
    audio = layout.place(layer, 'audio')
    if not audio.is_dir():
        return []
    assets = layout.place(layer, 'assets')
    listed = subprocess.run(['git', 'ls-files', '-z', '--', str(audio.relative_to(assets))],
                            cwd=assets, capture_output=True, check=True).stdout.decode('utf-8')
    copied: list[Path] = []
    for name in filter(None, listed.split('\0')):
        source = assets / name
        # `git ls-files` still names a file deleted but not yet staged.
        if not source.is_file():
            continue
        target = folder / name
        if target.exists():
            raise ValueError(f'{name} is shipped by layer {layer} and another layer')
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        copied.append(target)
    return copied
