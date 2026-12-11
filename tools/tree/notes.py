"""Record notes: who owns a `_note`, which records show it, and its pin.

A record's `_note` (DEC-0006) says why its translation is what it is,
where the English and the rules do not show it (plan/261022-1259/D6). The
note is pinned: `_note_pin` beside it is a hash of the English and Spanish
text of every record that shows the note, so an edit to any of them makes
the note stale until someone re-reads it. A line's copies show its note:
the female twin of a player-sex split, a speaker-sex copy and the four-way
chains of tools/tree/align.py#sex_copy_of. Only the chain's original line,
the one the walk of align.py#copy_source ends at, owns the note.

This module is the one model of that rule. The gate
(tools/checks/notes.py), the editor (tools/edit/notes.py), `just ctx` and
`batch` read it; it neither prints nor writes files.
"""
from __future__ import annotations

import collections
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass
import json
import mmap
import os
import re
from typing import Any

from tools.checks.player_sex import digest, unesc
from tools.tree import align, markers, shared
from tools.tree import english as english_dump
from tools.tree.literals import script_literals
from tools.tree.aligned import located, tree_root

NOTE = "_note"
PIN = "_note_pin"
# The most characters a note may hold (plan/261022-1259/I3).
LIMIT = 300
# The field of a record that holds a script, whose player-visible literals
# (tools/tree/literals.py) a pin covers beside the text fields.
SCRIPT_FIELDS = {"DialogueInfo": "script_text", "Script": "text"}
# A plugin file holds a note only when its bytes hold this, which both keys
# contain; far cheaper than parsing every file.
MARK = b'"_note'

Record = dict[str, Any]
# (type, lowercased id, lowercased topic): a record of one plugin file. The
# topic is empty but for a DialogueInfo, whose id is unique only inside it.
Key = tuple[str, str, str]


@dataclass(frozen=True)
class Row:
    """One field of the aligned table, as a pin reads it."""
    field: str
    en: str
    match: str
    sources: tuple[str, ...]


