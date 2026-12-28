"""Assemble a mod layer's player folder (plan D8).

The folder holds the built plugin, which loads on the English mod under
its own name (plan/261111-1152/D1), with its `.cel` when the layer's
cell-names table has rows (tools/build/release.py#copy_companions,
TOOL-0635), and its errata when the layer has one
(tools/layout.py#Tree.shipped, plan/261111-1730/D3), `LEEME.txt` (the
layer's player notes, filled in by `fill`), `VERSION` and
`pegar-en-openmw.cfg`: a block with a `data=` line and a `content=` line
for each of them that the player pastes after
the tes3-es block, since the plugin's masters make OpenMW refuse it
before core's plugins or the English mod, and the layer's own voice
clips, the tracked files of its `audio` part (plan/261103-1304/D6): each
sits on a path only the layer's
lines play, so none shadows one of core's (tools/checks/voice_text.py),
with the donor clips that say its lines (`donor_clips`),
and the layer's Spanish catalogs for its mod's Lua contexts, the tracked
files of its `l10n` part (`copy_l10n`, plan/261126-1044/D11), and its
Spanish book pictures (`copy_pictures`, TOOL-0921). The head of
a set outside the bundle's also ships its set's in-game warning, an OpenMW
Lua menu script, whose `.omwscripts` file its block loads after its
plugins (tools/mods/guard.py, plan/261126-1044/D13). A mod layer of such a
set that ships inside its parent's folder (`[mod] in_parent`) is copied
switched off, as core's riders are: its content= lines commented out in
the block, and listed where the notes say `@OPTIONAL@`
(tools/build/release.py#copy_riders, plan/261126-1044/D13).
It ships no ini text, font or other assets: those are core's. A plugin
that would do nothing ships nowhere (`shipped`, plan/261113-0850/D13).
`just release` checks, assembles, records and zips it
(tools/build/release.py); a draft layer, and one on a draft, ships in no
release there (tools/build/release.py#unreleased).
"""
from __future__ import annotations

import json
from pathlib import Path
import re
import shutil
import subprocess
import textwrap

from tools.layout import Tree
from tools.mods import guard, source as mod_source
from tools.tree import cell_table

# A mod layer's English version in player notes: `@MOD_VERSION:<layer>@`.
MOD_VERSION = re.compile(r'@MOD_VERSION:([^@\s]*)@')
# Any placeholder `fill` leaves, which would ship as it is.
PLACEHOLDER = re.compile(r'@[A-Z_]+(?::[^@\s]*)?@')


def english(layout: Tree, layer: str) -> str:
    """The English mod a mod layer is built for, by name and the version
    its pin records: `Patch for Purists 5.0.7`."""
    pin = mod_source.pin_of(layout, layer)
    return f'{Path(pin.file).stem} {pin.version}'


def pasted(name: str, plugins: list[str], more: list[str] | None = None) -> list[str]:
    """The lines of the folder `name`'s paste block that a player finds by
    eye to remove it, with an example path: its data= line, its content=
    lines and `more`. The notes list the lines rather than the block's
    markers because the launcher rewrites openmw.cfg and moves every
    content= line to its end."""
    return [f'data="C:\\Mods\\{name}"', *(f'content={plugin}' for plugin in plugins),
            *(more or [])]


# The comment over a paste block's commented-out lines (`commented`): core's
# riders are Bethesda's official plugins; a mod layer's are its English
# mod's optional modules, as Tamriel Rebuilt's readme calls TR_Factions.
OPTIONAL_NOTE = ('# Plugins oficiales: si tienes uno activado en inglés, quita el # de su '
                 'línea.')
MODULE_NOTE = ('# Módulos opcionales: si tienes uno activado en inglés, quita el # de su '
               'línea.')
# Over the files that load before the layer's own plugins: Rebirth's patch.
AHEAD_NOTE = ('# Van antes del plugin principal: si tienes uno activado en inglés, quita el # '
              'de sus líneas.')


