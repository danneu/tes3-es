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

This is a diagnostic, run by `just topic-graph`. Neither the check set nor
`just lint` runs it: `linkmap check` (linkmap/linkmap.py) is the link gate,
and every finding this check can make is a linkmap finding too (TOOLING
323). Its Spanish scan and engine model stay the ones linkmap imports.

The player learns topics from the words NPCs say, so the Spanish line has to
offer the same topics the English line does -- no more and no fewer:

  * missing: the English line links a topic and the Spanish line does not
    link its Spanish counterpart. The quest can stall on it.
  * stray: the Spanish line links a topic the English line never linked,
    because a translated id can be an ordinary Spanish word ("Vas", a Dwemer
    ruin, is also the verb). `topic_collisions.py` reports this class too,
    as an ungated review list that skips what links.tsv declares; this
    check compares against the English, in both directions.

Two rules narrow a raw walk to a link that matters:

  * speaker compatibility. A topic only links for a speaker who has a
    response on it, so a walk hit is kept only when the line's speaker
    filters are compatible with at least one response of that topic. The
    rule is `topic_collisions.compatible`: field by field over speaker_id,
    race, class, faction and sex, compatible when either side is empty or
    the two are equal. The cell is left out (`cells=False`): these filters
    are engine data, not translated, so the same filters decide on both
    sides, but cell names are translated.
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
`topic_collisions.english_ids`, with committed `topics.tsv` as the authority.
English topics absent from the registry but carrying the same entries are
attached as aliases (Bethesda's duplicate `pilgrimage`/`pligrimage` case).
Callers without a registry retain the older structural and aligned-row
fallbacks. A genuinely unpaired Spanish topic falls back to an identical
English id and is counted on stderr; a registry row declaring a Spanish-only
topic is already settled and is not counted as unpaired.

Only the dialogue kinds the engine draws in the dialogue window are walked
(Topic, Greeting, Persuasion -- `topic_collisions.LINE_TYPES`; a Voice line
is only ever a subtitle message box, TOOLING 238), and only lines that have
both an English and a Spanish text.

Output (TSV, --out, default tmp/topic-graph.tsv):
    kind, topic_en, topic_es, type, id, dialogue_type, speaker, en, es
`kind` is "missing" or "stray"; for a missing row `topic_es` names the
Spanish id(s) that carry that English topic (empty when the pairing found
none), for a stray row `topic_en` names the English id(s) the Spanish topic
pairs with. `en` and `es` are escaped like aligned.tsv (\\n, \\r, \\t).

Exceptions are read by `scripts/keeps.py`, on the terms every exception file
of the tree keeps (see its docstring):
    --ok   topic-collisions-ok.tsv   topic_es<TAB>id<TAB>note   (stray rows)
    --keep topic-graph-keep.tsv      topic_en<TAB>id<TAB>note   (missing rows)
An id of "*" is a per-topic rule: it accepts every row of that topic, which
is how a topic the English itself over-links is settled in one reviewed
line. A row that excuses nothing is stale: it is printed one line per row
and the check exits 1. Neither file is written by this script, and both are
frozen (TOOLING 321): a new exception goes into linkmap/links.tsv. A Female (or
Male) copy of a line split by speaker sex, which aligned.tsv pairs with the
English of the info before it (match "sex-copy", DECISIONS 274), shares that
sibling's rows: both translate one English line, so an English accident or
an accepted stray of the one is the other's too.

Summary on stderr, so stdout stays free for a JSON caller:
    topic-graph: N missing, M stray, K stale (J kept) -> <out>

Exit code is 1 on a stale row; the counts are the report.
"""

import argparse
import os
import sys
from typing import TYPE_CHECKING, Any

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import align  # noqa: E402
import keeps  # noqa: E402
import protect  # noqa: E402
import topic_collisions  # noqa: E402
from aligned import read_aligned  # noqa: E402

if TYPE_CHECKING:
    from topics import Registry

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEF_OUT = os.path.join(HERE, "tmp", "topic-graph.tsv")
DEF_OK = os.path.join(HERE, "topic-collisions-ok.tsv")
DEF_KEEP = os.path.join(HERE, "topic-graph-keep.tsv")
OK_COLUMNS = ("topic_es", "id", "note")
KEEP_COLUMNS = ("topic_en", "id", "note")
KEEP_WILDCARD = ("id",)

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

    __slots__ = ("id", "topic", "dialogue_type", "who", "shown", "text",
                 "copy_of")

    def __init__(self, rec: Record, topic: str, copy_of: str = "") -> None:
        self.id: str = str(rec.get("id") or "")
        # The id of the info this one is the speaker-sex copy of, if any
        # (align.sex_copy_of); used only when aligned.tsv agrees.
        self.copy_of: str = copy_of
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
        self._compatible: dict[tuple[str, tuple[str, ...]], bool] = {}

    def add_topic(self, tid: str) -> None:
        self.names.setdefault(tid.lower(), tid)
        self.responses.setdefault(tid.lower(), [])
        self._trie = None

    def add_response(self, tid: str, who: Speaker) -> None:
        self.responses.setdefault(tid.lower(), []).append(who)
        self._compatible.clear()

    def trie(self) -> protect.Trie:
        if self._trie is None:
            self._trie = protect.build_trie(self.names)
        return self._trie

    def link_sets(self, text: str, who: Speaker) -> tuple[set[str], set[str]]:
        """(whole-word links, all engine links) for one speaker's line.

        Both graph directions need both views of the same keyword walk. Build
        them together so each language's text traverses its topic trie once,
        and remember speaker compatibility because many dialogue lines share
        the same filter set.
        """
        if not text:
            return set(), set()
        found = protect.resolve_overlaps(protect.trie_matches(text, self.trie()))
        signature = tuple(who[field] for field in topic_collisions.SPEAKER_FIELDS)
        all_hits: set[str] = set()
        for _beg, _end, phrase in found:
            key = (phrase, signature)
            compatible = self._compatible.get(key)
            if compatible is None:
                # Cell-blind (cells=False): one line's filters test both
                # languages, and cell names are translated.
                compatible = any(topic_collisions.compatible(who, response,
                                                             cells=False)
                                 for response in self.responses.get(phrase, ()))
                self._compatible[key] = compatible
            if compatible:
                all_hits.add(phrase)
        whole_hits = {phrase for _beg, _end, phrase in
                      protect.whole_word_only(text, found)
                      if phrase in all_hits}
        return whole_hits, all_hits


def scan_english(en_paths: list[str], structural: bool = True) -> tuple[
        Side, list[align.Topic], dict[tuple[int, str], dict[str, str]]]:
    """Link data plus the topic snapshot used by topic pairing.

    Building both views in one pass avoids parsing the large English master
    dumps again inside `topic_collisions.english_ids`. `structural=False`
    omits signatures that direct registry pairing does not consume.
    """
    side = Side()
    topics: list[align.Topic] = []
    in_topic: dict[tuple[int, str], dict[str, str]] = {}
    for records in align.json_files(en_paths):
        current: str | None = None
        kind: str | None = None
        sig: align.Topic | None = None
        for rec in records:
            t = rec.get("type")
            if t == "Dialogue":
                current = str(rec.get("id") or "")
                kind = str(rec.get("dialogue_type") or "")
                sig = (current, kind, [])
                topics.append(sig)
                if align.deleted(rec):
                    current, kind = None, None
                elif kind == "Topic" and current.strip():
                    side.add_topic(current)
            elif t == "DialogueInfo":
                if align.deleted(rec):
                    continue
                iid = str(rec.get("id") or "").lower()
                if sig is not None:
                    sig[2].append((iid, align.info_sig(rec) if structural else "",
                                   str(rec.get("speaker_id") or ""),
                                   str(rec.get("script_text") or "")))
                    text = rec.get("text")
                    if isinstance(text, str):
                        in_topic.setdefault((len(topics) - 1, iid),
                                            {"text": text})
                if current is not None and kind == "Topic":
                    side.add_response(current, topic_collisions.speaker(rec))
    return side, topics, in_topic


def spanish_dialogue_files(src_dirs: list[str]) -> list[str]:
    """The repo's split Dialogue JSON files, excluding unrelated record trees."""
    paths: list[str] = []
    for directory in src_dirs:
        for entry in sorted(os.listdir(directory)):
            group = os.path.join(directory, entry)
            if not os.path.isdir(group) or not entry.endswith("_Dialogue"):
                continue
            paths.extend(
                os.path.join(group, name) for name in sorted(os.listdir(group))
                if name.endswith(".json"))
    return paths


def scan_spanish(src_dirs: list[str], structural: bool = True
                 ) -> tuple[Side, list[Line], list[align.Topic], set[int]]:
    """(Spanish side, spoken lines, topics in align.scan's shape, deleted).

    Only split Dialogue directories are read; other record groups cannot
    contribute topics, lines, responses or rename stubs. `structural=False`
    omits signatures that direct registry pairing does not consume.
    """
    side = Side()
    lines: list[Line] = []
    es_topics: list[align.Topic] = []
    dead: set[int] = set()
    for records in align.json_files(spanish_dialogue_files(src_dirs)):
        current: str | None = None
        kind: str | None = None
        sig: align.Topic | None = None
        before: Record | None = None  # the previous live info of the topic
        for rec in records:
            t = rec.get("type")
            if t == "Dialogue":
                before = None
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
                                   align.info_sig(rec) if structural else "",
                                   str(rec.get("speaker_id") or ""),
                                   str(rec.get("script_text") or "")))
                who = topic_collisions.speaker(rec)
                if kind == "Topic":
                    side.add_response(current, who)
                if kind in topic_collisions.LINE_TYPES:
                    lines.append(Line(rec, current,
                                      align.sex_copy_of(rec, before) or ""))
                before = rec
    return side, lines, es_topics, dead


