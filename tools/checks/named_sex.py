#!/usr/bin/env python3
"""A title before a person's name agrees with that person's sex.

Usage:
    python3 -m tools.checks.named_sex [--layer <id>] [--keep <tsv>]

"el monje An-Deesei" names a woman: the title must be "la monja". The check
reads the layer's own dialogue lines and book texts, Spanish and English,
and finds each title word (`lexicon`) followed by one to four capitalised
words, the name span (`spans`). It reports a span when:

  * `article`: the article and the title disagree ("el maestra X", "la
    comodoro X"), whoever X is; a DEC-0013 loan ("la lord X") has no
    gender of its own;
  * `npc`: the span names one NPC, or NPCs of one sex, and the title (or,
    for a one-form title such as "comandante", its article) has the other
    sex. The span names an NPC when the title and words of the span are the
    NPC's name ("Cacique Nithri"), or a run of its words is an NPC's
    Spanish or English full name (`resolve`). A name more than GENERIC NPCs
    share, or one that is a class or rank name, names nobody; in a book a
    full name needs two words, since books name many people of history who
    share one word with an NPC. One shared word alone names nobody
    ("el ashkhan Zainab" is the camp's, not Manu Zainab);
  * `english`: the span names no NPC, but the English puts a title of the
    other sex before exactly that name.

A DEC-0013 loan ("Lord Ofelia" for a woman) is no finding when the English
puts the same word before the same person (`same_person`): the loan then
follows the English, as DEC-0013 allows ("the Hlaalu lord Raynasa
Rethan").

A finding is dropped when the English puts a title of the Spanish title's
sex before the same person (`marked_for`): a name that holds the person's
whole English name, or two or more of its words. One shared word is no tie
("Prince Mora" is not Mora Gindal). The Spanish then follows the English. The
English words that count are those Tamriel keeps to one sex (`EN_TITLES`):
TR's English gives women "Master", "Lord" and "monk", so those mark nothing.

NPCs resolve along the layer's own load order: core's masters' NPCs, each
mod ancestor's, then the layer's own, a later record of an id winning
(tools/checks/speaker_sex.py#world, whose loader this shares). A name an
`unseen:` names row keeps (DEC-0662) names nobody. A title's feminine is
tools/checks/speaker_sex.py#feminine, or DEC-0445(1)'s doubtful rank
feminines (`IRREGULAR`); the titles are the Spanish faction ranks of the
load order and a hand list (`PAIRS`, `EPICENE`).

A mod layer judges only the strings its plugin writes ("own" in its last
build's strings report, tools/mods/generate.py#read_strings): a line it
copies is its ancestor's run's to judge. A player-sex twin is judged as any
line: the NPC's sex does not follow the player's.

A finding that is no fault is a row of the layer's `named-sex-keep` file
(record as `Type:id`, topic or `-` for a book, span, note; a mod layer's
topic is its strings report's). The span is the exact Spanish
judged, article, title and name, a pinned column of tools/tree/keeps.py:
an edit of the span leaves the row stale, and stale rows fail (TOOL-0181).
The row pins the span, not the text: a book's text is too long for a row.

Output, one line per finding, then the summary the check runner reads:
    named-sex: <Type>:<id>|<topic> <kind> "<span>": <why>
    named-sex: N problems, S stale (K kept)
Exits 1 on a problem or a stale row.
"""

from __future__ import annotations

import argparse
import re
import sys
import time
import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass, field

from tools.checks.speaker_sex import feminine, world
from tools.layout import Tree, tree
from tools.tree import keeps
from tools.tree.aligned import read_aligned, unescape

KEEP_COLUMNS: tuple[str, ...] = ("record", "topic", "span", "note")
# A book's topic in a finding and a keep row: a keep field is never empty.
NO_TOPIC = "-"
TEXTS: frozenset[str] = frozenset({"DialogueInfo", "Book"})
# The records whose names the chain reads: the NPCs', and the classes',
# which name nobody ("Guard").
NAMED: frozenset[str] = frozenset({"Npc", "Class"})
# A full name more NPCs share than this is a generic name ("Guard").
GENERIC = 3

