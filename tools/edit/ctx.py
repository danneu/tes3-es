#!/usr/bin/env python3
"""Everything needed to judge one record's translation, in one place.

Usage:
    python3 -m tools.edit.ctx [<type>] <id> [<type> <id>]... [--layer <id>]
                              [--aligned <tsv>] [--full] [--no-twins]
                              [--src <dir>...] [--map <tsv>] [--english <json>...]

The aligned table, the plugin directories (the layer's ancestry's), the
manifest and the English master dumps default to the layer's
(tools/layout.py; default the root layer).

Several `<type> <id>` pairs are shown one after the other, each as its own
call would show it, and the layer is read once for them all. One that
matches nothing is named on stderr, and the exit status is then 1. Quote
an id that has spaces.

Prints plain text, one labelled section per kind of context. Sections that
have nothing to say are left out.

    == <Type>:<id>       the record, and every plugin file that holds it.
                         A DialogueInfo id is unique only inside its topic
                         (Bethesda reused a few INFO ids), so a reused id
                         gets one section per topic, headed by it
    en:/es:              each text field, English and current Spanish
    copies:              per-file text, only when the plugin copies disagree
    note:                the record's `_note`, or for a copy of a line (a
                         female twin, a speaker-sex copy) its owner's
                         (tools/tree/notes.py)
    terms:               each term whose matching accepts the English, with
                         its rationale and rejected forms
                         (tools/terms/glossary.py#term_reasons)
    errata:              each errata-log row on the record, any layer's
                         (a female twin shows its male line's): field,
                         was -> now, file, lead and how it relates to
                         Patch for Purists (TOOL-0556), wrong and evidence
    pfp-lead:            the record's pfp-leads rows: version, verdict,
                         reason and note
    keep:                every keep-file row that names the record, with
                         its file, line and note
                         (tools/tree/reasons.py#KEEPS)
    cites:               each DEC-/TOOL- entry the note and the rows above
                         cite, once: title, Rule (only the cited items
                         when a cite names some) and Rejected, cut at
                         reasons.CITE_TRIM characters unless --full; a cite
                         no live entry heads prints as dead
    speaker:            DialogueInfo: speaker id, race, class, faction,
                         cell, sex and rank, as far as they are set
    topic:               the Dialogue record the entry lives under, and its
                         dialogue_type
    filters:             one readable line per filter
    audience:            a spoken line: who hears it in each shipped build
                         (core, core with each mod layer, the bundle with
                         the errata), as tools/checks/audience.py reads
                         them; a mod layer or the errata can flip a
                         player-sex filter, and where the builds differ
                         the line says the Spanish must name neither sex
    script:              the entry's result script, when it has one
    journal:             every entry of a Journal topic a filter names, so
                         the quest situation the line is said in is visible
    neighbours:          the previous and next entry in the same topic
    candidates:          when no English matched the entry, the English
                         lines of its topic that no entry claimed, so a
                         reviewer can pick (align.py writes them next to
                         aligned.tsv as <stem>.candidates.tsv)
    twins:               other entries with the very same English, with
                         their Spanish, so a rewrite can stay consistent
                         ("SAME" marks the ones already translated alike);
                         then the format twins, whose English has the same
                         words but differs in punctuation or case, with
                         their English too
    links:               a spoken line (Topic, Greeting, Persuasion): its
                         declared hyperlinks in links.tsv, its
                         speaker-sex sibling's rows included -- the topics
                         that must still link, the accidents that may
                         vanish, and the en rows (TOOL-0325). It is the
                         `links` object batch-extract gives the same line
    protect:             cell names as the game shows them (the masters'
                         cells through the cell-names table, TOOL-0632),
                         and for any text but a spoken line also Dialogue
                         topic ids, that occur in the Spanish text --
                         engine identifiers a rewrite has to keep verbatim
                         (see protect.py)

<type> may be left out, and both it and <id> are matched case-insensitively.
`--full` prints long text fields whole instead of the first 600 characters
(dialogue lines are never truncated). `--no-twins` skips the twins section.
`--map` names the hyperlink manifest (default: the layer's links.tsv).
ctx tells a spoken line by `linkmap.is_spoken` and builds its `links:`
rows with `linkmap.links_object`, as `batch.py extract` does. It never
imports batch.py: that would load the whole batch tool for one test.
The English-text index the twins need is cached in ctx-twins.json beside
aligned.tsv and rebuilt whenever aligned.tsv changes.

Reads the plugins directly, so it always shows what is on disk; the English
comes from aligned.tsv, which `just align` writes. A mod layer's record is
shown by tools/mods/ctx.py instead: the mod's English and our own or
core's Spanish of each string.

The speaker, topic, filters, audience, script, journal, neighbours and
candidates sections are computed by `dialogue_context` and printed from it;
`batch.py extract` bundles the same data into each DialogueInfo item's
`context` (TOOL-0327).
"""

import argparse
import hashlib
import io
import json
import os
import re
import shlex
import sys
from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, NamedTuple, Protocol, TypedDict

from tools.tree import align  # noqa: E402
from tools.tree import cell_names
from tools.tree import cell_table
from tools.tree import markers
from tools.tree import notes
from tools.tree import protect  # noqa: E402
from tools.tree import reasons
from tools.tree.aligned import parse_aligned, said_english  # noqa: E402
from tools.tree.atomic import atomic_text  # noqa: E402

