#!/usr/bin/env python3
"""Rename a Cell by name and every reference to it, across plugin trees.

A Morrowind cell name is an id: doors, path grids, AI packages, dialogue
filters and scripts all name the cell as a string. Renaming a cell means
touching every one of those, or the cell silently loses its doors, its
pathfinding, or the dialogue that was filtered to it. Cell names are
compared case-insensitively, as the engine does.

Survey of the corpus (the core plugins, every string value of every record compared
against the 1326 cell names the plugins define) -- the fields that really
hold a cell name, with the number of values that match one:

    4118  DialogueInfo.speaker_cell            the info's Cell filter
    2283  Cell.references[].destination.cell   door destinations
    1355  Cell.name                            the record itself
    1139  PathGrid.cell                        interior and named exterior grids
     176  DialogueInfo.filters[].id            filter_type Cell / NotCell
     115  Script.text                          quoted literal (see below)
      23  Npc.travel_destinations[].cell       travel service destinations
      15  DialogueInfo.script_text             quoted literal
       2  Npc.ai_packages[].cell               Follow / Escort target cell

Everything else the survey turned up is coincidence, not a reference, and is
left alone: Activator.name ("Ald Velothi" is a signpost as well as a cell),
Creature.name ("Dagoth Ur"), Npc.id / Npc.name / Cell.references[].owner /
DialogueInfo.speaker_id ("ainab"), Dialogue.id (a topic that shares a place
name), Spell.name, GameSetting values. Creature AI packages and travel
destinations exist in the schema but no Creature names a cell.

The functions that take a cell name as a quoted argument, as used in this
corpus: ShowMap, PositionCell, PlaceItemCell, AiEscortCell, AiFollowCell,
CenterOnCell, GetPCCell. A quoted literal equal to the old name is renamed
only on a line that calls one of them.

Script.text is edited like any other reference. tes3conv preserves the
compiled bytecode (the "bytecode" field, SCDT) verbatim -- a round trip
keeps it byte for byte while carrying an edited "text" through -- so under
the vanilla engine, which runs that bytecode, a text edit would be
cosmetic. This project targets OpenMW, which compiles every script from its
source text (SCTX) at load time and ignores the stored bytecode: here the
text *is* what runs. A rename that touches Script records prints a notice
saying so; `--no-scripts` restores the refusal for anyone targeting the
vanilla engine, who has to redo the rename in the construction set to get
the bytecode recompiled. DialogueInfo.script_text has no bytecode at all
and is compiled at load by both engines.

GetPCCell and the dialogue Cell filter match on a *prefix* of the current
cell name, so renaming "Vivec, Foo" also changes what a GetPCCell "Vivec"
test does. Prefix relationships are reported, never edited.

A rename is refused when no Cell record carries the old name, when a
non-deleted cell already has the new name, when the new name is longer than
64 characters, or -- under --no-scripts -- when a Script record names the
cell.

A change of case only ("hoyo de prueba de Ken" -> "Hoyo de prueba de
Ken") is a rename like any other: the engine finds the cell either way,
but the player sees the name. Only the identical name is refused.

The file whose leading Cell record is renamed takes the new name, as
split.write_groups names it, so a later split of the built plugin gives
the same file; a tracked file moves with `git mv` (`move_file`).

The keep rows that name the cell move with it (`KEEP_CELLS`), in the
layer that declares the plugin directories and each mod layer below it,
or each would go stale and fail its check. As with the references, only
a whole name moves.

Records whose header flags say DELETED are skipped, including the
English-named cell record the Spanish plugins delete next to the renamed
Spanish one.

Every rename is applied to one in-memory copy of the tree and each touched
file is written once at the end, so a --map run of sixty renames costs one
pass over the corpus. Files are written the way split.py writes them
(indent=2, ensure_ascii off, trailing newline) so an untouched file
produces no diff, except that editor-only "_note" keys are preserved.

Repair mode (--repair) fixes references left behind by a rename made
elsewhere: the old name is no longer a live cell (the Spanish plugins
deleted the English record and added the Spanish one) but filters, doors or
scripts still name it. It needs the English masters (--en, once per master,
in load order) and is refused when a live cell still carries the old name,
or when the new name prefixes a different number of live cells in the
English masters plus the Spanish plugins than the old name prefixed in the
English masters alone; the new name may be a prefix ("Templo de Mournhold"
for a "Mournhold Temple" filter that matched every cell of the temple).
`tools/checks/cell_refs.py` finds what needs repairing.

Usage:
    rename_cell.py <old name> <new name> <src_dir>...
    rename_cell.py --map <renames.tsv> <src_dir>...   old<TAB>new per line
    rename_cell.py --dry-run ...                      report, write nothing
    rename_cell.py --no-scripts ...                   refuse if a Script names it
    rename_cell.py --repair --en <master.json>... ...  old name is gone, fix its references
"""

