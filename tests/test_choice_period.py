"""A Choice button ends as its English ends (DEC-0454)."""
import unittest

from tools.checks import choice_period
from tools.tree.literals import script_shown


class ChoicePeriodTests(unittest.TestCase):
    def test_a_period_the_english_lacks_is_unwanted(self) -> None:
        self.assertEqual(choice_period.problem("Follow me", "Sígueme."),
                         choice_period.UNWANTED)
        self.assertEqual(choice_period.problem("Is it far?", "¿Está lejos? Dímelo."),
                         choice_period.UNWANTED)

    def test_a_period_the_english_has_is_missing(self) -> None:
        self.assertEqual(choice_period.problem("Keep the item.", "Quédate con el objeto"),
                         choice_period.MISSING)

    def test_olvidalo_keeps_its_period(self) -> None:
        """Intent: DEC-0339's "Olvídalo." keeps its period whatever the
        English "Nevermind" ends in."""
        self.assertEqual(choice_period.problem("Nevermind", "Olvídalo."), "")
        self.assertEqual(choice_period.problem("Nevermind", "Olvídalo"),
                         choice_period.MISSING)

    def test_a_matching_end_passes(self) -> None:
        self.assertEqual(choice_period.problem("Follow me", "Sígueme"), "")
        self.assertEqual(choice_period.problem("Follow me.", "Sígueme."), "")

    def test_an_ellipsis_is_no_period_and_spanish_marks_end_a_label(self) -> None:
        self.assertEqual(choice_period.problem("Well...", "Bueno..."), "")
        self.assertEqual(choice_period.problem("Uh", "Eh..."), "")
        self.assertEqual(choice_period.problem("Well...", "Bueno."), choice_period.UNWANTED)
        self.assertEqual(choice_period.problem("Well…", "Bueno."), choice_period.UNWANTED)
        # A doubled period is an English typo for one.
        self.assertEqual(choice_period.problem("I can repair them..", "Puedo repararlas."), "")
        self.assertEqual(choice_period.problem("Who are you.", "¿Quién eres?"), "")


class ScriptCallsTests(unittest.TestCase):
    def test_each_literal_takes_the_call_of_its_line(self) -> None:
        script = ('Player->MessageBox "Hi" "Ok"\r\nChoice "Yes" 1 "No" 2\r\n'
                  'Say "Vo\\a.wav" "Hello"')
        self.assertEqual([call for _text, call in script_shown(script)],
                         ["messagebox", "messagebox", "choice", "choice", "say"])


if __name__ == "__main__":
    unittest.main()
