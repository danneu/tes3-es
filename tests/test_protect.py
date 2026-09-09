import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import protect  # noqa: E402


def _index_class() -> type:
    for name in dir(protect):
        obj = getattr(protect, name)
        if isinstance(obj, type) and hasattr(obj, "add_all"):
            return obj
    raise AssertionError("protect.py exposes no index class")


class DeletedTopicsTest(unittest.TestCase):
    def test_deleted_topic_is_not_protected(self) -> None:
        idx = _index_class()()
        idx.add_all([
            {"type": "Dialogue", "id": "saber", "dialogue_type": "Topic", "flags": "DELETED"},
            {"type": "Dialogue", "id": "sable", "dialogue_type": "Topic"},
        ])
        self.assertNotIn("saber", idx.topics)
        self.assertIn("sable", idx.topics)


class QuestNameLinkTest(unittest.TestCase):
    """OpenMW hyperlinks journal entry bodies, never quest names."""

    def test_quest_name_is_not_link_bearing(self) -> None:
        self.assertFalse(protect.links_text("DialogueInfo", "Journal", "Name"))

    def test_journal_entry_body_is_link_bearing(self) -> None:
        self.assertTrue(protect.links_text("DialogueInfo", "Journal", "Finished"))
        self.assertTrue(protect.links_text("DialogueInfo", "Journal", None))

    def test_dialogue_topic_response_is_link_bearing(self) -> None:
        self.assertTrue(protect.links_text("DialogueInfo", "Topic", None))

    def test_a_name_outside_a_journal_is_link_bearing(self) -> None:
        self.assertTrue(protect.links_text("DialogueInfo", "Greeting", "Name"))

    def test_ini_text_is_not_link_bearing(self) -> None:
        self.assertFalse(protect.links_text("Ini"))

    def test_book_text_is_not_link_bearing(self) -> None:
        self.assertFalse(protect.links_text("Book"))


if __name__ == "__main__":
    unittest.main()
