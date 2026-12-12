"""The name rules of `typography`: one spelling per name, and placeholders
and record names in their case (TOOL-0500).

Five rules over the texts `tools/checks/typography.py#texts` yields:

  name-form    a run of words, starting with a capital, that spells a
               known name another way: the same letters in other case past
               the first letter of a word ("Ald'Ruhn", "M'aiq"), or the
               same letters with other hyphens, apostrophes or spaces
               ("Hort Ledd", "Dagoth-Ur"). Known names are the labels a
               player reads (`labels`): Npc and Creature names, topic ids
               and cell names, whole and word by word. Each spelling used
               less than twice as often as the other is reported, so a
               slip in a label shows as well as one in prose, and two
               spellings near even both show. Not variants: a run in
               capitals (a heading), a case change only at the start of a
               word (sentence case, or a common noun: "luna y estrella"),
               two words fused or a word split ("Balur", "Bal Ur"), and a
               run that is itself a label (the cell "Ald-ruhn", the topic
               "Ald'ruhn").
  name-s       a capitalized word that is a topic's word without its final
               "s", where the English of the field has the possessive that
               hides the "s": "de Rilm" for "Rilm's", of the topic "Santa
               Rilms". A word the texts also write in lower case is a
               common noun ("espada").
  placeholder-case  a built-in placeholder spelled other than `CASED` or
               all lower case ("%PCCLass", "%PCname"). OpenMW reads them
               without case (components/interpreter/defines.cpp at
               f4bec41): this is consistency, not a visible bug.
  name-capital  a record `name` that starts with a lower-case letter
               (DEC-0026); one that starts with a digit or a mark passes
               ("36 lecciones de Vivec").
  series       a Book name whose English ends in a numbering and whose
               Spanish does not write it as DEC-0157 says
               (`english_numbering`, `follows`): a bare numeral stays
               bare, with a comma only where the English has one; v, v.
               or Vol. is ", vol. N"; Volume is ", volumen N"; another
               numbering word goes in Spanish after a comma; the numeral
               is the English one. A name over a DEC-0025 budget that
               takes a width rung ("vol." for Volume, "cap.") needs a
               keep row naming the list. And Book
               names, the ancestors' too, that share a Spanish stem but
               end in another word or comma: each own title of a
               minority shape (`series_problems`).

The records of the layer's spell-nofix list keep deliberate misspellings,
so `name-form` and `name-s` do not read them. A mod layer's known names and
counts take in its parent's texts too; only its own strings are reported,
and not where the parent's copy of the record and field has the same
problem, which the parent reports. `typography` counts these rules apart
from its others (`tools/checks/typography.py#NAME_RULES`). Not caught: a
run that starts in lower case, and a name with a letter changed
("Vatinius" for "Vantinius"), which would need fuzzy matching and its
noise.
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass, field

# Every built-in placeholder name as the vanilla English writes it most;
# `tools/checks/typography.py#ENGINE_NAMES` holds the same names in lower
# case (tests/test_name_forms.py pins the two together).
CASED: tuple[str, ...] = (
    'ActionSlideRight', 'ActionReadyMagic', 'ActionPrevWeapon', 'ActionNextWeapon',
    'ActionToggleRun', 'ActionSlideLeft', 'ActionReadyItem', 'ActionPrevSpell',
    'ActionNextSpell', 'ActionRestMenu', 'ActionMenuMode', 'ActionActivate',
    'ActionJournal', 'ActionForward', 'ActionCrouch', 'ActionJump', 'ActionBack',
    'ActionUse', 'ActionRun', 'PCCrimeLevel', 'NextPCRank', 'PCNextRank', 'Faction',
    'PCClass', 'PCName', 'PCRace', 'PCRank', 'Class', 'Cell', 'Race', 'Rank', 'Name')
SPELLED: dict[str, str] = {name.lower(): name for name in CASED}

# The record types whose name is a known name, and the topic ids (a
# Dialogue's `id` field) and cell names.
LABEL_TYPES: frozenset[str] = frozenset({'Npc', 'Creature'})
WORD = re.compile(r"[^\W\d_]+(?:['’-][^\W\d_]+)*")
SEPARATORS = re.compile(r"['’\- ]")
SEGMENTS = re.compile(r'[ -]')
TAG = re.compile(r'<[^>]*>')
# The longest run of words a name spans.
LONGEST = 6


@dataclass(frozen=True)
class Found:
    rule: str
    record: str
    field: str
    snippet: str


@dataclass
class Forms:
    """The known names of a corpus, keyed for lookup."""
    labels: set[str] = field(default_factory=set)     # whole labels and their words
    by_key: dict[str, set[str]] = field(default_factory=lambda: defaultdict(set))
    prefixes: set[str] = field(default_factory=set)   # every prefix of a key
    plurals: dict[str, str] = field(default_factory=dict)  # "rilm" -> "Rilms"


UNSEPARATED = str.maketrans('', '', "'’- ")


def key(text: str) -> str:
    """A spelling with case and separators gone: every form of one name."""
    return text.translate(UNSEPARATED).casefold()


def kind(record: str) -> str:
    return record.split(':', 1)[0]


def labels(texts: Iterable[Text]) -> Iterator[tuple[str, bool]]:
    """(name, from a topic) for the known names among the texts: a label
    that starts with a capital, each part of a cell name, and each
    capitalized word of them. Lower-case topics are phrases, not names."""
    for item in texts:
        record, name, text = item.record, item.field, item.es
        type_ = kind(record)
        topic = type_ == 'Dialogue' and name == 'id'
        if type_ == 'Cell' and name == 'name':
            parts = [p.strip() for p in text.split(',')]
        elif (type_ in LABEL_TYPES and name == 'name') or topic:
            parts = [text.strip()]
        else:
            continue
        for part in parts:
            if not part[:1].isupper():
                continue
            yield part, topic
            for word in part.split(' '):
                if word[:1].isupper() and WORD.fullmatch(word):
                    yield word, topic


def forms_of(names: Iterable[tuple[str, bool]]) -> Forms:
    """The lookup tables of the known names. Only a topic's word gives a
    plural name ("Rilms" of "Santa Rilms"): many surnames end in "s"
    (Gorven Menas) and drop it for another person's name (Mena)."""
    forms = Forms()
    for name, topic in names:
        forms.labels.add(name)
        k = key(name)
        forms.by_key[k].add(name)
        forms.prefixes.update(k[:i] for i in range(1, len(k) + 1))
        if topic and ' ' not in name and name.endswith('s') and len(name) > 3:
            forms.plurals[key(name[:-1])] = name
    return forms


