"""Every player-visible text the working tree changes against a git ref.

Usage: python3 -m tools.edit.changed [<ref>]     (`just changed [ref]`)

Reads each JSON file under a layer's `plugins` part (a translation layer's
plugins, a mod layer's store, tools/mods/store.py) or its ini source
(tools/build/ini_text.py) that differs from `ref`
(default HEAD), staged or not, untracked files included, and prints each
text a player can see that changed: the record, the old text and the new.
A player sees a record's text fields (tools/tree/align.py#texts), a
Topic's id, the literals of a script
(tools/tree/literals.py#script_literals), a store's own literals, and a
cell's shown name, which each layer's cell-names table holds, not its Cell
record (`table_changes`, plan/261112-1915/D8).

Texts are compared per plugin directory (a mod layer's store is one), so a
record that only moves between the files of one plugin is no change. An
INFO is keyed by its topic and id, since an id can repeat across topics.

Output, one block per changed text, then a summary:
    <plugin> <Type> [<topic>] <id> <field>
      - <old text>        (absent for a new text)
      + <new text>        (absent for a removed one)
    changed: N texts in M records against <ref>
A long text shows only the words around its changes. Exit 0, or 2 when
git cannot read the ref.
"""
from __future__ import annotations

import argparse
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
import difflib
import json
from pathlib import Path
import subprocess
import sys
from typing import Any

from tools.layout import Tree, tree
from tools.repo import ROOT
from tools.tree import align, cell_table
from tools.tree.literals import script_literals

Record = dict[str, Any]
# plugin, type, topic, id (the last three case-folded), field
TextKey = tuple[str, str, str, str, str]
LONG = 240      # a text longer than this shows only the words around a change
AROUND = 6      # words of context on each side of a change
# The field of a record that holds a script, whose literals a player sees.
CODE = {'Script': 'text', 'DialogueInfo': 'script_text'}


def homes(layout: Tree) -> list[tuple[str, str]]:
    """(directory relative to the root, label) of each place that holds
    records: a translation layer's plugin as `<layer>/<plugin>`, a mod
    layer's store as `<layer>`, a layer's ini source as `<layer>/ini`."""
    out: list[tuple[str, str]] = []
    for layer in layout.ordered():
        found = ([(layout.place(layer.id, 'plugins'), layer.id)] if layer.mod is not None
                 else [(d, f'{layer.id}/{d.name}') for d in layout.plugin_dirs(layer.id)])
        found.append((layout.place(layer.id, 'ini'), f'{layer.id}/ini'))
        out += [(path.relative_to(layout.root).as_posix(), label) for path, label in found]
    return out


def plugin_of(path: str, places: list[tuple[str, str]]) -> str:
    """The label of the place a file belongs to (`homes`)."""
    for home, label in places:
        if path == home or path.startswith(home + '/'):
            return label
    raise ValueError(f'{path} is in no plugin directory')


def visible(records: Iterable[Record]) -> Iterator[tuple[str, str, str, str, str]]:
    """(type, topic, id, field, text) of each text a player sees, the type,
    topic and id as written. A DELETED record shows nothing."""
    topic = ''
    for rec in records:
        kind = str(rec.get('type'))
        if kind == 'Dialogue':
            topic = str(rec.get('id') or '')
        if align.deleted(rec):
            continue
        rid = str(rec.get('id') or rec.get('effect_id') or rec.get('skill_id') or '')
        here = topic if kind == 'DialogueInfo' else ''
        if kind == 'Dialogue' and rec.get('dialogue_type') == 'Topic':
            yield kind, '', rid, 'id', rid
        for field, text in align.texts(rec):
            yield kind, here, rid, field, text
        code = rec.get(CODE.get(kind, ''))
        found = script_literals(code) if isinstance(code, str) else []
        if found:
            yield kind, here, rid, f'{CODE[kind]} literals', ' | '.join(found)
        for field, pairs in (rec.get('literals') or {}).items():
            for english, spanish in (pairs or {}).items():
                yield kind, here, rid, f'{field} "{english}"', str(spanish)


def texts_of(files: Iterable[tuple[str, list[Record]]], places: list[tuple[str, str]]
             ) -> dict[TextKey, tuple[tuple[str, str, str], str]]:
    """Every visible text of these (path, records) files, keyed per plugin
    (`homes`); the value keeps the type, topic and id as written, and the
    text."""
    out: dict[TextKey, tuple[tuple[str, str, str], str]] = {}
    for path, records in files:
        plugin = plugin_of(path, places)
        for kind, topic, rid, field, text in visible(records):
            out[(plugin, kind, topic.lower(), rid.lower(), field)] = ((kind, topic, rid), text)
    return out


def shorten(old: str, new: str) -> tuple[str, str]:
    """The two texts, or for a long one only the words around each change."""
    if len(old) <= LONG and len(new) <= LONG:
        return old, new
    a, b = old.split(' '), new.split(' ')
    spans = [op for op in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes()
             if op[0] != 'equal']
    if not spans:
        return old, new
    i1, j1 = max(spans[0][1] - AROUND, 0), max(spans[0][3] - AROUND, 0)
    i2, j2 = spans[-1][2] + AROUND, spans[-1][4] + AROUND
    return (('... ' if i1 else '') + ' '.join(a[i1:i2]) + (' ...' if i2 < len(a) else ''),
            ('... ' if j1 else '') + ' '.join(b[j1:j2]) + (' ...' if j2 < len(b) else ''))


