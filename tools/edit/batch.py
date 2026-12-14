#!/usr/bin/env python3
"""Round-trip batches of a layer's Spanish text out of its plugins and back.

Usage:
    python3 -m tools.edit.batch extract <report.tsv> <out.json> [<src_dir>...]
             [--layer <id>] [--types Type,Type] [--limit N] [--chunk N]
             [--ids ids.txt] [--aligned <tsv>] [--lexicon <tsv>]...
             [--skip <ids.txt>]... [--no-context]

        The source directories, the aligned table, the word lists, the
        record lists and the manifest default to the layer's (tools/layout.py):
        its own plugin directories and ini text, and so on.

        <report.tsv> is what `just variety` writes (type, id, field, category,
        match, snippet). Hits are grouped by (type, id, field) and written as
        a JSON list, one object per group:

            {"type", "id", "field", "en", "es", "flags": ["category:match"],
             "protect": [...], "twins": [{"id", "topic", "es"}], "meta": {...}}

        "es" is the field's current Spanish text in the plugins. `meta.copies` says
        how many plugin files hold the id when more than one does, and
        `meta.copies_disagree` that their text differs; `meta.copy_texts`
        retains each distinct value. The copy carrying
        the reported hits is the one shown, and `apply` overwrites them all
        (DEC-0011). "en" is the English of the same field from
        the layer's aligned table (`just align` writes it), empty when the aligner
        does not cover the field, which it does not for a record whose id
        differs between the English and Spanish plugins. "flags"
        lists the distinct "category:match" pairs the report holds for the
        group, in the order they occur in the text.

        "protect" lists the Dialogue topic ids and cell names (as the game
        shows them, TOOL-0632) that occur in
        "es" whole-word: engine identifiers the rewrite has to keep verbatim
        or the hyperlink and the map break (see protect.py); it is empty for
        a script, whose literals are never hyperlinked. For the text
        of a spoken line (a Topic, Greeting or Persuasion DialogueInfo,
        `linkmap.is_spoken`) it lists the Cell names only, and the item
        carries "links" instead: the line's links.tsv rows, its
        speaker-sex sibling's included (`linkmap.links_object`),

            {"link": [topic_es], "en": [[topic_en, kind, note]]}

        A "link" topic must still link after the rewrite, in any wording.
        "unprotect" appears only when the report
        row's category is "stray:<topic_es>" (tools/links/topic_graph.py): the
        rewrite is there to take that link away (TOOL-0325). "twins" lists
        the other DialogueInfo entries whose English is the very same, with
        their current Spanish, so the same line does not drift apart in two
        places; both are empty lists when there is nothing to say. A half of
        a line split by player sex carries "pair" ({"half", "other_id",
        "other_es"}, DEC-0388): the other half's same field (its result
        script for a script item) must follow an edit, or the `player-sex`
        gate fails. A DialogueInfo script item's "en" is the English result
        script (of the male line, for a twin), and a Script item's the
        English Script's text (tools/tree/notes.py#English.script), read
        from the English master dumps (`--english`), since the aligned table
        holds no scripts. `apply` refuses an explicit link
        `@form#` new to any text but a spoken line's or a journal entry's
        body, and one that opens no live topic: its form needs a
        phrase-forms row unless it is a topic id in some A to Z case
        (`marker_problems`, the rule tools/links/phrase_forms.py#check
        holds every layer to).

        A DialogueInfo item also carries "context": what `tools/edit/ctx.py`
        shows about the line beyond the fields above, computed by its
        `dialogue_context` -- the speaker line, the readable filters, for a
        spoken line its audience (who hears it in each shipped build, and
        whether the builds differ, tools/checks/audience.py#heard_line), the
        result script, the neighbouring lines, the candidate English lines
        when "en" is empty, and the names of the journals the filters name.
        ctx's topic line is left out, since "meta" has it. Each named journal
        is written once, by name, to the sidecar <out stem>.journals.json
        beside the batch file (and beside each chunk), only when an item
        names one. A Book or any other record gets no "context": ctx shows
        it nothing the item lacks. --no-context leaves it out. `apply` never
        reads it (TOOL-0327).

        "record_note" ({"owner", "note"}) is the note the record shows, its
        own or, for a copy of a line, its owner's (tools/tree/notes.py);
        "term_reasons" lists each term whose matching accepts "en", with its
        rationale and rejected forms (tools/terms/glossary.py#term_reasons).
        "reasons" holds the record's errata rows, pfp-leads rows, keep rows
        and the DEC-/TOOL- entries its note and those rows cite
        (tools/tree/reasons.py#bundle), as ctx shows them.
        All three are read-only context, present only when not empty.

        "meta" carries what a
        translator needs to judge register: for DialogueInfo the speaker,
        race, class, faction and cell, the Dialogue topic the entry lives
        under and its dialogue_type; for Book the item name. "meta.topic"
        is also part of the record's identity -- see `apply` -- so an item
        keeps it. "meta.quest_state" carries the record's quest state, so
        that both halves can tell a quest name, whose text the engine never
        hyperlinks (protect.links_text), from a journal entry body.

        A translation layer's batches support core only. Extraction refuses
        non-core alignment rows and marks items with core layer and scope.
        Apply refuses non-core item metadata; legacy items default to core.
        With a mod layer's --layer, extract and apply are
        tools/mods/batch.py's: <report.tsv> is a strings list
        (tools/mods/strings.py) and apply writes the layer's store.

        Script literals are reported by variety.py as "<field>:script"
        (DialogueInfo result scripts as "script_text:script", Script records
        as "text:script"). They are grouped under the bare field name and
        carry the whole script as "es", because a MessageBox literal cannot
        be edited out of its script; only the literals are rescanned.

        A report row's DialogueInfo id may name its topic, `<id>@<topic>`
        (case-insensitive), as the player-sex tools do: the row then selects
        that topic's line only. A bare id selects the line in every topic,
        since Bethesda reused a few INFO ids in two topics. A row naming a
        topic that holds no such line is reported missing.

        Records the layer's `spell-nofix` and `variety-keep` lists name are
        skipped, and so is the female twin of a male line they name
        (align.listed_key). So is a female twin whose pair the layer's
        `player-sex-pairs` table (`--pairs`) already holds accepted, when
        every row of its item is a player-sex scan row
        (tools/checks/player_sex.py#REPORT_CATEGORY): a run takes only the
        drafts it split, never a twin an earlier run accepted in another
        topic of a reused id. The count is printed.
        A row of any other pass still takes an accepted twin: a variety
        or prose pass edits them too.
        --types keeps only those record types, --ids only the "Type:id" (or
        "DialogueInfo:<id>@<topic>") lines of a file, --limit caps the number
        of groups, and --chunk N also writes out.000.json, out.001.json ... of
        N groups each (on a mod layer, at most N items each, and a chunk also
        stops at a size budget: tools/mods/batch.py#packed). On a mod layer,
        --together <tsv> of (group, English) rows keeps each group's items
        together in one chunk (TOOL-0668).

    python3 -m tools.edit.batch apply <batch.json> [<src_dir>...] [--layer <id>]
             [--dry-run] [--force] [--map <tsv>] [--aligned <tsv>] [--topics <tsv>]
             [--skip <ids.txt>]... [--allow-protected <id>]... [--pairs <tsv>]
             [--from-finish]

        <batch.json> is a list of {"type", "id", "field", "es_new", "note"?,
        "rationale"?, "links_new"?, "unprotect"?, "player_sex"?}.

        "note" is the run's control channel ("keeps", "unsplit:") and is
        never written to a record. "rationale" is the record's durable
        note: apply writes it as the `_note` of the line's owner, pinned to
        the text the batch leaves, and "" drops the note
        (`note_changes`). An item that changes a line whose note stands and
        returns no rationale is refused, even with --force.

        "player_sex" is a batch verifier's verdict on a spoken line
        (.claude/workflows/translate-batches.js). Only `just run finish`
        writes it to the verdict table, since only it knows the run's
        disputes (tools/runs/run_loop.py#verdict_lines). So a real apply of a
        file in which any item carries one is refused, even with --force,
        and the message names the `just run finish` command; `finish` passes
        --from-finish. A dry run is never refused for it.
        Every plugin copy of the record has the field set to "es_new", so the
        copies keep agreeing (DEC-0011).

        A DialogueInfo is addressed by its topic as well as its id, taken
        from the item's "meta.topic" (which `extract` writes): Bethesda
        reused a handful of vanilla INFO ids in two topics, and tes3conv
        keys an INFO inside its DIAL group, so the id alone names two
        different records. Without a meta.topic the id is looked up on its
        own, which is refused when it is one of the reused ones.
        Identity and scope errors refuse the whole batch even with --force.

        The whole batch is checked before anything is written, and refused
        (exit 1) if any item fails, unless --force:

          * es_new is a non-empty string (an item equal to the current text
            is reported as a no-op, not a failure);
          * the %Placeholders in es_new are the same multiset as in es,
            case aside (tools/checks/typography.py#placeholders);
          * the book tags of tools/checks/typography.py#MARKUP and the \\r\\n
            breaks are as many as in es (a difference of one or two is a
            warning, more is a failure);
          * for a spoken line, its links agree with links.tsv after the
            batch (`linkmap.check_rewrites`, the engine model and rules 1-4
            of `linkmap check`, walked over every line that shares a row
            with a rewritten one): every `link` topic still links, and
            every link the new text makes is a `link` topic, marked as
            many times as its row's count says (rule M). The item
            declares what is new in "links_new", {"link": [topic | [topic,
            note]], "en": [[English topic, "en-drop" | "en-accident",
            note]], "count": {topic: markers}}, and each declared row
            must be one the new text makes. A `link` the line already has,
            given a note, takes the note, and given a count, the count; an
            `en` row needs an English
            topic topics.tsv pairs and no `link` of the line that carries
            it. An item that keeps the text may still declare rows.
            "unprotect" names the line's own `link` rows the item removes;
          * for any other hyperlinked text (a journal entry body), every
            Dialogue topic id that occurs in es whole-word still occurs in
            es_new -- except the ids the item's "unprotect" list names;
          * tools/checks/variety.py finds no hit left in es_new, unless the
            item's "note" keeps the hits in the variety brief's form,
            "keeps archaic register: <why>" (`VARIETY_KEEP`); a record the
            layer's `variety-keep` list names keeps its archaic register
            (tools/checks/variety.py#KEPT);
          * no player-sex pair is left with its twin saying what its male
            line says, unless a half's note starts "unsplit:" or
            "identical:" or the pair row (`--pairs`) is excused
            (`twin_identical_fails`);
          * es_new glues no new letters to a placeholder ("%PCRaces",
            tools/checks/typography.py#glued).

        Unbalanced ¿? or ¡! in es_new that were balanced in es are a warning.

        An item whose record the layer's `spell-nofix` or `variety-keep`
        list names (or `--skip` lists), a female twin through its male
        line's row (align.listed_key), refuses the whole batch, even with
        --force: no script edits such a record. The owner approves one
        record at a time with `--allow-protected <id>`, the item's id as
        written (a twin's `<id>F`); an allowed id that no item edits as a
        protected record refuses the batch too, so a stale permission does
        not linger in a command (as `player_sex split` does, TOOL-0412).

        On success links.tsv is rewritten in the same run, through
        `linkmap.write_map`: the "links_new" rows are added, the removed
        `link` rows are dropped, and so is an en-* row of the line whose English topic a
        new `link` row carries (paired through topics.tsv). Each change is
        printed as "links.tsv: - <row>" or "+ <row>". A missing links.tsv
        or aligned.tsv refuses a batch with a spoken line. `apply` never
        writes the en-* row a removed English link needs: it cannot know
        the English topic without the masters, so `linkmap check` reports it
        as `not-carried` and the row is written by hand.

        --dry-run runs the checks and prints the row changes and a unified
        diff per item without writing. Files are rewritten in split.py's
        format, so an untouched record produces no diff. On the command
        line it first takes a dry-run slot, and waits while the machine's
        slots are all taken (tools/edit/slots.py; `apply-each` takes none).

    python3 -m tools.edit.batch apply-each <batch.json>... [--layer <id>]
             [--dry-run] [--from-finish] [--force-file <batch.json>]...

        `apply` of each file in turn, in one process, as `just run finish`
        runs it: each file's output, stdout and stderr together, between a
        line "batch apply-each: begin <file>" and a line "batch apply-each:
        end <file> exit <code>" (`SECTION`). On a mod layer the parent's
        maps and the English source load once, and the layer's own state
        again only after a file that wrote (tools/mods/batch.py#Session),
        so each file is judged against the files as separate runs would
        see them. A real apply on core stops at the first file that fails.
        On a mod layer it judges every file against the state before any
        write and writes none if one fails; else it writes the files that
        touch no other file's records, strings or table keys in one go,
        then applies the rest one by one, stopping at a failure
        (`apply_all`, TOOL-0690). Its cell batches, in a dry run as in a
        real one's judging, are each judged against the rows the ones
        before would leave (TOOL-0694). On a mod layer each file's copies
        of an English line are also held against every other file's and
        the layer's (tools/mods/copies.py, TOOL-0733). --force-file passes
        --force for that file alone. Outside the sections it prints only `progress`
        lines, on stderr, one per file judged or applied (TOOL-0732).
"""

