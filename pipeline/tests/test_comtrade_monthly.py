"""
The reader of UN Comtrade's monthly imports of India (pipeline/trade/fetch_comtrade.py): what an answer is read as, the plan, the pace and the stops of a
sitting, the cache it writes, and the rules of a reading by hand (the key is nowhere, nothing runs without --by-hand or on GitHub).

No test makes a request: the downloader is replaced by a function that answers from a script, and the answers are built from the rows of
pipeline/tests/fixtures/comtrade_answer_shape.json (rows written for the test in the shape of UN Comtrade's answers; every value is made up) with
made-up partners and weights. The tests that read the tracked cache and the builder's output are in test_comtrade_builder.py.
"""
import contextlib
import gzip
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
for sub in ("pipeline", "pipeline/trade", "pipeline/freight", "pipeline/tests"):
    sys.path.insert(0, os.path.join(ROOT, sub))

import fetch_comtrade as T  # noqa: E402
import monthly_codes as MC  # noqa: E402
from common import fetch  # noqa: E402

FIXTURE = os.path.join(HERE, "fixtures", "comtrade_answer_shape.json")
SCRIPT = os.path.join(ROOT, "pipeline", "trade", "fetch_comtrade.py")
PY = sys.executable


def shape():
    with open(FIXTURE, encoding="utf-8") as f:
        return json.load(f)


def row(code="270900", period="202401", partner=(643, "RUS", "Russian Federation"), kg=1_000_000, est=False, **over):
    """A row of an answer: the first row of the made-up shape with a partner, a month, a code and a weight set. ``qty`` is twice the weight, so that a sum
    that read it instead of the net weight is wrong."""
    r = dict(shape()["answer"]["data"][0])
    r.update(period=period, refPeriodId=int(period + "01"), refYear=int(period[:4]), refMonth=int(period[4:]), cmdCode=code, partnerCode=partner[0],
             partnerISO=partner[1], partnerDesc=partner[2], netWgt=float(kg), qty=float(kg) * 2, altQty=float(kg) * 2, isNetWgtEstimated=est)
    r.update(over)
    return r


def doc_of(rows, count=None):
    return {"elapsedTime": "1.50 secs", "count": len(rows) if count is None else count, "error": "", "data": rows}


def availability(first="202301", last="202608", released="2026-10-30T20:51:29.82"):
    """A synthetic availability answer: every month from ``first`` to ``last``."""
    out, y, m = [], int(first[:4]), int(first[4:])
    while f"{y}{m:02d}" <= last:
        out.append({"period": int(f"{y}{m:02d}"), "reporterCode": 699, "lastReleased": released})
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return {"elapsedTime": "0.5 secs", "count": len(out), "data": out, "error": ""}


class Resp:
    def __init__(self, doc=None, status=200, bad_json=False):
        self.doc, self.status_code, self.bad_json = doc, status, bad_json
        self.closed = False

    def json(self):
        if self.bad_json:
            raise ValueError("not json")
        return self.doc

    def close(self):
        self.closed = True


class Net:
    """A stand-in for fetch.request: each call is recorded with its arguments and answered by ``script(n, params)`` (a Resp, or an exception to raise)."""

    def __init__(self, script):
        self.script, self.calls, self.busy, self.overlap = script, [], 0, False

    def __call__(self, url, **kw):
        self.busy += 1
        self.overlap = self.overlap or self.busy > 1
        try:
            self.calls.append((url, kw))
            got = self.script(len(self.calls), dict(kw["params"]))
            if isinstance(got, Exception):
                raise got
            return got
        finally:
            self.busy -= 1


def good_answer(params, partners=((643, "RUS", "Russian Federation"), (682, "SAU", "Saudi Arabia")), kg=1_000_000):
    """The answer to a request: every asked month of every partner."""
    code = params["cmdCode"]
    return Resp(doc_of([row(code, p, partner, kg * (i + 1)) for p in params["period"].split(",") for i, partner in enumerate(partners)]))


def sitting(script, cap=T.MAX_REQUESTS):
    net = Net(script)
    clock = iter(range(0, 10_000, 3))
    return T.Sitting(cap=cap, request=net, clock=lambda: next(clock)), net


def err(status):
    return fetch.FetchError(f"HTTP {status} for comtradeapi.un.org/data/v1/get/C/M/HS")


KNOWN = {"RUS", "SAU", "IRQ", "ARE", "USA", "IND", "IDN", "AUS", "ZAF", "MOZ", "QAT"}


