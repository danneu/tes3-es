"""Collect saved Workflow verifier results without launching or applying anything.

Uses the workflow record's exact chunk list and its journal, rather than globbing
batch files or trusting the workflow's aggregate totals. Output is an immutable
collection snapshot, not an approval to apply translations.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

from prepare_run import ROOT, write_json


def normalized(path, root):
    if not isinstance(path, str) or not path:
        raise ValueError("expected a nonempty artifact path")
    p = Path(path)
    return str((p if p.is_absolute() else root / p).resolve())


def collect(root, workflow, journal, destination):
    workflow_bytes, journal_bytes = workflow.read_bytes(), journal.read_bytes()
    saved = json.loads(workflow_bytes)
    args = saved['args']
    if isinstance(args, str):
        args = json.loads(args)
    chunks = args['chunks']
    if not isinstance(chunks, list) or not chunks:
        raise ValueError("workflow must declare a nonempty chunk list")
    expected = {}
    for chunk in chunks:
        path = normalized(chunk, root)
        if not path.endswith('.json'):
            raise ValueError(f"chunk is not JSON: {chunk}")
        verified = path[:-5] + '.verified.json'
        if verified in expected:
            raise ValueError(f"duplicate workflow chunk: {chunk}")
        expected[verified] = chunk

    # A resumed attempt supersedes earlier events for its cache key. A started
    # or failed attempt is not a successful verifier result, even if a file exists.
    latest, partial_tail = {}, False
    lines = journal_bytes.splitlines(keepends=True)
    for index, line in enumerate(lines):
        try:
            event = json.loads(line)
        except ValueError:
            if index == len(lines)-1 and not line.endswith(b'\n'):
                partial_tail = True
                continue
            raise ValueError(f"malformed journal line {index+1}") from None
        if not isinstance(event, dict) or event.get('type') not in ('started', 'result', 'failed'):
            raise ValueError(f"unsupported journal event at line {index+1}")
        if not isinstance(event.get('key'), str):
            raise ValueError(f"missing journal key at line {index+1}")
        latest[event['key']] = (index+1, event)

    results = {}
    for line_number, event in sorted(latest.values()):
        if event['type'] != 'result':
            continue
        result = event.get('result')
        if not isinstance(result, dict):
            raise ValueError(f"invalid result at line {line_number}")
        if 'verified' not in result:
            if 'out' in result:  # writer, not verifier
                continue
            raise ValueError(f"unrecognized result at line {line_number}")
        verified = normalized(result['verified'], root)
        if verified not in expected:
            raise ValueError(f"verifier result outside workflow chunk list: {verified}")
        if type(result.get('accepted')) is not int or result['accepted'] < 0:
            raise ValueError(f"invalid accepted count: {verified}")
        if type(result.get('dryrun_ok')) is not bool:
            raise ValueError(f"missing dry-run outcome: {verified}")
        for category, fields in (('corrected', ('id', 'reason')),
                                 ('disputed', ('id', 'es_writer', 'es_verifier', 'reason'))):
            entries = result.get(category)
            if not isinstance(entries, list) or any(
                not isinstance(entry, dict) or any(not isinstance(entry.get(f), str) for f in fields)
                for entry in entries
            ):
                raise ValueError(f"invalid {category} entries: {verified}")
        results[verified] = dict(chunk=expected[verified], verified=verified,
                                 journal_line=line_number, cache_key=event['key'],
                                 result=result, artifact_exists=Path(verified).is_file())

    ordered = [results[p] for p in expected if p in results]
    missing = [chunk for p, chunk in expected.items() if p not in results]
    unresolved = [dict(journal_line=line, cache_key=event['key'], status=event['type'])
                  for line, event in sorted(latest.values()) if event['type'] != 'result']
    corrections, disputes = [], []
    for row in ordered:
        for name, target in (('corrected', corrections), ('disputed', disputes)):
            for entry in row['result'][name]:
                target.append(dict(entry, chunk=row['chunk'], verified=row['verified'],
                                   journal_line=row['journal_line']))
    summary = dict(workflow_run_id=saved['runId'], expected_chunks=len(chunks),
                   reported_chunks=len(ordered), missing_results=missing,
                   complete_results=not missing and not partial_tail and not unresolved,
                   unresolved_attempts=unresolved,
                   partial_journal_tail=partial_tail,
                   accepted=sum(row['result']['accepted'] for row in ordered),
                   corrected=len(corrections), disputed=len(disputes),
                   dryrun_failed=[row['chunk'] for row in ordered if not row['result']['dryrun_ok']],
                   missing_verified_files=[row['chunk'] for row in ordered if not row['artifact_exists']],
                   provenance=dict(workflow=str(workflow), journal=str(journal),
                                   workflow_sha256=hashlib.sha256(workflow_bytes).hexdigest(),
                                   journal_sha256=hashlib.sha256(journal_bytes).hexdigest()))
    destination.mkdir(parents=True, exist_ok=False)
    write_json(destination / 'results.json', ordered)
    write_json(destination / 'corrections.json', corrections)
    write_json(destination / 'disputes.json', disputes)
    report = [f"# Collected workflow {saved['runId']}", '',
              f"Verifier results: {len(ordered)}/{len(chunks)} chunks.",
              f"Reported counts: {summary['accepted']} accepted, {len(corrections)} corrected, {len(disputes)} disputed.", '',
              '| Chunk | Result | Accepted | Corrected | Disputed | Dry run | File present |',
              '|---|---|---:|---:|---:|---|---|']
    for verified, chunk in expected.items():
        if verified not in results:
            report.append(f'| {chunk} | missing | - | - | - | - | - |')
        else:
            row = results[verified]
            r = row['result']
            report.append(f"| {chunk} | reported | {r['accepted']} | {len(r['corrected'])} | {len(r['disputed'])} | {r['dryrun_ok']} | {row['artifact_exists']} |")
    report += ['', f'Partial journal tail: {partial_tail}.',
               'Counts describe saved verifier reports. They do not establish current file contents, reviewer approval, or application status.',
               'Missing results remain unresolved even when a verified file exists.']
    (destination / 'report.md').write_text('\n'.join(report) + '\n', encoding='utf-8')
    write_json(destination / 'summary.json', summary)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workflow', type=Path, required=True, help='saved workflows/<runId>.json')
    parser.add_argument('--journal', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True, help='new snapshot directory')
    args = parser.parse_args()
    try:
        summary = collect(ROOT, args.workflow.resolve(), args.journal.resolve(), args.out.resolve())
    except (ValueError, KeyError, TypeError, OSError) as error:
        parser.exit(1, f'collect: {error}\n')
    print(f"Collected {summary['reported_chunks']}/{summary['expected_chunks']} verifier results; "
          f"{summary['disputed']} disputes. Report: {args.out / 'report.md'}")


if __name__ == '__main__':
    main()
