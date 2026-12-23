"""The weekly prices job (pipeline/prices/fetch_prices.py): how it reads the twelve EIA daily series, and what it records when series are refused.

The twelve series are read through the EIA's programmatic interface in two requests, one for the eleven petroleum series and one for Henry Hub, each
for the recent days only. A series is refused when its rows are not what the served series can take (no row, another unit, an older latest day, the rows
of another series), a whole request when the interface does not answer it, and the whole run after a key error or a refusal of the host. The error
recorded is "<n> of <total> series refused (<the first reason>): <file codes, comma separated>": the reason whole, then the codes that fit in what the
status file keeps.

No request is made here: the client's runner is a replay of the saved answers of pipeline/tests/fixtures or a stub, the downloader fails the test if
it is reached, the served series are a cut of their last days in a temporary folder, and the status file is a temporary one.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_weekly_prices_job.py"
"""
import builtins
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import date, timedelta
from unittest import mock

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "prices"))
sys.path.insert(0, os.path.join(ROOT, "pipeline"))

import build_prices as P  # noqa: E402
import fetch_prices as F  # noqa: E402
from common import eia_api, fetch, status  # noqa: E402

FIXTURES = os.path.join(ROOT, "pipeline", "tests", "fixtures")
CODES = list(P.EIA)
PETROLEUM = [c for c in CODES if not c.startswith("RNG")]
EPOCH = date(1970, 1, 1)
MARKER = "not-a-key-marker"  # a word that cannot be taken for a key
SPOT, HENRY_HUB = "v2/petroleum/pri/spt/data", "v2/natural-gas/pri/fut/data"
# the two addresses of a run whose twelve series end on 15 December 2026, as they were asked on 22 December 2026
SPOT_ADDRESS = ("https://api.eia.gov/v2/petroleum/pri/spt/data?frequency=daily&data[0]=value&facets[series][]=RBRTE&facets[series][]=RWTC"
                "&facets[series][]=EER_EPMRU_PF4_Y35NY_DPG&facets[series][]=EER_EPD2DXL0_PF4_Y35NY_DPG&facets[series][]=EER_EPD2F_PF4_Y35NY_DPG"
                "&facets[series][]=EER_EPJK_PF4_RGC_DPG&facets[series][]=EER_EPLLPA_PF4_Y44MB_DPG&facets[series][]=EER_EPMRU_PF4_RGC_DPG"
                "&facets[series][]=EER_EPMRR_PF4_Y05LA_DPG&facets[series][]=EER_EPD2DXL0_PF4_RGC_DPG&facets[series][]=EER_EPD2DC_PF4_Y05LA_DPG"
                "&start=2026-11-10&sort[0][column]=series&sort[0][direction]=asc&sort[1][column]=period&sort[1][direction]=asc&offset=0&length=5000")
HENRY_HUB_ADDRESS = ("https://api.eia.gov/v2/natural-gas/pri/fut/data?frequency=daily&data[0]=value&facets[series][]=RNGWHHD&start=2026-11-10"
                     "&sort[0][column]=series&sort[0][direction]=asc&sort[1][column]=period&sort[1][direction]=asc&offset=0&length=5000")


def fixture(name):
    with open(os.path.join(FIXTURES, name), encoding="utf-8") as fh:
        return json.load(fh)


OTHER = fixture("eia_api_other_answers.json")
SERVED = fixture("eia_spot_served_days.json")["series"]


def day(n):
    return str(EPOCH + timedelta(days=n))


class Recorder:
    """Stands in for the status module in main(): keeps what would be recorded."""

    def __init__(self):
        self.calls = []

    def get(self, source):
        return {}

    def record_success(self, source, **kw):
        self.calls.append(("ok", source))

    def record_failure(self, source, error, **kw):
        self.calls.append(("fail", source, str(error)))


