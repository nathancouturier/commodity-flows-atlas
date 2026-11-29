"""The yearly IMF PortWatch volumes: one reading, the sums of PortWatch's daily values by vessel type, written into the weekly files
(block `annual`, key `vol`) by build_portwatch.py each time the weekly job has read the daily table, and read from there by
build_freight.py (pw_volumes) and by the passage page, on every machine.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_portwatch_volumes.py"
The made-up tables are built in a temporary folder with hand-computed sums; the test of the tracked files asserts only what holds for
every state the weekly job can leave (no figure of today's data).
"""
import ast
import glob
import inspect
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import date, timedelta
from unittest import mock

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
for sub in ("freight", "common"):
    p = os.path.join(ROOT, "pipeline", sub)
    if p not in sys.path:
        sys.path.insert(0, p)

import build_freight as BF  # noqa: E402
import build_portwatch as BW  # noqa: E402

SERIES = os.path.join(ROOT, "data", "freight", "portwatch")
TYPES = ("tanker", "dry", "container", "other", "total")
PID = "chokepoint9"


def daily_table(first, last, skip=()):
    """A made-up daily table of one counter from ``first`` to ``last`` (ISO dates), one row a day, in tonnes:
    tanker 1,000,000 a day; dry bulk 3,000,000 on the 1st of a month; container 1,000 times the day of the month; general cargo
    100,000 a day; ro-ro 50,000 on the 1st of a month; the total is the sum of the five, as PortWatch's is."""
    rows, d = [], date.fromisoformat(first)
    while d <= date.fromisoformat(last):
        if d.isoformat() not in skip:
            tanker, dry, container, general, roro = 1_000_000, 3_000_000 if d.day == 1 else 0, 1_000 * d.day, 100_000, 50_000 if d.day == 1 else 0
            rows.append({"date": d.isoformat(), "portid": PID, "portname": "Made-up Strait", "n_tanker": 1, "n_dry_bulk": 1, "n_container": 1,
                         "n_general_cargo": 1, "n_roro": 1, "n_total": 5, "capacity_tanker": tanker, "capacity_dry_bulk": dry,
                         "capacity_container": container, "capacity_general_cargo": general, "capacity_roro": roro,
                         "capacity": tanker + dry + container + general + roro})
        d += timedelta(days=1)
    return rows


def build(rows, out):
    with redirect_stdout(io.StringIO()):
        BW.build(rows, [{"id": "x", "portwatch": PID}], out)
    with open(os.path.join(out, "x.json"), encoding="utf-8") as f:
        return json.load(f)


