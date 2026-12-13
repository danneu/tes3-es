"""`lint`'s name mentions: a record named in prose takes that record's Spanish name.

DIGEST "A name cited in prose follows its record's current name field"
(DEC-0052, DEC-0058) had no check. The explicit terms of the term store
hold about two thousand English forms; the records of a load order name
tens of thousands of things, none of them a term. This family derives one
name per English record name, along the layer's own load order, and holds
the layer's dialogue lines and books to it. It is kept apart from the
explicit terms (`tools/terms/glossary.py#analyze`): a derived name has no
term object, so no sense rule or exception of the store can attach to it,
and it matches longest-first where a term keeps every overlapping form.
It is report-only (TOOL-0843): `lint` prints its findings and counts and
exits as it would without it.

The names (`index`): every name field of the load order but a door's
(the door shows its cell's name, judged as the cell), a race's, a
birthsign's and a class's (UI labels; prose names peoples and signs by
other rules), plus each layer's `cell-names` rows. A later layer's record
of an id wins, as the engine loads it. A name is dropped when it reads as
no proper name: under four letters or not capitalised; a class or rank
name; one word the English prose also writes in lower case ("Bread"); an
article before fewer than two words ("The Mistress"); several words with
fewer than two capitals ("Help yourself"). An `unseen:` names row
(DEC-0662) names nothing a player sees, so it is dropped too.

A mention (`mentions`): the name's words, matched case-insensitively as a
run of whole words, so "Cyrodiil city" is a mention of "Cyrodiil City";
the first letter keeps its capital. The longest name at a place wins. A
match a capitalised word follows (with no punctuation between) or one a
capitalised word mid-sentence precedes is part of a longer name the index
lacks ("House Redoran Councilors"), and is not judged. A possessive "'s"
ends a name ("Cyrodiil City's Arena" mentions "Cyrodiil City"), and a
person's title before a name ("Lord", "Councilor", a one-word rank) does
not hide it. A lowered match whose one capital starts a sentence, on a word
the English also writes in lower case, is plain words ("Silver scales
covered him").

The Spanish text passes (`Judge.verdict`), folded and with each link read
as its shown text, when it holds a form of the name as a whole word: any
Spanish name the load order gives that English, without a leading
article, its head word in the plural, a person's name without its title
("la duquesa de Firewatch, Bredami Vaynth"), a form of a term whose English
form is the name, or the Spanish id of a topic whose English id holds the
name when the line links that topic ("@intranquilidad en Cyrodiil#" for
"Unrest in Cyrodiil City"). Failing that, it passes as `lenient` when a
short run of the Spanish holds a word starting as each long word of a
Spanish name, with only short words between (`near`: "maga de combate",
"Mina de Caldera" for "Caldera, Mina", "izquierda" for "izq."), or, where
the English lowers a word of the name ("the Molag Amur region"), the words
it keeps capitalised; `--explain` lists those. Anything else is a miss.
A word between that is long ("la Ciudad Imperial, en Cyrodiil") fails the
lenient pass, as does a second name of one place.

A mod layer's run also judges its ancestors' prose against each name only
its own records give, which no ancestor's run can see: "an ancestor's
prose renders this name row otherwise" (a core line that translates a
town TD's sign keeps in English).

The keep file is the layer's `name-mentions-keep` (kind, record, english, pin,
note). A `sense` row (record `-`) names an English name and a Python
pattern; a mention of that name in a text whose English the pattern
matches is the name in another sense (the realm Moonshadow against the
spell). A `record` row names one text (`Type:id`), the English name and,
pinned, the Spanish names the record gives it now joined by ` | `, so a
rename of the record leaves the row stale.
"""

from __future__ import annotations

import collections
import re
import time
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from tools.layout import Tree
from tools.tree import keeps, markers
from tools.tree.aligned import AlignedRow

if TYPE_CHECKING:
    from tools.terms.term_store import Store

