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
from typing import Any, Iterable

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import batch
import prose_report
import variety
import run_coverage as coverage


JsonObject = dict[str, Any]
Target = tuple[str, str, str, str]


def write_json(path: Path, value: Any) -> None:
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def fingerprints(paths: Iterable[Path], root: Path) -> dict[str, str]:
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(set(paths))}


def select_units(plan: Path, ranges: list[str]) -> list[dict[str, str]]:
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


def identity(item: JsonObject) -> Target:
    return (item["type"], str(item["id"]).lower(), item["field"],
            str(item.get("meta", {}).get("topic") or "").lower()
            if item["type"] == "DialogueInfo" else "")


def read_companions(path: Path | None) -> list[JsonObject]:
    if path is None:
        return []
    requests = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(requests, list) or not requests:
        raise ValueError("companions must be a nonempty JSON array")
    seen: set[Target] = set()
    for request in requests:
        if not isinstance(request, dict) or set(request) - {"type", "id", "field", "topic", "reason", "scope"}:
            raise ValueError("invalid companion fields")
        if request.get("type") not in ("DialogueInfo", "Book") or request.get("field") != "text" or request.get("scope", "core") != "core":
            raise ValueError("companions support only core DialogueInfo.text and Book.text")
        for field in ("id", "reason"):
            if not isinstance(request.get(field), str) or not request[field].strip():
                raise ValueError(f"companion needs {field}")
        topic = request.get("topic")
        if request["type"] == "DialogueInfo":
            if not isinstance(topic, str) or not topic.strip():
                raise ValueError("DialogueInfo companion needs an exact topic")
        elif "topic" in request:
            raise ValueError("Book companion cannot have a topic")
        if any(char in request["id"] + str(topic or "") for char in "\r\n\t"):
            raise ValueError("companion identity cannot contain tabs or newlines")
        key = identity(dict(request, meta={"topic": topic}))
        if key in seen:
            raise ValueError(f"duplicate companion: {key}")
        seen.add(key)
    return requests


def extract_companions(destination: Path, requests: list[JsonObject], sources: list[Path],
                       aligned: Path, lexicon: Path, skips: list[Path],
                       seen: dict[Target, JsonObject]) -> list[JsonObject]:
    report = destination / "reports/companions.tsv"
    with report.open("w", encoding="utf-8", newline="") as stream:
        # batch.read_report splits literal TSV fields, not CSV-quoted values.
        # Identity validation above excludes tabs/newlines; quotes are literal.
        stream.write("type\tid\tfield\tcategory\tmatch\tsnippet\n")
        for request in requests:
            stream.write("\t".join([request["type"], request["id"], "text", "prose", "companion", ""]) + "\n")
    raw = destination / "batches/companions.json"
    result = batch.main(["extract", str(report), str(raw), *map(str, sources),
                         "--aligned", str(aligned), "--lexicon", str(lexicon),
                         "--skip", str(skips[0]), "--skip", str(skips[1])])
    if result:
        raise ValueError(f"companion extraction failed: {result}")
    extracted: list[JsonObject] = json.loads(raw.read_text(encoding="utf-8"))
    selected: list[JsonObject] = []
    for request in requests:
        key = identity(dict(request, meta={"topic": request.get("topic")}))
        matches = [item for item in extracted if identity(item) == key]
        if len(matches) != 1:
            raise ValueError(f"missing, deleted or protected companion: {key}")
        item = matches[0]
        if item.get("meta", {}).get("copies_disagree"):
            raise ValueError(f"conflicting source copies for companion: {key}")
        if key in seen:
            if {k: v for k, v in seen[key].items() if k != "flags"} != {k: v for k, v in item.items() if k != "flags"}:
                raise ValueError(f"conflicting duplicate companion: {key}")
        else:
            selected.append(item)
            seen[key] = item
    return selected


