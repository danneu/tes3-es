"""Writer 17: how many records cell_parity.py compares one to one, and how
many it leaves to the value pass, with and without refit_keys.

Usage: python3 scratch/20260923-writer17-parity-count.py [src root]
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, "scripts")
import align  # noqa: E402
import cell_parity as cp  # noqa: E402
import cell_refs  # noqa: E402
import rename_cell  # noqa: E402
import topics  # noqa: E402

Corpus = dict[str, list[cp.Record]]


def main() -> None:
    root = sys.argv[1] if len(sys.argv) > 1 else "src"
    masters: Corpus = {os.path.basename(p): cp.load_json(p)
                       for p in ("tmp/en/Morrowind.json", "tmp/en/Tribunal.json",
                                 "tmp/en/Bloodmoon.json")}
    corpus: Corpus = {}
    file_master: dict[str, str] = {}
    for m in align.MASTERS:
        d = os.path.join(root, f"Espanol - {m}")
        part = rename_cell.load_corpus([d])
        corpus.update(part)
        file_master.update(dict.fromkeys(part, m))
    reg = topics.read_registry("topics.tsv")
    renamed = cp.topic_map(reg)
    effective = cell_refs.unreplaced(masters, {})
    running = cell_refs.unreplaced(masters, corpus)
    left = {id(r) for rs in running.values() for r in rs}
    replaced_ids = {id(r) for rs in effective.values() for r in rs if id(r) not in left}
    en_k = {k: v for k, v in cp.keyed(masters).items() if id(v[1]) in replaced_ids}
    refit = cp.refit_keys(masters, corpus, reg, file_master)
    en_ids = {str(r.get("id", "")).lower() for rs in masters.values() for r in rs
              if r.get("type") == "DialogueInfo"}
    new_ids = [r for p, rs in corpus.items() for r in rs
               if r.get("type") == "DialogueInfo" and not cell_refs.deleted(r)
               and str(r.get("id", "")).lower() not in en_ids and cp.record_values(p, r, False)]
    print(f"Spanish infos with cell values and an id no English info has: {len(new_ids)}")
    print(f"  of them keyed by refit_keys: {sum(id(r) in refit for r in new_ids)}")
    print(f"refit_keys entries in all: {len(refit)}")
    for label, fit in (("before", None), ("after", refit)):
        es_k = {k: v for k, v in cp.keyed(corpus, renamed, file_master, fit).items()
                if not cell_refs.deleted(v[1])}
        paired = set(en_k) & set(es_k)
        with_vals = sum(1 for k in paired if cp.record_values(*en_k[k], True)
                        or cp.record_values(*es_k[k], False))
        en_p = {id(en_k[k][1]) for k in paired}
        es_p = {id(es_k[k][1]) for k in paired}
        en_loose = sum(1 for p, rs in effective.items() for r in rs
                       if id(r) in replaced_ids and id(r) not in en_p and cp.record_values(p, r, True))
        es_loose = sum(1 for p, rs in corpus.items() for r in rs
                       if not cell_refs.deleted(r) and id(r) not in es_p
                       and cp.record_values(p, r, False))
        print(f"{label}: record pass {with_vals} records with cell values; "
              f"value pass {en_loose} English, {es_loose} Spanish")
    missed = [r for r in new_ids if id(r) not in refit]
    for r in missed:
        print("  not refit:", r.get("id"), r.get("speaker_cell"), r.get("speaker_id"))


if __name__ == "__main__":
    main()