from tools.layout import tree  # noqa: E402
from tools.links import linkmap  # noqa: E402
from tools.links import phrase_forms
from tools.mods.store import words
from tools.repo import ROOT  # noqa: E402

if TYPE_CHECKING:  # the builds load only when a line asks who hears it
    from tools.checks.audience import Hearing

HERE = str(ROOT)
# The twins cache; None puts it beside the aligned table (a test points it elsewhere).
TWIN_CACHE: str | None = None
TWIN_CACHE_VERSION = 4
TRUNC = 600      # long fields are cut here unless --full
SNIPPET = 120    # neighbours and twins show this much
ContextRow = tuple[str, str, str, str, str, str, str, str, str, list[str], list[str]]
# id, topic, layer, scope, sources, Spanish, English
TwinEntry = tuple[str, str, str, str, list[str], str, str]
SourceCopy = tuple[str, str | None, dict[str, Any]]
# A record asked for: its type, or None for any, and its id; case aside.
Want = tuple[str | None, str]


def rec_id(rec: dict[str, Any]) -> str:
    return str(rec.get("id") or rec.get("effect_id") or rec.get("skill_id") or "").lower()


def wanted(rec: dict[str, Any], want: Want) -> bool:
    return (rec_id(rec) == want[1].lower()
            and (want[0] is None or str(rec.get("type")).lower() == want[0].lower()))


def show_reading(wants: Sequence[Want]) -> None:
    """After a miss among several pairs: how the words were read, since an
    unquoted id with spaces reads as more pairs."""
    if len(wants) > 1:
        read = ", ".join(shlex.join(filter(None, want)) for want in wants)
        print(f"ctx: read as the pairs {read}; quote an id that has spaces", file=sys.stderr)


class Candidate(NamedTuple):
    id: str
    speaker: str
    english: str
    layer: str
    en_sources: list[str]


class EnglishLookup(Protocol):
    def __call__(self, rid: str, topic: str | None = None,
                 source: str | None = None) -> str: ...

CMP = {"Equal": "==", "NotEqual": "!=", "Greater": ">", "GreaterEqual": ">=",
       "Less": "<", "LessEqual": "<="}

# filter_type -> how to read the filter's `id` field.
NOT_KINDS = {"NotId": "speaker", "NotClass": "class", "NotRace": "race",
             "NotCell": "cell", "NotFaction": "faction"}

# A gloss for the functions whose meaning is not in the name.
GLOSS = {
    "Choice": "the player picked choice",
    "JournalType": "journal index",
    "DeadType": "kills of",
    "ItemType": "carries",
    "PcExpelled": "expelled from the speaker's faction",
    "TalkedToPc": "has talked to the player before",
    "SameFaction": "shares the player's faction",
    "SameRace": "same race as the player",
    "SameSex": "same sex as the player",
    "RankRequirement": "meets the next rank's requirements",
    # The engine returns the player's rank in the speaker's faction minus
    # the speaker's own rank (references/openmw
    # apps/openmw/mwdialogue/filter.cpp#Function_FactionRankDifference).
    "FactionRankDifference": "player rank minus speaker rank",
    "PcClothingModifier": "worth of what the player wears",
    "PcCrimeLevel": "bounty",
    "Reputation": "speaker reputation",
    "PcReputation": "player reputation",
    "PcHealthPercent": "player health %",
    "HealthPercent": "speaker health %",
    "FriendHit": "times the player hit a friend",
    "Weather": "weather",
}


# --- aligned.tsv ----------------------------------------------------------

def read_aligned(path: str | os.PathLike[str]) -> list[ContextRow]:
    """Read text, topic, layer, field scope, and source paths; undo text escapes."""
    return read_snapshot(path)[0]


def read_snapshot(path: str | os.PathLike[str]) -> tuple[list[ContextRow], str]:
    """Parse and identify the same open-file snapshot, even across replacement."""
    try:
        with open(path, 'rb') as stream:
            data = stream.read()
    except FileNotFoundError:
        sys.exit(f"ctx: {path} is missing; run `just align` first")
    rows: list[ContextRow] = []
    for row in parse_aligned(io.StringIO(data.decode('utf-8')), str(path)):
        # A line's English is what its recording says (tools/tree/said.py).
        rows.append((row["type"], row["id"], row["field"], unesc(said_english(row)),
                     unesc(row["es"]), row["match"], row["topic"],
                     row["layer"], row["scope"], row["en_sources"], row["es_sources"]))
    return rows, hashlib.sha256(data).hexdigest()


ESCAPE = re.compile(r"\\(.)", re.S)
CODES = {"n": "\n", "r": "\r", "t": "\t", "\\": "\\"}


def unesc(s):
    """Undo align.esc(): a known escape becomes its character, any other
    backslash stays. Most text has none, so it is returned as is."""
    if "\\" not in s:
        return s
    return ESCAPE.sub(lambda m: CODES.get(m.group(1), m.group(0)), s)


