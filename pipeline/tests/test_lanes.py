"""Data tests of the trade-engine plan for package E5-lanes: lane selection (S01 to S08), the pairs table (P01 to
P08), and the lane form of the mode (M01, M03, M04, M08), gateway (G01 to G10), customs (D04, D08, D09, D12, D14)
and caveat (V01, V03) tests. They read the files written by pipeline/freight/build_lanes.py.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_*.py"
Each test is skipped when the files of the build are absent (a tree on which build_lanes.py has not run yet).
"""
import gzip
import importlib
import json
import math
import os
import sys
import unittest
from collections import defaultdict

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
for sub in ("freight", "trade", "geo", "commodities"):
    p = os.path.join(ROOT, "pipeline", sub)
    if p not in sys.path:
        sys.path.insert(0, p)

LANES = os.path.join(ROOT, "data", "freight", "lanes")
PAIRS = os.path.join(ROOT, "data", "freight", "pairs")
YEAR = 2024
FOOD = ("wheat", "corn", "soybeans", "soymeal", "rice", "sugar", "rapeseed", "palm-oil", "soyoil", "potash", "urea",
        "dap", "phosphate-rock")
FLOOR = {"coffee": 0.02, "cocoa": 0.02, "cotton": 0.02, "nickel-int": 0.02, "copper-refined": 0.02, "zinc-ore": 0.02,
         "aluminium": 0.03, "soyoil": 0.03, "lead-ore": 0.02, "lead-metal": 0.01, "zinc-metal": 0.015,
         "tin-metal": 0.001, "tin-ore": 0.002, "cobalt": 0.002, "lithium": 0.005, "rare-earths": 0.002,  # L1: minor metals
         "potassium-sulphate": 0.01, "ammonium-nitrate": 0.02,  # NC1: the groups whose default floor left their main set under the coverage floor
         "ammonium-nitrate-limestone": 0.02,  # FNCB: 62% of its seaborne tonnes at the default floor
         "sunflower-seed": 0.01, "rapeseed-oil": 0.01,  # NC2: the same, for two groups of the grains and oilseeds
         "ferro-manganese": 0.02, "silico-manganese": 0.02, "ferro-silicon": 0.005}  # NC3: the same, for three ferro-alloys
BUILT = os.path.isdir(PAIRS) and os.path.exists(os.path.join(ROOT, "data", "freight", "caveats.json"))
need_build = unittest.skipUnless(BUILT, "build_lanes.py has not written the pairs files yet")

_cache = {}


def load_json(path):
    if path not in _cache:
        with open(path, encoding="utf-8") as f:
            _cache[path] = json.load(f)
    return _cache[path]


def lane_file(group):
    return load_json(os.path.join(LANES, group + ".json"))


def pairs_file(group):
    return load_json(os.path.join(PAIRS, group + ".json"))


def groups():
    return sorted(f[:-5] for f in os.listdir(LANES) if f.endswith(".json"))


def lane(lid):
    group = lid.split(":")[0]
    for ln in lane_file(group)["lanes"]:
        if ln["id"] == lid:
            return ln
    return None


def main_lanes(group):
    return [ln for ln in lane_file(group)["lanes"] if ln["set"] == "main"]


def row(group, o, d):
    p = pairs_file(group)
    c = p["cols"]
    for r in p["rows"]:
        if r[0] == o and r[1] == d:
            return dict(zip(c, r))
    return None


def mask_gates(p, mask):
    return {g for i, g in enumerate(p["gates"]) if mask >> i & 1}


def seaborne(group, year=YEAR):
    """In the unit of the lane file: a group under 1 Mt a year is published in kt (review GL1.9)."""
    f = lane_file(group)
    return f["seaborne"][f["years"].index(year)]


def hist(ln, year):
    f = lane_file(ln["p"])
    return ln["hist"][f["years"].index(year)]


def gc_km(a, b):
    p = math.pi / 180
    return 6371 * 2 * math.asin(math.sqrt(math.sin((b[1] - a[1]) * p / 2) ** 2
                                          + math.cos(a[1] * p) * math.cos(b[1] * p) * math.sin((b[0] - a[0]) * p / 2) ** 2))


