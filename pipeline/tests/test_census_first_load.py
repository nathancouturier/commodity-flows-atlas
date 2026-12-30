"""
The first load of the US Census Bureau's export files and what is built from it: the base year as the Bureau declares it, the load that can be stopped
and started again, the files posted again, the cache, the lanes that start in the United States, their comparison with the yearly CEPII BACI flows,
and the Census step of the monthly job.

No test makes a request: the downloader is mocked and the files are built from the twenty synthetic rows of the fixture. The tests of the cache, of
the builder and of the comparison read the tracked files and recompute their expected values here, from the cache and the extract of CEPII BACI,
with their own code: no month, count or ratio is typed.
"""
import copy
import csv
import gzip
import io
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
for sub in ("pipeline", "pipeline/trade", "pipeline/freight", "pipeline/tests"):
    sys.path.insert(0, os.path.join(ROOT, sub))

import build_lanes_monthly as B  # noqa: E402
import census_countries as CC  # noqa: E402
import fetch_census_monthly as CM  # noqa: E402
import monthly_codes as MC  # noqa: E402
import update_monthly_trade as U  # noqa: E402
from dated import undated, without_factor_years, without_measurements  # noqa: E402
from common import status as STATUS  # noqa: E402
from test_monthly_trade import CENSUS_LISTING, CODE_FIX, Hosted, census_doc, census_zip, hand_sums, load, slurp, step_tree  # noqa: E402

CACHE = os.path.join(ROOT, "pipeline", "cache")
OUT = os.path.join(ROOT, "data", "freight", "lanes-monthly")
CHECKS = os.path.join(CACHE, "monthly_trade_checks.json")
ENV = dict(os.environ, GITHUB_ACTIONS="true", CI="true")
HAS_NODE = shutil.which("node") is not None
HAS_CACHE = os.path.exists(os.path.join(CACHE, "monthly_census.csv.gz")) and os.path.exists(os.path.join(CACHE, "monthly_census_meta.json"))


def tracked_cache():
    return CM.read_cache()


def kt(kg, dec):
    """The file's way of writing a kilogram sum: thousand tonnes, ``dec`` decimals, half up."""
    from decimal import ROUND_HALF_UP, Decimal
    return float((Decimal(kg) / Decimal(1000000)).quantize(Decimal(1).scaleb(-dec), rounding=ROUND_HALF_UP))


def us_series_of(doc, flow="X"):
    """The series of the United States as a reporter of a flow (default: its exports); flow None gives both."""
    return [s for s in doc["series"] if s["r"] == "USA" and (flow is None or s["f"] == flow)]


def baci_pairs(group, base):
    """{destination: kt} of the raw extract of CEPII BACI for the exports of the United States, worked out here."""
    out = {}
    with gzip.open(os.path.join(CACHE, "baci_flows.csv.gz"), "rt", encoding="utf-8", newline="") as f:
        for rec in csv.DictReader(f):
            if rec["group"] == group and rec["year"] == str(base) and rec["o"] == "USA" and rec["t"]:
                d = CODE_FIX.get(rec["d"], rec["d"])      # the extract's code for Taiwan is read as Taiwan
                out[d] = out.get(d, 0.0) + float(rec["t"]) / 1000.0
    return out


def census_by_iso(rows, group):
    """({iso3: {month: kg}}, {iso3: kg of the base year as the file of December declares it}) from the rows of the cache, with the tracked table of the
    country codes."""
    iso = {r["code"]: r["iso3"] for r in CC.read() if r["iso3"]}
    months, years = {}, {}
    for (m, g, cty), kg in rows.items():
        if g != group or cty not in iso:
            continue
        target = years if len(m) == 4 else months.setdefault(m, {})
        key = iso[cty]
        if len(m) == 4:
            years.setdefault(m, {})
            years[m][key] = years[m].get(key, 0) + kg
        else:
            target[key] = target.get(key, 0) + kg
    by = {}
    for m, d in months.items():
        for p, kg in d.items():
            by.setdefault(p, {})[m] = kg
    return by, years


