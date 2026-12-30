"""Tests of the part by sea of the trade between two mainland countries of the European Union (pipeline/trade/eu_sea.py), read from Eurostat's port
statistics: the countries, the types of cargo, how two reports make one tonnage, the two thresholds, the cache, and what the published files say of the
trades that the rule was written for (Italian steel for Germany is no voyage).

The shares are in the repository (pipeline/cache/eu_sea_t.csv, eu_sea_share.csv): the tests read no raw/ file and no network.

Run: .venv/bin/python -m unittest discover -s pipeline/tests -p "test_eu_sea.py"
"""
import csv
import json
import os
import re
import sys
import tempfile
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
for sub in ("freight", "trade"):
    sys.path.insert(0, os.path.join(ROOT, "pipeline", sub))

import pandas as pd  # noqa: E402

import eu_sea  # noqa: E402
import modes  # noqa: E402
from gateways.energy import EU  # noqa: E402
import hs_map  # noqa: E402

ALL = eu_sea.ALL


def load(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return json.load(f)


def text_of(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


class TheCountries(unittest.TestCase):
    def test_they_are_the_members_with_a_coast_on_the_mainland(self):
        self.assertEqual(len(eu_sea.MAINLAND), 19)
        self.assertLessEqual(set(eu_sea.MAINLAND), EU)
        for c in eu_sea.MAINLAND:
            self.assertTrue(modes.coastal(c), c)
        left_out = EU - set(eu_sea.MAINLAND)
        self.assertEqual({c for c in left_out if not modes.coastal(c)}, {"AUT", "CZE", "HUN", "LUX", "SVK"})  # no port: overland in Europe
        self.assertEqual({c for c in left_out if modes.coastal(c)}, {"IRL", "MLT", "CYP"})  # islands: by sea

    def test_the_validator_of_the_site_has_the_same_list(self):
        m = re.search(r"export const EU_MAINLAND = \[([^\]]*)\]", text_of("web", "scripts", "validate-freight.mjs"))
        self.assertEqual(re.findall(r"'([A-Z]{3})'", m.group(1)), sorted(eu_sea.MAINLAND))

    def test_the_validator_of_the_site_knows_the_ports_of_a_third_country_that_the_statistics_count(self):
        m = re.search(r"export const EU_SEA_THROUGH = \{([^}]*)\}", text_of("web", "scripts", "validate-freight.mjs"))
        here = {tuple(k.split(":")): c for k, c in re.findall(r"'([a-z-]+:[A-Z]{3})': '([A-Z]{3})'", m.group(1))}
        self.assertEqual({(o, eu_sea.TYPE_OF[g]): c for (g, o), c in here.items()}, {k: v.country for k, v in eu_sea.THROUGH.items()})
        # and those are the lanes that go through it: the ore of Sweden, by the port of the same page
        import ports
        for (g, o), c in here.items():
            t = ports.transit_for(o, None, g, "DEU")
            self.assertEqual((t[0], t[2]), (eu_sea.THROUGH[(o, eu_sea.TYPE_OF[g])].port, eu_sea.THROUGH[(o, eu_sea.TYPE_OF[g])].url), (g, o, c))

    def test_the_rule_is_for_two_of_them_only(self):
        self.assertTrue(eu_sea.applies("ITA", "DEU"))
        for o, d in (("ITA", "ITA"), ("ITA", "AUT"), ("IRL", "FRA"), ("DEU", "GBR"), ("NOR", "SWE"), ("FRA", "CHE")):
            self.assertFalse(eu_sea.applies(o, d), (o, d))
            self.assertIsNone(eu_sea.split(o, d, "steel", 2024), (o, d))


class TheTypes(unittest.TestCase):
    def test_a_cargo_has_one_type_at_most_and_is_a_group_of_the_atlas(self):
        groups = [g for _, gs in eu_sea.TYPES.values() for g in gs]
        self.assertEqual(len(groups), len(set(groups)))
        self.assertEqual([g for g in groups if g not in set(hs_map.HS) | {'steel'}], [])  # steel is a chapter, not a list of headings

    def test_the_cargoes_that_eurostat_mixes_with_others_have_no_type(self):
        # in the tables they are in "other" types, with goods the atlas does not have: no share can be read for them
        for g in ("sugar", "soymeal", "palm-oil", "soyoil", "urea", "potash", "ammonia", "aluminium", "copper-refined", "pig-iron", "alumina", "coffee", "cocoa", "cotton"):
            self.assertNotIn(g, eu_sea.TYPE_OF, g)
            self.assertEqual(eu_sea.split("DEU", "FRA", g, 2024).kind, "unknown", g)

    def test_the_method_names_every_type(self):
        text = re.sub(r"\s+", " ", text_of("METHODOLOGY.md"))
        i = text.index("**Sea or land between two countries of the European Union**")
        table = text[i:text.index("Eurostat's manual", i)]
        for code in eu_sea.TYPES:
            self.assertIn(f"`{code}`", table, code)


class TwoReports(unittest.TestCase):
    """`reported` tells a country that says nothing of the type from a country that reports it and has no figure for the pair."""
    TAB = {("DEU", "OUT", "OTH_IS", ALL, 2024): 900.0, ("DEU", "OUT", "OTH_IS", "ITA", 2024): 553.0,
           ("ITA", "IN", "OTH_IS", ALL, 2024): 5000.0, ("ITA", "IN", "OTH_IS", "DEU", 2024): 434.0,
           ("FRA", "IN", "OTH_IS", ALL, 2024): 100.0}

    def test_each_country_speaks_for_itself(self):
        self.assertEqual(eu_sea.reported("DEU", "ITA", "OTH_IS", 2024, self.TAB), (553e3, 434e3))
        self.assertEqual(eu_sea.reported("DEU", "FRA", "OTH_IS", 2024, self.TAB), (0.0, 0.0))  # both report the type, neither the pair
        self.assertEqual(eu_sea.reported("ESP", "FRA", "OTH_IS", 2024, self.TAB), (None, 0.0))  # Spain does not report the type
        self.assertEqual(eu_sea.reported("DEU", "ITA", "OTH_IS", 2023, self.TAB), (None, None))  # nor does anyone in that year

    def shares(self, rows, tab):
        old, eu_sea._T[eu_sea.CACHE_FILE] = eu_sea._T.get(eu_sea.CACHE_FILE), tab
        try:
            with tempfile.TemporaryDirectory() as tmp:
                path = os.path.join(tmp, "share.csv")
                eu_sea.write_shares(pd.DataFrame(rows, columns=["o", "d", "group", "year", "t"]), path)
                return eu_sea.shares(path)
        finally:
            eu_sea._S.clear()
            if old is None:
                eu_sea._T.pop(eu_sea.CACHE_FILE)
            else:
                eu_sea._T[eu_sea.CACHE_FILE] = old

    def test_the_larger_report_is_set_against_the_customs_tonnage_of_the_type(self):
        s = self.shares([("DEU", "ITA", "steel", 2024, 1_930_000.0), ("DEU", "ITA", "sugar", 2024, 5e4), ("DEU", "GBR", "steel", 2024, 1e6)], self.TAB)
        self.assertEqual(s, {("DEU", "ITA", "OTH_IS", 2024): (553e3, 1_930_000.0)})  # no row for a cargo without a type, nor for a third country

    def test_the_cargoes_of_a_type_are_added(self):
        tab = {("NLD", "OUT", "LBK_LGAS", ALL, 2024): 1000.0, ("NLD", "OUT", "LBK_LGAS", "SWE", 2024): 300.0}
        s = self.shares([("NLD", "SWE", "lpg", 2024, 200e3), ("NLD", "SWE", "lng", 2024, 400e3)], tab)
        self.assertEqual(s, {("NLD", "SWE", "LBK_LGAS", 2024): (300e3, 600e3)})

    def test_a_type_that_neither_country_reports_has_no_tonnage(self):
        s = self.shares([("ESP", "PRT", "steel", 2024, 5e5)], {})
        self.assertEqual(s, {("ESP", "PRT", "OTH_IS", 2024): (None, 5e5)})

    def test_swedish_ore_loaded_at_narvik_is_swedens(self):
        tab = {("SWE", "OUT", "DBK_ORES", ALL, 2024): 5000.0, ("SWE", "OUT", "DBK_ORES", "DEU", 2024): 1000.0, ("NONVK", "OUT", "DBK_ORES", "DEU", 2024): 1900.0,
               ("NOR", "OUT", "DBK_ORES", "DEU", 2024): 2000.0}
        rows = [("SWE", "DEU", "iron-ore", 2024, 4e6), ("NOR", "DEU", "iron-ore", 2024, 3e5)]
        # what the port of Narvik loads for Germany is Swedish, whole; the other ports of Norway and what Norway sells to Germany do not count
        self.assertEqual(self.shares(rows, tab)[("SWE", "DEU", "DBK_ORES", 2024)], (1e6 + 1.9e6, 4e6))


class TheSplit(unittest.TestCase):
    def split(self, sea, trade):
        old = eu_sea._S.get(eu_sea.SHARE_FILE)
        eu_sea._S[eu_sea.SHARE_FILE] = {("ITA", "DEU", "OTH_IS", 2024): (sea, trade)}
        try:
            return eu_sea.split("ITA", "DEU", "steel", 2024)
        finally:
            if old is None:
                eu_sea._S.pop(eu_sea.SHARE_FILE)
            else:
                eu_sea._S[eu_sea.SHARE_FILE] = old

    def test_the_two_thresholds(self):
        self.assertEqual(self.split(0, 1e6)[:2], ("land", 0.0))
        self.assertEqual(self.split(4_900, 1e6)[:2], ("land", 0.0))  # it would print 0%
        self.assertEqual(self.split(5_100, 1e6)[:2], ("mixed", 0.0051))
        self.assertEqual(self.split(994_000, 1e6)[:2], ("mixed", 0.994))
        self.assertEqual(self.split(996_000, 1e6)[:2], ("sea", 1.0))  # it would print 100%
        self.assertEqual(self.split(2e6, 1e6)[:2], ("sea", 1.0))  # ports count a cargo that changes ship: never more than the trade
        self.assertEqual(self.split(None, 1e6)[:2], ("unknown", None))

    def test_a_year_or_a_pair_without_a_row_is_not_known(self):
        self.assertEqual(eu_sea.split("ITA", "DEU", "steel", 1999).kind, "unknown")

    def test_no_year_reads_the_last_of_the_file(self):
        self.assertEqual(eu_sea.split("ITA", "DEU", "steel"), eu_sea.split("ITA", "DEU", "steel", eu_sea.last_year()))


class TheCache(unittest.TestCase):
    def test_a_year_counts_when_its_four_quarters_are_there(self):
        def doc(cc, values):
            times = ["2023-Q1", "2023-Q2", "2023-Q3", "2023-Q4", "2024-Q1"]
            dims = {"unit": ["THS_T"], "cargo": ["TOTAL", "OTH_IS"], "direct": ["IN"], "par_mar": ["TOTAL", "DE"], "time": times}
            ids = list(dims)
            value = {}
            for (cargo, par, t), v in values.items():
                i = 0
                for k, at in zip(ids, ("THS_T", cargo, "IN", par, t)):
                    i = i * len(dims[k]) + dims[k].index(at)
                value[str(i)] = v
            return {"id": ids, "size": [len(dims[k]) for k in ids], "dimension": {k: {"category": {"index": {c: n for n, c in enumerate(v)}}} for k, v in dims.items()},
                    "value": value, "updated": "2026-12-01T00:00:00+0100"}
        year = ("2023-Q1", "2023-Q2", "2023-Q3", "2023-Q4")
        italy = {("TOTAL", "TOTAL", t): 100.0 for t in (*year, "2024-Q1")}
        italy |= {("OTH_IS", "TOTAL", t): 10.0 for t in (*year, "2024-Q1")} | {("OTH_IS", "DE", "2023-Q2"): 1.5, ("OTH_IS", "DE", "2023-Q4"): 2.0, ("OTH_IS", "DE", "2024-Q1"): 9.0}
        with tempfile.TemporaryDirectory() as tmp:
            for iso, cc in {**eu_sea.MAINLAND, **eu_sea.PORTS}.items():
                with open(os.path.join(tmp, f"{cc}.json"), "w", encoding="utf-8") as f:
                    json.dump(doc(cc, italy if cc == "IT" else {}), f)
            path = os.path.join(tmp, "cache.csv")
            updated = eu_sea.build(tmp, path)
            tab = eu_sea.table(path)
            eu_sea._T.pop(path)
        self.assertEqual(updated["ITA"], "2026-12-01")
        self.assertEqual(tab, {("ITA", "IN", "OTH_IS", ALL, 2023): 40.0, ("ITA", "IN", "OTH_IS", "DEU", 2023): 3.5})  # one quarter of 2024 is no year

    def test_the_file_is_sorted_and_holds_no_cell_twice(self):
        with open(eu_sea.CACHE_FILE, encoding="utf-8", newline="") as f:
            rows = list(csv.reader(f))
        head, keys = rows[0], [tuple(r[:4]) for r in rows[1:]]
        self.assertEqual(head[:4], ["reporter", "direction", "type", "partner"])
        self.assertEqual([int(y) for y in head[4:]], list(range(eu_sea.FIRST_YEAR, int(head[-1]) + 1)))
        self.assertEqual(keys, sorted(set(keys)))
        self.assertLessEqual({k[0] for k in keys}, set(eu_sea.MAINLAND) | set(eu_sea.PORTS))
        self.assertEqual({k[1:3] for k in keys if k[0] == "NONVK"}, {("OUT", "DBK_ORES")})
        self.assertEqual({k[2] for k in keys}, set(eu_sea.TYPES))

    def test_the_shares_cover_every_year_of_the_lanes(self):
        years = {k[3] for k in eu_sea.shares()}
        self.assertEqual(years, set(range(eu_sea.FIRST_YEAR, load("data", "freight", "lanes", "steel.json")["y"] + 1)))
        for (o, d, typ, y), (sea, trade) in eu_sea.shares().items():
            self.assertTrue(eu_sea.applies(o, d) and typ in eu_sea.TYPES and trade > 0 and (sea is None or sea >= 0), (o, d, typ, y))

    def test_the_tonnages_of_the_shares_are_those_of_the_table(self):
        # every row of the last year without a detour through a third country, worked out again from the table
        y, n = eu_sea.last_year(), 0
        for (o, d, typ, year), (sea, _) in eu_sea.shares().items():
            if year != y or (o, typ) in eu_sea.THROUGH:
                continue
            said = [v for v in eu_sea.reported(o, d, typ, y) if v is not None]
            n += 1
            if sea is None:
                self.assertEqual(said, [], (o, d, typ))
            else:
                self.assertAlmostEqual(sea, max(said), delta=1, msg=str((o, d, typ)))
        self.assertGreater(n, 800)

    def test_the_ore_of_narvik_is_all_in_the_figure_of_sweden(self):
        """The port's own row, whole: the total of Norway's ports less Norway's exports in customs data gave less by sea for Germany than Narvik alone had loaded."""
        tab, seen = eu_sea.table(), 0
        for (o, d, typ, y), (sea, _) in eu_sea.shares().items():
            if (o, typ) not in eu_sea.THROUGH:
                continue
            said = [v for v in eu_sea.reported(o, d, typ, y) if v is not None]
            port = tab.get((eu_sea.THROUGH[(o, typ)].port, "OUT", typ, d, y), 0) * 1e3
            self.assertAlmostEqual(sea, max(said) + port, delta=1, msg=str((d, y)))
            seen += port > 0
        self.assertGreater(seen, 60)
        s = eu_sea.split("SWE", "DEU", "iron-ore", 2024)
        self.assertEqual((round(tab[("NONVK", "OUT", "DBK_ORES", "DEU", 2024)] / 1e3, 2), round(s.sea_t / 1e6, 2), s.kind, round(s.share, 2)), (3.03, 3.35, "mixed", 0.77))


class TheModes(unittest.TestCase):
    def test_the_mode_and_the_share_are_those_of_the_year(self):
        m = modes.mode_of("DEU", "ITA", "steel", 2024)
        self.assertEqual((m.kind, m.basis), ("mixed", "eurostat"))
        self.assertAlmostEqual(m.share, 0.287, places=3)
        self.assertAlmostEqual(modes.known_split("DEU", "ITA", "steel", 2024)[0], m.share)
        self.assertNotAlmostEqual(modes.mode_of("DEU", "ITA", "steel", 2015).share or 0, m.share, places=3)
        self.assertTrue(modes.by_year("DEU", "ITA"))
        self.assertFalse(modes.by_year("DEU", "GBR"))

    def test_a_cargo_without_a_type_is_not_known_between_neighbours_too(self):
        for o, d, g in (("DEU", "FRA", "sugar"), ("ITA", "GRC", "urea"), ("NLD", "DEU", "aluminium")):
            self.assertEqual(modes.mode_of(o, d, g, 2024).kind, "unknown", (o, d, g))
            self.assertIsNone(modes.known_split(o, d, g, 2024))

    def test_the_sentence_gives_the_two_tonnages_and_the_share(self):
        pair = ("steel", "DEU", "ITA")
        note = modes.split_note(*modes.known_split("DEU", "ITA", "steel", 2024), 2024, "1.93 Mt", pair)
        self.assertIn("553 kt of iron and steel products by sea", note)
        self.assertIn("29% of the 1.93 Mt in customs data", note)


class ThePublishedFiles(unittest.TestCase):
    """What the brief asked for: a trade between two of these countries is drawn as a voyage only for the part that the port statistics count."""

    def test_italian_steel_for_germany_is_no_voyage(self):
        lanes = load("data", "freight", "lanes", "steel.json")
        self.assertNotIn("steel:ITA-DEU", {l["id"] for l in lanes["lanes"]})
        p = load("data", "freight", "pairs", "steel.json")
        ix = {c: i for i, c in enumerate(p["cols"])}
        row = next(r for r in p["rows"] if r[0] == "ITA" and r[1] == "DEU")
        self.assertEqual((row[ix["m"]], row[ix["load"]], row[ix["dis"]], row[ix["nm"]]), (3, -1, -1, 0))
        for r in load("data", "freight", "routes.json"):
            for c in r.get("corridors") or []:
                self.assertFalse(c.get("o") == "ITA" and c.get("d") == "DEU", r["id"])

    def test_no_ship_is_drawn_for_a_trade_whose_mode_is_not_known(self):
        folder = os.path.join(ROOT, "data", "freight", "pairs")
        seen = 0
        for name in sorted(os.listdir(folder)):
            p = load("data", "freight", "pairs", name)
            ix = {c: i for i, c in enumerate(p["cols"])}
            lanes = {(l["o"], l["d"]): l for l in load("data", "freight", "lanes", name)["lanes"]}
            for r in p["rows"]:
                if not eu_sea.applies(r[0], r[1]):
                    continue
                want = eu_sea.split(r[0], r[1], p["group"], p["y"])
                m = r[ix["m"]]
                self.assertEqual(m, {"sea": 0, "mixed": 0, "land": 3, "unknown": 4}[want.kind], (name, r[:3]))
                if m == 4:
                    seen += 1
                    self.assertEqual((r[ix["load"]], r[ix["dis"]], r[ix["nm"]]), (-1, -1, 0), (name, r[:3]))
                    self.assertNotIn((r[0], r[1]), lanes, name)
                lane = lanes.get((r[0], r[1]))
                if lane:
                    self.assertEqual(lane.get("seaSrc"), eu_sea.SOURCE_ID, lane["id"])
        self.assertGreater(seen, 1000)


class TheSource(unittest.TestCase):
    def test_the_registry_names_the_tables_and_their_terms(self):
        s = next(x for x in load("data", "sources.json") if x["id"] == eu_sea.SOURCE_ID)
        self.assertIn("mar_go_qm", s["name"])
        self.assertIn("29 December 2026", s["licence"] + s.get("access", "") + s.get("use", ""))
        self.assertIn("Eurostat is not responsible", s["licence"])
        self.assertIn(f"`{eu_sea.SOURCE_ID}`", text_of("DATA_SOURCES.md"))


if __name__ == "__main__":
    unittest.main()