@need_build
class Selection(unittest.TestCase):
    def test_S01_coverage_per_group(self):
        want = {"crude-oil": 0.78, "refined-products": 0.58, "steel": 0.65, "wheat": 0.78, "lng": 0.88, "lpg": 0.87,
                "coal": 0.93, "iron-ore": 0.93, "urea": 0.79, "rice": 0.73, "corn": 0.89, "soybeans": 0.93, "dap": 0.83,
                # package L1: unwrought tin is spread over hundreds of parcels of a few hundred tonnes (59.6% in 2024); package
                # FL1 leaves the pairs drawn from the wrong coast of a country not routed (Spain to Belgium, Valencia to Antwerp):
                # 56.9% for unwrought tin and 62.8% for unwrought zinc in 2024
                "tin-metal": 0.56, "zinc-metal": 0.62}
        low = {}
        for g in groups():
            f = lane_file(g)
            cov = f["coverage"]["share"]
            s = sum(ln["flow"]["v"] for ln in main_lanes(g) if ln.get("mode") != "mixed") / seaborne(g)
            # the seaborne total of the file is printed with two decimals: on a group of 1.3 Mt the rounding alone moves the share by 0.003
            self.assertAlmostEqual(cov, s, delta=max(0.002, 0.006 / seaborne(g)), msg=g)
            if cov < want.get(g, 0.63):
                low[g] = round(cov, 3)
        self.assertEqual(low, {}, "groups below their coverage floor")

    def test_S02_coverage_all_groups(self):
        on = sum(ln["flow"]["v"] for g in groups() for ln in main_lanes(g) if ln.get("mode") != "mixed")
        tot = sum(seaborne(g) for g in groups())
        self.assertGreaterEqual(on / tot, 0.83)

    def test_S03_floor(self):
        under = [ln["id"] for g in groups() for ln in main_lanes(g) if ln["flow"]["v"] < FLOOR.get(g, 0.05) - 1e-9]
        self.assertEqual(under, [])

    def test_S04_large_pairs_in_main_set(self):
        want = [("crude-oil:USA-GBR", 16.94), ("crude-oil:SAU-TWN", 14.40), ("crude-oil:KAZ-ITA", 15.38),
                ("crude-oil:COL-PAN", 8.11), ("refined-products:RUS-BRA", 9.10), ("refined-products:IND-NLD", 8.33),
                ("refined-products:MYS-CHN", 8.26), ("refined-products:ITA-GIB", 3.84), ("lng:USA-IND", 4.72),
                ("lng:USA-DEU", 3.20), ("lng:RUS-CHN", 8.28), ("urea:OMN-BRA", 1.61), ("urea:NGA-BRA", 1.59),
                ("iron-ore:BRA-OMN", 12.41), ("iron-ore:AUS-IDN", 9.82), ("iron-ore:IND-CHN", 35.24),
                ("wheat:ROU-SAU", 2.40), ("steel:CHN-ARE", 4.74), ("coal:USA-CHN", 12.09), ("coal:CAN-CHN", 9.53),
                ("coal:MOZ-IND", 8.03)]
        missing = []
        for lid, v in want:
            ln = lane(lid)
            if not ln or ln["set"] != "main":
                missing.append(lid)
                continue
            self.assertAlmostEqual(ln["flow"]["v"], v, delta=0.01, msg=lid)
        self.assertEqual(missing, [])
        # potash UZB-BRA: only when a transit port is sourced for Uzbekistan
        import ports
        if "UZB" in ports.TRANSIT:
            self.assertIsNotNone(lane("potash:UZB-BRA"))

    def test_S05_no_zero_lane(self):
        self.assertIsNone(lane("soybeans:PRY-CYM"))
        zero = [ln["id"] for g in groups() for ln in main_lanes(g) if ln["flow"]["v"] <= 0]
        self.assertEqual(zero, [])

    def test_S06_main_lanes_plus_rest_equal_seaborne(self):
        for g in groups():
            f = lane_file(g)
            s = sum(ln["flow"]["v"] for ln in main_lanes(g) if ln.get("mode") != "mixed") + sum(r["v"] for r in f["rest"])
            self.assertAlmostEqual(s, seaborne(g), delta=max(0.005 * seaborne(g), 0.01), msg=g)
            for r in f["rest"]:
                self.assertIn(set(r), ({"o", "v", "n"}, {"o", "v", "n", "est"}))
                if "est" in r:  # Mt of the remainder estimated by the atlas (review GE5, finding 2)
                    self.assertTrue(0 < r["est"] <= r["v"] + (1 if f["unit"] == "kt" else 0.001), (g, r))  # 1 kt in either unit

    def test_S07_ids_sets_caps(self):
        import build_lanes as BL
        for g in groups():
            ls = lane_file(g)["lanes"]
            ids = [ln["id"] for ln in ls]
            self.assertEqual(len(ids), len(set(ids)), g)
            self.assertTrue(all(ln["set"] in ("main", "history") for ln in ls), g)
            # the cap, or the lanes of the last release when they are more (a released lane stays whatever the cap: build_lanes.select_main)
            sea = [ln for ln in main_lanes(g) if ln.get("mode") != "mixed"]
            kept = [ln for ln in sea if ln["id"].split(":", 1)[1] in BL.released_main_lanes(g)]
            self.assertLessEqual(len(sea), max(BL.CAP[g], len(kept)), g)
            self.assertLessEqual(len(ls), max(BL.CAP[g], len(kept)) + 80, g)

    def test_S07b_every_main_lane_of_the_last_release_is_still_main(self):
        """B3: a released main lane stays in the main set while its pair is a routed seaborne pair at or above the floor, whatever the cap (the pair
        that moved from the mixed lanes to the sea lanes had pushed lpg:QAT-PHL out of the 80 of the LPG cap)."""
        import build_lanes as BL
        import eu_sea
        ENDED_SINCE_RELEASE = {  # {lane id: why its pair no longer qualifies}
            "refined-products:SGP-MYS": "the pages read in December 2026 name Pengerang, across the strait from Singapore: a route under 50 nm is not drawn",
            "silico-manganese:NOR-ESP": "the port read for Norway is Kvinesdal, and the general port of Spain is on its other coast: not routed (COAST_CHECK)",
        }

        def ended_by_the_port_statistics(g, o, d):
            """Release 23: between two mainland countries of the EU the mode is read in Eurostat's port statistics. The pair went overland, its mode is not known,
            or its part by sea is under the floor of the group."""
            if not eu_sea.applies(o, d):
                return False
            r = row(g, o, d)
            return r["m"] in (3, 4) or (r["m"] == 0 and r["kt"] / 1e3 < FLOOR.get(g, 0.05) and any(x[:2] == [o, d] for x in pairs_file(g).get("rest", [])))

        n = ended = 0
        for g in groups():
            ids = {ln["id"] for ln in main_lanes(g)}
            for od in BL.released_main_lanes(g):
                n += 1
                if f"{g}:{od}" in ENDED_SINCE_RELEASE:
                    self.assertNotIn(f"{g}:{od}", ids, "a lane that is drawn again leaves the list")
                elif f"{g}:{od}" not in ids:
                    self.assertTrue(ended_by_the_port_statistics(g, *od.split("-")), f"{g}:{od}")
                    ended += 1
        self.assertGreater(n, 3000)
        self.assertLess(ended, 0.04 * n, "the port statistics of the EU end a small part of the lanes")
        self.assertIn("lpg:QAT-PHL", {ln["id"] for ln in main_lanes("lpg")})

    def test_S07c_select_main(self):
        import build_lanes as BL
        pairs = [("A", "B"), ("A", "C"), ("A", "D"), ("A", "E")]  # largest first
        self.assertEqual(BL.select_main(pairs, set(), 2), [("A", "B"), ("A", "C")])
        self.assertEqual(BL.select_main(pairs, {"A-E"}, 2), [("A", "E"), ("A", "B")], "the released pair first, the cap counts it")
        self.assertEqual(BL.select_main(pairs, {"A-D", "A-E"}, 2), [("A", "D"), ("A", "E")], "two released pairs fill the cap")
        self.assertEqual(BL.select_main(pairs, {"A-C", "A-D", "A-E"}, 2), [("A", "C"), ("A", "D"), ("A", "E")], "more released than the cap: all stay, no new pair")
        self.assertEqual(BL.select_main(pairs, {"Z-Z"}, 2), [("A", "B"), ("A", "C")], "a released pair that is no longer a pair is not a lane")

    def test_S08_totals(self):
        main = sum(1 for g in groups() for ln in main_lanes(g) if ln.get("mode") != "mixed")
        hist_ = sum(1 for g in groups() for ln in lane_file(g)["lanes"] if ln["set"] == "history")
        mixed = sum(1 for g in groups() for ln in main_lanes(g) if ln.get("mode") == "mixed")
        print(f"\nS08: main seaborne lanes {main}, history-only {hist_}, mixed {mixed}")
        # package L1 added eight groups of minor metals (225 main, 90 history-only and 2 mixed lanes in its build) and
        # made Belarusian potash to China a mixed pair: 2,400 / 182 / 35 before, 2,629 / 276 / 38 after
        # package NC1 added ten groups of fertilisers and sulphur: 3,001 / 387 / 42
        # package NC2 added eight groups of grains, oilseeds and pulses: 3,317 / 469 / 57
        self.assertTrue(3500 <= main <= 3800, main)  # 3,317 before the nine groups of metal bulks of package NC3 (A-010)
        self.assertTrue(520 <= hist_ <= 640, hist_)  # 469 before the nine groups of metal bulks of package NC3 (A-010)
        self.assertTrue(45 <= mixed <= 65, mixed)  # 57 until the port statistics of the EU split the pairs between two mainland countries (release 23), then 48


