"""Validated, versioned terminology collections shared by all term tools.

Only legacy-v1 is executable. Linguistic knowledge and human qualifications
are separate from its explicit forward lists; recording a form never silently
enables it. Definitions returned to callers are copies, not mutable store state.
"""

from __future__ import annotations

import copy
import json
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal, NotRequired, TypedDict, cast

REPO = Path(__file__).resolve().parent.parent


class English(TypedDict):
    canonical: str
    aliases: list[str]
    inflections: list[str]
    sense: str


class QualifiedForm(TypedDict):
    form: str
    reason: str


class Spanish(TypedDict):
    preferred: str
    inflections: list[str]
    alternatives: list[QualifiedForm]
    unclassified: list[str]


class EnglishExclusion(TypedDict):
    """An English sense that is not this term (TOOLING 328).

    `pattern` is a Python regex matched against the unescaped, unfolded
    English, so it is case-sensitive unless it says `(?i)`. Every span it
    matches is blanked before the term's forms are matched.
    """
    pattern: str
    reason: str


class NamesOnly(TypedDict):
    """The term is an inventory label: it is enforced in name fields only."""
    reason: str


class Matching(TypedDict):
    policy: Literal["legacy-v1"]
    forward_english_forms: list[str]
    forward_spanish_forms: list[str]
    excluded_english: NotRequired[list[EnglishExclusion]]
    names_only: NotRequired[NamesOnly]


class Reservation(TypedDict):
    spanish_forms: list[str]
    required_english_forms: list[str]
    reason: str


class Replacement(TypedDict):
    old: str
    new: str
    reason: str
    decision_refs: list[int]


class ExceptionRule(TypedDict):
    term_id: str
    direction: Literal["forward", "reverse"]
    status: Literal["accepted", "deferred"]
    scope: str
    type: str
    id: str
    field: str
    topic: str
    reason: str


class Override(TypedDict):
    reason: str
    decision_refs: list[int]


class Term(TypedDict):
    id: str
    english: English
    spanish: Spanish
    matching: Matching
    rationale: str
    provenance: Literal["documented", "missing", "partial"]
    rejected: list[QualifiedForm]
    decision_refs: list[int]
    historical_decision_refs: list[int]
    reservations: list[Reservation]
    replacements: list[Replacement]
    retired_replacements: list[Replacement]
    exceptions: list[ExceptionRule]
    legacy_notes: list[str]
    limitations: list[str]
    override: NotRequired[Override]


class Collection(TypedDict):
    version: int
    id: str
    parent: str | None
    en: list[str]
    es: list[str]
    terms: list[Term]
    legacy_notes: list[str]


class SourceLayer(TypedDict):
    id: str
    parent: str | None
    en: list[str]
    es: list[str]


@dataclass(frozen=True)
class TermVersion:
    layer: str
    definition: Term


@dataclass(frozen=True)
class ResolvedTerm:
    definition: Term
    layer: str
    origin: str
    ancestry: tuple[TermVersion, ...]

    def as_dict(self) -> dict[str, Any]:
        """Lossless lookup payload, also used by the human presentation."""
        return {
            "definition": copy.deepcopy(self.definition),
            "layer": self.layer,
            "origin": self.origin,
            "ancestry": [{"layer": item.layer,
                          "definition": copy.deepcopy(item.definition)}
                         for item in self.ancestry],
        }


def normalize(text: str) -> str:
    """The existing case/accent and escaped-whitespace normalization."""
    text = re.sub(r"\\[nrt]", " ", text)
    return "".join(c for c in unicodedata.normalize("NFD", text.lower())
                   if unicodedata.category(c) != "Mn")


def _object(value: Any, required: set[str], optional: set[str], where: str
            ) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError(f"{where}: expected an object")
    missing, unknown = required - value.keys(), value.keys() - required - optional
    if missing or unknown:
        raise ValueError(f"{where}: missing keys {sorted(missing)}; "
                         f"unknown keys {sorted(unknown)}")
    return cast(dict[str, Any], value)


def _string(value: Any, where: str, *, empty: bool = False) -> str:
    if not isinstance(value, str) or (not empty and not value.strip()):
        raise ValueError(f"{where}: expected {'a' if empty else 'a nonempty'} string")
    return value


def _list(value: Any, where: str) -> list[Any]:
    if not isinstance(value, list):
        raise ValueError(f"{where}: expected a list")
    return value


