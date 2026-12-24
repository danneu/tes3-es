#!/usr/bin/env python3
"""Check and safely fix names using the resolved structured terminology store.

Usage: glossary.py check <aligned.tsv> [--explain] [--json]
       glossary.py check --layer <layer> [--explain] [--json]
       glossary.py fix <aligned.tsv> [<src-dir>...] [--dry-run]
       glossary.py candidates <aligned.tsv> [min-count]

Only explicit legacy-v1 form lists enforce terms; linguistic knowledge is
not an implicit matching rule. Ambiguous senses are reported, never combined.

The term exceptions live in the `exceptions` array of each term of a
layer's term collection, not in a TSV, but they keep the policy
every other exception file of the tree keeps (see `tools/tree/keeps.py`): a row
names what it excuses, and a row that excuses nothing is stale. `check`
prints one line per stale row and exits 1. On the root layer it also fails
when the legacy term ledger and the live terms disagree
(tools/terms/ledger.py).

A term's sense rules (`matching.excluded_english`, `matching.names_only`)
excuse a whole class of lines where an exception names one record (the
principle is TOOL-0080). An excluded pattern blanks its spans one
occurrence at a time, so a row stays enforced while one occurrence outside
them remains. Rules never touch a name field. They act in both directions:
an excluded sense cannot authorize a reserved Spanish form either. They
follow the exception stale policy: a rule that excuses no finding is
printed and fails the check. When a rule and an exception cover one row,
the rule takes the credit and the exception goes stale. A rule may name a
`scope`, a layer beneath the one whose collection holds it: it then
narrows only the rows of that layer and the layers beneath it, and only
that layer's run judges it stale. A reservation's
`scoped_required_english_forms` scope a required English form the same
way, and only the scope's run judges it absent
(`tools/terms/term_store.py#Store._check_scopes`, TOOL-0822).

A term's `matching.narrows` is not a sense rule (TOOL-0669): it names a
shorter term its forms hold in another sense, and inside the spans its
forms match that term does not match, in names too
(`CompiledTerm.unclaimed`). It excuses nothing, so it is never stale.

A mod layer has no aligned table. `check --layer <mod>` lints its own
Spanish (`mod_rows`) in its own scope, so every ancestor's terms hold
there. An exception for one of its records takes the mod layer as its
scope, in the collection of the layer whose term it excuses, and only the
mod layer's run judges it stale; that run judges no other layer's rows,
rules or forms (`analyze`'s `judged`). A layer beneath's exception on the
same record, field, topic, term and direction also covers the mod's own
text of it, which revises that layer's; it stays that layer's to judge.
A name takes no exception, save a mod layer's own, which excuses that
one record under that one term (`tools/terms/term_store.py#_term`, TOOL-0693);
no such excuse carries to a child. Its run also
finds each Spanish name its own names share with a different English name
of the layer or its ancestors in one family (`shared_spanish`, TOOL-0671,
TOOL-0916);
a row of its `shared-names-keep` file keeps an intended one.

Every English form a term matches on (`forward_english_forms` and each
reservation's `required_english_forms`) must occur in the English, under
the checker's own matching: folded, as a whole word, past the term's
sense rules. A form that never matches enforces nothing, the way a stale
exception excuses nothing, so `check` prints it as `lint: absent` and
exits 1. That catches an edit that mangles a term's English, as a cite
rename once turned the 1 of "Beram Journal Entry 1" into a cite token, and a
plural or variant spelling the English never uses. The English is the
aligned table plus what it does not pair (`master_texts`): cell names,
topic ids and script source of the English dumps the rows cite.

Rejected designs:
- A term-wide case flag. Lower case is often still the term's own sense
  ("guar hide", "the Odai river"); a case-sensitive pattern names exactly
  the spelling it excludes.
- Topic, speaker or record-type scope. None names a sense better than the
  English does, and a type scope would stop checking every future line of
  that type.
- A rule that also skips a line in the term's own sense that complies
  today: it hides the next divergence.
- Widening a pattern for one record. That record keeps an exception.
"""

import argparse
import collections
from collections.abc import Callable, Collection, Iterable, Iterator, Mapping
import functools
from dataclasses import asdict, dataclass, field
import json
from pathlib import Path
import re
import sys
from typing import Any
import unicodedata

from tools.checks import name_width
from tools.checks.name_width import NameWidths
from tools.edit import sentence_case
from tools.layout import Tree, tree as layout_tree
from tools.tree import english as dumps, keeps, markers
from tools.tree.aligned import AlignedRow, read_aligned, require_unique, said_english
from tools.terms import name_mentions
from tools.terms.term_store import Store, ResolvedTerm, ExceptionRule, Reservation, Term

ID_NAMED = {"Cell", "PathGrid", "Dialogue", "DialogueInfo"}
# A name that OpenMW shows in a list that clips it must fit that list's
# width in the release font (`tools/checks/name_width.py`); any other display
# name has no length limit. A faction rank name stays at 31 characters,
# because the file format gives it a fixed 32-byte field (DEC-0025).
RANK_LIMIT = 31
# A lone "d" standing for "de" in a name: the length rule shortens a name by
# dropping a preposition or article, never by eliding "de" (DEC-0025).
# An apostrophe on either side is a proper name's "d'".
ELIDED_DE = re.compile(r"(?<![\w'’])d(?![\w'’])")
ELIDED_DE_ID = "name-shape.elided-de"
NAME_LENGTH_ID = "name-shape.length"
NAME_WIDTH_ID = "name-shape.width"
# A one-letter abbreviation ("H.", "F.") is never a way to shorten a name
# (DEC-0025); an initial the English name also writes ("G. Lyngas")
# is a person's initial, not an abbreviation.
ONE_LETTER = re.compile(r"(?<![\w.])(\w)\.")
ONE_LETTER_ID = "name-shape.one-letter"
# A word of a person's name that sentence case lowered because the
# proper-noun table lacks it ("Llave de dura gra-Bol"). The person words are
# the capitalized words of the Spanish Npc names of two or more words; a
# one-word Npc name is as often a class or a plant ("Berserker", "Kanet")
# as a person. A hyphenated word counts whole, so "Zelma-Alit" lends no
# "Alit". The English name must write the word with its capital, so a
# Spanish common noun that happens to spell a name passes.
NAME_WORD = re.compile(r"[^\W\d_]+(?:[-'’][^\W\d_]+)*")
LOWERED_NAME_ID = "name-shape.lowered-name"
UNESCAPE = re.compile(r"\\[nrt]")
# Two English names a mod layer's chain shows under one Spanish name in a
# family the player reads side by side (`shared_spanish`, TOOL-0671).
SHARED_NAME_ID = "name-shape.shared-spanish"
# The kinds one inventory or barter list shows together, and the actors
# one fight or dialogue does; every other kind is a family of its own.
ITEM_TYPES = frozenset({"Alchemy", "Apparatus", "Armor", "Book", "Clothing", "Ingredient",
                        "Light", "Lockpick", "MiscItem", "Probe", "RepairItem", "Weapon"})
ACTOR_TYPES = frozenset({"Creature", "Npc"})
# A mod layer's `shared-names-keep` file: names that share their Spanish on
# purpose, each row pinned to the English names it judged.
SHARED_KEEP_COLUMNS = ("family", "spanish", "english", "note")
SHARED_KEEP_PINNED = ("english",)
ExceptionKey = tuple[str, str, str, str, str, str, str]
# A sense rule: (defining layer, term id, rule kind, pattern or "").
RuleKey = tuple[str, str, str, str]


class _NonspacingMarks(dict[int, str | None]):
    """A str.translate table that drops every nonspacing mark (category Mn)
    and keeps any other character, filled one code point at a time as text
    meets it."""

    def __missing__(self, point: int) -> str | None:
        char = chr(point)
        kept = None if unicodedata.category(char) == "Mn" else char
        self[point] = kept
        return kept


_DROP_MARKS = _NonspacingMarks()


def fold(text: str) -> str:
    """The legacy matching fold, intentionally not the identifier fold:
    lower case, canonical decomposition, nonspacing marks dropped."""
    return unicodedata.normalize("NFD", text.lower()).translate(_DROP_MARKS)


def unescape(text: str) -> str:
    return UNESCAPE.sub(" ", text)


