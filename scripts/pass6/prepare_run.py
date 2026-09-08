"""Prepare an isolated pass 6 run; never launch the workflow or apply text.

python3 scripts/pass6/prepare_run.py run30 tr-greeting:01:07 tr-journal:01:13
Existing run directories are refused. A failed attempt is retained for inspection;
use a new run name to retry. workflow-args.json is published only on success.
"""
import argparse
import contextlib
import csv
import hashlib
import json
from pathlib import Path
import re
import shlex
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import batch
import prose_report
import variety


def write_json(path, value):
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def fingerprints(paths, root):
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(set(paths))}


def select_units(plan, ranges):
    with plan.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    by_name = {}
    for row in rows:
        name = row["unit"]
        if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*", name) or name in by_name:
            raise ValueError(f"invalid or duplicate plan unit: {name}")
        by_name[name] = row
    names = []
    for spec in ranges:
        match = re.fullmatch(r"([a-z0-9-]+):(\d+):(\d+)", spec)
        if not match:
            raise ValueError(f"expected prefix:first:last, got {spec!r}")
        prefix, first, last = match.groups()
        if len(first) != len(last) or int(first) > int(last):
            raise ValueError(f"invalid range: {spec}")
        for n in range(int(first), int(last) + 1):
            name = f"{prefix}-{n:0{len(first)}d}"
            if name not in by_name:
                raise ValueError(f"missing plan unit: {name}")
            if name in names:
                raise ValueError(f"unit selected twice: {name}")
            names.append(name)
    return [by_name[name] for name in names]


def identity(item):
    return (item["type"], str(item["id"]).lower(), item["field"],
            str(item.get("meta", {}).get("topic") or "").lower()
            if item["type"] == "DialogueInfo" else "")


def prepare(root, run, ranges, plan, brief, aligned):
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]*", run):
        raise ValueError("run name must contain only letters, digits, underscores and hyphens")
    rows = select_units(plan, ranges)
    sources = sorted(p for p in (root / "src").iterdir() if p.is_dir())
    if not sources:
        raise ValueError("no source directories")
    skips = [root / "spell-nofix.txt", root / "variety-keep.txt"]
    lexicon = root / "variety-lexicon.tsv"
    inputs = [plan, brief, aligned, lexicon, *skips,
              *sorted((root / "src").rglob("*.json"))]
    before = fingerprints(inputs, root)
    destination = root / "tmp" / "runs" / run
    destination.mkdir(parents=True, exist_ok=False)
    (destination / "reports").mkdir()
    (destination / "batches").mkdir()
    write_json(destination / "inputs.json", before)
    with (destination / "plan.tsv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), delimiter="\t")
        writer.writeheader()
        writer.writerows(rows)
    seen, inventory, chunks = {}, [], []
    with (destination / "prepare.log").open("w", encoding="utf-8") as log:
        with contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
            lines = prose_report.load_lines(list(map(str, sources)), variety.read_skip(list(map(str, skips))))
            for row in rows:
                name = row["unit"]
                selected = prose_report.select(lines, prose_report.selector_parser().parse_args(shlex.split(row["selector"])))
                report = destination / "reports" / f"{name}.tsv"
                prose_report.write_report(str(report), selected, name)
                raw = destination / "batches" / f"{name}.json"
                result = batch.main(["extract", str(report), str(raw), *map(str, sources),
                                     "--aligned", str(aligned), "--lexicon", str(lexicon),
                                     "--skip", str(skips[0]), "--skip", str(skips[1])])
                if result:
                    raise ValueError(f"extraction failed for {name}: {result}")
                items = json.loads(raw.read_text(encoding="utf-8"))
                keep = []
                for item in items:
                    key = identity(item)
                    if key in seen:
                        # Flags identify the selecting unit; all translation context
                        # must agree before one extraction can stand for another.
                        previous = {k: v for k, v in seen[key].items() if k != "flags"}
                        current = {k: v for k, v in item.items() if k != "flags"}
                        if previous != current:
                            raise ValueError(f"conflicting duplicate target: {key}")
                    else:
                        seen[key] = item
                        keep.append(item)
                unit_chunks = []
                for start in range(0, len(keep), 40):
                    path = destination / "batches" / f"{name}.{start // 40:03d}.json"
                    write_json(path, keep[start:start + 40])
                    unit_chunks.append(str(path.relative_to(root)))
                chunks.extend(unit_chunks)
                inventory.append(dict(unit=name, planned=int(row["lines"]), selected=len(selected),
                                      extracted=len(items), duplicates=len(items)-len(keep),
                                      items=len(keep), chunks=unit_chunks))
    if fingerprints(inputs, root) != before or sorted((root / "src").rglob("*.json")) != sorted(p for p in inputs if p.is_relative_to(root / "src")):
        raise ValueError("inputs changed during preparation; prepare a new run")
    summary = ["# Prepared run " + run, "", "| Unit | Planned | Selected | Extracted | Duplicates | Items | Chunks |",
               "|---|---:|---:|---:|---:|---:|---:|"]
    for row in inventory:
        summary.append(f"| {row['unit']} | {row['planned']} | {row['selected']} | {row['extracted']} | {row['duplicates']} | {row['items']} | {len(row['chunks'])} |")
    summary += ["", f"Total: {len(inventory)} units, {len(chunks)} chunks, {len(seen)} items.",
                "", "Zero-item units are explicit above and have no workflow chunks.",
                "Raw per-unit extractions are retained for inspection; only numbered chunks enter the workflow.",
                "Preparation only. Review this inventory before launching the workflow."]
    (destination / "inventory.md").write_text("\n".join(summary) + "\n", encoding="utf-8")
    write_json(destination / "inventory.json", inventory)
    # This final file is the readiness signal; no launch arguments on failure.
    write_json(destination / "workflow-args.json", dict(chunks=chunks, brief=str(brief.relative_to(root)),
                                                       what="Tribunal dialogue and journals" if all(r['unit'].startswith('tr-') for r in rows) else "pass 6 prose",
                                                       writer="opus"))
    return destination


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run")
    parser.add_argument("ranges", nargs="+", metavar="PREFIX:FIRST:LAST")
    parser.add_argument("--plan", default="scratch/20260904-prose-plan.tsv")
    parser.add_argument("--brief", default="scratch/20260904-prose-brief.md")
    args = parser.parse_args()
    try:
        # Refuse reuse and invalid selection before refreshing shared alignment.
        if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]*", args.run):
            raise ValueError("invalid run name")
        if (ROOT / "tmp" / "runs" / args.run).exists():
            raise ValueError("run directory already exists; choose a new run name")
        select_units(ROOT / args.plan, args.ranges)
        subprocess.run(["just", "align"], cwd=ROOT, check=True)
        destination = prepare(ROOT, args.run, args.ranges, ROOT / args.plan,
                              ROOT / args.brief, ROOT / "tmp/aligned.tsv")
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"prepare: {error}\n")
    print((destination / "inventory.md").read_text(encoding="utf-8"))
    print(f"Workflow arguments: {destination / 'workflow-args.json'}")


if __name__ == "__main__":
    main()
