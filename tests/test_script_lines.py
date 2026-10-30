import unittest

from tools.checks.script_lines import MAX_BYTES, long_lines


class LongLinesTests(unittest.TestCase):
    def test_indentation_does_not_count(self) -> None:
        text = 'begin x\r\n\t\t' + 'a' * MAX_BYTES + '\r\nend x'
        self.assertEqual(list(long_lines(text)), [])

    def test_a_line_past_the_limit_is_reported(self) -> None:
        # VampireCheck line 31 was 523 bytes (research/1/F3).
        text = 'begin x\r\n\t' + 'a' * 523 + '\r\nend x'
        self.assertEqual(list(long_lines(text)), [(2, 523)])

    def test_an_accent_is_one_byte(self) -> None:
        # The plugin stores Windows-1252, where "ñ" is one byte, not two.
        self.assertEqual(list(long_lines('ñ' * MAX_BYTES)), [])


if __name__ == '__main__':
    unittest.main()