# A door shows its cell's name; race, birthsign and class names are labels.
SKIP_TYPES = frozenset({"Door", "Race", "Birthsign", "Class"})
TEXT_TYPES = frozenset({"DialogueInfo", "Book"})
ARTICLE_EN = frozenset({"the", "a", "an"})
ARTICLE_ES = re.compile(r"^(?:el|la|los|las|lo|un|una) ")
# Words that stand before a name as a title, not as part of a longer name.
TITLES = frozenset("""lord lady sir dame king queen prince princess duke duchess count countess
baron baroness master mistress saint st captain commander general emperor empress
archmage grandmaster councilor councillor brother sister mother father uncle aunt
madam mister mr mrs miss serjo muthsera sera kinsman""".split())
WORD = re.compile(r"\w+")
# A word the English writes in lower case, for the one-word rule.
LOWER_WORD = re.compile(r"(?<![\w'’-])[a-z][\w'’-]*")
ESCAPES = re.compile(r"\\r\\n|\\n|\\r|<br\s*/?>|<p>|</p>", re.IGNORECASE)
TAGS = re.compile(r"<[^>]*>|\\t")
SPACES = re.compile(r"\s+")
SENTENCE_END = re.compile(r"(?:^|[.!?:;\"“”(\[\n]|--)[ \t]*$")
BLANKS = re.compile(r"[ \t]+")
POSSESSIVE = re.compile(r"['’]s\b")
KEEP_COLUMNS = ("kind", "record", "english", "pin", "note")
KINDS = ("sense", "record")
NO_RECORD = "-"
LABEL = "name-mentions"
END = ""  # the trie key of the names that end at a node (`Index`)


def fold(text: str) -> str:
    """Lower case, accents dropped (`tools/terms/glossary.py#fold`)."""
    from tools.terms.glossary import fold as glossary_fold
    return glossary_fold(text)


def clean(text: str) -> str:
    """A text's line breaks as new lines and its HTML tags as spaces."""
    return TAGS.sub(" ", ESCAPES.sub("\n", text))


@dataclass(frozen=True)
class Name:
    """One record's name: its kind and id, English and Spanish."""
    kind: str
    record: str
    english: str
    spanish: str
    layer: str


@dataclass(frozen=True)
class Text:
    """One dialogue line or book text a run judges."""
    kind: str
    record: str
    topic: str
    english: str
    spanish: str
    layer: str


@dataclass
class Part:
    """What one layer of a load order adds: its names, texts, folded class
    and rank names, topic ids (English to Spanish) and `unseen:` names."""
    layer: str
    names: list[Name] = field(default_factory=list)
    texts: list[Text] = field(default_factory=list)
    generic: set[str] = field(default_factory=set)
    topics: dict[str, str] = field(default_factory=dict)
    hidden: set[tuple[str, str]] = field(default_factory=set)


@dataclass
class Entry:
    """One English name (folded case) of the index: its spellings, its
    Spanish names, and the layers whose records give it."""
    spellings: set[str] = field(default_factory=set)
    spanish: set[str] = field(default_factory=set)
    layers: set[str] = field(default_factory=set)

    @property
    def english(self) -> str:
        return min(self.spellings)

    @property
    def pin(self) -> str:
        return " | ".join(sorted(self.spanish))


@dataclass
class Mention:
    """A name in one text whose Spanish holds none of its forms."""
    status: str            # "miss" or "lenient"
    record: str            # Type:id of the text
    topic: str
    layer: str             # the text's layer
    english: str           # the name, as the index spells it
    expected: list[str]    # its Spanish names
    context: str           # the English around the mention
    spanish: str           # the start of the Spanish text
    ancestor: bool = False  # an ancestor's prose against a name of this layer's

    def line(self) -> str:
        where = f"{self.record}" + (f" [{self.topic}]" if self.topic else "")
        side = " (an ancestor's prose renders this name row otherwise)" if self.ancestor else ""
        return (f"{LABEL}: {self.status} {self.layer} {where} \"{self.english}\" wants "
                f"{' | '.join(self.expected)}{side}: …{self.context}… => {self.spanish}")


