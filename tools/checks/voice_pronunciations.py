#!/usr/bin/env python3
"""The pronunciation table is well formed (plan/261029-0945/I2).

The layer's `voice-pronunciations` table maps a written form to the form
the voice tools send for it (tools/voice/pronounce.py). A row is a problem
when its spoken or source field is empty, when its spoken form equals its
written form (ignoring case, so it changes nothing), when another row has
the same written form (ignoring case), or when its written form is a whole
word of no voiced line of the layer: a DialogueInfo with a sound path. A
missing table passes.

Usage: python3 -m tools.checks.voice_pronunciations [--layer ID]
Prints one line per problem, then
    voice-pronunciations: N problems, M rows
Exit 1 on any problem.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from tools.voice.lines import VOICED
from tools.voice import pronounce


def voiced_texts(dirs: list[Path]) -> list[str]:
    """The text of every DialogueInfo of `dirs` with a sound path."""
    out: list[str] = []
    for directory in dirs:
        for path in sorted(directory.glob("*_Dialogue/*.json")):
            raw = path.read_text(encoding="utf-8")
            if not VOICED.search(raw):
                continue
            out.extend(str(record.get("text") or "") for record in json.loads(raw)
                       if record.get("sound_path"))
    return out


def problems(rows: list[pronounce.Row], texts: list[str]) -> list[str]:
    """One line per bad row of `rows`, judged against the voiced `texts`."""
    out: list[str] = []
    corpus = "\n".join(texts)
    seen: set[str] = set()
    for row in rows:
        name = f"voice-pronunciations: {row.written or '(empty)'}"
        if not row.written or not row.spoken or not row.source:
            out.append(f"{name}\n  every field is required: written, spoken, source")
            continue
        # A capitalized spoken form changes the word's lowercase uses
        # (tools/voice/pronounce.py#keep_capital), so only a lowercase one
        # that matches the written form changes nothing.
        if row.spoken.casefold() == row.written.casefold() and not row.spoken[0].isupper():
            out.append(f"{name}\n  its spoken form {row.spoken!r} changes nothing; delete the row")
        folded = row.written.casefold()
        if folded in seen:
            out.append(f"{name}\n  another row has the same written form")
        seen.add(folded)
        if not pronounce.word_pattern(row.written).search(corpus):
            out.append(f"{name}\n  no voiced line says it; delete the row")
    return out


def main(argv: list[str] | None = None) -> int:
    from tools.layout import tree
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--layer", help="the layer (default: the root layer)")
    args = parser.parse_args(argv)
    layout = tree()
    layer = layout.layer(args.layer).id
    rows = pronounce.read_rows(layout.place(layer, "voice-pronunciations"))
    found = problems(rows, voiced_texts(list(layout.plugin_dirs(layer)))) if rows else []
    for line in found:
        print(line)
    print(f"voice-pronunciations: {len(found)} problems, {len(rows)} rows")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
