"""The one door to `danmw-inspect` (plan/261104-2045/D1) for the checks.

`danmw-inspect` prints what OpenMW's rules make of a load order of plugin
files: each script's and result's compile outcome (`script-compile`) and
each script's declared locals (`speaker-sex`). This module knows the
tool's name, how to start it, how it names a record and where a layer's
load order's files are; a check that runs it declares its load orders to
the cache (tools/checks/cache.py#declared), so its file reads, which no
trace sees, are keyed.
"""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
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
    return layout.source(layer) / mod_source.pin_of(layout, layer).file


def spanish_order(layout: Tree, layer: str, data: str) -> tuple[Path, ...]:
    """A layer's shipped build as the engine loads it: the English masters,
    the translation layers' plugins and, for a mod layer, its plugin on
    its English mod (`with_mods`)."""
    item = layout.layer(layer)
    if item.mod is None:
        return (*masters(layout, item.id, data), *content(layout, item.id))
    assert item.parent is not None
    return with_mods(layout, item.parent, [item.id], data)


def with_mods(layout: Tree, layer: str, mods: list[str], data: str) -> tuple[Path, ...]:
    """A translation layer's build with the mod layers `mods` on it, as the
    engine loads it: the English masters, each English mod, the layer's
    plugins, then each mod layer's plugin. A mod layer's plugin loads on its
    English mod wherever that sits after its masters
    (plan/261111-1152/D2); right after them is where a player who installed
    it first has it."""
    return (*masters(layout, layer, data), *(english_mod(layout, m) for m in mods),
            *content(layout, layer), *(mod_plugin(layout, m) for m in mods))


def with_erratas(layout: Tree, layer: str, data: str) -> tuple[Path, ...]:
    """The whole set as its notes load it (plan/261111-1730/D2, D3): the
    English masters, each English mod, the layer's plugins and its errata,
    then each mod layer's plugin and its errata, in tree order
    (tools/layout.py#Tree.shipped)."""
    mods = [m.id for m in layout.mods()]
    return (*masters(layout, layer, data), *(english_mod(layout, m) for m in mods),
            *(layout.out(item) / name for item in [layout.layer(layer).id, *mods]
              for name in layout.shipped(item)))


def run(command: str, order: tuple[Path, ...]) -> list[dict[str, Any]]:
    """What `danmw-inspect <command>` prints over the load order, one
    object a line."""
    done = subprocess.run([PROGRAM, command, *map(str, order)], stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, text=True, encoding='utf-8')
    if done.returncode != 0:
        raise InspectError(f'{PROGRAM} exited {done.returncode}: {done.stderr.strip()}')
    return [json.loads(line) for line in done.stdout.splitlines()]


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
