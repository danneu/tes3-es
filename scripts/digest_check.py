"""Check that DIGEST.md cites every entry of DECISIONS.md and TOOLING.md.

An entry is a `## N. Title` heading. DIGEST.md cites a DECISIONS entry as
`D<N>` and a TOOLING entry as `T<N>`, one number per cite, anywhere in the
file. A number that heads an entry in both logs needs both cites.

Two counts, both required to be 0:
- missing: an entry with no cite of its prefix in DIGEST.md;
- unknown: a cite in DIGEST.md that names no entry of that prefix.

Prints `digest: <missing> missing, <unknown> unknown`, then one line per
problem; `--json` prints {"missing": n, "unknown": n, ...} instead.
"""
import argparse
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
ENTRY = re.compile(r'^## (\d+)\. ', re.MULTILINE)
CITE = re.compile(r'\b([DT])(\d+)\b')
LOGS: dict[str, str] = {'D': 'DECISIONS.md', 'T': 'TOOLING.md'}
DIGEST = 'DIGEST.md'

Ref = tuple[str, int]


def entries(prefix: str, text: str) -> set[Ref]:
    """The entry numbers a log heads, with that log's prefix."""
    return {(prefix, int(n)) for n in ENTRY.findall(text)}


def cites(text: str) -> set[Ref]:
    """Every `D<N>` and `T<N>` token in the digest."""
    return {(prefix, int(n)) for prefix, n in CITE.findall(text)}


def label(ref: Ref) -> str:
    return f'{ref[0]}{ref[1]}'


def check(logs: dict[str, str], digest: str) -> dict[str, list[str]]:
    """Missing and unknown cites, each sorted by number then prefix."""
    known: set[Ref] = set()
    for prefix, text in logs.items():
        known |= entries(prefix, text)
    cited = cites(digest)
    order = lambda ref: (ref[1], ref[0])  # noqa: E731
    return {'missing': [label(r) for r in sorted(known - cited, key=order)],
            'unknown': [label(r) for r in sorted(cited - known, key=order)]}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    root: Path = args.root
    logs = {prefix: (root / name).read_text(encoding='utf-8')
            for prefix, name in LOGS.items()}
    result = check(logs, (root / DIGEST).read_text(encoding='utf-8'))
    if args.json:
        print(json.dumps({'missing': len(result['missing']),
                          'unknown': len(result['unknown']),
                          'missing_entries': result['missing'],
                          'unknown_cites': result['unknown']}))
    else:
        print(f"digest: {len(result['missing'])} missing, {len(result['unknown'])} unknown")
        for ref in result['missing']:
            print(f'  missing: {ref} has no cite in {DIGEST}')
        for ref in result['unknown']:
            print(f'  unknown: {ref} names no entry')
    return 0 if not result['missing'] and not result['unknown'] else 1


if __name__ == '__main__':
    sys.exit(main())
