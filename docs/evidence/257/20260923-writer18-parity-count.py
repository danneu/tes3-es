"""Writer 18: records cell_parity.py compares one to one now that every
live Spanish copy of a key is compared (keyed_all), and what is left to the
value pass; plus the ordered-role pairs where a call's cover is empty.

Usage: python3 scratch/20260923-writer18-parity-count.py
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
    masters: Corpus = {os.path.basename(p): cp.load_json(p)
                       for p in ("tmp/en/Morrowind.json", "tmp/en/Tribunal.json",
                                 "tmp/en/Bloodmoon.json")}
    corpus: Corpus = {}
    file_master: dict[str, str] = {}
    for m in align.MASTERS:
        part = rename_cell.load_corpus([os.path.join("src", f"Espanol - {m}")])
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
    es_all = {k: live for k, rs in cp.keyed_all(corpus, renamed, file_master, refit).items()
              if (live := [(p, r) for p, r in rs if not cell_refs.deleted(r)])}
    paired = set(en_k) & set(es_all)
    multi = [k for k in paired if len(es_all[k]) > 1]
    with_vals = [k for k in multi
                 if any(cp.record_values(p, r, False) for p, r in es_all[k])
                 or cp.record_values(*en_k[k], True)]
    print(f"paired keys with 2+ live Spanish records: {len(multi)}; "
          f"with cell values: {len(with_vals)}")
    for k in sorted(with_vals):
        print("  ", k, [f"{os.path.basename(os.path.dirname(os.path.dirname(p)))} {r.get('id')}"
                        for p, r in es_all[k]])
    records = sum(1 for k in paired for p, r in es_all[k]
                  if cp.record_values(p, r, False) or cp.record_values(*en_k[k], True))
    es_p = {id(r) for k in paired for _p, r in es_all[k]}
    en_p = {id(en_k[k][1]) for k in paired}
    en_loose = sum(1 for p, rs in effective.items() for r in rs
                   if id(r) in replaced_ids and id(r) not in en_p and cp.record_values(p, r, True))
    es_loose = [(p, r) for p, rs in corpus.items() for r in rs
                if not cell_refs.deleted(r) and id(r) not in es_p
                and cp.record_values(p, r, False)]
    print(f"record pass: {records} Spanish records with cell values; "
          f"value pass {en_loose} English, {len(es_loose)} Spanish")
    for p, r in es_loose:
        print("  loose:", os.path.basename(p), r.get("type"), r.get("id"))


if __name__ == "__main__":
    main()