# ====================================================================================================================== one answer
class TheAnswerIsRead(unittest.TestCase):
    def test_the_fixture_is_the_shape_of_an_answer_with_made_up_values_and_holds_no_dollar_value(self):
        e = shape()
        self.assertEqual(e["answer"]["count"], len(e["answer"]["data"]))
        self.assertIn("every value made up", e["about"])
        self.assertEqual({r["reporterCode"] for r in e["answer"]["data"]}, {699})
        for r in e["answer"]["data"]:
            self.assertFalse({"cifvalue", "fobvalue", "primaryValue"} & set(r), "no value in dollars is kept, not even in a fixture")

    def test_only_the_rows_of_partner2_world_are_summed_and_nothing_twice(self):
        # the four rows of the fixture: the World total and its three parts by country of consignment
        e = shape()["answer"]
        parts = [r for r in e["data"] if r["partner2Code"] != 0]
        world = [r for r in e["data"] if r["partner2Code"] == 0]
        self.assertEqual(len(world), 1)
        self.assertGreater(len(parts), 1)
        p = T.parse(e, "2709", {"202403"}, KNOWN)
        self.assertEqual(p.kg, {("2024-03", "RUS"): int(round(world[0]["netWgt"]))})
        self.assertEqual(p.unfiltered, len(parts), "the parts are counted as rows a filter should have removed, and dropped")
        self.assertNotEqual(p.kg[("2024-03", "RUS")], int(round(sum(r["netWgt"] for r in e["data"]))), "the parts are not added to the total")

    def test_the_net_weight_is_used_and_not_the_quantity(self):
        p = T.parse(doc_of([row(kg=5_000_000, qty=99_000_000_000.0)]), "270900", {"202401"}, KNOWN)
        self.assertEqual(p.kg, {("2024-01", "RUS"): 5_000_000})

    def test_a_world_row_is_dropped(self):
        rows = [row(partner=(0, "W00", "World"), kg=9_000_000), row(kg=1_000_000)]
        p = T.parse(doc_of(rows), "270900", {"202401"}, KNOWN)
        self.assertEqual(p.kg, {("2024-01", "RUS"): 1_000_000})
        self.assertEqual(p.world, 1)

    def test_a_partner_the_atlas_cannot_name_is_dropped_and_kept_in_a_table_with_its_weight(self):
        rows = [row(partner=(697, "R20", "Europe EFTA, nes"), kg=3_000_000), row(partner=(697, "R20", "Europe EFTA, nes"), period="202402", kg=2_000_000), row(kg=1_000_000)]
        p = T.parse(doc_of(rows), "270900", {"202401", "202402"}, KNOWN)
        self.assertEqual(set(p.kg), {("2024-01", "RUS")})
        self.assertEqual(p.dropped, {"R20": {"desc": "Europe EFTA, nes", "kg": 5_000_000}})

    def test_an_answer_with_no_partner_filter_has_no_iso_code_and_the_number_is_read_through_the_table_of_baci(self):
        # the real answer to a request with no partner filter: partnerCode is the number, partnerISO and partnerDesc are null
        rows = [row(partner=(643, None, None), kg=7_000_000), row(partner=(784, None, None), kg=3_000_000), row(partner=(697, None, None), kg=2_000_000),
                row(partner=(999999, None, None), kg=1_000_000), row(partner=(699, None, None), kg=5)]
        p = T.parse(doc_of(rows), "270900", {"202401"}, KNOWN | {"ARE"})
        self.assertEqual(p.kg, {("2024-01", "RUS"): 7_000_000, ("2024-01", "ARE"): 3_000_000})
        self.assertEqual(set(p.dropped), {"697", "999999", "699"}, "an area that no country of the atlas carries, a number nothing names and India are listed with their weight")
        self.assertEqual(p.dropped["697"], {"desc": "Europe EFTA, nes", "kg": 2_000_000})

    def test_the_numbers_of_the_table_that_name_a_country_of_the_atlas_are_kept(self):
        num = MC.partner_numeric()
        self.assertEqual(num[643][0], "RUS")
        self.assertEqual(num[842][0], "USA")
        self.assertEqual(num[699][0], "IND")
        self.assertEqual(MC.comtrade_partner(643, None, MC.atlas_iso3()), "RUS")
        self.assertIsNone(MC.comtrade_partner(699, None, MC.atlas_iso3()))
        self.assertIsNone(MC.comtrade_partner(697, None, MC.atlas_iso3()), "Europe EFTA, nes is no country the atlas names")
        self.assertEqual(MC.comtrade_partner(490, None, MC.atlas_iso3()), "TWN", "Other Asia, nes is the BACI code S19, which the atlas reads as Taiwan")

    def test_india_is_not_its_own_partner(self):
        p = T.parse(doc_of([row(partner=(699, "IND", "India"))]), "270900", {"202401"}, KNOWN)
        self.assertEqual(p.kg, {})
        self.assertEqual(p.dropped["IND"]["kg"], 1_000_000)

    def test_an_estimated_net_weight_is_kept_and_counted(self):
        p = T.parse(doc_of([row(est=True), row(period="202402", est=False)]), "270900", {"202401", "202402"}, KNOWN)
        self.assertEqual(p.estimated, {"2024-01": 1})
        self.assertEqual(len(p.kg), 2)

    def test_the_kilograms_of_the_estimated_rows_are_in_the_sum_and_kept_apart_by_month_and_partner(self):
        rows = [row(kg=700_000, est=True), row(kg=300_000, est=False, partner=(682, "SAU", "Saudi Arabia")), row(period="202402", kg=50, est=False),
                row(period="202402", kg=40, est=True, partner=(682, "SAU", "Saudi Arabia")), row(period="202403", kg=0.3, est=True)]
        p = T.parse(doc_of(rows), "270900", {"202401", "202402", "202403"}, KNOWN)
        self.assertEqual(p.kg, {("2024-01", "RUS"): 700_000, ("2024-01", "SAU"): 300_000, ("2024-02", "RUS"): 50, ("2024-02", "SAU"): 40})
        self.assertEqual(p.est_kg, {("2024-01", "RUS"): 700_000, ("2024-02", "SAU"): 40}, "only the rows whose weight was estimated, and only their kilograms")
        self.assertEqual(p.estimated, {"2024-01": 1, "2024-02": 1}, "the meta's counts of rows are as before")

    def test_the_estimated_kilograms_of_a_partner_the_atlas_does_not_name_are_not_kept(self):
        rows = [row(kg=9, est=True, partner=(697, "R20", "Europe EFTA, nes")), row(kg=5, est=True)]
        p = T.parse(doc_of(rows), "270900", {"202401"}, KNOWN)
        self.assertEqual(p.est_kg, {("2024-01", "RUS"): 5})

    def test_code_490_is_taiwan_whether_the_answer_names_the_partner_or_not(self):
        known = KNOWN | {"TWN"}
        rows = [row(partner=(490, None, None), kg=4_000_000), row(period="202402", partner=(490, "S19", "Other Asia, nes"), kg=3_000_000, est=True),
                row(kg=1_000_000)]
        p = T.parse(doc_of(rows), "270900", {"202401", "202402"}, known)
        self.assertEqual(p.kg, {("2024-01", "TWN"): 4_000_000, ("2024-02", "TWN"): 3_000_000, ("2024-01", "RUS"): 1_000_000})
        self.assertEqual(p.est_kg, {("2024-02", "TWN"): 3_000_000})
        self.assertEqual(p.dropped, {})

    def test_the_code_that_stands_for_taiwan_is_the_one_the_other_builders_read(self):
        from clean import CODE_FIX
        self.assertEqual(CODE_FIX, {"S19": "TWN"})
        self.assertEqual(MC.partner_numeric()[490][0], "S19")
        self.assertEqual(MC.comtrade_partner(490, "S19", {"TWN"}), "TWN")
        self.assertIsNone(MC.comtrade_partner(490, "S19", {"RUS"}), "no place of the atlas carries TWN: the area is dropped as before")

    def test_a_row_with_no_net_weight_is_no_figure_and_is_counted(self):
        rows = [row(kg=0), row(period="202402", netWgt=None), row(period="202403", kg=7)]
        p = T.parse(doc_of(rows), "270900", {"202401", "202402", "202403"}, KNOWN)
        self.assertEqual(p.kg, {("2024-03", "RUS"): 7})
        self.assertEqual(p.no_weight, 2)

    def test_a_weight_under_half_a_kilogram_is_no_figure_and_the_cache_holds_no_row_of_zero(self):
        # a real answer held 0.318 kg for one partner and month: whole kilograms would write it as 0
        rows = [row(kg=0.318, est=True), row(period="202402", kg=0.6), row(period="202403", kg=0.4)]
        p = T.parse(doc_of(rows), "270900", {"202401", "202402", "202403"}, KNOWN)
        self.assertEqual(p.kg, {("2024-02", "RUS"): 1})
        self.assertEqual(p.no_weight, 2)
        self.assertEqual(p.estimated, {}, "a row that is no figure is not counted as an estimated weight")

    def test_the_other_filters_are_applied_again_whatever_the_service_did(self):
        rows = [row(kg=1), row(period="202402", motCode=2100), row(period="202403", customsCode="C01"), row(period="202404", partner2Code=512)]
        p = T.parse(doc_of(rows), "270900", {"202401", "202402", "202403", "202404"}, KNOWN)
        self.assertEqual(list(p.kg), [("2024-01", "RUS")])
        self.assertEqual(p.unfiltered, 3)
        self.assertFalse(T.filters_check(p, ["202401", "202402", "202403", "202404"])["honoured"])

    def test_the_first_answer_shows_whether_the_filters_and_the_window_are_honoured(self):
        win = [f"2024{m:02d}" for m in range(1, 13)]
        p = T.parse(doc_of([row(period=w) for w in win]), "270900", set(win), KNOWN)
        c = T.filters_check(p, win)
        self.assertTrue(c["honoured"] and c["window_honoured"])
        self.assertEqual((c["periods_asked"], c["periods_answered"]), (12, 12))
        short = T.parse(doc_of([row(period=w) for w in win[:5]]), "270900", set(win), KNOWN)
        self.assertFalse(T.filters_check(short, win)["window_honoured"])

    def test_an_answer_that_is_not_what_was_asked_is_refused(self):
        asked = {"202401"}
        for what, doc in {
            "an error of the service": {**doc_of([]), "error": "Bad request"},
            "a count that is not the rows": doc_of([row()], count=7),
            "a row of another reporter": doc_of([row(reporterCode=156)]),
            "a row of another flow": doc_of([row(flowCode="X")]),
            "a row of another code": doc_of([row(code="2710")]),
            "a period that was not asked": doc_of([row(period="202402")]),
            "a row with no net weight field": doc_of([{k: v for k, v in row().items() if k != "netWgt"}]),
            "two rows of one partner and month": doc_of([row(), row()]),
            "not an object": [1, 2],
        }.items():
            with self.subTest(what):
                with self.assertRaises(T.Shape):
                    T.parse(doc, "270900", asked, KNOWN)

    def test_an_answer_that_reaches_the_cap_of_a_call_is_not_whole(self):
        rows = [row(period="202401", partner=(i, "RUS", "x")) for i in range(1, 6)]
        with mock.patch.object(T, "MAX_RECORDS", 5):
            with self.assertRaises(T.Shape):
                T.parse(doc_of(rows), "270900", {"202401"}, KNOWN)


