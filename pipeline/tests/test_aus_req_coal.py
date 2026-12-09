"""Tests of pipeline/trade/aus_req_coal.py: the Department's table 41 (principal markets for Australia's commodity exports), the blocks "Metallurgical coal"
and "Thermal coal", read into pipeline/cache/aus_req_coal.json.

The workbook is a fixture built here with openpyxl (the layout of sheet 41: the label in column F, the unit in column G, the years from column H); the real
workbook is in raw/ (not tracked) and no test reads it. The tracked cache is read as it is.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_aus_req_coal.py"
Each test names the mutation it catches.
"""
import contextlib
import copy
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

import openpyxl

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "trade"))

import aus_req_coal as A  # noqa: E402
import aus_req_lng as L  # noqa: E402

MET = {"total": 150.0, "markets": [("India", 38.0), ("China", 10.0), ("Japan", 36.0), ("South Korea", 20.0), ("Taiwan", 8.0)]}
THERMAL = {"total": 210.0, "markets": [("Japan", 75.0), ("China", 74.0), ("South Korea", 12.0), ("Taiwan", 18.0), ("India", 4.0)]}
YEARS = [2022, 2023, 2024]


def raw_bytes(path):
    with open(path, "rb") as f:
        return f.read()


class Fixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def make(self, fname="req.xlsx", about=None, header=None, met_label="Metallurgical coal", thermal_label="Thermal coal", met=None, thermal=None, met_unit="Mt",
             source="Source: ABS, International Trade in Goods and Services, Australia, cat. no. 5368.0; International Trade Centre.", drop=()):
        """A workbook with the About sheet and sheet 41. `drop`: the block labels left out."""
        met, thermal = met or MET, thermal or THERMAL
        wb = openpyxl.Workbook()
        ab = wb.active
        ab.title = "About"
        ab.append([about if about is not None else L.ATTRIBUTION])
        ws = wb.create_sheet("41")
        ws.append(["Office of the Chief Economist Logo"])
        ws.append([None, None, None, None, None, "41  Principal markets for Australia's commodity exports, by volume (CY)"])
        ws.append([None, None, None, None, None, None, "Unit", *(header or YEARS)])
        for label, block, unit in ((met_label, met, met_unit), (thermal_label, thermal, "Mt")):
            if label in drop:
                continue
            k = len(YEARS)
            ws.append([None] * 5 + [label, unit, *[block["total"] + 0.5 * i for i in range(k)]])
            for name, v in block["markets"]:
                ws.append([None] * 5 + [name, "Mt", *[(v if isinstance(v, str) else v + 0.1 * i) for i in range(k)]])
            ws.append([])
        ws.append([None] * 5 + [source])
        path = os.path.join(self.tmp, fname)
        wb.save(path)
        return path

    def run_main(self, path, cache):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = A.main(path, cache)
        return rc, out.getvalue()


class Reading(Fixture):
    def test_the_latest_calendar_year_totals_and_five_markets(self):
        d = A.build(self.make())
        self.assertEqual(d["y"], 2024)
        self.assertEqual(d["unit"], "Mt")
        self.assertEqual(d["met"]["total"], 151.0)  # 150 + 0.5 * 2: the third year column
        self.assertEqual(d["met"]["markets"], {"IND": 38.2, "CHN": 10.2, "JPN": 36.2, "KOR": 20.2, "TWN": 8.2})
        self.assertEqual(d["thermal"]["markets"]["JPN"], 75.2)
        self.assertEqual(d["thermal"]["total"], 211.0)
        self.assertTrue(d["table_source"].startswith("Source: ABS"))
        self.assertEqual((d["attribution"], d["edition"], d["url"]), (L.ATTRIBUTION, L.EDITION, L.URL))  # typed once, in aus_req_lng.py
        self.assertEqual(d["licence"], "CC BY 4.0")

    def test_an_earlier_year_is_read_on_request(self):
        d = A.build(self.make(), 2022)
        self.assertEqual((d["y"], d["met"]["total"], d["thermal"]["markets"]["CHN"]), (2022, 150.0, 74.0))

    def test_a_footnote_letter_on_a_market_name_is_dropped(self):
        d = A.build(self.make(met={"total": 150.0, "markets": [("India l", 38.0), ("China", 10.0), ("Japan", 36.0), ("South Korea", 20.0), ("Taiwan", 8.0)]}))
        self.assertIn("IND", d["met"]["markets"])


