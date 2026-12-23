"""The one door to `danmw-inspect` (plan/261104-2045/D1) for the checks.

`danmw-inspect` prints what OpenMW's rules make of a load order of plugin
files: each script's and result's compile outcome (`script-compile`) and
each script's declared locals (`speaker-sex`). This module knows the
tool's name, how to start it, how it names a record and where a layer's
load order's files are; a check that runs it declares its load orders to
the cache (tools/checks/cache.py#declared), so its file reads, which no
trace sees, are keyed. What the tool writes to stderr on a clean exit, such
as the record merge's warnings, goes to the check's stderr log, and never
fails it (`run`, TOOL-0583). A plugin with a topic type danmw-inspect
refuses and OpenMW skips is handed over as a mended copy (`mended`).
"""
from __future__ import annotations

import json
import mmap
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
from typing import Any

from tools.layout import Tree

PROGRAM = 'danmw-inspect'
ASCII_LOWER = str.maketrans('ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz')


class InspectError(RuntimeError):
    """danmw-inspect could not read a load order (exit 2: a usage, file,
    master-list or record error), or printed one record twice."""


def ascii_fold(value: object) -> str:
    """A name as danmw-inspect compares it: case folded by ASCII alone."""
    return str(value or '').translate(ASCII_LOWER)


def masters(layout: Tree, layer: str, data: str) -> list[Path]:
    """The English masters the layer sees, as files under `data` (MW_DATA)."""
    if not data:
        raise InspectError('MW_DATA is not set; point it at the English "Data Files"')
    return [Path(data) / f'{name}.esm' for name in layout.masters(layer)]


def content(layout: Tree, layer: str) -> list[Path]:
    """A translation layer's built plugins along its ancestry, in load order."""
    return [layout.out(item.id) / name for item in layout.ancestry(layer)
            for name in layout.content(item.id)]


def mod_plugin(layout: Tree, layer: str) -> Path:
    """A mod layer's built plugin, the one it ships."""
    plugin = layout.layer(layer).overlay
    assert plugin is not None
    return layout.out(layer) / plugin


def english_mod(layout: Tree, layer: str) -> Path:
    """A mod layer's pinned English mod file, in place."""
    from tools.mods import source as mod_source
    plugin, _ = mod_source.pin_names(layout, layer)
    return layout.source(layer) / plugin


def mod_line(layout: Tree, layer: str) -> list[str]:
    """The mod layers of a layer's ancestry below its nearest translation
    layer (tools/layout.py#Tree.translation), the layer last when it is
    one: on a mod layer on a mod layer, each one's English mod and plugin
    load in this order (plan/261126-1044/D2)."""
    ids = [item.id for item in layout.ancestry(layer)]
    return ids[ids.index(layout.translation(layer)) + 1:]


def english_order(layout: Tree, layer: str, data: str) -> tuple[Path, ...]:
    """The English files a layer's records come from, in load order: its
    masters, then each English mod of its `mod_line`."""
    return (*masters(layout, layer, data),
            *(english_mod(layout, m) for m in mod_line(layout, layer)))


def spanish_order(layout: Tree, layer: str, data: str) -> tuple[Path, ...]:
    """A layer's shipped build as the engine loads it: the English masters,
    the translation layers' plugins and, for a mod layer, its plugin and
    its mod ancestors' on their English mods (`with_mods`)."""
    return with_mods(layout, layer, [], data)


def with_mods(layout: Tree, layer: str, mods: list[str], data: str) -> tuple[Path, ...]:
    """A layer's build with the mod layers `mods` on it, as the engine
    loads it: the English masters, each English mod of the layer's
    `mod_line` and of `mods`, the translation layers' plugins, then each
    of those mod layers' plugins. A mod layer's plugin loads on its
    English mod wherever that sits after its masters
    (plan/261111-1152/D2); right after them is where a player who installed
    it first has it."""
    base = layout.translation(layer)
    line = [*mod_line(layout, layer), *mods]
    return (*masters(layout, base, data), *(english_mod(layout, m) for m in line),
            *content(layout, base), *(mod_plugin(layout, m) for m in line))


def errata_run(layout: Tree, layer: str) -> bool:
    """Whether the layer's run builds and judges erratas
    (tools/layout.py#Tree.errata_set), so its checks judge the erratas'
    build (`with_erratas`): the root's, and the head's of a set outside the
    bundle's (plan/261126-1044/FU9), when the root keeps an errata log."""
    item = layout.layer(layer)
    return bool(layout.errata_plugin(layout.root_id)) and (
        item.id == layout.root_id or (item.mod is not None and layout.head(item.id) == item.id))


