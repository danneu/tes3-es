"""Drop records that an earlier unit of the same run already carries.
Usage: python3 scripts/pass6/dedupe_units.py tmp/batches/mw-quest-071.000.json ...  (in run order)
"""
import json, sys
seen = set(); dropped = 0
for path in sys.argv[1:]:
    d = json.load(open(path, encoding="utf-8"))
    items = d["items"] if isinstance(d, dict) and "items" in d else d
    keep = []
    for it in items:
        key = (str(it.get("id")), it.get("field"), json.dumps(it.get("meta"), sort_keys=True))
        if key in seen: dropped += 1; continue
        seen.add(key); keep.append(it)
    if len(keep) != len(items):
        if isinstance(d, dict) and "items" in d: d["items"] = keep
        else: d = keep
        json.dump(d, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"dedupe: {dropped} cross-unit twins dropped", file=sys.stderr)
