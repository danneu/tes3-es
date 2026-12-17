#!/usr/bin/env python3
"""Spoken lines a woman can say that describe the speaker as a man.

Usage:
    python3 -m tools.checks.speaker_sex [--layer <id>] [--keep <tsv>]

DEC-0274 and DEC-0076: a line with no speaker-sex filter that women say
takes no masculine word about the speaker; a line that must name the
speaker's trade or state is split into a Male line and a Female copy. This
check reads the Spanish plugins of the layer and reports every Topic,
Greeting, Persuasion or Voice line that

  * a female NPC can say (`female_speaker`): its speaker id names a female
    Npc, or it has no speaker id, no Male speaker-sex filter, and some
    female Npc passes its race, class, faction and rank, cell and Not-
    filters; and
  * describes its speaker with a masculine word (`masculine_self`): a
    first-person verb ("soy", "estoy", "me siento", "por ser"...) and up to
    three degree words before a masculine word whose regular feminine the
    Spanish text also writes (`feminine`: "orgulloso", "apotecario",
    "sanador", "campeón"); the same word after a first-person verb and an
    infinitive ("temo quedar atrapado", `INFINITIVE`) or with the speaker
    as object ("me pone nervioso", `OBJECT`); "soy el" and such a word ("soy el maestro");
    "soy %Name, el" and such a word ("Soy %Name, el gondolero"); "soy un"
    or "soy uno" (not "un poco"); "Encantado" or "Agradecido" opening a
    sentence; "yo mismo"; "estoy solo".

A woman never reaches a line that follows, in its topic, a Female line
firing under exactly its other conditions: the engine takes the first line
that fires (`shadowed`; "Soy la maestra %Name" before "Soy el maestro
%Name").

The speaker test reads the Spanish records, and places an NPC no Spanish
cell holds by the English masters' cells, which a plugin leaves out when it
does not change them (`place_from_masters`). A speaker_cell or Cell
filter matches a cell whose name starts with it, case aside, as the engine
reads it (references/openmw/apps/openmw/mwdialogue/filter.cpp); an
unnamed exterior goes by its region. A Local filter needs the variable in
the NPC's script, its locals as the engine binds them over the build's
whole load order, the English masters included (`danmw-inspect locals`,
tools/checks/inspector.py#locals_of); other functions do not narrow the
speakers. So it reads the built plugins, and the English masters under
MW_DATA.

A line the words match that does not describe its speaker ("¿no eras un
servidor...?" said of the player) is a row of the layer's
`speaker-sex-keep` file (id, topic, spanish, note; the Spanish topic id,
and the exact text judged, a pinned column of tools/tree/keeps.py). An
edit to the line leaves the row excusing nothing: it is stale and fails
(TOOL-0181), and the line is judged afresh.

On a mod layer it reads the lines the layer's plugin writes, as the
engine holds them, and every other live line a woman can say and reach
only once the plugin loads, in any topic (`mod_findings`); the parent's
keep rows excuse them too, and only the layer's own rows can be stale.

The exit code is 1 on a stale row only: the count is held by the layer's
ratchet (tools/checks/runner.py#metrics) until the lines left are split.

Output, one line per finding, then the summary the check runner reads:
    speaker-sex: <plugin>|<id>|<topic> "<words>": <text>
    speaker-sex: N problems, S stale (K kept)
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

from tools.checks.inspector import InspectError, ascii_fold, locals_of, spanish_order
from tools.layout import Tree, tree
from tools.tree import align, keeps, markers
from tools.tree.fold import engine_fold
from tools.tree.english import load as load_english

if TYPE_CHECKING:
    from tools.mods.merge import Topic

Record = dict[str, Any]

KEEP_COLUMNS: tuple[str, ...] = ("id", "topic", "spanish", "note")
SPOKEN: frozenset[str] = frozenset({"Topic", "Greeting", "Persuasion", "Voice"})

# The first person describing itself: a copula or a reflexive verb.
FIRST_PERSON = (r"(?:soy|estoy|fui|seré|estaré|he sido|he estado|sentirme|me siento|me sentí"
                r"|me sentiría|quedarme|me quedé|me quedo|me considero|me encuentro"
                r"|me he vuelto|me volví|me pongo|me puse|ponerme|me veo|me vi"
                r"|por ser|yo era|yo estaba|yo sería|yo estaría)")
# Words that may stand between the verb and what it says of the speaker.
DEGREE = (r"(?:(?:muy|tan|más|mucho|demasiado|bastante|algo|un poco|ya|aún|todavía|no"
          r"|realmente|sumamente|lo bastante|lo suficientemente|casi|tal vez|totalmente"
          r"|completamente|siempre|nada|bien)\s+){0,3}")
ADJECTIVE = re.compile(rf"\b{FIRST_PERSON}\s+{DEGREE}(\w+)\b", re.IGNORECASE)
# A first-person verb before an infinitive that says the speaker's state:
# "temo quedar atrapado", "quiero estar seguro". Each verb is first person
# alone; "podría" or "debería" may be the third person, and stay out.
# "quedarme" and the like are `FIRST_PERSON` verbs already.
WISH = (r"(?:temo|quiero|prefiero|necesito|odio|detesto|espero|debo|puedo|suelo|intento"
        r"|pienso|deseo|tengo que|voy a|me gustaría|me niego a)")
INFINITIVE = re.compile(rf"\b{WISH}\s+(?:no\s+)?(?:quedar|estar|ser|parecer|acabar|terminar"
                        rf"|resultar|verme|volverme)\s+{DEGREE}(\w+)\b",
                        re.IGNORECASE)
# The speaker as the object of a verb that puts it in a state: "me pone
# nervioso", "me tiene preocupado", "me dejó plantado". After "que", "tener"
# has a thing for object: "lo que me tienen preparado".
OBJECT = re.compile(rf"\bme\s+(?:pone|ponen|ponía|ponían|puso|pusieron|pondrá|pondría"
                    r"|(?<!que me )(?:tiene|tienen|tenía|tenían|tuvo)"
                    r"|deja|dejan|dejaba|dejó|dejaron|dejará"
                    r"|dejaría|vuelve|vuelven|volvió|mantiene|mantienen|hace sentir"
                    rf"|hacen sentir|hizo sentir|haces sentir)\s+{DEGREE}(\w+)\b", re.IGNORECASE)
# What "me" and such a verb put the speaker in is an adjective or participle
# ("nervioso", "preocupado", "loco", "tranquilo"); not a preposition ("me
# pusieron bajo"), a noun ("me tienen aprecio") or an infinitive with a
# pronoun ("no me dejaron verlo").
STATE = re.compile(r"(?:ado|ido|oso|to|cho|co|ro|do|no|vo|go|(?<!r)lo)$", re.IGNORECASE)
ARTICLE = re.compile(rf"\b(?:soy|fui|seré|he sido|me considero|yo era)\s+{DEGREE}"
                     r"(?:un|uno)\b(?!\s+poco\b)(?:\s+\w+)?", re.IGNORECASE)
FIXED = re.compile(r"\b(?:yo|mí|conmigo) mismo\b"
                   r"|(?:^|[.!?¡¿\"]\s*)(?:muy )?(?:encantado|agradecido)\b"
                   r"|\bestoy solo\b|\bme quedé solo\b", re.IGNORECASE)
# Words ending in "-o" that are no masculine description of the speaker.
NOT_GENDERED: frozenset[str] = frozenset({
    "como", "solo", "algo", "todo", "nuevo", "medio", "cuanto", "tanto", "mucho", "poco",
    "demasiado", "bastante", "otro", "claro", "cierto", "pronto", "luego", "dentro",
    "afuera", "abajo", "arriba", "encima", "debajo", "menos", "acaso", "pero", "tampoco",
    "eso", "esto", "aquello", "lo", "yo",
    # Comparatives in "-or", whose "-a" forms are other words ("mejora").
    "mejor", "peor", "mayor", "menor", "superior", "inferior", "interior", "exterior",
    "anterior", "posterior", "ulterior"})
GERUND = re.compile(r"(?:ando|endo)$")
WORDS = re.compile(r"[^\W\d_]+")
# The endings whose feminine adds or swaps a letter: "-o" -> "-a"
# ("apotecario"), "-or" -> "-ora" ("sanador"), "-ón" -> "-ona" ("campeón"),
# "-án" -> "-ana" ("capitán"). "-és" -> "-esa" is left out: the plugins'
# only such pair is "interés"/"interesa", a verb.
FEMININE: tuple[tuple[str, str], ...] = (
    ("o", "a"), ("or", "ora"), ("ón", "ona"), ("án", "ana"))
# A name the speaker gives, then an article and a word about them, set off by
# a comma: "Soy %Name, el gondolero".
APPOSITION = re.compile(r"\b(?i:soy|me llamo)\s+(?:%Name|[A-ZÁÉÍÓÚÑ][\w'-]*(?:\s+[A-ZÁÉÍÓÚÑ][\w'-]*)*)"
                        r"\s*,\s+(?:el|un)\s+(\w+)\b")
# "soy el" and the word the article puts on the speaker: "soy el gondolero".
DEFINITE = re.compile(rf"\b(?:soy|fui|seré|he sido|yo era)\s+{DEGREE}el\s+(?:más\s+|menos\s+)?(\w+)\b",
                      re.IGNORECASE)


def feminine(word: str) -> str:
    """The regular feminine of a masculine word ("sanador" -> "sanadora"),
    or "" for a word with no gendered ending."""
    for male, female in FEMININE:
        if word.endswith(male):
            return word[:-len(male)] + female
    return ""


def masculine(word: str, vocabulary: set[str]) -> bool:
    """Whether a word is the masculine of a word the Spanish also writes
    (`feminine`): an adjective or noun that would agree with a woman."""
    word = word.lower()
    female = feminine(word)
    return (len(word) >= 4 and bool(female) and word not in NOT_GENDERED
            and not GERUND.search(word) and female in vocabulary)


def masculine_self(text: str, vocabulary: set[str]) -> list[str]:
    """The words of a line that describe its speaker as a man."""
    found = [m.group(0) for m in ADJECTIVE.finditer(text) if masculine(m.group(1), vocabulary)]
    found += [m.group(0) for m in INFINITIVE.finditer(text) if masculine(m.group(1), vocabulary)]
    found += [m.group(0) for m in OBJECT.finditer(text)
              if STATE.search(m.group(1)) and masculine(m.group(1), vocabulary)]
    found += [m.group(0) for m in ARTICLE.finditer(text)]
    found += [m.group(0) for m in DEFINITE.finditer(text) if masculine(m.group(1), vocabulary)]
    found += [m.group(0) for m in APPOSITION.finditer(text) if masculine(m.group(1), vocabulary)]
    found += [m.group(0).lstrip('.!?¡¿" ') for m in FIXED.finditer(text)]
    return found


@dataclass
class Npc:
    female: bool
    race: str
    klass: str
    faction: str
    rank: int
    script: str
    cells: set[str] = field(default_factory=set)
    # The record's name as the files hold it (tools/checks/named_sex.py).
    name: str = ""


@dataclass
class World:
    """What the speaker test reads: the NPCs by lower id, the locals of
    each script as the engine binds them (`tools/checks/inspector.py#locals_of`,
    which a caller sets: no record walk can read them as OpenMW does), and
    every word the Spanish text writes."""
    npcs: dict[str, Npc] = field(default_factory=dict)
    locals: dict[str, set[str]] = field(default_factory=dict)
    vocabulary: set[str] = field(default_factory=set)
    # The lines a woman never reaches (`shadowed`), by Python id.
    shadowed: set[int] = field(default_factory=set)


def conditions(rec: Record) -> str:
    """When a line fires, its speaker sex aside."""
    data = {k: v for k, v in (rec.get("data") or {}).items() if k != "speaker_sex"}
    return json.dumps([engine_fold(str(rec.get(f) or "")) for f in align.SIG_FIELDS]
                      + [data, rec.get("filters") or []], sort_keys=True)


def shadowed(records: Iterable[Record]) -> list[Record]:
    """The lines of one topic, in file order, that follow a Female line
    firing under exactly their other conditions: the engine takes the first
    line that fires, so a woman always gets the Female line ("Soy la
    maestra %Name" before "Soy el maestro %Name")."""
    female: set[str] = set()
    out: list[Record] = []
    for rec in records:
        sex = str((rec.get("data") or {}).get("speaker_sex") or "Any")
        if sex == "Female":
            female.add(conditions(rec))
        elif sex != "Male" and female and conditions(rec) in female:
            out.append(rec)
    return out


Line = tuple[str, Record, str, str]  # (plugin, record, topic, dialogue type)


def world(files: Iterable[tuple[str, list[Record]]]) -> tuple[World, list[Line]]:
    """The World of the named plugin files, in load order (a later plugin's
    Npc wins), but its locals, and their spoken lines as (plugin, record,
    topic, dialogue type), every plugin's copy: each is live when no later plugin loads."""
    out = World()
    cells: list[Record] = []
    lines: list[Line] = []
    for plugin, records in files:
        topic, kind = "", ""
        infos: list[Record] = []
        for rec in records:
            what = rec.get("type")
            if what == "Dialogue":
                out.shadowed.update(id(r) for r in shadowed(infos))
                topic, kind = str(rec.get("id") or ""), str(rec.get("dialogue_type") or "")
                infos = []
            elif what == "DialogueInfo":
                text = str(rec.get("text") or "")
                out.vocabulary.update(w.lower() for w in WORDS.findall(text))
                if kind in SPOKEN and not align.deleted(rec):
                    lines.append((plugin, rec, topic, kind))
                    infos.append(rec)
            elif what == "Npc":
                data = rec.get("data") or {}
                out.npcs[str(rec.get("id") or "").lower()] = Npc(
                    "FEMALE" in str(rec.get("npc_flags") or ""), str(rec.get("race") or "").lower(),
                    str(rec.get("class") or "").lower(), str(rec.get("faction") or "").lower(),
                    int(data.get("rank") or 0), ascii_fold(rec.get("script")),
                    name=str(rec.get("name") or ""))
            elif what == "Cell":
                cells.append(rec)
            if isinstance(rec.get("name"), str):
                out.vocabulary.update(w.lower() for w in WORDS.findall(rec["name"]))
        out.shadowed.update(id(r) for r in shadowed(infos))
    place(out, cells)
    return out, lines


def place(people: World, cells: Iterable[Record], only: set[str] | None = None) -> None:
    """Add to each NPC the cells that hold a reference to it, by the name a
    cell filter reads: the cell's name, or an unnamed exterior's region.
    `only`, when given, limits it to those lower NPC ids."""
    for cell in cells:
        name = str(cell.get("name") or cell.get("region") or "").lower()
        for ref in cell.get("references") or []:
            nid = str(ref.get("id") or "").lower()
            npc = people.npcs.get(nid)
            if npc is not None and (only is None or nid in only):
                npc.cells.add(name)


def place_from_masters(people: World, masters: Iterable[list[Record]]) -> None:
    """Place the NPCs no Spanish cell holds by the English masters' cells.

    A plugin carries only the cells it changes, so an NPC in an unchanged
    cell (Vivec's gondoliers, in its exterior canals) has no Spanish
    placement, and a speaker_cell filter would wrongly exclude her. Such a
    cell keeps its English name in game, the name a filter matches."""
    unplaced = {nid for nid, npc in people.npcs.items() if not npc.cells}
    if unplaced:
        for records in masters:
            place(people, (r for r in records if r.get("type") == "Cell"), unplaced)


def in_cell(npc: Npc, name: str) -> bool:
    return any(cell.startswith(name) for cell in npc.cells)


def passes(rec: Record, nid: str, npc: Npc, scripts: dict[str, set[str]]) -> bool:
    """Whether the NPC `nid` passes the speaker filters of a line (its
    speaker id aside). A Not- function passes when the NPC differs from its
    argument, whatever value and comparison the filter holds: OpenMW never
    compares an inverted function's value (references/openmw f4bec41
    apps/openmw/mwdialogue/filter.cpp#Filter::testSelectStruct,
    apps/openmw/mwdialogue/selectwrapper.cpp#SelectWrapper::getType)."""
    race = str(rec.get("speaker_race") or "").lower()
    klass = str(rec.get("speaker_class") or "").lower()
    faction = str(rec.get("speaker_faction") or "").lower()
    cell = str(rec.get("speaker_cell") or "").lower()
    data = rec.get("data") or {}
    rank = int(data.get("speaker_rank", -1) if data.get("speaker_rank") is not None else -1)
    if race and npc.race != race or klass and npc.klass != klass:
        return False
    if faction and (npc.faction != faction or npc.rank < rank):
        return False
    if cell and not in_cell(npc, cell):
        return False
    for rule in rec.get("filters") or []:
        kind, name = rule.get("filter_type"), str(rule.get("id") or "").lower()
        differs = {"NotId": nid != name, "NotFaction": npc.faction != name,
                   "NotClass": npc.klass != name, "NotRace": npc.race != name,
                   "NotCell": not in_cell(npc, name)}
        if kind in differs:
            if not differs[kind]:
                return False
        elif kind == "Local" and (ascii_fold(rule.get("id"))
                                  not in scripts.get(npc.script, set())):
            # The local's name as the engine compares it, by ASCII alone:
            # `name` is folded with Python's lower, which would turn `État`
            # into `état`, a name no script declares.
            return False
    return True


def female_speaker(rec: Record, people: World) -> bool:
    """Whether a female NPC can say the line, and reach it."""
    if id(rec) in people.shadowed:
        return False
    sex = str((rec.get("data") or {}).get("speaker_sex") or "Any")
    speaker = str(rec.get("speaker_id") or "").lower()
    if speaker:
        npc = people.npcs.get(speaker)
        return npc is not None and npc.female
    if sex == "Male":
        return False
    return any(passes(rec, nid, npc, people.locals)
               for nid, npc in people.npcs.items() if npc.female)


def female_speakers(rec: Record, people: World) -> list[str]:
    """The lower ids of the female NPCs who pass a line's speaker filters,
    as `female_speaker` reads them, shadowing aside."""
    speaker = str(rec.get("speaker_id") or "").lower()
    if speaker:
        npc = people.npcs.get(speaker)
        return [speaker] if npc is not None and npc.female else []
    if str((rec.get("data") or {}).get("speaker_sex") or "Any") == "Male":
        return []
    return [nid for nid, npc in people.npcs.items()
            if npc.female and passes(rec, nid, npc, people.locals)]


@dataclass(frozen=True)
class Finding:
    plugin: str
    id: str
    topic: str
    words: tuple[str, ...]
    text: str
    # Why a mod layer judges a line it does not write: who reaches it.
    why: str = ""
    # The topic's dialogue type: a Voice subtitle shows its marks.
    kind: str = "Topic"

    def line(self) -> str:
        snippet = re.sub(r"\s+", " ", self.text)[:120]
        why = f" [{self.why}]" if self.why else ""
        return (f'speaker-sex: {self.plugin}|{self.id}|{self.topic} '
                f'"{"; ".join(self.words)}": {snippet}{why}')


def findings(dirs: list[Path], masters: Iterable[Path],
             scripts: dict[str, set[str]]) -> list[Finding]:
    """Every spoken line a woman can say that describes its speaker as a
    man, plugin by plugin (a later plugin's copy of a line wins). The
    English `masters` place the NPCs no Spanish cell holds; `scripts` are
    the locals of the build's load order (`locals_of`)."""
    people, lines = world((d.name, records) for d in dirs
                          for records in align.src_files([str(d)]))
    people.locals = scripts
    place_from_masters(people, (load_english(path) for path in masters))
    out: list[Finding] = []
    for plugin, rec, topic, kind in lines:
        text = str(rec.get("text") or "")
        words = masculine_self(text, people.vocabulary)
        if words and female_speaker(rec, people):
            out.append(Finding(plugin, str(rec.get("id") or ""), topic, tuple(words), text,
                               kind=kind))
    return out


DIALOGUE: frozenset[str] = frozenset({"Dialogue", "DialogueInfo"})
SHOWN_SPEAKERS = 5  # the female speakers a finding names before "and N more"


def merged_dialogue(topics: Iterable[tuple[str, Topic]], skip: frozenset[str] = frozenset()) -> list[Record]:
    """Each topic of a merged store (tools/mods/merge.py#State.topics, by
    folded id) as its Dialogue record, then its live lines in order; the
    folded topics in `skip` left out."""
    out: list[Record] = []
    for key, topic in topics:
        if key not in skip:
            out.append(topic.record)
            out += [line.record for line in topic.order.final()]
    return out


def mod_findings(layer: str) -> list[Finding]:
    """A mod layer's findings: the spoken lines its plugin writes, as the
    engine holds them after the plugin loads (plan G6 of
    docs/plans/20261023-pfp-replacement-layer.md,
    tools/checks/load_order.py#live_dialogue), so a line the parent splits
    by speaker sex is judged with the mod's filters; and every other live
    line, in any topic, that a woman can say and reach once the mod loads
    but not in the parent (plan/261104-1800/D4): an Npc the mod makes
    female or moves into a line's race, class, faction or cell, a local its
    Script declares, a Female line it deletes. A line a woman already
    reaches in the parent was the parent's to judge (plan/261104-1800/RI3).

    Each build is judged in its own world: the parent's plugins' other
    records, the mod's after them in the mod's (its Npc records win), that
    build's merged dialogue with its own shadowing, and the locals of its
    load order, the English masters included; the parent's English masters
    place the rest."""
    from tools.checks import load_order  # noqa: E402
    from tools.mods import generate, merge, renames, source as mod_source  # noqa: E402
    layout = tree()
    parent = layout.layer(layer).parent
    maps = renames.Maps(layout, layer)
    with mod_source.held():
        # Not this layer's build below: the check does not read its source.
        maps.parent_plugins  # noqa: B018
        maps.english_files  # noqa: B018
    live = load_order.live_dialogue(layout, layer, maps)
    built = generate.read_built(layout, layer)
    # The parent's files as `live` read them, not read again: each
    # translation plugin by its folder, a mod ancestor's by its plugin
    # (tools/mods/renames.py#Maps.spanish, plan/261126-1044/D2).
    names = [name for item in layout.ancestry(parent)
             for name in [d.name for d in layout.plugin_dirs(item.id)]
             + ([item.overlay] if item.overlay is not None else [])]
    others = [(name, [r for r in records if r.get("type") not in DIALOGUE])
              for name, plugin in zip(names, maps.parent_plugins, strict=True)
              for _path, records in renames.plugin_files(plugin)]
    before, _lines = world(others + [(str(parent), merged_dialogue(
        maps.parent_state.topics.items()))])
    # The topics the plugin writes come from `live`, whose lines are `ours`.
    touched = frozenset(merge.fold(r.get("id")) for r in live.records
                        if r.get("type") == "Dialogue")
    people, lines = world(others + [
        (live.plugin, [r for r in built if r.get("type") not in DIALOGUE]),
        (live.plugin, live.records + merged_dialogue(live.state.topics.items(), touched))])
    english = [item.records for item in maps.english_files]
    for each in (before, people):
        place_from_masters(each, english)
    # Each build's locals over its whole load order, the English masters
    # included: a Local filter on a master's script a build does not carry
    # passes in both (plan/261104-2045/D4).
    assert parent is not None
    data = os.environ.get("MW_DATA", "")
    before.locals = locals_of(spanish_order(layout, parent, data))
    people.locals = locals_of(spanish_order(layout, layer, data))
    vocabulary = people.vocabulary | before.vocabulary
    out: list[Finding] = []
    for plugin, rec, topic, kind in lines:
        text = str(rec.get("text") or "")
        words = masculine_self(text, vocabulary)
        if not words or not female_speaker(rec, people):
            continue
        rid = str(rec.get("id") or "")
        why = ""
        if id(rec) not in live.ours:
            held = maps.parent_state.topics.get(merge.fold(topic))
            line = held.order.lines.get(merge.fold(rid)) if held is not None else None
            if line is not None and not line.deleted and female_speaker(line.record, before):
                continue
            now = female_speakers(rec, people)
            more = len(now) - SHOWN_SPEAKERS
            why = (f"no woman reaches it in {parent}; with {plugin}: "
                   + ", ".join(now[:SHOWN_SPEAKERS]) + (f" and {more} more" if more > 0 else ""))
        out.append(Finding(plugin, rid, topic, tuple(words), text, why, kind))
    return out


def read_keep(path: str) -> keeps.ShownKeeps:
    """The keep rows, each found by its Spanish as written and as shown
    (`excused_by`)."""
    keep = keeps.read(path, KEEP_COLUMNS, pinned=("spanish",))
    return keeps.with_shown(keep, "spanish", markers.shown)


def excused_by(item: Finding, keep: keeps.ShownKeeps) -> keeps.Key | None:
    """The row that excuses a finding. A line the window shows as hypertext
    is read with each marker as its name, so a marker is no edit of the
    words judged, and a row written with a marker matches it too (TOOL-0804,
    TOOL-0806). A Voice subtitle shows its marks: only its row as written
    excuses it."""
    if item.kind in markers.PARSED_KINDS:
        return keep.match_shown(keep.key(item.id, item.topic, markers.shown(item.text)))
    return keep.match(keep.key(item.id, item.topic, item.text))


def report(found: list[Finding], keep: keeps.ShownKeeps) -> tuple[list[str], int, int]:
    """The lines to print, the problems and the stale rows: a finding a keep
    row names is excused, and a row that excuses none is stale."""
    used: set[keeps.Key] = set()
    lines: list[str] = []
    for item in found:
        hit = excused_by(item, keep)
        if hit is None:
            lines.append(item.line())
        else:
            used.add(hit)
    problems = len(lines)
    stale = keep.stale(used)
    lines += [row.stale_line("speaker-sex") for row in stale]
    lines.append(f"speaker-sex: {problems} problems, {keeps.summary(len(stale), len(used))}")
    return lines, problems, len(stale)


def layer_findings(layout: Tree, layer: str) -> list[Finding]:
    """A translation layer's findings, its locals read over its build's
    whole load order (`load_orders`)."""
    masters = [layout.english(m) for m in layout.masters(layer)]
    order = spanish_order(layout, layer, os.environ.get("MW_DATA", ""))
    return findings(layout.plugin_dirs(layer), masters, locals_of(order))


def load_orders(layout: Tree, layer: str, data: str | None = None) -> list[list[str]]:
    """Every load order the check hands danmw-inspect: a translation
    layer's build; a mod layer's parent's build, then its own. The check
    cache keys them (tools/checks/cache.py#declared)."""
    if data is None:
        data = os.environ.get("MW_DATA", "")
    item = layout.layer(layer)
    names = [item.parent, item.id] if item.mod is not None and item.parent else [item.id]
    return [[str(p) for p in spanish_order(layout, name, data)] for name in names]


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--layer", help="the layer (default: the root layer)")
    parser.add_argument("--keep", help="lines that do not describe their speaker "
                                       "(id, topic, spanish, note)")
    args = parser.parse_args(argv[1:])
    layout = tree()
    layer = layout.layer(args.layer).id
    try:
        found, keep = judged(layout, layer, args.keep)
    except InspectError as error:
        print(f"speaker-sex: {error}", file=sys.stderr)
        return 2
    lines, _problems, stale = report(found, keep)
    print("\n".join(lines))
    return 1 if stale else 0


def judged(layout: Tree, layer: str, keep_path: str | None) -> tuple[list[Finding], keeps.ShownKeeps]:
    """The layer's findings, the parent's keep rows applied on a mod
    layer, and the keep rows that may go stale."""
    parent = layout.layer(layer).parent
    if layout.layer(layer).mod is not None and parent is not None:
        # Every ancestor's rows excuse its lines in the plugin too, a mod
        # parent's and the translation layer's, which must have the file
        # (plan/261126-1044/D2); only the layer's own rows can be stale here.
        found = mod_findings(layer)
        translation = layout.translation(parent)
        for item in layout.ancestry(parent):
            excused = read_keep(str(layout.path(item.id, "speaker-sex-keep")
                                    if item.id == translation
                                    else layout.place(item.id, "speaker-sex-keep")))
            found = [one for one in found if excused_by(one, excused) is None]
        keep = read_keep(keep_path or str(layout.place(layer, "speaker-sex-keep")))
    else:
        keep = read_keep(keep_path or str(layout.path(layer, "speaker-sex-keep")))
        found = layer_findings(layout, layer)
    return found, keep


if __name__ == "__main__":
    sys.exit(main(sys.argv))
