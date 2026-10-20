"""DIGEST.md must cite every DECISIONS and TOOLING entry, and only real ones."""

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import digest_check

DECISIONS = "# Decisions\n\n## 1. One (2026-09-03)\n\nText.\n\n## 3. Three (2026-09-03)\n\n## 84. Shared (2026-09-08)\n"
TOOLING = "# Tooling\n\n## 2. Two (2026-09-03)\n\n## 84. Shared (2026-09-08)\n\n## Removed\n"


def run(digest: str) -> dict[str, list[str]]:
    return digest_check.check({"D": DECISIONS, "T": TOOLING}, digest)


class DigestCheckTests(unittest.TestCase):
    def test_every_entry_cited_passes(self) -> None:
        self.assertEqual(run("- A rule. (D1, T2, D3)\n\nD84, T84 history.\n"),
                         {"missing": [], "unknown": []})

    def test_an_uncited_entry_is_missing(self) -> None:
        self.assertEqual(run("- (D1, T2, D84, T84)\n")["missing"], ["D3"])

    def test_a_shared_number_needs_both_prefixes(self) -> None:
        self.assertEqual(run("- (D1, T2, D3, D84)\n")["missing"], ["T84"])

    def test_the_wrong_prefix_is_unknown_and_leaves_the_entry_missing(self) -> None:
        result = run("- (D1, D2, D3, D84, T84)\n")
        self.assertEqual(result, {"missing": ["T2"], "unknown": ["D2"]})

    def test_a_cite_of_no_entry_is_unknown(self) -> None:
        self.assertEqual(run("- (D1, T2, D3, D84, T84, T999)\n")["unknown"], ["T999"])

    def test_only_heading_numbers_are_entries(self) -> None:
        logs = {"D": "## 5. Five\nsee entry 6.\n### 7. Not an entry\n", "T": ""}
        self.assertEqual(digest_check.check(logs, ""), {"missing": ["D5"], "unknown": []})

    def test_tokens_inside_words_and_bare_numbers_are_not_cites(self) -> None:
        digest = "- (D1, T2, D3, D84, T84) UUIDv7, 3E, 185(3), amends 137, TD5x.\n"
        self.assertEqual(run(digest), {"missing": [], "unknown": []})


if __name__ == "__main__":
    unittest.main()