from __future__ import annotations

from dataclasses import dataclass
import json
import os
import re
import subprocess
import sys

from tools.layout import LayoutError, tree
from tools.tree import split  # noqa: E402

# A cell NAME is a variable-length string, not the 32-byte fixed field that
# object ids use: 737 of the 2551 cell names in this corpus are longer than 31
# characters (the longest is 56), so a name over 31 is only worth a warning.
# The construction set's own cell-name box stops at 64, which is a real limit.
WARN_NAME = 31
MAX_NAME = 64

# Script functions whose arguments include a cell name as a quoted string.
CELL_FUNCS = (
    "AiEscortCell",
    "AiFollowCell",
    "CenterOnCell",
    "GetPCCell",
    "PlaceItemCell",
    "PositionCell",
    "ShowMap",
)
FUNC_RE = re.compile("|".join(CELL_FUNCS), re.IGNORECASE)
# Functions that test a prefix of the player's current cell name.
PREFIX_FUNCS = ("GetPCCell",)
PREFIX_FUNC_RE = re.compile("|".join(PREFIX_FUNCS), re.IGNORECASE)

QUOTED_RE = re.compile(r'"([^"\r\n]*)"')

CELL_FILTERS = ("Cell", "NotCell")

COUNT_KEYS = (
    "cell",
    "door",
    "pathgrid",
    "speaker_cell",
    "filter",
    "script_text",
    "script",
    "ai",
    "travel",
)


def deleted(rec):
    return "DELETED" in str(rec.get("flags", ""))


def dump(records, path):
    """Write like split.dump, but keep editor-only "_" keys.

    Writes a sibling temporary file and renames it over the target, so an
    interrupted run cannot leave a half-written record file behind.
    """
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, path)


def json_files(src_dir):
    out = []
    for root, _dirs, files in os.walk(src_dir):
        for f in files:
            if f.endswith(".json"):
                out.append(os.path.join(root, f))
    return sorted(out)


def load_corpus(dirs):
    """Return {path: records} for every record file under dirs."""
    corpus = {}
    for d in dirs:
        if not os.path.isdir(d):
            sys.exit(f"rename_cell: not a directory: {d}")
        for path in json_files(d):
            records = split.load(path)
            if isinstance(records, list):
                corpus[path] = records
    return corpus


def sub_line(line, low, new):
    """Rename quoted literals equal to `low` on a cell-function line."""
    if not FUNC_RE.search(line):
        return line, 0
    n = 0

    def repl(m):
        nonlocal n
        if m.group(1).lower() != low:
            return m.group(0)
        n += 1
        return '"' + new + '"'

    return QUOTED_RE.sub(repl, line), n


def sub_script(text, low, new):
    total = 0
    out = []
    for line in text.splitlines(keepends=True):
        line, n = sub_line(line, low, new)
        total += n
        out.append(line)
    return "".join(out), total


def script_hits(text, low):
    """Cell-function literals equal to `low`, as (line, function) pairs."""
    hits = []
    for line in text.splitlines():
        m = FUNC_RE.search(line)
        if not m:
            continue
        for q in QUOTED_RE.finditer(line):
            if q.group(1).lower() == low:
                hits.append((line.strip(), m.group(0)))
    return hits


def prefix_related(a, b):
    """True if a prefix test for `b` matches a cell named `a`."""
    return a != b and a.startswith(b)


