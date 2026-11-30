#!/usr/bin/env python3
"""Rename a Dialogue topic id and every reference to it, across plugin trees.

Morrowind links a topic into dialogue text by matching the topic id verbatim
inside the text, folding only A to Z (tools/tree/fold.py#engine_fold), so
a topic whose id keeps an old misspelling stops linking once the text is
corrected. Renaming the topic means touching every place the id is stored as
an identifier:

  * the Dialogue record itself (type Dialogue, dialogue_type Topic)
  * AddTopic in DialogueInfo result scripts (field "script_text")
  * AddTopic in Script records (field "text")

AddTopic is matched with its name in any case and the topic as the engine
folds it, with or without quotes around the topic, and with either a comma
or whitespace after the function name. An unquoted topic must run to the end
of the line (or to a comment) so that a short id is not matched inside a
longer one.

DialogueInfo filter ids (filters[].id) are *not* touched. A Morrowind
dialogue filter cannot test a topic: every filter type that carries an id
names something else -- Journal a journal id, Item an item, Dead / NotId an
NPC or creature, Local / NotLocal a script variable, Global a global,
NotClass a class, NotRace a race, NotFaction a faction, NotCell a cell.
Topic ids collide with those names constantly (a topic named after an NPC,
a class, a place), so rewriting a filter that happens to match the old topic
corrupts the filter: renaming the topic "guard" once rewrote 230 NotClass
filters naming the Guard class. Filters whose id equals the old topic are
reported and left alone.

The registry row is rewritten too: `topics.tsv` says which English topic each
Spanish one translates (tools/links/topics.py), so a rename that left it alone
would make the row stale and `just topics` fail. Only the rows of the masters
whose Dialogue record was actually renamed are touched.

The topic's file under NN_Dialogue/ is renamed too, keeping the SSSS_ order
prefix and deriving the slug with split.safe_name, so that `split.py split`
of the built plugin produces the same filename. Files are written with `dump`: the
format split.py writes, so only the changed lines show up in a diff, but
keeping editor-only "_note" keys instead of stripping them.

When the old id names a live English Topic in the master that owns the
topic (its English dump, tools/layout.py), renaming the Spanish Dialogue record alone
would leave that English topic and its untranslated infos live in the load
order: nothing deletes it. Per DEC-0004, the rename also writes a
DELETED Dialogue stub for the old id -- one record, in a file of its own,
numbered after the last file of the NN_Dialogue directory of the Spanish
plugin that translates that master -- unless a Spanish plugin already
carries one. This matters most when the old id was already identical to
the English one (as the engine folds ids): then no other check catches the
survivor, because `tools/checks/dupes.py`'s renamed-topic check only looks at
rows where the English and Spanish ids of the registry differ.

The layer's hyperlink manifest `links.tsv` (docs/links.md)
names Spanish topic ids in two columns, and both follow the rename:
the `topic` column of `link` and `accident` rows, and the `dialogue` column
(the line's own topic, filled only for a reused INFO id) of every row. The
`topic` of an `en-accident` or `en-drop` row is an English id and is left
alone, and so is an accident row's `word`: the rename changes no dialogue
text, so `linkmap check` then reports an accident the new id no longer
makes as stale. A rename that would give two rows one key stops before any
file is touched, and the file is written only when a Dialogue record was
renamed. It is written in its sorted order (`linkmap.write_map`).

The player-sex tables follow it too, on the rows of the plugins whose
Dialogue record was renamed: the `topic` column of
`player-sex-reviewed.tsv` and the `dialogue` column of
`player-sex-pairs.tsv` (`player_sex_review.renamed_topic`). A verdict row
left under the old id names no line, so the scan would fail it as stale
and its line as unreviewed. A pair's male hash holds the topic, so each
pair that was in sync is re-hashed under the new id
(`player_sex.rehash_renamed`).

The keep rows that name a Spanish topic (KEEP_TOPICS) follow it too, or
each would go stale and fail its check; under `--english`, only the rows
of the chosen lines or of that English topic.

A mod layer (tools/mods/store.py) names its parent's topics by their
Spanish id, after the renames: its store's Dialogue records and the topic
of their INFOs, the `topic` and `dialogue` columns of its links.tsv (and
of its `drop` rows), the `topic` column of its player-sex-reviewed.tsv and
the `DialogueInfo:<topic>:<id>` keys of its format-reviewed part, and its
keep rows. A rename
in a layer carries into every mod layer below it, so no copy is left
naming the old id. A topic the mod layer adds itself, which its own
topics.tsv names, is renamed by giving its store folder as the one
directory: then the layer's registry row and the same tables move.

A new id that itself equals a live English Topic id (of any master) is
refused, unless --force: this is the same trap in reverse, and letting it
through would just relocate the bug to the next rename of that topic.

Two English topics of one master can share a Spanish id (the engine then
merges them; `just topics` refuses it unless declared as a fold). `--english
<id>` renames only the Spanish Dialogue record that translates that English
topic: the record with the old id whose infos share the most ids with that
English topic, in the master the directory translates (as
`align.pair_topics` stage 1 votes). It exits before any write when no record
of the old id wins that vote. Everything else is scoped the same way: the
registry row whose `topic_en` is that topic; the `dialogue` column of
links.tsv and the player-sex rows on the chosen record's infos; an AddTopic
only where the master's English record of that id adds that English topic.
The `topic` column of links.tsv and the phrase-forms rows stay: they name
the shared id, which cannot say which topic a line links, so `linkmap check`
tells which rows move.

A case-only rename ("Huevo del Tiempo" -> "Huevo del tiempo") changes no id
the engine sees, since the engine folds A to Z when it compares ids: it
never writes a stub (the stub would delete the renamed topic itself) and is
never refused. A change of case outside A to Z ("Órdenes" -> "órdenes") is
a real rename: the engine tells the two ids apart, so a live English topic
of the old id gets its stub and the new id is checked like any other.
Its file goes through a temporary name, and a file git tracks moves with
`git mv`: with core.ignorecase, the macOS default, a plain rename leaves the
index on the old spelling and the commit would keep it. The case-only test
reads the two ids; there is no flag for it, since a flag the caller forgot
would bring the stub trap back. The script runs `git mv` itself, so no step
of a rename is left to the caller.

Usage:
    rename_topic.py <old> <new> <src_dir>...
    rename_topic.py --dry-run <old> <new> <src_dir>...   report, write nothing
    rename_topic.py --force <old> <new> <src_dir>...     allow new == a live
                                                          English topic id
    rename_topic.py --english <English id> <old> <new> <src_dir>...
                                     rename only the record translating it
    rename_topic.py <old> <new> <mod store folder>   a topic the mod adds
"""