def prepare(root: Path, run: str, ranges: list[str], plan: Path, brief: Path,
            aligned: Path, companions: Path | None = None) -> Path:
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]*", run):
        raise ValueError("run name must contain only letters, digits, underscores and hyphens")
    rows = select_units(plan, ranges)
    requests = read_companions(companions)
    sources = sorted(p for p in (root / "src").iterdir() if p.is_dir())
    if not sources:
        raise ValueError("no source directories")
    skips = [root / "spell-nofix.txt", root / "variety-keep.txt"]
    lexicon = root / "variety-lexicon.tsv"
    inputs = [plan, brief, aligned, lexicon, *skips,
              *sorted((root / "src").rglob("*.json"))]
    if companions is not None:
        inputs.append(companions)
    before = fingerprints(inputs, root)
    # Select against the captured plan, just as companion requests are reread
    # below. An intervening change must fail before readiness is published.
    rows = select_units(plan, ranges)
    # Read the manifest against the captured basis; a later edit fails the
    # final fingerprint check rather than changing the advertised scope.
    requests = read_companions(companions)
    destination = root / "tmp" / "runs" / run
    destination.mkdir(parents=True, exist_ok=False)
    (destination / "reports").mkdir()
    (destination / "batches").mkdir()
    write_json(destination / "inputs.json", before)
    with (destination / "plan.tsv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), delimiter="\t")
        writer.writeheader()
        writer.writerows(rows)
    seen: dict[Target, JsonObject] = {}
    inventory: list[JsonObject] = []
    covered_units: list[JsonObject] = []
    coverage_inputs: list[Path] = []
    chunks: list[str] = []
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
                covered_units.append(dict(row=row, extraction=coverage.ref(raw),
                                          targets=[list(coverage.target(item)) for item in items]))
                coverage_inputs.append(raw)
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
            companion_chunks: list[str] = []
            companion_items = extract_companions(destination, requests, sources, aligned, lexicon, skips, seen) if requests else []
            for start in range(0, len(companion_items), 40):
                path = destination / "batches" / f"companions.{start // 40:03d}.json"
                write_json(path, companion_items[start:start + 40])
                companion_chunks.append(str(path.relative_to(root)))
            chunks.extend(companion_chunks)
    if fingerprints(inputs, root) != before or sorted((root / "src").rglob("*.json")) != sorted(p for p in inputs if p.is_relative_to(root / "src")):
        raise ValueError("inputs changed during preparation; prepare a new run")
    summary = ["# Prepared run " + run, "", "| Unit | Planned | Selected | Extracted | Duplicates | Items | Chunks |",
               "|---|---:|---:|---:|---:|---:|---:|"]
    for row in inventory:
        summary.append(f"| {row['unit']} | {row['planned']} | {row['selected']} | {row['extracted']} | {row['duplicates']} | {row['items']} | {len(row['chunks'])} |")
    if requests:
        write_json(destination / "companions.json", dict(requests=requests, items=len(companion_items),
                   duplicates=len(requests)-len(companion_items), chunks=companion_chunks))
        summary += ["", f"Companions: {len(requests)} requested, {len(companion_items)} added, "
                    f"{len(requests)-len(companion_items)} already in selected units, {len(companion_chunks)} chunks.",
                    "Companions earn no frozen-unit credit. Every added target needs writing and independent verification."]
        for request in requests:
            label = f"{request['type']}:{request['id']}" + (f" (topic {request['topic']})" if request.get('topic') else '')
            summary.append(f"- {label}: {' '.join(request['reason'].split())}")
    summary += ["", f"Total: {len(inventory)} units, {len(chunks)} chunks, {len(seen)} items.",
                "", "Zero-item units are explicit above and have no workflow chunks.",
                "Raw per-unit extractions are retained for inspection; only numbered chunks enter the workflow.",
                "Preparation only. Review this inventory before launching the workflow."]
    (destination / "inventory.md").write_text("\n".join(summary) + "\n", encoding="utf-8")
    write_json(destination / "inventory.json", inventory)
    covered: JsonObject = dict(version=1, plan=dict(path=str(plan.resolve()),
                              sha256=before[str(plan.relative_to(root))]), units=covered_units)
    if companions is not None:
        companion_raw = destination / 'batches/companions.json'
        covered['companions'] = dict(manifest=coverage.ref(companions),
                                      extraction=coverage.ref(companion_raw),
                                      targets=[list(coverage.target(request)) for request in requests])
        coverage_inputs.append(companion_raw)
    coverage_path = destination / 'coverage.json'
    write_json(coverage_path, covered)
    coverage_inputs.append(coverage_path)
    bound = dict(before, **fingerprints(coverage_inputs, root))
    coverage.inspect(root, coverage.ref(coverage_path),
                     [coverage.target(item) for item in seen.values()],
                     {str((root / p).resolve()): h for p, h in bound.items()})
    if fingerprints(inputs, root) != before:
        raise ValueError('inputs changed during preparation; prepare a new run')
    write_json(destination / 'inputs.json', bound)
    # This final file is the readiness signal; no launch arguments on failure.
    write_json(destination / "workflow-args.json", dict(chunks=chunks, brief=str(brief.relative_to(root)),
                                                       preparation_version=2,
                                                       coverage=str(coverage_path.relative_to(root)),
                                                       what="Tribunal dialogue and journals" if all(r['unit'].startswith('tr-') for r in rows) else "pass 6 prose",
                                                       writer="opus"))
    return destination


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run")
    parser.add_argument("ranges", nargs="+", metavar="PREFIX:FIRST:LAST")
    parser.add_argument("--plan", default="scratch/20260904-prose-plan.tsv")
    parser.add_argument("--brief", default="scratch/20260904-prose-brief.md")
    parser.add_argument("--companions", type=Path, help="explicit companion targets and reasons; prepare a new run before review")
    args = parser.parse_args()
    try:
        # Refuse reuse and invalid selection before refreshing shared alignment.
        if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]*", args.run):
            raise ValueError("invalid run name")
        if (ROOT / "tmp" / "runs" / args.run).exists():
            raise ValueError("run directory already exists; choose a new run name")
        select_units(ROOT / args.plan, args.ranges)
        companions = ROOT / args.companions if args.companions else None
        read_companions(companions)
        subprocess.run(["just", "align"], cwd=ROOT, check=True)
        destination = prepare(ROOT, args.run, args.ranges, ROOT / args.plan,
                              ROOT / args.brief, ROOT / "tmp/aligned.tsv", companions)
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"prepare: {error}\n")
    print((destination / "inventory.md").read_text(encoding="utf-8"))
    print(f"Workflow arguments: {destination / 'workflow-args.json'}")


if __name__ == "__main__":
    main()