def twin_index(tsv: str, rows: list[ContextRow]) -> dict[str, list[TwinEntry]]:
    """`twin_key` of an English dialogue line -> the ids that share it (>= 2)."""
    stamp = [TWIN_CACHE_VERSION, hashlib.sha256(
        json.dumps(rows, ensure_ascii=False, separators=(',', ':')).encode('utf-8')).hexdigest()]
    cache = TWIN_CACHE or os.path.join(os.path.dirname(os.path.abspath(tsv)), "ctx-twins.json")
    try:
        with open(cache, encoding="utf-8") as f:
            cached = json.load(f)
        if cached.get("stamp") == stamp:
            return cached["groups"]
    except (OSError, ValueError, KeyError):
        pass
    groups: dict[str, list[TwinEntry]] = {}
    for row in rows:
        rtype, rid, field, en, es, _how, topic = row[:7]
        if rtype != "DialogueInfo" or field != "text" or not en.strip():
            continue
        groups.setdefault(twin_key(en), []).append(
            (rid, topic, row[7], row[8], row[10], es, en))
    groups = {k: v for k, v in groups.items() if len(v) > 1}
    try:
        os.makedirs(os.path.dirname(cache), exist_ok=True)
        with atomic_text(cache) as f:
            json.dump({"stamp": stamp, "groups": groups}, f)
    except OSError:
        pass
    return groups


def digest(text):
    return hashlib.md5(text.encode("utf-8")).hexdigest()


def twin_key(en: str) -> str:
    """The key twins share: the English's words in order, so lines that
    differ only in format meet, as the `twins` check groups them
    (tools/checks/twin_drift.py#FormatFrame); a line with no word, by its
    text."""
    found = words(en)
    return digest("\x1f".join(found) if found else "\x00" + en)


# --- src ------------------------------------------------------------------

class Src:
    """The protect vocabulary and the dialogue tree, fed one record at a time.

    `add` takes the records in align.py's reading order (`load_src`), so a
    caller that already walks the plugins (batch.py extract) feeds the same pass.
    `wants` are the records whose copies `hits` collects.
    """

    def __init__(self, dirs: list[str] | None = None,
                 wants: Sequence[Want] = ()) -> None:
        self.vocab = protect.Vocabulary()
        self.infos: list[dict[str, Any]] = []     # compact dicts, in file order
        self.by_id: dict[str, list[int]] = {}     # entry id -> [index into infos]
        self.by_topic: dict[str, list[int]] = {}  # topic id (lower) -> [index]
        self.hits: list[SourceCopy] = []          # (path, topic, record) for wants
        # Folded English cell name -> shown name (cell_table.shown_by_key),
        # set by the caller that knows the layer.
        self.shown_cells: dict[str, str] = {}
        self.wants = wants
        self._want_ids = {rid.lower() for _type, rid in wants}
        self._path: str | None = None
        self._topic: str | None = None
        self._ttype: str | None = None
        for p, rec in load_src(dirs or []):
            self.add(p, rec)

    def add(self, p: str, rec: dict[str, Any]) -> None:
        if p != self._path:
            self._path, self._topic, self._ttype = p, None, None
        self.vocab.add(rec)
        rtype = rec.get("type")
        if rtype == "Dialogue":
            self._topic, self._ttype = rec.get("id"), rec.get("dialogue_type")
        elif rtype == "DialogueInfo" and not align.deleted(rec):
            rid = str(rec.get("id") or "")
            i = len(self.infos)
            self.infos.append({
                "id": rid, "path": p, "topic": self._topic,
                "topic_type": self._ttype,
                "speaker": rec.get("speaker_id") or "",
                "text": rec.get("text") or "",
                "script_text": rec.get("script_text") or "",
                "index": (rec.get("data") or {}).get("disposition"),
            })
            self.by_id.setdefault(rid.lower(), []).append(i)
            if self._topic:
                self.by_topic.setdefault(self._topic.lower(), []).append(i)
        if (self._want_ids and rec_id(rec) in self._want_ids
                and any(wanted(rec, want) for want in self.wants)):
            self.hits.append((p, self._topic, rec))

    def neighbours(self, i: int) -> list[dict[str, Any] | None]:
        """(previous, next) entry in the same topic, or None."""
        out: list[dict[str, Any] | None] = []
        for step in (-1, 1):
            j = i + step
            if 0 <= j < len(self.infos) \
                    and self.infos[j]["path"] == self.infos[i]["path"] \
                    and self.infos[j]["topic"] == self.infos[i]["topic"]:
                out.append(self.infos[j])
            else:
                out.append(None)
        return out


    def pair_of(self, rid: str, topic: str | None,
                field: str = "text") -> dict[str, str] | None:
        """The other half of a line split by player sex (DEC-0388), or
        None: {"half": "male" or "female" (this line's), "other_id",
        "other_es"}. "other_es" is the other half's `field`: its result
        script for a script item, whose Choice labels are what the writer
        matches. A writer edits both halves together, or the `player-sex`
        gate fails (tools/checks/player_sex.py)."""
        key = "script_text" if field.split(":")[0] == "script_text" else "text"
        for i in self.by_id.get(rid.lower(), []):
            if topic and str(self.infos[i]["topic"] or "").lower() != topic.lower():
                continue
            before, after = self.neighbours(i)
            if after is not None and after["id"] == align.twin_id(rid):
                return {"half": "male", "other_id": after["id"], "other_es": after[key]}
            if before is not None and align.twin_id(before["id"]) == rid:
                return {"half": "female", "other_id": before["id"], "other_es": before[key]}
        return None


class Links:
    """A spoken line's links.tsv rows, as batch-extract shows them.

    The manifest and the Spanish lines are read on the first spoken line,
    so a record that is not one costs nothing.
    """

    def __init__(self, map_path: str, src_dirs: list[str], aligned: str) -> None:
        self.map_path = map_path
        self.src_dirs = src_dirs
        self.aligned = aligned
        self._spoken: linkmap.Spoken | None = None
        self._manifest: linkmap.Manifest | None = None

    def of(self, rid: str, topic: str) -> dict[str, list[object]] | None:
        """The line's `links` object; None when the manifest is missing."""
        if not os.path.exists(self.map_path):
            return None
        if self._spoken is None or self._manifest is None:
            self._spoken = linkmap.Spoken(self.src_dirs, self.aligned)
            self._manifest = linkmap.Manifest(linkmap.read_map(self.map_path))
        return linkmap.links_object(self._spoken.rows(self._manifest, rid, topic))


