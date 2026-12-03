"""
The exports of the United States are its domestic exports: the records of the Bureau's export file marked DF 2 (goods of foreign origin that leave the
United States again) are in no sum, and what they hold is totalled apart in the meta of the file.

No test makes a request. The rows of the first tests are made up here (the layout of EXP_DETL.txt, made-up codes and countries); the last tests read
real records, a ZIP kept under fixtures/ (see TheRealRecords). The expected values are worked out in the tests from the rows they build, or typed from
an independent script that read the records with the positions of the layout file and none of this reader's code.
"""
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
import zipfile
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
for sub in ("pipeline", "pipeline/trade", "pipeline/freight", "pipeline/tests"):
    sys.path.insert(0, os.path.join(ROOT, sub))

import build_lanes_monthly as B  # noqa: E402
import fetch_census_monthly as CM  # noqa: E402
import monthly_codes as MC  # noqa: E402
from test_census_first_load import Base  # noqa: E402
from test_census_volume import CORN, CRUDE, LNG_A, LNG_B, TABLE, VOLUME, ROWS as DOMESTIC_ROWS, by_code, census_layout, row, vessel, whole_by_vessel  # noqa: E402
from test_monthly_trade import Hosted, build_tree, census_zip, slurp  # noqa: E402

FIXTURES = os.path.join(HERE, "fixtures")
LISTING = os.path.join(FIXTURES, "census_listing_excerpt.html")


def foreign(r, **changes):
    """The same record as a foreign export (DF 2)."""
    return dict(r, df="2", **changes)


# Records of foreign exports that would change every sum, every volume and every density if they were counted
FOREIGN_ROWS = [
    foreign(row(CORN, "9991", 700)), foreign(row(CORN, "9995", 300, district="02")), foreign(row(CORN, "9991", 0, 0, district="03")),
    foreign(row(CRUDE, "9991", 5000)), foreign(row(CRUDE, "9994", 90)),
    foreign(vessel(LNG_A, "9991", 7000, 3000)), foreign(vessel(LNG_B, "9992", 800, 100)), foreign(row(LNG_B, "9993", 0, 0)),
]
BOTH = DOMESTIC_ROWS + FOREIGN_ROWS


def total_by_group(rows, field, volume):
    """{group: quantity} of the records of the groups of ``volume`` (or, when it is false, of the corn group), worked out here, for the rows marked DF 2."""
    out = {}
    for r in rows:
        if r["df"] != "2" or r[field] <= 0:
            continue
        if volume:
            for g, v in VOLUME.items():
                if r["commodity"] in v["codes"]:
                    out[g] = out.get(g, 0) + r[field]
        elif r["commodity"] == CORN:
            out["corn"] = out.get("corn", 0) + r[field]
    return out


