"""Behavioral store, lookup and history contract fixtures (PO1, PO2, PO5)."""

from __future__ import annotations

import contextlib
import copy
import io
import json
import re
from pathlib import Path
import tempfile
import unittest
from typing import Any, cast


from fixture_layers import Declared, build, write
from tools.terms import term as cli
from tools.terms.term_store import Collection, Replacement, Store, Term

Layered = tuple[Declared, Collection]


def definition(term_id: str = "outlander.person", english: str = "Outlander",
               spanish: str = "Forastero") -> Term:
    return {
        "id": term_id,
        "english": {"canonical": english, "aliases": [], "inflections": [],
                    "sense": "A person from elsewhere."},
        "spanish": {"preferred": spanish, "inflections": [], "alternatives": [],
                    "unclassified": []},
        "matching": {"policy": "legacy-v1", "forward_english_forms": [english],
                     "forward_spanish_forms": [spanish]},
        "rationale": "Preserve the social distinction.", "provenance": "documented",
        "rejected": [{"form": "Extranjero", "reason": "Different sense."}],
        "decision_refs": ["DEC-0001"],
        "reservations": [], "replacements": [], "retired_replacements": [],
        "exceptions": [], "legacy_notes": [], "limitations": [],
    }


def collection(layer: str, parent: str | None, terms: list[Term]) -> Layered:
    """A layer's declaration and its term collection."""
    return Declared(layer, parent), {"version": 1, "terms": terms, "legacy_notes": []}


class StoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name).resolve()
        self.decisions = self.root / "DECISIONS.md"
        self.decisions.write_text("# Decisions\n\n## DEC-0001. Original choice\nOriginal reason.\n\n"
                                  "## DEC-0002. Mod choice\nA later choice.\n")
        self.trees = 0

    def tearDown(self) -> None:
        self.temp.cleanup()

    def tree(self, *declared: Declared):  # -> layout.Tree
        """A fresh fixture tree declaring `declared`, with the decision log."""
        self.trees += 1
        return build(self.root / f"tree{self.trees}", *declared,
                     decisions=self.decisions.read_text())

    def load(self, *collections: Layered) -> Store:
        tree = self.tree(*(declared for declared, _ in collections))
        documents = {tree.place(declared.id, "terms"): c for declared, c in collections}
        return Store.from_documents(documents, layout=tree)

    def test_same_spelling_concepts_and_changed_rendering_keep_identity(self) -> None:
        one = definition("staff.object", "Staff", "Bastón")
        two = definition("staff.people", "Staff", "Personal")
        store = self.load(collection("core", None, [one, two]))
        self.assertEqual({t.definition["id"] for t in store.lookup("Staff")},
                         {"staff.object", "staff.people"})
        self.assertEqual(store.ambiguities(), {"staff": ["staff.object", "staff.people"]})
        one["spanish"]["preferred"] = "Vara"
        one["matching"]["forward_spanish_forms"] = ["Vara"]
        changed = self.load(collection("core", None, [one, two]))
        self.assertEqual(changed.lookup("Vara")[0].definition["id"], "staff.object")
        self.assertEqual(store.lookup("Bastón")[0].definition["id"], "staff.object")

    def test_complete_override_chain_isolated_and_order_independent(self) -> None:
        core_term = definition()
        core_term["reservations"] = [{"spanish_forms": ["forastero"],
                                      "required_english_forms": ["outlander"], "reason": "Reserved."}]
        child_term = definition(spanish="Fuereño")
        child_term["override"] = {"reason": "Mod register.", "decision_refs": ["DEC-0002"]}
        child_term["decision_refs"] = ["DEC-0002"]
        core = collection("core", None, [core_term])
        child = collection("child", "core", [child_term])
        grand = collection("grand", "child", [definition("new.object", "Box", "Caja")])
        sibling = collection("sibling", "core", [])
        first = self.load(grand, sibling, child, core)
        second = self.load(core, child, sibling, grand)
        result = first.resolve("grand")["outlander.person"]
        self.assertEqual(result.definition["spanish"]["preferred"], "Fuereño")
        self.assertEqual(result.definition["reservations"], [])
        self.assertEqual([v.layer for v in result.ancestry], ["core", "child"])
        self.assertEqual(result.ancestry[0].definition["spanish"]["preferred"], "Forastero")
        self.assertEqual(first.resolve("sibling")["outlander.person"].definition["spanish"]["preferred"], "Forastero")
        self.assertEqual(first.resolve("grand"), second.resolve("grand"))
        result.definition["spanish"]["preferred"] = "Mutated caller copy"
        self.assertEqual(first.resolve("grand")["outlander.person"].definition["spanish"]["preferred"], "Fuereño")

    def test_invalid_ancestry_fails_actionably(self) -> None:
        core = collection("core", None, [definition()])
        cases = [
            ([core, collection("mod", "missing", [])], "missing parent"),
            ([core, collection("a", "b", []), collection("b", "a", [])], "cycle"),
            ([core, collection("mod", None, [])], "exactly one layer"),
            ([collection("core", None, [definition(), definition()])], "duplicate term"),
            ([core, collection("mod", "core", [definition()])], "requires override"),
        ]
        for declarations, message in cases:
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                self.load(*declarations)
        unknown = definition("absent.concept")
        unknown["override"] = {"reason": "Override.", "decision_refs": ["DEC-0002"]}
        with self.assertRaisesRegex(ValueError, "unknown override target"):
            self.load(core, collection("mod", "core", [unknown]))

    def test_overrides_require_complete_definition_reason_and_decision(self) -> None:
        core = collection("core", None, [definition()])
        for edit, message in [
            ({"override": {"reason": "", "decision_refs": ["DEC-0002"]}}, "nonempty"),
            ({"override": {"reason": "Choice", "decision_refs": []}}, "nonempty"),
            ({"override": {"reason": "Choice", "decision_refs": ["DEC-0999"]}}, "unknown decisions"),
        ]:
            modified = cast(dict[str, Any], definition())
            modified.update(cast(dict[str, Any], edit))
            with self.subTest(edit=edit), self.assertRaisesRegex(ValueError, message):
                self.load(core, collection("mod", "core", [cast(Term, modified)]))
        incomplete = cast(dict[str, Any], definition())
        incomplete["override"] = {"reason": "Choice", "decision_refs": ["DEC-0002"]}
        del incomplete["exceptions"]
        with self.assertRaisesRegex(ValueError, "missing keys.*exceptions"):
            self.load(core, collection("mod", "core", [cast(Term, incomplete)]))

    def test_unknown_policies_keys_and_malformed_shapes_rejected(self) -> None:
        for path, value, message in [
            (("matching", "policy"), "morphology-v2", "unsupported matching"),
            (("matching", "context_regex"), ".*", "unknown keys"),
            (("decision_refs",), [True], "DEC-NNNN tokens"),
            (("decision_refs",), [1], "DEC-NNNN tokens"),
            (("decision_refs",), ["DEC-1"], "DEC-NNNN tokens"),
            (("decision_refs",), ["DEC-0999"], "unknown decisions"),
            (("historical_decision_refs",), [], "unknown keys"),
            (("english", "aliases"), "Outlanders", "expected a list"),
            (("rationale",), "", "nonempty string"),
            (("english", "sense"), "", "nonempty string"),
        ]:
            term = cast(dict[str, Any], definition())
            target = term
            for key in path[:-1]:
                target = target[key]
            target[path[-1]] = value
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, message):
                self.load(collection("core", None, [cast(Term, term)]))

    def test_rationale_alone_documents_a_term(self) -> None:
        # plan/261022-1259/D10: a nonempty rationale is the provenance; a
        # decision ref is optional.
        term = definition()
        term["decision_refs"] = []
        store = self.load(collection("core", None, [term]))
        self.assertEqual(store.resolve()[term["id"]].definition["provenance"], "documented")
        term["rationale"] = " "
        with self.assertRaisesRegex(ValueError, "rationale: expected a nonempty string"):
            self.load(collection("core", None, [term]))

    def test_rejections_and_knowledge_do_not_activate_matching_or_fixes(self) -> None:
        term = definition()
        term["english"]["aliases"] = ["Alien"]
        term["english"]["inflections"] = ["Outlanders"]
        term["spanish"]["inflections"] = ["Forasteros"]
        term["spanish"]["alternatives"] = [{"form": "Ajeno", "reason": "Only poetic contexts; human qualification."}]
        store = self.load(collection("core", None, [term]))
        self.assertEqual(store.lookup("Alien")[0].definition["id"], term["id"])
        self.assertEqual(store.lookup("Extranjero")[0].definition["rejected"], term["rejected"])
        self.assertEqual(store.resolve()[term["id"]].definition["matching"]["forward_english_forms"], ["Outlander"])
        self.assertEqual(store.resolve()[term["id"]].definition["matching"]["forward_spanish_forms"], ["Forastero"])
        self.assertEqual(store.resolve()[term["id"]].definition["replacements"], [])

    def test_invalid_active_replacements_fail_but_retired_history_survives(self) -> None:
        term = definition()
        stale: Replacement = {"old": "Antiguo", "new": "Extranjero", "reason": "Old choice.", "decision_refs": ["DEC-0001"]}
        term["retired_replacements"] = [stale]
        store = self.load(collection("core", None, [term]))
        self.assertEqual(store.lookup("Antiguo")[0].definition["retired_replacements"], [stale])
        term["replacements"] = [stale]
        with self.assertRaisesRegex(ValueError, "target.*not accepted"):
            self.load(collection("core", None, [term]))
        term["replacements"] = [{**stale, "old": "Forastero", "new": "Forastero"}]
        with self.assertRaisesRegex(ValueError, "cannot retire an accepted"):
            self.load(collection("core", None, [term]))

    def test_precise_exception_schema_validates_term_scope_topic_direction_and_names(self) -> None:
        term = definition()
        valid = {"term_id": term["id"], "direction": "forward", "status": "deferred",
                 "scope": "core", "type": "DialogueInfo", "id": "123", "field": "text",
                 "topic": "greeting", "reason": "Awaiting book pass."}
        for key, value, message in [("term_id", "another", "another term"),
                                    ("topic", "", "require a topic"),
                                    ("scope", "missing", "unknown exception scope"),
                                    ("direction", "both", "invalid exception direction"),
                                    ("field", "name", "cannot exempt names"),
                                    ("field", "rank_names[0]", "cannot exempt names")]:
            broken = {**valid, key: value}
            cast(dict[str, Any], term)["exceptions"] = [broken]
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, message):
                self.load(collection("core", None, [term]))
        cast(dict[str, Any], term)["exceptions"] = [valid]
        self.assertEqual(self.load(collection("core", None, [term])).resolve()[term["id"]].definition["exceptions"][0]["status"], "deferred")

    def test_layers_come_from_their_declarations(self) -> None:
        # A layer with no collection inherits everything; a collection no
        # layer places is refused; the root layer must have one.
        core = collection("core", None, [definition()])
        tree = self.tree(Declared("core"), Declared("mod", "core"))
        store = Store.from_documents({tree.place("core", "terms"): core[1]}, layout=tree)
        self.assertEqual(store.lineage("mod"), ("core", "mod"))
        self.assertIn("outlander.person", store.resolve("mod"))
        with self.assertRaisesRegex(ValueError, "no layer places its terms here"):
            Store.from_documents({tree.root / "elsewhere.json": core[1]}, layout=tree)
        with self.assertRaisesRegex(ValueError, "root layer core has no term collection"):
            Store.from_documents({}, layout=tree)

    def test_lookup_and_index_expose_missing_provenance(self) -> None:
        term = definition()
        term["provenance"] = "missing"
        term["rationale"] = ""
        term["decision_refs"] = []
        term["limitations"] = ["Awaiting sense separation; legacy acceptance preserved.", "No decision recorded."]
        term["legacy_notes"] = ["Unclassified upstream variants."]
        cited = definition("box.object", "Box", "Caja")
        before = self.decisions.read_bytes()
        store = self.load(collection("core", None, [term, cited]))
        self.assertIn("Awaiting sense separation", store.lookup(term["id"])[0].definition["limitations"][0])
        index = store.decision_index()
        self.assertIn("current none recorded", index)
        # The index is generated under tmp/, never beside the tracked
        # collection (plan/261022-1259/D10).
        self.assertEqual(store.term_index_path, store.layout.tmp("core") / "term-index.md")
        # Each link resolves from the index's own folder (plan/261020-0900/PO10).
        target = re.search(r"\[DEC-0001\]\(([^)#]+)#dec-0001-original-choice\)", index)
        assert target is not None
        resolved = (store.term_index_path.parent / target.group(1)).resolve()
        self.assertEqual(resolved, store.decisions_path)
        self.assertIn("provenance missing", index)
        self.assertEqual(self.decisions.read_bytes(), before)

    def test_human_and_json_lookup_show_same_facts_and_explicit_non_enforcement(self) -> None:
        declared, core = collection("core", None, [definition("staff.object", "Staff", "Bastón"),
                                                   definition("staff.people", "Staff", "Personal")])
        tree = self.tree(declared)
        write(tree.place("core", "terms"), json.dumps(core))
        args = ["Staff"]
        machine, human = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(machine):
            self.assertEqual(cli.main([*args, "--json"], tree), 0)
        with contextlib.redirect_stdout(human):
            self.assertEqual(cli.main(args, tree), 0)
        payload = json.loads(machine.getvalue())
        self.assertEqual(len(payload), 2)
        for row in payload:
            self.assertIn(row["definition"]["id"], human.getvalue())
            self.assertIn(row["definition"]["rationale"], human.getvalue())
            self.assertIn(row["matching_limitations"], human.getvalue())
            self.assertIn(row["decision_links"][0]["title"], human.getvalue())
            self.assertEqual(row["non_enforcement"], {"staff": ["staff.object", "staff.people"]})
        self.assertIn("non_enforcement", human.getvalue())

    def test_duplicate_json_keys_rejected_and_prospective_edit_is_read_only(self) -> None:
        broken = self.tree(Declared("core"))
        write(broken.place("core", "terms"), '{"version": 1, "version": 1}')
        with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
            Store.load(broken)
        store = self.load(collection("core", None, [definition()]))
        prospective = copy.deepcopy(store.documents)
        next(iter(prospective.values()))["terms"][0]["spanish"]["preferred"] = "NEW UNACCEPTED"
        with self.assertRaisesRegex(ValueError, "Spanish.*accepted"):
            Store.from_documents(prospective, layout=store.layout)
        self.assertEqual(store.lookup("Forastero")[0].definition["spanish"]["preferred"], "Forastero")
        self.assertFalse(store.layout.place("core", "terms").exists())

    def test_mod_addition_requires_rationale_even_when_provenance_is_missing(self) -> None:
        term = definition("mod.new")
        term["rationale"] = ""
        term["provenance"] = "missing"
        term["decision_refs"] = []
        term["limitations"] = ["No supporting decision."]
        with self.assertRaisesRegex(ValueError, "addition.*requires rationale"):
            self.load(collection("core", None, []), collection("mod", "core", [term]))

    def test_lookup_finds_active_replacement_without_accepting_old_form(self) -> None:
        term = definition()
        term["replacements"] = [{"old": "Foráneo", "new": "Forastero",
                                  "reason": "Approved replacement.", "decision_refs": ["DEC-0001"]}]
        store = self.load(collection("core", None, [term]))
        found = store.lookup("foraneo")[0].definition
        self.assertEqual(found["id"], term["id"])
        self.assertNotIn("Foráneo", found["matching"]["forward_spanish_forms"])


if __name__ == "__main__":
    unittest.main()
