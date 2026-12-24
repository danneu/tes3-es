"""Behavioral matching, identity and editing guarantees of the term consumer."""

import contextlib
import io
import json
from pathlib import Path
import tempfile
from typing import Any
import unittest
from unittest.mock import patch

from tools import layout
from tools.checks.name_width import MAGIC_SELECTION, FontWidths, NameWidths
from tools.tree.aligned import AlignedRow
from tools.terms import glossary
from tools.terms.term_store import Collection, ExceptionRule, Store, Term


def term(identifier: str = "ring", english: str = "Ring", spanish: str = "Anillo") -> Term:
    return {
        "id": identifier,
        "english": {"canonical": english, "aliases": [], "inflections": [], "sense": "A fixture concept."},
        "spanish": {"preferred": spanish, "inflections": [], "alternatives": [], "unclassified": []},
        "matching": {"policy": "legacy-v1", "forward_english_forms": [english],
                     "forward_spanish_forms": [spanish]},
        "rationale": "An explicit fixture choice.", "provenance": "documented",
        "rejected": [], "decision_refs": ["DEC-0018"],
        "reservations": [], "replacements": [], "retired_replacements": [],
        "exceptions": [], "legacy_notes": [], "limitations": [],
    }


class TermsCheckerTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.tsv = self.root / "aligned.tsv"
        # Each layer is declared by its first collection: one master named
        # after it and one plugin directory translating that master.
        self.sources: dict[str, Path] = {}
        self.documents: dict[str, Collection] = {}

    def tree(self) -> layout.Tree:
        return layout.Tree(self.root)

    def collection(self, layer: str, terms: list[Term], parent: str | None = None) -> None:
        if layer not in self.sources:
            layout.write_layer(self.root, layer, parent, [layer], [(f"{layer}-es", layer)])
            self.sources[layer] = self.tree().plugin_dirs(layer)[0]
            self.sources[layer].mkdir(parents=True)
            decisions = self.tree().doc("decisions")
            if not decisions.exists():
                decisions.parent.mkdir(parents=True, exist_ok=True)
                decisions.write_text("# Decisions\n\n## DEC-0018. A fixture decision\n",
                                     encoding="utf-8")
        document: Collection = {"version": 1, "terms": terms, "legacy_notes": []}
        self.documents[layer] = document
        path = self.tree().place(layer, "terms")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(document), encoding="utf-8")

    def row(self, english: str = "Ring", spanish: str = "Wrong", *,
            layer: str = "core", scope: str | None = None, identifier: str = "same",
            kind: str = "DialogueInfo", field: str = "text", topic: str = "one",
            source: Path | None = None) -> AlignedRow:
        return {
            "type": kind, "id": identifier, "field": field,
            "en": english, "es": spanish, "match": "id", "topic": topic if kind == "DialogueInfo" else "",
            "layer": layer, "scope": scope or layer,
            "en_sources": [str(self.tree().english(layer))],
            "es_sources": [str(source or self.sources[layer] / "records.json")],
        }

    def report(self, rows: list[AlignedRow]) -> glossary.CheckReport:
        return glossary.analyze(Store.load(self.tree()), rows)

    def table(self, rows: list[AlignedRow]) -> None:
        keys = list(AlignedRow.__annotations__)
        lines = ["\t".join(keys)]
        for row in rows:
            values = dict(row)
            lines.append("\t".join(json.dumps(values[key]) if key.endswith("_sources")
                                   else str(values.get(key, "")) for key in keys))
        self.tsv.write_text("\n".join(lines) + "\n", encoding="utf-8")
        # `check` reads the English dumps the rows cite (glossary.master_texts).
        for path in {Path(source) for row in rows for source in row["en_sources"]}:
            if not path.exists():
                self.dump([], path)

    def dump(self, records: list[dict[str, Any]], path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(records), encoding="utf-8")

    def source(self, records: list[dict[str, Any]], layer: str = "core",
               name: str = "records.json") -> Path:
        path = self.sources[layer] / name
        path.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
        return path

    def fix(self, *, dry: bool = False, protected: list[Path] | None = None) -> None:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()), \
                layout.override(self.tree()):
            glossary.fix(str(self.tsv), [str(path) for path in self.sources.values()],
                         dry=dry, protected_paths=protected or [])

    def test_whole_words_case_accents_and_escaped_whitespace(self) -> None:
        self.collection("core", [term("ebony", "Ebony", "Ébano")])
        for english, spanish, divergent in (
                ("EBONY", "ebano", 0), (r"text\nEbony", r"texto\r\tÉBANO", 0),
                ("preEbony", "wrong", 0), ("Ebony_suffix", "wrong", 0),
                ("Ebony", "preÉbano", 1), ("Ebony", "Ébanos", 1),
                ("(Ebony)", "wrong", 1)):
            with self.subTest(english=english, spanish=spanish):
                self.assertEqual(self.report([self.row(english, spanish)]).count("divergence"), divergent)

    def test_recorded_inflections_do_not_expand_forward_or_reverse(self) -> None:
        outlander = term("outlander", "Outlander", "Forastero")
        outlander["english"]["inflections"] = ["Outlanders"]
        outlander["spanish"]["inflections"] = ["Forasteros"]
        outlander["reservations"] = [{"spanish_forms": ["forastero", "forasteros"],
                                      "required_english_forms": ["outlander", "outlanders", "outland"],
                                      "reason": "Reserved for the local social distinction."}]
        self.collection("core", [outlander])
        self.assertEqual(self.report([self.row("Outlanders", "wrong")]).findings, [])
        self.assertEqual(self.report([self.row("outland", "Forasteros")]).findings, [])
        self.assertEqual(self.report([self.row("Outlander", "Forasteros")]).count("divergence", "forward"), 1)
        self.assertEqual(self.report([self.row("stranger", "Forasteros")]).count("divergence", "reverse"), 1)

    def test_a_reservation_s_phrases_are_found_by_their_first_word(self) -> None:
        # The reservation loop skips a row whose words hold no form's first
        # word; a phrase, accents, case and edge marks must still reach it.
        lord = term("lord", "Lord", "Señor")
        lord["reservations"] = [{"spanish_forms": ["señor feudal", "-alto señor"],
                                 "required_english_forms": ["liege lord", "high-lord"],
                                 "reason": "Reserved."}]
        self.collection("core", [lord])
        for english, spanish, misuses in (
                ("a knight", "¡SEÑOR FEUDAL!", 1), ("a knight", "el -Alto señor", 1),
                ("my liege lord", "el señor feudal", 0), ("the High-Lord", "el -alto señor", 0),
                ("a knight", "señores feudales", 0), ("a knight", "elseñor feudal", 0)):
            with self.subTest(english=english, spanish=spanish):
                self.assertEqual(self.report([self.row(english, spanish)])
                                 .count("divergence", "reverse"), misuses)
        self.assertEqual(self.absent([self.row("my liege lord", "x"),
                                      self.row("the high-lord", "x")]), [])
        self.assertEqual(self.absent([self.row("my liege lord", "x")]),
                         [("required", "high-lord")])

    def test_construct_is_a_whole_word_not_a_stem(self) -> None:
        self.collection("core", [term("construct", "Construct", "Autómata")])
        self.assertEqual(self.report([self.row("A Construct", "incorrecto")]).count("divergence"), 1)
        self.assertEqual(self.report([self.row("A Construct", "Un autómata")]).findings, [])
        for english in ("constructed", "reconstruct", "constructs", "construct_thing"):
            with self.subTest(english=english):
                self.assertEqual(self.report([self.row(english, "incorrecto")]).findings, [])

    def test_a_case_exception_name_row_must_match_a_name(self) -> None:
        """Intent: a `name` row of case-exceptions that no Spanish name equals is stale.
        Why it exists: the "Ministerio de la Verdad" key rows outlived the names they kept.
        Scenario: one row matches a Book name, one matches only an Npc name (a type
        sentence case never touches), one matches nothing."""
        self.collection("core", [term()])
        table = self.tree().place("core", "case-exceptions")
        table.parent.mkdir(parents=True, exist_ok=True)
        table.write_text("# kind\tvalue\taction\treason\n"
                         "name\tLibro Vivo\tkeep\ta title\n"
                         "name\tSeñor Npc\tkeep\ta person\n"
                         "name\tLlave muerta\tkeep\tgone\n"
                         "regex\t^Nada$\tkeep\tnot a name row\n", encoding="utf-8")
        report = self.report([
            self.row("Live Book", "Libro Vivo", kind="Book", field="name"),
            self.row("Mr Npc", "Señor Npc", kind="Npc", field="name"),
        ])
        self.assertEqual([(row.line, row.value) for row in report.stale_case_rows],
                         [(3, "Señor Npc"), (4, "Llave muerta")])
        self.assertEqual(report.stale(), 2)

    def test_a_name_never_writes_d_for_de(self) -> None:
        # DECISIONS 25: a long name drops a preposition or article,
        # never elides "de" to "d". Prose and a proper name's "d'" are free.
        self.collection("core", [])
        for spanish, field, issues in (
                ("Llave d esclavo de Addamasartus", "name", 1),
                ("Bastón d acero d juicio divino", "name", 1),
                ("Puertas d hierro", "rank_names[0]", 1),
                ("Llave esclavo de Addamasartus", "name", 0),
                ("Espada d'Arcy", "name", 0),
                ("Espada de d’Arcy", "name", 0),
                ("Grado D", "name", 0),
                ("Daga dwemer", "name", 0),
                ("la letra d sola", "text", 0)):
            with self.subTest(spanish=spanish, field=field):
                row = self.row("Slave Key", spanish, kind="MiscItem", field=field)
                report = self.report([row])
                self.assertEqual(report.count("divergence", "shape"), issues)
                self.assertEqual(report.count("divergence", "forward"), 0)
                self.assertEqual([hit.term_id for hit in report.findings],
                                 [glossary.ELIDED_DE_ID] * issues)

    def test_a_rank_fits_31_characters_and_another_name_is_free(self) -> None:
        # DECISIONS 25: faction ranks keep 31, the file format's fixed
        # field; a name no clipping list shows has no limit.
        self.collection("core", [])
        for spanish, kind, field, issues in (
                ("x" * 60, "MiscItem", "name", 0),
                ("x" * 31, "Faction", "rank_names[3]", 0),
                ("x" * 32, "Faction", "rank_names[3]", 1),
                ("x" * 39, "MiscItem", "text", 0),
                ("x" * 39, "Cell", "name", 0)):
            with self.subTest(length=len(spanish), field=field, kind=kind):
                row = self.row("Key", spanish, kind=kind, field=field)
                report = self.report([row])
                self.assertEqual([hit.term_id for hit in report.findings],
                                 [glossary.NAME_LENGTH_ID] * issues)
                self.assertEqual(report.count("divergence", "shape"), issues)

    def test_a_name_in_a_clipping_list_fits_its_pixels(self) -> None:
        # A name a list clips is measured in the release font; any other
        # name is free and a rank keeps 31 (DECISIONS 25).
        self.collection("core", [])
        records: list[dict[str, Any]] = [
            {"type": "Spell", "id": "fire", "data": {"spell_type": "Spell"}},
            {"type": "Spell", "id": "skin", "data": {"spell_type": "Ability"}},
            {"type": "Armor", "id": "helm", "enchanting": "", "data": {}},
        ]
        widths = NameWidths.from_records(
            FontWidths({ord("x"): 64, ord("w"): 640}, 16, 16, 0), records)
        budget = MAGIC_SELECTION.pixels
        for spanish, kind, identifier, field, issue in (
                ("x" * budget, "Spell", "fire", "name", None),
                ("x" * (budget + 1), "Spell", "fire", "name", glossary.NAME_WIDTH_ID),
                ("w" * 28, "Spell", "fire", "name", glossary.NAME_WIDTH_ID),
                ("w" * 27, "Armor", "helm", "name", None),
                ("w" * 28, "Armor", "helm", "name", glossary.NAME_WIDTH_ID),
                ("w" * 38, "Spell", "skin", "name", None),
                ("x" * 60, "Spell", "skin", "name", None),
                ("x" * 60, "MiscItem", "key", "name", None),
                ("x" * 32, "Faction", "guild", "rank_names[0]", glossary.NAME_LENGTH_ID),
                ("x" * 200, "Cell", "Balmora", "name", None)):
            with self.subTest(kind=kind, identifier=identifier, length=len(spanish)):
                row = self.row("Key", spanish, kind=kind, identifier=identifier, field=field)
                report = glossary.analyze(Store.load(self.tree()), [row], widths)
                self.assertEqual([hit.term_id for hit in report.findings],
                                 [issue] if issue else [])

    def test_a_name_never_shortens_a_word_to_one_letter(self) -> None:
        # DECISIONS 25: "H." and "F." are not abbreviations a name may
        # use; an initial the English writes too is a person's initial.
        self.collection("core", [])
        for english, spanish, field, issues in (
                ("Fortify Blunt Weapons Skill", "Fortalecer H. arma contundente", "name", 1),
                ("Absorb Willpower", "Absorber F. voluntad", "name", 1),
                ("Ashes of G. Lyngas", "Cenizas de G. Lyngas", "name", 0),
                ("Ashes of Lyngas", "Cenizas de G. Lyngas", "name", 1),
                ("Brief History", "Breve hist. del Imperio", "name", 0),
                ("Right Bracer", "Brazal der.", "name", 0),
                ("A line", "Dijo H. que sí", "text", 0)):
            with self.subTest(spanish=spanish, field=field):
                row = self.row(english, spanish, kind="Spell", field=field)
                report = self.report([row])
                self.assertEqual([hit.term_id for hit in report.findings],
                                 [glossary.ONE_LETTER_ID] * issues)

    def test_a_name_keeps_a_persons_name_word_capitalized(self) -> None:
        # Sentence case lowers a name word the proper-noun table lacks
        # ("Llave de dura gra-Bol"); the person words come from the Npc
        # names of two or more words, and the English must capitalize it.
        self.collection("core", [])
        people = [self.row("Dura gra-Bol", "Dura gra-Bol", kind="Npc", identifier="dura",
                           field="name"),
                  self.row("Ervis Verano", "Ervis Verano", kind="Npc", identifier="ervis",
                           field="name"),
                  self.row("Hemus Zelma-Alit", "Hemus Zelma-Alit", kind="Npc",
                           identifier="hemus", field="name"),
                  self.row("Berserker", "Berserker", kind="Npc", identifier="berserker",
                           field="name")]
        for english, spanish, issues in (
                ("Dura gra-Bol's Key", "Llave de dura gra-Bol", ["dura"]),
                ("Dura gra-Bol's Key", "Llave de Dura gra-Bol", []),
                ("Ervis Verano's Chest", "Cofre de Ervis verano", ["verano"]),
                ("Summer Hat", "Sombrero de verano", []),
                ("Alit Hide", "Piel de alit", []),
                ("Berserker Silver Axe", "Hacha de plata berserker", [])):
            with self.subTest(spanish=spanish):
                row = self.row(english, spanish, kind="MiscItem", identifier="key",
                               field="name")
                report = self.report([*people, row])
                self.assertEqual([(hit.term_id, hit.term) for hit in report.findings],
                                 [(glossary.LOWERED_NAME_ID, word) for word in issues])

    def test_enabled_alias_enforces_the_same_definition(self) -> None:
        helmet = term("helmet", "Helm", "Casco")
        helmet["english"]["aliases"] = ["Helmet"]
        helmet["matching"]["forward_english_forms"].append("Helmet")
        self.collection("core", [helmet])
        findings = self.report([self.row("Helmet", "wrong"), self.row("Helm", "wrong")]).findings
        self.assertEqual([(hit.term_id, hit.expected) for hit in findings], [("helmet", "Casco")] * 2)
        self.assertEqual(self.report([self.row("Helmet", "Casco")]).findings, [])

    def test_same_spelling_senses_are_explicitly_not_enforced_or_unioned(self) -> None:
        self.collection("core", [term("ring.jewelry", "Ring", "Anillo"),
                                 term("ring.sound", "Ring", "Sonido")])
        for spanish in ("Anillo", "Sonido", "Wrong"):
            report = self.report([self.row(spanish=spanish)])
            self.assertEqual(report.count("non-enforcement"), 2)
            self.assertEqual(report.count("divergence"), 0)

    def test_unique_alias_can_enforce_without_selecting_the_other_shared_sense(self) -> None:
        jewelry = term("ring.jewelry", "Ring", "Anillo")
        jewelry["english"]["aliases"] = ["Signet"]
        jewelry["matching"]["forward_english_forms"].append("Signet")
        self.collection("core", [jewelry, term("ring.sound", "Ring", "Sonido")])
        report = self.report([self.row("Signet and Ring", "Sonido")])
        self.assertEqual({(hit.term_id, hit.status) for hit in report.findings},
                         {("ring.jewelry", "divergence"), ("ring.sound", "non-enforcement")})
        self.assertEqual(self.report([self.row("Signet", "Anillo")]).findings, [])

    def test_ambiguous_concepts_cannot_make_reverse_semantic_claims(self) -> None:
        jewelry = term("ring.jewelry", "Ring", "Anillo")
        jewelry["reservations"] = [{"spanish_forms": ["Anillo"], "required_english_forms": ["Ring"],
                                    "reason": "Only the jewelry concept."}]
        self.collection("core", [jewelry, term("ring.sound", "Ring", "Sonido")])
        for english in ("Ring", "Bell"):
            report = self.report([self.row(english, "Anillo")])
            self.assertEqual(report.count("non-enforcement", "reverse"), 1)
            self.assertEqual(report.count("divergence", "reverse"), 0)

    def test_field_scope_not_plugin_owner_selects_definition(self) -> None:
        core, child = term(), term(spanish="Sortija")
        child["override"] = {"reason": "A different local term.", "decision_refs": ["DEC-0018"]}
        self.collection("core", [core])
        self.collection("mod", [child], "core")
        self.collection("sibling", [], "core")
        report = self.report([
            self.row(layer="mod", scope="core", spanish="Sortija"),
            self.row(layer="mod", spanish="Anillo"),
            self.row(layer="sibling", spanish="Sortija"),
            self.row(spanish="Sortija"),
        ])
        self.assertEqual([(hit.expected, hit.origin, hit.row["scope"]) for hit in report.findings],
                         [("Anillo", "core", "core"), ("Sortija", "mod", "mod"),
                          ("Anillo", "core", "sibling"), ("Anillo", "core", "core")])

    def test_exact_exception_does_not_leak_topic_term_direction_or_scope(self) -> None:
        ring = term()
        exception: ExceptionRule = {"term_id": "ring", "direction": "forward", "status": "deferred",
                                   "scope": "core", "type": "DialogueInfo", "id": "same",
                                   "field": "text", "topic": "one", "reason": "Sound sense; revisit later."}
        ring["exceptions"] = [exception]
        ring["reservations"] = [{"spanish_forms": ["Forastero"], "required_english_forms": ["Outlander"],
                                 "reason": "Independent reverse fixture."}]
        second = term("other", "Ring", "Otro")
        # A separate trigger tests term identity without introducing ambiguous senses.
        second["english"]["canonical"] = "Bell"
        second["matching"]["forward_english_forms"] = ["Bell"]
        self.collection("core", [ring, second])
        self.collection("mod", [], "core")
        report = self.report([self.row("Ring Bell", "Forastero"), self.row(topic="two"),
                              self.row(layer="mod"), self.row(identifier="other"),
                              self.row(field="script_text")])
        self.assertEqual(report.count("allowed"), 1)
        self.assertEqual(report.used_exceptions, 1)
        self.assertEqual(report.count("divergence"), 6)
        self.assertEqual(next(hit.explanation for hit in report.findings if hit.status == "allowed"),
                         exception["reason"])
        self.assertEqual(next(hit.exception for hit in report.findings if hit.status == "allowed"), exception)
        self.assertEqual(self.report([self.row(spanish="Anillo")]).stale_exceptions, [exception])

    def test_a_stale_term_exception_is_reported_and_fails_the_check(self) -> None:
        """The policy of every exception file: a row that excuses nothing fails."""
        ring = term()
        exception: ExceptionRule = {
            "term_id": "ring", "direction": "forward", "status": "accepted",
            "scope": "core", "type": "DialogueInfo", "id": "gone",
            "field": "text", "topic": "one",
            "reason": "The record this excused is no longer there."}
        ring["exceptions"] = [exception]
        self.collection("core", [ring])
        self.table([self.row(spanish="Anillo")])
        errors = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(errors), layout.override(self.tree()):
            code = glossary.main(["glossary.py", "check", str(self.tsv)])
        self.assertEqual(code, 1)
        self.assertIn("lint: stale", errors.getvalue())
        self.assertIn('"id": "gone"', errors.getvalue())
        self.assertIn("0 divergences", errors.getvalue())

    def test_excluded_english_sense_is_blanked_per_occurrence_and_case_sensitive(self) -> None:
        hide = term("hide", "Hide", "Piel")
        hide["matching"]["excluded_english"] = [
            {"pattern": r"\bto hide\b", "reason": "The verb, not the skin."}]
        self.collection("core", [hide])
        for english, spanish, status in (
                ("You must learn to hide.", "Debes aprender a esconderte.", "allowed"),
                # Case-sensitive unless the pattern says (?i).
                ("To hide is wise.", "Esconderse es sabio.", "divergence"),
                # A remaining occurrence of the term is still enforced.
                ("Sell guar hide, then go to hide.", "Vende cuero y escóndete.", "divergence"),
                ("Sell guar hide, then go to hide.", "Vende piel y escóndete.", None),
                # A row that already complies is not reported at all.
                ("Learn to hide.", "Aprende a ocultar la piel.", None)):
            with self.subTest(english=english, spanish=spanish):
                findings = self.report([self.row(english, spanish)]).findings
                self.assertEqual([hit.status for hit in findings], [status] if status else [])
        allowed = self.report([self.row("Learn to hide.", "Escóndete.")]).findings[0]
        self.assertEqual(allowed.explanation, "The verb, not the skin.")
        self.assertEqual(allowed.rule, {"term_id": "hide", "layer": "core", "scope": "core",
                                        "rule": "excluded_english", "pattern": r"\bto hide\b",
                                        "reason": "The verb, not the skin."})
        self.assertIsNone(allowed.exception)

    def test_a_wrong_spanish_form_its_accepted_forms_hide_diverges(self) -> None:
        """Intent: a term names a Spanish wording that holds an accepted
        form but is wrong, and lint flags it where the term's English is.
        Why it exists: "la factor" holds "factor", so the forward test
        passed it, though a woman Factor is "la factora".
        Scenario: the rank said of a woman, a man, and with no Factor in
        the English."""
        factor = term("factor", "Factor", "Factor")
        factor["spanish"]["inflections"] = ["Factora"]
        factor["matching"]["forward_spanish_forms"] = ["Factor", "Factora"]
        factor["matching"]["wrong_spanish_forms"] = [
            {"form": "la factor", "reason": "A woman Factor is la factora."}]
        self.collection("core", [factor])
        for english, spanish, divergent in (
                ("Ask the Factor.", "Pregúntale a la factor.", 1),
                ("Ask the Factor.", "Pregúntale a La Factor, Aetia.", 1),
                ("Ask the Factor.", "Pregúntale a la factora.", 0),
                ("Ask the Factor.", "Pregúntale al factor.", 0),
                ("Ask her.", "Pregúntale a la factor.", 0)):
            with self.subTest(english=english, spanish=spanish):
                self.assertEqual(self.report([self.row(english, spanish)])
                                 .count("divergence", "forward"), divergent)

    def test_names_only_term_is_enforced_in_names_but_not_prose(self) -> None:
        ring = term("ring", "Detect Ring", "Anillo detectar")
        ring["matching"]["names_only"] = {"reason": "Shortened inventory label."}
        self.collection("core", [ring])
        report = self.report([self.row("a Detect Ring here", "un anillo de detectar"),
                              self.row("Detect Ring", "Anillo", kind="Clothing", field="name",
                                       identifier="ring")])
        self.assertEqual([(hit.status, hit.row["field"]) for hit in report.findings],
                         [("allowed", "text"), ("divergence", "name")])
        self.assertEqual(report.rule_allowances, 1)
        self.assertEqual(report.stale_rules, [])

    def test_sense_rules_never_exempt_names(self) -> None:
        hide = term("hide", "Hide", "Piel")
        hide["matching"]["excluded_english"] = [{"pattern": r"(?i)hide", "reason": "Too broad."}]
        self.collection("core", [hide])
        report = self.report([self.row("Hide", "Cuero", kind="Ingredient", field="name")])
        self.assertEqual(report.count("divergence"), 1)
        self.assertEqual(len(report.stale_rules), 1)

    def test_a_narrowing_term_claims_its_spans_in_names_too(self) -> None:
        """A child's "Death Bell" is a flower: core's "Bell" does not match
        inside it, in a name either, but still matches outside it."""
        self.collection("core", [term("bell", "Bell", "Campana")])
        flower = term("flower", "Death Bell", "campanilla")
        flower["matching"]["narrows"] = [{"term_id": "bell", "reason": "A flower."}]
        self.collection("child", [flower], parent="core")
        for english, spanish, field, expected in (
                ("Death Bell", "Campanilla de la muerte", "name", []),
                ("Death Bell", "Campana de la muerte", "name", [("flower", "divergence")]),
                ("A Death Bell by the Bell", "Una campanilla junto al gong", "text",
                 [("bell", "divergence")]),
                ("A Death Bell by the Bell", "Una campanilla junto a la campana", "text", [])):
            with self.subTest(english=english, spanish=spanish):
                report = self.report([self.row(english, spanish, layer="child", field=field)])
                self.assertEqual([(hit.term_id, hit.status) for hit in report.findings], expected)
        # The child's narrowing is not in core's scope.
        report = self.report([self.row("Death Bell", "Campanilla", field="name")])
        self.assertEqual([(hit.term_id, hit.status) for hit in report.findings],
                         [("bell", "divergence")])

    def test_an_invalid_narrowing_is_refused_at_load(self) -> None:
        for narrows, message in (
                ([], "nonempty"),
                ([{"term_id": "gone", "reason": "x"}], "unknown term"),
                ([{"term_id": "ring", "reason": "x"}], "itself"),
                ([{"term_id": "hide", "reason": "x"}], "claims nothing"),
                ([{"term_id": "bell", "reason": "x"}, {"term_id": "bell", "reason": "y"}], "twice"),
                ([{"term_id": "bell"}], "missing")):
            ring = term("ring", "Bell Ring", "Anillo")
            ring["matching"]["narrows"] = narrows  # type: ignore[typeddict-item]
            self.collection("core", [ring, term("bell", "Bell", "Campana"),
                                     term("hide", "Hide", "Piel")])
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                Store.load(self.tree())

    def test_a_stale_sense_rule_is_reported_and_fails_the_check(self) -> None:
        """A rule that excuses nothing is stale, exactly as an exception is."""
        ring = term()
        ring["matching"]["excluded_english"] = [
            {"pattern": r"\bring the bell\b", "reason": "The verb."}]
        ring["matching"]["names_only"] = {"reason": "Inventory label."}
        self.collection("core", [ring])
        # The pattern removes an occurrence of a row that already complies:
        # it excused no finding, so it is still stale.
        self.table([self.row("ring the bell", "Anillo"), self.row("Ring", "Anillo")])
        errors = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(errors), \
                layout.override(self.tree()):
            code = glossary.main(["glossary.py", "check", str(self.tsv)])
        self.assertEqual(code, 1)
        self.assertEqual(errors.getvalue().count("lint: stale"), 2)
        self.assertIn('"rule": "excluded_english"', errors.getvalue())
        self.assertIn('"rule": "names_only"', errors.getvalue())
        self.assertIn("0 allowed by sense rules, 2 stale", errors.getvalue())

    def test_a_rule_excusing_an_excepted_row_makes_the_exception_stale(self) -> None:
        ring = term()
        ring["matching"]["excluded_english"] = [{"pattern": r"\bring\b", "reason": "The verb."}]
        ring["exceptions"] = [{"term_id": "ring", "direction": "forward", "status": "accepted",
                               "scope": "core", "type": "DialogueInfo", "id": "same",
                               "field": "text", "topic": "one", "reason": "The verb."}]
        self.collection("core", [ring])
        report = self.report([self.row("ring it", "tócala")])
        self.assertEqual(report.rule_allowances, 1)
        self.assertEqual(report.used_exceptions, 0)
        self.assertEqual(report.stale_exceptions, ring["exceptions"])

    def test_excluded_sense_cannot_authorize_a_reserved_spanish_form(self) -> None:
        outlander = term("outlander", "Outlander", "Forastero")
        outlander["matching"]["excluded_english"] = [
            {"pattern": r"\boutlander-hating\b", "reason": "Compressed adjective."}]
        outlander["reservations"] = [{"spanish_forms": ["forastero"],
                                      "required_english_forms": ["outlander"],
                                      "reason": "Reserved for the local social distinction."}]
        self.collection("core", [outlander])
        report = self.report([self.row("outlander-hating wizards", "magos que odian al forastero")])
        self.assertEqual(report.count("divergence", "reverse"), 1)

    def absent(self, rows: list[AlignedRow],
               masters: list[tuple[str, str]] | None = None) -> list[tuple[str, str]]:
        report = glossary.analyze(Store.load(self.tree()), rows, masters=masters or [])
        return [(item["kind"], item["form"]) for item in report.absent]

    def test_a_form_no_english_matches_is_absent(self) -> None:
        """A mangled form (a cite rename once wrote a cite token for the 1
        of "Entry 1") or a plural the English never says enforces nothing."""
        entry = term("entry", "Beram Journal Entry 1", "Diario de Beram, entrada 1")
        ring = term()
        ring["english"]["inflections"] = ["Rings"]
        ring["matching"]["forward_english_forms"] = ["Ring", "Rings"]
        self.collection("core", [entry, ring])
        self.assertEqual(self.absent([self.row("A RING, with accénts", "Anillo")]),
                         [("forward", "Beram Journal Entry 1"), ("forward", "Rings")])
        self.assertEqual(self.absent([self.row("Beram Journal Entry 1", "x"),
                                      self.row("two rings", "dos anillos")]), [("forward", "Ring")])
        self.assertEqual(self.absent([self.row("Ringing", "Anillo")]),
                         [("forward", "Beram Journal Entry 1"), ("forward", "Ring"),
                          ("forward", "Rings")])

    def test_master_forms_keep_each_scopes_sense_rules(self) -> None:
        ring = term()
        ring["matching"]["excluded_english"] = [
            {"pattern": r"\bRing Road\b", "reason": "A place.", "scope": "td"}]
        store = self.chain([ring], [])
        scopes = {name: glossary.compile_scope(store, name) for name in ("td", "core")}
        road = [("text", "Ring Road")]
        self.assertEqual(glossary.absent_forms(scopes, set(), road), [])
        missing = glossary.absent_forms({"td": scopes["td"]}, set(), road)
        self.assertEqual([item["form"] for item in missing], ["Ring"])

    def test_master_required_forms_still_obey_names_only(self) -> None:
        ring = term()
        ring["matching"]["names_only"] = {"reason": "An item name."}
        ring["reservations"] = [{"spanish_forms": ["anillo"],
                                 "required_english_forms": ["Band"],
                                 "reason": "Reserved."}]
        self.collection("core", [ring])
        rows = [self.row("Ring", "Anillo", field="name", kind="Clothing")]
        self.assertEqual(self.absent(rows, [("text", "Band")]), [("required", "Band")])
        self.assertEqual(self.absent(rows, [("name", "Band")]), [])

    def test_master_search_stops_at_the_last_missing_form(self) -> None:
        self.collection("core", [term()])
        store = Store.load(self.tree())
        masters = iter([("name", "Ringing"), ("name", "Ring"), ("name", "Unused")])
        report = glossary.analyze(store, [self.row("nothing", "nada")], masters=masters)
        self.assertEqual(report.absent, [])
        self.assertEqual(list(masters), [("name", "Unused")])

    def test_english_outside_the_table_counts(self) -> None:
        """Cell names, topic ids and script source come from the dumps."""
        hall = term("hall", "Onyx Hall", "Salón de Ónice")
        topic = term("topic", "little secret", "pequeño secreto")
        script = term("script", "Cliff Racer", "Riscazor")
        self.collection("core", [hall, topic, script])
        row = self.row("nothing", "nada")
        self.dump([{"type": "Cell", "name": "Tel Fyr, Onyx Hall"},
                   {"type": "Dialogue", "id": "little secret"},
                   {"type": "Script", "text": 'MessageBox "A Cliff Racer!"'},
                   {"type": "Spell", "id": "fire", "name": "ignored",
                    "data": {"spell_type": "Spell"}}], Path(row["en_sources"][0]))
        font = FontWidths({}, 16, 16, 0)
        with patch.object(glossary.name_width, "release_font", return_value=(font, [])), \
                patch.object(glossary.dumps, "load", wraps=glossary.dumps.load) as load:
            widths, masters = glossary.aligned_inputs(self.tree(), [row], include_texts=True)
        load.assert_called_once_with(self.tree().english("core"))
        assert widths is not None
        self.assertEqual(widths.budget("Spell", "fire"), MAGIC_SELECTION)
        self.assertEqual(self.absent([row], masters), [])
        self.assertEqual(len(self.absent([row])), 3)

    def test_sense_rules_decide_what_occurs(self) -> None:
        label = term()
        label["matching"]["names_only"] = {"reason": "Inventory label."}
        verb = term("bell", "Bell", "Campana")
        verb["matching"]["excluded_english"] = [{"pattern": r"\bBell\b", "reason": "A name."}]
        self.collection("core", [label, verb])
        self.assertEqual(self.absent([self.row("Ring the Bell", "x")]),
                         [("forward", "Bell"), ("forward", "Ring")])
        self.assertEqual(self.absent([self.row("Ring", "Anillo", kind="Clothing", field="name"),
                                      self.row("a bell", "x")]), [])

    def test_a_reservation_s_required_english_must_occur(self) -> None:
        outlander = term("outlander", "Outlander", "Forastero")
        outlander["reservations"] = [{"spanish_forms": ["forastero"],
                                      "required_english_forms": ["outlander", "outlandr"],
                                      "reason": "Reserved."}]
        self.collection("core", [outlander])
        self.assertEqual(self.absent([self.row("an outlander", "un forastero")]),
                         [("required", "outlandr")])
        self.assertEqual(self.absent([self.row("an outlander", "un forastero")],
                                     [("text", "outlandr")]), [])

    def test_an_absent_form_fails_the_check(self) -> None:
        self.collection("core", [term(), term("bell", "Bell", "Campana")])
        self.table([self.row(spanish="Anillo")])
        errors = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(errors), layout.override(self.tree()):
            code = glossary.main(["glossary.py", "check", str(self.tsv)])
        self.assertEqual(code, 1)
        self.assertIn('lint: absent', errors.getvalue())
        self.assertIn('"form": "Bell"', errors.getvalue())
        self.assertIn("0 stale, 1 absent forms", errors.getvalue())

    def test_the_l10n_values_are_held_to_the_terms(self) -> None:
        """DEC-0145 frees the engine UI from the LatAm target, not the terms."""
        ring = term()
        ring["exceptions"] = [{"term_id": "ring", "direction": "forward", "status": "accepted",
                               "scope": "core", "type": "L10n", "id": "Ctx:Kept",
                               "field": "value", "topic": "", "reason": "Another sense."}]
        self.collection("core", [ring])
        directory = self.tree().place("core", "l10n") / "Ctx"
        directory.mkdir(parents=True)
        (directory / "es.yaml").write_text(
            'Bad: "Aro {n}"\nGood: "Anillo"\nKept: "Aro"\n', encoding="utf-8")
        reference = self.root / "reference"
        (reference / "Ctx").mkdir(parents=True)
        (reference / "Ctx" / "en.yaml").write_text(
            'Bad: "Ring {n}"\nGood: "Ring"\nKept: "Ring"\n', encoding="utf-8")
        rows = glossary.l10n_rows(self.tree(), ["core"], str(reference))
        self.assertEqual([(row["id"], row["en"].strip()) for row in rows],
                         [("Ctx:Bad", "Ring"), ("Ctx:Good", "Ring"), ("Ctx:Kept", "Ring")])
        report = self.report(rows)
        self.assertEqual([(item.row["id"], item.status) for item in report.findings],
                         [("Ctx:Bad", "divergence"), ("Ctx:Kept", "allowed")])
        self.assertEqual(report.stale_exceptions, [])
        with self.assertRaisesRegex(ValueError, "no English l10n"):
            glossary.l10n_rows(self.tree(), ["core"], str(self.root / "missing"))

    def test_invalid_sense_rules_are_refused_at_load(self) -> None:
        for matching, message in (
                ({"excluded_english": [{"pattern": "(", "reason": "Broken."}]}, "invalid"),
                ({"excluded_english": []}, "nonempty"),
                ({"excluded_english": [{"pattern": "a", "reason": "x"},
                                       {"pattern": "a", "reason": "y"}]}, "duplicate"),
                ({"excluded_english": [{"pattern": "a"}]}, "missing"),
                ({"names_only": {"reason": ""}}, "nonempty"),
                ({"wrong_spanish_forms": []}, "nonempty"),
                ({"wrong_spanish_forms": [{"form": "el anillo"}]}, "missing"),
                ({"wrong_spanish_forms": [{"form": "sortija", "reason": "x"}]}, "hides no"),
                ({"wrong_spanish_forms": [{"form": "anillo", "reason": "x"}]}, "hides no"),
                ({"unknown_rule": True}, "unknown")):
            ring = term()
            ring["matching"].update(matching)  # type: ignore[typeddict-item]
            self.collection("core", [ring])
            with self.subTest(matching=matching), self.assertRaisesRegex(ValueError, message):
                Store.load(self.tree())

    def test_missing_or_forged_provenance_fails_closed(self) -> None:
        self.collection("core", [term()])
        self.collection("mod", [], "core")
        self.collection("sibling", [], "core")
        invalid = [self.row(layer="core", scope="mod"), self.row(layer="mod", scope="sibling"),
                   self.row(layer="mod", source=self.sources["core"] / "records.json")]
        missing = self.row(layer="mod")
        missing["es_sources"] = []
        invalid.append(missing)
        core_without_provenance = self.row(layer="core")
        core_without_provenance["es_sources"] = []
        core_without_provenance["en_sources"] = []
        invalid.append(core_without_provenance)
        wrong_english = self.row(layer="mod")
        wrong_english["en_sources"] = [str(self.tree().english("sibling"))]
        invalid.append(wrong_english)
        for row in invalid:
            with self.subTest(row=row), self.assertRaises(ValueError):
                self.report([row])

    def test_prose_exceptions_cannot_exempt_names_or_indexed_ranks(self) -> None:
        for field_name in ("name", "rank_names[0]"):
            ring = term()
            ring["exceptions"] = [{"term_id": "ring", "direction": "forward", "status": "accepted",
                                   "scope": "core", "type": "Faction", "id": "same",
                                   "field": field_name, "topic": "", "reason": "Not a valid allowance."}]
            self.collection("core", [ring])
            with self.subTest(field=field_name), self.assertRaisesRegex(ValueError, "names"):
                Store.load(self.tree())

    def test_machine_report_contains_exact_identity_and_explanation(self) -> None:
        self.collection("core", [term()])
        row = self.row()
        self.table([row])
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(io.StringIO()), \
                layout.override(self.tree()):
            glossary.check(str(self.tsv), machine=True)
        finding = json.loads(output.getvalue())["findings"][0]
        self.assertEqual(finding["row"], row)
        self.assertEqual(finding["term_id"], "ring")
        self.assertEqual(finding["decision_refs"], ["DEC-0018"])
        self.assertEqual(finding["expected_forms"], ["Anillo"])
        self.assertEqual(finding["rationale"], "An explicit fixture choice.")

    def test_fix_identical_exact_copies_dry_run_and_notes(self) -> None:
        self.collection("core", [term()])
        paths = [self.source([{"type": "Clothing", "id": "Same", "name": "Wrong", "_note": "keep",
                               "other": 123}], name=name + ".json") for name in ("one", "two", "other")]
        self.table([self.row(kind="Clothing", field="name", source=path) for path in paths[:2]])
        originals = [path.read_bytes() for path in paths]
        self.fix(dry=True)
        self.assertEqual([path.read_bytes() for path in paths], originals)
        self.fix()
        self.assertEqual([json.loads(path.read_text())[0]["name"] for path in paths],
                         ["Anillo", "Anillo", "Wrong"])
        self.assertEqual(json.loads(paths[0].read_text())[0],
                         {"type": "Clothing", "id": "Same", "name": "Anillo", "_note": "keep", "other": 123})

    def test_fix_uses_scoped_definition_for_same_id_in_different_layers(self) -> None:
        child = term(spanish="Sortija")
        child["override"] = {"reason": "A child term.", "decision_refs": ["DEC-0018"]}
        self.collection("core", [term()])
        self.collection("mod", [child], "core")
        core = self.source([{"type": "Clothing", "id": "same", "name": "Wrong"}])
        inherited = self.source([{"type": "Clothing", "id": "same", "name": "Wrong"}], "mod", "inherited.json")
        changed = self.source([{"type": "Clothing", "id": "changed", "name": "Different"}], "mod", "changed.json")
        self.table([self.row(kind="Clothing", field="name", source=core),
                    self.row(kind="Clothing", field="name", layer="mod", scope="core", source=inherited),
                    self.row(kind="Clothing", field="name", layer="mod", identifier="changed",
                             spanish="Different", source=changed)])
        self.fix()
        self.assertEqual([json.loads(path.read_text())[0]["name"] for path in (core, inherited, changed)],
                         ["Anillo", "Anillo", "Sortija"])

    def test_one_store_edit_changes_lookup_lint_and_fix_together(self) -> None:
        self.collection("core", [term()])
        child = term(spanish="Sortija")
        child["override"] = {"reason": "A local choice.", "decision_refs": ["DEC-0018"]}
        self.collection("mod", [child], "core")
        store = Store.load(self.tree())
        self.assertEqual(store.lookup("Ring", "mod")[0].definition["spanish"]["preferred"], "Sortija")
        row = self.row(kind="Clothing", field="name", layer="mod")
        self.assertEqual(glossary.analyze(store, [row]).findings[0].expected, "Sortija")
        child["spanish"]["preferred"] = "Aro"
        child["matching"]["forward_spanish_forms"] = ["Aro"]
        self.collection("mod", [child], "core")
        changed = Store.load(self.tree())
        self.assertEqual(changed.lookup("Ring", "mod")[0].definition["spanish"]["preferred"], "Aro")
        self.assertEqual(changed.lookup("Ring")[0].definition["spanish"]["preferred"], "Anillo")
        self.assertEqual(glossary.analyze(changed, [row]).findings[0].expected, "Aro")
        path = self.source([{"type": "Clothing", "id": "same", "name": "Wrong"}], "mod")
        self.table([row])
        self.fix()
        self.assertEqual(json.loads(path.read_text())[0]["name"], "Aro")

    def test_fix_refuses_stale_missing_conflicting_and_ambiguous_before_any_write(self) -> None:
        self.collection("core", [term()])
        first = self.source([{"type": "Clothing", "id": "same", "name": "Wrong"}], name="a.json")
        second = self.source([{"type": "Clothing", "id": "other", "name": "Changed"}], name="b.json")
        original = first.read_bytes()
        scenarios = [
            [self.row(kind="Clothing", field="name", source=first),
             self.row(kind="Clothing", field="name", identifier="other", source=second)],
            [self.row(kind="Clothing", field="name", source=first),
             self.row(kind="Clothing", field="name", identifier="absent", source=second)],
            [self.row(kind="Clothing", field="name", source=first),
             self.row(kind="Clothing", field="name", spanish="Conflict", source=second)],
        ]
        for rows in scenarios:
            self.table(rows)
            with self.assertRaises(ValueError):
                self.fix()
            self.assertEqual(first.read_bytes(), original)
        self.collection("core", [term(), term("ring.sound", spanish="Sonido")])
        self.table([self.row(kind="Clothing", field="name", source=first)])
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            self.fix()
        self.assertEqual(first.read_bytes(), original)

    def test_fix_only_approved_mappings_and_never_protected_identifiers(self) -> None:
        ring = term()
        ring["replacements"] = [{"old": "Aro", "new": "Anillo", "reason": "Approved name correction.", "decision_refs": ["DEC-0018"]}]
        ring["retired_replacements"] = [{"old": "Viejo", "new": "Anillo", "reason": "Superseded.", "decision_refs": ["DEC-0018"]}]
        self.collection("core", [ring])
        records = [{"type": "Clothing", "id": key, "name": name} for key, name in
                   (("active", "Aro azul"), ("retired", "Viejo azul"), ("spell", "Aro azul"),
                    ("variety", "Aro azul"), ("long", "Aro " + "x" * 33))]
        records += [{"type": "Cell", "id": "id-name", "name": "Aro azul"}]
        path = self.source(records)
        self.table([self.row("Blue Ring", str(record["name"]), kind=str(record["type"]),
                             field="name", identifier=str(record["id"]), source=path) for record in records])
        protected = [self.root / name for name in ("spell-nofix.txt", "variety-keep.txt")]
        protected[0].write_text("Clothing:spell\t# deliberate\n")
        protected[1].write_text("Clothing:variety\t# deliberate\n")
        self.fix(protected=protected)
        names = {record["id"]: record["name"] for record in json.loads(path.read_text())}
        self.assertEqual(names["active"], "Anillo azul")
        # A name no clipping list shows has no length limit (DECISIONS 25).
        self.assertEqual(names["long"], "Anillo " + "x" * 33)
        fixed = {"active", "long"}
        self.assertEqual({key: value for key, value in names.items() if key not in fixed},
                         {record["id"]: record["name"] for record in records if record["id"] not in fixed})

    def test_conflicting_active_mappings_fail_before_writes(self) -> None:
        ring, blue = term(), term("blue", "Blue", "Azul")
        for definition, replacement in ((ring, "Anillo"), (blue, "Azul")):
            definition["replacements"] = [{"old": "Aro", "new": replacement,
                                           "reason": "Contradictory fixture rules.", "decision_refs": ["DEC-0018"]}]
        self.collection("core", [ring, blue])
        path = self.source([{"type": "Clothing", "id": "same", "name": "Aro"}])
        original = path.read_bytes()
        self.table([self.row("Blue Ring", "Aro", kind="Clothing", field="name", source=path)])
        with self.assertRaisesRegex(ValueError, "conflicting replacement"):
            self.fix()
        self.assertEqual(path.read_bytes(), original)

    def test_name_fix_requires_exact_provenance_even_for_legacy_core(self) -> None:
        self.collection("core", [term()])
        path = self.source([{"type": "Clothing", "id": "same", "name": "Wrong"}])
        original = path.read_bytes()
        row = self.row(kind="Clothing", field="name", source=path)
        row["es_sources"] = []
        self.table([row])
        with self.assertRaisesRegex(ValueError, "missing exact Spanish source"):
            self.fix()
        self.assertEqual(path.read_bytes(), original)


    def chain(self, core_terms: list[Term], td_terms: list[Term]) -> Store:
        """A mod chain (plan/261126-1044/C10): core, a mod on core (`td`)
        and a mod on that mod (`tr`)."""
        self.collection("core", core_terms)
        for layer, parent, terms in (("td", "core", td_terms), ("tr", "td", [])):
            layout.write_layer(self.root, layer, parent, [], [], mod=f"{layer}.esm",
                               deviations=layer.upper())
            # One live entry each, DEV-TD-1 and DEV-TR-1.
            deviations = self.tree().place(layer, "deviations")
            deviations.parent.mkdir(parents=True, exist_ok=True)
            deviations.write_text(f"## DEV-{layer.upper()}-1. A fixture (2026-11-26)\n"
                                  "Source: x.\nOurs: y.\nRecords: z.\nWhy: w.\n",
                                  encoding="utf-8")
            path = self.tree().place(layer, "terms")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps({"version": 1, "terms": terms, "legacy_notes": []}),
                            encoding="utf-8")
        return Store.load(self.tree())

    @staticmethod
    def mod_row(english: str, spanish: str, layer: str = "tr",
                identifier: str = "same") -> AlignedRow:
        return {"type": "DialogueInfo", "id": identifier, "field": "text", "en": english,
                "es": spanish, "match": "own", "topic": "one", "layer": layer, "scope": layer,
                "en_sources": [], "es_sources": []}

    def test_each_ancestor_s_terms_hold_and_each_run_judges_its_own_exceptions(self) -> None:
        ring = term()
        kept: ExceptionRule = {"term_id": "ring", "direction": "forward", "status": "accepted",
                               "scope": "tr", "type": "DialogueInfo", "id": "kept",
                               "field": "text", "topic": "one", "reason": "A fixture excuse."}
        gone: ExceptionRule = {**kept, "id": "gone", "reason": "It excuses nothing."}
        ring["exceptions"] = [kept, gone]
        # A core rule no tr row uses is core's run's to call stale.
        ring["matching"]["excluded_english"] = [{"pattern": r"\bRing Road\b", "reason": "A place."}]
        store = self.chain([ring], [term("bell", "Bell", "Campana")])
        report = glossary.analyze(store, [
            self.mod_row("a Ring", "un aro"), self.mod_row("a Bell", "x", identifier="bell"),
            self.mod_row("a Ring", "un aro", identifier="kept")], judged={"tr"})
        self.assertEqual(sorted((hit.term_id, hit.row["id"], hit.status) for hit in report.findings),
                         [("bell", "bell", "divergence"), ("ring", "kept", "allowed"),
                          ("ring", "same", "divergence")])
        self.assertEqual(report.stale_exceptions, [gone])
        self.assertEqual(report.stale_rules, [])
        # Core's run holds no tr row, and tr's exceptions are not its own;
        # core's unused rule is.
        core_run = glossary.analyze(store, [self.row(spanish="Anillo")])
        self.assertEqual(core_run.stale_exceptions, [])
        self.assertEqual([rule["layer"] for rule in core_run.stale_rules], ["core"])

    def test_an_exception_beneath_covers_a_mod_s_text_of_the_same_record(self) -> None:
        """Why it exists: a mod's own string revises the text of a record a
        layer beneath it excuses (pfp's typo fixes of core's books), and the
        excuse is written once, where the record's first text is."""
        ring = term()
        core_excuse: ExceptionRule = {"term_id": "ring", "direction": "forward",
                                      "status": "accepted", "scope": "core",
                                      "type": "DialogueInfo", "id": "book", "field": "text",
                                      "topic": "one", "reason": "Core's excuse."}
        td_excuse: ExceptionRule = {**core_excuse, "scope": "td", "id": "line",
                                    "reason": "td's excuse."}
        # The nearest layer's excuse wins, and the mod's own before any beneath.
        under_line: ExceptionRule = {**core_excuse, "id": "line", "reason": "Core's, farther."}
        own: ExceptionRule = {**core_excuse, "scope": "tr", "id": "mine", "reason": "tr's own."}
        under_own: ExceptionRule = {**core_excuse, "id": "mine", "reason": "Core's, under tr's."}
        ring["exceptions"] = [core_excuse, td_excuse, under_line, own, under_own]
        store = self.chain([ring], [])
        rows = [self.mod_row("a Ring", "un aro", identifier=name)
                for name in ("book", "line", "mine", "other")]
        report = glossary.analyze(store, rows, judged={"tr"})
        self.assertEqual(sorted((hit.row["id"], hit.status, hit.explanation)
                                for hit in report.findings),
                         [("book", "allowed", "Core's excuse."), ("line", "allowed", "td's excuse."),
                          ("mine", "allowed", "tr's own."), ("other", "divergence", "")])
        self.assertEqual((report.used_exceptions, report.stale_exceptions), (3, []))
        # The excuses beneath are still core's run's to judge: no core row uses them.
        self.assertEqual(glossary.analyze(store, [self.row(spanish="Anillo")]).stale_exceptions,
                         [core_excuse, under_line, under_own])

    def test_a_scoped_rule_holds_beneath_its_scope_and_only_its_scope_judges_it(self) -> None:
        """Why it exists: a core term whose mod prose uses the word in
        another sense needs a rule there, and core's run, which reads no
        mod text, would call that rule stale (TOOL-0822)."""
        ring = term()
        ring["matching"]["excluded_english"] = [
            {"pattern": r"\bring\b", "reason": "The verb.", "scope": "td"}]
        bell = term("bell", "Bell", "Campana")
        bell["matching"]["names_only"] = {"reason": "A label.", "scope": "tr"}
        store = self.chain([ring, bell], [])
        verb, label = ("ring it", "tócala"), ("a Bell", "un gong")
        core_run = glossary.analyze(store, [self.row(*verb), self.row(*label, identifier="b")])
        self.assertEqual([hit.status for hit in core_run.findings], ["divergence", "divergence"])
        self.assertEqual(core_run.stale_rules, [])
        for layer, statuses in (("td", ["allowed", "divergence"]), ("tr", ["allowed", "allowed"])):
            with self.subTest(layer=layer):
                report = glossary.analyze(store, [
                    self.mod_row(*verb, layer=layer),
                    self.mod_row(*label, layer=layer, identifier="b")], judged={layer})
                self.assertEqual([hit.status for hit in report.findings], statuses)
                self.assertEqual(report.stale_rules, [])
        # Only the scope's run judges the rule: td's, with no row it excuses.
        idle = glossary.analyze(store, [self.mod_row("a Ring", "un anillo", layer="td")],
                                judged={"td"})
        self.assertEqual([(rule["term_id"], rule["layer"], rule["scope"]) for rule in idle.stale_rules],
                         [("ring", "core", "td")])

    def test_a_scoped_required_form_holds_beneath_its_scope(self) -> None:
        """TD's "outlands" reads "tierras forasteras"; core's English never
        says it, so only TD's run may require it to occur."""
        outlander = term("outlander", "Outlander", "Forastero")
        outlander["reservations"] = [{
            "spanish_forms": ["forasteras"], "required_english_forms": ["outlander"],
            "reason": "Reserved.", "scoped_required_english_forms": [
                {"form": "outlands", "scope": "td", "reason": "The outlands."}]}]
        store = self.chain([outlander], [])
        line = ("in the outlands", "en las tierras forasteras")
        core_run = glossary.analyze(store, [self.row(*line)], masters=[])
        self.assertEqual([hit.direction for hit in core_run.findings], ["reverse"])
        # Core's own forms are absent from this fixture's English; td's is not core's to judge.
        self.assertEqual([item["form"] for item in core_run.absent], ["Outlander", "outlander"])
        for layer in ("td", "tr"):
            with self.subTest(layer=layer):
                report = glossary.analyze(store, [self.mod_row(*line, layer=layer)],
                                          masters=[], judged={layer})
                self.assertEqual(report.findings, [])
                self.assertEqual(report.absent, [])
        idle = glossary.analyze(store, [self.mod_row("a Ring", "x", layer="td")],
                                masters=[], judged={"td"})
        self.assertEqual(idle.absent, [{"term_id": "outlander", "layer": "td",
                                        "kind": "required", "form": "outlands"}])

    def test_a_mod_layer_with_only_a_scoped_form_reads_its_english(self) -> None:
        """tr defines no term, so its run read no English; a form core
        scopes to tr is its run's to judge, so it must read it."""
        outlander = term("outlander", "Outlander", "Forastero")
        outlander["reservations"] = [{
            "spanish_forms": ["forastera"], "required_english_forms": ["outlander"],
            "reason": "Reserved.", "scoped_required_english_forms": [
                {"form": "outlandish", "scope": "tr", "reason": "A pun."}]}]
        plain = self.chain([term()], [])
        scoped = self.chain([outlander], [])
        strings = [{"field": "text", "english": "outlandish"}]
        with patch("tools.mods.source.pin_of"), patch("tools.mods.source.dump_path"), \
                patch.object(glossary.dumps, "load", return_value=[]):
            self.assertEqual(glossary.mod_masters(plain, "tr", strings), [])
            self.assertEqual(glossary.mod_masters(scoped, "tr", strings), [("text", "outlandish")])

    def test_an_invalid_rule_scope_is_refused_at_load(self) -> None:
        override = {"reason": "A fixture override.", "decision_refs": ["DEC-0018"]}
        for scoped, td_terms, message in (
                ({"scope": "nowhere"}, [], "unknown rule scope"),
                ({"scope": "core"}, [], "not a layer beneath"),
                ({"scope": "tr"}, [{**term(), "override": override}], "override in td drops"),
                ({"scope": "td"}, [{**term(), "override": override}], "override in td drops"),
                ({"scope": ""}, [], "nonempty")):
            ring = term()
            ring["matching"]["names_only"] = {"reason": "A label.", **scoped}  # type: ignore[typeddict-item]
            with self.subTest(scoped=scoped, td=bool(td_terms)), \
                    self.assertRaisesRegex(ValueError, message):
                self.chain([ring], td_terms)  # type: ignore[list-item]
        # A rule a mod layer holds cannot reach above it.
        bell = term("bell", "Bell", "Campana")
        bell["matching"]["excluded_english"] = [{"pattern": "x", "reason": "y", "scope": "core"}]
        with self.assertRaisesRegex(ValueError, "not a layer beneath"):
            self.chain([], [bell])
        outlander = term("outlander", "Outlander", "Forastero")
        outlander["reservations"] = [{
            "spanish_forms": ["forastero"], "required_english_forms": ["outlander"],
            "reason": "Reserved.", "scoped_required_english_forms": [
                {"form": "Outlander", "scope": "td", "reason": "Twice."}]}]
        with self.assertRaisesRegex(ValueError, "required already"):
            self.chain([outlander], [])

    def test_only_a_mod_layer_excuses_a_name_one_record_under_one_term(self) -> None:
        """Why it exists: a mod layer's name may keep a word a term
        translates, as Mainland's slave "Hall" keeps the word `hall.place`
        renders (TOOL-0693), or depart by a documented deviation (pfp's
        DEV-PFP-12), while core's names always follow their terms."""
        def name_excuse(scope: str, reason: str, identifier: str = "named",
                        term_id: str = "ring") -> ExceptionRule:
            return {"term_id": term_id, "direction": "forward", "status": "accepted",
                    "scope": scope, "type": "Clothing", "id": identifier, "field": "name",
                    "topic": "", "reason": reason}
        refused = {"core": name_excuse("core", "Core's names follow their terms."),
                   "dead": name_excuse("tr", "DEV-TR-9: no such entry."),
                   "other": name_excuse("tr", "DEV-TD-1: td's entry, not tr's.")}
        for case, exception in refused.items():
            ring = term()
            ring["exceptions"] = [exception]
            message = "cannot exempt names" if case == "core" else "cites a DEV id"
            with self.subTest(case=case), self.assertRaisesRegex(ValueError, message):
                self.chain([ring], [])
        ring, bell = term(), term("bell", "Bell", "Campana")
        own = name_excuse("tr", "A person's name, not the ring.")
        cited = name_excuse("tr", "DEV-TR-1: tr's name departs on purpose.", "cited")
        under = name_excuse("td", "DEV-TD-1: td's.", "under")
        ring["exceptions"] = [own, cited, under]
        store = self.chain([ring, bell], [])

        def name_row(identifier: str, english: str = "Ring") -> AlignedRow:
            row = self.mod_row(english, "Ring Bell" if "Bell" in english else "Ring",
                               identifier=identifier)
            row.update(type="Clothing", field="name", topic="")
            return row
        report = glossary.analyze(store, [name_row("named", "Ring Bell"), name_row("cited"),
                                          name_row("under"), name_row("plain")],
                                  judged={"tr"})
        # The excuse holds its one record under its one term: "Bell" in the
        # same name, and "Ring" in another, still fail. td's excuse is td's
        # deviation: it carries to no child.
        self.assertEqual(sorted((hit.row["id"], hit.term_id, hit.status)
                                for hit in report.findings),
                         [("cited", "ring", "allowed"), ("named", "bell", "divergence"),
                          ("named", "ring", "allowed"), ("plain", "ring", "divergence"),
                          ("under", "ring", "divergence")])
        self.assertEqual(report.stale_exceptions, [])

    def test_a_run_lists_absent_only_the_forms_its_layer_defines(self) -> None:
        store = self.chain([term()], [term("bell", "Bell", "Campana")])
        absent = glossary.analyze(store, [], masters=[], judged={"td"}).absent
        self.assertEqual([(item["layer"], item["form"]) for item in absent], [("td", "Bell")])
        absent = glossary.analyze(store, [], masters=[]).absent
        self.assertEqual([(item["layer"], item["form"]) for item in absent], [("core", "Ring")])

    def test_a_mod_row_takes_its_own_layer_as_scope(self) -> None:
        store = self.chain([term()], [])
        row = self.mod_row("a Ring", "un anillo")
        row["scope"] = "td"
        with self.assertRaisesRegex(ValueError, "not its own layer"):
            glossary.analyze(store, [row], judged={"tr"})

    def test_the_rows_are_the_store_s_strings_but_literals_and_each_names_row(self) -> None:
        from tools.mods import store as mod_store
        self.chain([term()], [])
        own = [(mod_store.OwnText("DialogueInfo:i1", ("DialogueInfo", "uno", "i1"), "text",
                                  "Un anillo.", "f"), "A ring."),
               (mod_store.OwnText("Script:s", ("Script", "s"), "text:literal", "Hola.", "Hi."),
                "Hi."),
               (mod_store.OwnText("Npc:gone", ("Npc", "gone"), "name", "Ana", "f"), None),
               (mod_store.OwnText("names:Weapon:Club", ("names", "Weapon", "Club"),
                                  "name", "Garrote", "f", "Club"), "Club")]
        with patch.object(mod_store, "own_english", lambda *_args: own):
            rows = glossary.mod_rows(self.tree(), "tr")
        self.assertEqual([(row["type"], row["id"], row["field"], row["topic"], row["scope"])
                          for row in rows],
                         [("DialogueInfo", "i1", "text", "uno", "tr"),
                          ("Weapon", "names:Weapon:Club", "name", "", "tr")])


