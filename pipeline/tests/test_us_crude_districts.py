"""The reader of the Census Bureau's export file that sums the quantity of United States crude oil exports by customs district
(pipeline/trade/us_crude_districts.py) and its tracked cache (pipeline/cache/us_crude_districts.json).

The reader is proved on synthetic rows of the file's layout (fixtures/exdb_crude_excerpt.txt: made-up codes and quantities, none of them a row of the
Bureau's file) with the layout lines of fixtures/exdb_crude_layout.str; the expected sums are computed here from the fixture by a reading of its own
(whitespace-separated fields), never typed. The cache is checked against itself and, where the raw file is on the machine, against a new reading.

Mutations each of these tests catches: summing the monthly field (QTY1_MO) in place of the year-to-date field; adding the records of a month other than
December; reading codes that do not start with 2709; a `usd` or vessel weight key in the cache; a layout without QTY1_YR accepted.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_us_crude_districts.py"
"""
import json
import os
import sys
import unittest
from collections import defaultdict

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "trade"))
import us_crude_districts as U  # noqa: E402

FIXTURES = os.path.join(ROOT, "pipeline", "tests", "fixtures")
EXCERPT = os.path.join(FIXTURES, "exdb_crude_excerpt.txt")
LAYOUT = os.path.join(FIXTURES, "exdb_crude_layout.str")
# the lines of DISTRICT.txt in its own layout (code, a seven-letter abbreviation, the name), for the synthetic districts (the district 99 has no line)
DISTRICTS = ["53HOU/GALHOUSTON-GALVESTON, TX                             ",
             "21PORT ARPORT ARTHUR, TX                                   ",
             "20NEW ORLNEW ORLEANS, LA                                   ",
             "38DETROITDETROIT, MI                                       "]
CONCORD_BBL = [f"{code}" + " " * 200 + "BBL" + " " * 9 for code in ("2709001000", "2709002010", "2709002090")]


def lines(path):
    with open(path, encoding="ascii") as f:
        return f.read().splitlines()


def expected_sums():
    """What the fixture should give: December records of the codes that start with 2709, QTY1_YR (the twelfth numeric field) by district, from a second reading
    of the lines, by whitespace-separated fields."""
    by = defaultdict(int)
    for line in lines(EXCERPT):
        code, dist, month = line[1:11], line[15:17], line[21:23]
        if not code.startswith("2709") or month != "12":
            continue
        by[dist] += int(line[23:].split()[11])
    return dict(by)


def monthly_sums():
    by = defaultdict(int)
    for line in lines(EXCERPT):
        if line[1:5] == "2709":
            by[line[15:17]] += int(line[23:].split()[1])
    return dict(by)