# Courtesy, noble, clerical and office titles, (masculine, feminine).
PAIRS: tuple[tuple[str, str], ...] = (
    ("maestro", "maestra"), ("señor", "señora"), ("don", "doña"), ("rey", "reina"),
    ("príncipe", "princesa"), ("duque", "duquesa"), ("conde", "condesa"),
    ("barón", "baronesa"), ("emperador", "emperatriz"), ("sacerdote", "sacerdotisa"),
    ("abad", "abadesa"), ("archimago", "archimaga"), ("archimaestro", "archimaestra"),
    ("mago", "maga"), ("capitán", "capitana"), ("cacique", "cacica"),
    ("hermano", "hermana"), ("padre", "madre"), ("tío", "tía"), ("profesor", "profesora"),
    ("tutor", "tutora"), ("sanador", "sanadora"), ("consejero", "consejera"),
    ("lord", "lady"), ("caballero", "caballera"), ("patriarca", "matriarca"),
    ("clérigo", "clériga"), ("primado", "primada"), ("factor", "factora"),
    ("brujo", "bruja"), ("capellán", "capellana"), ("canciller", "cancillera"),
    ("legado", "legada"), ("tribuno", "tribuna"), ("centurión", "centuriona"),
    ("juez", "jueza"), ("mayordomo", "mayordoma"), ("administrador", "administradora"),
    ("gobernador", "gobernadora"), ("alcalde", "alcaldesa"), ("jefe", "jefa"),
    ("monje", "monja"), ("señorito", "señorita"))
# DEC-0445(1): the rank feminines that are not the regular `feminine`.
IRREGULAR: dict[str, str] = {
    "patriarca": "matriarca", "clérigo": "clériga", "primado": "primada",
    "factor": "factora", "brujo": "bruja", "padre": "madre", "caballero": "caballera"}
# Titles with one form for both sexes: their article gives the sex.
EPICENE: frozenset[str] = frozenset({
    "comandante", "general", "agente", "aprendiz", "archimagíster", "magíster", "ashkhan",
    "gulakhan", "vidente", "guía", "teniente", "sargento", "cabo", "mariscal", "senescal",
    "lancero", "recluta", "espía", "artífice", "augur", "canónigo", "paladín"})
# DEC-0013's loans before a name: their noun is not judged against the
# article, and one the English puts before the same person passes.
LOANS: frozenset[str] = frozenset({"lord", "lady", "sir"})
# A rank's head words that are no title before a name.
NOT_TITLES: frozenset[str] = frozenset({
    "el", "de", "del", "la", "clan", "casa", "viejo", "blanco", "ciego", "oscuro", "imperial",
    "andante", "novel", "protector", "gemela", "lámpara", "miembro", "amigo", "hogar",
    "consanguíneo", "ganado", "oráculo", "martillo", "cerebro", "encapuchado", "mocoso",
    "ratero", "quitavidas", "segador", "patrón", "bravucón", "bruto", "matón", "malandro",
    "enterrador", "esclavo", "secuaz", "siervo", "fámulo", "peón", "neonato", "antiguo",
    "anciano", "acechador", "castigador", "exterminador", "verdugo", "sicario", "operador",
    "operativo", "pensador", "conocedor", "excelso", "rastreador", "viajero", "novato",
    "oficial", "cobrador", "recaudador", "escribiente", "inspector", "gestor", "delegado",
    "negociador", "pariente", "primo", "juramentado", "letrado", "servidor", "salteador",
    "bandido", "ladrón", "cabecilla", "asesino", "espadachín", "centinela", "defensor",
    "asociado", "guardián", "soldado", "aspirante", "doncel", "escudero", "custodio", "seglar",
    "novicio", "acólito", "adepto", "discípulo", "invocador", "teúrgo", "evocador",
    "conjurador", "hechicero", "iniciado", "vocal", "campeón", "nerevarine", "alto", "alta",
    "mercader", "sabio", "gran"})
