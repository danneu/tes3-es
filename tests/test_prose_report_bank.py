"""`prose_report --bank`: a voice run selects the lines whose sound path
sits in one bank, and nothing else."""
import unittest

from tools.edit import prose_report


def line(iid: str, bank: str) -> prose_report.Line:
    return prose_report.Line(type="DialogueInfo", id=iid, field="text", es="x",
                             topic="Hello", ttype="Voice", plugin="Morrowind",
                             quest="", order=0, bank=bank)


class BankTest(unittest.TestCase):
    def test_bank_of_reads_the_sound_path(self) -> None:
        self.assertEqual(prose_report.bank_of({"sound_path": "vo\\b\\f\\Hlo_BF117.mp3"}), "b/f")
        self.assertEqual(prose_report.bank_of({"sound_path": "Vo\\B\\F\\Hlo_BF117.mp3"}), "b/f")
        self.assertEqual(prose_report.bank_of({"sound_path": "vo\\misc\\a.mp3"}), "misc")
        self.assertEqual(prose_report.bank_of({"sound_path": ""}), "")
        self.assertEqual(prose_report.bank_of({}), "")

    def test_select_keeps_one_bank(self) -> None:
        args = prose_report.selector_parser().parse_args(["--bank", "B/F"])
        picked = prose_report.select([line("1", "b/f"), line("2", "b/m"), line("3", "")], args)
        self.assertEqual([ln.id for ln in picked], ["1"])


if __name__ == "__main__":
    unittest.main()