@dataclass
class Report:
    mentions: list[Mention] = field(default_factory=list)
    judged: int = 0
    exact: int = 0
    kept: int = 0
    stale: list[keeps.Row] = field(default_factory=list)
    seconds: float = 0.0

    def count(self, status: str) -> int:
        return sum(item.status == status for item in self.mentions)

    def summary(self) -> str:
        return (f"{LABEL}: {self.count('miss')} misses, {self.count('lenient')} lenient, "
                f"{self.judged} judged, {keeps.summary(len(self.stale), self.kept)}, "
                f"report-only, {self.seconds:.1f} s")


# --- what each layer adds ----------------------------------------------------

def part_of(layout: Tree, layer: str, rows: Iterable[AlignedRow]) -> Part:
    """A layer's part from its rows (an aligned table's, or `mod_rows`), its
    cell-names table, its topics and its names table's `unseen:` rows."""
    from tools.terms.glossary import unescape
    from tools.tree import cell_table
    part = Part(layer)
    for row in rows:
        kind, fld = row["type"], row["field"]
        if kind in TEXT_TYPES and fld == "text":
            part.texts.append(Text(kind, row["id"], row["topic"], unescape(row["en"]),
                                   unescape(row["es"]), row["layer"]))
        elif fld == "name" and kind == "Class" or kind == "Faction" and fld.startswith("rank_names"):
            part.generic |= {fold(row["en"]), fold(row["es"])}
        elif fld == "name" and kind not in SKIP_TYPES:
            part.names.append(Name(kind, row["id"], unescape(row["en"]).strip(),
                                   unescape(row["es"]).strip(), layer))
    for cell in cell_table.own_rows(layer):
        part.names.append(Name("Cell", cell.english, cell.english, cell.spanish, layer))
    if layout.has(layer, "topics"):
        for line in layout.path(layer, "topics").read_text(encoding="utf-8").splitlines():
            cells = line.split("\t")
            if len(cells) >= 4 and not line.startswith("#") and cells[1] == "Topic":
                part.topics[cells[2]] = cells[3]
    if layout.has(layer, "names"):
        for line in layout.path(layer, "names").read_text(encoding="utf-8").splitlines():
            cells = line.split("\t")
            if len(cells) >= 4 and cells[3].startswith("unseen:"):
                part.hidden.add((cells[0], cells[1].casefold()))
    return part


# --- the index ---------------------------------------------------------------

def proper(english: str, generic: set[str], lower: set[str]) -> bool:
    """Whether an English name reads as a proper name (the module's rules)."""
    words = english.split()
    if len(english) < 4 or not english[0].isupper() or fold(english) in generic:
        return False
    if len(words) == 1:
        return english.lower() not in lower
    if words[0].lower() in ARTICLE_EN and len(words) < 3:
        return False
    return sum(word[0].isupper() for word in words) >= 2


@dataclass
class Index:
    """The names of a load order, by folded case, and a trie of their
    lower-case words: each node maps a word to the next node, and `END`
    holds the names that end there."""
    entries: dict[str, Entry]
    trie: dict[str, Any]
    titles: frozenset[str]
    topics: dict[str, str]
    # The words the load order's English writes in lower case.
    lower: set[str] = field(default_factory=set)


def index(parts: list[Part], lower: set[str]) -> Index:
    """The index of a load order, its root first (`part_of`)."""
    records: dict[tuple[str, str], Name] = {}
    generic: set[str] = set()
    topics: dict[str, str] = {}
    for part in parts:
        generic |= part.generic
        topics.update(part.topics)
        for name in part.names:
            key = (name.kind, name.record.casefold())
            # A layer's `unseen:` row hides its own record, and so the
            # ancestor's copy it overrides, but no other layer's record.
            if (name.kind, " ".join(name.english.split()).casefold()) in part.hidden:
                records.pop(key, None)
            else:
                records[key] = name
    generic.discard("")
    entries: dict[str, Entry] = collections.defaultdict(Entry)
    for name in records.values():
        english = " ".join(name.english.split())
        spanish = " ".join(markers.shown(name.spanish).split())
        if not english or not spanish:
            continue
        if not proper(english, generic, lower):
            continue
        entry = entries[english.casefold()]
        entry.spellings.add(english)
        entry.spanish.add(spanish)
        entry.layers.add(name.layer)
    trie: dict[str, Any] = {}
    for key in entries:
        node = trie
        for word in WORD.findall(key.lower()):
            node = node.setdefault(word, {})
        node.setdefault(END, []).append(key)
    one_word = {word for word in generic if " " not in word}
    return Index(dict(entries), trie, TITLES | one_word, topics, lower)