def read_exceptions(path: str, columns: tuple[str, ...]) -> keeps.Keeps:
    """The exception rows, on the shared terms of scripts/keeps.py.

    An id of "*" is a per-topic rule: it accepts every row of that topic,
    which is how a topic the English itself over-links ("Talk", answered by
    everyone with no filters, so every English line with the word in it
    links) is accepted without listing its hundreds of lines. A "*" rule is
    stale on the same terms as any other row: it matched nothing.
    """
    return keeps.read(path, columns, KEEP_WILDCARD)


def read_english_text(aligned: str) -> tuple[dict[tuple[str, str], str], dict[str, str],
                                             set[str]]:
    """(id lower, topic lower) -> English text, an id-only index, and the
    lower ids aligned as speaker-sex copies."""
    by_key: dict[tuple[str, str], str] = {}
    by_id: dict[str, str] = {}
    copies: set[str] = set()
    clash: set[str] = set()
    for row in read_aligned(aligned, core_only=True):
        if row.get("type") != "DialogueInfo" or row.get("field") != "text":
            continue
        i, topic = row["id"].lower(), row.get("topic", "").lower()
        if row.get("match") == align.MATCH_SEX_COPY:
            copies.add(i)
        by_key.setdefault((i, topic), row["en"])
        if i in by_id and by_id[i] != row["en"]:
            clash.add(i)
        by_id.setdefault(i, row["en"])
    for i in clash:
        by_id.pop(i, None)
    return by_key, by_id, copies