def _strings(value: Any, where: str, *, nonempty: bool = False) -> list[str]:
    result = [_string(v, where) for v in _list(value, where)]
    if nonempty and not result:
        raise ValueError(f"{where}: expected a nonempty list")
    if len(result) != len(set(result)):
        raise ValueError(f"{where}: duplicate entries")
    return result


def _refs(value: Any, where: str, decisions: set[int], *, nonempty: bool = False
          ) -> list[int]:
    result = _list(value, where)
    if any(type(v) is not int or v <= 0 for v in result):
        raise ValueError(f"{where}: decision references must be positive integers")
    if len(result) != len(set(result)) or (nonempty and not result):
        raise ValueError(f"{where}: decision references must be unique"
                         + (" and nonempty" if nonempty else ""))
    unknown = set(result) - decisions
    if unknown:
        raise ValueError(f"{where}: unknown decisions {sorted(unknown)}")
    return cast(list[int], result)


def _qualified(value: Any, where: str) -> None:
    for item in _list(value, where):
        obj = _object(item, {"form", "reason"}, set(), where)
        for key in obj:
            _string(obj[key], f"{where}.{key}")


def _term(value: Any, where: str, decisions: set[int]) -> Term:
    obj = _object(value, set(Term.__annotations__) - {"override"}, {"override"}, where)
    term_id = _string(obj["id"], f"{where}.id")
    if not re.fullmatch(r"[a-z0-9][a-z0-9._-]*", term_id):
        raise ValueError(f"{where}: invalid stable term id {term_id!r}")
    where = f"{where} term {term_id}"
    english = _object(obj["english"], set(English.__required_keys__), set(), where)
    _string(english["canonical"], f"{where}.english.canonical")
    _string(english["sense"], f"{where}.english.sense")
    for key in ("aliases", "inflections"):
        _strings(english[key], f"{where}.english.{key}")
    spanish = _object(obj["spanish"], set(Spanish.__required_keys__), set(), where)
    _string(spanish["preferred"], f"{where}.spanish.preferred")
    for key in ("inflections", "unclassified"):
        _strings(spanish[key], f"{where}.spanish.{key}")
    _qualified(spanish["alternatives"], f"{where}.spanish.alternatives")
    # `from __future__ import annotations` hides NotRequired from TypedDict,
    # so the optional keys are named here, as `override` is for Term.
    optional_matching = {"excluded_english", "names_only"}
    matching = _object(obj["matching"], set(Matching.__annotations__) - optional_matching,
                       optional_matching, where)
    if matching["policy"] != "legacy-v1":
        raise ValueError(f"{where}: unsupported matching policy {matching['policy']!r}")
    if "excluded_english" in matching:
        exclusions = _list(matching["excluded_english"], f"{where}.excluded_english")
        if not exclusions:
            raise ValueError(f"{where}: excluded_english must be nonempty when present")
        patterns: set[str] = set()
        for exclusion in exclusions:
            exclusion = _object(exclusion, set(EnglishExclusion.__required_keys__), set(), where)
            pattern = _string(exclusion["pattern"], f"{where}.excluded_english.pattern")
            _string(exclusion["reason"], f"{where}.excluded_english.reason")
            try:
                re.compile(pattern)
            except re.error as error:
                raise ValueError(f"{where}: invalid excluded_english pattern {pattern!r}: {error}") from error
            if pattern in patterns:
                raise ValueError(f"{where}: duplicate excluded_english pattern {pattern!r}")
            patterns.add(pattern)
    if "names_only" in matching:
        names_only = _object(matching["names_only"], set(NamesOnly.__required_keys__), set(), where)
        _string(names_only["reason"], f"{where}.names_only.reason")
    forward_en = _strings(matching["forward_english_forms"], where, nonempty=True)
    forward_es = _strings(matching["forward_spanish_forms"], where, nonempty=True)
    known_en = {normalize(s) for s in [english["canonical"], *english["aliases"],
                                     *english["inflections"]]}
    known_es = {normalize(s) for s in [spanish["preferred"], *spanish["inflections"],
                                     *spanish["unclassified"],
                                     *(f["form"] for f in spanish["alternatives"])]}
    if any(normalize(f) not in known_en for f in forward_en):
        raise ValueError(f"{where}: forward English forms must be recorded as knowledge")
    if any(normalize(f) not in known_es for f in forward_es):
        raise ValueError(f"{where}: forward Spanish forms must be recorded as accepted knowledge")
    if normalize(spanish["preferred"]) not in {normalize(f) for f in forward_es}:
        raise ValueError(f"{where}: preferred Spanish must be accepted by matching")
    provenance = obj["provenance"]
    if provenance not in ("documented", "missing", "partial"):
        raise ValueError(f"{where}: invalid provenance status")
    _string(obj["rationale"], f"{where}.rationale", empty=provenance != "documented")
    _strings(obj["legacy_notes"], f"{where}.legacy_notes")
    _strings(obj["limitations"], f"{where}.limitations", nonempty=provenance != "documented")
    _refs(obj["decision_refs"], where, decisions, nonempty=provenance == "documented")
    _refs(obj["historical_decision_refs"], where, decisions)
    _qualified(obj["rejected"], f"{where}.rejected")
    for reservation in _list(obj["reservations"], where):
        reservation = _object(reservation, set(Reservation.__required_keys__), set(), where)
        _strings(reservation["spanish_forms"], where, nonempty=True)
        _strings(reservation["required_english_forms"], where, nonempty=True)
        _string(reservation["reason"], where)
    active: dict[str, str] = {}
    accepted = {normalize(form) for form in forward_es}
    for key in ("replacements", "retired_replacements"):
        for replacement in _list(obj[key], where):
            replacement = _object(replacement, set(Replacement.__required_keys__), set(), where)
            for field in ("old", "new", "reason"):
                _string(replacement[field], where)
            _refs(replacement["decision_refs"], where, decisions)
            if key == "replacements":
                old, new = normalize(replacement["old"]), normalize(replacement["new"])
                if new not in accepted:
                    raise ValueError(f"{where}: replacement target {replacement['new']!r} is not accepted")
                if old == new or old in accepted:
                    raise ValueError(f"{where}: replacement cannot retire an accepted form")
                if old in active:
                    raise ValueError(f"{where}: duplicate or conflicting replacement for {old}")
                active[old] = new
    seen_exceptions: set[tuple[str, ...]] = set()
    for exception in _list(obj["exceptions"], where):
        exception = _object(exception, set(ExceptionRule.__required_keys__), set(), where)
        for field in exception:
            _string(exception[field], where, empty=field == "topic")
        if exception["term_id"] != term_id:
            raise ValueError(f"{where}: exception references another term")
        if exception["direction"] not in ("forward", "reverse"):
            raise ValueError(f"{where}: invalid exception direction")
        if exception["status"] not in ("accepted", "deferred"):
            raise ValueError(f"{where}: invalid exception status")
        if exception["field"] == "name" or exception["field"].startswith("rank_names"):
            raise ValueError(f"{where}: prose exceptions cannot exempt names")
        if (exception["type"] == "DialogueInfo") != bool(exception["topic"]):
            raise ValueError(f"{where}: DialogueInfo exceptions require a topic; others use an empty topic")
        identity = tuple(exception[k].lower() for k in
                         ("direction", "scope", "type", "id", "field", "topic"))
        if identity in seen_exceptions:
            raise ValueError(f"{where}: duplicate exception identity {identity}")
        seen_exceptions.add(identity)
    if "override" in obj:
        override = _object(obj["override"], set(Override.__required_keys__), set(), where)
        _string(override["reason"], where)
        _refs(override["decision_refs"], where, decisions, nonempty=True)
    return cast(Term, obj)


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


