"""Every layer keeps a well-formed list of where its plugin leaves its source.

A layer's `DEVIATIONS.md` (tools/layout.py, part `deviations`) lists where
the plugin it ships behaves or reads differently from its source (the
English mod for a mod layer, the vanilla masters for core) beyond the
translation itself: logic (filters, slots, scripts, deleted or added
records, order), text kept that does not follow the source's English, and
header fields. Each entry reads

    ## DEV-<TAG>-N. Title (YYYY-MM-DD)
    Source: what the source does.
    Ours: what the shipped plugin does instead.
    Records: the records, by id.
    Why: the DEC-/TOOL- entry that holds the reason, or the reason itself
    when no entry holds it.
    Cost: optional; what the player loses. Its presence marks a concession,
    an entry that gives up something the source or core has.

`<TAG>` is the layer's `deviations` key in its layer.toml. Like the two
logs, a file holds only live entries and git is the archive; an id is
never reused, so a new entry takes the next number after the highest.

A problem is:
- a layer with no tag, or a translation layer with no DEVIATIONS.md (a mod
  layer whose plugin does only what every mod layer's does keeps none:
  tools/checks/check_esm_reverts.py#MOD_DEVS names the root layer's
  entries that state it);
- a tag two layers share, or one that is a cite prefix of the logs or runs
  (`RESERVED`);
- a heading that is not an entry's shape, or names another layer's tag;
- an id that repeats or does not rise;
- an entry whose body is not the four labels, each once, in order, then
  at most one `Cost:`, each with text.
tools/checks/cites.py#check resolves every `DEV-` cite against
`live_ids`, and tools/mods/overrides.py refuses an override whose entry is
not live. A row that sanctions a logic change (an override, an
esm-drift-keep or cell-parity-keep row) reads `<DEV id>: <why>` with a
live id (`note_problem`), and tools/checks/check_esm_reverts.py#DEVS ties
each excuse it makes in code to its entries.

Prints `deviations: <file>:<line> <problem>` per problem, then
`deviations: N problems, M entries`; exits 1 when N > 0.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import re
import sys

from tools.layout import DECLARATION, Tree, tree

# The cite prefixes a tag may not take: a DEV id with the tag RUN would
# hold a run's prefix.
RESERVED: frozenset[str] = frozenset({'DEC', 'TOOL', 'RUN', 'DEV'})
# The body labels of an entry, in order, then the optional one.
LABELS: tuple[str, ...] = ('Source', 'Ours', 'Records', 'Why')
OPTIONAL: tuple[str, ...] = ('Cost',)
HEADING = re.compile(r'^## DEV-([A-Z][A-Z0-9]*)-([1-9]\d*)\. (\S.*) \((\d{4}-\d{2}-\d{2})\)$')
LABEL = re.compile(r'^(' + '|'.join(LABELS + OPTIONAL) + r'): ?(.*)$')
# History-note blocks are exempt, as in the logs (tools/checks/cites.py#exempt).
MARKED = re.compile(r'<!-- history-note -->.*?<!-- /history-note -->', re.DOTALL)
# The note of a row that sanctions a logic change (note_problem).
NOTE = re.compile(r'(DEV-[A-Z][A-Z0-9]*-[1-9]\d*): (\S.*)')
LOG_CITE = re.compile(r'\b(?:DEC|TOOL)-\d{4}\b')


@dataclass(frozen=True)
class Entry:
    """One entry: its tag, number, heading line and labelled paragraphs."""
    tag: str
    number: int
    line: int
    title: str
    parts: dict[str, str]

    @property
    def id(self) -> str:
        return f'DEV-{self.tag}-{self.number}'


def blank_notes(text: str) -> str:
    """`text` with each history-note block blanked, its line breaks kept."""
    return MARKED.sub(lambda m: '\n' * m.group(0).count('\n'), text)


def parse(text: str, tag: str | None) -> tuple[list[Entry], list[tuple[int, str]]]:
    """The entries of one file and its (line, problem) pairs. `tag` is the
    layer's; None checks only the shapes."""
    entries: list[Entry] = []
    problems: list[tuple[int, str]] = []
    current: tuple[int, re.Match[str]] | None = None
    body: list[tuple[int, str]] = []

    def close() -> None:
        if current is None:
            return
        at, m = current
        parts: dict[str, str] = {}
        order: list[str] = []
        label: str | None = None
        for number, line in body:
            found = LABEL.match(line)
            if found is not None:
                label = found.group(1)
                if label in parts:
                    problems.append((number, f'{label}: given twice'))
                order.append(label)
                parts[label] = found.group(2).strip()
            elif line.strip():
                if label is None:
                    problems.append((number, 'text before the first label'))
                else:
                    parts[label] = (parts[label] + ' ' + line.strip()).strip()
        if order not in (list(LABELS), list(LABELS + OPTIONAL)):
            problems.append((at, 'the body must be ' + ', '.join(f'{x}:' for x in LABELS)
                             + ' in that order, each once, then at most one Cost:'))
        for name in LABELS + OPTIONAL:
            if name in parts and not parts[name]:
                problems.append((at, f'{name}: is empty'))
        entries.append(Entry(m.group(1), int(m.group(2)), at, m.group(3), parts))

    for number, line in enumerate(blank_notes(text).splitlines(), 1):
        if line.startswith('#'):
            if line.startswith('## ') or (current is not None and re.match(r'^#{1,2} ', line)):
                close()
                current, body = None, []
            if not line.startswith('## '):
                continue
            m = HEADING.match(line)
            if m is None:
                problems.append((number, f'not an entry heading: {line[:60]}'))
                continue
            current = (number, m)
        elif current is not None:
            body.append((number, line))
    close()
    seen: dict[str, int] = {}
    last = 0
    for item in entries:
        if tag is not None and item.tag != tag:
            problems.append((item.line, f'{item.id} names tag {item.tag}; this layer\'s is {tag}'))
        if item.id in seen:
            problems.append((item.line, f'{item.id} repeats line {seen[item.id]}'))
        elif item.number <= last:
            problems.append((item.line, f'{item.id} does not rise from DEV-{item.tag}-{last}'))
        seen.setdefault(item.id, item.line)
        last = max(last, item.number)
    return entries, problems


