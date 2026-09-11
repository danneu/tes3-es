#!/usr/bin/env python3
"""Check and safely fix names using the resolved structured terminology store.

Usage: glossary.py check <terms-dir> <aligned.tsv> [--explain] [--json]
       glossary.py fix <terms-dir> <aligned.tsv> <src-dir>... [--dry-run]
       glossary.py candidates <aligned.tsv> [min-count]

Only explicit legacy-v1 form lists enforce terms; linguistic knowledge is
not an implicit matching rule. Ambiguous senses are reported, never combined.

The term exceptions live in the `exceptions` array of each term of
`terms/<layer>/collection.json`, not in a TSV, but they keep the policy
every other exception file of the tree keeps (see `scripts/keeps.py`): a row
names what it excuses, and a row that excuses nothing is stale. `check`
prints one line per stale row and exits 1.
"""

import argparse
import collections
from collections.abc import Iterable, Iterator
from dataclasses import asdict, dataclass, field
import json
from pathlib import Path
import re
import sys
from typing import Any
import unicodedata

from aligned import AlignedRow, read_aligned, require_unique
from term_store import Store, ResolvedTerm, ExceptionRule

ID_NAMED = {"Cell", "PathGrid", "Dialogue", "DialogueInfo"}
NAME_LIMIT = 31
HERE = Path(__file__).resolve().parents[1]
UNESCAPE = re.compile(r"\\[nrt]")
ExceptionKey = tuple[str, str, str, str, str, str, str]


def fold(text: str) -> str:
    """The legacy matching fold, intentionally not the identifier fold."""
    return "".join(char for char in unicodedata.normalize("NFD", text.lower())
                   if unicodedata.category(char) != "Mn")


def unescape(text: str) -> str:
    return UNESCAPE.sub(" ", text)


def word_re(term: str) -> re.Pattern[str]:
    return re.compile(r"(?<![\w])" + re.escape(fold(term)) + r"(?![\w])")


def is_name(field_name: str) -> bool:
    return field_name == "name" or field_name.startswith("rank_names")


def exception_key(term_id: str, direction: str, scope: str, record_type: str,
                  record_id: str, field_name: str, topic: str) -> ExceptionKey:
    return (term_id, direction, scope, record_type, record_id.lower(),
            field_name, topic.lower())


def key_for_exception(exception: ExceptionRule) -> ExceptionKey:
    return exception_key(exception["term_id"], exception["direction"],
                         exception["scope"], exception["type"], exception["id"],
                         exception["field"], exception["topic"])


def validate_provenance(store: Store, row: AlignedRow) -> None:
    """Validate ownership and lineage before trusting a field's scope."""
    lineage = store.lineage(row["layer"])
    if row["scope"] not in lineage:
        raise ValueError(f"scope {row['scope']!r} is not an ancestor of layer {row['layer']!r}")
    if row["type"] == "DialogueInfo" and not row["topic"]:
        raise ValueError(f"missing topic for DialogueInfo:{row['id']}")
    if len(store.collections) > 1 and (not row["es_sources"] or not row["en_sources"]):
        raise ValueError(f"missing source provenance for mixed-layer input ({row['layer']!r})")
    for source in row["es_sources"]:
        path = Path(source).resolve()
        owners = {layer for layer, collection in store.collections.items()
                  if any(path.is_relative_to(Path(root)) for root in collection["es"])}
        if owners != {row["layer"]}:
            raise ValueError(f"Spanish source {source!r} has ambiguous or wrong layer ownership")
    for source in row["en_sources"]:
        path = Path(source).resolve()
        owners = {layer for layer, collection in store.collections.items()
                  if any(path == Path(root) for root in collection["en"])}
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
    decision_refs: list[int]
    explanation: str = ""
    expected_forms: list[str] = field(default_factory=list)
    exception: ExceptionRule | None = None


def collection_path(store: Store, scope: str) -> str:
    """Where the exceptions of one layer are written, relative to the tree."""
    for path, document in store.documents.items():
        if document["id"] == scope:
            try:
                return str(Path(path).resolve().relative_to(HERE))
            except ValueError:
                return str(path)
    return f"terms/{scope}/collection.json"


def stale_line(store: Store, exception: ExceptionRule) -> str:
    """One stale term exception, in the style every checker prints."""
    return (f"lint: stale {collection_path(store, exception['scope'])} "
            + json.dumps(exception, ensure_ascii=False))


