"""Tests of the builder of the split of the United States' exports between customs districts and terminals (pipeline/freight/build_port_split.py) and of the file
it writes (data/freight/port-split/usa-load.json).

1  the entry of a Census group is the test's own sums of a synthetic cache (made-up codes and tonnages), per district, for all destinations and per destination
2  the rows: largest first, at most six and one row `*` that holds the others; the value of `*` is the total less the six
3  `to`: only the destinations of lanes that exist, and only where the source gives a weight (no placeholder); an area or an aggregate is in `all` and in no `to`
4  the check against the lanes: the tolerance, a group outside it is left out and printed with its ratio
5  the year: a cache after the lane file is not used, a cache before it is used and says its own year
6  coal: the sums of the EIA's cache by district and destination, both kinds added, the latest year not after the lane file's
7  crude oil and LNG: read from their caches when they are there; a source that is not there is skipped and printed, never an error
8  `s` is `atlas` on every object, no object has the id of the Census file as its source, the registry ids of the original data are in `inputs`
9  the file written: the bytes of the separators and the sorted keys, the same on a second run, current with the tracked files
10 the tracked file: the shape rules recomputed here in Python (the ones of web/scripts/validate-freight.mjs), against the lane files, the Census cache and the EIA's cache
11 the builder reads tracked files only: it runs in a copy of the tree without raw/
12 the registry strings of the two entries that this release changed: the text of build_commodities.py is the text of data/sources.json
13 the texts: METHODOLOGY states the constants of the builder

Nothing here types a figure of the real files: they are read from the files. The synthetic caches use made-up codes.
Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_port_split.py"
"""
import ast
import contextlib
import csv
import glob
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from collections import defaultdict

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
for sub in ("trade", "freight"):
    sys.path.insert(0, os.path.join(ROOT, "pipeline", sub))

import build_port_split as BPS  # noqa: E402
import census_countries  # noqa: E402
import metcoal  # noqa: E402
import us_districts as U  # noqa: E402

CACHE = os.path.join(ROOT, "pipeline", "cache")
LANES = os.path.join(ROOT, "data", "freight", "lanes")
TRACKED = os.path.join(ROOT, "data", "freight", "port-split", "usa-load.json")

# a made-up table of Census country codes (the real codes are not needed to test the rule)
TABLE = [{"code": "0001", "name": "Aland", "iso3": "AAA", "note": ""},
         {"code": "0002", "name": "Borduria", "iso3": "BBB", "note": ""},
         {"code": "0003", "name": "Carpania", "iso3": "CCC", "note": ""},
         {"code": "0004", "name": "Dunland", "iso3": "DDD", "note": ""},
         {"code": "0005", "name": "An area", "iso3": "", "note": "an area"},
         {"code": "0006", "name": "Eastland, north", "iso3": "EEE", "note": ""},
         {"code": "0007", "name": "Eastland, south", "iso3": "EEE", "note": ""}]
NAMES = {f"{n:02d}": f"District {n}" for n in range(1, 10)}


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def read_bytes(path):
    with open(path, "rb") as f:
        return f.read()


def walk(x):
    """Every object (dict) of a document."""
    if isinstance(x, dict):
        yield x
        for v in x.values():
            yield from walk(v)
    elif isinstance(x, list):
        for v in x:
            yield from walk(v)


def lane(group, o, d, mt=None, kt=None, set_="main"):
    flow = None
    if mt is not None:
        flow = {"v": mt, "u": "Mt", "y": 2024, "s": "baci"}
    if kt is not None:
        flow = {"v": kt, "u": "kt", "y": 2024, "s": "baci"}
    return {"id": f"{group}:{o}-{d}", "o": o, "d": d, "set": set_, "flow": flow}


