"""Tests of the customs districts where the United States' imports land: the builder (pipeline/freight/build_port_arrivals.py), the file it writes
(data/freight/port-split/usa-discharge.json), the table of the ports of arrival (gateways/us_arrivals.py) and the lanes that end there.

1  the entry of a seller, on made-up sums: the districts largest first, the customs port that received the most in each district that the lane needs, its share
2  the builder on a made-up tree: the sellers of the main lanes and the smaller ones above the two floors, a seller with no arrival by ship, less than half of a lane recorded, and
   every stop
3  the tracked file against the tracked cache, recomputed here
4  the table of the ports: a known port of the United States for each customs port that a lane needs
5  the ports that the lane builder takes from the file, and the lanes of the files
6  the crude oil that crosses Panama by pipeline, between two ships
7  the tonnage by passage of a pair whose districts lie on two coasts, and the ships that cannot reach a port

A yearly rebuild of the lanes can add or remove a lane before a person runs the builder again: what compares the file with the lanes holds only while both are of one year.
Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_port_arrivals.py"
"""
import contextlib
import csv
import glob
import io
import json
import os
import re
import sys
import tempfile
import unittest
from collections import defaultdict
from unittest import mock

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
for sub in ("trade", "freight"):
    sys.path.insert(0, os.path.join(ROOT, "pipeline", sub))

import build_lanes  # noqa: E402
import build_port_arrivals as B  # noqa: E402
import census_countries  # noqa: E402
import ports as P  # noqa: E402
import us_port_imports as U  # noqa: E402
import vessel_rules as VR  # noqa: E402
from gateways import us_arrivals as UA  # noqa: E402

TRACKED = B.OUT
TABLE = [{"code": "0001", "name": "Aland", "iso3": "AAA", "note": ""}, {"code": "0002", "name": "Borduria", "iso3": "BBB", "note": ""},
         {"code": "0003", "name": "Borduria, islands", "iso3": "BBB", "note": ""}, {"code": "0004", "name": "Carpania", "iso3": "CCC", "note": ""}]


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def customs_port(key):
    """The customs port of a key of ARRIVAL_PORTS: the key itself, or its first part when the point is that of one cargo."""
    return key if isinstance(key, str) else key[0]


class Entries(unittest.TestCase):
    NAMES = {"01": "Portland, ME", "27": "Los Angeles, CA", "53": "Houston-Galveston, TX", **{f"0{n}": f"District {n}, TX" for n in range(2, 8)}, "08": "Honolulu, HI", "09": "Anchorage, AK"}

    def entry(self, by_port):
        return B.seller_entry(by_port, self.NAMES)

    def test_the_customs_port_of_a_district_is_the_one_that_received_the_most(self):
        rows, _, need = self.entry({"0101": 40_000, "0104": 30_000, "5301": 20_000, "5310": 10_000})
        self.assertEqual(rows, [["01", 7.0], ["53", 3.0]])
        self.assertEqual(need, {"01": ["0101", 0.5714]}, "one district has half: the other needs no port")

    def test_two_districts_when_none_has_half_the_largest_first(self):
        rows, _, need = self.entry({"0101": 30_000, "5301": 31_000, "2704": 15_000, "2709": 25_000})
        self.assertEqual([k for k, _ in rows], ["27", "53", "01"])
        self.assertEqual(list(need), ["27", "53"])
        self.assertEqual(need["27"], ["2709", 0.625])

    def test_two_customs_ports_with_the_same_weight_take_the_lower_code(self):
        for by in ({"0104": 10_000, "0101": 10_000}, {"0101": 10_000, "0104": 10_000}):
            self.assertEqual(self.entry(by)[2], {"01": ["0101", 0.5]})

    def test_at_most_six_districts_and_the_rest(self):
        rows, west, _ = self.entry({f"{n:02d}01": 10_000 * (20 - n) for n in range(1, 10)})
        self.assertEqual(len(rows), 7)
        self.assertEqual((rows[-1][0], rows[-1][1]), ("*", 13.0 + 12.0 + 11.0))
        self.assertEqual(west, 12.0 + 11.0, "Honolulu and Anchorage are in the rest, and on the Pacific side")

    def test_the_pacific_side_of_a_seller(self):
        self.assertEqual(self.entry({"0101": 30_000, "2704": 15_000, "2709": 25_000})[1], 4.0)
        self.assertEqual(self.entry({"0101": 30_000})[1], 0.0)


