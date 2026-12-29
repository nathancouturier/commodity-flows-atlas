"""Tests of the data-driven alerts (build_alerts.py), the incremental PortWatch update (fetch_portwatch.py and the cache of
build_portwatch.py) and the links of the events (pipeline/freight/events.json).

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_alerts_events.py"
The tests on the published files are skipped when those files are absent.
"""
import glob
import gzip
import json
import os
import re
import shutil
import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone

import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
for sub in ("", "freight"):
    p = os.path.join(ROOT, "pipeline", sub) if sub else os.path.join(ROOT, "pipeline")
    if p not in sys.path:
        sys.path.insert(0, p)

import build_alerts as BA  # noqa: E402
import build_portwatch as BW  # noqa: E402
import event_links as EL  # noqa: E402
import fetch_portwatch as FP  # noqa: E402
import restore_portwatch as RP  # noqa: E402

FREIGHT = os.path.join(ROOT, "data", "freight")
HAVE_DATA = all(os.path.exists(os.path.join(FREIGHT, f)) for f in ("chokepoints.json", "chokepoint-lanes.json", "alerts.json"))


def load(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as fh:
        return json.load(fh)


def daily(values, last="2026-11-15"):
    """A daily frame ending on ``last``: n_total = the values (oldest first), capacity = 1e6 tonnes a transit."""
    idx = pd.date_range(end=last, periods=len(values), freq="D")
    return pd.DataFrame({"n_total": values, "capacity": [v * 1e6 for v in values]}, index=idx)


class Severity(unittest.TestCase):
    def test_thresholds(self):
        self.assertEqual(BA.severity_of(-96.2), "high")
        self.assertEqual(BA.severity_of(-60.0), "high")
        self.assertEqual(BA.severity_of(-59.9), "medium")
        self.assertEqual(BA.severity_of(-25.0), "medium")
        self.assertEqual(BA.severity_of(-24.9), "low")
        self.assertEqual(BA.severity_of(12.0), "low")
        self.assertIsNone(BA.severity_of(None))

    def test_gap_needs_a_reference(self):
        self.assertEqual(BA.gap_pct(50, 100), -50.0)
        self.assertIsNone(BA.gap_pct(50, 0))
        self.assertIsNone(BA.gap_pct(None, 100))

    def test_compare_on_a_fixed_series(self):
        """3 years of 100 transits a day, then 28 days of 4: the gap is -96% against the year earlier and the 2023 average."""
        idx = pd.date_range("2022-12-01", "2026-11-15", freq="D")
        n = pd.Series(100, index=idx)
        n[n.index > pd.Timestamp("2026-11-15") - pd.Timedelta(days=28)] = 4
        day = pd.DataFrame({"n_total": n, "capacity": n * 1e6})
        c = BW.compare(day)
        self.assertEqual(c["to"], "2026-11-15")
        self.assertEqual(c["transits"]["now"], 4 * 28)
        self.assertEqual(c["transits"]["yearAgo"], 100 * 28)
        self.assertEqual(c["transits"]["avg2023"], 100 * 28)
        self.assertEqual(c["mt"]["now"], 112.0)
        self.assertEqual(c["yearAgoTo"], "2025-11-16")  # 364 days back: the same weekdays
        gap = BA.gap_pct(c["transits"]["now"], c["transits"]["avg2023"])
        self.assertEqual(gap, -96.0)
        self.assertEqual(BA.severity_of(gap), "high")

    def test_compare_leaves_a_missing_window_empty(self):
        day = daily([10] * 100)  # no year earlier, no 2023
        c = BW.compare(day)
        self.assertEqual(c["transits"]["now"], 280)
        self.assertIsNone(c["transits"]["yearAgo"])
        self.assertIsNone(c["transits"]["avg2023"])
        short = BW.compare(daily([10] * 20))
        self.assertIsNone(short["transits"]["now"])  # fewer than 28 days: no figure rather than a partial one

    def test_week_against_prior_averages(self):
        day = daily([10] * 400 + [20] * 7)
        c = BW.compare(day)["perDay"]
        self.assertEqual(c["week"], 20.0)
        self.assertEqual(c["prior28"], 10.0)
        self.assertEqual(c["prior365"], 10.0)

    def test_worst_passage_decides(self):
        with tempfile.TemporaryDirectory() as tmp:
            for cid, gap_now in (("a", 70), ("b", 40)):
                doc = {"compare": {"to": "2026-11-15", "days": 28, "yearAgoTo": "2025-11-16", "refYear": 2023,
                                   "transits": {"now": gap_now, "yearAgo": 100, "avg2023": 100}, "mt": {"now": 1, "yearAgo": 2, "avg2023": 2}}}
                json.dump(doc, open(os.path.join(tmp, cid + ".json"), "w"))
            chk = [{"id": "a", "name": "A", "estimates": []}, {"id": "b", "name": "B", "estimates": []}]
            hand = {"id": "x", "title": "t", "since": "2026-01", "text": "x", "event": "e", "chokepoints": ["a", "b"], "checked": "2026-11-23"}
            out = BA.build_alert(hand, {"e": {"src": "https://example.org"}}, {c["id"]: c for c in chk}, {"groups": {}, "chokepoints": {}, "y": 2024}, tmp)
            self.assertEqual(out["measures"][0]["gap2023"], -30.0)  # a alone would be medium
            self.assertEqual(out["measures"][1]["gap2023"], -60.0)
            self.assertEqual(out["severity"], "high")  # b, 60% below, decides

    def test_a_text_without_a_check_carries_no_date(self):
        with tempfile.TemporaryDirectory() as tmp:
            json.dump({"compare": {"to": "2026-11-15", "days": 28, "yearAgoTo": "x", "refYear": 2023, "transits": {"now": 1, "yearAgo": 1, "avg2023": 1},
                                   "mt": {"now": 1, "yearAgo": 1, "avg2023": 1}}}, open(os.path.join(tmp, "a.json"), "w"))
            hand = {"id": "x", "title": "t", "since": "2026-01", "text": "x", "event": "e", "chokepoints": ["a"]}
            out = BA.build_alert(hand, {"e": {"src": "u", "also": [{"label": "L", "url": "https://example.org"}]}}, {"a": {"id": "a", "name": "A"}},
                                 {"groups": {}, "chokepoints": {}, "y": 2024}, tmp)
            self.assertNotIn("checked", out)
            self.assertEqual(out["also"], [{"label": "L", "url": "https://example.org"}])
            hand["checked"] = "2026-11-23"
            self.assertEqual(BA.build_alert(hand, {"e": {"src": "u"}}, {"a": {"id": "a", "name": "A"}}, {"groups": {}, "chokepoints": {}, "y": 2024}, tmp)["checked"], "2026-11-23")

    def test_a_country_with_enough_cargo_is_in_whatever_the_commodity(self):
        lanes = {"groups": {"g": {"k": "k1"}, "h": {"k": "k2"}},
                 "chokepoints": {"a": [["g", "AAA", "BBB", 100.0, 1], ["h", "CCC", "BBB", BA.COUNTRY_MT_MIN, 1], ["h", "DDD", "EEE", BA.COUNTRY_MT_MIN - 0.1, 1],
                                       ["h", "FFF", "GGG", 90.0, 0]],
                         "b": [["g", "AAA", "BBB", 100.0, 1]]}}
        heavy = BA.heavy_countries(lanes, ["a", "b"])
        self.assertEqual([c for c, _ in heavy], ["BBB", "AAA", "CCC"])  # a pair that only may cross is left out; one that crosses both counts once
        self.assertEqual(dict(heavy)["BBB"], 100.0 + BA.COUNTRY_MT_MIN)

    def test_add_countries_appends_to_the_derived_list_with_its_reason(self):
        chk = {"a": {"id": "a", "name": "A", "estimates": []}}
        lanes = {"groups": {"g": {"k": "k1"}}, "chokepoints": {"a": [["g", "AAA", "BBB", 30.0, 1]]}, "y": 2024}
        hand = {"id": "x", "title": "t", "since": "2026-01", "text": "x", "event": "e", "chokepoints": ["a"],
                "override": {"addCountries": ["ZZZ", "AAA"], "reason": "named by the event"}}
        with tempfile.TemporaryDirectory() as tmp:
            json.dump({"compare": {"to": "2026-11-15", "days": 28, "yearAgoTo": "x", "refYear": 2023, "transits": {"now": 1, "yearAgo": 1, "avg2023": 1},
                                   "mt": {"now": 1, "yearAgo": 1, "avg2023": 1}}}, open(os.path.join(tmp, "a.json"), "w"))
            out = BA.build_alert(hand, {"e": {"src": "u"}}, chk, lanes, tmp)
            self.assertEqual(out["countries"], ["AAA", "BBB", "ZZZ"])  # the derived ones first, the added one once
            self.assertEqual(out["override"], {"addCountries": ["ZZZ", "AAA"], "reason": "named by the event"})
            hand["override"].pop("reason")
            with self.assertRaises(ValueError):
                BA.build_alert(hand, {"e": {"src": "u"}}, chk, lanes, tmp)

    def test_override_needs_a_reason(self):
        hand = {"id": "x", "title": "t", "since": "2026-01", "text": "x", "event": "e", "chokepoints": ["a"], "checked": "2026-11-23",
                "override": {"commodities": ["lng"]}}
        with tempfile.TemporaryDirectory() as tmp:
            json.dump({"compare": {"to": "2026-11-15", "days": 28, "yearAgoTo": "x", "refYear": 2023, "transits": {"now": 1, "yearAgo": 1, "avg2023": 1},
                                   "mt": {"now": 1, "yearAgo": 1, "avg2023": 1}}}, open(os.path.join(tmp, "a.json"), "w"))
            with self.assertRaises(ValueError):
                BA.build_alert(hand, {"e": {"src": "u"}}, {"a": {"id": "a", "name": "A"}}, {"groups": {}, "chokepoints": {}, "y": 2024}, tmp)
            hand["override"]["reason"] = "because"
            out = BA.build_alert(hand, {"e": {"src": "u"}}, {"a": {"id": "a", "name": "A"}}, {"groups": {}, "chokepoints": {}, "y": 2024}, tmp)
            self.assertEqual(out["commodities"], ["lng"])
            self.assertEqual(out["override"]["reason"], "because")

    def test_an_alert_may_point_to_several_events_the_first_is_the_main_one(self):
        chk = {"a": {"id": "a", "name": "A"}}
        lanes = {"groups": {}, "chokepoints": {}, "y": 2024}
        events = {"e": {"src": "https://main.example", "also": [{"label": "L", "url": "https://example.org"}]}, "f": {"src": "https://other.example"}}
        with tempfile.TemporaryDirectory() as tmp:
            json.dump({"compare": {"to": "2026-11-15", "days": 28, "yearAgoTo": "x", "refYear": 2023, "transits": {"now": 1, "yearAgo": 1, "avg2023": 1},
                                   "mt": {"now": 1, "yearAgo": 1, "avg2023": 1}}}, open(os.path.join(tmp, "a.json"), "w"))
            hand = {"id": "x", "title": "t", "since": "2026-01", "text": "x", "event": "e", "events": ["e", "f"], "chokepoints": ["a"]}
            out = BA.build_alert(hand, events, chk, lanes, tmp)
            self.assertEqual((out["event"], out["events"]), ("e", ["e", "f"]))
            self.assertEqual((out["src"], out["also"]), ("https://main.example", events["e"]["also"]))  # the banner follows the main event
            # an alert with one event lists it too
            one = BA.build_alert({k: v for k, v in hand.items() if k != "events"}, events, chk, lanes, tmp)
            self.assertEqual(one["events"], ["e"])
            for bad in ({"events": ["f", "e"]},          # the main event is not first
                        {"events": ["e", "e"]},          # twice
                        {"events": ["e", "nowhere"]},    # unknown event
                        {"events": []}, {"events": "e"}):
                with self.assertRaises(ValueError, msg=str(bad)):
                    BA.build_alert({**hand, **bad}, events, chk, lanes, tmp)


class OilFlowAndAis(unittest.TestCase):
    """The banner prints the EIA's oil flow before the count of ships, and says what the count misses (METHODOLOGY.md, section 5, Alerts)."""

    @staticmethod
    def row(v, y, k="petroleum-liquids"):
        return {"k": k, "f": {"v": v, "u": "mb/d", "y": y, "s": "eia-steo-security", "n": f"note {y}"}}

    def build(self, chk, **hand):
        with tempfile.TemporaryDirectory() as tmp:
            for c in chk:
                json.dump({"compare": {"to": "2026-11-15", "days": 28, "yearAgoTo": "x", "refYear": 2023, "transits": {"now": 1, "yearAgo": 1, "avg2023": 1},
                                       "mt": {"now": 1, "yearAgo": 1, "avg2023": 1}}}, open(os.path.join(tmp, c["id"] + ".json"), "w"))
            alert = {"id": "x", "title": "t", "since": "2026-01", "text": "x", "event": "e", "chokepoints": [c["id"] for c in chk], **hand}
            return BA.build_alert(alert, {"e": {"src": "u"}}, {c["id"]: c for c in chk}, {"groups": {}, "chokepoints": {}, "y": 2024}, tmp)["measures"]

    def test_the_flow_is_the_latest_quarter_of_the_passage_and_the_period_named_by_hand(self):
        a = {"id": "a", "name": "A", "shares": [self.row(9.1, "3Q26"), self.row(5.1, "2Q26"), self.row(21.6, "4Q25"), self.row(1.4, "3Q27", "lng"), self.row(20.7, 2024)]}
        b = {"id": "b", "name": "B", "shares": [self.row(4.0, "1Q26"), self.row(8.8, 2023)]}
        got = self.build([a, b], flows=[{"chokepoint": "a", "ref": "4Q25"}, {"chokepoint": "b", "ref": 2023, "name": "B and its pipeline"}])
        self.assertEqual([(x["v"], x["y"]) for x in (got[0]["flow"]["now"], got[0]["flow"]["ref"])], [(9.1, "3Q26"), (21.6, "4Q25")])
        self.assertEqual(got[0]["flow"]["now"], a["shares"][0]["f"])   # the whole figure: its unit, its source and its note
        self.assertNotIn("name", got[0]["flow"])
        self.assertEqual((got[1]["flow"]["name"], got[1]["flow"]["now"]["y"], got[1]["flow"]["ref"]["v"]), ("B and its pipeline", "1Q26", 8.8))
        # no flow is asked for: none is written
        self.assertNotIn("flow", self.build([a])[0])

    def test_a_flow_with_no_row_or_of_another_passage_stops_the_build(self):
        a = {"id": "a", "name": "A", "shares": [self.row(9.1, "3Q26"), self.row(20.7, 2024)]}
        for bad in ([{"chokepoint": "a", "ref": "4Q25"}], [{"chokepoint": "b", "ref": 2024}]):
            with self.assertRaises(ValueError, msg=str(bad)):
                self.build([a], flows=bad)
        with self.assertRaises(ValueError):
            self.build([{"id": "a", "name": "A"}], flows=[{"chokepoint": "a", "ref": 2024}])

    def test_the_sentence_on_ships_with_ais_off_follows_the_passage_that_has_it(self):
        a = {"id": "a", "name": "A", "ais": {"text": "Many ships are not counted.", "why": "w", "src": []}}
        got = self.build([a, {"id": "b", "name": "B"}])
        self.assertEqual(got[0]["ais"], "Many ships are not counted.")
        self.assertNotIn("ais", got[1])

    def test_the_severity_says_that_it_rests_on_the_ships_seen_on_ais(self):
        self.assertTrue(BA.severity_note({"name": "A", "gap2023": -97.0}).startswith("Severity from the transits seen on AIS over 28 days (IMF PortWatch) against the 2023 average: "))


@unittest.skipUnless(HAVE_DATA, "the freight files are not built")
class HormuzIsNotCalledClosed(unittest.TestCase):
    """Ships still cross the strait, many with AIS off: no title, banner or lane note says that it is closed, and no count is given as the whole traffic."""

    CLOSED = r"(?i)\bclos(?:ed|ure)\b"

    def test_no_title_banner_or_lane_note_says_closed(self):
        texts = [t for a in load(FREIGHT, "alerts.json") if "hormuz" in a["chokepoints"] for t in (a["title"], a["text"])]
        texts += [e["title"] for e in load(FREIGHT, "events.json") if "hormuz" in e.get("chokepoints", []) and e["date"] >= "2026-02-28"]
        for path in [os.path.join(FREIGHT, "routes.json"), *glob.glob(os.path.join(FREIGHT, "lanes", "*.json"))]:
            rows = load(path)
            texts += {s["text"] for r in (rows["lanes"] if isinstance(rows, dict) else rows) for s in r.get("status") or [] if "Hormuz" in s["text"]}
        self.assertTrue(any(t.startswith("Traffic through the Strait of Hormuz has been severely reduced") for t in texts), "the lane note is among the texts read")
        for t in texts:
            self.assertNotRegex(t, self.CLOSED)
        self.assertEqual(next(a["title"] for a in load(FREIGHT, "alerts.json") if a["id"] == "hormuz-2026"), "Strait of Hormuz: traffic severely reduced")

    def test_every_portwatch_count_of_the_hormuz_events_says_seen_on_ais(self):
        seen = 0
        for e in load(FREIGHT, "events.json"):
            for sentence in re.split(r"(?<=[a-z)])\. (?=[A-Z])", e.get("impact", "")):
                if "PortWatch" in sentence and "hormuz" in e.get("chokepoints", []):
                    seen += 1
                    self.assertRegex(sentence, r"\bon AIS\b", e["id"])
        self.assertGreaterEqual(seen, 4)

    def test_the_banner_of_hormuz_carries_the_rows_of_the_eia_and_the_sentence_on_ais(self):
        chk = {c["id"]: c for c in load(FREIGHT, "chokepoints.json")}
        for a in load(FREIGHT, "alerts.json"):
            for m in a["measures"]:
                rows = [s["f"] for s in chk[m["chokepoint"]]["shares"] if s["k"] == "petroleum-liquids"]
                self.assertIn(m["flow"]["now"], rows, m["chokepoint"])
                self.assertIn(m["flow"]["ref"], rows, m["chokepoint"])
                self.assertEqual(m.get("ais"), (chk[m["chokepoint"]].get("ais") or {}).get("text"), m["chokepoint"])
        hormuz = next(a for a in load(FREIGHT, "alerts.json") if a["id"] == "hormuz-2026")["measures"][0]
        self.assertEqual(hormuz["flow"]["ref"]["y"], "4Q25")           # the last full quarter before the strikes (the row's own note)
        self.assertIn("AIS off", hormuz["ais"])

    def test_the_reason_on_the_passage_page_quotes_the_eia(self):
        why = next(c for c in load(FREIGHT, "chokepoints.json") if c["id"] == "hormuz")["ais"]["why"]
        quotations = [q["quotation"] for q in load(ROOT, "pipeline", "tests", "fixtures", "eia_steo_security_quotations.json")["quotations"]]
        said = re.findall(r'"([^"]+)"', why)
        self.assertEqual(len(said), 2)
        for s in said:
            self.assertTrue(any(s in q for q in quotations), s)


@unittest.skipUnless(HAVE_DATA, "the freight files are not built")
class Derived(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.chk = {c["id"]: c for c in load(FREIGHT, "chokepoints.json")}
        cls.lanes = load(FREIGHT, "chokepoint-lanes.json")

    def test_hormuz_commodities_and_countries(self):
        ks = [x[0] for x in BA.exposed_commodities(self.chk, ["hormuz"])]
        for k in ("crude-oil", "lng", "lpg", "urea", "refined-products", "phosphate", "aluminium"):
            self.assertIn(k, ks)
        for k in ("wheat", "iron-ore", "thermal-coal"):
            self.assertNotIn(k, ks)
        exp, imp = BA.exposed_countries(self.lanes, ["hormuz"], set(ks))
        for c in ("SAU", "IRQ", "QAT", "ARE", "KWT"):
            self.assertIn(c, exp)
        for c in ("CHN", "IND"):
            self.assertIn(c, imp)

    def test_bab_el_mandeb_commodities_and_countries(self):
        ks = [x[0] for x in BA.exposed_commodities(self.chk, ["bab-el-mandeb"])]
        # the commodities the audit found missing from the hand-written list
        for k in ("phosphate", "potash", "palm-oil", "rice"):
            self.assertIn(k, ks)
        exp, _ = BA.exposed_countries(self.lanes, ["bab-el-mandeb"], set(ks))
        self.assertIn("JOR", exp)  # Jordan: the largest phosphate-rock lane

    def test_a_commodity_needs_the_share_or_the_tonnage(self):
        chk = {"p": {"estimates": [
            {"k": "small", "f": {"v": 2.0}, "mt": [5.0, 5.0]},
            {"k": "share", "f": {"v": 10.0}, "mt": [5.0, 5.0]},
            {"k": "tonnes", "f": {"v": 2.0}, "mt": [50.0, 50.0]},
        ]}}
        self.assertEqual({x[0] for x in BA.exposed_commodities(chk, ["p"])}, {"share", "tonnes"})

    def test_the_countries_of_the_published_alerts(self):
        """The countries the audit found missing (the lanes carry at least COUNTRY_MT_MIN Mt for them) and the two added by hand."""
        alerts = {a["id"]: a for a in load(FREIGHT, "alerts.json")}
        for c in ("JPN", "TWN", "SGP", "IRN"):
            self.assertIn(c, alerts["hormuz-2026"]["countries"], c)
        for c in ("EGY", "KOR", "NLD", "IRQ", "YEM"):
            self.assertIn(c, alerts["red-sea-2023"]["countries"], c)
        self.assertIn("TUR", alerts["black-sea-2026"]["countries"])
        for a in alerts.values():
            for c, _ in BA.heavy_countries(self.lanes, a["chokepoints"]):
                self.assertIn(c, a["countries"], (a["id"], c))
        # what an override adds is explained to the reader
        self.assertIn("crude-irn", alerts["hormuz-2026"]["override"]["reason"])
        self.assertIn("YEM", alerts["red-sea-2023"]["override"]["addCountries"])

    def test_pairs_through_two_passages_count_once(self):
        lanes = {"groups": {"g": {"k": "k1"}}, "chokepoints": {"a": [["g", "AAA", "BBB", 14.0, 1], ["g", "CCC", "DDD", 86.0, 1]],
                                                                "b": [["g", "AAA", "BBB", 14.0, 1], ["g", "EEE", "FFF", 50.0, 0]]}}
        exp, imp = BA.exposed_countries(lanes, ["a", "b"], {"k1"})
        # AAA to BBB is 14 of 100 Mt, below 15% (counted twice it would be 28 of 114 and be listed); a pair that only may cross is left out
        self.assertEqual(exp, ["CCC"])
        self.assertEqual(imp, ["DDD"])

    def test_published_alerts_are_what_the_builder_gives(self):
        hand = load(ROOT, "pipeline", "freight", "alerts.json")
        events = load(ROOT, "pipeline", "freight", "events.json")
        out = BA.build(hand, events, list(self.chk.values()), self.lanes, os.path.join(FREIGHT, "portwatch"))
        self.assertEqual(out, load(FREIGHT, "alerts.json"))
        for a in out:
            self.assertIn(a["severity"], ("low", "medium", "high"))
            self.assertNotIn("reviewed", a)  # only a text read against its source carries a date, and it is called "checked"
            if "checked" in a:
                self.assertRegex(a["checked"], r"^\d{4}-\d{2}-\d{2}$")
            self.assertEqual(a["decidedBy"]["gap"], min(m["gap2023"] for m in a["measures"]))
            for m in a["measures"]:
                self.assertEqual(m["s"], "portwatch")
                self.assertRegex(m["to"], r"^\d{4}-\d{2}-\d{2}$")

    def test_build_freight_no_longer_writes_the_alerts(self):
        with open(os.path.join(ROOT, "pipeline", "freight", "build_freight.py"), encoding="utf-8") as fh:
            src = fh.read()
        self.assertNotIn('"alerts.json"), "w"', src)


class IncrementalFetch(unittest.TestCase):
    def row(self, d, pid="chokepoint1", n=10):
        r = {k: 1 for k in BW.FIELDS}
        r.update({"date": d, "portid": pid, "portname": "Suez Canal", "n_total": n})
        return r

    def test_plan(self):
        today = date(2026, 11, 25)
        self.assertEqual(FP.plan(False, "2026-11-22", "2026-11-15", today), ("full", "1=1"))
        self.assertEqual(FP.plan(True, None, "2026-11-15", today), ("full", "1=1"))
        mode, where = FP.plan(True, "2026-11-22", "2026-11-15", today)
        self.assertEqual(mode, "incremental")
        self.assertEqual(where, "date > '2026-11-01'")  # the last day stored less the overlap
        # a month after the last full download: the whole table again
        self.assertEqual(FP.plan(True, "2026-10-28", "2026-11-15", today)[0], "full")
        self.assertEqual(FP.plan(True, "2026-10-29", "2026-11-15", today)[0], "incremental")

    def test_merge_has_no_duplicate_day_and_the_newer_row_wins(self):
        old = [self.row("2026-11-01", n=1), self.row("2026-11-02", n=2), self.row("2026-11-03", n=3)]
        new = [self.row("2026-11-03", n=33), self.row("2026-11-04", n=4)]
        out = BW.merge_days(old, new)
        keys = [(r["date"], r["portid"]) for r in out]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual([r["n_total"] for r in out], [1, 2, 33, 4])
        self.assertEqual(BW.merge_days(out, new), out)  # merging the same days again changes nothing

    def test_cache_round_trip_is_byte_identical(self):
        rows = [self.row("2025-12-31"), self.row("2026-01-01", pid="chokepoint2"), self.row("2026-01-01")]
        with tempfile.TemporaryDirectory() as tmp:
            BW.write_cache(rows, tmp)
            self.assertEqual(sorted(os.path.basename(p) for p in glob.glob(os.path.join(tmp, "*"))), ["daily_2025.csv.gz", "daily_2026.csv.gz"])
            first = {p: open(p, "rb").read() for p in glob.glob(os.path.join(tmp, "*"))}
            back = BW.read_cache(tmp)
            self.assertEqual(back, BW.merge_days([], rows))
            BW.write_cache(back, tmp)
            self.assertEqual(first, {p: open(p, "rb").read() for p in glob.glob(os.path.join(tmp, "*"))})
            with gzip.open(os.path.join(tmp, "daily_2026.csv.gz"), "rt") as fh:
                self.assertEqual(fh.readline().strip().split(",")[:3], ["date", "portid", "portname"])

    def test_run_downloads_only_the_new_days(self):
        """A full run builds the cache; the next run asks for the days after the last one stored and merges them."""
        ports = [f"chokepoint{i}" for i in range(1, 13)]
        chk = [{"id": f"cp{i}", "portwatch": p} for i, p in enumerate(ports, 1)]
        start = date(2025, 1, 1)
        table = [self.row((start + timedelta(days=i)).isoformat(), pid=p, n=10) for i in range(500) for p in ports]
        asked = []

        def fake_fetch(where):
            asked.append(where)
            if where == "1=1":
                return [dict(r) for r in table]
            since = where.split("'")[1]
            new_day = (start + timedelta(days=500)).isoformat()
            return [{**r, "n_total": 11} for r in table if r["date"] > since] + [self.row(new_day, pid=p, n=12) for p in ports]

        statuses = {}

        class Status:
            @staticmethod
            def get(source):
                return dict(statuses.get(source, {}))

            @staticmethod
            def record_success(source, records=None, data_to=None, note="updated", state=None):
                st = dict((statuses.get(source, {}).get("state")) or {})
                st.update(state or {})
                statuses[source] = {"records": records, "data_to": data_to, "state": st, "last_success": date.today().isoformat() + "T00:00:00Z"}

            @staticmethod
            def record_failure(source, error, previous=None):
                statuses[source] = {**statuses.get(source, {}), "failed": str(error)}

        with tempfile.TemporaryDirectory() as tmp:
            saved = (FP.fetch_rows, FP.status, FP.OUT, FP.RAW, FP.CHK, BW.read_cache.__defaults__, BW.write_cache.__defaults__, BW.update_headlines)
            try:
                json.dump(chk, open(os.path.join(tmp, "chk.json"), "w"))
                cache = os.path.join(tmp, "cache")
                FP.fetch_rows, FP.status, FP.CHK = fake_fetch, Status, os.path.join(tmp, "chk.json")
                FP.OUT, FP.RAW = os.path.join(tmp, "out"), os.path.join(tmp, "no-raw")
                BW.read_cache.__defaults__, BW.write_cache.__defaults__ = (cache,), (cache,)
                BW.update_headlines = lambda *a, **k: 0
                FP.main()
                self.assertEqual(asked, ["1=1"])
                self.assertEqual(statuses["portwatch"]["records"], 500 * 12)
                self.assertEqual(statuses["portwatch"]["state"]["mode"], "full")
                self.assertEqual(len(glob.glob(os.path.join(tmp, "out", "*.json"))), 12)
                FP.main()
                self.assertEqual(len(asked), 2)
                self.assertTrue(asked[1].startswith("date > '"), asked)
                self.assertEqual(statuses["portwatch"]["state"]["mode"], "incremental")
                rows = BW.read_cache(cache)
                self.assertEqual(len(rows), 501 * 12)  # one new day; the revised overlap replaced, not added
                self.assertEqual(len({(r["date"], r["portid"]) for r in rows}), 501 * 12)
                self.assertEqual(rows[-1]["n_total"], 12)
                self.assertEqual(rows[-20]["n_total"], 11)  # a day inside the overlap was revised
                self.assertEqual(rows[0]["n_total"], 10)    # a day before it was kept as stored
                self.assertEqual(statuses["portwatch"]["data_to"], (start + timedelta(days=500)).isoformat())
                doc = json.load(open(os.path.join(tmp, "out", "cp1.json")))
                self.assertEqual(doc["y"], (start + timedelta(days=500)).isoformat())
                self.assertIn("compare", doc)
            finally:
                (FP.fetch_rows, FP.status, FP.OUT, FP.RAW, FP.CHK, BW.read_cache.__defaults__, BW.write_cache.__defaults__, BW.update_headlines) = saved

    def test_a_shrinking_table_is_refused(self):
        statuses = {"portwatch": {"records": 1000, "data_to": "2026-01-01", "state": {"full_refresh": date.today().isoformat()}}}
        rows = [self.row("2026-01-01")]
        with tempfile.TemporaryDirectory() as tmp:
            saved = (FP.fetch_rows, FP.status, BW.read_cache.__defaults__, BW.write_cache.__defaults__)

            class Status:
                @staticmethod
                def get(source):
                    return statuses[source]

                @staticmethod
                def record_success(*a, **k):
                    raise AssertionError("recorded as a success")

                @staticmethod
                def record_failure(source, error, previous=None):
                    statuses[source] = {**statuses[source], "failed": str(error)}

            try:
                BW.write_cache(rows, tmp)
                BW.read_cache.__defaults__, BW.write_cache.__defaults__ = (tmp,), (tmp,)
                FP.fetch_rows, FP.status = lambda where: [self.row("2026-01-02")], Status
                FP.main()
            finally:
                FP.fetch_rows, FP.status, BW.read_cache.__defaults__, BW.write_cache.__defaults__ = saved
            self.assertIn("below 95%", statuses["portwatch"]["failed"])
            self.assertEqual(len(BW.read_cache(tmp)), 1)  # the previous cache is kept


def ev(**kw):
    return {"id": "e", "date": "2026-01", "title": "T", "kind": "conflict", "summary": "", "src": "https://example.org", **kw}


class EventLinkRule(unittest.TestCase):
    """The rule of pipeline/freight/event_links.py on small texts: whole words, no guess."""

    def test_whole_words_only(self):
        self.assertEqual(EL.named_commodities("Shipping of tinplate, gasoline and oil-fired plants"), ["refined-products"])
        self.assertEqual(EL.named_commodities("tin and cobalt"), ["cobalt", "tin"])
        self.assertEqual(EL.named_commodities("a gas turbine"), [])
        self.assertEqual(EL.named_commodities("fuel oil and bunker costs"), ["refined-products"])  # fuel oil is a product, not crude
        self.assertEqual(EL.named_commodities("Brent and crude"), ["crude-oil"])
        self.assertEqual(EL.named_commodities("liquefied natural gas and natural gas"), ["lng", "natural-gas"])
        self.assertEqual(EL.named_commodities("coking coal"), ["met-coal"])
        self.assertEqual(EL.named_commodities("thermal and coking coal"), ["met-coal", "thermal-coal"])
        self.assertEqual(EL.named_commodities("Houthi attacks: many tankers and LNG carriers diverted"), ["lng"])

    def test_an_event_that_names_none_has_none(self):
        self.assertEqual(EL.derive(ev(summary="Container ships queued for days", impact="Hundreds of ships diverted via the Cape")), [])

    def test_the_name_of_a_linked_asset_counts(self):
        self.assertEqual(EL.derive(ev(summary="The terminal shut for months", assets=["freeport-lng"])), ["lng"])

    def test_a_linked_route_or_passage_does_not_name_a_commodity(self):
        self.assertEqual(EL.derive(ev(summary="Traffic fell", routes=["russia-baltic-india-crude"], chokepoints=["hormuz"])), [])

    def test_the_words_of_the_metals_and_softs(self):
        self.assertEqual(EL.named_commodities("Export of palm oil, refined palm oil and used cooking oil"), ["palm-oil"])
        self.assertEqual(EL.named_commodities("crude palm oil"), ["palm-oil"])  # crude palm oil is not crude oil
        self.assertEqual(EL.named_commodities("an exhaust gas cleaning system and very large gas carriers"), [])
        self.assertEqual(EL.named_commodities("liquefied natural gas"), ["lng"])
        self.assertEqual(EL.named_commodities("liquefied petroleum gas (LPG)"), ["lpg"])
        self.assertEqual(EL.named_commodities("Chinese steel mills and steel producers"), [])
        self.assertEqual(EL.named_commodities("tariffs on steel, aluminum and copper"), ["aluminium", "copper", "steel"])
        self.assertEqual(EL.named_commodities("rare earths, rice and potash"), ["potash", "rare-earths", "rice"])

    def test_a_currency_does_not_name_a_country(self):
        countries = [{"c": "USA", "name": "United States"}, {"c": "CHN", "name": "China"}, {"c": "RUS", "name": "Russia"}, {"c": "AUS", "name": "Australia"}]
        # "US dollars" named the United States (the Russian rouble gas event of 2022 was listed on the US page)
        self.assertEqual(EL.named_countries("payments switched from US dollars and euros to roubles", countries), [])
        self.assertEqual(EL.named_countries("a price of US$ 5 or 5 U.S. dollars", countries), [])
        self.assertEqual(EL.named_countries("Australian dollars, Chinese yuan and Russian roubles", countries), [])
        # the country itself is still named
        self.assertEqual(EL.named_countries("US forces seized a tanker; payments in US dollars", countries), ["USA"])
        self.assertEqual(EL.named_countries("Chinese buyers paid in Chinese yuan", countries), ["CHN"])

    def test_countries_by_name_and_demonym_but_not_a_sea(self):
        countries = [{"c": "OMN", "name": "Oman"}, {"c": "IND", "name": "India"}, {"c": "BRA", "name": "Brazil"}, {"c": "CHN", "name": "China"}]
        self.assertEqual(EL.named_countries("Tankers in the Gulf of Oman and the Indian Ocean", countries), [])
        self.assertEqual(EL.named_countries("Brazil-China ore flows and Indian refiners", countries), ["BRA", "CHN", "IND"])


@unittest.skipUnless(os.path.exists(os.path.join(ROOT, "pipeline", "freight", "events.json")), "no events file")
class EventLinks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.events = load(ROOT, "pipeline", "freight", "events.json")
        cls.by_id = {e["id"]: e for e in cls.events}
        cls.commodities = {c["id"] for c in load(ROOT, "data", "commodities", "index.json")}
        cls.countries_index = load(ROOT, "data", "countries", "index.json")
        cls.countries = {c["c"] for c in cls.countries_index}
        cls.assets = set()
        for f in glob.glob(os.path.join(ROOT, "data", "infrastructure", "*.geojson")):
            cls.assets |= {x["properties"]["id"] for x in load(f)["features"]}
        cls.prices = {m["id"]: m["k"] for m in load(ROOT, "data", "prices", "index.json")}

    def test_every_link_is_an_id_of_the_atlas(self):
        for e in self.events:
            for key, known in (("commodities", self.commodities), ("countries", self.countries), ("assets", self.assets)):
                for v in e.get(key, []):
                    self.assertIn(v, known, (e["id"], key))
                self.assertEqual(len(e.get(key, [])), len(set(e.get(key, []))), (e["id"], key))

    def test_the_commodities_are_what_the_rule_gives(self):
        """Every event links to exactly the commodities its own text names (whole words, rule in event_links.py): none is guessed,
        none that the text names is missing."""
        for e in self.events:
            self.assertEqual(sorted(e.get("commodities", [])), EL.derive(e), e["id"])

    def test_the_countries_and_assets_are_named_in_the_text(self):
        for e in self.events:
            names = [w for a in e.get("assets", []) for w in EL.ASSET_WORDS.get(a, [])]
            text = EL.text_of(e, names)
            self.assertEqual(sorted(e.get("countries", [])), EL.named_countries(text, self.countries_index), e["id"])
            self.assertEqual(sorted(e.get("assets", [])), EL.named_assets(text), e["id"])

    def test_the_cases_of_the_review(self):
        # the Black Sea event names tankers and the oil exports of Kazakhstan; the Red Sea event names LNG carriers; the Hormuz event
        # names oil, LNG and petroleum products
        self.assertIn("crude-oil", self.by_id["black-sea-attacks-2026"]["commodities"])
        self.assertIn("lng", self.by_id["red-sea-houthi-2023"]["commodities"])
        self.assertTrue({"crude-oil", "lng", "refined-products"} <= set(self.by_id["iran-war-hormuz-2026"]["commodities"]))
        # a text that names no commodity at all gets none (and the site shows it with every commodity)
        for k in ("gaza-ceasefire-2025", "suez-return-2026", "somali-piracy-2008-2011"):
            self.assertNotIn("commodities", self.by_id[k])

    def test_every_text_was_read_against_a_page_and_says_when(self):
        """Every event carries the day its text was read against the page it cites (`src`, and `also` for the others), a link, and an
        end that is not before its start."""
        today = datetime.now(timezone.utc).date().isoformat()
        for e in self.events:
            self.assertRegex(e.get("checked", ""), r"^\d{4}-\d{2}-\d{2}$", e["id"])
            self.assertLessEqual(e["checked"], today, e["id"])
            self.assertTrue(e["src"].startswith("https://"), e["id"])
            for x in e.get("also", []):
                self.assertTrue(x["label"] and x["url"].startswith("https://"), e["id"])
            if "end" in e:
                self.assertGreaterEqual(e["end"], e["date"][:len(e["end"])], e["id"])
        self.assertEqual(len({e["id"] for e in self.events}), len(self.events))

    def test_no_event_cites_a_disambiguation_page_or_a_paid_service(self):
        for e in self.events:
            urls = [e["src"]] + [x["url"] for x in e.get("also", [])]
            for u in urls:
                self.assertFalse(u.endswith("/wiki/Gulf_of_Oman_incident"), e["id"])
                self.assertNotIn("Iran%E2%80%93Israel_war", u, e["id"])
                self.assertNotIn("lloydslist.com", u, e["id"])
            self.assertNotIn("Lloyd's List", e["summary"] + e.get("impact", ""), e["id"])

    def test_the_corrections_of_the_audit(self):
        """C-087: the points of the list, as they stand in the file."""
        ev = self.by_id
        self.assertGreaterEqual(ev["us-lng-freeport-2022"]["end"], "2023-02")      # the plant restarted in February 2023
        self.assertNotIn("BLNG3", ev["us-lng-freeport-2022"].get("routes", []))
        self.assertNotIn("BLNG3", ev["nord-stream-2022"].get("routes", []))
        self.assertNotIn("BLNG3", ev["fukushima-2011"].get("routes", []))
        self.assertIn("2027", ev["us-port-fees-2025"]["impact"])                   # the extension of 9 November 2026
        self.assertNotIn("not verified", ev["us-port-fees-2025"]["impact"])
        self.assertNotIn("record", ev["panama-fy2025-2025"]["title"].lower())      # 13,404 is a 19.3% rebound, not a record
        self.assertNotIn("63%", ev["suez-return-2026"]["summary"] + ev["suez-return-2026"]["impact"])
        self.assertTrue({"india-europe-diesel", "middle-east-europe-diesel"} <= set(ev["eu-products-embargo-2023"]["routes"]))
        self.assertTrue(ev["black-sea-tankers-2025"]["date"].startswith("2025-11"))  # the first attacks on tankers, late November 2025

    def test_the_review_of_the_events_gev2(self):
        """GEV2: a party's account is attributed, a plan is worded as a plan, a figure has its unit, a sentence rests on a page the event
        cites, no country comes from a currency, and the PortWatch figures link their source."""
        ev = self.by_id
        v = ev["venezuela-intervention-2026"]["summary"]
        self.assertIn("pleaded not guilty", v)
        self.assertIn("According to Wikipedia about 80 people died", v)
        self.assertIn("law-enforcement action", v)
        self.assertIn("Skipper", ev["venezuela-oil-blockade-2025"]["impact"])
        self.assertIn("Hezbollah", ev["venezuela-oil-blockade-2025"]["impact"])
        d = ev["drc-cobalt-quotas-2025"]
        self.assertNotIn("lifted", d["summary"])
        self.assertIn("would", d["summary"])
        self.assertNotIn("2027", d["summary"].split("96,600 t")[1].split(",")[0])   # the 2027 quota is not on the page
        self.assertNotIn("USA", ev["russia-rouble-gas-2022"]["countries"])
        self.assertNotIn("US dollars", ev["russia-rouble-gas-2022"]["summary"])
        self.assertIn("(3,342 Neopanamax and 10,062 Panamax), up 19.3%", ev["panama-fy2025-2025"]["summary"])
        self.assertNotIn("23.86", json.dumps(ev["texas-freeze-2021"]))              # the page gives no unit
        c = ev["china-australia-coal-2020"]["summary"]
        self.assertNotIn("In January 2023", c)
        self.assertIn("reportedly", c)
        self.assertIn("not yet officially announced", c)
        for k, page in (("samarco-dam-2015", "wiki/Samarco"), ("hormuz-ceasefire-2026", "wiki/2026_Iran_war"),
                        ("us-232-50pct-2025", "adjusting-imports-of-aluminum-into-the-united-states")):
            self.assertTrue(any(page in x["url"] for x in ev[k].get("also", [])), k)
        self.assertIn("United Kingdom", ev["us-232-50pct-2025"]["summary"])
        for k in ("iran-war-hormuz-2026", "hormuz-ceasefire-2026", "hormuz-memorandum-2026", "hormuz-collapse-2026"):
            self.assertIn("https://portwatch.imf.org/", [x["url"] for x in ev[k].get("also", [])], k)
            text = ev[k]["summary"] + ev[k].get("impact", "")
            self.assertNotIn("about 77", text, k)                                   # one February baseline: 78 (the daily table)
            self.assertRegex(text, r"about 78 (?:a day )?in February", k)

    def test_the_episodes_of_the_four_gaps(self):
        """M-068 to M-071: the agricultural restrictions, the energy episodes, the metals measures and the freight milestones are on the
        timeline, each with the commodity or the countries it names."""
        ev = self.by_id
        for k in ("india-wheat-ban-2022", "indonesia-palm-oil-ban-2022", "russia-wheat-quota-2022", "rice-export-bans-2008", "belarus-potash-2021", "us-china-deal-2025",
                  "oil-collapse-2014-2016", "oil-price-war-2020", "us-russian-energy-ban-2022", "eu-russian-coal-ban-2022", "venezuela-oil-blockade-2025",
                  "us-232-steel-2018", "rusal-sanctions-2018", "us-232-50pct-2025", "us-copper-tariff-2025", "china-export-controls-2025", "eu-cbam-2026",
                  "bdi-low-2016", "hanjin-2016", "cosco-dalian-2019", "imo-eexi-cii-2023", "fueleu-maritime-2025", "us-shadow-fleet-2025"):
            self.assertIn(k, ev)
        self.assertIn("rice", ev["rice-export-bans-2008"]["commodities"])
        self.assertIn("palm-oil", ev["indonesia-palm-oil-ban-2022"]["commodities"])
        self.assertNotIn("crude-oil", ev["indonesia-palm-oil-ban-2022"]["commodities"])
        self.assertIn("copper", ev["us-copper-tariff-2025"]["commodities"])
        self.assertIn("rare-earths", ev["china-export-controls-2025"]["commodities"])
        self.assertIn("belaruskali-soligorsk", ev["belarus-potash-2021"]["assets"])
        self.assertGreaterEqual(len(self.events), 80)

    def test_an_event_alert_pair_takes_the_commodities_of_the_alert(self):
        """What the site does (web/src/lib/events.ts): the event of an alert is shown with the alert's commodities."""
        alerts = load(FREIGHT, "alerts.json")
        for a in alerts:
            self.assertIn(a["event"], self.by_id)
        hormuz = next(a for a in alerts if a["event"] == "iran-war-hormuz-2026")
        self.assertIn("lng", hormuz["commodities"])
        self.assertIn("lng", self.by_id["iran-war-hormuz-2026"]["commodities"])

    def test_an_alert_with_several_events_points_to_events_of_the_file(self):
        """The Red Sea alert also points to the Houthi blockade of July 2026 and the Black Sea alert to the tanker attacks of November
        2025; the main event and the checked texts are the same as before."""
        alerts = {a["id"]: a for a in load(FREIGHT, "alerts.json")}
        self.assertEqual(alerts["red-sea-2023"]["events"], ["red-sea-houthi-2023", "houthi-saudi-2026"])
        self.assertEqual(alerts["black-sea-2026"]["events"], ["black-sea-attacks-2026", "black-sea-tankers-2025"])
        self.assertEqual(alerts["hormuz-2026"]["events"], ["iran-war-hormuz-2026"])
        for a in alerts.values():
            self.assertEqual(a["events"][0], a["event"])
            for i in a["events"]:
                self.assertIn(i, self.by_id)
            self.assertEqual(a["checked"], "2026-12-29")

    def test_price_series_of_an_event_are_series_of_its_commodity(self):
        for e in self.events:
            for k, sid in e.get("series", {}).items():
                self.assertEqual(self.prices.get(sid), k, (e["id"], k, sid))

    def test_only_a_checked_text_carries_a_date_and_every_other_source_is_a_link(self):
        for e in self.events:
            if "checked" in e:
                self.assertRegex(e["checked"], r"^\d{4}-\d{2}-\d{2}$", e["id"])
            for x in e.get("also", []):
                self.assertTrue(x["label"] and x["url"].startswith("https://"), e["id"])
        # the three events that the alerts point to were read against their sources
        for k in ("iran-war-hormuz-2026", "red-sea-houthi-2023", "black-sea-attacks-2026"):
            self.assertEqual(self.by_id[k]["checked"], "2026-11-23")

    def test_published_events_are_the_sorted_file(self):
        self.assertEqual(load(FREIGHT, "events.json"), sorted(self.events, key=lambda e: e["date"]))


class WorkingTable(unittest.TestCase):
    """The daily PortWatch table is a working file kept between runs outside git (restored from the artifact of the workflow)."""

    def test_the_table_is_ignored_by_git(self):
        with open(os.path.join(ROOT, ".gitignore"), encoding="utf-8") as fh:
            self.assertIn("pipeline/cache/portwatch/", fh.read().split())

    def test_the_published_weekly_series_do_not_need_it(self):
        # build_portwatch reads the table only through read_cache / read_pages; with neither the build says so instead of failing
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(BW.read_cache(tmp), [])
            self.assertEqual(BW.read_pages(tmp), [])

    def test_the_newest_unexpired_artifact_is_chosen(self):
        now = datetime(2026, 11, 25, 19, 30, tzinfo=timezone.utc)

        def art(i, made, name="portwatch-daily", expired=False):
            return {"id": i, "name": name, "expired": expired, "created_at": made}

        listing = {"artifacts": [art(5, "2026-11-18T19:40:00Z"), art(4, "2026-11-11T19:40:00Z"), art(9, "2026-11-24T09:00:00Z", name="other"),
                                 art(8, "2026-11-23T09:00:00Z", expired=True)]}
        self.assertEqual(RP.newest_usable(listing, now)["id"], 5)
        self.assertIsNone(RP.newest_usable({"artifacts": [art(1, "2026-10-01T19:40:00Z")]}, now))  # older than the monthly refresh
        self.assertIsNone(RP.newest_usable({"artifacts": []}, now))
        self.assertIsNone(RP.newest_usable({}, now))
        self.assertIsNone(RP.newest_usable({"artifacts": [{"id": 2, "name": "portwatch-daily", "expired": False, "created_at": "garbage"}]}, now))

    def test_a_good_artifact_is_installed_and_a_corrupt_one_is_not(self):
        import zipfile

        rows = [{k: 1 for k in BW.FIELDS} | {"date": f"2026-01-{d:02d}", "portid": f"chokepoint{p}", "portname": "x"} for d in range(1, 29) for p in range(1, 41)]
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "src")
            BW.write_cache(rows, src)
            good = os.path.join(tmp, "good.zip")
            with zipfile.ZipFile(good, "w") as z:
                for f in os.listdir(src):
                    z.write(os.path.join(src, f), f)
            dest = os.path.join(tmp, "dest")
            work = os.path.join(tmp, "work")
            os.makedirs(work)
            self.assertEqual(RP.install(good, dest, work), len(rows))
            self.assertEqual(len(BW.read_cache(dest)), len(rows))
            # a corrupt archive (a daily file that is not gzip) leaves the folder as it was
            bad = os.path.join(tmp, "bad.zip")
            with zipfile.ZipFile(bad, "w") as z:
                z.writestr("daily_2026.csv.gz", b"not a gzip file")
            work2 = os.path.join(tmp, "work2")
            os.makedirs(work2)
            with self.assertRaises(ValueError):
                RP.install(bad, dest, work2)
            self.assertEqual(len(BW.read_cache(dest)), len(rows))
            # a table that is far too small is refused as well
            tiny = os.path.join(tmp, "tiny.zip")
            BW.write_cache(rows[:10], os.path.join(tmp, "t"))
            with zipfile.ZipFile(tiny, "w") as z:
                z.write(os.path.join(tmp, "t", "daily_2026.csv.gz"), "daily_2026.csv.gz")
            work3 = os.path.join(tmp, "work3")
            os.makedirs(work3)
            with self.assertRaises(ValueError):
                RP.install(tiny, dest, work3)
            self.assertEqual(len(BW.read_cache(dest)), len(rows))

    def test_restore_exits_quietly_off_github(self):
        saved = os.environ.pop("GITHUB_REPOSITORY", None)
        try:
            RP.main()  # no GITHUB_REPOSITORY: nothing to restore, no exception
        finally:
            if saved is not None:
                os.environ["GITHUB_REPOSITORY"] = saved


class FullRefreshFallback(unittest.TestCase):
    def test_a_failed_monthly_download_falls_back_to_the_incremental_update_and_is_recorded(self):
        ports = [f"chokepoint{i}" for i in range(1, 13)]
        chk = [{"id": f"cp{i}", "portwatch": p} for i, p in enumerate(ports, 1)]
        start = date(2025, 1, 1)

        def row(d, pid, n):
            r = {k: 1 for k in BW.FIELDS}
            r.update({"date": d, "portid": pid, "portname": "x", "n_total": n})
            return r

        stored = [row((start + timedelta(days=i)).isoformat(), p, 10) for i in range(500) for p in ports]
        asked = []

        def fake_fetch(where):
            asked.append(where)
            if where == "1=1":
                raise FP.fetch.FetchError("HTTP 503")
            new_day = (start + timedelta(days=500)).isoformat()
            return [row(new_day, p, 12) for p in ports]

        statuses = {"portwatch": {"records": len(stored), "data_to": (start + timedelta(days=499)).isoformat(),
                                  "state": {"full_refresh": (date.today() - timedelta(days=40)).isoformat()}}}

        class Status:
            @staticmethod
            def get(source):
                return dict(statuses.get(source, {}))

            @staticmethod
            def record_success(source, records=None, data_to=None, note="updated", state=None):
                statuses[source] = {"records": records, "data_to": data_to, "state": dict(state or {}), "note": note}

            @staticmethod
            def record_failure(source, error, previous=None):
                statuses[source] = {**statuses.get(source, {}), "failed": str(error)}

        with tempfile.TemporaryDirectory() as tmp:
            saved = (FP.fetch_rows, FP.status, FP.OUT, FP.RAW, FP.CHK, BW.read_cache.__defaults__, BW.write_cache.__defaults__, BW.update_headlines)
            try:
                json.dump(chk, open(os.path.join(tmp, "chk.json"), "w"))
                cache = os.path.join(tmp, "cache")
                BW.write_cache(stored, cache)
                FP.fetch_rows, FP.status, FP.CHK = fake_fetch, Status, os.path.join(tmp, "chk.json")
                FP.OUT, FP.RAW = os.path.join(tmp, "out"), os.path.join(tmp, "no-raw")
                BW.read_cache.__defaults__, BW.write_cache.__defaults__ = (cache,), (cache,)
                BW.update_headlines = lambda *a, **k: 0
                FP.main()
                self.assertEqual(asked[0], "1=1")  # the monthly full download was tried first
                self.assertTrue(asked[1].startswith("date > '"), asked)  # then the incremental one, in the same run
                st = statuses["portwatch"]
                self.assertNotIn("failed", st)
                self.assertEqual(st["state"]["mode"], "incremental")
                self.assertEqual(st["state"]["full_refresh"], (date.today() - timedelta(days=40)).isoformat())  # still due: tried again next week
                self.assertEqual(st["state"]["full_refresh_failed"]["count"], 1)
                self.assertIn("503", st["state"]["full_refresh_failed"]["error"])
                self.assertIn("failed", st["note"])
                self.assertEqual(st["data_to"], (start + timedelta(days=500)).isoformat())
                self.assertEqual(len(BW.read_cache(cache)), 501 * 12)
            finally:
                (FP.fetch_rows, FP.status, FP.OUT, FP.RAW, FP.CHK, BW.read_cache.__defaults__, BW.write_cache.__defaults__, BW.update_headlines) = saved

    def test_a_truncated_working_table_is_replaced_by_the_whole_table(self):
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, "cache"))
            with open(os.path.join(tmp, "cache", "daily_2026.csv.gz"), "wb") as fh:
                fh.write(b"\x1f\x8b\x08\x00truncated")
            with self.assertRaises(Exception):
                BW.read_cache(os.path.join(tmp, "cache"))  # the reader fails ...
            # ... and fetch_portwatch.main() catches it and plans a full download (the plan of an empty cache)
            self.assertEqual(FP.plan(False, "2026-11-22", None, date(2026, 11, 25)), ("full", "1=1"))


if __name__ == "__main__":
    unittest.main()