def segments_differ(a: str, b: str) -> bool:
    """Whether two spellings of the same letters differ in case past the
    first letter of a word (a segment between spaces and hyphens)."""
    return any(x[1:] != y[1:] for x, y in zip(SEGMENTS.split(a), SEGMENTS.split(b)))


def variant_of(text: str, name: str) -> bool:
    """Whether `text` spells the known `name` another way."""
    if text.casefold() == name.casefold() and len(text) == len(name):
        return segments_differ(text, name)
    if SEPARATORS.sub('', text) != SEPARATORS.sub('', name):
        return False  # other letters, or other case besides
    # Two words fused ("Balur", "Bal Ur") or a name split ("mar a",
    # "Mara") are other words more often than slips.
    return bool(SEPARATORS.search(text)) and bool(SEPARATORS.search(name))


# Where a spelling stands: record, field, and whether it is reported.
Place = tuple[str, str, bool]


@dataclass
class Scan:
    """What one pass over the texts found."""
    count: Counter[str] = field(default_factory=Counter)  # spellings, known and not
    # (variant, name) -> where the variant stands
    variants: dict[tuple[str, str], list[Place]] = field(
        default_factory=lambda: defaultdict(list))
    # name -> where it stands, for a name the minority spelling
    places: dict[str, list[Place]] = field(default_factory=lambda: defaultdict(list))
    # (singular, plural) -> where the singular stands
    singulars: dict[tuple[str, str], list[Place]] = field(
        default_factory=lambda: defaultdict(list))
    lowered: set[str] = field(default_factory=set)   # singulars seen in lower case