class Build(unittest.TestCase):
    """The builder on a tree of the test's own: one group, three sellers with a main lane, one whose lane is of the history only, and whatever a test adds."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dirs = {k: os.path.join(tmp.name, k) for k in ("lanes", "pairs", "cache")}
        for d in self.dirs.values():
            os.makedirs(d)
        self.lanes = [self.lane("AAA", 0.1), self.lane("BBB", 0.05), self.lane("CCC", 0.02), self.lane("DDD", 0.4, set_="history"), {**self.lane("AAA", 1.0), "d": "BBB"}]
        self.pairs = [["AAA", "USA", 100, 0], ["BBB", "USA", 50, 1], ["CCC", "USA", 20, 0], ["DDD", "USA", 900, 3]]
        self.rows = [("coal", "0001", "0101", 800_000), ("coal", "0002", "5301", 30_000), ("coal", "0003", "5301", 20_000), ("coal", "0003", "2002", 40_000)]
        self.year = 2024

    @staticmethod
    def lane(o, mt, set_="main"):
        return {"id": f"coal:{o}-USA", "o": o, "d": "USA", "set": set_, "flow": {"v": mt, "u": "Mt"}}

    def build(self):
        with open(os.path.join(self.dirs["lanes"], "coal.json"), "w", encoding="utf-8") as f:
            json.dump({"group": "coal", "y": 2024, "lanes": self.lanes}, f)
        with open(os.path.join(self.dirs["pairs"], "coal.json"), "w", encoding="utf-8") as f:
            json.dump({"y": 2024, "cols": ["o", "d", "kt", "m"], "rows": self.pairs}, f)
        c = self.dirs["cache"]
        with open(os.path.join(c, "us_port_imports.csv.gz"), "wb") as f:
            f.write(U.cache_bytes(self.rows))
        for name, codes in (("us_district_names.csv", {r[2][:2] for r in self.rows}), ("us_port_names.csv", {r[2] for r in self.rows})):
            with open(os.path.join(c, name), "w", encoding="utf-8", newline="") as f:
                w = csv.writer(f)
                w.writerow(["code", "name"])
                w.writerows([k, f"Place {k}"] for k in sorted(codes))
        with open(os.path.join(c, "us_port_imports_meta.json"), "w", encoding="utf-8") as f:
            json.dump({"year": self.year, "read": "2026-12-30", "groups": {"coal": {}}}, f)
        with mock.patch.dict(B.RATIO_KNOWN, clear=True):
            return B.build(self.dirs["lanes"], self.dirs["pairs"], c, TABLE)

    def smaller(self, kt, recorded, mode=0):
        """The entry and the report when a fourth country, with no main lane, sells `kt` kt, of which the Bureau recorded `recorded` tonnes at Portland, Maine."""
        self.pairs.append(["EEE", "USA", kt, mode])
        self.rows.append(("coal", "0005", "0101", round(recorded * 10)))
        with mock.patch.dict(globals(), TABLE=[*TABLE, {"code": "0005", "name": "Eland", "iso3": "EEE", "note": ""}]):
            doc, report = self.build()
        return doc["groups"]["coal"]["from"].get("EEE"), report

    def test_a_smaller_seller_is_in_the_file_when_enough_of_its_trade_was_recorded(self):
        """The two floors, each at its edge: a hundred tonnes, and a tenth of the tonnage by sea of the pairs file."""
        for kt, recorded, rows in ((1.0, 100, [["01", 0.1]]), (1.0, 99.9, None), (0.2, 100, [["01", 0.1]]), (5.0, 500, [["01", 0.5]]), (5.0, 499, None), (5.0, 0.4, None)):
            with self.subTest(kt=kt, recorded=recorded):
                self.setUp()
                got, report = self.smaller(kt, recorded)
                self.assertEqual(got, rows)
                self.assertEqual((report["lanes"], report["one"], report["two"]), (3, 2, 0), "the main lanes are counted by themselves")
                self.assertEqual((report["more"]["one"], report["more"]["two"], round(report["more"]["kt"], 1)), (1, 0, kt) if rows else (0, 0, 0))
                self.assertEqual((report["under"], report["part"]), (0, []) if rows else (1, []) if recorded < 100 else (0, ["coal:EEE-USA (10.0% of 5.0 kt)"]))

    def test_a_lane_of_the_history_is_a_seller_like_any_other_in_the_year_of_the_file(self):
        """Its page and its line keep the usual port (Lanes below); what it still shipped in the year is a pair."""
        self.pairs[3] = ["DDD", "USA", 9, 0]
        self.rows.append(("coal", "0006", "5301", 80_000))
        with mock.patch.dict(globals(), TABLE=[*TABLE, {"code": "0006", "name": "Dland", "iso3": "DDD", "note": ""}]):
            doc, report = self.build()
        self.assertEqual(doc["groups"]["coal"]["from"]["DDD"], [["53", 8.0]])
        self.assertEqual((report["lanes"], report["more"]["one"]), (3, 1))

    def test_a_seller_that_comes_overland_is_not_in_the_file(self):
        self.assertEqual(self.smaller(1.0, 1000, mode=3)[0], None)

    def test_a_group_with_no_main_lane_into_the_united_states_has_its_sellers_too(self):
        self.lanes = [{**self.lane("AAA", 1.0), "d": "BBB"}]
        doc, report = self.build()
        # no lane, so no empty entry: the seller that the Bureau recorded nothing of is under the floor
        self.assertEqual(doc["groups"]["coal"]["from"], {"AAA": [["01", 80.0]], "BBB": [["53", 5.0], ["20", 4.0]]})
        self.assertEqual((report["lanes"], report["none"], report["low"], report["more"]["one"], report["under"]), (0, [], [], 2, 1))
        # and the group is left out when none of its sellers passes
        self.rows = [("coal", "0001", "0101", 800)]
        self.pairs = [["AAA", "USA", 0.1, 0]]
        self.assertEqual(self.build()[0]["groups"], {})

    def test_the_file_has_the_sellers_of_the_main_lanes_with_the_codes_of_a_country_added(self):
        doc, report = self.build()
        e = doc["groups"]["coal"]
        self.assertEqual(e["from"], {"AAA": [["01", 80.0]], "BBB": [["53", 5.0], ["20", 4.0]], "CCC": []})
        self.assertEqual(e["port"], {"AAA": {"01": ["0101", 1.0]}, "BBB": {"53": ["5301", 1.0]}})
        self.assertEqual(e["pacific"], {"AAA": 0.0, "BBB": 0.0}, "a seller with no arrival by ship has none")
        # the districts of all the sellers together, those of no lane too: the page of the United States prints them
        self.assertEqual(e["all"], [["01", 80.0], ["53", 5.0], ["20", 4.0]])
        self.assertEqual((e["y"], e["read"], e["inputs"], e["s"]), (2024, "2026-12", ["census-port-imports"], "atlas"))
        self.assertEqual((doc["places"], doc["ports"]), ({k: f"Place {k}" for k in ("01", "53", "20")}, {k: f"Place {k}" for k in ("0101", "5301")}))
        self.assertEqual((report["lanes"], report["one"], report["two"]), (3, 2, 0))
        self.assertEqual(report["none"], ["coal:CCC-USA (20 kt)"])
        self.assertEqual(report["low"], ["coal:BBB-USA (18% of 50 kt)"])

    def test_a_group_whose_weight_is_far_from_the_pairs_by_sea_stops_the_builder(self):
        """The pair that goes overland (mode 3) is out of the comparison: with it the ratio would be 0.08."""
        self.build()
        self.rows = [("coal", "0001", "0101", 100_000)]
        with self.assertRaisesRegex(SystemExit, r"coal: the Bureau's weight is 0\.06 times"):
            self.build()

    def test_a_customs_port_that_the_table_does_not_place_stops_the_builder_and_is_named(self):
        self.rows.append(("coal", "0001", "9998", 900_000))
        with self.assertRaisesRegex(SystemExit, r"(?s)does not place:.*9998 Place 9998: coal:AAA-USA"):
            self.build()

    def test_the_report_names_the_sellers_added_or_taken_out_and_says_when_the_lanes_have_to_be_built_again(self):
        old = {"groups": {"coal": {"from": {"AAA": [], "BBB": []}}, "corn": {"from": {"AAA": []}}}}
        new = {"groups": {"coal": {"from": {"AAA": [], "CCC": []}}}}
        self.assertEqual(B.change_line(old, new), "build_port_arrivals: sellers added: coal:CCC-USA; taken out: coal:BBB-USA, corn:AAA-USA; "
                                                  "the file has changed, build the lanes again (pipeline/freight/build_lanes.py)")
        self.assertIn("the lanes stand", B.change_line(old, json.loads(json.dumps(old))))
        moved = {"groups": {**old["groups"], "corn": {"from": {"AAA": [["01", 1.0]]}}}}
        self.assertIn("added: none; taken out: none; the file has changed", B.change_line(old, moved), "a new year of the cache moves the shares")
        self.assertIn("added: coal:AAA-USA, coal:CCC-USA; taken out: none", B.change_line(None, new), "the first file")
        many = {"groups": {"coal": {"from": {f"A{n:02d}": [] for n in range(B.NAMED + 3)}}}}
        line = B.change_line(None, many)
        self.assertIn(f"coal:A{B.NAMED - 1:02d}-USA and 3 more; taken out: none", line, "hundreds of names are counted")
        self.assertNotIn(f"coal:A{B.NAMED:02d}-USA", line)

    def test_a_cache_after_the_lanes_stops_the_builder(self):
        self.year = 2025
        with self.assertRaisesRegex(SystemExit, "the cache is of 2025, after the 2024"):
            self.build()
        self.year = 2023
        self.assertEqual(self.build()[0]["groups"]["coal"]["y"], 2023)

    def test_a_cache_without_the_group_of_a_lane_stops_the_builder(self):
        self.build()
        with open(os.path.join(self.dirs["lanes"], "corn.json"), "w", encoding="utf-8") as f:
            json.dump({"group": "corn", "y": 2024, "lanes": [self.lane("AAA", 1)]}, f)
        with self.assertRaisesRegex(SystemExit, "the cache has no corn"):
            self.build()


class Tracked(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = load(TRACKED)
        cls.meta = load(U.META_FILE)
        cls.sums = defaultdict(lambda: defaultdict(int))
        for g, c, p, t10 in U.read_cache_rows():
            cls.sums[(g, c)][p] += t10
        cls.table = census_countries.read()
        cls.names = B.read_names(U.UD.NAMES_FILE)
        cls.lanes = {}
        for path in sorted(glob.glob(os.path.join(B.LANES, "*.json"))):
            d = load(path)
            cls.lanes[d["group"]] = d

    def by_port(self, group, iso):
        out = defaultdict(int)
        for c in census_countries.codes_of(iso, self.table):
            for p, t10 in self.sums.get((group, c), {}).items():
                out[p] += t10
        return out

    def test_the_rows_and_the_ports_are_the_sums_of_the_cache(self):
        """Recomputed here from the rows of the cache, for every seller of the file."""
        self.assertEqual((self.doc["d"], self.doc["side"], self.doc["note"]), ("USA", "discharge", B.NOTE))
        seen = empty = 0
        for g, e in self.doc["groups"].items():
            self.assertEqual({k: e[k] for k in B.ENTRY}, B.ENTRY)
            self.assertEqual((e["y"], e["read"]), (self.meta["year"], self.meta["read"][:7]))
            self.assertEqual(set(e["port"]), {c for c, rows in e["from"].items() if rows})
            self.assertEqual(set(e["pacific"]), set(e["port"]))
            for iso, rows in e["from"].items():
                by = self.by_port(g, iso)
                dist = defaultdict(int)
                for p, t10 in by.items():
                    dist[p[:2]] += t10
                with self.subTest(g=g, iso=iso):
                    if not rows:
                        self.assertLess(sum(by.values()), 5)
                        empty += 1
                        continue
                    # the file has whole tonnes: of two districts with the same (the ferro-manganese of France: 1,600.1 t in one, 1,600.2 t in the other) the lower code comes first
                    total, top = sum(dist.values()), sorted(dist.items(), key=lambda x: (-((x[1] + 5) // 10), x[0]))
                    self.assertAlmostEqual(sum(v for _, v in rows), total / 10000, delta=0.02)
                    west = sum(t10 for k, t10 in dist.items() if self.names[k][-4:] in (", AK", ", CA", ", HI", ", OR", ", WA"))
                    self.assertAlmostEqual(e["pacific"][iso], west / 10000, delta=0.002)
                    self.assertEqual([k for k, _ in rows[:2]], [k for k, _ in top[:min(2, len(rows))]])
                    need = top[:1] if top[0][1] >= total / 2 else top[:2]
                    self.assertEqual(set(e["port"][iso]), {k for k, _ in need})
                    for k, v in need:
                        port, share = e["port"][iso][k]
                        self.assertEqual(by[port], max(t for p, t in by.items() if p[:2] == k))
                        self.assertAlmostEqual(share, by[port] / v, places=4)
                seen += 1
        self.assertGreater(seen, 100)
        self.assertLess(empty, seen / 10)

    def test_a_seller_is_in_the_file_if_and_only_if_it_has_a_main_lane_or_passes_the_floors(self):
        """Every seller of every group of the cache, recomputed from the cache and the pairs: point 1 of the review of December 2026 (99% of the crude oil of the Emirates landed at
        Richmond, and the atlas said Houston, because the file held the sellers of the main lanes only)."""
        if any(self.lanes[g]["y"] != e["y"] for g, e in self.doc["groups"].items()):
            return
        main = B.main_lanes()
        inside = outside = small = 0
        for g in self.meta["groups"]:
            sea = B.by_sea(g)
            have = self.doc["groups"].get(g, {"from": {}})["from"]
            lanes = main.get(g, {"from": {}})["from"]
            self.assertLessEqual(set(have), set(sea) | set(lanes), g)
            for iso in {*sea, *lanes}:
                tonnes = sum(self.by_port(g, iso).values()) / 10
                with self.subTest(g=g, iso=iso):
                    if iso in lanes:
                        self.assertIn(iso, have)
                        continue
                    passes = tonnes >= 100 and tonnes >= 0.1 * 1000 * sea[iso]
                    self.assertEqual(iso in have, passes)
                    self.assertTrue(iso not in have or have[iso], "only a main lane has an entry with no row")
                    inside, outside, small = inside + passes, outside + (not passes and tonnes > 0), small + (passes and tonnes < 0.5 * 1000 * sea[iso])
        self.assertGreater(inside, 300)
        self.assertGreater(outside, 20, "a trade under the floors, of which the Bureau recorded something")
        self.assertGreater(small, 5, "a trade above the floors with less than half of its tonnage recorded")
        self.assertEqual((B.FLOOR_T, B.FLOOR_PART), (100, 0.1))

    def test_the_ports_that_the_review_named(self):
        """The crude oil of the Emirates at Richmond, of Libya at Newark, of Kazakhstan at Wilmington (Delaware), with the shares that the review gives."""
        crude = self.doc["groups"]["crude-oil"]
        for iso, code, of_the_trade in (("ARE", "USRIC", 0.99), ("LBY", "USEWR", 0.96), ("KAZ", "USILG", 0.81)):
            rows = crude["from"][iso]
            customs, share = crude["port"][iso][rows[0][0]]
            self.assertEqual(P.arrival_port(customs, "crude-oil")[0], code, iso)
            self.assertAlmostEqual(share * rows[0][1] / sum(v for _, v in rows), of_the_trade, delta=0.006, msg=iso)

    def test_the_rows_of_all_the_sellers_are_the_sums_of_the_cache(self):
        for g, e in self.doc["groups"].items():
            dist = defaultdict(int)
            for (group, _), by in self.sums.items():
                if group == g:
                    for p, t10 in by.items():
                        dist[p[:2]] += t10
            top = sorted(dist.items(), key=lambda x: -x[1])
            rows = [r for r in e["all"] if r[0] != "*"]
            with self.subTest(g=g):
                self.assertEqual(rows[0][0], top[0][0])
                self.assertEqual({k for k, _ in rows}, {k for k, _ in top[:len(rows)]})
                self.assertAlmostEqual(sum(v for _, v in e["all"]), sum(dist.values()) / 10000, delta=0.02)
                for k, v in rows:
                    self.assertAlmostEqual(v, dist[k] / 10000, delta=0.0011)

    def test_every_name_is_used_and_every_place_has_one(self):
        used = {k for e in self.doc["groups"].values() for rows in (e["all"], *e["from"].values()) for k, _ in rows if k != "*"}
        self.assertEqual(set(self.doc["places"]), used)
        self.assertEqual(set(self.doc["ports"]), {p for e in self.doc["groups"].values() for d in e["port"].values() for p, _ in d.values()})

    def test_the_file_is_what_the_builder_writes_now_while_the_lanes_are_of_its_year(self):
        if any(self.lanes[g]["y"] != e["y"] for g, e in self.doc["groups"].items()):
            return  # the customs file of the lanes has a newer year: a person reads the Bureau's file of that year and runs the builder
        doc, report = B.build()
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "o.json")
            B.write(doc, out)
            with open(out, "rb") as a, open(TRACKED, "rb") as b:
                self.assertEqual(a.read(), b.read())
        text = "\n".join(B.report_lines(doc, report))
        self.assertIn(f"{report['lanes']} main lanes into the United States, {report['one'] + report['two']} with their districts", text)

    def test_the_command_writes_the_file_and_prints_its_report(self):
        doc = {"places": {"01": "x"}, "ports": {"0101": "x"}, "groups": {"coal": {}}}
        report = {"ratio": {"coal": 0.4, "corn": 1.0}, "none": [], "low": [], "lanes": 1, "one": 1, "two": 0, "year": 2024, "more": {"one": 3, "two": 2, "kt": 1234.5}, "part": [], "under": 4}
        with tempfile.TemporaryDirectory() as d, mock.patch.object(B, "build", lambda: (doc, report)), mock.patch.object(B, "OUT", os.path.join(d, "a", "o.json")):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(B.main(), 0)
            self.assertEqual(load(B.OUT), doc)
        for words in ("1 with one district, 0 with two", "5 smaller trades by sea with their districts (3 with one district, 2 with two), 1,234 kt; 4 others under 100 t recorded",
                      "less than 10% of the tonnage recorded, the smaller trade keeps the usual port: none", "keeps the ordinary port: none", "outside 0.5 to 2.0: coal 0.40",
                      "build the lanes again"):
            self.assertIn(words, out.getvalue())

    def test_the_groups_with_a_known_gap_still_have_it(self):
        """A reason that no longer explains anything is a line to take out of RATIO_KNOWN."""
        for g in B.RATIO_KNOWN:
            got = {iso: sum(self.by_port(g, iso).values()) / 10000 for iso in B.by_sea(g)}
            self.assertFalse(B.RATIO_MIN <= sum(got.values()) / sum(B.by_sea(g).values()) <= B.RATIO_MAX, g)

    def test_the_page_and_the_report_call_low_the_same_part_of_a_lane(self):
        with open(os.path.join(ROOT, "web", "src", "lib", "portSplit.ts"), encoding="utf-8") as f:
            self.assertEqual(float(re.search(r"export const LOW_COVERAGE = ([\d.]+);", f.read()).group(1)), B.LOW)


class Table(unittest.TestCase):
    def test_every_customs_port_that_a_lane_needs_is_placed_and_none_is_left_over(self):
        needed = {(p, g) for g, e in load(TRACKED)["groups"].items() for d in e["port"].values() for p, _ in d.values()}
        used = {(p, g) if (p, g) in UA.ARRIVAL_PORTS else p for p, g in needed}
        self.assertEqual(used, set(UA.ARRIVAL_PORTS), "a customs port that no trade needs, for that cargo, is a line to take out")

    def test_every_port_is_a_known_port_of_the_united_states_in_a_freight_zone(self):
        for customs, (code, zone) in UA.ARRIVAL_PORTS.items():
            with self.subTest(customs=customs, code=code):
                self.assertTrue(P._known(code))
                self.assertIn(P.port(code)["c"], ("US", "USA"))  # searoute's table has two letters, the points placed by hand three
                self.assertTrue(zone is None or zone in P.ZONES, zone)
                self.assertRegex(customs_port(customs), r"^\d{4}$")

    def test_a_point_that_serves_one_cargo_is_written_with_it(self):
        """The customs port of Chester: its crude oil at Marcus Hook, its steel and its other cargoes at the terminal of Eddystone. The platforms of the Louisiana Offshore Oil Port and
        Limetree Bay take oil alone: no other cargo of their customs port has a point, and the builder stops on one."""
        self.assertEqual({k: v[0] for k, v in UA.ARRIVAL_PORTS.items() if isinstance(k, tuple)},
                         {("1102", "crude-oil"): "USMAH", ("2001", "crude-oil"): "USLPT", ("5104", "refined-products"): "VILIB"})
        self.assertEqual([P.arrival_port("1102", g)[0] for g in ("crude-oil", "steel", "aluminium")], ["USMAH", "USESX", "USESX"])
        self.assertEqual([P.arrival_port(c, "steel") for c in ("2001", "5104", "9999")], [(None, None)] * 3)
        self.assertLess(P._km(*P.port("USESX")["at"], -75.3415, 39.8501), 0.3, "the dock record of the terminal")
        crude, steel = P.assign("NGA", "USA", "crude-oil"), P.assign("BEL", "USA", "steel")
        self.assertEqual((crude.main.discharge, steel.main.discharge), ("USMAH", "USESX"))
        for group, code in (("crude-oil", "USMAH"), ("steel", "USESX")):
            self.assertIn((group, code), P.arrival_rows())
        self.assertFalse({g for g, code in P.arrival_rows() if code == "USMAH"} - {"crude-oil"}, "no other cargo has the statistic as its source at Marcus Hook")
        with open(os.path.join(ROOT, "web", "scripts", "validate-freight.mjs"), encoding="utf-8") as f:  # the validator lets these cargoes, and no other, have a second port at a customs port
            said = re.search(r"export const ONE_CARGO_POINTS = \{([^}]*)\};", f.read()).group(1)
        self.assertEqual(dict(re.findall(r"(\d{4}): '([a-z-]+)'", said)), dict(k for k in UA.ARRIVAL_PORTS if isinstance(k, tuple)))

    def test_the_points_placed_by_hand_are_the_ones_the_table_uses(self):
        codes = {code for code, _ in UA.ARRIVAL_PORTS.values()}
        self.assertLessEqual(set(UA.MANUAL_EXTRA) | set(UA.RENAME), codes)
        for code, (name, iso, lon, lat) in UA.MANUAL_EXTRA.items():
            p = P.port(code)
            self.assertEqual((p["name"], p["c"], [round(x, 3) for x in p["at"]]), (name, iso, [lon, lat]), code)

    def test_the_points_of_the_dock_records_are_not_those_of_the_route_package(self):
        """Crockett is on no list of searoute, and its Panama City is on the open coast: the wharves of the dock records of the US Army Corps of Engineers."""
        for code, at in (("USCKT", (-122.2203, 38.0572)), ("USPCP", (-85.7328, 30.1775))):
            self.assertLess(P._km(*P.port(code)["at"], *at), 0.2, code)
        self.assertGreater(P._km(*P._sr["USPCP"][1], *P.port("USPCP")["at"]), 5)

    def test_two_customs_ports_do_not_share_a_point(self):
        codes = [code for code, _ in UA.ARRIVAL_PORTS.values()]
        self.assertEqual(len(codes), len(set(codes)))


class TheTerms(unittest.TestCase):
    """The registry, the notice and the page of the file: what is taken from the Bureau, under which statement, and that no row of it is kept."""

    def test_the_registry_entry(self):
        e = next(x for x in load(os.path.join(ROOT, "data", "sources.json")) if x["id"] == "census-port-imports")
        self.assertEqual(e["url"], UA.PAGE)
        self.assertEqual({i for g in load(TRACKED)["groups"].values() for i in g["inputs"]}, {e["id"]})
        for words in ("Public-Use Statement", "The site publishes no row of the file and offers none for download", "Not endorsed or certified by the Census Bureau"):
            self.assertIn(words, e["licence"])
        self.assertIn("never by a scheduled job", e["access"])

    def test_the_notice(self):
        with open(os.path.join(ROOT, "NOTICE.md"), encoding="utf-8") as f:
            text = f.read()
        i = text.index("- **US Census Bureau, port file of the imports**")
        bullet = " ".join(text[i:text.index("\n- **", i + 4)].split())
        for words in (UA.PAGE, "read 30 December 2026", "pipeline/cache/us_port_imports.csv.gz", "Public-Use Statement", "No row of the file is published, none is offered for download",
                      "no value in dollars and no container weight is kept", "Not endorsed or certified by the Census Bureau"):
            self.assertIn(words, bullet)


class Lanes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.groups = load(TRACKED)["groups"]

    def test_the_ports_are_those_of_the_first_district_or_of_the_two_first(self):
        """Recomputed here from the file, for every seller it has."""
        for g, e in self.groups.items():
            for iso, rows in e["from"].items():
                total = sum(v for _, v in rows)
                named = [(k, v / total) for k, v in rows if k != "*"]
                want = {}
                for k, w in named[:1] if named and named[0][1] >= 0.5 else named[:2]:
                    code = P.arrival_port(e["port"][iso][k][0], g)[0]
                    want[code] = want.get(code, 0) + w
                with self.subTest(g=g, iso=iso):
                    got = P.measured_arrivals(iso, "USA", g)
                    self.assertEqual({c: round(w, 9) for c, w in got or []}, {c: round(w, 9) for c, w in want.items()})
                    a = P.assign(iso, "USA", g)
                    if not rows:
                        self.assertNotEqual(a.basis, "measured")
                        self.assertTrue(all(o.w is None for o in a.options))
                        continue
                    self.assertEqual({o.discharge for o in a.options}, set(want))
                    self.assertEqual({o.discharge: round(o.w, 9) for o in a.options if o.w is not None}, {c: round(w, 9) for c, w in want.items()})
                    self.assertEqual(a.options[0].discharge, next(iter(want)))
                    for code in want:
                        self.assertEqual(P.basis_of("USA", g, "discharge", code, iso), P.BASIS_PAGE)
                        self.assertEqual(P.row_of("USA", g, "discharge", code, iso).url, UA.PAGE)

    def test_the_statistic_is_the_source_of_a_port_for_the_sellers_it_lands_there_only(self):
        """A port where the file lands the cargo of one seller keeps its own page, or none, for the others: the Bureau recorded nothing of theirs there."""
        seen = 0
        for g, e in self.groups.items():
            landed = {code for iso, rows in e["from"].items() if rows for code, _ in P.measured_arrivals(iso, "USA", g)}
            for iso, rows in e["from"].items():
                mine = {code for code, _ in P.measured_arrivals(iso, "USA", g) or ()}
                for code in landed - mine:
                    for partner in (iso, None, "ZZZ"):
                        row = P.row_of("USA", g, "discharge", code, partner)
                        self.assertNotEqual(row and row.url, UA.PAGE, (g, iso, code, partner))
                    seen += 1
        self.assertGreater(seen, 100)

    def test_the_file_decides_nothing_for_another_pair(self):
        self.assertIsNone(P.measured_arrivals("SAU", "CHN", "crude-oil"))
        self.assertIsNone(P.measured_arrivals("ZZZ", "USA", "crude-oil"))
        self.assertIsNone(P.measured_loads("SAU", "USA", "crude-oil"))
        with mock.patch.dict(P.ARRIVAL_PORTS):
            for customs, _ in self.groups["crude-oil"]["port"]["SAU"].values():
                self.assertIsNotNone(P.ARRIVAL_PORTS.pop((customs, "crude-oil"), None) or P.ARRIVAL_PORTS.pop(customs, None))
            self.assertIsNone(P.measured_arrivals("SAU", "USA", "crude-oil"), "a customs port with no point leaves the choice to the ordinary rules")

    def test_the_lanes_of_the_files_end_where_the_file_says(self):
        seen = past = 0
        for path in sorted(glob.glob(os.path.join(B.LANES, "*.json"))):
            doc = load(path)
            e = self.groups.get(doc["group"], {"from": {}})
            for lane in doc["lanes"]:
                if lane["d"] != "USA":
                    continue
                with self.subTest(id=lane["id"]):
                    if not e["from"].get(lane["o"]) or lane["set"] != "main":
                        # nothing recorded, or a lane kept for its history: the file is of one year, in which that trade had all but stopped, and says nothing of the years when it
                        # was large (the refined products of Venezuela, the aluminium of Russia): the usual port of the cargo
                        usual = P.assign(lane["o"], "USA", doc["group"], arrivals=False)
                        self.assertNotIn("wSrc", lane)
                        self.assertNotEqual(lane["portBasis"], "measured")
                        self.assertEqual([c.lstrip(P.UNKNOWN_MARK) for c in lane["discharge"]], [usual.main.discharge])
                        past += lane["set"] == "history" and bool(e["from"].get(lane["o"]))
                        continue
                    want = P.measured_arrivals(lane["o"], "USA", doc["group"])
                    got = {lane["discharge"][0]: lane["w"], **{o["discharge"]: o["w"] for o in lane.get("opts") or [] if o["w"] is not None}}
                    self.assertEqual(got, {c: round(w, 4) for c, w in want})
                    self.assertEqual(lane["discharge"][0], want[0][0])
                    self.assertEqual((lane["portBasis"], lane["wSrc"]), ("measured", {"s": "census-port-imports", "y": e["y"], "read": e["read"]}))
                    seen += 1
        self.assertGreater(seen, 100)
        self.assertGreater(past, 5, "a lane of the history whose seller has rows in the file")

    def test_every_pair_of_the_files_ends_where_the_file_says(self):
        """The pairs tables count every trade of the year, those of no lane too: the port of the United States is that of the districts wherever the file has rows for the seller, and bit
        6 of `f` says so (point 1 of the review of December 2026)."""
        seen = usual = 0
        for path in sorted(glob.glob(os.path.join(B.PAIRS, "*.json"))):
            doc = load(path)
            col = {k: i for i, k in enumerate(doc["cols"])}
            e = self.groups.get(doc["group"], {"from": {}})
            for r in doc["rows"]:
                if r[col["d"]] != "USA" or r[col["dis"]] < 0:
                    continue
                o, port = r[col["o"]], doc["ports"][r[col["dis"]]][0]
                with self.subTest(g=doc["group"], o=o):
                    want = P.measured_arrivals(o, "USA", doc["group"])
                    self.assertEqual(bool(r[col["f"]] & build_lanes.F_CUSTOMS), bool(want))
                    if want:
                        self.assertEqual(port, want[0][0])
                        self.assertEqual(doc["customs"]["discharge"], {"s": "census-port-imports", "y": e["y"], "read": e["read"]})
                        seen += 1
                    else:
                        usual += 1
        self.assertGreater(seen, 500)
        self.assertGreater(usual, 50)

    def test_the_ports_that_the_audit_asked_about(self):
        """The lanes that ended at one default port per cargo: crude oil of Saudi Arabia, LNG of Nigeria, coal of Colombia, cocoa of the Ivory Coast."""
        for g, o, code in (("crude-oil", "SAU", "USPOA"), ("lng", "NGA", "PRSJU"), ("coal", "COL", "PRPSE"), ("cocoa", "CIV", "USPHL")):
            a = P.assign(o, "USA", g)
            self.assertEqual((a.basis, a.main.discharge), ("measured", code), (g, o))
            self.assertGreater(a.main.w, 0.3)

    def test_a_seller_without_a_coast_keeps_its_shares(self):
        """Coffee of Ethiopia: the loading port is found by the lane builder, in Djibouti, and both districts stay."""
        a = P.assign("ETH", "USA", "coffee")
        self.assertEqual((a.basis, len(a.options), {o.load for o in a.options}), ("unrouted", 2, {None}))
        self.assertTrue(all(o.w > 0 for o in a.options))

    def test_raw_sugar_of_central_america_for_the_pacific_loads_on_the_pacific(self):
        """Costa Rica and Honduras load on the coast of the port of arrival; the pages name Punta Morales and San Lorenzo for it."""
        for o, want in (("CRI", "CRPUM"), ("HND", "HNSLO")):
            for opt in P.assign(o, "USA", "sugar").options:
                pacific = P.zone_of(opt.discharge) in ("us-west", "us-pnw")
                self.assertEqual(opt.load == want, pacific, (o, opt))


class ThroughPanama(unittest.TestCase):
    """The crude oil of Guyana, and a part of Colombia's, for the Pacific coast: a pipeline across Panama, between two ships (build_lanes.RELAYS)."""
    CLASSES = ["suezmax", "aframax"]

    def test_the_way_is_for_two_sellers_one_cargo_and_one_coast(self):
        for o, load_ in (("GUY", "GYLIZ"), ("COL", "COCOV")):
            self.assertEqual(build_lanes.relay_of("crude-oil", o, "USA", load_, "USLAX"), build_lanes.PANAMA_PIPELINE)
            self.assertIsNone(build_lanes.relay_of("crude-oil", o, "USA", load_, "USHOU"))
            self.assertIsNone(build_lanes.relay_of("refined-products", o, "USA", load_, "USLAX"))
        self.assertIsNone(build_lanes.relay_of("crude-oil", "BRA", "USA", "BRSSZ", "USLAX"))

    def test_a_port_that_is_not_known_has_a_voyage_too(self):
        """build_freight.py plans a generated route from the ports of its largest pair as the pairs file names them, "?SNDKR" where no page names the port of the cargo. No route of 2024
        loads at such a port, but for the United States, and the file of another year may bring one: the search for a way over land (relay_of) stopped the build on it."""
        for g, o, d in (("sulphur", "ARE", "SEN"), ("barley", "AUS", "CHN")):
            lane = next(x for x in load(os.path.join(B.LANES, g + ".json"))["lanes"] if (x["o"], x["d"]) == (o, d))
            ends = (lane["load"][0], lane["discharge"][0])
            plain = tuple(c.lstrip(P.UNKNOWN_MARK) for c in ends)
            marked = tuple(P.UNKNOWN_MARK + c for c in plain)
            self.assertEqual([P.ocean_of(c) for c in marked], [P.ocean_of(c) for c in plain])
            self.assertEqual(build_lanes.voyage(g, o, d, marked, lane["vclass"]), build_lanes.voyage(g, o, d, plain, lane["vclass"]))
            self.assertEqual(round(build_lanes.voyage(g, o, d, marked, lane["vclass"])["nm"]), lane["distanceNm"])

    def test_the_two_voyages_make_one(self):
        first, second, canal = build_lanes.PANAMA_PIPELINE
        self.assertEqual((P.ocean_of(first), P.ocean_of(second), canal), ("atlantic", "pacific", "panama"))
        at = {c: P.port(c)["at"] for c in ("GYLIZ", first, second, "USLAX")}
        legs = [build_lanes.plan_summary(at[a], at[b], self.CLASSES) for a, b in (("GYLIZ", first), (second, "USLAX"))]
        s = build_lanes.voyage("crude-oil", "GUY", "USA", ("GYLIZ", "USLAX"), self.CLASSES)
        self.assertEqual(s["nm"], sum(x["nm"] for x in legs))
        self.assertEqual((s["via"], s["viaAlt"], s["alts"], s["altNote"]), ([], [["panama"]], [], None), "no passage has to be crossed, the canal may be")
        self.assertEqual(build_lanes.reread(s, self.CLASSES, 0.05, 300), {"via": [], "viaAlt": [["panama"]]})
        straight = build_lanes.voyage("crude-oil", "GUY", "USA", ("GYLIZ", "USHOU"), self.CLASSES)
        self.assertNotIn("legs", straight)
        with mock.patch.object(build_lanes, "plan_summary", side_effect=[legs[0], None]):
            self.assertIsNone(build_lanes.voyage("crude-oil", "GUY", "USA", ("GYLIZ", "USLAX"), self.CLASSES), "one of the two voyages has no route")

    def test_the_lanes_of_guyana_and_colombia_say_their_way_and_no_other_lane_does(self):
        ways = {}
        for path in sorted(glob.glob(os.path.join(B.LANES, "*.json"))):
            ways.update({lane["id"]: lane for lane in load(path)["lanes"] if "way" in lane})
        self.assertEqual(set(ways), {"crude-oil:GUY-USA", "crude-oil:COL-USA"})
        # Colombia's lane ends in Texas: the sentence is that of the part for the other coast, which may cross the canal for this reason and not for its own seaboard on the Pacific
        lane = ways["crude-oil:COL-USA"]
        self.assertEqual((lane["way"], lane["discharge"], lane["via"], lane["viaAlt"]), (build_lanes.PANAMA_PART, ["USHOU"], [], []))
        self.assertEqual([(p["c"], p["via"], p["alt"], "partnerCoast" in p) for p in lane["coasts"]], [("atlantic", [], [], False), ("pacific", [], ["panama"], False)])
        lane = ways["crude-oil:GUY-USA"]
        self.assertEqual(lane["way"], build_lanes.PANAMA_WAY)
        self.assertEqual((lane["discharge"], lane["via"], lane["viaAlt"]), (["USLAX"], [], [["panama"]]))
        self.assertFalse({"alts", "altNote"} & set(lane), "the way round Cape Horn is no alternative that a page names")

    def test_every_page_of_the_way_is_dated_and_in_the_registry(self):
        ids = {s["id"] for s in load(os.path.join(ROOT, "data", "sources.json"))}
        for way in (build_lanes.PANAMA_WAY, build_lanes.PANAMA_PART):
            self.assertTrue(way["n"].endswith("."))
            for page in way["src"]:
                self.assertIn(page["s"], ids)
                self.assertRegex(page["url"], r"^https://\S+$")
                self.assertRegex(page.get("published") or page.get("read"), r"^\d{4}-\d\d(-\d\d)?$")
                self.assertTrue(page["label"])
        # the pages of the part name Colombian cargoes and the pipeline: that on Guyana's oil alone is not among them
        self.assertEqual([page["label"] for page in build_lanes.PANAMA_PART["src"]], ["MundoMaritimo", "Petroterminal de Panama"])


