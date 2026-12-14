"""Every player-visible text the working tree changes against a git ref.

Usage: python3 -m tools.edit.changed [<ref>]     (`just changed [ref]`)

Reads each file of a part whose text the player sees that differs from
`ref` (default HEAD), staged or not, untracked files included, and prints
each text that changed: where it is, the old text and the new. Each part of
tools/layout.py#PARTS says whether the player sees it (`Shown`, in a form
`FORMS` reads) or why not (`Unlisted`), so a new part cannot be missed.

The records (a translation layer's plugins, a mod layer's store,
tools/mods/store.py, and the ini source, tools/build/ini_text.py) show a
record's text fields (tools/tree/align.py#texts), a Topic's id, the
literals of a script (tools/tree/literals.py#script_literals) and a store's
own literals. A cell's shown name is its layer's cell-names row, not its
Cell record (plan/261112-1915/D8), and a mod layer's object names are its
names rows, not its store. An l10n file shows each key's value; a table,
each row that is no comment; a script or player note, each line. A file of
these it cannot read stops the run rather than drop its texts from the
list.

Texts are compared per plugin directory (a mod layer's store is one), so a
record that only moves between the files of one plugin is no change. An
INFO is keyed by its topic and id, since an id can repeat across topics.

Output, one block per changed text, then a summary:
    <plugin> <Type> [<topic>] <id> <field>
      - <old text>        (absent for a new text)
      + <new text>        (absent for a removed one)
    changed: N texts in M records against <ref>
A table's name is `<layer>/<part> <Type> <English> name`, an l10n key's
`<layer>/l10n <file> <key>`, and a row's or line's `<layer>/<part> [<file>]
line <n>`, n counting in the new file, or the old for a removed line; a
file of these counts as one record. A long text shows only the words
around its changes. Exit 0, or 2 when git cannot read the ref, a file is
`Unreadable` or a shown part has no reader (`unread`).
"""
from __future__ import annotations

import argparse
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass
import difflib
import json
from pathlib import Path
import subprocess
import sys
from typing import Any

from tools.layout import CELLS, LINES, NAMES, PARTS, RECORDS, ROWS, YAML, Shown, Tree, tree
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


def shown(form: str) -> list[str]:
    """The parts whose text the player sees in this form, in PARTS order."""
    return [name for name, part in PARTS.items()
            if isinstance(part.shown, Shown) and part.shown.form == form]


def homes(layout: Tree) -> list[tuple[str, str]]:
    """(directory relative to the root, label) of each place that holds
    records (`RECORDS`): a translation layer's plugin as
    `<layer>/<plugin>`, a mod layer's store as `<layer>`, any other part as
    `<layer>/<part>`, such as the ini source as `<layer>/ini`."""
    out: list[tuple[str, str]] = []
    for layer in layout.ordered():
        found: list[tuple[Path, str]] = []
        for part in shown(RECORDS):
            if part != 'plugins':
                found.append((layout.place(layer.id, part), f'{layer.id}/{part}'))
            elif layer.mod is not None:
                found.append((layout.place(layer.id, part), layer.id))
            else:
                found += [(d, f'{layer.id}/{d.name}') for d in layout.plugin_dirs(layer.id)]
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


def changed_files(root: Path, ref: str, spec: list[str]) -> list[str]:
    """The files under these paths that differ from `ref`, deleted and
    untracked ones included. A renamed file is both its paths: git names
    only the new one unless told not to pair them."""
    tracked = git(root, 'diff', '--name-only', '--no-renames', '-z', ref, '--', *spec)
    untracked = git(root, 'ls-files', '--others', '--exclude-standard', '-z', '--', *spec)
    return sorted({n for n in (tracked + untracked).decode('utf-8').split('\0') if n})


def changed_paths(root: Path, ref: str, places: list[tuple[str, str]]) -> list[str]:
    """The JSON files of these places (`homes`) that differ from `ref`."""
    return [n for n in changed_files(root, ref, [home for home, _label in places])
            if n.endswith('.json')]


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


class Unreadable(Exception):
    """A file of a layer's records or name tables that this tool cannot
    read. It stops the run: skipping the file would hide its texts."""


# A row of a table of shown names: the record type (a mod name's kind), the
# English name.
RowKey = tuple[str, str]
Reader = Callable[[bytes, str, str], dict[RowKey, str]]