def scan_prefixes(corpus, low, lownew):
    """Report-only: prefix tests whose result the rename changes.

    A test for a prefix that both the old and the new name start with (a
    GetPCCell "Vivec" test on "Vivec, Foo") is unaffected and not reported.
    """

    def affected(v):
        return prefix_related(low, v) != prefix_related(lownew, v)

    out = []
    for path, records in corpus.items():
        for rec in records:
            if deleted(rec):
                continue
            t = rec.get("type")
            if t == "DialogueInfo":
                cell = rec.get("speaker_cell")
                if isinstance(cell, str) and cell and affected(cell.lower()):
                    out.append((path, cell, f"speaker_cell of info {rec.get('id')}"))
                for flt in rec.get("filters") or []:
                    fid = flt.get("id")
                    if (
                        flt.get("filter_type") in CELL_FILTERS
                        and isinstance(fid, str)
                        and affected(fid.lower())
                    ):
                        out.append(
                            (path, fid, f"{flt['filter_type']} filter of info {rec.get('id')}")
                        )
            text = rec.get("text") if t == "Script" else rec.get("script_text")
            if not isinstance(text, str) or not text:
                continue
            for line in text.splitlines():
                if not PREFIX_FUNC_RE.search(line):
                    continue
                for q in QUOTED_RE.finditer(line):
                    v = q.group(1)
                    if affected(v.lower()):
                        out.append((path, v, f"{t} {rec.get('id')}: {line.strip()}"))
    return out


def runtime_names(en_paths, dirs, corpus):
    """(English names, Spanish names): the live cell names after each load order.

    The English order is the masters alone; the Spanish one is the masters
    followed by the plugin trees, as cell_refs.py models them.
    """
    from tools.checks import cell_refs  # noqa: E402  (cell_refs imports this module)

    en = cell_refs.Names()
    es = cell_refs.Names()
    for path in en_paths:
        records = cell_refs.load_json(path)
        en.load(records)
        es.load(records)
    for d in dirs:
        for path in sorted(p for p in corpus if p.startswith(d.rstrip("/") + "/")):
            es.load(corpus[path])
    return en.all(), es.all()


def check_repair(corpus, old, new, names):
    """Validate a repair against `names` = (English names, Spanish names).

    `old` must name no live Spanish cell, and the new name must prefix as
    many live Spanish cells as the old one prefixed in the English load
    order: a reference that matched one cell must still match one, and a
    prefix that matched a whole town must still match the whole town.
    """
    low, lownew = old.lower(), new.lower()
    if not old or not new or low == lownew:
        print("  error: old and new names must be non-empty and differ")
        return False
    if names is None:
        print("  error: --repair needs the English masters (--en <master.json>...)")
        return False
    en_names, es_names = names
    if low in es_names:
        print(f"  error: a live cell is still named {old!r}; this is a rename, not a repair")
        return False
    before = sorted(n for n in en_names if n.startswith(low))
    after = sorted(n for n in es_names if n.startswith(lownew))
    if not after:
        print(f"  error: no live cell name starts with {new!r}")
        return False
    if len(before) != len(after):
        print(
            f"  error: {old!r} prefixed {len(before)} English cell(s), "
            f"{new!r} prefixes {len(after)} Spanish one(s)"
        )
        for n in after[:5]:
            print(f"    {n}")
        return False
    return True


def check(corpus, old, new, no_scripts):
    """Validate a rename. Return (ok, defining_records, blocking_scripts)."""
    low, lownew = old.lower(), new.lower()
    ok = True
    if not old or not new:
        print("  error: old and new names must be non-empty")
        return False, 0, []
    if old == new:
        print("  error: old and new names are the same")
        return False, 0, []
    if len(new) > MAX_NAME:
        print(f"  error: new name is {len(new)} characters, the limit is {MAX_NAME}")
        ok = False
    elif len(new) > WARN_NAME:
        print(
            f"  note: new name is {len(new)} characters; cell names are "
            f"variable length and {WARN_NAME}+ is common here, but check it "
            "still reads in the map and cell-name box"
        )

    defining = 0
    taken = 0
    blocking = []
    for path, records in corpus.items():
        for rec in records:
            if rec.get("type") == "Cell" and not deleted(rec):
                name = rec.get("name")
                if isinstance(name, str):
                    if name.lower() == low:
                        defining += 1
                    elif name.lower() == lownew:
                        taken += 1
            if no_scripts and rec.get("type") == "Script" and not deleted(rec):
                for line, func in script_hits(rec.get("text") or "", low):
                    blocking.append((path, rec.get("id"), func, line))
    if taken:
        print(f"  error: a cell named {new!r} already exists ({taken} record(s))")
        ok = False
    if not defining:
        print(f"  error: no Cell record carries the name {old!r}")
        ok = False
    if blocking:
        ok = False
        print(
            f"  error: --no-scripts and {len(blocking)} Script record line(s) "
            "name this cell. Rename them in the construction set, which "
            "recompiles the bytecode the vanilla engine runs:"
        )
        for path, sid, func, line in blocking:
            print(f"    {path}: Script {sid}: {func}: {line}")
    return ok, defining, blocking


