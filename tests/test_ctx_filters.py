"""How `just ctx` glosses a dialogue filter."""

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import ctx


def function_filter(function: str, comparison: str, value: int) -> dict[str, object]:
    return {"index": 0, "filter_type": "Function", "function": function,
            "comparison": comparison, "id": "",
            "value": {"type": "Integer", "data": value}}


class FilterLineTest(unittest.TestCase):
    def test_faction_rank_difference_is_player_minus_speaker(self) -> None:
        # OpenMW computes the player's rank in the speaker's faction minus
        # the speaker's rank, so "> 1" means the player outranks the speaker.
        line = ctx.filter_line(function_filter("FactionRankDifference", "Greater", 1))
        self.assertEqual(line, "player rank minus speaker rank > 1")


if __name__ == "__main__":
    unittest.main()