def cell_rows(data: bytes, path: str, _layer: str) -> dict[RowKey, str]:
    """(Cell, English) -> Spanish of a cell-names table's bytes. A table with
    any problem is `Unreadable`, as the build refuses it
    (tools/tree/cell_table.py#read)."""
    rows, problems = cell_table.parse(data, Path(path).name)
    if problems:
        raise Unreadable(f'{path}: ' + '; '.join(problem.line() for problem in problems))
    return {('Cell', row.english): row.spanish for row in rows}


def name_rows(data: bytes, path: str, layer: str) -> dict[RowKey, str]:
    """(kind, English) -> Spanish of a mod layer's names table's bytes
    (tools/mods/names.py#parse). The module loads only for a table that
    changed: its imports cost more than the rest of a run."""
    from tools.mods import names
    try:
        table = names.parse(data.decode('utf-8'), Path(path), layer)
    except (UnicodeDecodeError, names.NamesError) as error:
        raise Unreadable(f'{path}: {error}') from error
    # The row the build takes for each name. A repeat or a row of no kind
    # is left out: it is a fault the gate names.
    return {key: row.spanish for key, row in table.by_key.items()}


def row_changes(label: str, old: dict[RowKey, str], new: dict[RowKey, str]) -> list[Change]:
    """Every name that differs between two versions of a table of shown
    names, keyed by its record type and English name."""
    return [Change(label, (key[0], '', key[1]), 'name', old.get(key), new.get(key))
            for key in sorted(old.keys() | new.keys()) if old.get(key) != new.get(key)]


def text_of(data: bytes, path: str) -> str:
    try:
        return data.decode('utf-8')
    except UnicodeDecodeError as error:
        raise Unreadable(f'{path}: not UTF-8 ({error.reason} at byte {error.start})') from error


def yaml_values(data: bytes, path: str) -> dict[str, str]:
    """Key -> value of an l10n YAML file, read as OpenMW reads it, every
    value a string (tools/checks/l10n_check.py#load_yaml). Anything but a
    mapping is `Unreadable`."""
    import yaml
    try:
        found = yaml.load(text_of(data, path), Loader=yaml.BaseLoader)
    except yaml.YAMLError as error:
        raise Unreadable(f'{path}: {error}') from error
    if found is None:
        return {}
    if not isinstance(found, dict):
        raise Unreadable(f'{path}: not a mapping of keys to texts')
    return {str(key): value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
            for key, value in found.items()}


def numbered(data: bytes, path: str, rows: bool) -> list[tuple[int, str]]:
    """(line number, line) of a file; with `rows`, a table's, without its
    blank and `#` comment lines."""
    return [(n, line) for n, line in enumerate(text_of(data, path).splitlines(), 1)
            if not rows or (line.strip() and not line.startswith('#'))]


def line_changes(label: str, inner: str, old: list[tuple[int, str]],
                 new: list[tuple[int, str]]) -> list[Change]:
    """Each line that differs between two versions of a file, a changed
    line paired with the one it replaced."""
    a, b = [line for _n, line in old], [line for _n, line in new]
    out: list[Change] = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == 'equal':
            continue
        for k in range(max(i2 - i1, j2 - j1)):
            before = old[i1 + k] if i1 + k < i2 else None
            after = new[j1 + k] if j1 + k < j2 else None
            number = (after or before or (0, ''))[0]
            out.append(Change(label, ('', '', inner), f'line {number}',
                              before[1] if before else None, after[1] if after else None))
    return out


# A form's reader of one changed file: (label, the file's path inside its
# part, '' for a file part, the path from the root, layer, bytes at the ref,
# bytes now; None where absent) -> its changes.
Differ = Callable[[str, str, str, str, bytes | None, bytes | None], list[Change]]


def table_differ(reader: Reader) -> Differ:
    def differ(label: str, _inner: str, path: str, layer: str, before: bytes | None,
               after: bytes | None) -> list[Change]:
        return row_changes(label, {} if before is None else reader(before, path, layer),
                           {} if after is None else reader(after, path, layer))
    return differ


def yaml_differ(label: str, inner: str, path: str, _layer: str, before: bytes | None,
                after: bytes | None) -> list[Change]:
    old = {} if before is None else yaml_values(before, path)
    new = {} if after is None else yaml_values(after, path)
    return [Change(label, ('', '', inner), key, old.get(key), new.get(key))
            for key in sorted(old.keys() | new.keys()) if old.get(key) != new.get(key)]