# Words before a rank's head noun ("Gran maestro", "Alta sacerdotisa").
RANK_PREFIXES: frozenset[str] = frozenset({"gran", "alto", "alta", "sumo", "suma"})
FEMININE_ARTICLES: frozenset[str] = frozenset({"la"})
# English titles Tamriel keeps to one sex (folded) -> "m" or "f".
EN_TITLES: dict[str, str] = {
    **{word: "m" for word in ("sir", "king", "prince", "duke", "count", "baron", "emperor",
                              "brother", "father", "abbot", "patriarch", "mister", "uncle")},
    **{word: "f" for word in ("mistress", "lady", "dame", "queen", "princess", "duchess",
                              "countess", "baroness", "empress", "priestess", "sister",
                              "mother", "abbess", "matriarch", "madam", "madame", "aunt",
                              "nun")}}

CAP = r"[A-ZÁÉÍÓÚÑÜ][\w'’-]*"
NAME = rf"{CAP}(?:\s+(?:de\s+|del\s+|la\s+|of\s+)?{CAP}){{0,3}}"
MARKER = re.compile(r"[@#]")
TAG = re.compile(r"<[^>]*>")
EN_TITLE = re.compile(rf"\b(?P<title>(?i:{'|'.join(EN_TITLES)}))\s+(?P<name>{NAME})")


def fold(text: str) -> str:
    return unicodedata.normalize("NFC", text).casefold()


def words(text: str) -> list[str]:
    return fold(text).split()


@dataclass(frozen=True)
class Person:
    id: str
    english: str
    spanish: str
    female: bool


@dataclass(frozen=True)
class Text:
    type: str
    id: str
    topic: str
    english: str
    spanish: str


@dataclass
class Chain:
    """What a layer's lines are judged against: the NPCs of its load order,
    by lower id, and the Spanish faction ranks it shows."""
    people: dict[str, Person] = field(default_factory=dict)
    ranks: list[str] = field(default_factory=list)
    # Class and rank names, folded: an NPC so named is nobody ("Guard").
    generic: set[str] = field(default_factory=set)


def lexicon(ranks: Iterable[str]) -> dict[str, str]:
    """Each gendered title word (folded) -> "m" or "f": the hand list, then
    each Spanish rank's head noun, its first word after RANK_PREFIXES, with
    its feminine. A one-form title (`EPICENE`) gets none: its article
    gives the sex ("la cabo")."""
    pairs = list(PAIRS)
    for rank in ranks:
        heads = [w for w in re.findall(r"[^\W\d_]+", fold(rank)) if w not in RANK_PREFIXES]
        if not heads or heads[0] in NOT_TITLES or heads[0] in EPICENE or len(heads[0]) < 4:
            continue
        head = heads[0]
        female = IRREGULAR.get(head) or feminine(head)
        if female and female != head:
            pairs.append((head, female))
    out: dict[str, str] = {}
    for male, female in pairs:
        out.setdefault(male, "m")
        out.setdefault(female, "f")
    return out


# A word before a capitalised one: a title is looked up among these, which
# is several times faster than one regex alternation of every title.
CANDIDATE = re.compile(r"\b([^\W\d_]+)\s+(?=[A-ZÁÉÍÓÚÑÜ])")
# The article and rank prefix that may end the text before a title.
BEFORE = re.compile(r"(?:\b(?P<art>(?i:el|la|del|al))\s+)?"
                    r"(?:\b(?i:gran|alta|alto|suma|sumo)\s+)?$")
NAME_AT = re.compile(NAME)
# How far before a title its article and prefix can start ("del sumo ").
REACH = 24


@dataclass(frozen=True)
class Span:
    text: str      # article, prefix, title and name, as written
    article: str   # folded, or ""
    title: str     # as written
    name: str      # as written


def spans(spanish: str, titles: Iterable[str] | frozenset[str]) -> list[Span]:
    """Each title of `titles` (folded) and the capitalised name after it,
    left to right, no span inside another."""
    out: list[Span] = []
    end = 0
    for c in CANDIDATE.finditer(spanish):
        if c.start() < end or fold(c[1]) not in titles:
            continue
        name = NAME_AT.match(spanish, c.end())
        if name is None:
            continue
        window = max(0, c.start() - REACH)
        before = BEFORE.search(spanish, window, c.start())
        start = before.start() if before is not None else c.start()
        article = fold(before["art"] or "") if before is not None else ""
        end = name.end()
        out.append(Span(spanish[start:end], article, c[1], name.group(0)))
    return out


