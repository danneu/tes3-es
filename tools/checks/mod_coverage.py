"""The `mod-coverage` check: a mod layer's text table and plugin are complete.

Plan D7, I1, I3. Over the pinned source, the text table and the built
plugin's JSON (tools/mods/generate.py#built_json):

  rows     no row names a string the source lacks (tools/mods/table.py);
  texts    every visible string resolves, through its row or implicitly to
           the parent partner's Spanish, either only while the partner's
           English equals the source's, and every map lookup the generator
           makes succeeds (tools/mods/generate.py#Texts);
  records  the plugin holds one record per source record, by mapped key,
           and nothing else: no DELETED record and no English id of a topic
           the parent erases;
  current  the plugin and the refusal report are exactly what the
           generator makes now, so each visible string it holds is the
           Spanish it resolves to.

A draft layer's build refuses records instead of failing: each refusal is
one problem here, and the record is not expected in the plugin (plan I1 of
docs/plans/20261023-pfp-replacement-layer.md).

Prints one line per problem, then `mod-coverage: N problems, R rows`.

Usage: python3 -m tools.checks.mod_coverage --layer ID
"""
from __future__ import annotations

import argparse
from collections import Counter
import sys
from typing import Any

from tools.layout import Tree, tree
from tools.mods import generate, merge, source as mod_source, table
from tools.mods.renames import MapError, Maps

Record = dict[str, Any]


def row_problems(strings: list[table.String], rows: list[table.Row]) -> list[str]:
    """The rows with no string. A string with no row is the generator's to
    resolve (`problems`); the table refuses a repeated row."""
    wanted = {s.key for s in strings}
    return [f'line {row.line} names a string the source lacks: {row.record} {row.field} '
            f'(english {row.english})' for row in rows if row.key not in wanted]


def record_problems(maps: Maps, source: list[Record], built: list[Record],
                    refused: frozenset[str] = frozenset()) -> list[str]:
    """The source records the plugin lacks by mapped key, the records it
    holds that no source record maps to, and the stubs it must not hold.
    A refused record (by pin key) is not expected; a refusal of the header
    is one of its fields, and the header is always expected."""
    out: list[str] = []
    expected: Counter[generate.Key] = Counter()
    for rec, dial in generate.with_dialogue(source):
        key = mod_source.record_key(rec, str((dial or {}).get('id', '')))
        if key != 'Header' and key in refused:
            continue
        try:
            expected[generate.mapped_key(maps, rec, dial)] += 1
        except MapError as error:
            out.append(f'{mod_source.record_key(rec, str((dial or {}).get("id", "")))}: {error}')
    held: Counter[generate.Key] = Counter()
    for rec, dial in generate.with_dialogue(built):
        key = generate.emitted_key(rec, dial)
        held[key] += 1
        if merge.deleted(rec):
            out.append(f'the plugin holds a DELETED record {generate.show_key(key)}')
        if rec.get('type') == 'Dialogue' and merge.fold(rec.get('id')) in maps.erased_topics:
            out.append(f'the plugin writes the topic {rec.get("id")!r}, which the parent erases')
    out += [f'the plugin lacks {generate.show_key(k)}' for k in expected - held]
    out += [f'the plugin holds {generate.show_key(k)}, which no source record maps to'
            for k in held - expected]
    return out


def current_problems(made: list[Record], built: list[Record]) -> list[str]:
    """Where the built plugin differs from what the generator makes now."""
    if len(made) != len(built):
        return [f'the plugin holds {len(built)} records, the generator makes {len(made)}; '
                'run the build']
    return [f'record {n} ({rec.get("type")} {rec.get("id", "")}) differs from what the '
            'generator makes; run the build'
            for n, (rec, now) in enumerate(zip(built, made)) if rec != now]


def problems(layout: Tree, layer: str) -> tuple[list[str], int]:
    source = mod_source.load(layout, layer)
    rows = table.layer_rows(layout, layer)
    out = row_problems(table.strings(source.records), rows)
    maps = Maps(layout, layer)
    try:
        made: generate.Generated | None = generate.Generator(layout, layer, maps, source,
                                                             rows).run()
    except generate.GenerateError as error:
        out += str(error).splitlines()
        made = None
    except MapError as error:
        out.append(str(error))
        made = None
    refused = frozenset(item.record for item in made.refused) if made is not None else frozenset()
    if made is not None:
        out += [f'refused {item.record}: {item.reason}' for item in made.refused]
    try:
        built = generate.read_built(layout, layer)
        report = generate.read_refused(layout, layer)
    except generate.GenerateError as error:
        return out + [str(error)], len(rows)
    out += record_problems(maps, source.records, built, refused)
    if made is not None:
        out += current_problems(made.records, built)
        if report != {item.record: generate.one_line(item.reason) for item in made.refused}:
            out.append('the refusal report differs from what the generator refuses; '
                       'run the build')
    return out, len(rows)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--layer', required=True)
    args = parser.parse_args(argv)
    layout = tree()
    try:
        found, count = problems(layout, layout.layer(args.layer).id)
    except (mod_source.SourceError, table.TableError, MapError, OSError, ValueError) as error:
        found, count = [str(error)], 0
    for line in found:
        print(f'mod-coverage: {line}')
    print(f'mod-coverage: {len(found)} problems, {count} rows')
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main())