@dataclass
class CheckReport:
    findings: list[Diagnostic] = field(default_factory=list)
    stale_exceptions: list[ExceptionRule] = field(default_factory=list)
    used_exceptions: int = 0

    def count(self, status: str, direction: str | None = None) -> int:
        return sum(item.status == status and (direction is None or item.direction == direction)
                   for item in self.findings)


@dataclass
class CompiledTerm:
    resolved: ResolvedTerm
    english: list[tuple[str, re.Pattern[str]]]
    spanish: list[re.Pattern[str]]
    reservations: list[tuple[list[re.Pattern[str]], list[re.Pattern[str]]]]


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


WORD = re.compile(r"\w+")


def first_word(folded_form: str) -> str:
    """The first run of word characters, which word_re anchors as a whole word."""
    words = WORD.findall(folded_form)
    return words[0] if words else ""


def compile_terms(store: Store, scope: str) -> list[CompiledTerm]:
    return [CompiledTerm(
        resolved,
        [(fold(form), word_re(form)) for form in
         resolved.definition["matching"]["forward_english_forms"]],
        [word_re(form) for form in resolved.definition["matching"]["forward_spanish_forms"]],
        [([word_re(form) for form in reservation["spanish_forms"]],
          [word_re(form) for form in reservation["required_english_forms"]])
         for reservation in resolved.definition["reservations"]])
        for resolved in store.resolve(scope).values()]


def compile_scope(store: Store, scope: str) -> CompiledScope:
    terms = compile_terms(store, scope)
    index: EnglishIndex = collections.defaultdict(list)
    for position, term in enumerate(terms):
        for form, pattern in term.english:
            index[first_word(form)].append((position, form, pattern))
    reserved = [position for position, term in enumerate(terms) if term.reservations]
    return CompiledScope(terms, dict(index), reserved)


def english_matches(scope: CompiledScope, english: str) -> dict[int, set[str]]:
    """The English forms matching a folded text, keyed by term position."""
    matched: dict[int, set[str]] = collections.defaultdict(set)
    for word in set(WORD.findall(english)) | {""}:
        for position, form, pattern in scope.by_first_word.get(word, ()):
            if pattern.search(english):
                matched[position].add(form)
    return matched


def analyze(store: Store, rows: Iterable[AlignedRow]) -> CheckReport:
    """Pure check result, including allowances and unresolved enforcement."""
    rows = list(rows)
    checked_provenance: set[tuple[str, str, bool, bool, tuple[str, ...], tuple[str, ...]]] = set()
    for row in rows:
        provenance = (row["layer"], row["scope"], row["type"] == "DialogueInfo", bool(row["topic"]),
                      tuple(row["en_sources"]), tuple(row["es_sources"]))
        if provenance not in checked_provenance:
            validate_provenance(store, row)
            checked_provenance.add(provenance)
    scopes = {row["scope"] for row in rows} | {"core"}
    compiled = {scope: compile_scope(store, scope) for scope in sorted(scopes)}
    ambiguities = {scope: store.ambiguities(scope) for scope in scopes}
    allowed: dict[ExceptionKey, ExceptionRule] = {}
    # Include exceptions whose scope is absent from this input, so they remain
    # visibly stale, but never leak an inherited core exception into a child.
    for scope in store.collections:
        for resolved in store.resolve(scope).values():
            for exception in resolved.definition["exceptions"]:
                if exception["scope"] == scope:
                    allowed[key_for_exception(exception)] = exception
    used: set[ExceptionKey] = set()
    report = CheckReport()

    def emit(row: AlignedRow, term: CompiledTerm, direction: str,
             trigger: str, expected: str, expected_forms: list[str], ambiguous: bool = False) -> None:
        definition = term.resolved.definition
        key = exception_key(definition["id"], direction, row["scope"], row["type"],
                            row["id"], row["field"], row["topic"])
        status, explanation = "divergence", ""
        applied_exception: ExceptionRule | None = None
        if ambiguous:
            status = "non-enforcement"
            explanation = "overlapping senses; legacy-v1 cannot select a concept"
        elif key in allowed and not is_name(row["field"]):
            status = "allowed"
            explanation = allowed[key]["reason"]
            applied_exception = allowed[key]
            used.add(key)
        report.findings.append(Diagnostic(
            status, direction, definition["id"], trigger, expected, row,
            term.resolved.origin, definition["rationale"], definition["decision_refs"],
            explanation, expected_forms, applied_exception))

    for row in rows:
        english, spanish = fold(unescape(row["en"])), fold(unescape(row["es"]))
        ambiguous_forms = ambiguities[row["scope"]]
        scope = compiled[row["scope"]]
        matches = english_matches(scope, english)
        for position in sorted(matches.keys() | set(scope.reserved)):
            term = scope.terms[position]
            definition = term.resolved.definition
            hits = matches.get(position, set())
            matched = [form for form, _ in term.english if form in hits]
            if matched:
                ambiguous = all(form in ambiguous_forms for form in matched)
                if ambiguous or not any(pattern.search(spanish) for pattern in term.spanish):
                    emit(row, term, "forward", definition["english"]["canonical"],
                         definition["spanish"]["preferred"],
                         definition["matching"]["forward_spanish_forms"], ambiguous)
            for reservation, (es_patterns, en_patterns) in zip(
                    definition["reservations"], term.reservations):
                if any(pattern.search(spanish) for pattern in es_patterns):
                    # An English spelling shared by senses cannot authorize a
                    # reverse semantic claim either. Unique aliases can select.
                    ambiguous = (any(form in ambiguous_forms for form, _ in term.english)
                                 and not any(form not in ambiguous_forms for form in matched))
                    if ambiguous or not any(pattern.search(english) for pattern in en_patterns):
                        emit(row, term, "reverse", reservation["spanish_forms"][0],
                             reservation["required_english_forms"][0],
                             reservation["required_english_forms"], ambiguous)
    report.used_exceptions = len(used)
    report.stale_exceptions = [allowed[key] for key in sorted(allowed.keys() - used)]
    return report


