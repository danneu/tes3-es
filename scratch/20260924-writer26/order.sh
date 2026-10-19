#!/bin/sh
# Writer 26: writer 21's infoorder simulation for one topic, each sex copy
# compared at its sibling's English place (after writer 24's order.sh).
# Usage: order.sh <spanish file> <english topic> <spanish topic>
cd /Users/dan/Code/tes3-es || exit 1
alias=$(python3 -c "
import json, sys
sys.path.insert(0, 'scripts')
import align
recs = [r for r in json.load(open(sys.argv[1], encoding='utf-8')) if r.get('type') == 'DialogueInfo']
by = {r['id']: r for r in recs}
en = {r.get('id') for m in ('Morrowind', 'Tribunal', 'Bloodmoon') for r in json.load(open(f'tmp/en/{m}.json', encoding='utf-8'))}
print(','.join(f\"{r['id']}={align.sex_copy_of(r, by.get(r.get('prev_id') or ''))}\" for r in recs if r['id'] not in en and align.sex_copy_of(r, by.get(r.get('prev_id') or ''))))
" "$1")
echo "alias: $alias"
python3 scratch/20260923-writer21-order.py "$2" "$3" --diff --alias="$alias"
