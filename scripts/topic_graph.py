#!/usr/bin/env python3
"""Compare the Spanish dialogue's hyperlink graph with the English one.

Usage:
    topic_graph.py <aligned.tsv> <src_dir>...
        --en <english.json>... [--out tmp/topic-graph.tsv]
        [--ok topic-collisions-ok.tsv] [--keep topic-graph-keep.tsv]

The engine turns a topic id into a hyperlink wherever its keyword walk finds
it: a match may start at the text start or right after one of the seven
separators "\\n \\r space tab ' \\" ( [", nothing is required after it, and
overlapping candidates are resolved by the globally longest match
(references/openmw commit f4bec41444214a7903bebd178389ca22ca13f646,
apps/openmw/mwdialogue/keywordsearch.cpp:39-99
`KeywordSearch::highlightKeywords`; the ids seeded into the search are the
Topic dialogue ids, apps/openmw/mwgui/dialogue.cpp:634). That walk is
mirrored by `protect.trie_matches` + `protect.resolve_overlaps` (TOOLING
142), which this check reuses the way `link_marks.py` does.

The player learns topics from the words NPCs say, so the Spanish line has to
offer the same topics the English line does -- no more and no fewer:

  * missing: the English line links a topic and the Spanish line does not
    link its Spanish counterpart. The quest can stall on it.
  * stray: the Spanish line links a topic the English line never linked,
    because a translated id can be an ordinary Spanish word ("Vas", a Dwemer
    ruin, is also the verb). `topic_collisions.py` reports this class too,
    but only for single-word ids hunspell es_ES knows; this check needs no
    hunspell and covers every id, in both directions.

Two rules narrow a raw walk to a link that matters:

  * speaker compatibility. A topic only links for a speaker who has a
    response on it, so a walk hit is kept only when the line's speaker
    filters are compatible with at least one response of that topic. The
    rule is `topic_collisions.compatible`: field by field over speaker_id,
    race, class, faction and sex, compatible when either side is empty or
    the two are equal. The filters are engine data, not translated, so the
    same filters decide on both sides.
  * self-echo. A Topic response that names its own topic is not a link: the
    player clicked that topic to hear the line (as `link_marks.py` has it).

Prefix matches are treated as TOOLING 142 treats them, conservatively in
both directions: the reference side is read whole-word
(`protect.whole_word_only`, so the engine's accidental "entrega" inside
"entregado" never becomes a demand), and the side under test is credited
with every engine-true link (so "sanador" surviving as "sanadora" is not
reported missing, and a topic the English links only as a prefix does not
make the Spanish link stray).

Spanish topic ids are mapped to English ones through
`topic_collisions.english_ids`: aligned.tsv carries no Dialogue rows
(`align.FIELDS` has no "Dialogue" entry), so `align.pair_topics` -- minus
the `DELETED` rename stubs, plus the per-line vote over aligned.tsv that
places a topic whose entry ids were all regenerated -- is the project's one
answer to "which English topic is this translated topic". A Spanish topic
the pairing cannot place falls back to an identical English id, and the
topics left unpaired are counted on stderr.

Only the dialogue kinds the engine draws in the dialogue window are walked
(Topic, Greeting, Voice, Persuasion -- `topic_collisions.LINE_TYPES`), and
only lines that have both an English and a Spanish text.

Output (TSV, --out, default tmp/topic-graph.tsv):
    kind, topic_en, topic_es, type, id, dialogue_type, speaker, en, es
`kind` is "missing" or "stray"; for a missing row `topic_es` names the
Spanish id(s) that carry that English topic (empty when the pairing found
none), for a stray row `topic_en` names the English id(s) the Spanish topic
pairs with. `en` and `es` are escaped like aligned.tsv (\\n, \\r, \\t).

Exceptions (TSV, `#` comments allowed):
    --ok   topic-collisions-ok.tsv   topic_es<TAB>id<TAB>note   (stray rows)
    --keep topic-graph-keep.tsv      topic_en<TAB>id<TAB>note   (missing rows)
An id of "*" is a per-topic rule: it accepts every row of that topic, which
is how a topic the English itself over-links is settled in one reviewed
line. Exceptions that matched nothing are counted on stderr, so a stale one
shows up. Neither file is written by this script.

Summary on stderr, so `just lint --json` keeps a JSON stdout:
    topic-graph: N missing, M stray (K kept) -> <out>

Exit code is always 0; the counts are the report.
"""

