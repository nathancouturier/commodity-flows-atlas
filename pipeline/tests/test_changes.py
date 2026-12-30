"""Tests of the "what changed" digest (pipeline/common/changes.py): price moves, passage moves, the sources that published,
the feed entries and the Atom file, and the calendar read from the workflows.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_changes.py"
"""
import json
import os
import re
import sys
import tempfile
import unittest
from unittest import mock
import xml.dom.minidom
from datetime import date, datetime, timedelta, timezone

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
for sub in ("", "common"):
    p = os.path.join(ROOT, "pipeline", sub) if sub else os.path.join(ROOT, "pipeline")
    if p not in sys.path:
        sys.path.insert(0, p)

import changes as C  # noqa: E402
from common import cite  # noqa: E402

EPOCH = date(1970, 1, 1)


def day(iso):
    return (date.fromisoformat(iso) - EPOCH).days


def write(folder, name, doc):
    with open(os.path.join(folder, name + ".json"), "w") as fh:
        json.dump(doc, fh)


def prices_folder(tmp, last="2026-11-17", brent=(90.0, 99.0), other=(10.0, 10.1)):
    """Two daily series ending on ``last`` (a quote a week earlier and the last one), a stale one, and a monthly series."""
    d1 = day(last)
    idx = []
    for sid, (v0, v1) in (("a-d", brent), ("b-d", other)):
        write(tmp, sid, {"id": sid, "freq": "D", "d": [d1 - 10, d1 - 7, d1 - 3, d1], "v": [v0 * 2, v0, v0 * 1.05, v1]})
        idx.append({"id": sid, "name": sid.upper(), "k": "k", "unit": "USD", "freq": "D", "s": "eia-spot", "start": "2020-01", "end": last})
    write(tmp, "old-d", {"id": "old-d", "freq": "D", "d": [d1 - 30, d1 - 20], "v": [1, 5]})  # stopped three weeks earlier: not this week's news
    idx.append({"id": "old-d", "name": "OLD", "k": "k", "unit": "USD", "freq": "D", "s": "eia-spot", "start": "2020-01", "end": "x"})
    write(tmp, "m-m", {"id": "m-m", "freq": "M", "start": "2026-01", "v": [1, 2, 3, 4, 5, 6, 7, 8, 9, 12]})
    idx.append({"id": "m-m", "name": "M", "k": "k", "unit": "USD", "freq": "M", "s": "wb-pink", "start": "2026-01", "end": "2026-10"})
    write(tmp, "y-a", {"id": "y-a", "freq": "A", "start": "1960", "v": [1, 100]})  # annual series: left out
    idx.append({"id": "y-a", "name": "Y", "k": "k", "unit": "USD", "freq": "A", "s": "wb-pink", "start": "1960", "end": "2020"})
    write(tmp, "index", idx)


class PriceMoves(unittest.TestCase):
    def test_week_and_month(self):
        with tempfile.TemporaryDirectory() as tmp:
            prices_folder(tmp)
            weekly, monthly = C.price_moves(tmp)
            self.assertEqual(weekly["to"], "2026-11-17")
            ids = [m["id"] for m in weekly["moves"]]
            self.assertEqual(ids, ["a-d", "b-d"])  # the series that stopped earlier is left out; the largest move first
            a = weekly["moves"][0]
            self.assertEqual(a["from"], "2026-11-10")  # the last quote at least 7 days before
            self.assertEqual((a["v0"], a["v1"], a["pct"]), (90.0, 99.0, 10.0))
            self.assertEqual(monthly["to"], "2026-10")
            self.assertEqual(monthly["moves"][0]["pct"], round(100 * (12 / 9 - 1), 1))  # Oct against Sep
            self.assertEqual(monthly["moves"][0]["from"], "2026-09")

    def test_the_feed_names_the_source_the_eia_gives_for_its_spot_prices(self):
        with tempfile.TemporaryDirectory() as tmp:
            prices_folder(tmp)
            weekly, monthly = C.price_moves(tmp)
            lines = C.lines_prices(weekly, "week")
            self.assertTrue(lines and all(l.endswith("; EIA, source: Refinitiv)") for l in lines), lines)
            self.assertFalse(any("eia-spot" in l for l in lines))
            # the monthly sources are named in words, not by their registry id
            m = C.lines_prices(monthly, "month")
            self.assertTrue(m and all(l.endswith("; World Bank)") for l in m), m)
            self.assertFalse(any("wb-pink" in l for l in m))
            # a source without a word of its own is named by its id
            self.assertTrue(C.lines_prices({"moves": [{"name": "N", "to": "2026-10", "pct": 1.0, "v0": 1, "v1": 2, "unit": "USD", "s": "x-id"}]}, "month")[0].endswith("; x-id)"))
            # every source of the weekly job that prices come from has a word the site uses
            with open(os.path.join(ROOT, "web", "src", "components", "PriceBoard.tsx"), encoding="utf-8") as fh:
                board = fh.read()
            for sid, word in (("wb-pink", "World Bank"), ("bls", "BLS"), ("dallasfed", "Dallas Fed"), ("nyfed", "New York Fed"), ("imf-pcps", "IMF")):
                self.assertEqual(C.SOURCE_WORDS[sid], word)
                self.assertIn(f"{sid}: {{ by: '{word}'" if sid.isidentifier() else f"'{sid}': {{ by: '{word}'", board)
            # the ECB's rates are read by the same job but are no row of the board: the digest has a word for them, the board has none
            self.assertEqual(C.SOURCE_WORDS["ecb-fx"], "ECB")
            self.assertNotIn("ecb-fx", board)

    def test_a_series_without_a_quote_a_week_before_is_left_out(self):
        with tempfile.TemporaryDirectory() as tmp:
            write(tmp, "index", [{"id": "n-d", "name": "N", "k": "k", "unit": "USD", "freq": "D", "s": "s", "start": "x", "end": "x"}])
            write(tmp, "n-d", {"id": "n-d", "freq": "D", "d": [day("2026-11-15"), day("2026-11-17")], "v": [1, 2]})
            self.assertEqual(C.price_moves(tmp)[0]["moves"], [])


    def test_a_deviation_from_a_trend_or_an_average_has_no_move_in_percent(self):
        """The price board gives no change for a series whose unit says deviation (it crosses zero): the digest lists none either."""
        with tempfile.TemporaryDirectory() as tmp:
            prices_folder(tmp)
            with open(os.path.join(tmp, "index.json")) as fh:
                idx = json.load(fh)
            d1 = day("2026-11-17")
            write(tmp, "dev-d", {"id": "dev-d", "freq": "D", "d": [d1 - 7, d1], "v": [10.0, 30.0]})
            idx.append({"id": "dev-d", "name": "DEV-D", "k": "k", "unit": "% deviation from trend", "freq": "D", "s": "eia-spot", "start": "2020-01", "end": "2026-11-17"})
            write(tmp, "dev-m", {"id": "dev-m", "freq": "M", "start": "2026-01", "v": [1, 2, 3, 4, 5, 6, 7, 8, 9, 40]})
            idx.append({"id": "dev-m", "name": "DEV-M", "k": "k", "unit": "standard deviations from average", "freq": "M", "s": "wb-pink", "start": "2026-01", "end": "2026-10"})
            write(tmp, "index", idx)
            weekly, monthly = C.price_moves(tmp)
            self.assertEqual([m["id"] for m in weekly["moves"]], ["a-d", "b-d"])
            self.assertEqual([m["id"] for m in monthly["moves"]], ["m-m"])
            self.assertEqual((weekly["refused"], monthly["refused"]), ([], []))
            # the same two series with another unit are moves, and the largest
            for row in idx:
                row["unit"] = "USD" if row["id"].startswith("dev-") else row["unit"]
            write(tmp, "index", idx)
            weekly, monthly = C.price_moves(tmp)
            self.assertEqual([m["id"] for m in weekly["moves"]][0], "dev-d")
            self.assertEqual([m["id"] for m in monthly["moves"]][0], "dev-m")

    def test_the_real_files_list_no_deviation_and_the_other_moves_are_unchanged(self):
        prices = os.path.join(ROOT, "data", "prices")
        with open(os.path.join(prices, "index.json")) as fh:
            idx = json.load(fh)
        deviations = {m["id"] for m in idx if "deviation" in m["unit"].lower() and m["freq"] in ("D", "M")}
        self.assertIn("igrea-m", deviations)         # the Dallas Fed index of global real economic activity, in % deviation from trend
        # The digest lists only the series that run to the newest month. The Dallas Fed and New York Fed indices are not always in it: the
        # Pink Sheet comes out some days or weeks before them, and for that time the newest month holds none of them. So the test is made on
        # the real index as it is (the deviations count for the sanity check only when the newest month is one of theirs) and, always, on the
        # real index cut to the month where the deviation series end (the digest then does list them before the rule).
        newest_deviation = max(m["end"] for m in idx if m["id"] in deviations and m["freq"] == "M")
        for rows, always in ((idx, False), ([m for m in idx if m["freq"] != "M" or m["end"] == newest_deviation], True)):
            with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as tmp_now:
                for folder in (tmp, tmp_now):
                    for m in rows:
                        os.symlink(os.path.join(prices, m["id"] + ".json"), os.path.join(folder, m["id"] + ".json"))
                # a copy of the folder whose deviations are given another unit: what the digest listed before
                write(tmp, "index", [{**m, "unit": "index" if m["id"] in deviations else m["unit"]} for m in rows])
                write(tmp_now, "index", rows)
                old_top = C.TOP
                C.TOP = 10_000
                try:
                    before = C.price_moves(tmp)
                    now = C.price_moves(tmp_now)
                finally:
                    C.TOP = old_top
            for was, is_ in zip(before, now):
                self.assertEqual([m["id"] for m in is_["moves"]], [m["id"] for m in was["moves"] if m["id"] not in deviations])
                self.assertEqual(is_["moves"], [m for m in was["moves"] if m["id"] not in deviations])
                self.assertEqual(is_["refused"], [r for r in was["refused"] if r["id"] not in deviations])
            ends = {m["end"] for m in rows if m["id"] in deviations}
            if always or any(block["to"] in ends for block in before):
                self.assertTrue({m["id"] for block in before for m in block["moves"]} & deviations, "the folder before the rule lists a deviation: the test would pass on nothing")
            self.assertFalse({m["id"] for block in now for m in block["moves"] + block["refused"]} & deviations)


