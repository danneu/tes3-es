"""The lines a voice run reviews together, chunked so no group straddles two
writers (DEC-0544).

Usage:
    python3 -m tools.runs.voice_unit <bank|all|scripts> <name> [--skip <bank>] [--clipped] [--layer <id>] [--chunk 40]

A run's lines are the voiced DialogueInfo lines and the Script records
holding a voiced Say (`prose_report.voiced_says`), whose subtitles a voice
speaks too (TOOL-0603). A run starts from one voice bank's lines
(`prose_report.bank_of`; a Script is in the bank of each of its Says), or
every bank's ("all"), or the Scripts' ("scripts"), and adds,
until nothing more joins, every line that must read the same as one already
in: the lines of its twins group, the gate's own key (`twin_drift.collect`:
Spanish topic and English, with no speaker), or of its race frame
(`twin_drift.race_slots`: the English with "<race>" for the name), or of
its format frame (`twin_drift.FormatFrame`: the English's words, punctuation
and case aside); the lines and Scripts that play its sound
path, the voice-text key; and its player-sex half (`<id>F`). A component is
one such closed set. A written sound joins nothing and is left out
(`twin_drift.is_bark`, `voice_text.is_cry`; a Script whose Says are all
cries): DEC-0538(3) spells it, and its copies may differ. `--skip` leaves
out the components an earlier run took (`--skip scripts`: those holding a
Script), and `--clipped` keeps only those holding a line with a published
clip (`pick`). Components are packed whole into chunks of at most
`--chunk` lines, in the plugins' reading order; a component larger than that
is one chunk of its own.

Each chunk is written as a prose report, tmp/prose/<name>.NNN.tsv, and
extracted to tmp/batches/<name>.NNN.json, so `just run finish` names the run
<name> from its chunks. Each item's flag names its component (`write_report`).
A Script's item carries the whole script, English and Spanish, as every
script item does (tools/edit/batch.py); its Say subtitles are the lines to
review. Lines the layer's record lists name are left out, as
in every scripted pass (`prose_report.load_lines`). A published clip does
not hold a line back (DEC-0399(1)), so the flag does not mark one.
"""
from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

from tools.checks import twin_drift, variety, voice_text
from tools.edit import batch, prose_report
from tools.layout import tree
from tools.tree import align


# The `bank` argument naming the Scripts with a voiced Say.
SCRIPTS = "scripts"


def node(rtype: str, rid: str) -> str:
    """A record's key in `Components`: a DialogueInfo's lower-cased id, a
    Script's id prefixed so it never meets a DialogueInfo id."""
    return f"script:{rid.lower()}" if rtype == "Script" else rid.lower()


def key(line: prose_report.Line) -> str:
    return node(line.type, line.id)


def tags(line: prose_report.Line) -> set[str]:
    """The `bank` arguments that start a run from this line: its bank, or
    for a Script `SCRIPTS` and the bank of each of its Says."""
    if line.type == "Script":
        return {SCRIPTS, *(prose_report.bank_of({"sound_path": sound})
                           for sound, _ in line.says or [])}
    return {line.bank} if line.bank else set()


def is_cry(line: prose_report.Line) -> bool:
    """A written sound: a line of cries, or a Script whose Says say only cries."""
    if line.type == "Script":
        return all(voice_text.is_cry(said) or not said.strip() for _, said in line.says or [])
    return voice_text.is_cry(line.es)


class Components:
    """Union-find over `node` keys."""

    def __init__(self) -> None:
        self.parent: dict[str, str] = {}

    def find(self, item: str) -> str:
        self.parent.setdefault(item, item)
        while self.parent[item] != item:
            self.parent[item] = self.parent[self.parent[item]]
            item = self.parent[item]
        return item

    def join(self, items: list[str]) -> None:
        for other in items[1:]:
            self.parent[self.find(other)] = self.find(items[0])


def clip(path: str) -> str:
    """A sound path lower case with slashes and no `vo/`, as a published
    clip's path under Sound/Vo reads."""
    return path.replace("\\", "/").lower().removeprefix("vo/")


def sound_paths(files: twin_drift.Files) -> dict[str, list[str]]:
    """`node` key -> the paths it plays (`clip`): a DialogueInfo's sound
    path, a Script's voiced Says (`prose_report.voiced_says`); later
    plugins win, as the loader has it."""
    out: dict[str, list[str]] = {}
    for records in files:
        for rec in records:
            kind = rec.get("type")
            if align.deleted(rec) or kind not in ("DialogueInfo", "Script"):
                continue
            rid = node(str(kind), str(rec.get("id") or ""))
            if kind == "DialogueInfo":
                out[rid] = [clip(str(rec.get("sound_path") or ""))]
            else:
                out[rid] = [clip(sound) for sound, _ in prose_report.voiced_says(rec)]
    return out


def components(rows: list[twin_drift.AlignedRow], files: twin_drift.Files) -> Components:
    """Every line joined to the lines it must read the same as."""
    found = Components()
    who, voices = twin_drift.speakers(files), twin_drift.voice_topics(files)
    table, _, _ = twin_drift.collect(rows, who, voices, True)
    frames, _, _ = twin_drift.collect(rows, who, voices, True, twin_drift.race_slots(rows))
    formats, _, _ = twin_drift.collect(rows, who, voices, True, twin_drift.FormatFrame())
    for (_, en), variants in [*table.items(), *frames.items(), *formats.items()]:
        if not twin_drift.is_bark(en, True):
            found.join([i.lower() for ids in variants.values() for i in ids])
    by_path: dict[str, list[str]] = {}
    for rid, paths in sound_paths(files).items():
        for path in paths:
            if path:
                by_path.setdefault(path, []).append(rid)
        found.find(rid)
    for ids in by_path.values():
        found.join(ids)
    suffix = align.TWIN_SUFFIX.lower()
    for rid in list(found.parent):
        if (rid.endswith(suffix) and not rid.startswith(node("Script", ""))
                and rid[:-len(suffix)] in found.parent):
            found.join([rid[:-len(suffix)], rid])
    return found


