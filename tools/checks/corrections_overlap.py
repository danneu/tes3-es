"""The corrections plugin against the mod layers' plugins (DEC-0530).

The build leaves out each record a mod layer defines unless the
duplicates table lists it (tools/build/corrections.py#select). This check
proves what the build wrote, from the plugin's JSON and each mod layer's
generated plugin, so a build that chose wrong cannot ship. It reports, one
line each:

  shared   a record the plugin carries that a mod layer defines too
           (tools/build/corrections.py#line_keys: DEC-0045's identity, a
           split line's twin counting as its male line) and the duplicates
           table does not list for that layer;
  stale    a duplicates row whose layer's plugin does not define the record;
  unused   a duplicates row on a record the plugin does not carry: no log
           row is on it, or another mod layer defines it unlisted;
  dial     a DIAL the plugin carries that a mod layer's plugin defines
           otherwise (`dial_fields`);
  read     the plugin's JSON or the duplicates table cannot be read.
Summary: `corrections-overlap: N problems, R records, S shared, D dials`:
R the records the plugin carries, S those a mod layer defines too, D its
DIALs a mod layer defines too. Exit 1 on any problem.

It runs after the corrections build (tools/checks/runner.py#after_of),
which runs after the mod builds, so it reads the plugins this run wrote.

Usage: python3 -m tools.checks.corrections_overlap [--layer <id>]
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
import sys
from typing import Any

from tools.build import corrections as gen
from tools.layout import tree
from tools.tree.split import strip_private

Record = dict[str, Any]


@dataclass(frozen=True)
class Found:
    kind: str
    where: str
    detail: str

    def line(self) -> str:
        return f'corrections-overlap: {self.kind} {self.where} -- {self.detail}'


@dataclass
class Overlap:
    problems: list[Found]
    records: int  # the records the plugin carries, a twin counted with its male line
    shared: int  # of those, the ones a mod layer defines too
    dials: int  # the plugin's DIALs a mod layer defines too


def dial_fields(rec: Record) -> Record:
    """What of a DIAL reaches the game. tes3conv writes a Dialogue as its
    type, id, flags and dialogue_type: a round trip of the built pfp-es
    plugin drops the editor notes and the `text` some DIALs carry, so
    they are left out; any other field counts, so a field tes3conv starts
    writing shows as a difference. The id is compared exactly, though the
    engine keeps the first loader's spelling (OpenMW f4bec41,
    apps/openmw/mwworld/store.cpp#Store<ESM::Dialogue>::load)."""
    return {k: v for k, v in strip_private(rec).items() if k != 'text'}


def where(key: gen.Key) -> str:
    kind, topic, iid = key
    return f'{kind} {iid}' + (f' in {topic}' if kind == gen.DIALOGUE else '')


def carried(plugin: list[Record]) -> list[gen.Key]:
    """The plugin's records by key, each split line's twin left to its male
    line, which `line_keys` makes cover it. A twin is the `<id>F` right
    after its male line in one topic, as tools/build/corrections.py#Plan
    writes it: not `align.is_split_male`, whose last-filter test a row
    adding a filter after `PcSex` would fail on the copy."""
    out: list[gen.Key] = []
    previous: gen.Key | None = None
    for key, _rec in gen.keyed(plugin):
        if previous is not None and gen.line_keys(previous)[1:] == [key]:
            previous = None
            continue
        out.append(key)
        previous = key
    return out


def overlap(plugin: list[Record], mods: gen.ModPlugins,
            duplicates: list[gen.Duplicate]) -> Overlap:
    """The problems of the plugin's records against the mods' plugins and
    the duplicates table."""
    defined = gen.defined_by(mods)
    listed = gen.listed_layers(duplicates)
    keys = carried(plugin)
    problems: list[Found] = []
    shared = 0
    for key in keys:
        layers = sorted({name for k in gen.line_keys(key) for name in defined.get(k, [])})
        shared += bool(layers)
        problems += [Found('shared', where(key), f'{name} defines it too, and '
                           'corrections-duplicates.tsv does not list it for that layer')
                     for name in layers if name not in listed.get(key, set())]
    ships = set(keys)
    for row in duplicates:
        layers = {name for k in gen.line_keys(row.key) for name in defined.get(k, [])}
        at = f'line {row.line} ({where(row.key)})'
        if row.layer not in layers:
            problems.append(Found('stale', at, f'{row.layer} does not define it'))
        elif row.key not in ships:
            unlisted = sorted(layers - listed.get(row.key, set()))
            problems.append(Found('unused', at, 'the plugin does not carry it' + (
                f': {", ".join(unlisted)} defines it too, unlisted' if unlisted
                else ', so no shipped log row is on it')))
    dials = 0
    # A plugin may define one DIAL twice (pfp-es's "Ascenso"): each counts.
    theirs: dict[str, list[tuple[str, Record]]] = {}
    for name, records in mods:
        for rec in records:
            if rec.get('type') == 'Dialogue':
                theirs.setdefault(str(rec.get('id')).lower(), []).append((name, rec))
    for rec in plugin:
        if rec.get('type') != 'Dialogue':
            continue
        ours = dial_fields(rec)
        matches = theirs.get(str(rec.get('id')).lower(), [])
        dials += bool(matches)
        for name, other in matches:
            fields = dial_fields(other)
            differ = sorted(k for k in ours.keys() | fields.keys() if ours.get(k) != fields.get(k))
            if differ:
                problems.append(Found('dial', f'Dialogue {rec.get("id")}', f'{name} defines it '
                                      f'with another {", ".join(differ)}: '
                                      f'{json.dumps(fields, ensure_ascii=False)}'))
    return Overlap(problems, len(keys), shared, dials)


def run(layer: str | None) -> Overlap:
    layout = tree()
    if layout.corrections_plugin(layer) is None:
        return Overlap([], 0, 0, 0)
    path = gen.plugin_json(layer)
    if not path.is_file():
        return Overlap([Found('read', str(path.relative_to(layout.root)),
                              'missing: the corrections build writes it')], 0, 0, 0)
    try:
        duplicates = gen.duplicate_rows(layout.place(layer, 'corrections-duplicates'))
        mods = gen.mod_plugins(layer)
    except gen.CorrectionsError as error:
        return Overlap([Found('read', 'corrections', str(error))], 0, 0, 0)
    return overlap(json.loads(path.read_text(encoding='utf-8')), mods, duplicates)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--layer', default='', help='the layer (default: the root layer)')
    args = parser.parse_args(argv)
    result = run(tree().layer(args.layer).id)
    for problem in result.problems:
        print(problem.line())
    print(f'corrections-overlap: {len(result.problems)} problems, {result.records} records, '
          f'{result.shared} shared, {result.dials} dials')
    return 1 if result.problems else 0


if __name__ == '__main__':
    sys.exit(main())
