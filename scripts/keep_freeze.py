#!/usr/bin/env python3
"""Fail when a frozen exception file gains a row (TOOLING 321).

`topic-graph-keep.tsv` and `topic-collisions-ok.tsv` are frozen: the
hyperlink manifest `linkmap/links.tsv` already carries every one of their
rows (linkmap/README.md, "Integration plan", step 2), and a new exception
goes only there. A row may still be removed, when it goes stale or the
files retire, but none may be added.

The frozen set is each file as it stood at the commit `FROZEN_AT`, read
with `git show`, so the baseline is the files' own history and no copy of
their rows is kept beside them. A key of today's file that the frozen file
lacks is an added row; keys compare case-folded, as `scripts/keeps.py`
reads them, so an edited note is not an added row but a swapped key is.
A missing file is frozen too: it adds nothing, so deleting the files
passes.

Usage:
    keep_freeze.py [--root <repo>]

Prints one line per added row, then the summary

    keep-freeze: N added (topic-graph-keep.tsv R rows, topic-collisions-ok.tsv R rows; frozen at <sha>)

and exits 1 when N is not 0.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import keeps  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# The last commit that wrote either file before the freeze.
FROZEN_AT = "7bd8dc6043cccb49810123bb5e8fbd58ed91fa47"

# Each frozen file and its columns, as scripts/topic_graph.py reads them.
FROZEN: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("topic-graph-keep.tsv", ("topic_en", "id", "note")),
    ("topic-collisions-ok.tsv", ("topic_es", "id", "note")),
)
WILDCARD: tuple[str, ...] = ("id",)


def frozen_rows(root: str, name: str, columns: tuple[str, ...],
                commit: str) -> keeps.Keeps:
    """The file as it stood at `commit`. A git failure is an error: without
    the baseline nothing can be checked."""
    done = subprocess.run(["git", "show", f"{commit}:{name}"], cwd=root,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if done.returncode != 0:
        raise SystemExit(f"keep-freeze: cannot read {name} at {commit}: "
                         + done.stderr.decode("utf-8", "replace").strip())
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, name)
        with open(path, "wb") as stream:
            stream.write(done.stdout)
        return keeps.read(path, columns, WILDCARD)


def added(today: keeps.Keeps, frozen: keeps.Keeps) -> list[keeps.Row]:
    """Today's rows whose key the frozen file does not hold."""
    return [row for key, row in today.rows.items() if key not in frozen]


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=HERE)
    parser.add_argument("--commit", default=FROZEN_AT)
    args = parser.parse_args(argv[1:])
    total = 0
    counts: list[str] = []
    for name, columns in FROZEN:
        today = keeps.read(os.path.join(args.root, name), columns, WILDCARD)
        frozen = frozen_rows(args.root, name, columns, args.commit)
        for row in added(today, frozen):
            print(f"keep-freeze: added {row.where()} {row.shown()} -- the file "
                  f"is frozen; declare the exception in linkmap/links.tsv")
            total += 1
        counts.append(f"{name} {len(today)} rows")
    print(f"keep-freeze: {total} added ({', '.join(counts)}; frozen at "
          f"{args.commit[:8]})", file=sys.stderr)
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
