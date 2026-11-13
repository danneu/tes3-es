"""The cell-names gate: clean on a small tree, and red on each planted break of I0 to I6."""
import codecs
import unittest
from typing import Any

from tools.tree import cell_names as cn

Record = dict[str, Any]


def interior(name: str, refs: tuple[str, ...] = (), deleted: bool = False) -> Record:
    rec: Record = {"type": "Cell", "name": name, "data": {"flags": "IS_INTERIOR", "grid": [0, 0]},
                   "references": [{"id": ref, "translation": [n * 100.0, 0.0, 0.0]}
                                  for n, ref in enumerate(refs)]}
    if deleted:
        rec["flags"] = "DELETED"
    return rec


def exterior(x: int, name: str, region: str = "Bitter Coast Region") -> Record:
    return {"type": "Cell", "name": name, "region": region,
            "data": {"flags": "", "grid": [x, 0]}, "references": []}


TRADEHOUSE = "Seyda Neen, Arrille's Tradehouse"
GUILD = "Balmora, Guild"
LAIR = "Vor Lair, Interior"

ENGLISH: list[Record] = [
    interior(TRADEHOUSE, ("chest", "barrel")),
    interior(GUILD, ("table",)),
    interior(LAIR),
    exterior(0, "Seyda Neen"),
    exterior(1, "Seyda Neen"),
    exterior(2, ""),
    {"type": "Npc", "id": "boatman",
     "travel_destinations": [{"cell": TRADEHOUSE}, {"cell": ""}]},
]
# A renamed interior (a clone beside the deleted English), an interior no
# reference pairs and its clone, a named exterior renamed on both its grids.
SPANISH: list[Record] = [
    interior(TRADEHOUSE, deleted=True),
    interior("Seyda Neen, Casa de Arrille", ("chest", "barrel")),
    interior(LAIR, deleted=True),
    interior("Guarida Vor, Interior"),
    exterior(0, "Seyda Neén"),
    exterior(1, "Seyda Neén"),
]
TABLE = ("Seyda Neen\tSeyda Neén\n"
         f"{TRADEHOUSE}\tSeyda Neen, Casa de Arrille\n"
         "# Hand row: no reference pairs the empty English cell.\n"
         f"{LAIR}\tGuarida Vor, Interior\n")


def run(table: str | bytes = TABLE, english: list[Record] = ENGLISH,
        spanish: list[Record] = SPANISH) -> list[cn.Problem]:
    data = table.encode("utf-8") if isinstance(table, str) else table
    return cn.check(data, "cell-names.tsv", english, spanish)[1]


def kinds(problems: list[cn.Problem]) -> list[str]:
    return sorted({p.kind for p in problems})


class CleanTest(unittest.TestCase):
    def test_the_clean_tree_passes_with_its_hand_row(self) -> None:
        rows, problems = cn.check(TABLE.encode("utf-8"), "cell-names.tsv", ENGLISH, SPANISH)
        self.assertEqual(problems, [])
        self.assertEqual([(r.english, r.spanish) for r in rows][-1],
                         (LAIR, "Guarida Vor, Interior"))

    def test_a_finding_reads_as_one_line(self) -> None:
        problem = cn.Problem("order", "cell-names.tsv:3", "x")
        self.assertEqual(problem.line(), "cell-names: order cell-names.tsv:3 -- x")


class FormatTest(unittest.TestCase):
    """I0: each break is a finding at its line, never a crash or a skip."""

    def assert_format(self, table: str | bytes, where: str) -> None:
        found = [p for p in run(table) if p.kind == "format"]
        self.assertEqual([p.where for p in found], [where], found)

    def test_a_row_of_one_field(self) -> None:
        self.assert_format(TABLE + "Seyda Neen, Lighthouse\n", "cell-names.tsv:5")

    def test_a_row_of_three_fields(self) -> None:
        self.assert_format(TABLE + "a\tb\tc\n", "cell-names.tsv:5")

    def test_an_empty_key(self) -> None:
        self.assert_format(TABLE + "\tFaro\n", "cell-names.tsv:5")

    def test_an_empty_line(self) -> None:
        self.assert_format(TABLE.replace("# Hand", "\n# Hand"), "cell-names.tsv:3")

    def test_a_byte_order_mark(self) -> None:
        self.assert_format(codecs.BOM_UTF8 + TABLE.encode("utf-8"), "cell-names.tsv:1")

    def test_a_crlf_line_end(self) -> None:
        self.assert_format(TABLE.replace("Seyda Neén\n", "Seyda Neén\r\n", 1),
                           "cell-names.tsv:1")

    def test_bytes_that_are_not_utf8(self) -> None:
        self.assert_format(TABLE.encode("cp1252"), "cell-names.tsv")