def lines_differ(rows: bool) -> Differ:
    def differ(label: str, inner: str, path: str, _layer: str, before: bytes | None,
               after: bytes | None) -> list[Change]:
        return line_changes(label, inner,
                            [] if before is None else numbered(before, path, rows),
                            [] if after is None else numbered(after, path, rows))
    return differ


# The reader of each form a part can be shown in (tools/layout.py#Shown);
# records are read apart, by `homes` and `texts_of`.
FORMS: dict[str, Differ] = {
    CELLS: table_differ(cell_rows),
    NAMES: table_differ(name_rows),
    YAML: yaml_differ,
    ROWS: lines_differ(rows=True),
    LINES: lines_differ(rows=False),
}


def sources(layout: Tree) -> list[tuple[str, str, str, str]]:
    """(label, path relative to the root, layer, form) of every shown part
    of every layer that is no records part (`homes`), the label
    `<layer>/<part>`. A part a layer lacks has no changed files."""
    return [(f'{layer.id}/{part}',
             layout.place(layer.id, part).relative_to(layout.root).as_posix(),
             layer.id, form)
            for layer in layout.ordered() for form in FORMS for part in shown(form)]


def unread() -> list[str]:
    """The shown parts in a form no reader here reads, whose changes would
    go unlisted: `main` refuses to run while there is one."""
    return [name for name, part in PARTS.items() if isinstance(part.shown, Shown)
            and part.shown.form != RECORDS and part.shown.form not in FORMS]


def current(root: Path, path: str) -> bytes | None:
    """A file's bytes in the working tree, None when it is absent; a file
    that exists but cannot be read is `Unreadable`."""
    if not (root / path).is_file():
        return None
    try:
        return (root / path).read_bytes()
    except OSError as error:
        raise Unreadable(f'{path}: {error.strerror or error}') from error


def table_changes(root: Path, ref: str, layout: Tree) -> list[Change]:
    """The texts each shown part that holds no records (`sources`) changes
    against `ref`, part by part in `sources` order, file by file. Only a
    file git finds changed is read."""
    found = sources(layout)
    names = changed_files(root, ref, [path for _label, path, _layer, _form in found])
    old = at_ref(root, ref, names)
    out: list[Change] = []
    for label, place, layer, form in found:
        for name in names:
            if name != place and not name.startswith(place + '/'):
                continue
            before, after = old.get(name), current(root, name)
            if before != after:
                out += FORMS[form](label, name[len(place) + 1:], name, layer, before, after)
    return out


def records(data: bytes, path: str) -> list[Record]:
    """The records of a plugin or store file; anything but a JSON list of
    records is `Unreadable`."""
    try:
        found = json.loads(data)
    except ValueError as error:
        raise Unreadable(f'{path}: {error}') from error
    if not isinstance(found, list) or not all(isinstance(rec, dict) for rec in found):
        raise Unreadable(f'{path}: not a list of records')
    return found


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('ref', nargs='?', default='HEAD', help='the git ref (default HEAD)')
    args = parser.parse_args(argv)
    missing = unread()
    if missing:
        print(f'changed: no reader for the form of {", ".join(missing)} '
              '(tools/layout.py#PARTS); add one to FORMS', file=sys.stderr)
        return 2
    layout = tree()
    places = homes(layout)
    try:
        git(ROOT, 'rev-parse', '--verify', '--quiet', f'{args.ref}^{{commit}}')
        paths = changed_paths(ROOT, args.ref, places)
        old_files = at_ref(ROOT, args.ref, paths)
        cells = table_changes(ROOT, args.ref, layout)
        old = texts_of(((p, records(data, f'{args.ref}:{p}')) for p, data in old_files.items()),
                       places)
        now = {p: current(ROOT, p) for p in paths}
        new = texts_of(((p, records(data, p)) for p, data in now.items() if data is not None),
                       places)
    except RuntimeError as error:
        print(f'changed: {error or "no such ref " + args.ref}', file=sys.stderr)
        return 2
    except Unreadable as error:
        print(f'changed: cannot read {error}; fix it, or its texts go unlisted',
              file=sys.stderr)
        return 2
    found = changes(old, new) + cells
    for change in found:
        print('\n'.join(change.lines()))
    records_touched = {(c.plugin, *c.record) for c in found}
    print(f'changed: {len(found)} texts in {len(records_touched)} records against {args.ref}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