import argparse
import os
import sys
from typing import TYPE_CHECKING, Any

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import align  # noqa: E402
import protect  # noqa: E402
import topic_collisions  # noqa: E402
from aligned import read_aligned  # noqa: E402

if TYPE_CHECKING:
    from topics import Registry

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEF_OUT = os.path.join(HERE, "tmp", "topic-graph.tsv")
DEF_OK = os.path.join(HERE, "topic-collisions-ok.tsv")
DEF_KEEP = os.path.join(HERE, "topic-graph-keep.tsv")

COLUMNS = ["kind", "topic_en", "topic_es", "type", "id", "dialogue_type",
           "speaker", "en", "es"]

# The filter values printed in the `speaker` column, as link_marks.py prints
# them; the comparison itself uses topic_collisions.SPEAKER_FIELDS.
SHOWN_FIELDS = ("speaker_id", "speaker_race", "speaker_class",
                "speaker_faction", "speaker_cell", "player_faction")

Record = dict[str, Any]
Speaker = dict[str, str]
Finding = dict[str, str]


class Line:
    """One spoken DialogueInfo of the Spanish tree, with its filters."""

    __slots__ = ("id", "topic", "dialogue_type", "who", "shown", "text")

    def __init__(self, rec: Record, topic: str) -> None:
        self.id: str = str(rec.get("id") or "")
        self.topic: str = topic
        self.dialogue_type: str = str((rec.get("data") or {}).get(
            "dialogue_type", ""))
        self.who: Speaker = topic_collisions.speaker(rec)
        self.shown: str = ";".join(str(rec.get(f) or "") for f in SHOWN_FIELDS
                                   if rec.get(f))
        self.text: str = str(rec.get("text") or "")


class Side:
    """One language's topic ids, their responses' filters, and the trie."""

    def __init__(self) -> None:
        self.names: dict[str, str] = {}            # lower -> as written
        self.responses: dict[str, list[Speaker]] = {}  # lower -> filters
        self._trie: protect.Trie | None = None

    def add_topic(self, tid: str) -> None:
        self.names.setdefault(tid.lower(), tid)
        self.responses.setdefault(tid.lower(), [])
        self._trie = None

    def add_response(self, tid: str, who: Speaker) -> None:
        self.responses.setdefault(tid.lower(), []).append(who)

    def trie(self) -> protect.Trie:
        if self._trie is None:
            self._trie = protect.build_trie(self.names)
        return self._trie

    def links(self, text: str, who: Speaker, whole_word: bool) -> set[str]:
        """Lowercased topic ids this speaker's line hyperlinks in `text`."""
        if not text:
            return set()
        found = protect.resolve_overlaps(protect.trie_matches(text, self.trie()))
        if whole_word:
            found = protect.whole_word_only(text, found)
        hits: set[str] = set()
        for _beg, _end, phrase in found:
            answers = self.responses.get(phrase, ())
            if any(topic_collisions.compatible(who, r) for r in answers):
                hits.add(phrase)
        return hits


def scan_english(en_paths: list[str]) -> Side:
    """Topic ids and response filters of the English masters."""
    side = Side()
    for records in align.json_files(en_paths):
        current: str | None = None
        kind: str | None = None
        for rec in records:
            t = rec.get("type")
            if t == "Dialogue":
                current = str(rec.get("id") or "")
                kind = str(rec.get("dialogue_type") or "")
                if align.deleted(rec):
                    current, kind = None, None
                elif kind == "Topic" and current.strip():
                    side.add_topic(current)
            elif t == "DialogueInfo" and current is not None:
                if align.deleted(rec) or kind != "Topic":
                    continue
                side.add_response(current, topic_collisions.speaker(rec))
    return side