def word_re(term: str) -> re.Pattern[str]:
    return re.compile(r"(?<![\w])" + re.escape(fold(term)) + r"(?![\w])")


def is_name(field_name: str) -> bool:
    return field_name == "name" or field_name.startswith("rank_names")


@dataclass(frozen=True)
class Overflow:
    """A name past its limit: which rule, what it measures, what it may."""
    term_id: str
    found: str
    expected: str
    rationale: str


def name_overflow(row: AlignedRow, name: str,
                  widths: NameWidths | None) -> Overflow | None:
    """How `name`, the value of the row's name field, passes its limit, if it does.

    A name in a clipping list is measured in pixels (none without `widths`,
    a tree that ships no font); a faction rank in characters; any other
    name has no limit (DEC-0025).
    """
    budget = (widths.budget(row["type"], row["id"])
              if widths is not None and row["field"] == "name" else None)
    if widths is not None and budget is not None:
        pixels = widths.font.width(name)
        if pixels <= budget.pixels:
            return None
        # A name several records share is held to the narrowest list among
        # them; the record that has that list is named (tools/mods/widths.py).
        holder = widths.holder(row["type"], row["id"])
        shown = f"{budget.label}, {holder}" if holder else budget.label
        return Overflow(
            NAME_WIDTH_ID, f"{pixels} px", f"<= {budget.pixels} px ({shown})",
            f"The {budget.label} list gives a name {budget.pixels} px in the "
            "release font and clips a wider one; it is shortened by the rungs "
            "of DEC-0025.")
    if not row["field"].startswith("rank_names") or len(name) <= RANK_LIMIT:
        return None
    return Overflow(
        NAME_LENGTH_ID, str(len(name)), f"<= {RANK_LIMIT}",
        f"A faction rank name runs to {RANK_LIMIT} characters, the file "
        "format's fixed field (DEC-0025).")


def aligned_inputs(layout: Tree, rows: list[AlignedRow], *,
                   include_texts: bool) -> tuple[NameWidths | None, list[tuple[str, str]]]:
    """Read each cited master once for both name budgets and unpaired text.
    Only masters in the layer's load order contribute to budgets. The fixer
    needs no unpaired text, so it can skip dumps when there is no font.
    """
    if not rows:
        return None, []
    layer = max({row["layer"] for row in rows}, key=lambda name: len(layout.ancestry(name)))
    found = name_width.release_font(layout, layer)
    if found is None and not include_texts:
        return None, []
    sources = {source for row in rows for source in row["en_sources"]}
    cited = {Path(source).resolve(): Path(source) for source in sorted(sources)}
    records: list[dict[str, Any]] = []
    texts: list[tuple[str, str]] = []
    for master in layout.masters(layer):
        path = layout.english(master)
        resolved = path.resolve()
        if resolved not in cited:
            continue
        del cited[resolved]
        data = dumps.load(path)
        if include_texts:
            texts.extend(master_texts(data))
        if found is not None:
            records.extend(name_width.dict_records(data))
    if include_texts:
        for path in cited.values():
            texts.extend(master_texts(dumps.load(path)))
    if found is None:
        return None, texts
    font, problems = found
    if problems:
        raise ValueError("; ".join(problems))
    for item in layout.ancestry(layer):
        for directory in layout.plugin_dirs(item.id):
            for path in sorted(directory.glob("*.json")):
                records.extend(name_width.json_records(path))
    return NameWidths.from_records(font, records), texts


def one_letter_abbreviations(english: str, spanish: str) -> list[str]:
    """One-letter abbreviations in a Spanish name that the English lacks."""
    initials = {match.group(0) for match in ONE_LETTER.finditer(english)}
    return [match.group(0) for match in ONE_LETTER.finditer(spanish)
            if match.group(0) not in initials]


def person_words(rows: Iterable[AlignedRow]) -> frozenset[str]:
    """The capitalized words of the Spanish Npc names of two or more words."""
    words: set[str] = set()
    for row in rows:
        if row["type"] != "Npc" or row["field"] != "name":
            continue
        tokens = NAME_WORD.findall(unescape(row["es"]))
        if len(tokens) > 1:
            words.update(token for token in tokens if token[:1].isupper())
    return frozenset(words)


def lowered_names(english: str, spanish: str, people: frozenset[str]) -> list[str]:
    """Words of a Spanish name that are a person's name word in lower case
    where the English name writes that word with its capital."""
    found: list[str] = []
    for token in NAME_WORD.findall(spanish):
        if not token[:1].islower():
            continue
        capital = token[:1].upper() + token[1:]
        if capital in people and re.search(
                r"(?<![\w'’-])" + re.escape(capital) + r"(?![\w-])", english):
            found.append(token)
    return found


def exception_key(term_id: str, direction: str, scope: str, record_type: str,
                  record_id: str, field_name: str, topic: str) -> ExceptionKey:
    return (term_id, direction, scope, record_type, record_id.lower(),
            field_name, topic.lower())


def key_for_exception(exception: ExceptionRule) -> ExceptionKey:
    return exception_key(exception["term_id"], exception["direction"],
                         exception["scope"], exception["type"], exception["id"],
                         exception["field"], exception["topic"])


def resolver() -> Callable[[str | Path], Path]:
    """`Path.resolve` remembered per path for one pass over the rows: the
    rows cite a few hundred files and directories tens of thousands of times.
    It lives for one pass, not for the process: a long-lived caller (the
    voice UI, the tests' temporary trees) would get a stale answer."""
    seen: dict[str, Path] = {}

    def resolve(path: str | Path) -> Path:
        key = str(path)
        if key not in seen:
            seen[key] = Path(path).resolve()
        return seen[key]
    return resolve


def validate_provenance(store: Store, row: AlignedRow,
                        resolve: Callable[[str | Path], Path] | None = None) -> None:
    """Validate ownership and lineage before trusting a field's scope.

    `resolve` resolves a path (default `Path.resolve`, uncached). A mod
    layer's row is its own Spanish (`mod_rows`), read from the layer's
    store, not from an aligned table's files: its scope must be the layer."""
    resolve = resolve or (lambda path: Path(path).resolve())
    lineage = store.lineage(row["layer"])
    if row["scope"] not in lineage:
        raise ValueError(f"scope {row['scope']!r} is not an ancestor of layer {row['layer']!r}")
    if row["type"] == "DialogueInfo" and not row["topic"]:
        raise ValueError(f"missing topic for DialogueInfo:{row['id']}")
    if store.layout.layer(row["layer"]).mod is not None:
        if row["scope"] != row["layer"]:
            raise ValueError(f"a mod layer's row has scope {row['scope']!r}, "
                             f"not its own layer {row['layer']!r}")
        return
    if len(store.collections) > 1 and (not row["es_sources"] or not row["en_sources"]):
        raise ValueError(f"missing source provenance for mixed-layer input ({row['layer']!r})")
    layout = store.layout
    for source in row["es_sources"]:
        path = resolve(source)
        owners = {layer.id for layer in layout.ordered()
                  if any(path.is_relative_to(resolve(d)) for d in layout.plugin_dirs(layer.id))}
        if owners != {row["layer"]}:
            raise ValueError(f"Spanish source {source!r} has ambiguous or wrong layer ownership")
    for source in row["en_sources"]:
        path = resolve(source)
        owners = {layer.id for layer in layout.ordered()
                  if any(path == resolve(layout.english(m)) for m in layer.masters)}
        if len(owners) != 1 or not owners.issubset(lineage):
            raise ValueError(f"English source {source!r} has ambiguous or wrong layer ownership")


@dataclass
class Diagnostic:
    status: str
    direction: str
    term_id: str
    term: str
    expected: str
    row: AlignedRow
    origin: str
    rationale: str
    decision_refs: list[str]
    explanation: str = ""
    expected_forms: list[str] = field(default_factory=list)
    exception: ExceptionRule | None = None
    rule: dict[str, str] | None = None


def collection_path(store: Store, scope: str) -> str:
    """Where the exceptions of one layer are written, relative to the tree."""
    path = store.layout.place(scope, "terms").resolve()
    try:
        return str(path.relative_to(store.layout.root.resolve()))
    except ValueError:
        return str(path)


def stale_line(store: Store, exception: ExceptionRule) -> str:
    """One stale term exception, in the style every checker prints."""
    return (f"lint: stale {collection_path(store, exception['scope'])} "
            + json.dumps(exception, ensure_ascii=False))