@need_build
class Pairs(unittest.TestCase):
    def test_P01_one_row_per_pair(self):
        sys.path.insert(0, os.path.join(ROOT, "pipeline", "tests"))
        import test_modes
        df = test_modes.frame()
        y = df[df.year == YEAR]
        n = 0
        for g in groups():
            p = pairs_file(g)
            keys = [(r[0], r[1]) for r in p["rows"]]
            self.assertEqual(len(keys), len(set(keys)), g)
            self.assertEqual(set(keys), set(zip(y[y.group == g].o, y[y.group == g].d)), g)
            n += len(keys)
        print(f"\nP01: {n} rows")
        # 34 groups since the ferro-nickel and spodumene groups were added (23,739 rows with the first 32); 42 groups
        # since package L1 added the minor metals (23,853 rows with 34 groups, 25,849 with 42, 25,847 once cleaning rule 9 dropped two lithium pairs)
        # 52 groups since package NC1 added the fertilisers and sulphur (29,135 rows)
        # 60 groups since package NC2 added the grains, oilseeds and pulses (32,475 rows)
        # 35,456 rows with the nine groups of metal bulks of package NC3 (A-010); 36,075 with the two fertiliser groups of package FNCB (619 pairs)
        self.assertTrue(35900 <= n <= 36300, n)

    def test_P02_seaborne_rows_routed(self):
        for g, o, d, kt, m in (("coal", "USA", "CHN", 12092, None), ("coal", "CAN", "CHN", 9529, None),
                               ("coal", "MOZ", "IND", 8026, None), ("crude-oil", "USA", "CHN", 10598, None),
                               ("refined-products", "IND", "NLD", 8331, None), ("lng", "USA", "DEU", 3205, None),
                               ("crude-oil", "KAZ", "ITA", 15377, 1)):
            r = row(g, o, d)
            self.assertIsNotNone(r, (g, o, d))
            self.assertIn(r["m"], (0, 1))
            if m is not None:
                self.assertEqual(r["m"], m)
            self.assertGreater(r["nm"], 0)
            self.assertGreaterEqual(r["cls"], 0)
            self.assertAlmostEqual(r["kt"], kt, delta=50, msg=(g, o, d))

    def test_P03_mixed_and_land_rows(self):
        r = row("coal", "RUS", "CHN")
        self.assertEqual(r["m"], 2)
        self.assertAlmostEqual(r["kt"], 95074, delta=50)
        r = row("coal", "MNG", "CHN")
        self.assertEqual((r["m"], r["nm"], r["load"]), (3, 0, -1))
        self.assertAlmostEqual(r["kt"], 82911, delta=50)

    def test_P04_seaborne_sum(self):
        for g in groups():
            p = pairs_file(g)
            s = sum(r[2] for r in p["rows"] if r[3] in (0, 1))
            self.assertAlmostEqual(s, p["seaborne"], delta=max(0.001 * p["seaborne"], 2), msg=g)
            self.assertAlmostEqual(p["seaborne"] / 1e3, seaborne(g) / (1e3 if lane_file(g)["unit"] == "kt" else 1), delta=0.01, msg=g)

    def test_P05_size(self):
        raw = gz = big = 0
        for g in groups():
            with open(os.path.join(PAIRS, g + ".json"), "rb") as f:
                b = f.read()
            raw += len(b)
            gz += len(gzip.compress(b, 9))
            big = max(big, len(b))
        print(f"\nP05: pairs folder {raw / 1024:.0f} KB raw, {gz / 1024:.0f} KB gzip, largest file {big / 1024:.0f} KB")
        # 1.5 MB before package NC2 added eight groups (1.6 MB with them); 1.75 MB with the overland part of the EU's pairs and its source; 1.79 MB with the ports of the smaller
        # trades, 1.81 MB with the sentences on the pairs that check K15 finds counted twice. No page loads the folder: it reads one file, whose limit is the next line
        self.assertLessEqual(raw, 1.85 * 1024 * 1024)
        self.assertLessEqual(big, 230 * 1024)
        self.assertLessEqual(gz, 640 * 1024)  # 380 KB before package L1 added eight groups (406 KB with them), 466 KB with the ten groups of package NC1, 519 KB with the eight of NC2, 570 KB with the nine of NC3

    def test_P06_indexes_and_masks(self):
        cps = {c["id"] for c in load_json(os.path.join(ROOT, "data", "freight", "chokepoints.json"))}
        for g in groups():
            p = pairs_file(g)
            self.assertLessEqual(len(p["gates"]), 31)
            self.assertTrue(set(p["gates"]) <= cps, set(p["gates"]) - cps)
            self.assertEqual(p["cols"], ["o", "d", "kt", "m", "load", "dis", "nm", "cls", "via", "alt", "f"])
            n, nc, top = len(p["ports"]), len(p["classes"]), 2 ** len(p["gates"])
            for r in p["rows"]:
                self.assertTrue(-1 <= r[4] < n and -1 <= r[5] < n and -1 <= r[7] < nc, r)
                self.assertTrue(0 <= r[8] < top and 0 <= r[9] < top, r)
                self.assertIn(r[3], (0, 1, 2, 3, 4), r)
                if r[3] in (3, 4):  # overland, or sea or land not known (two mainland countries of the EU): no port and no route
                    self.assertEqual((r[4], r[5], r[6]), (-1, -1, 0), r)
                self.assertEqual(r[8] & r[9], 0, r)

    def test_P07_main_lanes_match_their_rows(self):
        for g in groups():
            p = pairs_file(g)
            for ln in main_lanes(g):
                r = row(g, ln["o"], ln["d"])
                self.assertIsNotNone(r, ln["id"])
                self.assertTrue(r["f"] & 4, ln["id"])
                # rows of 1 Mt or more are whole kt, lane flows are rounded to 1 kt: they agree within 1 kt
                self.assertAlmostEqual(r["kt"] / 1e3, ln["flow"]["v"] / (1e3 if ln["flow"]["u"] == "kt" else 1), delta=0.0011, msg=ln["id"])
                self.assertEqual(r["nm"], ln["distanceNm"], ln["id"])
                self.assertEqual(mask_gates(p, r["via"]), set(ln["via"]), ln["id"])
                self.assertEqual(mask_gates(p, r["alt"]), {x for lst in ln.get("viaAlt", []) for x in lst}, ln["id"])
                self.assertEqual(p["ports"][r["load"]][0], ln["load"][0], ln["id"])
                self.assertEqual(p["ports"][r["dis"]][0], ln["discharge"][0], ln["id"])
            lanes = {(ln["o"], ln["d"]) for ln in main_lanes(g)}
            for r in p["rows"]:
                self.assertEqual(bool(r[10] & 4), (r[0], r[1]) in lanes, (g, r[0], r[1]))

    def test_P08_us_soybeans_philippines(self):
        import ports
        if len({c for c, z in ports._cands("USA", "soybeans", "load")}) < 2:
            self.skipTest("the United States has one grain gateway")
        p = pairs_file("soybeans")
        r = row("soybeans", "USA", "PHL")
        self.assertIsNotNone(r)
        self.assertNotIn("panama", mask_gates(p, r["via"]))
        self.assertIn("panama", mask_gates(p, r["alt"]))


@need_build
class ModeLanes(unittest.TestCase):
    def test_M01_india_china_iron_ore(self):
        ln = lane("iron-ore:IND-CHN")
        self.assertIsNotNone(ln)
        self.assertEqual(ln["set"], "main")
        self.assertAlmostEqual(ln["flow"]["v"], 35.243, delta=0.01)

    def test_M03_land_pairs(self):
        for g, o, d, kt in (("crude-oil", "NLD", "BEL", 29520), ("steel", "DEU", "POL", 3030), ("steel", "ITA", "DEU", 2077)):
            r = row(g, o, d)
            self.assertEqual(r["m"], 3, (g, o, d))
            self.assertAlmostEqual(r["kt"], kt, delta=20, msg=(g, o, d))
            self.assertIsNone(lane(f"{g}:{o}-{d}"))

    def test_M03b_the_part_by_sea_between_two_countries_of_the_EU(self):
        """The row of a pair that the port statistics cut in two is the part by sea; the rest is overland, with the source of the split."""
        for g, o, d, sea, kt in (("refined-products", "NLD", "DEU", 2482, 17060), ("wheat", "FRA", "BEL", 60, 2540)):
            r = row(g, o, d)
            self.assertEqual(r["m"], 0, (g, o, d))
            self.assertAlmostEqual(r["kt"], sea, delta=20, msg=(g, o, d))
            rest = [x for x in pairs_file(g)["rest"] if x[:2] == [o, d]]
            self.assertEqual([x[3] for x in rest], ["eurostat-maritime"], (g, o, d))
            self.assertAlmostEqual(r["kt"] + rest[0][2], kt, delta=20, msg=(g, o, d))

    def test_M04_mixed_lanes(self):
        for lid, v in (("crude-oil:RUS-CHN", 108.47), ("coal:RUS-CHN", 95.07)):
            ln = lane(lid)
            self.assertIsNotNone(ln, lid)
            self.assertEqual(ln.get("mode"), "mixed", lid)
            self.assertIsNone(ln["share"], lid)
            self.assertEqual(ln["set"], "main")
            self.assertAlmostEqual(ln["flow"]["v"], v, delta=0.05, msg=lid)
        f = lane_file("coal")
        i = f["years"].index(YEAR)
        self.assertTrue(1370 <= f["seaborne"][i] <= 1380, f["seaborne"][i])
        self.assertAlmostEqual(f["mixed"][i], 95.07, delta=0.1)

    def test_M08_transit(self):
        ln = lane("crude-oil:KAZ-ITA")
        self.assertIsNotNone(ln)
        self.assertEqual(ln["transit"]["port"], "KZCPC")
        self.assertEqual(ln["transit"]["c"], "RUS")
        self.assertTrue(ln["transit"]["s"])
        self.assertNotIn("mode", ln)
        self.assertEqual(row("crude-oil", "KAZ", "ITA")["m"], 1)
        for g in groups():
            for x in lane_file(g)["lanes"]:
                if "transit" in x:
                    self.assertTrue(x["transit"].get("s") and x["transit"].get("url"), x["id"])


