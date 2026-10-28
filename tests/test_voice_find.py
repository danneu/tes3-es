"""The sidebar's search finds a line in any group by its file name or text."""
import unittest

from tools.voice.ui import server


def line(path: str, group: str, english: str = "", spanish: str | None = None) -> dict[str, object]:
    return {"path": path, "group": group, "english": english, "spanish": spanish}


FILES = [
    line("v/CrAtk_vKF005.mp3", "v", "Die!", "¡Muere!"),
    line("v/Hit_vKF005.mp3", "v"),
    line("d/m/Hlo_DM001.mp3", "d/m", "Outlander."),
]


class FindLinesTests(unittest.TestCase):
    def test_a_file_name_finds_its_line_whatever_its_case(self) -> None:
        found = server.find_lines(FILES, "cratk_vkf005", limit=10)
        self.assertEqual(found["total"], 1)
        self.assertEqual([(m["path"], m["group"]) for m in found["matches"]],
                         [("v/CrAtk_vKF005.mp3", "v")])

    def test_english_and_spanish_text_match_as_in_the_bank_filter(self) -> None:
        self.assertEqual(server.find_lines(FILES, "outlander", limit=10)["total"], 1)
        self.assertEqual(server.find_lines(FILES, "muere", limit=10)["total"], 1)

    def test_the_list_stops_at_the_limit_and_says_how_many_matched(self) -> None:
        found = server.find_lines(FILES, "vkf005", limit=1)
        self.assertEqual(len(found["matches"]), 1)
        self.assertEqual(found["total"], 2)

    def test_a_blank_query_finds_nothing(self) -> None:
        self.assertEqual(server.find_lines(FILES, "  ", limit=10), {"matches": [], "total": 0})


if __name__ == "__main__":
    unittest.main()
