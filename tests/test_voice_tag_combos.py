"""The review card offers the directions a group's clips in use were made with,
and the bank header ranks their single tags."""
import unittest

from tools.voice.ui import server


def line(path: str, group: str) -> dict[str, object]:
    return {"path": path, "group": group}


def clip(direction: str) -> dict[str, object]:
    return {"candidate": "c1", "direction": direction}


FILES = [line(f"b/m/{n}.mp3", "b/m") for n in range(7)] + [line("d/m/0.mp3", "d/m")]


class TagCombosTests(unittest.TestCase):
    def test_the_same_tags_in_any_order_or_spelling_count_as_one_combo(self) -> None:
        made = {"b/m/0.mp3": clip("scratchy,gruff"), "b/m/1.mp3": clip("[scratchy] [gruff]"),
                "b/m/2.mp3": clip("gruff, scratchy"), "b/m/3.mp3": clip("angry")}
        self.assertEqual(server.tag_combos(FILES, made, "b/m", limit=5),
                         [{"direction": "scratchy,gruff", "count": 3},
                          {"direction": "angry", "count": 1}])

    def test_only_the_groups_clips_with_a_direction_count(self) -> None:
        made = {"b/m/0.mp3": clip(""), "b/m/1.mp3": {"tool": "skip", "direction": "slow"},
                "d/m/0.mp3": clip("slow"), "b/m/2.mp3": clip("snob")}
        self.assertEqual(server.tag_combos(FILES, made, "b/m", limit=5),
                         [{"direction": "snob", "count": 1}])

    def test_the_list_keeps_the_most_used_up_to_the_limit(self) -> None:
        made = {"b/m/0.mp3": clip("a"), "b/m/1.mp3": clip("b"), "b/m/2.mp3": clip("b"),
                "b/m/3.mp3": clip("c")}
        self.assertEqual([c["direction"] for c in server.tag_combos(FILES, made, "b/m", limit=2)],
                         ["b", "a"])


class TagCountsTests(unittest.TestCase):
    def test_each_tag_counts_once_per_clip_in_any_spelling(self) -> None:
        made = {"b/m/0.mp3": clip("scratchy,gruff"), "b/m/1.mp3": clip("[Gruff] [slow]"),
                "b/m/2.mp3": clip("gruff, gruff"), "b/m/3.mp3": clip("")}
        self.assertEqual(server.tag_counts(FILES, made, "b/m", limit=5),
                         [{"tag": "gruff", "count": 3}, {"tag": "scratchy", "count": 1},
                          {"tag": "slow", "count": 1}])

    def test_only_the_groups_clips_in_use_count_up_to_the_limit(self) -> None:
        made = {"b/m/0.mp3": clip("a,b"), "b/m/1.mp3": clip("b"),
                "b/m/2.mp3": {"tool": "skip", "direction": "c"}, "d/m/0.mp3": clip("c")}
        self.assertEqual(server.tag_counts(FILES, made, "b/m", limit=1),
                         [{"tag": "b", "count": 2}])


if __name__ == "__main__":
    unittest.main()
