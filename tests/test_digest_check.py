"""DIGEST.md must cite every DECISIONS and TOOLING entry, and only real ones."""

import unittest

from tools.checks import digest_check

DECISIONS = ("# Decisions\n\n## DEC-0001. One (2026-09-03)\n\nText.\n\n"
             "## DEC-0003. Three (2026-09-03)\n\n## DEC-0084. Shared (2026-09-08)\n")
TOOLING = ("# Tooling\n\n## TOOL-0002. Two (2026-09-03)\n\n## TOOL-0084. Shared (2026-09-08)\n\n"
           "## Removed\n")
ALL = "DEC-0001, TOOL-0002, DEC-0003, DEC-0084, TOOL-0084"


def run(digest: str) -> dict[str, list[str]]:
    return digest_check.check({"DEC": DECISIONS, "TOOL": TOOLING}, digest)


class DigestCheckTests(unittest.TestCase):
    def test_every_entry_cited_passes(self) -> None:
        self.assertEqual(run("- A rule. (DEC-0001, TOOL-0002, DEC-0003(2))\n\n"
                             "DEC-0084, TOOL-0084 history.\n"),
                         {"missing": [], "unknown": [], "empty": []})

    def test_an_uncited_entry_is_missing(self) -> None:
        self.assertEqual(run("- (DEC-0001, TOOL-0002, DEC-0084, TOOL-0084)\n")["missing"],
                         ["DEC-0003"])

    def test_a_shared_number_needs_both_prefixes(self) -> None:
        self.assertEqual(run("- (DEC-0001, TOOL-0002, DEC-0003, DEC-0084)\n")["missing"],
                         ["TOOL-0084"])

    def test_the_wrong_prefix_is_unknown_and_leaves_the_entry_missing(self) -> None:
        result = run("- (DEC-0001, DEC-0002, DEC-0003, DEC-0084, TOOL-0084)\n")
        self.assertEqual(result, {"missing": ["TOOL-0002"], "unknown": ["DEC-0002"],
                                  "empty": []})

    def test_a_cite_of_no_entry_is_unknown(self) -> None:
        self.assertEqual(run(f"- ({ALL}, TOOL-0999)\n")["unknown"], ["TOOL-0999"])

    def test_only_token_headings_are_entries(self) -> None:
        logs = {"DEC": "## DEC-0005. Five\nsee DEC-0006.\n### DEC-0007. Not an entry\n"
                       "## 8. Old spelling\n",
                "TOOL": "## TOOL-0009. Nine\n"}
        self.assertEqual(digest_check.check(logs, "TOOL-0009"),
                         {"missing": ["DEC-0005"], "unknown": [], "empty": []})

    def test_a_log_with_no_entry_fails(self) -> None:
        # Intent: a heading pattern that matches nothing cannot pass.
        # Why it exists: the rename to DEC-/TOOL- tokens (plan/261022-1259/I4)
        # would leave the old `## N.` parser finding no entry and no cite.
        old = {"DEC": "## 1. One\n", "TOOL": "## 2. Two\n"}
        self.assertEqual(digest_check.check(old, "(D1, T2)"),
                         {"missing": [], "unknown": [], "empty": ["DEC", "TOOL"]})
        self.assertEqual(digest_check.check({"DEC": DECISIONS, "TOOL": ""}, ALL)["empty"],
                         ["TOOL"])

    def test_history_notes_neither_head_nor_cite(self) -> None:
        # Regression (review of C2): the header note's example token
        # counted as a cite, so it covered its entry and would turn unknown
        # once the entry was deleted.
        note = "<!-- history-note -->\n> `git log -S DEC-0003`, `## DEC-0005. X`\n<!-- /history-note -->\n"
        result = digest_check.check({"DEC": note + DECISIONS, "TOOL": TOOLING},
                                    note + "DEC-0001, TOOL-0002, DEC-0084, TOOL-0084, DEC-0005")
        self.assertEqual(result, {"missing": ["DEC-0003"], "unknown": ["DEC-0005"], "empty": []})

    def test_a_placeholder_token_fails_in_any_of_the_three_files(self) -> None:
        # <!-- history-note -->
        # Regression (review of C21's tool fixes): a branch's `TOOL-XXXX`
        # heading and cite were neither an entry nor a cite, so the other
        # counts passed them. The heading template `NNNN` and a history
        # note's example are no placeholders.
        # <!-- /history-note -->
        note = "<!-- history-note -->\n> `TOOL-XXXX` was a placeholder\n<!-- /history-note -->\n"
        docs = {"DECISIONS.md": "## DEC-NNNN. Title\nsee DEC-XXXX\n",
                "TOOLING.md": note + "## TOOL-XXXX. New\n",
                "DIGEST.md": "- A rule. (TOOL-XXXX, TOOL-0002, DEC-9)\n"}
        self.assertEqual(digest_check.placeholders(docs), [
            "DECISIONS.md:2: DEC-XXXX", "TOOLING.md:4: TOOL-XXXX", "DIGEST.md:1: TOOL-XXXX"])
        self.assertEqual(digest_check.placeholders({"DIGEST.md": f"- ({ALL})\n"}), [])

    def test_old_spellings_and_bare_numbers_are_not_cites(self) -> None:
        digest = f"- ({ALL}) D9, T9, DEC-9, DEC-00099, 185(3), amends 137.\n"
        self.assertEqual(run(digest), {"missing": [], "unknown": [], "empty": []})


if __name__ == "__main__":
    unittest.main()