# ====================================================================================================================== the plan
class ThePlan(unittest.TestCase):
    def test_the_periods_come_from_the_availability_list_from_the_first_month_to_its_last(self):
        periods, released = T.availability_periods(availability("201101", "202608"))
        self.assertEqual((periods[0], periods[-1]), ("202401", "202608"))
        self.assertEqual(len(periods), 32)
        self.assertEqual(set(released), set(periods))

    def test_twelve_months_to_a_request(self):
        periods, _ = T.availability_periods(availability())
        self.assertEqual([len(w) for w in T.windows(periods)], [12, 12, 8])
        self.assertEqual(T.windows(periods)[0][0], "202401")

    def test_the_plan_has_one_request_for_each_code_and_window_and_its_count_is_the_requests_made(self):
        periods, _ = T.availability_periods(availability())
        scope = MC.comtrade_scope(ROOT)
        reqs = T.plan(scope["first"], periods)
        self.assertEqual(len(reqs), sum(len(MC.comtrade_codes_of(g)) for g in scope["first"]) * len(T.windows(periods)))
        net = Net(lambda n, params: good_answer(params))
        with tempfile.TemporaryDirectory() as tmp:
            cache = T.Cache()
            s = T.Sitting(request=net, clock=lambda: 0.0)
            T.run(cache, scope["first"], periods, {}, s.get, root=ROOT, raw_dir=None, left=s.left)
        self.assertEqual(len(net.calls), len(reqs), "the dry run's count is the number of requests of a run with no retry")

    def test_the_first_request_is_the_address_the_brief_gives_and_carries_no_header(self):
        periods, _ = T.availability_periods(availability())
        first = T.plan(["crude-oil"], periods)[0]
        self.assertEqual(T.address(first["code"], first["periods"]),
                         "https://comtradeapi.un.org/data/v1/get/C/M/HS?reporterCode=699&period=" + ",".join(periods[:12])
                         + "&cmdCode=270900&flowCode=M&partner2Code=0&motCode=0&customsCode=C00")
        self.assertEqual([k for k, _ in T.params_of("270900", periods[:12])],
                         ["reporterCode", "period", "cmdCode", "flowCode", "partner2Code", "motCode", "customsCode"])

    def test_the_scope_is_the_output_of_a_rule_on_the_lane_files_and_the_energy_groups_come_first(self):
        scope = MC.comtrade_scope(ROOT)
        lanes = os.path.join(ROOT, "data", "freight", "lanes")
        want = {}
        for name in sorted(os.listdir(lanes)):
            with open(os.path.join(lanes, name), encoding="utf-8") as f:
                doc = json.load(f)
            want[doc["group"]] = sum(1 for l in doc["lanes"] if l.get("set") == "main" and l["d"] == "IND")
        for g, n in want.items():
            if g in scope["in"]:
                self.assertEqual(scope["in"][g], n)
                self.assertGreaterEqual(n, MC.MIN_LANES_IND)
            else:
                self.assertIn(g, scope["out"])
        with open(os.path.join(ROOT, "data", "commodities", "index.json"), encoding="utf-8") as f:
            family = {c["id"]: c["family"] for c in json.load(f)}
        for g in scope["first"]:
            with open(os.path.join(lanes, f"{g}.json"), encoding="utf-8") as f:
                self.assertEqual(family[json.load(f)["k"]], "energy")
        self.assertTrue(scope["first"], "the energy groups with three main lanes into India")
        self.assertEqual(T.groups_of("all", scope)[:len(scope["first"])], scope["first"])

    def test_a_group_out_of_the_scope_is_refused(self):
        scope = MC.comtrade_scope(ROOT)
        with self.assertRaises(ValueError):
            T.groups_of("crude-oil,not-a-group", scope)

    def test_the_codes_are_those_of_the_eurostat_reading(self):
        for g in MC.comtrade_scope(ROOT)["in"]:
            self.assertEqual(MC.comtrade_codes_of(g), MC.codes_for("eurostat", g))
            self.assertEqual(MC.CODES["comtrade"][g]["codes"], MC.comtrade_codes_of(g))

    def test_the_dry_run_prints_the_counts_of_the_plan_and_asks_for_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            av = os.path.join(tmp, "av.json")
            with open(av, "w") as f:
                json.dump(availability(), f)
            net = Net(lambda n, params: self.fail("a dry run asks for nothing"))
            out = io.StringIO()
            with mock.patch.object(fetch, "request", net), mock.patch.dict(os.environ, {}, clear=False), contextlib.redirect_stdout(out):
                os.environ.pop("GITHUB_ACTIONS", None)
                rc = T.main(["--dry-run", "--availability", av, "--cache", os.path.join(tmp, "c.csv.gz"), "--meta", os.path.join(tmp, "m.json")])
            self.assertEqual(rc, 0)
            self.assertEqual(net.calls, [])
            scope = MC.comtrade_scope(ROOT)
            n = sum(len(MC.comtrade_codes_of(g)) for g in scope["first"]) * 3
            self.assertIn(f"{n} requests in all", out.getvalue())
            self.assertIn(f"{T.MIN_INTERVAL:g} s apart", out.getvalue())
            self.assertFalse(os.path.exists(os.path.join(tmp, "c.csv.gz")))


