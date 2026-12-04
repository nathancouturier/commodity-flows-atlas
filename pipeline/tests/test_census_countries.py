"""Tests of the table of the US Census Bureau's country codes (pipeline/cache/census_country_iso.csv, built by pipeline/trade/census_countries.py from COUNTRY.txt
of a monthly ZIP). The tests read tracked files only: the table, the atlas's country list and the files of the yearly flows.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_census_countries.py"
"""
import csv
import json
import os
import sys
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "pipeline"))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "trade"))

import census_countries as CC  # noqa: E402
import us_lpg  # noqa: E402

# Atlas assumption: a country that carries more than this share of the exports of the United States of a group in the yearly flows must have a Census code in the table.
UNMATCHED_SHARE = 0.005


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def atlas_codes():
    out = set()
    for name in ("index.json", "places.json"):
        out |= {c["c"] for c in load(os.path.join(ROOT, "data", "countries", name))}
    return out


class TheTable(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.table = CC.read()

    def test_every_iso3_is_a_country_or_a_place_of_the_atlas(self):
        known = atlas_codes()
        for r in self.table:
            if r["iso3"]:
                self.assertIn(r["iso3"], known, f"{r['code']} {r['name']}")

    def test_a_code_is_listed_once(self):
        codes = [r["code"] for r in self.table]
        self.assertEqual(len(codes), len(set(codes)))
        self.assertTrue(all(len(c) == 4 and c.isdigit() for c in codes))
        self.assertEqual([r["code"] for r in self.table], sorted(codes))

    def test_a_code_listed_twice_fails_the_build(self):
        with self.assertRaises(ValueError):
            CC.build([("2010", "MEXICO"), ("2010", "CANADA")])

    def test_every_row_is_matched_or_has_its_note(self):
        for r in self.table:
            self.assertTrue(r["iso3"] or r["note"], f"{r['code']} {r['name']}: neither an atlas code nor a note")
            if not r["iso3"]:
                self.assertRegex(r["note"], r"^(aggregate|area|no atlas country)")

    def test_a_name_that_is_neither_matched_nor_listed_fails_the_build(self):
        with self.assertRaises(ValueError):
            CC.build([("9999", "NOWHERE LAND")])

    def test_a_listed_exception_that_names_no_atlas_country_fails_the_build(self):
        saved = dict(CC.EXCEPTIONS)
        try:
            CC.EXCEPTIONS["NOWHERE LAND"] = "ZZZ"
            with self.assertRaises(ValueError):
                CC.build([("9999", "NOWHERE LAND")])
        finally:
            CC.EXCEPTIONS.clear()
            CC.EXCEPTIONS.update(saved)

    def test_the_exceptions_and_the_names_that_name_no_country_are_all_used_by_the_table(self):
        names = {r["name"] for r in self.table}
        for name in list(CC.EXCEPTIONS) + list(CC.NOT_A_COUNTRY):
            self.assertIn(name, names, f"{name} is in a table of the module and not in the file the table was built from")

    def test_the_pairs_that_the_lpg_module_names_map_to_the_country_they_are_named_for(self):
        for iso, code in us_lpg.PAIRS.items():
            self.assertEqual(CC.iso3_of(code, self.table), iso, f"{code}")
            self.assertEqual(CC.codes_of(iso, self.table), [code], iso)

    def test_the_two_countries_the_first_mapping_had_wrong_are_right(self):
        by_iso = {}
        for r in self.table:
            by_iso.setdefault(r["iso3"], []).append(r)
        for iso, name in (("NLD", "NETHERLANDS"), ("ESP", "SPAIN")):
            self.assertEqual([r["name"] for r in by_iso[iso]], [name], iso)

    def test_the_two_spellings_the_files_give_code_6862_are_one_country(self):
        for name in ("NAURU", "NAOERO"):
            self.assertEqual([(r["code"], r["iso3"]) for r in CC.build([("6862", name)])], [("6862", "NRU")], name)
        self.assertEqual(CC.iso3_of("6862", self.table), "NRU")

    def test_two_codes_name_palestine_and_no_other_country_has_two(self):
        by_iso = {}
        for r in self.table:
            if r["iso3"]:
                by_iso.setdefault(r["iso3"], []).append(r["code"])
        self.assertEqual({k: v for k, v in by_iso.items() if len(v) > 1}, {"PSE": by_iso["PSE"]})
        self.assertEqual(len(by_iso["PSE"]), 2)

    @staticmethod
    def unmatched(table):
        """[(group, destination, share)] of the destinations of the exports of the United States that carry at least UNMATCHED_SHARE of a group's exports of
        the United States in the yearly flows and have no Census code in ``table``; and how many destinations were looked at."""
        matched = {r["iso3"] for r in table if r["iso3"]}
        out, seen = [], 0
        pairs_dir = os.path.join(ROOT, "data", "freight", "pairs")
        for name in sorted(os.listdir(pairs_dir)):
            doc = load(os.path.join(pairs_dir, name))
            cols = doc["cols"]
            o, d, kt = cols.index("o"), cols.index("d"), cols.index("kt")
            mine = [(r[d], r[kt]) for r in doc["rows"] if r[o] == "USA"]
            total = sum(k for _, k in mine)
            for dest, k in mine:
                if total and k / total >= UNMATCHED_SHARE:
                    seen += 1
                    if dest not in matched:
                        out.append((name[:-5], dest, k / total))
        return out, seen

    def test_no_country_that_carries_a_share_of_a_groups_exports_is_unmatched(self):
        out, seen = self.unmatched(self.table)
        self.assertEqual(out, [], "a destination that carries a share of a group's exports of the United States has no Census code")
        self.assertGreater(seen, 50, "the check looks at no destination")

    def test_the_check_fails_for_a_table_without_a_large_destination(self):
        out, _ = self.unmatched([r for r in self.table if r["iso3"] != "MEX"])
        self.assertTrue(out, "a table without Mexico passes the check: the check is vacuous")
        self.assertIn("MEX", {d for _, d, _ in out})

    def test_the_csv_has_the_four_columns(self):
        with open(CC.TABLE, encoding="utf-8", newline="") as f:
            self.assertEqual(next(csv.reader(f)), ["code", "name", "iso3", "note"])

    def test_the_table_is_the_one_the_reference_meta_says(self):
        meta = load(os.path.join(ROOT, "pipeline", "cache", "census_reference_meta.json"))
        self.assertEqual(meta["countries"]["codes"], len(self.table))
        self.assertRegex(meta["file"], r"^EXDB\d{4}\.ZIP$")
        self.assertTrue(meta["last_modified"] and meta["read"])


if __name__ == "__main__":
    unittest.main()