class Job(unittest.TestCase):
    """The folders, the status file and the runner of a test: nothing of the repository is written and nothing is asked."""

    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._dir.cleanup)
        tmp = self._dir.name
        self.out = io.StringIO()
        quiet = contextlib.redirect_stdout(self.out)
        quiet.__enter__()
        self.addCleanup(quiet.__exit__, None, None, None)
        self.prices, self.raw, self.stage = (os.path.join(tmp, n) for n in ("prices", "raw-eia-spot", "stage"))
        for folder in (self.prices, self.stage):
            os.makedirs(folder)
        self.serve(SERVED)
        self.asked, self.slept = [], []
        self.answers = {}  # route -> [(status, body), ...]: what the runner answers for it, in turn (the last one again); else the saved answers
        self.replay = eia_api.replay(FIXTURES)

        def runner(url):
            self.asked.append(url)
            route = eia_api.asked(url)[0]
            if route in self.answers:
                turn = len([a for a in self.asked if eia_api.asked(a)[0] == route])
                return self.answers[route][min(turn, len(self.answers[route])) - 1]
            return self.replay(url)

        def no_download(*a, **k):
            raise AssertionError("the downloader was reached: the EIA series are read through the client of the interface")

        for obj, name, value in ((status, "UPDATES", os.path.join(tmp, "updates.json")), (status, "LOG", os.path.join(tmp, "log.jsonl")), (status, "DIR", tmp),
                                 (F, "DATA_PRICES", self.prices), (F, "RAW_EIA", self.raw), (eia_api, "RUNNER", runner), (eia_api, "_last_end", None),
                                 (eia_api, "_now", lambda: 1000.0), (eia_api.time, "sleep", self.slept.append), (fetch, "download", no_download)):
            p = mock.patch.object(obj, name, value)
            p.start()
            self.addCleanup(p.stop)

    def serve(self, series):
        for sid, doc in series.items():
            with open(os.path.join(self.prices, sid + ".json"), "w", encoding="utf-8") as fh:
                json.dump({"id": sid, "freq": "D", "d": doc["d"], "v": doc["v"]}, fh, separators=(",", ":"))

    def read(self, last=None):
        """fetch_eia with `last` as the latest days of the run before: (info, error, updated)."""
        with mock.patch.object(status, "get", lambda source: {"state": {"last": dict(last or {})}}):
            return F.fetch_eia(self.stage)

    def again(self):
        """Before another reading in the same test: nothing was asked before it."""
        del self.asked[:]
        del self.slept[:]
        eia_api._last_end = None

    def windows(self):
        return sorted(os.listdir(self.raw)) if os.path.isdir(self.raw) else []

    def spot_with(self, change):
        """The petroleum route answers its saved window with the rows changed by `change(rows) -> rows`."""
        doc = fixture("eia_api_spot_window.json")
        doc["response"]["data"] = change(doc["response"]["data"])
        doc["response"]["total"] = str(len(doc["response"]["data"]))
        self.answers[SPOT] = [(200, json.dumps(doc))]

    def lines(self, containing):
        return [ln for ln in self.out.getvalue().splitlines() if containing in ln]

    def main_records(self):
        """main() with every other source and the build stubbed: (what was recorded for eia-spot, how many builds were started)."""
        recorder, rebuilt = Recorder(), []
        stubs = {"status": recorder, "fetch_pink": lambda stage: (None, "not tested here"), "fetch_fx": lambda stage: (None, "not tested here", False),
                 "fetch_freight": lambda stage: {s: (None, None, False) for s in F.FREIGHT_SOURCES}, "rebuild": lambda: rebuilt.append(1),
                 "late_series": lambda: {}, "closed_series": lambda: {}}
        with contextlib.ExitStack() as stack:
            for name, value in stubs.items():
                stack.enter_context(mock.patch.object(F, name, value))
            F.main()
        (record,) = [c for c in recorder.calls if c[1] == "eia-spot"]
        return record, len(rebuilt)


