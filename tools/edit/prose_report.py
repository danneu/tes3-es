#!/usr/bin/env python3
"""Select prose records by batch unit and write a report `batch.py` can extract.

Usage:
    python3 -m tools.edit.prose_report <out.tsv> [<src_dir>...] [selectors] [--unit NAME]
    python3 -m tools.edit.prose_report --plan <plan.tsv> --out-dir <dir> [<src_dir>...]
    python3 -m tools.edit.prose_report --write-plan <plan.tsv> [<src_dir>...]

The source directories default to the layer's own plugins (`--layer`,
default the root layer; tools/layout.py).

The output is a TSV in `variety.py`'s report format:

    type, id, field, category, match, snippet

with category "prose", match the unit name (empty when no unit is named) and
snippet the first 80 characters of the current Spanish. `batch.py extract`
consumes it unchanged, so the whole reviewed-batch loop works on a prose
selection exactly as it did on a variety report:

    python3 -m tools.edit.prose_report tmp/prose/mq-01.tsv \\
        --quest A1_1_FindSpymaster A1_2_AntabolisInformant
    python3 -m tools.edit.batch extract tmp/prose/mq-01.tsv \\
        tmp/batches/mq-01.json --chunk 30

Records the layer's `spell-nofix` and `variety-keep` lists name are skipped,
as in every other scripted pass, with the female twin of a male line they
name (`tools/tree/align.py#listed_key`). Nothing here writes the plugins.

Selectors (combined with AND; repeatable ones take several values)
------------------------------------------------------------------
    --quest <journal id>...   DialogueInfo whose filters name that journal
                              quest (the first Journal filter of a line is
                              the quest it is counted under, so every line
                              lands in exactly one unit)
    --topic <topic id>...     DialogueInfo living under that Dialogue topic
                              (a Journal topic id selects its journal text)
    --plugin <name>           Morrowind | Tribunal | Bloodmoon: the master
                              the plugin directory translates, as its layer
                              declares it
    --type <kind>...          Topic | Greeting | Voice | Persuasion | Journal
    --unattached              only lines with no Journal filter: greetings,
                              topic explanations, services, voice lines
    --bank <race/sex>         lines whose sound path sits in that voice bank
                              ("b/f" for vo\\b\\f\\...); a voice run takes
                              one bank so every line of a clip is one unit
    --books <book id>...      Book records (their "text" field)
    --all-books               every Book record
    --part <i>/<n>            the i-th of n equal ordered slices of whatever
                              the other selectors picked; how a large quest
                              or topic is split into ordered halves
    --unit <name>             value written in the `match` column

With no selector at all every DialogueInfo with text is selected.

Plans
-----
A plan file is a TSV of `unit, selector, lines`, where `selector` is the
command line (option words, shell-quoted) that reproduces that unit:

    mw-mq-01   --quest A1_1_FindSpymaster A1_2_AntabolisInformant   31

`--plan <plan.tsv> --out-dir <dir>` writes one report per row, named after
the unit, and prints the row count of each so a plan can be checked against
what it actually selects. `--write-plan <plan.tsv>` computes the recommended
partition of the whole corpus and writes it: Morrowind main quest, Morrowind
faction and side quests, Morrowind generic dialogue, Tribunal, Bloodmoon and
the books, in the ROADMAP pass 6 order. Units hold `--target` lines (default
32), never fewer than `--min-unit` (25) nor more than `--max-unit` (40)
except where one indivisible record group forces it; a quest or topic larger
than the maximum is split into ordered parts with `--part`.
"""

import argparse
import collections
import json
import math
import os
import re
import shlex
import sys

from tools.edit import batch  # noqa: E402
from tools.checks import variety  # noqa: E402

from tools.layout import tree  # noqa: E402
from tools.voice.ui import catalog  # noqa: E402

SNIPPET = 80

# The Morrowind main quest: the A/B/C journal ids (Caius and the informants,
# the Nerevarine trials, the Ashlander tribes, the Hortator votes, Vivec and
# Dagoth Ur), read off the Journal records, plus the back path CX_.
MAIN_QUEST_RE = re.compile(
    r"^(A1|A2|B1|B2|B2a|B2b|B2c|B3|B4|B5|B6|B7|B8|C0|C1|C2|C3|CX)_", re.I)