def apply_rename(corpus, old, new, no_scripts):
    """Rename `old` to `new` in the loaded corpus, without writing.

    Returns (counts, changed paths); the caller writes each changed file
    once, after every rename has been applied.
    """
    low = old.lower()
    total = dict.fromkeys(COUNT_KEYS, 0)
    changed_paths = []
    deleted_seen = 0

    for path in sorted(corpus):
        records = corpus[path]
        counts = dict.fromkeys(COUNT_KEYS, 0)

        for rec in records:
            t = rec.get("type")
            if deleted(rec):
                if t == "Cell" and isinstance(rec.get("name"), str) \
                        and rec["name"].lower() == low:
                    deleted_seen += 1
                continue

            if t == "Cell":
                if isinstance(rec.get("name"), str) and rec["name"].lower() == low:
                    rec["name"] = new
                    counts["cell"] += 1
                for ref in rec.get("references") or []:
                    dest = ref.get("destination")
                    if not isinstance(dest, dict):
                        continue
                    c = dest.get("cell")
                    if isinstance(c, str) and c.lower() == low:
                        dest["cell"] = new
                        counts["door"] += 1

            elif t == "Script" and not no_scripts:
                txt = rec.get("text")
                if isinstance(txt, str) and txt:
                    txt2, n = sub_script(txt, low, new)
                    if n:
                        rec["text"] = txt2
                        counts["script"] += n

            elif t == "PathGrid":
                c = rec.get("cell")
                if isinstance(c, str) and c.lower() == low:
                    rec["cell"] = new
                    counts["pathgrid"] += 1

            elif t == "DialogueInfo":
                c = rec.get("speaker_cell")
                if isinstance(c, str) and c.lower() == low:
                    rec["speaker_cell"] = new
                    counts["speaker_cell"] += 1
                for flt in rec.get("filters") or []:
                    fid = flt.get("id")
                    if (
                        flt.get("filter_type") in CELL_FILTERS
                        and isinstance(fid, str)
                        and fid.lower() == low
                    ):
                        flt["id"] = new
                        counts["filter"] += 1
                st = rec.get("script_text")
                if isinstance(st, str) and st:
                    st2, n = sub_script(st, low, new)
                    if n:
                        rec["script_text"] = st2
                        counts["script_text"] += n

            for pkg in rec.get("ai_packages") or []:
                c = pkg.get("cell")
                if isinstance(c, str) and c.lower() == low:
                    pkg["cell"] = new
                    counts["ai"] += 1
            for dest in rec.get("travel_destinations") or []:
                c = dest.get("cell")
                if isinstance(c, str) and c.lower() == low:
                    dest["cell"] = new
                    counts["travel"] += 1

        if not any(counts.values()):
            continue
        changed_paths.append(path)
        for k, v in counts.items():
            total[k] += v
        print(f"  {path}: " + ", ".join(f"{k} {v}" for k, v in counts.items() if v))

    if deleted_seen:
        print(f"  ({deleted_seen} DELETED Cell record(s) keep the old name, as they should)")
    return total, changed_paths


def rename(corpus, old, new, no_scripts, changed_paths, repair=False, names=None):
    """Run one rename against the loaded corpus. Return True if applied.

    A repair needs `names`, the (English, Spanish) runtime cell names from
    runtime_names().
    """
    print(f"{old!r} -> {new!r}")
    if repair:
        ok = check_repair(corpus, old, new, names)
    else:
        ok, _defining, _blocking = check(corpus, old, new, no_scripts)
    if not ok:
        print("  skipped")
        return False

    by_value = {}
    # A repair changes no live cell's name, so no prefix test changes meaning.
    scanned = [] if repair else scan_prefixes(corpus, old.lower(), new.lower())
    for path, value, ctx in scanned:
        by_value.setdefault(value, []).append(f"{path}: {ctx}")
    for value, where in sorted(by_value.items()):
        print(
            f"  note: {len(where)} prefix test(s) for {value!r} change meaning "
            "with this rename; left alone, check them by hand:"
        )
        for w in where[:3]:
            print(f"    {w}")
        if len(where) > 3:
            print(f"    ... and {len(where) - 3} more")

    total, changed = apply_rename(corpus, old, new, no_scripts)
    print(
        "  cell records: {cell}, door destinations: {door}, path grids: "
        "{pathgrid}, info cell filters: {speaker_cell}, Cell/NotCell filter "
        "ids: {filter}, result-script literals: {script_text}, Script "
        "literals: {script}, AI packages: {ai}, travel destinations: "
        "{travel}".format(**total)
        + f", files touched: {len(changed)}"
    )
    changed_paths.update(changed)
    if total["script"]:
        print(
            f"  notice: {total['script']} Script record line(s) edited; "
            "vanilla Morrowind would need a CS recompile, OpenMW compiles "
            "from text"
        )
    return True