from __future__ import annotations

import argparse
import collections
import contextlib
import difflib
import functools
import io
import json
import os
import re
import sys
import time
from collections.abc import Callable, Iterable, Mapping, Sequence
from typing import TYPE_CHECKING, Any, TypeAlias, TypedDict

from tools.tree import align  # noqa: E402
from tools.tree import cell_names
from tools.tree import cell_table
from tools.edit import ctx  # noqa: E402
from tools.edit import slots
from tools.tree import markers
from tools.tree import protect  # noqa: E402
from tools.checks import spell  # noqa: E402
from tools.checks import typography  # noqa: E402
from tools.checks import variety  # noqa: E402
from tools.tree.aligned import read_aligned as aligned_rows, said_english  # noqa: E402

from tools.layout import LayoutError, tree  # noqa: E402
from tools.layout import tree as layout_tree  # extract's `tree` is ctx's Src
from tools.links import linkmap  # noqa: E402
from tools.links import markup  # noqa: E402
from tools.links import phrase_forms
from tools.links import topic_graph  # noqa: E402
from tools.checks import player_sex  # noqa: E402
from tools.terms import glossary  # noqa: E402
from tools.tree import notes  # noqa: E402
from tools.tree import reasons as record_reasons  # extract names term reasons `reasons`

if TYPE_CHECKING:  # the builds load only when a context asks who hears a line
    from tools.checks import audience
    from tools.mods import batch as mod_batch_type

# The placeholder tokens and book tags are the `typography` gate's
# (tools/checks/typography.py#TOKEN, #MARKUP), so the apply and the commit
# check agree; the apply also counts line breaks, with slack.
MARKUP = {
    **typography.MARKUP,
    "\\r\\n": re.compile(r"\r\n|\\r\\n"),
}
MARKUP_SLACK = 2  # tag-count difference still reported as a warning
# The one note form that keeps variety hits in es_new
# (docs/briefs/20260904-variety-brief.md): "keeps archaic register: <why>",
# at the note's start or a sentence's. Any other "keeps" note (a twin's
# wording, a link) keeps something else and leaves the gate on.
VARIETY_KEEP = re.compile(r"(?:^|[.;]\s+)keeps archaic register:", re.IGNORECASE)

FIELD_RE = re.compile(r"^([A-Za-z_]+)(?:\[(\d+)\])?$")

# Fields whose value is an identifier the engine matches on: a topic rename
# goes through rename_topic.py and a cell's shown name is a cell-names.tsv
# row (DEC-0634), never a record edit: a mod layer's `cells` batch writes
# the row (tools/mods/cells.py).
ID_FIELDS = {"id"}

FieldIdentity: TypeAlias = tuple[str, str, str, str]
DialogueIdentity: TypeAlias = tuple[str, str]
EnglishIndex: TypeAlias = dict[FieldIdentity, str]
TwinGroups: TypeAlias = dict[str, list[DialogueIdentity]]


class Twin(TypedDict):
    id: str
    topic: str
    es: str


# --- src ------------------------------------------------------------------

def load_src(dirs):
    """Yield (path, topic, record) over the plugin directories, in align.py's reading order.

    `topic` is the id of the Dialogue record the file opened with, so a
    DialogueInfo can be addressed by (type, id, topic). Its id alone does
    not name one record: Bethesda reused a few vanilla INFO ids in two
    topics, and tes3conv keys an INFO inside its DIAL group.
    """
    for d in dirs:
        for entry in sorted(os.listdir(d)):
            p = os.path.join(d, entry)
            if os.path.isdir(p):
                for name in sorted(os.listdir(p)):
                    if name.endswith(".json"):
                        yield from read_records(os.path.join(p, name))
            elif entry.endswith(".json"):
                yield from read_records(p)


def read_records(path):
    """(path, topic, record) for one file, tracking the Dialogue it opens."""
    topic = None
    with open(path, encoding="utf-8") as f:
        for rec in json.load(f):
            if rec.get("type") == "Dialogue":
                topic = rec.get("id")
            yield path, topic, rec


def rec_key(rec):
    """(type, lowercased id) the way spell.location names a record."""
    loc = spell.location(rec)
    rtype, _, rid = loc.partition(":")
    return rtype, rid.lower()


def full_key(rec, topic):
    """(type, lowercased id, lowercased topic) -- the record's identity.

    The topic is empty for everything but a DialogueInfo, whose id is only
    unique inside its topic (see `load_src`).
    """
    rtype, rid = rec_key(rec)
    return rtype, rid, str(topic or "").lower() if rtype == "DialogueInfo" else ""


def base_field(field):
    """The record field a report row names ("script_text:script" -> ...)."""
    return field.split(":", 1)[0]


def get_field(rec, field):
    m = FIELD_RE.match(field)
    if not m:
        return None
    name, idx = m.group(1), m.group(2)
    v = rec.get(name)
    if idx is not None:
        i = int(idx)
        if isinstance(v, list) and i < len(v) and isinstance(v[i], str):
            return v[i]
        return None
    if name == "value":  # GameSetting
        if isinstance(v, dict) and v.get("type") == "String":
            return v["data"]
        return None
    return v if isinstance(v, str) else None


def set_field(rec, field, text):
    """Write `text` into the field; True when the record actually had it."""
    m = FIELD_RE.match(field)
    if not m:
        return False
    name, idx = m.group(1), m.group(2)
    v = rec.get(name)
    if idx is not None:
        i = int(idx)
        if isinstance(v, list) and i < len(v) and isinstance(v[i], str):
            v[i] = text
            return True
        return False
    if name == "value":
        if isinstance(v, dict) and v.get("type") == "String":
            v["data"] = text
            return True
        return False
    if isinstance(v, str):
        rec[name] = text
        return True
    return False


def is_script(rtype, field):
    """True for a field holding a script (Script.text, *.script_text)."""
    return base_field(field) == "script_text" or (
        rtype == "Script" and base_field(field) == "text")


def scan_texts(rtype, field, text):
    """The pieces of a field that variety.py actually scans.

    A script field is only scanned inside its player-visible literals (the
    MessageBox/Choice arguments and the Say subtitle), so a batch is not
    failed by a variable name or a sound path that looks peninsular.
    """
    if is_script(rtype, field):
        return spell.script_literals(text)
    # A dialogue line shows an explicit link `@form#` as its form.
    return [markers.shown(text) if rtype == "DialogueInfo" else text]


# --- aligned.tsv ----------------------------------------------------------

def unesc(s):
    """Undo align.esc: \\n, \\r, \\t and \\\\ back to their characters."""
    out, i = [], 0
    while i < len(s):
        c = s[i]
        if c == "\\" and i + 1 < len(s):
            out.append({"n": "\n", "r": "\r", "t": "\t",
                        "\\": "\\"}.get(s[i + 1], "\\" + s[i + 1]))
            i += 2
        else:
            out.append(c)
            i += 1
    return "".join(out)


def read_aligned(path: str | os.PathLike[str]) -> EnglishIndex:
    """(type, id, field, topic) -> unambiguous core English text."""
    if not os.path.exists(path):
        sys.exit(f"batch: {path} is missing; run `just align` first")
    out: EnglishIndex = {}
    for row in aligned_rows(path, core_only=True):
        key = (row["type"], row["id"].lower(), row["field"],
               row["topic"].lower())
        # A line translates what its recording says (tools/tree/said.py).
        en = unesc(said_english(row))
        if key in out and out[key] != en:
            raise ValueError(f"batch: conflicting English copies for {key}")
        out[key] = en
    return out


def english(aligned: Mapping[FieldIdentity, str], rtype: str, rid: str,
            field: str, topic: str | None) -> str:
    """The English of one field, by topic where the table knows it."""
    key = (rtype, rid.lower(), field, str(topic or "").lower())
    if key in aligned:
        return aligned[key]
    candidates = {k: en for k, en in aligned.items() if k[:3] == key[:3]}
    if topic:
        # A legacy table with no topics can serve a single record; a table
        # with explicit topics must never lend another topic's English.
        return candidates.get((*key[:3], ""), "") if len(candidates) == 1 else ""
    if len(candidates) > 1:
        raise ValueError(f"batch: ambiguous English topic for {rtype}:{rid} {field}")
    return next(iter(candidates.values()), "")


def english_twins(aligned: Mapping[FieldIdentity, str]) -> TwinGroups:
    """English dialogue line -> (id, topic) identities that share it."""
    groups: TwinGroups = {}
    for (rtype, rid, field, topic), en in aligned.items():
        if rtype == "DialogueInfo" and field == "text" and topic and en.strip():
            groups.setdefault(en, []).append((rid, topic))
    return {k: v for k, v in groups.items() if len(v) > 1}


