"""T52: cell-prefix parity for Script and dialogue-result GetPCCell literals.

Extends scratch/20260923-t48-parity.py (dialogue cell filters) to every
`GetPCCell "<name>"` literal in Script text and DialogueInfo result scripts.
GetPCCell matches any cell whose name starts with the literal,
case-insensitively (openmw f4bec414, apps/openmw/mwscript/cellextensions.cpp:175).
For each record present in both languages the literals are paired in order;
for each pair, the Spanish cells the English literal covers are compared with
the Spanish cells the Spanish literal covers. Prints losses and gains, then
runs the t48 filter check.

usage: python3 scratch/20260923-t52-parity.py
"""
from __future__ import annotations

import importlib.util
import re
from collections import defaultdict
from typing import Any

spec = importlib.util.spec_from_file_location('t48', '/Users/dan/Code/tes3-es/scratch/20260923-t48-parity.py')
assert spec and spec.loader
t48: Any = importlib.util.module_from_spec(spec)
spec.loader.exec_module(t48)

LIT = re.compile(r'getpccell\s*,?\s*"([^"]*)"', re.I)


def script_text(r: dict[str, Any]) -> str:
    if r.get('type') == 'Script':
        return str(r.get('text') or '')
    if r.get('type') == 'DialogueInfo':
        return str(r.get('script_text') or r.get('result') or '')
    return ''


def literals(recs: list[dict[str, Any]]) -> dict[tuple[str, str], list[str]]:
    out: dict[tuple[str, str], list[str]] = {}
    for r in recs:
        if 'DELETED' in str(r.get('flags', '')):
            continue
        t = script_text(r)
        if t:
            lits = LIT.findall(t)
            if lits:
                out[(r['type'], str(r['id']).lower())] = lits
    return out


def main() -> None:
    _, pair = t48.cellmaps()
    spanish = set(pair.values())
    en = literals(t48.load_en())
    es = literals(t48.load_es())
    seen: dict[tuple[str, str], list[str]] = defaultdict(list)
    for key, le in en.items():
        ls = es.get(key)
        if ls is None:
            # not overridden: the English literal runs against Spanish cells
            print(f'NOT OVERRIDDEN: {key} {le}')
            ls = le
        if len(le) != len(ls):
            print(f'COUNT {key}: en={le} es={ls}')
            continue
        for ve, vs in zip(le, ls):
            seen[(ve, vs)].append(key[1])
    total = 0
    for (ve, vs), ids in sorted(seen.items()):
        total += len(ids)
        want = {pair[e] for e in pair if e.lower().startswith(ve.lower())}
        got = {s for s in spanish if s.lower().startswith(vs.lower())}
        lost, gained = want - got, got - want
        if not want and not got:
            print(f'NOMATCH en={ve!r} es={vs!r} in {sorted(set(ids))}')
        if lost or gained:
            print(f'SCRIPT en={ve!r} es={vs!r} in {sorted(set(ids))}')
            for s in sorted(lost):
                print(f'  LOST   {s}')
            for s in sorted(gained):
                print(f'  GAINED {s}')
    print(f'# {total} GetPCCell literals in {len(en)} records compared')
    print('# dialogue cell filters (t48):')
    t48.main()


if __name__ == '__main__':
    main()