def name_row(kind: str, english: str, spanish: str, identifier: str = "",
             layer: str = "tr") -> AlignedRow:
    return {"type": kind, "id": identifier or english.lower(), "field": "name", "en": english,
            "es": spanish, "match": "own", "topic": "", "layer": layer, "scope": layer,
            "en_sources": [], "es_sources": []}


class SharedSpanishTest(unittest.TestCase):
    """Two English names a list shows under one Spanish name (TOOL-0671).

    Why it exists: C14's wave 3 gave the Devourer "Devorador", already the
    Hunger's name in core; only a checker reading the whole table noticed."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.keep = Path(temporary.name) / "shared-names-keep.tsv"

    def kept(self, rows: str = "") -> Any:
        from tools.tree import keeps
        if rows:
            self.keep.write_text("# " + "\t".join(glossary.SHARED_KEEP_COLUMNS) + "\n" + rows,
                                 encoding="utf-8")
        return keeps.read(str(self.keep), glossary.SHARED_KEEP_COLUMNS,
                          pinned=glossary.SHARED_KEEP_PINNED)

    def found(self, own: list[AlignedRow], below: list[AlignedRow], rows: str = "",
              shown: dict[tuple[str, str], str] | None = None
              ) -> tuple[list[tuple[str, str, str]], list[str]]:
        findings, stale = glossary.shared_spanish(own, below, self.kept(rows), shown or {})
        return ([(hit.row["id"], hit.term, hit.expected) for hit in findings],
                [row.shown() for row in stale])

    def test_an_own_name_sharing_an_ancestor_s_spanish_in_its_family_is_found(self) -> None:
        hunger = name_row("Creature", "Hunger", "Devorador", "hunger", "core")
        devourer = name_row("Creature", "Devourer", "Devorador", "names:Creature:Devourer")
        self.assertEqual(self.found([devourer], [hunger]),
                         ([("names:Creature:Devourer", "Devorador",
                            "Hunger (Creature:hunger, core)")], []))
        # An NPC is in the creature's family, a spell in its own.
        self.assertEqual(len(self.found([devourer], [{**hunger, "type": "Npc"}])[0]), 1)
        self.assertEqual(self.found([devourer], [{**hunger, "type": "Spell"}]), ([], []))
        # Items share one family: a weapon and a misc item show in one inventory.
        self.assertEqual(len(self.found([name_row("Weapon", "Sledgehammer", "Mazo")],
                                        [name_row("MiscItem", "Mallet", "mazo", layer="td")])[0]),
                         1)

    def test_twins_ancestors_alone_and_a_restated_record_are_not_found(self) -> None:
        cases = {
            "reordered": ([name_row("Armor", "Left Steel Gauntlet", "Guantelete izq.")],
                          [name_row("Armor", "Steel Left Gauntlet", "Guantelete izq.",
                                    layer="core")]),
            "spaced": ([name_row("Creature", "Frost Atronach", "Atronach de hielo")],
                       [name_row("Creature", "Frost  Atronach", "Atronach de hielo",
                                 layer="core")]),
            "ancestors": ([], [name_row("Spell", "Heal", "Curar", layer="core"),
                               name_row("Spell", "Healing", "Curar", layer="td")]),
            "restated": ([name_row("Weapon", "Dart of Judgement", "Dardo", "dart")],
                         [name_row("Weapon", "Dart of Judgment", "Dardo", "DART", "core")]),
        }
        for case, (own, below) in cases.items():
            with self.subTest(case):
                self.assertEqual(self.found(own, below), ([], []))

    def test_a_record_the_layer_renames_is_judged_by_its_new_name(self) -> None:
        """TOOL-0916. Intent: a record is one object, under the name the
        layer's game shows for it.
        Why it exists: a `names` row holds no record id, so each core record
        Rebirth only renames was judged against its own old English.
        Scenario: Rebirth mends "Skull of St. Roris" and keeps core's name of
        exquisite_amulet_hlervu1 beside its own "Hlervu's Locket"."""
        own = [name_row("MiscItem", "Skull of Saint Roris", "Calavera", "names:MiscItem:Skull")]
        below = [name_row("MiscItem", "Skull of St. Roris", "Calavera", "Skull_Roris", "core")]
        renamed = {("MiscItem", "skull_roris"): "Skull of Saint Roris"}
        self.assertEqual(self.found(own, below, shown=renamed), ([], []))
        # A second record core names so, which the layer leaves alone, stays a pair.
        left = [*below, name_row("MiscItem", "Skull of St. Roris", "Calavera", "copy", "core")]
        self.assertEqual(len(self.found(own, left, shown=renamed)[0]), 1)
        # So does a record the layer restates under the ancestor's own name.
        locket = [name_row("Clothing", "Hlervu's Locket", "Relicario Hlervu",
                           "names:Clothing:Hlervu's Locket")]
        amulet = [name_row("Clothing", "Hlervu Locket", "Relicario Hlervu", "Amulet", "core")]
        self.assertEqual(len(self.found(locket, amulet, shown={
            ("Clothing", "amulet"): "Hlervu Locket"})[0]), 1)

    def test_a_keep_row_pins_the_english_it_judged(self) -> None:
        own = [name_row("Armor", "Steel Helmet", "Casco de acero")]
        below = [name_row("Armor", "Steel Helm", "Casco de acero", layer="core")]
        row = "item\tcasco de acero\tSteel Helm | Steel Helmet\tSpanish has one word.\n"
        self.assertEqual(self.found(own, below, row), ([], []))
        # A third English joins: the row no longer judges the group.
        third = own + [name_row("Armor", "Steel Casque", "Casco de acero")]
        hits, stale = self.found(third, below, row)
        self.assertEqual((len(hits), len(stale)), (1, 1))
        # A row with nothing to excuse is stale.
        self.assertEqual(len(self.found([], below, row)[1]), 1)

    def test_a_keep_row_pins_one_order_of_spellings_that_differ_in_case(self) -> None:
        """Intent: the pinned English has one order, whatever the hash seed.
        Why it exists: `Rusted Lever | Rusted lever` came out in either order,
        so a row matched in some runs and was stale in others.
        Scenario: several records spell one English name with other capitals."""
        spellings = ["RUSTED LEVER", "RUSTED Lever", "Rusted LEVER", "Rusted Lever",
                     "Rusted lever", "rusted lever"]
        below = [name_row("Activator", english, "Palanca oxidada", f"lever{n}", "core")
                 for n, english in enumerate(spellings)]
        row = ("Activator\tpalanca oxidada\t" + " | ".join([*spellings, "Rusty Lever"])
               + "\tSpanish has one word.\n")
        self.assertEqual(self.found([name_row("Activator", "Rusty Lever", "Palanca oxidada")],
                                    below, row), ([], []))


class FoldAndMatchTest(unittest.TestCase):
    """The fast fold and match keep the plain definitions' results."""

    @staticmethod
    def plain_fold(text: str) -> str:
        import unicodedata
        return "".join(char for char in unicodedata.normalize("NFD", text.lower())
                       if unicodedata.category(char) != "Mn")

    def test_fold_drops_exactly_the_nonspacing_marks(self) -> None:
        samples = ["Señor Nerevarine", "¿Qué AÑO? ¡Ü!", "Ægis ǅ ﬁ İstanbul",
                   "ȩ́ a⃝ ःx ཱི", "plain ascii", "",
                   "".join(chr(n) for n in range(0x250, 0x400))]
        for text in samples:
            with self.subTest(text=text):
                self.assertEqual(glossary.fold(text), self.plain_fold(text))
                self.assertEqual(glossary.fold(text), self.plain_fold(text))  # cached

    def test_a_match_needs_the_form_as_a_whole_word(self) -> None:
        pattern = glossary.word_re("Ash")
        scope = glossary.CompiledScope([], {"ash": [(0, "ash", pattern)]}, [])
        for text, found in (("the ash storm", {0: {"ash"}}), ("ashlander", {}),
                            ("no match", {}), ("cash, ash", {0: {"ash"}})):
            with self.subTest(text=text):
                self.assertEqual(dict(glossary.english_matches(scope, text)), found)

    def test_the_resolver_remembers_each_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "target"
            target.mkdir()
            link = Path(tmp) / "link"
            link.symlink_to(target)
            resolve = glossary.resolver()
            self.assertEqual(resolve(str(link)), target.resolve())
            link.unlink()
            # Remembered for the pass: the rows are read once.
            self.assertEqual(resolve(link), target.resolve())
            self.assertEqual(glossary.resolver()(link), link.resolve())


if __name__ == "__main__":
    unittest.main()