def with_erratas(layout: Tree, layer: str, data: str) -> tuple[Path, ...]:
    """The whole set as its notes load it (plan/261111-1730/D2, D3): the
    English masters, each English mod, the translation layer's plugins and
    its errata, then each mod layer of the errata set's plugin and its
    errata, in its install's order (tools/layout.py#Tree.shipped,
    tools/layout.py#Tree.errata_set): a translation layer's set below it, or
    a set head's set on its translation layer (plan/261126-1044/FU9)."""
    base = layout.translation(layer)
    mods = [m.id for m in layout.errata_set(layer)]
    return (*masters(layout, base, data), *(english_mod(layout, m) for m in mods),
            *(layout.out(item) / name for item in [base, *mods]
              for name in layout.shipped(item)))


RECORD = struct.Struct('<4sIII')  # a record's tag, body size, unused, flags
FIELD = struct.Struct('<4sI')    # a subrecord's tag and body size


def mended_dialogue(body: bytes) -> bytes:
    """A DIAL record's body without each DATA whose size is not 1."""
    out: list[bytes] = []
    at = 0
    while at < len(body):
        tag, size = FIELD.unpack_from(body, at)
        end = at + FIELD.size + size
        if end > len(body):
            raise ValueError('a subrecord runs past its record')
        if tag != b'DATA' or size == 1:
            out.append(body[at:end])
        at = end
    return b''.join(out)


def mended(data: bytes | mmap.mmap) -> bytes | None:
    """The plugin file `data` without the DIAL DATA subrecords
    `mended_dialogue` drops, every other byte as it is, or None when it
    has none, or when it is not whole: danmw-inspect says what is wrong.

    OpenMW skips a topic type that is not one byte long
    (references/openmw, components/esm3/loaddial.cpp#Dialogue::loadData),
    and Morrowind Rebirth deletes a topic with four; danmw-inspect refuses
    the whole file. Delete this, `mended_dialogue` and `handed` once the
    danmw that flake.nix pins reads such a file."""
    parts: list[bytes] = []
    kept = at = 0
    try:
        while at < len(data):
            tag, size, unused, flags = RECORD.unpack_from(data, at)
            start, end = at + RECORD.size, at + RECORD.size + size
            if end > len(data):
                return None
            if tag == b'DIAL':
                body = data[start:end]
                fixed = mended_dialogue(body)
                if fixed != body:
                    parts += [data[kept:at], RECORD.pack(tag, len(fixed), unused, flags), fixed]
                    kept = end
            at = end
    except (struct.error, ValueError):
        return None
    return b''.join([*parts, data[kept:]]) if parts else None


def handed(order: tuple[Path, ...], folder: Path) -> list[Path]:
    """The files danmw-inspect gets for `order`: each one itself, or its
    `mended` copy in `folder` under its own name, which a later file's
    master list names. The check cache keys the originals: each check's
    `load_orders` names those (tools/checks/cache.py#declared)."""
    out: list[Path] = []
    for path in order:
        fixed = None
        # danmw-inspect names a file that is missing or empty.
        if path.is_file() and path.stat().st_size:
            with path.open('rb') as stream, \
                    mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as data:
                fixed = mended(data)
        if fixed is not None:
            path = folder / path.name
            path.write_bytes(fixed)
        out.append(path)
    return out


def run(command: str, order: tuple[Path, ...]) -> list[dict[str, Any]]:
    """What `danmw-inspect <command>` prints over the load order, its files
    as `handed` gives them, one object a line. On a clean exit its stderr, the record merge's warnings,
    is copied to ours under a line naming the run (`relay`)."""
    with tempfile.TemporaryDirectory(prefix='inspect-') as folder:
        done = subprocess.run([PROGRAM, command, *map(str, handed(order, Path(folder)))],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                              encoding='utf-8')
    if done.returncode != 0:
        raise InspectError(f'{PROGRAM} exited {done.returncode}: {done.stderr.strip()}')
    relay(command, order, done.stderr)
    return [json.loads(line) for line in done.stdout.splitlines()]


def relay(command: str, order: tuple[Path, ...], stderr: str) -> None:
    """Show what danmw-inspect wrote to stderr in the check's stderr log.
    A check runs many load orders, so a heading names the command and the
    order's last file. Each line is indented, so it never starts a line,
    where every summary pattern of tools/checks/runner.py#metrics is
    anchored, and so it counts nothing."""
    lines = [line for line in stderr.splitlines() if line.strip()]
    if not lines:
        return
    last = order[-1].name if order else 'no file'
    print(f'{PROGRAM} {command} over {len(order)} files ending in {last}:', file=sys.stderr)
    for line in lines:
        print(f'  {line}', file=sys.stderr)


def locals_of(order: tuple[Path, ...]) -> dict[str, set[str]]:
    """Each script's declared locals over the load order, as the engine
    binds them (`danmw-inspect locals`), by script id; ids and names folded
    by ASCII, as the engine compares them."""
    out: dict[str, set[str]] = {}
    for item in run('locals', order):
        key = ascii_fold(item['id'])
        if key in out:
            raise InspectError(f'{PROGRAM} printed the script {item["id"]} twice')
        out[key] = {ascii_fold(local['name']) for local in item['locals']}
    return out