# ====================================================================================================================== the sitting: pace and stops
class TheSittingKeepsItsPace(unittest.TestCase):
    def test_every_request_goes_through_the_helper_at_ten_seconds_with_two_attempts_at_most(self):
        s, net = sitting(lambda n, p: good_answer(p))
        s.get("270900", ["202401", "202402"])
        url, kw = net.calls[0]
        self.assertEqual(url, T.DATA_URL)
        self.assertGreaterEqual(kw["min_interval"], 10.0)
        self.assertLessEqual(kw["attempts"], 2)
        self.assertEqual(set(kw), {"params", "attempts", "min_interval"}, "no header, no timeout trick, nothing else is passed")

    def test_the_constants_are_the_owners(self):
        self.assertGreaterEqual(T.MIN_INTERVAL, 10.0)
        self.assertLessEqual(T.MAX_REQUESTS, 40)
        self.assertLessEqual(T.ATTEMPTS, 2)
        self.assertLessEqual(T.MAX_CACHE_ROWS, 20_000)

    def test_requests_are_made_one_at_a_time(self):
        s, net = sitting(lambda n, p: good_answer(p))
        for _ in range(4):
            s.get("270900", ["202401"])
        self.assertFalse(net.overlap)

    def test_a_sitting_makes_at_most_forty_requests_and_says_so(self):
        s, net = sitting(lambda n, p: good_answer(p))
        with self.assertRaises(T.Stop) as cm:
            for _ in range(T.MAX_REQUESTS + 5):
                s.get("270900", ["202401"])
        self.assertEqual(len(net.calls), T.MAX_REQUESTS)
        self.assertIn(str(T.MAX_REQUESTS), str(cm.exception))

    def test_the_cap_cannot_be_raised_on_the_command_line(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("GITHUB_ACTIONS", None)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(T.main(["--by-hand", "--max-requests", str(T.MAX_REQUESTS + 1)]), 2)
                self.assertEqual(T.main(["--by-hand", "--max-requests", "0"]), 2)

    def test_a_refusal_stops_the_sitting_at_the_first_request(self):
        for status in (401, 403, 429):
            with self.subTest(status):
                s, net = sitting(lambda n, p: err(status))
                with self.assertRaises(T.Refused):
                    s.get("270900", ["202401"])
                self.assertEqual(len(net.calls), 1, "a refused request is not asked again")
                self.assertEqual(s.table[0][1], status)

    def test_a_401_says_that_the_machine_has_no_key_without_naming_one(self):
        s, _ = sitting(lambda n, p: err(401))
        with self.assertRaises(T.Refused) as cm:
            s.get("270900", ["202401"])
        text = str(cm.exception)
        self.assertIn("the network adds the key of a free account", text)
        self.assertIn("The script sets no header", text)
        self.assertIn("Nothing more is asked", text)
        self.assertNotRegex(text, r"(?i)\bowner\b|proxy|secret|cloud|environment", "what the script needs is said as a fact that holds on any machine")

    def test_an_answer_that_is_not_json_stops_the_sitting(self):
        s, net = sitting(lambda n, p: Resp(bad_json=True))
        with self.assertRaises(T.Stop):
            s.get("270900", ["202401"])
        self.assertEqual(len(net.calls), 1)

    def test_a_refusal_in_the_body_of_a_200_answer_stops_the_sitting(self):
        s, _ = sitting(lambda n, p: Resp({"statusCode": 401, "message": "denied"}))
        with self.assertRaises(T.Refused):
            s.get("270900", ["202401"])

    def test_a_failed_request_is_asked_once_more_and_both_count(self):
        s, net = sitting(lambda n, p: err(500) if n == 1 else good_answer(p))
        doc = s.get("270900", ["202401"])
        self.assertEqual(len(net.calls), 2)
        self.assertEqual(s.made, 2)
        self.assertEqual(doc["count"], 2)

    def test_a_request_that_fails_twice_fails_its_code_and_not_the_sitting(self):
        s, net = sitting(lambda n, p: err(500))
        with self.assertRaises(T.Failed):
            s.get("270900", ["202401"])
        self.assertEqual(len(net.calls), T.ATTEMPTS)

    def test_three_failed_requests_in_a_row_stop_the_sitting(self):
        s, net = sitting(lambda n, p: err(502))
        with self.assertRaises(T.Failed):
            s.get("270900", ["202401"])
        with self.assertRaises(T.Stop) as cm:
            s.get("270900", ["202402"])
        self.assertNotIsInstance(cm.exception, T.Failed)
        self.assertEqual(len(net.calls), T.STOP_AFTER)

    def test_the_table_prints_addresses_and_no_header(self):
        s, _ = sitting(lambda n, p: good_answer(p))
        s.get("270900", ["202401", "202402"])
        out = io.StringIO()
        T.request_table(s, out)
        text = out.getvalue()
        self.assertIn("cmdCode=270900", text)
        self.assertIn("1 requests made of at most 40", text)
        self.assertNotRegex(text, r"(?i)header|authoriz|bearer")


# ====================================================================================================================== a group, a run, the cache
def scripted(partners_by_code=None, win_months=None, fail=None, kg=1_000_000):
    """``ask`` for run(): the answer of every code and window, with the partners of the code; a code of ``fail`` answers no row."""
    calls = []

    def ask(code, periods):
        calls.append((code, periods[0], periods[-1]))
        if fail and code in fail:
            return doc_of([])
        partners = (partners_by_code or {}).get(code, ((643, "RUS", "Russian Federation"), (682, "SAU", "Saudi Arabia")))
        return doc_of([row(code, p, partner, kg * (i + 1)) for p in periods for i, partner in enumerate(partners)])
    ask.calls = calls
    return ask


def periods_32():
    return T.availability_periods(availability())


class TheRunWritesTheCache(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="comtrade-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.periods, self.released = periods_32()
        self.paths = (os.path.join(self.tmp, "c.csv.gz"), os.path.join(self.tmp, "m.json"))

    def run_groups(self, groups, ask, cache=None, **kw):
        cache = cache or T.Cache()
        out = T.run(cache, groups, self.periods, self.released, ask, root=ROOT, known=KNOWN, raw_dir=kw.pop("raw_dir", None), read_date="2026-12-03", **kw)
        return cache, out

    def test_a_group_read_whole_is_in_the_cache_summed_over_its_codes(self):
        g = "coal"
        ask = scripted()
        cache, out = self.run_groups([g], ask)
        self.assertEqual(out["read"], [g])
        codes = MC.comtrade_codes_of(g)
        self.assertGreater(len(codes), 1)
        # five codes, each 1,000,000 kg for Russia in a month: the group's month is their sum
        self.assertEqual(cache.rows[("2024-01", g, "RUS")], len(codes) * 1_000_000)
        self.assertEqual(cache.rows[("2026-08", g, "SAU")], len(codes) * 2_000_000)
        self.assertEqual(len(ask.calls), len(codes) * 3)
        self.assertEqual(cache.meta["groups"][g]["to"], "2026-08")
        self.assertEqual(cache.meta["groups"][g]["read"], "2026-12-03")
        self.assertEqual(sorted(cache.meta["read"]["2026-12-03"]), sorted(codes))
        self.assertEqual(cache.meta["released"], self.released)

    def test_the_first_answer_with_rows_fills_the_filters_of_the_meta(self):
        cache, _ = self.run_groups(["crude-oil"], scripted())
        self.assertEqual(cache.meta["filters"], {"partner2Code": 0, "motCode": 0, "customsCode": "C00", "honoured": True, "periods_asked": 12,
                                                 "periods_answered": 12, "window_honoured": True})

    def test_a_window_that_is_not_honoured_stops_the_sitting_with_nothing_written(self):
        def ask(code, periods):   # the service answers one month of the twelve asked
            return doc_of([row(code, periods[0])])
        cache, out = self.run_groups(["crude-oil", "lng"], ask)
        self.assertEqual(out["read"], [])
        self.assertIn("not honoured", out["stopped"])
        self.assertEqual(cache.rows, {})

    def test_a_code_with_no_value_in_the_base_year_leaves_the_group_unread_and_is_reported(self):
        g = "coal"
        codes = MC.comtrade_codes_of(g)
        existing = T.Cache()
        existing.replace_group(g, {("2024-01", "RUS"): 5}, {"codes": codes}, {})
        cache, out = self.run_groups([g], scripted(fail={codes[1]}), cache=existing)
        self.assertEqual(out["read"], [])
        self.assertIn(codes[1], out["refused"][g])
        self.assertEqual(cache.rows, {("2024-01", g, "RUS"): 5}, "the group keeps the rows it had")

    def test_a_code_with_no_value_is_asked_once_more_as_its_heading_when_the_heading_holds_only_the_group(self):
        g, code = "crude-oil", "270900"
        self.assertEqual(MC.heading_retry(g, code), "2709")
        ask = scripted(fail={"270900"})
        cache, out = self.run_groups([g], ask)
        self.assertEqual(out["read"], [g])
        self.assertEqual(cache.meta["groups"][g]["codes"], ["2709"])
        self.assertEqual(cache.meta["groups"][g]["asked"], [code])
        self.assertEqual(ask.calls[:2], [("270900", "202401", "202412"), ("2709", "202401", "202412")])
        self.assertEqual(len(ask.calls), 1 + 3, "one retry, then the three windows of the heading")

    def test_a_group_is_not_begun_when_its_requests_do_not_fit_what_is_left(self):
        left = 3
        cache, out = self.run_groups(["crude-oil", "coal"], scripted(), left=lambda: left)
        self.assertEqual(out["read"], ["crude-oil"], "crude oil is one code and three windows: it fits")
        self.assertEqual(out["not_begun"], ["coal"])
        self.assertIn("coal", out["stopped"])

    def test_a_refusal_in_the_sitting_ends_the_run_and_keeps_the_groups_read_before_it(self):
        calls = {"n": 0}

        def ask(code, periods):
            calls["n"] += 1
            if calls["n"] > 3:
                raise T.Refused("HTTP 429")
            return scripted()(code, periods)
        cache, out = self.run_groups(["crude-oil", "lng"], ask)
        self.assertEqual(out["read"], ["crude-oil"])
        self.assertEqual(out["not_begun"], [])
        self.assertIn("HTTP 429", out["stopped"])
        self.assertEqual({k[1] for k in cache.rows}, {"crude-oil"})

    def test_the_cache_is_written_after_each_group(self):
        written = []
        cache, out = self.run_groups(["crude-oil", "lng"], scripted(), write=lambda c: written.append(sorted(c.groups())))
        self.assertEqual(written, [["crude-oil"], ["crude-oil", "lng"]])

    def test_a_group_read_again_replaces_its_rows_and_no_other(self):
        cache, _ = self.run_groups(["crude-oil", "lng"], scripted())
        lng = {k: v for k, v in cache.rows.items() if k[1] == "lng"}
        cache, _ = self.run_groups(["crude-oil"], scripted(kg=7), cache=cache)
        self.assertEqual({k: v for k, v in cache.rows.items() if k[1] == "lng"}, lng)
        self.assertEqual(cache.rows[("2024-01", "crude-oil", "RUS")], 7)

    def test_a_code_is_listed_under_the_date_it_was_read_last(self):
        cache = T.Cache()
        cache.mark_read("2026-12-03", ["270900", "271111"])
        cache.mark_read("2026-12-10", ["270900"])
        self.assertEqual(cache.meta["read"], {"2026-12-03": ["271111"], "2026-12-10": ["270900"]})

    def test_the_answers_are_kept_as_received_under_the_raw_folder_and_never_in_the_cache(self):
        raw = os.path.join(self.tmp, "raw")
        cache, _ = self.run_groups(["crude-oil"], scripted(), raw_dir=raw)
        names = sorted(os.listdir(raw))
        self.assertEqual(len(names), 3)
        self.assertEqual(names[0], "270900_202401-202412.json")
        with open(os.path.join(raw, names[0])) as f:
            self.assertEqual(json.load(f)["count"], 24)

    def test_the_estimated_weights_and_the_dropped_partners_are_in_the_meta(self):
        def ask(code, periods):
            rows = [row(code, p) for p in periods] + [row(code, periods[0], est=True, partner=(682, "SAU", "Saudi Arabia"))]
            rows.append(row(code, periods[0], partner=(697, "R20", "Europe EFTA, nes"), kg=4))
            return doc_of(rows)
        cache, out = self.run_groups(["crude-oil"], ask)
        info = cache.meta["groups"]["crude-oil"]
        self.assertEqual(info["estimated"], 3)
        self.assertEqual(info["estimated_months"]["2024-01"], 1)
        self.assertEqual(cache.meta["dropped"]["crude-oil"]["R20"]["kg"], 12)

    def test_the_cache_bytes_are_deterministic_and_sorted_and_read_back_equal(self):
        cache, _ = self.run_groups(["crude-oil", "lng"], scripted())
        a, meta = T.cache_bytes(cache)
        again = T.read_cache(*self.write(cache))
        self.assertEqual(T.cache_bytes(again), (a, meta))
        self.assertEqual(a[4:8], b"\x00\x00\x00\x00", "no time stamp in the archive")
        text = gzip.decompress(a).decode()
        lines = text.splitlines()
        self.assertEqual(lines[0], "m,r,f,group,p,kg,est")
        self.assertTrue(all(l.split(",")[1:3] == ["IND", "M"] for l in lines[1:]))
        self.assertEqual(lines[1:], sorted(lines[1:], key=lambda l: (l.split(",")[3], l.split(",")[0], l.split(",")[4])))

    def write(self, cache):
        T.write_cache(cache, *self.paths)
        return self.paths

    def test_an_unchanged_cache_is_not_written_again(self):
        cache, _ = self.run_groups(["crude-oil"], scripted())
        self.write(cache)
        before = os.stat(self.paths[0]).st_mtime_ns
        self.write(cache)
        self.assertEqual(os.stat(self.paths[0]).st_mtime_ns, before)

    def test_a_cache_of_more_rows_than_the_go_allows_is_not_written(self):
        cache, _ = self.run_groups(["crude-oil"], scripted())
        with mock.patch.object(T, "MAX_CACHE_ROWS", len(cache.rows) - 1):
            with self.assertRaises(T.Stop):
                self.write(cache)
        self.assertFalse(os.path.exists(self.paths[0]))

    def estimated_ask(self):
        def ask(code, periods):
            rows = []
            for i, p in enumerate(periods):
                rows.append(row(code, p, (643, "RUS", "Russian Federation"), 1_000_000, est=(i % 2 == 0)))
                rows.append(row(code, p, (682, "SAU", "Saudi Arabia"), 2_000_000))
            return doc_of(rows)
        return ask

    def test_the_estimated_kilograms_are_kept_beside_each_sum_of_the_cache_and_summed_over_the_codes(self):
        cache, out = self.run_groups(["coal"], self.estimated_ask())
        codes = len(MC.comtrade_codes_of("coal"))
        self.assertEqual(cache.est[("2024-01", "coal", "RUS")], codes * 1_000_000)
        self.assertNotIn(("2024-02", "coal", "RUS"), cache.est)
        self.assertFalse([k for k in cache.est if k[2] == "SAU"], "no estimate, no entry")
        self.assertTrue(set(cache.est) <= set(cache.rows))
        for k, v in cache.est.items():
            self.assertLessEqual(v, cache.rows[k])
        self.assertEqual(cache.rows[("2024-01", "coal", "RUS")], codes * 1_000_000, "the sum is unchanged: the estimated kilograms are in it")

    def test_a_group_read_again_replaces_its_estimated_kilograms_and_no_other_group_s(self):
        cache, _ = self.run_groups(["coal", "lng"], self.estimated_ask())
        lng = {k: v for k, v in cache.est.items() if k[1] == "lng"}
        self.assertTrue(lng)
        cache, _ = self.run_groups(["coal"], scripted(), cache=cache)
        self.assertEqual({k: v for k, v in cache.est.items() if k[1] == "lng"}, lng)
        self.assertFalse([k for k in cache.est if k[1] == "coal"], "read again with no estimated weight: none is kept")

    def test_the_column_is_the_seventh_empty_when_there_is_no_estimate_and_a_cache_with_it_is_read_back_and_written_byte_for_byte(self):
        cache, _ = self.run_groups(["coal"], self.estimated_ask())
        data, meta = T.cache_bytes(cache)
        lines = gzip.decompress(data).decode().splitlines()
        self.assertEqual(lines[0].split(","), T.FIELDS)
        by = {tuple(l.split(",")[0:1] + l.split(",")[3:5]): l.split(",") for l in lines[1:]}
        self.assertEqual(by[("2024-01", "coal", "RUS")][5:], [str(cache.rows[("2024-01", "coal", "RUS")]), str(cache.est[("2024-01", "coal", "RUS")])])
        self.assertEqual(by[("2024-02", "coal", "RUS")][6], "", "empty when none is estimated")
        back = T.read_cache(*self.write(cache))
        self.assertEqual(back.est, cache.est)
        self.assertEqual(back.rows, cache.rows)
        self.assertEqual(T.cache_bytes(back), (data, meta))
        T.write_cache(back, *self.paths)
        with open(self.paths[0], "rb") as f:
            self.assertEqual(f.read(), data)

    def test_a_cache_written_before_the_column_is_read_with_no_estimate_and_written_with_the_column(self):
        cache, _ = self.run_groups(["coal"], self.estimated_ask())
        old = "\n".join(",".join(l.split(",")[:6]) for l in gzip.decompress(T.cache_bytes(cache)[0]).decode().splitlines()) + "\n"
        self.assertEqual(old.splitlines()[0], "m,r,f,group,p,kg")
        with gzip.open(self.paths[0], "wt", encoding="utf-8", newline="") as f:
            f.write(old)
        with open(self.paths[1], "w", encoding="utf-8") as f:
            json.dump(cache.meta, f)
        back = T.read_cache(*self.paths)
        self.assertEqual(back.rows, cache.rows)
        self.assertEqual(back.est, {})
        T.write_cache(back, *self.paths)
        with gzip.open(self.paths[0], "rt", encoding="utf-8", newline="") as f:
            written = f.read().splitlines()
        self.assertEqual(written[0], "m,r,f,group,p,kg,est")
        self.assertTrue(all(l.endswith(",") for l in written[1:]), "every row has the column, empty")
        self.assertEqual(T.read_cache(*self.paths).rows, cache.rows)

    def test_the_cache_holds_the_columns_of_the_cache_and_no_value_in_dollars(self):
        self.assertEqual(T.FIELDS, ["m", "r", "f", "group", "p", "kg", "est"])

    def test_answers_on_disk_give_the_same_bytes_as_the_answers_asked_for(self):
        raw = os.path.join(self.tmp, "raw")
        live, _ = self.run_groups(["crude-oil"], scripted(), raw_dir=raw)
        offline, out = self.run_groups(["crude-oil"], T.ask_from_files(raw))
        self.assertEqual(out["read"], ["crude-oil"])
        self.assertEqual(T.cache_bytes(live), T.cache_bytes(offline))


# ====================================================================================================================== the rules of a reading by hand
class TheReadingIsByHand(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="comtrade-cli-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.av = os.path.join(self.tmp, "av.json")
        with open(self.av, "w") as f:
            json.dump(availability(), f)
        self.args = ["--availability", self.av, "--cache", os.path.join(self.tmp, "c.csv.gz"), "--meta", os.path.join(self.tmp, "m.json"),
                     "--raw", os.path.join(self.tmp, "raw")]

    def main(self, argv, env=None):
        net = Net(lambda n, params: good_answer(params))
        out = io.StringIO()
        with mock.patch.object(fetch, "request", net), mock.patch.object(fetch, "_pause", lambda *a, **k: None), mock.patch.dict(os.environ, {}, clear=False), \
                contextlib.redirect_stdout(out):
            os.environ.pop("GITHUB_ACTIONS", None)
            os.environ.update(env or {})
            rc = T.main(argv + self.args)
        return rc, out.getvalue(), net

    def test_it_refuses_to_run_without_by_hand_and_asks_for_nothing(self):
        rc, out, net = self.main(["--groups", "crude-oil"])
        self.assertEqual(rc, 2)
        self.assertIn("--by-hand", out)
        self.assertEqual(net.calls, [])

    def test_it_refuses_to_run_when_github_actions_is_set_and_asks_for_nothing(self):
        for argv in (["--by-hand"], ["--by-hand", "--groups", "crude-oil"], ["--dry-run"]):
            with self.subTest(argv):
                rc, out, net = self.main(argv, env={"GITHUB_ACTIONS": "true"})
                self.assertEqual(rc, 2)
                self.assertEqual(net.calls, [])
                self.assertFalse(os.path.exists(os.path.join(self.tmp, "c.csv.gz")))

    def test_with_by_hand_it_reads_the_asked_group_and_prints_the_table(self):
        rc, out, net = self.main(["--by-hand", "--groups", "crude-oil", "--read-date", "2026-12-03"])
        self.assertEqual(rc, 0, out)
        self.assertEqual(len(net.calls), 3)
        self.assertIn("3 requests made of at most 40", out)
        self.assertIn("read: crude-oil", out)
        cache = T.read_cache(os.path.join(self.tmp, "c.csv.gz"), os.path.join(self.tmp, "m.json"))
        self.assertEqual(cache.groups(), ["crude-oil"])
        self.assertEqual(cache.meta["by"], "hand")
        self.assertTrue(os.listdir(os.path.join(self.tmp, "raw")))

    def test_a_group_outside_the_scope_is_refused_before_any_request(self):
        rc, out, net = self.main(["--by-hand", "--groups", "tin-ore"])
        self.assertEqual(rc, 2)
        self.assertEqual(net.calls, [])

    def test_a_missing_availability_list_is_refused_before_any_request(self):
        os.remove(self.av)
        rc, out, net = self.main(["--by-hand"])
        self.assertEqual(rc, 2)
        self.assertEqual(net.calls, [])

    def test_a_refusal_ends_the_sitting_after_one_request_and_exits_non_zero(self):
        net = Net(lambda n, params: err(401))
        out = io.StringIO()
        with mock.patch.object(fetch, "request", net), mock.patch.object(fetch, "_pause", lambda *a, **k: None), contextlib.redirect_stdout(out), \
                mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("GITHUB_ACTIONS", None)
            rc = T.main(["--by-hand", "--groups", "crude-oil"] + self.args)
        self.assertEqual(rc, 1)
        self.assertEqual(len(net.calls), 1)
        self.assertIn("stopped:", out.getvalue())
        self.assertIn("the network adds the key of a free account", out.getvalue())
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "c.csv.gz")), "nothing is written when nothing was read")

    def test_run_as_a_script_without_by_hand_exits_2_and_without_a_request(self):
        env = {k: v for k, v in os.environ.items() if k != "GITHUB_ACTIONS"}
        p = subprocess.run([PY, "-I", SCRIPT] + self.args, capture_output=True, text=True, env=env, timeout=60)
        self.assertEqual(p.returncode, 2)
        self.assertIn("--by-hand", p.stdout)


