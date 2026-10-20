"""Replay 'Botas del apóstol' for each install (Tribunal only, Bloodmoon only, both).

For each install the masters and the Spanish plugins load in order and the
merged topic is built as OpenMW builds it (check_drift.Order, after
components/esm3/infoorder.hpp). The Spanish order, each info mapped to its
English partner (same id, or the refit pair of unpaired.tsv), must equal the
English merged order of 'boots of the apostle' for the same masters, with
every English info present exactly once.

  python3 scratch/20261019-eval/drift/phase2/installs.py
"""
from __future__ import annotations

import sys

sys.path.insert(0, "scripts")
sys.path.insert(0, "scratch/20261019-eval/drift/phase2")
import check_drift as cd  # noqa: E402

REFIT: dict[str, str] = {}
with open("scratch/20261019-eval/drift/phase2/dialogue/unpaired.tsv", encoding="utf-8") as handle:
    next(handle)
    for line in handle:
        c = line.rstrip("\n").split("\t")
        if c[1] == "botas del apóstol" and c[3] == "b:refit":
            REFIT[c[2]] = c[6].split("|")[1]
# the Bloodmoon plugin's copies now carry the Tribunal plugin's ids
REFIT.setdefault("2453316687458629356", "2315079573118114217")
REFIT.setdefault("9517257952310121711", "30678111231429010357")

masters = {m.name: m for m in cd.load_masters("tmp/en")}
plugins = {p: cd.load_plugin(f"src/Espanol - {p}") for p in ("Morrowind", "Tribunal", "Bloodmoon")}
INSTALLS = {
    "Tribunal only": (["Morrowind.esm", "Tribunal.esm"], ["Morrowind", "Tribunal"]),
    "Bloodmoon only": (["Morrowind.esm", "Bloodmoon.esm"], ["Morrowind", "Bloodmoon"]),
    "both": (["Morrowind.esm", "Tribunal.esm", "Bloodmoon.esm"], ["Morrowind", "Tribunal", "Bloodmoon"]),
}
bad = 0
for name, (ms, ps) in INSTALLS.items():
    en, _d = cd.merged_topics([masters[m] for m in ms])
    es, _d = cd.merged_topics([masters[m] for m in ms] + [plugins[p] for p in ps])
    want = [i["id"] for i in en["boots of the apostle"]]
    got = [REFIT.get(i["id"], i["id"]) for i in es["botas del apóstol"]]
    ok = got == want
    bad += not ok
    print(f"{name}: {len(want)} English infos, {len(got)} Spanish, "
          f"{'same order, each once' if ok else 'DIFFERS'}")
    if not ok:
        print("  en", want)
        print("  es", got)
sys.exit(1 if bad else 0)