def pick(lines: list[prose_report.Line], found: Components, bank: str, skip: list[str],
         only: set[str] | None = None) -> list[prose_report.Line]:
    """The lines of every component holding a line of `bank` ("all": of any
    bank; `SCRIPTS`: a Script) and none of a `skip` bank (`tags`), cries
    aside; with `only` (`node` keys), just the components holding one of
    them. A run reviews whole components, so a skipped bank's run already
    took each of its components."""
    def fold(name: str) -> str:
        return name.lower().strip("/")
    want, done = fold(bank), {fold(b) for b in skip}
    seeds = {found.find(key(line)) for line in lines
             if (want == "all" and tags(line)) or want in tags(line)}
    seeds -= {found.find(key(line)) for line in lines if tags(line) & done}
    if only is not None:
        seeds &= {found.find(rid) for rid in only}
    return [line for line in lines if found.find(key(line)) in seeds and not is_cry(line)]


def chunks(lines: list[prose_report.Line], found: Components, size: int
           ) -> list[list[prose_report.Line]]:
    """The lines packed into chunks of at most `size`, a component never
    split, in reading order of each component's first line."""
    groups: dict[str, list[prose_report.Line]] = {}
    for line in lines:
        groups.setdefault(found.find(key(line)), []).append(line)
    out: list[list[prose_report.Line]] = []
    current: list[prose_report.Line] = []
    for group in groups.values():
        if current and len(current) + len(group) > size:
            out.append(current)
            current = []
        current.extend(group)
    if current:
        out.append(current)
    return out


def write_report(path: Path, lines: list[prose_report.Line], name: str, found: Components,
                 number: dict[str, int]) -> None:
    """A prose report whose match column, the item's flag, names the line's
    component ("voice-bf:G007")."""
    with open(path, "w", encoding="utf-8") as out:
        out.write("type\tid\tfield\tcategory\tmatch\tsnippet\n")
        for line in lines:
            tag = f"{name}:G{number[found.find(key(line))]:03d}"
            out.write("\t".join([line.type, line.id, line.field, "prose", tag,
                                 prose_report.snippet(line.es)]) + "\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("bank", help='the voice bank the run starts from, e.g. "b/f", '
                                     '"all" for every bank, or "scripts" for the '
                                     'Scripts with a voiced Say')
    parser.add_argument("name", help="the run's name: tmp/batches/<name>.NNN.json")
    parser.add_argument("--skip", action="append", default=[], metavar="BANK",
                        help="leave out every component holding a line of this bank, "
                             "one an earlier run reviewed; repeatable")
    parser.add_argument("--clipped", action="store_true",
                        help="only the components holding a line with a published clip")
    parser.add_argument("--layer", help="the layer (default: the root layer)")
    parser.add_argument("--chunk", type=int, default=40)
    args = parser.parse_args(argv)
    layout = tree()
    layer = layout.layer(args.layer).id
    src = [str(d) for d in layout.plugin_dirs(layer)]
    files: twin_drift.Files = list(align.src_files(src))
    rows = list(twin_drift.read_aligned(str(layout.aligned(layer)), core_only=True))
    found = components(rows, files)
    lines = prose_report.load_lines(src, variety.read_skip(variety.protected_lists(layer)),
                                    says=True)
    only = None
    if args.clipped:
        sound = layout.layer(layer).home / "assets" / "Sound" / "Vo"
        published = {str(p.relative_to(sound)).lower() for p in sound.rglob("*.mp3")}
        only = {rid for rid, paths in sound_paths(files).items()
                if any(path in published for path in paths)}
    picked = pick(lines, found, args.bank, args.skip, only)
    packed = chunks(picked, found, args.chunk)

    roots = Counter(found.find(key(line)) for line in picked)
    banks = Counter(line.bank or "(none)" for line in picked if line.type != "Script")
    scripts = [line for line in picked if line.type == "Script"]

    reports, batches = Path("tmp/prose"), Path("tmp/batches")
    reports.mkdir(parents=True, exist_ok=True)
    for old in batches.glob(f"{args.name}.*"):
        old.unlink()
    number = {root: n for n, root in enumerate(roots, 1)}
    for n, chunk in enumerate(packed):
        report = reports / f"{args.name}.{n:03d}.tsv"
        write_report(report, chunk, args.name, found, number)
        batch.main(["extract", str(report), str(batches / f"{args.name}.{n:03d}.json"),
                    "--layer", layer])
    print(f"voice_unit: {len(picked)} lines in {len(roots)} components, "
          f"{len(packed)} chunks "
          f"-> {batches}/{args.name}.NNN.json", file=sys.stderr)
    print("  by bank: " + ", ".join(f"{k} {v}" for k, v in sorted(banks.items())),
          file=sys.stderr)
    if scripts:
        print(f"  scripts: {len(scripts)}, holding "
              f"{sum(len(line.says or []) for line in scripts)} voiced Say lines",
              file=sys.stderr)
    largest = roots.most_common(1)
    if largest and largest[0][1] > args.chunk:
        print(f"  largest component: {largest[0][1]} lines, over the chunk size",
              file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
