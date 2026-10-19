"""Count the records cell_parity.py compares per record, with and without topics.tsv pairing."""

from __future__ import annotations

import os
import sys

sys.path.insert(0, "scripts")
import cell_parity as cp  # noqa: E402
import cell_refs  # noqa: E402
import rename_cell  # noqa: E402
import topics  # noqa: E402

Corpus = dict[str, list[cp.Record]]


def counts(masters: Corpus, corpus: Corpus, renamed: dict[str, str]) -> tuple[int, int, int]:
    effective = cell_refs.unreplaced(masters, {})
    running = cell_refs.unreplaced(masters, corpus)
    left = {id(r) for rs in running.values() for r in rs}
    replaced_ids = {id(r) for rs in effective.values() for r in rs if id(r) not in left}
    en_k = {k: v for k, v in cp.keyed(masters).items() if id(v[1]) in replaced_ids}
    es_k = {k: v for k, v in cp.keyed(corpus, renamed).items() if not cell_refs.deleted(v[1])}
    paired = set(en_k) & set(es_k)
    with_values = [k for k in paired
                   if cp.record_values(*en_k[k], english=True) or cp.record_values(*es_k[k], english=False)]
    en_ids = {id(en_k[k][1]) for k in paired}
    es_ids = {id(es_k[k][1]) for k in paired}
    en_loose = sum(1 for p, rs in effective.items() for r in rs
                   if id(r) in replaced_ids and id(r) not in en_ids and cp.record_values(p, r, True))
    es_loose = sum(1 for p, rs in corpus.items() for r in rs
                   if not cell_refs.deleted(r) and id(r) not in es_ids and cp.record_values(p, r, False))
    return len(with_values), en_loose, es_loose


def main() -> None:
    masters = {os.path.basename(p): cp.load_json(p)
               for p in ("tmp/en/Morrowind.json", "tmp/en/Tribunal.json", "tmp/en/Bloodmoon.json")}
    corpus = rename_cell.load_corpus(["src/Espanol - Morrowind", "src/Espanol - Tribunal",
                                      "src/Espanol - Bloodmoon"])
    renamed = cp.topic_map(topics.read_registry("topics.tsv"))
    print("one-to-one renamed topics:", sum(1 for (_, s), e in renamed.items() if s != e))
    for name, m in (("before", {}), ("after", renamed)):
        rec, en, es = counts(masters, corpus, m)
        print(f"{name}: record pass {rec}; value pass English {en}, Spanish {es}")


if __name__ == "__main__":
    main()