class Builder(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def test_a_year_is_the_sum_of_its_daily_values_by_vessel_type(self):
        # 2019 and 2020 are full; 2021 stops on 15 March
        a = build(daily_table("2019-01-01", "2021-03-15"), self.tmp.name)["annual"]
        self.assertEqual(a["years"], [2019, 2020])
        v = a["vol"]
        # by hand, in Mt: tanker 365 and 366 days at 1; dry bulk 12 first days at 3; container 1,000 t times the day of the month (the
        # months of 31 days add 496, of 30 days 465, February 406 or, in 2020, 435: 5,738 and 5,767 thousand tonnes); other: 100,000 t
        # of general cargo a day and 50,000 t of ro-ro on 12 days (37.1 and 37.2); the total is the five types
        self.assertEqual(sorted(v), sorted(TYPES))
        self.assertEqual(v["tanker"], [365.0, 366.0])
        self.assertEqual(v["dry"], [36.0, 36.0])
        self.assertEqual(v["container"], [5.738, 5.767])
        self.assertEqual(v["other"], [37.1, 37.2])
        self.assertEqual(v["total"], [443.838, 444.967])
        # mt stays: the total to 0.1; transits are the daily counts
        self.assertEqual(a["mt"], [443.8, 445.0])
        self.assertEqual(a["transits"], [5 * 365, 5 * 366])

    def test_a_year_is_full_by_the_rule_of_the_builder(self):
        # the rule that annual.years has always had: at least 365 days of data in the calendar year (a leap year may miss one)
        rows = daily_table("2019-01-01", "2021-12-31", skip=("2019-05-05", "2019-05-06", "2020-03-01"))
        a = build(rows, self.tmp.name)["annual"]
        self.assertEqual(a["years"], [2020, 2021])  # 2019 has 363 days; 2020 has 365 of its 366
        for k in TYPES:
            self.assertEqual(len(a["vol"][k]), 2, k)
        short = build(daily_table("2019-03-04", "2020-12-29"), self.tmp.name)["annual"]  # 2019 starts in March, 2020 has 364 days
        self.assertEqual(short["years"], [])
        self.assertEqual(short["vol"], {k: [] for k in TYPES})

    def test_the_total_is_the_total_of_the_daily_table_not_the_sum_of_the_types(self):
        # PortWatch's own total may differ from its five types by a few tonnes: the block keeps the total of the table, as mt always did
        rows = daily_table("2019-01-01", "2019-12-31")
        rows[10]["capacity"] += 700_000
        v = build(rows, self.tmp.name)["annual"]["vol"]
        self.assertEqual(v["total"], [443.838 + 0.7])
        self.assertEqual(v["tanker"], [365.0])

    def test_the_sums_do_not_come_from_the_weekly_means(self):
        """The weekly means are rounded and a week straddles 1 January: the yearly volume must not be built from them."""
        doc = build(daily_table("2018-12-31", "2020-12-31"), self.tmp.name)
        self.assertEqual(doc["annual"]["years"], [2019, 2020])
        self.assertEqual(doc["annual"]["vol"]["total"][0], 443.838)
        weekly = sum(7 * x for x in doc["vol"]["total"][:52])  # 52 weekly means, each day at its week's mean
        self.assertNotAlmostEqual(weekly, doc["annual"]["vol"]["total"][0], places=2)


class PwVolumes(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.chk = [{"id": "x", "portwatch": PID}]

    def test_it_returns_exactly_the_values_of_the_block(self):
        doc = build(daily_table("2019-01-01", "2021-03-15"), self.tmp.name)
        v = BF.pw_volumes(self.chk, self.tmp.name)["x"]
        self.assertEqual(sorted(v), [2019, 2020])
        vol = doc["annual"]["vol"]
        for i, y in enumerate(doc["annual"]["years"]):
            self.assertEqual(v[y]["dry"], vol["dry"][i])
            self.assertEqual(v[y]["tanker"], vol["tanker"][i])
            self.assertEqual(v[y]["cargo"], vol["container"][i] + vol["other"][i])  # container, general-cargo and ro-ro ships
            self.assertEqual(v[y]["all"], vol["total"][i])

    def test_a_daily_table_or_the_weekly_means_change_nothing(self):
        """The yearly volumes come from the block only: the daily rows, which disagree with it on purpose, are not an input, and
        neither are the weekly means beside it."""
        self.assertEqual(list(inspect.signature(BF.pw_volumes).parameters), ["chk", "series_dir"])
        build(daily_table("2019-01-01", "2021-03-15"), self.tmp.name)
        before = BF.pw_volumes(self.chk, self.tmp.name)
        path = os.path.join(self.tmp.name, "x.json")
        with open(path, encoding="utf-8") as f:
            doc = json.load(f)
        for k in TYPES:
            doc["vol"][k] = [9e9] * len(doc["vol"][k])
        with open(path, "w", encoding="utf-8") as f:
            json.dump(doc, f)
        made_up = [{"date": "2019-01-01", "portid": PID, "capacity": 9e12, "capacity_tanker": 9e12}] * 400
        with mock.patch.object(BW, "read_rows", return_value=made_up), mock.patch.object(BW, "read_cache", return_value=made_up), \
                mock.patch.object(BW, "read_pages", return_value=made_up):
            self.assertEqual(BF.pw_volumes(self.chk, self.tmp.name), before)

    def test_a_record_without_a_counter_or_without_a_file_has_no_volume(self):
        build(daily_table("2019-01-01", "2020-12-31"), self.tmp.name)
        chk = self.chk + [{"id": "y", "portwatch": "chokepoint8"}, {"id": "z"}]
        self.assertEqual(sorted(BF.pw_volumes(chk, self.tmp.name)), ["x"])

    def test_a_file_without_the_block_stops_the_builder_and_names_the_file(self):
        build(daily_table("2019-01-01", "2020-12-31"), self.tmp.name)
        path = os.path.join(self.tmp.name, "x.json")
        with open(path, encoding="utf-8") as f:
            good = json.load(f)

        def broken(change):
            doc = json.loads(json.dumps(good))
            change(doc)
            with open(path, "w", encoding="utf-8") as f:
                json.dump(doc, f)
            with self.assertRaises(SystemExit) as cm:
                BF.pw_volumes(self.chk, self.tmp.name)
            self.assertIn(path, str(cm.exception))
            self.assertIn("annual.vol", str(cm.exception))

        broken(lambda d: d["annual"].pop("vol"))                      # the weekly files of the tenth release had no such field
        broken(lambda d: d.pop("annual"))
        broken(lambda d: d["annual"]["vol"].pop("tanker"))
        broken(lambda d: d["annual"]["vol"]["dry"].pop())             # a list one year short
        broken(lambda d: d["annual"]["vol"]["total"].append(1.0))     # or one year too long

    def test_the_builder_rebuilds_the_weekly_files_before_it_reads_them(self):
        with open(BF.__file__, encoding="utf-8") as f:
            tree = ast.parse(f.read())
        main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main")
        calls = {"build": [], "volumes": []}
        for n in ast.walk(main):
            if isinstance(n, ast.Call):
                f = n.func
                if isinstance(f, ast.Attribute) and f.attr == "build" and isinstance(f.value, ast.Name) and f.value.id == "BW":
                    calls["build"].append(n.lineno)
                if isinstance(f, ast.Name) and f.id == "pw_volumes":
                    calls["volumes"].append(n.lineno)
        self.assertEqual(len(calls["build"]), 1)
        self.assertEqual(len(calls["volumes"]), 1)
        self.assertLess(calls["build"][0], calls["volumes"][0])


@unittest.skipUnless(glob.glob(os.path.join(SERIES, "*.json")), "the weekly series are not in this tree")
class LostYear(unittest.TestCase):
    """A revision of PortWatch's table can leave the year of the estimates (2024) under 365 days: the block `annual.vol` then has no figure for it.
    The yearly build stops, with a message that names the passage and the year, for a passage whose estimates carry the cap of PortWatch's volume
    (it has estimates and a counter of its own); it does not stop for one that has no estimate to cap, nor for a counter of a part of a passage."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def series(self, last, skip=()):
        with redirect_stdout(io.StringIO()):
            BW.build(daily_table("2019-01-01", last, skip), [{"id": "bosphorus", "portwatch": PID}], self.tmp.name)

    def shares(self, **passage):
        def row(o, d, t, via=(), alt=()):
            return {"m": 0, "t": t, "via": set(via), "alt": set(alt), "o": o, "d": d, "load": 0}
        crossing = passage.pop("crossing", True)
        pairs = {"wheat": {"seaborne": 5000.0, "rows": [row("UKR", "EGY", 0.003, via=["bosphorus"] if crossing else []),
                                                         row("RUS", "TUR", 3000.0, alt=["bosphorus"] if crossing else [])]}}
        chk = [{"id": "bosphorus", "name": "Turkish Straits", "portwatch": PID, **passage}]
        pw = BF.pw_volumes(chk, self.tmp.name)
        with redirect_stdout(io.StringIO()):
            BF.chokepoint_shares(chk, pairs, pw, {}, {}, 2024, None)
        return chk[0]

    def test_a_year_with_a_day_missing_is_not_in_the_block_and_a_passage_with_a_cap_stops_the_build(self):
        self.series("2025-06-30", skip=("2024-03-03", "2024-03-04"))
        self.assertNotIn(2024, BF.pw_volumes([{"id": "bosphorus", "portwatch": PID}], self.tmp.name)["bosphorus"])
        with self.assertRaises(SystemExit) as cm:
            self.shares()
        self.assertEqual(str(cm.exception), "IMF PortWatch has no full year 2024 for bosphorus in annual.vol (fewer than 365 days of data): "
                                            "the estimates would lose their cap")

    def test_a_table_that_stops_before_the_year_of_the_estimates_stops_it_too(self):
        self.series("2023-12-31")
        with self.assertRaises(SystemExit) as cm:
            self.shares()
        self.assertIn("no full year 2024 for bosphorus", str(cm.exception))

    def test_a_full_year_keeps_the_cap_and_the_build_goes_on(self):
        self.series("2025-06-30")
        c = self.shares()
        self.assertEqual(len(c["estimates"]), 1)
        self.assertIn("capped at IMF PortWatch's estimate", c["estimates"][0]["hi"]["n"])

    def test_a_passage_with_nothing_to_cap_does_not_stop_the_build(self):
        self.series("2025-06-30", skip=("2024-03-03", "2024-03-04"))
        c = self.shares(crossing=False)
        self.assertNotIn("estimates", c)

    def test_a_counter_of_a_part_of_the_passage_or_no_counter_does_not_stop_it(self):
        self.series("2025-06-30", skip=("2024-03-03", "2024-03-04"))
        c = self.shares(portwatchLabel="the northern strait")
        self.assertEqual(len(c["estimates"]), 1)
        self.assertNotIn("capped", c["estimates"][0]["hi"]["n"])
        c = self.shares(portwatch=None)
        self.assertEqual(len(c["estimates"]), 1)


class TrackedSeries(unittest.TestCase):
    """What holds for every state the weekly job can leave of the tracked series (a revised past year, a new week, a year that becomes
    full on 1 January): the shape of the block, not a figure."""

    @classmethod
    def setUpClass(cls):
        cls.series = {}
        for p in sorted(glob.glob(os.path.join(SERIES, "*.json"))):
            with open(p, encoding="utf-8") as f:
                cls.series[os.path.basename(p)[:-5]] = json.load(f)
        with open(os.path.join(ROOT, "data", "freight", "chokepoints.json"), encoding="utf-8") as f:
            cls.chk = json.load(f)

    def test_every_weekly_file_has_the_volumes_by_type_of_every_full_year(self):
        self.assertGreater(len(self.series), 20)
        for cid, s in self.series.items():
            a = s["annual"]
            self.assertEqual(sorted(a["vol"]), sorted(TYPES), cid)
            for k in TYPES:
                self.assertEqual(len(a["vol"][k]), len(a["years"]), (cid, k))
                self.assertTrue(all(x >= 0 for x in a["vol"][k]), (cid, k))
            self.assertEqual(len(a["mt"]), len(a["years"]), cid)
            self.assertEqual(len(a["transits"]), len(a["years"]), cid)

    def test_the_total_of_the_block_is_the_mt_the_page_prints(self):
        for cid, s in self.series.items():
            a = s["annual"]
            for i, y in enumerate(a["years"]):
                # mt is the total to 0.1 Mt (vol.total is kept to the tonne)
                self.assertAlmostEqual(a["vol"]["total"][i], a["mt"][i], delta=0.05 + 1e-6, msg=(cid, y))

    def test_the_types_add_up_to_the_total_of_the_table(self):
        for cid, s in self.series.items():
            v = s["annual"]["vol"]
            for i, y in enumerate(s["annual"]["years"]):
                # PortWatch's own total may differ from its five types by a few thousand tonnes
                self.assertAlmostEqual(v["tanker"][i] + v["dry"][i] + v["container"][i] + v["other"][i], v["total"][i],
                                       delta=0.005 * v["total"][i] + 0.01, msg=(cid, y))

    def test_every_passage_with_a_series_file_is_read_and_a_year_is_full_only_inside_the_series(self):
        vol = BF.pw_volumes(self.chk)
        for c in self.chk:
            if c.get("portwatch") and c["id"] in self.series:
                self.assertIn(c["id"], vol, c["id"])
        for cid, years in vol.items():
            s = self.series[cid]
            ys = sorted(years)
            # a revision of PortWatch's table can leave a past year under 365 days, and that year then drops out: no gap is asserted
            self.assertEqual(s["annual"]["years"], sorted(set(s["annual"]["years"])), cid)
            self.assertEqual(ys, s["annual"]["years"], cid)
            self.assertGreaterEqual(ys[0], int(s["start"][:4]), cid)
            self.assertLessEqual(ys[-1], int(s["y"][:4]), cid)
            for y, v in years.items():
                self.assertAlmostEqual(v["all"], v["dry"] + v["tanker"] + v["cargo"], delta=0.005 * v["all"] + 0.01, msg=(cid, y))


if __name__ == "__main__":
    unittest.main()