from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import string
import subprocess
import sys

from tools.tree import align
from tools.tree.protect import engine_fold
from tools.layout import tree
from tools.tree import split
from tools.links import topics

from tools.checks import player_sex, player_sex_review
from tools.links import linkmap  # noqa: E402
from tools.links import phrase_forms
from tools.mods import store as mod_store
from tools.tree.atomic import atomic_text


def dump(records: list[dict[str, object]], path: str) -> None:
    """Write like split.dump, but keep editor-only "_" keys.

    Writes a sibling temporary file and renames it over the target, so an
    interrupted run cannot leave a half-written record file behind.
    """
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, path)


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
    """Rename a topic file, through git when git tracks it.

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


# Word characters for the purposes of a topic id: letters (including accented
# ones), digits and the apostrophe that Morrowind ids use.
_WORD = r"[0-9A-Za-zÀ-ɏ']"

_DIALOGUE_DIR = re.compile(r"^(\d+)([A-Za-z]*)_")


def en_master_records(master: str) -> list[dict[str, object]]:
    """The English Dialogue tree of one master, cached across lookups."""
    cached = _en_master_records_cache.get(master)
    if cached is None:
        path = tree().english(master)
        cached = align.read_json(str(path)) if path.exists() else []
        _en_master_records_cache[master] = cached
    return cached


_en_master_records_cache: dict[str, list[dict[str, object]]] = {}


def live_english_topic(master: str, key: str) -> bool:
    """Whether `master`'s English tree still has a live Topic whose id the
    engine folds to `key` (`engine_fold`)."""
    for rec in en_master_records(master):
        if (rec.get("type") == "Dialogue"
                and rec.get("dialogue_type") == "Topic"
                and isinstance(rec.get("id"), str)
                and engine_fold(rec["id"]) == key
                and not align.deleted(rec)):
            return True
    return False


def any_live_english_topic(key: str) -> str | None:
    """The first master (of all of them) whose English tree owns this id
    (`engine_fold`)."""
    for master in tree().masters_everywhere():
        if live_english_topic(master, key):
            return master
    return None


def english_topics(master: str) -> dict[str, set[str]]:
    """Each live English Topic of `master` (`engine_fold` id) -> its info ids."""
    out: dict[str, set[str]] = {}
    current: set[str] | None = None
    for rec in en_master_records(master):
        if rec.get("type") == "Dialogue":
            current = None
            if (rec.get("dialogue_type") == "Topic" and isinstance(rec.get("id"), str)
                    and not align.deleted(rec)):
                current = out.setdefault(engine_fold(str(rec["id"])), set())
        elif rec.get("type") == "DialogueInfo" and current is not None:
            current.add(str(rec.get("id")))
    return out


def english_record(master: str, rtype: str, rid: str) -> dict[str, object] | None:
    """The master's English record of this type and id (`engine_fold`), if any."""
    index = _en_index_cache.get(master)
    if index is None:
        index = {(str(r.get("type")), engine_fold(str(r.get("id", "")))): r
                 for r in en_master_records(master)
                 if r.get("type") in ("DialogueInfo", "Script")}
        _en_index_cache[master] = index
    return index.get((rtype, engine_fold(rid)))


_en_index_cache: dict[str, dict[tuple[str, str], dict[str, object]]] = {}


def english_adds(master: str, rtype: str, rid: str, english: str) -> bool:
    """Whether the master's English record of this id adds `english` by
    AddTopic: the test an AddTopic of a shared Spanish id passes to move."""
    rec = english_record(master, rtype, rid)
    if rec is None:
        return False
    text = rec.get("script_text" if rtype == "DialogueInfo" else "text")
    return isinstance(text, str) and bool(sub_addtopic(text, addtopic_patterns(english), "")[1])


