#!/usr/bin/env python3
"""Apply the verifier's CLEAR and LINK spans (verified.json) to src/.

Usage:
    fix.py report <out.tsv> [selection]
        A variety-format report (type, id, field, category, match, snippet)
        naming every target record, the entry's own and its twins', for
        `just batch-extract`. Prints the targets it cannot place (span not
        found exactly once, record missing, voiced, keep-listed, L10n/Ini).
    fix.py fill <extracted.json> <out.json> [selection] [--extras <json>]
        Sets each extracted item's es_new by replacing every selected span
        exactly once in its "es", failing loudly otherwise. --extras maps
        "Type:id" to keys merged into the item (links_new, unprotect, note,
        es_new overrides of whole spans as {"spans": [[old, new]]}).
    fix.py gmst <plugin_dir> <id> <old> <new>
        Rewrites one String GameSetting value in a plugin tree: the value
        must equal <old> exactly; the file is rewritten in split.py format.

Selection options:
    --verdicts CLEAR,LINK   (default CLEAR)
    --skip-kind BUILD       (repeatable)
    --skip-id <id>          (repeatable; drops the entry and its twins)
    --only-id <id>          (repeatable; keeps only these entries)
"""

import argparse
import json
import os
import sys
from collections.abc import Iterable, Sequence
from typing import Any

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import batch  # noqa: E402
import rename_cell  # noqa: E402

VERIFIED = os.path.join(HERE, "verified.json")
SRC = os.path.join(ROOT, "src")
NOT_SRC = {"L10n"}

Key = tuple[str, str]  # (type, lowercased id)


class Target:
    def __init__(self, rtype: str, rid: str, field: str) -> None:
        self.rtype = rtype
        self.rid = rid
        self.field = field
        self.spans: list[tuple[str, str]] = []
        self.sources: list[str] = []

    def add(self, old: str, new: str, source: str) -> None:
        if (old, new) not in self.spans:
            self.spans.append((old, new))
        if source not in self.sources:
            self.sources.append(source)


def select(args: argparse.Namespace) -> dict[Key, Target]:
    with open(VERIFIED, encoding="utf-8") as f:
        entries: list[dict[str, Any]] = json.load(f)
    verdicts = set(args.verdicts.split(","))
    skip_kind = set(args.skip_kind or [])
    skip_id = {i.lower() for i in (args.skip_id or [])}
    only_id = {i.lower() for i in (args.only_id or [])}
    out: dict[Key, Target] = {}
    chosen = [e for e in entries
              if e["verdict"] in verdicts and e["kind"] not in skip_kind
              and e["id"].lower() not in skip_id
              and (not only_id or e["id"].lower() in only_id)]
    # A record with an entry of its own takes only its own spans: a pattern
    # entry lists its siblings as twins, and each sibling's span differs.
    own = {(e["type"], e["id"].lower()) for e in entries
           if e["verdict"] in verdicts and e["kind"] not in skip_kind}
    for twin_pass in (False, True):
        for e in chosen:
            refs = ([(t["type"], t["id"]) for t in e["twins"]] if twin_pass
                    else [(e["type"], e["id"])])
            for rtype, rid in refs:
                key = (rtype, rid.lower())
                if twin_pass and key in own:
                    continue
                field = e["field"] if rtype == e["type"] else "text"
                tgt = out.setdefault(key, Target(rtype, rid, field))
                if tgt.field != field:
                    sys.exit(f"fix: {rtype}:{rid} has two fields")
                tgt.add(e["old"], e["new"],
                        f"{e['verdict']} {e['type']}:{e['id']}")
    return out


def apply_spans(text: str, spans: Sequence[tuple[str, str]], where: str) -> str:
    for old, new in spans:
        n = text.count(old)
        if n != 1:
            raise SystemExit(f"fix: {where}: {old!r} occurs {n} times")
        text = text.replace(old, new)
    return text


def keep_listed() -> set[str]:
    ids: set[str] = set()
    for name in ("spell-nofix.txt", "variety-keep.txt"):
        with open(os.path.join(ROOT, name), encoding="utf-8") as f:
            for line in f:
                line = line.split("#", 1)[0].strip()
                if line:
                    ids.add(line.split()[0].lower())
    return ids


def voiced_paths() -> set[str]:
    with open(os.path.join(ROOT, "voice", "provenance.json"), encoding="utf-8") as f:
        keys = json.load(f)
    return {os.path.splitext(k.replace("\\", "/").lower())[0] for k in keys}


def norm_sound(path: str) -> str:
    p = path.replace("\\", "/").lower()
    if p.startswith("vo/"):
        p = p[3:]
    return os.path.splitext(p)[0]


def src_dirs() -> list[str]:
    return [os.path.join(ROOT, "ini")] + sorted(os.path.join(SRC, d) for d in os.listdir(SRC)
                  if os.path.isdir(os.path.join(SRC, d)))