# The unit-name prefixes of the pass-6 plan for the root layer's second and
# third masters (the first one's units are split further, see plan_rows).
LATER_MASTER_TAGS = ("tr", "bm")


# --- corpus ---------------------------------------------------------------

class Line:
    """One selectable prose field."""

    __slots__ = ("type", "id", "field", "es", "topic", "ttype", "plugin",
                 "quest", "order", "bank", "says")

    def __init__(self, **kw):
        for k in self.__slots__:
            setattr(self, k, kw.get(k))

    @property
    def key(self):
        return (self.type, self.id.lower(), self.field)


def plugin_of(path):
    """The master a file's plugin directory translates, as its layer declares
    it (plan/261020-0900/I3)."""
    return tree().plugin_master(path)


def first_quest(rec):
    """The journal quest a line is counted under: its first Journal filter."""
    for flt in rec.get("filters") or []:
        if isinstance(flt, dict) and flt.get("filter_type") == "Journal" and flt.get("id"):
            return flt["id"]
    return ""


def bank_of(rec):
    """The voice bank a line's sound path sits in ("b/f" for
    `vo\\b\\f\\Hlo_BF117.mp3`), or "" for a line with no clip."""
    parts = str(rec.get("sound_path") or "").replace("\\", "/").lower().split("/")
    return "/".join(parts[1:-1]) if len(parts) > 2 and parts[0] == "vo" else ""


def voiced_says(rec):
    """(sound path, subtitle) of each Say line of a Script's text that plays
    a voice clip: a path in a voice bank (`bank_of`), parsed as the voice
    tools parse it (tools/voice/ui/catalog.py#parse_say_lines)."""
    return [(sound, said) for sound, said in
            catalog.parse_say_lines(str(rec.get("text") or ""))
            if bank_of({"sound_path": sound})]


def load_lines(src_dirs, skip, says=False):
    """Every DialogueInfo and Book field with text, in the plugins' reading order.

    With `says`, also the text of each Script record holding a voiced Say
    (`voiced_says`), with those Says as the line's `says`: a voice run
    reviews the subtitles the script speaks (TOOL-0603).

    A record held by several plugins is kept once, under the first plugin
    that holds it: `batch.py apply` writes every copy anyway (DEC-0011).
    """
    lines, seen, topic_type = [], set(), None
    order = 0
    for path, topic_id, rec in batch.load_src(src_dirs):
        rtype = rec.get("type")
        if rtype == "Dialogue":
            topic_type = rec.get("dialogue_type")
            continue
        if rtype not in ("DialogueInfo", "Book") and not (says and rtype == "Script"):
            continue
        if "DELETED" in str(rec.get("flags", "")):
            continue
        voiced = voiced_says(rec) if rtype == "Script" else []
        if rtype == "Script" and not voiced:
            continue
        rid = str(rec.get("id") or "")
        if variety.listed(f"{rtype}:{rid}".lower(), skip) is not None:
            continue
        text = rec.get("text") or ""
        if not text.strip():
            continue
        key = (rtype, rid.lower(), (topic_id or "").lower())
        if key in seen:
            continue
        seen.add(key)
        ttype = (topic_type if rtype == "DialogueInfo" else "")
        lines.append(Line(type=rtype, id=rid, field="text", es=text,
                          topic=topic_id or "", ttype=ttype or "",
                          plugin=plugin_of(path),
                          quest=first_quest(rec) if rtype == "DialogueInfo" else "",
                          order=order, bank=bank_of(rec), says=voiced))
        order += 1
    return lines


# --- selection ------------------------------------------------------------