@need_build
class GatewayLanes(unittest.TestCase):
    def test_G01_no_food_on_oil_terminals(self):
        bad = {"SARTA", "IQBOT", "NGBON", "DZAZW", "TRCEY", "AUPHE", "IDBPN", "USCRP"}
        hits = {}
        for g in FOOD:
            for ln in lane_file(g)["lanes"]:
                for code in bad & set(ln["load"] + ln["discharge"]):
                    hits.setdefault(ln["o"] if code in ln["load"] else ln["d"], set()).add(ln["id"])
        # Algeria and Iraq: no page naming their food import ports was read (UNSOURCED of gateways/food.py), so they keep
        # their present port. Any other country is a regression.
        import gateways.food as food
        known = {c for c in hits if c in food.UNSOURCED}
        print(f"\nG01: food lanes still at an oil terminal, for want of a sourced row: "
              f"{ {c: len(v) for c, v in hits.items() if c in known} }")
        self.assertEqual({c: sorted(v) for c, v in hits.items() if c not in known}, {})

    def test_G02_lng_terminals(self):
        feats = load_json(os.path.join(ROOT, "data", "infrastructure", "lng.geojson"))["features"]
        term = {}
        for f in feats:
            term.setdefault((f["properties"]["c"], f["properties"]["type"]), []).append(f["geometry"]["coordinates"])
        f = lane_file("lng")
        far = []
        for ln in f["lanes"]:
            for code, c, kind in ((ln["load"][0], ln["o"], "lng-export"), (ln["discharge"][0], ln["d"], "lng-import")):
                pts = term.get((c, kind))
                if not pts:
                    continue
                at = f["ports"][code]["at"]
                if min(gc_km(at, p) for p in pts) > 50:
                    far.append((ln["id"], code))
        self.assertEqual(far, [])

    def test_G03_us_wheat_japan(self):
        """The line of the audit of release 19: wheat for Japan starts at Kalama (the customs district of Columbia-Snake), 4,329 nm, and crosses no canal."""
        ln = lane("wheat:USA-JPN")
        self.assertIsNotNone(ln)
        self.assertEqual((ln["load"], ln["portBasis"], ln.get("opts")), (["USKAM"], "measured", None))
        self.assertGreater(ln["w"], 0.99)
        self.assertAlmostEqual(ln["distanceNm"], 4329, delta=30)
        self.assertNotIn("panama", {*ln["via"], *(x for lst in ln.get("viaAlt", []) for x in lst)})

    def test_G04_canadian_potash_belgium(self):
        ln = lane("potash:CAN-BEL")
        self.assertIsNotNone(ln)
        self.assertLessEqual(ln["distanceNm"], 3500)
        self.assertNotIn("panama", ln["via"])

    def test_G05_uae_crude_japan(self):
        ln = lane("crude-oil:ARE-JPN")
        self.assertIsNotNone(ln)
        loads = {ln["load"][0]} | {o["load"] for o in ln.get("opts", [])}
        self.assertGreaterEqual(len(loads), 2, loads)
        zones = {lane_file("crude-oil")["ports"].get(c, {}).get("zone") for c in loads}
        self.assertIn("meg", zones)
        self.assertIn("hormuz", {x for lst in ln.get("viaAlt", []) for x in lst})
        self.assertIn("iran-war-hormuz-2026", {s["event"] for s in ln.get("status", [])})

    def test_G06_products_into_australia_and_indonesia(self):
        for lid, port in (("refined-products:KOR-AUS", "AUPHE"), ("refined-products:SGP-AUS", "AUPHE"),
                          ("refined-products:SGP-IDN", "IDBPN")):
            ln = lane(lid)
            if ln:
                self.assertNotEqual(ln["discharge"][0], port, lid)

    def test_G07_brazilian_load_ports(self):
        loads = {ln["load"][0] for g in groups() for ln in lane_file(g)["lanes"] if ln["o"] == "BRA"}
        self.assertGreaterEqual(len(loads), 3, loads)
        import ports
        if ports.gateway("BRA", "alumina", "load") != "BRTUB":
            for g in ("alumina", "bauxite"):
                for ln in lane_file(g)["lanes"]:
                    if ln["o"] == "BRA":
                        self.assertNotEqual(ln["load"][0], "BRTUB", ln["id"])

    def test_G08_mexican_concentrates(self):
        import ports
        sourced = [g for g in ("copper-ore", "zinc-ore") if ports.ocean_of(ports.gateway("MEX", g, "load") or "") == "pacific"]
        if not sourced:
            self.skipTest("no sourced Pacific gateway for Mexican concentrates (package E4b)")
        for g in sourced:  # a group without a sourced Pacific row keeps its present port
            for d in ("CHN", "JPN", "KOR"):
                ln = lane(f"{g}:MEX-{d}")
                if ln:
                    self.assertNotIn("panama", ln["via"], ln["id"])

    def test_G09_two_oceans(self):
        bad = []
        import ports
        # Guatemala lands its fuel and its coal on both oceans (rules gtm-fuel-ports and gtm-coal-ports): a cargo from the Atlantic may cross Panama and does not have to
        for lid in ("refined-products:USA-GTM", "coal:COL-GTM"):
            ln = lane(lid)
            if ln and ("panama" in ln["via"] or ["panama"] not in ln["viaAlt"] or ln["discharge"][0] != "GTPRQ"):
                bad.append(lid)
        for lid in ("crude-oil:COL-PAN", "crude-oil:GUY-PAN", "crude-oil:NGA-CAN", "crude-oil:AGO-CAN"):
            ln = lane(lid)
            if ln and {"panama", "cape-horn"} & set(ln["via"]):
                bad.append(lid)
        # The bound of 25 Mt predates the reviewed rule that opens Cape Horn to the South Pacific (routing.horn_allowed):
        # a pair with an end on the South Pacific is left out, the bound holds for the rest. So is the part of a pair that the customs file of the imports lands on the
        # Pacific coast of the United States (the crude oil of Brazil and Argentina): its coast is measured, and it is counted on its own.
        import routing
        horn = horn_sp = 0.0
        west = {}
        for g in groups():
            p = pairs_file(g)
            if "cape-horn" not in p["gates"]:
                continue
            bit = 1 << p["gates"].index("cape-horn")
            for r in p["rows"]:
                if r[3] not in (0, 1):
                    continue
                mt = r[2] / 1e3 * sum(share for share, via, _ in p.get("coasts", {}).get(f"{r[0]}-{r[1]}", [[1, r[8], r[9]]]) if via & bit)
                if mt:
                    ends = (ports.port(p["ports"][r[4]][0])["at"], ports.port(p["ports"][r[5]][0])["at"])
                    if any(routing.south_pacific(a) for a in ends):
                        horn_sp += mt
                    elif r[1] == "USA" and "pacific" in ports.coast_shares(r[0], "USA", g):
                        west[(g, r[0])] = mt
                    else:
                        horn += mt
        print(f"\nG09: seaborne tonnage with cape-horn in via: {horn:.1f} Mt, plus {horn_sp:.1f} Mt with an end on the "
              f"South Pacific and {sum(west.values()):.1f} Mt landed on the Pacific coast of the United States by its customs; lanes still crossing: {bad}")
        self.assertEqual(bad, [])
        self.assertLessEqual(horn, 25)
        self.assertLessEqual({k for k, mt in west.items() if mt > 0.5}, {("crude-oil", "BRA"), ("crude-oil", "ARG")}, "Guyana's crude crosses Panama by pipeline")

    def test_G10_port_tables_and_zones(self):
        sources = {s["id"] for s in load_json(os.path.join(ROOT, "data", "sources.json"))}
        zones = load_json(os.path.join(ROOT, "data", "freight", "zones.json"))
        zid = {z["id"] for z in zones}
        self.assertGreaterEqual(len(zid), 20)
        import ports
        for rows in ports.G.values():
            for r in rows:
                self.assertIn(r.zone, zid, r)
        unsourced = set()
        for g in groups():
            for code, p in lane_file(g)["ports"].items():
                self.assertIn("zone", p, code)
                self.assertIn("s", p, code)
                if p["s"]:
                    self.assertIn(p["s"], sources, code)
                    if p["s"] == "wikipedia":
                        self.assertTrue(p.get("url"), code)
                else:
                    unsourced.add(code)
                if p["zone"]:
                    self.assertIn(p["zone"], zid, code)
        print(f"\nG10: {len(unsourced)} lane ports come from the legacy table and carry no source yet")


