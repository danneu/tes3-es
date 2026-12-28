"""Every character the default font draws is in the shipped font.

The release sets Fonts_Font_0 to the layer's own TrueType font (TOOL-0374).
MyGUI draws a character only when the font's cmap maps it and the
.omwfont's Codes ranges list it; anything else shows as the SubstituteCode
glyph or nothing. This check reads the text the default font shows and
reports every character outside both sets, with the record that holds it:

- every string of the layer's plugin and ini JSON, except translator notes
  (keys starting with "_", which `just build` strips). Book text after
  `<FONT FACE="Daedric">` and up to the next `<FONT` tag is skipped: OpenMW
  draws that face with the scroll font, Fonts_Font_2
  (references/openmw components/fontloader/fontloader.cpp#FontLoader::getFontForFace).
  Other strings that never reach the screen (ids, script source) are read
  too; that only makes the check stricter.
- the Spanish cell names of the layer's cell-names table, located as
  `Cell:<name>` (tools/tree/cell_table.py#texts): the game shows them from
  the `.cel` files once the Cell records go back to English.
- every non-comment line of the layer's l10n files.

A plugin or ini file whose raw bytes show that none of its strings can
hold such a character is not walked (`Drawable`); only a file that may
hold one is read string by string, to name the record.

The cmap comes from the layer's `font-coverage` table, which
`tools/build/font.py` writes with the .ttf's sha256, so the check needs
neither fontTools nor references/. A .ttf that no longer matches that hash
is a problem: the table is stale. The Codes are read from the shipped
.omwfont itself. Space, tab, carriage return and line feed are exempt:
MyGUI lays them out itself, and Codes start at 33.

Usage: python3 -m tools.checks.glyphs [--layer ID]
Prints `glyphs: <where> U+XXXX <char>` per problem (first record per
character and file), then `glyphs: N problems`.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import sys
import xml.etree.ElementTree as ET
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

from tools.layout import Tree, tree
from tools.tree import cell_table, markers, shared

EXEMPT: frozenset[str] = frozenset(' \t\r\n')
FONT_TAG = re.compile(r'<font\b[^>]*>', re.IGNORECASE)
DAEDRIC = re.compile(r'\bface\s*=\s*"?daedric\b', re.IGNORECASE)
FONT_LINE = re.compile(r'^# font: (\S+) sha256 ([0-9a-f]{64})$')
RUN = re.compile(r'^([0-9A-F]{4,6})(?:-([0-9A-F]{4,6}))?$')


def default_face(text: str) -> str:
    """The text with every Daedric-face span removed."""
    out: list[str] = []
    daedric = False
    at = 0
    for tag in FONT_TAG.finditer(text):
        if not daedric:
            out.append(text[at:tag.start()])
        out.append(tag.group(0))
        daedric = bool(DAEDRIC.search(tag.group(0)))
        at = tag.end()
    if not daedric:
        out.append(text[at:])
    return ''.join(out)


def strings(value: Any) -> Iterator[str]:
    """Every string inside a JSON value, skipping keys that start with "_"."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, list):
        for item in value:
            yield from strings(item)
    elif isinstance(value, dict):
        for key, item in value.items():
            if not str(key).startswith('_'):
                yield from strings(item)


def record_name(record: Any, where: str) -> str:
    """`where` (the file, relative to the root) and the record's type and id."""
    if isinstance(record, dict):
        return f"{where} {record.get('type', '?')} {record.get('id', '?')}"
    return where


# A JSON escape whose character the file's raw text need not hold:
# \uXXXX, \b and \f, after an even run of backslashes (each pair is one
# escaped backslash). Every other escape stands for a character the raw
# text holds itself (" \ /) or for exempt whitespace (\n \r \t).
# `ESCAPE_LEAD` is its cheap superset, searched first.
HIDDEN_ESCAPE = re.compile(rb'(?<!\\)(?:\\\\)*\\[bfu]')
ESCAPE_LEAD = re.compile(rb'\\[bfu]')


class Drawable:
    """Whether a JSON file's raw bytes show that no string in it holds a
    character outside the font. The raw text's characters are a superset
    of every string's (keys, notes and Daedric spans only add to them),
    once no escape hides a character, so only a file this rejects needs
    the walk that names the record. Deleting the allowed ASCII bytes
    leaves whole UTF-8 sequences, since no byte of a multibyte one is
    ASCII; what is left is short."""

    def __init__(self, covered: set[int]) -> None:
        self.allowed = covered | {ord(char) for char in EXEMPT}
        self.ascii = bytes(point for point in sorted(self.allowed) if point < 128)

    def __call__(self, raw: bytes) -> bool:
        if ESCAPE_LEAD.search(raw) and HIDDEN_ESCAPE.search(raw):
            return False
        rest = raw.translate(None, self.ascii)
        return not rest or set(map(ord, rest.decode('utf-8'))) <= self.allowed


def record_shown(record: object) -> object:
    """A plugin record as the game draws it: a dialogue line's text by
    `markers.shown_as`, so the marks of an explicit link `@form#`, and the
    DEL bytes a form may end in, count only where they are drawn (a Voice
    subtitle, a quest name)."""
    if isinstance(record, dict) and record.get('type') == 'DialogueInfo' \
            and isinstance(record.get('text'), str):
        kind = (record.get('data') or {}).get('dialogue_type')
        return dict(record, text=markers.shown_as(record['text'], kind,
                                                  record.get('quest_state')))
    return record