class Selection:
    """The Spanish Dialogue records that translate one English topic, when
    two share the old id: (file, index) of each, and their info ids."""

    def __init__(self) -> None:
        self.records: set[tuple[str, int]] = set()
        self.infos: set[str] = set()
        self.passed: list[str] = []   # records of the old id another topic won

    def chosen(self, path: str, n: int) -> bool:
        return (path, n) in self.records


def select(old: str, english: str, dirs: list[str]) -> Selection:
    """The live Topic records of `old` whose infos vote for `english` in the
    master their directory translates; exits when none does."""
    key, want = engine_fold(old), engine_fold(english)
    chosen = Selection()
    for d in dirs:
        en = english_topics(master_of_dir(d))
        for path in json_files(d):
            records = split.load(path)
            if not isinstance(records, list):
                continue
            block: tuple[int, list[str]] | None = None
            blocks: list[tuple[int, list[str]]] = []
            for n, rec in enumerate(records):
                if rec.get("type") == "Dialogue":
                    block = None
                    if (rec.get("dialogue_type") == "Topic" and isinstance(rec.get("id"), str)
                            and engine_fold(rec["id"]) == key and not align.deleted(rec)):
                        block = (n, [])
                        blocks.append(block)
                elif rec.get("type") == "DialogueInfo" and block is not None:
                    block[1].append(str(rec.get("id")))
            for n, ids in blocks:
                votes = {topic: len(set(ids) & infos) for topic, infos in en.items()}
                mine = votes.pop(want, 0)
                rival = max(votes.items(), key=lambda kv: kv[1], default=("", 0))
                if mine > rival[1]:
                    chosen.records.add((path, n))
                    chosen.infos.update(ids)
                else:
                    chosen.passed.append(f"{path} ({mine} infos of {english!r}, "
                                         f"{rival[1]} of {rival[0]!r})")
    if not chosen.records:
        sys.exit(f"rename_topic: no Topic record {old!r} holds the infos of the "
                 f"English topic {english!r} in {', '.join(dirs)}")
    return chosen


def has_deleted_stub(dirs: list[str], key: str) -> bool:
    """Whether some file already carries a DELETED Dialogue for this id
    (`engine_fold`)."""
    for d in dirs:
        for path in json_files(d):
            for rec in split.load(path) or []:
                if (isinstance(rec, dict) and rec.get("type") == "Dialogue"
                        and isinstance(rec.get("id"), str)
                        and engine_fold(rec["id"]) == key
                        and align.deleted(rec)):
                    return True
    return False


def next_stub_name(dialogue_dir: str, old: str) -> str:
    """The SSSS_slug.json name for a new file, numbered after the last one."""
    best_num, width = 0, 4
    for entry in os.listdir(dialogue_dir):
        m = _DIALOGUE_DIR.match(entry)
        if not m:
            continue
        num = int(m.group(1))
        if num >= best_num:
            best_num, width = num, len(m.group(1))
    return f"{best_num + 1:0{width}d}_{split.safe_name(old)}.json"


def write_stub(dialogue_dir: str, old: str, dry_run: bool = False) -> str:
    """Write the one-record DELETED Dialogue stub for `old`; return its path."""
    name = next_stub_name(dialogue_dir, old)
    path = os.path.join(dialogue_dir, name)
    if not dry_run:
        dump(
            [{"type": "Dialogue", "flags": "DELETED", "id": old,
              "dialogue_type": "Topic"}],
            path,
        )
    return path


def addtopic_patterns(old: str) -> list[re.Pattern[str]]:
    """Patterns matching an AddTopic call naming `old`.

    Group "head" is everything up to the topic text, group "topic" the id.
    The function name matches in any case; the id only where the engine
    folds it to `old`'s fold (`engine_fold`), so "Órdenes" is no call
    naming "órdenes".
    """
    esc = "".join(f"[{c.upper()}{c.lower()}]" if c in string.ascii_letters
                  else re.escape(c) for c in old)
    quoted = re.compile(
        r'(?P<head>(?i:addtopic)(?:[ \t]*,[ \t]*|[ \t]+)")(?P<topic>' + esc + r')(?=")',
    )
    bare = re.compile(
        r"(?P<head>(?i:addtopic)(?:[ \t]*,[ \t]*|[ \t]+))(?P<topic>"
        + esc
        + r")(?=[ \t]*(?:;|\r|\n|$))",
        re.MULTILINE,
    )
    return [quoted, bare]


def sub_addtopic(text: str, pats: list[re.Pattern[str]], new: str) -> tuple[str, int]:
    total = 0
    for pat in pats:
        text, n = pat.subn(lambda m: m.group("head") + new, text)
        total += n
    return text, total


def json_files(src_dir: str) -> list[str]:
    out = []
    for root, _dirs, files in os.walk(src_dir):
        for f in files:
            if f.endswith(".json"):
                out.append(os.path.join(root, f))
    return sorted(out)