def twins_of(rtype: str, rid: str, topic: str | None, en: str,
             groups: Mapping[str, Sequence[DialogueIdentity]],
             said: Mapping[DialogueIdentity, Sequence[str]],
             ids: Mapping[DialogueIdentity, str] | None = None) -> list[Twin]:
    """Other entries with the same English, keeping topic and copy identity.

    The groups key ids lowercased; `ids` gives each its stored spelling, so
    a female twin shows as "<M>F", not "<M>f".
    """
    if rtype != "DialogueInfo" or not en.strip():
        return []
    out: list[Twin] = []
    for other, other_topic in groups.get(en, ()):
        if (other, other_topic) == (rid.lower(), str(topic or "").lower()):
            continue
        shown = (ids or {}).get((other, other_topic), other)
        for es in said.get((other, other_topic), [""]):
            out.append({"id": shown, "topic": other_topic, "es": es})
    return out


def read_ids(path):
    ids = set()
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.split("#", 1)[0].strip()
            if line:
                ids.add(line.lower())
    return ids


# --- extract --------------------------------------------------------------

def split_topic(rtype: str, rid: str) -> tuple[str, str]:
    """(id, lowercased topic) of a DialogueInfo id written `<id>@<topic>`;
    any other id has no topic."""
    if rtype == "DialogueInfo" and "@" in rid:
        iid, _at, topic = rid.partition("@")
        return iid.strip(), topic.strip().lower()
    return rid, ""


def read_report(path):
    """(type, id, field, topic) -> [(category, match)] in report order; the
    id is lowercased, and the topic is the one an `<id>@<topic>` row names,
    lowercased, else ""."""
    groups = collections.OrderedDict()
    with open(path, encoding="utf-8") as f:
        header = next(f, "").rstrip("\n").split("\t")
        if header[:3] != ["type", "id", "field"]:
            sys.exit(f"batch: {path} is not a variety.py report")
        for line in f:
            row = line.rstrip("\n").split("\t")
            if len(row) < 5:
                continue
            rid, topic = split_topic(row[0], row[1])
            key = (row[0], rid.lower(), base_field(row[2]), topic)
            groups.setdefault(key, []).append((row[3], row[4]))
    return groups


def order_flags(pairs, es, rtype, field, lexicon):
    """"category:match" strings, deduped, in the order they occur in `es`."""
    pos = {}
    off = 0
    for piece in scan_texts(rtype, field, es):
        for a, _, word, cat in variety.hits(piece, lexicon):
            pos.setdefault((cat, word), off + a)
        off += len(piece)
    seen, ordered = set(), []
    for i, pair in enumerate(pairs):
        if pair in seen:
            continue
        seen.add(pair)
        # Pairs the rescan does not place keep their report order, after
        # everything it did place.
        ordered.append((pos.get(pair, len(es) + i), pair))
    ordered.sort(key=lambda x: x[0])
    return [f"{cat}:{match}" for _, (cat, match) in ordered]


STRAY_CATEGORY = "stray:"


def unprotected(pairs: Sequence[tuple[str, str]]) -> list[str]:
    """The topic ids a "stray:<topic_es>" report row lets this item lose.

    `topic_graph.py` reports a stray link -- a topic the Spanish line
    hyperlinks and the English line never did -- and the rewrite exists to
    remove it, so the link check has to be told which ids may go. On a
    spoken line the ids come from links.tsv and an unprotected id
    removes the line's own `link` row (TOOL-0325); on any other text
    every other id in the text stays protected as before.
    """
    seen: dict[str, None] = {}
    for category, _match in pairs:
        if category.startswith(STRAY_CATEGORY):
            topic = category[len(STRAY_CATEGORY):].strip()
            if topic:
                seen.setdefault(topic, None)
    return list(seen)


def is_line(rtype: str, field: str, rec: Mapping[str, Any]) -> bool:
    """True for the text of a spoken line, whose links links.tsv declares.

    The record's own dialogue_type decides, as in `link_kind`.
    """
    return base_field(field) == "text" and linkmap.is_spoken(
        rtype, (rec.get("data") or {}).get("dialogue_type"))


def read_manifest(path: str) -> list[linkmap.Row]:
    """links.tsv's rows. A spoken line is checked against them, so a
    missing manifest refuses the batch instead of declaring nothing."""
    if not os.path.exists(path):
        raise ValueError(f"batch: {path} is missing; spoken lines are "
                         "checked against the hyperlink manifest")
    return linkmap.read_map(path)


def english_scripts(dumps: Sequence[str]) -> dict[str, str]:
    """Lowercased DialogueInfo id -> its English result script, from the
    English master dumps in load order (a later master's copy wins). An id
    Bethesda reused with two different scripts maps to "": no guess.

    The aligned table holds no scripts and does not grow a field that only
    script items need; `extract` reads the dumps only when a batch holds
    such an item. A script is never link-checked (`check_item`), so a
    writer needs no `unprotect` for a Choice label: listing its topics there
    would still tell the writer the label links, which it does not."""
    by_topic: dict[str, dict[str, str]] = {}
    for path in dumps:
        if not os.path.exists(path):
            continue
        topic = ""
        for rec in align.read_json(path):
            if rec.get("type") == "Dialogue":
                topic = str(rec.get("id") or "").lower()
            elif rec.get("type") == "DialogueInfo":
                by_topic.setdefault(str(rec.get("id") or "").lower(), {})[topic] = \
                    str(rec.get("script_text") or "")
    out: dict[str, str] = {}
    for rid, found in by_topic.items():
        values = set(found.values())
        out[rid] = values.pop() if len(values) == 1 else ""
    return out


def accepted_twins(path: str) -> set[tuple[str, str, str]]:
    """(plugin, lowercased male id, lowercased dialogue) of every accepted
    row of a player-sex pair table; the dialogue is "" for an id in one
    topic. A missing table has none."""
    return {(row.plugin, row.male_id.lower(), row.dialogue.lower())
            for row in player_sex.read_table(path).rows if row.state == player_sex.ACCEPTED}


def plugin_of(path: str) -> str:
    """The plugin directory of a dialogue file (<plugin>/<group>/<file>.json)."""
    return os.path.basename(os.path.dirname(os.path.dirname(path)))


def meta_for(rec, topic, topic_type, copies, shown: dict[str, str] | None = None):
    """An item's speaker conditions. "cell" is the master's English name
    (DEC-0634); "cell_shown" the name the player sees, from `shown`
    (`tools/tree/cell_table.py#shown_by_key`), when it differs."""
    meta = {}
    if rec.get("type") == "DialogueInfo":
        for key, src in (("speaker", "speaker_id"), ("race", "speaker_race"),
                         ("class", "speaker_class"),
                         ("faction", "speaker_faction"),
                         ("cell", "speaker_cell")):
            if rec.get(src):
                meta[key] = rec[src]
        spanish = (shown or {}).get(str(meta.get("cell", "")).lower())
        if spanish and spanish != meta.get("cell"):
            meta["cell_shown"] = spanish
        if topic:
            meta["topic"] = topic
        dtype = topic_type or (rec.get("data") or {}).get("dialogue_type")
        if dtype:
            meta["dialogue_type"] = dtype
        # A quest name is never hyperlinked, so `apply` has to know one.
        if rec.get("quest_state"):
            meta["quest_state"] = rec["quest_state"]
    elif rec.get("type") == "Book":
        if rec.get("name"):
            meta["name"] = rec["name"]
    if copies > 1:
        meta["copies"] = copies
    return meta


def bundle(found: ctx.DialogueContext) -> dict[str, Any]:
    """The part of ctx's dialogue sections an item does not already hold.

    `meta` carries the topic and its dialogue_type, so ctx's `topic` line is
    left out; everything else is kept as ctx computes it (TOOL-0327).
    """
    return {k: v for k, v in found.items() if k != "topic"}


def layer_hearing(args: argparse.Namespace,
                  lines: set[tuple[str, str]]) -> audience.Hearing | None:
    """Who hears `lines` (topic, id, lower case) in each shipped build,
    or None when the batch reads other directories than the layer's
    plugins, which the builds are made of."""
    layout = tree()
    own = {os.path.realpath(d) for d in layout.plugin_dirs(args.layer)}
    if not own <= {os.path.realpath(d) for d in args.src_dirs}:
        return None
    return hearing_of(args.layer, lines)


def hearing_of(layer: str, lines: set[tuple[str, str]]) -> audience.Hearing:
    """Who hears `lines` of `layer`, a translation or a mod layer, in each
    shipped build; a build that cannot be read is said on stderr."""
    from tools.checks import audience  # the builds load only for a context
    found = audience.Hearing(layer, lines)
    if found.error:
        print(f"  audience unknown, a build cannot be read: {found.error}", file=sys.stderr)
    return found