def scan_spanish(src_dirs: list[str]) -> tuple[Side, list[Line],
                                               list[align.Topic], set[int]]:
    """(Spanish side, spoken lines, topics in align.scan's shape, deleted)."""
    side = Side()
    lines: list[Line] = []
    es_topics: list[align.Topic] = []
    dead: set[int] = set()
    for records in align.src_files(src_dirs):
        current: str | None = None
        kind: str | None = None
        sig: align.Topic | None = None
        for rec in records:
            t = rec.get("type")
            if t == "Dialogue":
                current = str(rec.get("id") or "")
                kind = str(rec.get("dialogue_type") or "")
                sig = (current, kind, [])
                es_topics.append(sig)  # align.scan's shape: deleted ones too
                if align.deleted(rec):
                    # The English topic the Spanish plugin replaced with a
                    # renamed copy: no longer a topic in the built plugin.
                    dead.add(len(es_topics) - 1)
                    current, kind = None, None
                elif kind == "Topic" and current.strip():
                    side.add_topic(current)
            elif t == "DialogueInfo" and current is not None:
                if align.deleted(rec):
                    continue
                if sig is not None:
                    sig[2].append((str(rec.get("id") or "").lower(),
                                   align.info_sig(rec),
                                   str(rec.get("speaker_id") or ""),
                                   str(rec.get("script_text") or "")))
                who = topic_collisions.speaker(rec)
                if kind == "Topic":
                    side.add_response(current, who)
                if kind in topic_collisions.LINE_TYPES:
                    lines.append(Line(rec, current))
    return side, lines, es_topics, dead


def read_exceptions(path: str, label: str) -> dict[tuple[str, str], str]:
    """(first column lower, id lower) -> note.

    An id of "*" is a per-topic rule: it accepts every row of that topic,
    which is how a topic the English itself over-links ("Talk", answered by
    everyone with no filters, so every English line with the word in it
    links) is accepted without listing its hundreds of lines. A "*" rule is
    stale on the same terms as any other row: it matched nothing.
    """
    out: dict[tuple[str, str], str] = {}
    if not path or not os.path.exists(path):
        return out
    with open(path, encoding="utf-8") as f:
        for number, raw in enumerate(f, 1):
            body = raw.rstrip("\n")
            if not body.strip() or body.lstrip().startswith("#"):
                continue
            parts = body.split("\t")
            if len(parts) < 3 or not parts[2].strip():
                raise ValueError(f"{path}:{number}: need {label}<TAB>id<TAB>note")
            out[(parts[0].strip().lower(), parts[1].strip().lower())] = parts[2].strip()
    return out


def read_english_text(aligned: str) -> tuple[dict[tuple[str, str], str], dict[str, str]]:
    """(id lower, topic lower) -> English text, plus an id-only index."""
    by_key: dict[tuple[str, str], str] = {}
    by_id: dict[str, str] = {}
    clash: set[str] = set()
    for row in read_aligned(aligned, core_only=True):
        if row.get("type") != "DialogueInfo" or row.get("field") != "text":
            continue
        i, topic = row["id"].lower(), row.get("topic", "").lower()
        by_key.setdefault((i, topic), row["en"])
        if i in by_id and by_id[i] != row["en"]:
            clash.add(i)
        by_id.setdefault(i, row["en"])
    for i in clash:
        by_id.pop(i, None)
    return by_key, by_id


def unescape(text: str) -> str:
    """aligned.tsv escaping back to the text the engine walks."""
    out: list[str] = []
    i = 0
    while i < len(text):
        c = text[i]
        if c == "\\" and i + 1 < len(text):
            nxt = text[i + 1]
            if nxt in "nrt\\":
                out.append({"n": "\n", "r": "\r", "t": "\t", "\\": "\\"}[nxt])
                i += 2
                continue
        out.append(c)
        i += 1
    return "".join(out)


def compare(line: Line, en_text: str, english: Side, spanish: Side,
            en_of: dict[str, list[str]], es_of: dict[str, list[str]]
            ) -> tuple[list[str], list[str]]:
    """(missing English topic ids, stray Spanish topic ids), lowercased."""
    own_es = line.topic.lower()
    own_en = {n.lower() for n in en_of.get(own_es, [own_es])}
    echo = line.dialogue_type == "Topic"

    en_ref = english.links(en_text, line.who, whole_word=True)
    en_all = english.links(en_text, line.who, whole_word=False)
    es_ref = spanish.links(line.text, line.who, whole_word=True)
    es_all = spanish.links(line.text, line.who, whole_word=False)
    if echo:
        en_ref -= own_en
        en_all -= own_en
        es_ref.discard(own_es)
        es_all.discard(own_es)

    def paired(topic: str) -> set[str]:
        return {n.lower() for n in en_of.get(topic, [topic])}

    covered: set[str] = set()
    for topic in es_all:
        covered |= paired(topic)
    missing = sorted(en_ref - covered)
    stray = sorted(t for t in es_ref if not (paired(t) & en_all))
    return missing, stray


