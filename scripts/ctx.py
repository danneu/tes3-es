#!/usr/bin/env python3
"""Everything needed to judge one record's translation, in one place.

Usage:
    ctx.py <aligned.tsv> [<type>] <id> [--full] [--no-twins] [--src <dir>...]

Prints plain text, one labelled section per kind of context. Sections that
have nothing to say are left out.

    == <Type>:<id>       the record, and every plugin file that holds it.
                         A DialogueInfo id is unique only inside its topic
                         (Bethesda reused a few INFO ids), so a reused id
                         gets one section per topic, headed by it
    en:/es:              each text field, English and current Spanish
    copies:              per-file text, only when the plugin copies disagree
    speaker:             DialogueInfo: speaker id, race, class, faction,
                         cell, sex and rank, as far as they are set
    topic:               the Dialogue record the entry lives under, and its
                         dialogue_type
    filters:             one readable line per filter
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
                         ("SAME" marks the ones already translated alike)
    links:               a spoken line (Topic, Greeting, Persuasion): its
                         declared hyperlinks in linkmap/links.tsv, its
                         speaker-sex sibling's rows included -- the topics
                         that must still link, the accidents that may
                         vanish, and the en rows (TOOLING 325). It is the
                         `links` object batch-extract gives the same line
    protect:             Cell names, and for any text but a spoken line
                         also Dialogue topic ids, that occur in the Spanish
                         text -- engine identifiers a rewrite has to keep
                         verbatim (see protect.py)

<type> may be left out, and both it and <id> are matched case-insensitively.
`--full` prints long text fields whole instead of the first 600 characters
(dialogue lines are never truncated). `--no-twins` skips the twins section.
`--map` names the hyperlink manifest (default linkmap/links.tsv).
The English-text index the twins need is cached in tmp/ctx-twins.json and
rebuilt whenever aligned.tsv changes.

Reads src/ directly, so it always shows what is on disk; the English comes
from aligned.tsv, which `just align` writes.
"""

import argparse
import glob
import hashlib
import io
import json
import os
import sys
from typing import Any, NamedTuple, Protocol

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import align  # noqa: E402
import protect  # noqa: E402
from aligned import parse_aligned  # noqa: E402
from atomic import atomic_text  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "linkmap"))
import linkmap  # noqa: E402

DEF_SRC = os.path.join(HERE, "src", "*", "")
DEF_MAP = os.path.join(HERE, "linkmap", "links.tsv")
TWIN_CACHE = os.path.join(HERE, "tmp", "ctx-twins.json")
TWIN_CACHE_VERSION = 3
TRUNC = 600      # long fields are cut here unless --full
SNIPPET = 120    # neighbours and twins show this much
ContextRow = tuple[str, str, str, str, str, str, str, str, str, list[str], list[str]]
TwinEntry = tuple[str, str, str, str, list[str], str]
SourceCopy = tuple[str, str | None, dict[str, Any]]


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
    "FactionRankDifference": "speaker rank minus player rank",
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
        rows.append((row["type"], row["id"], row["field"], unesc(row["en"]),
                     unesc(row["es"]), row["match"], row["topic"],
                     row["layer"], row["scope"], row["en_sources"], row["es_sources"]))
    return rows, hashlib.sha256(data).hexdigest()


def unesc(s):
    """Undo align.esc()."""
    out, i = [], 0
    codes = {"n": "\n", "r": "\r", "t": "\t", "\\": "\\"}
    while i < len(s):
        if s[i] == "\\" and i + 1 < len(s) and s[i + 1] in codes:
            out.append(codes[s[i + 1]])
            i += 2
        else:
            out.append(s[i])
            i += 1
    return "".join(out)


def twin_index(tsv: str, rows: list[ContextRow]) -> dict[str, list[TwinEntry]]:
    """md5 of an English dialogue line -> the ids that share it (>= 2)."""
    stamp = [TWIN_CACHE_VERSION, hashlib.sha256(
        json.dumps(rows, ensure_ascii=False, separators=(',', ':')).encode('utf-8')).hexdigest()]
    try:
        with open(TWIN_CACHE, encoding="utf-8") as f:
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
        groups.setdefault(digest(en), []).append(
            (rid, topic, row[7], row[8], row[10], es))
    groups = {k: v for k, v in groups.items() if len(v) > 1}
    try:
        os.makedirs(os.path.dirname(TWIN_CACHE), exist_ok=True)
        with atomic_text(TWIN_CACHE) as f:
            json.dump({"stamp": stamp, "groups": groups}, f)
    except OSError:
        pass
    return groups


def digest(text):
    return hashlib.md5(text.encode("utf-8")).hexdigest()


# --- src ------------------------------------------------------------------

