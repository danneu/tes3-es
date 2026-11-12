"""Counting the clips by kind and listing the actors' recordings (TOOL-0618)."""
import unittest
from typing import Any

from tools.voice import actor

PROVENANCE: dict[str, Any] = {
    "a/m/Hlo_1.mp3": {"tool": "elevenlabs", "review": "approved"},
    "a/m/Hlo_2.mp3": {"tool": "elevenlabs", "review": "approved"},
    "Misc/B.mp3": {"tool": "actor", "review": "approved"},
    "Misc/A.mp3": {"tool": "actor", "review": "approved"},
    "a/m/Hlo_3.mp3": {"tool": "manual", "review": "approved"},
    "a/m/Hit_1.mp3": {"tool": "none", "reason": "grunt"},
}


class KindsTest(unittest.TestCase):

    def test_a_mark_is_not_a_clip(self) -> None:
        self.assertEqual(dict(actor.kinds(PROVENANCE)),
                         {"elevenlabs": 2, "actor": 2, "manual": 1})

    def test_the_report_counts_each_kind_and_lists_the_recordings(self) -> None:
        self.assertEqual(actor.report("core", PROVENANCE), [
            "voice-actor: core: 5 clips: 2 actor, 2 elevenlabs, 1 manual",
            "  Misc/A.mp3", "  Misc/B.mp3"])


if __name__ == "__main__":
    unittest.main()