class English:
    """The English of the records a caller asks about.

    The text fields come from the aligned table. `own` says whether a
    record has English of its own rather than its sibling's (a "sex-copy"
    or "player-sex-copy" match), which decides where a chain starts, as
    `align.copy_source`'s `has_english` does. The aligned table holds no
    scripts, so `script` reads a result script or a Script record's text
    from the English master dumps, and only when a pin first asks: no
    record in the plugins may need one.
    """

    def __init__(self, rows: dict[Key, list[Row]], dumps: Sequence[str] = (),
                 ids: set[str] | None = None) -> None:
        self.rows = rows
        self.dumps = list(dumps)
        self.ids = ids
        self._scripts: dict[tuple[str, str], str] = {}
        self._maps: dict[str, Any] = {}
        self._held: dict[str, dict[str, list[Record]]] = {}

    @classmethod
    def read(cls, path: str | os.PathLike[str], ids: set[str],
             dumps: Sequence[str] = ()) -> English:
        """The rows of the lowercased `ids`, read from the table at `path`;
        `dumps` are the English master dumps in load order, for `script`.

        Splits only the lines whose id is wanted, so reading the few
        hundred records of the noted files costs a scan of the file."""
        rows: dict[Key, list[Row]] = collections.defaultdict(list)
        root = tree_root()  # a source in the tree is kept relative to it
        with open(path, encoding="utf-8", newline="") as stream:
            header = next(stream, "").rstrip("\n").split("\t")
            col = {name: n for n, name in enumerate(header)}
            if any(name not in col for name in ("type", "id", "field", "en")):
                raise ValueError(f"{path}: not an aligned table")
            for line in stream:
                parts = line.rstrip("\n").split("\t")
                if len(parts) < len(header) or parts[col["id"]].lower() not in ids:
                    continue
                get = lambda name: parts[col[name]] if name in col else ""  # noqa: E731
                sources: list[str] = json.loads(get("es_sources") or "[]")
                rows[(get("type"), get("id").lower(), get("topic").lower())].append(Row(
                    get("field"), unesc(get("en")), get("match"),
                    tuple(os.path.abspath(located(s, root)) for s in sources)))
        return cls(dict(rows), dumps, ids)

    def _of(self, key: Key, path: str) -> list[Row]:
        rows = self.rows.get(key, [])
        here = os.path.abspath(path)
        mine = [row for row in rows if here in row.sources]
        return mine or [row for row in rows if not row.sources]

    def holders(self, key: Key) -> list[str]:
        """Every plugin file the table says holds the record's Spanish."""
        return list(dict.fromkeys(s for row in self.rows.get(key, []) for s in row.sources))

    def own(self, key: Key, path: str) -> bool:
        return any(row.match not in align.COPY_MATCHES for row in self._of(key, path))

    def text(self, key: Key, field: str, path: str) -> str:
        """The field's English; "" when the table has none or two."""
        found = {row.en for row in self._of(key, path) if row.field == field}
        return found.pop() if len(found) == 1 else ""

    def script(self, rtype: str, rid: str) -> str:
        """The English script of a DialogueInfo or a Script record by id:
        the last dump that holds the id decides, and "" when none does or
        when that dump holds the id with two scripts (an INFO id Bethesda
        reused in two topics, as tools/edit/batch.py#english_scripts reads
        them).

        Only a handful of noted lines have script literals, so a dump is
        parsed only when a forked check already holds its parse; otherwise
        it is mapped once and searched for the id, and only the records
        that match are parsed (`dump_records`)."""
        key = (rtype, rid.lower())
        if key not in self._scripts:
            field = SCRIPT_FIELDS[rtype]
            found: str | None = None
            # The id as written, then in any case; an INFO id is digits and
            # a female twin's is in no master, so only a Script retries.
            for fold in (False, True) if rtype == "Script" else (False,):
                for dump in self.dumps:
                    values = {str(rec.get(field) or "")
                              for rec in self._dump_records(dump, rid, fold)
                              if rec.get("type") == rtype
                              and str(rec.get("id") or "").lower() == key[1]}
                    if values:
                        found = values.pop() if len(values) == 1 else ""
                if found is not None:
                    break
            self._scripts[key] = found or ""
        return self._scripts[key]

    def _dump_records(self, dump: str, rid: str, fold: bool) -> list[Record]:
        if dump in self._held or shared.holds(dump):
            # A forked check holds the parsed dump (tools/tree/shared.py):
            # index its scripts once instead of searching the bytes.
            if dump not in self._held:
                index: dict[str, list[Record]] = collections.defaultdict(list)
                for rec in english_dump.load(dump):
                    if rec.get("type") in SCRIPT_FIELDS:
                        index[str(rec.get("id") or "").lower()].append(rec)
                self._held[dump] = index
            return self._held[dump].get(rid.lower(), [])
        if dump not in self._maps:
            self._maps[dump] = None
            if os.path.exists(dump):
                with open(dump, "rb") as stream:
                    self._maps[dump] = mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ)
        data = self._maps[dump]
        return [] if data is None else dump_records(data, rid, fold)


def dump_records(data: Any, rid: str, fold: bool = False) -> list[Record]:
    """The top-level records of a tes3conv dump (bytes or a map of them)
    whose text holds the string `"id": "<rid>"`, as written or, with
    `fold`, in any case. tes3conv writes each record of the top-level list
    between a line "  {" and a line "  }"."""
    needle = b'"id": ' + json.dumps(rid, ensure_ascii=False).encode("utf-8")
    hits: Iterator[int]
    if fold:
        hits = (m.start() for m in re.finditer(re.escape(needle), data, re.I))
    else:
        def exact() -> Iterator[int]:
            at = data.find(needle)
            while at != -1:
                yield at
                at = data.find(needle, at + 1)
        hits = exact()
    out: list[Record] = []
    last = -1
    for at in hits:
        if at < last:
            continue
        start = data.rfind(b"\n  {\n", 0, at)
        end = data.find(b"\n  }", at)
        if start == -1 or end == -1:
            break
        out.append(json.loads(bytes(data[start + 1:end + 4]).decode("utf-8")))
        last = end
    return out