# --- finding mentions --------------------------------------------------------

def mentions(english: str, found: Index,
             words: list[str] | None = None) -> list[tuple[str, int, int]]:
    """Each name the cleaned English mentions, as (key, begin, end), the
    longest first at each place, one per name. `words` are the English's
    lower-case words, when the caller has them."""
    lower = english.lower()
    if len(lower) != len(english):
        words = [word.lower() for word in WORD.findall(english)]
    elif words is None:
        words = WORD.findall(lower)
    # Where each word stands, found only once a name ends somewhere: most
    # texts name nothing. A lower case of another length (a rare letter)
    # is read word by word.
    spans: list[tuple[int, int]] = []

    def span(index: int) -> tuple[int, int]:
        if not spans:
            source = lower if len(lower) == len(english) else english
            spans.extend(match.span() for match in WORD.finditer(source))
        return spans[index]
    out: list[tuple[str, int, int]] = []
    seen: set[str] = set()
    trie = found.trie
    at, count = 0, len(words)
    while at < count:
        node = trie.get(words[at])
        if node is None:
            at += 1
            continue
        # Every place a name ends, deepest first.
        ends_at: list[tuple[int, list[str]]] = []
        step = at
        while node is not None:
            if END in node:
                ends_at.append((step, node[END]))
            step += 1
            node = node.get(words[step]) if step < count else None
        hit = None
        for last, keys in reversed(ends_at):
            begin, end = span(at)[0], span(last)[1]
            if not english[begin].isupper():
                break
            if begin and english[begin - 1] in "-'’" or english[end:end + 1] == "-":
                continue
            written = SPACES.sub(" ", english[begin:end].lower())
            key = next((key for key in keys if key.lower() == written), None)
            if key is not None:
                hit = (key, begin, end, last + 1 - at)
                break
        if hit is None:
            at += 1
            continue
        key, begin, end, size = hit
        at += size
        if longer(english, begin, end, found.titles) or common(english, begin, end, key, found):
            continue
        if key not in seen:
            seen.add(key)
            out.append((key, begin, end))
    return out


def common(english: str, begin: int, end: int, key: str, found: Index) -> bool:
    """Whether a lowered mention is plain words: the text writes a word of
    the name in lower case, and its one capital is a sentence's first
    letter on a word the English also writes in lower case ("Silver scales
    worked their way", "The cavern door is")."""
    span = english[begin:end]
    if " ".join(span.split()) in found.entries[key].spellings:
        return False
    words = span.split()
    if sum(word[:1].isupper() for word in words) != 1 or words[0].lower() not in found.lower:
        return False
    return SENTENCE_END.search(english[max(0, begin - 80):begin]) is not None


def longer(english: str, begin: int, end: int, titles: frozenset[str]) -> bool:
    """Whether a match is part of a longer name the index lacks: a
    capitalised word follows it with only blanks between, or one precedes
    it mid-sentence that is no title. A possessive ends a name."""
    after = english[end:]
    if not POSSESSIVE.match(after):
        nxt = BLANKS.match(after)
        if nxt and after[nxt.end():nxt.end() + 1].isupper():
            return True
    before = english[max(0, begin - 80):begin]
    space = re.search(r"[ \t]+$", before)
    if space is None:
        return False
    word = re.search(r"([\w'’-]+)$", before[:space.start()])
    if word is None or not word.group(1)[0].isupper():
        return False
    if word.group(1).lower() in titles or POSSESSIVE.search(word.group(1)):
        return False
    return SENTENCE_END.search(before[:word.start()]) is None


# --- judging -----------------------------------------------------------------

def plurals(form: str) -> set[str]:
    words = form.split(" ")
    head, rest = words[0], words[1:]
    out = {form, " ".join([head + "s", *rest]), " ".join([head + "es", *rest])}
    if head.endswith("z"):
        out.add(" ".join([head[:-1] + "ces", *rest]))
    return out


