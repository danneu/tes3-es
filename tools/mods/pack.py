"""Pack a mod layer's built records into its plugin file
(plan/261105-0615/D1, D4).

The records (tools/mods/generate.py#built_json) list each parent plugin in
their header's masters with size 0, so no reader of them can depend on the
parent's build (plan/261105-0615/I3). The pack packs them as the plugin
ships them, an overlay on the English mod under its own name, which the
build writes beside them (tools/mods/generate.py#shipped_json,
plan/261111-1152/D1). It is the one reader of a parent's size: it writes
each such master's size from the parent's built plugin, which the
Construction Set and the vanilla engine compare
(tools/build/master_sizes.py), and converts the result with tes3conv into
the layer's out folder, replaced whole. It runs no generation.

Beside the plugin it writes `<overlay stem>.cel` from the layer's own
cell-names table, or removes it when the layer has no rows
(tools/tree/cel_files.py#write, plan/261113-0007/D6, TOOL-0635). The table
is read before anything is written, so a table its reader refuses is a
pack error; the build's trace holds the read, so a table edit packs again.
Then `<overlay stem>.mrk`, the keywords of the topics the layer defines,
which link only by markup (tools/links/markup.py#write, DEC-0720), those
still without a row keyed by their English id; a `topics.tsv` edit packs
again the same way. Then `<overlay stem>.top`,
the layer's own phrase forms (tools/links/phrase_forms.py#write_own).

Last it writes what it packed beside the records (`packed_path`): the
digests of the records and the shipped records it read, each size it wrote
and the digest of the plugin it put in place. The plugin's record holds them
(tools/build/record.py#seal), so it can tell a pack of other records, or a
parent plugin or plugin file changed since, from this one.

Usage: python3 -m tools.mods.pack --layer ID
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
from typing import Any

from tools.layout import Tree, tree
from tools.links import markup, phrase_forms
from tools.mods import generate, source as mod_source
from tools.tree import cel_files, cell_table

Record = dict[str, Any]


class PackError(ValueError):
    """Records the pack cannot turn into a plugin file."""


def packed_path(layout: Tree, layer: str) -> Path:
    """What the last pack packed (module doc), beside the records."""
    return generate.built_json(layout, layer).with_suffix('.packed.json')


def parent_size(layout: Tree, parent: str, name: str) -> int:
    """The size of one of the parent's built plugins, for a header's
    master list; the parent must be built first."""
    path = layout.out(parent) / name
    if not path.is_file():
        raise PackError(f'{path.relative_to(layout.root)} is missing; run `just build` first')
    return path.stat().st_size


def fill(layout: Tree, layer: str, header: Record) -> dict[str, int]:
    """Write into `header` the size of each parent plugin its masters list
    with size 0, and return each one's path with the size written. A
    size-0 master no parent builds is refused."""
    owner = {name: item.id for item in layout.ancestry(layer)[:-1]
             for name in layout.content(item.id)}
    written: dict[str, int] = {}
    for master in header.get('masters') or []:
        if master[1] != 0:
            continue
        name = str(master[0])
        if name not in owner:
            raise PackError(f'master {name} has no size, and no parent of {layer} builds it')
        master[1] = parent_size(layout, owner[name], name)
        written[str(layout.out(owner[name]) / name)] = master[1]
    return written


def sha256(path: Path) -> str:
    with path.open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


def pack(layout: Tree, layer: str) -> Path:
    """Write the layer's plugin file from its built records and return it
    (module doc). A failure keeps the previous plugin file."""
    name = layout.layer(layer).id
    plugin = layout.layer(name).overlay
    if plugin is None:
        raise PackError(f'layer {name} is no mod layer')
    built = generate.built_json(layout, name)
    shipped = generate.shipped_json(layout, name)
    # The records first: the build writes the shipped records before them
    # (tools/mods/generate.py#publish), so these are theirs or newer, and
    # newer ones leave the plugin stale, its record naming the older
    # records (tools/build/record.py#check).
    try:
        data = built.read_bytes()
        form = shipped.read_bytes()
    except OSError as error:
        raise PackError(f'{Path(str(error.filename)).name} is missing; '
                        f'run `just build {name}`') from None
    records: list[Record] = json.loads(form)
    if not records or records[0].get('type') != 'Header':
        raise PackError(f'{shipped.relative_to(layout.root)} starts with no header')
    # Read before anything is written, so a table its reader refuses keeps
    # the previous plugin and `.cel` (module doc).
    try:
        rows = cell_table.rows_of(name, layout)
    except cell_table.Refused as refused:
        raise PackError('\n'.join(refused.lines)) from None
    sizes = fill(layout, name, records[0])
    target = layout.out(name) / plugin
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=built.parent) as scratch, \
            tempfile.TemporaryDirectory(dir=target.parent) as private:
        # tes3conv reads the file type from the name, so the engine form
        # keeps the records' file name, and the plugin the target's.
        engine = Path(scratch) / built.name
        engine.write_text(json.dumps(records, indent=2, ensure_ascii=False) + '\n',
                          encoding='utf-8')
        converted = Path(private) / target.name
        mod_source.tes3conv(engine, converted)
        # Hashed before it is published, so the digest is of these bytes,
        # whatever replaces the target after the rename.
        plugin_digest = sha256(converted)
        os.replace(converted, target)
    # A build before plan/261111-1152 wrote the plugin under the English
    # mod's name; left in the out folder, it would shadow the English mod
    # there (tools/build/playtest.py).
    (layout.out(name) / str(layout.layer(name).mod)).unlink(missing_ok=True)
    cel_files.write(rows, name, layout.out(name), layout)
    markup.write(name, layout.out(name), layout)
    phrase_forms.write_own(name, layout.out(name), layout)
    done ={'records': hashlib.sha256(data).hexdigest(),
            'shipped': hashlib.sha256(form).hexdigest(), 'sizes': sizes,
            'plugin': plugin_digest}
    packed = packed_path(layout, name)
    temporary = packed.with_name(packed.name + '.tmp')
    temporary.write_text(json.dumps(done, indent=1) + '\n', encoding='utf-8')
    os.replace(temporary, packed)
    return target


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--layer', required=True, help='the mod layer')
    args = parser.parse_args(argv)
    layout = tree()
    try:
        target = pack(layout, args.layer)
    except (mod_source.SourceError, ValueError) as error:  # PackError, bad JSON
        print(f'pack: {error}', file=sys.stderr)
        print('pack: nothing packed; the previous plugin is kept', file=sys.stderr)
        return 1
    print(f'pack: {target.relative_to(layout.root)}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
