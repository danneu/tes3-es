"""Cited work titles: quotes and case (owner rule 2026-10-19, brief.md).

python3 scratch/20261019-titles/apply.py <set> [--dry-run]

Each edit names a record (id compared case-insensitively), a field and an
exact span. Every copy of the record in every plugin is edited, and the span
must occur once in each copy; a replace-all edit replaces every occurrence,
and each copy must change. A
voiced DialogueInfo (sound_path a key of voice/provenance.json) or a record in
spell-nofix.txt / variety-keep.txt stops the run before anything is written.
Run from the repo root.
"""
from __future__ import annotations

import csv
import glob
import json
import os
import sys
from typing import Any

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, "scripts")
import rename_cell  # noqa: E402

# (field, old, new, replace_all)
Edit = tuple[str, str, str, bool]

Q = '"'


def q(s: str) -> str:
    return Q + s + Q


def findings_edits(groups_out: set[str], verdicts: set[str],
                   ids_in: set[str] | None = None) -> dict[str, list[Edit]]:
    """Edits taken from findings.tsv rows, current -> proposed, split on ' ... '."""
    out: dict[str, list[Edit]] = {}
    with open(os.path.join(HERE, "findings.tsv"), encoding="utf-8") as f:
        rows = list(csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
    for row in rows[1:]:
        group, rtype, rid, verdict, cur, new = row[:6]
        if group in groups_out:
            continue
        if not (verdict in verdicts or (ids_in and rid in ids_in)):
            continue
        if rtype not in ("DialogueInfo", "Book"):
            continue
        cur = cur.replace('\\"', '"')
        new = new.replace('\\"', '"')
        olds, news = cur.split(" ... "), new.split(" ... ")
        assert len(olds) == len(news), (rid, cur, new)
        for o, n in zip(olds, news):
            if o != n:
                out.setdefault(rid.lower(), []).append(("text", o, n, False))
    return out


KAGRENAC = [
    "1131224627208315493", "11608262112405915076", "1178226943322409071",
    "1246726461338024716", "1302815713280699658", "146715092567610044",
    "14822647249226838", "1826012570144795897", "19308297451500115388",
    "198538714199875256", "23299862174328418", "24468292803119319792",
    "261302534280554131", "2706411353405811543", "29696248251241315591",
    "31123226972147412041", "3941129251677917359", "49518080159006466",
    "522617362283137940", "67772165342107496", "678691301388722624",
]


def set_quotes() -> dict[str, list[Edit]]:
    """Commit 1: quotes and case of cited titles."""
    edits = findings_edits(
        groups_out={"wolf-queen", "name-field"},
        verdicts={"fix-quote", "fix-case", "fix-several"},
        # owner answers 2 (hospitality) and 5 (Trebonius)
        ids_in={"13194126731042028920", "16937286552559714346",
                "29299247321543331428", "297834839313865098",
                "3013649882822521546", "25870222012130220462"},
    )

    # already quoted in src since the audit
    del edits["289922690152114837"]

    def add(rid: str, *es: Edit) -> None:
        edits.setdefault(rid.lower(), []).extend(es)

    # 1. Kagrenac: both books quoted wherever named.
    for rid in KAGRENAC:
        add(rid,
            ("text", "Libro de planos de Kagrenac", q("Libro de planos de Kagrenac"), True),
            ("text", "Diarios de Kagrenac", q("Diarios de Kagrenac"), True))
    # 8. "Enciclopedia tamriélica", quoted every time.
    add("BookSkill_Alteration2",
        ("text", q("Enciclopedia Tamrielica"), q("Enciclopedia tamriélica"), False),
        ("text", "el autor de la Enciclopedia Tamrielica no",
         "el autor de la " + q("Enciclopedia tamriélica") + " no", False),
        ("text", "le atribuye la Enciclopedia Tamrielica.",
         "le atribuye la " + q("Enciclopedia tamriélica") + ".", False))
    # 9. Foreign-language titles quoted (BookSkill_Acrobatics2 is keep-listed: by hand).
    add("BookSkill_Block3",
        ("text", "del Mnoriad Pley Bar —", "del " + q("Mnoriad Pley Bar") + " —", False))
    add("BookSkill_Marksman2",
        ("text", "del Mnoriad Pley Bar!", "del " + q("Mnoriad Pley Bar") + "!", False),
        ("text", "comentar el Mnoriad Pley Bar contigo",
         "comentar el " + q("Mnoriad Pley Bar") + " contigo", False),
        ("text", "del Dirith Yalmillhiad,", "del " + q("Dirith Yalmillhiad") + ",", False))
    # 10. Laws and charters: capitals, no quotes.
    add("bk_charterFG", ("text", "de la " + q("Ley de Gremios") + ",", "de la Ley de Gremios,", False))
    add("bk_charterMG", ("text", "la " + q("Ley de Gremios") + " del", "la Ley de Gremios del", False))
    # GUIDELINES "Text": double straight quotes.
    for rid in ("1910120722584628677", "244499154941416119"):
        add(rid, ("text", "'Diez-Lenguas' Weerhat", q("Diez-Lenguas") + " Weerhat", False))
    # 353 carried into Sharn's notes: the first lost prophecy, quoted.
    add("bk_a1_4_sharnsnotes",
        ("text", "1. Las profecías perdidas;", "1. " + q("Las profecías perdidas") + ";", False))
    return edits


BATALLA = [
    "bk_LivesOfTheSaints", "bk_kagrenac'stools", "bk_progressoftruth",
    "bk_thelostprophecy", "bk_truenoblescode", "bk_varietiesoffaithintheempire",
    "48238562911418558", "459222000158679760", "216721445320147114",
    "2365823626664218951", "212471216573617578", "504125928133917270",
    "2156964222409329158", "1497688451384520638", "1395913454201027333",
    "1837713970119754289", "81201166155028465",
]
HERRAMIENTAS = [
    "bk_Dagoth_Urs_Plans", "2948629458220838025", "8704252122978780",
    "243064262981328393", "1715821388983222209", "208841563915171444",
    "2272040503210818856", "24320163261010028218", "2026430241122548226",
    "1329533641873422492",
]
WOLF_QUEEN = [
    "bookskill_security2", "bookskill_hand to hand2", "bookskill_illusion1",
    "bookskill_mercantile2", "bookskill_speechcraft2", "bookskill_sneak1",
    "bookskill_speechcraft4", "bookskill_enchant2", "bookskill_speechcraft1",
]


def set_names() -> dict[str, list[Edit]]:
    """Commit 2: names. bk_vivec_no_murder and bk_vivecs_plan are keep-listed: by hand."""
    edits: dict[str, list[Edit]] = {}

    def add(rid: str, *es: Edit) -> None:
        edits.setdefault(rid.lower(), []).extend(es)

    for rid in BATALLA:
        add(rid, ("text", "la Batalla de la Montaña Roja", "la batalla de la Montaña Roja", True))
    for rid in HERRAMIENTAS:
        add(rid, ("text", "herramientas de Kagrenac", "Herramientas de Kagrenac", True))
    for rid in WOLF_QUEEN:
        add(rid, ("name", "reina loba", "Reina Loba", False),
            ("text", "reina loba", "Reina Loba", False))
    add("bk_NoteFromJ'Zhirr", ("name", "Nota de J'zhirr", "Nota de J'Zhirr", False))
    return edits


def set_jzhirr() -> dict[str, list[Edit]]:
    """Follow-up: J'Zhirr takes the Npc record's spelling (304(4))."""
    edits: dict[str, list[Edit]] = {}
    edits["key_j'zhirr"] = [("name", "Llave de J'zhirr", "Llave de J'Zhirr", False)]
    for rid in ("19521152372291710481", "274292533383316844", "29246122175967962"):
        edits[rid] = [("text", "J'zhirr", "J'Zhirr", False)]
    return edits


def set_weerhat() -> dict[str, list[Edit]]:
    """Revert: DECISIONS 333 keeps the Npc's single-quoted name in the journals."""
    return {rid: [("text", q("Diez-Lenguas") + " Weerhat", "'Diez-Lenguas' Weerhat", False)]
            for rid in ("1910120722584628677", "244499154941416119")}


SETS = {"quotes": set_quotes, "names": set_names, "jzhirr": set_jzhirr,
        "weerhat": set_weerhat}


def norm_sound(p: str) -> str:
    p = p.replace("\\", "/").lower()
    return p[3:] if p.startswith("vo/") else p


def keep_ids() -> set[str]:
    out: set[str] = set()
    for name in ("spell-nofix.txt", "variety-keep.txt"):
        with open(name, encoding="utf-8") as f:
            for line in f:
                line = line.split("#", 1)[0].strip()
                if line:
                    out.add(line.split("\t")[0].split(":", 1)[1].lower())
    return out


def main() -> None:
    which, dry = sys.argv[1], "--dry-run" in sys.argv
    edits = SETS[which]()
    with open("voice/provenance.json", encoding="utf-8") as f:
        prov = {norm_sound(k) for k in json.load(f)}
    keep = keep_ids()
    bad = sorted(k for k in edits if k in keep)
    assert not bad, f"keep-listed, edit by hand: {bad}"
    done: dict[str, int] = {}
    voiced: list[str] = []
    errors: list[str] = []
    writes: list[tuple[str, list[dict[str, Any]]]] = []
    for path in sorted(glob.glob("src/*/*.json") + glob.glob("src/*/*/*.json")):
        with open(path, encoding="utf-8") as f:
            recs: list[dict[str, Any]] = json.load(f)
        dirty = False
        for rec in recs:
            if rec.get("type") not in ("DialogueInfo", "Book", "MiscItem"):
                continue
            key = str(rec.get("id")).lower()
            if key not in edits:
                continue
            sp = rec.get("sound_path") or ""
            if sp and norm_sound(sp) in prov:
                voiced.append(key)
                continue
            before = json.dumps(rec, ensure_ascii=False)
            for field, old, new, every in edits[key]:
                n = rec[field].count(old)
                if not ((n >= 0) if every else (n == 1)):
                    errors.append(f"{path}: {key}: {old!r} occurs {n} times")
                rec[field] = rec[field].replace(old, new)
            if json.dumps(rec, ensure_ascii=False) == before:
                errors.append(f"{path}: {key}: unchanged")
            done[key] = done.get(key, 0) + 1
            dirty = True
        if dirty:
            writes.append((path, recs))
    for e in errors:
        print(e)
    assert not errors, f"{len(errors)} span errors"
    assert not voiced, f"voiced: {sorted(set(voiced))}"
    missing = set(edits) - set(done)
    assert not missing, f"not found: {sorted(missing)}"
    if not dry:
        for path, recs in writes:
            rename_cell.dump(recs, path)
    print(f"records {len(done)}, copies {sum(done.values())}, files {len(writes)}"
          f"{' (dry run)' if dry else ''}")
    for k, v in sorted(done.items()):
        if v > 1:
            print(f"  {k}: {v} copies")


if __name__ == "__main__":
    main()
