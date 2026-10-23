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
    three degree words before a word ending in "-o" whose "-a" form the
    Spanish text also writes ("orgulloso", "apotecario"); "soy un" or
    "soy uno" (not "un poco"); "Encantado" or "Agradecido" opening a
    sentence; "yo mismo"; "estoy solo".

The speaker test reads the Spanish records only. A speaker_cell or Cell
filter matches a cell whose name starts with it, case aside, as the engine
reads it (tools/checks/cell_parity.py cites the OpenMW source); an
unnamed exterior goes by its region. A Local filter needs the variable in
the NPC's script; other functions do not narrow the speakers.

A line the words match that does not describe its speaker ("¿no eras un
servidor...?" said of the player) is a row of the layer's
`speaker-sex-keep` file (id, topic, note; the Spanish topic id). A row
that excuses no line is stale and fails (TOOL-0181).

The exit code is 1 on a stale row only: the count is held by the layer's
ratchet (tools/checks/runner.py#metrics) until the lines left are split.

Output, one line per finding, then the summary the check runner reads:
    speaker-sex: <plugin>|<id>|<topic> "<words>": <text>
    speaker-sex: N problems, S stale (K kept)
"""

from __future__ import annotations

import argparse
import re
import sys
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from tools.layout import tree
from tools.tree import align, keeps

Record = dict[str, Any]

KEEP_COLUMNS: tuple[str, ...] = ("id", "topic", "note")
SPOKEN: frozenset[str] = frozenset({"Topic", "Greeting", "Persuasion", "Voice"})

# The first person describing itself: a copula or a reflexive verb.
FIRST_PERSON = (r"(?:soy|estoy|fui|seré|estaré|he sido|he estado|sentirme|me siento|me sentí"
                r"|me sentiría|quedarme|me quedé|me quedo|me considero|me encuentro"
                r"|me he vuelto|me volví|por ser|yo era|yo estaba|yo sería|yo estaría)")
# Words that may stand between the verb and what it says of the speaker.
DEGREE = (r"(?:(?:muy|tan|más|mucho|demasiado|bastante|algo|un poco|ya|aún|todavía|no"
          r"|realmente|sumamente|lo bastante|lo suficientemente|casi|tal vez|totalmente"
          r"|completamente|siempre|nada|bien)\s+){0,3}")
ADJECTIVE = re.compile(rf"\b{FIRST_PERSON}\s+{DEGREE}(\w+)\b", re.IGNORECASE)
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
    "eso", "esto", "aquello", "lo", "yo"})
GERUND = re.compile(r"(?:ando|endo)$")
WORDS = re.compile(r"[^\W\d_]+")


def masculine(word: str, vocabulary: set[str]) -> bool:
    """Whether a word is the masculine of a word the Spanish also writes
    in "-a": an adjective or noun that would agree with a woman."""
    word = word.lower()
    return (len(word) >= 4 and word.endswith("o") and word not in NOT_GENDERED
            and not GERUND.search(word) and word[:-1] + "a" in vocabulary)


def masculine_self(text: str, vocabulary: set[str]) -> list[str]:
    """The words of a line that describe its speaker as a man."""
    found = [m.group(0) for m in ADJECTIVE.finditer(text) if masculine(m.group(1), vocabulary)]
    found += [m.group(0) for m in ARTICLE.finditer(text)]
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


@dataclass
class World:
    """What the speaker test reads: the NPCs by lower id, the local
    variables of each script, and every word the Spanish text writes."""
    npcs: dict[str, Npc] = field(default_factory=dict)
    locals: dict[str, set[str]] = field(default_factory=dict)
    vocabulary: set[str] = field(default_factory=set)


DECLARATION = re.compile(r"^\s*(?:short|long|float)\s+(\w+)", re.IGNORECASE | re.MULTILINE)


Line = tuple[str, Record, str]  # (plugin, record, topic)


def world(files: Iterable[tuple[str, list[Record]]]) -> tuple[World, list[Line]]:
    """The World of the named plugin files, in load order (a later plugin's
    Npc or Script wins), and their spoken lines as (plugin, record, topic),
    every plugin's copy: each is live when no later plugin loads."""
    out = World()
    cells: list[Record] = []
    lines: list[Line] = []
    for plugin, records in files:
        topic, kind = "", ""
        for rec in records:
            what = rec.get("type")
            if what == "Dialogue":
                topic, kind = str(rec.get("id") or ""), str(rec.get("dialogue_type") or "")
            elif what == "DialogueInfo":
                text = str(rec.get("text") or "")
                out.vocabulary.update(w.lower() for w in WORDS.findall(text))
                if kind in SPOKEN and not align.deleted(rec):
                    lines.append((plugin, rec, topic))
            elif what == "Npc":
                data = rec.get("data") or {}
                out.npcs[str(rec.get("id") or "").lower()] = Npc(
                    "FEMALE" in str(rec.get("npc_flags") or ""), str(rec.get("race") or "").lower(),
                    str(rec.get("class") or "").lower(), str(rec.get("faction") or "").lower(),
                    int(data.get("rank") or 0), str(rec.get("script") or "").lower())
            elif what == "Script":
                out.locals[str(rec.get("id") or "").lower()] = {
                    v.lower() for v in DECLARATION.findall(str(rec.get("text") or ""))}
            elif what == "Cell":
                cells.append(rec)
            if isinstance(rec.get("name"), str):
                out.vocabulary.update(w.lower() for w in WORDS.findall(rec["name"]))
    for cell in cells:
        name = str(cell.get("name") or cell.get("region") or "").lower()
        for ref in cell.get("references") or []:
            npc = out.npcs.get(str(ref.get("id") or "").lower())
            if npc is not None:
                npc.cells.add(name)
    return out, lines


def compare(actual: int, comparison: str, value: Any) -> bool:
    data = value.get("data") if isinstance(value, dict) else value
    try:
        want = float(data)
    except (TypeError, ValueError):
        return True
    return {"Equal": actual == want, "NotEqual": actual != want,
            "Greater": actual > want, "GreaterEqual": actual >= want,
            "Less": actual < want, "LessEqual": actual <= want}.get(comparison, True)


def in_cell(npc: Npc, name: str) -> bool:
    return any(cell.startswith(name) for cell in npc.cells)


def passes(rec: Record, nid: str, npc: Npc, scripts: dict[str, set[str]]) -> bool:
    """Whether the NPC `nid` passes the speaker filters of a line (its
    speaker id aside). A Not- function is 1 when the NPC differs from its
    argument, compared as the filter says."""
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
            if not compare(int(differs[kind]), str(rule.get("comparison")), rule.get("value")):
                return False
        elif kind == "Local" and name not in scripts.get(npc.script, set()):
            return False
    return True


def female_speaker(rec: Record, people: World) -> bool:
    """Whether a female NPC can say the line."""
    sex = str((rec.get("data") or {}).get("speaker_sex") or "Any")
    speaker = str(rec.get("speaker_id") or "").lower()
    if speaker:
        npc = people.npcs.get(speaker)
        return npc is not None and npc.female
    if sex == "Male":
        return False
    return any(passes(rec, nid, npc, people.locals)
               for nid, npc in people.npcs.items() if npc.female)


@dataclass(frozen=True)
class Finding:
    plugin: str
    id: str
    topic: str
    words: tuple[str, ...]
    text: str

    def line(self) -> str:
        snippet = re.sub(r"\s+", " ", self.text)[:120]
        return (f'speaker-sex: {self.plugin}|{self.id}|{self.topic} '
                f'"{"; ".join(self.words)}": {snippet}')


def findings(dirs: list[Path]) -> list[Finding]:
    """Every spoken line a woman can say that describes its speaker as a
    man, plugin by plugin (a later plugin's copy of a line wins)."""
    people, lines = world((d.name, records) for d in dirs
                          for records in align.src_files([str(d)]))
    out: list[Finding] = []
    for plugin, rec, topic in lines:
        text = str(rec.get("text") or "")
        words = masculine_self(text, people.vocabulary)
        if words and female_speaker(rec, people):
            out.append(Finding(plugin, str(rec.get("id") or ""), topic, tuple(words), text))
    return out


def read_keep(path: str) -> keeps.Keeps:
    return keeps.read(path, KEEP_COLUMNS)


def report(found: list[Finding], keep: keeps.Keeps) -> tuple[list[str], int, int]:
    """The lines to print, the problems and the stale rows: a finding a keep
    row names is excused, and a row that excuses none is stale."""
    used: set[keeps.Key] = set()
    lines: list[str] = []
    for item in found:
        hit = keep.match((item.id.lower(), item.topic.lower()))
        if hit is None:
            lines.append(item.line())
        else:
            used.add(hit)
    problems = len(lines)
    stale = keep.stale(used)
    lines += [row.stale_line("speaker-sex") for row in stale]
    lines.append(f"speaker-sex: {problems} problems, {keeps.summary(len(stale), len(used))}")
    return lines, problems, len(stale)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--layer", help="the layer (default: the root layer)")
    parser.add_argument("--keep", help="lines that do not describe their speaker "
                                       "(id, topic, note)")
    args = parser.parse_args(argv[1:])
    layout = tree()
    layer = layout.layer(args.layer).id
    keep = read_keep(args.keep or str(layout.path(layer, "speaker-sex-keep")))
    lines, _problems, stale = report(findings(layout.plugin_dirs(layer)), keep)
    print("\n".join(lines))
    return 1 if stale else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