class Store:
    def __init__(self, root: Path, collections: dict[str, Collection],
                 decisions_path: Path, decision_titles: dict[int, str]) -> None:
        self.root = root
        self.collections = collections
        self.layers: dict[str, SourceLayer] = {
            name: {"id": c["id"], "parent": c["parent"], "en": c["en"], "es": c["es"]}
            for name, c in collections.items()}
        self.documents: dict[Path, Collection] = {}
        self.decisions_path = decisions_path
        self.decision_titles = decision_titles
        self._resolved: dict[str, dict[str, ResolvedTerm]] = {}
        for layer in sorted(collections):
            self._resolve(layer, set())
        for collection in collections.values():
            for term in collection["terms"]:
                for exception in term["exceptions"]:
                    if exception["scope"] not in collections:
                        raise ValueError(f"term {term['id']}: unknown exception scope {exception['scope']}")
                    if collection["id"] not in self.lineage(exception["scope"]):
                        raise ValueError(f"term {term['id']}: exception scope is outside definition ancestry")

    @classmethod
    def load(cls, root: str | Path = REPO / "terms", *,
             decisions_path: str | Path = REPO / "DECISIONS.md") -> Store:
        root = Path(root).resolve()
        paths = sorted(root.glob("*/collection.json")) if root.is_dir() else [root]
        documents: dict[Path, Collection] = {}
        for path in paths:
            try:
                documents[path] = json.loads(path.read_text(), object_pairs_hook=_unique_object)
            except (ValueError, OSError) as exc:
                raise ValueError(f"{path}: {exc}") from exc
        store = cls.from_documents(documents, decisions_path=decisions_path)
        store.root = root
        return store

    @classmethod
    def from_documents(cls, documents: dict[Path, Collection], *,
                       decisions_path: str | Path = REPO / "DECISIONS.md") -> Store:
        """Validate a complete prospective edit without touching disk or sources."""
        decisions_path = Path(decisions_path).resolve()
        titles = {int(number): title for number, title in re.findall(
            r"^## (\d+)\. (.+)$", decisions_path.read_text(), re.MULTILINE)}
        collections: dict[str, Collection] = {}
        owners: dict[str, str] = {}
        es_paths: list[tuple[Path, str]] = []
        for path, document in sorted(documents.items()):
            path = path.resolve()
            try:
                data = copy.deepcopy(document)
                obj = _object(data, set(Collection.__required_keys__), set(), str(path))
                if type(obj["version"]) is not int or obj["version"] != 1:
                    raise ValueError("expected collection version 1")
                name = _string(obj["id"], str(path))
                if not re.fullmatch(r"[a-z0-9][a-z0-9._-]*", name):
                    raise ValueError(f"invalid layer id {name!r}")
                if obj["parent"] is not None:
                    _string(obj["parent"], str(path))
                if name in collections:
                    raise ValueError(f"duplicate layer id {name}")
                _strings(obj["legacy_notes"], str(path))
                for side in ("en", "es"):
                    inputs = _strings(obj[side], f"{path}.{side}")
                    obj[side] = [str((path.parent / p).resolve()) for p in inputs]
                    for source in obj[side]:
                        if source in owners:
                            raise ValueError(f"ambiguous source {source}: {owners[source]} and {name}")
                        owners[source] = name
                        if side == "es":
                            current = Path(source)
                            for prior, owner in es_paths:
                                if current.is_relative_to(prior) or prior.is_relative_to(current):
                                    raise ValueError(f"overlapping Spanish sources: {prior} ({owner}) and {current} ({name})")
                            es_paths.append((current, name))
                obj["terms"] = [_term(t, str(path), set(titles))
                                for t in _list(obj["terms"], str(path))]
                collections[name] = cast(Collection, obj)
            except (ValueError, OSError) as exc:
                raise ValueError(f"{path}: {exc}") from exc
        if "core" not in collections or collections["core"]["parent"] is not None:
            raise ValueError("core must exist and explicitly have no parent")
        root = next(iter(documents)).resolve().parent.parent if documents else REPO / "terms"
        store = cls(root, collections, decisions_path, titles)
        store.documents = copy.deepcopy(documents)
        return store

    def _resolve(self, layer: str, visiting: set[str]) -> dict[str, ResolvedTerm]:
        if layer in self._resolved:
            return self._resolved[layer]
        if layer in visiting:
            raise ValueError(f"layer cycle at {layer}")
        if layer not in self.collections:
            raise ValueError(f"unknown or missing parent layer {layer}")
        visiting.add(layer)
        collection = self.collections[layer]
        parent = collection["parent"]
        if parent is None and layer != "core":
            raise ValueError(f"layer {layer}: only core may have no parent")
        inherited = self._resolve(parent, visiting) if parent is not None else {}
        result = {key: ResolvedTerm(value.definition, layer, value.origin, value.ancestry)
                  for key, value in inherited.items()}
        seen: set[str] = set()
        for term in sorted(collection["terms"], key=lambda t: t["id"]):
            key = term["id"]
            if key in seen:
                raise ValueError(f"layer {layer}: duplicate term id {key}")
            seen.add(key)
            if key in inherited and "override" not in term:
                raise ValueError(f"layer {layer}: undeclared inherited collision {key}; requires override")
            if "override" in term and key not in inherited:
                raise ValueError(f"layer {layer}: unknown override target {key}")
            if key not in inherited and not term["rationale"].strip() and layer != "core":
                raise ValueError(f"layer {layer}: addition {key} requires rationale")
            ancestry = inherited[key].ancestry if key in inherited else ()
            result[key] = ResolvedTerm(term, layer, layer, (*ancestry, TermVersion(layer, term)))
        visiting.remove(layer)
        self._resolved[layer] = result
        return result

    def resolve(self, layer: str = "core") -> dict[str, ResolvedTerm]:
        if layer not in self._resolved:
            raise ValueError(f"unknown layer {layer}")
        return copy.deepcopy(self._resolved[layer])

    def lineage(self, layer: str) -> tuple[str, ...]:
        if layer not in self.collections:
            raise ValueError(f"unknown layer {layer}")
        parent = self.collections[layer]["parent"]
        return (*self.lineage(parent), layer) if parent is not None else (layer,)

    def source_manifest(self) -> dict[str, Any]:
        return {"version": 1, "layers": [
            {"id": collection["id"], "parent": collection["parent"],
             "en": list(collection["en"]), "es": list(collection["es"])}
            for collection in sorted(self.collections.values(), key=lambda c: (len(self.lineage(c["id"])), c["id"]))]}

    def ambiguities(self, layer: str = "core") -> dict[str, list[str]]:
        owners: dict[str, set[str]] = {}
        for term_id, term in self._resolved_for(layer).items():
            for form in term.definition["matching"]["forward_english_forms"]:
                owners.setdefault(normalize(form), set()).add(term_id)
        return {form: sorted(ids) for form, ids in sorted(owners.items()) if len(ids) > 1}

    def _resolved_for(self, layer: str) -> dict[str, ResolvedTerm]:
        if layer not in self._resolved:
            raise ValueError(f"unknown layer {layer}")
        return self._resolved[layer]

    def lookup(self, query: str, layer: str = "core") -> list[ResolvedTerm]:
        needle = normalize(query).strip()
        results: list[ResolvedTerm] = []
        for key, resolved in sorted(self._resolved_for(layer).items()):
            term = resolved.definition
            forms = [key, term["english"]["canonical"], *term["english"]["aliases"],
                     *term["english"]["inflections"], term["spanish"]["preferred"],
                     *term["spanish"]["inflections"], *term["spanish"]["unclassified"],
                     *(item["form"] for item in term["spanish"]["alternatives"]),
                     *(item["form"] for item in term["rejected"])]
            forms.extend(form for reservation in term["reservations"]
                         for form in reservation["spanish_forms"] + reservation["required_english_forms"])
            forms.extend(form for replacement in [*term["replacements"], *term["retired_replacements"]]
                         for form in (replacement["old"], replacement["new"]))
            if needle in (normalize(form) for form in forms):
                results.append(copy.deepcopy(resolved))
        return results

    def decision_index(self) -> str:
        lines = ["# Term-to-decision index", "", "Generated by `just term-index`; edit the collections, not this file.", ""]
        for layer in sorted(self.collections):
            lines.extend([f"## {layer}", ""])
            for term_id, resolved in sorted(self._resolved[layer].items()):
                term = resolved.definition
                current = ", ".join(f"[{n}](../DECISIONS.md#{self._decision_anchor(n)})"
                                    for n in term["decision_refs"]) or "none recorded"
                historical = ", ".join(f"[{n}](../DECISIONS.md#{self._decision_anchor(n)})"
                                       for n in term["historical_decision_refs"]) or "none"
                chain = " -> ".join(item.layer for item in resolved.ancestry)
                lines.append(f"- `{term_id}`: {term['english']['canonical']} -> {term['spanish']['preferred']}; "
                             f"origin {resolved.origin}; ancestry {chain}; current {current}; "
                             f"historical {historical}; provenance {term['provenance']}.")
            lines.append("")
        return "\n".join(lines)

    def _decision_anchor(self, number: int) -> str:
        title = f"{number}. {self.decision_titles[number]}".lower()
        return re.sub(r"[^\w\- ]", "", title).replace(" ", "-")