def stale_rule_line(store: Store, rule: dict[str, str]) -> str:
    """One stale sense rule, in the style of a stale exception."""
    return (f"lint: stale {collection_path(store, rule['layer'])} "
            + json.dumps(rule, ensure_ascii=False))


def sense_rules(layer: str, term: Term) -> list[dict[str, str]]:
    """The sense rules one layer's own definition of a term declares, each
    with the layer whose rows it narrows and whose run judges it: its
    `scope`, else `layer` (`Store._check_scopes`)."""
    matching = term["matching"]
    rules = [{"term_id": term["id"], "layer": layer, "scope": exclusion.get("scope", layer),
              "rule": "excluded_english", "pattern": exclusion["pattern"],
              "reason": exclusion["reason"]}
             for exclusion in matching.get("excluded_english", [])]
    if "names_only" in matching:
        names_only = matching["names_only"]
        rules.append({"term_id": term["id"], "layer": layer,
                      "scope": names_only.get("scope", layer), "rule": "names_only",
                      "pattern": "", "reason": names_only["reason"]})
    return rules


def required_forms(layer: str, reservation: Reservation) -> list[tuple[str, str]]:
    """A reservation's required English forms as (judging layer, form): its
    plain forms are the defining `layer`'s, a scoped one its scope's."""
    return ([(layer, form) for form in reservation["required_english_forms"]]
            + [(item["scope"], item["form"])
               for item in reservation.get("scoped_required_english_forms", [])])


def rule_key(rule: dict[str, str]) -> RuleKey:
    return (rule["layer"], rule["term_id"], rule["rule"], rule["pattern"])


@dataclass
class CheckReport:
    findings: list[Diagnostic] = field(default_factory=list)
    stale_exceptions: list[ExceptionRule] = field(default_factory=list)
    used_exceptions: int = 0
    stale_rules: list[dict[str, str]] = field(default_factory=list)
    rule_allowances: int = 0
    # Forms no English text matches (`absent_forms`); filled only when
    # `analyze` is given the master texts.
    absent: list[dict[str, str]] = field(default_factory=list)
    # Case-exceptions `name` rows no Spanish name equals (`stale_case_rows`).
    stale_case_rows: list[sentence_case.NameRow] = field(default_factory=list)
    # A mod layer's `shared-names-keep` rows that excuse nothing (`shared_spanish`).
    stale_kept: list[keeps.Row] = field(default_factory=list)
    # The name mentions (`tools/terms/name_mentions.py`): report-only, so
    # neither their findings nor their stale keep rows count in `stale`.
    mentions: name_mentions.Report | None = None

    def stale(self) -> int:
        return (len(self.stale_exceptions) + len(self.stale_rules) + len(self.stale_case_rows)
                + len(self.stale_kept))

    def count(self, status: str, direction: str | None = None) -> int:
        return sum(item.status == status and (direction is None or item.direction == direction)
                   for item in self.findings)


@dataclass
class CompiledTerm:
    resolved: ResolvedTerm
    english: list[tuple[str, re.Pattern[str]]]
    spanish: list[re.Pattern[str]]
    reservations: list[tuple[list[re.Pattern[str]], list[re.Pattern[str]]]]
    # Each reservation's required English forms in this scope, as
    # (judging layer, form), in the order of its English patterns.
    required: list[list[tuple[str, str]]]
    exclusions: list[tuple[re.Pattern[str], dict[str, str]]] = field(default_factory=list)
    names_only: dict[str, str] | None = None
    # The forms of the terms that narrow this one (`matching.narrows`), as
    # folded whole-word patterns: their spans are another sense's.
    claimed: list[re.Pattern[str]] = field(default_factory=list)
    # `matching.wrong_spanish_forms`, as folded whole-word patterns.
    wrong: list[re.Pattern[str]] = field(default_factory=list)

    def narrowing(self) -> bool:
        """Whether `narrowed` can change what this term matches."""
        return bool(self.exclusions or self.names_only is not None or self.claimed)

    def unclaimed(self, folded: str) -> str:
        """The folded text with the spans other terms claim blanked."""
        for pattern in self.claimed:
            folded = pattern.sub(" ", folded)
        return folded

    def narrowed(self, english: str, field_name: str) -> tuple[str, list[dict[str, str]]]:
        """The folded English this term is matched against, and the rules that narrowed it.

        `english` is the unescaped, unfolded text. The spans of a term that
        narrows this one are blanked in every field, names too: they are
        that term's form, not this one's. A names-only term is matched
        against nothing outside a name field; otherwise each exclusion's
        spans are blanked. A rule is credited when it alone removes at
        least one of the term's occurrences. Sense rules never narrow a
        name field.
        """
        if is_name(field_name) or (not self.exclusions and self.names_only is None):
            return self.unclaimed(fold(english)), []
        if self.names_only is not None:
            return "", [self.names_only]
        before = self.occurrences(self.unclaimed(fold(english)))
        blanked, credited, touched = english, [], []
        for pattern, rule in self.exclusions:
            if pattern.search(english):
                touched.append(rule)
                if self.occurrences(self.unclaimed(fold(pattern.sub(" ", english)))) < before:
                    credited.append(rule)
            blanked = pattern.sub(" ", blanked)
        folded = self.unclaimed(fold(blanked))
        # Rules that only remove occurrences together share the credit.
        if not credited and self.occurrences(folded) < before:
            credited = touched
        return folded, credited

    def occurrences(self, folded: str) -> int:
        return sum(len(pattern.findall(folded)) for _, pattern in self.english)


EnglishIndex = dict[str, list[tuple[int, str, re.Pattern[str]]]]


@dataclass
class CompiledScope:
    terms: list[CompiledTerm]
    # English forms as (term position, folded form, pattern), keyed by the
    # form's first word (see first_word): a form's word_re can only match a
    # text containing that word, so a row's word set selects the few forms
    # worth searching instead of all of them.
    by_first_word: EnglishIndex
    # Positions of terms whose reservations must be checked on every row.
    reserved: list[int]
    # For each reserved position, each reservation's (Spanish forms, required
    # English forms) by first word: the same anchor that makes
    # `by_first_word` safe lets a row's word sets skip a reservation none of
    # whose patterns could match.
    reservation_words: dict[int, list[tuple[frozenset[str], frozenset[str]]]] = field(
        default_factory=dict)


WORD = re.compile(r"\w+")


def first_word(folded_form: str) -> str:
    """The first run of word characters, which word_re anchors as a whole word."""
    words = WORD.findall(folded_form)
    return words[0] if words else ""


def compile_terms(store: Store, scope: str) -> list[CompiledTerm]:
    resolved_scope = store.resolve(scope)
    # Each narrowed term's claimed spans: every form of a term naming it in
    # `matching.narrows` (tools/terms/term_store.py#Narrowing).
    claims: dict[str, list[re.Pattern[str]]] = collections.defaultdict(list)
    for resolved in resolved_scope.values():
        matching = resolved.definition["matching"]
        for narrowing in matching.get("narrows", []):
            claims[narrowing["term_id"]].extend(
                word_re(form) for form in matching["forward_english_forms"])
    # A scoped rule or form holds in its scope and the layers beneath it.
    lineage = store.lineage(scope)
    compiled = []
    for resolved in resolved_scope.values():
        layer = resolved.ancestry[-1].layer
        rules = [rule for rule in sense_rules(layer, resolved.definition)
                 if rule["scope"] in lineage]
        required = [[(judge, form) for judge, form in required_forms(layer, reservation)
                     if judge in lineage]
                    for reservation in resolved.definition["reservations"]]
        compiled.append(CompiledTerm(
            resolved,
            [(fold(form), word_re(form)) for form in
             resolved.definition["matching"]["forward_english_forms"]],
            [word_re(form) for form in resolved.definition["matching"]["forward_spanish_forms"]],
            [([word_re(form) for form in reservation["spanish_forms"]],
              [word_re(form) for _, form in forms])
             for reservation, forms in zip(resolved.definition["reservations"], required)],
            required,
            [(re.compile(rule["pattern"]), rule) for rule in rules
             if rule["rule"] == "excluded_english"],
            next((rule for rule in rules if rule["rule"] == "names_only"), None),
            claims.get(resolved.definition["id"], []),
            [word_re(item["form"]) for item in
             resolved.definition["matching"].get("wrong_spanish_forms", [])]))
    return compiled