def keys(records: list[Record]) -> list[Key]:
    """Each record's key, the topic being the Dialogue the file opened last."""
    out: list[Key] = []
    topic = ""
    for rec in records:
        rtype = str(rec.get("type") or "")
        if rtype == "Dialogue":
            topic = str(rec.get("id") or "")
        rid = str(rec.get("id") or rec.get("effect_id") or rec.get("skill_id") or "")
        out.append((rtype, rid.lower(), topic.lower() if rtype == "DialogueInfo" else ""))
    return out


def owners(records: list[Record], path: str, english: English) -> list[int]:
    """For each record of one plugin file, the position of the record that
    owns its note: itself, or for a copy the line its chain starts at."""
    found = list(range(len(records)))
    ks = keys(records)
    # copy_source looks a line up by (topic index, lowercased id); each
    # topic of the file gets its own index.
    topics: dict[str, int] = {}
    infos: dict[tuple[int, str], Record] = {}
    where: dict[tuple[int, str], int] = {}
    for pos, rec in enumerate(records):
        if ks[pos][0] == "DialogueInfo" and not align.deleted(rec):
            ti = topics.setdefault(ks[pos][2], len(topics))
            infos[(ti, ks[pos][1])] = rec
            where[(ti, ks[pos][1])] = pos
    for (ti, _rid), pos in where.items():
        topic = ks[pos][2]
        if english.own(ks[pos], path):
            continue
        sibling, _how = align.copy_source(
            records[pos], ti, infos,
            lambda iid: english.own(("DialogueInfo", iid.lower(), topic), path))
        if sibling is not None:
            found[pos] = where.get((ti, sibling.lower()), pos)
    return found


def first_copy(paths: Iterable[str], dirs: Sequence[str | os.PathLike[str]]) -> str:
    """Which of the files holding one record (one per plugin) owns its
    note: the one in the plugin that loads first, in `dirs` order. A later
    plugin's copy carries the same Spanish (DEC-0011), so it shows the
    first one's note and holds none of its own; the first given wins a tie."""
    roots = [os.path.join(os.path.abspath(d), "") for d in dirs]

    def rank(path: str) -> int:
        full = os.path.abspath(path)
        return next((n for n, root in enumerate(roots) if full.startswith(root)), len(roots))
    return min(paths, key=rank)


def members(found: list[int], owner: int) -> list[int]:
    """The positions that show the note of `owner`, the owner first."""
    return [owner] + [pos for pos, o in enumerate(found) if o == owner and pos != owner]


def shown_literals(rec: Record) -> list[str]:
    """The player-visible literals of a record's script (Choice labels,
    MessageBox text, Say subtitles), the ones the spell, typography and
    variety checks read; [] for a record with no script."""
    field = SCRIPT_FIELDS.get(str(rec.get("type") or ""))
    return script_literals(str(rec.get(field) or "")) if field else []


def pin(records: list[Record], shown: list[int], path: str, english: English) -> str:
    """The hash of the English and Spanish text of the records at `shown`:
    their text fields and, for a script that shows the player any literal,
    its literals and those of its English script. A dialogue line's text
    counts as the game shows it, so a marker the engine parses is no edit
    (TOOL-0804)."""
    ks = keys(records)
    out: list[Any] = []
    for pos in shown:
        rec = records[pos]
        member: list[Any] = [ks[pos][0], ks[pos][1],
                             [[field, english.text(ks[pos], field, path),
                               markers.shown_as(es, (rec.get("data") or {}).get("dialogue_type"),
                                                rec.get("quest_state"))
                               if ks[pos][0] == "DialogueInfo" and field == "text" else es]
                              for field, es in align.texts(rec)]]
        literals = shown_literals(rec)
        if literals:
            member.append([script_literals(english.script(ks[pos][0], ks[pos][1])),
                           literals])
        out.append(member)
    return digest(out)


