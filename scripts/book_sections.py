#!/usr/bin/env python3
"""Sentence-case the interior section headings inside Book `text`.

ROADMAP pass 6, DECISIONS 44 as extended by DECISIONS 49 (8). Pass 4's
scripts/book_headings.py converted the leading title block and the
"Parte / Capitulo / Sermon" lines; the headings that break a book into
sections further down ("Los Fantasmas Caminan Entre Ellos", "El Santuario
Familiar", "Recetas de Sanadores") kept the upstream's English Title Case.
This is the same conversion, the same tables and the same proper-noun
protections, applied to those lines.

Usage:
    book_sections.py [<src_dir>...] [--apply] [--except <tsv>] [--skip <ids>]
                     [--all]

    --apply         write the files; without it nothing is written
    --except <tsv>  the ruling table (default scratch/20260904-book-sections.tsv)
    --skip <file>   records never edited; repeatable
                    (default spell-nofix.txt and variety-keep.txt)
    --all           report every candidate, including the ones the detector
                    would drop, for reviewing the detector itself

What counts as an interior heading:
  * a line on its own between two blank lines of the <BR>-delimited markup,
    outside the leading centered title block (that block is pass 4's);
  * at most 60 characters, two or more words, at least one capitalized
    non-initial word, no sentence-ending punctuation, no quotation marks;
  * not ALL-CAPS (DECISIONS 44 keeps those), not a byline or dateline
    ("por ...", "de ...", "Dia ..."), not a "Parte/Capitulo/..." line
    (pass 4 owns those), and not a line the conversion would leave alone
    (a phrase of nothing but proper nouns, so a name list drops out here).

Every surviving candidate is classified:

    auto   the neighbouring lines are prose, so the line is a heading
    check  the line could be a verse (a short line among short lines) or a
           cited book title (it matches a Book `name`); a reader settles it

`auto` rows are converted. `check` rows are converted only when the ruling
table says so, so a run is reproducible and a reader's decision is recorded
rather than re-derived. The table is

    id <TAB> line <TAB> ruling <TAB> replacement

with ruling one of `heading` (sentence-case it), `title` (a cited book title:
write the Book `name` verbatim, DECISIONS 49), `verse`, `name` or `skip`
(leave the line alone). `replacement` is optional and overrides the computed
text; for a `title` row it is filled in from the cited book's `name`.

The report TSV on stdout is

    plugin  id  class  ruling  before  after  prev  next

and a summary goes to stderr.
"""

import collections
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import book_headings as bh  # noqa: E402  (chdirs to the repo root on import)
import demonyms  # noqa: E402
import spell  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEF_EXCEPT = os.path.join(HERE, "scratch", "20260904-book-sections.tsv")
DEF_SKIP = [os.path.join(HERE, "spell-nofix.txt"),
            os.path.join(HERE, "variety-keep.txt")]

MAXLEN = 60
# A quoted sentence is not a heading: bh.heading_like rejects the double
# quotes, these catch the single ones the 36 Lessons and the novels use.
QUOTED = re.compile(r"(?:^|\s)['‘’\"«]|['‘’\"»]$")
# A dateline or an era stamp ("Final de la Recolección, año 172 3E").
DATED = re.compile(r"\d\s*[123]\s*E\b|\b[123]\s*E\s*\d|\d{3,}")
BREAK = re.compile(r"<BR\s*/?>|<P\s*/?>|<DIV[^>]*>|\r\n|\n", re.I)
TAG = re.compile(r"<[^>]*>")
ALIGN = re.compile(r'<DIV\s+ALIGN\s*=\s*"?(\w+)"?', re.I)


def lines(text):
    """-> [(start, end, raw, visible, align)], one entry per markup line."""
    out, pos, align = [], 0, "LEFT"
    for m in BREAK.finditer(text):
        raw = text[pos:m.start()]
        out.append((pos, m.start(), raw, TAG.sub("", raw).strip(), align))
        a = ALIGN.match(m.group(0))
        if a:
            align = a.group(1).upper()
        pos = m.end()
    raw = text[pos:]
    out.append((pos, len(text), raw, TAG.sub("", raw).strip(), align))
    return out


def body_start(ls):
    """Index of the first line past the leading centered title block."""
    seen = False
    for i, (_, _, _, vis, align) in enumerate(ls):
        if not vis:
            continue
        if align == "CENTER" and not seen:
            continue
        seen = True
        return i
    return len(ls)


def neighbour(ls, i, step):
    """The nearest non-blank line in one direction, or None."""
    j = i + step
    while 0 <= j < len(ls):
        if ls[j][3]:
            return ls[j][3]
        j += step
    return None


def blank_side(ls, i, step):
    j = i + step
    if not (0 <= j < len(ls)):
        return True
    return not ls[j][3]


def candidates(text):
    """-> [(index, visible)] of the interior lines shaped like a heading."""
    ls = lines(text)
    start = body_start(ls)
    out = []
    for i in range(start, len(ls)):
        vis = ls[i][3]
        if not vis or len(vis) > MAXLEN:
            continue
        if not blank_side(ls, i, -1) or not blank_side(ls, i, 1):
            continue
        if bh.SKIPLINE.match(vis) or bh.CHAPTER.match(vis):
            continue
        if not bh.heading_like(vis):
            continue
        if "¿" in vis or "¡" in vis or QUOTED.search(vis):
            continue                       # a quoted sentence, not a heading
        out.append((i, vis))
    return ls, out


