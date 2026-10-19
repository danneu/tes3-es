"""Actor-resolved stray check: which NPCs can both say a line and answer a topic.

usage: resolve.py TOPIC_EN [TOPIC_EN...] < ids (one DialogueInfo id per line)
prints id <TAB> n_actors <TAB> sample actors
"""
import json, sys
from typing import Any

EN = [f'/Users/dan/Code/tes3-es/tmp/en/{n}.json' for n in ('Morrowind', 'Tribunal', 'Bloodmoon')]
npcs: dict[str, dict[str, Any]] = {}
cells: dict[str, set[str]] = {}
infos: dict[str, dict[str, Any]] = {}
topic_infos: dict[str, list[dict[str, Any]]] = {}
for p in EN:
    cur = None
    for r in json.load(open(p)):
        t = r['type']
        if t == 'Npc':
            npcs[r['id'].lower()] = r
        elif t == 'Cell':
            name = r.get('name') or ''
            if not name:
                name = r.get('region') or ''
            for ref in r.get('references') or []:
                cells.setdefault(str(ref.get('id', '')).lower(), set()).add(name.lower())
        elif t == 'Dialogue':
            cur = r['id']
        elif t == 'DialogueInfo':
            infos[r['id']] = r
            topic_infos.setdefault(cur.lower(), []).append(r)


def can_say(npc: dict[str, Any], info: dict[str, Any]) -> bool:
    sid = (info.get('speaker_id') or '').lower()
    if sid and sid != npc['id'].lower():
        return False
    for f, k in (('speaker_race', 'race'), ('speaker_class', 'class'), ('speaker_faction', 'faction')):
        v = (info.get(f) or '').lower()
        if v and v != (npc.get(k) or '').lower():
            return False
    sex = (info.get('data') or {}).get('speaker_sex') or 'Any'
    fem = 'FEMALE' in (npc.get('npc_flags') or '')
    if sex == 'Female' and not fem or sex == 'Male' and fem:
        return False
    cell = (info.get('speaker_cell') or '').lower()
    if cell:
        cs = cells.get(npc['id'].lower())
        if cs and not any(c.startswith(cell) for c in cs):
            return False
    return True


topics = [t.lower() for t in sys.argv[1:]]
responders = {k: n for k, n in npcs.items()
              if any(can_say(n, i) for t in topics for i in topic_infos.get(t, []))}
print('# responders', len(responders), sorted(responders)[:30], file=sys.stderr)
for line in sys.stdin:
    i = line.strip()
    if not i:
        continue
    info = infos.get(i)
    if info is None:
        print(f'{i}\tNOEN\t')
        continue
    hit = [k for k, n in responders.items() if can_say(n, info)]
    print(f'{i}\t{len(hit)}\t{",".join(sorted(hit)[:6])}')