def rename_in_dir(
    old: str, new: str, src_dir: str, dry_run: bool = False,
    english: str | None = None, chosen: Selection | None = None,
) -> tuple[dict[str, int], list[str]]:
    """Rename in one plugin directory; with `english` and `chosen`, only the
    chosen Dialogue records and the AddTopic calls whose English adds that
    topic (the module docstring)."""
    pats = addtopic_patterns(old)
    master = master_of_dir(src_dir) if english else ""

    def adds(rtype: str, rec: dict[str, object]) -> bool:
        return not english or english_adds(master, rtype, str(rec.get("id", "")), english)

    key = engine_fold(old)
    counts = {
        "dialogue": 0,
        "script_text": 0,
        "script": 0,
        "filter_skipped": 0,
        "addtopic_skipped": 0,
        "files": 0,
    }
    dialogue_dirs: list[str] = []

    skipped_types: set[str] = set()

    for path in json_files(src_dir):
        records = split.load(path)
        if not isinstance(records, list):
            continue
        changed = False
        topic_here = False

        for n, rec in enumerate(records):
            rtype = rec.get("type")

            if (
                rtype == "Dialogue"
                and rec.get("dialogue_type") == "Topic"
                and isinstance(rec.get("id"), str)
                and engine_fold(rec["id"]) == key
                and (chosen is None or chosen.chosen(path, n))
            ):
                rec["id"] = new
                counts["dialogue"] += 1
                changed = True
                topic_here = True

            if rtype == "DialogueInfo":
                st = rec.get("script_text")
                if isinstance(st, str) and st:
                    st2, hits = sub_addtopic(st, pats, new)
                    if hits and not adds("DialogueInfo", rec):
                        counts["addtopic_skipped"] += hits
                    elif hits:
                        rec["script_text"] = st2
                        counts["script_text"] += hits
                        changed = True
                for flt in rec.get("filters") or []:
                    fid = flt.get("id")
                    if isinstance(fid, str) and engine_fold(fid) == key:
                        # Never a topic reference: see the module docstring.
                        counts["filter_skipped"] += 1
                        skipped_types.add(str(flt.get("filter_type")))

            if rtype == "Script":
                txt = rec.get("text")
                if isinstance(txt, str) and txt:
                    txt2, hits = sub_addtopic(txt, pats, new)
                    if hits and not adds("Script", rec):
                        counts["addtopic_skipped"] += hits
                    elif hits:
                        rec["text"] = txt2
                        counts["script"] += hits
                        changed = True

        if not changed:
            continue

        if not dry_run:
            dump(records, path)
        counts["files"] += 1
        print(f"  {path}")

        if topic_here:
            dialogue_dirs.append(os.path.dirname(path))

        if topic_here and not dry_run:
            base = os.path.basename(path)
            m = re.match(r"(\d+)_", base)
            if m:
                want = f"{m.group(1)}_{split.safe_name(new)}.json"
                if want != base:
                    dst = os.path.join(os.path.dirname(path), want)
                    # A name that differs only by case is the same path on a
                    # case-insensitive filesystem: os.path.exists then finds
                    # the file being renamed, not another one.
                    same_file = want.lower() == base.lower()
                    if os.path.exists(dst) and not same_file:
                        print(f"  warning: {dst} exists, not renaming {path}")
                    else:
                        move_file(path, dst)
                        print(f"  renamed file -> {want}")

    if skipped_types:
        print(
            f"  note: left {counts['filter_skipped']} dialogue filter id(s) "
            f"equal to {old!r} alone (filter_type "
            f"{', '.join(sorted(skipped_types))}) -- filters never name a topic"
        )
    if counts["addtopic_skipped"]:
        print(f"  note: left {counts['addtopic_skipped']} AddTopic {old!r} alone: "
              f"their English does not add {english!r}")
    return counts, dialogue_dirs


# The topic registry this script keeps in step (default: the root layer's);
# a test points it elsewhere.
REGISTRY: str | None = None


def master_of_dir(src_dir: str) -> str:
    """The master a plugin directory translates, as its layer.toml declares
    it (plan/261020-0900/I3); a directory no layer declares is an error."""
    return tree().plugin_master(src_dir)


def check_masters(dirs: list[str], path: str) -> None:
    """Exit before any file is touched when a directory's master is in no
    registry row: its topics.tsv rows could not be updated. A missing or
    empty registry checks nothing."""
    registry = topics.read_registry(path)
    if not len(registry):
        return
    known = {row.master for row in registry.rows}
    for d in dirs:
        master = master_of_dir(d)
        if master not in known:
            sys.exit(f"rename_topic: {d}: master {master!r} is in no row of "
                     f"the topic registry (known: {', '.join(sorted(known))})")