def commented(riders: list[tuple[str, list[str]]], below: list[str] | None = None,
              note: str = OPTIONAL_NOTE) -> list[str]:
    """The paste block's lines for the plugins that ship inside a folder
    switched off (tools/build/release.py#copy_riders): the comment `note`,
    then each file's content= line commented out. None for no such plugin.
    `below` names the English mods whose zips' lines those plugins load
    below (tools/build/release.py#riders_below), which a second comment
    says."""
    lines = [f'#content={plugin}' for _, plugins in riders for plugin in plugins]
    if not lines:
        return []
    moved = [f'# Si usas {either(below)} en español, mueve estas líneas debajo de las suyas.'] \
        if below else []
    return [note, *moved, *lines]


def either(names: list[str]) -> str:
    """`names` as a Spanish list of alternatives: "A", "A o B", "A, B o C"."""
    return names[0] if len(names) == 1 else f'{", ".join(names[:-1])} o {names[-1]}'


def below_note(below: list[str]) -> list[str]:
    """The notes' bullet that tells a player who installs zip by zip to put
    the folder's switched-off plugins below the zips of `below`
    (tools/build/release.py#riders_below), wrapped as the notes are. None
    for no such zip."""
    if not below:
        return []
    text = (f'¿Usas {either(below)} en español? Estos archivos van debajo de los suyos: '
            'arrástralos en el lanzador, o mueve sus líneas en tu openmw.cfg. Si quedan '
            'encima, pueden perder objetos.')
    return textwrap.wrap(text, width=72, initial_indent='- ', subsequent_indent='  ')


def late_riders(layout: Tree, layer: str) -> list[str]:
    """The English plugins, by stem, of the layers that ship switched off in
    another folder and load after this layer's set
    (tools/layout.py#Tree.late, TOOL-0915): that folder's block lists their
    lines above this one's, so the player moves them below."""
    return [Path(str(item.mod)).stem for item in layout.late(layer)
            if item.in_parent and layout.draft_of(item.id) is None
            and shipped(layout, item.id)]


def late_note(late: list[str]) -> list[str]:
    """The notes' bullet that says so, wrapped as the notes are; none for
    no such plugin."""
    if not late:
        return []
    text = (f'¿Usas {either(late)} en español? Esos archivos van debajo de los de esta '
            'carpeta: arrástralos en el lanzador, o mueve sus líneas en tu openmw.cfg. Si '
            'quedan encima, pierden sus cambios.')
    return textwrap.wrap(text, width=72, initial_indent='- ', subsequent_indent='  ')


def optional(riders: list[tuple[str, list[str]]]) -> list[str]:
    """The notes' list of those plugins: each English plugin and the lines
    a player who has it enabled uncomments. A plugin with an errata has
    two, so the second sits under the first rather than naming the English
    plugin again, which would read as two plugins to choose from."""
    lines: list[str] = []
    for english, plugins in riders:
        lead = f'{english}: '
        for index, plugin in enumerate(plugins):
            lines.append(f'{lead if index == 0 else " " * len(lead)}content={plugin}')
    return lines