def extract(args: argparse.Namespace) -> int:
    groups = read_report(args.report)
    skip = variety.read_skip(args.skip if args.skip else variety.protected_lists(args.layer))
    lexicon = variety.read_lexicon(args.lexicon)
    aligned = read_aligned(args.aligned)
    same_en = english_twins(aligned)
    types = set(args.types.split(",")) if args.types else None
    only = read_ids(args.ids) if args.ids else None

    by_record: collections.OrderedDict[
        tuple[str, str], list[tuple[str, str, list[tuple[str, str]]]]
    ] = collections.OrderedDict()
    for (t, i, field, want), pairs in groups.items():
        by_record.setdefault((t, i), []).append((field, want, pairs))
    # Read on the first player-sex twin item.
    accepted: set[tuple[str, str, str]] | None = None
    skipped_accepted = 0

    # Keyed by (type, id, topic): a reused DialogueInfo id names one record
    # per topic, and each gets its own group.
    # Raw tes3conv record fields differ across record types.
    found: collections.OrderedDict[
        tuple[str, str, str], list[dict[str, Any]]
    ] = collections.OrderedDict()
    paths: dict[tuple[str, str, str], list[str]] = {}   # file of each copy
    topics = {}                        # full key -> (topic id, topic type)
    # ctx's view of the plugins, fed by this same pass: the protect vocabulary
    # (what a rewrite must keep verbatim) and the dialogue tree `context`
    # is read from.
    tree = ctx.Src()
    vocab = tree.vocab.add_cells(cell_names.shown(args.layer, args.english))
    tree.shown_cells = cell_table.shown_by_key(args.layer)
    said: dict[DialogueIdentity, list[str]] = {}
    said_ids: dict[DialogueIdentity, str] = {}
    topic_type = None
    for path, topic_id, rec in load_src(args.src_dirs):
        tree.add(path, rec)
        if rec.get("type") == "Dialogue":
            topic_type = rec.get("dialogue_type")
        elif rec.get("type") == "DialogueInfo":
            said_key = (str(rec.get("id") or "").lower(),
                        str(topic_id or "").lower())
            texts = said.setdefault(said_key, [])
            said_ids[said_key] = str(rec.get("id") or "")
            text = rec.get("text") or ""
            if text not in texts:
                texts.append(text)
        key = full_key(rec, topic_id)
        if key[:2] not in by_record or "DELETED" in str(rec.get("flags", "")):
            continue
        if key not in found:
            found[key] = []
            paths[key] = []
            topics[key] = (topic_id, topic_type)
        found[key].append(rec)
        paths[key].append(path)

    # Built on the first spoken line: the manifest and the Spanish lines'
    # speaker-sex siblings, so the item shows the rows `apply` holds it to.
    spoken: linkmap.Spoken | None = None
    manifest: linkmap.Manifest | None = None
    # ctx's English (every layer, by topic and file) for the neighbours and
    # journals `context` shows, read only when an item needs it.
    ctx_rows: tuple[ctx.EnglishLookup, str] | None = None
    # The English result scripts, read only when a script item needs one.
    scripts: dict[str, str] | None = None
    # The English Script records, searched in the dumps by id when one is asked.
    script_records: notes.English | None = None
    # Who hears each line in every shipped build (tools/checks/audience.py),
    # read once for every line of the batch when the first context needs it.
    hearing: audience.Hearing | None = None
    heard = False

    out, missing = [], []
    noted: list[tuple[dict[str, Any], dict[str, Any], str, str | None]] = []
    for key, recs in found.items():
        rtype, rid, key_topic = key
        loc = f"{rtype}:{rid}".lower()
        if align.listed_key(loc, skip) is not None:
            continue
        if types and rtype not in types:
            continue
        if only is not None and loc not in only and f"{loc}@{key_topic}" not in only:
            continue
        # The rows for this field: a bare id's, and those naming this topic.
        fields: dict[str, list[tuple[str, str]]] = {}
        for field, want, pairs in by_record[key[:2]]:
            if not want or want == key_topic:
                fields.setdefault(field, []).extend(pairs)
        for field, pairs in fields.items():
            texts = [get_field(rec, field) for rec in recs]
            if all(t is None for t in texts):
                missing.append(f"{rtype}:{rid} {field}")
                continue
            # The report scans every copy, so when the copies disagree the
            # hits may sit in one of the others: take the copy that has them.
            es = next((t for t in texts
                       if t is not None
                       and all(m in t for _, m in pairs)),
                      next(t for t in texts if t is not None))
            shown = texts.index(es)
            rec = recs[shown]
            meta = meta_for(rec, *topics[key], len(recs), tree.shown_cells)
            meta.update(layer="core", scope="core")
            if len({t for t in texts if t is not None}) > 1:
                meta["copies_disagree"] = True
                meta["copy_texts"] = list(dict.fromkeys(t for t in texts if t is not None))
            en = english(aligned, rtype, rid, field, topics[key][0])
            pair = (tree.pair_of(str(rec.get("id", rid)), topics[key][0], field)
                    if rtype == "DialogueInfo" else None)
            if (pair is not None and pair["half"] == "female"
                    and all(c == player_sex.REPORT_CATEGORY for c, _m in pairs)):
                if accepted is None:
                    accepted = accepted_twins(args.pairs)
                plugin = plugin_of(paths[key][shown])
                male = pair["other_id"].lower()
                if ((plugin, male, "") in accepted
                        or (plugin, male, str(topics[key][0] or "").lower()) in accepted):
                    skipped_accepted += 1
                    continue
            if not en and rtype == "DialogueInfo" and is_script(rtype, field):
                # aligned.tsv holds no scripts: the English result script
                # of the line, or of the male line for a twin.
                if scripts is None:
                    scripts = english_scripts(args.english)
                male = pair["other_id"] if pair and pair["half"] == "female" else rid
                en = scripts.get(str(male).lower(), "")
            elif not en and rtype == "Script" and is_script(rtype, field):
                if script_records is None:
                    script_records = notes.English({}, args.english)
                en = script_records.script(rtype, str(rec.get("id", rid)))
            unprotect = unprotected(pairs)
            line = is_line(rtype, field, rec)
            if (is_script(rtype, field)
                    or not protect.links_text(rtype, meta.get("dialogue_type"),
                                              meta.get("quest_state"))):
                # A script's literals are never hyperlinked (`check_item`).
                guarded = []
            else:
                # A spoken line's topics are governed by `links` (links.tsv).
                guarded = [name for name, _kind in vocab.guarded(es, line)]
            item: dict[str, Any] = {
                "type": rtype,
                "id": rec.get("id", rid),
                "field": field,
                "en": en,
                "es": es,
                "flags": order_flags(pairs, es, rtype, field, lexicon),
                "protect": guarded,
                "twins": twins_of(rtype, rid, topics[key][0], en, same_en, said,
                                  said_ids),
                "meta": meta,
            }
            if line:
                if spoken is None or manifest is None:
                    spoken = linkmap.Spoken(args.src_dirs, args.aligned)
                    manifest = linkmap.Manifest(read_manifest(args.map))
                item["links"] = linkmap.links_object(spoken.rows(
                    manifest, str(rec.get("id", rid)), str(topics[key][0] or "")))
            # Filled below, with one read of the aligned table for the batch.
            noted.append((item, rec, paths[key][shown], topics[key][0]))
            if en and not is_script(rtype, field):
                reasons = glossary.term_reasons(en, field, "core")
                if reasons:
                    item["term_reasons"] = reasons
            if unprotect:
                item["unprotect"] = unprotect
            if pair is not None:
                # The other half of a player-sex split: an edit to one
                # half alone fails the `player-sex` gate (DEC-0388).
                item["pair"] = pair
            if args.context and rtype == "DialogueInfo":
                if ctx_rows is None:
                    rows, digest = ctx.read_snapshot(args.aligned)
                    ctx_rows = (ctx.english_lookup(rows), digest)
                if not heard:
                    heard = True
                    hearing = layer_hearing(args, {(k[2], k[1]) for k in found
                                                   if k[0] == "DialogueInfo"})
                item["context"] = bundle(ctx.dialogue_context(
                    rec, str(rec.get("id", rid)), topics[key][0], en, tree,
                    ctx_rows[0], args.aligned, ctx_rows[1],
                    paths[key][shown], hearing))
            out.append(item)

    # The errata, pfp-leads and keep rows of the tree, read once for the batch.
    found_in = record_reasons.Reasons(layout_tree()) if noted else None
    for (item, _rec, _path, topic), shown_note in zip(noted, notes.notes_shown(
            [(rec, path, topic) for _item, rec, path, topic in noted], args.aligned)):
        if shown_note is not None:
            item["record_note"] = {"owner": shown_note[0], "note": shown_note[1]}
        if found_in is not None:
            pair = item.get("pair")
            male = pair["other_id"] if pair and pair["half"] == "female" else None
            why = found_in.of(item["type"], str(item["id"]), topic, male)
            cited = found_in.cites(([shown_note[1]] if shown_note else []) + why.texts())
            if why or cited:
                item["reasons"] = record_reasons.bundle(why, cited)

    for key in set(by_record) - {k[:2] for k in found}:
        missing.append(f"{key[0]}:{key[1]} (no record in src)")
    held = {k[:2] for k in found}
    for t, i, _field, want in groups:
        if want and (t, i, want) not in found and (t, i) in held:
            missing.append(f"{t}:{i}@{want} (no record in that topic)")

    if args.limit is not None:
        out = out[:args.limit]
    write_batch(args.out, out)

    chunks = 0
    if args.chunk:
        stem = args.out[:-5] if args.out.endswith(".json") else args.out
        for i in range(0, len(out), args.chunk):
            write_batch(f"{stem}.{chunks:03d}.json", out[i:i + args.chunk])
            chunks += 1

    by_type = collections.Counter(g["type"] for g in out)
    with_en = sum(1 for g in out if g["en"])
    print(f"batch extract: {len(out)} groups, "
          f"{len({(g['type'], g['id']) for g in out})} records, "
          f"{sum(len(g['flags']) for g in out)} flags -> {args.out}")
    for t, n in by_type.most_common():
        print(f"    {n:6d}  {t}")
    print(f"  {with_en} groups with English text, "
          f"{sum(1 for g in out if g['meta'])} with meta"
          + (f", {chunks} chunks of {args.chunk}" if chunks else ""))
    if skipped_accepted:
        print(f"  {skipped_accepted} player-sex items skipped: their twin's pair is "
              "already accepted")
    if missing:
        print(f"  {len(missing)} report rows with no field in src:",
              file=sys.stderr)
        for m in missing[:10]:
            print(f"    {m}", file=sys.stderr)
    return 0


def journals_path(path: str) -> str:
    """The sidecar holding the journals a batch file's items name."""
    stem = path[:-5] if path.endswith(".json") else path
    return f"{stem}.journals.json"


def write_batch(path: str, items: Sequence[Mapping[str, Any]]) -> None:
    """Write a batch file, and its journals once in the sidecar beside it.

    Lines of one quest name the same journals, so an item's
    `context.journals` keeps only their names and `journals_path` holds
    each journal once, by name (TOOL-0327). A stale sidecar from an
    earlier extract to the same path is removed when no item names one.
    """
    journals: dict[str, dict[str, Any]] = {}
    slim: list[Mapping[str, Any]] = []
    for item in items:
        found = item.get("context") or {}
        if "journals" not in found:
            slim.append(item)
            continue
        names: list[str] = []
        for one in found["journals"]:
            journals.setdefault(one["name"], {"in_src": one["in_src"],
                                              "entries": one["entries"]})
            if one["name"] not in names:
                names.append(one["name"])
        slim.append({**item, "context": {**found, "journals": names}})
    write_json(path, slim)
    side = journals_path(path)
    if journals:
        write_json(side, journals)
    elif os.path.exists(side):
        os.remove(side)


def write_json(path, data):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")


# --- apply ----------------------------------------------------------------

def has_hits(rtype, field, text, lexicon):
    """True when variety.py finds anything in this field's text."""
    return any(True
               for piece in scan_texts(rtype, field, text)
               for _ in variety.hits(piece, lexicon))


def counts(text, patterns):
    return typography.markup(text, patterns)


def link_kind(item: Mapping[str, Any],
              rec: Mapping[str, Any] | None = None) -> tuple[Any, Any]:
    """(dialogue_type, quest_state) for protect.links_text.

    The src record is the authority: a batch written by the rewrite
    workflow carries only type, id, field, es_new and note, so `meta` is
    missing there and a journal quest name would otherwise be checked as if
    it were a hyperlinked entry body. `meta` is the fallback for a check
    with no record in hand.
    """
    meta = item.get("meta") or {}
    if rec is None:
        return meta.get("dialogue_type"), meta.get("quest_state")
    return (rec.get("data") or {}).get("dialogue_type"), rec.get("quest_state")


