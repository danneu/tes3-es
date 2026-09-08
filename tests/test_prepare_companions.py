"""Companion preparation keeps explicit scope and source-derived context."""
import hashlib
import json
from pathlib import Path
from typing import Any
import unittest
from unittest.mock import patch

import test_prepare_run as preparation_fixture

prepare_run = preparation_fixture.prepare_run
import run_state


class CompanionPreparationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.fixture = preparation_fixture.PreparationTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.root: Path = self.fixture.root
        self.manifest = self.root / "companions-request.json"

    def request(self, rid: str = "other", topic: str = "First") -> dict[str, Any]:
        return {"type": "DialogueInfo", "id": rid, "field": "text",
                "topic": topic, "reason": "Keep the related response consistent."}

    def prepare(self, requests: Any, name: str = "companions",
                ranges: list[str] | None = None) -> Path:
        self.manifest.write_text(json.dumps(requests), encoding="utf-8")
        return prepare_run.prepare(self.root, name, ranges or ["b:02:02"],
                                   self.fixture.plan, self.fixture.brief,
                                   self.fixture.aligned, self.manifest)

    def items(self, run: Path) -> list[dict[str, Any]]:
        return self.fixture.items(run)

    def assert_not_ready(self, name: str) -> None:
        self.assertFalse((self.root / "tmp/runs" / name / "workflow-args.json").exists())

    def test_exact_topic_and_metadata_come_from_current_source(self) -> None:
        self.fixture.records[1]["text"] = "Primero, First."
        self.fixture.records[1]["speaker_id"] = "speaker"
        self.fixture.save_source()
        request = self.request("reused")
        before = {path: path.read_bytes() for path in self.root.rglob("*") if path.is_file()}
        run = self.prepare([request])
        items = self.items(run)
        self.assertEqual(len(items), 1)
        item = items[0]
        self.assertEqual(prepare_run.identity(item), ("DialogueInfo", "reused", "text", "first"))
        self.assertEqual(item["es"], "Primero, First.")
        self.assertEqual(item["en"], "Same English")
        self.assertIn("First", item["protect"])
        self.assertIn("other", [twin["id"] for twin in item["twins"]])
        self.assertEqual(item["meta"]["scope"], "core")
        for path, data in before.items():
            self.assertEqual(path.read_bytes(), data)
        inputs = json.loads((run / "inputs.json").read_text())
        self.assertEqual(inputs[self.manifest.name], hashlib.sha256(self.manifest.read_bytes()).hexdigest())
        inventory = json.loads((run / "inventory.json").read_text())
        self.assertEqual(len(inventory), 1)
        self.assertEqual(inventory[0]["unit"], "b-02")
        self.assertEqual(inventory[0]["items"], 0)
        companions = json.loads((run / "companions.json").read_text())
        self.assertEqual(companions["requests"], [request])
        self.assertEqual(companions["items"], 1)
        self.assertEqual(companions["duplicates"], 0)
        self.assertEqual(len(companions["chunks"]), 1)
        summary = (run / "inventory.md").read_text().lower()
        self.assertIn("companion", summary)
        self.assertIn("1 units", summary)

    def test_overlapping_unit_target_is_not_added_twice(self) -> None:
        baseline = self.fixture.prepare("baseline", ["a:01:01"])
        run = self.prepare([self.request()], ranges=["a:01:01"])
        self.assertEqual(self.items(run), self.items(baseline))
        self.assertEqual(json.loads((run / "inventory.json").read_text()),
                         [{**row, "chunks": [p.replace("baseline", "companions") for p in row["chunks"]]}
                          for row in json.loads((baseline / "inventory.json").read_text())])
        companions = json.loads((run / "companions.json").read_text())
        self.assertEqual(companions["items"], 0)
        self.assertEqual(companions["duplicates"], 1)
        self.assertEqual(companions["chunks"], [])

    def test_two_topics_with_same_id_are_distinct_requests(self) -> None:
        run = self.prepare([self.request("reused", "First"), self.request("reused", "Second")])
        self.assertEqual({(item["meta"]["topic"], item["es"]) for item in self.items(run)},
                         {("First", "Primero."), ("Second", "Segundo.")})

    def test_literal_quotes_in_identity_survive_report_extraction(self) -> None:
        identifier = 'a "quoted" id'
        self.fixture.records[2]["id"] = identifier
        self.fixture.save_source()
        run = self.prepare([self.request(identifier)])
        self.assertEqual([(item["id"], item["es"]) for item in self.items(run)],
                         [(identifier, "Otro.")])

    def test_book_companion_and_chunk_limit(self) -> None:
        self.fixture.records.append({"type": "Book", "id": "book", "name": "Libro", "text": "<BR>Texto."})
        self.fixture.records[1:1] = [{"type": "DialogueInfo", "id": f"extra-{i}", "text": "Texto."}
                                     for i in range(41)]
        self.fixture.save_source()
        requests = [self.request(f"extra-{i}") for i in range(41)]
        requests.append({"type": "Book", "id": "book", "field": "text", "reason": "Read the related book."})
        run = self.prepare(requests)
        items = self.items(run)
        self.assertEqual(len(items), 42)
        books = [item for item in items if item["type"] == "Book"]
        self.assertEqual(books[0]["es"], "<BR>Texto.")
        self.assertEqual(books[0]["meta"]["name"], "Libro")
        args = json.loads((run / "workflow-args.json").read_text())
        sizes = [len(json.loads((self.root / path).read_text())) for path in args["chunks"]]
        self.assertEqual(sum(sizes), 42)
        self.assertTrue(all(0 < size <= 40 for size in sizes))

    def test_malformed_and_unsupported_requests_never_publish_arguments(self) -> None:
        valid = self.request()
        invalid: list[Any] = [None, {}, [], ["other"], [dict(valid, reason=" ")],
                              [dict(valid, id="")], [dict(valid, field="name")],
                              [dict(valid, type="Npc")], [dict(valid, scope="expansion")],
                              [dict(valid, topic="")], [{k: v for k, v in valid.items() if k != "topic"}],
                              [dict(valid, type="Book")], [dict(valid, type="Book", topic=None)],
                              [valid, dict(valid, id="OTHER", topic="FIRST")]]
        for index, requests in enumerate(invalid):
            name = f"invalid-{index}"
            with self.subTest(requests=requests), self.assertRaises(ValueError):
                self.prepare(requests, name)
            self.assert_not_ready(name)

    def test_missing_deleted_and_protected_companions_are_refused(self) -> None:
        self.fixture.records[2]["flags"] = "DELETED"
        self.fixture.save_source()
        requests = [self.request("missing"), self.request("other"), self.request("protected"),
                    self.request("archaic"), self.request("reused", "Wrong")]
        for index, request in enumerate(requests):
            name = f"unavailable-{index}"
            with self.subTest(request=request), self.assertRaises(ValueError):
                self.prepare([request], name)
            self.assert_not_ready(name)

    def test_disagreeing_plugin_copies_are_refused(self) -> None:
        copy = self.root / "src/other/copy.json"
        copy.parent.mkdir()
        copy.write_text(json.dumps([self.fixture.records[0],
                                    {"type": "DialogueInfo", "id": "other", "text": "Distinto."}]))
        with self.assertRaises(ValueError):
            self.prepare([self.request()])
        self.assert_not_ready("companions")

    def test_manifest_mutation_during_extraction_never_publishes_arguments(self) -> None:
        original = prepare_run.batch.main

        def mutate_manifest(args: list[str]) -> int:
            result: int = original(args)
            self.manifest.write_text(self.manifest.read_text() + "\n")
            return result

        with patch.object(prepare_run.batch, "main", side_effect=mutate_manifest):
            with self.assertRaisesRegex(ValueError, "inputs changed"):
                self.prepare([self.request()])
        self.assert_not_ready("companions")

    def test_existing_run_preserves_all_prepared_artifacts(self) -> None:
        run = self.prepare([self.request()])
        before = {path: path.read_bytes() for path in run.rglob("*") if path.is_file()}
        with self.assertRaises(FileExistsError):
            self.prepare([self.request("reused", "Second")])
        self.assertEqual(before, {path: path.read_bytes() for path in run.rglob("*") if path.is_file()})

    def test_companion_is_a_required_review_target_and_manifest_remains_bound(self) -> None:
        run = self.prepare([self.request()])
        args = json.loads((run / "workflow-args.json").read_text())
        basis = json.loads((run / "inputs.json").read_text())
        state = run_state.initialize(self.root, "companions", args["chunks"], args["brief"], basis)
        report = run_state.report(state)
        self.assertEqual(report["items"], 1)
        self.assertFalse(report["review_complete"])
        self.assertIn("missing writing", report["chunks"][0]["blockers"])
        self.assertIn("missing verification", report["chunks"][0]["blockers"])
        self.manifest.write_text(self.manifest.read_text() + "\n")
        self.assertIn(str(self.manifest.resolve()), run_state.report(state)["stale_basis"])
        with self.assertRaisesRegex(ValueError, "prepared inputs changed"):
            run_state.initialize(self.root, "changed", args["chunks"], args["brief"], basis)


if __name__ == "__main__":
    unittest.main()