class RefusedMoves(unittest.TestCase):
    def test_a_move_beyond_the_bound_is_refused_and_listed_not_published(self):
        with tempfile.TemporaryDirectory() as tmp:
            prices_folder(tmp, brent=(90.0, 90.0 * C.MAX_RATIO * 1.01), other=(10.0, 10.0 / C.MAX_RATIO / 1.01))
            weekly, _ = C.price_moves(tmp)
            self.assertEqual(weekly["moves"], [])
            self.assertEqual([r["id"] for r in weekly["refused"]], ["a-d", "b-d"])
            self.assertIn("beyond a factor", weekly["refused"][0]["why"])

    def test_the_bound_itself_is_allowed_and_a_real_large_move_is_published(self):
        with tempfile.TemporaryDirectory() as tmp:
            prices_folder(tmp, brent=(90.0, 90.0 * 1.7), other=(10.0, 10.0 * C.MAX_RATIO))  # +70% (Brent in March 2026); exactly at the bound
            weekly, _ = C.price_moves(tmp)
            self.assertEqual([m["id"] for m in weekly["moves"]], ["b-d", "a-d"])
            self.assertEqual(weekly["refused"], [])

    def test_a_series_that_repeats_another_under_another_name_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            prices_folder(tmp)
            idx = json.load(open(os.path.join(tmp, "index.json")))
            # a copy of the monthly series under another name and unit (a duplicated column), and an honest twin with the same name and unit
            write(tmp, "m2-m", {"id": "m2-m", "freq": "M", "start": "2026-01", "v": [1, 2, 3, 4, 5, 6, 7, 8, 9, 12]})
            idx.append({"id": "m2-m", "name": "Another index", "k": "k", "unit": "index (2010 = 100)", "freq": "M", "s": "wb-pink", "start": "2026-01", "end": "2026-10"})
            write(tmp, "index", idx)
            _, monthly = C.price_moves(tmp)
            self.assertEqual(monthly["moves"], [])
            self.assertEqual([r["id"] for r in monthly["refused"]], ["m-m", "m2-m"])
            self.assertIn("same two figures as m2-m", monthly["refused"][0]["why"])

    def test_the_status_of_the_job_says_what_was_refused(self):
        calls = []

        class Status:
            @staticmethod
            def record_success(source, records=None, data_to=None, note="updated", state=None):
                calls.append((source, note, state))

            @staticmethod
            def record_failure(*a, **k):
                raise AssertionError("failed")

        with tempfile.TemporaryDirectory() as tmp:
            saved = (C.status, C.CHANGES, C.FEED, C.DATA, C.build)
            prices = os.path.join(tmp, "prices")
            os.makedirs(prices)
            prices_folder(prices, brent=(90.0, 900.0))
            try:
                C.status, C.CHANGES, C.FEED = Status, os.path.join(tmp, "changes.json"), os.path.join(tmp, "changes.atom")
                orig = saved[4]
                C.build = lambda previous=None: orig(prices_dir=prices, series_dir=tmp, previous=previous, updates={"sources": {}}, registry=[])
                C.main()
            finally:
                C.status, C.CHANGES, C.FEED, C.DATA, C.build = saved
            self.assertEqual(calls[0][0], "build-changes")
            self.assertIn("refused", calls[0][1])
            self.assertEqual([r["id"] for r in calls[0][2]["refused"]], ["a-d"])
            doc = json.load(open(os.path.join(tmp, "changes.json")))
            self.assertNotIn("a-d", json.dumps(doc["entries"]))  # not published in the feed either


class PassageMoves(unittest.TestCase):
    def folder(self, tmp, **perday):
        write(tmp, "x", {"compare": {"to": "2026-11-15", "perDay": perday}})

    def test_ranked_by_the_furthest_average_and_small_counts_left_out(self):
        with tempfile.TemporaryDirectory() as data:
            os.makedirs(os.path.join(data, "freight", "portwatch"))
            chk = [{"id": c, "name": c.upper() + " (long name)"} for c in ("a", "b", "c", "d")]
            chk[1]["ais"] = {"text": "Some ships are not counted.", "why": "x", "src": []}
            json.dump(chk, open(os.path.join(data, "freight", "chokepoints.json"), "w"))
            series = os.path.join(data, "freight", "portwatch")
            write(series, "a", {"compare": {"to": "2026-11-15", "perDay": {"week": 50.0, "prior28": 100.0, "prior365": 100.0}}})   # -50%
            write(series, "b", {"compare": {"to": "2026-11-15", "perDay": {"week": 100.0, "prior28": 100.0, "prior365": 130.0}}})  # -23% on the year
            write(series, "c", {"compare": {"to": "2026-11-15", "perDay": {"week": 1.0, "prior28": 0.1, "prior365": 8.0}}})        # tiny counts: left out
            write(series, "d", {"compare": {"to": "2026-11-15", "perDay": {"week": 10.0, "prior28": None, "prior365": 10.0}}})     # no 28-day figure
            saved = C.DATA
            try:
                C.DATA = data
                out = C.passage_moves(series)
            finally:
                C.DATA = saved
            self.assertEqual([m["id"] for m in out["moves"]], ["a", "b"])
            self.assertEqual(out["moves"][0]["name"], "A")
            self.assertEqual((out["moves"][0]["gap28"], out["moves"][0]["gap365"]), (-50.0, -50.0))
            self.assertEqual(out["to"], "2026-11-15")
            # the count is never given as the whole traffic: every line says "seen on AIS", and the passage whose record says what the count misses says it too
            self.assertNotIn("ais", out["moves"][0])
            self.assertEqual(out["moves"][1]["ais"], "Some ships are not counted.")
            a, b = C.lines_passages(out)
            self.assertIn("A: 50.0 vessels a day seen on AIS in the last week, ", a)
            self.assertTrue(b.endswith("(IMF PortWatch, to 15 Nov 2026). Some ships are not counted."), b)