@dataclass(frozen=True)
class Finding:
    record: str
    topic: str
    kind: str
    span: str
    why: str

    def line(self) -> str:
        return (f'named-sex: {self.record}|{self.topic or NO_TOPIC} {self.kind} '
                f'"{self.span}": {self.why}')


class Index:
    """The NPCs a span may name, by folded full name (Spanish and English)."""

    def __init__(self, chain: Chain) -> None:
        self.full: dict[str, dict[str, Person]] = {}
        for person in chain.people.values():
            for name in {person.english, person.spanish}:
                if not name or not name[0].isupper():
                    continue
                if fold(name) in chain.generic:
                    continue
                self.full.setdefault(fold(name), {})[person.id.lower()] = person

    def resolve(self, title: str, span: list[str], book: bool) -> list[Person]:
        """The NPCs a title and its name span name, or [] (module doc). Of
        two full names of one length the later wins: words before a name
        describe it ("Boyante Armiger Galdal Omayn")."""
        for n in range(len(span), 0, -1):
            people = self.full.get(fold(" ".join([title, *span[:n]])))
            if people and len(people) <= GENERIC:
                return list(people.values())
        best: list[Person] = []
        size = 0
        for i in range(len(span)):
            for j in range(len(span), i, -1):
                people = self.full.get(fold(" ".join(span[i:j])))
                if people and len(people) <= GENERIC and j - i >= size:
                    best, size = list(people.values()), j - i
        return best if best and (size >= 2 or not book) else []


def english_marks(english: str) -> list[tuple[str, list[str]]]:
    """Each sex-marked English title and the folded words of the name after
    it, a name the English titles both ways dropped ("Lady Vendicci",
    "mister Vendicci")."""
    marks = [(EN_TITLES[fold(m["title"])], words(m["name"])) for m in EN_TITLE.finditer(english)]
    sexes: dict[tuple[str, ...], set[str]] = {}
    for sex, name in marks:
        sexes.setdefault(tuple(name), set()).add(sex)
    return [(sex, name) for sex, name in marks if len(sexes[tuple(name)]) == 1]


def within(part: list[str], whole: list[str]) -> bool:
    """Whether `part` is a run of `whole`'s words."""
    n = len(part)
    return n > 0 and any(whole[i:i + n] == part for i in range(len(whole) - n + 1))


def same_person(person: Person, marked: list[str]) -> bool:
    """Whether the folded name words after an English title are this
    person: they hold the person's whole English name, or a run of two or
    more of its words. One shared word ("Mora") is no tie to the same
    person."""
    name = words(person.english)
    return within(name, marked) or (len(marked) >= 2 and within(marked, name))


def marked_for(person: Person, marks: list[tuple[str, list[str]]]) -> set[str]:
    """The sexes the English titles give this person (`same_person`)."""
    return {sex for sex, marked in marks if same_person(person, marked)}


def loan_names(english: str, loan: str) -> list[list[str]]:
    """The folded name words after each English use of a loan word."""
    pattern = re.compile(rf"\b(?i:{re.escape(loan)})\s+(?P<name>{NAME})")
    return [words(m["name"]) for m in pattern.finditer(english)]