def marker_problems(item: Mapping[str, Any], field: str, es: str, es_new: str,
                    vocab: protect.Vocabulary,
                    rec: Mapping[str, Any] | None = None) -> list[str]:
    """Why the explicit links `@form#` that `es_new` adds cannot stand.

    The engine parses markers only in a Topic, Greeting or Persuasion
    line's text and a journal entry's body; anywhere else the player sees
    the marks. A form opens its phrase-forms row's topic, else the topic
    its own fold names (`Storage::topicStandardForm`, then A to Z case);
    one that opens no live topic shows as plain text. Every topic of every
    layer takes the same rule (plan
    docs/plans/impl/261210-2200-core-markup-links.md, C1).
    """
    old = {form for _beg, _end, form in markers.explicit(es)}
    new = [form for _beg, _end, form in markers.explicit(es_new) if form not in old]
    if not new:
        return []
    dialogue_kind, quest_state = link_kind(item, rec)
    text = item.get("type") == "DialogueInfo" and base_field(field) == "text"
    spoken = text and dialogue_kind in markers.MARKED_KINDS
    journal = text and dialogue_kind == "Journal" and protect.links_text(
        "DialogueInfo", dialogue_kind, quest_state)
    if not (spoken or journal):
        return ["an explicit link @...# outside a spoken line or a journal entry"]
    dead = sorted({form for form in new
                   if protect.engine_fold(markers.standard_form(form, vocab.forms))
                   not in vocab.topics})
    declared = vocab.declared() if dead else None
    if declared is not None:
        # A child layer's topic the line declares may name nothing here
        # (DEC-0814). An item with no meta.topic names an id of one
        # dialogue (`copies_of`), so every row of the id applies.
        allowed = declared.topics(str((rec or {}).get('id') or item.get('id')),
                                  str((item.get("meta") or {}).get("topic") or "") or None)
        dead = [form for form in dead
                if protect.engine_fold(markers.standard_form(form, vocab.forms))
                not in allowed]
    if dead:
        return ["an explicit link that opens no live topic (a form other than a topic id "
                "takes a phrase-forms row): " + ", ".join(f"@{form}#" for form in dead)]
    return []


def check_item(item, es, vocab, lexicon, rec=None, kept=False):
    """-> (failures, warnings, noop) for one batch item. `kept`: the
    layer's `variety-keep` list names the record, so its archaic register
    stays (tools/checks/variety.py#kept_rows)."""
    fails, warns = [], []
    es_new = item.get("es_new")
    if not isinstance(es_new, str) or not es_new.strip():
        return ["es_new is missing or empty"], [], False
    if es_new == es:
        return [], [], True

    field = item.get("field", "")
    if base_field(field) in ID_FIELDS:
        fails.append("field 'id' is an engine identifier: use rename_topic.py")

    fails += marker_problems(item, field, es, es_new, vocab, rec)

    old = typography.placeholders(es)
    new = typography.placeholders(es_new)
    if old != new:
        lost = sorted((old - new).elements())
        gained = sorted((new - old).elements())
        fails.append("placeholders changed"
                     + (f", lost {' '.join(lost)}" if lost else "")
                     + (f", added {' '.join(gained)}" if gained else ""))
    stuck = collections.Counter(token for _at, token in typography.glued(es_new))
    stuck.subtract(collections.Counter(token for _at, token in typography.glued(es)))
    if +stuck:
        fails.append("letters glued to a placeholder: " + " ".join(sorted((+stuck).elements()))
                     + " (the engine prints them as they stand; reword)")

    a, b = counts(es, MARKUP), counts(es_new, MARKUP)
    diffs = [f"{k} {a[k]}->{b[k]}" for k in MARKUP if a[k] != b[k]]
    if diffs:
        msg = "markup changed: " + ", ".join(diffs)
        if any(abs(a[k] - b[k]) > MARKUP_SLACK for k in MARKUP):
            fails.append(msg)
        else:
            warns.append(msg)

    # Books are never hyperlinked, and the pronoun "vos" matches the town
    # Vos; a journal quest name reaches the quest list as a plain string.
    # The topic-link check applies to the text the engine hyperlinks only.
    dialogue_type, quest_state = link_kind(item, rec)
    lost_topics = set()
    # A spoken line's links are judged against links.tsv for the whole
    # batch at once (`linkmap.check_rewrites` in `apply`); this whole-word
    # rule is for the other hyperlinked texts, journal entry bodies above all.
    # A script's literals are never hyperlinked: OpenMW writes each Choice
    # as one hot link of its own with no topic search (f4bec414,
    # apps/openmw/mwgui/dialogue.cpp, DialogueWindow::updateHistory, which
    # runs the keyword search over the history only), and a MessageBox is
    # a message box.
    spoken = linkmap.is_spoken(str(item.get("type", "")), dialogue_type) \
        and base_field(field) == "text"
    if (not spoken and not is_script(str(item.get("type", "")), field)
            and protect.links_text(item.get("type"), dialogue_type, quest_state)):
        # Only a link the old text spells as a whole word is protected; the
        # new text is credited with every link the engine would make in it.
        lost_topics = (vocab.topics_in(es, whole_word=True)
                       - vocab.topics_in(es_new))
    # A topic-graph "stray" row says the engine hyperlinks a topic here that
    # the English line never linked, and the rewrite's whole job is to take
    # that link away. `unprotect` names the ids that item is allowed to
    # lose, one per stray row; everything else stays protected. On a spoken
    # line `unprotect` instead removes the line's `link` row (`rewrite_of`).
    allowed = {protect.engine_fold(str(t[0] if isinstance(t, list) and t else t))
               for t in (item.get("unprotect") or [])}
    lost_topics -= allowed
    if lost_topics:
        fails.append("topic links dropped: " + ", ".join(sorted(lost_topics)))

    if not VARIETY_KEEP.search(str(item.get("note") or "")):
        left = []
        # A word the field's English holds is a name, not Spanish, as the
        # report has it (tools/checks/variety.py#untranslated).
        en = str(item.get("en") or "")
        for piece in scan_texts(str(item.get("type", "")), field, es_new):
            for _, _, word, cat in variety.hits(piece, lexicon):
                if not (kept and cat in variety.KEPT) \
                        and not variety.untranslated(word, es_new, en):
                    left.append(f"{cat}:{word}")
        if left:
            fails.append("variety hits remain: " + ", ".join(sorted(set(left))))

    for open_c, close_c in (("\u00bf", "?"), ("\u00a1", "!")):  # inverted ? !
        if es.count(open_c) == es.count(close_c) \
                and es_new.count(open_c) != es_new.count(close_c):
            warns.append(f"unbalanced {open_c}{close_c}: "
                         f"{es_new.count(open_c)} vs {es_new.count(close_c)}")
    return fails, warns, False


def declared_for_dirs(src_dirs: Iterable[str], live: set[str], aligned: str
                      ) -> phrase_forms.Declared | None:
    """`phrase_forms.Declared` for the layer that declares the first of
    `src_dirs` a layer declares, its lines' owners those of
    `linkmap.Spoken` over the dirs and `aligned`; None for fixture
    folders."""
    dirs = list(src_dirs)
    for directory in dirs:
        try:
            layer = layout_tree().plugin_layer(directory)
        except LayoutError:
            continue
        if not os.path.exists(aligned):
            sys.exit(f"batch: {aligned} is missing; run `just align` first")
        return phrase_forms.Declared(phrase_forms.conditional_targets(layer, live),
                                     lambda: linkmap.Spoken(dirs, aligned).owners)
    return None


LINKS_NEW_KEYS = ("link", "en", "count")


def rewrite_of(item: Mapping[str, Any], rec: Mapping[str, Any], line: bool,
               topic: str) -> tuple[linkmap.Rewrite | None, str]:
    """(the spoken-line rewrite an item makes, or None; a failure message).

    `links_new` is the item's declaration of links the new text makes that
    links.tsv does not yet hold, in the shape of the `links` object extract
    writes: {"link": [topic | [topic, note]], "en": [[English topic, kind,
    note]], "count": {topic: markers}}: a `link`
    the line already has, given a note, takes that note, an `en` entry
    is an en-drop or en-accident row, and a "count" says how many markers
    of a topic the new text holds where that changes (rule M;
    linkmap.py#check_rewrites judges all three). `unprotect` names `link` rows the item removes
    (TOOL-0325), each a topic or [topic, note]; a mod layer's apply needs
    the note to drop a parent's row (tools/mods/batch.py#links_of). Both
    apply only to a spoken line; elsewhere `unprotect` keeps its old meaning
    in `check_item`.
    """
    declared = item.get("links_new")
    if not line:
        if declared:
            return None, ("links_new applies only to the text of a Topic, "
                          "Greeting or Persuasion line")
        return None, ""
    rw = linkmap.Rewrite(str(rec.get("id") or item.get("id")), topic,
                         str(item.get("es_new")))
    names = item.get("unprotect") or []
    shape = "unprotect must be a list of topic ids or [topic id, note]"
    if not isinstance(names, list):
        return None, shape
    for entry in names:
        if isinstance(entry, str):
            rw.unprotect.append(entry)
        elif (isinstance(entry, list) and len(entry) == 2
              and all(isinstance(e, str) and e.strip() for e in entry)):
            rw.unprotect.append(entry[0].strip())
            rw.unprotect_notes[entry[0].strip()] = entry[1].strip()
        else:
            return None, shape
    if declared is None:
        return rw, ""
    shape = ('links_new must be {"link": [topic or [topic, note]], '
             '"en": [[English topic, "en-drop" or "en-accident", note]], '
             '"count": {topic: markers, a whole number of at least 1}}')
    if not isinstance(declared, dict) or set(declared) - set(LINKS_NEW_KEYS):
        return None, shape
    for entry in declared.get("link") or []:
        if isinstance(entry, str):
            entry = [entry]
        if (not isinstance(entry, list) or not 1 <= len(entry) <= 2
                or not all(isinstance(e, str) and e.strip() for e in entry)):
            return None, shape
        rw.link.append((entry[0].strip(), entry[1].strip() if len(entry) > 1 else ""))
    for entry in declared.get("en") or []:
        if (not isinstance(entry, list) or len(entry) != 3
                or not all(isinstance(e, str) and e.strip() for e in entry)
                or entry[1].strip() not in linkmap.EN_KINDS):
            return None, shape
        rw.en.append((entry[0].strip(), entry[1].strip(), entry[2].strip()))
    counts = declared.get("count") or {}
    if not isinstance(counts, dict):
        return None, shape
    for name, n in counts.items():
        if (not isinstance(name, str) or not name.strip() or isinstance(n, bool)
                or not isinstance(n, int) or n < 1):
            return None, shape
        rw.counts[name.strip()] = n
    return rw, ""