# ====================================================================================================================== the key is nowhere
def fragments(*parts):
    """A regular expression built from pieces, so that this file does not match what it looks for."""
    return re.compile("".join(parts), re.IGNORECASE)


# the name of the header the service reads its key from, the words for a key of the service, and the name an environment variable of one would have
KEY_PATTERNS = [
    fragments("Ocp", "-", "Apim"),
    fragments("subscription", r"[-_ ]?", "key"),
    fragments("COMTRADE", "_", "KEY"),
    fragments("COMTRADE", "_", "API"),
    fragments("COMTRADE", "_", "TOKEN"),
]
SKIP_DIRS = {".git", "node_modules", "dist", "__pycache__", ".venv", "raw", ".cache"}
TEXT_SUFFIXES = (".py", ".mjs", ".cjs", ".ts", ".tsx", ".js", ".json", ".md", ".csv", ".yml", ".yaml", ".html", ".css", ".txt", ".sh", ".toml")


def repository_files(root=ROOT):
    for base in ("pipeline", "web", "docs", "data", ".github"):
        for d, dirs, files in os.walk(os.path.join(root, base)):
            dirs[:] = [x for x in dirs if x not in SKIP_DIRS]
            for name in files:
                if name.endswith(TEXT_SUFFIXES):
                    yield os.path.join(d, name)
    for name in os.listdir(root):
        if name.endswith(TEXT_SUFFIXES) and os.path.isfile(os.path.join(root, name)):
            yield os.path.join(root, name)