def git_tracked(path: str) -> bool:
    """Whether git tracks `path` (False outside a repository)."""
    try:
        done = subprocess.run(
            ["git", "ls-files", "--error-unmatch", "--", os.path.basename(path)],
            cwd=os.path.dirname(path) or ".", capture_output=True)
    except OSError:
        return False
    return done.returncode == 0


def move_file(path: str, dst: str) -> None:
    """Rename a cell or topic file, through git when git tracks it.

    A name that differs only by case goes through a temporary name: macOS
    refuses a no-op case rename in one step. With core.ignorecase (the
    macOS default) a plain rename leaves git's index on the old spelling,
    and `git add` keeps it there, so a tracked file moves with `git mv`
    and the commit carries the new name.
    """
    steps = [(path, dst)]
    if os.path.basename(path).lower() == os.path.basename(dst).lower():
        tmp = dst + ".tmp"
        steps = [(path, tmp), (tmp, dst)]
    use_git = git_tracked(path)
    for src, to in steps:
        if use_git:
            subprocess.run(["git", "mv", "--", os.path.basename(src),
                            os.path.basename(to)],
                           cwd=os.path.dirname(src) or ".", check=True,
                           capture_output=True)
        else:
            os.rename(src, to)


def renamed_files(corpus, leading, dry_run):
    """Rename each file whose leading Cell record's name changed, as
    split.write_groups names a group file (`NNNN_<safe_name>.json`), so a
    later `split` of the built plugin gives the same name. `leading` holds
    each file's leading cell name before the renames."""
    for path, records in sorted(corpus.items()):
        before = leading.get(path)
        if before is None or records[0].get("name") == before:
            continue
        base = os.path.basename(path)
        m = re.match(r"(\d+)_", base)
        if not m:
            continue
        want = f"{m.group(1)}_{split.safe_name(split.group_label(records[0]))}.json"
        if want == base:
            continue
        dst = os.path.join(os.path.dirname(path), want)
        # A case-only change names the same path on a case-insensitive
        # filesystem: os.path.exists then finds this very file.
        if os.path.exists(dst) and want.lower() != base.lower():
            print(f"  warning: {dst} exists, not renaming {path}")
            continue
        if not dry_run:
            move_file(path, dst)
        print(f"  renamed file -> {want}")


@dataclass(frozen=True)
class KeepCell:
    """A keep file's column that can hold a Spanish cell name, after one of
    `prefixes`. `kind`, when set, limits it to the rows whose first column
    is that kind."""
    part: str
    column: int
    kind: str | None = None
    prefixes: tuple[str, ...] = ("",)


# Each keep file's columns that name a Spanish cell (the headers of the
# files say what each column holds; tools/checks/cell_parity.py#label
# writes a ShowMap value, its record finding a Cell or PathGrid id).
KEEP_CELLS: tuple[KeepCell, ...] = (
    KeepCell("cell-refs-keep", 1),
    KeepCell("cell-parity-keep", 1, kind="spanish", prefixes=("", "ShowMap ")),
    KeepCell("cell-parity-keep", 1, kind="record", prefixes=("Cell ", "PathGrid ")),
)


def renamed_keep_value(value: str, spec: KeepCell, old: str, new: str) -> str | None:
    """The value with the cell renamed, or None when it names another one.
    Like the references, only a whole name is renamed, never a prefix."""
    for prefix in spec.prefixes:
        if value.lower().startswith(prefix.lower()) \
                and value[len(prefix):].lower() == old.lower():
            return value[:len(prefix)] + new
    return None


