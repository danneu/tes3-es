#!/usr/bin/env python3
"""Each `voice-box-says` row links a Say to a MessageBox in both languages.

A row of the layer's `voice-box-says` table (tools/voice/box_says.py) says
its script's Say of its clip speaks the MessageBox before it, and the voice
tools then voice that box's message (tools/voice/ui/catalog.py#say_text).
A row is a problem when a field is empty, when another row names the same
script and clip, when the English masters or the layer's Spanish plugins
hold no Say of the clip in the script, when such a Say has no MessageBox
above it in its block (tools/voice/ui/catalog.py#parse_says), when two Says
of the clip in the script follow boxes that say different things (one
clip speaks one text), or when a dialogue line plays the clip (its text
wins in the catalog, tools/voice/ui/catalog.py#first_text). A table that
will not parse is one problem; a missing table passes.

The English Says come from the dumps `align` writes, through the voice
tools' cache of them (tools/voice/ui/catalog.py#cached_english_sources),
so the check runs after `align`.

Usage: python3 -m tools.checks.box_says [--layer ID]
Prints one line per problem, then
    box-says: N problems, M rows
Exit 1 on any problem.
"""
from __future__ import annotations

import argparse
import sys

from tools.voice import box_says
from tools.voice.ui import catalog

REQUIRED: tuple[str, ...] = ("script", "clip", "note")


def problems(rows: list[box_says.Row], english: list[catalog.Source],
             spanish: list[catalog.Source]) -> list[str]:
    """One line per bad row, judged on the English and Spanish voiced
    lines (tools/voice/ui/catalog.py#Source)."""
    out: list[str] = []
    seen: set[catalog.BoxLink] = set()
    for row in rows:
        name = f"box-says: {row.script or '(empty script)'} {row.clip or '(empty clip)'}"
        empty = [column for column in REQUIRED if not getattr(row, column)]
        if empty:
            out.append(f"{name}\n  empty {', '.join(empty)}")
            continue
        link = (row.script.casefold(), catalog.join_key(row.clip))
        if link in seen:
            out.append(f"{name}\n  another row names the same script and clip")
        seen.add(link)
        for language, sources in (("English", english), ("Spanish", spanish)):
            out += [f"{name}\n  {found}" for found in say_problems(link, language, sources)]
        if any(source.kind == "info" and source.key == link[1] for source in english + spanish):
            out.append(f"{name}\n  a dialogue line plays this clip; its text is the clip's, "
                       f"so delete the row")
    return out


def say_problems(link: catalog.BoxLink, language: str,
                 sources: list[catalog.Source]) -> list[str]:
    """What is wrong with one row's Says in one language's lines."""
    script, key = link
    says = [source for source in sources if source.kind == "script"
            and source.id.casefold() == script and source.key == key]
    if not says:
        return [f"the {language} script plays no Say of this clip"]
    if any(not source.box.strip() for source in says):
        return [f"a {language} Say of this clip has no MessageBox above it in its block"]
    if len({catalog.normalize_voice_text(source.box) for source in says}) > 1:
        return [f"the {language} Says of this clip follow MessageBoxes that say different "
                f"things; one clip speaks one text"]
    return []


def main(argv: list[str] | None = None) -> int:
    from tools.layout import tree
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--layer", help="the layer (default: the root layer)")
    args = parser.parse_args(argv)
    layout = tree()
    layer = layout.layer(args.layer).id
    try:
        rows = box_says.read(layout.place(layer, "voice-box-says"))
    except ValueError as error:
        print(f"box-says: {error}")
        print("box-says: 1 problems, 0 rows")
        return 1
    found: list[str] = []
    if rows:
        dumps = [(master, layout.english(master)) for master in layout.masters(layer)]
        english = catalog.cached_english_sources(
            layout.tmp(layer) / "voice-lines-english.json", dumps)
        plugins = [(plugin.master, directory) for plugin, directory in
                   zip(layout.layer(layer).plugins, layout.plugin_dirs(layer))]
        found = problems(rows, english, catalog.load_spanish_sources(plugins))
    for line in found:
        print(line)
    print(f"box-says: {len(found)} problems, {len(rows)} rows")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