def report(args: argparse.Namespace) -> int:
    targets = select(args)
    keep = keep_listed()
    voiced = voiced_paths()
    found: dict[Key, list[tuple[str, str | None, dict[str, Any]]]] = {}
    for path, topic, rec in batch.load_src(src_dirs()):
        key = batch.rec_key(rec)
        if key in targets and "DELETED" not in str(rec.get("flags", "")):
            found.setdefault(key, []).append((path, topic, rec))
    problems = 0
    rows: list[str] = []
    for key, tgt in targets.items():
        where = f"{tgt.rtype}:{tgt.rid}"
        if tgt.rtype in NOT_SRC:
            print(f"manual {where}: {tgt.spans}")
            continue
        copies = found.get(key, [])
        if not copies:
            print(f"PROBLEM missing {where}")
            problems += 1
            continue
        if f"{tgt.rtype}:{tgt.rid}".lower() in keep:
            print(f"PROBLEM keep-listed {where}")
            problems += 1
        topics = {str(t or "").lower() for _, t, _ in copies}
        if tgt.rtype == "DialogueInfo" and len(topics) > 1:
            print(f"PROBLEM reused id {where} in {topics}")
            problems += 1
        for path, _topic, rec in copies:
            snd = str(rec.get("sound_path") or "")
            if snd:
                tag = "VOICED" if norm_sound(snd) in voiced else "sound"
                print(f"PROBLEM {tag} {where} {snd}")
                problems += 1
            text = batch.get_field(rec, tgt.field)
            if text is None:
                print(f"PROBLEM no field {tgt.field} {where} {path}")
                problems += 1
                continue
            for old, _new in tgt.spans:
                n = text.count(old)
                if n != 1:
                    print(f"PROBLEM {where} {os.path.relpath(path, ROOT)}: "
                          f"{old!r} occurs {n} times")
                    problems += 1
        match = tgt.spans[0][0].replace("\t", " ").replace("\n", " ")
        rows.append(f"{tgt.rtype}\t{tgt.rid}\t{tgt.field}\teval\t{match}\t")
    with open(args.out, "w", encoding="utf-8") as f:
        f.write("type\tid\tfield\tcategory\tmatch\tsnippet\n")
        f.writelines(r + "\n" for r in rows)
    print(f"fix: {len(rows)} targets -> {args.out}; {problems} problems")
    return 1 if problems else 0


def fill(args: argparse.Namespace) -> int:
    targets = select(args)
    extras: dict[str, dict[str, Any]] = {}
    if args.extras:
        with open(args.extras, encoding="utf-8") as f:
            extras = {k.lower(): v for k, v in json.load(f).items()}
    with open(args.batch, encoding="utf-8") as f:
        items: list[dict[str, Any]] = json.load(f)
    seen: set[Key] = set()
    for item in items:
        key = (item["type"], item["id"].lower())
        if key in seen:
            sys.exit(f"fix: {key} extracted twice")
        seen.add(key)
        where = f"{item['type']}:{item['id']}"
        extra = dict(extras.get(where.lower(), {}))
        # A ripple line with no verified entry of its own carries its spans
        # in the extras file.
        tgt = targets.get(key) or Target(item["type"], item["id"], item["field"])
        if key not in targets:
            tgt.sources.append(f"ripple {extra.get('ripple', '')}".strip())
        extra.pop("ripple", None)
        spans = [tuple(s) for s in extra.pop("spans", [])] or tgt.spans
        if not spans:
            sys.exit(f"fix: {where}: no spans")
        texts = item.get("meta", {}).get("copy_texts") or [item["es"]]
        results = {apply_spans(t, spans, where) for t in texts}
        if len(results) != 1:
            sys.exit(f"fix: {where}: copies disagree after the spans")
        item["es_new"] = results.pop()
        item["note"] = "; ".join(tgt.sources)
        item.update(extra)
    wanted = {k for k, t in targets.items() if t.rtype not in NOT_SRC}
    gaps = wanted - seen
    for k in sorted(gaps):
        print(f"fix: not extracted {k[0]}:{k[1]}")
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(f"fix: {len(items)} items -> {args.out}")
    return 1 if gaps else 0


def gmst(args: argparse.Namespace) -> int:
    hits = 0
    for name in sorted(os.listdir(args.plugin_dir)):
        path = os.path.join(args.plugin_dir, name)
        if not name.endswith(".json") or os.path.isdir(path):
            continue
        with open(path, encoding="utf-8") as f:
            recs: list[dict[str, Any]] = json.load(f)
        changed = False
        for rec in recs:
            if rec.get("type") == "GameSetting" and rec.get("id") == args.id:
                v = rec["value"]
                if v.get("type") != "String" or v.get("data") != args.old:
                    sys.exit(f"fix: {args.id} in {path} is {v!r}, not {args.old!r}")
                v["data"] = args.new
                hits += 1
                changed = True
        if changed:
            rename_cell.dump(recs, path)
    if hits != 1:
        sys.exit(f"fix: {args.id} found {hits} times")
    print(f"fix: {args.id} {args.old!r} -> {args.new!r}")
    return 0


def main(argv: Iterable[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("report", "fill"):
        s = sub.add_parser(name)
        if name == "report":
            s.add_argument("out")
        else:
            s.add_argument("batch")
            s.add_argument("out")
            s.add_argument("--extras")
        s.add_argument("--verdicts", default="CLEAR")
        s.add_argument("--skip-kind", action="append")
        s.add_argument("--skip-id", action="append")
        s.add_argument("--only-id", action="append")
    g = sub.add_parser("gmst")
    for a in ("plugin_dir", "id", "old", "new"):
        g.add_argument(a)
    args = p.parse_args(list(argv) if argv is not None else None)
    return {"report": report, "fill": fill, "gmst": gmst}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