# A word that starts with a capital, not inside a word or a compound; and
# the next word of a run, after one space.
CAPITAL_WORD = re.compile(r"(?<![^\W\d_])(?<!['’\-])[A-ZÀ-ÖØ-Þ][^\W\d_]*(?:['’-][^\W\d_]+)*")
NEXT_WORD = re.compile(r" ([^\W\d_]+(?:['’-][^\W\d_]+)*)")


@dataclass(frozen=True)
class Text:
    """One string a player reads, as the name rules need it."""
    record: str
    field: str
    es: str
    en: str = ''
    own: bool = True    # reported; a mod layer's parent texts only count


def scan(texts: Sequence[Text], forms: Forms, skip: set[str]) -> Scan:
    """Every spelling of a known name that starts with a capital, and every
    singular of a plural name where the English has the possessive that
    hides the "s" ("Rilm's"). `skip` holds lower-case records not to read."""
    out = Scan()
    prefixes, by_key, known, plurals = forms.prefixes, forms.by_key, forms.labels, forms.plurals
    for text in texts:
        if text.record.lower() in skip:
            continue
        where = (text.record, text.field, text.own)
        bare = TAG.sub(' ', text.es) if '<' in text.es else text.es
        for m in CAPITAL_WORD.finditer(bare):
            k = key(m.group(0))
            if k in plurals:
                word = m.group(0)
                if word not in known and (f"{word}'s" in text.en or f"{word}’s" in text.en):
                    out.singulars[(word, plurals[k])].append(where)
            end = m.end()
            for _ in range(LONGEST):
                if k not in prefixes:
                    break
                run = bare[m.start():end]
                for known_name in by_key.get(k, ()):
                    if run == known_name:
                        out.count[run] += 1
                        out.places[run].append(where)
                    elif not run.isupper() and variant_of(run, known_name):
                        out.count[run] += 1
                        out.variants[(run, known_name)].append(where)
                after = NEXT_WORD.match(bare, end)
                if after is None:
                    break
                k += key(after.group(1))
                end = after.end()
    if out.singulars:
        # A singular the texts also write in lower case is a common noun.
        words = {word.casefold() for word, _ in out.singulars}
        lower = re.compile(r'(?<![^\W\d_])(?:' + '|'.join(map(re.escape, sorted(words)))
                           + r')(?![^\W\d_])')
        for text in texts:
            if text.record.lower() not in skip:
                out.lowered.update(m.group(0) for m in lower.finditer(text.es))
    return out


def name_problems(texts: Sequence[Text], skip: set[str]) -> list[Found]:
    """The name-form and name-s problems of the texts that are `own`. A
    mod layer's string that spells a name as its parent's copy of the same
    record and field does is the parent's problem, reported there."""
    forms = forms_of(labels(texts))
    found = scan(texts, forms, skip)
    out: list[Found] = []

    def add(rule: str, places: list[Place], snippet: str) -> None:
        parents = {(record, name) for record, name, own in places if not own}
        out.extend(Found(rule, record, name, snippet) for record, name, own in places
                   if own and (record, name) not in parents)

    for (run, name), places in found.variants.items():
        if run in forms.labels:
            continue  # both spellings are labels (cell Ald-ruhn, topic Ald'ruhn)
        mine, theirs = found.count[run], found.count[name]
        if mine < 2 * theirs:
            add('name-form', places, f'{run!r} for {name!r} ({mine} vs {theirs})')
        if theirs < 2 * mine:
            add('name-form', found.places[name], f'{name!r} for {run!r} ({theirs} vs {mine})')
    for (word, plural), places in found.singulars.items():
        if word.casefold() not in found.lowered:
            add('name-s', places, f'{word!r} for {plural!r}')
    return list(dict.fromkeys(out))


PLACEHOLDER = re.compile(r'%[A-Za-z]+')


def placeholder_case(text: str) -> list[str]:
    """Each built-in placeholder spelled in other case than `CASED` or all
    lower case, as the text spells the name."""
    out: list[str] = []
    for m in PLACEHOLDER.finditer(text):
        body = m.group(0)[1:]
        lower = body.lower()
        for name, spelled in SPELLED.items():
            if lower.startswith(name):
                head = body[:len(name)]
                if head != spelled and head != name:
                    out.append('%' + head)
                break
    return out


