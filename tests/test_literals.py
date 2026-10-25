"""Behavioral tests for the literal prefilter: it never rejects a text its
regex matches, and its case folding agrees with the engine's."""
import re
import sys
import unittest

from tools.checks import literals, variety


class NoFalseNegativeTests(unittest.TestCase):
    def test_every_matching_text_passes(self) -> None:
        shapes = {
            r"(?<![^\W\d_])co[gſ][eií]\w*": ["Cogí", "COGE", "cogiendo", "coſe"],
            r"maj[ao]s?(?!\s+y)": ["majos", "MAJA"],
            r"(?:he|has)\s+de\s+(?P<w>\w+r)": ["Has de ir", "he\tde volver"],
            r"(?:^|[¡¿])(?P<w>vale)(?=\s*[.,])": ["¡Vale.", "VALE,"],
            r"a\s+(?:tomar|ir)?\s*por": ["a  por", "A tomar por"],
            r"(?i:foo)bar|baz": ["FOObar", "bAz"],
            r"x(?:ab){1,3}y": ["xababy", "XABY"],
            r"[a-c]{2}d": ["bcd", "ABD"],
            r"\w+(?<=k)\b": ["park", "PARK", "parK"],  # Kelvin sign folds to k
            r"is": ["İS", "ıs"],  # dotted capital I, dotless i
        }
        for pattern, texts in shapes.items():
            rule = literals.Rule(re.compile(pattern, re.I | re.M))
            for text in texts:
                with self.subTest(pattern=pattern, text=text):
                    self.assertIsNotNone(rule.rx.search(text))
                    self.assertTrue(rule.may_match(text, literals.fold(text)))
        self.assertFalse(literals.Rule(re.compile("maj[ao]", re.I)).may_match("mujer", "mujer"))

    def test_a_pattern_without_a_literal_always_runs(self) -> None:
        for pattern in (r"\w+", r"(?:a|\w)+", r"[^x]y?", ""):
            with self.subTest(pattern=pattern):
                self.assertIsNone(literals.required(pattern, re.I))
                self.assertTrue(literals.Rule(re.compile(pattern)).may_match("", ""))

    def test_fold_agrees_with_ignorecase_on_every_code_point(self) -> None:
        # Every character an IGNORECASE rule's literal holds, tried against
        # every code point by the engine itself.
        lexicon = variety.read_lexicon(variety.default_lexicon())
        rules = lexicon.gates + variety.VOSOTROS_GATE
        alphabet = {ch for rule in rules for lit in rule.lits or () for ch in lit}
        every = "".join(chr(x) for x in range(sys.maxunicode + 1) if not 0xD800 <= x < 0xE000)
        folded = literals.fold(every)
        self.assertEqual(len(folded), len(every))
        # Unchanged code points cannot fold onto a literal character but
        # itself, so only the changed ones need a pass in Python.
        onto: dict[str, set[str]] = {}
        for a, b in zip(every, folded):
            if a != b:
                onto.setdefault(b, set()).add(a)
        for ch in sorted(alphabet):
            with self.subTest(ch=ch):
                self.assertEqual(literals.fold(ch), ch)
                engine = {m.group() for m in re.finditer(re.escape(ch), every, re.I)}
                ours = onto.get(ch, set()) | {ch}
                self.assertEqual(engine, ours)


if __name__ == "__main__":
    unittest.main()