def update_registry(old: str, new: str, masters: set[str], path: str,
                    dry_run: bool = False, english: str | None = None) -> int:
    """Point the registry rows of `masters` at the new Spanish topic id;
    with `english`, only the row of that English topic. Only those rows'
    `topic_es` changes: the file's own header, comments and row order
    stay as written, since a mod layer's registry has a header of its own."""
    topics.read_registry(path)  # refuses a malformed file before any write
    if not os.path.exists(path):
        return 0
    with open(path, encoding='utf-8') as stream:
        lines = stream.read().split('\n')
    changed = 0
    for n, body in enumerate(lines):
        if not body.strip() or body.lstrip().startswith('#'):
            continue
        parts = body.split('\t')
        master, kind, topic_en, topic_es = parts[0].strip(), parts[1].strip(), parts[2], parts[3]
        if (kind == topics.TOPIC and master in masters
                and engine_fold(topic_es) == engine_fold(old)
                and (english is None or engine_fold(topic_en) == engine_fold(english))):
            parts[3] = new
            lines[n] = '\t'.join(parts)
            changed += 1
    if changed and not dry_run:
        with atomic_text(path) as stream:
            stream.write('\n'.join(lines))
    return changed


# The hyperlink manifest this script keeps in step (default: the root
# layer's); a test points it elsewhere.
LINKMAP: str | None = None

# The phrase-forms table this script keeps in step (default: the layer's);
# a test points it elsewhere.
PHRASE_FORMS: str | None = None

# The player-sex verdict and pair tables this script keeps in step
# (default: the layer's); a test points them elsewhere.
REVIEWED: str | None = None
PAIRS: str | None = None

# The manifest kinds whose `topic` column is a Spanish topic id.
SPANISH_KINDS = (linkmap.LINK, linkmap.ACCIDENT)


def renamed_manifest(old: str, new: str, path: str, ids: set[str] | None = None,
                     layered: bool = False) -> tuple[list[linkmap.Row], int]:
    """The manifest's rows with `old` renamed to `new`, and how many changed.

    With `ids` (the infos of the one topic `--english` chose), only the
    `dialogue` column of those lines moves; the `topic` column, the shared
    id, stays for `linkmap check` to sort out.
    Exits before anything is written when the rename would give two rows
    one key (`linkmap.read_map` would refuse the file afterwards). A
    missing manifest gives no rows. A mod layer's manifest (`layered`)
    also holds `drop` rows, which name the parent's Spanish topic.
    """
    key = engine_fold(old)
    kinds = SPANISH_KINDS + ((linkmap.DROP,) if layered else ())
    rows: list[linkmap.Row] = []
    changed = 0
    for row in linkmap.read_map(path, layered):
        topic, dialogue = row.topic, row.dialogue
        if ids is None and row.kind in kinds and engine_fold(topic) == key:
            topic = new
        if engine_fold(dialogue) == key and (ids is None or row.id in ids):
            dialogue = new
        if (topic, dialogue) != (row.topic, row.dialogue):
            row = linkmap.Row(row.kind, row.id, dialogue, topic, row.word,
                              row.note, row.line)
            changed += 1
        rows.append(row)
    seen: dict[tuple[str, str, str, str, str], linkmap.Row] = {}
    for row in rows:
        twin = seen.get(row.key())
        if twin is not None:
            sys.exit(f"rename_topic: {path}: renaming {old!r} to {new!r} "
                     f"would give lines {twin.line} and {row.line} the one "
                     f"key {row.shown()}; merge or delete one of them first")
        seen[row.key()] = row
    return rows, changed


@dataclass(frozen=True)
class KeepTopic:
    """A keep file's column that holds a Spanish topic id. `kind`, when
    set, limits it to the rows whose first column is that kind. Under
    --english a row moves only when its line does (`id_column`) or its
    English topic is the one chosen (`english_column`); a row with neither
    names only the shared id and stays, as links.tsv's `topic` column does."""
    part: str
    column: int
    kind: str | None = None
    id_column: int | None = None
    english_column: int | None = None


# Each keep file's columns that name a Spanish topic id (the headers of
# the files say what each column holds). The errata log is no keep file,
# but its keep rows name a record as the log does (tools/build/errata.py),
# so the two move together or the build fails both. Nor is a mod layer's
# split-topics table, whose destinations the build refuses once stale
# (tools/mods/split_topics.py).
KEEP_TOPICS: tuple[KeepTopic, ...] = (
    KeepTopic('twins-keep', 1, kind='topic'),
    KeepTopic('link-keep', 1),
    KeepTopic('speaker-sex-keep', 1, id_column=0),
    KeepTopic('audience-keep', 1, id_column=0),
    KeepTopic('dupes-keep', 1, kind='line', id_column=2),
    KeepTopic('dupes-keep', 2, kind='topic', english_column=1),
    KeepTopic('errata', 2, kind='DialogueInfo', id_column=1),
    KeepTopic('errata-keep', 2, kind='DialogueInfo', id_column=1),
    KeepTopic('split-topics', 2, english_column=0),
)