def lowered_name(text: Text) -> bool:
    """Whether a record name starts with a lower-case letter."""
    return text.field == 'name' and text.es[:1].islower()


def context(text: str, part: str, width: int = 30) -> str:
    """The text around the first `part`, on one line."""
    at = text.find(part)
    return text[max(0, at - width):at + width].replace('\r', '').replace('\n', '⏎')


def text_problems(texts: Sequence[Text]) -> list[Found]:
    """The placeholder-case and name-capital problems of the texts that are
    `own`, less those the parent's copy of the record and field has too
    (the same token, or the same lower-case name)."""
    def found(text: Text) -> dict[tuple[str, str, str, str], Found]:
        out = {('placeholder-case', text.record, text.field, token):
               Found('placeholder-case', text.record, text.field,
                     f'{token} {context(text.es, token)!r}')
               for token in placeholder_case(text.es)}
        if lowered_name(text):
            out[('name-capital', text.record, text.field, text.es)] = Found(
                'name-capital', text.record, text.field, repr(text.es))
        return out

    own = {key: problem for text in texts if text.own
           for key, problem in found(text).items()}
    if not own:
        return []
    wanted = {(record, name) for _rule, record, name, _what in own}
    parents = {key for text in texts
               if not text.own and (text.record, text.field) in wanted
               for key in found(text)}
    return [problem for key, problem in own.items() if key not in parents]


NUMERAL = r'(?P<n>[IVXLC]+|\d+)'
SEPARATOR = r'(?P<sep>\s*[,:\-–]?\s*)'
# The English numberings (DEC-0157): a volume word, another numbering word,
# or a bare numeral. Case matters: "VI" is a numeral, "vI" volume I.
EN_VOLUME = re.compile(SEPARATOR + r'(?<!\w)(?P<w>v\.?|V\.|[Vv]ol\.?|[Vv]olume|VOLUME)\s*'
                       + NUMERAL + '$')
EN_WORDS: dict[str, str] = {'part': 'parte', 'chapter': 'capítulo', 'book': 'libro',
                            'act': 'acto', 'sermon': 'sermón', 'entry': 'entrada'}
EN_WORD = re.compile(SEPARATOR + r'(?<!\w)(?P<w>[A-Za-z]+)\s+' + NUMERAL + '$')
BARE = re.compile(SEPARATOR + r'(?<![\w\-])' + NUMERAL + '$')
# Not a numbering: a date ("3E 426"), a range, a note or fragment, a
# numbered reference inside the title ("Notes on Lesson 29").
NOT_NUMBERED = re.compile(r'\d\s*E\s*\d|\bE\d|\d+-\d+$|[IVX]+-[IVX]+$'
                          r'|^(?:Note to|Fragment|Fascicle)\b'
                          r'|\b(?:of|on|to|for)\s+(?:Sermon|Lesson|Entry|Chapter|Part|Book)\s+\S+$')
# The Spanish numbering words, "cap." the width rung of DEC-0157.
ES_WORDS: frozenset[str] = frozenset({'vol.', 'volumen', *EN_WORDS.values(), 'cap.'})
ES_WORD = re.compile(SEPARATOR + r'(?<!\w)(?P<w>[^\W\d_]+\.?)\s+' + NUMERAL + '$')


@dataclass(frozen=True)
class Numbering:
    """The numbering that ends a title: its Spanish word ('' bare), whether
    a comma sets it off, the numeral, and the title before it."""
    word: str
    comma: bool
    numeral: str
    stem: str
    mark: str = ''      # the Spanish separator's punctuation as written