class World:
    """A lane folder, a cache folder and a metcoal cache of the test's own, in one temporary folder."""

    def __init__(self, tmp):
        self.tmp = tmp
        self.lanes = os.path.join(tmp, "lanes")
        self.cache = os.path.join(tmp, "cache")
        self.assets = os.path.join(tmp, "lng.geojson")
        os.makedirs(self.lanes)
        os.makedirs(self.cache)

    def lane_file(self, group, lanes, y=2024):
        with open(os.path.join(self.lanes, group + ".json"), "w", encoding="utf-8") as f:
            json.dump({"group": group, "y": y, "lanes": lanes}, f)

    def census(self, rows, year=2024, names=None, read="2026-11-24"):
        """rows: [(group, census country code, district, tonnes)] (tonnes, whole)."""
        t10 = [(g, c, d, round(t * 10)) for g, c, d, t in rows]
        with open(os.path.join(self.cache, "us_district_exports.csv.gz"), "wb") as f:
            f.write(U.gz_bytes(U.exports_text(t10)))
        with open(os.path.join(self.cache, "us_district_names.csv"), "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["code", "name"])
            for k, v in (names or NAMES).items():
                w.writerow([k, v])
        meta = {"file": "X.ZIP", "year": year, "read": read, "layout": year, "groups": {}}
        with open(os.path.join(self.cache, "us_district_exports_meta.json"), "w", encoding="utf-8") as f:
            json.dump(meta, f)

    def coal(self, ports, years=(2023, 2024), file_date="2026-10-01"):
        """ports: [(year, district, destination ISO3 or "", kind, tonnes)]. The module's own loader reads them (patched folder)."""
        with open(os.path.join(self.cache, "metcoal_ports.csv"), "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["src", "year", "d", "port", "kind", "tonnes"])
            for y, port, d, kind, t in ports:
                w.writerow(["eia-coal", y, d, port, kind, t])
        with open(os.path.join(self.cache, "metcoal_pairs.csv"), "w", encoding="utf-8", newline="") as f:
            f.write("src,o,d,year,coal_type,kind,tonnes\n")
        with open(os.path.join(self.cache, "metcoal_meta.json"), "w", encoding="utf-8") as f:
            json.dump({"eia-coal": {"years": list(years), "file_date": file_date}}, f)

    def crude(self, rows, y=2024, read="2026-10-31"):
        with open(os.path.join(self.cache, "us_crude_districts.json"), "w", encoding="utf-8") as f:
            json.dump({"y": y, "read": read, "rows": [{"d": d, "v": v} for d, v in rows]}, f)

    def lng(self, terminals, dest, assets, y=2024, read="2026-10-31", lon=None):
        """lon: {terminal: its longitude}; the others stand on the Gulf coast."""
        with open(os.path.join(self.cache, "us_lng_doe.json"), "w", encoding="utf-8") as f:
            json.dump({"read": read, "years": {str(y): {"terminals": terminals, "dest": dest}}}, f)
        with open(self.assets, "w", encoding="utf-8") as f:
            json.dump({"features": [{"properties": {"id": k, "name": v}, "geometry": {"type": "Point", "coordinates": [(lon or {}).get(k, -97.3), 29]}} for k, v in assets.items()]}, f)

    def build(self):
        saved = (metcoal.CACHE, dict(metcoal._DOC))
        metcoal.CACHE = self.cache
        metcoal._DOC.clear()
        try:
            return BPS.build(self.lanes, self.cache, self.assets, metcoal, TABLE)
        finally:
            metcoal.CACHE = saved[0]
            metcoal._DOC.clear()
            metcoal._DOC.update(saved[1])


# the corn rows of the synthetic world: nine districts, three destination codes (two of them one country), an area
CORN = {("0001", "01"): 4_000_000, ("0001", "02"): 1_500_000, ("0001", "03"): 700_000, ("0001", "04"): 300_000,
        ("0002", "01"): 900_000, ("0002", "05"): 2_100_000, ("0002", "06"): 250_000,
        ("0006", "07"): 600_000, ("0007", "07"): 150_000, ("0007", "08"): 90_000, ("0005", "09"): 400_000,
        ("0004", "01"): 120_000, ("0003", "02"): 0}
CORN_ROWS = [("corn", c, d, t) for (c, d), t in CORN.items()]


def own_rows(by, div=1000):
    """The rows of a {key: tonnes} the test's own way: largest first, six, one `*`, thousands with three decimals."""
    items = sorted(((k, v) for k, v in by.items() if v > 0), key=lambda kv: (-kv[1], kv[0]))
    out = [[k, round(v / div, 3)] for k, v in items[:6]]
    if items[6:]:
        out.append(["*", round(sum(v for _, v in items[6:]) / div, 3)])
    return out


def sums(rows, group, codes=None):
    by = defaultdict(int)
    for g, c, d, t in rows:
        if g == group and (codes is None or c in codes):
            by[d] += t
    return by


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.w = World(self._tmp.name)
        # corn: the main lanes hold 11.0 Mt against the cache's 11.1 Mt (made up)
        self.w.lane_file("corn", [lane("corn", "USA", "AAA", mt=7.0), lane("corn", "USA", "BBB", mt=4.0), lane("corn", "USA", "EEE", mt=0.5, set_="more"),
                                  lane("corn", "USA", "DDD", mt=0.1, set_="more"), lane("corn", "USA", "FFF", mt=0.1, set_="more"), lane("corn", "BRA", "AAA", mt=3.0)])
        self.w.census(CORN_ROWS)


class Entries(Base):
    def test_the_entry_of_a_census_group_is_the_tests_own_sums(self):
        doc, rep = self.w.build()
        e = doc["groups"]["corn"]
        self.assertEqual(e["all"], own_rows(sums(CORN_ROWS, "corn")))
        for iso, codes in (("AAA", {"0001"}), ("BBB", {"0002"}), ("EEE", {"0006", "0007"}), ("DDD", {"0004"})):
            self.assertEqual(e["to"][iso], own_rows(sums(CORN_ROWS, "corn", codes)), iso)

    def test_the_block_is_made_for_the_year_the_kind_and_the_basis_of_the_source(self):
        doc, _ = self.w.build()
        e = doc["groups"]["corn"]
        self.assertEqual((e["kind"], e["basis"], e["y"], e["read"], e["inputs"]), ("customs district", "vessel shipping weight", 2024, "2026-11", ["census-exports"]))
        self.assertEqual((doc["o"], doc["side"]), ("USA", "load"))

    def test_a_group_with_no_lane_of_the_united_states_has_no_entry_and_is_printed(self):
        doc, rep = self.w.build()
        self.assertNotIn("wheat", doc["groups"])
        self.assertIn("wheat: no lane of the United States in the lane files", rep["skipped"])
        text = "\n".join(BPS.report_lines(doc, rep))
        self.assertIn("wheat: no lane of the United States", text)

    def test_a_lane_of_another_exporter_is_not_a_lane_of_the_united_states(self):
        doc, rep = self.w.build()
        self.assertEqual(sorted(rep["groups"]["corn"]["dest"]), ["AAA", "BBB", "DDD", "EEE", "FFF"])

    def test_the_container_weight_and_the_value_have_no_place_in_the_file(self):
        doc, _ = self.w.build()
        for o in walk(doc):
            for k in o:
                self.assertNotRegex(k.lower(), r"usd|dollar|container|value|cnt|ves_")

    def test_a_district_with_no_name_stops_the_builder(self):
        self.w.census(CORN_ROWS, names={k: v for k, v in NAMES.items() if k != "03"})
        with self.assertRaises(SystemExit) as cm:
            self.w.build()
        self.assertIn("03", str(cm.exception))

    def test_the_places_are_the_names_of_the_districts_used(self):
        doc, _ = self.w.build()
        used = {k for e in doc["groups"].values() for kk in [e["all"], *e["to"].values()] for k, _ in kk if k != "*"}
        self.assertEqual(set(doc["places"]), used)
        for k, v in doc["places"].items():
            self.assertEqual(v, NAMES[k])


class PacificSide(Base):
    """`pacific`: what the places of the Pacific side of the United States have of each partner, those of the "*" row too."""

    def test_the_districts_that_the_rows_do_not_name_count_too(self):
        west = {"02": "Seattle, WA", "07": "San Diego, CA", "09": "Honolulu, HI"}
        names = {**{k: f"District {k}, TX" for k in NAMES}, **west}
        self.w.census([("corn", "0001", f"0{n}", 1_000_000 * (10 - n)) for n in range(1, 10)] + [("corn", "0002", "01", 5_000_000)], names=names)
        self.w.lane_file("corn", [lane("corn", "USA", "AAA", mt=45.0), lane("corn", "USA", "BBB", mt=5.0), lane("corn", "USA", "DDD", mt=1.0)])
        e = self.w.build()[0]["groups"]["corn"]
        self.assertEqual([k for k, _ in e["to"]["AAA"]], ["01", "02", "03", "04", "05", "06", "*"])
        self.assertEqual(e["pacific"], {"AAA": 8000.0 + 3000.0 + 1000.0, "BBB": 0.0}, "Seattle is a row, San Diego and Honolulu are in the rest; no weight to DDD")

    def test_the_states_of_the_pacific_side(self):
        for name in ("Seattle, WA", "Columbia-Snake, OR", "Los Angeles, CA", "Anchorage, AK", "Honolulu, HI"):
            self.assertTrue(BPS.pacific_side(name), name)
        for name in ("New Orleans, LA", "Duluth, MN", "Cleveland, OH", "San Juan, PR", "U.S. Virgin Islands", "Washington, DC"):
            self.assertFalse(BPS.pacific_side(name), name)

    def test_crude_oil_has_no_destination_and_so_no_pacific_side(self):
        self.w.lane_file("crude-oil", [lane("crude-oil", "USA", "AAA", mt=5.0)])
        self.w.crude([("01", 3_000_000)])
        self.assertEqual(self.w.build()[0]["groups"]["crude-oil"]["pacific"], {})

    def test_an_lng_terminal_stands_by_its_longitude(self):
        self.w.lane_file("lng", [lane("lng", "USA", "AAA", mt=5.0), lane("lng", "USA", "BBB", mt=4.0)])
        self.w.lng({"gulf": 700.0, "alaska": 30.0}, {"gulf": {"AAA": 500.0, "BBB": 200.0}, "alaska": {"AAA": 30.0}}, {"gulf": "Gulf", "alaska": "Alaska"}, lon={"alaska": -151.4})
        self.assertEqual(self.w.build()[0]["groups"]["lng"]["pacific"], {"AAA": 30.0, "BBB": 0})

    def test_every_lng_terminal_of_the_atlas_is_far_from_the_line_between_the_two_sides(self):
        lon = {f["properties"]["id"]: f["geometry"]["coordinates"][0] for f in load(BPS.LNG_ASSETS)["features"] if f["properties"]["c"] == "USA"}
        self.assertGreater(len(lon), 5)
        self.assertEqual([k for k, x in lon.items() if abs(x - BPS.PACIFIC_LON) < 5], [])


class Rows(Base):
    def test_the_rows_are_largest_first_at_most_six_and_one_star(self):
        doc, _ = self.w.build()
        for e in doc["groups"].values():
            for rows in [e["all"], *e["to"].values()]:
                places = [r for r in rows if r[0] != "*"]
                self.assertLessEqual(len(places), 6)
                self.assertEqual([r[1] for r in places], sorted((r[1] for r in places), reverse=True))
                self.assertEqual(sum(1 for r in rows if r[0] == "*"), 1 if len(rows) > 6 else 0)
                if len(rows) > 6:
                    self.assertEqual(rows[-1][0], "*")

    def test_the_star_row_holds_what_the_six_leave(self):
        doc, _ = self.w.build()
        rows = doc["groups"]["corn"]["all"]
        total = sum(sums(CORN_ROWS, "corn").values()) / 1000
        self.assertEqual(rows[-1][0], "*")
        self.assertAlmostEqual(sum(v for _, v in rows), total, places=2)
        # nine districts of weight: the three smallest are in the star
        rest = sorted(sums(CORN_ROWS, "corn").values(), reverse=True)[6:]
        self.assertEqual(len(rest), 3)
        self.assertAlmostEqual(rows[-1][1], sum(rest) / 1000, places=3)

    def test_exactly_six_places_have_no_star(self):
        self.w.census([("corn", "0001", f"0{n}", 1000 * n) for n in range(1, 7)])
        self.w.lane_file("corn", [lane("corn", "USA", "AAA", kt=21.0)])
        doc, _ = self.w.build()
        self.assertEqual(len(doc["groups"]["corn"]["all"]), 6)
        self.assertNotIn("*", [r[0] for r in doc["groups"]["corn"]["all"]])

    def test_ties_are_ordered_by_key(self):
        self.w.census([("corn", "0001", "02", 5000), ("corn", "0001", "01", 5000), ("corn", "0001", "03", 5000)])
        self.w.lane_file("corn", [lane("corn", "USA", "AAA", kt=15.0)])
        doc, _ = self.w.build()
        self.assertEqual([r[0] for r in doc["groups"]["corn"]["all"]], ["01", "02", "03"])

    def test_the_sums_are_rounded_in_whole_tonnes_then_in_thousands(self):
        t10 = [("corn", "0001", "01", 12344), ("corn", "0001", "01", 12344), ("corn", "0001", "02", 5)]
        with open(os.path.join(self.w.cache, "us_district_exports.csv.gz"), "wb") as f:
            f.write(U.gz_bytes(U.exports_text(t10)))
        rows = U.read_cache_rows(os.path.join(self.w.cache, "us_district_exports.csv.gz"))
        # 24688 tenths = 2468.8 t -> 2469 t; 5 tenths = 0.5 t -> 1 t
        self.assertEqual(BPS.census_totals(rows, "corn"), {"01": 2469, "02": 1})
        self.assertEqual(BPS.cut_rows({"01": 2469, "02": 1}, 1000), [["01", 2.469], ["02", 0.001]])


class Destinations(Base):
    def test_to_has_an_entry_for_a_destination_of_a_lane_that_exists_with_a_weight(self):
        doc, _ = self.w.build()
        # CCC has weight (tonnage 0 row only), no lane; FFF has a lane and no code in the table; the area has weight and no ISO3
        self.assertEqual(sorted(doc["groups"]["corn"]["to"]), ["AAA", "BBB", "DDD", "EEE"])

    def test_a_destination_with_a_lane_and_no_weight_has_no_placeholder(self):
        doc, rep = self.w.build()
        self.assertNotIn("FFF", doc["groups"]["corn"]["to"])
        with_e, without = BPS.lane_coverage(doc, rep["groups"])
        self.assertIn("corn:USA-FFF", without)
        self.assertIn("corn:USA-AAA", with_e)

    def test_a_destination_with_weight_and_no_lane_is_in_all_and_not_in_to(self):
        doc, _ = self.w.build()
        self.assertNotIn("CCC", doc["groups"]["corn"]["to"])
        self.assertIn("02", [r[0] for r in doc["groups"]["corn"]["all"]])

    def test_an_area_is_in_all_and_in_no_destination(self):
        doc, rep = self.w.build()
        e = doc["groups"]["corn"]
        area_only = sums([r for r in CORN_ROWS if r[1] == "0005"], "corn")
        self.assertEqual(area_only, {"09": 400000})
        allv = dict(e["all"])
        self.assertIn("09", allv)
        for rows in e["to"].values():
            self.assertNotIn("09", [r[0] for r in rows])
        self.assertEqual(BPS.unmatched_codes(rep["rows"], rep["table"])[0][:2], ("0005", "An area"))

    def test_two_codes_of_one_country_are_added(self):
        doc, _ = self.w.build()
        self.assertEqual(dict(doc["groups"]["corn"]["to"]["EEE"])["07"], 750.0)

    def test_an_entry_of_a_lane_that_no_longer_exists_is_listed_by_the_builder(self):
        doc, rep = self.w.build()
        doc["groups"]["corn"]["to"]["ZZZ"] = [["01", 1.0]]
        self.assertEqual(BPS.stale_entries(doc, rep["groups"]), [("corn", "ZZZ")])
        self.assertEqual(BPS.stale_entries(self.w.build()[0], rep["groups"]), [])


class Ratio(Base):
    def ratio_of(self, main_mt):
        self.w.lane_file("corn", [lane("corn", "USA", "AAA", mt=main_mt)])
        doc, rep = self.w.build()
        return doc, rep

    def test_the_check_reports_the_ratio(self):
        doc, rep = self.ratio_of(11.0)
        total_kt = sum(sums(CORN_ROWS, "corn").values()) / 1000
        self.assertAlmostEqual(rep["ratio"]["corn"], total_kt / 11000)
        self.assertIn("ratio to the lanes", "\n".join(BPS.report_lines(doc, rep)))

    def test_a_group_inside_the_tolerance_is_built_at_both_ends(self):
        total = sum(sums(CORN_ROWS, "corn").values()) / 1_000_000
        for main in (total / BPS.RATIO_MAX, total / BPS.RATIO_MIN):
            doc, rep = self.ratio_of(main * 1.0000001 if main < total else main * 0.9999999)
            self.assertIn("corn", doc["groups"], main)

    def test_a_group_outside_the_tolerance_is_left_out_and_printed_with_its_ratio(self):
        total = sum(sums(CORN_ROWS, "corn").values()) / 1_000_000
        for main, ratio in ((total / 2.5, 2.5), (total / 0.4, 0.4)):
            doc, rep = self.ratio_of(main)
            self.assertNotIn("corn", doc["groups"])
            line = [s for s in rep["skipped"] if s.startswith("corn:")]
            self.assertEqual(len(line), 1)
            self.assertIn(f"{ratio:.2f}", line[0])

    def test_the_main_lanes_only_make_the_tonnage(self):
        self.w.lane_file("corn", [lane("corn", "USA", "AAA", mt=11.0), lane("corn", "USA", "BBB", mt=900.0, set_="more")])
        doc, rep = self.w.build()
        self.assertIn("corn", doc["groups"])

    def test_the_unit_of_a_lane_is_read(self):
        self.w.lane_file("corn", [lane("corn", "USA", "AAA", kt=11000.0)])
        doc, rep = self.w.build()
        self.assertIn("corn", doc["groups"])

    def test_a_group_with_no_tonnage_of_main_lanes_is_left_out(self):
        self.w.lane_file("corn", [lane("corn", "USA", "AAA", mt=2.0, set_="more")])
        doc, rep = self.w.build()
        self.assertNotIn("corn", doc["groups"])
        self.assertIn("n/a", [s for s in rep["skipped"] if s.startswith("corn:")][0])

    def test_the_constants_are_half_and_twice(self):
        self.assertEqual((BPS.RATIO_MIN, BPS.RATIO_MAX, BPS.MAX_ROWS), (0.5, 2.0, 6))


class Years(Base):
    def test_a_cache_after_the_lane_file_is_not_used(self):
        self.w.census(CORN_ROWS, year=2025)
        doc, rep = self.w.build()
        self.assertNotIn("corn", doc["groups"])
        self.assertTrue(any(s.startswith("corn: the Census cache is of 2025") for s in rep["skipped"]))

    def test_a_cache_before_the_lane_file_is_used_and_states_its_own_year(self):
        self.w.census(CORN_ROWS, year=2023)
        doc, _ = self.w.build()
        self.assertEqual(doc["groups"]["corn"]["y"], 2023)


class Sources(Base):
    def test_a_source_that_is_not_there_is_skipped_and_printed_not_an_error(self):
        self.w.lane_file("crude-oil", [lane("crude-oil", "USA", "AAA", mt=5.0)])
        self.w.lane_file("lng", [lane("lng", "USA", "AAA", mt=5.0)])
        self.w.lane_file("coal", [lane("coal", "USA", "AAA", mt=5.0)])
        doc, rep = self.w.build()
        self.assertEqual(sorted(doc["groups"]), ["corn"])
        text = "\n".join(BPS.report_lines(doc, rep))
        for word in ("crude-oil: pipeline/cache/us_crude_districts.json is not here", "lng: pipeline/cache/us_lng_doe.json is not here", "coal: "):
            self.assertIn(word, text)

    def test_no_census_cache_skips_the_census_groups_and_builds_the_others(self):
        for n in ("us_district_exports.csv.gz", "us_district_exports_meta.json"):
            os.remove(os.path.join(self.w.cache, n))
        self.w.lane_file("crude-oil", [lane("crude-oil", "USA", "AAA", mt=5.0)])
        self.w.crude([("01", 3_000_000), ("02", 1_000_000)])
        doc, rep = self.w.build()
        self.assertEqual(sorted(doc["groups"]), ["crude-oil"])
        self.assertTrue(any("the Census cache" in s and "is not here" in s for s in rep["skipped"]))

    def test_nothing_at_all_is_an_empty_document_not_an_error(self):
        shutil.rmtree(self.w.cache)
        os.makedirs(self.w.cache)
        with open(os.path.join(self.w.cache, "us_district_names.csv"), "w", encoding="utf-8") as f:
            f.write("code,name\n")
        doc, rep = self.w.build()
        self.assertEqual(doc["groups"], {})
        self.assertEqual(doc["places"], {})
        self.assertTrue(BPS.report_lines(doc, rep))

    def test_crude_oil_is_read_from_the_cache_in_thousand_barrels_all_destinations(self):
        self.w.lane_file("crude-oil", [lane("crude-oil", "USA", "AAA", mt=5.0), lane("crude-oil", "USA", "BBB", mt=4.0)])
        rows = [("01", 3_000_000), ("02", 1_000_000), ("03", 0), ("04", 500_000)]
        self.w.crude(rows)
        doc, rep = self.w.build()
        e = doc["groups"]["crude-oil"]
        self.assertEqual(e["all"], own_rows(dict(rows)))
        self.assertEqual((e["to"], e["basis"], e["inputs"], e["y"], e["kind"]), ({}, "barrels", ["census-exports"], 2024, "customs district"))
        with_e, without = BPS.lane_coverage(doc, rep["groups"])
        self.assertEqual(sorted(l for l in with_e if l.startswith("crude-oil:")), ["crude-oil:USA-AAA", "crude-oil:USA-BBB"])

    def test_crude_oil_of_a_year_after_the_lane_file_or_with_an_unnamed_district_is_skipped(self):
        self.w.lane_file("crude-oil", [lane("crude-oil", "USA", "AAA", mt=5.0)])
        self.w.crude([("01", 1)], y=2025)
        self.assertNotIn("crude-oil", self.w.build()[0]["groups"])
        self.w.crude([("77", 1)])
        doc, rep = self.w.build()
        self.assertNotIn("crude-oil", doc["groups"])
        self.assertTrue(any("without a name" in s for s in rep["skipped"]))

    def test_lng_is_read_by_terminal_and_by_destination_when_the_cache_is_there(self):
        self.w.lane_file("lng", [lane("lng", "USA", "AAA", mt=5.0), lane("lng", "USA", "BBB", mt=4.0)])
        terminals = {"t1": 700.0, "t2": 300.0, "t3": 0}
        dest = {"t1": {"AAA": 500.0, "BBB": 200.0}, "t2": {"AAA": 300.0, "ZZZ": 9.0}}
        self.w.lng(terminals, dest, {"t1": "Terminal one", "t2": "Terminal two", "t3": "Terminal three"})
        doc, _ = self.w.build()
        e = doc["groups"]["lng"]
        self.assertEqual(e["all"], [["t1", 700.0], ["t2", 300.0]])
        self.assertEqual(e["to"], {"AAA": [["t1", 500.0], ["t2", 300.0]], "BBB": [["t1", 200.0]]})
        self.assertEqual((e["kind"], e["inputs"]), ("terminal", ["doe-lng-exports"]))
        self.assertEqual(doc["places"]["t1"], "Terminal one")

    def test_an_lng_terminal_that_is_no_asset_skips_the_group(self):
        self.w.lane_file("lng", [lane("lng", "USA", "AAA", mt=5.0)])
        self.w.lng({"t1": 1.0}, {"t1": {"AAA": 1.0}}, {"other": "Other"})
        doc, rep = self.w.build()
        self.assertNotIn("lng", doc["groups"])
        self.assertTrue(any(s.startswith("lng: terminals that are no asset") for s in rep["skipped"]))


class Coal(Base):
    PORTS = [(2024, "Norfolk, VA", "", "metallurgical", 5_000_000), (2024, "Norfolk, VA", "", "thermal", 2_000_000),
             (2024, "Baltimore, MD", "", "thermal", 3_000_000), (2024, "Mobile, AL", "", "metallurgical", 1_000_000),
             (2024, "Norfolk, VA", "AAA", "metallurgical", 800_000), (2024, "Norfolk, VA", "AAA", "thermal", 100_000),
             (2024, "Baltimore, MD", "AAA", "thermal", 600_000), (2024, "Mobile, AL", "BBB", "metallurgical", 50_000),
             (2023, "Norfolk, VA", "", "metallurgical", 9_999_999), (2023, "Houston, TX", "", "thermal", 9_999_999)]

    def setUp(self):
        super().setUp()
        self.w.lane_file("coal", [lane("coal", "USA", "AAA", mt=11.0), lane("coal", "USA", "BBB", mt=0.1), lane("coal", "USA", "CCC", mt=0.1)])
        self.w.coal(self.PORTS)

    def test_the_entry_is_the_sum_of_the_cache_by_district_and_destination_both_kinds(self):
        doc, _ = self.w.build()
        e = doc["groups"]["coal"]
        by = defaultdict(int)
        to = defaultdict(lambda: defaultdict(int))
        for y, port, d, kind, t in self.PORTS:
            if y == 2024:
                (by if not d else to[d])[port] += t
        self.assertEqual(e["all"], own_rows(by))
        self.assertEqual(sorted(e["to"]), ["AAA", "BBB"])
        for iso in ("AAA", "BBB"):
            self.assertEqual(e["to"][iso], own_rows(to[iso]), iso)
        self.assertEqual(dict(e["all"])["Norfolk, VA"], 7000.0)

    def test_the_kind_added_is_both(self):
        doc, _ = self.w.build()
        self.assertEqual(dict(doc["groups"]["coal"]["to"]["AAA"])["Norfolk, VA"], 900.0)
        self.assertEqual(dict(doc["groups"]["coal"]["to"]["BBB"]), {"Mobile, AL": 50.0})

    def test_the_year_is_the_latest_not_after_the_lane_file(self):
        self.w.lane_file("coal", [lane("coal", "USA", "AAA", mt=11.0)], y=2023)
        doc, _ = self.w.build()
        self.assertEqual(doc["groups"]["coal"]["y"], 2023)
        self.assertEqual(dict(doc["groups"]["coal"]["all"]), {"Norfolk, VA": 9999.999, "Houston, TX": 9999.999})

    def test_no_year_up_to_the_lane_file_skips_the_group(self):
        self.w.lane_file("coal", [lane("coal", "USA", "AAA", mt=11.0)], y=2020)
        doc, rep = self.w.build()
        self.assertNotIn("coal", doc["groups"])
        self.assertTrue(any(s.startswith("coal: ") for s in rep["skipped"]))

    def test_the_key_of_a_place_is_the_name_the_source_gives_and_the_place_is_that_name(self):
        doc, _ = self.w.build()
        for k in ("Norfolk, VA", "Mobile, AL"):
            self.assertEqual(doc["places"][k], k)

    def test_the_basis_the_inputs_and_the_date_of_the_file(self):
        doc, _ = self.w.build()
        e = doc["groups"]["coal"]
        self.assertEqual((e["basis"], e["inputs"], e["read"], e["kind"]), ("tonnes", ["eia-coal"], "2026-10", "customs district"))

    def test_the_census_file_is_not_read_for_coal(self):
        rows = CORN_ROWS + [("coal", "0001", "01", 99_000_000)]
        self.w.census(rows)
        doc, _ = self.w.build()
        self.assertNotIn("01", dict(doc["groups"]["coal"]["all"]))
        self.assertNotIn("Boston", json.dumps(doc["groups"]["coal"]))

    def test_the_real_cache_coal_entry_adds_both_kinds(self):
        # the tracked cache of the EIA's coal: the kinds of the cache are the two the builder adds
        kinds = {k for _, _, _, _, k, _ in metcoal.load()["ports"]}
        self.assertEqual(kinds, set(BPS.COAL_KINDS))


class Source(Base):
    def test_s_is_atlas_on_every_object_and_no_object_has_the_source_id_of_the_census_file(self):
        self.w.lane_file("coal", [lane("coal", "USA", "AAA", mt=11.0)])
        self.w.coal(Coal.PORTS)
        self.w.lane_file("crude-oil", [lane("crude-oil", "USA", "AAA", mt=5.0)])
        self.w.crude([("01", 1_000_000)])
        doc, _ = self.w.build()
        self.assertEqual(sorted(doc["groups"]), ["coal", "corn", "crude-oil"])
        for g, e in doc["groups"].items():
            self.assertEqual(e["s"], "atlas", g)
        for o in walk(doc):
            self.assertNotIn(o.get("s"), ("census-exports", "eia-coal", "doe-lng-exports"))
        self.assertNotIn('"s":"census-exports"', json.dumps(doc, separators=(",", ":")))

    def test_the_inputs_name_the_registry_entries_of_the_original_data(self):
        reg = {s["id"] for s in load(os.path.join(ROOT, "data", "sources.json"))}
        # the LNG entry's id is registered with the cache of the DOE's file, which is not in every tree
        lng_cache = os.path.exists(os.path.join(CACHE, "us_lng_doe.json"))
        for const in (BPS.CENSUS, BPS.COAL, BPS.CRUDE) + ((BPS.LNG,) if lng_cache else ()):
            for i in const["inputs"]:
                self.assertIn(i, reg)
        self.assertEqual(BPS.CENSUS["inputs"], ["census-exports"])


class Written(Base):
    def test_the_bytes_the_same_on_a_second_run_with_sorted_keys_and_the_compact_separators(self):
        doc, _ = self.w.build()
        a, b = os.path.join(self._tmp.name, "a.json"), os.path.join(self._tmp.name, "b", "c.json")
        BPS.write(doc, a)
        BPS.write(self.w.build()[0], b)
        with open(a, "rb") as fa, open(b, "rb") as fb:
            self.assertEqual(fa.read(), fb.read())
        with open(a, encoding="utf-8") as f:
            text = f.read()
        self.assertEqual(text, json.dumps(json.loads(text), separators=(",", ":"), ensure_ascii=False, sort_keys=True))
        self.assertNotRegex(text, r'"\w+": ')

    def test_the_main_function_writes_the_tracked_path_and_prints_the_report(self):
        out = os.path.join(self._tmp.name, "o", "usa-load.json")
        saved = BPS.OUT
        BPS.OUT = out
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                BPS.main()
        finally:
            BPS.OUT = saved
        self.assertTrue(os.path.exists(out))
        self.assertIn("build_port_split: wrote", buf.getvalue())

    def test_the_report_counts_the_lanes_with_an_entry_and_without(self):
        doc, rep = self.w.build()
        text = "\n".join(BPS.report_lines(doc, rep))
        with_e, without = BPS.lane_coverage(doc, rep["groups"])
        self.assertIn(f"lanes of the United States: {len(with_e) + len(without)}, {len(with_e)} with an entry, {len(without)} without", text)
        self.assertIn("Census country codes with weight that no ISO3 matches", text)
        self.assertIn("entries of `to` whose lane no longer exists: none", text)


class Tracked(unittest.TestCase):
    """The file in the tree against the lane files, the Census cache and the EIA's cache: the rules of the validator recomputed in Python."""

    @classmethod
    def setUpClass(cls):
        cls.doc = load(TRACKED)
        cls.groups = BPS.lane_groups()
        cls.rows = U.read_cache_rows()
        cls.names = BPS.read_names(os.path.join(CACHE, "us_district_names.csv"))
        cls.meta = load(os.path.join(CACHE, "us_district_exports_meta.json"))
        cls.reg = {s["id"] for s in load(os.path.join(ROOT, "data", "sources.json"))}

    def all_rows(self, e):
        return [e["all"], *e["to"].values()]

    def test_the_top_level_keys_and_values(self):
        self.assertEqual(sorted(self.doc), ["groups", "note", "o", "places", "side"])
        self.assertEqual((self.doc["o"], self.doc["side"]), ("USA", "load"))
        self.assertEqual(self.doc["note"], BPS.NOTE)

    def test_every_group_is_a_lane_group_of_the_united_states_and_has_the_keys(self):
        self.assertTrue(self.doc["groups"])
        for g, e in self.doc["groups"].items():
            self.assertIn(g, self.groups, g)
            self.assertEqual(sorted(e), ["all", "basis", "inputs", "kind", "pacific", "read", "s", "to", "y"], g)
            self.assertEqual(set(e["pacific"]), set(e["to"]), g)
            self.assertIn(e["kind"], ("customs district", "terminal"))
            self.assertEqual(e["s"], "atlas")
            self.assertRegex(e["read"], r"^\d{4}-\d{2}$")
            self.assertIsInstance(e["y"], int)
            self.assertLessEqual(e["y"], self.groups[g]["y"], g)
            self.assertTrue(e["inputs"] and set(e["inputs"]) <= self.reg, g)

    def test_the_rows_are_sorted_cut_and_positive(self):
        for g, e in self.doc["groups"].items():
            for rows in self.all_rows(e):
                self.assertTrue(rows, g)
                places = [r for r in rows if r[0] != "*"]
                self.assertLessEqual(len(places), 6)
                self.assertEqual([r[1] for r in places], sorted((r[1] for r in places), reverse=True))
                self.assertEqual(len({r[0] for r in rows}), len(rows))
                if "*" in [r[0] for r in rows]:
                    self.assertEqual(rows[-1][0], "*")
                    self.assertEqual(len(places), 6)
                for r in rows:
                    self.assertEqual(len(r), 2)
                    self.assertGreater(r[1], 0)

    def test_every_place_is_named_and_no_place_is_unused(self):
        used = {r[0] for e in self.doc["groups"].values() for rows in self.all_rows(e) for r in rows if r[0] != "*"}
        self.assertEqual(set(self.doc["places"]), used)

    def test_to_has_only_destinations_of_lanes_that_exist(self):
        for g, e in self.doc["groups"].items():
            self.assertTrue(set(e["to"]) <= set(self.groups[g]["dest"]), g)
        self.assertEqual(BPS.stale_entries(self.doc, self.groups), [])

    def test_the_census_groups_equal_the_sums_of_the_cache(self):
        table = census_countries.read()
        built = [g for g in U.SCHEDULE_B if g in self.doc["groups"]]
        self.assertTrue(built)
        for g in built:
            e = self.doc["groups"][g]
            self.assertEqual(e["y"], self.meta["year"])
            self.assertEqual(e["all"], own_rows({d: (t + 5) // 10 for d, t in sums(self.rows, g).items()}), g)
            for iso, rows in e["to"].items():
                codes = set(census_countries.codes_of(iso, table))
                by = {d: (t + 5) // 10 for d, t in sums(self.rows, g, codes).items()}
                self.assertEqual(rows, own_rows(by), (g, iso))
                self.assertAlmostEqual(e["pacific"][iso], sum(t for d, t in by.items() if self.names[d][-4:] in (", AK", ", CA", ", HI", ", OR", ", WA")) / 1000, places=3, msg=(g, iso))
            for d in {r[0] for r in e["all"] if r[0] != "*"}:
                self.assertEqual(self.doc["places"][d], self.names[d])

    def test_the_census_groups_have_a_weight_within_the_tolerance_of_their_lanes(self):
        for g in U.SCHEDULE_B:
            if g in self.doc["groups"]:
                total = sum((t + 5) // 10 for t in sums(self.rows, g).values()) / 1000
                ratio = total / self.groups[g]["main_kt"]
                self.assertTrue(BPS.RATIO_MIN <= ratio <= BPS.RATIO_MAX, (g, ratio))

    def test_the_coal_entry_equals_the_sums_of_the_cache_of_both_kinds(self):
        e = self.doc["groups"]["coal"]
        y = e["y"]
        self.assertEqual(y, max(x for x in metcoal.meta("eia-coal")["years"] if x <= self.groups["coal"]["y"]))
        by = defaultdict(int)
        to = defaultdict(lambda: defaultdict(int))
        with open(os.path.join(CACHE, "metcoal_ports.csv"), encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r["src"] == "eia-coal" and int(r["year"]) == y:
                    (to[r["d"]] if r["d"] else by)[r["port"]] += int(r["tonnes"])
        self.assertEqual(e["all"], own_rows(by))
        for iso, rows in e["to"].items():
            self.assertEqual(rows, own_rows(to[iso]), iso)
        self.assertEqual(sorted(e["to"]), sorted(d for d in self.groups["coal"]["dest"] if sum(to[d].values()) > 0))

    def test_the_groups_that_have_no_source_here_are_absent_and_say_so(self):
        for g, cache in (("crude-oil", "us_crude_districts.json"), ("lng", "us_lng_doe.json")):
            if not os.path.exists(os.path.join(CACHE, cache)):
                self.assertNotIn(g, self.doc["groups"])

    def test_the_groups_the_census_table_does_not_name_are_not_built_from_the_census_file(self):
        for g, e in self.doc["groups"].items():
            if g not in U.SCHEDULE_B:
                self.assertNotEqual(e["inputs"], ["census-exports"] if g == "coal" else None)
        self.assertNotIn("coal", U.SCHEDULE_B)
        self.assertNotIn("crude-oil", U.SCHEDULE_B)
        self.assertNotIn("lng", U.SCHEDULE_B)

    def test_the_file_is_what_the_builder_writes_now(self):
        doc, _ = BPS.build()
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp)
        out = os.path.join(tmp, "o.json")
        BPS.write(doc, out)
        with open(out, "rb") as a, open(TRACKED, "rb") as b:
            self.assertEqual(a.read(), b.read())

    def test_no_object_has_the_source_id_of_the_census_file_and_no_value_in_dollars(self):
        for o in walk(self.doc):
            self.assertNotEqual(o.get("s"), "census-exports")
            for k in o:
                self.assertNotRegex(k.lower(), r"usd|dollar|container|value")
        with open(TRACKED, encoding="utf-8") as f:
            self.assertNotIn('"s":"census-exports"', f.read())

    def test_the_report_of_the_real_build_has_no_lane_entry_that_is_stale(self):
        doc, rep = BPS.build()
        self.assertTrue(any(l.endswith("none") for l in BPS.report_lines(doc, rep) if "no longer exists" in l))


class WithoutRaw(unittest.TestCase):
    def test_the_builder_reads_tracked_files_only(self):
        with open(os.path.join(ROOT, "pipeline", "freight", "build_port_split.py"), encoding="utf-8") as f:
            src = f.read()
        self.assertNotRegex(src, r"""["']raw["']""")
        self.assertNotIn("raw/", src.replace("(no raw/)", ""))

    def test_the_builder_runs_in_a_copy_of_the_tree_without_the_link_and_writes_the_same_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            for rel in ("pipeline/freight", "pipeline/trade"):
                os.makedirs(os.path.join(tmp, rel))
            shutil.copy(os.path.join(ROOT, "pipeline", "freight", "build_port_split.py"), os.path.join(tmp, "pipeline", "freight"))
            for p in glob.glob(os.path.join(ROOT, "pipeline", "trade", "*.py")):
                shutil.copy(p, os.path.join(tmp, "pipeline", "trade"))
            os.makedirs(os.path.join(tmp, "pipeline", "cache"))
            names = ["us_district_exports.csv.gz", "us_district_names.csv", "us_district_exports_meta.json", "census_country_iso.csv",
                     "metcoal_pairs.csv", "metcoal_ports.csv", "metcoal_meta.json", "us_crude_districts.json", "us_lng_doe.json"]
            for n in names:
                if os.path.exists(os.path.join(CACHE, n)):
                    shutil.copy(os.path.join(CACHE, n), os.path.join(tmp, "pipeline", "cache", n))
            shutil.copytree(LANES, os.path.join(tmp, "data", "freight", "lanes"))
            os.makedirs(os.path.join(tmp, "data", "infrastructure"))
            if os.path.exists(os.path.join(ROOT, "data", "infrastructure", "lng.geojson")):
                shutil.copy(os.path.join(ROOT, "data", "infrastructure", "lng.geojson"), os.path.join(tmp, "data", "infrastructure"))
            self.assertFalse(os.path.exists(os.path.join(tmp, "raw")))
            r = subprocess.run([sys.executable, "-I", os.path.join(tmp, "pipeline", "freight", "build_port_split.py")], capture_output=True, text=True, cwd=tmp)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("build_port_split: wrote data/freight/port-split/usa-load.json", r.stdout)
            with open(os.path.join(tmp, "data", "freight", "port-split", "usa-load.json"), "rb") as a, open(TRACKED, "rb") as b:
                self.assertEqual(a.read(), b.read())
            # a second run changes no byte
            made = os.path.join(tmp, "data", "freight", "port-split", "usa-load.json")
            first = read_bytes(made)
            subprocess.run([sys.executable, "-I", os.path.join(tmp, "pipeline", "freight", "build_port_split.py")], capture_output=True, text=True, cwd=tmp, check=True)
            self.assertEqual(first, read_bytes(made))


def registry_strings():
    """{(id, field): text} of the two entries that the release changed, read from the text of build_commodities.py by the ast (not by running the builder)."""
    path = os.path.join(ROOT, "pipeline", "commodities", "build_commodities.py")
    with open(path, encoding="utf-8") as f:
        tree = ast.parse(f.read())
    fn = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "update_sources")
    # a text may stand in `fixes` as the name of a constant of the module (CENSUS_USE, CENSUS_ACCESS): it is read from its assignment, which is one string
    consts = {t.id: n.value.value for n in tree.body if isinstance(n, ast.Assign) and isinstance(n.value, ast.Constant) and isinstance(n.value.value, str)
              for t in n.targets if isinstance(t, ast.Name)}
    text_of = lambda v: v.value if isinstance(v, ast.Constant) else (consts[v.id] if isinstance(v, ast.Name) and v.id in consts else None)  # noqa: E731
    out = {}
    for n in ast.walk(fn):
        if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "fixes" for t in n.targets) and isinstance(n.value, ast.Dict):
            for k, v in zip(n.value.keys, n.value.values):
                if isinstance(k, ast.Constant) and k.value == "census-exports":
                    for kk, vv in zip(v.keys, v.values):
                        if isinstance(kk, ast.Constant) and kk.value in ("use", "access") and text_of(vv) is not None:
                            out[("census-exports", kk.value)] = text_of(vv)
        if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "new" for t in n.targets) and isinstance(n.value, ast.List):
            for d in n.value.elts:
                if isinstance(d, ast.Dict):
                    keys = {k.value: v for k, v in zip(d.keys, d.values) if isinstance(k, ast.Constant)}
                    if isinstance(keys.get("id"), ast.Constant) and keys["id"].value == "eia-coal":
                        out[("eia-coal", "use")] = keys["use"].value
    return out


class Registry(unittest.TestCase):
    def test_the_strings_of_build_commodities_are_the_strings_of_the_registry(self):
        found = registry_strings()
        self.assertEqual(sorted(found), [("census-exports", "access"), ("census-exports", "use"), ("eia-coal", "use")])
        reg = {s["id"]: s for s in load(os.path.join(ROOT, "data", "sources.json"))}
        for (i, k), text in found.items():
            self.assertEqual(reg[i][k], text, (i, k))

    def test_the_strings_say_what_the_release_does(self):
        reg = {s["id"]: s for s in load(os.path.join(ROOT, "data", "sources.json"))}
        c = reg["census-exports"]
        self.assertIn("pipeline/trade/us_districts.py", c["access"])
        self.assertIn("no row of the file is kept", c["access"])
        self.assertIn("customs district", c["use"])
        self.assertIn("computed by the atlas", c["use"])
        for g in U.SCHEDULE_B:
            self.assertIn(g.replace("-", " ").replace("soymeal", "soybean meal").replace("refined products", "refined products").replace("lpg", "LPG"), c["use"], g)
        self.assertIn("customs districts of export", reg["eia-coal"]["use"])

    def test_the_licence_text_of_the_census_file_names_the_estimate_and_publishes_no_row(self):
        lic = {s["id"]: s for s in load(os.path.join(ROOT, "data", "sources.json"))}["census-exports"]["licence"]
        self.assertIn("Public-Use Statement", lic)
        self.assertIn("offers none for download", lic)

    def test_the_registry_text_and_the_notice_and_data_sources_agree_on_the_use_text(self):
        reg = {s["id"]: s for s in load(os.path.join(ROOT, "data", "sources.json"))}
        with open(os.path.join(ROOT, "DATA_SOURCES.md"), encoding="utf-8") as f:
            text = f.read()
        self.assertIn(reg["census-exports"]["use"].replace("|", "\\|"), text)


class Docs(unittest.TestCase):
    def test_methodology_states_the_constants_of_the_builder(self):
        with open(os.path.join(ROOT, "METHODOLOGY.md"), encoding="utf-8") as f:
            text = f.read()
        head = "### Ports of loading and discharge from official statistics"
        self.assertEqual(text.count(head), 1)
        section = text[text.index(head):]
        section = section[:section.find("\n### ", 10)] if "\n### " in section[10:] else section
        self.assertIn(f"between {BPS.RATIO_MIN} and {BPS.RATIO_MAX} times", section)
        self.assertIn("at most six places", section)
        self.assertEqual(BPS.MAX_ROWS, 6)
        for g in U.SCHEDULE_B:
            self.assertIn(g.replace("-", " ").replace("soymeal", "soybean meal").replace("lpg", "LPG"), section, g)

    def test_the_method_text_names_the_kinds_and_the_bases_that_the_published_file_holds(self):
        """Mutation: put back "(for LNG, "Terminals of loading")", "of the volume for LNG" or "LNG from the Department of Energy's file by terminal and destination,
        in MMcf" in the method text while no group of the file has the kind `terminal` or the basis `volume`. Everything is read from the served file: the bases and
        the kinds that the file holds, and the words of A8 and of the paragraph "The block on the pages" that say which the pages show."""
        with open(TRACKED, encoding="utf-8") as f:
            groups = json.load(f)["groups"]
        kinds, bases = {g["kind"] for g in groups.values()}, {g["basis"] for g in groups.values()}
        with open(os.path.join(ROOT, "METHODOLOGY.md"), encoding="utf-8") as f:
            text = f.read()
        a8 = " ".join(text[text.index("- **A8."):text.index("- **A9.")].split())
        start = text.index("**The block on the pages.**")
        block = " ".join(text[start:text.index("\n\n", start)].split())
        # every basis that the method text says the pages show is the basis of at least one group of the file
        said = {"vessel shipping weight": "vessel shipping weight", "tonnes": "tonnes", "barrels": "barrels", "volume": "volume", "MMcf": "MMcf"}
        for word, basis in said.items():
            if word in a8 or word in block:
                self.assertIn(basis, bases, f"the method text says the pages show a basis '{basis}' that no group of the file has")
        for basis in bases:  # and every basis of the file is named in the paragraph of the block
            self.assertIn(basis, block, basis)
        # the number of bases is counted from the file, never typed
        words = ["none", "one", "two", "three", "four", "five", "six", "seven", "eight"]
        self.assertIn(f"**A8. {words[len(bases)].capitalize()} bases.**", a8)
        self.assertIn(f"the {words[len(bases)]} bases are named in the line", block)
        # a kind or a title for terminals only where a group has the kind `terminal`
        if "terminal" not in kinds:
            self.assertNotIn("Terminals of loading", block)
            self.assertNotIn("Terminals", block)
            self.assertNotIn("LNG", block)
            self.assertNotIn("Department of Energy", a8)
            self.assertNotIn("MMcf", a8)
            self.assertIn("a cache that is not in the repository", a8)

    def test_the_module_says_where_it_runs_and_what_it_reads(self):
        self.assertIn("release step, not a job", BPS.__doc__)
        self.assertIn("tracked files only", BPS.__doc__)

    def test_the_updating_guide_names_the_two_commands(self):
        with open(os.path.join(ROOT, "docs", "UPDATING.md"), encoding="utf-8") as f:
            text = f.read()
        self.assertIn("pipeline/trade/us_districts.py", text)
        self.assertIn("pipeline/freight/build_port_split.py", text)


if __name__ == "__main__":
    unittest.main()