@need_build
class CustomsLanes(unittest.TestCase):
    def test_D04_bauxite_guinea_china_2023_estimate(self):
        import clean
        ln = lane("bauxite:GIN-CHN")
        if clean.BULK_REPAIR == "estimate":
            self.assertTrue(90 <= hist(ln, 2023) <= 110, hist(ln, 2023))
            self.assertEqual(ln["histFlags"]["2023"], "est")
            self.assertIn("Atlas estimate", ln["histNotes"]["2023"])
            self.assertGreaterEqual(seaborne("bauxite", 2023), 150)
        else:
            self.assertIsNone(hist(ln, 2023))
            self.assertEqual(ln["histFlags"]["2023"], "suspect")
            self.assertTrue(74 <= seaborne("bauxite", 2023) <= 76)
        self.assertIn("2023", lane_file("bauxite")["yearNotes"])

    def test_D08_history_kept(self):
        for lid, year, v in (("crude-oil:LBY-ITA", 2011, 4.85), ("crude-oil:LBY-ITA", 2020, 3.50),
                             ("iron-ore:UKR-CHN", 2023, 0.66), ("lng:USA-BRA", 2021, 5.76)):
            ln = lane(lid)
            if not ln:
                continue
            self.assertAlmostEqual(hist(ln, year), v, delta=0.01, msg=(lid, year))
            self.assertEqual(ln["histFlags"].get(str(year)), "kept", (lid, year))

    def test_D09_no_record(self):
        ln = lane("crude-oil:SAU-JPN")
        self.assertIsNone(hist(ln, 2015))
        self.assertEqual(ln["histFlags"]["2015"], "nodata")

    def test_D10_no_provisional_key(self):
        for g in groups():
            for path in (os.path.join(LANES, g + ".json"), os.path.join(PAIRS, g + ".json")):
                with open(path, encoding="utf-8") as f:
                    self.assertNotIn('"provisional"', f.read(), path)
        p = pairs_file("corn")
        r = row("corn", "USA", "MEX")
        self.assertTrue(r["f"] & 8)

    def test_D12_k2_on_the_lane(self):
        ln = lane("wheat:RUS-EGY")
        self.assertEqual(ln["histFlags"].get("2018"), "check")
        self.assertIn("USDA PSD", ln["histNotes"]["2018"])

    def test_D14_estimated_flow(self):
        ln = lane("wheat:RUS-EGY")
        fl = ln["flow"]
        self.assertTrue(fl.get("est"))
        self.assertEqual(fl["s"], "atlas")
        self.assertAlmostEqual(fl["v"], 11.056, delta=0.001)
        self.assertIn("Atlas estimate", fl["n"])
        self.assertIn("USD", fl["n"])
        self.assertNotIn("shareDest", ln)
        self.assertEqual(ln["histFlags"].get("2023"), "est")
        self.assertEqual(ln["histFlags"].get("2024"), "est")
        # `est` is a share of seaborne tonnes (plan 2.2); the plan's 0.064 is the share of all wheat tonnage (2.7 G7),
        # and the seaborne share of the same rows is 0.080
        self.assertTrue(0.05 <= lane_file("wheat")["est"] <= 0.09, lane_file("wheat")["est"])
        p = pairs_file("wheat")
        self.assertTrue(row("wheat", "RUS", "EGY")["f"] & 1)
        # every estimated flow says so, and only estimated flows carry "est"; a group that is an Atlas estimate by
        # construction (spodumene, review GR1.2) has the source id "atlas" and its method on every flow
        import build_lanes as BL
        for g in groups():
            for x in lane_file(g)["lanes"]:
                if x["flow"].get("est") or g in BL.EST_GROUP:
                    self.assertEqual(x["flow"]["s"], "atlas", x["id"])
                    self.assertTrue(x["flow"]["n"].startswith("Atlas estimate"), x["id"])
                elif x["flow"]["s"] == "atlas":  # the part by sea that a statistic gives: two sources, so the figure is the atlas's and its note says how it is made
                    self.assertIn("seaSrc", x, x["id"])
                    self.assertIn("The tonnage of this lane is the part by sea", x["flow"]["n"], x["id"])
                else:
                    self.assertEqual(x["flow"]["s"], "baci", x["id"])


@need_build
class CaveatLanes(unittest.TestCase):
    def caveats(self):
        return load_json(os.path.join(ROOT, "data", "freight", "caveats.json"))

    def test_V01_malaysia_crude(self):
        ln = lane("crude-oil:MYS-CHN")
        self.assertAlmostEqual(ln["flow"]["v"], 41.503, delta=0.01)
        text = self.caveats()[ln["caveat"]]["text"]
        self.assertIn("54.2", text)
        self.assertIn("23.9", text)
        # the cause is the one that a cited source states, quoted with its source and date (not a hypothesis of the atlas)
        self.assertIn("EIA states", text)
        self.assertIn("11 February 2025", text)
        self.assertNotIn("plausible", text)

    def test_V03_caveated_origins(self):
        seen = set()
        for g, o in (("wheat", "RUS"), ("urea", "OMN"), ("potash", "BLR"), ("potash", "UZB"), ("potash", "TKM")):
            for ln in lane_file(g)["lanes"]:
                if ln["o"] == o:
                    self.assertIn(ln.get("caveat"), self.caveats(), ln["id"])
                    seen.add((g, o))
        self.assertTrue({("wheat", "RUS"), ("urea", "OMN")} <= seen, seen)

    def test_caveat_ids_and_pair_bit(self):
        cv = self.caveats()
        for g in groups():
            p = pairs_file(g)
            for ln in lane_file(g)["lanes"]:
                if "caveat" in ln:
                    self.assertIn(ln["caveat"], cv, ln["id"])
                    r = row(g, ln["o"], ln["d"])  # a history lane may have no row in the latest year
                    if r:
                        self.assertTrue(r["f"] & 2, ln["id"])


