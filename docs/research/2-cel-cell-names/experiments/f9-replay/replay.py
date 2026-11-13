"""Read-only replay of a load order: which cells and doors would match a .cel key.

The evidence of research/2/F9. It keeps the last record's state for each
cell and reference, as OpenMW does, and reports every cell, door and
travel destination that carries a key of core's cell-name table.

Run from the repo root after `just check` has built every layer:

    PYTHONPATH=. python3 docs/research/2-cel-cell-names/experiments/f9-replay/replay.py all riders-off

`all` is the playtest's order with every layer. `riders-off` is the
shipped default, where the official plugins' Spanish layers are off.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from tools.layout import tree
from tools.mods import generate
from tools.mods import source as mod_source
from tools.tree import cell_names

Record = dict[str, Any]
t = tree()
root = t.root
rows, problems = cell_names.parse(t.path('core', 'cell-names').read_bytes(), 'cell-names.tsv')
keys = {r.english for r in rows}
low_keys = {k.lower(): k for k in keys}
values = {r.spanish for r in rows}
print('rows', len(rows), 'format problems', len(problems))


def load(path: Path) -> list[Record]:
    return json.loads(path.read_text(encoding='utf-8'))


def plugin(name: str, path: Path) -> tuple[str, list[Record]]:
    return name, load(path)


def order(mode: str) -> list[tuple[str, Path]]:
    out: list[tuple[str, Path]] = [(f'{m}.esm', t.english(m)) for m in t.masters('core')]
    mods = t.mods()
    if mode == 'riders-off':
        mods = [m for m in mods if m.in_parent]
    for m in mods:
        out.append((str(m.mod), mod_source.dump_path(t, m.id, mod_source.pin_of(t, m.id).sha256)))
    for p in t.layer('core').plugins:
        out.append((f'{p.directory}.esp', t.tmp('core') / f'{p.directory}.json'))
    stem = t.errata_plugin('core')
    if stem:
        out.append((f'{stem}.esp', t.tmp('core') / f'{stem}.json'))
    if mode == 'all':
        for m in mods:
            out.append((t.shipped(m.id)[0], generate.shipped_json(t, m.id)))
            stem = t.errata_plugin(m.id)
            path = t.tmp(m.id) / f'{stem}.json'
            if stem and f'{stem}.esp' in t.shipped(m.id):
                if path.exists():
                    out.append((f'{stem}.esp', path))
                else:
                    print('MISSING errata json', path)
    return out


def replay(mode: str) -> None:
    print('=====', mode)
    interior: dict[str, tuple[str, bool, str]] = {}   # low name -> (spelling, deleted, by)
    exterior: dict[tuple[int, int], tuple[str, str]] = {}
    refs: dict[tuple[str, int], tuple[Any, bool, str, str, str]] = {}
    travel: dict[str, tuple[list[str], str]] = {}
    for name, path in order(mode):
        if not path.exists():
            print('MISSING', name, path)
            continue
        recs = load(path)
        masters = [m[0].lower() for r in recs if r.get('type') == 'Header' for m in r.get('masters') or []]
        print(' load', name, len(recs), 'masters', masters)
        for rec in recs:
            if rec.get('travel_destinations') is not None and rec.get('type') in ('Npc', 'Creature'):
                travel[str(rec.get('id')).lower()] = (
                    [str(d.get('cell') or '') for d in rec['travel_destinations']], name)
            if rec.get('type') != 'Cell':
                continue
            cname = str(rec.get('name') or '')
            dele = cell_names.deleted(rec)
            if cell_names.is_interior(rec):
                cid: Any = cname.lower()
                interior[cid] = (cname, dele, name)
            else:
                g = (rec.get('data') or {}).get('grid') or [0, 0]
                cid = (int(g[0]), int(g[1]))
                exterior[cid] = (cname, name)
            for ref in rec.get('references') or []:
                mi = int(ref.get('mast_index') or 0)
                owner = name.lower() if mi == 0 else masters[mi - 1]
                key = (owner, int(ref.get('refr_index') or 0))
                dest = str((ref.get('destination') or {}).get('cell') or '')
                rdel = bool(ref.get('deleted')) or dele
                refs[key] = (cid, rdel, dest, str(ref.get('id')), name)
    hits = [(g, n, by) for g, (n, by) in exterior.items() if n and (n in keys or n.lower() in low_keys)]
    print('exterior grids whose last name is a key:', len(hits), hits[:10])
    live_keys = [(k, interior[k.lower()]) for k in sorted(keys)
                 if k.lower() in interior and not interior[k.lower()][1]]
    absent = [k for k in keys if k.lower() not in interior
              and not any(n == k for n, _ in exterior.values())]
    print('interior keys present', sum(k.lower() in interior for k in keys),
          'live (not DELETED last):', len(live_keys), live_keys[:10])
    print('keys naming no cell at all (should be the exterior keys):', len(absent))
    spell = [(k, interior[k.lower()][0]) for k in keys
             if k.lower() in interior and interior[k.lower()][0] != k]
    print('interior keys whose last spelling differs from the key:', len(spell), spell[:10])
    in_key = [(cid, rid, by) for (cid, rdel, dest, rid, by) in refs.values()
              if not rdel and isinstance(cid, str) and cid in low_keys]
    print('live refs sitting in a key interior:', len(in_key))
    for item in in_key[:40]:
        print('   ', item)
    doors = [(cid, rid, dest, by) for (cid, rdel, dest, rid, by) in refs.values()
             if not rdel and dest and dest.lower() in low_keys]
    print('live doors whose destination is a key (any case):', len(doors))
    for item in doors[:40]:
        print('   ', item)
    tr = [(nid, c, by) for nid, (cells, by) in travel.items() for c in cells if c.lower() in low_keys]
    print('travel destinations naming a key:', len(tr), tr[:10])
    # A live cell whose own name equals a row's value AND another row's key.
    both = [n for n, d, _ in interior.values() if not d and n in keys]
    print('live interiors named as a key:', both[:10])


for mode in sys.argv[1:]:
    replay(mode)