def classify(ls, i, vis, names):
    """-> (class, note)."""
    key = vis.rstrip(":").strip().lower()
    if key in names:
        return "check", "title:" + names[key][0]
    if vis[0] in "[(" or "(" in vis:
        return "check", "bracketed"
    if DATED.search(vis):
        return "check", "dateline"
    if vis[0].islower():
        return "check", "lowercase-first-word"
    nxt, prv = neighbour(ls, i, 1), neighbour(ls, i, -1)
    short = [n for n in (nxt, prv) if n is not None and len(n) <= MAXLEN]
    if short:
        return "check", "short-neighbour"
    return "auto", ""


def read_rulings(path):
    out = {}
    if not os.path.exists(path):
        return out
    for line in open(path, encoding="utf-8"):
        if line.startswith("#"):
            continue
        row = line.rstrip("\n").split("\t")
        if len(row) < 3 or row[0] == "id":
            continue
        out[(row[0].lower(), row[1])] = (row[2], row[3] if len(row) > 3 else "")
    return out


def main(argv):
    argv = list(argv[1:])
    apply = "--apply" in argv
    show_all = "--all" in argv
    argv = [a for a in argv if a not in ("--apply", "--all")]

    def opt(flag, default):
        out = []
        while flag in argv:
            i = argv.index(flag)
            out.append(argv[i + 1])
            del argv[i:i + 2]
        return out or default

    except_path = opt("--except", [DEF_EXCEPT])[-1]
    skip_paths = opt("--skip", DEF_SKIP)
    dirs = [a for a in argv if not a.startswith("-")] or \
        [os.path.join(HERE, "src")]

    skip = set()
    for path in skip_paths:
        skip |= demonyms.read_skip(path)
    rulings = read_rulings(except_path)

    files = sorted(p for p in demonyms.json_files(dirs)
                   if p.endswith("_Book.json"))
    loaded = [(p, json.load(open(p, encoding="utf-8"))) for p in files]
    attested = bh.build_lower_attested()

    # Every Book name, for the cited-title class (DECISIONS 49).
    names = {}
    for _, data in loaded:
        for rec in data:
            if rec.get("type") == "Book" and rec.get("name"):
                names.setdefault(rec["name"].strip().lower(),
                                 (rec["id"], rec["name"].strip()))

    rows = []
    counts = collections.Counter()
    for path, data in loaded:
        plugin = path.split(os.sep)[-2]
        dirty = False
        for rec in data:
            if rec.get("type") != "Book":
                continue
            text = rec.get("text") or ""
            if not text.strip():
                continue
            hand = spell.location(rec).lower() in skip
            protect = bh.name_protect(rec.get("name") or "")
            ls, cands = candidates(text)
            edits = []
            for i, vis in cands:
                a, b, raw, _, _ = ls[i]
                tags = [(m.start(), m.end()) for m in TAG.finditer(raw)]
                new_raw = bh.convert(raw, protect, attested, tags)
                cls, note = classify(ls, i, vis, names)
                ruling, override = rulings.get((rec["id"].lower(), vis),
                                               ("", ""))
                if ruling == "title" and not override and note.startswith("title:"):
                    override = names[vis.rstrip(":").strip().lower()][1]
                if override:
                    new_raw = raw.replace(vis, override, 1)
                if new_raw == raw and not ruling:
                    if show_all:
                        rows.append((plugin, rec["id"], cls, "no-change",
                                     vis, vis, note))
                    continue
                if ruling in ("verse", "name", "skip"):
                    take = False
                elif ruling in ("heading", "title"):
                    take = True
                else:
                    take = cls == "auto"
                new_vis = TAG.sub("", new_raw).strip()
                rows.append((plugin, rec["id"],
                             cls + ("/hand" if hand else ""),
                             ruling or ("HAND" if hand else
                                        "apply" if take else "HOLD"),
                             vis, new_vis,
                             note or (neighbour(ls, i, 1) or "")[:60]))
                counts[cls + ("/hand" if hand else "")] += 1
                if take and not hand:
                    edits.append((a, b, new_raw))
            if edits:
                buf, last = [], 0
                for a, b, new_raw in sorted(edits):
                    buf.append(text[last:a])
                    buf.append(new_raw)
                    last = b
                buf.append(text[last:])
                rec["text"] = "".join(buf)
                dirty = True
        if dirty and apply:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
                f.write("\n")

    print("plugin\tid\tclass\truling\tbefore\tafter\tnote")
    for row in rows:
        print("\t".join(row))
    applied = [r for r in rows if r[3] in ("apply", "heading", "title")]
    print(f"sections: {len(rows)} candidate lines in "
          f"{len({r[1] for r in rows})} records; "
          f"{len(applied)} applied in {len({r[1] for r in applied})} records"
          + ("" if apply else " (dry run)"), file=sys.stderr)
    for k, n in sorted(counts.items()):
        print(f"  {n:5d}  {k}", file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv)
