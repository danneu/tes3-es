#!/usr/bin/env python3
"""Convert Spanish `name` fields from upstream Title Case to sentence case.

ROADMAP pass 4, DEC-0026. Upstream writes item, creature, spell and rank
names in English Title Case ("Zapato Comun", "Espada de Hierro"); standard
Spanish, and Bethesda's own Spanish localizations, capitalize only the first
word and proper nouns ("Zapato comun", "Espada de hierro").

Usage:
    python3 -m tools.edit.sentence_case [options] [<src_dir>...]

The source directories default to the layer's own plugin directories.

    --apply             write the files; without it nothing is written
    --layer <id>        the layer (default: the root layer); its tables are
                        the defaults below (tools/layout.py)
    --proper <tsv>      proper-noun table   (default: the layer's, with its
                        ancestry's: an inherited part)
    --exceptions <tsv>  exception table     (default: the layer's own)
    --demonyms          also lowercase the `demonym` rows of the proper-noun
                        table ("espada dwemer", "casco nordico"). Off by
                        default: GUIDELINES leaves that to its own decision.
    --terms             also convert current Spanish forms in the term store,
                        validating the complete result before writing
    --limit <n>         stop after n changed names (for sampling)
    --english <json>    an English master dump, for the cell names signs
                        carry; repeatable, in load order (default: the
                        layer's masters)

Output is a TSV on stdout, one row per name the pass would change:

    type <TAB> id <TAB> field <TAB> before <TAB> after <TAB> flags

`flags` is empty for an ordinary conversion and `unknown:<word>` when a word
being lowercased is never written in lowercase anywhere in the corpus prose --
the sign of a proper noun the table does not know about. A summary goes to
stderr.

What is never touched:
  * Cell, PathGrid, Dialogue and DialogueInfo records, whose names are ids the
    engine matches on (GUIDELINES, "What never changes");
  * Npc records, whose names are proper names throughout;
  * anything the exception table keeps;
  * an Activator whose name is a sign naming a cell the game shows
    (`sign_names`);
  * the first word of a name, whatever it is;
  * words and phrases in the proper-noun table;
  * ALL-CAPS tokens (roman numerals, "NO", "LEER") and tokens with an internal
    capital ("BlueDev", "Corazon-de-Piedra" is covered by the table).

Files are rewritten in split.py's format (indent=2, ensure_ascii=False,
trailing newline), so an untouched record produces no diff and editor-only
"_" keys survive.
"""

import collections
from collections.abc import Iterable
import copy
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import sys

# Record types whose `name` is an identifier or a proper name.
SKIP_TYPES = {"Cell", "PathGrid", "Dialogue", "DialogueInfo", "Npc"}

# Words that stay lower case anyway, so they are not "capitalized words" for
# the purpose of judging a name. Listing them keeps the report honest.
SMALL = {"de", "del", "la", "las", "el", "los", "y", "e", "en", "con", "a",
         "al", "para", "por", "o", "u", "un", "una", "unos", "unas", "que",
         "se", "su", "sus", "lo", "le", "les", "sin", "sobre"}

WORD = re.compile(r"[^\W\d_]+(?:[-'’][^\W\d_]+)*", re.UNICODE)

from tools.layout import tree  # noqa: E402
from tools.tree import cell_names  # noqa: E402


def read_tsv(path):
    """Yield the non-comment, non-header rows of a TSV as lists."""
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if not line or line.startswith("#"):
                continue
            row = line.split("\t")
            if row and row[0] == "word" or row and row[0] == "kind":
                continue  # header
            yield row


def read_proper(paths):
    """-> (protected words, demonym words, protected phrases longest first),
    the union of one or more tables (a layer's ancestry)."""
    words, demonyms, phrases = set(), set(), []
    rows = [row for path in ([paths] if isinstance(paths, str) else paths)
            for row in read_tsv(path)]
    for row in rows:
        if len(row) < 2:
            continue
        term, category = row[0], row[1]
        if " " in term:
            phrases.append(term)
        elif category == "demonym":
            demonyms.add(term)
        else:
            words.add(term)
    phrases.sort(key=len, reverse=True)
    return words, demonyms, phrases


def read_exceptions(path):
    """-> (skipped types, skipped exact names, compiled skip regexes)."""
    types, names, regexes = set(), set(), []
    for row in read_tsv(path):
        if len(row) < 3 or row[2] != "keep":
            continue
        kind, value = row[0], row[1]
        if kind == "type":
            types.add(value)
        elif kind == "name":
            names.add(value)
        elif kind == "regex":
            regexes.append(re.compile(value))
    return types, names, regexes


@dataclass(frozen=True)
class NameRow:
    """A `name keep` row of a case-exceptions table, where it sits."""
    path: str
    line: int
    value: str


