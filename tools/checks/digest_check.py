"""Check that DIGEST.md cites every entry of DECISIONS.md and TOOLING.md.

An entry is a `## DEC-NNNN. Title` heading in DECISIONS.md or a
`## TOOL-NNNN. Title` heading in TOOLING.md (tools/checks/cites.py#HEADING).
DIGEST.md cites an entry by its token, one per cite, anywhere in the file;
a sub-item suffix such as `DEC-0399(3)` cites the entry. A number that heads
an entry in both logs needs both tokens.

One token per cite, never a range: both logs share one numbering, so a
range would span the other log's numbers and hide a missing entry. No
check judges a line's wording against its entries.

Three counts, all required to be 0:
- empty: a log with no entry heading, so a heading pattern that matches
  nothing cannot pass;
- missing: an entry with no cite in DIGEST.md;
- unknown: a cite in DIGEST.md that names no entry of its log.

Prints `digest: <missing> missing, <unknown> unknown, <empty> empty`, then
one line per problem; `--json` prints {"missing": n, "unknown": n,
"empty": n, ...} instead.
"""
import argparse
import json
from pathlib import Path
import re
import sys

from tools.checks.cites import HEADING, LOGS, Kind, exempt
from tools.layout import tree

CITE = re.compile(r'\b(DEC|TOOL)-(\d{4})(?!\d)')

Ref = tuple[str, int]


def entries(kind: Kind, text: str) -> set[Ref]:
    """The entries a log heads with its own token prefix, outside its
    history-note blocks."""
    return {(kind, int(n)) for k, n in HEADING.findall(exempt(text)) if k == kind}


def cites(text: str) -> set[Ref]:
    """Every `DEC-NNNN` and `TOOL-NNNN` token in the digest outside its
    history-note blocks, whose examples cite nothing."""
    return {(kind, int(n)) for kind, n in CITE.findall(exempt(text))}


def label(ref: Ref) -> str:
    return f'{ref[0]}-{ref[1]:04d}'


def check(logs: dict[Kind, str], digest: str) -> dict[str, list[str]]:
    """Empty logs, and missing and unknown cites, each sorted by number then
    prefix."""
    known: set[Ref] = set()
    empty: list[str] = []
    for kind, text in logs.items():
        found = entries(kind, text)
        if not found:
            empty.append(kind)
        known |= found
    cited = cites(digest)
    order = lambda ref: (ref[1], ref[0])  # noqa: E731
    return {'missing': [label(r) for r in sorted(known - cited, key=order)],
            'unknown': [label(r) for r in sorted(cited - known, key=order)],
            'empty': sorted(empty)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    layout = tree()
    logs = {kind: layout.doc(name).read_text(encoding='utf-8') for kind, name in LOGS.items()}
    digest: Path = layout.doc('digest')
    result = check(logs, digest.read_text(encoding='utf-8'))
    if args.json:
        print(json.dumps({'missing': len(result['missing']),
                          'unknown': len(result['unknown']),
                          'empty': len(result['empty']),
                          'missing_entries': result['missing'],
                          'unknown_cites': result['unknown'],
                          'empty_logs': result['empty']}))
    else:
        print(f"digest: {len(result['missing'])} missing, {len(result['unknown'])} unknown, "
              f"{len(result['empty'])} empty")
        names: dict[str, str] = dict(LOGS)
        for kind in result['empty']:
            print(f'  empty: {layout.doc(names[kind]).name} heads no {kind}- entry')
        for ref in result['missing']:
            print(f'  missing: {ref} has no cite in {digest.name}')
        for ref in result['unknown']:
            print(f'  unknown: {ref} names no entry')
    return 0 if not any(result.values()) else 1


if __name__ == '__main__':
    sys.exit(main())