def renamed_keeps(layer: str, old: str, new: str, ids: set[str] | None,
                  english: str | None, dry_run: bool) -> int:
    """Rename the topic in the layer's keep rows that name it (KEEP_TOPICS,
    the errata log's rows too), or each would go stale and fail its check;
    how many rows. A row matches as its check reads it: lowercased
    (tools/tree/keeps.py), not by `engine_fold`. Comments and
    every other row stay as written."""
    layout = tree()
    total = 0
    for part in dict.fromkeys(spec.part for spec in KEEP_TOPICS):
        path = layout.place(layer, part)
        if not path.exists():
            continue
        specs = [spec for spec in KEEP_TOPICS if spec.part == part]
        lines = path.read_text(encoding='utf-8').split('\n')
        changed = 0
        for n, body in enumerate(lines):
            if not body.strip() or body.lstrip().startswith('#'):
                continue
            parts = body.split('\t')
            for spec in specs:
                if (len(parts) <= spec.column or parts[spec.column].strip().lower() != old.lower()
                        or (spec.kind is not None and parts[0].strip() != spec.kind)):
                    continue
                if ids is not None:
                    line_moves = (spec.id_column is not None and len(parts) > spec.id_column
                                  and parts[spec.id_column].strip() in ids)
                    topic_moves = (spec.english_column is not None and english is not None
                                   and len(parts) > spec.english_column
                                   and parts[spec.english_column].strip().lower()
                                   == english.lower())
                    if not (line_moves or topic_moves):
                        continue
                parts[spec.column] = new
                lines[n] = '\t'.join(parts)
                changed += 1
        if changed and not dry_run:
            path.write_text('\n'.join(lines), encoding='utf-8')
        total += changed
    return total


def store_layer(dirs: list[str]) -> str | None:
    """The mod layer whose store folder is the one directory given, or None."""
    layout = tree()
    if len(dirs) != 1:
        return None
    target = layout.resolved(dirs[0])
    for layer in layout.mods():
        if layout.resolved(mod_store.home(layout, layer.id)) == target:
            return layer.id
    return None


def renamed_store(layer: str, old: str, new: str, ids: set[str] | None,
                  dry_run: bool) -> int:
    """Move the store's lines of the topic `old` (with `ids`, only those
    lines) under `new`; how many lines moved. Each touched file keeps its
    record order, which need not be the store's canonical one: without
    `ids` the Dialogue record is renamed in place. With `ids` the moved
    lines join the new topic's lines, or follow the old topic's under a
    Dialogue record of their own; an old topic left with no lines drops
    out. Ids match lowercased, as the store keys them (tools/mods/store.py)."""
    layout = tree()
    files = mod_store.by_file(mod_store.read(layout, layer))
    low, new_low = old.lower(), new.lower()
    moved = 0
    for path, records in files.items():
        out: list[mod_store.Record] = []
        moving: list[mod_store.Record] = []
        head: mod_store.Record | None = None
        for topic, rec in records:
            if rec.get('type') == 'Dialogue' and topic.lower() == low:
                head = rec
                if ids is None:
                    rec = dict(rec, id=new)
            elif rec.get('type') == 'DialogueInfo' and topic.lower() == low:
                if ids is None:
                    moved += 1
                elif str(rec.get('id')) in ids:
                    moving.append(rec)
                    continue
            out.append(rec)
        if ids is None:
            if head is not None and not dry_run:
                write_store_file(path, out)
            continue
        if not moving or head is None:
            continue
        moved += len(moving)
        if dry_run:
            continue
        # The last record of the new topic's lines, else of the old topic's.
        last_new = last_old = -1
        topic = ''
        for n, rec in enumerate(out):
            if rec.get('type') == 'Dialogue':
                topic = str(rec['id']).lower()
            if topic == new_low:
                last_new = n
            if topic == low:
                last_old = n
        if last_new >= 0:
            out[last_new + 1:last_new + 1] = moving
        else:
            record = mod_store.topic_record(new, str(head['dialogue_type']))
            out[last_old + 1:last_old + 1] = [record, *moving]
        at = next(n for n, rec in enumerate(out) if rec is head)
        if at + 1 == len(out) or out[at + 1].get('type') != 'DialogueInfo':
            del out[at]
        write_store_file(path, out)
    return moved