def name_rows(path: str) -> list[NameRow]:
    """The table's `name keep` rows, for the check that each still names a record.

    A `name` row is kind, value, action, reason; one with another shape (a
    tab lost before the reason) is an error, since `read_exceptions` would
    skip it silently.
    """
    found: list[NameRow] = []
    with open(path, encoding="utf-8") as f:
        for number, line in enumerate(f, 1):
            row = line.rstrip("\n").split("\t")
            if line.startswith("#") or row[0] != "name":
                continue
            if len(row) != 4 or row[2] not in ("keep", "convert"):
                raise ValueError(f"{path}:{number}: a name row is kind, value, "
                                 "action (keep or convert), reason")
            if row[2] == "keep":
                found.append(NameRow(path, number, row[1]))
    return found


def json_files(dirs):
    for d in dirs:
        for root, _, files in os.walk(d):
            for f in sorted(files):
                if f.endswith(".json"):
                    yield os.path.join(root, f)


def prose_lowercase_words(records):
    """Every word the corpus writes in lower case anywhere in running text.

    A word being lowercased by this pass that is not in this set has never
    been written in lower case in the whole translation, which is the strongest
    available signal that it is a proper noun the table is missing.
    """
    seen = set()
    for rec in records:
        for field in ("text", "description"):
            v = rec.get(field)
            if isinstance(v, str):
                for w in WORD.findall(v):
                    if w[:1].islower():
                        seen.add(w.lower())
    return seen


def protected_spans(name, phrases):
    """Character spans of name covered by a protected multiword phrase."""
    spans = []
    for p in phrases:
        start = 0
        while True:
            i = name.find(p, start)
            if i < 0:
                break
            spans.append((i, i + len(p)))
            start = i + 1
    return spans


def convert(name: str, words: set[str], demonyms: set[str], phrases: list[str],
            lower_demonyms: bool) -> tuple[str, list[str]]:
    """-> (new name, [words lowercased])."""
    spans = protected_spans(name, phrases)
    out, changed, last, first = [], [], 0, True
    for m in WORD.finditer(name):
        out.append(name[last:m.start()])
        last = m.end()
        w = m.group(0)
        keep = (
            first
            or w.lower() in SMALL
            or not w[:1].isupper()
            or w in words
            or (w in demonyms and not lower_demonyms)
            or w.isupper()                       # roman numerals, acronyms
            or any(c.isupper() for c in w[1:])   # BlueDev, N'Gasta
            or any(s <= m.start() and m.end() <= e for s, e in spans)
        )
        first = False
        if keep:
            out.append(w)
        else:
            out.append(w.lower())
            changed.append(w)
    out.append(name[last:])
    return "".join(out), changed


def sign_names(cells: Iterable[str]) -> set[str]:
    """Every name a sign may carry to name a cell (DEC-0014, DEC-0333).

    `cells` is every name the game shows for a cell
    (`tools/tree/cell_names.py#shown`), never a Cell record's, whose name
    goes back to English at research/2 roadmap C1 (TOOL-0632).
    A sign names its cell verbatim, with the cell's capitals: the part after
    the town ("Balmora, Ocho Platos" -> "Ocho Platos"). A Vivec canton cell
    "Vivec, <Cantón>, <Lugar>" gives its sign the natural order "<Lugar>
    <Cantón>" (DEC-0014). An Activator whose
    name is one of these is a sign and keeps its casing, so this pass cannot
    undo it. Only an Activator is exempt, so an item that shares a cell's
    name still converts; exempting every Activator would also keep the
    descriptive signs this pass converts. A sign that shortens its cell's
    name cannot be derived and takes a `name` row in the case-exceptions
    table.
    """
    names: set[str] = set()
    for cell in cells:
        parts = cell.split(", ")
        if len(parts) < 2:
            continue
        names.add(", ".join(parts[1:]))
        if len(parts) == 3 and parts[0] == "Vivec":
            names.add(f"{parts[2]} {parts[1]}")
    return names


def load_records(paths):
    for path in paths:
        with open(path, encoding="utf-8") as f:
            yield path, json.load(f)


def fix_terms(words: set[str], demonyms: set[str],
              phrases: list[str], lower_demonyms: bool, apply: bool) -> int:
    """Case current forms together; leave history and rejected words intact."""
    from tools.terms.term_store import Store

    original = Store.load()
    documents = copy.deepcopy(original.documents)
    layout = original.layout
    layer_of = {layout.place(layer.id, "terms").resolve(): layer.id
                for layer in layout.ordered()}
    changed = 0

    def case(value: str) -> str:
        return convert(value, words, demonyms, phrases, lower_demonyms)[0]

    for filename, document in documents.items():
        for term in document["terms"]:
            before = copy.deepcopy(term)
            spanish = term["spanish"]
            spanish["preferred"] = case(spanish["preferred"])
            spanish["inflections"] = [case(v) for v in spanish["inflections"]]
            spanish["unclassified"] = [case(v) for v in spanish["unclassified"]]
            for alternative in spanish["alternatives"]:
                alternative["form"] = case(alternative["form"])
            matching = term["matching"]
            matching["forward_spanish_forms"] = [case(v) for v in matching["forward_spanish_forms"]]
            for reservation in term["reservations"]:
                reservation["spanish_forms"] = [case(v) for v in reservation["spanish_forms"]]
            for replacement in term["replacements"]:
                replacement["new"] = case(replacement["new"])
            if term != before:
                changed += 1
                print("\t".join(["term", term["id"], layer_of[Path(filename).resolve()],
                                 before["spanish"]["preferred"], spanish["preferred"], ""]))
    # A casing transformation is never permission to weaken validation or to
    # update only one of the store's linked matching/replacement fields.
    Store.from_documents(documents, layout=layout)
    if apply:
        for filename, document in documents.items():
            if document != original.documents[filename]:
                filename.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n",
                                    encoding="utf-8")
    return changed