def read(layout: Tree, layer: str) -> tuple[list[Entry], list[tuple[int, str]]]:
    """A layer's entries and problems. A missing file is a problem, save a
    mod layer's: one with nothing particular to it keeps none, since the
    root layer's entries state what every mod layer does (TOOL-0619)."""
    item = layout.layer(layer)
    path = layout.place(item.id, 'deviations')
    if not path.is_file():
        return [], ([] if item.mod is not None else [(0, 'missing')])
    return parse(path.read_text(encoding='utf-8'), item.deviations)


def live_ids(layout: Tree, layer: str | None = None) -> frozenset[str]:
    """The live DEV ids of one layer, or of every layer."""
    layers = [layout.layer(layer)] if layer is not None else layout.ordered()
    return frozenset(entry.id for item in layers for entry in read(layout, item.id)[0])


def note_problem(note: str, live: frozenset[str], cite: bool = False) -> str | None:
    """Why a row that sanctions a logic change has a bad note, or None.

    The note reads `<DEV id>: <why>` (as tools/mods/overrides.py's rows do),
    the id live in `live`; with `cite`, the why also cites the DEC- or
    TOOL- entry that holds the reason.
    """
    m = NOTE.fullmatch(note)
    if m is None:
        return f'the note must be `<DEV id>: <why>`, not {note[:60]!r}'
    if m.group(1) not in live:
        return f'{m.group(1)} is no live entry of the layer\'s DEVIATIONS.md'
    if cite and LOG_CITE.search(m.group(2)) is None:
        return 'the why must cite its DEC- or TOOL- entry'
    return None


def check(layout: Tree) -> tuple[list[str], int]:
    """The problem lines of every layer, and the count of entries."""
    out: list[str] = []
    total = 0
    owners: dict[str, str] = {}
    for item in layout.ordered():
        path = layout.place(item.id, 'deviations')
        shown = str(path.relative_to(layout.root))
        declaration = str((item.home / DECLARATION).relative_to(layout.root))
        if item.deviations is None:
            out.append(f'deviations: {declaration}:0 declares no deviations tag')
        elif item.deviations in RESERVED:
            out.append(f'deviations: {declaration}:0 tag {item.deviations} is a cite prefix')
        elif item.deviations in owners:
            out.append(f'deviations: {declaration}:0 tag {item.deviations} is also layer '
                       f'{owners[item.deviations]}\'s')
        else:
            owners[item.deviations] = item.id
        entries, problems = read(layout, item.id)
        total += len(entries)
        out += [f'deviations: {shown}:{line} {problem}' for line, problem in problems]
    return out, total


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.parse_args(argv)
    problems, total = check(tree())
    for line in problems:
        print(line)
    print(f'deviations: {len(problems)} problems, {total} entries')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