class Src:
    """One pass over src/: the protect vocabulary and the dialogue tree."""

    def __init__(self, dirs, want):
        self.vocab = protect.Vocabulary()
        self.infos = []                  # compact dicts, in file order
        self.by_id = {}                  # entry id -> [index into infos]
        self.by_topic = {}               # topic id (lower) -> [index]
        self.hits = []                   # (path, topic, record) for the key
        want_type, want_id = want
        path = topic = ttype = None
        for p, rec in load_src(dirs):
            if p != path:
                path, topic, ttype = p, None, None
            self.vocab.add(rec)
            rtype = rec.get("type")
            if rtype == "Dialogue":
                topic, ttype = rec.get("id"), rec.get("dialogue_type")
            elif rtype == "DialogueInfo" and not align.deleted(rec):
                rid = str(rec.get("id") or "")
                i = len(self.infos)
                self.infos.append({
                    "id": rid, "path": p, "topic": topic, "topic_type": ttype,
                    "speaker": rec.get("speaker_id") or "",
                    "text": rec.get("text") or "",
                    "index": (rec.get("data") or {}).get("disposition"),
                })
                self.by_id.setdefault(rid.lower(), []).append(i)
                if topic:
                    self.by_topic.setdefault(topic.lower(), []).append(i)
            rid = str(rec.get("id") or rec.get("effect_id")
                      or rec.get("skill_id") or "")
            if rid.lower() == want_id and (want_type is None
                                           or str(rtype).lower() == want_type):
                self.hits.append((p, topic, rec))

    def neighbours(self, i):
        """(previous, next) entry in the same topic, or None."""
        out = []
        for step in (-1, 1):
            j = i + step
            if 0 <= j < len(self.infos) \
                    and self.infos[j]["path"] == self.infos[i]["path"] \
                    and self.infos[j]["topic"] == self.infos[i]["topic"]:
                out.append(self.infos[j])
            else:
                out.append(None)
        return out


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
    """(path, record) over src/, in the order align.py reads them."""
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
    p.add_argument("aligned")
    p.add_argument("what", nargs="+", metavar="[TYPE] ID")
    p.add_argument("--full", action="store_true",
                   help="print long text fields whole")
    p.add_argument("--no-twins", dest="twins", action="store_false",
                   help="skip the twins section")
    p.add_argument("--src", nargs="+", help="plugin directories (default src/*/)")
    p.add_argument("--map", default=DEF_MAP,
                   help="the hyperlink manifest (default linkmap/links.tsv)")
    args = p.parse_args(argv)

    if len(args.what) == 1:
        want_type, want_id = None, args.what[0]
    elif len(args.what) == 2:
        want_type, want_id = args.what[0].lower(), args.what[1]
    else:
        p.error("give an id, optionally preceded by a record type")
    dirs = args.src or sorted(glob.glob(DEF_SRC))
    if not dirs:
        sys.exit("ctx: no plugin directories under src/")

    rows, args.aligned_sha256 = read_snapshot(args.aligned)
    args.links = Links(args.map, dirs, args.aligned)
    src = Src(dirs, (want_type, want_id.lower()))
    if not src.hits:
        sys.exit(f"ctx: no record matching {' '.join(args.what)} in src/")

    # A DialogueInfo id is unique only inside its topic: Bethesda reused a
    # few INFO ids, so an id can name two records and both are reported.
    by_key: dict[tuple[str, str | None], list[SourceCopy]] = {}
    for path, topic, rec in src.hits:
        rtype = str(rec.get("type"))
        group = topic if rtype == "DialogueInfo" else None
        by_key.setdefault((rtype, group), []).append((path, topic, rec))
    for (rtype, topic), copies in by_key.items():
        # Each file can have its own English counterpart and field scopes.
        for copy in copies:
            report(rtype, topic, [copy], rows, src, args)
    return 0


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

    if dialogue:
        matches = aligned.get("text", [])
        for english in dict.fromkeys(row[3] for row in matches) or [""]:
            dialogue_sections(rec, rid, topic, english,
                              rows, src, args, copies[0][0])

    spoken = linkmap.is_spoken(rtype, (rec.get("data") or {}).get("dialogue_type"))
    if spoken:
        show_links(args.links, rid, topic or "")
    found = src.vocab.guarded("\n".join(es_parts), spoken)
    if found:
        print("protect:")
        for name, kind in found:
            print(f"  {kind:5s} {name}")
    print()