@dataclass
class Forms:
    """What one name accepts, folded: whole-word patterns and the names
    as written, for the lenient pass."""
    patterns: list[tuple[str, re.Pattern[str]]]
    names: list[str]


class Judge:
    """The accepted forms of each name, built once per run."""

    def __init__(self, found: Index, terms: Mapping[str, set[str]]) -> None:
        self.found = found
        self.terms = terms
        self.cache: dict[str, Forms] = {}
        self.topic_cache: dict[str, list[str]] = {}

    def forms(self, key: str) -> Forms:
        cached = self.cache.get(key)
        if cached is None:
            entry = self.found.entries[key]
            names = sorted({fold(spanish) for spanish in entry.spanish})
            accepted: set[str] = set()
            # A title before a person's name may stand apart from it in
            # prose ("la duquesa de Firewatch, Bredami Vaynth").
            titled = key.split(" ", 1)[0].lower() in TITLES and " " in key
            untitled = [name.split(" ", 1)[1] for name in names if titled and " " in name]
            for form in [*names, *untitled, *self.terms.get(fold(key), ())]:
                for variant in (form, ARTICLE_ES.sub("", form)):
                    accepted |= plurals(variant)
            cached = self.cache[key] = Forms(
                [(form, re.compile(r"(?<!\w)" + re.escape(form) + r"(?!\w)"))
                 for form in sorted(accepted) if form], names)
        return cached

    def topic_ids(self, key: str) -> list[str]:
        """The folded Spanish ids of the topics whose English id holds the name."""
        cached = self.topic_cache.get(key)
        if cached is None:
            pattern = re.compile(r"(?<!\w)" + re.escape(key.lower()) + r"(?!\w)")
            cached = self.topic_cache[key] = [
                fold(spanish) for english, spanish in self.found.topics.items()
                if key.lower() in english.lower() and pattern.search(english.lower())]
        return cached

    def verdict(self, key: str, spanish: str, raw: str, span: str) -> str:
        """"exact", "lenient" or "miss" for one name in one folded Spanish
        text (`raw` the cleaned text, its links unread; `span` the English
        mention as the text writes it)."""
        forms = self.forms(key)
        if any(form in spanish and pattern.search(spanish) for form, pattern in forms.patterns):
            return "exact"
        ids = self.topic_ids(key)
        if ids and any(fold(markers.name(link)) in ids for link in markers.MARKER.findall(raw)):
            return "exact"
        words = WORD.findall(spanish)
        if any(near(name, words) for name in forms.names):
            return "lenient"
        if lowered(span, self.found.entries[key].spellings) and (
                any(proper_word(word, words) for word in span.split() if word[:1].isupper())
                or any(near(name, words, capitals=True)
                       for name in self.found.entries[key].spanish)):
            return "lenient"
        return "miss"


def lowered(span: str, spellings: set[str]) -> bool:
    """Whether the text writes a word of the name in lower case: then that
    word is a common noun ("the Molag Amur region") and only the words it
    keeps capitalised are the name."""
    words = span.split()
    return any(len(spelling.split()) == len(words) and any(
        word[:1].islower() and own[:1].isupper()
        for word, own in zip(words, spelling.split())) for spelling in spellings)


def proper_word(word: str, words: list[str]) -> bool:
    """Whether a capitalised English word (four letters or more) of a
    lowered mention stands in the Spanish as it is ("Mephala")."""
    bare = WORD.findall(fold(word))
    return bool(bare) and len(bare[0]) >= 4 and bare[0] in words