class Sources(unittest.TestCase):
    def entry(self, data_to, sha="abc"):
        return {"last_success": "2026-11-22T12:00:00Z", "data_to": data_to, "state": {"sha256": sha * 5}}

    def test_only_a_changed_source_is_reported_and_never_an_error(self):
        reg = [{"id": "eia-spot", "name": "EIA spot"}, {"id": "usda-psd", "name": "USDA PSD"}, {"id": "faostat", "name": "FAOSTAT"}, {"id": "wna", "name": "WNA"}]
        first = {"sources": {"eia-spot": self.entry("2026-11-10"), "usda-psd": self.entry("2027", "a"), "build-lanes": self.entry(None)}}
        items, prints = C.published(first, reg, None)
        self.assertEqual(items, [])  # the first run cannot tell what is new
        self.assertEqual(set(prints), {"eia-spot", "usda-psd"})  # build steps are not sources
        second = {"sources": {"eia-spot": self.entry("2026-11-17"), "usda-psd": self.entry("2027", "a"),
                              "wna": self.entry(None, "z")}}
        second["sources"]["eia-spot"]["last_error"] = "HTTP 403 for https://secret.example/x"
        items, new_prints = C.published(second, reg, prints)
        # wna is read for the first time here: it is stored, not reported
        self.assertEqual([i["id"] for i in items], ["eia-spot"])
        self.assertIn("wna", new_prints)
        self.assertNotIn("secret", json.dumps(items))
        third = {"sources": {**second["sources"], "wna": self.entry("2026", "y")}}
        items, _ = C.published(third, reg, new_prints)
        self.assertEqual([(i["id"], i["name"]) for i in items], [("wna", "WNA")])
        self.assertEqual(C.published(second, reg, C.published(second, reg, None)[1])[0], [])

    def test_a_source_met_for_the_first_time_is_stored_and_not_reported_until_its_print_changes(self):
        reg = [{"id": "eia-spot", "name": "EIA spot"}, {"id": "usda-psd", "name": "USDA PSD"}]
        store = {"eia-spot": C.fingerprint(self.entry("2026-11-10"))}
        updates = {"sources": {"eia-spot": self.entry("2026-11-10"), "usda-psd": self.entry("2027", "a")}}
        items, prints = C.published(updates, reg, store)
        self.assertEqual(items, [])
        self.assertEqual(set(prints), {"eia-spot", "usda-psd"})
        self.assertEqual(prints["usda-psd"], C.fingerprint(updates["sources"]["usda-psd"]))
        # read again with the print it stored: still nothing; with another print: reported
        self.assertEqual(C.published(updates, reg, prints)[0], [])
        changed = {"sources": {**updates["sources"], "usda-psd": self.entry("2028", "a")}}
        self.assertEqual([i["id"] for i in C.published(changed, reg, prints)[0]], ["usda-psd"])

    def test_the_print_of_a_source_that_a_reading_does_not_find_is_kept_and_its_change_is_told_when_it_comes_back(self):
        reg = [{"id": "eia-spot", "name": "EIA spot"}, {"id": "usda-psd", "name": "USDA PSD"}]
        both = {"sources": {"eia-spot": self.entry("2026-11-10"), "usda-psd": self.entry("2027", "a")}}
        _, first = C.published(both, reg, None)
        self.assertEqual(set(first), {"eia-spot", "usda-psd"})
        # the source left the status file; the file could not be read and gives no source at all (status.load); the file has no
        # "sources"; the entry holds an error and no success: nothing is told, and no stored print is forgotten
        failed = {"last_attempt": "2026-11-29T12:00:00Z", "last_error": "HTTP 503", "data_to": "2028", "state": {"sha256": "b" * 15}}
        for found in ({"sources": {"eia-spot": self.entry("2026-11-10")}}, {"sources": {}}, {},
                      {"sources": {"eia-spot": self.entry("2026-11-10"), "usda-psd": failed}}):
            given = dict(first)
            self.assertEqual(C.published(found, reg, given), ([], first), found)
            self.assertEqual(given, first, "the stored prints that are passed in are not changed in place")
        # back as it was: nothing to tell. Back with another print: told, and the new print is the one to store
        self.assertEqual(C.published(both, reg, first), ([], first))
        back = {"sources": {"eia-spot": self.entry("2026-11-10"), "usda-psd": self.entry("2028", "a")}}
        given = dict(first)
        items, stored = C.published(back, reg, given)
        self.assertEqual([i["id"] for i in items], ["usda-psd"])
        self.assertEqual(stored, {**first, "usda-psd": C.fingerprint(back["sources"]["usda-psd"])})
        self.assertNotEqual(stored["usda-psd"], first["usda-psd"])
        self.assertEqual(given, first, "the stored prints that are passed in are not changed in place")

    def test_the_prints_are_returned_in_the_order_of_their_keys_whatever_the_order_they_were_met_in(self):
        reg = [{"id": "eia-spot", "name": "EIA spot"}, {"id": "usda-psd", "name": "USDA PSD"}]
        both = {"sources": {"usda-psd": self.entry("2027", "a"), "eia-spot": self.entry("2026-11-10")}}
        # a source met after the others takes its place among the keys: the file that stores them does not depend on that history
        items, stored = C.published(both, reg, {"usda-psd": C.fingerprint(both["sources"]["usda-psd"]), "wb-pink": "2026-10||None|None|None"})
        self.assertEqual((items, list(stored)), ([], ["eia-spot", "usda-psd", "wb-pink"]))

    def test_stored_prints_that_are_not_a_table_are_read_as_none(self):
        updates = {"sources": {"eia-spot": self.entry("2026-11-10")}}
        for odd in ([], ["eia-spot"], "eia-spot", 3):
            items, stored = C.published(updates, [], odd)
            self.assertEqual((items, set(stored)), ([], {"eia-spot"}), odd)

    def test_a_store_that_is_absent_altogether_reports_nothing_and_stores_every_print(self):
        reg = [{"id": "eia-spot", "name": "EIA spot"}]
        updates = {"sources": {"eia-spot": self.entry("2026-11-10")}}
        items, prints = C.published(updates, reg, None)
        self.assertEqual((items, set(prints)), ([], {"eia-spot"}))

    def test_the_monthly_customs_reading_is_named_by_its_registry_entry_and_dated_by_its_latest_month(self):
        registry = json.load(open(os.path.join(ROOT, "data", "sources.json"), encoding="utf-8"))
        name = next(s["name"] for s in registry if s["id"] == "eurostat-comext")
        self.assertEqual(C.SOURCES_OF["customs-comext"], ["eurostat-comext"])
        self.assertIn("eurostat-comext", C.JOBS["update-annual"])
        first = {"sources": {"customs-comext": {"last_success": "2026-12-15T22:30:00Z", "data_to": "2026-09", "state": {"codes": 60}}}}
        _, prints = C.published(first, registry, None)
        later = {"sources": {"customs-comext": {"last_success": "2027-01-15T22:30:00Z", "data_to": "2026-10", "state": {"codes": 60}}}}
        items, _ = C.published(later, registry, prints)
        self.assertEqual([(i["id"], i["name"], i["data_to"]) for i in items], [("customs-comext", name, "2026-10")])
        # a month later with the same latest month: nothing new to tell
        same = {"sources": {"customs-comext": {"last_success": "2027-02-15T22:30:00Z", "data_to": "2026-10", "state": {"codes": 60}}}}
        self.assertEqual(C.published(same, registry, C.published(later, registry, None)[1])[0], [])
        self.assertEqual(C.lines_sources(items), [f"{name}: data to Oct 2026, checked on 15 Jan 2027"])

    def test_the_census_reading_is_named_by_its_registry_entry_and_dated_by_its_latest_month(self):
        registry = json.load(open(os.path.join(ROOT, "data", "sources.json"), encoding="utf-8"))
        name = next(s["name"] for s in registry if s["id"] == "census-trade-monthly")
        self.assertEqual(C.SOURCES_OF["customs-census"], ["census-trade-monthly"])
        self.assertIn("census-trade-monthly", C.JOBS["update-annual"])
        first = {"sources": {"customs-census": {"last_success": "2026-12-15T22:30:00Z", "data_to": "2026-09", "state": {"files": 22, "read": 22}}}}
        _, prints = C.published(first, registry, None)
        later = {"sources": {"customs-census": {"last_success": "2027-01-15T22:30:00Z", "data_to": "2026-10", "state": {"files": 23, "read": 1}}}}
        items, _ = C.published(later, registry, prints)
        self.assertEqual([(i["id"], i["name"], i["data_to"]) for i in items], [("customs-census", name, "2026-10")])
        same = {"sources": {"customs-census": {"last_success": "2027-02-15T22:30:00Z", "data_to": "2026-10", "state": {"files": 23, "read": 0}}}}
        self.assertEqual(C.published(same, registry, C.published(later, registry, None)[1])[0], [])

    def test_the_first_days_of_the_faos_files_are_compared_with_those_of_the_tracked_file_of_editions(self):
        """The days themselves are typed in FaoFiles: here the file that gives them is found, whatever its days are."""
        with open(os.path.join(ROOT, "pipeline", "cache", "source_editions.json"), encoding="utf-8") as fh:
            held = json.load(fh)
        before = "None||None|None|None"
        items, prints = C.published({"sources": {"faostat": {"last_success": "2026-11-22T12:04:55Z", "data_to": None, "state": {}}}}, [], {"faostat": before})
        self.assertEqual((items, prints["faostat"]), ([], f"{before}|faostat={held['faostat']['updated']}|faostat-rfb={held['faostat-rfb']['updated']}"))

    def test_a_customs_reading_that_got_only_a_part_is_dated_by_the_run_that_read_it_not_by_the_last_success(self):
        registry = json.load(open(os.path.join(ROOT, "data", "sources.json"), encoding="utf-8"))
        for key, sid in (("customs-comext", "eurostat-comext"), ("customs-census", "census-trade-monthly")):
            name = next(s["name"] for s in registry if s["id"] == sid)
            whole = {"last_success": "2026-12-15T22:30:00Z", "last_attempt": "2026-12-15T22:30:00Z", "consecutive_failures": 0,
                     "data_to": "2026-09", "state": {}}
            _, prints = C.published({"sources": {key: whole}}, registry, None)
            # one code or file refused a month later: a failure on record, the latest month of what was accepted, the success kept
            part = {**whole, "last_attempt": "2027-01-15T22:30:00Z", "consecutive_failures": 1, "data_to": "2026-10", "last_error": "x"}
            items, later = C.published({"sources": {key: part}}, registry, prints)
            self.assertEqual(C.lines_sources(items), [f"{name}: data to Oct 2026, checked on 15 Jan 2027"], key)
            # a run that then fails, or is dropped, without reading anything moves nothing: nothing to tell
            failed = {**part, "last_attempt": "2027-02-15T22:30:00Z", "consecutive_failures": 2}
            self.assertEqual(C.published({"sources": {key: failed}}, registry, later)[0], [], key)

    def test_a_reading_not_yet_told_and_followed_by_a_check_that_failed_keeps_the_day_of_the_success(self):
        registry = json.load(open(os.path.join(ROOT, "data", "sources.json"), encoding="utf-8"))
        old = {"last_success": "2026-12-15T22:30:00Z", "last_attempt": "2026-12-15T22:30:00Z", "consecutive_failures": 0,
               "state": {"version": "V202601"}}
        _, prints = C.published({"sources": {"baci": old}}, registry, None)
        # a new release installed by hand on the 12th, then the check of the version refused on the 15th: the check read nothing
        new = {"last_success": "2027-01-12T09:00:00Z", "last_attempt": "2027-01-15T22:20:00Z", "consecutive_failures": 1,
               "state": {"version": "V202701"}, "last_error": "x"}
        name = next(s["name"] for s in registry if s["id"] == "baci")
        items, _ = C.published({"sources": {"baci": new}}, registry, prints)
        self.assertEqual(C.lines_sources(items), [f"{name}: new release, checked on 12 Jan 2027"])