@need_build
class ReviewGE5(unittest.TestCase):
    """Regression tests of the independent review of the lane builder (group GE5) and of its follow-ups (package FE5)."""

    def test_GE5_1_one_of_lists_are_parallel_passages(self):
        import routing
        par = [set().union(*grp) for grp in routing.PARALLEL]
        bad = [(ln["id"], lst) for g in groups() for ln in lane_file(g)["lanes"] for lst in ln.get("viaAlt", [])
               if len(lst) > 1 and not any(set(lst) <= p for p in par)]
        self.assertEqual(bad, [])
        ln = lane("soybeans:USA-IDN")
        if ln:
            for gate in ("gibraltar", "suez", "panama"):
                if gate in {x for lst in ln["viaAlt"] for x in lst}:
                    self.assertIn([gate], ln["viaAlt"], gate)

    def test_GE5_1_combine(self):
        import build_lanes as BL
        a = {"via": ["gibraltar", "suez", "bab-el-mandeb", "sunda"], "viaAlt": [["sunda", "malacca"]]}
        b = {"via": ["panama", "torres"], "viaAlt": []}
        via, lists = BL.combine([a, b])
        self.assertEqual(via, [])
        self.assertIn(["sunda", "malacca"], lists)
        for gate in ("gibraltar", "suez", "bab-el-mandeb", "panama", "torres"):
            self.assertIn([gate], lists)

    def test_GR2_3_a_group_that_only_another_option_crosses_is_not_one_of(self):
        """The drawn route (main option) uses none of the members of a parallel group that only another port option
        crosses: one list per member ("may also cross"). A group the main option crosses stays one list."""
        import build_lanes as BL
        main = {"via": ["korea-strait"], "viaAlt": []}
        other = {"via": ["korea-strait"], "viaAlt": [["taiwan-strait", "luzon"]]}
        via, lists = BL.combine([main, other])
        self.assertEqual(via, ["korea-strait"])
        self.assertEqual(lists, [["taiwan-strait"], ["luzon"]])
        # the main option crosses the group: one list, whichever option adds a member
        via, lists = BL.combine([{"via": [], "viaAlt": [["taiwan-strait", "luzon"]]}, {"via": [], "viaAlt": [["luzon"]]}])
        self.assertEqual(lists, [["taiwan-strait", "luzon"]])
        # the gates that an option crosses together stay together
        main = {"via": [], "viaAlt": []}
        other = {"via": [], "viaAlt": [["malacca", "singapore", "sunda"]]}
        self.assertEqual(BL.combine([main, other])[1], [["sunda"], ["malacca", "singapore"]])
        # a one-member list is left as it is
        self.assertEqual(BL.combine([main, {"via": [], "viaAlt": [["suez"]]}])[1], [["suez"]])

    def test_GR2_3_the_russia_china_coal_lane(self):
        ln = lane("coal:RUS-CHN")
        self.assertEqual(ln["via"], ["korea-strait"])
        self.assertEqual(ln["viaAlt"], [["taiwan-strait"], ["luzon"]])  # only the Huangpu option crosses one of them

    def test_GR2_3_the_pairs_masks_do_not_change(self):
        """The masks of the pairs files carry the same passages as the lists of the lane files, flat."""
        for g in groups():
            pf = pairs_file(g)
            ix = {c: i for i, c in enumerate(pf["cols"])}
            masks = {(r[ix["o"]], r[ix["d"]]): r[ix["alt"]] for r in pf["rows"]}
            for ln in lane_file(g)["lanes"]:
                if (ln["o"], ln["d"]) not in masks:  # a lane that is not routed has no row in the pairs table
                    continue
                if ln["set"] == "history" and ln["d"] == "USA":  # it ends at the usual port of its cargo, and the pair of the latest year at the port of its customs districts
                    continue
                m = masks[(ln["o"], ln["d"])]
                flat = {pf["gates"][i] for i in range(len(pf["gates"])) if m >> i & 1}
                self.assertEqual(flat - set(ln["via"]), {x for lst in ln["viaAlt"] for x in lst} - set(ln["via"]), ln["id"])

    def test_GE5_2_estimates_in_the_totals_are_marked(self):
        import build_lanes as BL
        for g in groups():
            f = lane_file(g)
            self.assertEqual(len(f["estY"]), len(f["years"]), g)
            first = BL.FIRST_YEAR.get(g, (f["years"][0],))[0]
            for y, s in zip(f["years"], f["estY"]):
                if y < first:  # a group whose reading starts late (spodumene, review GR1.2) has no figure before
                    self.assertIsNone(s, (g, y))
                    continue
                self.assertTrue(0 <= s <= 1, (g, y, s))
                if s >= BL.EST_NOTE_MIN:
                    self.assertIn("of Atlas estimates (", f["yearNotes"].get(str(y), ""), (g, y))
            i = f["years"].index(f["y"])
            self.assertAlmostEqual(f["estY"][i], f["est"], delta=0.0006, msg=g)
        w = lane_file("wheat")
        self.assertTrue(0.06 <= w["estY"][w["years"].index(2023)] <= 0.07)
        self.assertIn("Includes 11 Mt of Atlas estimates", w["yearNotes"]["2023"])
        self.assertTrue(any("est" in r for g in groups() for r in lane_file(g)["rest"]))

    def test_GE5_3_caveats_survive_a_missing_raw_folder(self):
        import tempfile
        import build_lanes as BL
        import caveats as CV
        import checks as K
        sys.path.insert(0, os.path.join(ROOT, "pipeline", "tests"))
        import test_modes
        df = test_modes.frame()
        previous = load_json(os.path.join(ROOT, "data", "freight", "caveats.json"))
        with tempfile.TemporaryDirectory() as empty:
            ran = set()
            findings = K.run(df, YEAR, raw=empty, ran=ran)
            self.assertFalse(ran & K.RAW_CHECKS)
            fresh = CV.build(df, findings, YEAR, psd=None)
            kept = BL.keep_caveats(fresh, previous, ran)
            self.assertEqual(BL.previous_caveats(os.path.join(empty, "caveats.json")), {})
        for cid, e in previous.items():
            if e.get("check") in K.RAW_CHECKS:
                self.assertIn(cid, kept, cid)
                self.assertEqual(kept[cid], e)
        self.assertTrue(set(fresh) <= set(kept))
        # with every check run, nothing is kept from the previous file
        self.assertEqual(BL.keep_caveats(fresh, previous, set(K.RAW_CHECKS)), fresh)

    def test_GE5_4_mozambique_south_africa_is_pipeline_gas(self):
        self.assertIsNone(lane("lng:MOZ-ZAF"))
        r = row("lng", "MOZ", "ZAF")
        if r:
            self.assertEqual(r["m"], 3)

    def test_GE5_6_F9_port_sources_follow_the_cargo(self):
        import ports
        weak = {ports.BASIS_UNKNOWN}
        for g in groups():
            f = lane_file(g)
            for code, p in f["ports"].items():
                self.assertIn(p["basis"], ports.PUBLIC_BASES, (g, code))
                if p["basis"] in weak:
                    self.assertTrue(code.startswith(ports.UNKNOWN_MARK), (g, code))
                    self.assertEqual(p["name"], ports.UNKNOWN_NAME, (g, code))
                    self.assertIsNone(p["s"], (g, code))
                    self.assertNotIn("url", p, (g, code))
                if g != "lng":
                    self.assertFalse("giignl" in (p.get("url") or ""), (g, code))
            for ln in f["lanes"]:
                for key in ("transit", "transit2"):
                    t = ln.get(key)
                    if t and f["ports"][t["port"]]["basis"] not in weak:
                        self.assertTrue(f["ports"][t["port"]]["s"], (ln["id"], key))

    def test_a_port_of_both_ends_shows_the_page_of_the_end_it_is_named_for(self):
        """A port that loads some lanes of a file and discharges others kept one basis, the weaker of its two roles: Baltimore and Hampton Roads read "page
        names this cargo in the other direction" under Load on the coal lanes of the United States, and Huanghua, Rizhao and Caofeidian under Discharge on
        the largest coal and bauxite lanes of the world (389 main lanes in all). `as` gives the record of each role."""
        import build_lanes as BL
        import ports as P
        both = 0
        for g in groups():
            f = lane_file(g)
            for code, p in f["ports"].items():
                if "as" not in p:
                    continue
                both += 1
                self.assertEqual(sorted(p["as"]), ["discharge", "load"], (g, code))
                own = {k: p[k] for k in ("basis", "s", "url", "read") if k in p}
                self.assertIn(own, list(p["as"].values()), (g, code))  # the port's own record is one of the two: the weaker basis
                self.assertNotEqual(p["as"]["load"], p["as"]["discharge"], (g, code))
            for ln in f["lanes"]:
                transit = {t["port"] for t in (ln.get("transit"), ln.get("transit2")) if t}
                # a transit port carries the basis of the page it is named for, whatever its own country's lanes say (Mombasa for Uganda, and for Kenya)
                for t, iso in ((ln.get("transit"), ln["o"] if ln.get("transit2") or (ln.get("transit") or {}).get("port") in ln["load"] else ln["d"]), (ln.get("transit2"), ln["d"])):
                    if t:
                        other = ln["d"] if iso == ln["o"] else ln["o"]
                        self.assertEqual(t["basis"], BL.transit_row(iso, g, other)["basis"], (ln["id"], t["port"]))
                for role, iso, other in (("load", ln["o"], ln["d"]), ("discharge", ln["d"], ln["o"])):
                    for code in ln[role]:
                        if code.startswith(P.UNKNOWN_MARK) or code in transit:
                            continue
                        past = ln["set"] == "history" and ln["d"] == "USA"  # it keeps the usual port, and with it the page of that port
                        if BL.is_arrival(iso, g, role, code, other) and not past:  # the lane prints the statistic that names the port for this seller, not the record of the port
                            self.assertIn("wSrc", ln, ln["id"])
                            continue
                        p = f["ports"][code]
                        shown = (p.get("as") or {}).get(role, p)["basis"]
                        self.assertEqual(shown, P.basis_of(iso, g, role, code, None if past and role == "discharge" else other), (ln["id"], role, code))
        self.assertGreater(both, 50)
        coal = lane_file("coal")["ports"]
        self.assertEqual(lane_file("wheat")["ports"]["KEMBA"]["basis"], P.BASIS_PAGE)  # Kenya's own wheat, not the cargo of its neighbours
        for code in ("USBAL", "USHNV"):  # no coal lands there any more: the customs file of the imports gives the port of arrival
            self.assertEqual((coal[code]["basis"], "as" in coal[code]), (P.BASIS_PAGE, False), code)
        for g, code, load, discharge in (("dap", "USTPA", P.BASIS_PAGE, P.BASIS_OTHER), ("coal", "CNCFD", P.BASIS_OTHER, P.BASIS_PAGE)):
            own = lane_file(g)["ports"][code]["as"]
            self.assertEqual((own["load"]["basis"], own["discharge"]["basis"]), (load, discharge), (g, code))

    def test_GE5_7_history_years_follow_the_latest_year(self):
        import build_lanes as BL
        self.assertEqual(BL.hist_years(2024), (2005, 2010, 2015, 2019, 2021, 2022, 2023))
        self.assertEqual(BL.hist_years(2025)[-3:], (2022, 2023, 2024))

    def test_GE5_8_display_names(self):
        import checks as K
        self.assertEqual((K.label("lpg"), K.cap_label("lng"), K.cap_label("crude-oil")), ("LPG", "LNG", "Crude oil"))
        for g in ("lpg", "lng"):
            text = json.dumps(lane_file(g), ensure_ascii=False)
            for bad in ("Lpg", "Lng", "of lpg", "of lng"):
                self.assertNotIn(bad, text, (g, bad))

    def test_GE5_9_F8_two_landlocked_ends(self):
        import build_lanes as BL
        ln = lane("crude-oil:KAZ-AUT")
        if ln:
            self.assertEqual(ln["transit"]["port"], "KZCPC")
            self.assertEqual(ln["transit2"]["port"], "ITTRS")
            self.assertTrue(ln["transit2"]["s"] and ln["transit2"]["url"])
        rec, why = BL.route_pair("ZMB", "CHE", "copper-refined", 4.9e5, "transit")
        self.assertIsNone(why)
        self.assertEqual((rec["transit"]["port"], rec["transit2"]["port"]), ("TZDAR", "NLRTM"))
        self.assertEqual(rec["opts"][0], ("TZDAR", "NLRTM"))
        # a landlocked end with no sourced transit port stays unrouted
        self.assertEqual(BL.route_pair("AZE", "SVK", "crude-oil", 1.7e5, "transit"), (None, "no sourced transit port"))
        # a coast with no port of its own goes through its TRANSIT port (Bosnia and Herzegovina, Ploce)
        rec, why = BL.route_pair("USA", "BIH", "coal", 6.9e5, "sea")
        self.assertIsNone(why)
        self.assertEqual(rec["opts"][0][1], "HRPLE")
        self.assertEqual(rec["transit"]["port"], "HRPLE")
        self.assertIsNone(rec["transit2"])
        r = row("coal", "USA", "BIH")
        self.assertGreaterEqual(r["load"], 0)
        self.assertEqual(pairs_file("coal")["ports"][r["dis"]][0], "HRPLE")

    def test_F1_modes_by_year(self):
        # LNG between neighbours counts as seaborne only from the year both terminals exist (Map Ta Phut, 2011)
        sys.path.insert(0, os.path.join(ROOT, "pipeline", "tests"))
        import modes
        import test_modes
        df = test_modes.frame()
        z = df[df.group == "lng"]
        f = lane_file("lng")
        for y in (2008, 2010, 2019, 2024):
            q = z[z.year == y]
            s = 0
            for o, d, t in zip(q.o, q.d, q.t):
                cut = modes.known_split(o, d, "lng", y)  # two mainland countries of the EU: the part by sea of the port statistics
                s += t * cut[0] if cut else t if modes.mode_of(o, d, "lng", y).kind in ("sea", "transit") else 0
            s /= 1e6
            self.assertAlmostEqual(f["seaborne"][f["years"].index(y)], s, delta=0.01, msg=y)

    def test_F2_pairs_ports_carry_their_basis(self):
        import ports
        for g in groups():
            p = pairs_file(g)
            self.assertEqual(p["bases"], list(ports.PUBLIC_BASES), g)  # the bases as published: a port that no page names is "port not known"
            for e in p["ports"]:
                # [code, name, country, zone, basis as a loading port, basis as a discharging port]
                self.assertEqual(len(e), 6, (g, e))
                self.assertTrue(e[4] is not None or e[5] is not None, (g, e))
                for b in e[4:6]:
                    self.assertTrue(b is None or 0 <= b < len(p["bases"]), (g, e))

    def test_F2_a_port_is_marked_by_the_trades_of_its_own_country_first(self):
        """The mark of a port in a pairs file, one for each role, is the weakest of its own country's trades: Swiss metal that goes through Rotterdam, where no page names it, does not undo the page that
        names the cargo for the Netherlands. The Route finder and the country pages print it, and the lanes file follows the same rule (port_entry())."""
        import build_lanes as BL
        import ports as P
        page, general = (P.BASIS_PAGE, "s1", "u1", None), (P.BASIS_GENERAL, "s2", "u2", None)
        self.assertEqual(BL.role_use({"own": {page}, "transit": {general}, "arrival": {general}}), page)
        self.assertEqual(BL.role_use({"transit": {page, general}, "arrival": {page}}), general)
        self.assertEqual(BL.role_use({"own": {page, general}}), general)
        seen = 0
        for g in groups():
            p = pairs_file(g)
            ix = {c: i for i, c in enumerate(p["cols"])}
            for role, side, other, col, k in (("load", "o", "d", "load", 4), ("discharge", "d", "o", "dis", 5)):
                mine = {}
                for r in p["rows"]:
                    e = p["ports"][r[ix[col]]] if r[ix[col]] is not None and r[ix[col]] >= 0 else None
                    if not e or e[2] != r[ix[side]] or P.is_unknown(e[0]) or BL.is_arrival(r[ix[side]], g, role, e[0], r[ix[other]]):
                        continue
                    mine.setdefault(r[ix[col]], set()).add(BL.BASIS_RANK[BL.port_use(r[ix[side]], g, role, e[0], (), r[ix[other]])[0]])
                for i, ranks in mine.items():
                    self.assertEqual(p["ports"][i][k], max(ranks), (g, role, p["ports"][i]))
                    seen += 1
        self.assertGreater(seen, 1000)

    def test_F3_no_alt_on_lanes(self):
        self.assertEqual([ln["id"] for g in groups() for ln in lane_file(g)["lanes"] if "alt" in ln], [])

    def test_F7_notes_of_pairs_without_a_lane(self):
        n = 0
        for g in groups():
            p = pairs_file(g)
            notes = p.get("notes", {})
            keys = {f"{r[0]}-{r[1]}": r for r in p["rows"]}
            for k, text in notes.items():
                r = keys[k]
                self.assertTrue(r[10] & 25 and not r[10] & 4, (g, k))  # an estimate (1), a check (8) or a row added from the importer's declaration (16)
                self.assertTrue(text, (g, k))
            for k, r in keys.items():
                if r[10] & 1 and not r[10] & 4:
                    self.assertTrue(notes.get(k, "").startswith("Atlas estimate"), (g, k))
                    n += 1
                if r[10] & 24 and not r[10] & 4:
                    self.assertIn(k, notes, (g, k))
                if r[10] & 16:
                    self.assertTrue(notes[k].startswith("Added from"), (g, k))
        self.assertGreater(n, 100)