def fill(layout: Tree, notes: str, version: str, lines: list[str] | None = None,
         riders: list[str] | None = None, below: list[str] | None = None,
         late: list[str] | None = None) -> str:
    """Player notes with `@VERSION@` set to `version`, each
    `@MOD_VERSION:<layer>@` to the version of the English mod that mod layer
    pins, `@OPTIONAL@` to `riders` (`optional`) and `@LINES@` to `lines`
    (`pasted`), each indented, and the line `@BELOW@` to `below`'s bullet
    (`below_note`), or to nothing when it has none, as `@LATE@` to
    `late`'s (`late_note`). The plugin is built
    for that exact version, so the notes name it (plan/261111-1152/AR7),
    from the pin rather than typed twice. A placeholder left over is a
    ValueError."""
    mods = {item.id for item in layout.mods()}
    if lines is not None:
        notes = notes.replace('@LINES@', '\n'.join(f'  {line}' for line in lines))
    if riders is not None:
        notes = notes.replace('@OPTIONAL@', '\n'.join(f'  {line}' for line in riders))
    if below is not None:
        bullet = below_note(below)
        notes = notes.replace('@BELOW@\n', ''.join(f'{line}\n' for line in bullet))
    if late is not None:
        notes = notes.replace('@LATE@\n', ''.join(f'{line}\n' for line in late_note(late)))

    def mod_version(match: re.Match[str]) -> str:
        layer = match.group(1)
        if layer not in mods:
            raise ValueError(f'{match.group()} names no mod layer')
        return mod_source.pin_of(layout, layer).version

    filled = MOD_VERSION.sub(mod_version, notes.replace('@VERSION@', version))
    left = PLACEHOLDER.search(filled)
    if left is not None:
        raise ValueError(f'player notes hold the unknown placeholder {left.group()}')
    return filled


def block(name: str, version: str, plugins: list[str], parent: str, mod: str,
          riders: list[tuple[str, list[str]]] | None = None,
          ahead: list[tuple[str, list[str]]] | None = None,
          late: list[str] | None = None) -> str:
    """The lines a player pastes at the end of openmw.cfg, loading `plugins`
    in order, then each file of `riders` commented out (`commented`); those
    of `ahead` load before `plugins`, so their lines come first; `mod`
    is the English mod they are built for, with its version (`english`).
    `late` names the plugins whose lines go below the block (`late_riders`)."""
    moved = [f'# Si usas {either(late)} en español, mueve sus líneas debajo de este bloque.'] \
        if late else []
    return '\n'.join([
        f'# --- {name}: inicio ---',
        f'# {name} {version}: {mod} en español, para {parent}. Instrucciones en LEEME.txt.',
        f'# Pega todo este bloque al final de tu openmw.cfg, después del bloque de {parent},',
        f'# y cambia la ruta de data= por la ruta completa de la carpeta {name}.',
        *moved,
        f'data="/ruta/completa/a/{name}"',
        *commented(ahead or [], note=AHEAD_NOTE),
        *(f'content={plugin}' for plugin in plugins),
        *commented(riders or [], note=MODULE_NOTE),
        f'# --- {name}: fin ---',
    ]) + '\n'


def header_only(path: Path) -> bool:
    """Whether the plugin at `path` is a TES3 header and nothing more. Each
    record starts with a 16-byte head, its tag and then its body's size, so
    a file that ends with its header holds no record."""
    with path.open('rb') as stream:
        head = stream.read(16)
    return len(head) == 16 and head[:4] == b'TES3' \
        and path.stat().st_size == 16 + int.from_bytes(head[4:8], 'little')


def shipped(layout: Tree, layer: str) -> list[str]:
    """What the layer's player loads (tools/layout.py#Tree.shipped), but
    nothing for a mod layer whose plugin would do nothing
    (plan/261113-0850/D13): its built plugin holds no record after the
    header, and the layer has no cell-names rows and no errata. A `.cel`
    loads only beside a content file, and an errata masters the plugin, so
    either keeps it. It is judged on each build, so a pin that adds a
    record ships the plugin again. A missing build is left to the copy,
    which names it."""
    item = layout.layer(layer)
    files = layout.shipped(item.id)
    if item.overlay is None or files != [item.overlay]:
        return files
    plugin = layout.out(item.id) / item.overlay
    if not plugin.is_file() or not header_only(plugin) \
            or cell_table.rows_of(item.id, layout):
        return files
    return []