def select(lines, args):
    quests = {q.lower() for q in (args.quest or [])}
    topics = {t.lower() for t in (args.topic or [])}
    types = {t.lower() for t in (args.type or [])}
    books = {b.lower() for b in (args.books or [])}
    want_books = bool(books) or args.all_books
    # Books join a selection only when asked for; asking only for books
    # leaves the dialogue out.
    want_dialogue = not want_books or bool(
        quests or topics or types or args.unattached or args.bank)
    out = []
    for ln in lines:
        if ln.type == "Book":
            if not want_books:
                continue
            if books and ln.id.lower() not in books:
                continue
        else:
            if not want_dialogue:
                continue
            if quests and ln.quest.lower() not in quests:
                continue
            if topics and ln.topic.lower() not in topics:
                continue
            if types and ln.ttype.lower() not in types:
                continue
            if args.unattached and ln.quest:
                continue
            if args.bank and ln.bank != args.bank.lower():
                continue
        if args.plugin and ln.plugin.lower() != args.plugin.lower():
            continue
        out.append(ln)
    if args.part:
        out = slice_part(out, *args.part)
    return out


def parse_part(text):
    m = re.fullmatch(r"(\d+)\s*/\s*(\d+)", text.strip())
    if not m:
        raise argparse.ArgumentTypeError("--part wants i/n, e.g. 2/3")
    i, n = int(m.group(1)), int(m.group(2))
    if not 1 <= i <= n:
        raise argparse.ArgumentTypeError(f"--part {text}: i must be 1..n")
    return (i, n)


def slice_part(items, i, n):
    """The i-th of n ordered slices, sizes differing by at most one."""
    q, r = divmod(len(items), n)
    start = (i - 1) * q + min(i - 1, r)
    return items[start:start + q + (1 if i - 1 < r else 0)]


# --- report ---------------------------------------------------------------

def snippet(text):
    flat = " ".join(text.replace("\t", " ").split())
    return flat[:SNIPPET]


