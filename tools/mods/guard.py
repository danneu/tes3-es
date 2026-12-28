"""The in-game warning a set's head ships for its set (plan/261126-1044/Q1,
Q7, Q8, D13).

A set outside the bundle's (tools/layout.py#Tree.head), such as Tamriel
Rebuilt's, is installed by hand beside its English downloads, so three
mistakes would otherwise stay silent. Its head's folder ships an OpenMW Lua
menu script that warns at the main menu on each:

- a wrong pin: an English file of a member of the set whose English plugin
  is loaded differs from the file its pin names (`markers`), so the Spanish
  plugin was built for another version (Q1, Q8);
- a missing partner: a member's English plugin loads without its Spanish
  plugin, which drops lines under renamed topics (AR2, AR5, Q8);
- a wrong order: two loaded Spanish plugins of the install
  (tools/layout.py#Tree.installed), one of them a member's, load in the
  other order than the install's, the one order the checks judge (D14, Q7).

A head ships the warning when it holds the warning's text: an l10n
context of its own, in Spanish and English, whose name starts with
`CONTEXT_START` (`context`). Every head shares one copy of the scripts,
`SCRIPTS`: `menu.lua`, which shows the warnings, and the pure `guard.lua`
it calls. `write` puts them in a folder of the context's name
(`script_dir`), so two sets never share a path, with what the pins decide:
`pins.lua`, a table of each member's files and markers and the install's
order, and the `.omwscripts` file that registers the menu script, named
after the head's plugin (`omwscripts`). All of it is written from its
source with the folder, so none can drift.

A file's markers are its size and the Adler-32 of its bytes: of a plugin,
its header record alone, which holds its description and record count; of
any other pinned file, the whole file. The overlay cannot mask them, since
they are the English file's own bytes, and the script reads them through
`openmw.vfs`, which takes a name from the last data folder that holds it,
as the engine takes a content file
(`components/vfs/registerarchives.cpp#VFS::registerArchives`,
`components/files/collections.cpp#Files::Collections::getPath`). The
header tells TR 26.11.01's Mainland from 26.11.19's, whose sizes agree
(plan/261126-1044/E1). A hotfix that keeps both markers passes (AR1).
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import shutil
import zlib

from tools.layout import Tree
from tools.mods import catalogs, source as mod_source

# The scripts every head ships; `CONTEXT_MARK` in them stands for its context.
SCRIPTS = Path(__file__).parent / 'lua'
MENU, GUARD, PINS = 'menu.lua', 'guard.lua', 'pins.lua'
CONTEXT_MARK = '@CONTEXT@'
# How the l10n context of a warning's text starts.
CONTEXT_START = 'Tes3Es'
# A plugin's record head: its tag, its body's size, then eight bytes.
RECORD_HEAD = 16
PLUGIN_TAG = b'TES3'


@dataclass(frozen=True)
class Marked:
    """One English file of a member as the script finds it: its data path,
    whether it is the plugin (whose header alone is summed), its size and
    its Adler-32."""
    path: str
    header: bool
    size: int
    adler: int


@dataclass(frozen=True)
class Member:
    """One member of the set: its English and Spanish plugins, the English
    mod by name and pinned version (tools/mods/release.py#english), and its
    pinned files, the plugin first."""
    english: str
    spanish: str
    mod: str
    files: tuple[Marked, ...]


def ships(layout: Tree, layer: str) -> bool:
    """Whether the layer ships the warning: it holds its text."""
    return context(layout, layer) is not None


def context(layout: Tree, layer: str) -> str | None:
    """The l10n context of the layer's warning, None for a layer without
    one; two are a ValueError."""
    found = [name for name in catalogs.own(layout, layer) if name.startswith(CONTEXT_START)]
    if len(found) > 1:
        raise ValueError(f'layer {layer} holds two warning texts: {", ".join(found)}')
    return found[0] if found else None


def script_dir(name: str) -> str:
    """The data path of the scripts of the warning whose context is `name`."""
    return f'scripts/tes3es/{name}'


def omwscripts(layout: Tree, layer: str) -> str:
    """The name of the `.omwscripts` file the layer's folder ships: its
    plugin's, `Tamriel_Data (es).omwscripts`."""
    return f'{Path(str(layout.layer(layer).overlay)).stem}.omwscripts'


def header_bytes(path: Path) -> bytes:
    """The plugin's header record: its head and its body. A file that does
    not start with one is a ValueError."""
    with path.open('rb') as stream:
        head = stream.read(RECORD_HEAD)
        if len(head) < RECORD_HEAD or head[:4] != PLUGIN_TAG:
            raise ValueError(f'{path} starts with no TES3 header')
        body = stream.read(int.from_bytes(head[4:8], 'little'))
    return head + body


def markers(path: Path, name: str, header: bool) -> Marked:
    """The markers of the file at `path`, found in game at data path `name`
    (module doc)."""
    data = header_bytes(path) if header else path.read_bytes()
    return Marked(name, header, path.stat().st_size, zlib.adler32(data))


def members(layout: Tree, layer: str) -> list[Member]:
    """Each member of the set `layer` heads, in tree order, with the
    markers of its pinned files. A file out of place, or not the one its
    pin names, is a SourceError (tools/mods/source.py#located)."""
    # Imported here: tools/mods/release.py imports this module.
    from tools.mods.release import english
    found: list[Member] = []
    for item in layout.members(layer):
        pin, plugin = mod_source.located(layout, item.id)
        files = [markers(plugin, pin.file, True)]
        files += [markers(path, name, False)
                  for name, path in sorted(mod_source.pinned_files(layout, item.id, pin).items())]
        found.append(Member(str(item.mod), str(item.overlay), english(layout, item.id),
                            tuple(files)))
    return found


def lua_string(text: str) -> str:
    """`text` as a Lua string literal; every byte outside printable ASCII,
    and a quote or backslash, as a decimal escape, which every Lua reads."""
    out = []
    for byte in text.encode('utf-8'):
        out.append(chr(byte) if 32 <= byte < 127 and byte not in (34, 92) else f'\\{byte:03d}')
    return '"' + ''.join(out) + '"'


def pins_text(layout: Tree, layer: str) -> str:
    """The Lua source of `PINS` for the set `layer` heads (module doc)."""
    lines = ['-- The pins of the set this warning guards (tools/mods/guard.py),',
             '-- written with its folder; do not edit.', 'return {', '    members = {']
    for member in members(layout, layer):
        lines += ['        {', f'            english = {lua_string(member.english)},',
                  f'            spanish = {lua_string(member.spanish)},',
                  f'            mod = {lua_string(member.mod)},', '            files = {']
        lines += [f'                {{ path = {lua_string(item.path)}, '
                  f'header = {"true" if item.header else "false"}, size = {item.size}, '
                  f'adler = {item.adler} }},' for item in member.files]
        lines += ['            },', '        },']
    lines += ['    },', '    order = {']
    lines += [f'        {lua_string(str(item.overlay))},' for item in layout.installed(layer)]
    lines += ['    },', '}']
    return '\n'.join(lines) + '\n'


def write(layout: Tree, layer: str, folder: Path) -> list[Path]:
    """Write the layer's warning into `folder` under its data paths: the
    scripts, `PINS` and the `.omwscripts` file; return what it wrote. A
    layer with no warning text, or that heads no set outside the bundle's,
    is a ValueError: no other one's player installs a set by hand."""
    name = context(layout, layer)
    if name is None:
        raise ValueError(f'layer {layer} holds no warning text')
    if layout.head(layer) != layout.layer(layer).id or layer == layout.root_id \
            or layout.layer(layer).overlay is None:
        raise ValueError(f'layer {layer} holds {name} but heads no set outside the bundle\'s')
    home = script_dir(name)
    files = {f'{home}/{script}': (SCRIPTS / script).read_text(encoding='utf-8').replace(
        CONTEXT_MARK, name) for script in (MENU, GUARD)}
    files[f'{home}/{PINS}'] = pins_text(layout, layer)
    files[omwscripts(layout, layer)] = f'MENU: {home}/{MENU}\n'
    written: list[Path] = []
    for path, text in files.items():
        target = folder / path
        if target.exists():
            raise ValueError(f'{path} is shipped by layer {layer} and another file')
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding='utf-8')
        written.append(target)
    return written


def rewrite(layout: Tree, layer: str, folder: Path) -> list[Path]:
    """`write` into `folder` after removing what it held: for a folder that
    outlives one write, such as `just play`'s (tools/build/playtest.py)."""
    if folder.exists():
        shutil.rmtree(folder)
    return write(layout, layer, folder)