def check(terms: str, aligned: str, explain: bool = False,
          machine: bool = False) -> CheckReport:
    store = Store.load(terms)
    report = analyze(store, read_aligned(aligned))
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
                            json.dumps(item.exception, ensure_ascii=False)]
            print("\t".join(columns))
    for exception in report.stale_exceptions:
        print(stale_line(store, exception), file=sys.stderr)
    print(f"check: {report.count('divergence', 'forward')} divergences, "
          f"{report.count('divergence', 'reverse')} reserved-word misuses, "
          f"{report.used_exceptions} allowed by term exceptions, "
          f"{len(report.stale_exceptions)} stale, "
          f"{report.count('non-enforcement')} non-enforcement", file=sys.stderr)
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


def fix(terms: str, aligned: str, src_dirs: list[str], dry: bool = False,
        protected_paths: Iterable[Path] | None = None) -> None:
    store = Store.load(terms)
    rows = list(read_aligned(aligned))
    report = analyze(store, rows)
    names = require_unique(row for row in rows if row["field"] == "name")
    if any(item.status == "non-enforcement" and item.row["field"] == "name"
           for item in report.findings):
        raise ValueError("fix: ambiguous term senses in names; no files written")
    protected = protected_records(protected_paths if protected_paths is not None else
                                  [HERE / "spell-nofix.txt", HERE / "variety-keep.txt"])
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
        if len(want) > NAME_LIMIT:
            too_long += 1
            print(f"fix: {row['type']}:{row['id']}: {len(want)} characters, over {NAME_LIMIT}",
                  file=sys.stderr)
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
    """The exit status: 1 on a stale term exception, 0 otherwise."""
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    candidate = commands.add_parser("candidates")
    candidate.add_argument("aligned")
    candidate.add_argument("min_count", type=int, nargs="?", default=2)
    checker = commands.add_parser("check")
    fixer = commands.add_parser("fix")
    for command in (checker, fixer):
        command.add_argument("terms")
        command.add_argument("aligned")
    checker.add_argument("--explain", action="store_true")
    checker.add_argument("--json", action="store_true", dest="machine")
    fixer.add_argument("src_dirs", nargs="+")
    fixer.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv[1:])
    try:
        if args.command == "candidates":
            candidates(args.aligned, args.min_count)
        elif args.command == "check":
            report = check(args.terms, args.aligned, args.explain, args.machine)
            if report.stale_exceptions:
                return 1
        else:
            fix(args.terms, args.aligned, args.src_dirs, args.dry_run)
    except (ValueError, OSError) as error:
        parser.exit(1, f"glossary: {error}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