def assemble(layout: Tree, layer: str, folder: Path) -> None:
    """Write the mod layer's player folder at `folder`, which must not exist;
    a missing build is a ValueError, and so is a layer that ships nothing
    (`shipped`), since its zip would hold no plugin."""
    item = layout.layer(layer)
    if item.overlay is None or item.parent is None:
        raise ValueError(f'layer {item.id} is no mod layer')
    plugins = shipped(layout, item.id)
    if not plugins:
        raise ValueError(f'layer {item.id}: {item.overlay} would hold no record, and the layer '
                         'has no cell-names rows and no errata, so it ships nothing '
                         '(plan/261113-0850/D13); a layer with a folder of its own cannot '
                         'release empty')
    for plugin in plugins:
        built = layout.out(item.id) / plugin
        if not built.is_file():
            raise ValueError(f'{built.relative_to(layout.root)} is missing; build it first')
    folder.mkdir(parents=True)
    # Imported here: tools/build/release.py imports this module.
    from tools.build.release import copy_companions, copy_riders
    for plugin in plugins:
        shutil.copyfile(layout.out(item.id) / plugin, folder / plugin)
        copy_companions(layout, item.id, plugin, folder)
    content = plugins + ([guard.omwscripts(layout, item.id)]
                         if guard.ships(layout, item.id) else [])
    copy_audio(layout, item.id, folder)
    copy_l10n(layout, item.id, folder)
    copy_pictures(layout, item.id, folder)
    # The mod layers that ship inside this folder, switched off, as
    # Tamriel Rebuilt's Factions ships in Mainland's (plan/261126-1044/D13).
    riders = copy_riders(layout, item.id, folder)
    # One the set loads before its head goes above the head's lines.
    order = [other.id for other in layout.installed(item.id)]
    before = {str(rider.mod) for rider in layout.riders(item.id)
              if order.index(rider.id) < order.index(item.id)}
    ahead = [rider for rider in riders if rider[0] in before]
    notes = layout.path(item.id, 'leeme').read_text(encoding='utf-8')
    if riders and '@OPTIONAL@' not in notes:
        raise ValueError(f'{layout.place(item.id, "leeme").relative_to(layout.root)}: the notes '
                         'need @OPTIONAL@, which lists the plugins the folder ships switched off')
    late = late_riders(layout, item.id)
    if late and '@LATE@\n' not in notes:
        raise ValueError(f'{layout.place(item.id, "leeme").relative_to(layout.root)}: the notes '
                         'need a line @LATE@, which tells a player to put '
                         f'{", ".join(late)} below this folder\'s files')
    (folder / 'LEEME.txt').write_text(
        fill(layout, notes, item.version, pasted(item.release, content), optional(riders),
             late=late),
        encoding='utf-8')
    (folder / 'VERSION').write_text(item.version + '\n', encoding='utf-8')
    (folder / 'pegar-en-openmw.cfg').write_text(
        block(item.release, item.version, content, layout.layer(item.parent).release,
              english(layout, item.id), [r for r in riders if r not in ahead], ahead, late),
        encoding='utf-8')
    if guard.ships(layout, item.id):
        guard.write(layout, item.id, folder)


def copy_audio(layout: Tree, layer: str, folder: Path) -> list[Path]:
    """Copy the layer's tracked voice clips into `folder` under their data
    path (`Sound/Vo/...`) and return them. A file already there is a
    ValueError: in the bundle, which copies every layer into one folder, it
    would silently replace another layer's clip. The clips of `donor_clips`
    go with them."""
    copied = copy_tracked(layout, layer, 'audio', folder)
    if absent_donors(layout, layer):
        copied += copy_donor_clips(layout, layer, folder)
    return copied


def absent_donors(layout: Tree, layer: str) -> list[str]:
    """The layer's donors (tools/layout.py#Layer.donors) that no install of
    it loads, so its player has none of their clips."""
    here = {item.id for item in layout.installed(layer)}
    return [name for name in layout.layer(layer).donors if name not in here]