def unescape(text: str) -> str:
    """aligned.tsv escaping back to the text the engine walks."""
    if "\\" not in text:
        return text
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

    en_ref, en_all = english.link_sets(en_text, line.who)
    es_ref, es_all = spanish.link_sets(line.text, line.who)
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
          registry: "Registry | None" = None
          ) -> tuple[int, int, int, list[keeps.Row]]:
    """Write the report; return (missing, stray, kept, stale rows).

    `registry` is the committed `topics.tsv`; `main` reads it, so a caller
    that builds its own tiny tree is not told the repository's rows are
    stale against it.
    """
    structural = registry is None
    english, en_topics, in_topic = scan_english(en_paths, structural)
    spanish, lines, es_topics, dead = scan_spanish(src_dirs, structural)
    en_of = topic_collisions.english_ids(
        en_paths, es_topics, dead=dead, aligned=aligned, report=True,
        registry=registry, en_snapshot=(en_topics, in_topic))
    es_of: dict[str, list[str]] = {}
    for es_id, en_ids in en_of.items():
        for en_id in en_ids:
            es_of.setdefault(en_id.lower(), []).append(es_id)

    by_key, by_id, copies = read_english_text(aligned)
    ok = read_exceptions(ok_path, OK_COLUMNS)
    keep = read_exceptions(keep_path, KEEP_COLUMNS)
    used: set[tuple[str, keeps.Key]] = set()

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
        sibling = line.copy_of.lower() if line.id.lower() in copies else ""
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
                excuse = exceptions.match(key)
                if excuse is None and sibling:
                    excuse = exceptions.match((key[0], sibling))
                if excuse is not None:
                    used.add((kind, excuse))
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

    stale = (keep.stale({k for kind, k in used if kind == "missing"})
             + ok.stale({k for kind, k in used if kind == "stray"}))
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
    for row in stale:
        print(row.stale_line("topic-graph"), file=sys.stderr)
    print(f"topic-graph: {missing} missing, {stray} stray, "
          f"{keeps.summary(len(stale), kept)} -> {args.out}", file=sys.stderr)
    return 1 if stale else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
