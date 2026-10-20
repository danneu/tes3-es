"""T48: cell-filter prefix parity between English and Spanish.

Pairs every English cell with its Spanish runtime name (interiors by shared
references, exteriors by grid), then, for every dialogue Cell filter
(speaker_cell and Cell/NotCell function filters) of an info present in both
languages, compares the cells the English filter prefixes with the cells the
Spanish filter prefixes. Prints lost and gained cells per filter pair.

usage: python3 scratch/20260923-t48-parity.py [--pairs out.tsv]
"""
from __future__ import annotations

import glob
import json
import sys
from collections import Counter, defaultdict
from typing import Any

ROOT = '/Users/dan/Code/tes3-es'
EN = [f'{ROOT}/tmp/en/{n}.json' for n in ('Morrowind', 'Tribunal', 'Bloodmoon')]
PLUGINS = ['Espanol - Morrowind', 'Espanol - Tribunal', 'Espanol - Bloodmoon']


def load_en() -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for p in EN:
        out.extend(json.load(open(p)))
    return out


def load_es() -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for pl in PLUGINS:
        for f in sorted(glob.glob(f'{ROOT}/src/{pl}/**/*.json', recursive=True)):
            d = json.load(open(f))
            out.extend(d if isinstance(d, list) else [d])
    return out


def refkeys(c: dict[str, Any]) -> set[tuple[str, int]]:
    return {(str(r.get('id', '')).lower(), int(r.get('refr_index', 0))) for r in c.get('references') or []}


def interior(c: dict[str, Any]) -> bool:
    return 'IS_INTERIOR' in str((c.get('data') or {}).get('flags', ''))


def cellmaps() -> tuple[dict[str, str], dict[str, str]]:
    """English interior name (lower) -> English name, and English name -> Spanish runtime name."""
    en_cells: dict[str, dict[str, Any]] = {}
    en_ext: dict[tuple[int, int], str] = {}
    for r in load_en():
        if r['type'] != 'Cell':
            continue
        if interior(r):
            k = r['name'].lower()
            if 'DELETED' in r.get('flags', ''):
                en_cells.pop(k, None)
                continue
            prev = en_cells.get(k)
            if prev:
                prev.setdefault('references', []).extend(r.get('references') or [])
            else:
                en_cells[k] = dict(r)
        else:
            g = tuple(r['data']['grid'])
            en_ext[g] = r.get('name') or en_ext.get(g, '') or ''
    es_live: dict[str, dict[str, Any]] = {}
    es_ext: dict[tuple[int, int], str] = {}
    deleted: set[str] = set()
    for r in load_es():
        if r.get('type') != 'Cell':
            continue
        if interior(r):
            k = r['name'].lower()
            if 'DELETED' in r.get('flags', ''):
                deleted.add(k)
                es_live.pop(k, None)
            else:
                prev = es_live.get(k)
                if prev:
                    prev.setdefault('references', []).extend(r.get('references') or [])
                else:
                    es_live[k] = dict(r)
        else:
            g = tuple(r['data']['grid'])
            if r.get('name'):
                es_ext[g] = r['name']
    new_names = {k: c for k, c in es_live.items() if k not in en_cells}
    bags = {k: Counter(str(r.get('id', '')).lower() for r in c.get('references') or []) for k, c in new_names.items()}
    by_obj: dict[str, set[str]] = defaultdict(set)
    for k, b in bags.items():
        for o in b:
            by_obj[o].add(k)
    pair: dict[str, str] = {}
    for k, c in en_cells.items():
        if k not in deleted:
            pair[c['name']] = es_live[k]['name'] if k in es_live else c['name']
            continue
        eb = Counter(str(r.get('id', '')).lower() for r in c.get('references') or [])
        cands = set().union(*(by_obj.get(o, set()) for o in eb)) if eb else set()
        best, score = None, 0.0
        for cand in cands:
            sb = bags[cand]
            inter = sum((eb & sb).values())
            union = sum((eb | sb).values())
            sc = inter / union if union else 0.0
            if sc > score:
                best, score = cand, sc
        pair[c['name']] = new_names[best]['name'] if best and score >= 0.5 else '??' + c['name']
    for g, n in en_ext.items():
        if n:
            pair.setdefault(n, es_ext.get(g, n))
    return {n.lower(): n for n in pair}, pair


def filters(r: dict[str, Any]) -> list[tuple[str, str]]:
    out = []
    if r.get('speaker_cell'):
        out.append(('speaker_cell', r['speaker_cell']))
    for f in r.get('filters') or []:
        if f.get('filter_type') in ('Cell', 'NotCell') or f.get('function') in ('Cell', 'NotCell'):
            out.append((f.get('filter_type', ''), f.get('id', '')))
    return out


def main() -> None:
    _, pair = cellmaps()
    if '--pairs' in sys.argv:
        with open(sys.argv[sys.argv.index('--pairs') + 1], 'w') as fh:
            for e, s in sorted(pair.items()):
                fh.write(f'{e}\t{s}\n')
    en_infos = {r['id']: r for r in load_en() if r['type'] == 'DialogueInfo'}
    es_infos = {r['id']: r for r in load_es() if r.get('type') == 'DialogueInfo' and 'DELETED' not in r.get('flags', '')}
    seen: dict[tuple[str, str], list[str]] = defaultdict(list)
    for i, es in es_infos.items():
        en = en_infos.get(i)
        if not en:
            continue
        fe, fs = filters(en), filters(es)
        if len(fe) != len(fs):
            continue
        for (ke, ve), (ks, vs) in zip(fe, fs):
            seen[(ve, vs)].append(i)
    spanish = set(pair.values())
    for (ve, vs), ids in sorted(seen.items()):
        e_set = {e for e in pair if e.lower().startswith(ve.lower())}
        want = {pair[e] for e in e_set}
        got = {s for s in spanish if s.lower().startswith(vs.lower())}
        lost, gained = want - got, got - want
        if lost or gained:
            print(f'FILTER en={ve!r} es={vs!r} infos={len(ids)} e.g. {ids[0]}')
            for s in sorted(lost):
                print(f'  LOST   {s}')
            for s in sorted(gained):
                print(f'  GAINED {s}')


if __name__ == '__main__':
    main()