def compile_scope(store: Store, scope: str) -> CompiledScope:
    """The scope's compiled terms, with their English forms indexed by first
    word (`first_word`). `word_re` anchors a form at word edges, so a form
    can match only a text that holds its first word as a whole word: a
    text's word set picks the forms worth searching, and the pattern still
    decides. A change to form matching must keep that anchor true, or the
    index hides matches."""
    terms = compile_terms(store, scope)
    index: EnglishIndex = collections.defaultdict(list)
    for position, term in enumerate(terms):
        for form, pattern in term.english:
            index[first_word(form)].append((position, form, pattern))
    reserved = [position for position, term in enumerate(terms) if term.reservations]
    words = {position: [(frozenset(first_word(fold(form)) for form in reservation["spanish_forms"]),
                         frozenset(first_word(fold(form)) for _, form in forms))
                        for reservation, forms in zip(
                            terms[position].resolved.definition["reservations"],
                            terms[position].required)]
             for position in reserved}
    return CompiledScope(terms, dict(index), reserved, words)


def english_matches(scope: CompiledScope, english: str) -> dict[int, set[str]]:
    """The English forms matching a folded text, keyed by term position.

    Each form is its own whole-word pattern. One alternation per scope would
    change which overlapping forms are reported."""
    matched: dict[int, set[str]] = collections.defaultdict(set)
    for word in set(WORD.findall(english)) | {""}:
        for position, form, pattern in scope.by_first_word.get(word, ()):
            # The pattern matches the folded form as a whole word, so a text
            # without the form as a substring cannot match.
            if form in english and pattern.search(english):
                matched[position].add(form)
    return matched


def loaded_scope(scope: str) -> CompiledScope:
    """The layer's compiled terms in the tree in place (tools/layout.py#tree),
    loaded once per process for each tree. The tree is part of the key: a
    test's fixture tree (`layout.override`) must not answer for the
    checkout in a later test of the same process, and the unit-test runner
    reuses its worker processes (tools/checks/unit_tests.py)."""
    return tree_scope(layout_tree(), scope)


@functools.cache
def tree_scope(layout: Tree, scope: str) -> CompiledScope:
    """`loaded_scope` of one tree."""
    return compile_scope(Store.load(layout), scope)


def term_reasons(english: str, field_name: str, scope: str) -> list[dict[str, Any]]:
    """The terms whose matching accepts the unescaped English of one field,
    each with its reasons, for a reader judging the record (`just ctx`,
    batch-extract): {"id", "preferred", "rationale", "rejected"}. A term
    whose sense rules blank every occurrence (`CompiledTerm.narrowed`) is
    left out, as `analyze` leaves it."""
    compiled = loaded_scope(scope)
    out: list[dict[str, Any]] = []
    for position in sorted(english_matches(compiled, fold(english))):
        term = compiled.terms[position]
        if term.narrowing():
            narrowed, _credited = term.narrowed(english, field_name)
            if not term.occurrences(narrowed):
                continue
        definition = term.resolved.definition
        out.append({"id": definition["id"], "preferred": definition["spanish"]["preferred"],
                    "rationale": definition["rationale"],
                    "rejected": [dict(item) for item in definition["rejected"]]})
    return out


SeenForm = tuple[str, str, str, str]  # (judging layer, term id, kind, form)


def form_key(term: CompiledTerm, kind: str, form: str, layer: str | None = None) -> SeenForm:
    """A form's identity; its judging layer is the defining one unless the
    form is scoped (`required_forms`)."""
    return (layer or term.resolved.ancestry[-1].layer, term.resolved.definition["id"], kind, form)


def master_texts(records: Iterable[dict[str, Any]]) -> list[tuple[str, str]]:
    """The English fields tools/tree/align.py leaves unpaired."""
    texts: list[tuple[str, str]] = []
    for record in records:
        kind = record.get("type")
        if kind == "Cell" and record.get("name"):
            texts.append(("name", str(record["name"])))
        elif kind == "Dialogue" and record.get("id"):
            texts.append(("id", str(record["id"])))
        elif kind == "Script" and record.get("text"):
            texts.append(("text", str(record["text"])))
    return texts


def absent_forms(compiled: dict[str, CompiledScope], seen: set[SeenForm],
                 masters: Iterable[tuple[str, str]],
                 judged: Collection[str] | None = None) -> list[dict[str, str]]:
    """The forms of every compiled term that neither `seen` (the aligned
    rows' matches) nor any of the `masters` texts matches, one entry per
    defining layer, term and form; with `judged`, only the forms of terms a
    judged layer defines (`analyze`)."""
    absent: dict[SeenForm, dict[str, str]] = {}
    pending: list[tuple[CompiledTerm, SeenForm, re.Pattern[str]]] = []
    for scope in compiled.values():
        for term in scope.terms:
            defining = term.resolved.ancestry[-1].layer
            wanted = [(defining, "forward", form, pattern)
                      for form, (_, pattern) in zip(
                          term.resolved.definition["matching"]["forward_english_forms"],
                          term.english, strict=True)]
            wanted += [(layer, "required", form, pattern)
                       for forms, (_, patterns) in zip(term.required, term.reservations, strict=True)
                       for (layer, form), pattern in zip(forms, patterns, strict=True)]
            for layer, kind, form, pattern in wanted:
                if judged is not None and layer not in judged:
                    continue
                key = form_key(term, kind, fold(form) if kind == "forward" else form, layer)
                if key not in seen:
                    pending.append((term, key, pattern))
                    absent.setdefault(key, {"term_id": key[1], "layer": key[0],
                                            "kind": kind, "form": form})
    if not absent:
        return []
    # Aligned rows usually leave very few forms to find. A scope's sense
    # rules can differ, so keep each scope's test until one accepts the form.
    for field_name, text in masters:
        original = unescape(text)
        folded = fold(original)
        for term, key, pattern in pending:
            if key not in absent:
                continue
            _, _, kind, form = key
            if kind == "forward":
                if form not in folded or not pattern.search(folded):
                    continue
                if term.narrowing():
                    narrowed, credited = term.narrowed(original, field_name)
                    if (credited or term.claimed) and not pattern.search(narrowed):
                        continue
            else:
                # Required forms need no forward match, only the narrowed text.
                if term.names_only is not None and not is_name(field_name):
                    continue
                narrowed = term.narrowed(original, field_name)[0] if term.narrowing() else folded
                if not pattern.search(narrowed):
                    continue
            del absent[key]
            if not absent:
                return []
    return [absent[key] for key in sorted(absent)]


L10N_TYPE = "L10n"


def l10n_rows(layout: Tree, layers: Iterable[str],
              reference: str | None = None) -> list[AlignedRow]:
    """The UI strings of each layer's l10n files as table rows of type
    `L10n`, id `<context>:<key>`, field `value`, paired by key with the
    pinned English, both as their readable text (`l10n_check.shown_text`):
    OpenMW's catalogs for a translation layer (`tools/checks/l10n_check.py`),
    and for a mod layer's Lua contexts the mod's own, or the layer's for a
    context of its own (tools/mods/catalogs.py#english). The terms hold there too; DEC-0145
    frees these files from the LatAm target, which is `variety`'s, not
    the glossary's. A term exception names such a row by its type and id.
    A missing English file is an error: the `l10n` check, or a mod layer's
    build (tools/mods/catalogs.py), needs it too."""
    from tools.checks import l10n_check
    from tools.mods import catalogs
    reference = reference or l10n_check.DEF_REFERENCE
    out: list[AlignedRow] = []
    for layer in sorted(layers):
        if not layout.has(layer, "l10n"):
            continue
        mod = layout.layer(layer).mod is not None
        pinned = catalogs.english(layout, layer) if mod else {}
        english: dict[str, dict[str, object]] = {}
        for context, key, value in l10n_check.values(str(layout.path(layer, "l10n"))):
            if context not in english:
                if mod and context not in pinned:
                    raise ValueError(f"no English l10n for {context}: {layer} pins none "
                                     "and holds none")
                path = pinned[context] if mod else Path(reference) / context / "en.yaml"
                data, error = l10n_check.load_yaml(str(path))
                if data is None:
                    raise ValueError(f"no English l10n for {context}: {error}")
                english[context] = data
            source = english[context].get(key)
            out.append({"type": L10N_TYPE, "id": f"{context}:{key}", "field": "value",
                        "en": l10n_check.shown_text(source) if isinstance(source, str) else "",
                        "es": l10n_check.shown_text(value), "match": "id", "topic": "",
                        "layer": layer, "scope": layer, "en_sources": [], "es_sources": []})
    return out