def show_links(links: Links, rid: str, topic: str) -> None:
    found = links.of(rid, topic)
    if found is None:
        print(f"links: {short(links.map_path)} is missing")
        return
    if not any(found.values()):
        print("links: none declared")
        return
    print("links:")
    for name in found["link"]:
        print(f"  link     {name}")
    for name, word in found["accident"]:
        print(f"  accident {name} {word!r}")
    for name, kind, note in found["en"]:
        print(f"  {kind} {name}" + (f" -- {note}" if note else ""))


def load_src(dirs):
    """(path, record) over the plugin directories, in the order align.py reads them."""
    for d in dirs:
        for entry in sorted(os.listdir(d)):
            p = os.path.join(d, entry)
            if os.path.isdir(p):
                for topic in sorted(os.listdir(p)):
                    if topic.endswith(".json"):
                        yield from read_json(os.path.join(p, topic))
            elif entry.endswith(".json"):
                yield from read_json(p)


def short(path):
    """The path as written in the repo, when it is inside it."""
    rel = os.path.relpath(path, HERE)
    return path if rel.startswith("..") else rel


def read_json(path):
    with open(path, encoding="utf-8") as f:
        for rec in json.load(f):
            yield path, rec


# --- filters --------------------------------------------------------------

def filter_line(flt):
    """One readable line for a filter, or its raw fields when unfamiliar."""
    if not isinstance(flt, dict):
        return json.dumps(flt, ensure_ascii=False)
    kind = flt.get("filter_type")
    func = flt.get("function") or ""
    op = CMP.get(flt.get("comparison"), str(flt.get("comparison")))
    name = flt.get("id") or ""
    value = flt.get("value")
    val = value.get("data") if isinstance(value, dict) else value

    if kind in NOT_KINDS and name:
        return f"speaker's {NOT_KINDS[kind]} is not {name!r}"
    if kind == "Journal":
        return f"journal {name!r} {op} {val}"
    if kind == "Dead":
        return f"kills of {name!r} {op} {val}"
    if kind == "Item":
        return f"the player carries {name!r} {op} {val}"
    if kind == "Global":
        return f"global {name!r} {op} {val}"
    if kind in ("Local", "NotLocal"):
        return f"local variable {name!r} {op} {val}"
    if kind == "Function":
        gloss = GLOSS.get(func)
        if gloss:
            return f"{gloss} {op} {val}"
        return f"{func} {op} {val}"
    return json.dumps(flt, ensure_ascii=False, sort_keys=True)


# --- printing -------------------------------------------------------------

def snippet(text, n=SNIPPET):
    flat = " ".join((text or "").split())
    return flat if len(flat) <= n else flat[:n] + "..."


def body(text, full, dialogue):
    if full or dialogue or len(text) <= TRUNC:
        return text
    return text[:TRUNC] + f"... [{len(text)} chars, --full for all]"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        description=__doc__.split("\n\n")[0],
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="\n".join(__doc__.split("\n")[3:]))
    p.add_argument("what", nargs="+", metavar="[TYPE] ID",
                   help="a record, or several as TYPE ID pairs")
    p.add_argument("--layer", help="the layer (default: the root layer)")
    p.add_argument("--aligned", help="the aligned table (default: the layer's)")
    p.add_argument("--full", action="store_true",
                   help="print long text fields whole")
    p.add_argument("--no-twins", dest="twins", action="store_false",
                   help="skip the twins section")
    p.add_argument("--src", nargs="+", help="plugin directories (default: the layer's "
                   "ancestry's)")
    p.add_argument("--map", help="the hyperlink manifest (default: the layer's)")
    p.add_argument("--english", action="append", metavar="JSON",
                   help="an English master dump, for the cell names protect keeps; "
                        "repeatable, in load order (default: the layer's masters)")
    args = p.parse_args(argv)
    layout = tree()
    layer = layout.layer(args.layer).id
    args.aligned = args.aligned or str(layout.aligned(layer))
    args.map = args.map or linkmap.default_map(layer)
    args.layer = layer

    wants: list[Want]
    if len(args.what) == 1:
        wants = [(None, args.what[0])]
    elif len(args.what) % 2 == 0:
        wants = list(zip(args.what[::2], args.what[1::2]))
    else:
        p.error("give an id, optionally preceded by a record type, or several type id pairs; "
                "quote an id that has spaces")
    if layout.layer(layer).mod is not None:
        # A mod layer's records are the mod's, its strings ours or core's.
        from tools.mods import ctx as mod_ctx
        status = mod_ctx.show(layer, wants, args.full)
        if status:
            show_reading(wants)
        return status
    dirs = args.src or [str(d) for item in layout.ancestry(layer)
                         for d in layout.plugin_dirs(item.id)]
    if not dirs:
        sys.exit("ctx: the layer declares no plugin directory")

    rows, args.aligned_sha256 = read_snapshot(args.aligned)
    args.en_of = english_lookup(rows)
    args.links = Links(args.map, dirs, args.aligned)
    # Every errata, pfp-leads and keep row of the tree, read once for all hits.
    args.reasons = reasons.Reasons(layout)
    args.twin_groups = None
    src = Src(dirs, wants)
    missing = [want for want in wants if not any(wanted(rec, want) for _p, _t, rec in src.hits)]
    for want in missing:
        print(f"ctx: no record matching {' '.join(filter(None, want))} in the plugins",
              file=sys.stderr)
    if missing:
        show_reading(wants)
    if not src.hits:
        return 1
    src.vocab.add_cells(cell_names.shown(layer, args.english))
    src.shown_cells = cell_table.shown_by_key(layer)

    # Who hears each line in every shipped build, read once for them all.
    lines = {(str(t or "").lower(), str(r.get("id") or "").lower())
             for _p, t, r in src.hits if r.get("type") == "DialogueInfo" and t}
    from tools.checks.audience import Hearing
    args.hearing = Hearing(layer, lines) if lines else None
    for want in wants:
        # A DialogueInfo id is unique only inside its topic: Bethesda reused a
        # few INFO ids, so an id can name two records and both are reported.
        by_key: dict[tuple[str, str | None], list[SourceCopy]] = {}
        for path, topic, rec in src.hits:
            if not wanted(rec, want):
                continue
            rtype = str(rec.get("type"))
            group = topic if rtype == "DialogueInfo" else None
            by_key.setdefault((rtype, group), []).append((path, topic, rec))
        for (rtype, topic), copies in by_key.items():
            # Each file can have its own English counterpart and field scopes.
            for copy in copies:
                report(rtype, topic, [copy], rows, src, args)
    return 1 if missing else 0