def donor_clips(layout: Tree, layer: str) -> dict[str, Path]:
    """Data path -> each tracked clip of an absent donor (`absent_donors`)
    that lines of the layer's current build play, all of them saying the
    words it was recorded from (tools/voice/voice_stale.py#recorded_texts).
    A clip the layer or its parent ships itself is left out (TOOL-0922)."""
    # Imported here: these are heavy, and few layers have donors.
    from tools.mods import generate
    from tools.voice.ui.catalog import normalize_voice_text
    from tools.voice.voice_stale import clip_key, recorded_texts
    generate.current(layout, layer)
    said: dict[str, set[str]] = {}
    for rec in json.loads(generate.built_json(layout, layer).read_text(encoding='utf-8')):
        if rec['type'] == 'DialogueInfo' and rec.get('sound_path'):
            said.setdefault(clip_key(rec['sound_path']).lower(), set()).add(
                normalize_voice_text(rec['text']))

    def clips(name: str) -> dict[str, tuple[str, Path]]:
        return {clip_key(str(Path(file).relative_to('Sound'))).lower(): (file, source)
                for file, source in tracked(layout, name, 'audio')}
    parent = layout.layer(layer).parent
    taken = {key for name in (layer, parent) if name for key in clips(name)}
    found: dict[str, Path] = {}
    for donor in absent_donors(layout, layer):
        texts = recorded_texts(json.loads(
            layout.place(donor, 'voice-provenance').read_text(encoding='utf-8'))
            if layout.has(donor, 'voice-provenance') else {})
        for key, (file, source) in clips(donor).items():
            if key not in taken and key in texts and said.get(key) == {
                    normalize_voice_text(texts[key][0])}:
                found[file] = source
                taken.add(key)
    return found


def copy_donor_clips(layout: Tree, layer: str, folder: Path) -> list[Path]:
    """Copy the `donor_clips` into `folder` and return them; a file already
    there is a ValueError, as for `copy_audio`."""
    return [copy_file(source, folder, name, layer)
            for name, source in sorted(donor_clips(layout, layer).items())]


def copy_l10n(layout: Tree, layer: str, folder: Path) -> list[Path]:
    """Copy the layer's tracked Lua catalogs (tools/mods/catalogs.py) into
    `folder` under their data path (`l10n/<Context>/es.yaml`), where OpenMW
    finds them in any data folder, and return them; a file already there
    is a ValueError, as for `copy_audio`."""
    return copy_tracked(layout, layer, 'l10n', folder)


def copy_pictures(layout: Tree, layer: str, folder: Path) -> list[Path]:
    """Copy the layer's tracked book pictures into `folder` under their data
    path (`Bookart/...`) and return them; a file already there is a
    ValueError, as for `copy_audio`."""
    return copy_tracked(layout, layer, 'pictures', folder)


def copy_tracked(layout: Tree, layer: str, part: str, folder: Path) -> list[Path]:
    """Copy the tracked files of the layer's folder `part`, which sits in
    its assets, into `folder` under their path there and return them."""
    return [copy_file(source, folder, name, layer)
            for name, source in tracked(layout, layer, part)]


def tracked(layout: Tree, layer: str, part: str) -> list[tuple[str, Path]]:
    """(path in the layer's assets, file) of each tracked file of its
    folder `part`."""
    place = layout.place(layer, part)
    if not place.is_dir():
        return []
    assets = layout.place(layer, 'assets')
    listed = subprocess.run(['git', 'ls-files', '-z', '--', str(place.relative_to(assets))],
                            cwd=assets, capture_output=True, check=True).stdout.decode('utf-8')
    # `git ls-files` still names a file deleted but not yet staged.
    return [(name, assets / name) for name in filter(None, listed.split('\0'))
            if (assets / name).is_file()]


def copy_file(source: Path, folder: Path, name: str, layer: str) -> Path:
    """Copy `source` to the path `name` of `folder`, where no file may be."""
    target = folder / name
    if target.exists():
        raise ValueError(f'{name} is shipped by layer {layer} and another layer')
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)
    return target
