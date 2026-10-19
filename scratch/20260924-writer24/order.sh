#!/bin/sh
# Writer 24: run writer 21's infoorder simulation on mi oficio, each sex copy
# compared at its sibling's English place.
cd /Users/dan/Code/tes3-es
alias=$(python3 -c "
import json, sys
sys.path.insert(0, 'scripts')
import align
recs = [r for r in json.load(open('src/Espanol - Morrowind/31_Dialogue/3167_mi_oficio.json', encoding='utf-8')) if r.get('type') == 'DialogueInfo']
by = {r['id']: r for r in recs}
en = {r.get('id') for m in ('Morrowind', 'Tribunal', 'Bloodmoon') for r in json.load(open(f'tmp/en/{m}.json', encoding='utf-8'))}
print(','.join(f\"{r['id']}={align.sex_copy_of(r, by.get(r.get('prev_id') or ''))}\" for r in recs if r['id'] not in en and align.sex_copy_of(r, by.get(r.get('prev_id') or ''))))
")
python3 scratch/20260923-writer21-order.py "my trade" "mi oficio" --diff --alias="$alias"