class TwelveSeriesInTwoRequests(Job):
    def merged_length(self, sid, start="2026-11-10"):
        """The days a series holds once its window is added, counted here without the builder's function."""
        rows = fixture("eia_api_henry_hub_window.json" if sid == "hh-d" else "eia_api_spot_window.json")["response"]["data"]
        code = next(c for c, v in P.EIA.items() if v[0] == sid)
        with open(os.path.join(self.prices, sid + ".json"), encoding="utf-8") as fh:
            days = {day(d) for d in json.load(fh)["d"]}
        return len(days | {r["period"] for r in rows if r["series"] + "d" == code and r["value"] is not None and r["period"] >= start})

    def test_the_twelve_series_are_read_from_the_two_windows(self):
        self.assertEqual(len(CODES), 12)
        info, err, updated = self.read({c: "2026-12-15" for c in CODES})
        self.assertEqual((err, updated), (None, 12))
        self.assertEqual(self.asked, [SPOT_ADDRESS, HENRY_HUB_ADDRESS])
        self.assertEqual(self.windows(), sorted(c + ".json" for c in CODES))
        self.assertEqual(info["state"]["last"], {c: "2026-12-15" for c in CODES})
        self.assertEqual(info["data_to"], "2026-12-15")
        self.assertEqual(info["records"], sum(self.merged_length(v[0]) for v in P.EIA.values()))
        self.assertEqual(info["records"], sum(len(doc["d"]) for doc in SERVED.values()), "these windows add no day to the served series")
        self.assertEqual(self.slept, [eia_api.PAUSE], "one pause, between the two requests")
        self.assertEqual(self.lines("failed:"), [])
        self.assertEqual(self.lines("EIA RBRTEd"), ["  EIA RBRTEd 2026-12-15 %d" % len(SERVED["brent-d"]["d"])])
        self.assertEqual(self.lines("api.eia.gov"), ["  EIA api.eia.gov/v2/petroleum/pri/spt/data offset 0: HTTP 200, 276 rows of 276",
                                                     "  EIA api.eia.gov/v2/natural-gas/pri/fut/data offset 0: HTTP 200, 25 rows of 25"])

    def test_the_lines_of_a_run_come_in_the_order_the_guide_gives(self):
        """The line of a request, then the lines of its series: the guide tells the reader of the first run on GitHub what to look for, in that order."""
        self.read({c: "2026-12-15" for c in CODES})
        printed = [ln.split()[1] for ln in self.out.getvalue().splitlines() if ln.startswith("  EIA ")]
        self.assertEqual(printed, ["api.eia.gov/" + SPOT] + PETROLEUM + ["api.eia.gov/" + HENRY_HUB, "RNGWHHDd"])
        self.assertEqual(len(PETROLEUM), 11)
        with open(os.path.join(ROOT, "docs", "UPDATING.md"), encoding="utf-8") as fh:
            guide = " ".join(fh.read().split())
        self.assertIn(f"the line `EIA api.eia.gov/{SPOT} offset 0: HTTP 200, <rows> rows of <total>`, "
                      "then eleven lines `EIA <file code> <latest day> <observations>`, "
                      f"then the line `EIA api.eia.gov/{HENRY_HUB} offset 0: HTTP 200, <rows> rows of <total>` "
                      "and the line `EIA RNGWHHDd <latest day> <observations>`;", guide)
        self.assertNotIn("twelve lines `EIA <file code>", guide)

    def test_a_window_file_holds_the_rows_as_the_interface_gave_them(self):
        self.read()
        with open(os.path.join(self.raw, "RNGWHHDd.json"), encoding="utf-8") as fh:
            doc = json.load(fh)
        rows = fixture("eia_api_henry_hub_window.json")["response"]["data"]
        self.assertEqual(sorted(doc), ["description", "route", "rows", "series", "start", "units"])
        self.assertEqual((doc["series"], doc["description"], doc["units"], doc["route"], doc["start"]),
                         ("RNGWHHD", rows[0]["series-description"], "$/MMBTU", HENRY_HUB, "2026-11-10"))
        self.assertEqual(doc["rows"], [[r["period"], r["value"]] for r in rows])
        self.assertEqual(doc["rows"], sorted(doc["rows"]))
        self.assertTrue(all(isinstance(value, str) for _, value in doc["rows"]), "a value stays the text the interface gave")

    def test_the_description_of_a_series_is_the_one_its_rows_carry_and_the_methodology_says_so(self):
        """What an EIA daily series measures, its `basis`, is the description that the interface gives with the rows of the series: the reader keeps
        it in the window file and the builder writes it. The rows of the two saved answers are given here a description that no other place holds;
        it is the one the builder writes, and no file of the folder but the windows is opened for it."""
        def described(rows):
            return [dict(r, **{"series-description": f"{r['series-description']} [in the rows of {r['series']}]"}) for r in rows]

        saved = {r["series"]: r["series-description"]
                 for name in ("eia_api_spot_window.json", "eia_api_henry_hub_window.json") for r in fixture(name)["response"]["data"]}
        self.assertEqual(sorted(saved), sorted(c[:-1] for c in CODES))
        self.spot_with(described)
        henry_hub = fixture("eia_api_henry_hub_window.json")
        henry_hub["response"]["data"] = described(henry_hub["response"]["data"])
        self.answers[HENRY_HUB] = [(200, json.dumps(henry_hub))]
        _, err, updated = self.read()
        self.assertEqual((err, updated), (None, 12))
        with open(os.path.join(self.raw, "RBRTEd.xls"), "w", encoding="utf-8") as fh:
            fh.write("a file of before, with a description of its own: it is not opened")
        opened, real = [], builtins.open

        def spy(path, *a, **kw):
            if isinstance(path, str) and os.path.dirname(path) in (self.raw, self.prices):
                opened.append(path)
            return real(path, *a, **kw)

        with mock.patch.object(P, "OUT", self.prices), mock.patch.object(builtins, "open", spy):
            built = P.eia_series(self.raw)
        self.assertEqual([doc["id"] for doc, _ in built], [v[0] for v in P.EIA.values()])
        for code, (_, meta) in zip(CODES, built):
            with self.subTest(code):
                self.assertEqual(meta["basis"], f"EIA series {code[:-1]}: {saved[code[:-1]]} [in the rows of {code[:-1]}]")
        self.assertEqual(sorted(opened), sorted([os.path.join(self.raw, c + ".json") for c in CODES]
                                                + [os.path.join(self.prices, v[0] + ".json") for v in P.EIA.values()]))
        # the methodology and the builder's own words say where the description comes from, and no longer that the EIA writes it in a file
        sentence = "EIA series carry the description the EIA gives with the rows of the series"
        with open(os.path.join(ROOT, "METHODOLOGY.md"), encoding="utf-8") as fh:
            methodology = " ".join(fh.read().split())  # one line: the document wraps its sentences
        bullet = methodology[methodology.index("- **What a price measures.**"):]
        bullet = bullet[:bullet.index(" - **Years of twelve identical monthly values.**")]
        self.assertEqual(bullet.count(sentence + ". "), 1)
        self.assertEqual(methodology.count("EIA series carry the description"), 1)
        self.assertNotIn("EIA writes in the file", methodology)
        self.assertEqual(" ".join(P.__doc__.split()).count(sentence), 1)
        self.assertNotIn("EIA writes in the file", " ".join(P.__doc__.split()))

    def test_the_requests_are_built_from_the_last_served_days(self):
        ends = {c: "2026-12-15" for c in CODES}
        requests = F.eia_requests(ends)
        self.assertEqual([eia_api.address(route, {**params, "offset": 0, "length": 5000}) for route, params, _ in requests], [SPOT_ADDRESS, HENRY_HUB_ADDRESS])
        self.assertEqual([list(starts) for _, _, starts in requests], [PETROLEUM, ["RNGWHHDd"]])
        self.assertEqual({s for _, _, starts in requests for s in starts.values()}, {"2026-11-10"})
        self.assertEqual(F.EIA_OVERLAP_DAYS, 35)
        self.assertEqual(str(date(2026, 12, 15) - timedelta(days=F.EIA_OVERLAP_DAYS)), "2026-11-10")
        # a series that ends earlier has its own start, and the start asked is the earliest of its request
        ends["RWTCd"] = "2026-12-08"
        (route, params, starts), _ = F.eia_requests(ends)
        self.assertEqual((params["start"], starts["RWTCd"], starts["RBRTEd"]), ("2026-11-03", "2026-11-03", "2026-11-10"))
        self.assertEqual(F.EIA_ROUTES, {"pet": SPOT, "ng": HENRY_HUB})
        self.assertEqual(F.EIA_UNITS, {"USD/bbl": "$/BBL", "USD/gal": "$/GAL", "USD/MMBtu": "$/MMBTU"})

    def test_series_that_end_on_1_december_are_asked_with_the_same_addresses_and_gain_ten_days(self):
        limit = (date(2026, 12, 1) - EPOCH).days
        cut = {}
        for sid, doc in SERVED.items():
            n = len([d for d in doc["d"] if d <= limit])
            cut[sid] = {"d": doc["d"][:n], "v": doc["v"][:n]}
        self.assertTrue(all(day(doc["d"][-1]) == "2026-12-01" for doc in cut.values()))
        self.serve(cut)
        with mock.patch.object(F, "EIA_OVERLAP_DAYS", 21):
            info, err, updated = self.read()
        self.assertEqual((err, updated), (None, 12))
        self.assertEqual(self.asked, [SPOT_ADDRESS, HENRY_HUB_ADDRESS])
        self.assertEqual(info["records"], sum(len(doc["d"]) + 10 for doc in cut.values()))
        self.assertEqual(info["records"], sum(len(doc["d"]) for doc in SERVED.values()), "the ten days are those the served series holds")
        self.assertEqual(info["data_to"], "2026-12-15")
        for code, (sid, *_) in P.EIA.items():
            with open(os.path.join(self.raw, code + ".json"), encoding="utf-8") as fh:
                window = json.load(fh)
            days, values, added, revised, kept = P.merge_daily(cut[sid], window["rows"], window["start"])
            self.assertEqual((len(added), len(revised), len(kept)), (10, 0, 0), sid)
            self.assertEqual((days, values), (SERVED[sid]["d"], SERVED[sid]["v"]), sid)

    def test_rows_dated_before_a_series_own_start_are_left_out_of_its_window(self):
        """A request starts at the earliest start of its series: for a series that ends later the answer holds rows dated before that series' own
        start. They are dropped, whatever they say, and the window file holds the rows from its start on."""
        limit = (date(2026, 12, 8) - EPOCH).days
        cut = dict(SERVED)
        for sid in ("wti-d", "hh-d"):
            n = len([d for d in SERVED[sid]["d"] if d <= limit])
            cut[sid] = {"d": SERVED[sid]["d"][:n], "v": SERVED[sid]["v"][:n]}
            self.assertEqual(day(cut[sid]["d"][-1]), "2026-12-08")
        self.serve(cut)
        with mock.patch.object(F, "EIA_OVERLAP_DAYS", 28):
            info, err, updated = self.read()
        self.assertEqual((err, updated), (None, 12))
        self.assertEqual(self.asked, [SPOT_ADDRESS, HENRY_HUB_ADDRESS], "each request starts at the start of the series that ends first")
        given = fixture("eia_api_spot_window.json")["response"]["data"] + fixture("eia_api_henry_hub_window.json")["response"]["data"]
        for code, (sid, *_) in P.EIA.items():
            start = "2026-11-10" if sid in ("wti-d", "hh-d") else "2026-11-17"
            rows = [[r["period"], r["value"]] for r in given if r["series"] + "d" == code]
            self.assertEqual(bool([p for p, _ in rows if p < start]), start == "2026-11-17", f"{sid}: the answer holds rows before 17 November")
            with open(os.path.join(self.raw, code + ".json"), encoding="utf-8") as fh:
                window = json.load(fh)
            self.assertEqual(window["start"], start, sid)
            self.assertEqual([p for p, _ in window["rows"] if p < start], [], sid)
            self.assertEqual(window["rows"], [row for row in rows if row[0] >= start], sid)
        self.assertEqual(info["records"], sum(len(doc["d"]) for doc in SERVED.values()), "the days added are those the served series holds")
        # the function itself, for one series: a row of the day before the start is dropped, the day of the start is kept, and rows that are
        # all before the start are no window
        brent, start = [r for r in given if r["series"] == "RBRTE"], "2026-11-17"
        self.assertEqual([r["period"] for r in brent if "2026-11-13" < r["period"] < "2026-11-18"], ["2026-11-16", "2026-11-17"])
        description, kept, latest = F.check_window(brent, "$/BBL", start, cut["brent-d"], None)
        self.assertEqual((kept[0][0], latest, len(kept)), (start, "2026-12-15", len([r for r in brent if r["period"] >= start])))
        self.assertEqual(kept, [[r["period"], r["value"]] for r in brent if r["period"] >= start])
        other = [{**r, "value": "999.99"} if r["period"] < start else r for r in brent]
        self.assertEqual(F.check_window(other, "$/BBL", start, cut["brent-d"], None), (description, kept, latest))
        with self.assertRaisesRegex(ValueError, "^no value from 2026-11-17 on$"):
            F.check_window([r for r in brent if r["period"] < start], "$/BBL", start, cut["brent-d"], None)

    def test_a_series_with_no_served_file_is_refused_and_is_not_asked(self):
        os.remove(os.path.join(self.prices, "wti-d.json"))
        with open(os.path.join(self.prices, "nyh-ulsd-d.json"), "w", encoding="utf-8") as fh:
            fh.write("not json")
        self.spot_with(lambda rows: [r for r in rows if r["series"] not in ("RWTC", "EER_EPD2DXL0_PF4_Y35NY_DPG")])
        info, err, updated = self.read()
        self.assertEqual(updated, 10)
        self.assertEqual(err, "2 of 12 series refused (no served series to extend): RWTCd, EER_EPD2DXL0_PF4_Y35NY_DPGd")
        self.assertNotIn("facets[series][]=RWTC&", self.asked[0])
        self.assertNotIn("EER_EPD2DXL0_PF4_Y35NY_DPG", self.asked[0])
        self.assertEqual(self.asked[0].count("facets[series][]="), 9)
        self.assertNotIn("RWTCd.json", self.windows())
        self.assertEqual(len(self.windows()), 10)
        self.assertIsNone(info["data_to"], "the latest day of two series is not known")
        self.assertEqual(self.lines("RWTCd"), ["  EIA RWTCd failed: no served series to extend"])

    def test_a_served_file_that_cannot_be_used_is_no_served_series(self):
        """What the guide lists under that failure text: a file that is missing, is not JSON, holds no day, or has not one value for each day."""
        path = os.path.join(self.prices, "brent-d.json")
        with open(path, encoding="utf-8") as fh:
            good = json.load(fh)
        self.assertEqual(F.served_series("brent-d"), good)
        for text in ("not json", "[]", json.dumps({"id": "brent-d"}), json.dumps({**good, "d": [], "v": []}),
                     json.dumps({**good, "v": good["v"][:-1]})):
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(text)
            self.assertIsNone(F.served_series("brent-d"), text[:40])
        os.remove(path)
        self.assertIsNone(F.served_series("brent-d"))
        with open(os.path.join(ROOT, "docs", "UPDATING.md"), encoding="utf-8") as fh:
            self.assertIn("names a series whose file in `data/prices` is missing or cannot be used (not JSON, no days, or not one value for each day)",
                          " ".join(fh.read().split()))