def report(rtype: str, topic: str | None, copies: list[SourceCopy],
           rows: list[ContextRow], src: Src, args: argparse.Namespace) -> None:
    rec = copies[0][2]
    rid = str(rec.get("id") or rec.get("effect_id") or rec.get("skill_id"))
    print(f"== {rtype}:{rid}" + (f"  topic: {topic}" if topic else ""))
    for path, _topic, _rec in copies:
        print(f"file: {short(path)}")

    aligned: dict[str, list[ContextRow]] = {}
    for row in rows:
        if (row[0] != rtype or row[1].lower() != rid.lower()
                or (topic and row[6] and row[6].lower() != topic.lower())
                or (row[10] and not any(os.path.realpath(p) ==
                    os.path.realpath(copies[0][0]) for p in row[10]))):
            continue
        aligned.setdefault(row[2], []).append(row)
    dialogue = rtype == "DialogueInfo"
    es_parts = []
    for field, text in align.texts(rec):
        matches = aligned.get(field, [])
        print(f"{field}:")
        for row in matches:
            print(f"  layer: {row[7]}  scope: {row[8]}")
            if row[9]:
                print("  en sources: " + ", ".join(row[9]))
            if row[5] not in ("", "id"):
                print(f"  [English matched by {row[5]}]")
            print(f"  en: {body(row[3], args.full, dialogue)}")
        if not matches:
            print("  en: (no English in aligned.tsv for this field)")
        print(f"  es: {body(text, args.full, dialogue)}")
        es_parts.append(text)
        # Only the copy read first is shown above; say so when they differ.
        others = {p: t for p, _tp, r in copies
                  for f2, t in align.texts(r) if f2 == field}
        if len(set(others.values())) > 1:
            print("  copies:")
            for path, text2 in others.items():
                print(f"    {short(path)}: {text2}")

    shown = notes.notes_shown([(rec, copies[0][0], topic)], args.aligned)[0]
    if shown is not None:
        owner, note = shown
        print("note:" if owner.lower() == rid.lower() else f"note (of {owner}, whose copy this is):")
        print(f"  {note}")
    show_terms(aligned, args.layer)
    show_reasons(args.reasons, rtype, rid, topic, src, shown[1] if shown else None, args.full)

    if dialogue:
        matches = aligned.get("text", [])
        for english in dict.fromkeys(row[3] for row in matches) or [""]:
            dialogue_sections(rec, rid, topic, english,
                              rows, src, args, copies[0][0])

    if dialogue:
        pair = src.pair_of(rid, topic)
        if pair is not None:
            print(f"player-sex pair: this is the {pair['half']} half; the other is "
                  f"{pair['other_id']}")
            print(f"  es: {body(pair['other_es'], args.full, dialogue)}")
        text = str(rec.get("text") or "")
        if markers.has_marker(text):
            print("explicit links:")
            for shown in explicit_links(text, phrase_forms.forms_for_dirs(args.links.src_dirs),
                                        src.vocab.topics):
                print(f"  {shown}")
    spoken = linkmap.is_spoken(rtype, (rec.get("data") or {}).get("dialogue_type"))
    if spoken:
        show_links(args.links, rid, topic or "")
    found = src.vocab.guarded("\n".join(es_parts), spoken)
    if found:
        print("protect:")
        for name, kind in found:
            print(f"  {kind:5s} {name}")
    print()


def explicit_links(text: str, forms: dict[str, str], topics: dict[str, str]) -> list[str]:
    """One line per marker of `text`: its form and the topic it opens. A
    form with no phrase-forms row opens the topic its fold names, as every
    layer's marker may (tools/links/phrase_forms.py#check); one that opens
    no live topic (`topics`, by engine_fold) is said to."""
    out: list[str] = []
    for _beg, _end, form in markers.explicit(text):
        standard = markers.standard_form(form, forms)
        opens = protect.engine_fold(standard) in topics
        out.append(f"@{form}# -> {standard}"
                   + ("" if opens else "  (opens no live topic: no phrase-forms row)"))
    return out