def absent_line(store: Store, item: dict[str, str]) -> str:
    """One term form no English text matches, in the style of a stale row."""
    return (f"lint: absent {collection_path(store, item['layer'])} "
            + json.dumps(item, ensure_ascii=False))


def analyze(store: Store, rows: Iterable[AlignedRow],
            widths: NameWidths | None = None,
            masters: Iterable[tuple[str, str]] | None = None,
            judged: Collection[str] | None = None) -> CheckReport:
    """Pure check result, including allowances and unresolved enforcement.

    `widths` measures the names that reach a clipping list (`load_widths`);
    without it every name is held to its character limit. With `masters`,
    the English texts outside the rows (`master_texts`), the report also
    lists the term forms no English matches (`absent_forms`).

    `judged` names the layers whose exceptions (by scope), sense rules and
    term forms (by defining layer) this run answers for, stale or absent:
    by default every translation layer, whose text an aligned table holds.
    A mod layer's text is its own run's (`mod_rows`), so each is judged
    once, by the run that reads the text it excuses.
    """
    rows = list(rows)
    if judged is None:
        judged = {layer.id for layer in store.layout.ordered() if layer.mod is None}
    resolve = resolver()
    checked_provenance: set[tuple[str, str, bool, bool, tuple[str, ...], tuple[str, ...]]] = set()
    for row in rows:
        if row["type"] == L10N_TYPE:
            continue  # an asset, not a plugin record (`l10n_rows`)
        provenance = (row["layer"], row["scope"], row["type"] == "DialogueInfo", bool(row["topic"]),
                      tuple(row["en_sources"]), tuple(row["es_sources"]))
        if provenance not in checked_provenance:
            validate_provenance(store, row, resolve)
            checked_provenance.add(provenance)
    # A judged layer's terms are compiled even with no row of its own, so
    # its forms no English matches are still listed absent.
    scopes = {row["scope"] for row in rows} | {"core"} | set(judged)
    compiled = {scope: compile_scope(store, scope) for scope in sorted(scopes)}
    ambiguities = {scope: store.ambiguities(scope) for scope in scopes}
    # Every layer's exceptions, each under its own scope.
    every: dict[ExceptionKey, ExceptionRule] = {
        key_for_exception(exception): exception
        for scope in store.collections for resolved in store.resolve(scope).values()
        for exception in resolved.definition["exceptions"] if exception["scope"] == scope}
    # Include exceptions whose scope is absent from this input, so they remain
    # visibly stale, but never leak an inherited core exception into a child
    # translation layer.
    allowed = {key: exception for key, exception in every.items() if key[2] in judged}
    used: set[ExceptionKey] = set()
    # A mod layer's own text of a record a layer beneath it excuses (same
    # term, direction, record, field and topic) takes that excuse: the mod's
    # string is a revision of that layer's (plan/261126-1044/C10). Only the
    # excusing layer's run judges it stale, so it counts here apart.
    carried: set[ExceptionKey] = set()

    def mod_row(row: AlignedRow) -> bool:
        return store.layout.layer(row["layer"]).mod is not None

    def beneath(key: ExceptionKey, row: AlignedRow) -> ExceptionKey | None:
        if not mod_row(row):
            return None
        for scope in reversed(store.lineage(row["scope"])[:-1]):
            below = (*key[:2], scope, *key[3:])
            if below in every:
                return below
        return None
    # Every rule a judged layer scopes, so a rule of a layer absent from the
    # input is still visibly stale, as an exception is. A rule is judged by
    # its scope's run, not by the run of the collection that holds it.
    rules: dict[RuleKey, dict[str, str]] = {
        rule_key(rule): rule
        for layer, collection in store.collections.items()
        for definition in collection["terms"] for rule in sense_rules(layer, definition)
        if rule["scope"] in judged}
    used_rules: set[RuleKey] = set()
    # The term forms some row's English matches, for `absent_forms`.
    seen: set[SeenForm] = set()
    report = CheckReport()

    def emit(row: AlignedRow, term: CompiledTerm, direction: str,
             trigger: str, expected: str, expected_forms: list[str], ambiguous: bool = False,
             credited: list[dict[str, str]] | None = None) -> None:
        definition = term.resolved.definition
        key = exception_key(definition["id"], direction, row["scope"], row["type"],
                            row["id"], row["field"], row["topic"])
        status, explanation = "divergence", ""
        applied_exception: ExceptionRule | None = None
        applied_rule: dict[str, str] | None = None
        if credited:
            status, explanation, applied_rule = "allowed", credited[0]["reason"], credited[0]
            used_rules.update(rule_key(rule) for rule in credited)
            report.rule_allowances += 1
        elif ambiguous:
            status = "non-enforcement"
            explanation = "overlapping senses; legacy-v1 cannot select a concept"
        elif key in allowed and (not is_name(row["field"]) or mod_row(row)):
            # The store admits a name exception only for a mod layer
            # (tools/terms/term_store.py#_term).
            status = "allowed"
            explanation = allowed[key]["reason"]
            applied_exception = allowed[key]
            used.add(key)
        elif not is_name(row["field"]) and (below := beneath(key, row)) is not None:
            status = "allowed"
            explanation = every[below]["reason"]
            applied_exception = every[below]
            carried.add(below)
        report.findings.append(Diagnostic(
            status, direction, definition["id"], trigger, expected, row,
            term.resolved.origin, definition["rationale"], definition["decision_refs"],
            explanation, expected_forms, applied_exception, applied_rule))

    for row in rows:
        # A voiced line translates what its recording says (DEC-0538).
        original = unescape(said_english(row))
        # An explicit link `@form#` reads as its form (tools/tree/markers.py).
        english, spanish = fold(original), fold(markers.shown(unescape(row["es"])))
        word_sets: dict[str, set[str]] = {}

        def words_of(text: str) -> set[str]:
            """The text's words, and "" (`english_matches`), once per row."""
            found = word_sets.get(text)
            if found is None:
                found = word_sets[text] = set(WORD.findall(text)) | {""}
            return found
        ambiguous_forms = ambiguities[row["scope"]]
        scope = compiled[row["scope"]]
        matches = english_matches(scope, english)
        for position in sorted(matches.keys() | set(scope.reserved)):
            term = scope.terms[position]
            definition = term.resolved.definition
            hits = matches.get(position, set())
            matched = [form for form, _ in term.english if form in hits]
            term_english, credited = english, []
            if term.narrowing():
                term_english, credited = term.narrowed(original, row["field"])
            if credited or term.claimed:
                narrowed = [form for form, pattern in term.english
                            if form in hits and pattern.search(term_english)]
                if credited and matched and not narrowed:
                    # The rule removed every occurrence: report it as an
                    # allowance only where the term would have fired.
                    if (all(form in ambiguous_forms for form in matched)
                            or not any(pattern.search(spanish) for pattern in term.spanish)):
                        emit(row, term, "forward", definition["english"]["canonical"],
                             definition["spanish"]["preferred"],
                             definition["matching"]["forward_spanish_forms"], credited=credited)
                matched = narrowed
            if masters is not None:
                seen.update(form_key(term, "forward", form) for form in matched)
            if matched:
                ambiguous = all(form in ambiguous_forms for form in matched)
                # A wrong form holds an accepted one ("la factor"), so it
                # fails the row even where an accepted form is found.
                if ambiguous or not any(pattern.search(spanish) for pattern in term.spanish) \
                        or any(pattern.search(spanish) for pattern in term.wrong):
                    emit(row, term, "forward", definition["english"]["canonical"],
                         definition["spanish"]["preferred"],
                         definition["matching"]["forward_spanish_forms"], ambiguous)
            if term.names_only is not None and not is_name(row["field"]):
                continue
            for reservation, forms, (es_patterns, en_patterns), (es_first, en_first) in zip(
                    definition["reservations"], term.required, term.reservations,
                    scope.reservation_words.get(position, ())):
                if masters is not None and not en_first.isdisjoint(words_of(term_english)):
                    seen.update(form_key(term, "required", form, layer)
                                for (layer, form), pattern in zip(forms, en_patterns)
                                if pattern.search(term_english))
                if not es_first.isdisjoint(words_of(spanish)) \
                        and any(pattern.search(spanish) for pattern in es_patterns):
                    # An English spelling shared by senses cannot authorize a
                    # reverse semantic claim either. Unique aliases can select.
                    # An excluded English sense does not authorize it either.
                    ambiguous = (any(form in ambiguous_forms for form, _ in term.english)
                                 and not any(form not in ambiguous_forms for form in matched))
                    if ambiguous or not any(pattern.search(term_english) for pattern in en_patterns):
                        emit(row, term, "reverse", reservation["spanish_forms"][0],
                             reservation["required_english_forms"][0],
                             [form for _, form in forms], ambiguous)
    people = person_words(rows)
    for row in rows:
        if not is_name(row["field"]):
            continue
        # Shape rules, not terms: their own direction keeps them out of the
        # term divergences `fix` rewrites, while `runner.py#metrics` still
        # counts them among the name issues.
        spanish = unescape(row["es"])
        if ELIDED_DE.search(spanish):
            report.findings.append(Diagnostic(
                "divergence", "shape", ELIDED_DE_ID, "d", "de", row, "",
                'A name shortened to fit its length limit drops a preposition '
                'or article; it never writes "d" for "de".', [25]))
        if row["type"] != "Npc":
            for word in lowered_names(original, spanish, people):
                report.findings.append(Diagnostic(
                    "divergence", "shape", LOWERED_NAME_ID, word,
                    word[:1].upper() + word[1:], row, "",
                    "A person's name keeps its capitals in a name; sentence "
                    "case lowers a word the proper-noun table lacks, so the "
                    "word needs a row there.", [30]))
        if row["type"] in ID_NAMED:
            # A cell name is an identifier too (DEC-0025 leaves it alone).
            continue
        overflow = name_overflow(row, row["es"], widths)
        if overflow is not None:
            report.findings.append(Diagnostic(
                "divergence", "shape", overflow.term_id, overflow.found,
                overflow.expected, row, "", overflow.rationale, [25]))
        for abbreviation in one_letter_abbreviations(unescape(row["en"]), spanish):
            report.findings.append(Diagnostic(
                "divergence", "shape", ONE_LETTER_ID, abbreviation, "the full word",
                row, "", "A name never shortens a word to one letter.", [25]))
    report.used_exceptions = len(used) + len(carried)
    report.stale_exceptions = [allowed[key] for key in sorted(allowed.keys() - used)]
    report.stale_rules = [rules[key] for key in sorted(rules.keys() - used_rules)]
    report.stale_case_rows = stale_case_rows(store.layout, rows)
    if masters is not None:
        report.absent = absent_forms(compiled, seen, masters, judged)
    return report