def near(name: str, words: list[str], capitals: bool = False) -> bool:
    """Whether the folded Spanish `words` hold a run with a word starting as
    each long word (four letters or more) of `name`, in any order, with only
    short words (three letters or fewer) between them; the run spans at
    most two words more than the name has, and one more for each comma
    (a cell's parts, "Caldera, Mina" for "Mina de Caldera"). With
    `capitals`, `name` is unfolded and only its capitalised words past the
    first count: a lowered mention's proper part."""
    own = WORD.findall(ARTICLE_ES.sub("", name))
    if capitals:
        caps = [word for word in own if word[:1].isupper()]
        own = [fold(word) for word in (caps[1:] if len(caps) > 1 else caps)]
    # A name's abbreviation ("izq.", DEC-0025) stands for any word it starts.
    short = set(re.findall(r"(\w+)\.", fold(name)))
    prefixes = {word if word in short else word[:max(3, min(5, len(word) - 1))]
                for word in own if len(word) >= 4 or word in short}
    if not prefixes:
        return False
    limit = len(own) + 2 + name.count(",")
    for start, first in enumerate(words):
        if not any(first.startswith(prefix) for prefix in prefixes):
            continue
        left = set(prefixes)
        for word in words[start:start + limit]:
            hit = {prefix for prefix in prefixes if word.startswith(prefix)}
            if not hit and len(word) > 3:
                break
            left -= hit
            if not left:
                return True
    return False


# --- the run -----------------------------------------------------------------

def term_forms(store: Store, scope: str) -> dict[str, set[str]]:
    """Folded English form to the folded Spanish forms, for every term of
    the scope (`tools/terms/term_store.py#Store.resolve`)."""
    forms: dict[str, set[str]] = collections.defaultdict(set)
    for resolved in store.resolve(scope).values():
        definition = resolved.definition
        spanish = {fold(form) for form in definition["matching"]["forward_spanish_forms"]}
        spanish.add(fold(definition["spanish"]["preferred"]))
        for english in definition["matching"]["forward_english_forms"]:
            forms[fold(english)] |= spanish
    return forms


def read_keep(path: str) -> keeps.Keeps:
    return keeps.read(path, KEEP_COLUMNS, choices={"kind": KINDS}, pinned=("pin",))


def run(parts: list[Part], terms: Mapping[str, set[str]], keep: keeps.Keeps) -> Report:
    """Judge the last part's texts against the whole load order's names,
    and, on a mod layer, its ancestors' texts against the names only its
    own records give."""
    start = time.perf_counter()
    lower: set[str] = set()
    for part in parts:
        for text in part.texts:
            lower.update(LOWER_WORD.findall(text.english))
    found = index(parts, lower)
    judge = Judge(found, terms)
    own = parts[-1].layer
    mine = {key for key, entry in found.entries.items() if entry.layers == {own}}
    first_words = {words[0] for key in mine for words in [WORD.findall(key.lower())] if words}
    senses: dict[str, list[tuple[re.Pattern[str], keeps.Key]]] = collections.defaultdict(list)
    for key, row in keep.rows.items():
        if row.values[0] == "sense":
            senses[key[2]].append((re.compile(row.values[3]), key))
    report = Report()
    used: set[keeps.Key] = set()
    texts = [(text, False) for text in parts[-1].texts]
    texts += [(text, True) for part in parts[:-1] for text in part.texts]
    for text, ancestor in texts:
        english = clean(text.english)
        words = WORD.findall(english.lower())
        if ancestor and first_words.isdisjoint(words):
            continue
        spanish_raw = clean(text.spanish)
        spanish = fold(markers.shown(spanish_raw))
        for key, begin, end in mentions(english, found, words):
            if ancestor and key not in mine:
                continue
            report.judged += 1
            status = judge.verdict(key, spanish, spanish_raw, english[begin:end])
            if status == "exact":
                report.exact += 1
                continue
            entry = found.entries[key]
            sense = next((rule for pattern, rule in senses.get(keep.key(
                "sense", NO_RECORD, entry.english, "")[2], ()) if pattern.search(english)), None)
            record = f"{text.kind}:{text.record}"
            hit = sense or keep.match(keep.key("record", record, entry.english, entry.pin))
            if hit is not None:
                used.add(hit)
                report.kept += 1
                continue
            context = SPACES.sub(" ", english[max(0, begin - 50):end + 50]).strip()
            report.mentions.append(Mention(
                status, record, text.topic, text.layer, entry.english,
                sorted(entry.spanish), context, SPACES.sub(" ", spanish_raw)[:160].strip(),
                ancestor))
    report.stale = keep.stale(used)
    report.seconds = time.perf_counter() - start
    return report