def write_store_file(path: Path, records: list[mod_store.Record]) -> None:
    """Write a store file as mod_store.write_file does, but in the order
    given: a rename must not re-sort a file (regression f59308f5)."""
    path.write_text(json.dumps(records, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def renamed_reviews(path: str, old: str, new: str, ids: set[str] | None,
                    dry_run: bool) -> int:
    """Rename the topic in the `DialogueInfo:<topic>:<id>` keys of a mod
    layer's format-reviewed rows (store.review_key); how many rows."""
    if not os.path.exists(path):
        return 0
    lines = open(path, encoding='utf-8').read().split('\n')
    changed = 0
    for n, body in enumerate(lines):
        if not body.strip() or body.lstrip().startswith('#'):
            continue
        record, tab, rest = body.partition('\t')
        parts = record.split(':', 2)
        if (len(parts) == 3 and parts[0] == 'DialogueInfo' and parts[1].lower() == old.lower()
                and (ids is None or parts[2] in ids)):
            lines[n] = f'DialogueInfo:{new}:{parts[2]}{tab}{rest}'
            changed += 1
    if changed and not dry_run:
        with open(path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines))
    return changed


def mod_manifests(layer: str, old: str, new: str, ids: set[str] | None
                  ) -> list[tuple[str, list[linkmap.Row], int]]:
    """The renamed links.tsv of `layer`, if it is a mod layer, and of each
    mod layer below it: (layer, rows, changed). Read before any write, so a
    key collision in one stops the rename as core's does."""
    layout = tree()
    layers = [layer] if layout.layer(layer).mod else []
    layers += [child.id for child in layout.descendants(layer) if child.mod]
    out = []
    for child in layers:
        rows, changed = renamed_manifest(old, new, str(layout.place(child, 'links')), ids,
                                         layered=True)
        out.append((child, rows, changed))
    return out


def follow_mods(manifests: list[tuple[str, list[linkmap.Row], int]], old: str, new: str,
                ids: set[str] | None, english: str | None, dry_run: bool) -> None:
    """Carry the rename into each mod layer of `manifests`: its store, its
    links.tsv, its player-sex verdicts, the keys of its format-reviewed
    rows and its keep rows all name core's topics by their Spanish id
    (tools/mods/store.py)."""
    layout = tree()
    verb = 'to update' if dry_run else 'updated'
    for layer, rows, changed in manifests:
        lines = renamed_store(layer, old, new, ids, dry_run)
        if changed and not dry_run:
            linkmap.write_map(str(layout.place(layer, 'links')), rows, layered=True)
        verdicts = player_sex_review.renamed_topic(
            str(layout.place(layer, 'player-sex-reviewed')), {str(layout.layer(layer).mod)},
            old, new, 2, dry_run, ids)
        reviews = renamed_reviews(str(layout.place(layer, 'format-reviewed')), old, new, ids,
                                  dry_run)
        kept = renamed_keeps(layer, old, new, ids, english, dry_run)
        print(f"  {layer}: store lines {verb}: {lines}, links.tsv rows: {changed}, "
              f"player-sex-reviewed.tsv rows: {verdicts}, format-reviewed rows: {reviews}, "
              f"keep rows: {kept}")


def rename_own_topic(layer: str, old: str, new: str, dry_run: bool) -> None:
    """Rename a topic the mod layer adds, which its own topics.tsv names:
    the store and the layer's tables. A topic core names is renamed in core,
    and the store follows (follow_mods)."""
    layout = tree()
    registry_path = REGISTRY or str(layout.place(layer, 'topics'))
    registry = topics.read_registry(registry_path)
    masters = {row.master for row in registry.rows
               if row.kind == topics.TOPIC and engine_fold(row.topic_es) == engine_fold(old)}
    if not masters:
        sys.exit(f"rename_topic: {layer}'s topics.tsv adds no topic {old!r}; a topic core "
                 f"names, rename it in core and the store follows")
    manifests = mod_manifests(layer, old, new, None)
    rows = update_registry(old, new, masters, path=registry_path, dry_run=dry_run)
    print(f"  topics.tsv rows {'to update' if dry_run else 'updated'}: {rows}")
    follow_mods(manifests, old, new, None, None, dry_run)


def take_english(argv: list[str]) -> tuple[list[str], str | None]:
    """Remove `--english <id>` (or `--english=<id>`) from argv; its value."""
    out: list[str] = []
    english: str | None = None
    rest = iter(argv)
    for arg in rest:
        if arg == "--english":
            english = next(rest, "")
        elif arg.startswith("--english="):
            english = arg.split("=", 1)[1]
        else:
            out.append(arg)
    if english is not None and not english:
        sys.exit("rename_topic: --english needs an English topic id")
    return out, english


def main(argv: list[str]) -> None:
    argv, english = take_english(argv)
    dry_run = "--dry-run" in argv[1:]
    force = "--force" in argv[1:]
    argv = [a for a in argv if a not in ("--dry-run", "--force")]
    if len(argv) < 4:
        sys.exit(__doc__)
    old, new, dirs = argv[1], argv[2], argv[3:]
    if not old or not new:
        sys.exit("rename_topic: old and new ids must be non-empty")

    # A case-only rename keeps the id the engine sees, so it neither moves
    # into an English topic nor leaves one live. Only A to Z fold
    # (`engine_fold`): a change of case outside them is a real rename.
    case_only = old != new and engine_fold(old) == engine_fold(new)
    if not force and not case_only:
        owner = any_live_english_topic(engine_fold(new))
        if owner is not None:
            sys.exit(
                f"rename_topic: new id {new!r} is already a live English "
                f"Topic in {owner} -- renaming into it would leave that "
                f"English topic and this Spanish one as two live topics "
                f"sharing an id once the Spanish record picks it up; pass "
                f"--force to do it anyway"
            )

    total = {
        "dialogue": 0,
        "script_text": 0,
        "script": 0,
        "filter_skipped": 0,
        "addtopic_skipped": 0,
        "files": 0,
    }
    print(f"{old!r} -> {new!r}" + (f" (English {english!r} only)" if english else ""))
    if dry_run:
        print("dry run: nothing will be written")
    key = engine_fold(old)
    # Taken before any file is touched: renaming a live topic also renames
    # the id of its own DELETED stub, if one already exists, so checking
    # afterwards would find no stub and write a second one.
    already_stubbed = has_deleted_stub(dirs, key)
    for d in dirs:
        if not os.path.isdir(d):
            sys.exit(f"rename_topic: not a directory: {d}")
    own = store_layer(dirs)
    if own is not None:
        if english:
            sys.exit("rename_topic: --english picks among a plugin directory's records; "
                     "a store holds one record per topic")
        rename_own_topic(own, old, new, dry_run)
        return
    layout = tree()
    owners = {layout.plugin_layer(d) for d in dirs}
    if len(owners) != 1:
        sys.exit(f"rename_topic: the directories belong to layers {sorted(owners)}; "
                 f"rename in one layer at a time")
    layer = owners.pop()
    registry_path = REGISTRY or str(layout.place(layer, "topics"))
    manifest_path = LINKMAP or str(layout.place(layer, "links"))
    check_masters(dirs, registry_path)
    chosen = select(old, english, dirs) if english else None
    ids = chosen.infos if chosen else None
    if chosen:
        for passed in chosen.passed:
            print(f"  left alone: {passed}")
    manifest, manifest_rows = renamed_manifest(old, new, manifest_path, ids)
    mod_maps = mod_manifests(layer, old, new, ids)
    masters: set[str] = set()
    renamed_plugins: set[str] = set()
    master_dialogue_dirs: dict[str, list[str]] = {}
    for d in dirs:
        counts, dialogue_dirs = rename_in_dir(old, new, d, dry_run, english, chosen)
        if counts["dialogue"]:
            master = master_of_dir(d)
            masters.add(master)
            renamed_plugins.add(os.path.basename(os.path.normpath(d)))
            master_dialogue_dirs.setdefault(master, []).extend(dialogue_dirs)
        for k, v in counts.items():
            total[k] += v

    if masters:
        rows = update_registry(old, new, masters, path=registry_path,
                               dry_run=dry_run, english=english)
        print(f"  topics.tsv rows {'to update' if dry_run else 'updated'}: "
              f"{rows} ({', '.join(sorted(masters))})")
        if not rows:
            print("  warning: no registry row named that topic; "
                  "run `python3 -m tools.links.topics check`")
        if manifest_rows and not dry_run:
            linkmap.write_map(manifest_path, manifest)
        print(f"  links.tsv rows {'to update' if dry_run else 'updated'}: "
              f"{manifest_rows}")
        if chosen is None:
            forms_rows = phrase_forms.renamed(
                PHRASE_FORMS or str(layout.place(layer, "phrase-forms")), old, new, dry_run)
            print(f"  phrase-forms.tsv rows {'to update' if dry_run else 'updated'}: "
                  f"{forms_rows}")
        else:
            left = sum(1 for row in manifest
                       if row.kind in SPANISH_KINDS and engine_fold(row.topic) == key)
            print(f"  links.tsv and phrase-forms.tsv rows naming {old!r} stay "
                  f"({left} links.tsv rows): run `linkmap check` to move the ones "
                  f"whose English links {english!r}")
        # The verdict rows and the pairs of the renamed topic's lines move
        # with it, or each verdict is stale and its line unreviewed.
        for name, path, column in (
                ("player-sex-reviewed.tsv",
                 REVIEWED or str(layout.place(layer, "player-sex-reviewed")), 2),
                ("player-sex-pairs.tsv",
                 PAIRS or str(layout.place(layer, "player-sex-pairs")), 2)):
            moved = player_sex_review.renamed_topic(path, renamed_plugins, old, new, column,
                                                    dry_run, ids)
            print(f"  {name} rows {'to update' if dry_run else 'updated'}: {moved}")
        rehashed = player_sex.rehash_renamed(
            PAIRS or str(layout.place(layer, "player-sex-pairs")), dirs, old, new, dry_run,
            ids)
        print(f"  player-sex-pairs.tsv male hashes {'to update' if dry_run else 'updated'}: "
              f"{rehashed}")
        kept = renamed_keeps(layer, old, new, ids, english, dry_run)
        print(f"  keep rows {'to update' if dry_run else 'updated'}: {kept}")
        follow_mods(mod_maps, old, new, ids, english, dry_run)

    for master in sorted(masters):
        if case_only:
            # A stub for the old id would delete the renamed topic itself.
            break
        if not live_english_topic(master, key):
            continue
        if already_stubbed:
            continue
        dialogue_dirs = master_dialogue_dirs.get(master) or []
        if not dialogue_dirs:
            print(f"  warning: {old!r} is a live English Topic in {master} "
                  f"but no NN_Dialogue directory was found to stub it in")
            continue
        path = write_stub(dialogue_dirs[0], old, dry_run)
        print(f"  {'stub to write' if dry_run else 'wrote DELETED stub'} "
              f"-> {path} (English {master} Topic {old!r} would otherwise "
              f"stay live)")

    print(
        f"  Dialogue records: {total['dialogue']}, "
        f"AddTopic in result scripts: {total['script_text']}, "
        f"AddTopic in Script records: {total['script']}, "
        f"filter ids left alone: {total['filter_skipped']}, "
        f"files {'to write' if dry_run else 'written'}: {total['files']}"
    )
    if total["dialogue"] == 0:
        print("  warning: no Dialogue Topic record carried that id")


if __name__ == "__main__":
    main(sys.argv)
