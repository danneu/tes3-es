"""Each mod layer's generated records before and after the C1 revert, by JSON leaf.

The evidence of plan/261112-2155/I4 (research/2/F13): for each layer, the
records file `just build <layer>` wrote before the revert against the one
it writes after, keyed as the generator keys them
(tools/mods/generate.py#emitted_key), and the same for the shipped
overlay. Prints each file's counts of gone, new and changed records by
type and field, and writes every changed leaf to `<out>/<file>.diff`. Read-only on the repo. Run from the repo root:

    python3 docs/research/2-cel-cell-names/experiments/c1-revert/modcmp.py <before tmp> <out> [layer ...]

`<before tmp>` is a copy of `tmp/` from before the revert; the after side
is `tmp/`.
"""
from __future__ import annotations

import collections
import json
import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, ".")
from tools.layout import tree  # noqa: E402
from tools.mods import generate  # noqa: E402

BEFORE, OUT = Path(sys.argv[1]), Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
layout = tree()
wanted = sys.argv[3:] or [item.id for item in layout.mods()]


def leaves(a: Any, b: Any, path: str, out: list[tuple[str, Any, Any]]) -> None:
    if a == b:
        return
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            leaves(a.get(k, "<missing>"), b.get(k, "<missing>"), f"{path}.{k}", out)
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)):
            leaves(x, y, f"{path}[{i}]", out)
    else:
        out.append((path, a, b))


for layer, path in [(layer, path) for layer in wanted
                    for path in (generate.built_json(layout, layer),
                                 generate.shipped_json(layout, layer))]:
    name = path.name
    after_file = path
    before_file = BEFORE / layer / name
    before = json.loads(before_file.read_text(encoding="utf-8"))
    after = json.loads(after_file.read_text(encoding="utf-8"))
    bk = {json.dumps(generate.emitted_key(r, d), ensure_ascii=False): r
          for r, d in generate.with_dialogue(before)}
    ak = {json.dumps(generate.emitted_key(r, d), ensure_ascii=False): r
          for r, d in generate.with_dialogue(after)}
    kinds: collections.Counter[str] = collections.Counter()
    lines: list[str] = []
    for k in sorted(set(bk) | set(ak)):
        if k not in ak:
            kinds[f"gone {bk[k].get('type')}"] += 1
            lines.append(f"gone {k}")
            continue
        if k not in bk:
            kinds[f"new {ak[k].get('type')}"] += 1
            lines.append(f"new {k}")
            continue
        diffs: list[tuple[str, Any, Any]] = []
        leaves(bk[k], ak[k], "", diffs)
        fields = {f"{bk[k].get('type')} {re.sub(r'\[\d+\]', '[]', p)}" for p, _a, _b in diffs}
        for field in fields:
            kinds[field] += 1
        for p, x, y in diffs:
            lines.append(f"{k} {p}: {json.dumps(x, ensure_ascii=False)[:120]} -> "
                         f"{json.dumps(y, ensure_ascii=False)[:120]}")
    (OUT / f"{name}.diff").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{layer} ({name}): {len(before)} -> {len(after)} records; "
          f"{dict(sorted(kinds.items(), key=lambda kv: -kv[1]))}")