def male_of(src: Src, rtype: str, rid: str, topic: str | None) -> str | None:
    """The male line of a female twin, whose errata rows and lead cover it."""
    if rtype != "DialogueInfo":
        return None
    pair = src.pair_of(rid, topic)
    return pair["other_id"] if pair is not None and pair["half"] == "female" else None


def show_reasons(found_in: reasons.Reasons, rtype: str, rid: str, topic: str | None,
                 src: Src, note: str | None, full: bool) -> None:
    """The errata, pfp-lead, keep and cites sections (tools/tree/reasons.py)."""
    found = found_in.of(rtype, rid, topic, male_of(src, rtype, rid, topic))
    cites = found_in.cites(([note] if note else []) + found.texts())
    for line in reasons.lines(found, cites, full):
        print(line)


def term_reasons(aligned: dict[str, list[ContextRow]], layer: str) -> list[dict[str, Any]]:
    """The reasons of every term the record's English matches, each term
    once (tools/terms/glossary.py#term_reasons)."""
    from tools.terms import glossary  # the term store loads only for a record with English
    found: dict[str, dict[str, Any]] = {}
    for field, rows in aligned.items():
        for row in rows:
            for term in glossary.term_reasons(row[3], field, row[8] or layer):
                found.setdefault(term["id"], term)
    return list(found.values())


def show_terms(aligned: dict[str, list[ContextRow]], layer: str) -> None:
    found = term_reasons(aligned, layer)
    if not found:
        return
    print("terms:")
    for term in found:
        print(f"  {term['id']} -> {term['preferred']}: {term['rationale']}")
        for item in term["rejected"]:
            print(f"    rejected {item['form']}: {item['reason']}")


class Neighbour(TypedDict):
    id: str
    speaker: str
    en: str          # snippets, as ctx prints them
    es: str


class JournalEntry(TypedDict, total=False):
    index: int | None    # None when the entry has no index
    file: str            # only where two copies of an index disagree
    en: str
    es: str


class Journal(TypedDict):
    name: str
    in_src: bool
    entries: list[JournalEntry]


class CandidateLine(TypedDict):
    id: str
    speaker: str
    layer: str
    en_sources: list[str]
    en: str          # a snippet


class Candidates(TypedDict):
    count: int                  # how many lines the topic leaves unclaimed
    lines: list[CandidateLine]  # the first CANDIDATES_SHOWN of them
    file: str                   # the sidecar holding them all


class DialogueContext(TypedDict, total=False):
    """What ctx shows about a DialogueInfo beyond its text and twins.

    `report` prints it; batch.py extract bundles it into an item's
    `context`. Keys with nothing to say are left out, except `speaker`.
    """
    speaker: str
    topic: str
    filters: list[str]
    audience: str      # tools/checks/audience.py#heard_line
    script: str
    journals: list[Journal]
    neighbours: dict[str, Neighbour]   # "prev" and "next"
    candidates: Candidates


CANDIDATES_SHOWN = 12


def speaker_line(rec: dict[str, Any], shown: dict[str, str] | None = None) -> str:
    """The speaker id and every speaker condition the entry sets. A cell
    carries its master's English name (DEC-0634); `shown`
    (`tools/tree/cell_table.py#shown_by_key`) adds the name the player
    sees, which a line that names the place must use."""
    bits = [f"{k}={rec[s]!r}" for k, s in
            (("race", "speaker_race"), ("class", "speaker_class"),
             ("faction", "speaker_faction"), ("cell", "speaker_cell"),
             ("pc_faction", "player_faction")) if rec.get(s)]
    cell = str(rec.get("speaker_cell") or "")
    spanish = (shown or {}).get(cell.lower())
    if spanish and spanish != cell:
        at = bits.index(f"cell={cell!r}")
        bits[at] += f" (shown {spanish!r})"
    data = rec.get("data") or {}
    if data.get("speaker_sex") not in (None, "Any"):
        bits.append(f"sex={data['speaker_sex']}")
    for k, s in (("rank", "speaker_rank"), ("pc_rank", "player_rank")):
        if data.get(s, -1) not in (None, -1):
            bits.append(f"{k}={data[s]}")
    # A journal entry keeps its index where a spoken line keeps a disposition.
    if data.get("disposition"):
        bits.append(f"index={data['disposition']}"
                    if data.get("dialogue_type") == "Journal"
                    else f"disposition>={data['disposition']}")
    return (rec.get("speaker_id") or "(anyone)") + ("  " + " ".join(bits) if bits else "")


def entry_index(src: Src, rid: str, topic: str | None,
                source: str | None = None) -> int | None:
    """The entry's place in `src.infos`, or None when src does not hold it.

    The entry can sit in several plugins; the copy with the most neighbours
    is the plugin that carries the whole topic, and it is the one shown.
    """
    here = [i for i in src.by_id.get(rid.lower(), [])
            if (not topic or src.infos[i]["topic"] == topic)
            and (not source or src.infos[i]["path"] == source)]
    here.sort(key=lambda i: -sum(1 for n in src.neighbours(i) if n))
    return here[0] if here else None