def texts(layer: str, drawable: Callable[[bytes], bool] | None = None
          ) -> Iterator[tuple[str, str]]:
    """(where, text) for everything the default font may draw. A plugin or
    ini file whose raw bytes pass `drawable` (`Drawable`) is skipped: none
    of its texts could be a problem."""
    layout = tree()
    root = layout.root
    if layout.layer(layer).mod is not None:
        # A mod layer's own Spanish (tools/mods/store.py, plan I5); what it
        # takes from core is core's text, checked there.
        from tools.mods import store
        found = store.read(layout, layer)
        shown = store.Shown(layout, layer, found)  # as core's lines read (`record_shown`)
        for own in store.own_texts(layout, layer, found):
            yield f'{own.location} {own.field}', default_face(shown(own))
        # Its own Spanish cell names, which its `.cel` shows (TOOL-0635).
        for where, text in cell_table.texts(layer):
            yield where, default_face(text)
        yield from l10n_texts(layout, layer)
        return
    files: list[Path] = []
    for directory in layout.plugin_dirs(layer):
        files += sorted(directory.rglob('*.json'))
    if layout.has(layer, 'ini-source'):
        files.append(layout.path(layer, 'ini-source'))
    for path in files:
        if drawable is not None and drawable(path.read_bytes()):
            continue
        data = shared.parsed(path)  # the loader's parse in a forked check
        where = path.relative_to(root).as_posix()
        for record in data if isinstance(data, list) else [data]:
            name = record_name(record, where)
            for text in strings(record_shown(record)):
                yield name, default_face(text)
    # The Spanish cell names, which the game shows from the layer's `.cel`
    # once the Cell records go back to English (tools/tree/cell_table.py,
    # plan/261112-1915/D2).
    for where, text in cell_table.texts(layer):
        yield where, default_face(text)
    yield from l10n_texts(layout, layer)


def l10n_texts(layout: Tree, layer: str) -> Iterator[tuple[str, str]]:
    """(where, line) of the layer's Lua catalogs, less their comments."""
    if not layout.has(layer, 'l10n'):
        return
    for path in sorted(p for p in layout.path(layer, 'l10n').rglob('*') if p.is_file()):
        for number, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
            if not line.lstrip().startswith('#'):
                yield f'{path.relative_to(layout.root).as_posix()}:{number}', line


def read_coverage(table: Path, font_dir: Path) -> tuple[set[int], list[str]]:
    """The cmap's code points, and problems when the .ttf no longer matches."""
    points: set[int] = set()
    problems: list[str] = []
    named = False
    for line in table.read_text(encoding='utf-8').splitlines():
        if found := FONT_LINE.match(line):
            named = True
            ttf = font_dir / found.group(1)
            if not ttf.is_file():
                problems.append(f'glyphs: {found.group(1)} is missing')
            elif hashlib.sha256(ttf.read_bytes()).hexdigest() != found.group(2):
                problems.append(f'glyphs: {table.name} is stale for {found.group(1)}; '
                                'run `nix develop -c python3 -m tools.build.font`')
            continue
        if not line or line.startswith('#'):
            continue
        run = RUN.match(line)
        if run is None:
            raise ValueError(f'{table}: bad row {line!r}')
        low = int(run.group(1), 16)
        points.update(range(low, int(run.group(2) or run.group(1), 16) + 1))
    if not named:
        raise ValueError(f'{table}: no "# font:" line')
    return points, problems


def read_codes(omwfont: Path) -> set[int]:
    """The code points the .omwfont's Codes ranges list."""
    points: set[int] = set()
    for code in ET.parse(omwfont).getroot().iter('Code'):
        bounds = [int(x) for x in code.attrib['range'].split()]
        points.update(range(bounds[0], bounds[-1] + 1))
    return points


def check(layer: str) -> list[str]:
    layout = tree()
    # The font of the nearest layer that ships one: a mod layer draws with
    # its parent's.
    home = next((item.id for item in reversed(layout.ancestry(layer))
                 if layout.has(item.id, 'font')), layer)
    omwfont = layout.path(home, 'font')
    cmap, problems = read_coverage(layout.path(home, 'font-coverage'), omwfont.parent)
    covered = cmap & read_codes(omwfont)
    seen: set[tuple[str, str]] = set()
    for where, text in texts(layer, Drawable(covered)):
        source = where.split(' ', 1)[0].split(':', 1)[0]
        for char in set(text) - EXEMPT:
            if ord(char) in covered or (source, char) in seen:
                continue
            seen.add((source, char))
            problems.append(f'glyphs: {where} U+{ord(char):04X} {char!r}')
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--layer', default='', help='the layer (default: the root layer)')
    args = parser.parse_args(argv)
    problems = check(tree().layer(args.layer).id)
    for line in sorted(problems):
        print(line)
    print(f'glyphs: {len(problems)} problems')
    return 0


if __name__ == '__main__':
    sys.exit(main())