class FaoFiles(unittest.TestCase):
    """The FAO's two bulk files, which the monthly job reads and records together: one status entry, two sources of the registry. The entry holds the day of each
    file (``state.fao_updated``) and neither a data end nor a hash. The records, the prints and the days read by hand are typed here, because the committed ones
    move with the runs of the jobs; the names are those of the registry."""

    HELD = {"faostat": "2025-12-31", "faostat-rfb": "2026-10-05"}  # the files that the atlas held on 30 December 2026, when the job first recorded their days
    BEFORE = "None||None|None|None"  # their print in the digest of that day, which says nothing of the files

    def setUp(self):
        with open(os.path.join(ROOT, "data", "sources.json"), encoding="utf-8") as fh:
            self.registry = json.load(fh)
        names = {s["id"]: s["name"] for s in self.registry}
        self.crops, self.fertilisers = names["faostat"], names["faostat-rfb"]
        self.tmp = self.enterContext(tempfile.TemporaryDirectory())
        by_hand = {sid: {"edition": f"{sid}.zip", "updated": d, "read": "2026-12-02"} for sid, d in self.HELD.items()}
        self.enterContext(mock.patch.object(cite, "load_editions", lambda path: by_hand))

    @staticmethod
    def entry(on, days=None):
        """The status entry after a reading of the day ``on`` that recorded the ``days`` of the files (None: the entry of before the job recorded any)."""
        at = f"{on}T22:31:00Z"
        return {"last_attempt": at, "last_success": at, "consecutive_failures": 0, "last_error": None, "records": None, "data_to": None,
                "state": {} if days is None else {"fao_updated": days}}

    def told(self, entry, stored):
        """(lines, print): what a run that finds ``entry`` tells after the stored print ``stored``, and the print that it stores."""
        items, prints = C.published({"sources": {"faostat": entry}}, self.registry, {"faostat": stored})
        return C.lines_sources(items), prints["faostat"]

    def test_a_newer_file_is_told_once_in_a_line_that_names_it_alone(self):
        _, held = self.told(self.entry("2026-12-30", self.HELD), self.BEFORE)
        for sid, name in (("faostat", self.crops), ("faostat-rfb", self.fertilisers)):
            with self.subTest(sid):
                days = {**self.HELD, sid: "2027-04-02"}
                lines, now = self.told(self.entry("2027-04-15", days), held)
                self.assertEqual(lines, [f"{name}: new release, checked on 15 Apr 2027"])
                # the weekly jobs find the same record, and a later reading the same files: nothing more to tell
                self.assertEqual(self.told(self.entry("2027-04-15", days), now), ([], now))
                self.assertEqual(self.told(self.entry("2027-07-15", days), now), ([], now))

    def test_the_two_files_of_the_fao_are_told_in_one_line_that_names_both(self):
        """When both have moved since the last run: a file that moved alone is named alone."""
        _, held = self.told(self.entry("2026-12-30", self.HELD), self.BEFORE)
        lines, now = self.told(self.entry("2027-04-15", {"faostat": "2027-03-30", "faostat-rfb": "2027-04-02"}), held)
        self.assertEqual(lines, [f"{self.crops} and {self.fertilisers}: new release, checked on 15 Apr 2027"])
        # the next release of one of them names that one
        lines, _ = self.told(self.entry("2027-07-15", {"faostat": "2027-03-30", "faostat-rfb": "2027-07-01"}), now)
        self.assertEqual(lines, [f"{self.fertilisers}: new release, checked on 15 Jul 2027"])
        # a difference in the parts that every source has is told as for any other source: it does not say which file
        entry = self.entry("2027-07-15", {"faostat": "2027-03-30", "faostat-rfb": "2027-04-02"})
        self.assertEqual(self.told({**entry, "data_to": "2025"}, now)[0], [f"{self.crops} and {self.fertilisers}: new release, checked on 15 Jul 2027"])

    def test_the_first_reading_that_records_a_day_is_told_only_if_the_fao_has_published_since_the_files_held(self):
        """The print stored before the days were part of it says nothing of the files: the first days recorded are compared with those read by hand on the files held."""
        _, after_no_day = self.told(self.entry("2026-11-22"), self.BEFORE)  # the record of 22 November 2026 held no day
        for stored in (self.BEFORE, after_no_day):
            with self.subTest(stored):
                self.assertEqual(self.told(self.entry("2026-11-22"), stored)[0], [], "a record without days says nothing")
                self.assertEqual(self.told(self.entry("2026-12-30", self.HELD), stored)[0], [], "the job found the files held on 30 December 2026")
                for days, name in (({"faostat-rfb": "2026-12-21"}, self.fertilisers), ({"faostat": "2026-12-18"}, self.crops),
                                   ({"faostat": "2026-12-18", "faostat-rfb": "2026-12-21"}, f"{self.crops} and {self.fertilisers}")):
                    self.assertEqual(self.told(self.entry("2026-12-30", {**self.HELD, **days}), stored)[0], [f"{name}: new release, checked on 30 Dec 2026"])

    def test_an_answer_that_gives_no_later_day_tells_nothing_and_the_day_known_stays(self):
        _, held = self.told(self.entry("2026-12-30", self.HELD), self.BEFORE)
        for what, days in (("no readable header", {}), ("that of one file alone", {"faostat": "2025-12-31"}), ("an earlier day", {**self.HELD, "faostat-rfb": "2026-06-30"}),
                           ("a day after the reading", {**self.HELD, "faostat": "2027-04-16"}), ("no day", {"faostat": "soon"}), ("no table", ["2027-04-02"]),
                           ("nothing recorded", None)):
            with self.subTest(what):
                self.assertEqual(self.told(self.entry("2027-04-15", days), held), ([], held))
        # the day known is still there when the header comes back: the same file is not told, a newer one is
        self.assertEqual(self.told(self.entry("2027-07-15", self.HELD), held), ([], held))
        lines, _ = self.told(self.entry("2027-07-15", {"faostat-rfb": "2027-07-01"}), held)
        self.assertEqual(lines, [f"{self.fertilisers}: new release, checked on 15 Jul 2027"])

    def test_no_other_source_is_told_at_the_first_run_after_the_days_entered_the_print(self):
        """The records and the prints that the monthly run of 30 December 2026 left, one for each shape of a print: only the FAO's print takes another form."""
        pink = "https://thedocs.worldbank.org/en/doc/74e8be41ceb20fa0da750cda2f6b9e4e-0050012026/related/CMO-Historical-Data-Monthly.xlsx"
        others = {
            "baci": (None, {"available": None, "version": "V202601"}, "None||V202601|None|None"),
            "customs-census": ("2026-10", {"files": 46, "read": 8, "read_on": "2026-12-22", "requests": 56, "stale": 4}, "2026-10||None|None|None"),
            "eia-spot": ("2026-12-22", {"closed": {}, "last": {"RWTCd": "2026-12-22"}}, "2026-12-22||None|None|None"),
            "usda-psd": ("2027", {"sha256": "cf152aaf2f5892c34a18f6f8345f1c1713b80a4e7f6733272b7034ab79121705"}, "2027|cf152aaf2f58|None|None|None"),
            "usgs-mcs": ("2026", {"item": "696a75d5d4be0228872d3bf8", "sha256": "582a0aa231aea53d8a97dc8d1cd3dfa5f885cf3760353e3d029d7f0ae4fbaaf5", "values_to": "2025", "year": 2026},
                         "2026|582a0aa231ae|None|696a75d5d4be0228872d3bf8|None"),
            "wb-pink": ("2026-11", {"closed": {"barley-m": "2020-08"}, "url": pink}, f"2026-11||None|None|{pink}"),
        }
        records = {k: {**self.entry("2026-12-30"), "data_to": to, "state": state} for k, (to, state, _) in others.items()}
        apart = {"faostat": self.entry("2026-12-30", self.HELD), "wna": {**self.entry("2026-12-30"), "data_to": "2025"}}
        # before that day the FAO's files and the uranium page had one record, which goes to both sources with what it holds: days of files are not the uranium page's
        together = {"faostat-wna": self.entry("2026-11-22", self.HELD)}
        for two, uranium in ((apart, "2025||None|None|None"), (together, self.BEFORE)):
            with self.subTest(sorted(two)):
                stored = {**{k: p for k, (_, _, p) in others.items()}, "faostat": self.BEFORE, "faostat-wna": self.BEFORE, "wna": uranium}
                sources = C.status.carried_over({**records, **two})
                items, prints = C.published({"sources": sources}, self.registry, stored)
                self.assertEqual(items, [])
                self.assertEqual({k: p for k, p in prints.items() if k != "faostat"}, {k: p for k, p in stored.items() if k != "faostat"})
                # the monthly run that then finds a newer file tells that file, and nothing else
                sources["faostat"] = self.entry("2027-04-15", {**self.HELD, "faostat-rfb": "2027-04-02"})
                for before in (stored, prints):
                    items, after = C.published({"sources": sources}, self.registry, before)
                    self.assertEqual(C.lines_sources(items), [f"{self.fertilisers}: new release, checked on 15 Apr 2027"])
                    self.assertEqual({k: p for k, p in after.items() if k != "faostat"}, {k: p for k, p in stored.items() if k != "faostat"})

    def digest(self, on, previous, fao, *, spot_to="2026-12-22", registry=None):
        """What ``build`` makes, on the day ``on`` and after the digest ``previous``, of a status file whose entry of the FAO is ``fao``: no price and no passage moves,
        and the EIA's spot prices are news when ``spot_to`` is a later day."""
        prices = os.path.join(self.tmp, "prices")
        if not os.path.isdir(prices):
            os.makedirs(prices)
            prices_folder(prices)
        updates = {"sources": {"eia-spot": {**self.entry(on), "data_to": spot_to}, "faostat": fao}}
        return C.build(prices_dir=prices, series_dir=os.path.join(self.tmp, "no-passage"), now=datetime.fromisoformat(f"{on}T23:00:00+00:00"), previous=previous,
                       updates=updates, registry=registry or self.registry)

    def december(self):
        """A digest of December 2026, as a weekly job left it: the last news is the EIA's, and the FAO's print is the one that says nothing of the files."""
        self.spot = next(s["name"] for s in self.registry if s["id"] == "eia-spot")
        return {"generated": "2026-12-24T16:51:00Z", "sourcesOn": "2026-12-24",
                "sources": [{"id": "eia-spot", "name": self.spot, "data_to": "2026-12-22", "t": "2026-12-24T16:50:42Z"}],
                "seen": {"weekly": "2026-11-17", "monthly": "2026-10", "passages": None, "sources": {"eia-spot": "2026-12-22||None|None|None", "faostat": self.BEFORE}},
                "entries": [{"id": "2026-12-24-sources", "kind": "sources", "t": "2026-12-24T16:51:00Z", "title": "Sources that published new data",
                             "lines": [f"{self.spot}: data to 22 Dec 2026, checked on 24 Dec 2026"]}]}

    def test_a_newer_file_adds_one_line_to_the_digest_and_to_the_feed_and_the_same_files_add_none(self):
        before = self.december()
        same, added = self.digest("2026-12-30", before, self.entry("2026-12-30", self.HELD))
        self.assertFalse(added)
        self.assertEqual((same["entries"], same["sources"], C.atom(same)), (before["entries"], before["sources"], C.atom(before)))
        for previous in (before, same):
            doc, added = self.digest("2027-04-15", previous, self.entry("2027-04-15", {**self.HELD, "faostat-rfb": "2027-04-02"}))
            self.assertTrue(added)
            line = f"{self.fertilisers}: new release, checked on 15 Apr 2027"
            self.assertEqual([(e["id"], e["lines"]) for e in doc["entries"]], [("2027-04-15-sources", [line]), ("2026-12-24-sources", before["entries"][0]["lines"])])
            self.assertEqual([i["name"] for i in doc["sources"]], [self.fertilisers])
            told = [c.firstChild.data for c in xml_parse(C.atom(doc)).getElementsByTagName("content")]
            self.assertEqual(told, [line, before["entries"][0]["lines"][0]])

    def test_a_line_about_one_file_keeps_its_name_at_the_runs_that_follow_and_takes_the_new_one_of_the_registry(self):
        """The block of the last news is read again at each run, to follow a source that the registry renames: one file must not take the name of both there."""
        newer = self.entry("2027-04-15", {**self.HELD, "faostat-rfb": "2027-04-02"})
        told, _ = self.digest("2027-04-15", self.december(), newer)
        line = f"{self.fertilisers}: new release, checked on 15 Apr 2027"
        self.assertEqual(told["entries"][0]["lines"], [line])
        quiet, added = self.digest("2027-04-21", told, newer)
        self.assertFalse(added)
        self.assertEqual((quiet["entries"], quiet["sources"]), (told["entries"], told["sources"]))
        renamed = [{**s, "name": "FAO, fertilisers"} if s["id"] == "faostat-rfb" else s for s in self.registry]
        doc, added = self.digest("2027-04-21", told, newer, registry=renamed)
        self.assertFalse(added)
        self.assertEqual([i["name"] for i in doc["sources"]], ["FAO, fertilisers"])
        self.assertEqual(doc["entries"][0]["lines"], ["FAO, fertilisers: new release, checked on 15 Apr 2027"])
        # another source has news: it takes the block, and the line about the file stays as it was written
        later, added = self.digest("2027-04-28", quiet, newer, spot_to="2027-04-26")
        self.assertTrue(added)
        self.assertEqual([e["lines"] for e in later["entries"][:2]], [[f"{self.spot}: data to 26 Apr 2027, checked on 28 Apr 2027"], [line]])