def dialogue_context(rec: dict[str, Any], rid: str, topic: str | None, en_text: str,
                     src: Src, en_of: EnglishLookup, tsv: str,
                     tsv_sha256: str | None = None,
                     source: str | None = None,
                     hearing: "Hearing | None" = None) -> DialogueContext:
    """Speaker, topic, filters, audience (with `hearing`), script,
    journals, neighbours and candidates."""
    out: DialogueContext = {"speaker": speaker_line(rec, src.shown_cells)}
    at = entry_index(src, rid, topic, source)
    info = src.infos[at] if at is not None else None
    if info and info["topic"]:
        out["topic"] = f"{info['topic']} ({info['topic_type']})"

    filters = rec.get("filters") or []
    if filters:
        out["filters"] = [filter_line(flt) for flt in filters]
    heard = hearing.line(topic or "", rid) if hearing is not None and topic else None
    if heard:
        out["audience"] = heard
    if (rec.get("script_text") or "").strip():
        out["script"] = " ; ".join(rec["script_text"].split("\n"))

    journals = [journal_of(flt.get("id") or "", src, en_of) for flt in filters
                if isinstance(flt, dict) and flt.get("filter_type") == "Journal"]
    if journals:
        out["journals"] = journals

    if at is not None:
        near: dict[str, Neighbour] = {}
        for label, other in zip(("prev", "next"), src.neighbours(at)):
            if other:
                near[label] = {
                    "id": other["id"], "speaker": other["speaker"] or "anyone",
                    "en": snippet(en_of(other["id"], other["topic"], other["path"])),
                    "es": snippet(other["text"])}
        if near:
            out["neighbours"] = near

    if info and not en_text.strip():
        found = candidates_of(info, tsv, tsv_sha256)
        if found:
            out["candidates"] = {
                "count": len(found),
                "lines": [{"id": c.id, "speaker": c.speaker or "anyone",
                           "layer": c.layer, "en_sources": c.en_sources,
                           "en": snippet(c.english, 240)}
                          for c in found[:CANDIDATES_SHOWN]],
                "file": short(align.candidates_path(tsv))}
    return out


def dialogue_sections(rec: dict[str, Any], rid: str, topic: str | None, en_text: str,
                      rows: list[ContextRow], src: Src, args: argparse.Namespace,
                      source: str | None = None) -> None:
    found = dialogue_context(rec, rid, topic, en_text, src, args.en_of,
                             args.aligned, args.aligned_sha256, source,
                             getattr(args, "hearing", None))
    show_dialogue(found)
    if args.twins:
        at = entry_index(src, rid, topic, source)
        mine = src.infos[at]["text"] if at is not None else ""
        if args.twin_groups is None and en_text.strip():
            args.twin_groups = twin_index(args.aligned, rows)  # one read for every record
        show_twins(rid, en_text, mine, args.twin_groups or {}, topic, source)


def show_dialogue(found: DialogueContext) -> None:
    print("speaker: " + found["speaker"])
    if "topic" in found:
        print(f"topic: {found['topic']}")
    if "filters" in found:
        print("filters:")
        for line in found["filters"]:
            print(f"  {line}")
    if "audience" in found:
        print("audience: " + found["audience"])
    if "script" in found:
        print("script: " + found["script"])
    for one in found.get("journals", []):
        show_journal(one)
    near = found.get("neighbours", {})
    if near:
        print("neighbours:")
        for label in ("prev", "next"):
            other = near.get(label)
            if not other:
                continue
            print(f"  {label} {other['id']} ({other['speaker']})")
            print(f"    en: {other['en']}")
            print(f"    es: {other['es']}")
    if "candidates" in found:
        show_candidates(found["candidates"])


def read_candidates(tsv: str, expected_sha256: str | None = None) -> dict[str, list[Candidate]]:
    """Index candidates by Spanish topic without dropping layer or source paths."""
    path = align.candidates_path(tsv)
    out: dict[str, list[Candidate]] = {}
    if not os.path.exists(path):
        return out
    with open(path, encoding="utf-8") as f:
        header = next(f, '').rstrip('\n').split('\t')
        bound = 'aligned_sha256' in header
        if bound and expected_sha256 is None:
            with open(tsv, 'rb') as table:
                expected_sha256 = hashlib.sha256(table.read()).hexdigest()
        if not bound:
            print('ctx: legacy candidates are unbound; rerun alignment to bind them.', file=sys.stderr)
        for line in f:
            row = line.rstrip("\n").split("\t")
            if bound and (len(row) != len(header) or
                          row[header.index('aligned_sha256')] != expected_sha256):
                print('ctx: candidates omitted: alignment snapshot mismatch; rerun alignment.',
                      file=sys.stderr)
                return {}
            if len(row) < 4:
                continue
            layer = row[4] if len(row) > 4 else "core"
            sources = json.loads(row[5]) if len(row) > 5 else []
            if not layer or not isinstance(sources, list) or any(
                    not isinstance(source, str) for source in sources):
                raise ValueError(f"ctx: invalid candidate provenance in {path}")
            out.setdefault(row[0].lower(), []).append(
                Candidate(row[1], row[2], unesc(row[3]), layer, sources))
    return out