class Coasts(unittest.TestCase):
    """The tonnage by passage of a pair of the United States whose customs districts are known: each coast by its share (build_lanes.coast_parts(), passages())."""

    @staticmethod
    def plan(via=(), alt=()):
        return {"via": list(via), "viaAlt": [list(x) for x in alt]}

    def parts(self, shares, opts, plans, other=None, partner="AAA", port="AAPOR", rule=None):
        rec = ({"opts": [(port, "USXXX")] * len(other), "plans": other, "classes": ["handysize"], "rule": rule}, None) if other else (None, "no sea route")
        with mock.patch.object(P, "coast_shares", lambda o, d, group: shares), mock.patch.object(build_lanes, "route_pair", return_value=rec) as rp:
            got = build_lanes.coast_parts(partner, "USA", "corn", 1e6, "sea", opts, plans, ["supramax"], rule)
        self.asked = [c.kwargs["us"] for c in rp.call_args_list]
        return got

    def test_each_customs_district_stands_on_its_coast(self):
        """Every district of the Bureau's table, by the coast of a port in it: the shares of the two coasts count them all, those that the rows of the split files do not name too."""
        names = B.read_names(U.UD.NAMES_FILE)
        self.assertEqual({n for n in names.values() if B.pacific_side(n)},
                         {"Seattle, WA", "Columbia-Snake, OR", "San Francisco, CA", "San Diego, CA", "Los Angeles, CA", "Anchorage, AK", "Honolulu, HI"})
        for customs, (code, _) in UA.ARRIVAL_PORTS.items():
            name = names[customs_port(customs)[:2]]
            self.assertEqual(P.ocean_of(code), "pacific" if B.pacific_side(name) else "atlantic", (name, code))

    def test_the_shares_of_the_two_coasts_are_the_whole_of_a_pair(self):
        entry = {"to": {"AAA": [["01", 3.0], ["*", 1.0]], "BBB": [["01", 2.0]], "CCC": [["01", 2.0]], "DDD": []}, "pacific": {"AAA": 0.8, "BBB": 0.0, "CCC": 2.0}}
        file = {"groups": {"corn": {**entry, "from": entry["to"]}}, "places": {"01": "x"}}
        with mock.patch.object(P, "_us_file", lambda side: file):
            for pair in (lambda c: ("USA", c), lambda c: (c, "USA")):
                self.assertEqual({k: round(v, 9) for k, v in P.coast_shares(*pair("AAA"), "corn").items()}, {"atlantic": 0.8, "pacific": 0.2})
                self.assertEqual([P.coast_shares(*pair(c), "corn") for c in ("BBB", "CCC", "DDD", "EEE")], [{"atlantic": 1.0}, {"pacific": 1.0}, {}, {}])
            self.assertEqual(P.coast_shares("USA", "AAA", "soybeans"), {}, "a group that the file does not have")

    def test_the_coast_of_the_lane_has_its_own_passages_and_the_other_those_of_its_two_ports(self):
        got = self.parts({"atlantic": 0.6, "pacific": 0.4}, [("AAPOR", "USHOU")], [self.plan(["suez"], [["malacca", "sunda"]])], [self.plan(["panama"]), self.plan(["panama"], [["luzon"]])])
        self.assertEqual(self.asked, [build_lanes.COAST_PORTS["pacific"]])
        self.assertEqual([(p.share, p.classes, p.sure) for p in got], [(0.6, ["supramax"], True), (0.4, ["handysize"], True)])
        self.assertEqual(build_lanes.passages(got), [(0.6, {"suez"}, {"malacca", "sunda"}), (0.4, {"panama"}, {"luzon"})])

    def test_a_passage_that_one_port_of_a_coast_avoids_may_be_crossed(self):
        got = self.parts({"pacific": 1.0}, [("AAPOR", "USLAX"), ("AAPOR", "USSEA")], [self.plan(["panama"]), self.plan()])
        self.assertEqual((self.asked, build_lanes.passages(got)), ([], [(1.0, set(), {"panama"})]))

    def test_a_coast_that_no_route_reaches_may_cross_the_passages_of_the_other(self):
        got = self.parts({"atlantic": 0.6, "pacific": 0.4}, [("AAPOR", "USHOU")], [self.plan(["suez"])])
        self.assertEqual([(p.plans is None, p.sure) for p in got], [(False, True), (True, False)])
        self.assertEqual(build_lanes.passages(got), [(0.6, {"suez"}, set()), (0.4, set(), {"suez"})])

    def test_a_partner_with_a_seaboard_on_each_ocean_is_not_sent_through_panama_for_the_smaller_part(self):
        """Mexico, a port of the Gulf: the part of the trade on the Pacific coast of the United States can load on Mexico's Pacific coast, where the tables have no port."""
        lane, panama = ([("MXDBT", "USHOU")], [self.plan()]), [self.plan(["panama"])]
        got = self.parts({"atlantic": 0.9, "pacific": 0.1}, *lane, panama, partner="MEX", port="MXDBT")
        self.assertEqual(build_lanes.passages(got), [(0.9, set(), set()), (0.1, set(), {"panama"})])
        got = self.parts({"atlantic": 0.9, "pacific": 0.1}, *lane, panama, partner="BRA", port="BRSSZ")
        self.assertEqual(build_lanes.passages(got), [(0.9, set(), set()), (0.1, {"panama"}, set())], "a partner with one seaboard")
        # a port that a coast rule names for the partner, whatever the other end, is the partner's own for both coasts: the sugar of Colombia leaves by Buenaventura for New York too
        got = self.parts({"pacific": 0.9, "atlantic": 0.1}, [("COBUN", "USLAX")], [self.plan()], panama, partner="COL", port="COBUN", rule="col-sugar-port")
        self.assertEqual(build_lanes.passages(got), [(0.9, set(), set()), (0.1, {"panama"}, set())])
        got = self.parts({"pacific": 0.9, "atlantic": 0.1}, [("COBUN", "USLAX")], [self.plan()], panama, partner="COL", port="COBUN", rule="col-ocean")
        self.assertEqual(build_lanes.passages(got), [(0.9, set(), set()), (0.1, set(), {"panama"})], "a rule that takes the port by the ocean of the other end")
        self.assertEqual({r["kind"] for r in P.COAST_RULES if r["id"] == "col-ocean"}, {"ocean"})
        # the largest part keeps its passages: the port of the partner is the one that the tables give for this trade
        got = self.parts({"atlantic": 0.9, "pacific": 0.1}, [("GTPRQ", "USHOU")], panama, [self.plan()], partner="GTM", port="GTPRQ")
        self.assertEqual(build_lanes.passages(got), [(0.9, {"panama"}, set()), (0.1, set(), set())])
        self.assertEqual({c for c in ("CAN", "MEX", "COL", "GTM", "HND", "NIC", "CRI", "PAN", "BRA", "PER") if P.two_seaboards(c)}, {"CAN", "MEX", "COL", "GTM", "HND", "NIC", "CRI", "PAN"})

    def test_under_half_a_hundredth_a_coast_is_left_out_and_the_other_has_the_whole(self):
        got = self.parts({"atlantic": 0.996, "pacific": 0.004}, [("AAPOR", "USHOU")], [self.plan(["suez"])])
        self.assertEqual((self.asked, build_lanes.passages(got)), ([], [(1.0, {"suez"}, set())]))

    def test_the_ports_of_a_coast_are_on_that_coast(self):
        for coast, codes in build_lanes.COAST_PORTS.items():
            self.assertEqual({P.ocean_of(c) for c in codes}, {coast})

    def test_crude_oil_for_the_two_coasts(self):
        """On the real pairs: Brazil's crude goes round Cape Horn for the part landed in California, Nigeria's for a hundredth, and Colombia's may cross Panama."""
        shares = {}
        for o, t in (("BRA", 12.2e6), ("NGA", 8.1e6), ("COL", 10.0e6)):
            rec, why = build_lanes.route_pair(o, "USA", "crude-oil", t, "sea")
            self.assertIsNone(why)
            parts = build_lanes.passages(rec["parts"])
            self.assertAlmostEqual(sum(s for s, *_ in parts), 1, places=9)
            shares[o] = {(gate, sure): sum(s for s, via, alt in parts if gate in (via if sure else alt)) for gate in ("cape-horn", "panama") for sure in (True, False)}
        self.assertGreater(shares["BRA"]["cape-horn", True], 0.8)
        self.assertLess(shares["NGA"]["cape-horn", True], 0.05)
        self.assertGreater(shares["NGA"]["cape-horn", True], 0)
        self.assertEqual((shares["COL"]["cape-horn", True], shares["COL"]["panama", True]), (0, 0))
        self.assertTrue(0.05 < shares["COL"]["panama", False] < 0.3)

    def test_the_page_of_a_lane_has_the_parts_that_do_not_cross_what_the_route_drawn_crosses(self):
        parts = [build_lanes.Part("atlantic", 0.6, [self.plan(["suez"], [["malacca", "sunda"]])], ["supramax"], True), build_lanes.Part("pacific", 0.4, [self.plan(["panama"])], ["supramax"], True)]
        rec = {"via": ["suez"], "viaAlt": [["malacca", "sunda"]], "parts": parts}
        self.assertEqual(build_lanes.lane_coasts(rec), [{"c": "atlantic", "w": 0.6, "via": ["suez"], "alt": ["malacca", "sunda"]}, {"c": "pacific", "w": 0.4, "via": ["panama"], "alt": []}])
        # a trade of one coast, and a coast that crosses the same passages, need no word
        self.assertIsNone(build_lanes.lane_coasts({**rec, "parts": [parts[0]._replace(share=1.0)]}))
        self.assertIsNone(build_lanes.lane_coasts({**rec, "parts": [parts[0], parts[0]._replace(coast="pacific", share=0.4)]}))
        # nor does a trade that no passage counts: the pairs file has no parts for it, and the validator wants the same in the two files
        self.assertEqual(build_lanes.lane_coasts(rec, "sea", True), build_lanes.lane_coasts(rec))
        self.assertIsNone(build_lanes.lane_coasts(rec, "mixed", True), "by sea and overland, the split is not known")
        self.assertIsNone(build_lanes.lane_coasts(rec, "sea", False), "a lane kept for its history, with no row in the year of the file")

    def test_the_voyage_drawn_is_written_where_another_port_changes_its_passages(self):
        """The strip of the page names the two main ports: `drawn` has the passages between them when `via` and `viaAlt`, those of every port of the lane, are others."""
        suez, panama = self.plan(["suez", "bab-el-mandeb"], [["malacca", "sunda"]]), self.plan(["panama"])
        via, via_alt = build_lanes.combine([suez, panama])
        self.assertEqual(build_lanes.drawn_voyage({"plans": [suez, panama], "via": via, "viaAlt": via_alt}), {"via": ["suez", "bab-el-mandeb"], "viaAlt": [["malacca", "sunda"]]})
        self.assertEqual(build_lanes.drawn_voyage({"plans": [self.plan(), panama], "via": [], "viaAlt": [["panama"]]}), {"via": [], "viaAlt": []})
        self.assertIsNone(build_lanes.drawn_voyage({"plans": [suez, suez], "via": suez["via"], "viaAlt": suez["viaAlt"]}))
        self.assertEqual(build_lanes.drawn_voyage({"plans": [panama, self.plan()], "via": [], "viaAlt": [["panama"]]}), {"via": ["panama"], "viaAlt": []})

    def test_the_voyages_to_the_other_ports_have_their_own_choice_of_straits(self):
        """Refined products from Singapore are drawn to Botany Bay through the Torres Strait, and a ship for Melbourne takes one of the straits of Indonesia: with `via` alone its page said "no
        chokepoint". The lists are written with `drawn`, and with it each passage that the lane may cross is in one of its voyages."""
        n = 0
        for path in sorted(glob.glob(os.path.join(B.LANES, "*.json"))):
            for lane in load(path)["lanes"]:
                if "drawn" not in lane:
                    self.assertFalse([o for o in lane.get("opts") or [] if "viaAlt" in o], lane["id"])
                    continue
                said = {g for x in (lane["drawn"], *(lane.get("opts") or [])) for lst in (x["via"], *(x.get("viaAlt") or [])) for g in lst}
                if "coasts" not in lane:
                    self.assertLessEqual({g for lst in (lane["via"], *lane["viaAlt"]) for g in lst}, said, lane["id"])
                n += any("viaAlt" in o for o in lane.get("opts") or [])
        self.assertGreater(n, 50)
        lane = next(x for x in load(os.path.join(B.LANES, "refined-products.json"))["lanes"] if x["id"] == "refined-products:SGP-AUS")
        self.assertEqual([(o["discharge"], o["via"], o["viaAlt"]) for o in lane["opts"]], [("AUMEL", [], [["sunda", "lombok", "singapore"]])])
        ends = (lane["load"][0], "AUMEL")
        self.assertEqual(build_lanes.combine([build_lanes.voyage("refined-products", "SGP", "AUS", ends, lane["vclass"])]), ([], [["sunda", "lombok", "singapore"]]))

    def test_the_note_on_the_alternatives_of_a_voyage_drawn_is_that_of_its_main_ports(self):
        """Fuel for Guatemala: no practical way from Houston to Puerto Quetzal but the canal, and none is needed for Santo Tomas de Castilla."""
        with open(os.path.join(ROOT, "pipeline", "freight", "routing.py"), encoding="utf-8") as f:
            self.assertIn(f'"{build_lanes.NO_ALTERNATIVE}: the route avoiding ', f.read())
        notes = {}
        for path in glob.glob(os.path.join(B.LANES, "*.json")):
            for lane in load(path)["lanes"]:
                if "altNote" in lane:
                    notes[lane["id"]] = lane["altNote"]
                    self.assertEqual(lane["altNote"].startswith(build_lanes.NO_ALTERNATIVE + (" between the main ports: " if "drawn" in lane else ": ")), True, lane["id"])
        self.assertIn(" between the main ports: ", notes["refined-products:USA-GTM"])
        self.assertIn(" between the main ports: ", notes["coal:COL-GTM"])

    def test_a_part_that_the_partner_can_ship_from_its_other_ocean_is_marked(self):
        plans = [self.plan(), self.plan(["panama"])]
        via, via_alt = build_lanes.combine(plans)

        def coasts(partner, port):
            parts = self.parts({"atlantic": 0.75, "pacific": 0.25}, [(port, "USEWR"), (port, "USOAK")], plans, partner=partner)
            return build_lanes.lane_coasts({"via": via, "viaAlt": via_alt, "parts": parts})

        self.assertEqual(coasts("HND", "HNPCR"), [{"c": "atlantic", "w": 0.75, "via": [], "alt": []}, {"c": "pacific", "w": 0.25, "via": [], "alt": ["panama"], "partnerCoast": True}])
        # Peru has one ocean: its part for the other coast has to cross
        self.assertEqual(coasts("PER", "PECLL"), [{"c": "atlantic", "w": 0.75, "via": [], "alt": []}, {"c": "pacific", "w": 0.25, "via": ["panama"], "alt": []}])

    def test_every_lane_with_two_ways_says_them_with_the_shares_that_the_passages_count(self):
        n = 0
        for path in glob.glob(os.path.join(ROOT, "data", "freight", "lanes", "*.json")):
            with open(path, encoding="utf-8") as f:
                d = json.load(f)
            with open(os.path.join(ROOT, "data", "freight", "pairs", d["group"] + ".json"), encoding="utf-8") as f:
                pairs = json.load(f)
            gates, coasts = pairs["gates"], pairs.get("coasts") or {}
            mask = lambda ids, gates=gates: sum(1 << gates.index(i) for i in ids)
            for ln in d["lanes"]:
                cut = coasts.get(f"{ln['o']}-{ln['d']}")  # none either for a lane of the history whose trade has no row in the year of the file
                if ln.get("mode") == "mixed":
                    self.assertNotIn("coasts", ln, ln["id"] + ": the passages do not count a trade whose split between sea and land is not known")
                    continue
                if ln["set"] == "history" and ln["d"] == "USA":
                    self.assertNotIn("coasts", ln, ln["id"] + ": it ends at the usual port, whatever the districts of the year of the file say of what is left of the trade")
                    continue
                self.assertEqual("coasts" in ln, bool(cut), ln["id"])
                if cut:
                    have = defaultdict(float)
                    for p in ln["coasts"]:
                        have[mask(p["via"]), mask(p["alt"])] += p["w"]
                    want = {(via, alt): w for w, via, alt in cut}
                    self.assertEqual(set(have), set(want), ln["id"])
                    for k, w in want.items():
                        self.assertAlmostEqual(have[k], w, delta=0.0003, msg=ln["id"])
                    n += 1
        self.assertGreater(n, 100)

    def test_the_method_gives_the_figures_of_the_files(self):
        with open(os.path.join(ROOT, "METHODOLOGY.md"), encoding="utf-8") as f:
            text = " ".join(f.read().split())
        n, crude, years = 0, {}, set()
        for path in glob.glob(os.path.join(ROOT, "data", "freight", "pairs", "*.json")):
            with open(path, encoding="utf-8") as f:
                d = json.load(f)
            years.add(d["y"])
            n += len(d.get("coasts", {}))
            for parts in d.get("coasts", {}).values():
                self.assertAlmostEqual(sum(p[0] for p in parts), 1, delta=0.0002)
                self.assertGreater(len(parts), 1, "a pair that is not cut has no entry")
            if d["group"] == "crude-oil":
                horn = 1 << d["gates"].index("cape-horn")
                crude = {o: sum(share for share, via, _ in d["coasts"][f"{o}-USA"] if via & horn) for o in ("BRA", "NGA")}
        self.assertIn(f"when the coasts do not cross the same passages: {n} pairs of {max(years)}", text)
        lanes = {lane["id"]: lane for path in glob.glob(os.path.join(B.LANES, "*.json")) for lane in load(path)["lanes"]}
        drawn = [lane for lane in lanes.values() if "drawn" in lane]
        self.assertIn(f"has those of that voyage ({len(drawn)} lanes of {max(years)})", text)
        self.assertIn(f"A lane with no `coasts` ({sum('coasts' not in lane for lane in drawn)} of them) has no such table", text)
        west = next(p["w"] for p in lanes["steel:JPN-USA"]["coasts"] if p["c"] == "pacific")
        self.assertIn(f"through the Panama Canal, and the {west:.0%} of it that landed on the Pacific side does not cross it", text)
        self.assertIn(f"Of the crude oil that Brazil sold to the United States, {crude['BRA']:.0%} has to go round Cape Horn, and of Nigeria's {crude['NGA']:.0%}.", text)
        with open(os.path.join(ROOT, "pipeline", "cache", "trade_checks.json"), encoding="utf-8") as f:
            dry = next(r for r in json.load(f)["findings"] if r["check"] == "K9" and r.get("chokepoint") == "panama" and r.get("type") == "dry")
        self.assertIn(f"probably overstate the passage (Panama, dry bulk, {dry['year']}: {dry['value']} against {dry['reference']} Mt)", text)

    def test_the_method_counts_the_smaller_trades_of_the_files(self):
        with open(os.path.join(ROOT, "METHODOLOGY.md"), encoding="utf-8") as f:
            text = " ".join(f.read().split())
        doc, main = load(TRACKED), B.main_lanes()
        trades, kt, two, no_route, unread = 0, 0.0, 0, 0, defaultdict(float)
        for path in sorted(glob.glob(os.path.join(ROOT, "data", "freight", "pairs", "*.json"))):
            d = load(path)
            ix, g = {c: i for i, c in enumerate(d["cols"])}, d["group"]
            for r in d["rows"]:
                if r[ix["d"]] != "USA" or r[ix["m"]] not in (0, 1):
                    continue
                if g not in doc["groups"]:
                    unread[g, r[ix["o"]]] += r[ix["kt"]]
                elif r[ix["o"]] not in main.get(g, {"from": {}})["from"] and doc["groups"][g]["from"].get(r[ix["o"]]):
                    trades += 1
                    kt += r[ix["kt"]]
                    two += len(P.measured_arrivals(r[ix["o"]], "USA", g)) > 1
                    no_route += r[ix["load"]] < 0
        self.assertIn(f"at least {B.FLOOR_T} tonnes of it by ship and a tenth of the tonnage that the atlas gives it: {trades} pairs of {d['y']}, {kt / 1000:.1f} Mt, {two} of them with two ports "
                      f"({no_route} of the {trades} have no route", text)
        self.assertEqual(B.FLOOR_PART, 0.1)
        self.assertIn(f"for which the file was not read ({len(unread)} pairs, {sum(unread.values()) / 1000:.1f} Mt:", text)
        self.assertEqual(len({g for g, _ in unread}), 15, "the method says fifteen cargo groups")
        self.assertIn(f"stands for each of the {len({customs_port(k) for k in UA.ARRIVAL_PORTS})} customs ports.", text)
        past = [lane["hist"] for path in glob.glob(os.path.join(B.LANES, "*.json")) for lane in load(path)["lanes"] if lane["d"] == "USA" and lane["set"] == "history"]
        left = [(h[-1] or 0) / max(v or 0 for v in h) for h in past]
        self.assertIn(f"({sum(x < 0.055 for x in left)} of the {len(left)} were at about a twentieth of their best year or less)", text)