class LastingTest(unittest.TestCase):
    """I1 to I5."""

    def test_a_key_in_the_wrong_case(self) -> None:
        found = [p for p in run(TABLE.replace("Seyda Neen\t", "Seyda neen\t"))
                 if p.kind == "key"]
        self.assertEqual(len(found), 1)
        self.assertIn("'Seyda Neen'", found[0].detail)

    def test_a_key_no_master_names(self) -> None:
        self.assertIn("key", kinds(run(TABLE + "Zz\tZeta\n")))

    def test_a_travel_destination_spelled_another_way(self) -> None:
        english = ENGLISH + [{"type": "Npc", "id": "other",
                              "travel_destinations": [{"cell": TRADEHOUSE.lower()}]}]
        self.assertEqual(kinds(run(english=english)), ["spelling"])

    def test_a_cell_spelled_another_way(self) -> None:
        english = ENGLISH + [exterior(5, "seyda neen")]
        self.assertIn("spelling", kinds(run(english=english)))

    def test_a_repeated_key(self) -> None:
        self.assertIn("repeat", kinds(run(TABLE + f"{LAIR}\tGuarida Vor, Interior\n")))

    def test_a_value_equal_to_its_key(self) -> None:
        found = run(TABLE.replace("\tSeyda Neén", "\tSeyda Neen"))
        self.assertIn("value", kinds(found))

    def test_a_value_with_a_space_at_an_end(self) -> None:
        self.assertIn("value", kinds(run(TABLE.replace("\tSeyda Neén", "\tSeyda Neén "))))

    def test_a_value_windows_1252_cannot_encode(self) -> None:
        self.assertIn("value", kinds(run(TABLE.replace("\tSeyda Neén", "\tSeyda Neēn"))))

    def test_rows_out_of_order(self) -> None:
        first, second, *rest = TABLE.splitlines(keepends=True)
        self.assertEqual(kinds(run("".join([second, first, *rest]))), ["order"])

    def test_two_cells_that_would_show_one_name(self) -> None:
        table = TABLE.replace("\tSeyda Neen, Casa de Arrille", "\tSEYDA NEÉN")
        self.assertIn("shown", kinds(run(table)))


class DriftTest(unittest.TestCase):
    """I6 and I7: the table against what the records derive."""

    def test_a_drifted_value_names_the_key_and_both_values(self) -> None:
        found = run(TABLE.replace("Casa de Arrille", "Casa Arrille"))
        # The clone the row no longer names is unclaimed too.
        self.assertEqual(kinds(found), ["drift", "unclaimed"])
        self.assertEqual(found[0].line(),
                         "cell-names: drift cell-names.tsv:2 -- "
                         f"{TRADEHOUSE!r}: the table says 'Seyda Neen, Casa Arrille', "
                         "the records 'Seyda Neen, Casa de Arrille'; "
                         "copy 'Seyda Neen, Casa de Arrille'")

    def test_a_missing_row(self) -> None:
        found = run(TABLE.replace("Seyda Neen\tSeyda Neén\n", ""))
        self.assertEqual(kinds(found), ["missing"])
        self.assertEqual(found[0].where, "'Seyda Neen'")

    def test_an_extra_row(self) -> None:
        found = run(GUILD + "\tBalmora, Gremio\n" + TABLE)
        self.assertEqual(kinds(found), ["extra"])

    def test_an_emptied_exterior_name(self) -> None:
        found = run(spanish=SPANISH + [exterior(1, "")])
        self.assertEqual(kinds(found), ["emptied"])
        self.assertEqual(found[0].where, "grid 1,0")

    def test_a_key_with_two_values_one_the_unchanged_name(self) -> None:
        self.assertIn("two-values", kinds(run(spanish=SPANISH + [exterior(1, "Seyda Neen")])))

    def test_a_renamed_interior_no_row_names(self) -> None:
        found = run(TABLE.replace(f"{LAIR}\tGuarida Vor, Interior\n", ""))
        self.assertEqual(kinds(found), ["unclaimed"])

    def test_a_rename_of_capitals_only_is_a_row(self) -> None:
        spanish = SPANISH + [interior("Balmora, guild", ("table",))]
        self.assertEqual(kinds(run(spanish=spanish)), ["missing"])
        self.assertEqual(run(GUILD + "\tBalmora, guild\n" + TABLE, spanish=spanish), [])


class HandRowTest(unittest.TestCase):
    """PO3: a row the records do not derive passes only as D5's hand row."""

    def test_a_hand_row_whose_key_the_records_pair(self) -> None:
        table = TABLE.replace(f"{LAIR}\t", f"{GUILD}\t")
        self.assertIn("extra", kinds(run(table)))
        table = TABLE.replace(f"{TRADEHOUSE}\tSeyda Neen, Casa de Arrille",
                              f"{TRADEHOUSE}\tGuarida Vor, Interior")
        self.assertIn("drift", kinds(run(table)))

    def test_a_hand_row_whose_value_another_row_names(self) -> None:
        found = run(TABLE.replace("\tGuarida Vor, Interior", "\tSeyda Neen, Casa de Arrille"))
        self.assertIn("extra", kinds(found))

    def test_a_hand_row_whose_value_names_no_live_interior(self) -> None:
        found = run(TABLE.replace("\tGuarida Vor, Interior", "\tGuarida Vor, Interor"))
        self.assertIn("extra", kinds(found))


if __name__ == "__main__":
    unittest.main()