def judge(text: Text, index: Index, titles: dict[str, str],
          words_of: frozenset[str]) -> list[Finding]:
    """The findings of one text (module doc); `words_of` holds every title,
    one-form titles too."""
    spanish = TAG.sub(" ", MARKER.sub("", text.spanish))
    found = spans(spanish, words_of)
    if not found:
        return []
    english = TAG.sub(" ", text.english)
    marks = english_marks(english)
    record = f"{text.type}:{text.id}"
    out: list[Finding] = []
    for m in found:
        title = fold(m.title)
        article = m.article
        art_sex = ("f" if article in FEMININE_ARTICLES else "m") if article else ""
        noun_sex = titles.get(title, "")
        span = m.text
        if noun_sex and art_sex and art_sex != noun_sex and title not in LOANS:
            gender = "feminine" if noun_sex == "f" else "masculine"
            out.append(Finding(record, text.topic, "article", span,
                               f"article {article!r} on {gender} {m.title!r}"))
            continue
        sex = noun_sex or art_sex
        if not sex:
            continue
        name = m.name.split()
        people = index.resolve(title, name, text.type == "Book")
        sexes = {"f" if p.female else "m" for p in people}
        if len(sexes) == 1:
            npc_sex = sexes.pop()
            if npc_sex == sex:
                continue
            if any(sex in marked_for(p, marks) for p in people):
                continue  # the English titles the same person so
            if title in LOANS and any(same_person(p, marked) for p in people
                                      for marked in loan_names(english, title)):
                continue  # DEC-0013: the loan follows the English
            who = ", ".join(sorted(p.id for p in people))
            why = f"{who} is {'female' if npc_sex == 'f' else 'male'}"
            out.append(Finding(record, text.topic, "npc", span, why))
        elif not people:
            # `english_marks` keeps one sex per name.
            folded = words(m.name)
            marked = {each for each, name_words in marks if name_words == folded}
            if marked and sex not in marked:
                out.append(Finding(record, text.topic, "english", span,
                                   f"the English titles {m.name!r} "
                                   f"{'female' if 'f' in marked else 'male'}"))
    return out


def findings(texts: Iterable[Text], chain: Chain) -> list[Finding]:
    titles = lexicon(chain.ranks)
    words_of = frozenset([*titles, *EPICENE])
    index = Index(chain)
    out: list[Finding] = []
    for text in texts:
        out += judge(text, index, titles, words_of)
    return out


# --- what a layer reads ----------------------------------------------------

def unseen_names(layout: Tree, layer: str) -> set[str]:
    """The folded English names of the NPCs an `unseen:` names row keeps."""
    path = layout.place(layer, "names")
    if not path.is_file():
        return set()
    out: set[str] = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        cells = line.split("\t")
        if len(cells) >= 4 and cells[0] == "Npc" and cells[3].startswith("unseen:"):
            out.add(fold(cells[1]))
    return out


def translation_part(layout: Tree, layer: str) -> tuple[list[dict[str, str]], list[Text]]:
    """A translation layer's NPC names and ranks as aligned rows, and its
    texts."""
    rows: list[dict[str, str]] = []
    texts: list[Text] = []
    for row in read_aligned(layout.aligned(layer)):
        kind, fld = row["type"], row["field"]
        if kind in TEXTS and fld == "text":
            texts.append(Text(kind, row["id"], row["topic"], unescape(row["en"]),
                              unescape(row["es"])))
        elif kind in NAMED and fld == "name" or kind == "Faction" and fld.startswith("rank_names"):
            rows.append({"type": kind, "id": row["id"], "field": fld, "english": row["en"],
                         "spanish": row["es"], "status": row["match"]})
    return rows, texts


def mod_part(layout: Tree, layer: str) -> tuple[list[dict[str, str]], list[Text]]:
    """A mod layer's NPC names and ranks as its last build's strings report
    gives them, and the texts its plugin writes."""
    from tools.mods import generate  # noqa: E402
    rows: list[dict[str, str]] = []
    texts: list[Text] = []
    for row in generate.read_strings(layout, layer):
        kind, fld = str(row["type"]), str(row["field"])
        if kind in TEXTS and fld == "text":
            if row["status"] == "own" and row.get("spanish"):
                texts.append(Text(kind, str(row["id"]), str(row.get("topic") or ""),
                                  str(row["english"] or ""), str(row["spanish"])))
        elif kind in NAMED and fld == "name" or kind == "Faction" and fld.startswith("rank_names"):
            rows.append({"type": kind, "id": str(row["id"]), "field": fld,
                         "english": str(row["english"] or ""),
                         "spanish": str(row.get("spanish") or ""), "status": str(row["status"])})
    return rows, texts


