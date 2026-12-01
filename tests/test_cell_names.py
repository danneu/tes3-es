"""The cell-names gate: clean on a small tree, and red on each planted break of I0 to I5."""
import codecs
import unittest
from typing import Any

from tools.tree import cell_names as cn

Record = dict[str, Any]


def interior(name: str) -> Record:
    return {"type": "Cell", "name": name, "data": {"flags": "IS_INTERIOR", "grid": [0, 0]},
            "references": []}


def exterior(x: int, name: str, region: str = "bitter coast region") -> Record:
    return {"type": "Cell", "name": name, "region": region,
            "data": {"flags": "", "grid": [x, 0]}, "references": []}


TRADEHOUSE = "Seyda Neen, Arrille's Tradehouse"
LAIR = "Vor Lair, Interior"


def region(rid: str, name: str, deleted: bool = False) -> Record:
    rec: Record = {"type": "Region", "id": rid, "name": name}
    if deleted:
        rec["flags"] = "DELETED"
    return rec


def default_name(value: str) -> Record:
    return {"type": "GameSetting", "id": "sDefaultCellname",
            "value": {"type": "String", "data": value}}


ENGLISH: list[Record] = [
    interior(TRADEHOUSE),
    interior(LAIR),
    exterior(0, "Seyda Neen"),
    exterior(1, "Seyda Neen"),
    exterior(2, ""),
    region("bitter coast region", "Bitter Coast Region"),
    default_name("Wilderness"),
    {"type": "Npc", "id": "boatman",
     "travel_destinations": [{"cell": TRADEHOUSE}, {"cell": ""}]},
]
TABLE = ("Bitter Coast Region\tRegión de la Costa Amarga\n"
         "Seyda Neen\tSeyda Neén\n"
         f"{TRADEHOUSE}\tSeyda Neen, Casa de Arrille\n"
         "# A comment line.\n"
         f"{LAIR}\tGuarida Vor, Interior\n"
         "Wilderness\tTierra salvaje\n")


def run(table: str | bytes = TABLE, english: list[Record] = ENGLISH) -> list[cn.Problem]:
    data = table.encode("utf-8") if isinstance(table, str) else table
    return cn.check(data, "cell-names.tsv", english)[1]


def kinds(problems: list[cn.Problem]) -> list[str]:
    return sorted({p.kind for p in problems})


class CleanTest(unittest.TestCase):
    def test_the_clean_tree_passes(self) -> None:
        rows, problems = cn.check(TABLE.encode("utf-8"), "cell-names.tsv", ENGLISH)
        self.assertEqual(problems, [])
        self.assertEqual([(r.english, r.spanish) for r in rows][-1],
                         ("Wilderness", "Tierra salvaje"))

    def test_a_finding_reads_as_one_line(self) -> None:
        problem = cn.Problem("order", "cell-names.tsv:3", "x")
        self.assertEqual(problem.line(), "cell-names: order cell-names.tsv:3 -- x")


class FormatTest(unittest.TestCase):
    """I0: each break is a finding at its line, never a crash or a skip."""

    def assert_format(self, table: str | bytes, where: str) -> None:
        found = [p for p in run(table) if p.kind == "format"]
        self.assertEqual([p.where for p in found], [where], found)

    def test_a_row_of_one_field(self) -> None:
        self.assert_format(TABLE + "Seyda Neen, Lighthouse\n", "cell-names.tsv:7")

    def test_a_row_of_three_fields(self) -> None:
        self.assert_format(TABLE + "a\tb\tc\n", "cell-names.tsv:7")

    def test_an_empty_key(self) -> None:
        self.assert_format(TABLE + "\tFaro\n", "cell-names.tsv:7")

    def test_an_empty_line(self) -> None:
        self.assert_format(TABLE.replace("# A comment", "\n# A comment"), "cell-names.tsv:4")

    def test_a_byte_order_mark(self) -> None:
        self.assert_format(codecs.BOM_UTF8 + TABLE.encode("utf-8"), "cell-names.tsv:1")

    def test_a_crlf_line_end(self) -> None:
        self.assert_format(TABLE.replace("Seyda Neén\n", "Seyda Neén\r\n", 1),
                           "cell-names.tsv:2")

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
        self.assertIn("repeat", kinds(run(TABLE.replace(
            "Wilderness", f"{LAIR}\tGuarida Vor, Interior\nWilderness"))))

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


