"""T52: cell literals in English scripts the Spanish plugins do not override.

scripts/cell_refs.py checks only live records under src/. A Script (or a
DialogueInfo result) the Spanish plugins never override runs its English text
against the Spanish cell names, so a literal naming a renamed cell points at
nothing. Lists every such literal, uncommented, that no Spanish runtime cell
name matches (prefix for GetPCCell/ShowMap, whole name otherwise).

usage: python3 scratch/20260923-t52-unoverridden.py
"""
from __future__ import annotations

import importlib.util
import re
from typing import Any

spec = importlib.util.spec_from_file_location('t48', '/Users/dan/Code/tes3-es/scratch/20260923-t48-parity.py')
assert spec and spec.loader
t48: Any = importlib.util.module_from_spec(spec)
spec.loader.exec_module(t48)

PREFIX = ('getpccell', 'showmap')
EXACT = ('positioncell', 'placeitemcell', 'aiescortcell', 'aifollowcell', 'centeroncell')
FUNC = re.compile(r'\b(' + '|'.join(PREFIX + EXACT) + r')\b', re.I)
QUOTED = re.compile(r'"([^"\r\n]*)"')


def text(r: dict[str, Any]) -> str:
    if r.get('type') == 'Script':
        return str(r.get('text') or '')
    if r.get('type') == 'DialogueInfo':
        return str(r.get('script_text') or '')
    return ''


def main() -> None:
    _, pair = t48.cellmaps()
    names = [n.lower() for n in set(pair.values())]
    es_keys = {(r.get('type'), str(r.get('id')).lower()) for r in t48.load_es()}
    for r in t48.load_en():
        if r['type'] not in ('Script', 'DialogueInfo') or 'DELETED' in str(r.get('flags', '')):
            continue
        if (r['type'], str(r['id']).lower()) in es_keys:
            continue
        for line in text(r).splitlines():
            code = line.split(';', 1)[0]
            m = FUNC.search(code)
            if not m:
                continue
            fn = m.group(1).lower()
            for lit in QUOTED.findall(code[m.start():]):
                low = lit.lower()
                ok = any(n.startswith(low) for n in names) if fn in PREFIX else low in names
                if not ok:
                    print(f"{r['type']} {r['id']}: {m.group(1)} {lit!r}")


if __name__ == '__main__':
    main()