def english_npcs(layout: Tree, layer: str) -> list[dict[str, object]]:
    """The English Npc records a layer adds to the load order: a translation
    layer's masters', a mod layer's pinned source's."""
    item = layout.layer(layer)
    if item.mod is None:
        from tools.tree.english import load as load_english  # noqa: E402
        return [rec for master in item.masters for rec in load_english(layout.english(master))
                if rec.get("type") == "Npc"]
    from tools.mods import source  # noqa: E402
    dump = source.dump_path(layout, layer, source.pin_of(layout, layer).sha256)
    return source.read_kinds(dump, {"Npc"})


@dataclass
class Part:
    """What one layer of a load order adds: its NPC, class and rank name
    rows (type, id, field, english, spanish, status), its English Npc
    records, and the folded English names its `unseen:` rows keep."""
    rows: list[dict[str, str]]
    npcs: list[dict[str, object]]
    hidden: set[str] = field(default_factory=set)


def chain_of(parts: list[Part]) -> Chain:
    """The chain of a load order, its first layer first: a later layer's
    record of an id wins, as the engine loads them
    (tools/checks/speaker_sex.py#world), and so does its Spanish name."""
    chain = Chain()
    spanish: dict[str, str] = {}
    hidden: set[str] = set()
    for part in parts:
        hidden |= part.hidden
        for row in part.rows:
            if row["type"] == "Npc":
                if "unseen" in row["status"]:
                    hidden.add(fold(row["english"]))
                spanish[row["id"].lower()] = row["spanish"]
            else:
                if row["type"] == "Faction":
                    chain.ranks.append(row["spanish"])
                chain.generic |= {fold(row["english"]), fold(row["spanish"])}
    people, _lines = world((str(n), part.npcs) for n, part in enumerate(parts))
    chain.generic |= {npc.klass for npc in people.npcs.values()}
    chain.generic.discard("")
    for nid, npc in people.npcs.items():
        if fold(npc.name) not in hidden:
            chain.people[nid] = Person(nid, npc.name, spanish.get(nid, npc.name), npc.female)
    return chain


def load(layout: Tree, layer: str) -> tuple[Chain, list[Text]]:
    """The chain of a layer's own load order, its ancestors' and its own
    (not a descendant's or a sibling's), and the layer's own texts."""
    parts: list[Part] = []
    texts: list[Text] = []
    for item in layout.ancestry(layer):
        rows, own = (translation_part if item.mod is None else mod_part)(layout, item.id)
        if item.id == layer:
            texts = own
        parts.append(Part(rows, english_npcs(layout, item.id), unseen_names(layout, item.id)))
    return chain_of(parts), texts


# --- the report ------------------------------------------------------------

def read_keep(path: str) -> keeps.Keeps:
    return keeps.read(path, KEEP_COLUMNS, pinned=("span",))


def report(found: list[Finding], keep: keeps.Keeps) -> tuple[list[str], int, int]:
    """The lines to print, the problems and the stale rows."""
    used: set[keeps.Key] = set()
    lines: list[str] = []
    for item in found:
        hit = keep.match(keep.key(item.record, item.topic or NO_TOPIC, item.span))
        if hit is None:
            lines.append(item.line())
        else:
            used.add(hit)
    problems = len(lines)
    stale = keep.stale(used)
    lines += [row.stale_line("named-sex") for row in stale]
    lines.append(f"named-sex: {problems} problems, {keeps.summary(len(stale), len(used))}")
    return lines, problems, len(stale)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--layer", help="the layer (default: the root layer)")
    parser.add_argument("--keep", help="titles that are no fault (record, topic, span, note)")
    args = parser.parse_args(argv[1:])
    layout = tree()
    layer = layout.layer(args.layer).id
    start = time.perf_counter()
    chain, texts = load(layout, layer)
    found = findings(texts, chain)
    keep = read_keep(args.keep or str(layout.place(layer, "named-sex-keep")))
    lines, problems, stale = report(found, keep)
    print("\n".join(lines))
    print(f"named-sex: {len(texts)} texts, {len(chain.people)} NPCs in "
          f"{time.perf_counter() - start:.1f}s", file=sys.stderr)
    return 1 if problems or stale else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