class UnnamedExteriorTest(unittest.TestCase):
    """plan/261112-2155/D5: a key may be a Region name of the last master
    that defines it, or the last master's sDefaultCellname, and their shown
    names collide with the cells' like any other."""

    def test_a_region_and_the_default_name_are_keys(self) -> None:
        self.assertEqual(run(), [])

    def test_a_region_no_master_defines_is_refused(self) -> None:
        table = TABLE.replace("Seyda Neen\t", "Firemoth Region\tRegión de Firemoth\nSeyda Neen\t", 1)
        found = run(table)
        self.assertEqual(kinds(found), ["key"])
        self.assertIn("region or default name", found[0].detail)

    def test_a_region_a_later_master_renames_keys_on_the_later_name(self) -> None:
        english = ENGLISH + [region("bitter coast region", "Bitter Coast")]
        self.assertEqual(kinds(run(english=english)), ["key"])

    def test_a_deleted_region_is_no_key(self) -> None:
        english = ENGLISH + [region("bitter coast region", "Bitter Coast Region", deleted=True)]
        self.assertEqual(kinds(run(english=english)), ["key"])

    def test_the_default_name_a_later_master_sets(self) -> None:
        english = ENGLISH + [default_name("Wild")]
        self.assertEqual(kinds(run(english=english)), ["key"])

    def test_a_region_shown_as_a_cell_is(self) -> None:
        table = TABLE.replace("\tRegión de la Costa Amarga", "\tSeyda Neén")
        self.assertIn("shown", kinds(run(table)))


MOD: list[Record] = [
    interior("Firemoth, Keep"),
    interior("Firemoth, Mine"),
    interior(TRADEHOUSE),
    exterior(9, "Firemoth"),
    region("firemoth region", "Firemoth Region"),
]
MOD_TABLE = ("Firemoth Region\tRegión de Firemoth\n"
             "Firemoth, Keep\tFiremoth, Torreón\n")
SHOWN = ["Región de la Costa Amarga", "Seyda Neén", "Seyda Neen, Casa de Arrille",
         "Guarida Vor, Interior"]


def run_mod(table: str = MOD_TABLE, held: dict[str, str] | None = None) -> list[cn.Problem]:
    rows, problems = cn.parse(table.encode("utf-8"), "cell-names.tsv")
    return problems + cn.mod_lasting(rows, cn.Keys.of(ENGLISH, MOD), held or {}, SHOWN)


class ModLayerTest(unittest.TestCase):
    """plan/261113-0007/PO3: a mod layer's row keys a cell or region its mod
    adds and no master spells, and shows a name nothing else shows."""

    def test_the_mods_own_interior_and_region_pass(self) -> None:
        self.assertEqual(run_mod(), [])

    def test_a_master_key_is_refused(self) -> None:
        found = run_mod(MOD_TABLE + f"{TRADEHOUSE.lower()}\tCasa\n")
        self.assertIn("key", kinds(found))
        self.assertIn("core's .cel loads first", found[0].detail)

    def test_a_key_another_layer_holds_is_refused(self) -> None:
        found = run_mod(held={"firemoth, keep": "other"})
        self.assertEqual(kinds(found), ["key"])
        self.assertIn("layer other", found[0].detail)

    def test_a_name_the_mod_does_not_give_is_refused(self) -> None:
        self.assertEqual(kinds(run_mod(MOD_TABLE + "Firemoth, keep2\tX\n")), ["key"])

    def test_a_value_shown_elsewhere_is_refused(self) -> None:
        for value in ("seyda neén", "Firemoth, Mine", "Firemoth Region", "Región de Firemoth"):
            with self.subTest(value=value):
                table = MOD_TABLE.replace("\tFiremoth, Torreón", f"\t{value}")
                self.assertEqual(kinds(run_mod(table)), ["shown"])

    def test_an_unsorted_row_is_refused(self) -> None:
        first, second = MOD_TABLE.splitlines(keepends=True)
        self.assertEqual(kinds(run_mod(second + first)), ["order"])


if __name__ == "__main__":
    unittest.main()