def copies_of(index, rtype, rid, topic):
    """([(path, record)], failure) for the record an item names.

    With a topic the lookup is exact. Without one it falls back to the id,
    which names a record only while the id sits in a single topic: a
    DialogueInfo id Bethesda reused is ambiguous, and the item has to say
    which topic it means (batch extract writes it as meta.topic).
    """
    if topic:
        copies = index.get((rtype, rid.lower(), topic.lower()), [])
        return copies, "" if copies else \
            f"no {rtype} {rid} under the topic {topic!r} in src"
    keys = [k for k in index if k[:2] == (rtype, rid.lower())]
    if not keys:
        return [], "no record with that type and id in src"
    if len(keys) > 1:
        return [], ("the id is in " + str(len(keys)) + " topics ("
                    + ", ".join(sorted(k[2] for k in keys))
                    + "); the item needs meta.topic to say which")
    return index[keys[0]], ""


def twin_article_fails(item: Mapping[str, Any], index: Mapping[Any, Any],
                       batch_texts: Mapping[tuple[str, str, str], Any]) -> list[str]:
    """A female twin item's masculine determiners left before a word made
    feminine, against its male line's same field
    (tools/checks/player_sex.py#article_agreement), which the `player-sex`
    gate would fail. The male line is read as the batch leaves it, or from
    src; a male line not found is left to the gate."""
    rtype, rid = str(item.get("type", "")), str(item.get("id", ""))
    field = str(item.get("field", ""))
    if (rtype != "DialogueInfo" or not rid.endswith(align.TWIN_SUFFIX)
            or base_field(field) not in ("text", "script_text")):
        return []
    topic = str((item.get("meta") or {}).get("topic") or "")
    male_id = rid[:-len(align.TWIN_SUFFIX)]
    male = batch_texts.get((male_id.lower(), topic.lower(), field))
    if not isinstance(male, str):
        copies, why = copies_of(index, rtype, male_id, topic)
        if why:
            return []
        male = get_field(copies[0][1], field)
    if not isinstance(male, str):
        return []
    return [f"\"{found}\": the word follows her sex but the masculine determiner before "
            "it does not; make it agree (the player-sex gate's `article` rule)"
            for found in player_sex.article_agreement(male, str(item.get("es_new") or ""))]


# A note that lets the batch leave a pair's halves saying the same thing:
# "unsplit:" (`just run finish` undoes the pair, tools/runs/run_loop.py#UNSPLIT)
# or "identical:" (the pair stays, and its row says why).
SAME_PAIR_NOTES: tuple[str, ...] = ("unsplit:", player_sex.IDENTICAL_NOTE)


def identical_excuses(path: str) -> set[tuple[str, str]]:
    """(lowercased male id, lowercased dialogue) of every pair-table row
    whose note starts "identical:"; a missing table has none."""
    return {(row.male_id.lower(), row.dialogue.lower())
            for row in player_sex.read_table(path).rows
            if row.note.lower().startswith(player_sex.IDENTICAL_NOTE)}


def twin_identical_fails(item: Mapping[str, Any], index: Mapping[Any, Any],
                         batch_texts: Mapping[tuple[str, str, str], Any],
                         batch_notes: Mapping[tuple[str, str], str],
                         excused: set[tuple[str, str]]) -> list[str]:
    """The pair an item edits, when the batch leaves its female twin saying
    what its male line says (tools/checks/player_sex.py#identical), which
    the `player-sex` gate fails once the run is applied. Each half is read
    as the batch leaves it, else from src. A note on either half's item
    that starts "unsplit:" or "identical:", or a pair row that starts
    "identical:", excuses it."""
    rtype, rid = str(item.get("type", "")), str(item.get("id", ""))
    field = base_field(str(item.get("field", "")))
    if rtype != "DialogueInfo" or field not in ("text", "script_text"):
        return []
    topic = str((item.get("meta") or {}).get("topic") or "").lower()
    suffix = align.TWIN_SUFFIX
    male_id, twin_id = ((rid[:-len(suffix)], rid) if rid.lower().endswith(suffix.lower())
                        else (rid, rid + suffix))
    if any(batch_notes.get((i.lower(), topic), "").lstrip().lower().startswith(SAME_PAIR_NOTES)
           for i in (male_id, twin_id)):
        return []
    if (male_id.lower(), topic) in excused or (male_id.lower(), "") in excused:
        return []
    halves = []
    for half in (male_id, twin_id):
        copies, why = copies_of(index, rtype, half, topic)
        if why:
            return []
        rec = dict(copies[0][1])
        for name in ("text", "script_text"):
            new = batch_texts.get((half.lower(), topic, name))
            if isinstance(new, str):
                rec[name] = new
        halves.append(rec)
    if not player_sex.identical(halves[0], halves[1]):
        return []
    return [f"the batch leaves the twin {twin_id} saying what its male line says; make "
            "her line follow her sex, or start the note with \"unsplit:\" (undo the "
            "pair) or \"identical:\" (say why; the pair row needs it too)"]


RATIONALE = "rationale"
# (path, the owner's position in that file) -> (the note to write, "" to drop
# it; the owner's "Type:id")
NoteWrites: TypeAlias = dict[tuple[str, int], tuple[str, str]]


def note_changes(targets: Sequence[tuple[Mapping[str, Any], tuple[str, str, str],
                                         list[tuple[str, Any]], bool]],
                 aligned: str, dumps: Sequence[str] = (),
                 dirs: Sequence[str] = ()
                 ) -> tuple[list[tuple[str, str]], NoteWrites, "NoteState"]:
    """(failures, the notes to write, what `write_notes` reuses) for a
    batch's record notes.

    `targets` holds each item that passed the identity checks: the item, its
    record's key, its plugin copies and whether the batch changes its text.
    A note belongs to the original line of a chain of copies
    (tools/tree/notes.py), so items are grouped by that owner, read in the
    plugin that owns the record (`notes.first_copy` over `dirs`, the
    plugin directories in load order): a later plugin's copy holds no
    note, so a rationale is written once, never to every copy. An item's
    "rationale" becomes the owner's note, with a fresh pin once the text is
    written; "" drops the note. The run's `note` field is a control channel
    and is never written. A chain whose note stands, whose text the batch
    changes and that no item gives a rationale for is refused: the note
    would be stale, and only the writer can say whether it still holds."""
    fails: list[tuple[str, str]] = []
    writes: NoteWrites = {}
    first = {id(copies): notes.first_copy([path for path, _r in copies], dirs)
             for _i, _k, copies, _c in targets}
    files = {path: notes.read_records(path) for path in sorted(set(first.values()))}
    ids: set[str] = set()
    for records in files.values():
        ids |= notes.file_ids(records)
    english = notes.English.read(aligned, ids, dumps) if os.path.exists(aligned) \
        else notes.English({})
    owners = {path: notes.owners(records, path, english) for path, records in files.items()}
    chains: dict[tuple[str, int], list[tuple[Mapping[str, Any], bool]]] = {}
    for item, key, copies, changes in targets:
        path = first[id(copies)]
        pos = next((p for p, k in enumerate(notes.keys(files[path])) if k == key), None)
        if pos is not None:
            chains.setdefault((path, owners[path][pos]), []).append((item, changes))
    for (path, owner), members in chains.items():
        rec = files[path][owner]
        name = f"{rec.get('type')}:{rec.get('id')}"
        where = f"{name} note"
        given = {str(i[RATIONALE]) for i, _c in members if RATIONALE in i}
        wrong = [i[RATIONALE] for i, _c in members
                 if RATIONALE in i and not isinstance(i[RATIONALE], str)]
        if wrong:
            fails.append((where, "rationale must be a string"))
        elif len(given) > 1:
            fails.append((where, "the items of one line give different rationales"))
        elif given:
            text = given.pop().strip()
            problem = notes.text_problem(text) if text else ""
            if problem:
                fails.append((where, problem))
            else:
                writes[(path, owner)] = (text, name)
        elif rec.get(notes.NOTE) and any(changes for _i, changes in members):
            fails.append((where, "the batch changes a line this note justifies; return "
                                 "\"rationale\": the note kept or rewritten, or \"\" to "
                                 "drop it: " + str(rec[notes.NOTE])))
    return fails, writes, (english, owners)


# The English of the batch's files and the owner of each of their records,
# read once by `note_changes`. A batch rewrites text only, so the owners
# still hold once it has written.
NoteState: TypeAlias = tuple[notes.English, dict[str, list[int]]]


def write_notes(writes: NoteWrites, state: NoteState) -> int:
    """Write the planned notes, each pinned to the text as the batch left it."""
    english, owners = state
    by_path: dict[str, list[tuple[int, str]]] = collections.defaultdict(list)
    for (path, owner), (text, _name) in writes.items():
        by_path[path].append((owner, text))
    for path, changes in by_path.items():
        records = notes.read_records(path)
        found = owners[path]
        for owner, text in changes:
            rec = records[owner]
            rec.pop(notes.NOTE, None)
            rec.pop(notes.PIN, None)
            if text:
                rec[notes.NOTE] = text
                rec[notes.PIN] = notes.pin(records, notes.members(found, owner), path, english)
        notes.write_records(path, records)
    return len(writes)


def verdict_count(items: Sequence[Any]) -> int:
    """How many items carry a verifier's "player_sex" verdict."""
    return sum(1 for i in items if isinstance(i, dict) and "player_sex" in i)


def refuses_verdicts(args: argparse.Namespace) -> bool:
    """Whether a real apply of the batch would drop its verifiers' player-sex
    verdicts (core's apply and a mod layer's alike); says so if it would."""
    if args.dry_run or args.from_finish:
        return False
    with open(args.batch, encoding="utf-8") as f:
        items = json.load(f)
    judged = verdict_count(items if isinstance(items, list) else [])
    if judged:
        print(f"batch: {args.batch}: {judged} items carry a player-sex verdict, which "
              f"apply would drop; apply it with `just run finish "
              f"{args.batch.replace('.verified.json', '.json')} --apply` (or its run's "
              f"args file), which writes the verdicts", file=sys.stderr)
    return bool(judged)


