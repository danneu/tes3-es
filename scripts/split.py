#!/usr/bin/env python3
"""Split a tes3conv JSON dump into an editable directory tree, or join it back.

Layout of the output directory (one per plugin):

    NN_<Type>.json           one array per record type, in original order
    NN_Cell.json             Cell records with their PathGrid records interleaved
    NN_Dialogue/             one file per topic: the Dialogue record followed by
      SSSS_<topic>.json      its DialogueInfo records, in original order

The two-digit NN prefix and four-digit SSSS prefix preserve the original
record order so that `join` reproduces the same sequence.

A record may carry extra keys whose name starts with "_" (for example
"_note", a translator's rationale). They are editor-only: `split` never
writes them and `join` strips them, so they never reach tes3conv.

Usage:
    split.py split  <in.json>  <out_dir>
    split.py join   <in_dir>   <out.json>
"""

import json
import os
import re
import shutil
import sys
from collections.abc import Iterator
from typing import Any

# A record is a decoded tes3conv JSON object; only "type" and "id" are used here.
Record = dict[str, Any]

# Record types that are grouped with the preceding record of another type.
FOLLOWS: dict[str, str] = {
    "PathGrid": "Cell",
    "DialogueInfo": "Dialogue",
}

_UNSAFE = re.compile(r"[^A-Za-z0-9._-]+")


def safe_name(s: str) -> str:
    s = _UNSAFE.sub("_", s).strip("_")
    return s[:60] or "_"


def strip_private(obj: Any) -> Any:
    """Drop every key starting with "_" (editor-only notes), recursively."""
    if isinstance(obj, dict):
        return {k: strip_private(v) for k, v in obj.items()
                if not (isinstance(k, str) and k.startswith("_"))}
    if isinstance(obj, list):
        return [strip_private(v) for v in obj]
    return obj


def dump(obj: Any, path: str) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(strip_private(obj), f, indent=2, ensure_ascii=False)
        f.write("\n")


def load(path: str) -> Any:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def group_key(rec: Record) -> str:
    t = rec["type"]
    return FOLLOWS.get(t, t)


def split(src: str, out_dir: str) -> None:
    records = load(src)
    if os.path.isdir(out_dir):
        shutil.rmtree(out_dir)
    os.makedirs(out_dir)

    # Break the stream into runs of the same group key, in order.
    runs: list[tuple[str, list[Record]]] = []
    for rec in records:
        key = group_key(rec)
        if runs and runs[-1][0] == key:
            runs[-1][1].append(rec)
        else:
            runs.append((key, [rec]))

    seen: dict[str, int] = {}
    for n, (key, recs) in enumerate(runs):
        seen[key] = seen.get(key, 0) + 1
        if seen[key] > 1:
            sys.exit(f"split: type {key} appears in more than one run; "
                     "layout assumes one contiguous run per type")
        prefix = f"{n:02d}_{key}"
        if key == "Dialogue":
            topic_dir = os.path.join(out_dir, prefix)
            os.makedirs(topic_dir)
            topics: list[list[Record]] = []
            for rec in recs:
                if rec["type"] == "Dialogue":
                    topics.append([rec])
                else:
                    if not topics:
                        sys.exit("split: DialogueInfo before any Dialogue")
                    topics[-1].append(rec)
            for i, topic in enumerate(topics):
                name = f"{i:04d}_{safe_name(topic[0]['id'])}.json"
                dump(topic, os.path.join(topic_dir, name))
        else:
            dump(recs, os.path.join(out_dir, prefix + ".json"))


def json_files(in_dir: str) -> Iterator[str]:
    """Paths of the record files under in_dir, in record order."""
    for entry in sorted(os.listdir(in_dir)):
        path = os.path.join(in_dir, entry)
        if os.path.isdir(path):
            for topic in sorted(os.listdir(path)):
                if topic.endswith(".json"):
                    yield os.path.join(path, topic)
        elif entry.endswith(".json"):
            yield path


def join(in_dir: str, dst: str) -> None:
    # Every file split() wrote is a JSON array of records, so the join is a
    # textual concatenation of their contents: parsing and re-serializing the
    # whole plugin costs seconds, splicing the text costs a fraction of one.
    # Only a file that might carry an editor-only "_" key is parsed, so that
    # those keys can be dropped before tes3conv sees them.
    with open(dst, "w", encoding="utf-8") as out:
        out.write("[\n")
        first = True
        for path in json_files(in_dir):
            with open(path, encoding="utf-8") as f:
                body = f.read().strip()
            if not (body.startswith("[") and body.endswith("]")):
                sys.exit(f"join: {path} is not a JSON array")
            if '"_' in body:
                # Cheap textual test; a false positive (a "_ inside a string)
                # only costs the reparse, which reproduces the same JSON.
                body = json.dumps(strip_private(json.loads(body)),
                                  indent=2, ensure_ascii=False).strip()
            body = body[1:-1].strip()
            if not body:
                continue
            if not first:
                out.write(",\n")
            out.write(body)
            first = False
        out.write("\n]\n")


def main(argv: list[str]) -> None:
    if len(argv) != 4 or argv[1] not in ("split", "join"):
        sys.exit(__doc__)
    if argv[1] == "split":
        split(argv[2], argv[3])
    else:
        join(argv[2], argv[3])


if __name__ == "__main__":
    main(sys.argv)
