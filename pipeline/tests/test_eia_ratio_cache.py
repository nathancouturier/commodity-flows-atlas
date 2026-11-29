"""The EIA records of the K9 checks (build_freight.eia_ratio) are the same on every machine: the one figure they need from
raw/eia/INTL.txt, EIA's barrels per tonne, is kept in the tracked cache pipeline/cache/eia_barrels_per_tonne.json (written when the raw
file is there, read when it is not), so a builder run on GitHub's yearly job or on a clone gives the records of a machine that has the file.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_eia_ratio_cache.py"
"""
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest import mock

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
for sub in ("freight", "trade", "common", "commodities"):
    p = os.path.join(ROOT, "pipeline", sub)
    if p not in sys.path:
        sys.path.insert(0, p)
sys.path.insert(0, os.path.join(ROOT, "pipeline"))

import build_freight as BF  # noqa: E402

CACHE = os.path.join(ROOT, "pipeline", "cache", "eia_barrels_per_tonne.json")
CHECKS = os.path.join(ROOT, "pipeline", "cache", "trade_checks.json")


def intl(folder, ratio_years=((1980, 366), (1981, 365))):
    """A raw folder with a made-up EIA INTL file: United States crude oil production at 7 barrels per tonne in every year of
    ``ratio_years`` (year, days), in thousand barrels a day (TBPD) and thousand metric tons (MT)."""
    os.makedirs(os.path.join(folder, "eia"))
    lines = [{"series_id": "INTL.57-1-USA-TBPD.A", "data": [[y, 7000] for y, _ in ratio_years]},
             {"series_id": "INTL.57-1-USA-MT.A", "data": [[y, 7000 * d / 7] for y, d in ratio_years]},
             {"series_id": "INTL.57-1-FRA-TBPD.A", "data": [[1980, 1]]}]
    with open(os.path.join(folder, "eia", "INTL.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(json.dumps(x) for x in lines) + "\n")


def crude(cid, mt, mbd):
    return {"id": cid, "name": cid.title(), "estimates": [{"p": "crude-oil", "mt": mt}],
            "shares": [{"k": "crude-oil", "f": {"v": mbd, "u": "mb/d", "y": "2025", "s": "eia-chokepoints"}}]}


class Cache(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.raw = os.path.join(self.tmp.name, "raw")
        self.cache = os.path.join(self.tmp.name, "eia_barrels_per_tonne.json")
        self.chk = [crude("a", [100.0, 110.0], 2.0), crude("b", [10.0, 12.0], 0.3)]

    def records(self):
        # the builder reads the raw folder and the cache from these two places
        with mock.patch.object(BF.K, "RAW", self.raw), mock.patch.object(BF, "EIA_CACHE", self.cache), redirect_stdout(io.StringIO()):
            return BF.eia_ratio(self.chk, 2024)

    def test_the_figure_is_read_from_the_raw_file_and_kept_with_its_name_and_date(self):
        intl(self.raw)
        recs = self.records()
        self.assertEqual(len(recs), 2)
        with open(self.cache, encoding="utf-8") as f:
            doc = json.load(f)
        self.assertEqual(doc["barrels_per_tonne"], 7.0)
        self.assertEqual(doc["file"], "raw/eia/INTL.txt")
        self.assertRegex(doc["file_date"], r"^\d{4}-\d{2}-\d{2}$")
        self.assertEqual(doc["source"], "eia-intl")
        self.assertEqual(doc["years"], [1980, 1981])

    def test_without_the_raw_file_the_records_are_the_same_as_with_it(self):
        intl(self.raw)
        with_raw = self.records()
        os.remove(os.path.join(self.raw, "eia", "INTL.txt"))
        self.assertEqual(self.records(), with_raw)
        self.assertIn("7.00 barrels per tonne", with_raw[0]["text"])

    def test_without_the_raw_file_and_without_the_cache_there_are_no_records(self):
        self.assertEqual(self.records(), [])

    def test_a_run_that_changes_nothing_leaves_the_cache_alone(self):
        intl(self.raw)
        self.records()
        before = os.stat(self.cache).st_mtime_ns
        with open(self.cache, "rb") as f:
            bytes_before = f.read()
        # the same file restored on another day: the cache keeps the date of the reading that gave the figure
        os.utime(os.path.join(self.raw, "eia", "INTL.txt"), (0, 86400 * 365))
        self.records()
        self.assertEqual(os.stat(self.cache).st_mtime_ns, before)
        with open(self.cache, "rb") as f:
            self.assertEqual(f.read(), bytes_before)

    def test_a_new_figure_replaces_the_cache(self):
        intl(self.raw)
        self.records()
        os.remove(os.path.join(self.raw, "eia", "INTL.txt"))
        os.rmdir(os.path.join(self.raw, "eia"))
        intl(self.raw, ((1980, 366), (1981, 365), (1982, 365)))  # a year more in the new file
        self.records()
        with open(self.cache, encoding="utf-8") as f:
            self.assertEqual(json.load(f)["years"], [1980, 1982])

    def test_a_raw_file_that_cannot_be_read_falls_back_to_the_cache(self):
        intl(self.raw)
        with_raw = self.records()
        with open(os.path.join(self.raw, "eia", "INTL.txt"), "w", encoding="utf-8") as f:
            f.write("not the file\n")
        self.assertEqual(self.records(), with_raw)


@unittest.skipUnless(os.path.exists(CHECKS), "trade_checks.json is not in this tree")
class Published(unittest.TestCase):
    def test_the_published_eia_findings_are_those_of_a_machine_without_the_raw_file(self):
        """The K9 `eia` records of trade_checks.json equal what the builder gives from chokepoints.json and the tracked cache alone."""
        with open(os.path.join(ROOT, "data", "freight", "chokepoints.json"), encoding="utf-8") as f:
            chk = json.load(f)
        with open(CHECKS, encoding="utf-8") as f:
            published = [r for r in json.load(f)["findings"] if r.get("check") == "K9" and r.get("kind") == "eia"]
        year = published[0]["year"]
        with mock.patch.object(BF.K, "RAW", os.path.join(tempfile.gettempdir(), "no-raw-folder-here")), redirect_stdout(io.StringIO()):
            got = BF.eia_ratio(chk, year)
        self.assertGreaterEqual(len(published), 5)
        key = lambda r: r["chokepoint"]  # noqa: E731
        self.assertEqual(sorted(got, key=key), sorted(published, key=key))

    def test_the_cache_names_its_file_and_its_date(self):
        self.assertTrue(os.path.exists(CACHE), "the cache of EIA's ratio is tracked in the repository")
        with open(CACHE, encoding="utf-8") as f:
            doc = json.load(f)
        self.assertEqual(doc["file"], "raw/eia/INTL.txt")
        self.assertRegex(doc["file_date"], r"^\d{4}-\d{2}-\d{2}$")
        self.assertGreater(doc["barrels_per_tonne"], 6)
        self.assertLess(doc["barrels_per_tonne"], 9)


if __name__ == "__main__":
    unittest.main()