def english_lookup(rows: list[ContextRow]) -> EnglishLookup:
    """Look up text by entry id, optional topic, and optional exact source.

    A DialogueInfo id is unique only inside its topic (align.py gives a
    reused id one row per topic), so the topic picks the right row where
    there is more than one.
    """
    by_id: dict[str, list[ContextRow]] = {}
    for row in rows:
        if row[0] == "DialogueInfo" and row[2] == "text":
            by_id.setdefault(row[1].lower(), []).append(row)

    def look(rid: str, topic: str | None = None, source: str | None = None) -> str:
        matches = by_id.get(str(rid).lower(), [])
        if topic:
            matches = [r for r in matches if not r[6] or r[6].lower() == topic.lower()]
        if source:
            matches = [r for r in matches if not r[10] or any(
                os.path.realpath(p) == os.path.realpath(source) for p in r[10])]
        values = list(dict.fromkeys(r[3] for r in matches))
        if len(values) > 1:
            return "[ambiguous English copies] " + " | ".join(values)
        return values[0] if values else ""
    return look


def candidates_of(info: dict[str, Any], tsv: str,
                  expected_sha256: str | None = None) -> list[Candidate]:
    """When no English matched, the English lines a reviewer can pick from.

    align.py cannot always pair a regenerated id with its English (see the
    fallback there). It writes the English entries of the same topic that no
    Spanish entry claimed to a sidecar next to aligned.tsv; those, narrowed
    to the same speaker where that narrows anything, are the candidates.
    """
    topic = (info["topic"] or "").lower()
    rows = read_candidates(tsv, expected_sha256).get(topic, [])
    mine = [r for r in rows if r[1].lower() == info["speaker"].lower()]
    return mine or rows


def candidates(info: dict[str, Any], tsv: str, expected_sha256: str | None = None) -> None:
    """Print the candidates section for an entry with no English."""
    found = candidates_of(info, tsv, expected_sha256)
    if not found:
        return
    show_candidates({
        "count": len(found),
        "lines": [{"id": c.id, "speaker": c.speaker or "anyone",
                   "layer": c.layer, "en_sources": c.en_sources,
                   "en": snippet(c.english, 240)}
                  for c in found[:CANDIDATES_SHOWN]],
        "file": short(align.candidates_path(tsv))})


def show_candidates(found: Candidates) -> None:
    print(f"candidates: {found['count']} English lines of this topic that no "
          "Spanish entry claimed")
    for line in found["lines"]:
        print(f"  {line['id']} ({line['speaker']})"
              f" layer: {line['layer']}")
        if line["en_sources"]:
            print("    en sources: " + ", ".join(line["en_sources"]))
        print(f"    en: {line['en']}")
    if found["count"] > len(found["lines"]):
        print(f"  ... and {found['count'] - len(found['lines'])} more in "
              f"{found['file']}")


def journal_of(name: str, src: Src, en_of: EnglishLookup) -> Journal:
    """The whole of one journal topic, so the quest situation is visible."""
    entries = src.by_topic.get(name.lower(), [])
    # A journal can live in more than one plugin. Merge the copies by index,
    # and name the file only where two copies of an index disagree.
    by_index: dict[int, dict[tuple[str, str], list[str]]] = {}
    for i in entries:
        e = src.infos[i]
        idx = e["index"] if e["index"] is not None else -1
        variants = by_index.setdefault(idx, {})
        variants.setdefault((en_of(e["id"], e["topic"], e["path"]), e["text"]),
                            []).append(e["path"])
    out: list[JournalEntry] = []
    for idx in sorted(by_index):
        for (en, es), paths in by_index[idx].items():
            entry: JournalEntry = {"index": idx if idx >= 0 else None}
            if len(by_index[idx]) > 1:
                entry["file"] = short(paths[0])
            entry["en"] = en
            entry["es"] = es
            out.append(entry)
    return {"name": name, "in_src": bool(entries), "entries": out}


def journal(name: str, src: Src, en_of: EnglishLookup) -> None:
    show_journal(journal_of(name, src, en_of))


def show_journal(found: Journal) -> None:
    print(f"journal: {found['name']}" + ("" if found["in_src"] else "  (not in src)"))
    for entry in found["entries"]:
        idx = entry["index"]
        print(f"  {idx if idx is not None else '?'}"
              + (f"  ({entry['file']})" if "file" in entry else ""))
        print(f"    en: {entry['en']}")
        print(f"    es: {entry['es']}")


def show_twins(rid: str, en: str, mine: str, groups: dict[str, list[TwinEntry]],
               topic: str | None = None, source: str | None = None) -> None:
    if not en or not en.strip():
        return
    ids = [entry for entry in groups.get(twin_key(en), [])
           if not (entry[0].lower() == rid.lower() and entry[1] == (topic or "")
                   and (not source or not entry[4] or any(os.path.realpath(p) ==
                        os.path.realpath(source) for p in entry[4])))]
    exact = [entry for entry in ids if entry[6] == en]
    formats = [entry for entry in ids if entry[6] != en]
    if exact:
        print(f"twins: {len(exact)} other entries with the same English")
        show_twin_entries(exact, mine, False)
    if formats:
        print(f"format twins: {len(formats)} other entries whose English differs only "
              f"in format")
        show_twin_entries(formats, mine, True)


def show_twin_entries(entries: list[TwinEntry], mine: str, english: bool) -> None:
    """Each twin with its Spanish when it differs ("SAME" when not), and
    with `english` its English too."""
    for other, other_topic, layer, scope, sources, text, en in entries:
        same = "  SAME" if text == mine else ""
        print(f"  {other} topic: {other_topic} layer: {layer} scope: {scope}{same}")
        if sources:
            print("    sources: " + ", ".join(sources))
        if english:
            print(f"    en: {snippet(en, 240)}")
        if not same:
            print(f"    es: {snippet(text, 240)}")


if __name__ == "__main__":
    sys.exit(main())
