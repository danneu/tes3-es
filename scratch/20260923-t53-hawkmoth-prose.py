"""T53: prose that names the Hawkmoth Legion Garrison says "el cuartel de la Legión Hawkmoth".

Owner Q11 of 2026-09-23. Exact, per-record replacements; each must hit once.
usage: python3 scratch/20260923-t53-hawkmoth-prose.py
"""
from __future__ import annotations

import glob
import json
from typing import Any

ROOT = '/Users/dan/Code/tes3-es/src'

EDITS: dict[str, list[tuple[str, str]]] = {
    'bk_guide_to_vvardenfell': [('la guarnición HawkMoth de la Legión', 'el cuartel de la Legión Hawkmoth')],
    '716021976685527181': [('en la Guarnición Hawkmoth,', 'en el cuartel de la Legión Hawkmoth,')],
    '523527507153857170': [('en la Guarnición de la Legión Hawkmoth', 'en el cuartel de la Legión Hawkmoth')],
    '63024203196178239': [('y la guarnición de la Legión Hawkmoth', 'y el cuartel de la Legión Hawkmoth')],
    '284861393266941320': [('y la guarnición de la Legión Hawkmoth', 'y el cuartel de la Legión Hawkmoth')],
    '231822555209024625': [('y la guarnición de la Legión Hawkmoth', 'y el cuartel de la Legión Hawkmoth')],
    '758714669585118468': [('y la guarnición de la Legión Hawkmoth', 'y el cuartel de la Legión Hawkmoth')],
    '28553632348615027': [('y la guarnición de la Legión Hawkmoth', 'y el cuartel de la Legión Hawkmoth')],
    '160421721681293499': [('en la Guarnición de la Legión Hawkmoth', 'en el cuartel de la Legión Hawkmoth')],
    '919113407197452509': [('La Guarnición de la Legión Hawkmoth ocupa', 'El cuartel de la Legión Hawkmoth ocupa')],
    '7031195422601117337': [('al frente de la Guarnición de la Legión Hawkmoth', 'al frente del cuartel de la Legión Hawkmoth')],
    '106481331445629057': [('al frente de la Guarnición de la Legión Hawkmoth', 'al frente del cuartel de la Legión Hawkmoth')],
    '18022142912214214053': [('al frente de la Guarnición de la Legión Hawkmoth', 'al frente del cuartel de la Legión Hawkmoth')],
    '243872450548217434': [('en la Guarnición de la Legión Hawkmoth', 'en el cuartel de la Legión Hawkmoth')],
}


def main() -> None:
    done: set[str] = set()
    for path in sorted(glob.glob(f'{ROOT}/**/*.json', recursive=True)):
        raw = open(path, encoding='utf-8').read()
        if 'awk' not in raw.lower():
            continue
        data: Any = json.loads(raw)
        recs: list[dict[str, Any]] = data if isinstance(data, list) else [data]
        changed = False
        for r in recs:
            rid = str(r.get('id'))
            if rid not in EDITS or r.get('type') == 'Script':
                continue
            text = str(r['text'])
            for old, new in EDITS[rid]:
                assert text.count(old) == 1, (rid, old)
                text = text.replace(old, new)
            r['text'] = text
            done.add(rid)
            changed = True
        if changed:
            with open(path, 'w', encoding='utf-8') as fh:
                json.dump(data, fh, indent=2, ensure_ascii=False)
                fh.write('\n')
    missing = set(EDITS) - done
    assert not missing, missing
    print(f'{len(done)} records edited')


if __name__ == '__main__':
    main()