def dialogue_sections(rec: dict[str, Any], rid: str, topic: str | None, en_text: str,
                      rows: list[ContextRow], src: Src, args: argparse.Namespace,
                      source: str | None = None) -> None:
    bits = [f"{k}={rec[s]!r}" for k, s in
            (("race", "speaker_race"), ("class", "speaker_class"),
             ("faction", "speaker_faction"), ("cell", "speaker_cell"),
             ("pc_faction", "player_faction")) if rec.get(s)]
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
    print("speaker: " + (rec.get("speaker_id") or "(anyone)")
          + ("  " + " ".join(bits) if bits else ""))

    here = [i for i in src.by_id.get(rid.lower(), [])
            if (not topic or src.infos[i]["topic"] == topic)
            and (not source or src.infos[i]["path"] == source)]
    # The entry can sit in several plugins; show the copy with the most
    # neighbours, which is the plugin that carries the whole topic.
    here.sort(key=lambda i: -sum(1 for n in src.neighbours(i) if n))
    info = src.infos[here[0]] if here else None
    if info and info["topic"]:
        print(f"topic: {info['topic']} ({info['topic_type']})")

    filters = rec.get("filters") or []
    if filters:
        print("filters:")
        for flt in filters:
            print(f"  {filter_line(flt)}")
    if (rec.get("script_text") or "").strip():
        print("script: " + " ; ".join(rec["script_text"].split("\n")))

    en_of = english_lookup(rows)
    for flt in filters:
        if isinstance(flt, dict) and flt.get("filter_type") == "Journal":
            journal(flt.get("id") or "", src, en_of)

    if info:
        prev, nxt = src.neighbours(here[0])
        if prev or nxt:
            print("neighbours:")
            for label, other in (("prev", prev), ("next", nxt)):
                if not other:
                    continue
                print(f"  {label} {other['id']} "
                      f"({other['speaker'] or 'anyone'})")
                print(f"    en: {snippet(en_of(other['id'], other['topic'], other['path']))}")
                print(f"    es: {snippet(other['text'])}")

    if info and not en_text.strip():
        candidates(info, args.aligned, args.aligned_sha256)

    if args.twins:
        show_twins(rid, en_text, info["text"] if info else "",
                   rows, src, args.aligned, topic, source)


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


def candidates(info: dict[str, Any], tsv: str, expected_sha256: str | None = None) -> None:
    """When no English matched, the English lines a reviewer can pick from.

    align.py cannot always pair a regenerated id with its English (see the
    fallback there). It writes the English entries of the same topic that no
    Spanish entry claimed to a sidecar next to aligned.tsv; those, narrowed
    to the same speaker where that narrows anything, are the candidates.
    """
    topic = (info["topic"] or "").lower()
    rows = read_candidates(tsv, expected_sha256).get(topic, [])
    mine = [r for r in rows if r[1].lower() == info["speaker"].lower()]
    rows = mine or rows
    if not rows:
        return
    print(f"candidates: {len(rows)} English lines of this topic that no "
          "Spanish entry claimed")
    for candidate in rows[:12]:
        print(f"  {candidate.id} ({candidate.speaker or 'anyone'})"
              f" layer: {candidate.layer}")
        if candidate.en_sources:
            print("    en sources: " + ", ".join(candidate.en_sources))
        print(f"    en: {snippet(candidate.english, 240)}")
    if len(rows) > 12:
        print(f"  ... and {len(rows) - 12} more in "
              f"{short(align.candidates_path(tsv))}")


def journal(name: str, src: Src,
            en_of: EnglishLookup) -> None:
    """The whole of one journal topic, so the quest situation is visible."""
    entries = src.by_topic.get(name.lower(), [])
    print(f"journal: {name}" + ("" if entries else "  (not in src)"))
    # A journal can live in more than one plugin. Merge the copies by index,
    # and name the file only where two copies of an index disagree.
    by_index: dict[int, dict[tuple[str, str], list[str]]] = {}
    for i in entries:
        e = src.infos[i]
        idx = e["index"] if e["index"] is not None else -1
        variants = by_index.setdefault(idx, {})
        variants.setdefault((en_of(e["id"], e["topic"], e["path"]), e["text"]),
                            []).append(e["path"])
    for idx in sorted(by_index):
        for (en, es), paths in by_index[idx].items():
            print(f"  {idx if idx >= 0 else '?'}"
                  + (f"  ({short(paths[0])})" if len(by_index[idx]) > 1 else ""))
            print(f"    en: {en}")
            print(f"    es: {es}")


def show_twins(rid: str, en: str, mine: str, rows: list[ContextRow], src: Src | None,
               tsv: str, topic: str | None = None, source: str | None = None) -> None:
    if not en or not en.strip():
        return
    groups = twin_index(tsv, rows)
    ids = [entry for entry in groups.get(digest(en), [])
           if not (entry[0].lower() == rid.lower() and entry[1] == (topic or "")
                   and (not source or not entry[4] or any(os.path.realpath(p) ==
                        os.path.realpath(source) for p in entry[4])))]
    if not ids:
        return
    print(f"twins: {len(ids)} other entries with the same English")
    for other, other_topic, layer, scope, sources, text in ids:
        same = "  SAME" if text == mine else ""
        print(f"  {other} topic: {other_topic} layer: {layer} scope: {scope}{same}")
        if sources:
            print("    sources: " + ", ".join(sources))
        if not same:
            print(f"    es: {snippet(text, 240)}")


if __name__ == "__main__":
    sys.exit(main())