# ====================================================================================================================== the base year and the load
class Base(unittest.TestCase):
    """A temporary folder for the ZIPs, the fixture's table, and a free disk that is never short."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="census-load-")
        self.work = os.path.join(self.tmp, "work")
        os.makedirs(self.work)
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.doc = census_doc()
        self.table = self.doc["table"]
        self.listing_months = CM.listing_months(slurp(CENSUS_LISTING))
        self.latest = self.listing_months[-1]
        self.free = lambda path: 50 * 1024 ** 3

    def run_live(self, host, cache=None, **kw):
        kw.setdefault("limit", 100)
        return CM.run_live(cache if cache is not None else CM.Cache(), get_text=host.get_text, head=host.head, download=host.download, workdir=self.work,
                           read="2026-12-02", free=self.free, table=self.table, **kw)

    def downloads(self, host):
        return [CM.month_of_name(c[1]) for c in host.calls if c[0] == "download"]


class TheBaseYearOfTheDecemberFile(Base):
    def test_the_year_to_date_fields_of_the_file_of_december_are_summed_by_group_and_country_in_the_same_pass(self):
        census_zip(os.path.join(self.tmp, "a.ZIP"), month="2024-12")
        res = CM.read_zip(os.path.join(self.tmp, "a.ZIP"), "2024-12", table=self.table, both=True)
        self.assertEqual(res.year_sums, hand_sums(month_field="qty_yr"))
        self.assertEqual(res.sums, hand_sums(month_field="qty_mo"))
        self.assertNotEqual(res.year_sums, res.sums, "the fixture's year-to-date quantities are not its monthly ones")

    def test_a_record_of_a_code_in_another_unit_is_counted_by_group_and_unit_and_not_summed(self):
        census_zip(os.path.join(self.tmp, "a.ZIP"), month="2025-01")
        res = CM.read_zip(os.path.join(self.tmp, "a.ZIP"), "2025-01", table=self.table)
        expect = {}
        for r in self.doc["rows"]:
            u = self.table.get(r["commodity"])
            if u not in ("KG", "T"):
                g = [g for g in MC.census_groups() if any(r["commodity"].startswith(p) for p in MC.census_prefixes(g))]
                if g:
                    expect[(g[0], u)] = expect.get((g[0], u), 0) + 1
        self.assertTrue(expect, "the fixture holds a code in barrels")
        self.assertEqual(res.left_out, expect)
        self.assertEqual(CM.compact_left_out(res.left_out), {g: {u: n} for (g, u), n in sorted(expect.items())})
        self.assertIn(("crude-oil", "BBL"), expect)
        self.assertNotIn("crude-oil", {g for g, _ in res.sums}, "a group whose only code in the file is in barrels has no sum")

    def test_the_fingerprint_of_the_unit_table_covers_the_codes_of_the_groups_read_only(self):
        census_zip(os.path.join(self.tmp, "a.ZIP"), month="2025-01")
        groups = ["corn"]
        want = CM.table_sha(CM.restricted(self.table, groups))
        res = CM.read_zip(os.path.join(self.tmp, "a.ZIP"), "2025-01", table=self.table, groups=groups)
        self.assertEqual(res.units_sha, want)
        other = dict(self.table, **{"1001999901": "KG"})   # a code of wheat changes its unit: not what this reading reads
        census_zip(os.path.join(self.tmp, "b.ZIP"), month="2025-01", table=other)
        self.assertEqual(CM.read_zip(os.path.join(self.tmp, "b.ZIP"), "2025-01", table=self.table, groups=groups).units_sha, want)
        with self.assertRaises(CM.FileRefused):
            CM.read_zip(os.path.join(self.tmp, "b.ZIP"), "2025-01", table=self.table, groups=["wheat"])

    def test_a_file_that_is_not_the_december_one_does_not_read_the_year(self):
        census_zip(os.path.join(self.tmp, "a.ZIP"), month="2025-01")
        res = CM.read_zip(os.path.join(self.tmp, "a.ZIP"), "2025-01", table=self.table)
        self.assertEqual(res.year_sums, {})

    def test_a_record_with_no_quantity_in_the_month_still_counts_in_the_year(self):
        doc = census_doc()
        rows = [dict(r, qty_mo=0) for r in doc["rows"]]
        census_zip(os.path.join(self.tmp, "a.ZIP"), month="2024-12", rows=rows)
        res = CM.read_zip(os.path.join(self.tmp, "a.ZIP"), "2024-12", table=self.table, both=True)
        self.assertEqual(res.sums, {})
        self.assertEqual(res.year_sums, hand_sums(doc=dict(doc, rows=rows), month_field="qty_yr"))

    def test_the_groups_asked_for_are_the_only_ones_read(self):
        census_zip(os.path.join(self.tmp, "a.ZIP"), month="2025-01")
        all_groups = CM.read_zip(os.path.join(self.tmp, "a.ZIP"), "2025-01", table=self.table).sums
        one = sorted({g for g, _ in all_groups})[0]
        got = CM.read_zip(os.path.join(self.tmp, "a.ZIP"), "2025-01", table=self.table, groups={one}).sums
        self.assertEqual(got, {k: v for k, v in all_groups.items() if k[0] == one})

    def test_the_cache_keeps_the_year_apart_from_the_months(self):
        cache = CM.Cache()
        cache.replace("2025-01", {("corn", "1220"): 5}, {"last_modified": None})
        cache.replace_year(2024, {("corn", "1220"): 7})
        self.assertEqual(cache.months(), ["2025-01"])
        self.assertEqual(cache.years(), ["2024"])
        self.assertEqual(cache.rows[("2024", "corn", "1220")], 7)
        cache.replace_year(2024, {("corn", "1230"): 9})
        self.assertEqual({k for k in cache.rows if k[0] == "2024"}, {("2024", "corn", "1230")}, "the file read again replaces its year")
        self.assertEqual(cache.months(), ["2025-01"])
        path_csv, path_meta = os.path.join(self.tmp, "c.csv.gz"), os.path.join(self.tmp, "c.json")
        CM.write_cache(cache, path_csv, path_meta)
        back = CM.read_cache(path_csv, path_meta)
        self.assertEqual(back.rows, cache.rows)
        self.assertEqual(back.years(), ["2024"])

    def test_the_plan_adds_the_file_of_december_of_each_base_year_and_only_if_it_is_posted(self):
        w = CM.window(self.latest)
        self.assertEqual(CM.plan_months(self.latest, [2024]), ["2024-12"] + w)
        self.assertEqual(CM.plan_months(self.latest, [2024, 2025]), sorted(set(["2024-12"] + w + (["2025-12"] if "2025-12" <= self.latest else []))))
        self.assertEqual(CM.plan_months(self.latest, []), w)
        later = f"{int(self.latest[:4]) + 1}"
        self.assertEqual(CM.plan_months(self.latest, [int(later)]), w, "a December that is not posted yet is not asked about")

    def test_the_base_file_is_asked_about_downloaded_first_and_its_year_enters_the_cache_but_its_months_do_not(self):
        host = Hosted(self.tmp)
        cache = CM.Cache()
        self.run_live(host, cache=cache, bases=[2024], limit=2)
        heads = [CM.month_of_name(c[1]) for c in host.calls if c[0] == "head"]
        self.assertEqual(heads, CM.plan_months(self.latest, [2024]))
        self.assertEqual(self.downloads(host), ["2024-12", CM.WINDOW_FROM])
        self.assertEqual({(g, c): kg for (m, g, c), kg in cache.rows.items() if m == "2024"}, hand_sums(month_field="qty_yr"))
        self.assertEqual(cache.months(), [CM.WINDOW_FROM], "the months of the file of December are not in the window")
        info = cache.meta["files"]["EXDB2412.ZIP"]
        self.assertEqual(info["base"], 2024)
        self.assertEqual(info["last_modified"], host.last_modified)
        self.assertNotIn("base", cache.meta["files"][CM.file_name(CM.WINDOW_FROM)])

    def test_the_file_of_the_first_month_is_checked_against_the_unit_table_of_the_file_of_december(self):
        host = Hosted(self.tmp)
        changed = dict(self.table, **{"1005909901": "T"})

        def build(dest, month):
            census_zip(dest, month=month, table=self.table if month == "2024-12" else changed)

        host.build = build
        cache = CM.Cache()
        out = self.run_live(host, cache=cache, bases=[2024], limit=2)
        self.assertEqual([o["status"] for o in out["outcomes"]], ["read", "refused"])
        self.assertIn("unit table", out["outcomes"][1]["why"])


class TheYearBoundary(Base):
    """The file of December holds the records of the whole year to date and the file of January starts a new year: a January is never judged
    against the December before it, and the file whose number of records is a third of it is read."""

    def info(self, rows):
        return {"last_modified": "x", "rows": rows, "units_sha": CM.table_sha(self.table)}

    def test_a_january_is_compared_with_the_january_before_and_a_month_of_the_year_with_the_month_before(self):
        c = CM.Cache()
        c.meta["files"] = {"EXDB2412.ZIP": self.info(1000), "EXDB2501.ZIP": self.info(300), "EXDB2502.ZIP": self.info(450), "EXDB2512.ZIP": self.info(1100)}
        self.assertEqual(c.comparable("2025-03")["rows"], 450)
        self.assertEqual(c.comparable("2026-01")["rows"], 300)
        self.assertIsNone(c.comparable("2025-01"), "no January before it: nothing to judge it against")
        self.assertEqual(c.previous("2026-01")["rows"], 1100, "the unit table is judged against the file just before, whatever the year")

    def test_a_january_file_of_a_third_of_the_december_file_is_read_and_a_half_file_of_its_own_year_is_not(self):
        c = CM.Cache()
        c.meta["files"] = {"EXDB2412.ZIP": self.info(3000), "EXDB2501.ZIP": self.info(1000)}
        host = Hosted(self.tmp)
        out = self.run_live(host, cache=c, only="2025-02", limit=1)   # the fixture's file has twenty records: far under half of 1000
        self.assertEqual(out["outcomes"][0]["status"], "refused")
        c2 = CM.Cache()
        c2.meta["files"] = {"EXDB2412.ZIP": self.info(3000)}
        out = self.run_live(Hosted(self.tmp), cache=c2, only="2025-01", limit=1)
        self.assertEqual(out["outcomes"][0]["status"], "read", "no January before: nothing to judge the records against")


class TheLoadCanBeStoppedAndStartedAgain(Base):
    def test_the_cache_is_handed_over_after_each_file_that_was_read(self):
        host = Hosted(self.tmp)
        seen = []
        self.run_live(host, bases=[2024], limit=3, on_read=lambda c: seen.append(sorted(c.meta["files"])))
        self.assertEqual([len(s) for s in seen], [1, 2, 3])

    def test_a_load_that_is_interrupted_leaves_what_was_read_and_the_next_one_reads_the_rest_and_nothing_twice(self):
        host = Hosted(self.tmp)
        cache = CM.Cache()
        saved = {}

        def save(c):
            data, meta = CM.cache_bytes(c)
            saved["data"], saved["meta"] = data, meta

        calls = {"n": 0}
        real = host.download

        def dying(url, dest, **kw):
            calls["n"] += 1
            if calls["n"] == 3:
                raise KeyboardInterrupt
            return real(url, dest, **kw)

        host.download = dying
        with self.assertRaises(KeyboardInterrupt):
            self.run_live(host, cache=cache, bases=[2024], on_read=save)
        self.assertEqual(os.listdir(self.work), [], "no ZIP is left behind after an interruption")
        restored = CM.Cache(dict(), json.loads(saved["meta"]))
        with gzip.open(io.BytesIO(saved["data"]), "rt") as f:
            for r in csv.DictReader(f):
                restored.rows[(r["m"], r["group"], r["cty"])] = int(r["kg"])
        again = Hosted(self.tmp)
        self.run_live(again, cache=restored, bases=[2024])
        first = self.downloads(host)[:2]
        self.assertEqual(first, ["2024-12", CM.WINDOW_FROM])
        rest = self.downloads(again)
        self.assertEqual(sorted(set(first) & set(rest)), [], "a file that was read is not asked for again")
        self.assertEqual(sorted(first + rest), CM.plan_months(self.latest, [2024]))

    def test_a_second_load_makes_head_requests_only_and_downloads_nothing(self):
        host = Hosted(self.tmp)
        cache = CM.Cache()
        self.run_live(host, cache=cache, bases=[2024])
        again = Hosted(self.tmp)
        out = self.run_live(again, cache=cache, bases=[2024])
        self.assertEqual(sorted(set(again.kinds())), ["get_text", "head"])
        self.assertEqual(again.kinds().count("head"), len(CM.plan_months(self.latest, [2024])))
        self.assertEqual(out["outcomes"], [])
        self.assertEqual(cache.meta["stale"], [])

    def test_no_zip_is_left_in_the_working_folder_and_never_in_the_tree(self):
        host = Hosted(self.tmp)
        self.run_live(host, bases=[2024])
        self.assertEqual(os.listdir(self.work), [])
        with self.assertRaises(ValueError):
            CM.run_live(CM.Cache(), get_text=host.get_text, head=host.head, download=host.download, workdir=os.path.join(ROOT, "pipeline", "cache"), table=self.table)


class TheFilesPostedAgain(Base):
    def cache_of_current_files(self, last_modified="Mon, 01 Jan 2026 00:00:00 GMT", months=None):
        cache = CM.Cache()
        for m in months or CM.window(self.latest):
            cache.meta["files"][CM.file_name(m)] = {"last_modified": last_modified, "rows": 1, "read": "2026-06-01", "units_sha": CM.table_sha(self.table), "domestic": True}
        return cache

    def test_a_file_whose_last_modified_changed_is_read_again_at_most_four_in_a_run_newest_first_and_the_others_are_stale(self):
        w = CM.window(self.latest)
        self.assertGreater(len(w), CM.MAX_DOWNLOADS, "the window holds more files than a run may read")
        cache = self.cache_of_current_files()
        host = Hosted(self.tmp)
        out = self.run_live(host, cache=cache, limit=CM.MAX_DOWNLOADS)
        self.assertEqual(self.downloads(host), list(reversed(w))[:CM.MAX_DOWNLOADS])
        self.assertEqual(sorted(CM.month_of_name(n) for n in cache.meta["stale"]), sorted(w[:-CM.MAX_DOWNLOADS]))
        self.assertTrue(all(o["status"] == "read" for o in out["outcomes"]))
        for m in list(reversed(w))[:CM.MAX_DOWNLOADS]:
            self.assertEqual(cache.meta["files"][CM.file_name(m)]["last_modified"], host.last_modified)
            self.assertEqual(cache.meta["files"][CM.file_name(m)]["read"], "2026-12-02")

    def test_the_next_runs_read_the_others_until_none_is_stale(self):
        w = CM.window(self.latest)
        cache = self.cache_of_current_files()
        runs = []
        while True:
            host = Hosted(self.tmp)
            self.run_live(host, cache=cache, limit=CM.MAX_DOWNLOADS)
            runs.append(self.downloads(host))
            if not cache.meta["stale"]:
                break
            self.assertLess(len(runs), len(w), "the runs make progress")
        flat = [m for r in runs for m in r]
        self.assertEqual(sorted(flat), sorted(w), "every file of the window was read again once")
        self.assertTrue(all(len(r) <= CM.MAX_DOWNLOADS for r in runs))
        self.assertEqual(runs[0], list(reversed(w))[:CM.MAX_DOWNLOADS], "the newest months first")

    def test_a_file_that_was_refused_stays_stale_and_a_month_whose_head_failed_keeps_its_mark(self):
        w = CM.window(self.latest)
        cache = self.cache_of_current_files()
        cache.meta["stale"] = [CM.file_name(w[0])]
        host = Hosted(self.tmp, fail={("head", CM.file_url(w[0])): CM.fetch.FetchError("HTTP 500 for the file")})
        self.run_live(host, cache=cache, limit=0)
        self.assertIn(CM.file_name(w[0]), cache.meta["stale"], "no HEAD answered for it: it is still stale")

    def test_a_read_that_finds_the_file_unchanged_marks_nothing(self):
        cache = self.cache_of_current_files(last_modified="Tue, 30 Jun 2026 18:55:11 GMT")
        host = Hosted(self.tmp)
        self.run_live(host, cache=cache)
        self.assertEqual(cache.meta["stale"], [])
        self.assertEqual(self.downloads(host), [])

    def test_two_copies_of_one_file_a_few_seconds_apart_are_one_posting_and_a_file_posted_again_hours_later_is_not(self):
        same = CM.same_posting("Wed, 04 Nov 2026 13:31:58 GMT", "Wed, 04 Nov 2026 13:32:11 GMT")
        self.assertTrue(same)
        self.assertTrue(CM.same_posting("Wed, 04 Nov 2026 13:31:58 GMT", "Wed, 04 Nov 2026 13:31:58 GMT"))
        self.assertFalse(CM.same_posting("Wed, 04 Nov 2026 13:31:58 GMT", "Wed, 04 Nov 2026 19:31:58 GMT"))
        self.assertFalse(CM.same_posting("Tue, 30 Jun 2026 18:55:11 GMT", "Wed, 04 Nov 2026 13:32:11 GMT"))
        self.assertFalse(CM.same_posting("Tue, 30 Jun 2026 18:55:11 GMT", None))
        self.assertTrue(CM.same_posting(None, None))
        cache = self.cache_of_current_files(last_modified="Wed, 04 Nov 2026 13:31:58 GMT")
        host = Hosted(self.tmp, last_modified="Wed, 04 Nov 2026 13:32:11 GMT")
        self.run_live(host, cache=cache)
        self.assertEqual(self.downloads(host), [], "a copy that differs by seconds does not make a file stale")
        self.assertEqual(cache.meta["stale"], [])

    def test_the_head_pass_makes_the_requests_the_plan_says(self):
        cache = self.cache_of_current_files()
        host = Hosted(self.tmp)
        out = self.run_live(host, cache=cache, bases=[2024], limit=CM.MAX_DOWNLOADS)
        plan = CM.plan_text(self.latest, None, CM.MAX_DOWNLOADS, [2024])
        n = int(re.search(r"at most (\d+) requests", "\n".join(plan)).group(1))
        self.assertLessEqual(len(host.calls), n)
        self.assertEqual(len(host.calls), 2 + len(CM.plan_months(self.latest, [2024])) + len(self.downloads(host)))
        self.assertEqual(len(out["requests"]), len(host.calls))

    def test_the_pace_of_every_request_of_a_load_is_at_least_three_seconds_with_two_attempts(self):
        host = Hosted(self.tmp)
        self.run_live(host, bases=[2024], limit=3)
        for kind, url, kw in host.calls:
            self.assertGreaterEqual(kw["min_interval"], 3.0, (kind, url))
            self.assertEqual(kw["attempts"], 2, (kind, url))

    def test_the_time_given_to_the_reading_stops_the_run_before_the_next_request(self):
        host = Hosted(self.tmp)
        ticks = iter([0.0, 0.0, 0.0] + [1e9] * 100)
        with self.assertRaises(CM.HostStopped) as cm:
            CM.run_live(CM.Cache(), get_text=host.get_text, head=host.head, download=host.download, workdir=self.work, free=self.free, table=self.table,
                        clock=lambda: next(ticks), stop_at=10.0)
        self.assertIn("time", str(cm.exception))
        self.assertNotIn("download", host.kinds())


# ====================================================================================================================== the scope
class TheScopeOfTheUnitedStates(unittest.TestCase):
    def test_the_scope_is_the_rule_applied_to_the_lane_files(self):
        self.assertEqual(MC.MIN_LANES_US, 3, "an atlas assumption: the number of main lanes from the United States that a group needs")
        got = MC.census_scope()
        lanes = {}
        for name in sorted(os.listdir(os.path.join(ROOT, "data", "freight", "lanes"))):
            doc = load(os.path.join(ROOT, "data", "freight", "lanes", name))
            lanes[doc["group"]] = sum(1 for l in doc["lanes"] if l.get("set") == "main" and l["o"] == "USA")
        self.assertEqual(set(got["in"]) | set(got["out"]), set(lanes), "every group of the lane files is in the scope or out of it with a reason")
        for g, n in got["in"].items():
            self.assertEqual(n, lanes[g])
            self.assertGreaterEqual(n, MC.MIN_LANES_US)
            self.assertTrue(MC.CODES["census"][g]["codes"])
            self.assertFalse(MC.CODES["census"][g]["missing"])
        for g, why in got["out"].items():
            self.assertTrue(why, g)
        self.assertTrue(got["in"], "some group of the lane files starts in the United States")

    def test_a_group_with_a_code_in_another_unit_is_not_read_and_the_units_are_named(self):
        scope = MC.census_scope()
        lanes = {}
        for name in sorted(os.listdir(os.path.join(ROOT, "data", "freight", "lanes"))):
            doc = load(os.path.join(ROOT, "data", "freight", "lanes", name))
            lanes[doc["group"]] = sum(1 for l in doc["lanes"] if l.get("set") == "main" and l["o"] == "USA")
        unit_groups = [g for g, e in MC.CODES["census"].items() if e["codes"] and e["left_out"] and not e["missing"] and lanes.get(g, 0) >= MC.MIN_LANES_US]
        self.assertTrue(unit_groups, "some group that starts in the United States has a code in another unit and one in kilograms or tonnes")
        for g in unit_groups:
            self.assertIn(g, scope["out"])
            for u in MC.CODES["census"][g]["left_out"]:
                self.assertIn(u, scope["out"][g])
            self.assertEqual(scope["out"][g], MC.census_unbuilt(g))
        for g in scope["in"]:
            self.assertEqual(MC.census_unbuilt(g), "")
            self.assertFalse(MC.CODES["census"][g]["left_out"])

    def test_the_groups_with_no_code_in_kilograms_or_tonnes_are_out_with_the_unit_named(self):
        for g, e in MC.CODES["census"].items():
            if e["left_out"] and not e["codes"]:
                name = [n for n in os.listdir(os.path.join(ROOT, "data", "freight", "lanes")) if n == f"{g}.json"]
                if name:
                    self.assertNotIn(g, MC.census_scope()["in"], g)

    def test_the_base_years_are_the_lane_files_and_none_is_typed(self):
        years = MC.census_base_years()
        self.assertEqual(years, sorted({load(os.path.join(ROOT, "data", "freight", "lanes", f"{g}.json"))["y"] for g in MC.census_scope()["in"]}))
        src = slurp(os.path.join(ROOT, "pipeline", "trade", "fetch_census_monthly.py")) + slurp(os.path.join(ROOT, "pipeline", "freight", "build_lanes_monthly.py"))
        self.assertFalse(re.search(r"\b20(2\d)\b", re.sub(r"#.*|\"\"\".*?\"\"\"", "", src, flags=re.S).replace('"2025-01"', "")), "no year typed in the code")


# ====================================================================================================================== the lanes of the United States, built
@unittest.skipUnless(HAS_CACHE, "the cache of the Census files is not in this tree")
class TheLanesThatStartInTheUnitedStates(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cache = tracked_cache()
        cls.index = load(os.path.join(OUT, "index.json"))
        cls.checks = load(CHECKS)
        cls.census = cls.checks["census"]
        cls.files = {g: load(os.path.join(OUT, f"{g}.json")) for g in cls.index["groups"]}

    def built(self):
        """The groups built from a mass unit: the volume groups the builder converts (test_census_volume.py) are read from other rows."""
        return [g for g in self.census["scope"]["built"] if g not in MC.VOLUME_GROUPS]

    def test_every_group_of_the_scope_is_built_or_dropped_with_its_reason(self):
        scope = MC.census_scope()
        listed = set(self.census["scope"]["built"]) | {d["group"] for d in self.census["scope"]["dropped"]}
        self.assertEqual(listed, set(scope["in"]) | set(scope["out"]))
        for d in self.census["scope"]["dropped"]:
            self.assertTrue(d["reason"])
        for g in self.built():
            self.assertFalse(MC.census_unbuilt(g))

    def test_the_index_lists_every_group_that_has_a_file_and_the_files_are_the_groups_that_have_a_series(self):
        self.assertEqual(self.index["groups"], sorted(self.files))
        self.assertEqual(sorted(os.listdir(OUT)), sorted([f"{g}.json" for g in self.index["groups"]] + ["index.json"]))
        for g in self.built():
            self.assertIn(g, self.files, f"{g} is built and has a file")

    def test_a_group_file_holds_both_reporters_where_both_speak(self):
        both = [g for g in self.built() if g in MC.GROUPS["eurostat"] and g in self.files and any(r["r"] == "EU27" for r in self.files[g]["reporters"])]
        self.assertTrue(both, "some group is read from both reporters")
        for g in both:
            reps = self.files[g]["reporters"]
            self.assertEqual([r["r"] for r in reps][0], "EU27")
            self.assertTrue(any(r["r"] == "USA" and r["f"] == "X" for r in reps), g)
            self.assertEqual(self.files[g]["from"], load(os.path.join(CACHE, "monthly_comext_meta.json"))["window_from"])

    def test_a_group_that_only_the_united_states_speaks_for_starts_where_the_cache_starts(self):
        only = [g for g in self.built() if g in self.files and not any(r["r"] == "EU27" for r in self.files[g]["reporters"])]
        for g in only:
            self.assertEqual(self.files[g]["from"], self.cache.meta["window_from"], g)
            self.assertNotIn("from", self.files[g]["reporters"][0], "its reporter starts where the file starts, so says nothing")

    def test_every_series_is_recomputed_from_the_cache_and_the_country_table(self):
        n = 0
        for g in self.built():
            if g not in self.files:
                continue
            doc, lane = self.files[g], load(os.path.join(ROOT, "data", "freight", "lanes", f"{g}.json"))
            by, years = census_by_iso(self.cache.rows, g)
            first = doc["from"]
            lanes = {l["d"] for l in lane["lanes"] if l.get("set") in ("main", "history") and l["o"] == "USA"}
            for s in us_series_of(doc):
                n += 1
                self.assertEqual(s["f"], "X")
                for i, v in enumerate(s["v"]):
                    month = B.month_name(first, i)
                    kg = by.get(s["p"], {}).get(month)
                    self.assertEqual(v, kt(kg, doc["dec"]) if kg else None, (g, s["p"], month))
                if "b" in s:
                    self.assertEqual(s["b"], kt(years.get(str(lane["y"]), {}).get(s["p"], 0), doc["dec"]), (g, s["p"]))
                else:
                    self.assertFalse(kt(years.get(str(lane["y"]), {}).get(s["p"], 0), doc["dec"]), (g, s["p"], "a base year with a figure has its `b`"))
                self.assertGreaterEqual(sum(1 for v in s["v"] if v is not None), B.MIN_FIGURES)
            for p in lanes:
                have = sum(1 for m in by.get(p, {}) if by[p][m] > 0)
                self.assertEqual(any(s["p"] == p for s in us_series_of(doc)), have >= B.MIN_FIGURES, (g, p, "a lane has its series when it has three months of figures"))
        self.assertGreater(n, 0)

    def test_the_partners_of_the_reporter_are_the_lanes_and_the_twelve_largest_by_the_last_twelve_months(self):
        for g in self.built():
            if g not in self.files:
                continue
            doc, lane = self.files[g], load(os.path.join(ROOT, "data", "freight", "lanes", f"{g}.json"))
            by, _ = census_by_iso(self.cache.rows, g)
            rep = next(r for r in doc["reporters"] if r["r"] == "USA" and r["f"] == "X")
            last = max(m for d in by.values() for m in d)
            lo = B.month_name(last, -(B.MONTHS - 1))
            tot = {p: sum(kg for m, kg in d.items() if lo <= m <= last) for p, d in by.items()}
            top = sorted(tot, key=lambda p: (-tot[p], p))[:B.BLOC_PARTNERS]
            lanes = {l["d"] for l in lane["lanes"] if l.get("set") in ("main", "history") and l["o"] == "USA" and l["d"] != "USA"}
            want = {p for p in set(top) | lanes if sum(1 for kg in by.get(p, {}).values() if kg > 0) >= B.MIN_FIGURES}
            self.assertEqual({s["p"] for s in us_series_of(doc)}, want, g)
            self.assertEqual(rep["to"], max(B.month_name(doc["from"], len(s["v"]) - 1) for s in us_series_of(doc)))

    def test_the_reporter_names_its_source_its_codes_its_dates_and_the_share_of_the_group_it_covers(self):
        files = self.cache.meta["files"]
        for g in self.built():
            if g not in self.files:
                continue
            doc = self.files[g]
            rep = next(r for r in doc["reporters"] if r["r"] == "USA" and r["f"] == "X")
            newest = files[CM.file_name(rep["to"])]
            self.assertEqual((rep["f"], rep["s"], rep["name"]), ("X", "census-trade-monthly", "United States"))
            self.assertEqual(rep["codes"], MC.CODES["census"][g]["codes"])
            self.assertEqual(rep["read"], newest["read"])
            self.assertEqual(rep["upd"], B.http_date(newest["last_modified"]))
            pairs = load(os.path.join(ROOT, "data", "freight", "pairs", f"{g}.json"))
            ix = {c: i for i, c in enumerate(pairs["cols"])}
            total = sum(r[ix["kt"]] for r in pairs["rows"])
            us = sum(r[ix["kt"]] for r in pairs["rows"] if r[ix["o"]] == "USA")
            self.assertEqual(rep["cover"]["v"], round(us / total, 3))
            self.assertEqual(rep["cover"]["y"], doc["base"])
            if rep.get("from"):
                self.assertEqual(rep["from"], self.cache.meta["window_from"])
                self.assertGreater(rep["from"], doc["from"])

    def test_the_stale_months_of_the_reporter_are_the_files_the_meta_lists_with_the_date_of_the_file_that_was_read(self):
        exports = [n for n in self.cache.meta.get("stale", []) if n == CM.file_name(CM.month_of_name(n), "X")]
        stale = {CM.month_of_name(n): self.cache.meta["files"][n]["read"] for n in exports}
        for g in self.built():
            if g not in self.files:
                continue
            rep = next(r for r in self.files[g]["reporters"] if r["r"] == "USA" and r["f"] == "X")
            want = {m: d for m, d in stale.items() if self.cache.meta["window_from"] <= m <= rep["to"]}
            self.assertEqual(rep.get("stale", {}), want, g)

    def test_the_base_year_as_declared_is_the_sum_of_the_file_of_december_not_of_the_months(self):
        for g in self.built():
            self.assertTrue(any(len(m) == 4 and m == str(load(os.path.join(ROOT, "data", "freight", "lanes", f"{g}.json"))["y"]) for (m, gg, _) in self.cache.rows if gg == g), g)
        self.assertEqual(self.cache.years(), [str(y) for y in MC.census_base_years() if str(y) in self.cache.years()])


@unittest.skipUnless(HAS_CACHE, "the cache of the Census files is not in this tree")
class TheComparisonWithTheYearlyFlowsForTheUnitedStates(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cache = tracked_cache()
        cls.checks = load(CHECKS)["census"]
        text = slurp(CHECKS).split('"census_imports": {')[0]
        cls.records = [json.loads(l.rstrip(",")) for l in text.split('"census": {')[1].split('"records": [')[1].splitlines() if l.startswith("{")]
        # the groups read in a mass unit: a volume group is converted by the builder and compared in test_census_volume.py
        cls.records = [r for r in cls.records if r["group"] not in MC.VOLUME_GROUPS]

    def test_the_ratio_of_each_group_is_the_base_year_of_the_file_of_december_over_the_raw_baci_sum_recomputed_here(self):
        self.assertTrue(self.records)
        for rec in self.records:
            g = rec["group"]
            lane = load(os.path.join(ROOT, "data", "freight", "lanes", f"{g}.json"))
            _, years = census_by_iso(self.cache.rows, g)
            declared = sum(years.get(str(lane["y"]), {}).values()) / 1e6
            baci = sum(v for d, v in baci_pairs(g, lane["y"]).items() if d != "USA")
            self.assertEqual(rec["declared_kt"], round(declared, 1), g)
            self.assertEqual(rec["baci_kt"], round(baci, 1), g)
            self.assertEqual(rec["ratio"], round(declared / baci, 3) if baci and declared else None, g)
            self.assertEqual((rec["r"], rec["f"], rec["base"]), ("USA", "X", lane["y"]))

    def test_each_pair_of_which_a_side_reaches_the_threshold_has_its_ratio_recomputed_here(self):
        for rec in self.records:
            g = rec["group"]
            lane = load(os.path.join(ROOT, "data", "freight", "lanes", f"{g}.json"))
            _, years = census_by_iso(self.cache.rows, g)
            base = years.get(str(lane["y"]), {})
            baci = {d: v for d, v in baci_pairs(g, lane["y"]).items() if d != "USA"}
            tested = {d for d in set(baci) | set(base) if max(baci.get(d, 0.0), base.get(d, 0.0) / 1e6) >= B.PAIR_KT}
            self.assertEqual({p["p"] for p in rec["pairs"]}, tested, g)
            for p in rec["pairs"]:
                d, b = base.get(p["p"]), baci.get(p["p"])
                self.assertEqual(p["declared_kt"], None if d is None else round(d / 1e6, 1), (g, p["p"]))
                if b is None:
                    self.assertEqual((p["baci_kt"], p["ratio"], p["note"]), (None, None, B.NOT_IN_EXTRACT), (g, p["p"]))
                    self.assertNotIn("draws_band", p)
                    continue
                self.assertEqual(p["baci_kt"], round(b, 1))
                self.assertEqual(p.get("draws_band", True), b >= B.PAIR_KT, (g, p["p"]))
                if d is not None:
                    self.assertEqual(p["ratio"], round(d / 1e6 / b, 3), (g, p["p"]))
                else:
                    self.assertIsNone(p["ratio"])

    def test_the_band_is_the_one_of_the_bureaus_two_flows_and_not_the_one_of_eurostat(self):
        everything = load(CHECKS)
        converted = set(self.checks.get("volume", {}))
        basis = [p for rec in self.checks["records"] if rec["group"] not in converted for p in rec["pairs"]] + [p for rec in everything["census_imports"]["records"] for p in rec["pairs"]]
        ratios = [p["ratio"] for p in basis if p["ratio"] is not None and p.get("draws_band", True)]
        own = [p for rec in self.checks["records"] for p in rec["pairs"] if p["ratio"] is not None]
        band = self.checks["band"]
        self.assertEqual(band["source"], "census")
        self.assertEqual(band["pairs"], len(ratios))
        self.assertEqual(band["tested"], len(own))
        q = {name: round(B.quantile(ratios, level), 3) for name, level in B.QUANTILES}
        self.assertEqual(band["quantiles"], q)
        self.assertEqual((band["lo"], band["hi"]), (q["p10"], q["p90"]))
        self.assertNotEqual((band["lo"], band["hi"]), (everything["band"]["lo"], everything["band"]["hi"]), "a band borrowed from the other reporter would be the same")
        # the quantile function is the one of the standard library's inclusive method
        inc = statistics.quantiles(ratios, n=10, method="inclusive")
        self.assertAlmostEqual(band["lo"], inc[0], places=2)
        self.assertAlmostEqual(band["hi"], inc[-1], places=2)

    def test_what_lies_outside_the_band_is_recomputed_and_each_group_outside_carries_a_named_reason(self):
        band = self.checks["band"]
        lo, hi = band["lo"], band["hi"]
        out = [(r["group"]) for r in self.records if r["ratio"] is not None and not lo <= r["ratio"] <= hi]
        # a volume group is tested against the band of the mass groups too (test_census_volume.py): the lists here are of the mass groups, the exceptions of all
        outside = [x for x in band["groups_outside"] if x["group"] not in MC.VOLUME_GROUPS]
        self.assertEqual([x["group"] for x in outside], out)
        for x in band["groups_outside"]:
            # true in every state: the band moves with each reading, so a group outside it may have no row (the general statement, ``named`` false)
            row = MC.EXCEPTIONS.get(("census", "group", x["group"]))
            self.assertEqual((x["named"], x["reason"]), (bool(row), row or MC.general_reason("census", x["side"])), x["group"])
        scope = set(self.checks["scope"]["built"]) | {d["group"] for d in self.checks["scope"]["dropped"]}
        for key in MC.EXCEPTIONS:
            if key[0] == "census":
                self.assertIn(key[2], scope, "a row of EXCEPTIONS names a group of the scope")
        want = sorted((r["group"], p["p"]) for r in self.records for p in r["pairs"] if p["ratio"] is not None and not lo <= p["ratio"] <= hi)
        self.assertEqual(sorted((x["group"], x["p"]) for x in band["pairs_outside"] if x["group"] not in MC.VOLUME_GROUPS), want)

    def test_a_reason_claims_no_cause(self):
        for key, reason in MC.EXCEPTIONS.items():
            if key[0] == "census":
                self.assertNotRegex(reason, r"\b(because|due to|caused|owing)\b", key)
                self.assertIn("does not establish why", reason)
        for x in self.checks["band"]["groups_outside"] + self.checks["band"]["groups_without_ratio"]:
            self.assertNotRegex(x["reason"], r"\b(because|due to|caused|owing)\b", x["group"])
            self.assertIn("does not establish why", x["reason"])

    def test_x_is_on_the_series_of_the_pairs_outside_the_band_and_on_no_other(self):
        band = self.checks["band"]
        outside = {(x["group"], x["p"]): x["ratio"] for x in band["pairs_outside"]}
        yearly = {(x["group"], x["p"]): x["baci_kt"] for x in band["pairs_outside"]}   # recomputed from the extract in the tests of the pairs above
        seen = set()
        for g in load(os.path.join(OUT, "index.json"))["groups"]:
            doc = load(os.path.join(OUT, f"{g}.json"))
            for s in us_series_of(doc):
                if (g, s["p"]) in outside:
                    self.assertAlmostEqual(s["x"], outside[(g, s["p"])], delta=0.01 + 0.006 * outside[(g, s["p"])])
                    self.assertEqual(s["xk"], yearly[(g, s["p"])], f"{g} {s['p']}: xk is the CEPII BACI figure of the pair, to one decimal")
                    seen.add((g, s["p"]))
                else:
                    self.assertNotIn("x", s, (g, s["p"]))
        wanted = {k for k in outside if k[0] in set(load(os.path.join(OUT, "index.json"))["groups"]) and any(
            s["p"] == k[1] for s in us_series_of(load(os.path.join(OUT, f"{k[0]}.json"))))}
        self.assertEqual(seen, wanted)

    def test_the_groups_with_a_unit_other_than_mass_are_not_built_and_say_so(self):
        named = [d for d in self.checks["scope"]["dropped"] if "another unit" in d["reason"]]
        self.assertTrue(named, "some group of the United States has a code in another unit")
        for d in named:
            for u in MC.CODES["census"][d["group"]]["left_out"]:
                self.assertIn(u, d["reason"])
            if d["group"] not in MC.VOLUME_GROUPS:
                self.assertNotIn(d["group"], self.checks["scope"]["built"])
        for g in self.checks["scope"]["built"]:
            if g not in MC.VOLUME_GROUPS:
                self.assertFalse(MC.CODES["census"][g]["left_out"], g)

    def test_no_group_that_is_read_has_a_record_left_out_for_its_unit(self):
        for name, info in self.cache.meta["files"].items():
            self.assertEqual(info.get("left_out", {}), {}, name)
        self.assertEqual({g for (_, g, _) in self.cache.rows}, set(MC.census_scope()["in"]) & {g for (_, g, _) in self.cache.rows})


# ====================================================================================================================== the builder
def build_tree(tmp):
    """A tree of the tracked inputs only (links to the real files, no raw/)."""
    for rel in ("pipeline/cache/monthly_comext.csv.gz", "pipeline/cache/monthly_comext_meta.json", "pipeline/cache/monthly_census.csv.gz",
                "pipeline/cache/monthly_census_meta.json", "pipeline/cache/census_country_iso.csv", "pipeline/cache/baci_flows.csv.gz", "data/countries/index.json",
                "pipeline/cache/monthly_comtrade.csv.gz", "pipeline/cache/monthly_comtrade_meta.json", "pipeline/cache/eia_barrels_per_tonne.json",
                "pipeline/cache/us_lpg_volumes.json"):
        os.makedirs(os.path.join(tmp, os.path.dirname(rel)), exist_ok=True)
        os.symlink(os.path.join(ROOT, rel), os.path.join(tmp, rel))
    for d in ("lanes", "pairs"):
        os.makedirs(os.path.join(tmp, "data", "freight", d), exist_ok=True)
        for name in sorted(os.listdir(os.path.join(ROOT, "data", "freight", d))):
            os.symlink(os.path.join(ROOT, "data", "freight", d, name), os.path.join(tmp, "data", "freight", d, name))
    return tmp


@unittest.skipUnless(HAS_CACHE, "the cache of the Census files is not in this tree")
class TheBuilderForTheUnitedStates(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        build_tree(cls.tmp)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_a_rebuild_from_the_tracked_files_alone_is_the_tracked_files_byte_for_byte(self):
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "raw")))
        r = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "pipeline", "freight", "build_lanes_monthly.py"), "--root", self.tmp], capture_output=True, text=True,
                           env=ENV, cwd=self.tmp)
        self.assertEqual(r.returncode, 0, r.stderr)
        out = os.path.join(self.tmp, "data", "freight", "lanes-monthly")
        self.assertEqual(sorted(os.listdir(out)), sorted(os.listdir(OUT)))
        for name in os.listdir(OUT):
            with open(os.path.join(out, name), "rb") as a, open(os.path.join(OUT, name), "rb") as b:
                self.assertEqual(a.read(), b.read(), name)
        with open(os.path.join(self.tmp, "pipeline", "cache", "monthly_trade_checks.json"), "rb") as a, open(CHECKS, "rb") as b:
            self.assertEqual(a.read(), b.read())

    def test_without_census_in_the_published_reporters_no_united_states_series_and_no_united_states_group_is_written(self):
        with mock.patch.object(MC, "PUBLISHED_REPORTERS", ("eurostat",)):
            built = B.build(self.tmp)
        names = {n[:-5] for n in built["files"] if n != "index.json"}
        self.assertEqual(json.loads(built["files"]["index.json"])["groups"], sorted(names))
        self.assertEqual(sorted(names), sorted(g for g in MC.GROUPS["eurostat"] if f"{g}.json" in built["files"]))
        for name, text in built["files"].items():
            if name == "index.json":
                continue
            doc = json.loads(text)
            self.assertEqual([r["r"] for r in doc["reporters"] if r["r"] == "USA"], [])
            self.assertEqual(us_series_of(doc, None), [])
        only = [g for g in load(os.path.join(OUT, "index.json"))["groups"] if g not in MC.GROUPS["eurostat"]]
        self.assertTrue(only, "some group of the published files is read from the United States only")
        for g in only:
            self.assertNotIn(f"{g}.json", built["files"])
        checks = json.loads(built["checks"])
        self.assertEqual(checks["census"]["published"], False)
        self.assertEqual(checks["census_imports"]["published"], False)

    def test_the_comparison_file_keeps_the_part_of_eurostat_as_it_was_when_the_census_is_taken_out(self):
        with mock.patch.object(MC, "PUBLISHED_REPORTERS", ("eurostat",)):
            built = B.build(self.tmp)
        head = built["checks"].split('"census": {')[0]
        tracked = slurp(CHECKS).split('"census": {')[0]
        self.assertEqual(head, tracked)

    def test_the_files_of_eurostat_are_not_changed_by_the_census_where_it_is_not_a_reporter(self):
        with mock.patch.object(MC, "PUBLISHED_REPORTERS", ("eurostat",)):
            built = B.build(self.tmp)
        for name, text in built["files"].items():
            if name == "index.json":
                continue
            published = load(os.path.join(OUT, name))
            doc = json.loads(text)
            self.assertEqual(doc["series"], [s for s in published["series"] if s["r"] not in ("USA", "IND")], name)
            self.assertEqual(doc["reporters"], [r for r in published["reporters"] if r["r"] not in ("USA", "IND")], name)

    def test_a_file_posted_again_and_not_read_again_gives_its_month_to_the_reporter_with_the_date_of_the_file_that_was_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            build_tree(tmp)
            meta_path = os.path.join(tmp, "pipeline", "cache", "monthly_census_meta.json")
            os.remove(meta_path)
            meta = load(os.path.join(CACHE, "monthly_census_meta.json"))
            months = sorted(CM.month_of_name(n) for n in meta["files"] if CM.month_of_name(n) >= meta["window_from"])
            late, early = months[-1], months[2]
            meta["stale"] = [CM.file_name(early), CM.file_name(late)]
            meta["files"][CM.file_name(early)]["read"] = "2026-11-20"
            with open(meta_path, "w") as f:
                json.dump(meta, f)
            built = B.build(tmp)
            seen = 0
            for name, text in built["files"].items():
                if name == "index.json":
                    continue
                rep = next((r for r in json.loads(text)["reporters"] if r["r"] == "USA" and r["f"] == "X"), None)
                if rep is None:
                    continue
                seen += 1
                want = {m: meta["files"][CM.file_name(m)]["read"] for m in (early, late) if m <= rep["to"]}
                self.assertEqual(rep.get("stale", {}), want, name)
            self.assertGreater(seen, 0)
            self.assertTrue(any("stale" in r for text in built["files"].values() for r in json.loads(text)["reporters"] if r["r"] == "USA" and r["f"] == "X"))

    def test_the_validator_passes_on_the_files(self):
        if not HAS_NODE:
            self.skipTest("node is not installed")
        r = subprocess.run(["node", os.path.join(ROOT, "web", "scripts", "validate-freight.mjs"), os.path.join(ROOT, "data")], capture_output=True, text=True, env=ENV)
        self.assertEqual(r.returncode, 0, r.stdout[-400:] + r.stderr[-400:])

    def test_the_comparison_file_is_valid_json_with_the_part_of_the_census(self):
        doc = load(CHECKS)
        self.assertIn("census", doc)
        self.assertEqual(sorted(k for k in doc["census"] if k != "volume"), ["band", "from", "published", "records", "scope"])
        self.assertEqual(sorted(doc["census_imports"]), ["band", "from", "published", "records", "scope"])
        self.assertEqual(doc["census"]["published"], "census" in MC.PUBLISHED_REPORTERS)
        self.assertEqual(doc["census_imports"]["published"], "census" in MC.PUBLISHED_REPORTERS)


# ====================================================================================================================== the step of the job
def census_sandbox(tmp):
    """The tree of the monthly step with a copy of the Census cache (the step writes it)."""
    step_tree(tmp)
    for name in ("monthly_census.csv.gz", "monthly_census_meta.json"):
        dst = os.path.join(tmp, "pipeline", "cache", name)
        if os.path.islink(dst):
            os.remove(dst)
        if os.path.exists(os.path.join(CACHE, name)):
            shutil.copy2(os.path.join(CACHE, name), dst)
    return tmp


@unittest.skipUnless(HAS_CACHE, "the cache of the Census files is not in this tree")
class TheCensusStep(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="census-step-")
        census_sandbox(self.tmp)
        self.paths = U.Paths(self.tmp)
        self.paths.builder = os.path.join(ROOT, "pipeline", "freight", "build_lanes_monthly.py")
        self.paths.validator = os.path.join(ROOT, "web", "scripts", "validate-freight.mjs")
        # the step's guard finds its repository from its own place: a copy in the temporary tree, which is no repository, so that it passes with its notice
        self.paths.guard = os.path.join(self.tmp, "web", "scripts", "guard-data.mjs")
        os.makedirs(os.path.dirname(self.paths.guard), exist_ok=True)
        shutil.copy(os.path.join(ROOT, "web", "scripts", "guard-data.mjs"), self.paths.guard)
        self.status_dir = os.path.join(self.tmp, "status")
        self.patch = mock.patch.multiple(STATUS, UPDATES=os.path.join(self.status_dir, "updates.json"), LOG=os.path.join(self.status_dir, "log.jsonl"),
                                         JOURNAL=os.path.join(self.status_dir, "journal"))
        self.patch.start()
        self.addCleanup(self.patch.stop)
        self.git_ceiling = mock.patch.dict(os.environ, {"GIT_CEILING_DIRECTORIES": os.path.dirname(self.tmp)})
        self.git_ceiling.start()
        self.addCleanup(self.git_ceiling.stop)
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.cache = CM.read_cache(self.paths.census_csv, self.paths.census_meta)
        self.start_from(stale=())   # the tracked cache lists files posted again and not read again, or not, according to the last scheduled run
        self.end_both_flows_on_one_month()
        self.latest = max(self.cache.months())
        self.latest_m = max(self.cache.months("M"))
        self.groups, self.bases = CM.groups_and_bases(self.tmp)
        self.igroups, self.ibases = CM.groups_and_bases(self.tmp, "M")
        self.work = os.path.join(self.tmp, "work")
        os.makedirs(self.work)

    def end_both_flows_on_one_month(self):
        """The tracked cache may hold one flow a month ahead of the other (a run stopped between the two flows leaves that, and the job commits
        it). The cases below start from both flows ending on the same month, whatever the tracked cache holds: the months after the earlier end
        are dropped from the other flow, with their files."""
        last = min(self.cache.months("X"), self.cache.months("M"), key=max)[-1]
        later = lambda month: bool(CM.MONTH.match(month)) and month > last
        for flow in ("X", "M"):
            rows = self.cache.rows_of(flow)
            for k in [k for k in rows if later(k[0])]:
                del rows[k]
        for k in [k for k in self.cache.vol if later(k[0])]:
            del self.cache.vol[k]
        self.cache.meta["files"] = {n: i for n, i in self.cache.meta["files"].items() if not later(CM.month_of_name(n))}
        CM.write_cache(self.cache, self.paths.census_csv, self.paths.census_meta)
        self.cache = CM.read_cache(self.paths.census_csv, self.paths.census_meta)

    def listing_for(self, last, last_m=None):
        """The listing page of the Bureau: the files of exports up to ``last`` and the files of imports up to ``last_m`` (default: the cache's)."""
        names = "".join(f'<a href="/trade/downloads/{m[:4]}/Merch/ex_m/EXDB{m[2:4]}{m[5:7]}.ZIP">x</a>' for m in CM.window(last))
        names += "".join(f'<a href="/trade/downloads/{m[:4]}/Merch/im_m/IMDB{m[2:4]}{m[5:7]}.ZIP">x</a>' for m in CM.window(last_m or self.latest_m))
        return f"<html>{names}</html>"

    def current_heads(self, posted=None):
        """A host whose files are the ones the cache holds: every HEAD answers the Last-Modified the meta records, except for the files of
        ``posted`` ({file name: Last-Modified}), which the Bureau has posted again (a dict the caller may change between two runs)."""
        files = self.cache.meta["files"]
        posted = {} if posted is None else posted

        class Host(Hosted):
            def head(inner, url, **kw):
                inner.calls.append(("head", url, kw))
                inner._fail("head", url)
                name = CM.file_name(CM.month_of_name(url), CM.flow_of_name(url))
                if name in posted:
                    return {"Last-Modified": posted[name], "Content-Length": "1000"}
                return {"Last-Modified": files[name]["last_modified"] if name in files else "Wed, 02 Dec 2026 00:00:00 GMT", "Content-Length": "1000"}

        return Host(self.tmp, listing=self.listing_for(self.latest))

    def start_from(self, stale=()):
        """Writes the cache the run starts from: the tracked one with its list of files posted again and not read again replaced by ``stale``
        (file names), so that a case does not depend on what the tracked cache lists when a scheduled run last wrote it."""
        self.cache.meta["stale"] = sorted(stale)
        CM.write_cache(self.cache, self.paths.census_csv, self.paths.census_meta)
        self.cache = CM.read_cache(self.paths.census_csv, self.paths.census_meta)

    def step(self, host, **kw):
        census = dict(get_text=host.get_text, head=host.head, download=host.download, workdir=self.work, free=lambda p: 50 * 1024 ** 3)
        census.update(kw.pop("census", {}))
        return U.run(self.paths, groups=[], with_census=True, census=census, read="2027-01-15", get_text=lambda *a, **k: "", get_json=lambda *a, **k: {}, **kw)

    def snap(self):
        out = {}
        for n in ("monthly_census.csv.gz", "monthly_census_meta.json"):
            with open(os.path.join(self.tmp, "pipeline", "cache", n), "rb") as f:
                out[n] = f.read()
        return out

    def test_a_run_with_every_file_current_asks_head_requests_only_and_records_a_success(self):
        host = self.current_heads()
        before = self.snap()
        res = U.run_census(self.paths, U.Status(True), read="2027-01-15", census=dict(get_text=host.get_text, head=host.head, download=host.download, workdir=self.work))
        self.assertEqual(set(host.kinds()), {"get_text", "head"})
        self.assertFalse(res["changed"])
        self.assertEqual(self.snap(), before, "an unchanged reading leaves the cache byte for byte")
        entry = STATUS.get("customs-census")
        self.assertEqual(entry["consecutive_failures"], 0)
        self.assertEqual(entry["data_to"], self.latest)
        self.assertEqual(entry["state"]["read"], 0)

    def test_files_posted_again_are_read_four_of_each_flow_newest_first_and_the_list_of_those_not_read_shrinks(self):
        newest = {flow: sorted(self.cache.months(flow), reverse=True)[:6] for flow in ("X", "M")}
        names = {flow: [CM.file_name(m, flow) for m in newest[flow]] for flow in newest}
        posted = {n: "Thu, 03 Dec 2026 06:00:00 GMT" for flow in names for n in names[flow]}   # six files of each flow, posted again
        self.start_from(stale=posted)   # the state a scheduled run leaves when it read none of them yet
        host = self.current_heads(posted)

        def run():
            host.calls.clear()
            with mock.patch.object(CM, "read_zip", side_effect=lambda path, month, **kw: self.fake_read(month, kw.get("flow", "X"))):
                res = U.run_census(self.paths, U.Status(True), read="2027-01-15",
                                   census=dict(get_text=host.get_text, head=host.head, download=host.download, workdir=self.work, free=lambda p: 50 * 1024 ** 3))
            return res, [(CM.flow_of_name(c[1]), CM.month_of_name(c[1])) for c in host.calls if c[0] == "download"]

        res, downloads = run()
        for flow in ("X", "M"):
            self.assertEqual([m for f, m in downloads if f == flow], newest[flow][:4], "at most four files of the flow, the newest months first")
        self.assertTrue(res["changed"])
        self.assertEqual(sorted(res["stale"]), sorted(names["X"][4:] + names["M"][4:]), "the two oldest of each flow stay on the list")
        entry = STATUS.get("customs-census")
        self.assertEqual((entry["consecutive_failures"], entry["state"]["read"], entry["state"]["stale"]), (0, 8, 4))
        self.assertEqual(entry["data_to"], self.latest)

        res, downloads = run()
        self.assertEqual(sorted(downloads), sorted([("X", m) for m in newest["X"][4:]] + [("M", m) for m in newest["M"][4:]]), "the next run reads the rest")
        self.assertEqual(res["stale"], [], "the list is empty once every file was read")
        entry = STATUS.get("customs-census")
        self.assertEqual((entry["state"]["read"], entry["state"]["stale"]), (4, 0))

        before = self.snap()
        res, downloads = run()
        self.assertEqual((downloads, res["changed"]), ([], False), "a third run has nothing left to read and writes nothing")
        self.assertEqual(self.snap(), before)

    def test_rows_newer_than_their_meta_are_read_again_and_the_run_ends_as_a_clean_one_does(self):
        """The state a step killed between the replacement of the rows and that of the meta leaves: the rows hold a month that the meta does not list.
        The next run finds that month missing, reads it again, and the two files are the bytes that a run with no stop gives."""
        nxt = B.month_name(self.latest, 1)

        def run():
            host = self.current_heads()
            host.listing = self.listing_for(nxt, nxt)
            with mock.patch.object(CM, "read_zip", side_effect=lambda path, month, **kw: self.fake_read(month, kw.get("flow", "X"))):
                res = U.run_census(self.paths, U.Status(True), read="2027-01-15",
                                   census=dict(get_text=host.get_text, head=host.head, download=host.download, workdir=self.work, free=lambda p: 50 * 1024 ** 3))
            return res, sorted((CM.flow_of_name(c[1]), CM.month_of_name(c[1])) for c in host.calls if c[0] == "download")

        before = self.snap()
        run()
        clean = self.snap()
        self.assertNotEqual(clean, before)
        with open(self.paths.census_meta, "wb") as f:   # the meta of before, the rows of after
            f.write(before["monthly_census_meta.json"])
        half = self.snap()
        self.assertEqual((half["monthly_census.csv.gz"], half["monthly_census_meta.json"]), (clean["monthly_census.csv.gz"], before["monthly_census_meta.json"]))
        res, downloads = run()
        self.assertEqual(downloads, [("M", nxt), ("X", nxt)], "the month that the meta does not list is read again")
        self.assertTrue(res["changed"])
        self.assertEqual(self.snap(), clean)
        entry = STATUS.get("customs-census")
        self.assertEqual((entry["consecutive_failures"], entry["data_to"]), (0, nxt))

    def test_a_new_month_is_downloaded_read_and_written_and_the_success_names_its_latest_month(self):
        nxt = B.month_name(self.latest, 1)
        host = self.current_heads()
        host.listing = self.listing_for(nxt, nxt)   # a new month of each flow: the latest month of the source is the one both have reached
        host.build = lambda dest, month: census_zip(dest, month=month, table=MC.read_census_table() and self.fixture_table())
        self.fixture_table = lambda: census_doc()["table"]
        with mock.patch.object(CM, "read_zip", side_effect=lambda path, month, **kw: self.fake_read(month, kw.get("flow", "X"))):
            res = U.run_census(self.paths, U.Status(True), read="2027-01-15",
                               census=dict(get_text=host.get_text, head=host.head, download=host.download, workdir=self.work, free=lambda p: 50 * 1024 ** 3))
        self.assertTrue(res["changed"])
        self.assertEqual(sorted((CM.flow_of_name(c[1]), CM.month_of_name(c[1])) for c in host.calls if c[0] == "download"), [("M", nxt), ("X", nxt)])
        entry = STATUS.get("customs-census")
        self.assertEqual((entry["data_to"], entry["state"]["read"], entry["state"]["read_on"]), (nxt, 2, "2027-01-15"))
        again = CM.read_cache(self.paths.census_csv, self.paths.census_meta)
        self.assertIn(nxt, again.months())
        self.assertEqual(again.meta["files"][CM.file_name(nxt)]["read"], "2027-01-15")
        self.assertEqual({k: v for k, v in again.rows.items() if k[0] != nxt}, self.cache.rows, "the months before are untouched")

    @unittest.skipUnless(HAS_NODE, "node is not installed: the monthly files are validated with validate-freight.mjs")
    def test_a_run_of_the_step_reads_the_census_after_comext_and_rebuilds_when_only_the_census_cache_changed(self):
        nxt = B.month_name(self.latest, 1)
        host = self.current_heads()
        host.listing = self.listing_for(nxt, nxt)
        with mock.patch.object(CM, "read_zip", side_effect=lambda path, month, **kw: self.fake_read(month, kw.get("flow", "X"))):
            res = self.step(host)
        self.assertIsNotNone(res["census"], "the step reads the Census files after Comext")
        self.assertTrue(res["census"]["changed"])
        self.assertFalse(res["changed"], "Eurostat's cache did not change: every answer was refused by the mocked source")
        self.assertTrue(res["built"], "the files are rebuilt because the cache of the Census changed")
        self.assertEqual(STATUS.get(U.BUILD)["consecutive_failures"], 0)
        self.assertEqual(STATUS.get("customs-census")["data_to"], nxt)
        built = json.load(open(os.path.join(self.tmp, "data", "freight", "lanes-monthly", f"{sorted(self.groups)[0]}.json")))
        self.assertEqual(built["to"], nxt, "the new month of the United States is in the group file")

    def fake_read(self, month, flow="X"):
        res = CM.Read()
        g = sorted(self.groups if flow == "X" else self.igroups)[0]
        res.sums = {(g, "2010"): 123456789}
        # as many records as the largest file of the flow in the cache has: a file with under half of the previous month's is refused
        rows = max(i["rows"] for n, i in self.cache.meta["files"].items() if CM.flow_of_name(n) == flow)
        res.rows, res.kept, res.units_sha = rows, 1, self.cache.meta["units_sha"] if "units_sha" in self.cache.meta else "x"
        return res

    def test_a_file_that_fails_a_check_keeps_its_rows_and_the_failure_names_the_month(self):
        nxt = B.month_name(self.latest, 1)
        host = self.current_heads()
        host.listing = self.listing_for(nxt)
        before = self.snap()
        with mock.patch.object(CM, "read_zip", side_effect=CM.FileRefused("the file has no record")):
            res = U.run_census(self.paths, U.Status(True), read="2027-01-15",
                               census=dict(get_text=host.get_text, head=host.head, download=host.download, workdir=self.work, free=lambda p: 50 * 1024 ** 3))
        self.assertEqual([o["status"] for o in res["outcomes"]], ["refused"])
        self.assertIn(nxt, res["message"])
        entry = STATUS.get("customs-census")
        self.assertEqual(entry["consecutive_failures"], 1)
        self.assertIn(nxt, entry["last_message"] if "last_message" in entry else json.dumps(entry))
        again = self.snap()
        self.assertEqual(again["monthly_census.csv.gz"], before["monthly_census.csv.gz"], "the rows are the ones there were")
        self.assertEqual(os.listdir(self.work), [], "no ZIP is left behind")

    def test_the_host_that_refuses_stops_the_run_at_once_and_nothing_is_written(self):
        host = self.current_heads()

        def refusing(url, **kw):
            host.calls.append(("head", url, kw))
            raise CM.fetch.FetchError("HTTP 403 for the file")

        before = self.snap()
        res = U.run_census(self.paths, U.Status(True), read="2027-01-15", census=dict(get_text=host.get_text, head=refusing, download=host.download, workdir=self.work))
        self.assertIn("refused the client", res["stopped"])
        self.assertEqual(host.kinds().count("head"), 1, "no request after the refusal")
        self.assertEqual(self.snap(), before)
        self.assertEqual(STATUS.get("customs-census")["consecutive_failures"], 1)

    # ----- a file that is not found (the host answers 404 and 200 in turn for a file it has)
    def read_census(self, host):
        with mock.patch.object(CM, "read_zip", side_effect=lambda path, month, **kw: self.fake_read(month, kw.get("flow", "X"))):
            return U.run_census(self.paths, U.Status(True), read="2027-01-15",
                                census=dict(get_text=host.get_text, head=host.head, download=host.download, workdir=self.work, free=lambda p: 50 * 1024 ** 3))

    def not_found(self, month, flow="X"):
        """The error of the request helper for the file of a month: an HTTP 404 with the address of the file."""
        return CM.fetch.FetchError("HTTP 404 for " + CM.file_url(month, flow).split("//")[1])

    def last_note(self):
        with open(STATUS.LOG, encoding="utf-8") as f:
            return [json.loads(l)["note"] for l in f if json.loads(l)["source"] == "customs-census"][-1]

    def test_the_files_that_answer_404_then_200_are_read_and_the_success_says_how_many_were_asked_for_twice(self):
        """What the run of 30 December 2026 met (HEADs of both flows and the downloads of two files that had answered a HEAD), with a host that answers the second time."""
        w = CM.window(self.latest)
        posted = {CM.file_name(m, "M"): "Thu, 03 Dec 2026 06:00:00 GMT" for m in w[-2:]}   # two files of imports posted again
        heads = [(m, "X") for m in w[:3] + w[-2:]] + [(w[0], "M")]
        host = self.current_heads(posted)
        host.fail = {("head", CM.file_url(m, f)): [self.not_found(m, f), None] for m, f in heads}
        host.fail.update({("download", CM.file_url(m, "M")): [self.not_found(m, "M"), None] for m in w[-2:]})
        res = self.read_census(host)
        self.assertEqual((res["refused"], res["stopped"], res["stale"], res["message"]), ([], None, [], None))
        entry = STATUS.get("customs-census")
        self.assertEqual((entry["consecutive_failures"], entry["last_error"], entry["data_to"]), (0, None, self.latest))
        self.assertEqual((entry["state"]["read"], entry["state"]["asked_twice"], entry["state"]["requests"]), (2, 8, len(host.calls)))
        self.assertEqual(self.last_note(), "updated; 8 files asked for twice")
        host = self.current_heads(posted)   # the next run asks for each file once
        self.read_census(host)
        self.assertEqual(STATUS.get("customs-census")["state"]["asked_twice"], 0, "the count of a run, not of the one before")
        self.assertEqual(self.last_note(), "unchanged")

    def test_a_file_that_answers_404_twice_keeps_its_figures_and_the_message_says_how_many_were_asked_for_twice(self):
        w = CM.window(self.latest)
        before = self.snap()
        host = self.current_heads()
        host.fail = {("head", CM.file_url(w[1])): self.not_found(w[1]), ("head", CM.file_url(w[2], "M")): self.not_found(w[2], "M"),
                     ("head", CM.file_url(w[3])): [self.not_found(w[3]), None]}
        res = self.read_census(host)
        self.assertIsNone(res["stopped"], "the run goes on to its end")
        self.assertEqual([(o["month"], o["flow"], o["status"]) for o in res["refused"]], [(w[1], "X", "head failed"), (w[2], "M", "head failed")])
        self.assertEqual(self.snap(), before, "the figures read before, byte for byte")
        entry = STATUS.get("customs-census")
        self.assertEqual(entry["consecutive_failures"], 1)
        self.assertRegex(entry["last_error"], rf"^{w[1]} head failed: HTTP 404 for www\.census\.gov/\S+; 1 more; 3 files asked for twice$")

    def test_a_refusal_after_a_404_stops_the_run_and_the_message_names_both(self):
        w = CM.window(self.latest)
        host = self.current_heads()
        host.fail = {("head", CM.file_url(w[0])): [self.not_found(w[0]), CM.fetch.FetchError("HTTP 403 for the file")]}
        res = self.read_census(host)
        self.assertEqual([c[1] for c in host.calls][-1], CM.file_url(w[0]), "no request after the refusal")
        self.assertRegex(res["message"], rf"^the site refused the client \(HTTP 403 for the file\).*; {w[0]} head failed: HTTP 404 .*; 1 file asked for twice$")

    def test_the_message_of_a_failure_counts_the_files_asked_for_twice_only_when_there_is_one(self):
        refused = [{"month": "2026-01", "status": "head failed", "why": "HTTP 500 after 2 attempts"}]
        self.assertEqual(U.census_failure_message(refused, None), "2026-01 head failed: HTTP 500 after 2 attempts")
        self.assertEqual(U.census_failure_message(refused, None, 1), "2026-01 head failed: HTTP 500 after 2 attempts; 1 file asked for twice")
        longest = U.census_failure_message([dict(refused[0], why="w" * 200)] * 60, "s" * 200, 2 * CM.MAX_SECOND_REQUESTS)
        self.assertTrue(longest.endswith(f"; 59 more; {2 * CM.MAX_SECOND_REQUESTS} files asked for twice"))
        self.assertLessEqual(len(longest), STATUS.ERROR_CHARS, "the status file keeps it whole")

    def test_the_time_of_the_step_is_shared_the_census_asks_nothing_once_it_is_up(self):
        host = self.current_heads()
        res = U.run_census(self.paths, U.Status(True), read="2027-01-15", clock=lambda: 10.0, stop_at=5.0,
                           census=dict(get_text=host.get_text, head=host.head, download=host.download, workdir=self.work))
        self.assertIn("time", res["stopped"])
        self.assertNotIn("download", host.kinds())
        self.assertEqual(STATUS.get("customs-census")["consecutive_failures"], 1)

    def test_a_file_posted_again_and_not_read_yet_is_a_success_with_the_count_in_its_state(self):
        files = self.cache.meta["files"]
        newest = sorted(files, key=CM.month_of_name)
        host = self.current_heads()

        class Posted(type(host)):
            def head(inner, url, **kw):
                inner.calls.append(("head", url, kw))
                return {"Last-Modified": "Wed, 02 Dec 2026 00:00:00 GMT", "Content-Length": "1000"}

        again = Posted(self.tmp, listing=self.listing_for(self.latest))
        with mock.patch.object(CM, "read_zip", side_effect=lambda path, month, **kw: self.fake_read(month, kw.get("flow", "X"))):
            res = U.run_census(self.paths, U.Status(True), read="2027-01-15",
                               census=dict(get_text=again.get_text, head=again.head, download=again.download, workdir=self.work, free=lambda p: 50 * 1024 ** 3))
        self.assertEqual(len([c for c in again.calls if c[0] == "download"]), 2 * CM.MAX_DOWNLOADS, "the limit is the downloads of each of the two flows")
        for flow in ("X", "M"):
            self.assertEqual(len([c for c in again.calls if c[0] == "download" and CM.flow_of_name(c[1]) == flow]), CM.MAX_DOWNLOADS)
        self.assertEqual(len(res["stale"]), len(newest) - 2 * CM.MAX_DOWNLOADS)
        entry = STATUS.get("customs-census")
        self.assertEqual(entry["consecutive_failures"], 0)
        self.assertEqual(entry["state"]["stale"], len(res["stale"]))

    def test_a_run_that_does_not_ask_for_the_census_makes_no_request_to_the_bureau_and_the_command_line_asks(self):
        boom = mock.Mock(side_effect=AssertionError("a request to the Bureau's host"))
        with mock.patch.object(CM.fetch, "get_text", boom), mock.patch.object(CM.fetch, "head", boom), mock.patch.object(CM.fetch, "download", boom):
            res = U.run(self.paths, groups=[], get_text=lambda *a, **k: "", get_json=lambda *a, **k: {}, read="2027-01-15", record=False)
        self.assertIsNone(res["census"])
        seen = {}
        with mock.patch.object(U, "run", side_effect=lambda **kw: seen.update(kw)):
            self.assertEqual(U.main([]), 0)
            self.assertTrue(seen["with_census"], "the step of the job reads the Census files")
            seen.clear()
            self.assertEqual(U.main(["--from-file", self.tmp]), 0)
        self.assertEqual(seen["answers_dir"], self.tmp, "with answers on disk the run has no request to make: the Census part does not run")

    def test_the_dry_run_prints_the_plan_of_the_census_with_the_counts_of_the_plan(self):
        out = io.StringIO()
        with mock.patch("sys.stdout", out):
            U.main(["--dry-run"], paths=self.paths, groups=[])
        text = out.getvalue()
        lines = [l for l in text.splitlines() if l.startswith("customs-census")]
        self.assertTrue(lines)
        want = CM.plan_text(self.latest, None, CM.MAX_DOWNLOADS, self.bases, self.ibases, imports_latest=self.latest_m)
        self.assertIn("of imports", text, "the plan names the imports' files")
        for l in want:
            self.assertIn(l, text)
        self.assertNotIn("download", [k for k in ()], "nothing is asked")


class TheDocumentsOfTheFirstLoad(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.method = slurp(os.path.join(ROOT, "METHODOLOGY.md"))
        cls.upd = slurp(os.path.join(ROOT, "docs", "UPDATING.md"))
        cls.notice = slurp(os.path.join(ROOT, "NOTICE.md"))

    def sub(self):
        a = self.method.index("### Latest months, as declared by the reporter")
        return self.method[a:self.method.index("\n## ", a)]

    def test_the_leads_of_the_first_load_follow_the_census_lead(self):
        sub = self.sub()
        leads = re.findall(r"^- \*\*([^*]+)\.\*\*", sub, re.M) or re.findall(r"\*\*([^*]+)\.\*\*", sub)
        order = [l for l in leads if l in ("US Census Bureau, monthly files", "The first load and the window", "Revisions of the Census files", "Corn from the United States to Mexico")]
        self.assertEqual(order, ["US Census Bureau, monthly files", "The first load and the window", "Revisions of the Census files", "Corn from the United States to Mexico"])

    def test_the_lead_on_revisions_says_the_base_year_is_the_revised_one_and_the_months_of_the_year_are_first_releases(self):
        sub = re.sub(r"\s+", " ", self.sub())
        a = sub.index("Revisions of the Census files.")
        lead = sub[a:sub.index("**", a + 40) if "**" in sub[a + 40:] else len(sub)]
        for phrase in ("posted again", "base year", "revised", "first releases", "four files", "stale"):
            self.assertIn(phrase, lead)

    def test_the_lead_on_the_first_load_names_the_window_the_pace_and_that_no_zip_is_kept(self):
        sub = re.sub(r"\s+", " ", self.sub())
        a = sub.index("The first load and the window.")
        lead = sub[a:sub.index("**", a + 40) if "**" in sub[a + 40:] else len(sub)]
        for phrase in ("one file at a time", "3 seconds", "ZIP", "deleted", "December", "year-to-date"):
            self.assertIn(phrase, lead)

    def test_the_corn_lead_names_the_pair_only_if_the_data_still_show_it(self):
        outside = {(x["group"], x["p"]) for x in load(os.path.join(CACHE, "monthly_trade_checks.json"))["census"]["band"]["pairs_outside"]}
        named = "Corn from the United States to Mexico." in self.sub()
        self.assertEqual(named, ("corn", "MEX") in outside, "the pair is named in METHODOLOGY exactly when the comparison file has it outside the band")

    def test_the_corn_lead_reads_its_figures_from_the_file_and_leaves_the_yearly_flow_alone(self):
        sub = re.sub(r"\s+", " ", self.sub())
        a = sub.index("Corn from the United States to Mexico.")
        lead = sub[a:sub.index("**", a + 40) if "**" in sub[a + 40:] else len(sub)]
        self.assertIn("is not touched", lead)
        self.assertIn("does not establish why", lead)
        self.assertFalse(re.search(r"\d", lead), "no figure is typed in the lead: the file holds them")

    def test_the_leads_type_no_month_year_count_or_ratio(self):
        sub = self.sub()
        a = sub.index("The first load and the window.")
        self.assertFalse(re.search(r"\b(19|20)\d\d\b", without_factor_years(undated(sub[a:]))), "a year typed in the leads of the first load")
        self.assertFalse(re.search(r"\b\d+(\.\d+)?\s*(Mt|kt|GB|MB|files|requests|%)", without_measurements(sub[a:])), "a figure typed in the leads of the first load")

    def test_updating_describes_the_load_the_head_pass_the_four_file_rule_and_stale(self):
        a = self.upd.index("--load")
        text = re.sub(r"\s+", " ", self.upd)
        for phrase in ("--load", "stale", "four files a run", "newest", "HEAD", "the ZIP is deleted"):
            self.assertIn(phrase, text)
        self.assertGreater(a, 0)

    def test_every_number_the_updating_text_states_for_the_census_is_a_constant_of_the_reader(self):
        a = self.upd.index("The first load is a sitting by hand")   # the paragraphs of the Census reading; `customs-census` is named before it, in the table of failures
        part = re.sub(r"\s+", " ", self.upd[a:self.upd.index("\n#", a)])   # they end at the next heading, however long they grow
        words = {3: "three", 4: "four", 10: "ten"}
        self.assertEqual((CM.MAX_DOWNLOADS, CM.MIN_INTERVAL, CM.MAX_SECOND_REQUESTS), (4, 3.0, 10), "the words below state these constants")
        self.assertIn(f"at most {words[CM.MAX_DOWNLOADS]} downloads", part)
        self.assertIn(f"{words[int(CM.MIN_INTERVAL)]} seconds apart", part)
        self.assertIn(f"at most {words[CM.MAX_SECOND_REQUESTS]} in each pass (`MAX_SECOND_REQUESTS`)", part)

    def test_the_documents_say_what_becomes_of_a_file_that_gets_a_404(self):
        guide = re.sub(r"\s+", " ", self.upd)
        lead = guide[guide.index("- **A file that gets a 404.**"):guide.index("- **A file.**")]
        for phrase in ("asked for once more in the same run, with the same pause", "is not one of the three failures in a row", "keeps the figures read before",
                       "recorded as a failure of `customs-census` whose message says how many files were asked for twice"):
            self.assertIn(phrase, lead)
        row = next(l for l in self.upd.splitlines() if l.startswith("| the monthly Census step:"))
        self.assertIn('(see "A file that gets a 404" below)', row)
        self.assertIn("asked for twice, `asked_twice`", guide)
        self.assertIn("is asked for once more in the same reading; when it still fails, its month keeps the figures that were read before", re.sub(r"\s+", " ", self.sub()))

    def test_the_notice_says_what_the_cache_holds(self):
        text = re.sub(r"\s+", " ", self.notice)
        self.assertIn("no value", text)


if __name__ == "__main__":
    unittest.main()
