"""The name rules of `typography`: one spelling per name, and placeholders
and record names in their case (TOOL-0500).

Four rules over the texts `tools/checks/typography.py#texts` yields:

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


def problems(texts: Sequence[Text], skip: set[str]) -> list[Found]:
    """Every name rule's problems (the module docstring)."""
    return text_problems(texts) + name_problems(texts, skip)