class Reach(unittest.TestCase):
    """The ports that a class of ship cannot reach (vessel_rules.reach())."""

    def test_the_great_lakes_take_the_narrow_handysizes_only(self):
        zones = {code: zone for code, zone in UA.ARRIVAL_PORTS.values()}
        lakes = {c for c, z in zones.items() if z == "us-lakes"} | {row.code for row in P.DISTRICTS.values() if P.zone_of(row.code) == "us-lakes"}
        self.assertEqual(lakes, VR.LAKES, "a new port of the Great Lakes is a line of vessel_rules.LAKES")
        for code in lakes:
            for ends in (("NLRTM", code), (code, "ITRAN")):
                self.assertEqual(VR.reach(["kamsarmax", "supramax"], ends), ["handysize"])

    def test_no_tanker_over_125000_dwt_in_puget_sound(self):
        ports = {code for code, _ in UA.ARRIVAL_PORTS.values()} | {row.code for row in P.DISTRICTS.values()} | {c for codes in build_lanes.COAST_PORTS.values() for c in codes}
        # the rule is for ships bound for a port of the United States: Roberts Bank, in British Columbia, where coal of the district of Seattle loads, is not in it
        inside = {c for c in ports if c[:2] == "US" and -123.2 < P.port(c)["at"][0] < -122 and 47 < P.port(c)["at"][1] < 49}
        self.assertEqual(inside, VR.PUGET_SOUND & ports, "a new port of Puget Sound is a line of vessel_rules.PUGET_SOUND")
        self.assertEqual(VR.reach(["suezmax", "aframax"], ("ARPRS", "USOTS")), ["aframax"])
        self.assertEqual(VR.reach(["vlcc", "suezmax"], ("SAJUT", "USOTS")), ["aframax"])
        self.assertEqual(VR.reach(["supramax", "handysize"], ("USSEA", "JPTYO")), ["supramax", "handysize"])
        self.assertEqual(VR.reach(["suezmax", "aframax"], ("ARPRS", "USLAX")), ["suezmax", "aframax"])

    def test_izmail_takes_no_tanker_of_the_sea_going_sizes(self):
        self.assertEqual(VR.reach(["mr", "lr1"], ("GREEU", "UAIZM")), ["chemical-tanker"])
        self.assertEqual(VR.reach(["mr", "lr1"], ("GREEU", "UAODS")), ["mr", "lr1"])
        band = next(c for c in load(os.path.join(ROOT, "pipeline", "freight", "vessel_classes.json")) if c["id"] == "chemical-tanker")["size"]
        self.assertTrue(band["min"] <= 7000 <= band["max"], "the fact sheet of the port: 7,000 deadweight tons at most")
        with open(os.path.join(ROOT, "METHODOLOGY.md"), encoding="utf-8") as f:
            self.assertIn("Izmail, on the Danube, takes ships of up to 150 m by 30 m, with 7 m of draught and 7,000 deadweight tons", " ".join(f.read().split()))

    def test_no_lane_of_the_files_has_a_ship_that_its_ports_refuse(self):
        lakes = sound = danube = 0
        for path in sorted(glob.glob(os.path.join(B.LANES, "*.json"))):
            for lane in load(path)["lanes"]:
                ports = {*lane["load"][:1], *lane["discharge"][:1]}
                with self.subTest(id=lane["id"]):
                    if ports & VR.LAKES:
                        self.assertEqual(lane["vclass"], ["handysize"])
                        lakes += 1
                    if ports & VR.PUGET_SOUND:
                        self.assertFalse(set(lane["vclass"]) & VR.OVER_125000_DWT)
                        sound += 1
                    if ports & VR.IZMAIL:
                        self.assertEqual(lane["vclass"], ["chemical-tanker"])
                        danube += 1
        self.assertTrue(lakes and sound and danube)


if __name__ == "__main__":
    unittest.main()