def plugin_files(dirs: Iterable[str | os.PathLike[str]]) -> Iterator[str]:
    """Every plugin file under the directories, in align.py's reading order."""
    for d in dirs:
        for entry in sorted(os.listdir(d)):
            p = os.path.join(d, entry)
            if os.path.isdir(p):
                for name in sorted(os.listdir(p)):
                    if name.endswith(".json"):
                        yield os.path.join(p, name)
            elif entry.endswith(".json"):
                yield p


def noted_files(dirs: Iterable[str | os.PathLike[str]]) -> Iterator[tuple[str, list[Record]]]:
    """(path, records) of each plugin file that holds a note or a pin."""
    for path in plugin_files(dirs):
        if shared.holds(path):
            # A forked check holds the parse already (tools/tree/shared.py):
            # looking through it beats reading thousands of files.
            records = shared.parsed(path)
            if any(NOTE in rec or PIN in rec for rec in records):
                yield path, records
            continue
        with open(path, "rb") as stream:
            if MARK not in stream.read():
                continue
        yield path, shared.parsed(path)


def file_ids(records: list[Record]) -> set[str]:
    """The lowercased ids of a file's records, for `English.read`."""
    return {k[1] for k in keys(records)}


def notes_shown(wanted: Sequence[tuple[Record, str, str | None]],
                aligned: str | os.PathLike[str]) -> list[tuple[str, str] | None]:
    """For each (record, the file it was read from, its topic): (the
    owner's id, its note) of the note it shows, or None.

    Only a DialogueInfo can be a copy, so only its file is parsed, once per
    file that holds a note, and the aligned table is read once for all of
    them: a batch asks for thousands of lines."""
    files: dict[str, list[Record] | None] = {}
    for rec, path, _topic in wanted:
        if rec.get("type") == "DialogueInfo" and path not in files:
            with open(path, "rb") as stream:
                data = stream.read()
            files[path] = json.loads(data.decode("utf-8")) if MARK in data else None
    noted = {path: records for path, records in files.items() if records is not None}
    ids: set[str] = set()
    for records in noted.values():
        ids |= file_ids(records)
    english = English.read(aligned, ids) if noted and os.path.exists(aligned) \
        else English({})
    found = {path: (keys(records), owners(records, path, english))
             for path, records in noted.items()}
    out: list[tuple[str, str] | None] = []
    for rec, path, topic in wanted:
        if rec.get("type") != "DialogueInfo":
            note = rec.get(NOTE)
            out.append((str(rec.get("id") or ""), note)
                       if isinstance(note, str) and note else None)
            continue
        if path not in found:
            out.append(None)
            continue
        ks, owner_of = found[path]
        want = ("DialogueInfo", str(rec.get("id") or "").lower(), str(topic or "").lower())
        pos = next((p for p, k in enumerate(ks) if k == want), None)
        owner = noted[path][owner_of[pos]] if pos is not None else {}
        note = owner.get(NOTE)
        out.append((str(owner.get("id") or ""), note)
                   if isinstance(note, str) and note else None)
    return out


def text_problem(note: Any) -> str:
    """What makes `note` no note a record may carry, or ""."""
    if not isinstance(note, str) or not note.strip():
        return "the note is empty or not a string"
    if len(note) > LIMIT:
        return f"the note is {len(note)} characters, over {LIMIT}"
    return ""


def read_records(path: str) -> list[Record]:
    """A plugin file's records, parsed afresh for an edit."""
    with open(path, encoding="utf-8") as f:
        records: list[Record] = json.load(f)
    return records


def write_records(path: str, records: list[Record]) -> None:
    """Write a plugin file as split.py and batch.py do."""
    with open(path, "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2, ensure_ascii=False)
        f.write("\n")