def english_numbering(name: str) -> Numbering | None:
    """The numbering an English Book name ends in, as the Spanish must
    write it: v, v., Vol. as "vol.", Volume as "volumen", another
    numbering word in Spanish, a bare numeral bare."""
    name = name.strip()
    if not name or name.isupper() or NOT_NUMBERED.search(name):
        return None
    if (m := EN_VOLUME.search(name)) is not None:
        word = 'volumen' if m.group('w').lower() == 'volume' else 'vol.'
        return Numbering(word, True, m.group('n'), name[:m.start()])
    m = EN_WORD.search(name)
    if m is not None and m.group('w').lower() in EN_WORDS:
        return Numbering(EN_WORDS[m.group('w').lower()], True, m.group('n'), name[:m.start()])
    m = BARE.search(name)
    if m is not None and (m.group('n').isdigit() or len(name.split()) > 1):
        return Numbering('', ',' in m.group('sep'), m.group('n'), name[:m.start()])
    return None


def spanish_numbering(name: str) -> Numbering | None:
    """The numbering a Spanish title ends in, if any."""
    name = name.strip()
    m = ES_WORD.search(name)
    if m is not None and m.group('w').lower() in ES_WORDS:
        # The word as written: "Vol." is no "vol.".
        return Numbering(m.group('w'), ',' in m.group('sep'), m.group('n'), name[:m.start()],
                         m.group('sep').strip())
    m = BARE.search(name)
    if m is None:
        return None
    return Numbering('', ',' in m.group('sep'), m.group('n'), name[:m.start()],
                     m.group('sep').strip())


def shown(numbering: Numbering) -> str:
    return (', ' if numbering.comma else ' ') + ' '.join(
        part for part in (numbering.word, numbering.numeral) if part)


def follows(es: Numbering | None, en: Numbering) -> bool:
    """Whether a Spanish numbering writes the English one: the same
    numeral, comma and word. DEC-0157's width rungs ("vol." for Volume,
    "cap." for Chapter) apply only to a name over a DEC-0025 budget, which
    this module cannot measure: such a name takes a `series` keep row
    naming its list."""
    if es is None or (es.comma, es.numeral) != (en.comma, en.numeral):
        return False
    if es.mark not in ('', ','):
        return False  # "Canción: II", "Crónica - 4"
    return es.word == en.word


def series_key(stem: str) -> str:
    return stem.strip(' ,:-–').casefold()


def is_book_name(text: Text) -> bool:
    return text.field == 'name' and (kind(text.record) == 'Book'
                                     or text.record.startswith('names:Book:'))


def series_problems(texts: Sequence[Text]) -> list[Found]:
    """The `series` rule (DEC-0157): an own Book name whose English ends in
    a numbering writes it as `english_numbering` says, with the English
    numeral; and Book names that share a Spanish stem, ancestors' too,
    take one shape (word and comma). An own title of a minority shape is
    reported; the numeral system is not part of the shape, so a series
    mixes Roman and Arabic where its English does."""
    out: list[Found] = []
    groups: dict[str, list[tuple[Text, Numbering]]] = defaultdict(list)
    for text in texts:
        if not is_book_name(text):
            continue
        es = spanish_numbering(text.es)
        en = english_numbering(text.en) if text.own and text.en else None
        if en is not None:
            if not follows(es, en):
                out.append(Found('series', text.record, text.field,
                                 f'{text.es!r} for {text.en!r}: ends {shown(en)!r}'))
        if es is not None and (en is not None or not text.own or not text.en):
            groups[series_key(es.stem)].append((text, es))
    for members in groups.values():
        shapes = Counter((es.word, es.comma) for _text, es in members)
        if len(shapes) < 2:
            continue
        most = max(shapes.values())
        common = [shape for shape, count in shapes.items() if count == most]
        for text, es in members:
            if text.own and ((es.word, es.comma) not in common or len(common) > 1):
                others = ', '.join(sorted(repr(shown(Numbering(w, c, 'N', '')))
                                          for w, c in shapes if (w, c) != (es.word, es.comma)))
                out.append(Found('series', text.record, text.field,
                                 f'{text.es!r}: its series also ends {others}'))
    return list(dict.fromkeys(out))


def problems(texts: Sequence[Text], skip: set[str]) -> list[Found]:
    """Every name rule's problems (the module docstring)."""
    return text_problems(texts) + name_problems(texts, skip) + series_problems(texts)