class Digest(unittest.TestCase):
    def run_build(self, prices, prev, now, updates, series):
        reg = [{"id": "eia-spot", "name": "EIA spot"}]
        return C.build(prices_dir=prices, series_dir=series, now=now, previous=prev, updates=updates, registry=reg)

    def test_entries_are_added_once_and_only_when_news_arrive(self):
        with tempfile.TemporaryDirectory() as tmp:
            prices = os.path.join(tmp, "prices")
            os.makedirs(prices)
            prices_folder(prices)
            empty = os.path.join(tmp, "none")
            os.makedirs(empty)
            t1 = datetime(2026, 11, 24, 18, 0, tzinfo=timezone.utc)
            upd = {"sources": {"eia-spot": {"last_success": "2026-11-24T17:50:00Z", "data_to": "2026-11-17", "state": {}}}}
            doc, changed = self.run_build(prices, {}, t1, upd, empty)
            self.assertTrue(changed)
            self.assertEqual({e["kind"] for e in doc["entries"]}, {"prices", "monthly"})
            n = len(doc["entries"])
            # the same data on the same day: nothing is added and nothing is replaced
            again, changed = self.run_build(prices, doc, t1 + timedelta(hours=1), upd, empty)
            self.assertFalse(changed)
            self.assertEqual(again["entries"], doc["entries"])
            # the next week: the daily series run to a later day and eia-spot has a new data end
            prices2 = os.path.join(tmp, "prices2")
            os.makedirs(prices2)
            prices_folder(prices2, last="2026-11-24", brent=(99.0, 95.0))
            upd2 = {"sources": {"eia-spot": {"last_success": "2026-12-01T17:50:00Z", "data_to": "2026-11-24", "state": {}}}}
            doc2, changed = self.run_build(prices2, doc, t1 + timedelta(days=7), upd2, empty)
            self.assertTrue(changed)
            kinds = [e["kind"] for e in doc2["entries"][:2]]
            self.assertEqual(set(kinds), {"prices", "sources"})
            self.assertEqual(len(doc2["entries"]), n + 2)  # prices and sources; the monthly series did not move
            self.assertEqual(doc2["entries"][0]["t"] >= doc2["entries"][-1]["t"], True)
            self.assertEqual(len({e["id"] for e in doc2["entries"]}), len(doc2["entries"]))
            self.assertIn("eia-spot", {s["id"] for s in doc2["sources"]})

    def test_a_run_that_finds_no_source_forgets_no_print_and_the_next_run_still_tells_the_change(self):
        """A status file that cannot be read gives no source at all (status.load). The run that meets it must leave the stored prints as
        they are: with none left, the next run would meet every source as for the first time and say nothing of what was published."""
        with tempfile.TemporaryDirectory() as tmp:
            prices = os.path.join(tmp, "prices")
            os.makedirs(prices)
            prices_folder(prices)
            empty = os.path.join(tmp, "none")
            os.makedirs(empty)
            t1 = datetime(2026, 11, 24, 18, 0, tzinfo=timezone.utc)
            upd = {"sources": {"eia-spot": {"last_success": "2026-11-24T17:50:00Z", "data_to": "2026-11-17", "state": {}}}}
            doc, _ = self.run_build(prices, {}, t1, upd, empty)
            stored = doc["seen"]["sources"]
            self.assertEqual(set(stored), {"eia-spot"})
            blind, changed = self.run_build(prices, doc, t1 + timedelta(days=1), {"sources": {}}, empty)
            self.assertFalse(changed)
            self.assertEqual(blind["seen"]["sources"], stored)
            self.assertEqual({k: v for k, v in blind.items() if k != "generated"}, {k: v for k, v in doc.items() if k != "generated"},
                             "a run that finds no source and no new price leaves the digest as it was: the file is not written again")
            upd2 = {"sources": {"eia-spot": {"last_success": "2026-12-01T17:50:00Z", "data_to": "2026-11-24", "state": {}}}}
            doc2, changed = self.run_build(prices, blind, t1 + timedelta(days=7), upd2, empty)
            self.assertTrue(changed)
            self.assertEqual([s["id"] for s in doc2["sources"]], ["eia-spot"])
            self.assertEqual((doc2["entries"][0]["kind"], doc2["entries"][0]["id"]), ("sources", "2026-12-01-sources"))
            self.assertNotEqual(doc2["seen"]["sources"], stored)

    def test_two_runs_on_one_day_keep_the_sources_of_the_first(self):
        """The PortWatch job (Wednesday 19:17) and the prices job (21:43) run on the same UTC day."""
        reg = [{"id": "portwatch", "name": "IMF PortWatch"}, {"id": "eia-spot", "name": "EIA spot"}]
        with tempfile.TemporaryDirectory() as tmp:
            prices = os.path.join(tmp, "prices")
            os.makedirs(prices)
            prices_folder(prices)
            empty = os.path.join(tmp, "none")
            os.makedirs(empty)

            def entry(to, at):
                return {"last_success": at, "data_to": to, "state": {}}

            quiet = {"sources": {"portwatch": entry("2026-11-08", "2026-11-18T19:20:00Z"), "eia-spot": entry("2026-11-10", "2026-11-18T21:50:00Z")}}
            base, _ = C.build(prices_dir=prices, series_dir=empty, now=datetime(2026, 11, 18, 22, 0, tzinfo=timezone.utc), previous={}, updates=quiet, registry=reg)
            day1 = datetime(2026, 11, 25, 19, 30, tzinfo=timezone.utc)
            run1 = {"sources": {"portwatch": entry("2026-11-22", "2026-11-25T19:20:00Z"), "eia-spot": entry("2026-11-10", "2026-11-18T21:50:00Z")}}
            doc1, _ = C.build(prices_dir=prices, series_dir=empty, now=day1, previous=base, updates=run1, registry=reg)
            self.assertEqual([i["id"] for i in doc1["sources"]], ["portwatch"])
            run2 = {"sources": {"portwatch": entry("2026-11-22", "2026-11-25T19:20:00Z"), "eia-spot": entry("2026-11-24", "2026-11-25T21:50:00Z")}}
            doc2, _ = C.build(prices_dir=prices, series_dir=empty, now=day1 + timedelta(hours=2, minutes=15), previous=doc1, updates=run2, registry=reg)
            self.assertEqual(sorted(i["id"] for i in doc2["sources"]), ["eia-spot", "portwatch"])  # the first run's source is still there
            entry_ = next(e for e in doc2["entries"] if e["id"] == "2026-11-25-sources")
            self.assertEqual(len(entry_["lines"]), 2)
            self.assertTrue(any("IMF PortWatch" in l for l in entry_["lines"]) and any("EIA spot" in l for l in entry_["lines"]))
            # a run on the next day does not carry yesterday's sources over
            run3 = {"sources": {"portwatch": entry("2026-11-29", "2026-12-02T19:20:00Z"), "eia-spot": entry("2026-11-24", "2026-11-25T21:50:00Z")}}
            doc3, _ = C.build(prices_dir=prices, series_dir=empty, now=day1 + timedelta(days=7), previous=doc2, updates=run3, registry=reg)
            self.assertEqual([i["id"] for i in doc3["sources"]], ["portwatch"])

    def test_a_line_carried_over_is_written_with_the_words_of_its_source(self):
        """An entry stored with the id of its source ("; eia-spot)") comes out of a rebuild with the words, in the digest and in the feed."""
        with tempfile.TemporaryDirectory() as tmp:
            prices = os.path.join(tmp, "prices")
            os.makedirs(prices)
            prices_folder(prices)
            empty = os.path.join(tmp, "none")
            os.makedirs(empty)
            old = {"generated": "2026-11-18T22:00:00Z", "seen": {"weekly": "2026-11-17", "monthly": "2026-10", "passages": None, "sources": {}}, "entries": [
                {"id": "2026-11-18-prices", "kind": "prices", "t": "2026-11-18T22:00:00Z", "title": "Price moves, week to 17 Nov 2026",
                 "lines": ["Brent: +3.1% in the week to 17 Nov 2026 (90.16 to 92.94 USD/bbl; eia-spot)", "Copper: -1.0% in the week to 17 Nov 2026 (5 to 4.95 USD/t; x-id)"]},
                {"id": "2026-11-18-monthly", "kind": "monthly", "t": "2026-11-18T22:00:00Z", "title": "Monthly prices for Oct 2026",
                 "lines": ["Pink: +1.0% in Oct 2026 (1 to 1.01 USD; wb-pink)", "Index: +2.0% in Oct 2026 (1 to 1.02 USD; EIA, source: Refinitiv)"]},
                {"id": "2026-11-18-passages", "kind": "passages", "t": "2026-11-18T22:00:00Z", "title": "Chokepoint traffic to 15 Nov 2026",
                 "lines": ["Suez Canal: 40.0 vessels a day in the last week, +5% on the 4 weeks before and +2% on the 365 days before (IMF PortWatch, to 15 Nov 2026)",
                           "Strait of Hormuz: 2.3 vessels a day in the last week, −40% on the 4 weeks before and −90% on the 365 days before (IMF PortWatch, to 15 Nov 2026)"]}]}
            now = datetime(2026, 11, 25, 18, 0, tzinfo=timezone.utc)
            doc, _ = C.build(prices_dir=prices, series_dir=empty, now=now, previous=old, updates={"sources": {}}, registry=[])
            lines = {e["id"]: e["lines"] for e in doc["entries"]}
            self.assertEqual(lines["2026-11-18-prices"], ["Brent: +3.1% in the week to 17 Nov 2026 (90.16 to 92.94 USD/bbl; EIA, source: Refinitiv)",
                                                          "Copper: -1.0% in the week to 17 Nov 2026 (5 to 4.95 USD/t; x-id)"])     # a source without words keeps its id
            self.assertEqual(lines["2026-11-18-monthly"], ["Pink: +1.0% in Oct 2026 (1 to 1.01 USD; World Bank)",
                                                           "Index: +2.0% in Oct 2026 (1 to 1.02 USD; EIA, source: Refinitiv)"])    # a line already in words is unchanged
            # a count of PortWatch is that of the ships seen on AIS: a line stored before it said so is written again with the words, and a passage
            # that many ships cross with AIS off carries its sentence
            note = C.ais_notes()["Strait of Hormuz"]
            self.assertEqual(lines["2026-11-18-passages"], [
                "Suez Canal: 40.0 vessels a day seen on AIS in the last week, +5% on the 4 weeks before and +2% on the 365 days before (IMF PortWatch, to 15 Nov 2026)",
                f"Strait of Hormuz: 2.3 vessels a day seen on AIS in the last week, −40% on the 4 weeks before and −90% on the 365 days before (IMF PortWatch, to 15 Nov 2026). {note}"])
            feed = C.atom(doc)
            self.assertIn("; EIA, source: Refinitiv)", feed)
            self.assertIn("; World Bank)", feed)
            self.assertNotIn("eia-spot)", feed)
            self.assertNotIn("wb-pink)", feed)
            # a second pass changes nothing
            again, _ = C.build(prices_dir=prices, series_dir=empty, now=now, previous=doc, updates={"sources": {}}, registry=[])
            self.assertEqual(again["entries"], doc["entries"])
            self.assertEqual(C.atom(again), feed)
            for sid, word in C.SOURCE_WORDS.items():
                self.assertEqual(C.reword(f"N: +1.0% in Oct 2026 (1 to 2 USD; {sid})"), f"N: +1.0% in Oct 2026 (1 to 2 USD; {word})")
                self.assertEqual(C.reword(f"N: +1.0% in Oct 2026 (1 to 2 USD; {word})"), f"N: +1.0% in Oct 2026 (1 to 2 USD; {word})")

    def test_a_source_renamed_in_the_registry_is_renamed_where_its_name_was_stored(self):
        """The digest stores the name of a source with the date it published, and a line of the feed starts with it: both follow a
        new name of the registry at the next run, a source the registry no longer holds keeps its stored name, and no other line moves."""
        self.enterContext(mock.patch.dict(C.SOURCES_OF, {"two-in-one": ["faostat", "wna"]}))  # a status entry that feeds two sources of the registry
        with tempfile.TemporaryDirectory() as tmp:
            prices = os.path.join(tmp, "prices")
            os.makedirs(prices)
            prices_folder(prices)
            empty = os.path.join(tmp, "none")
            os.makedirs(empty)
            old = {"generated": "2026-11-25T22:00:00Z", "sourcesOn": "2026-11-25",
                   "seen": {"weekly": "2026-11-17", "monthly": "2026-10", "passages": None, "sources": {}},
                   "sources": [{"id": "dallasfed", "name": "Index of activity", "data_to": "2026-10", "t": "2026-11-25T20:38:17Z"},
                               {"id": "gone", "name": "A source of before", "data_to": None, "t": "2026-11-25T20:38:17Z"},
                               {"id": "two-in-one", "name": "FAO and WNA of before", "data_to": "2024", "t": "2026-11-25T20:38:17Z"}],
                   "entries": [
                       {"id": "2026-11-25-sources", "kind": "sources", "t": "2026-11-25T22:00:00Z", "title": "Sources that published new data",
                        "lines": ["Index of activity: data to Oct 2026, checked on 25 Nov 2026", "A source of before: new release, checked on 25 Nov 2026",
                                  "FAO and WNA of before: data to 2024, checked on 25 Nov 2026"]},
                       {"id": "2026-11-18-prices", "kind": "prices", "t": "2026-11-18T22:00:00Z", "title": "Price moves, week to 17 Nov 2026",
                        "lines": ["Index of activity: +3.1% in the week to 17 Nov 2026 (90.16 to 92.94 USD/bbl; x-id)"]}]}
            reg = [{"id": "dallasfed", "name": "The Bank, index of activity"}, {"id": "faostat", "name": "FAO"}, {"id": "wna", "name": "WNA"}]
            now = datetime(2026, 11, 26, 3, 0, tzinfo=timezone.utc)
            doc, added = C.build(prices_dir=prices, series_dir=empty, now=now, previous=old, updates={"sources": {}}, registry=reg)
            self.assertFalse(added)                                     # a new name is not news: no entry is added
            self.assertEqual([i["name"] for i in doc["sources"]], ["The Bank, index of activity", "A source of before", "FAO and WNA"])
            lines = {e["id"]: e["lines"] for e in doc["entries"]}
            self.assertEqual(lines["2026-11-25-sources"], ["The Bank, index of activity: data to Oct 2026, checked on 25 Nov 2026",
                                                           "A source of before: new release, checked on 25 Nov 2026",
                                                           "FAO and WNA: data to 2024, checked on 25 Nov 2026"])
            self.assertEqual(lines["2026-11-18-prices"], old["entries"][1]["lines"])   # a line of another kind is not a source's line
            self.assertEqual(doc["generated"], old["generated"])
            feed = C.atom(doc)
            self.assertIn("The Bank, index of activity: data to Oct 2026", feed)
            self.assertNotIn("\nIndex of activity: data to", feed)
            again, _ = C.build(prices_dir=prices, series_dir=empty, now=now, previous=doc, updates={"sources": {}}, registry=reg)
            self.assertEqual({k: v for k, v in again.items()}, {k: v for k, v in doc.items()})   # a second pass changes nothing
            # without the registry (or with an empty one) nothing is renamed
            bare, _ = C.build(prices_dir=prices, series_dir=empty, now=now, previous=old, updates={"sources": {}}, registry=[])
            self.assertEqual(bare["sources"], old["sources"])
            self.assertEqual(bare["entries"][0]["lines"], old["entries"][0]["lines"])

    def test_a_source_renamed_while_it_is_not_in_the_last_block_keeps_its_old_name_in_the_older_entries(self):
        """The limit of the rule, as it is: the names followed are those of the sources of the previous file's block, the last run that reported
        sources. A line of an older "sources" entry about a source that is not in that block keeps the name it was written with, whatever the
        registry says now; it leaves the feed, which keeps KEEP entries, as newer ones arrive."""
        with tempfile.TemporaryDirectory() as tmp:
            prices = os.path.join(tmp, "prices")
            os.makedirs(prices)
            prices_folder(prices)
            empty = os.path.join(tmp, "none")
            os.makedirs(empty)
            old = {"generated": "2026-11-25T22:00:00Z", "sourcesOn": "2026-11-25",
                   "seen": {"weekly": "2026-11-17", "monthly": "2026-10", "passages": None, "sources": {}},
                   # the last run reported one source: the other one was only in the run of the week before
                   "sources": [{"id": "dallasfed", "name": "Index of activity", "data_to": "2026-10", "t": "2026-11-25T20:38:17Z"}],
                   "entries": [
                       {"id": "2026-11-25-sources", "kind": "sources", "t": "2026-11-25T22:00:00Z", "title": "Sources that published new data",
                        "lines": ["Index of activity: data to Oct 2026, checked on 25 Nov 2026"]},
                       {"id": "2026-11-18-sources", "kind": "sources", "t": "2026-11-18T22:00:00Z", "title": "Sources that published new data",
                        "lines": ["Index of activity: data to Sep 2026, checked on 18 Nov 2026", "Old name of the bank: new release, checked on 18 Nov 2026"]}]}
            # the registry has a new name for both sources
            reg = [{"id": "dallasfed", "name": "The Bank, index of activity"}, {"id": "bls", "name": "New name of the bank"}]
            now = datetime(2026, 11, 26, 3, 0, tzinfo=timezone.utc)
            doc, _ = C.build(prices_dir=prices, series_dir=empty, now=now, previous=old, updates={"sources": {}}, registry=reg)
            lines = {e["id"]: e["lines"] for e in doc["entries"]}
            self.assertEqual(lines["2026-11-25-sources"], ["The Bank, index of activity: data to Oct 2026, checked on 25 Nov 2026"])
            # the source of the last block is followed in every entry that holds its old name, the one that is not in the block is not
            self.assertEqual(lines["2026-11-18-sources"], ["The Bank, index of activity: data to Sep 2026, checked on 18 Nov 2026",
                                                           "Old name of the bank: new release, checked on 18 Nov 2026"])
            self.assertEqual(C.renamed_names(old["sources"], reg), {"Index of activity": "The Bank, index of activity"})
        # what the docstring and the comment of build() say
        doc_of = C.renamed_names.__doc__
        self.assertIn("only for a source that is in that block", doc_of)
        self.assertIn("keeps its old name in the older entries", doc_of)
        with open(os.path.join(ROOT, "pipeline", "common", "changes.py"), encoding="utf-8") as fh:
            self.assertIn("Only\n    # the sources of the previous run's block are followed", fh.read())

    def test_a_former_name_is_followed_in_every_entry_whatever_the_last_block_holds(self):
        """A job that runs between the renaming of a source and the rebuild of the digest moves the source out of the block of the last
        run (it happened on 26 November 2026: the port step reported alone): the names of FORMER_NAMES are followed all the same."""
        with tempfile.TemporaryDirectory() as tmp:
            prices = os.path.join(tmp, "prices")
            os.makedirs(prices)
            prices_folder(prices)
            empty = os.path.join(tmp, "none")
            os.makedirs(empty)
            old = {"generated": "2026-11-26T02:20:00Z", "sourcesOn": "2026-11-26",
                   "seen": {"weekly": "2026-11-17", "monthly": "2026-10", "passages": None, "sources": {}},
                   "sources": [{"id": "ports", "name": "Port calls", "data_to": "2026-11-22", "t": "2026-11-26T02:20:00Z"}],
                   "entries": [
                       {"id": "2026-11-26-sources", "kind": "sources", "t": "2026-11-26T02:20:00Z", "title": "Sources that published new data",
                        "lines": ["Port calls: data to 22 Nov 2026, checked on 26 Nov 2026"]},
                       {"id": "2026-11-25-sources", "kind": "sources", "t": "2026-11-25T22:00:00Z", "title": "Sources that published new data",
                        "lines": ["Name of before: data to Oct 2026, checked on 25 Nov 2026", "Another of before: new release, checked on 25 Nov 2026"]},
                       {"id": "2026-11-25-prices", "kind": "prices", "t": "2026-11-25T21:00:00Z", "title": "Price moves",
                        "lines": ["Name of before: +3.1% in the week to 17 Nov 2026 (90.16 to 92.94 USD/bbl; x-id)"]}]}
            reg = [{"id": "ports", "name": "Port calls"}, {"id": "idx", "name": "The Bank, name of today"}, {"id": "other", "name": "Another of before"}]
            now = datetime(2026, 11, 26, 6, 0, tzinfo=timezone.utc)
            with mock.patch.dict(C.FORMER_NAMES, {"Name of before": "idx", "Never used": "gone", "Another of before": "other"}, clear=True):
                doc, added = C.build(prices_dir=prices, series_dir=empty, now=now, previous=old, updates={"sources": {}}, registry=reg)
                again, _ = C.build(prices_dir=prices, series_dir=empty, now=now, previous=doc, updates={"sources": {}}, registry=reg)
            self.assertFalse(added)
            lines = {e["id"]: e["lines"] for e in doc["entries"]}
            self.assertEqual(lines["2026-11-25-sources"], ["The Bank, name of today: data to Oct 2026, checked on 25 Nov 2026",
                                                           "Another of before: new release, checked on 25 Nov 2026"])   # a name that is still the registry's is left
            self.assertEqual(lines["2026-11-26-sources"], old["entries"][0]["lines"])
            self.assertEqual(lines["2026-11-25-prices"], old["entries"][2]["lines"])                                   # a line of another kind is not a source's line
            self.assertEqual(again, doc)                                                                               # a second pass changes nothing

    def test_the_former_names_are_names_the_registry_no_longer_gives(self):
        with open(os.path.join(ROOT, "data", "sources.json"), encoding="utf-8") as fh:
            names = {s["id"]: s["name"] for s in json.load(fh)}
        for was, sid in C.FORMER_NAMES.items():
            self.assertIn(sid, names, was)
            self.assertNotEqual(names[sid], was, sid)
            self.assertNotIn(was, names.values(), was)      # no other source carries a former name: a line could not be told apart

    def test_every_line_of_the_committed_digest_about_a_source_starts_with_a_name_of_the_registry(self):
        """In every entry, not only the last block: a source renamed in the registry is followed by a rebuild of the digest (and, when a job has
        run in between, by its former name in FORMER_NAMES) before the change is published."""
        with open(os.path.join(ROOT, "data", "sources.json"), encoding="utf-8") as fh:
            names = {s["id"]: s["name"] for s in json.load(fh)}
        with open(os.path.join(ROOT, "data", "_status", "changes.json"), encoding="utf-8") as fh:
            doc = json.load(fh)
        known = set(names.values()) | {" and ".join(names[s] for s in ids) for ids in C.SOURCES_OF.values() if all(s in names for s in ids)}
        for e in doc["entries"]:
            if e["kind"] != "sources":
                continue
            for line in e["lines"]:
                self.assertTrue(any(line.startswith(n + ": ") for n in known), (e["id"], line))
        with open(os.path.join(ROOT, "web", "public", "changes.atom"), encoding="utf-8") as fh:
            feed = fh.read()
        for was in C.FORMER_NAMES:
            self.assertNotIn("\n" + was + ": ", feed)
            self.assertNotIn(">" + was + ": ", feed)

    def test_the_committed_digest_names_its_sources_as_the_registry_does(self):
        """After a source is renamed in the registry the digest is rebuilt (pipeline/common/changes.py) before the change is published."""
        with open(os.path.join(ROOT, "data", "sources.json"), encoding="utf-8") as fh:
            reg = json.load(fh)
        with open(os.path.join(ROOT, "data", "_status", "changes.json"), encoding="utf-8") as fh:
            doc = json.load(fh)
        self.assertEqual(C.renamed_names(doc.get("sources"), reg), {})
        names = {s["id"]: s["name"] for s in reg}
        for i in doc.get("sources") or []:
            ids = C.sources_named(i)
            if all(s in names for s in ids):
                want = " and ".join(names[s] for s in ids)
                for e in doc["entries"]:
                    if e["kind"] == "sources" and e["t"][:10] == doc.get("sourcesOn"):
                        self.assertTrue(any(l.startswith(want + ": ") for l in e["lines"]), (i["id"], e["lines"]))

    def test_no_line_of_the_feed_built_from_the_committed_digest_ends_with_the_id_of_a_source_that_has_words(self):
        """The feed is rebuilt from changes.json at the release: whatever ids the committed file holds, the feed it makes has none (nothing is written)."""
        with open(os.path.join(ROOT, "data", "_status", "changes.json"), encoding="utf-8") as fh:
            committed = json.load(fh)
        doc, _ = C.build(previous=committed)
        ids = "|".join(C.SOURCE_WORDS)
        for text in (C.atom(doc), json.dumps(doc["entries"], indent=0)):
            self.assertEqual([l for l in text.splitlines() if re.search(rf"; ({ids})\)\W*$", l)], [])
        self.assertTrue(doc["entries"])

    def test_feed_is_valid_atom(self):
        doc = {"generated": "2026-11-24T18:00:00Z", "entries": [
            {"id": "2026-11-24-prices", "kind": "prices", "t": "2026-11-24T18:00:00Z", "title": "Price moves & more <week>", "lines": ["A: +1.0% <b>", "B & C"]}]}
        parsed = xml_parse(C.atom(doc))
        self.assertEqual(parsed.documentElement.tagName, "feed")
        self.assertEqual(parsed.getElementsByTagName("entry").length, 1)
        self.assertEqual(parsed.getElementsByTagName("title")[1].firstChild.data, "Price moves & more <week>")
        self.assertIn("<b>", parsed.getElementsByTagName("content")[0].firstChild.data)

    def test_the_published_feed_is_valid_xml(self):
        path = os.path.join(ROOT, "web", "public", "changes.atom")
        if not os.path.exists(path):
            self.skipTest("no feed yet")
        parsed = xml.dom.minidom.parse(path)
        self.assertEqual(parsed.documentElement.getAttribute("xmlns"), "http://www.w3.org/2005/Atom")
        changes = json.load(open(os.path.join(ROOT, "data", "_status", "changes.json")))
        self.assertEqual(parsed.getElementsByTagName("entry").length, len(changes["entries"]))
        self.assertNotIn("last_error", json.dumps(changes))