class TheForeignExportsLeftOut(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="census-domestic-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.path = os.path.join(self.tmp, "EXDB2412.ZIP")

    def read(self, rows=BOTH, month="2024-12", **kw):
        census_zip(self.path, month=month, table=TABLE, rows=rows)
        kw.setdefault("volume", VOLUME)
        return CM.read_zip(self.path, month, table=TABLE, **kw)

    def test_a_foreign_record_is_in_no_sum_of_the_month_nor_of_the_year_to_date(self):
        res = self.read(both=True)
        self.assertEqual(res.sums, {("corn", "9991"): 40})
        self.assertEqual(res.year_sums, {("corn", "9991"): 3 * 40})
        again = self.read(rows=DOMESTIC_ROWS, both=True)
        self.assertEqual((res.sums, res.year_sums), (again.sums, again.year_sums), "the foreign records change no sum")

    def test_a_foreign_record_of_a_volume_group_is_in_no_quantity_and_no_vessel_density(self):
        res = self.read(both=True)
        self.assertEqual(res.vol, by_code(DOMESTIC_ROWS))
        self.assertEqual(res.year_vol, by_code(DOMESTIC_ROWS, "qty_yr"))
        self.assertEqual(res.density, whole_by_vessel(DOMESTIC_ROWS))
        self.assertEqual(res.year_density, whole_by_vessel(DOMESTIC_ROWS, "_yr"))
        self.assertEqual(res.density[("lng", LNG_A)], [450 + 900, 1000 + 2000, 2], "the foreign record by vessel is not one of the rows the density rests on")

    def test_what_the_foreign_records_hold_is_totalled_apart_by_group_for_the_month_and_the_year(self):
        res = self.read(both=True)
        self.assertEqual(res.foreign, total_by_group(BOTH, "qty_mo", False))
        self.assertEqual(res.year_foreign, total_by_group(BOTH, "qty_yr", False))
        self.assertEqual(res.foreign_volume, total_by_group(BOTH, "qty_mo", True))
        self.assertEqual(res.year_foreign_volume, total_by_group(BOTH, "qty_yr", True))
        self.assertEqual(res.foreign, {"corn": 1000}, "kilograms; a record with no quantity adds nothing")
        self.assertEqual(res.foreign_volume, {"crude-oil": 5090, "lng": 7000, "lpg": 800}, "the file's own unit")
        self.assertEqual(res.foreign_records, len(FOREIGN_ROWS))
        self.assertEqual(res.rows, len(BOTH))

    def test_the_year_to_date_of_the_foreign_exports_is_read_for_the_file_of_december_only(self):
        res = self.read(month="2025-01")
        self.assertEqual((res.year_foreign, res.year_foreign_volume), ({}, {}))
        self.assertEqual(res.foreign, {"corn": 1000})

    def test_a_tonne_is_a_thousand_kilograms_in_the_total_of_the_foreign_exports_as_in_the_sums(self):
        table = dict(TABLE, **{CORN: "T"})
        census_zip(self.path, month="2025-01", table=table, rows=BOTH)
        res = CM.read_zip(self.path, "2025-01", table=table, volume=VOLUME)
        self.assertEqual(res.sums, {("corn", "9991"): 40 * 1000})
        self.assertEqual(res.foreign, {"corn": 1000 * 1000})

    def test_the_foreign_records_of_a_file_read_without_volume_groups_are_still_left_out_of_the_sums(self):
        res = self.read(volume=None)
        self.assertEqual(res.sums, {("corn", "9991"): 40})
        self.assertEqual(res.foreign, {"corn": 1000})
        self.assertEqual(res.foreign_volume, {}, "the volume codes are counted as units left out, as before, whoever exported them")
        self.assertEqual(sum(res.left_out.values()), sum(1 for r in BOTH if r["commodity"] in (CRUDE, LNG_A, LNG_B)))

    def test_a_df_that_is_neither_1_nor_2_refuses_the_file(self):
        for bad in ("3", "0", " "):
            with self.assertRaises(CM.FileRefused, msg=repr(bad)) as cm:
                self.read(rows=DOMESTIC_ROWS + [dict(row(CORN, "9991", 5), df=bad)])
            self.assertIn("DF", str(cm.exception))
        with self.assertRaises(CM.FileRefused):
            self.read(rows=DOMESTIC_ROWS + [dict(row("0000000000", "9991", 5), df="3")])    # a code of no group: the layout is still the one read

    def test_a_layout_that_puts_df_elsewhere_is_refused(self):
        self.assertEqual(CM.READ_FIELDS["DF"], (1, 1))
        layout = list(census_layout())
        self.assertTrue(layout[0].startswith("DF"))
        swapped = [layout[1], layout[0]] + layout[2:]
        census_zip(self.path, month="2025-01", table=TABLE, rows=BOTH, layout=swapped)
        with self.assertRaises(CM.FileRefused) as cm:
            CM.read_zip(self.path, "2025-01", table=TABLE, volume=VOLUME)
        self.assertIn("DF", str(cm.exception))


class TheMetaOfAFile(Base):
    """A file read by a run says that its sums are the domestic exports and what was left out."""

    def run_with(self, rows, **kw):
        host = Hosted(self.tmp, listing=slurp(LISTING),
                      build=lambda dest, month: census_zip(dest, month=month, table=TABLE, rows=rows))
        cache = CM.Cache()
        CM.run_live(cache, get_text=host.get_text, head=host.head, download=host.download, workdir=self.work, read="2026-12-03", free=self.free,
                    table=TABLE, limit=100, bases=(2024,), volume=VOLUME, **kw)
        return cache

    def test_the_meta_of_a_file_of_exports_says_domestic_and_totals_the_foreign_exports(self):
        cache = self.run_with(BOTH)
        files = cache.files_of("X")
        self.assertTrue(files)
        for name, info in files.items():
            self.assertIs(info["domestic"], True, name)
            self.assertEqual(info["foreign"], total_by_group(BOTH, "qty_mo", False), name)
            self.assertEqual(info["foreign_volume"], total_by_group(BOTH, "qty_mo", True), name)
            self.assertEqual("year_foreign" in info, "base" in info, name + ": the year to date is totalled for the file of December")
        base = next(i for i in files.values() if "base" in i)
        self.assertEqual(base["year_foreign"], total_by_group(BOTH, "qty_yr", False))
        self.assertEqual(base["year_foreign_volume"], total_by_group(BOTH, "qty_yr", True))
        for key, rows in cache.rows.items():
            self.assertEqual(rows, 40 if key[0] != "2024" else 120, "the cache holds the domestic quantity")

    def test_a_file_with_no_foreign_export_says_domestic_and_has_no_total(self):
        cache = self.run_with(DOMESTIC_ROWS)
        for name, info in cache.files_of("X").items():
            self.assertIs(info["domestic"], True, name)
            for key in ("foreign", "foreign_volume", "year_foreign", "year_foreign_volume"):
                self.assertNotIn(key, info, name)

    def test_the_imports_have_no_such_field(self):
        host = Hosted(self.tmp, listing=slurp(LISTING))
        cache = CM.Cache()
        CM.run_live(cache, get_text=host.get_text, head=host.head, download=host.download, workdir=self.work, read="2026-12-03", free=self.free,
                    table=self.table, limit=100, flows=("M",), imports={"bases": (), "groups": None})
        files = cache.files_of("M")
        self.assertTrue(files)
        for name, info in files.items():
            for key in ("domestic", "foreign", "foreign_volume"):
                self.assertNotIn(key, info, name)

    def test_the_totals_of_a_group_that_is_no_longer_read_go_with_it_and_the_meta_is_written_and_read_back(self):
        cache = self.run_with(BOTH)
        name = next(iter(cache.files_of("X")))
        self.assertTrue(cache.prune({"corn"}, volume={"crude-oil"}))
        info = cache.meta["files"][name]
        self.assertEqual(info["foreign_volume"], {"crude-oil": 5090})
        self.assertEqual(info["foreign"], {"corn": 1000})
        self.assertTrue(cache.prune(set(), volume=set()))
        for key in ("foreign", "foreign_volume", "year_foreign", "year_foreign_volume"):
            self.assertNotIn(key, cache.meta["files"][name])
        self.assertIs(cache.meta["files"][name]["domestic"], True)
        p, q = os.path.join(self.tmp, "c.csv.gz"), os.path.join(self.tmp, "m.json")
        CM.write_cache(cache, p, q)
        self.assertEqual(CM.read_cache(p, q).meta, cache.meta)


class TheReadingAgain(Base):
    """A file read when both kinds were added is read again in a hand reading, and in no run of the monthly step."""
    LM = "Tue, 30 Jun 2026 18:55:11 GMT"

    def held(self, **extra):
        return dict({"last_modified": self.LM}, **extra)

    def test_a_file_of_exports_whose_meta_does_not_say_domestic_has_the_status_domestic(self):
        c = CM.Cache()
        c.meta["files"][CM.file_name("2025-01")] = self.held()
        head = {"last_modified": self.LM}
        self.assertEqual(CM.status_of("2025-01", head, c), "current", "nothing is asked for it unless the reading is by hand")
        self.assertEqual(CM.status_of("2025-01", head, c, domestic=True), "domestic")
        c.meta["files"][CM.file_name("2025-01")]["domestic"] = True
        self.assertEqual(CM.status_of("2025-01", head, c, domestic=True), "current")

    def test_a_file_that_is_missing_or_changed_keeps_its_own_status_and_the_imports_are_not_read_again(self):
        c = CM.Cache()
        head = {"last_modified": self.LM}
        self.assertEqual(CM.status_of("2025-01", head, c, domestic=True), "missing")
        c.meta["files"][CM.file_name("2025-01")] = {"last_modified": "Mon, 01 Jun 2026 00:00:00 GMT"}
        self.assertEqual(CM.status_of("2025-01", head, c, domestic=True), "changed")
        c.meta["files"][CM.file_name("2025-01", "M")] = self.held()
        self.assertEqual(CM.status_of("2025-01", head, c, "M", domestic=True), "current")

    def test_the_status_domestic_comes_before_the_status_volume_and_both_come_after_the_missing_and_the_changed_files(self):
        c = CM.Cache()
        c.meta["files"][CM.file_name("2025-01")] = self.held()
        self.assertEqual(CM.status_of("2025-01", {"last_modified": self.LM}, c, volume=["lng"], domestic=True), "domestic")
        c.meta["files"][CM.file_name("2025-01")]["domestic"] = True
        self.assertEqual(CM.status_of("2025-01", {"last_modified": self.LM}, c, volume=["lng"], domestic=True), "volume")

    def test_the_files_read_again_come_oldest_first_after_the_missing_and_the_changed_ones(self):
        st = {"2025-04": "domestic", "2025-01": "volume", "2025-02": "changed", "2025-03": "missing", "2025-05": "current", "2025-06": "domestic",
              "2025-07": "changed", "2025-08": "missing"}
        self.assertEqual(CM.order_downloads(st, limit=100), ["2025-03", "2025-08", "2025-07", "2025-02", "2025-01", "2025-04", "2025-06"])
        self.assertEqual(CM.order_downloads(st, limit=5), ["2025-03", "2025-08", "2025-07", "2025-02", "2025-01"])
        self.assertEqual(CM.order_downloads(st, only="2025-06"), ["2025-06"])

    def cache_without_the_field(self):
        cache = CM.Cache()
        for m in CM.window(self.latest):
            cache.meta["files"][CM.file_name(m)] = {"last_modified": self.LM, "rows": 1, "read": "2026-06-01", "units_sha": CM.table_sha(self.table)}
        return cache

    def test_a_hand_reading_reads_such_files_again_oldest_first_and_then_none_is_asked_for(self):
        host = Hosted(self.tmp, listing=slurp(LISTING))
        cache = self.cache_without_the_field()
        window = CM.window(self.latest)
        self.run_live(host, cache, limit=100)
        self.assertEqual(self.downloads(host), window, "every file of the window, oldest first")
        for m in window:
            self.assertIs(cache.meta["files"][CM.file_name(m)]["domestic"], True)
        host.calls.clear()
        self.run_live(host, cache, limit=100)
        self.assertEqual(self.downloads(host), [], "the files read this way are current")

    def test_the_limit_of_a_run_bounds_the_files_read_again_and_the_oldest_go_first(self):
        host = Hosted(self.tmp, listing=slurp(LISTING))
        cache = self.cache_without_the_field()
        self.run_live(host, cache, limit=CM.MAX_DOWNLOADS)
        self.assertEqual(self.downloads(host), CM.window(self.latest)[:CM.MAX_DOWNLOADS])

    def test_the_monthly_step_asks_for_no_file_because_it_was_read_without_the_field(self):
        host = Hosted(self.tmp, listing=slurp(LISTING))
        cache = self.cache_without_the_field()
        self.run_live(host, cache, limit=100, reread_volume=False)
        self.assertEqual(self.downloads(host), [])
        self.assertTrue(all("domestic" not in i for i in cache.files_of("X").values()))
        self.assertIn("reread_volume=False", slurp(os.path.join(ROOT, "pipeline", "trade", "update_monthly_trade.py")))

    def test_the_dry_run_names_the_new_status(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(CM.main(["--dry-run", "--latest", self.latest]), 0)
        self.assertIn("status domestic", out.getvalue())


# ====================================================================================================================== real records
class TheRealRecords(unittest.TestCase):
    """The records of two ten-digit codes of the Bureau's own file of September 2026, EXDB2609.ZIP (potash, 3104200000, and ferrous scrap, 7204300000),
    cut out line by line into fixtures/census_export_records_2609.zip: the detail file with those two codes only (156 records), the layout file and
    the country file as they are, the unit table cut to the codes of the tracked table of Schedule B. The Bureau's files are read, and no licence for them is stated on the pages read (see NOTICE.md).
    The sums below were typed from a short script that reads the fixed-width records with the positions of the layout file (not this reader), over this
    ZIP and over the same two codes of the full file: they are the same."""
    PATH = os.path.join(FIXTURES, "census_export_records_2609.zip")
    LAST_MODIFIED = "Wed, 04 Nov 2026 13:32:02 GMT"

    # domestic kilograms of the month by country code (the Bureau's four-digit codes): three of each group, then the group's total
    DOMESTIC = {("potash", "5570"): 550_000, ("potash", "2010"): 279_000, ("potash", "3570"): 59_000,
                ("ferrous-scrap", "1220"): 2_360_000, ("ferrous-scrap", "5200"): 547_000, ("ferrous-scrap", "5520"): 518_000}
    DOMESTIC_TOTAL = {"potash": 1_057_000, "ferrous-scrap": 4_120_000}
    FOREIGN_TOTAL = {"potash": 204_132_000, "ferrous-scrap": 17_000}
    YEAR_DOMESTIC_TOTAL = {"potash": 41_310_000, "ferrous-scrap": 28_553_000}
    YEAR_FOREIGN_TOTAL = {"potash": 3_066_606_000, "ferrous-scrap": 17_000}
    RECORDS, DOMESTIC_RECORDS, FOREIGN_RECORDS, DOMESTIC_ZERO = 156, 100, 56, 63

    @classmethod
    def setUpClass(cls):
        with zipfile.ZipFile(cls.PATH) as zf:
            cls.table = MC.census_table_from_concord(line.decode("latin-1") for line in zf.read("CONCORD.TXT").splitlines())
        cls.res = CM.read_zip(cls.PATH, "2026-09", table=cls.table, both=True)

    def test_the_domestic_kilograms_of_three_countries_of_each_group_are_the_ones_the_independent_script_counted(self):
        for key, kg in self.DOMESTIC.items():
            self.assertEqual(self.res.sums[key], kg, key)

    def test_the_sum_of_each_group_is_the_domestic_total_and_the_foreign_exports_are_totalled_apart(self):
        by_group = {}
        for (g, _), kg in self.res.sums.items():
            by_group[g] = by_group.get(g, 0) + kg
        self.assertEqual(by_group, self.DOMESTIC_TOTAL)
        self.assertEqual(self.res.foreign, self.FOREIGN_TOTAL)
        year = {}
        for (g, _), kg in self.res.year_sums.items():
            year[g] = year.get(g, 0) + kg
        self.assertEqual(year, self.YEAR_DOMESTIC_TOTAL)
        self.assertEqual(self.res.year_foreign, self.YEAR_FOREIGN_TOTAL)

    def test_the_records_are_counted(self):
        self.assertEqual((self.res.rows, self.res.kept + self.res.foreign_records, self.res.kept, self.res.foreign_records, self.res.zero),
                         (self.RECORDS, self.RECORDS, self.DOMESTIC_RECORDS, self.FOREIGN_RECORDS, self.DOMESTIC_ZERO))
        self.assertEqual(self.res.left_out, {})

    def test_the_potash_that_the_file_shows_is_mostly_foreign_and_the_meta_says_it(self):
        info = {}
        CM.domestic_info(info, self.res, True)
        self.assertEqual(info["foreign"]["potash"], self.FOREIGN_TOTAL["potash"])
        self.assertGreater(info["foreign"]["potash"], 100 * self.DOMESTIC_TOTAL["potash"], "the month's potash that the Bureau records is foreign exports")

    def test_a_reading_by_the_command_line_records_the_posting_and_the_next_run_finds_the_file_current(self):
        tmp = tempfile.mkdtemp(prefix="census-from-zip-")
        self.addCleanup(shutil.rmtree, tmp, True)
        path = os.path.join(tmp, "EXDB2609.ZIP")
        shutil.copy(self.PATH, path)
        table = os.path.join(tmp, "table.csv")
        with open(table, "w", encoding="utf-8", newline="") as f:
            f.write("code,unit\n" + "".join(f"{c},{u}\n" for c, u in sorted(self.table.items())))
        csv_path, meta_path = os.path.join(tmp, "cache.csv.gz"), os.path.join(tmp, "meta.json")

        def run(*extra):
            out = io.StringIO()
            with mock.patch.object(MC, "CENSUS_TABLE", table), contextlib.redirect_stdout(out):
                code = CM.main(["--from-zip", path, "--cache", csv_path, "--meta", meta_path, "--read", "2026-12-03", *extra])
            self.assertEqual(code, 0)
            return CM.read_cache(csv_path, meta_path)

        cache = run("--last-modified", self.LAST_MODIFIED)
        info = cache.meta["files"]["EXDB2609.ZIP"]
        self.assertEqual(info["last_modified"], self.LAST_MODIFIED)
        self.assertIs(info["domestic"], True)
        self.assertEqual(info["foreign"], self.FOREIGN_TOTAL)
        for key, kg in self.DOMESTIC.items():
            self.assertEqual(cache.rows[("2026-09",) + key], kg, key)
        self.assertEqual(CM.status_of("2026-09", {"last_modified": self.LAST_MODIFIED}, cache, domestic=True), "current")
        self.assertEqual(CM.status_of("2026-09", {"last_modified": "Wed, 04 Nov 2026 13:32:30 GMT"}, cache, domestic=True), "current", "two copies a few seconds apart")
        self.assertEqual(CM.status_of("2026-09", {"last_modified": "Thu, 05 Nov 2026 13:32:02 GMT"}, cache, domestic=True), "changed")
        self.assertEqual(run().meta["files"]["EXDB2609.ZIP"]["last_modified"], None, "without the option the posting is not known, as before")


# ====================================================================================================================== the builder and a cache with a file read before the field
class TheBuilderAndAFileReadBeforeTheFieldWasWritten(unittest.TestCase):
    """The United States' export series are the domestic exports. An export file whose meta does not say ``domestic`` was read before the reader told the
    two apart: no series of the United States' exports is built from a cache that holds one, and the comparison file names the files."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="census-not-domestic-")
        build_tree(cls.tmp)
        cls.csv_p, cls.meta_p = (os.path.join(cls.tmp, "pipeline", "cache", n) for n in ("monthly_census.csv.gz", "monthly_census_meta.json"))
        cls.cache = CM.read_cache(cls.csv_p, cls.meta_p)
        os.remove(cls.csv_p)
        os.remove(cls.meta_p)
        CM.write_cache(cls.cache, cls.csv_p, cls.meta_p)
        cls.names = sorted(cls.cache.files_of("X"))
        cls.whole = B.build(cls.tmp)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def without_field(self, name):
        """The cache with the meta of one export file as a file read before the field was written has it, built; the cache is put back at the end of the test."""
        info = self.cache.meta["files"][name]
        saved = info.pop("domestic", None)
        CM.write_cache(self.cache, self.csv_p, self.meta_p)

        def back():
            info["domestic"] = saved
            CM.write_cache(self.cache, self.csv_p, self.meta_p)
        try:
            return B.build(self.tmp)
        finally:
            back()

    def us_exports(self, files, g):
        doc = json.loads(files[f"{g}.json"]) if f"{g}.json" in files else {"reporters": [], "series": []}
        return [r for r in doc["reporters"] if r["r"] == MC.US and r["f"] == "X"], [s for s in doc["series"] if s["r"] == MC.US and s["f"] == "X"]

    def test_a_cache_in_which_every_export_file_says_domestic_gives_the_series_and_names_no_file(self):
        self.assertTrue(self.names)
        part = json.loads(self.whole["checks"])["census"]
        self.assertNotIn("not_domestic", part)
        self.assertTrue(part["scope"]["built"])
        for g in part["scope"]["built"]:
            self.assertTrue(all(self.us_exports(self.whole["files"], g)), g)

    def test_an_export_file_without_the_field_gives_no_export_series_for_the_united_states_and_the_comparison_file_names_it(self):
        gone = self.names[len(self.names) // 2]
        built = self.without_field(gone)
        part = json.loads(built["checks"])["census"]
        self.assertEqual(part["not_domestic"], [gone])
        self.assertEqual(part["scope"]["built"], [])
        reasons = {d["group"]: d["reason"] for d in part["scope"]["dropped"]}
        for g in json.loads(self.whole["checks"])["census"]["scope"]["built"]:
            self.assertEqual(reasons[g], B.NOT_DOMESTIC, g)
            self.assertEqual(self.us_exports(built["files"], g), ([], []), g)

    def test_the_other_reporters_and_the_imports_of_the_united_states_are_what_they_were(self):
        built = self.without_field(self.names[0])
        self.assertTrue(json.loads(built["checks"])["census_imports"]["scope"]["built"])

        def others(text):
            # the comparison marks (x, xk) are not compared here: the Bureau's two flows share one band, which moves with the exports kept, so they move with
            # it; they are pinned against the comparison file in test_census_first_load.py and test_census_imports.py (test_x_is_on_the_series_of_the_pairs_outside...)
            doc = json.loads(text)
            plain = lambda s: {k: v for k, v in s.items() if k not in ("x", "xk")}   # noqa: E731
            return [r for r in doc["reporters"] if (r["r"], r["f"]) != (MC.US, "X")], [plain(s) for s in doc["series"] if (s["r"], s["f"]) != (MC.US, "X")]
        for name, text in built["files"].items():
            if name != "index.json":
                self.assertEqual(others(text), others(self.whole["files"][name]), name)

    def test_the_first_and_the_last_export_file_of_the_cache_count_as_the_ones_between(self):
        for name in (self.names[0], self.names[-1]):
            self.assertEqual(json.loads(self.without_field(name)["checks"])["census"]["not_domestic"], [name])

    def test_a_field_that_is_not_true_is_no_field(self):
        info = self.cache.meta["files"][self.names[0]]
        saved = info["domestic"]
        info["domestic"] = False
        CM.write_cache(self.cache, self.csv_p, self.meta_p)
        try:
            self.assertEqual(json.loads(B.build(self.tmp)["checks"])["census"]["not_domestic"], [self.names[0]])
        finally:
            info["domestic"] = saved
            CM.write_cache(self.cache, self.csv_p, self.meta_p)


if __name__ == "__main__":
    unittest.main()