class TheKeyIsNowhere(unittest.TestCase):
    def test_no_file_of_the_repository_names_the_header_of_a_key_or_a_variable_for_one(self):
        hits = []
        for path in repository_files():
            if path.endswith(".csv.gz"):
                continue
            try:
                with open(path, encoding="utf-8") as f:
                    text = f.read()
            except (UnicodeDecodeError, OSError):
                continue
            for pat in KEY_PATTERNS:
                m = pat.search(text)
                if m:
                    hits.append((os.path.relpath(path, ROOT), m.group(0)))
        self.assertEqual(hits, [], "a key, the name of its header or a variable for it is in a file of the repository")

    def test_the_cache_files_hold_none_of_it(self):
        for name in ("monthly_comtrade.csv.gz", "monthly_comtrade_meta.json"):
            path = os.path.join(ROOT, "pipeline", "cache", name)
            if not os.path.exists(path):
                continue
            with open(path, "rb") as f:
                blob = gzip.decompress(f.read()) if name.endswith(".gz") else f.read()
            text = blob.decode("utf-8", "replace")
            for pat in KEY_PATTERNS:
                self.assertIsNone(pat.search(text), name)

    def test_the_reader_reads_no_environment_variable_but_the_one_that_refuses_a_run_on_github(self):
        with open(SCRIPT, encoding="utf-8") as f:
            src = f.read()
        names = re.findall(r"os\.environ(?:\.get)?\(?\[?[\"']([A-Z_]+)[\"']", src) + re.findall(r"getenv\(\s*[\"']([A-Z_]+)", src)
        self.assertEqual(sorted(set(names)), ["GITHUB_ACTIONS"])
        self.assertEqual(len(re.findall(r"os\.environ|getenv", src)), 1, "one read of the environment in the module")

    def test_the_reader_sets_no_header_and_prints_none(self):
        with open(SCRIPT, encoding="utf-8") as f:
            src = f.read()
        code = "\n".join(l for l in src.splitlines() if not l.lstrip().startswith("#"))
        self.assertNotRegex(code, r"headers\s*=")
        self.assertNotRegex(code, r"(?i)authorization|bearer|\.headers")
        self.assertNotRegex(code, r"(?i)print\([^)\n]*(headers|os\.environ)")

    def test_the_reader_makes_its_requests_only_through_the_helper(self):
        with open(SCRIPT, encoding="utf-8") as f:
            src = f.read()
        for forbidden in ("urllib.request", "urlopen(", "requests.get(", "requests.post(", "requests.Session(", "http.client", "socket."):
            self.assertNotIn(forbidden, src)
        self.assertEqual(len(re.findall(r"fetch\.request|\.request\(", src)), 2, "the helper's request, named once and called once")


if __name__ == "__main__":
    unittest.main()
