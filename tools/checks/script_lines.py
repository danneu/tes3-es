"""No script line is longer than the Construction Set compiles.

The Construction Set reads a script line only up to its first
`MAX_BYTES` bytes past the leading spaces and tabs, before the `\\r\\n`,
and drops the rest. A cut inside a MessageBox's quotes refuses the script,
so it ships with no compiled data; a cut after them drops the buttons
(docs/research/1-vanilla-engine/findings.md#f1----construction-set-report-on-release-006).
OpenMW compiles the whole line, so only vanilla shows either.

This check reads every Script record's `text` and every DialogueInfo's
`script_text` in the layer's plugins and counts each line's bytes as the
plugin stores them (Windows-1252). A mod layer's plugin JSON holds only
its scripts' strings, not their lines, so its plugin is not read here.

Usage: python3 -m tools.checks.script_lines [--layer ID]
Prints `script-lines: <file> <type> <id>:<line> <bytes> bytes` per long
line, then `script-lines: N problems, S scripts`.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from tools.layout import tree

MAX_BYTES = 512
ENCODING = 'cp1252'
FIELDS = {'Script': 'text', 'DialogueInfo': 'script_text'}


def long_lines(text: str) -> Iterator[tuple[int, int]]:
    """Each 1-based line number of `text` past MAX_BYTES, with its byte count."""
    for number, line in enumerate(text.split('\r\n'), 1):
        size = len(line.lstrip(' \t').encode(ENCODING, 'replace'))
        if size > MAX_BYTES:
            yield number, size


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--layer', help='the layer (default: the root layer)')
    args = ap.parse_args(argv[1:])
    layout = tree()
    layer = layout.layer(args.layer).id
    root = layout.root
    found: list[str] = []
    scripts = 0
    for path in sorted(layout.path(layer, 'plugins').rglob('*.json')):
        records: Any = json.loads(path.read_text(encoding='utf-8'))
        for rec in records if isinstance(records, list) else []:
            field = FIELDS.get(rec.get('type'))
            text = rec.get(field) if field else None
            if not isinstance(text, str) or not text:
                continue
            scripts += 1
            found += [f'script-lines: {path.relative_to(root)} {rec["type"]} {rec.get("id")}:'
                      f'{number} {size} bytes' for number, size in long_lines(text)]
    for line in found:
        print(line)
    print(f'script-lines: {len(found)} problems, {scripts} scripts')
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
