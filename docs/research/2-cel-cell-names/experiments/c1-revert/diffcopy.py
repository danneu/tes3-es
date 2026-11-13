"""Leaf diff of two copies of core's plugins: what the C1 revert changed.

The proof of plan/261112-2155/I7 (research/2/F13). For each file of `old`:
byte-identical, gone, or changed; for a changed one, each JSON leaf that
differs. A changed script line is "line ok" when the text it replaced is
(a prefix of) a Spanish cell name of `table` or a Region name of `old`,
else "line SUSPECT"; a changed plain value whose old text is no such name
says so. Read-only. Run from anywhere:

    python3 diffcopy.py <old plugins dir> <new plugins dir> <old cell-names.tsv>

`old` is the tree before the revert (`git archive HEAD layers/core/plugins`
unpacked), `new` the tree after it.
"""
from __future__ import annotations

import collections
import json
import os
import sys
from pathlib import Path
from typing import Any

OLD, NEW, TABLE = (Path(a).resolve() for a in sys.argv[1:4])
rows = [line.split("\t") for line in TABLE.read_text(encoding="utf-8").split("\n")
        if line and not line.startswith("#")]
es_names = {es.lower() for _en, es in rows}
for p in OLD.glob("*/*_Region.json"):
    for rec in json.loads(p.read_text(encoding="utf-8")):
        es_names.add(str(rec.get("name", "")).lower())
es_names |= {"tierra salvaje"}

stats: collections.Counter[str] = collections.Counter()
samples: dict[str, list[str]] = collections.defaultdict(list)


def note(kind: str, text: str = "") -> None:
    stats[kind] += 1
    if text and len(samples[kind]) < 5:
        samples[kind].append(text[:300])


def strip_q(s: str) -> str:
    return s.strip().strip('"').strip().lower()


def line_ok(old: str, new: str) -> bool:
    """The span between the common head and tail, widened to its opening
    quote, is (a prefix of) a Spanish name."""
    i = 0
    while i < min(len(old), len(new)) and old[i] == new[i]:
        i += 1
    j = 0
    while j < min(len(old), len(new)) - i and old[-1 - j] == new[-1 - j]:
        j += 1
    a = old[:len(old) - j]
    k = max(old.rfind('"', 0, i + 1), 0) if '"' in old[:i + 1] else i
    mo = strip_q(a[k:])
    return mo == "" or any(n.startswith(mo) or mo.startswith(n) for n in es_names)


def leaves(a: Any, b: Any, path: str, typ: str, rid: str) -> None:
    if a == b:
        return
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            leaves(a.get(k, "<missing>"), b.get(k, "<missing>"), f"{path}.{k}", typ, rid)
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for x, y in zip(a, b):
            leaves(x, y, path + "[]", typ, rid)
    else:
        kind = f"{typ} {path}"
        if isinstance(a, str) and isinstance(b, str) and "text" in path:
            al, bl = a.split("\n"), b.split("\n")
            if len(al) != len(bl):
                note(kind + " LINE COUNT CHANGED", rid)
                return
            for x, y in zip(al, bl):
                if x != y:
                    if line_ok(x, y):
                        note(kind + " line ok")
                    else:
                        note(kind + " line SUSPECT", f"{rid}: {x.strip()} -> {y.strip()}")
        else:
            if isinstance(a, str) and a.lower() not in es_names:
                note(kind + " old value not a Spanish cell name", f"{rid}: {a!r} -> {b!r}")
            note(kind, f"{rid}: {json.dumps(a, ensure_ascii=False)[:80]} -> "
                       f"{json.dumps(b, ensure_ascii=False)[:80]}")


for root, _dirs, files in os.walk(OLD):
    for f in files:
        old = Path(root) / f
        rel = old.relative_to(OLD)
        new = NEW / rel
        ob = old.read_bytes()
        if not new.exists():
            recs = json.loads(ob)
            recs = recs if isinstance(recs, list) else [recs]
            note("file gone: " + ",".join(sorted({str(r.get("type")) for r in recs})))
            continue
        nb = new.read_bytes()
        if ob == nb:
            note("file byte-identical")
            continue
        oa, na = json.loads(ob), json.loads(nb)
        if oa == na:
            note("file differs in FORMAT only", str(rel))
            continue
        note("file changed")
        oa = oa if isinstance(oa, list) else [oa]
        na = na if isinstance(na, list) else [na]
        if len(oa) != len(na):
            note("file record count changed", f"{rel}: {len(oa)} -> {len(na)}")
            continue
        for x, y in zip(oa, na):
            leaves(x, y, "", str(x.get("type")), str(x.get("id") or x.get("name")))
for root, _dirs, files in os.walk(NEW):
    for f in files:
        rel = (Path(root) / f).relative_to(NEW)
        if not (OLD / rel).exists():
            note("file added", str(rel))
for k, v in sorted(stats.items()):
    print(f"{k}: {v}")
    for s in samples.get(k, []):
        print("     ", s)