def check(aligned: str, src_dirs: list[str], en_paths: list[str], out: str,
          ok_path: str, keep_path: str,
          registry: "Registry | None" = None) -> tuple[int, int, int, int]:
    """Write the report; return (missing, stray, kept, stale exceptions).

    `registry` is the committed `topics.tsv`; `main` reads it, so a caller
    that builds its own tiny tree is not told the repository's rows are
    stale against it.
    """
    english = scan_english(en_paths)
    spanish, lines, es_topics, dead = scan_spanish(src_dirs)
    en_of = topic_collisions.english_ids(
        en_paths, es_topics, dead=dead, aligned=aligned, report=True,
        registry=registry)
    es_of: dict[str, list[str]] = {}
    for es_id, en_ids in en_of.items():
        for en_id in en_ids:
            es_of.setdefault(en_id.lower(), []).append(es_id)

    by_key, by_id = read_english_text(aligned)
    ok = read_exceptions(ok_path, "topic_es")
    keep = read_exceptions(keep_path, "topic_en")
    used: set[tuple[str, str]] = set()

    findings: list[Finding] = []
    seen: set[tuple[str, ...]] = set()
    kept = 0
    for line in lines:
        raw = by_key.get((line.id.lower(), line.topic.lower()))
        if raw is None:
            raw = by_id.get(line.id.lower())
        if not raw or not line.text:
            continue
        en_text = unescape(raw)
        missing, stray = compare(line, en_text, english, spanish, en_of, es_of)
        for kind, topics in (("missing", missing), ("stray", stray)):
            for topic in topics:
                if kind == "missing":
                    topic_en = english.names.get(topic, topic)
                    topic_es = "; ".join(sorted(
                        spanish.names.get(t, t) for t in es_of.get(topic, [])))
                    key = (topic_en.lower(), line.id.lower())
                    exceptions = keep
                else:
                    topic_es = spanish.names.get(topic, topic)
                    topic_en = "; ".join(en_of.get(topic, []))
                    key = (topic_es.lower(), line.id.lower())
                    exceptions = ok
                rule = (key[0], "*")
                if key in exceptions or rule in exceptions:
                    used.add(key if key in exceptions else rule)
                    kept += 1
                    continue
                row: Finding = {
                    "kind": kind, "topic_en": topic_en, "topic_es": topic_es,
                    "type": "DialogueInfo", "id": line.id,
                    "dialogue_type": line.dialogue_type, "speaker": line.shown,
                    "en": align.esc(en_text), "es": align.esc(line.text),
                }
                fingerprint = tuple(row[c] for c in COLUMNS)
                if fingerprint in seen:
                    continue  # the same record in another plugin copy
                seen.add(fingerprint)
                findings.append(row)

    findings.sort(key=lambda f: (f["kind"], f["topic_en"].lower(),
                                 f["topic_es"].lower(), f["id"]))
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write("\t".join(COLUMNS) + "\n")
        for row in findings:
            f.write("\t".join(row[c] for c in COLUMNS) + "\n")

    stale = len((set(ok) | set(keep)) - used)
    missing_n = sum(1 for f in findings if f["kind"] == "missing")
    return missing_n, len(findings) - missing_n, kept, stale


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("aligned", help="tmp/aligned.tsv")
    p.add_argument("src_dirs", nargs="+", help="unpacked Spanish plugin directories")
    p.add_argument("--en", nargs="+", required=True, help="English master JSON")
    p.add_argument("--out", default=DEF_OUT, help="TSV report to write")
    p.add_argument("--ok", default=DEF_OK, help="accepted stray rows (topic_es, id, note)")
    p.add_argument("--keep", default=DEF_KEEP,
                   help="accepted missing rows (topic_en, id, note)")
    args = p.parse_args(argv)
    missing, stray, kept, stale = check(args.aligned, args.src_dirs, args.en,
                                        args.out, args.ok, args.keep,
                                        align.read_topics())
    if stale:
        print(f"topic-graph: {stale} exceptions matched nothing", file=sys.stderr)
    print(f"topic-graph: {missing} missing, {stray} stray ({kept} kept) "
          f"-> {args.out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