class Reader(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.layout = U.read_layout(lines(LAYOUT))
        cls.by, cls.years = U.sum_by_district(lines(EXCERPT), cls.layout)

    def test_the_fixture_has_what_the_tests_need(self):
        by = expected_sums()
        self.assertTrue(any(v > 0 for v in by.values()))
        self.assertNotEqual(by, monthly_sums(), "the monthly and the year-to-date fields of the fixture must differ for a reading of the wrong one to show")
        rows = lines(EXCERPT)
        self.assertTrue(any(r[21:23] != "12" and r[1:5] == "2709" for r in rows), "a record of a month before December")
        self.assertTrue(any(r[1:5] != "2709" for r in rows), "a record of another code")
        self.assertTrue({r[0] for r in rows} >= {"1", "2"}, "domestic and foreign records")
        first = [d for d in expected_sums() if expected_sums()[d] > 0]  # order of first appearance of the districts with a positive sum
        self.assertNotEqual([expected_sums()[d] for d in first], sorted((expected_sums()[d] for d in first), reverse=True),
                            "a smaller district must come before a larger one in the fixture for a missing sort to show")

    def test_sums_the_year_to_date_quantity_of_the_december_records_of_codes_2709(self):
        self.assertEqual(self.by, expected_sums())

    def test_never_the_monthly_field(self):
        self.assertNotEqual(self.by, monthly_sums())

    def test_a_month_before_december_adds_nothing(self):
        before = [r for r in lines(EXCERPT) if r[21:23] != "12" and r[1:5] == "2709"]
        self.assertTrue(before)
        without = [r for r in lines(EXCERPT) if r not in before]
        self.assertEqual(U.sum_by_district(without, self.layout)[0], self.by)

    def test_another_code_adds_nothing(self):
        other = [r for r in lines(EXCERPT) if r[1:5] != "2709"]
        self.assertTrue(other)
        self.assertEqual(U.sum_by_district([r for r in lines(EXCERPT) if r not in other], self.layout)[0], self.by)

    def test_the_year_is_read_from_the_records(self):
        self.assertEqual(self.years, {r[17:21] for r in lines(EXCERPT) if r[1:5] == "2709" and r[21:23] == "12"})

    def test_the_layout_is_the_positions_of_its_lines(self):
        # the head fields are the six of the layout, the first numeric field starts where they end
        self.assertEqual(self.layout["DF"], (0, 1))
        self.assertEqual(self.layout["COMMODITY"], (1, 11))
        self.assertEqual(self.layout["DISTRICT"][1] - self.layout["DISTRICT"][0], 2)
        a, b = self.layout["QTY1_YR"]
        self.assertEqual((a, b), (23 + 11 * 15, 23 + 12 * 15))

    def test_a_layout_without_the_year_to_date_quantity_is_refused(self):
        cut = [x for x in lines(LAYOUT) if not x.startswith("QTY1_YR")]
        self.assertEqual(len(cut), len(lines(LAYOUT)) - 1)
        with self.assertRaises(ValueError) as cm:
            U.read_layout(cut)
        self.assertIn("QTY1_YR", str(cm.exception))

    def test_a_layout_line_that_is_not_understood_is_refused(self):
        with self.assertRaises(ValueError):
            U.read_layout(lines(LAYOUT) + ["QTY1_YR is the quantity"])

    def test_two_years_of_december_records_are_refused(self):
        two = lines(EXCERPT) + [lines(EXCERPT)[0][:17] + "2023" + lines(EXCERPT)[0][21:]]
        by, years = U.sum_by_district(two, self.layout)
        self.assertEqual(len(years), 2)
        with self.assertRaises(ValueError):
            U.build_doc(by, years, {}, "x.zip")

    def test_the_unit_of_the_codes_must_be_the_barrel(self):
        self.assertEqual(U.check_unit(CONCORD_BBL), "BBL")
        kg = [CONCORD_BBL[0].replace("BBL", "KG "), CONCORD_BBL[1]]
        with self.assertRaises(ValueError):
            U.check_unit(kg)
        with self.assertRaises(ValueError):
            U.check_unit(["2710121500" + " " * 200 + "BBL"])  # no code that starts with 2709: no unit to confirm

    def test_the_names_come_from_the_district_file(self):
        names = U.district_names(DISTRICTS)
        self.assertEqual(names["53"], "HOUSTON-GALVESTON, TX")
        self.assertEqual(names["38"], "DETROIT, MI")


class Document(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        layout = U.read_layout(lines(LAYOUT))
        by, years = U.sum_by_district(lines(EXCERPT), layout)
        cls.doc = U.build_doc(by, years, U.district_names(DISTRICTS), "EXDBTEST.ZIP")
        cls.by = by

    def test_rows_are_the_districts_with_a_positive_quantity_largest_first(self):
        rows = self.doc["rows"]
        self.assertEqual({r["d"] for r in rows}, {d for d, v in expected_sums().items() if v > 0})
        self.assertNotIn("20", {r["d"] for r in rows}, "a district with a zero quantity has no row")
        self.assertEqual([r["v"] for r in rows], sorted((r["v"] for r in rows), reverse=True))
        self.assertEqual(self.doc["total"], sum(r["v"] for r in rows))
        self.assertEqual(self.doc["total"], sum(v for v in expected_sums().values() if v > 0))

    def test_the_order_is_the_quantity_largest_first_and_the_code_between_equal_quantities(self):
        doc = U.build_doc({"a": 1, "b": 3, "c": 2, "e": 2, "z": 0}, {"2024"}, {}, "x.zip")
        self.assertEqual([r["d"] for r in doc["rows"]], ["b", "c", "e", "a"])
        doc = U.build_doc({"b": 5, "a": 5}, {"2024"}, {}, "x.zip")
        self.assertEqual([r["d"] for r in doc["rows"]], ["a", "b"])

    def test_the_shape(self):
        self.assertEqual(set(self.doc), {"s", "hs", "src", "y", "u", "read", "total", "rows"})
        self.assertEqual((self.doc["s"], self.doc["hs"], self.doc["u"], self.doc["src"]), ("census-exports", "2709", "barrels", "EXDBTEST.ZIP"))
        self.assertEqual(self.doc["y"], int(next(iter({r[17:21] for r in lines(EXCERPT)}))))
        for r in self.doc["rows"]:
            self.assertEqual(set(r), {"d", "name", "v"})

    def test_a_district_without_a_name_keeps_its_code(self):
        row = next(r for r in self.doc["rows"] if r["d"] == "99")
        self.assertEqual(row["name"], "99")

    def test_the_names_are_the_files_in_sentence_case(self):
        self.assertEqual(U.sentence_case("HOUSTON-GALVESTON, TX"), "Houston-Galveston, TX")
        self.assertEqual(U.sentence_case("NEW ORLEANS, LA"), "New Orleans, LA")
        self.assertEqual(U.sentence_case("ST. ALBANS, VT"), "St. Albans, VT")
        self.assertEqual(U.sentence_case("PEMBINA, ND"), "Pembina, ND")


class Cache(unittest.TestCase):
    """The tracked cache, whatever the state the jobs left it in."""

    @classmethod
    def setUpClass(cls):
        with open(U.CACHE_FILE, encoding="utf-8") as f:
            cls.doc = json.load(f)

    def keys(self, v, path=""):
        if isinstance(v, dict):
            for k, x in v.items():
                yield path + k
                yield from self.keys(x, path + k + ".")
        elif isinstance(v, list):
            for x in v:
                yield from self.keys(x, path)

    def test_no_value_in_dollars_and_no_vessel_weight(self):
        for k in self.keys(self.doc):
            last = k.split(".")[-1].lower()
            self.assertNotIn("usd", last, k)
            self.assertNotIn("ves", last, k)
            self.assertNotIn("val", last, k)
            self.assertNotIn("wgt", last, k)
            self.assertNotIn("weight", last, k)
        self.assertEqual(set(self.doc), {"s", "hs", "src", "y", "u", "read", "total", "rows"})
        for r in self.doc["rows"]:
            self.assertEqual(set(r), {"d", "name", "v"})

    def test_the_reader_uses_the_quantity_fields_only(self):
        self.assertEqual(set(U.NEEDED), {"COMMODITY", "DISTRICT", "YEAR", "MONTH", "QTY1_YR"})

    def test_the_cache_is_consistent(self):
        d = self.doc
        self.assertEqual((d["s"], d["hs"], d["u"]), ("census-exports", "2709", "barrels"))
        self.assertIsInstance(d["y"], int)
        rows = d["rows"]
        self.assertTrue(rows)
        self.assertTrue(all(isinstance(r["v"], int) and r["v"] > 0 for r in rows))
        self.assertEqual([r["v"] for r in rows], sorted((r["v"] for r in rows), reverse=True))
        self.assertEqual(len({r["d"] for r in rows}), len(rows))
        self.assertEqual(d["total"], sum(r["v"] for r in rows))

    def test_the_source_is_a_registry_id(self):
        with open(os.path.join(ROOT, "data", "sources.json"), encoding="utf-8") as f:
            self.assertIn(self.doc["s"], {s["id"] for s in json.load(f)})

    def test_load_gives_the_cache_and_none_for_a_missing_or_unreadable_file(self):
        self.assertEqual(U.load(), self.doc)
        self.assertIsNone(U.load(os.path.join(FIXTURES, "no_such_cache.json")))
        self.assertIsNone(U.load(LAYOUT))  # a file that is not JSON

    @unittest.skipUnless(os.path.exists(U.DETAIL) and os.path.exists(U.ARCHIVE) and os.path.exists(U.LAYOUT), "raw/census/exdb2412 absent")
    def test_a_new_reading_of_the_file_gives_the_cache(self):
        self.assertEqual(U.build(write=False), self.doc)


if __name__ == "__main__":
    unittest.main()
