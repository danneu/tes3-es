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

The script's logic is tracked in the head's `scripts` part: `MENU`, the
menu script, and the pure `guard.lua` it calls. `write` puts them in a
folder with what the pins decide: `PINS`, a Lua table of each member's
files and markers and the install's order, and the `.omwscripts` file that
registers `MENU`, named after the head's plugin (`omwscripts`). Both come
from the pins whenever a folder is written, so neither can drift from them.
The warning text is the head's own l10n context `CONTEXT`, in Spanish and
English (tools/mods/catalogs.py#own).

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
from tools.mods import source as mod_source

# The tracked scripts, by their path in the head's assets folder, which is
# their path in its player folder.
MENU = 'scripts/tes3es/tr/menu.lua'
GUARD = 'scripts/tes3es/tr/guard.lua'
# What `write` adds beside them.
PINS = 'scripts/tes3es/tr/pins.lua'
# The l10n context of the warning text.
CONTEXT = 'Tes3EsTR'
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
    """Whether the layer ships the warning: its assets hold `MENU`."""
    return layout.has(layer, 'assets') and (layout.place(layer, 'assets') / MENU).is_file()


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
    tracked scripts (tools/mods/release.py#copy_tracked), `PINS` and the
    `.omwscripts` file; return what it wrote. A layer that heads no set
    outside the bundle's is a ValueError: no other one's player installs a
    set by hand."""
    if layout.head(layer) != layout.layer(layer).id or layer == layout.root_id \
            or layout.layer(layer).overlay is None:
        raise ValueError(f'layer {layer} ships {MENU} but heads no set outside the bundle\'s')
    pins = pins_text(layout, layer)
    # Imported here: tools/mods/release.py imports this module.
    from tools.mods.release import copy_tracked
    written = copy_tracked(layout, layer, 'scripts', folder)
    if folder / MENU not in written or folder / GUARD not in written:
        raise ValueError(f'layer {layer}: {MENU} and {GUARD} must both be tracked')
    for name, text in ((PINS, pins), (omwscripts(layout, layer), f'MENU: {MENU}\n')):
        target = folder / name
        if target.exists():
            raise ValueError(f'{name} is shipped by layer {layer} and another file')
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