def stale_case_rows(layout: Tree, rows: Iterable[AlignedRow]) -> list[sentence_case.NameRow]:
    """Each layer's case-exceptions `name` rows that no Spanish name of the layer equals.

    Only names sentence case reads count (`sentence_case.SKIP_TYPES` leaves
    Npc and id-like names alone), so a row kept for a name that changed or
    left fails as stale rather than waiting for the next record to match it.
    """
    names: dict[str, set[str]] = collections.defaultdict(set)
    for row in rows:
        if is_name(row["field"]) and row["type"] not in sentence_case.SKIP_TYPES:
            names[row["layer"]].add(unescape(row["es"]))
    return [entry for layer in sorted(names) if layout.has(layer, "case-exceptions")
            for entry in sentence_case.name_rows(str(layout.path(layer, "case-exceptions")))
            if entry.value not in names[layer]]


def mod_rows(layout: Tree, layer: str) -> list[AlignedRow]:
    """A mod layer's own Spanish as rows of its own scope, which resolves
    the terms of every ancestor, core's and a mod parent's alike, with the
    layer's own (`Store.resolve`): each store string with its English
    (tools/mods/store.py#own_english) but a script's literal, which core's
    table leaves out too, and each `names` row once, as `names:<kind>:<English>`.
    A string the plugin takes from an ancestor keeps that ancestor's
    Spanish and English, so the ancestor's own run judges it."""
    from tools.mods import store as mod_store
    rows: list[AlignedRow] = []
    for own, english in mod_store.own_english(layout, layer):
        # An entry no source string has is the build's refusal, not a term's.
        if own.field.endswith(mod_store.LITERAL) or english is None:
            continue
        if own.key[0] == mod_store.NAMES_LOCATION:
            kind, record_id = own.key[1].partition(":")[0], own.location
        else:
            kind, _, record_id = own.location.partition(":")
        rows.append({"type": kind, "id": record_id, "field": own.field, "en": english,
                     "es": own.spanish, "match": "own",
                     "topic": own.key[1] if kind == "DialogueInfo" else "",
                     "layer": layer, "scope": layer, "en_sources": [], "es_sources": []})
    return rows


def mod_masters(store: Store, layer: str,
                strings: list[dict[str, Any]]) -> list[tuple[str, str]]:
    """The English a mod layer's own terms must occur in (`absent_forms`):
    every string of its last build's strings report (`strings`) and the cell
    names, topic ids and scripts of its English dump. No dump is read when
    the layer defines no term and no collection scopes a required form to
    it, since only those are its run's to judge."""
    scoped = any(item["scope"] == layer for collection in store.collections.values()
                 for term in collection["terms"] for reservation in term["reservations"]
                 for item in reservation.get("scoped_required_english_forms", []))
    if not store.collections[layer]["terms"] and not scoped:
        return []
    from tools.mods import source as mod_source
    layout = store.layout
    texts = [(str(row["field"]).removesuffix(":literal"), str(row["english"]))
             for row in strings]
    dump = mod_source.dump_path(layout, layer, mod_source.pin_of(layout, layer).sha256)
    return texts + master_texts(dumps.load(dump))


def name_family(kind: str) -> str:
    """The family a record type's names are told apart within: `item`,
    `actor`, else the type itself."""
    return "item" if kind in ITEM_TYPES else "actor" if kind in ACTOR_TYPES else kind


def english_names(layout: Tree, layer: str,
                  strings: list[dict[str, Any]]) -> dict[tuple[str, str], str]:
    """The English name of each record a mod layer or a mod ancestor of it
    restates, by (type, folded id), as the layer's game shows it: the
    nearest layer's, from the strings report of each one's last build, the
    layer's own given as `strings`."""
    from tools.mods import generate
    reports = [generate.read_strings(layout, item.id)
               for item in layout.ancestry(layer)[:-1] if item.mod is not None]
    return {(str(row["type"]), str(row["id"]).casefold()): str(row["english"])
            for report in [*reports, strings] for row in report if row["field"] == "name"}


