"""Writer 10 T53: Spanish overrides of two English scripts that name renamed cells.

DrothPost (Tribunal) and IngmarTeleport (Bloodmoon) are not overridden by the
Spanish plugins, so their English cell literals ran against Spanish cell
names. Each is copied from its English master exactly (bytecode verbatim, as
rename_cell.py does) with only the cell literals in `text` changed, and
inserted into the plugin's Script split file in id order.

usage: python3 scratch/20260923-writer10-overrides.py
"""
from __future__ import annotations

import json
import sys
from typing import Any

ROOT = '/Users/dan/Code/tes3-es'
sys.path.insert(0, f'{ROOT}/scripts')
import split  # noqa: E402

Record = dict[str, Any]

JOBS: list[tuple[str, str, str, list[tuple[str, str]]]] = [
    ('Tribunal', 'Espanol - Tribunal/04_Script.json', 'DrothPost',
     [('"Mournhold, Geon Auline\'s House"', '"Mournhold, Casa de Geon Auline"')]),
    ('Bloodmoon', 'Espanol - Bloodmoon/05_Script.json', 'IngmarTeleport',
     [('"Solstheim, Valbrandr Barrow"', '"Solstheim, Túmulo Valbrandr"'),
      ('"Skaal Village, Ingmar\'s House"', '"Poblado Skaal, Casa de Ingmar"')]),
]


def main() -> None:
    for master, rel, sid, subs in JOBS:
        en: list[Record] = json.load(open(f'{ROOT}/tmp/en/{master}.json', encoding='utf-8'))
        rec = next(r for r in en if r.get('type') == 'Script' and r.get('id') == sid)
        text = str(rec['text'])
        for old, new in subs:
            assert text.count(old) == 1, (sid, old)
            text = text.replace(old, new)
        rec = dict(rec, text=text)
        path = f'{ROOT}/src/{rel}'
        recs: list[Record] = split.load(path)
        assert not any(r.get('id', '').lower() == sid.lower() for r in recs), sid
        at = next((i for i, r in enumerate(recs) if str(r['id']) > sid), len(recs))
        recs.insert(at, rec)
        split.dump(recs, path)
        print(f'{rel}: {sid} inserted at {at}')


if __name__ == '__main__':
    main()
