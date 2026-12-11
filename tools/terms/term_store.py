"""Validated, versioned terminology collections shared by all term tools.

Only legacy-v1 is executable. Linguistic knowledge and human qualifications
are separate from its explicit forward lists; recording a form never silently
enables it. Definitions returned to callers are copies, not mutable store state.
"""

from __future__ import annotations

from collections.abc import Callable
import copy
import functools
import json
import os
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal, NotRequired, TypedDict, cast

from tools.checks import deviations
from tools.layout import LayoutError, Tree, tree as layout_tree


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
    """An English sense that is not this term.

    `pattern` is a Python regex matched against the unescaped, unfolded
    English, so it is case-sensitive unless it says `(?i)`. Every span it
    matches is blanked before the term's forms are matched. `scope` limits
    it to one descendant layer's text (`Store._check_scopes`).
    """
    pattern: str
    reason: str
    scope: NotRequired[str]


class NamesOnly(TypedDict):
    """The term is an inventory label: it is enforced in name fields only.
    `scope` limits it to one descendant layer's text (`Store._check_scopes`)."""
    reason: str
    scope: NotRequired[str]


class ScopedForm(TypedDict):
    """A reservation's required English form that holds only in one
    descendant layer's text (`Store._check_scopes`): TD's "outlands" lets its
    "tierras forasteras" pass without core's English ever saying it."""
    form: str
    scope: str
    reason: str


class Narrowing(TypedDict):
    """Another term whose form sits inside this term's forms in another sense.

    Wherever one of this term's forms matches, in every field and names too,
    `term_id` does not match inside that span: "Death Bell" is a flower,
    so bell.legacy's "Bell" does not match inside it. The term must be in
    scope, and one of this term's forms must hold one of its forms as a
    whole word (`Store._resolve`). It is not a sense rule: it excuses no
    finding, so it is never stale, and the forms that claim the span are
    themselves enforced and judged absent like any form.
    """
    term_id: str
    reason: str


class Matching(TypedDict):
    policy: Literal["legacy-v1"]
    forward_english_forms: list[str]
    forward_spanish_forms: list[str]
    excluded_english: NotRequired[list[EnglishExclusion]]
    names_only: NotRequired[NamesOnly]
    narrows: NotRequired[list[Narrowing]]
    # Spanish wordings that hold an accepted form and are still wrong, as
    # "la factor" holds "factor": where a forward English form matches, one
    # of them in the Spanish is a divergence (TOOL-0740). Each must hold an
    # accepted form as whole words, or the forward test already sees it.
    wrong_spanish_forms: NotRequired[list[QualifiedForm]]


class Reservation(TypedDict):
    spanish_forms: list[str]
    required_english_forms: list[str]
    reason: str
    scoped_required_english_forms: NotRequired[list[ScopedForm]]


class Replacement(TypedDict):
    old: str
    new: str
    reason: str
    decision_refs: list[str]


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
    decision_refs: list[str]


class Term(TypedDict):
    id: str
    english: English
    spanish: Spanish
    matching: Matching
    rationale: str
    provenance: Literal["documented", "missing", "partial"]
    rejected: list[QualifiedForm]
    decision_refs: list[str]
    reservations: list[Reservation]
    replacements: list[Replacement]
    retired_replacements: list[Replacement]
    exceptions: list[ExceptionRule]
    legacy_notes: list[str]
    limitations: list[str]
    override: NotRequired[Override]


class Collection(TypedDict):
    """One layer's terminology. The layer itself (id, parent, sources) is
    declared in its layer.toml (plan/261020-0900/D2)."""
    version: int
    terms: list[Term]
    legacy_notes: list[str]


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


def _check_narrowing(layer: str, term: Term, target: ResolvedTerm | None) -> None:
    """A narrowing (`Narrowing`) names a term in scope, and one of the
    narrowing term's forms holds one of the target's as a whole word, so
    it claims a span the target would match."""
    where = f"layer {layer} term {term['id']}"
    if target is None:
        raise ValueError(f"{where}: narrows an unknown term")
    inner = [re.compile(r"(?<!\w)" + re.escape(normalize(form)) + r"(?!\w)")
             for form in target.definition["matching"]["forward_english_forms"]]
    if not any(pattern.search(normalize(form)) for form in term["matching"]["forward_english_forms"]
               for pattern in inner):
        raise ValueError(f"{where}: no form holds a form of {target.definition['id']}, "
                         "so narrows claims nothing")


def scopes(term: Term) -> list[str]:
    """The scope of each of a term's scoped sense rules and required forms."""
    matching = term["matching"]
    found = [rule["scope"] for rule in matching.get("excluded_english", []) if "scope" in rule]
    names_only = matching.get("names_only")
    if names_only is not None and "scope" in names_only:
        found.append(names_only["scope"])
    found += [item["scope"] for reservation in term["reservations"]
              for item in reservation.get("scoped_required_english_forms", [])]
    return found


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