def shared_spanish(own: list[AlignedRow], below: list[AlignedRow], kept: keeps.Keeps,
                   shown: Mapping[tuple[str, str], str]
                   ) -> tuple[list[Diagnostic], list[keeps.Row]]:
    """Each Spanish name a mod layer's own name rows (`own`) share, within a
    family (`name_family`), with a different English name of theirs or of
    the layer's ancestors (`below`, nearest layer first), and the rows of
    `kept` that excused nothing.

    English names are one when they have the same words in any order
    (`store.words`): case, spaces, punctuation and a left/right word moved
    are twins the game already pairs. An ancestor's record the layer, or a
    nearer ancestor, restates is the layer's. A `names` row holds no record
    id, so `shown` (`english_names`) tells which records it renames: an
    ancestor's row whose record now has another English name is out of the
    game, and one restated under its own name stays (TOOL-0916). A group of
    ancestors' names alone is the ancestors' runs' to judge. A keep row names
    the family, the Spanish and every English of the group, so a new English
    re-opens it."""
    from tools.mods import store as mod_store
    from tools.tree import align
    named = {kind for kind, (_id, fields) in align.FIELDS.items() if "name" in fields}
    layer = own[0]["layer"] if own else ""
    seen: set[tuple[str, str]] = set()
    groups: dict[tuple[str, str], dict[tuple[str, ...], list[AlignedRow]]] = \
        collections.defaultdict(lambda: collections.defaultdict(list))
    for row in [*own, *below]:
        record = (row["type"], row["id"].casefold())
        if row["field"] != "name" or row["type"] not in named or record in seen:
            continue
        if row["type"] not in ID_NAMED:
            seen.add(record)
        spanish = " ".join(unescape(row["es"]).split())
        if not spanish:
            continue
        twins = tuple(sorted(mod_store.words(row["en"])))
        if row["layer"] != layer and record in shown and \
                tuple(sorted(mod_store.words(shown[record]))) != twins:
            continue
        groups[(name_family(row["type"]), spanish.casefold())][twins].append(row)
    findings: list[Diagnostic] = []
    used: set[keeps.Key] = set()
    for (family, spanish), names in sorted(groups.items()):
        mine = sorted((row for rows in names.values() for row in rows if row["layer"] == layer),
                      key=lambda row: row["id"])
        if len(names) < 2 or not mine:
            continue
        # Spellings that differ in case alone tie on the fold, so the spelling
        # breaks the tie: the pinned English must not follow the set's order.
        english = " | ".join(sorted({" ".join(row["en"].split()) for rows in names.values()
                                     for row in rows}, key=lambda name: (name.casefold(), name)))
        key = kept.match(kept.key(family, spanish, english))
        if key is not None:
            used.add(key)
            continue
        first = mine[0]
        others = [rows[0] for twins, rows in names.items()
                  if twins != tuple(sorted(mod_store.words(first["en"])))]
        findings.append(Diagnostic(
            "divergence", "shape", SHARED_NAME_ID, first["es"],
            "; ".join(f"{row['en']} ({row['type']}:{row['id']}, {row['layer']})"
                      for row in others), first, "",
            "Two different English names the player reads side by side take two "
            "Spanish names; a shared-names-keep row says why they are one thing.", []))
    return findings, kept.stale(used)


def rows_below(layout: Tree, layer: str) -> list[tuple[str, list[AlignedRow]]]:
    """The rows of a mod layer's ancestors as (layer, rows), nearest first:
    each mod ancestor's own (`mod_rows`), then its translation layer's
    aligned table. A tree not aligned yet has no such table; the check
    runner aligns before any mod layer's lint (tools/checks/runner.py)."""
    out: list[tuple[str, list[AlignedRow]]] = []
    for item in reversed(layout.ancestry(layout.layer(layer).parent)):
        if item.mod is not None:
            out.append((item.id, mod_rows(layout, item.id)))
        else:
            path = layout.aligned(item.id)
            if path.is_file():
                out.append((item.id, list(read_aligned(path))))
            break
    return out


def names_below(layout: Tree, layer: str,
                below: list[tuple[str, list[AlignedRow]]] | None = None) -> list[AlignedRow]:
    """The name rows of a mod layer's ancestors, nearest first (`rows_below`)."""
    return [row for _layer, rows in (rows_below(layout, layer) if below is None else below)
            for row in rows if row["field"] == "name"]


def mention_report(store: Store, layer: str, rows: list[AlignedRow],
                   below: list[tuple[str, list[AlignedRow]]]) -> name_mentions.Report:
    """The layer's name mentions (`tools/terms/name_mentions.py`): its own
    rows and its ancestors' (`rows_below`, nearest first)."""
    layout = store.layout
    parts = [name_mentions.part_of(layout, item, item_rows)
             for item, item_rows in reversed(below)]
    parts.append(name_mentions.part_of(layout, layer, rows))
    keep = name_mentions.read_keep(str(layout.place(layer, "name-mentions-keep")))
    return name_mentions.run(parts, name_mentions.term_forms(store, layer), keep)


def check(aligned: str | None = None, explain: bool = False,
          machine: bool = False, layer: str | None = None) -> CheckReport:
    """Lint one layer: a translation layer's aligned table (the file
    `aligned`, else the layer's), or with `layer` a mod layer's own Spanish
    (`mod_rows`), judged against its whole ancestry's terms."""
    store = Store.load()
    if layer is not None and store.layout.layer(layer).mod is not None:
        from tools.mods import generate, widths as mod_widths
        strings = generate.read_strings(store.layout, layer)
        rows = mod_rows(store.layout, layer)
        rows += l10n_rows(store.layout, {layer})
        report = analyze(store, rows, mod_widths.lint_widths(store.layout, layer),
                         mod_masters(store, layer, strings), {layer})
        kept = keeps.read(str(store.layout.place(layer, "shared-names-keep")),
                          SHARED_KEEP_COLUMNS, pinned=SHARED_KEEP_PINNED)
        below = rows_below(store.layout, layer)
        shared, report.stale_kept = shared_spanish(
            [row for row in rows if row["field"] == "name"],
            names_below(store.layout, layer, below), kept,
            english_names(store.layout, layer, strings))
        report.findings += shared
        report.mentions = mention_report(store, layer, rows, below)
    else:
        rows = list(read_aligned(aligned or store.layout.aligned(layer)))
        report_rows = rows
        widths, masters = aligned_inputs(store.layout, rows, include_texts=True)
        rows += l10n_rows(store.layout, {row["layer"] for row in rows})
        report = analyze(store, rows, widths, masters)
        report.mentions = mention_report(store, store.layout.layer(layer).id, report_rows, [])
        if store.layout.layer(layer).id == store.layout.root_id:
            from tools.terms import ledger
            found = ledger.check(store.layout, {key: term.definition
                                                for key, term in store.resolve().items()})
            if found:
                raise ValueError("; ".join(found))
    if machine:
        print(json.dumps(asdict(report), ensure_ascii=False, indent=2))
    else:
        for item in report.findings:
            if item.status == "allowed" and not explain:
                continue
            row = item.row
            columns = [row["type"], row["id"], row["field"], item.term, item.expected,
                       row["en"][:80], row["es"][:80], row["topic"], row["layer"],
                       row["scope"], ",".join(row["es_sources"]), item.term_id,
                       item.direction, item.status, item.origin]
            if explain:
                columns += [item.explanation, item.rationale,
                            ",".join(map(str, item.decision_refs)),
                            json.dumps(item.expected_forms, ensure_ascii=False),
                            json.dumps(item.exception or item.rule, ensure_ascii=False)]
            print("\t".join(columns))
    for exception in report.stale_exceptions:
        print(stale_line(store, exception), file=sys.stderr)
    for rule in report.stale_rules:
        print(stale_rule_line(store, rule), file=sys.stderr)
    for item in report.absent:
        print(absent_line(store, item), file=sys.stderr)
    for kept_row in report.stale_kept:
        print(kept_row.stale_line("lint"), file=sys.stderr)
    for entry in report.stale_case_rows:
        print(f"lint: stale {entry.path}:{entry.line} name {entry.value}: "
              "no Spanish name equals it", file=sys.stderr)
    print(f"check: {report.count('divergence', 'forward')} divergences, "
          f"{report.count('divergence', 'reverse')} reserved-word misuses, "
          f"{report.used_exceptions} allowed by term exceptions, "
          f"{report.rule_allowances} allowed by sense rules, "
          f"{report.stale()} stale, {len(report.absent)} absent forms, "
          f"{report.count('non-enforcement')} non-enforcement", file=sys.stderr)
    if report.mentions is not None:
        for mention in report.mentions.mentions:
            if mention.status == "miss" or explain:
                print(mention.line(), file=sys.stderr)
        for kept_row in report.mentions.stale:
            print(kept_row.stale_line(name_mentions.LABEL), file=sys.stderr)
        print(report.mentions.summary(), file=sys.stderr)
    shapes = collections.Counter(item.term_id for item in report.findings
                                 if item.direction == "shape")
    print(f'check: {shapes[ELIDED_DE_ID]} names with "d" for "de", '
          f"{shapes[NAME_LENGTH_ID]} over the length limit, "
          f"{shapes[NAME_WIDTH_ID]} wider than their list, "
          f"{shapes[ONE_LETTER_ID]} with a one-letter abbreviation, "
          f"{shapes[LOWERED_NAME_ID]} with a person's name lowered, "
          f"{shapes[SHARED_NAME_ID]} sharing another name's Spanish", file=sys.stderr)
    return report