def xml_parse(text):
    return xml.dom.minidom.parseString(text.encode("utf-8"))


class YearAloneDataTo(unittest.TestCase):
    """A source that is dated by a year alone (usda-psd: the largest marketing year of the file; usgs-mcs: the year of the edition) that publishes new data
    must not stop the digest: it crashed the run of 16 December 2026, the first with new annual data, which then announced nothing."""

    def status_file(self):
        with open(os.path.join(ROOT, "data", "_status", "updates.json"), encoding="utf-8") as fh:
            return json.load(fh)

    def registry(self):
        with open(os.path.join(ROOT, "data", "sources.json"), encoding="utf-8") as fh:
            return json.load(fh)

    def everything_published(self):
        upd = self.status_file()
        seen = {k: "an earlier print" for k, e in upd["sources"].items() if e.get("last_success") and not k.startswith("build-")}
        items, _ = C.published(upd, self.registry(), seen)
        self.assertEqual(sorted(i["id"] for i in items), sorted(seen), "every source of the status file is taken as having published")
        return upd, items

    def test_every_shape_of_data_to_that_the_status_file_records_has_a_sentence(self):
        upd, items = self.everything_published()
        lines = C.lines_sources(items)  # no exception, whatever the shape
        self.assertEqual(len(lines), len(items))
        by_id = dict(zip((i["id"] for i in items), lines))
        shapes = set()
        for i in items:
            to = i.get("data_to")
            if to is None:
                want, shape = "new release", "none"
            elif re.fullmatch(r"\d{4}-\d{2}-\d{2}", to):
                y, m, d = to.split("-")
                want, shape = f"data to {int(d)} {C.MON[int(m) - 1]} {y}", "day"
            elif re.fullmatch(r"\d{4}-\d{2}", to):
                y, m = to.split("-")
                want, shape = f"data to {C.MON[int(m) - 1]} {y}", "month"
            else:
                self.assertRegex(to, r"^\d{4}$", f"{i['id']}: a shape that this test does not know")
                want = f"the {to} edition" if i["id"] == "usgs-mcs" else "new release"
                shape = "year"
            shapes.add(shape)
            self.assertEqual(by_id[i["id"]], f"{i['name']}: {want}, checked on {C.day_label(i['t'])}", i["id"])
        self.assertEqual(shapes, {"none", "day", "month", "year"}, "the status file records the four shapes")
        # The shapes are a rule of the kinds of source that every job keeps, not a state that a monthly update moves: the annual job writes the largest
        # marketing year of the file (usda-psd) and the year of the edition (usgs-mcs) as a year alone (update_annual.py: src_usda and src_usgs), the
        # weekly jobs a day or a month, and a job that reads no date (a builder, a file that holds none) records none. A new edition of the USDA
        # file changes the year, never its shape.
        # the two sources that record a year alone
        psd = next(i for i in items if i["id"] == "usda-psd")
        usgs = next(i for i in items if i["id"] == "usgs-mcs")
        self.assertRegex(psd["data_to"], r"^\d{4}$")
        self.assertRegex(usgs["data_to"], r"^\d{4}$")
        self.assertIn(": new release, checked on ", by_id["usda-psd"])
        self.assertIn(f": the {usgs['data_to']} edition, checked on ", by_id["usgs-mcs"])

    def test_a_year_alone_is_the_edition_only_for_a_source_that_staleness_keeps_by_edition(self):
        from common import staleness
        editions = sorted(k for k, (kind, _) in staleness.TRACKED.items() if kind == "edition")
        self.assertEqual(editions, ["usgs-mcs"])
        self.assertEqual(C.data_to_words("usgs-mcs", "2026"), "the 2026 edition")
        self.assertEqual(C.data_to_words("usda-psd", "2027"), "new release")
        self.assertEqual(C.data_to_words("bls", "2026"), "new release")
        self.assertEqual(C.data_to_words("bls", "2026-10"), "data to Oct 2026")
        self.assertEqual(C.data_to_words("eia-spot", "2026-11-17"), "data to 17 Nov 2026")
        for odd in (None, "", "junk", "2026-13", "2026-00-10", "20261117"):
            self.assertEqual(C.data_to_words("usgs-mcs", odd), "new release", repr(odd))

    def test_day_label_does_not_raise_on_a_year_alone(self):
        self.assertEqual(C.day_label("2027"), "2027")
        self.assertEqual(C.day_label("2026-10"), "Oct 2026")
        self.assertEqual(C.day_label("2026-11-17"), "17 Nov 2026")
        self.assertEqual(C.day_label("2026-11-17T22:00:00Z"), "17 Nov 2026")
        for odd in ("", "junk", "2026-13"):
            self.assertEqual(C.day_label(odd), odd)

    def test_the_run_that_brings_a_new_psd_year_is_announced_in_the_digest_and_the_feed(self):
        reg = [{"id": "usda-psd", "name": "USDA Production, Supply and Distribution"}, {"id": "usgs-mcs", "name": "USGS Mineral Commodity Summaries"}]
        with tempfile.TemporaryDirectory() as tmp:
            prices = os.path.join(tmp, "prices")
            os.makedirs(prices)
            prices_folder(prices)
            empty = os.path.join(tmp, "none")
            os.makedirs(empty)
            before = {"sources": {"usda-psd": {"last_success": "2026-11-15T22:30:00Z", "data_to": "2026", "state": {}},
                                  "usgs-mcs": {"last_success": "2026-11-15T22:30:00Z", "data_to": "2026", "state": {}}}}
            t0 = datetime(2026, 11, 15, 23, 0, tzinfo=timezone.utc)
            first, _ = C.build(prices_dir=prices, series_dir=empty, now=t0, previous={}, updates=before, registry=reg)
            after = {"sources": {"usda-psd": {"last_success": "2026-12-16T22:30:00Z", "data_to": "2027", "state": {"rows": 1}},
                                 "usgs-mcs": before["sources"]["usgs-mcs"]}}
            t1 = datetime(2026, 12, 16, 23, 0, tzinfo=timezone.utc)
            doc, changed = C.build(prices_dir=prices, series_dir=empty, now=t1, previous=first, updates=after, registry=reg)
            self.assertTrue(changed)
            entry = next(e for e in doc["entries"] if e["kind"] == "sources" and e["t"].startswith("2026-12-16"))
            self.assertEqual(entry["title"], "Sources that published new data")
            self.assertEqual(entry["lines"], ["USDA Production, Supply and Distribution: new release, checked on 16 Dec 2026"])
            self.assertEqual([s["id"] for s in doc["sources"]], ["usda-psd"])
            self.assertIn("USDA Production, Supply and Distribution: new release, checked on 16 Dec 2026", C.atom(doc))