class Refusals(Fixture):
    def refused(self, pattern, **kw):
        with self.assertRaises(AssertionError) as c:
            A.build(self.make(**kw))
        self.assertRegex(str(c.exception), pattern)

    def test_a_financial_year_header_is_refused(self):
        """Mutation: a header "2023–24" read as a year (or skipped)."""
        self.refused(r"not a calendar year \('2023–24'\)", header=[2022, 2023, "2023–24"])

    def test_the_about_line_changed_is_refused(self):
        """Mutation: the attribution line no longer checked against the About sheet."""
        self.refused("attribution line", about="Department of Industry, Science and Resources. Resources and Energy Quarterly, June 2026.")

    def test_a_footnote_letter_on_a_coal_total_is_refused(self):
        """Mutation: the letter dropped without a word: a letter marks an estimate, and the page would have to say so."""
        self.refused("footnote letter", met_label="Metallurgical coal e")
        self.refused("footnote letter", thermal_label="Thermal coal f")

    def test_a_missing_block_is_refused(self):
        self.refused(r"'Thermal coal' is not in sheet 41 exactly once \(found 0\)", drop=("Thermal coal",))
        self.refused(r"'Metallurgical coal' is not in sheet 41 exactly once", drop=("Metallurgical coal",))

    def test_a_block_that_is_not_five_markets_or_not_in_mt_or_with_an_unknown_market_is_refused(self):
        self.refused("4 markets, not five", met={"total": 150.0, "markets": MET["markets"][:4]})
        self.refused("market the script does not know", thermal={"total": 210.0, "markets": [("Vietnam", 1.0)] + THERMAL["markets"][1:]})
        self.refused("is not in Mt", met_unit="kt")

    def test_a_total_below_the_sum_of_its_markets_is_refused(self):
        self.refused("smaller than the sum", met={"total": 50.0, "markets": MET["markets"]})

    def test_a_figure_that_is_not_a_number_is_refused(self):
        self.refused("is not a number", met={"total": 150.0, "markets": [("India", "na")] + MET["markets"][1:]})

    def test_a_sheet_without_its_source_line_is_refused(self):
        self.refused("no line that starts with 'Source:'", source="Notes: none")

    def test_the_licence_must_open_the_registry_entry(self):
        """Mutation: the licence typed in the script instead of read from the registry entry."""
        with open(A.REGISTRY, encoding="utf-8") as f:
            reg = json.load(f)
        for s in reg:
            if s["id"] == "disr-req":
                s["licence"] = "All rights reserved"
        alt = os.path.join(self.tmp, "sources.json")
        with open(alt, "w", encoding="utf-8") as f:
            json.dump(reg, f)
        old = A.REGISTRY
        A.REGISTRY = alt
        self.addCleanup(setattr, A, "REGISTRY", old)
        with self.assertRaises(AssertionError):
            A.licence()


class Writing(Fixture):
    def test_the_cache_is_written_once_and_not_again(self):
        cache = os.path.join(self.tmp, "cache.json")
        rc, out = self.run_main(self.make(), cache)
        self.assertEqual(rc, 0)
        self.assertIn("written", out)
        first = raw_bytes(cache)
        self.assertEqual(json.loads(first)["y"], 2024)
        self.assertTrue(first.endswith(b"\n"))
        before = os.stat(cache).st_mtime_ns
        rc, out = self.run_main(self.make("again.xlsx"), cache)
        self.assertIn("unchanged", out)
        self.assertEqual((raw_bytes(cache), os.stat(cache).st_mtime_ns), (first, before))

    def test_an_absent_workbook_exits_0_and_leaves_the_cache(self):
        """Mutation: the script stops (or empties the cache) when the workbook is not on the machine: no scheduled job runs it, and a clone has no raw/."""
        cache = os.path.join(self.tmp, "cache.json")
        with open(cache, "w", encoding="utf-8") as f:
            f.write('{"kept": true}\n')
        rc, out = self.run_main(os.path.join(self.tmp, "no-such.xlsx"), cache)
        self.assertEqual(rc, 0)
        self.assertEqual(raw_bytes(cache), b'{"kept": true}\n')
        self.assertIn("is not here", out)
        self.assertNotIn("raw/", out.replace(os.path.relpath(os.path.join(self.tmp, "no-such.xlsx"), ROOT), ""), "the message names the path it was given, nothing under raw/ of its own")

    def test_a_refused_workbook_leaves_the_cache(self):
        cache = os.path.join(self.tmp, "cache.json")
        with open(cache, "w", encoding="utf-8") as f:
            f.write('{"kept": true}\n')
        with self.assertRaises(AssertionError):
            self.run_main(self.make(header=[2022, 2023, "2023–24"]), cache)
        self.assertEqual(raw_bytes(cache), b'{"kept": true}\n')


class TrackedCache(unittest.TestCase):
    """The cache as committed: the shape the blocks of the coal pages read."""

    @classmethod
    def setUpClass(cls):
        with open(A.CACHE_FILE, encoding="utf-8") as f:
            cls.doc = json.load(f)

    def test_shape(self):
        d = self.doc
        self.assertEqual(set(d), {"source", "edition", "url", "attribution", "licence", "unit", "y", "table_source", "met", "thermal"})
        self.assertIsInstance(d["y"], int)
        self.assertEqual(d["unit"], "Mt")
        self.assertEqual((d["attribution"], d["edition"], d["url"], d["licence"]), (L.ATTRIBUTION, L.EDITION, L.URL, "CC BY 4.0"))
        self.assertTrue(d["table_source"].startswith("Source:"))
        for k in ("met", "thermal"):
            m = d[k]["markets"]
            self.assertEqual(set(m), {"CHN", "IND", "JPN", "KOR", "TWN"})
            self.assertGreaterEqual(d[k]["total"] + 1e-6, sum(m.values()))
            self.assertTrue(all(isinstance(v, (int, float)) and v >= 0 for v in m.values()))

    def test_it_is_what_write_produces(self):
        text = json.dumps(self.doc, indent=1, sort_keys=True) + "\n"
        with open(A.CACHE_FILE, encoding="utf-8") as f:
            self.assertEqual(f.read(), text)

    def test_the_registry_licence_and_the_cache_agree(self):
        self.assertEqual(A.licence(), self.doc["licence"])

    def test_no_path_under_raw_is_read_by_the_reader(self):
        """The reader (`load`) names no path under raw/: the cache is the only file it opens."""
        with open(os.path.join(ROOT, "pipeline", "trade", "aus_req_coal.py"), encoding="utf-8") as f:
            src = f.read()
        body = src[src.index("def load()"):src.index("def main(")]
        self.assertNotIn("raw", body)
        self.assertNotIn("RAW", body)


if __name__ == "__main__":
    unittest.main()