def apply(args: argparse.Namespace) -> int:
    with open(args.batch, encoding="utf-8") as f:
        items = json.load(f)
    if not isinstance(items, list):
        sys.exit("batch: apply expects a JSON list of items")
    if refuses_verdicts(args):
        return 1
    lexicon = variety.read_lexicon(args.lexicon)

    # One pass over the plugins: the topic ids for the link check, and the records
    # the batch names (keeping every plugin copy of each). Records are
    # indexed by (type, id, topic), because a DialogueInfo id is unique only
    # inside its topic; `copies_of` falls back to the id when it is.
    wanted = {(str(i.get("type", "")), str(i.get("id", "")).lower())
              for i in items}
    # A female twin's male line, which its articles are checked against.
    wanted |= {(rtype, rid[:-len(align.TWIN_SUFFIX)]) for rtype, rid in wanted
               if rtype == "DialogueInfo" and rid.endswith(align.TWIN_SUFFIX.lower())}
    # A male line's twin, which the batch may leave saying the same thing.
    wanted |= {(rtype, rid + align.TWIN_SUFFIX.lower()) for rtype, rid in wanted
               if rtype == "DialogueInfo" and not rid.endswith(align.TWIN_SUFFIX.lower())}
    # A male line the batch edits as well is compared as the batch leaves it.
    batch_texts = {(str(i.get("id", "")).lower(),
                    str((i.get("meta") or {}).get("topic") or "").lower(),
                    str(i.get("field", ""))): i.get("es_new") for i in items}
    batch_notes = {(str(i.get("id", "")).lower(),
                    str((i.get("meta") or {}).get("topic") or "").lower()): str(i.get("note") or "")
                   for i in items}
    excused = identical_excuses(args.pairs)
    vocab = protect.Vocabulary().add_cells(cell_names.shown(args.layer, args.english))
    # The forms a marker resolves through (`marker_problems`, and a journal
    # entry's links in `check_item`), and the game's `.mrk` keywords, so a
    # markup topic's bare word links nothing, as the spoken check seeds them
    # (tools/links/linkmap.py#load_tree).
    vocab.forms = phrase_forms.forms_for_dirs(args.src_dirs)
    index: collections.defaultdict[Any, list[tuple[str, Any]]] = collections.defaultdict(list)
    topic_as_written: dict[tuple[str, str, str], str] = {}
    for path, topic, rec in load_src(args.src_dirs):
        vocab.add(rec)
        if rec_key(rec) in wanted:
            key = full_key(rec, topic)
            index[key].append((path, rec))
            topic_as_written.setdefault(key, str(topic or ""))
    # Keyed by the plugin's own spelling of each topic, as the spoken check
    # keys them (topic_graph.py#respelled). Only a batch of dialogue reads
    # them: they need the layer's build, which a book batch does not.
    if any(str(i.get("type", "")) == "DialogueInfo" for i in items):
        vocab.keywords = topic_graph.respelled(markup.keywords_for_dirs(args.src_dirs),
                                               vocab.topics.values())
        vocab.declared = functools.cache(
            lambda: declared_for_dirs(args.src_dirs, set(vocab.topics), args.aligned))

    fails, warns, noops, plan = [], [], [], []
    targets: list[tuple[Mapping[str, Any], tuple[str, str, str], list[tuple[str, Any]],
                        bool]] = []
    rewrites: list[linkmap.Rewrite] = []
    identity_failed = False
    # No script edits a record the layer's record lists name, a twin
    # included through its male line's row (align.listed_key), unless the
    # owner approved that item's id (TOOL-0412, DEC-0003).
    listed_rows = variety.read_skip(args.skip if args.skip
                                    else variety.protected_lists(args.layer))
    keep_path = variety.default_keep(args.layer)
    kept_rows = variety.read_skip([keep_path] if keep_path else [])
    allowed = {str(i).lower() for i in args.allow_protected}
    allowed_used: set[str] = set()
    for item in items:
        rtype = str(item.get("type", ""))
        rid = str(item.get("id", ""))
        field = str(item.get("field", ""))
        topic = str((item.get("meta") or {}).get("topic") or "")
        where = f"{rtype}:{rid} {field}" + (f" [{topic}]" if topic else "")
        meta = item.get("meta") or {}
        if any(meta.get(key, "core") != "core" for key in ("layer", "scope")):
            fails.append((where, "only core batches are supported; "
                          "non-core layer or scope cannot identify safe targets"))
            identity_failed = True
            continue
        listed = align.listed_key(f"{rtype}:{rid}".lower(), listed_rows)
        if listed is not None:
            if rid.lower() not in allowed:
                fails.append((where, f"a list of records no script rewrites (spell-nofix, "
                                     f"variety-keep) names it as {listed}; apply it only with "
                                     f"the owner's approval, --allow-protected {rid}"))
                identity_failed = True
                continue
            allowed_used.add(rid.lower())
        copies, why = copies_of(index, rtype, rid, topic)
        if why:
            fails.append((where, why))
            identity_failed = True
            continue
        held = [(rec, get_field(rec, field)) for _, rec in copies]
        held = [(rec, t) for rec, t in held if t is not None]
        texts = [t for _, t in held]
        if not texts:
            fails.append((where, f"no field {field!r} on the record"))
            continue
        # When the copies disagree, check against the one that still reads
        # peninsular -- the copy `extract` showed the translator.
        es = next((t for t in texts if has_hits(rtype, field, t, lexicon)),
                  texts[0])
        if es == item.get("es_new"):
            # One copy already matching does not make the remaining copies
            # a no-op. Validate against a copy that would actually change.
            es = next((t for t in texts if t != es), es)
        if len(set(texts)) > 1:
            warns.append((where, f"the {len(copies)} plugin copies disagree; "
                                 "all are overwritten"))
        # The record carries the quest state and the dialogue kind the
        # link check needs; the item's meta may be absent (see link_kind).
        rec = next((r for r, t in held if t == es), held[0][0])
        kept = align.listed_key(f"{rtype}:{rid}".lower(), kept_rows) is not None
        item_fails, item_warns, noop = check_item(item, es, vocab, lexicon,
                                                  rec, kept)
        if not noop:
            item_fails.extend(twin_article_fails(item, index, batch_texts))
            item_fails.extend(twin_identical_fails(item, index, batch_texts, batch_notes,
                                                   excused))
        line = is_line(rtype, field, rec)
        # An item that keeps the text may still declare rows (a note on a
        # link it keeps, an en-* row): they are judged with the text as is.
        if not noop or item.get("links_new"):
            rewrite, why = rewrite_of(item, rec, line, topic_as_written[
                next(key for key in index if index[key] is copies)])
            if why:
                item_fails.append(why)
            elif rewrite is not None:
                rewrites.append(rewrite)
        fails.extend((where, m) for m in item_fails)
        warns.extend((where, m) for m in item_warns)
        if noop:
            noops.append(where)
        elif not item_fails or args.force:
            plan.append((item, es, copies))
        targets.append((item, next(key for key in index if index[key] is copies), copies,
                        not noop and (not item_fails or args.force)))
    for unused in sorted(allowed - allowed_used):
        fails.append((f"--allow-protected {unused}",
                      "no item of the batch edits a protected record of that id"))
        identity_failed = True
    # A stale note is never written, even with --force: the note gate would
    # fail the commit, and only the writer knows whether the note holds.
    note_fails, note_writes, note_state = note_changes(targets, args.aligned, args.english,
                                                         args.src_dirs)
    if note_writes and not os.path.exists(args.aligned):
        note_fails.append(("rationale", f"{args.aligned} is missing; a note's pin reads "
                                        "its English, run `just align` first"))
    fails.extend(note_fails)
    identity_failed = identity_failed or bool(note_fails)

    # The spoken lines' links, judged for the whole batch against links.tsv,
    # and the rows the batch leaves behind (linkmap.check_rewrites).
    links: linkmap.RewriteResult | None = None
    if rewrites:
        if not os.path.exists(args.aligned):
            sys.exit(f"batch: {args.aligned} is missing; run `just align` first")
        rows = read_manifest(args.map)
        spoken = linkmap.Spoken(args.src_dirs, args.aligned,
                                linkmap.registry_pairs(align.read_topics(args.topics)))
        links = linkmap.check_rewrites(spoken, rows, rewrites)
        fails.extend((f"DialogueInfo:{line} links", msg)
                     for line, msg in links.failures)

    for where, msg in warns:
        print(f"warning: {where}: {msg}", file=sys.stderr)
    for where in noops:
        print(f"no-op: {where}: es_new equals the current text", file=sys.stderr)
    if fails:
        for where, msg in fails:
            print(f"FAIL: {where}: {msg}", file=sys.stderr)
        print(f"batch apply: {len(fails)} checks failed on "
              f"{len({w for w, _ in fails})} items"
              + ("; nothing written (identity errors cannot be forced)"
                 if identity_failed else
                 "" if args.force else "; nothing written (--force overrides)"),
              file=sys.stderr)
        if identity_failed or not args.force:
            return 1

    changes = (links.dropped, links.added) if links else ([], [])
    for sign, rows_changed in zip("-+", changes):
        for row in rows_changed:
            print(f"links.tsv: {sign} {row.shown()}"
                  + (f" -- {row.note}" if row.note else ""))

    for text, name in note_writes.values():
        print(f"note: {name}: " + (f"<- {text}" if text else "dropped"))

    if args.dry_run:
        for item, es, _ in plan:
            where = f"{item.get('type')}:{item.get('id')} {item.get('field')}"
            print(f"--- {where} (current)")
            print(f"+++ {where} (es_new)")
            for line in difflib.unified_diff(es.splitlines(),
                                             item["es_new"].splitlines(),
                                             lineterm="", n=1):
                if not line.startswith(("---", "+++")):
                    print(line)
        print(f"batch apply: {len(plan)} items would change, "
              f"{len(noops)} no-ops, {len(warns)} warnings, links.tsv "
              f"-{len(changes[0])} +{len(changes[1])} rows (dry run)")
        return 0

    by_path = collections.defaultdict(list)  # path -> [(item, full record key)]
    for item, _, copies in plan:
        # Resolve an omitted topic before writing, while the index still
        # establishes that the id has exactly one topic.
        resolved = next(key for key in index
                        if index[key] is copies)
        for path in dict.fromkeys(path for path, _rec in copies):
            by_path[path].append((item, resolved))
    del index  # the records loaded above go stale as the files are rewritten
    changed_records = changed_files = 0
    for path in sorted(by_path):
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        dirty = False
        for item, key in by_path[path]:
            topic = None
            for rec in data:
                if rec.get("type") == "Dialogue":
                    topic = rec.get("id")
                if full_key(rec, topic) != key:
                    continue
                if get_field(rec, item["field"]) == item["es_new"]:
                    continue
                if set_field(rec, item["field"], item["es_new"]):
                    dirty = True
                    changed_records += 1
        if dirty:
            changed_files += 1
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
                f.write("\n")
    # The line's rows change in the same write as its text, so a committed
    # batch never leaves a stale or missing row behind.
    if links is not None and (links.dropped or links.added):
        linkmap.write_map(args.map, links.rows)
    # After the text, so each pin hashes the text the batch leaves.
    write_notes(note_writes, note_state)
    print(f"batch apply: {changed_records} records in {changed_files} files"
          f", {len(noops)} no-ops, {len(warns)} warnings, links.tsv "
          f"-{len(changes[0])} +{len(changes[1])} rows")
    return 0


# --- cli ------------------------------------------------------------------

# The lines around one file's output in `apply-each`; `{code}` is its exit.
# tools/runs/run_loop.py#SECTION reads them.
SECTION_BEGIN = "batch apply-each: begin {path}"
SECTION_END = "batch apply-each: end {path} exit {code}"
# A stderr line that says how far a long run is; tools/runs/run_loop.py#run_command
# shows these as they come, not when the process ends (TOOL-0732).
PROGRESS = "progress: "


def progress(message: str) -> None:
    print(f"{PROGRESS}{time.strftime('%H:%M:%S')} {message}", file=sys.stderr, flush=True)