class RefusedSeries(Job):
    def test_a_server_fault_on_the_petroleum_route_refuses_its_eleven_series_and_henry_hub_is_read(self):
        self.answers[SPOT] = [(500, OTHER["server_fault"]["body"])]
        info, err, updated = self.read()
        reason = "HTTP 500 for api.eia.gov/v2/petroleum/pri/spt/data after 2 attempts"
        self.assertEqual(updated, 1)
        self.assertEqual(len(self.asked), 3, "the petroleum request, its one retry, and the Henry Hub request")
        self.assertEqual(self.windows(), ["RNGWHHDd.json"])
        self.assertTrue(err.startswith(f"11 of 12 series refused ({reason}): RBRTEd, RWTCd, EER_"), err)
        self.assertNotIn("RNGWHHDd", err)
        self.assertEqual(self.lines("failed:"), [f"  EIA {c} failed: {reason}" for c in PETROLEUM])
        self.assertEqual(self.lines("EIA RNGWHHDd"), ["  EIA RNGWHHDd 2026-12-15 %d" % len(SERVED["hh-d"]["d"])])
        self.assertEqual(info["state"]["last"], {"RNGWHHDd": "2026-12-15"})

    def test_what_the_job_records_for_that_run_is_a_failure_with_the_reason_and_the_series_read_is_built(self):
        self.answers[SPOT] = [(500, OTHER["server_fault"]["body"])]
        record, builds = self.main_records()
        self.assertEqual(record[0], "fail", "a run in which some series were refused is recorded as a failure, as before")
        self.assertTrue(record[2].startswith("11 of 12 series refused (HTTP 500 for api.eia.gov/v2/petroleum/pri/spt/data after 2 attempts): RBRTEd, "), record[2])
        self.assertEqual(builds, 1, "the series that was read is built")

    def test_when_no_series_is_read_the_job_records_the_reason_and_starts_no_build(self):
        self.answers[SPOT] = [(200, OTHER["missing_key"]["body"])]
        record, builds = self.main_records()
        self.assertEqual(record[0], "fail")
        self.assertTrue(record[2].startswith("12 of 12 series refused (" + eia_api.MSG_KEY_MISSING + "): RBRTEd, RWTCd"), record[2])
        self.assertEqual(builds, 0)
        self.assertEqual(self.windows(), [])
        self.assertEqual(len(self.asked), 1)

    def test_a_run_with_nothing_refused_is_recorded_as_a_success(self):
        record, builds = self.main_records()
        self.assertEqual((record, builds), (("ok", "eia-spot"), 1))

    def test_the_access_denied_page_ends_the_run_after_one_request(self):
        answer = OTHER["access_denied"]
        self.answers[SPOT] = [(answer["status"], answer["body"])]
        info, err, updated = self.read()
        reason = "HTTP 403 for api.eia.gov/v2/petroleum/pri/spt/data (Access Denied page)"
        self.assertEqual((updated, len(self.asked)), (0, 1))
        self.assertEqual(self.lines("failed:"), [f"  EIA {c} failed: {reason}" for c in PETROLEUM + ["RNGWHHDd"]])
        self.assertTrue(err.startswith(f"12 of 12 series refused ({reason}): RBRTEd, RWTCd, RNGWHHDd, "), err)
        self.assertEqual(self.windows(), [])
        self.assertEqual(self.slept, [], "nothing more was asked, so nothing was waited for")

    def test_a_missing_key_and_a_refused_key_end_the_run_after_one_request(self):
        for name, message in (("missing_key", eia_api.MSG_KEY_MISSING), ("invalid_key", eia_api.MSG_KEY_INVALID)):
            with self.subTest(name=name):
                self.again()
                self.answers[SPOT] = [(200, OTHER[name]["body"])]
                info, err, updated = self.read()
                self.assertEqual((updated, len(self.asked)), (0, 1))
                self.assertIn(message, err)
                self.assertTrue(err.startswith(f"12 of 12 series refused ({message}): "), err)
                self.assertEqual(self.windows(), [])
                status.record_failure("eia-spot", err)
                stored = status.get("eia-spot")["last_error"]
                self.assertEqual(stored, err)
                self.assertIn(message, stored)

    def test_no_curl_on_the_machine_is_said_for_each_route(self):
        def no_curl(*a, **k):
            raise FileNotFoundError(2, "No such file or directory", "curl")
        with mock.patch.object(eia_api, "RUNNER", eia_api.curl_run), mock.patch.object(subprocess, "run", no_curl):
            info, err, updated = self.read()
        self.assertEqual(updated, 0)
        self.assertTrue(err.startswith("12 of 12 series refused (curl is not installed): RBRTEd, "), err)
        self.assertEqual(self.lines("api.eia.gov"), ["  EIA api.eia.gov/v2/petroleum/pri/spt/data offset 0: curl is not installed",
                                                     "  EIA api.eia.gov/v2/natural-gas/pri/fut/data offset 0: curl is not installed"])

    def test_a_series_whose_latest_day_is_older_than_the_run_before_is_refused_alone(self):
        info, err, updated = self.read({"RWTCd": "2026-12-22"})
        self.assertEqual(updated, 11)
        self.assertEqual(err, "1 of 12 series refused (latest day 2026-12-15 older than previous 2026-12-22): RWTCd")
        self.assertNotIn("RWTCd.json", self.windows())
        self.assertEqual(len(self.windows()), 11)
        self.assertEqual(info["state"]["last"]["RWTCd"], "2026-12-22", "the latest day of the run before is kept")

    def test_a_window_that_ends_before_the_served_series_is_refused(self):
        self.spot_with(lambda rows: [r for r in rows if not (r["series"] == "RBRTE" and r["period"] > "2026-12-08")])
        info, err, updated = self.read()
        self.assertEqual(updated, 11)
        self.assertEqual(err, "1 of 12 series refused (latest day 2026-12-08 older than previous 2026-12-15): RBRTEd")
        self.assertNotIn("RBRTEd.json", self.windows())

    def test_rows_of_another_series_under_the_name_of_one_are_refused(self):
        def brent_as_wti(rows):
            kept = [r for r in rows if r["series"] != "RWTC"]
            return kept + [{**r, "series": "RWTC"} for r in rows if r["series"] == "RBRTE"]
        self.spot_with(brent_as_wti)
        info, err, updated = self.read()
        self.assertEqual(updated, 11)
        self.assertRegex(err, r"^1 of 12 series refused \(rows do not match the served series: \d+ of \d+ served days found, 0 with the served value\): RWTCd$")
        self.assertIn(F.MSG_OTHER_SERIES, err)
        self.assertEqual(F.MSG_OTHER_SERIES, "rows do not match the served series")
        self.assertNotIn("RWTCd.json", self.windows())

    def test_a_correction_of_more_than_half_of_the_served_days_is_refused_in_the_same_words_at_every_run(self):
        """What the guide says under that failure text: the rule cannot tell a large correction by the EIA from the rows of another series; the served
        file does not move, so the next run compares the same days and refuses again; a correction of half of the days or fewer is taken."""
        served = os.path.join(self.prices, "brent-d.json")
        with open(served, "rb") as fh:
            before = fh.read()
        start = str(date.fromisoformat(day(SERVED["brent-d"]["d"][-1])) - timedelta(days=F.EIA_OVERLAP_DAYS))
        was = {r["period"]: r["value"] for r in fixture("eia_api_spot_window.json")["response"]["data"] if r["series"] == "RBRTE"}
        there = [day(d) for d in SERVED["brent-d"]["d"] if day(d) >= start]
        found = [p for p in there if was.get(p) is not None]
        self.assertGreater(len(found), 20)

        def corrected(days):
            return lambda rows: [{**r, "value": f"{float(r['value']) + 0.01:.2f}"} if r["series"] == "RBRTE" and r["period"] in days else r for r in rows]

        many = set(found[:len(found) // 2 + 1])
        self.spot_with(corrected(many))
        texts = []
        for run in (1, 2):
            self.again()
            info, err, updated = self.read()
            texts.append(err)
            self.assertEqual(updated, 11, run)
            self.assertNotIn("RBRTEd.json", self.windows(), run)
            with mock.patch.object(P, "OUT", self.prices):  # the builder on what the run left, as the job runs it next
                metas = []
                for doc, meta in P.eia_series(self.raw):
                    P.write(doc, meta, metas)
            self.assertEqual(len(metas), 11, run)
            self.assertNotIn("brent-d", [m["id"] for m in metas], run)
            with open(served, "rb") as fh:
                self.assertEqual(fh.read(), before, "the served file does not move")
        self.assertEqual(texts, [f"1 of 12 series refused ({F.MSG_OTHER_SERIES}: {len(found)} of {len(there)} served days found, "
                                 f"{len(found) - len(many)} with the served value): RBRTEd"] * 2)
        few = set(found[:len(found) // 2])
        self.spot_with(corrected(few))
        self.again()
        info, err, updated = self.read()
        self.assertEqual((err, updated), (None, 12))
        with open(os.path.join(self.raw, "RBRTEd.json"), encoding="utf-8") as fh:
            window = dict(json.load(fh)["rows"])
        self.assertEqual({p for p in window if window[p] != was[p]}, few, "the corrected days are in the window that the builder adds")
        with open(os.path.join(ROOT, "docs", "UPDATING.md"), encoding="utf-8") as fh:
            guide = " ".join(fh.read().split())
        self.assertIn("A correction by the EIA of more than half of the served days of the window gives the same text, and gives it again at every run: the "
                      "served file does not move, so the same days are compared again, and nothing in the code accepts such a correction.", guide)
        self.assertIn("A maintainer then compares the rows of the interface with the served file (no program of the repository saves or prints the rows of a "
                      "refused series) and decides what the file must hold: the series is taken again at the first run whose rows pass both of these "
                      "counts and the reader's other checks.", guide)

    def test_a_field_of_a_row_that_repeats_the_key_does_not_bring_it_into_the_recorded_text_or_the_log(self):
        """The reasons of check_window quote fields of a row (a unit, a day, a value). What is recorded goes into the public status file and
        what is printed into the log of the job: the key is taken out of both, as out of every message of the client."""
        def with_field(field, value):
            def change(rows):
                last = max(i for i, r in enumerate(rows) if r["series"] == "RBRTE")
                return [{**r, field: value} if i == last else r for i, r in enumerate(rows)]
            return change

        unit = next(r["units"] for r in fixture("eia_api_spot_window.json")["response"]["data"] if r["series"] == "RBRTE")
        with mock.patch.dict(os.environ, {eia_api.KEY_VARIABLE: MARKER}):
            for field, value, reason in (("units", f"{unit} {MARKER}", f"unit {unit}, {unit} <key>, expected {unit}"),
                                         ("period", f"2026-12-{MARKER}", "period '2026-12-<key>' is not a day"),
                                         ("value", MARKER, "value '<key>' of ")):
                self.spot_with(with_field(field, value))
                self.again()
                info, err, updated = self.read()
                self.assertEqual(updated, 11, field)
                self.assertTrue(err.startswith(f"1 of 12 series refused ({reason}"), (field, err))
                self.assertTrue(err.endswith(": RBRTEd"), (field, err))
                self.assertNotIn(MARKER, err, field)
                self.assertIn(f"  EIA RBRTEd failed: {reason}", self.out.getvalue(), field)
            # the description of the rows is a free text too: it goes into the window file, and from there into data/prices as the basis
            self.spot_with(lambda rows: [{**r, "series-description": f"{r['series-description']} {MARKER}"} if r["series"] == "RBRTE" else r
                                         for r in rows])
            self.again()
            info, err, updated = self.read()
            self.assertEqual((err, updated), (None, 12))
            with open(os.path.join(self.raw, "RBRTEd.json"), encoding="utf-8") as fh:
                window = fh.read()
            self.assertIn(" <key>", window)
            self.assertNotIn(MARKER, window)
            self.assertNotIn(MARKER, self.out.getvalue())

    def test_a_series_that_lost_most_of_its_days_is_not_the_served_series(self):
        self.spot_with(lambda rows: [r for r in rows if not (r["series"] == "RBRTE" and "2026-11-12" < r["period"] < "2026-12-14")])
        info, err, updated = self.read()
        self.assertEqual(updated, 11)
        self.assertRegex(err, r"^1 of 12 series refused \(rows do not match the served series: 5 of \d+ served days found, 5 with the served value\): RBRTEd$")

    def test_a_row_of_a_series_that_was_not_asked_refuses_the_whole_request(self):
        self.spot_with(lambda rows: rows + [{**rows[0], "series": "ZZZZ"}])
        info, err, updated = self.read()
        self.assertEqual(updated, 1)
        self.assertTrue(err.startswith("11 of 12 series refused (the answer holds rows of a series that was not asked): RBRTEd, "), err)
        self.assertEqual(self.windows(), ["RNGWHHDd.json"])

    def test_a_series_the_interface_no_longer_knows_gives_no_row_and_is_refused(self):
        self.spot_with(lambda rows: [r for r in rows if r["series"] != "EER_EPJK_PF4_RGC_DPG"])
        info, err, updated = self.read()
        self.assertEqual((updated, err), (11, "1 of 12 series refused (no row for this series): EER_EPJK_PF4_RGC_DPGd"))

    def test_a_unit_that_is_not_the_tables_is_refused(self):
        self.spot_with(lambda rows: [{**r, "units": "$/GAL"} if r["series"] == "RBRTE" else r for r in rows])
        info, err, updated = self.read()
        self.assertEqual((updated, err), (11, "1 of 12 series refused (unit $/GAL, expected $/BBL): RBRTEd"))
        self.assertNotIn("RBRTEd.json", self.windows())

    def test_a_day_twice_a_text_that_is_no_day_and_a_value_that_is_no_number_are_refused(self):
        def one(of_day, change):
            return lambda rows: [{**r, **change} if (r["series"], r["period"]) == ("RBRTE", of_day) else r for r in rows]
        cases = ((lambda rows: rows + [dict(next(r for r in rows if r["series"] == "RBRTE"))], "day 2026-11-10 twice"),
                 (one("2026-11-10", {"period": "2026-11"}), "period '2026-11' is not a day"),
                 (one("2026-11-12", {"value": "n/a"}), "value 'n/a' of 2026-11-12 is not a number"),
                 (one("2026-11-12", {"value": "inf"}), "value 'inf' of 2026-11-12 is not a number"),
                 (one("2026-11-12", {"series-description": "Another"}), "no single description of the series"))
        for change, reason in cases:
            with self.subTest(reason=reason):
                self.again()
                self.spot_with(change)
                info, err, updated = self.read()
                self.assertEqual((updated, err), (11, f"1 of 12 series refused ({reason}): RBRTEd"))

    def test_a_day_without_a_figure_is_skipped_and_the_series_is_read(self):
        for name in ("eia_api_spot_window.json", "eia_api_henry_hub_window.json"):
            self.assertFalse([r for r in fixture(name)["response"]["data"] if r["value"] is None], "the saved windows hold no day without a figure")
        self.spot_with(lambda rows: [{**r, "value": None} if (r["series"], r["period"]) == ("RBRTE", "2026-11-20") else r for r in rows])
        info, err, updated = self.read()
        self.assertEqual((err, updated), (None, 12))
        with open(os.path.join(self.raw, "RBRTEd.json"), encoding="utf-8") as fh:
            window = json.load(fh)
        self.assertIn(["2026-11-20", None], window["rows"])
        self.assertEqual(info["records"], sum(len(doc["d"]) for doc in SERVED.values()), "the served day stays: the row without a figure takes nothing away")

    def test_the_build_is_started_without_the_key_in_its_environment(self):
        calls = []

        def build(cmd, **kw):
            calls.append((cmd, kw))
            return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

        with open(os.path.join(self.prices, "index.json"), "w", encoding="utf-8") as fh:
            fh.write("[]")
        with mock.patch.dict(os.environ, {"EIA_API_KEY": MARKER, "KEPT": "yes"}), mock.patch.object(subprocess, "run", build):
            F.rebuild()
        ((cmd, kw),) = calls
        self.assertTrue(cmd[1].endswith(os.path.join("pipeline", "prices", "build_prices.py")))
        self.assertIn("env", kw)
        self.assertNotIn("EIA_API_KEY", kw["env"])
        self.assertEqual(kw["env"].get("KEPT"), "yes")
        self.assertFalse(any(MARKER in str(v) for v in kw["env"].values()))
        self.assertFalse(any(MARKER in str(a) for a in cmd))


class RecordedText(unittest.TestCase):
    """The text recorded for `eia-spot`: one function builds it, the reason is whole and the codes are what is cut."""

    def test_twelve_refusals_for_a_missing_key_keep_the_reason_whole_and_end_with_a_whole_code(self):
        text = F.refusal_text([(c, eia_api.MSG_KEY_MISSING) for c in CODES], 12)
        self.assertTrue(text.startswith("12 of 12 series refused (API_KEY_MISSING: "), text)
        self.assertIn("(" + eia_api.MSG_KEY_MISSING + "): ", text)
        self.assertLessEqual(len(text), status.ERROR_CHARS)
        listed = text.split("): ", 1)[1].split(", ")
        self.assertEqual(listed, CODES[:len(listed)], "whole codes, in the order of the table")
        self.assertGreaterEqual(len(listed), 3)
        self.assertLess(len(listed), 12, "the twelve codes do not all fit beside this reason")
        self.assertGreater(len(text + ", " + CODES[len(listed)]), status.ERROR_CHARS, "one more code would not fit")
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(status, "UPDATES", os.path.join(tmp, "u.json")), mock.patch.object(status, "LOG", os.path.join(tmp, "l.jsonl")):
                status.record_failure("eia-spot", text)
                self.assertEqual(status.get("eia-spot")["last_error"], text, "the status file keeps it whole")

    def test_one_refusal_is_whole(self):
        self.assertEqual(F.refusal_text([(CODES[1], "latest day 2026-11-10 older than previous 2026-11-17")], 12),
                         "1 of 12 series refused (latest day 2026-11-10 older than previous 2026-11-17): " + CODES[1])

    def test_of_two_reasons_the_first_is_shown(self):
        self.assertEqual(F.refusal_text([("A", "first reason"), ("B", "second")], 12), "2 of 12 series refused (first reason): A, B")

    def test_a_reason_that_does_not_fit_is_cut_and_no_code_follows(self):
        text = F.refusal_text([("CODE", "x" * 1000), ("OTHER", "second")], 12)
        self.assertEqual(len(text), status.ERROR_CHARS)
        self.assertEqual(text, ("2 of 12 series refused (" + "x" * 1000)[:status.ERROR_CHARS])
        self.assertNotIn("CODE", text)
        # a reason that just fits leaves no room for a code: the text ends with the reason, never with half a code
        room = status.ERROR_CHARS - len("1 of 12 series refused ()")
        for length in (room, room - 1, room - 2, room - 5):
            text = F.refusal_text([("CODE", "y" * length)], 12)
            self.assertLessEqual(len(text), status.ERROR_CHARS)
            self.assertTrue(text.endswith("y)"), "no room for the code and its separator: the reason alone")
        self.assertTrue(F.refusal_text([("CODE", "y" * (room - 6))], 12).endswith("y): CODE"))

    def test_a_text_is_never_longer_than_what_the_status_file_keeps(self):
        self.assertEqual(F.ERROR_CHARS, status.ERROR_CHARS)
        for n in (1, 5, 12):
            for length in (1, 10, 150, 250, 290, 300, 1000):
                text = F.refusal_text([(c, "r" * length) for c in CODES[:n]], 12)
                self.assertLessEqual(len(text), status.ERROR_CHARS, (n, length))
                self.assertTrue(text.startswith(f"{n} of 12 series refused (r"), (n, length))


class StatusRow(unittest.TestCase):
    def test_a_failure_keeps_up_to_the_length_the_module_names_and_no_more(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(status, "UPDATES", os.path.join(tmp, "u.json")), mock.patch.object(status, "LOG", os.path.join(tmp, "l.jsonl")):
                status.record_failure("eia-spot", "a " * 400)
                row = status.get("eia-spot")
                self.assertEqual(len(row["last_error"]), status.ERROR_CHARS)
                with open(os.path.join(tmp, "l.jsonl"), encoding="utf-8") as fh:
                    self.assertEqual(json.loads(fh.read().splitlines()[-1])["note"], row["last_error"])


if __name__ == "__main__":
    unittest.main()