def keep_layers(dirs: list[str]) -> list[str]:
    """The layer that declares the plugin directories and each mod layer
    below it, whose plugin takes core's cell names; none when the
    directories belong to no one layer."""
    layout = tree()
    try:
        owners = {layout.plugin_layer(d) for d in dirs}
    except LayoutError:
        return []
    if len(owners) != 1:
        return []
    owner = owners.pop()
    return [owner] + [child.id for child in layout.descendants(owner) if child.mod]


def renamed_keeps(layers: list[str], pairs: list[tuple[str, str]], dry_run: bool) -> int:
    """Rename the cells in the keep rows that name them (KEEP_CELLS), or
    each would go stale and fail its check; how many rows. Comments and
    every other row stay as written."""
    layout = tree()
    total = 0
    for layer in layers:
        for part in dict.fromkeys(spec.part for spec in KEEP_CELLS):
            path = layout.place(layer, part)
            if not path.exists():
                continue
            specs = [spec for spec in KEEP_CELLS if spec.part == part]
            lines = path.read_text(encoding="utf-8").split("\n")
            changed = 0
            for n, body in enumerate(lines):
                if not body.strip() or body.lstrip().startswith("#"):
                    continue
                parts = body.split("\t")
                for spec in specs:
                    if len(parts) <= spec.column \
                            or (spec.kind is not None and parts[0].strip() != spec.kind):
                        continue
                    # In map order, as the corpus takes them: a chain moves a row on.
                    hit = False
                    for old, new in pairs:
                        value = renamed_keep_value(parts[spec.column].strip(), spec, old, new)
                        if value is not None:
                            parts[spec.column] = value
                            hit = True
                    if hit:
                        lines[n] = "\t".join(parts)
                        changed += 1
            if changed and not dry_run:
                path.write_text("\n".join(lines), encoding="utf-8")
            total += changed
    return total


def read_map(path):
    pairs = []
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            line = line.rstrip("\n")
            if not line.strip() or line.startswith("#"):
                continue
            parts = line.split("\t")
            if len(parts) < 2 or not parts[0].strip() or not parts[1].strip():
                sys.exit(f"rename_cell: {path}:{n}: expected old<TAB>new")
            pairs.append((parts[0], parts[1]))
    return pairs


def main(argv):
    flags = ("--dry-run", "--no-scripts", "--repair")
    argv = list(argv)
    en_paths = []
    while "--en" in argv:
        i = argv.index("--en")
        if i + 1 >= len(argv):
            sys.exit(__doc__)
        en_paths.append(argv[i + 1])
        del argv[i:i + 2]
    args = [a for a in argv[1:] if a not in flags]
    dry_run = "--dry-run" in argv[1:]
    no_scripts = "--no-scripts" in argv[1:]
    repair = "--repair" in argv[1:]

    if args and args[0] == "--map":
        if len(args) < 3:
            sys.exit(__doc__)
        pairs = read_map(args[1])
        dirs = args[2:]
    else:
        if len(args) < 3:
            sys.exit(__doc__)
        pairs = [(args[0], args[1])]
        dirs = args[2:]

    corpus = load_corpus(dirs)
    if not corpus:
        sys.exit("rename_cell: no JSON records found in " + ", ".join(dirs))
    if dry_run:
        print("dry run: nothing will be written")

    names = None
    if repair:
        if not en_paths:
            sys.exit("rename_cell: --repair needs the English masters: --en <master.json> (repeat per master)")
        names = runtime_names(en_paths, dirs, corpus)

    leading = {path: records[0].get("name") for path, records in corpus.items()
               if records and records[0].get("type") == "Cell" and not deleted(records[0])}
    changed_paths = set()
    applied = [(old, new) for old, new in pairs
               if rename(corpus, old, new, no_scripts, changed_paths, repair, names)]
    done = len(applied)
    if not dry_run:
        for path in sorted(changed_paths):
            dump(corpus[path], path)
    renamed_files(corpus, leading, dry_run)
    kept = renamed_keeps(keep_layers(dirs), applied, dry_run)
    print(f"keep rows {'to update' if dry_run else 'updated'}: {kept}")
    if len(pairs) > 1:
        print(f"{done} of {len(pairs)} renames applied")
    print(f"{len(changed_paths)} file(s) {'to write' if dry_run else 'written'}")
    sys.exit(0 if done == len(pairs) else 1)


if __name__ == "__main__":
    main(sys.argv)
