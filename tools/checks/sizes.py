"""The size budgets of the docs a session reads (plan/261022-1259/D12).

Five metrics:
- status_bytes, digest_bytes: the size of STATUS.md and DIGEST.md;
- digest_long_lines: DIGEST.md lines longer than LINE_CAP characters, the
  history-note blocks left out (tools/checks/cites.py#exempt);
- long_decisions, long_tooling: entries of each log longer than WORDS_CAP
  words. An entry runs from its `## DEC-NNNN.` or `## TOOL-NNNN.` heading
  (tools/checks/cites.py#HEADING) to the next `#` or `##` heading, so a
  `###` subheading stays inside it. Its heading line does not count: the
  title and its supersedes list are the entry's name, not its text. A word
  is a run of characters between whitespace.

Each metric has a fixed cap (`over_caps`), and the check fails past any
of them: a cap, not a ratchet, so a doc may grow back up to its budget.

Prints `sizes: <file>:<line> ...` per long line or entry, `sizes: <metric>
<n> over its cap of <cap>` per metric past its cap, then the summary line
`sizes: status <n> bytes, digest <n> bytes, <n> long digest lines, <n>
long decisions, <n> long tooling entries`. Exits 1 when a metric is over
its cap.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import re
import sys

from tools.checks.cites import HEADING, exempt
from tools.layout import Tree, tree

STATUS_CAP = 20 * 1024  # bytes
DIGEST_CAP = 100 * 1024  # bytes
LINE_CAP = 400  # characters per DIGEST.md line
WORDS_CAP = 150  # words per DECISIONS or TOOLING entry
# A heading that ends an entry.
END = re.compile(r'^#{1,2} ')


@dataclass(frozen=True)
class Entry:
    """One log entry: its token, heading line number and body word count."""
    token: str
    line: int
    words: int


def entries(text: str) -> list[Entry]:
    """The entries of one log, history-note blocks left out."""
    found: list[Entry] = []
    token: str | None = None
    start = words = 0
    for number, line in enumerate(exempt(text).splitlines(), 1):
        heading = HEADING.match(line + '\n')
        if heading or END.match(line):
            if token is not None:
                found.append(Entry(token, start, words))
            token = f'{heading.group(1)}-{heading.group(2)}' if heading else None
            start, words = number, 0
        elif token is not None:
            words += len(line.split())
    if token is not None:
        found.append(Entry(token, start, words))
    return found


def long_lines(text: str) -> list[tuple[int, int]]:
    """(line number, length) of each line over LINE_CAP characters,
    history-note blocks left out."""
    return [(number, len(line)) for number, line in enumerate(exempt(text).splitlines(), 1)
            if len(line) > LINE_CAP]


def measure(layout: Tree) -> tuple[dict[str, int], list[str]]:
    """The metrics, and one line per long digest line or entry."""
    root = layout.root
    lines: list[str] = []
    digest = layout.doc('digest')
    digest_text = digest.read_text(encoding='utf-8')
    digest_name = str(digest.relative_to(root))
    wide = long_lines(digest_text)
    lines += [f'sizes: {digest_name}:{number} {length} characters' for number, length in wide]
    counts = {'status_bytes': layout.doc('status').stat().st_size,
              'digest_bytes': digest.stat().st_size,
              'digest_long_lines': len(wide)}
    for name, metric in (('decisions', 'long_decisions'), ('tooling', 'long_tooling')):
        path = layout.doc(name)
        long = [e for e in entries(path.read_text(encoding='utf-8')) if e.words > WORDS_CAP]
        counts[metric] = len(long)
        lines += [f'sizes: {path.relative_to(root)}:{e.line} {e.token} {e.words} words'
                  for e in long]
    return counts, lines


CAPS: dict[str, int] = {'status_bytes': STATUS_CAP, 'digest_bytes': DIGEST_CAP,
                        'digest_long_lines': 0, 'long_decisions': 0, 'long_tooling': 0}


def over_caps(counts: dict[str, int]) -> list[str]:
    """The metrics past their cap, in CAPS order: the gate."""
    return [name for name, cap in CAPS.items() if counts[name] > cap]


def summary(counts: dict[str, int]) -> str:
    return (f"sizes: status {counts['status_bytes']} bytes, digest {counts['digest_bytes']} "
            f"bytes, {counts['digest_long_lines']} long digest lines, "
            f"{counts['long_decisions']} long decisions, "
            f"{counts['long_tooling']} long tooling entries")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.parse_args(argv)
    counts, lines = measure(tree())
    for line in lines:
        print(line)
    over = over_caps(counts)
    for name in over:
        print(f'sizes: {name} {counts[name]} over its cap of {CAPS[name]}')
    print(summary(counts))
    return 1 if over else 0


if __name__ == '__main__':
    sys.exit(main())