def candidates(aligned: str, min_count: int) -> None:
    seen: dict[tuple[str, str], collections.Counter[tuple[str, str]]] = collections.defaultdict(
        collections.Counter)
    for row in read_aligned(aligned):
        if not is_name(row["field"]) or row["en"] == row["es"] or not row["en"].strip():
            continue
        seen[(row["scope"], row["en"])][(row["es"], row["type"])] += 1
    output = []
    for (scope, english), variants in seen.items():
        distinct = len({spanish for spanish, _ in variants})
        if distinct >= min_count:
            rendering = " | ".join(f"{spanish} ({count} {kind})"
                                   for (spanish, kind), count in variants.most_common())
            output.append((distinct, sum(variants.values()), scope, english, rendering))
    for count, _, scope, english, rendering in sorted(output,
            key=lambda item: (-item[0], -item[1], item[2], item[3])):
        print(f"{count}\t{english}\t{rendering}\t{scope}")


def match_case(source: str, target: str) -> str:
    if source.isupper() and len(source) > 1:
        return target.upper()
    if source[:1].isupper():
        return target[:1].upper() + target[1:]
    return target[:1].lower() + target[1:]


def substitute(text: str, retired: str, replacement: str) -> str:
    # Keep legacy replacement semantics (case-insensitive, accent-sensitive),
    # even though the checker itself folds accents.
    pattern = re.compile(r"(?<!\w)" + re.escape(retired) + r"(?!\w)", re.IGNORECASE)
    return pattern.sub(lambda match: match_case(match.group(0), replacement), text)


def proposed_name(row: AlignedRow, terms: list[ResolvedTerm]) -> str:
    name = row["es"]
    english = fold(row["en"]).strip()
    replacements: dict[tuple[int, int], str] = {}
    for resolved in terms:
        for replacement in resolved.definition["replacements"]:
            pattern = re.compile(r"(?<!\w)" + re.escape(replacement["old"]) + r"(?!\w)", re.IGNORECASE)
            for match in pattern.finditer(name):
                span = match.span()
                target = match_case(match.group(), replacement["new"])
                if any(span[0] < prior[1] and prior[0] < span[1]
                       and (span != prior or target != prior_target)
                       for prior, prior_target in replacements.items()):
                    raise ValueError(f"fix: conflicting replacement instructions for {row['type']}:{row['id']}")
                replacements[span] = target
    for resolved in sorted(terms, key=lambda item: len(item.definition["english"]["canonical"])):
        term = resolved.definition
        if any(fold(form).strip() == english for form in term["matching"]["forward_english_forms"]):
            name = term["spanish"]["preferred"]
        else:
            for replacement in term["replacements"]:
                name = substitute(name, replacement["old"], replacement["new"])
    return name


def protected_records(paths: Iterable[Path]) -> set[tuple[str, str]]:
    protected: set[tuple[str, str]] = set()
    for path in paths:
        for line in path.read_text(encoding="utf-8").splitlines():
            record = line.split("#", 1)[0].strip().split("\t", 1)[0]
            if not record:
                continue
            kind, separator, identifier = record.partition(":")
            if not separator or not identifier:
                raise ValueError(f"invalid protected record in {path}: {line!r}")
            protected.add((kind, identifier.lower()))
    return protected


def json_files(dirs: Iterable[str]) -> Iterator[Path]:
    paths = {path.resolve() for root in dirs for path in Path(root).rglob("*.json")}
    yield from sorted(paths)


def fix(aligned: str, src_dirs: list[str], dry: bool = False,
        protected_paths: Iterable[Path] | None = None) -> None:
    store = Store.load()
    rows = list(read_aligned(aligned))
    widths, _ = aligned_inputs(store.layout, rows, include_texts=False)
    report = analyze(store, rows, widths)
    names = require_unique(row for row in rows if row["field"] == "name")
    if any(item.status == "non-enforcement" and item.row["field"] == "name"
           for item in report.findings):
        raise ValueError("fix: ambiguous term senses in names; no files written")
    if protected_paths is None:
        from tools.checks.variety import protected_lists
        protected_paths = [Path(path) for layer in store.layout.ordered()
                           for path in protected_lists(layer.id)]
    protected = protected_records(protected_paths)
    plan: dict[tuple[Path, str, str], tuple[str, str]] = {}
    available = set(json_files(src_dirs))
    unresolved = too_long = skipped = 0
    resolved_scopes = {scope: store.resolve(scope) for scope in {row["scope"] for row in names}}
    bad_by_row: dict[int, list[str]] = collections.defaultdict(list)
    for item in report.findings:
        if item.direction == "forward" and item.status == "divergence":
            bad_by_row[id(item.row)].append(item.term_id)
    for row in names:
        if row["type"] in ID_NAMED:
            continue
        if (row["type"], row["id"].lower()) in protected:
            skipped += 1
            continue
        resolved = resolved_scopes[row["scope"]]
        bad = [resolved[term_id] for term_id in bad_by_row[id(row)]]
        if not bad:
            continue
        want = proposed_name(row, bad)
        if want == row["es"]:
            unresolved += 1
            print(f"fix: {row['type']}:{row['id']}: no approved rule", file=sys.stderr)
            continue
        overflow = name_overflow(row, want, widths)
        if overflow is not None:
            too_long += 1
            print(f"fix: {row['type']}:{row['id']}: {overflow.found}, "
                  f"over {overflow.expected.removeprefix('<= ')}", file=sys.stderr)
            continue
        if not row["es_sources"]:
            raise ValueError("fix: missing exact Spanish source provenance; regenerate alignment")
        for source in row["es_sources"]:
            path = Path(source).resolve()
            if path not in available:
                raise ValueError(f"fix: source {source!r} missing from requested source directories")
            key = (path, row["type"], row["id"].lower())
            proposed = (row["es"], want)
            if key in plan and plan[key] != proposed:
                raise ValueError(f"fix: conflicting proposed names for {key}")
            plan[key] = proposed
    pending: list[tuple[Path, list[dict[str, Any]]]] = []
    found: set[tuple[Path, str, str]] = set()
    for path in sorted({key[0] for key in plan}):
        data: list[dict[str, Any]] = json.loads(path.read_text(encoding="utf-8"))
        for record in data:
            key = (path, str(record.get("type", "")), str(record.get("id", "")).lower())
            if key not in plan:
                continue
            if key in found:
                raise ValueError(f"fix: ambiguous duplicate source record {key}")
            old, want = plan[key]
            if record.get("name") != old or "DELETED" in str(record.get("flags", "")):
                raise ValueError(f"fix: stale or conflicting name in {path}: {key[1:]}")
            found.add(key)
            record["name"] = want
        pending.append((path, data))
    if found != plan.keys():
        raise ValueError("fix: stale alignment: a selected record is missing; no files written")
    for (path, kind, identifier), (old, want) in sorted(plan.items()):
        print("\t".join([kind, identifier, old, want, str(path)]))
    if not dry:
        for path, data in pending:
            path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"fix: {len(plan)} names in {len(pending)} files{' (dry run)' if dry else ''}; "
          f"{too_long} too long, {unresolved} with no rule, {skipped} protected", file=sys.stderr)


def main(argv: list[str]) -> int:
    """The exit status: 1 on a stale term exception or rule or an absent
    form, 0 otherwise."""
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    candidate = commands.add_parser("candidates")
    candidate.add_argument("aligned")
    candidate.add_argument("min_count", type=int, nargs="?", default=2)
    checker = commands.add_parser("check")
    fixer = commands.add_parser("fix")
    fixer.add_argument("aligned")
    checker.add_argument("aligned", nargs="?",
                         help="an aligned table (default: the --layer's own)")
    checker.add_argument("--layer", help="the layer to lint; a mod layer's own Spanish "
                         "takes no table")
    checker.add_argument("--explain", action="store_true")
    checker.add_argument("--json", action="store_true", dest="machine")
    fixer.add_argument("src_dirs", nargs="*",
                       help="plugin directories (default: every layer's)")
    fixer.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv[1:])
    try:
        if args.command == "candidates":
            candidates(args.aligned, args.min_count)
        elif args.command == "check":
            if (args.aligned is None) == (args.layer is None):
                parser.error("check takes exactly one of an aligned table and --layer")
            report = check(args.aligned, args.explain, args.machine, args.layer)
            if report.stale() or report.absent:
                return 1
        else:
            from tools.layout import tree
            layout = tree()
            fix(args.aligned, args.src_dirs or [str(d) for layer in layout.ordered()
                                                for d in layout.plugin_dirs(layer.id)],
                args.dry_run)
    except (ValueError, OSError) as error:
        parser.exit(1, f"glossary: {error}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