# A decision reference is the token of a DECISIONS.md entry (plan/261022-1259/D3).
DECISION_REF = re.compile(r"DEC-\d{4}")
DECISION_HEADING = re.compile(r"^## (DEC-\d{4})\. (.+)$", re.MULTILINE)


def _refs(value: Any, where: str, decisions: set[str], *, nonempty: bool = False
          ) -> list[str]:
    result = _list(value, where)
    if any(type(v) is not str or not DECISION_REF.fullmatch(v) for v in result):
        raise ValueError(f"{where}: decision references must be DEC-NNNN tokens")
    if len(result) != len(set(result)) or (nonempty and not result):
        raise ValueError(f"{where}: decision references must be unique"
                         + (" and nonempty" if nonempty else ""))
    unknown = set(result) - decisions
    if unknown:
        raise ValueError(f"{where}: unknown decisions {sorted(unknown)}")
    return cast(list[str], result)


def _qualified(value: Any, where: str) -> None:
    for item in _list(value, where):
        obj = _object(item, {"form", "reason"}, set(), where)
        for key in obj:
            _string(obj[key], f"{where}.{key}")


def _term(value: Any, where: str, decisions: set[str],
          name_devs: Callable[[str], frozenset[str] | None] = lambda _scope: None) -> Term:
    """One validated term. `name_devs` gives a scope's live DEV ids when the
    scope is a mod layer, else None: only such a layer's exception may
    excuse a name, one record's under one term, with a plain reason; a
    reason that starts with a DEV id must name a live one of that layer
    (TOOL-0693). Core's names are never excused."""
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
    optional_matching = {"excluded_english", "names_only", "narrows", "wrong_spanish_forms"}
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
            exclusion = _object(exclusion, {"pattern", "reason"}, {"scope"}, where)
            pattern = _string(exclusion["pattern"], f"{where}.excluded_english.pattern")
            _string(exclusion["reason"], f"{where}.excluded_english.reason")
            if "scope" in exclusion:
                _string(exclusion["scope"], f"{where}.excluded_english.scope")
            try:
                re.compile(pattern)
            except re.error as error:
                raise ValueError(f"{where}: invalid excluded_english pattern {pattern!r}: {error}") from error
            if pattern in patterns:
                raise ValueError(f"{where}: duplicate excluded_english pattern {pattern!r}")
            patterns.add(pattern)
    if "names_only" in matching:
        names_only = _object(matching["names_only"], {"reason"}, {"scope"}, where)
        _string(names_only["reason"], f"{where}.names_only.reason")
        if "scope" in names_only:
            _string(names_only["scope"], f"{where}.names_only.scope")
    if "narrows" in matching:
        narrowings = _list(matching["narrows"], f"{where}.narrows")
        if not narrowings:
            raise ValueError(f"{where}: narrows must be nonempty when present")
        targets: set[str] = set()
        for narrowing in narrowings:
            narrowing = _object(narrowing, set(Narrowing.__required_keys__), set(), where)
            target = _string(narrowing["term_id"], f"{where}.narrows.term_id")
            _string(narrowing["reason"], f"{where}.narrows.reason")
            if target == term_id or target in targets:
                raise ValueError(f"{where}: narrows {target!r} twice or itself")
            targets.add(target)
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
    if "wrong_spanish_forms" in matching:
        wrong = _list(matching["wrong_spanish_forms"], f"{where}.wrong_spanish_forms")
        if not wrong:
            raise ValueError(f"{where}: wrong_spanish_forms must be nonempty when present")
        _qualified(wrong, f"{where}.wrong_spanish_forms")
        accepted_words = [normalize(f).split() for f in forward_es]
        for item in wrong:
            words = normalize(item["form"]).split()
            if not any(words != form and any(words[i:i + len(form)] == form
                                             for i in range(len(words) - len(form) + 1))
                       for form in accepted_words):
                raise ValueError(f"{where}: wrong Spanish form {item['form']!r} hides no "
                                 "accepted form, so the forward test already sees it")
    provenance = obj["provenance"]
    if provenance not in ("documented", "missing", "partial"):
        raise ValueError(f"{where}: invalid provenance status")
    # A nonempty rationale documents the term on its own; a decision ref is
    # optional, but must name a live entry (plan/261022-1259/D10).
    _string(obj["rationale"], f"{where}.rationale", empty=provenance != "documented")
    _strings(obj["legacy_notes"], f"{where}.legacy_notes")
    _strings(obj["limitations"], f"{where}.limitations", nonempty=provenance != "documented")
    _refs(obj["decision_refs"], where, decisions)
    _qualified(obj["rejected"], f"{where}.rejected")
    for reservation in _list(obj["reservations"], where):
        reservation = _object(reservation, {"spanish_forms", "required_english_forms", "reason"},
                              {"scoped_required_english_forms"}, where)
        _strings(reservation["spanish_forms"], where, nonempty=True)
        required = _strings(reservation["required_english_forms"], where, nonempty=True)
        _string(reservation["reason"], where)
        if "scoped_required_english_forms" in reservation:
            scoped = _list(reservation["scoped_required_english_forms"],
                           f"{where}.scoped_required_english_forms")
            if not scoped:
                raise ValueError(f"{where}: scoped_required_english_forms must be nonempty when present")
            forms = {normalize(form) for form in required}
            for item in scoped:
                item = _object(item, set(ScopedForm.__required_keys__), set(), where)
                for key in ("form", "scope", "reason"):
                    _string(item[key], f"{where}.scoped_required_english_forms.{key}")
                if normalize(item["form"]) in forms:
                    raise ValueError(f"{where}: scoped required English form {item['form']!r} "
                                     "is required already or twice")
                forms.add(normalize(item["form"]))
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
            live = name_devs(exception["scope"])
            if live is None:
                raise ValueError(f"{where}: prose exceptions cannot exempt names")
            problem = (deviations.note_problem(exception["reason"], live)
                       if exception["reason"].startswith("DEV-") else None)
            if problem is not None:
                raise ValueError(f"{where}: a mod layer's name exception cites a DEV id "
                                 f"as `<DEV id>: <why>`, a live one: {problem}")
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
    def __init__(self, collections: dict[str, Collection], parents: dict[str, str | None],
                 decisions_path: Path, decision_titles: dict[str, str],
                 layout: Tree) -> None:
        self.layout = layout
        self.collections = collections
        self.parents = parents
        self.root_layer = next(name for name, parent in parents.items() if parent is None)
        self.documents: dict[Path, Collection] = {}
        # The index is generated and untracked (plan/261022-1259/D10).
        self.term_index_path = layout.tmp(self.root_layer) / "term-index.md"
        self.decisions_path = decisions_path
        self.decision_titles = decision_titles
        self._resolved: dict[str, dict[str, ResolvedTerm]] = {}
        for layer in sorted(collections):
            self._resolve(layer, set())
        for name, collection in collections.items():
            for term in collection["terms"]:
                for exception in term["exceptions"]:
                    if exception["scope"] not in collections:
                        raise ValueError(f"term {term['id']}: unknown exception scope {exception['scope']}")
                    if name not in self.lineage(exception["scope"]):
                        raise ValueError(f"term {term['id']}: exception scope is outside definition ancestry")
                self._check_scopes(name, term)

    def _check_scopes(self, layer: str, term: Term) -> None:
        """A scoped sense rule or required form (`EnglishExclusion`,
        `NamesOnly`, `ScopedForm`) lives in the collection of the layer
        that defines or overrides the term, and names as its `scope` a
        layer strictly beneath that one. It applies to the rows of the
        scope and of the layers beneath it, and only the scope's own lint
        run judges it, stale or absent (TOOL-0822). With no scope, a rule
        is the defining layer's, as it always was. An override of the term
        between the two layers, the scope included, replaces the whole
        definition, so the rule could apply nowhere: that is an error."""
        where = f"layer {layer} term {term['id']}"
        for scope in scopes(term):
            if scope not in self.collections:
                raise ValueError(f"{where}: unknown rule scope {scope}")
            lineage = self.lineage(scope)
            if layer not in lineage or scope == layer:
                raise ValueError(f"{where}: rule scope {scope} is not a layer beneath {layer}")
            for between in lineage[lineage.index(layer) + 1:]:
                if any(other["id"] == term["id"] for other in self.collections[between]["terms"]):
                    raise ValueError(f"{where}: the override in {between} drops the rule "
                                     f"scoped to {scope}; write it in that override")

    @classmethod
    def load(cls, layout: Tree | None = None, *,
             decisions_path: str | Path | None = None) -> Store:
        """Every layer's collection, as the layout places them."""
        layout = layout or layout_tree()
        documents: dict[Path, Collection] = {}
        for layer in layout.ordered():
            if not layout.has(layer.id, "terms"):
                continue
            path = layout.place(layer.id, "terms")
            try:
                documents[path] = json.loads(path.read_text(), object_pairs_hook=_unique_object)
            except (ValueError, OSError) as exc:
                raise ValueError(f"{path}: {exc}") from exc
        return cls.from_documents(documents, layout=layout, decisions_path=decisions_path)

    @classmethod
    def from_documents(cls, documents: dict[Path, Collection], *,
                       layout: Tree | None = None,
                       decisions_path: str | Path | None = None) -> Store:
        """Validate a complete prospective edit without touching disk or sources.

        Each document belongs to the layer whose terms part the layout places
        at its path; a layer with no document has an empty collection."""
        layout = layout or layout_tree()
        decisions_path = Path(decisions_path or layout.doc("decisions")).resolve()
        titles = dict(DECISION_HEADING.findall(decisions_path.read_text()))
        owner_of = {layout.place(layer.id, "terms").resolve(): layer.id
                    for layer in layout.ordered()}
        parents = {layer.id: layer.parent for layer in layout.ordered()}

        @functools.cache
        def name_devs(scope: str) -> frozenset[str] | None:
            """A mod layer's live DEV ids, read once and only if asked."""
            if scope not in layout.layers or layout.layer(scope).mod is None:
                return None
            return deviations.live_ids(layout, scope)
        collections: dict[str, Collection] = {}
        for path, document in sorted(documents.items()):
            path = path.resolve()
            try:
                if path not in owner_of:
                    raise ValueError("no layer places its terms here")
                name = owner_of[path]
                data = copy.deepcopy(document)
                obj = _object(data, set(Collection.__required_keys__), set(), str(path))
                if type(obj["version"]) is not int or obj["version"] != 1:
                    raise ValueError("expected collection version 1")
                _strings(obj["legacy_notes"], str(path))
                obj["terms"] = [_term(t, str(path), set(titles), name_devs)
                                for t in _list(obj["terms"], str(path))]
                collections[name] = cast(Collection, obj)
            except (ValueError, OSError, LayoutError) as exc:
                raise ValueError(f"{path}: {exc}") from exc
        root = layout.root_id
        if root not in collections:
            raise ValueError(f"the root layer {root} has no term collection")
        for name in parents:
            collections.setdefault(name, cast(Collection, {"version": 1, "terms": [],
                                                           "legacy_notes": []}))
        store = cls(collections, parents, decisions_path, titles, layout)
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
        parent = self.parents[layer]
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
            if key not in inherited and not term["rationale"].strip() and layer != self.root_layer:
                raise ValueError(f"layer {layer}: addition {key} requires rationale")
            ancestry = inherited[key].ancestry if key in inherited else ()
            result[key] = ResolvedTerm(term, layer, layer, (*ancestry, TermVersion(layer, term)))
        for term in collection["terms"]:
            for narrowing in term["matching"].get("narrows", []):
                _check_narrowing(layer, term, result.get(narrowing["term_id"]))
        visiting.remove(layer)
        self._resolved[layer] = result
        return result

    def resolve(self, layer: str | None = None) -> dict[str, ResolvedTerm]:
        layer = layer or self.root_layer
        if layer not in self._resolved:
            raise ValueError(f"unknown layer {layer}")
        return copy.deepcopy(self._resolved[layer])

    def lineage(self, layer: str) -> tuple[str, ...]:
        if layer not in self.collections:
            raise ValueError(f"unknown layer {layer}")
        parent = self.parents[layer]
        return (*self.lineage(parent), layer) if parent is not None else (layer,)

    def ambiguities(self, layer: str | None = None) -> dict[str, list[str]]:
        owners: dict[str, set[str]] = {}
        for term_id, term in self._resolved_for(layer).items():
            for form in term.definition["matching"]["forward_english_forms"]:
                owners.setdefault(normalize(form), set()).add(term_id)
        return {form: sorted(ids) for form, ids in sorted(owners.items()) if len(ids) > 1}

    def _resolved_for(self, layer: str | None) -> dict[str, ResolvedTerm]:
        layer = layer or self.root_layer
        if layer not in self._resolved:
            raise ValueError(f"unknown layer {layer}")
        return self._resolved[layer]

    def lookup(self, query: str, layer: str | None = None) -> list[ResolvedTerm]:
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
        # Each link resolves from the index's own folder (plan/261020-0900/PO10).
        target = os.path.relpath(self.decisions_path, self.term_index_path.resolve().parent)
        for layer in sorted(self.collections):
            lines.extend([f"## {layer}", ""])
            for term_id, resolved in sorted(self._resolved[layer].items()):
                term = resolved.definition
                current = ", ".join(f"[{n}]({target}#{self._decision_anchor(n)})"
                                    for n in term["decision_refs"]) or "none recorded"
                chain = " -> ".join(item.layer for item in resolved.ancestry)
                lines.append(f"- `{term_id}`: {term['english']['canonical']} -> {term['spanish']['preferred']}; "
                             f"origin {resolved.origin}; ancestry {chain}; current {current}; "
                             f"provenance {term['provenance']}.")
            lines.append("")
        return "\n".join(lines)

    def _decision_anchor(self, ref: str) -> str:
        title = f"{ref}. {self.decision_titles[ref]}".lower()
        return re.sub(r"[^\w\- ]", "", title).replace(" ", "-")