class Calendar(unittest.TestCase):
    def test_cron_forms(self):
        self.assertEqual(C.parse_cron("17 19 * * 3")["text"], "every Wednesday at 19:17 UTC")
        self.assertEqual(C.parse_cron("17 22 15 * *")["text"], "the 15th of each month at 22:17 UTC")
        self.assertEqual(C.parse_cron("0 */4 * * *"), None)

    def test_jobs_are_read_from_the_workflows_and_cover_every_scheduled_source(self):
        jobs = C.jobs()
        self.assertEqual({j["id"] for j in jobs}, set(C.JOBS))
        registry = {s["id"] for s in json.load(open(os.path.join(ROOT, "data", "sources.json")))}
        for j in jobs:
            self.assertTrue(j["runs"], j["id"])
            for s in j["sources"]:
                self.assertIn(s, registry)
        # the job names are the workflow names
        with open(os.path.join(ROOT, ".github", "workflows", "update-portwatch.yml")) as fh:
            self.assertIn("name: " + next(j for j in jobs if j["id"] == "update-portwatch")["name"], fh.read())

    def test_every_scheduled_workflow_runs_the_digest_and_commits_the_feed(self):
        for name in ("update-prices", "update-portwatch", "update-annual"):
            with open(os.path.join(ROOT, ".github", "workflows", name + ".yml")) as fh:
                text = fh.read()
            self.assertIn("python pipeline/common/changes.py", text, name)
            self.assertIn("web/public/changes.atom", text, name)


if __name__ == "__main__":
    unittest.main()