def apply_each(args: argparse.Namespace) -> int:
    """`apply` of each of `args.batches` in one process (module doc)."""
    layout = tree()
    layer = layout.layer(args.layer).id
    session = None
    if layout.layer(layer).mod is not None:
        from tools.mods import batch as mod_batch
        session = mod_batch.Session(layout, layer)
        session.pend(args.batches)    # copies across the files (TOOL-0733)
    forced = set(args.force_file)
    unknown = forced - set(args.batches)
    if unknown:
        print("batch apply-each: --force-file names no file of the call: "
              + ", ".join(sorted(unknown)), file=sys.stderr)
        return 2

    def argv(path: str) -> list[str]:
        return (["apply", path, "--layer", layer]
                + (["--dry-run"] if args.dry_run else [])
                + (["--from-finish"] if args.from_finish else [])
                + (["--force"] if path in forced else []))

    if session is not None and not args.dry_run:
        return apply_all(session, args.batches, argv)
    if session is not None:
        session.stage(True)    # cell batches are judged against each other
    failed = 0
    total = len(args.batches)
    for number, path in enumerate(args.batches, 1):
        code, text = run_one(argv(path), session)
        section(path, text, code)
        progress(f"batch apply-each: {'dry-ran' if args.dry_run else 'applied'} "
                 f"{number}/{total} {path} exit {code}")
        if code:
            failed += 1
            if not args.dry_run:
                break
    return 1 if failed else 0


def run_one(argv: list[str], session: mod_batch_type.Session | None) -> tuple[int, str]:
    """One `apply` in this process: its exit code and its output, stdout
    and stderr together."""
    said = io.StringIO()
    with contextlib.redirect_stdout(said), contextlib.redirect_stderr(said):
        try:
            code = main(argv, session)
        except SystemExit as stop:
            if not isinstance(stop.code, int):
                print(stop.code)
            code = stop.code if isinstance(stop.code, int) else 1
        except Exception:  # one file's crash is its own verdict, as a process's was
            import traceback
            traceback.print_exc()
            code = 1
    return code, said.getvalue()


def section(path: str, text: str, code: int) -> None:
    print(SECTION_BEGIN.format(path=path))
    sys.stdout.write(text if not text or text.endswith("\n") else text + "\n")
    print(SECTION_END.format(path=path, code=code), flush=True)


def apply_all(session: mod_batch_type.Session, paths: Sequence[str],
              argv: Callable[[str], list[str]]) -> int:
    """A mod layer's real `apply-each` (TOOL-0690): judge every file against
    the state before any write, each cell batch against the rows the ones
    before would leave (TOOL-0694); if one fails, write none and print the
    failing ones' sections alone. Else write together the files no other
    one touches (tools/mods/batch.py#partition), then apply the rest one by
    one, in order, each judged against the files as the one before left
    them, and stop at the first that fails. A file's section prints only
    once it is written or has failed."""
    from tools.mods import batch as mod_batch
    session.collecting = {}
    session.stage(True)
    said: dict[str, tuple[int, str]] = {}
    try:
        for number, path in enumerate(paths, 1):
            said[path] = run_one(argv(path), session)
            progress(f"batch apply-each: judged {number}/{len(paths)} {path} "
                     f"exit {said[path][0]}")
        judged = session.collecting
    finally:
        session.collecting = None
        session.stage(False)
    failing = [path for path in paths if said[path][0]]
    for path in failing:
        section(path, said[path][1], said[path][0])
    if failing:
        return 1
    together, alone = mod_batch.partition(paths, judged)
    batches = [judged[path] for path in together]
    progress(f"batch apply-each: writing {len(together)} files together, "
             f"then {len(alone)} one by one")
    if batches:
        try:
            lines = session.commit([batch for batch in batches if batch is not None])
        except ValueError as error:
            for path in together:
                section(path, said[path][1] + f"batch: FAIL {error}\n", 1)
            return 1
        for path, line in zip(together, lines):
            section(path, said[path][1] + line + "\n", 0)
    for number, path in enumerate(alone, 1):
        code, text = run_one(argv(path), session)
        section(path, text, code)
        progress(f"batch apply-each: applied {number}/{len(alone)} one by one {path} "
                 f"exit {code}")
        if code:
            return 1
    return 0


def main(argv: Sequence[str] | None = None,
         session: mod_batch_type.Session | None = None) -> int:
    p = argparse.ArgumentParser(
        description=__doc__.split("\n\n")[0],
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="\n".join(__doc__.split("\n")[3:]))
    sub = p.add_subparsers(dest="mode", required=True)

    e = sub.add_parser("extract", help="variety report -> batch JSON")
    e.add_argument("report")
    e.add_argument("out")
    e.add_argument("src_dirs", nargs="*")
    e.add_argument("--layer", help="the layer (default: the root layer)")
    e.add_argument("--types", help="comma separated record types to keep")
    e.add_argument("--limit", type=int, help="cap the number of groups")
    e.add_argument("--chunk", type=int, help="also write chunks of N groups")
    e.add_argument("--together", metavar="TSV",
                   help="a mod layer's (group, English) rows: keep each group in one chunk")
    for name in ("journal", "topic"):
        e.add_argument(f"--{name}", action="append", default=[], metavar="ID",
                       help=f"a mod layer: take the strings of this {name}, by its English id, "
                            'in place of a report (then give "" as the report); repeatable')
    e.add_argument("--no-context", dest="context", action="store_false",
                   help="leave out each DialogueInfo item's `context`")
    e.add_argument("--ids", help="file of Type:id lines to keep")
    e.add_argument("--aligned", help="English/Spanish table (default: the layer's)")
    e.add_argument("--lexicon", action="append", metavar="FILE")
    e.add_argument("--map", help="the hyperlink manifest (default: the layer's)")
    e.add_argument("--skip", action="append", metavar="FILE",
                   help="records to leave out; repeatable "
                        "(default: the layer's two record lists)")
    e.add_argument("--pairs", help="the player-sex pair table, whose accepted twins a "
                   "player-sex row does not extract (default: the layer's)")
    e.add_argument("--english", action="append", metavar="JSON",
                   help="an English master dump, for a script item's English; "
                        "repeatable, in load order (default: the layer's masters)")

    a = sub.add_parser("apply", help="batch JSON -> the layer's plugins")
    a.add_argument("batch")
    a.add_argument("src_dirs", nargs="*")
    a.add_argument("--layer", help="the layer (default: the root layer)")
    a.add_argument("--dry-run", action="store_true")
    a.add_argument("--force", action="store_true",
                   help="write even when checks fail")
    a.add_argument("--lexicon", action="append", metavar="FILE")
    a.add_argument("--map", help="the hyperlink manifest a spoken line is checked "
                   "against and rewritten in (default: the layer's)")
    a.add_argument("--aligned", help="for speaker-sex copies (default: the layer's)")
    a.add_argument("--skip", action="append", metavar="FILE",
                   help="the records no item may edit; repeatable "
                        "(default: the layer's two record lists)")
    a.add_argument("--allow-protected", action="append", default=[], metavar="ID",
                   help="an item id the record lists name that the owner approved "
                        "editing; repeatable")
    a.add_argument("--topics",
                   help="the topic registry, to retire an en-* row a new link "
                        "carries (default: the root layer's)")
    a.add_argument("--english", action="append", metavar="JSON",
                   help="an English master dump, for the English script a note's pin "
                        "covers; repeatable, in load order (default: the layer's masters)")
    a.add_argument("--pairs", help="the player-sex pair table, whose \"identical:\" rows "
                   "may leave a pair's halves alike (default: the layer's)")
    a.add_argument("--from-finish", action="store_true",
                   help="`just run finish` applies the file and writes its "
                        "player-sex verdicts itself")

    each = sub.add_parser("apply-each", help="apply several batch files in one process")
    each.add_argument("batches", nargs="+")
    each.add_argument("--layer", help="the layer (default: the root layer)")
    each.add_argument("--dry-run", action="store_true")
    each.add_argument("--from-finish", action="store_true",
                      help="`just run finish` applies the files and writes their "
                           "player-sex verdicts itself")
    each.add_argument("--force-file", action="append", default=[], metavar="BATCH",
                      help="apply this file with --force; repeatable")

    args = p.parse_args(argv)
    if args.mode == "apply-each":
        try:
            return apply_each(args)
        except ValueError as exc:
            print(str(exc), file=sys.stderr)
            return 1
    try:
        layout = tree()
        args.layer = layout.layer(args.layer).id
        if layout.layer(args.layer).mod is not None:
            # A mod layer's own Spanish is its store (tools/mods/batch.py).
            from tools.mods import batch as mod_batch
            if args.mode == "extract":
                return mod_batch.extract(args)
            if refuses_verdicts(args):
                return 1
            return (session or mod_batch.Session(layout, args.layer)).apply(args)
        if getattr(args, "together", None):
            print("batch extract: --together is for a mod layer's names", file=sys.stderr)
            return 2
        if getattr(args, "journal", None) or getattr(args, "topic", None):
            print("batch extract: --journal and --topic are for a mod layer; prose_report "
                  "selects a translation layer's lines", file=sys.stderr)
            return 2
        if not args.src_dirs:
            args.src_dirs = [str(d) for d in layout.plugin_dirs(args.layer)] + (
                [str(layout.path(args.layer, "ini"))] if layout.has(args.layer, "ini") else [])
        args.aligned = args.aligned or str(layout.aligned(args.layer))
        args.lexicon = args.lexicon or variety.default_lexicon(args.layer)
        args.map = args.map or linkmap.default_map(args.layer)
        if args.english is None:
            args.english = [str(layout.english(m)) for m in layout.masters(args.layer)]
        if args.pairs is None:
            args.pairs = str(layout.place(args.layer, "player-sex-pairs"))
        if args.mode == "apply" and args.topics is None:
            args.topics = str(layout.place(args.layer, "topics"))
        return extract(args) if args.mode == "extract" else apply(args)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1


def takes_slot(argv: Sequence[str]) -> bool:
    """Whether the command line is an `apply --dry-run`, which holds a
    dry-run slot while it runs (tools/edit/slots.py)."""
    return bool(argv) and argv[0] == "apply" and "--dry-run" in argv[1:]


def cli(argv: Sequence[str]) -> int:
    """The command line: `main`, an `apply --dry-run` holding a dry-run slot
    from before it loads anything until it exits. An in-process `main`
    (`apply-each`, which `just run finish` runs) takes none."""
    if not takes_slot(argv):
        return main(argv)
    try:
        cap = slots.cap()
    except ValueError as exc:
        print(f"batch: {exc}", file=sys.stderr)
        return 2
    with slots.held(slots.folder(layout_tree().root), cap,
                    lambda text: print(text, file=sys.stderr, flush=True)):
        return main(argv)


if __name__ == "__main__":
    sys.exit(cli(sys.argv[1:]))