class PassagesInTrouble(unittest.TestCase):
    """The notes on the Red Sea and on the Strait of Hormuz (build_lanes.status_of()): "Drawn on the normal routing" stood on ten lanes that the map draws round the Cape of Good Hope (the
    crude oil of Saudi Arabia for Poland and the Netherlands), because another port of the trade ships by the Red Sea."""
    RED, IRAN = "red-sea-houthi-2023", "iran-war-hormuz-2026"

    @staticmethod
    def texts(*args):
        import build_lanes as BL
        return {x["event"]: x["text"] for x in BL.status_of(*args)}

    def test_a_voyage_that_crosses_the_passage(self):
        got = self.texts(["hormuz", "bab-el-mandeb", "suez"], set())
        self.assertTrue(got[self.RED].startswith("Drawn on the normal routing. Since December 2023 many ships have sailed around the Cape of Good Hope instead"))
        self.assertTrue(got[self.IRAN].startswith("Traffic through the Strait of Hormuz has been severely reduced"))
        self.assertFalse(any("applies only" in x for x in got.values()))
        self.assertEqual(self.texts(["malacca"], {"singapore"}), {})

    def test_a_passage_that_a_part_of_the_trade_crosses_and_the_voyage_drawn_too(self):
        got = self.texts([], {"hormuz", "suez"}, {"hormuz", "suez"})
        self.assertTrue(got[self.RED].endswith("It applies only to the part of this trade that would go through the Red Sea."))
        self.assertTrue(got[self.IRAN].endswith("It applies only to the part of this trade that goes through the strait."))
        # a caller that does not know the voyage drawn (a pair with no geometry) says no more than that
        self.assertEqual(self.texts([], {"hormuz", "suez"}), got)

    def test_a_voyage_drawn_that_avoids_the_red_sea(self):
        cape = {"hormuz", "cape-good-hope", "dover"}
        goes = self.texts(["cape-good-hope", "dover"], {"hormuz", "bab-el-mandeb"}, cape, {"bab-el-mandeb", "cape-good-hope", "dover"})
        self.assertEqual(goes[self.RED], "The voyage drawn goes round the Cape of Good Hope. The one by another port of this trade goes through the Red Sea, which many ships have avoided "
                                         "since December 2023, because of attacks there.")
        self.assertIn("The one by another port of this trade can go through the Red Sea", self.texts(["dover"], {"suez"}, cape)[self.RED])
        self.assertEqual(self.texts([], {"suez"}, {"gibraltar"}, {"suez"})[self.RED],
                         "The voyage drawn crosses neither the Suez Canal nor Bab el-Mandeb. The one by another port of this trade goes through the Red Sea, which many ships have avoided "
                         "since December 2023, because of attacks there.")
        self.assertIn("The one by another port of this trade can go through the Red Sea, which", self.texts([], {"suez"}, {"gibraltar"})[self.RED])
        # the strait has one note for both: the traffic through it is what it is
        self.assertEqual(goes[self.IRAN], self.texts([], {"hormuz"})[self.IRAN])

    @need_build
    def test_the_note_on_the_red_sea_is_that_of_the_line_on_the_map(self):
        """By the geometry of each lane, and not by its lists of passages: a line within 60 km of the Suez Canal or of Bab el-Mandeb."""
        def near(line, at, km=60):
            k = math.cos(math.radians(at[1])) * 111.2
            flat = [((x - at[0]) * k, (y - at[1]) * 111.2) for x, y in line]
            for (ax, ay), (bx, by) in zip(flat, flat[1:]):
                dx, dy = bx - ax, by - ay
                t = max(0, min(1, -(ax * dx + ay * dy) / (dx * dx + dy * dy))) if dx or dy else 0
                if math.hypot(ax + t * dx, ay + t * dy) < km:
                    return True
            return False

        seen = defaultdict(int)
        for g in groups():
            for ln in lane_file(g)["lanes"]:
                notes = [x["text"] for x in ln.get("status") or [] if x["event"] == self.RED]
                line = ln.get("g") or []
                if not line:
                    continue
                through = near(line, (32.45, 30.6)) or near(line, (43.3, 12.6))
                with self.subTest(id=ln["id"]):
                    self.assertLessEqual(len(notes), 1)
                    if not notes:
                        self.assertFalse(through)
                        continue
                    self.assertEqual(notes[0].startswith("Drawn on the normal routing."), through)
                    if not through:
                        south = any(y < -33 and 10 < x < 30 for x, y in line)
                        self.assertEqual(notes[0].startswith("The voyage drawn goes round the Cape of Good Hope."), south)
                    seen["through" if through else "round the Cape" if south else "elsewhere"] += 1
        self.assertGreater(seen["through"], 300)
        self.assertGreater(seen["round the Cape"], 5)
        self.assertGreater(seen["elsewhere"], 5)
        # Jeddah to Port Sudan: a voyage wholly in the Red Sea, that crosses neither passage; the text names the passages and not the sea
        inside = next(ln for ln in lane_file("sugar")["lanes"] if ln["id"] == "sugar:SAU-SDN")
        self.assertTrue(all(32 < x < 44 and 12 < y < 30 for x, y in inside["g"]))
        self.assertTrue(next(x["text"] for x in inside["status"] if x["event"] == self.RED).startswith("The voyage drawn crosses neither the Suez Canal nor Bab el-Mandeb."))
        # the lanes that the review of December 2026 named, and the corridor of the same trade
        crude = {ln["d"]: ln for ln in lane_file("crude-oil")["lanes"] if ln["o"] == "SAU" and ln["set"] == "main"}
        for d in ("USA", "POL", "NLD", "LTU", "ESP"):
            self.assertNotIn("Drawn on the normal routing", " ".join(x["text"] for x in crude[d].get("status") or []), d)
        with open(os.path.join(ROOT, "data", "freight", "routes.json"), encoding="utf-8") as f:
            for r in json.load(f):
                for x in r.get("status") or []:
                    if x["event"] == self.RED:
                        crosses = {"suez", "bab-el-mandeb"} & set(r["via"])
                        self.assertTrue(crosses or not x["text"].startswith("Drawn on the normal routing") or "applies only" in x["text"], r["id"])