def flat(text: str) -> str:
    return text.replace('\r', '\\r').replace('\n', '\\n')


@dataclass(frozen=True)
class Change:
    """One visible text that differs: `old` is None for a new text, `new`
    for a removed one."""
    plugin: str
    record: tuple[str, str, str]   # type, topic, id as written
    field: str
    old: str | None
    new: str | None

    def lines(self) -> list[str]:
        head = ' '.join(p for p in (self.plugin, *self.record, self.field) if p)
        old, new = self.old, self.new
        if old is not None and new is not None:
            old, new = shorten(old, new)
        return [head] + [f'  {mark} {flat(text)}' for mark, text in (('-', old), ('+', new))
                         if text is not None]


def changes(old: dict[TextKey, tuple[tuple[str, str, str], str]],
            new: dict[TextKey, tuple[tuple[str, str, str], str]]) -> list[Change]:
    """Every text that differs between the two, in key order."""
    out: list[Change] = []
    for key in sorted(old.keys() | new.keys()):
        before, after = old.get(key), new.get(key)
        if before is not None and after is not None and before[1] == after[1]:
            continue
        record = after[0] if after is not None else old[key][0]
        out.append(Change(key[0], record, key[4], before[1] if before else None,
                          after[1] if after else None))
    return out


def git(root: Path, *args: str, data: bytes | None = None) -> bytes:
    found = subprocess.run(['git', *args], cwd=root, input=data, capture_output=True,
                           check=False)
    if found.returncode:
        raise RuntimeError(found.stderr.decode('utf-8', 'replace').strip())
    return found.stdout


def changed_paths(root: Path, ref: str, places: list[tuple[str, str]]) -> list[str]:
    """The JSON files of these places (`homes`) that differ from `ref`,
    deleted and untracked ones included."""
    spec = [home for home, _label in places]
    tracked = git(root, 'diff', '--name-only', '-z', ref, '--', *spec)
    untracked = git(root, 'ls-files', '--others', '--exclude-standard', '-z', '--', *spec)
    names = {n for n in (tracked + untracked).decode('utf-8').split('\0') if n}
    return sorted(n for n in names if n.endswith('.json'))


def at_ref(root: Path, ref: str, paths: list[str]) -> dict[str, bytes]:
    """Each path's content at `ref`, read through one `git cat-file`; a
    path absent there is left out."""
    if not paths:
        return {}
    raw = git(root, 'cat-file', '--batch', data=''.join(f'{ref}:{p}\n' for p in paths).encode())
    out: dict[str, bytes] = {}
    at = 0
    for path in paths:
        end = raw.index(b'\n', at)
        header = raw[at:end].split()
        at = end + 1
        if header[-1] == b'missing':
            continue
        size = int(header[2])
        out[path] = raw[at:at + size]
        at += size + 1
    return out


def table_rows(data: bytes | None, name: str) -> dict[str, str]:
    """English -> Spanish of a cell-names table's bytes, none for an absent
    one; a row its reader cannot read is left out, as the gate names it."""
    if data is None:
        return {}
    rows, _problems = cell_table.parse(data, name)
    return {row.english: row.spanish for row in rows}


def row_changes(label: str, old: dict[str, str], new: dict[str, str]) -> list[Change]:
    """Every cell whose shown name differs between two versions of a
    cell-names table, keyed by its English name."""
    return [Change(label, ('Cell', '', key), 'name', old.get(key), new.get(key))
            for key in sorted(old.keys() | new.keys()) if old.get(key) != new.get(key)]


def table_changes(root: Path, ref: str, layout: Tree) -> list[Change]:
    """The shown cell names each layer's cell-names table changes against
    `ref`: a cell's Spanish name lives there, not in its Cell record, which
    goes back to English at research/2 roadmap C1 (plan/261112-1915/D8)."""
    tables = {layer.id: layout.place(layer.id, cell_table.PART).relative_to(layout.root)
              .as_posix() for layer in layout.ordered()}
    old = at_ref(root, ref, list(tables.values()))
    out: list[Change] = []
    for layer, path in tables.items():
        before = old.get(path)
        after = (root / path).read_bytes() if (root / path).is_file() else None
        if before != after:
            name = Path(path).name
            out += row_changes(f'{layer}/{cell_table.PART}', table_rows(before, name),
                               table_rows(after, name))
    return out


def records(data: bytes) -> list[Record]:
    found = json.loads(data)
    return found if isinstance(found, list) else []


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('ref', nargs='?', default='HEAD', help='the git ref (default HEAD)')
    args = parser.parse_args(argv)
    layout = tree()
    places = homes(layout)
    try:
        git(ROOT, 'rev-parse', '--verify', '--quiet', f'{args.ref}^{{commit}}')
        paths = changed_paths(ROOT, args.ref, places)
        old_files = at_ref(ROOT, args.ref, paths)
        cells = table_changes(ROOT, args.ref, layout)
    except RuntimeError as error:
        print(f'changed: {error or "no such ref " + args.ref}', file=sys.stderr)
        return 2
    old = texts_of(((p, records(data)) for p, data in old_files.items()), places)
    new = texts_of(((p, records((ROOT / p).read_bytes())) for p in paths
                    if (ROOT / p).is_file()), places)
    found = changes(old, new) + cells
    for change in found:
        print('\n'.join(change.lines()))
    records_touched = {(c.plugin, *c.record) for c in found}
    print(f'changed: {len(found)} texts in {len(records_touched)} records against {args.ref}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