def main(argv):
    argv = list(argv[1:])
    apply = "--apply" in argv
    lower_demonyms = "--demonyms" in argv
    argv = [a for a in argv if a not in ("--apply", "--demonyms")]

    def opt(flag, default=None):
        if flag in argv:
            i = argv.index(flag)
            v = argv[i + 1]
            del argv[i:i + 2]
            return v
        return default

    layout = tree()
    layer = layout.layer(opt("--layer")).id
    proper = opt("--proper")
    proper_paths = [proper] if proper else [str(p) for p in layout.chain(layer, "proper-nouns")]
    except_path = opt("--exceptions") or str(layout.path(layer, "case-exceptions"))
    if "--glossary" in argv:
        sys.exit("--glossary is retired; use --terms")
    terms = "--terms" in argv
    argv = [a for a in argv if a != "--terms"]
    limit = int(opt("--limit", "0"))
    english: list[str] = []
    while "--english" in argv:
        english.append(opt("--english"))
    src_dirs = [a for a in argv if not a.startswith("-")] or [
        str(d) for d in layout.plugin_dirs(layer)]

    words, demonyms, phrases = read_proper(proper_paths)
    skip_types, skip_names, skip_res = read_exceptions(except_path)
    from tools.checks.variety import listed, protected_lists, read_skip
    protected_records = read_skip(protected_lists(layer))
    # Reject an invalid store before any source-file writes in a combined run.
    if terms:
        from tools.terms.term_store import Store
        Store.load()

    files = list(json_files(src_dirs))
    loaded = list(load_records(files))
    prose = prose_lowercase_words(r for _, data in loaded for r in data)
    signs = sign_names(cell_names.shown(layer, english or None))

    stats = collections.Counter()
    unknown_words = collections.Counter()
    print("type\tid\tfield\tbefore\tafter\tflags")

    for path, data in loaded:
        dirty = False
        for rec in data:
            rtype = rec.get("type")
            if listed(f"{rtype}:{rec.get('id', '')}".lower(), protected_records) is not None:
                stats["exempt"] += 1
                continue
            if rtype in SKIP_TYPES:
                continue
            fields = []
            if isinstance(rec.get("name"), str) and rec["name"].strip():
                fields.append(("name", None))
            for i, rn in enumerate(rec.get("rank_names") or []):
                if isinstance(rn, str) and rn.strip():
                    fields.append(("rank_names", i))
            for field, idx in fields:
                before = rec["name"] if idx is None else rec["rank_names"][idx]
                fname = field if idx is None else f"{field}[{idx}]"
                if (rtype in skip_types and idx is None) or before in skip_names \
                        or (rtype == "Activator" and before in signs) \
                        or any(r.search(before) for r in skip_res):
                    stats["exempt"] += 1
                    continue
                after, changed = convert(before, words, demonyms, phrases,
                                         lower_demonyms)
                if after == before:
                    stats["untouched"] += 1
                    continue
                flags = [f"unknown:{w}" for w in changed
                         if w.lower() not in prose]
                for w in changed:
                    if w.lower() not in prose:
                        unknown_words[w] += 1
                stats["changed"] += 1
                if flags:
                    stats["with unknown word"] += 1
                print("\t".join([rtype, str(rec.get("id", "")), fname,
                                 before, after, ",".join(flags)]))
                if idx is None:
                    rec["name"] = after
                else:
                    rec["rank_names"][idx] = after
                dirty = True
                if limit and stats["changed"] >= limit:
                    break
        if dirty and apply:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
                f.write("\n")

    if terms:
        stats["terms changed"] = fix_terms(
            words, demonyms, phrases, lower_demonyms, apply)

    print(f"sentence_case: {stats['changed']} names changed, "
          f"{stats['untouched']} untouched, {stats['exempt']} exempt, "
          f"{stats['with unknown word']} with a word the table does not know"
          + (f", {stats['terms changed']} terms"
             if terms else "")
          + ("" if apply else " (dry run)"), file=sys.stderr)
    if unknown_words:
        print("sentence_case: unknown words, most frequent first:",
              file=sys.stderr)
        for w, n in unknown_words.most_common(40):
            print(f"  {n:4d}  {w}", file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv)