class Compatibility(unittest.TestCase):
    def test_builders_import(self):
        import build_lanes as BL
        for n in ("A2", "CACHE", "COMMODITY", "DISRUPTIONS", "LATEST_MIN_YEAR", "ROOT", "despike", "gateway", "km",
                  "routing", "save_geom_cache", "mode_of", "GROUPS"):
            self.assertTrue(hasattr(BL, n), n)
        self.assertEqual(BL.mode_of("KAZ", "ITA", "crude-oil"), "sea")
        self.assertEqual(BL.mode_of("NLD", "BEL", "crude-oil"), "land")
        self.assertEqual(BL.mode_of("RUS", "CHN", "coal"), "land")
        for name in ("build_freight", "build_commodities"):
            self.assertTrue(hasattr(importlib.import_module(name), "main"), name)
        self.assertFalse(hasattr(BL, "KNOWN_GAPS"))

    def test_routing_wrapper(self):
        import build_lanes as BL
        import ports
        a, b = ports.port("BRTUB")["at"], ports.port("CNTAO")["at"]
        coords, nm, via, alt = BL.routing(a, b, "vloc", 11.0)
        self.assertGreater(nm, 10000)
        self.assertIn("cape-good-hope", via)
        self.assertTrue(len(coords) > 5)
        # via = certain gates plus the first member of each "one of" list
        self.assertTrue({"sunda", "malacca", "lombok"} & set(via))


if __name__ == "__main__":
    unittest.main()