def write_report(path, lines, unit=""):
    os.makedirs(os.path.dirname(os.path.abspath(path)) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("type\tid\tfield\tcategory\tmatch\tsnippet\n")
        for ln in lines:
            f.write("\t".join([ln.type, ln.id, ln.field, "prose", unit,
                               snippet(ln.es)]) + "\n")
    return len(lines)


# --- the recommended partition -------------------------------------------

def bucket_units(buckets, target, minimum, maximum):
    """Pack ordered (name, lines) buckets into units of about `target`.

    A bucket bigger than `maximum` becomes ordered parts of its own; the
    rest are packed in order, so a unit holds whole neighbouring quests or
    topics and no line lands in two units.
    """
    units, cur = [], []           # cur: [(name, count)]
    for name, count in buckets:
        if count > maximum:
            if cur:
                units.append(cur)
                cur = []
            parts = math.ceil(count / target)
            for i in range(1, parts + 1):
                units.append([(name, len(slice_part(range(count), i, parts)),
                               (i, parts))])
            continue
        if cur and sum(c for _, c, *_ in cur) + count > maximum:
            units.append(cur)
            cur = []
        cur.append((name, count))
        if sum(c for _, c, *_ in cur) >= target:
            units.append(cur)
            cur = []
    if cur:
        units.append(cur)

    # Merge an undersized unit into an adjacent one where they still fit:
    # flushing before an oversized bucket, and a group's tail, leave stubs.
    def size(u):
        return sum(c for _, c, *_ in u)

    def whole(u):
        return all(len(b) == 2 for b in u)   # no --part bucket inside

    merged, i = [], 0
    while i < len(units):
        u = units[i]
        if whole(u) and size(u) < minimum:
            if merged and whole(merged[-1]) and size(merged[-1]) + size(u) <= maximum:
                merged[-1].extend(u)
                i += 1
                continue
            if i + 1 < len(units) and whole(units[i + 1]) and \
                    size(u) + size(units[i + 1]) <= maximum:
                units[i + 1] = u + units[i + 1]
                i += 1
                continue
        merged.append(u)
        i += 1
    return merged


def group_buckets(lines, keyfn, sort=True):
    """(key, [lines]) buckets, by key so units run in journal/topic order.

    Lines keep the plugins' order inside a bucket: that is the order the engine
    tries a topic's entries in, and the order a reviewer reads them in.
    """
    buckets = collections.OrderedDict()
    for ln in lines:
        buckets.setdefault(keyfn(ln), []).append(ln)
    items = list(buckets.items())
    return sorted(items, key=lambda kv: kv[0].lower()) if sort else items


def plan_rows(lines, target, minimum, maximum):
    """The recommended partition: (unit name, selector words, line count)."""
    rows = []

    def emit(prefix, buckets, base_sel, kind):
        units = bucket_units([(n, len(v)) for n, v in buckets],
                             target, minimum, maximum)
        width = max(2, len(str(len(units))))
        for i, unit in enumerate(units, 1):
            name = f"{prefix}-{i:0{width}d}"
            sel = list(base_sel)
            if len(unit) == 1 and len(unit[0]) == 3:
                sel += [kind, unit[0][0], "--part", f"{unit[0][2][0]}/{unit[0][2][1]}"]
            else:
                sel += [kind] + [n for n, *_ in unit]
            rows.append((name, sel, sum(c for _, c, *_ in unit)))

    spoken = [ln for ln in lines if ln.type == "DialogueInfo" and ln.ttype != "Journal"]
    journal = [ln for ln in lines if ln.type == "DialogueInfo" and ln.ttype == "Journal"]
    books = [ln for ln in lines if ln.type == "Book"]

    def by_plugin(seq, plugin):
        return [ln for ln in seq if ln.plugin == plugin]

    first, *later = tree().masters(None)
    # 1. The first master's main quest: dialogue then its journal.
    mw_spoken = by_plugin(spoken, first)
    mq = [ln for ln in mw_spoken if MAIN_QUEST_RE.match(ln.quest or "")]
    emit("mw-mq", group_buckets(mq, lambda l: l.quest),
         ["--plugin", first], "--quest")
    mq_j = [ln for ln in journal
            if ln.plugin == first and MAIN_QUEST_RE.match(ln.topic or "")]
    emit("mw-mq-journal", group_buckets(mq_j, lambda l: l.topic),
         ["--plugin", first, "--type", "Journal"], "--topic")
    # Every journal selector carries its plugin: a journal topic id can be
    # held by more than one plugin, so a bare --topic would select the same
    # quest twice.

    # 2. The first master's faction and side quests, grouped by journal id family.
    side = [ln for ln in mw_spoken
            if ln.quest and not MAIN_QUEST_RE.match(ln.quest)]
    emit("mw-quest", group_buckets(side, lambda l: l.quest),
         ["--plugin", first], "--quest")
    side_j = [ln for ln in journal
              if ln.plugin == first and not MAIN_QUEST_RE.match(ln.topic or "")]
    emit("mw-quest-journal", group_buckets(side_j, lambda l: l.topic),
         ["--plugin", first, "--type", "Journal"], "--topic")

    # 3. The first master's generic dialogue, by kind then topic.
    for kind, prefix in (("Topic", "mw-topic"), ("Greeting", "mw-greeting"),
                         ("Persuasion", "mw-persuasion"), ("Voice", "mw-voice")):
        sel = ["--plugin", first, "--unattached", "--type", kind]
        emit(prefix,
             group_buckets([ln for ln in mw_spoken
                            if not ln.quest and ln.ttype == kind],
                           lambda l: l.topic),
             sel, "--topic")

    # 4 and 5. The later masters: quests, journal, then generic.
    for plugin, tag in zip(later, LATER_MASTER_TAGS):
        sp = by_plugin(spoken, plugin)
        emit(f"{tag}-quest", group_buckets([ln for ln in sp if ln.quest],
                                           lambda l: l.quest),
             ["--plugin", plugin], "--quest")
        emit(f"{tag}-journal",
             group_buckets(by_plugin(journal, plugin), lambda l: l.topic),
             ["--plugin", plugin, "--type", "Journal"], "--topic")
        for kind, prefix in (("Topic", f"{tag}-topic"),
                             ("Greeting", f"{tag}-greeting"),
                             ("Persuasion", f"{tag}-persuasion"),
                             ("Voice", f"{tag}-voice")):
            emit(prefix,
                 group_buckets([ln for ln in sp if not ln.quest and ln.ttype == kind],
                               lambda l: l.topic),
                 ["--plugin", plugin, "--unattached", "--type", kind], "--topic")

    # 6. Books, one unit per book: a book is far longer than a dialogue line,
    # so the unit is the record, and Opus writes them (DEC-0051).
    for ln in books:
        slug = re.sub(r"[^a-z0-9._-]+", "-", ln.id.lower()).strip("-")
        rows.append((f"book-{slug}", ["--books", ln.id], 1))
    return rows


def write_plan(path, rows):
    os.makedirs(os.path.dirname(os.path.abspath(path)) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("unit\tselector\tlines\n")
        for name, sel, n in rows:
            f.write(f"{name}\t{shlex.join(sel)}\t{n}\n")
    return len(rows)


def read_plan(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        header = next(f, "").rstrip("\n").split("\t")
        if header[:2] != ["unit", "selector"]:
            sys.exit(f"prose_report: {path} is not a plan file")
        for line in f:
            row = line.rstrip("\n").split("\t")
            if len(row) >= 2 and row[0].strip():
                rows.append((row[0].strip(), shlex.split(row[1])))
    return rows


# --- main -----------------------------------------------------------------

def add_selectors(p):
    p.add_argument("--quest", nargs="+", metavar="ID")
    p.add_argument("--topic", nargs="+", metavar="ID")
    p.add_argument("--plugin", metavar="NAME")
    p.add_argument("--type", nargs="+", metavar="KIND")
    p.add_argument("--unattached", action="store_true")
    p.add_argument("--bank", metavar="R/S")
    p.add_argument("--books", nargs="+", metavar="ID")
    p.add_argument("--all-books", action="store_true")
    p.add_argument("--part", type=parse_part, metavar="i/n")
    return p


def selector_parser():
    """Parses just a plan row's selector, with no positionals to swallow."""
    return add_selectors(argparse.ArgumentParser(prog="selector",
                                                 add_help=False))


def build_parser():
    p = argparse.ArgumentParser(
        description=__doc__.split("\n\n")[0],
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="\n".join(__doc__.split("\n")[3:]))
    p.add_argument("out", nargs="?", help="report TSV to write")
    p.add_argument("src_dirs", nargs="*", help="plugin directories (default: the layer's)")
    p.add_argument("--layer", help="the layer (default: the root layer)")
    add_selectors(p)
    p.add_argument("--unit", default="", metavar="NAME")
    p.add_argument("--plan", metavar="PLAN.TSV")
    p.add_argument("--out-dir", metavar="DIR")
    p.add_argument("--write-plan", metavar="PLAN.TSV")
    p.add_argument("--target", type=int, default=32)
    p.add_argument("--min-unit", type=int, default=25)
    p.add_argument("--max-unit", type=int, default=40)
    p.add_argument("--skip", action="append", metavar="FILE",
                   help="records to leave out; repeatable "
                        "(default: the layer's two record lists)")
    return p


def main(argv=None):
    p = build_parser()
    args = p.parse_args(argv)

    src_dirs = list(args.src_dirs)
    if args.plan or args.write_plan:
        # In plan modes no report path is wanted, so the leading positional
        # is either a src dir (a bare invocation) or the report path the
        # `just prose-report` recipe always passes, which is dropped.
        if args.out:
            if os.path.isdir(args.out):
                src_dirs.insert(0, args.out)
            args.out = None
    if not src_dirs:
        src_dirs = [str(d) for d in tree().plugin_dirs(args.layer)]

    skip = variety.read_skip(args.skip if args.skip else variety.protected_lists(args.layer))
    lines = load_lines(src_dirs, skip)

    if args.write_plan:
        rows = plan_rows(lines, args.target, args.min_unit, args.max_unit)
        n = write_plan(args.write_plan, rows)
        total = sum(c for _, _, c in rows)
        print(f"prose_report: {n} units, {total} records -> {args.write_plan}")
        by = collections.Counter(name.rsplit("-", 1)[0] for name, _, _ in rows)
        for k, v in by.most_common():
            print(f"  {v:5d}  {k}")
        return 0

    if args.plan:
        if not args.out_dir:
            p.error("--plan needs --out-dir")
        sp = selector_parser()
        total = 0
        for name, sel in read_plan(args.plan):
            sub = sp.parse_args(sel)
            out = os.path.join(args.out_dir, f"{name}.tsv")
            n = write_report(out, select(lines, sub), name)
            total += n
            print(f"{name}\t{n}\t{out}")
        print(f"prose_report: {total} records")
        return 0

    if not args.out:
        p.error("no report path given")
    n = write_report(args.out, select(lines, args), args.unit)
    print(f"prose_report: {n} records -> {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
