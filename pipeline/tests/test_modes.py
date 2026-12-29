"""Tests M01 to M14 of the trade-engine plan (package E1-modes): the sea / transit / mixed / land rule.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_*.py"
The lane and pairs forms of M01, M03, M04, M08 (port part) belong to later packages and are not tested here.
"""
import json
import os
import re
import sys
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
for sub in ("freight", "trade", "geo"):
    sys.path.insert(0, os.path.join(ROOT, "pipeline", sub))

import pandas as pd  # noqa: E402

import modes  # noqa: E402
from clean import clean  # noqa: E402



def load_json(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return json.load(f)


with open(os.path.join(ROOT, "pipeline", "freight", "build_lanes.py"), encoding="utf-8") as _f:
    SOURCE = _f.read()
LANE_GROUPS = set(re.findall(r'"([a-z\-]+)":', re.search(r"GROUPS = \{(.*?)\n\}", SOURCE, re.S).group(1)))

_frame = None


def frame():
    """The 32 lane groups after clean(), with the mode of every row (computed once)."""
    global _frame
    if _frame is None:
        df = pd.read_csv(os.path.join(ROOT, "pipeline", "cache", "baci_flows.csv.gz"))
        df = clean(df[df["group"].isin(LANE_GROUPS)])
        df["kind"] = [modes.mode_of(o, d, g).kind for o, d, g in zip(df["o"], df["d"], df["group"])]
        _frame = df
    return _frame


def mt(group, o, d, year=2024):
    df = frame()
    r = df[(df.group == group) & (df.o == o) & (df.d == d) & (df.year == year)]
    return float(r.t.sum()) / 1e6


def kind(o, d, group):
    return modes.mode_of(o, d, group).kind


class ModeTests(unittest.TestCase):
    def assertMt(self, group, o, d, expected, tol=0.05, year=2024):
        self.assertAlmostEqual(mt(group, o, d, year), expected, delta=tol, msg=f"{group} {o}-{d} {year}")

    def test_M01_india_china_iron_ore_is_sea(self):
        self.assertEqual(kind("IND", "CHN", "iron-ore"), "sea")
        self.assertMt("iron-ore", "IND", "CHN", 35.243, 0.01)

    def test_M02_lng(self):
        df = frame()
        y = df[(df.group == "lng") & (df.year == 2024)]
        for o, d in (("RUS", "CHN"), ("NOR", "FIN"), ("MYS", "THA")):
            self.assertEqual(kind(o, d, "lng"), "sea", (o, d))
        self.assertMt("lng", "RUS", "CHN", 8.284, 0.01)
        for o, d in (("IRN", "TUR"), ("IRN", "IRQ"), ("MMR", "THA"), ("GBR", "IRL")):
            self.assertEqual(kind(o, d, "lng"), "land", (o, d))
        # two coastal countries that are not land neighbours: never land, except between two mainland countries of the European Union whose
        # ports count no liquefied gas between them (Lithuania to Estonia: gas that crossed Latvia)
        for o, d in set(zip(y.o, y.d)):
            if o in modes.NEIGHBOURS.get(d, ()) or not modes.coastal(o) or not modes.coastal(d) or modes.by_year(o, d):
                continue
            self.assertNotEqual(kind(o, d, "lng"), "land", (o, d))
        self.assertLessEqual(y[y.kind == "land"].t.sum() / 1e6, 2.2)
        for year, expected in ((2021, 357.6), (2024, 369.9)):
            s = df[(df.group == "lng") & (df.year == year) & df.kind.isin(["sea", "transit"])].t.sum() / 1e6
            self.assertAlmostEqual(s, expected, delta=3, msg=f"seaborne LNG {year}")

    def test_M03_benelux_and_the_rhine(self):
        # Eurostat's port statistics decide between two mainland countries of the European Union (test_eu_sea.py)
        for g, o, d, v in (("crude-oil", "NLD", "BEL", 29.52), ("steel", "DEU", "POL", 3.03), ("steel", "ITA", "DEU", 2.08)):
            self.assertEqual(kind(o, d, g), "land", (g, o, d))
            self.assertMt(g, o, d, v, 0.02)
        for g, o, d, v, share in (("refined-products", "NLD", "DEU", 17.06, 0.146), ("wheat", "FRA", "BEL", 2.54, 0.024)):
            self.assertEqual(kind(o, d, g), "mixed", (g, o, d))
            self.assertMt(g, o, d, v, 0.02)
            self.assertAlmostEqual(modes.known_split(o, d, g, 2024)[0], share, delta=0.001, msg=(g, o, d))

    def test_M04_russia_china_mixed(self):
        self.assertEqual(kind("RUS", "CHN", "crude-oil"), "mixed")
        self.assertEqual(kind("RUS", "CHN", "coal"), "mixed")
        self.assertMt("crude-oil", "RUS", "CHN", 108.47, 0.05)
        self.assertMt("coal", "RUS", "CHN", 95.07, 0.1)
        df = frame()
        coal = df[(df.group == "coal") & (df.year == 2024)]
        sea = coal[coal.kind.isin(["sea", "transit"])].t.sum() / 1e6
        self.assertTrue(1370 <= sea <= 1380, sea)

    def test_M05_usa_mexico_by_family(self):
        self.assertEqual(kind("MEX", "USA", "crude-oil"), "sea")
        self.assertEqual(kind("USA", "MEX", "crude-oil"), "sea")
        for g in ("refined-products", "lpg", "corn"):
            self.assertEqual(kind("USA", "MEX", g), "mixed", g)
        self.assertEqual(kind("USA", "MEX", "steel"), "land")
        self.assertMt("crude-oil", "MEX", "USA", 26.50)
        self.assertMt("refined-products", "USA", "MEX", 30.10)
        self.assertMt("lpg", "USA", "MEX", 5.28)  # the customs tonnage (9.33 Mt) is a volume read as tonnes: cleaning rule 10 (test_w3a.py)
        self.assertMt("corn", "USA", "MEX", 7.77)
        self.assertMt("steel", "USA", "MEX", 3.92)

    def test_M06_french_guiana(self):
        adj = load_json("pipeline", "cache", "adjacency.json")
        self.assertNotIn("BRA", adj["neighbours"]["FRA"])
        self.assertNotIn("SUR", adj["neighbours"]["FRA"])
        self.assertNotIn("FRA", adj["neighbours"].get("BRA", []))
        self.assertNotIn("FRA", adj["neighbours"].get("SUR", []))
        self.assertEqual(sorted(sorted(p) for p in adj["overseas"]), [["BRA", "FRA"], ["FRA", "SUR"]])
        self.assertEqual(kind("BRA", "FRA", "soymeal"), "sea")
        self.assertMt("soymeal", "BRA", "FRA", 1.73, 0.01)

    def test_M07_territories_without_polygon(self):
        self.assertTrue(modes.coastal("GIB"))
        self.assertEqual(kind("ITA", "GIB", "refined-products"), "sea")
        self.assertMt("refined-products", "ITA", "GIB", 3.838, 0.01)
        places = load_json("data", "countries", "places.json")
        self.assertEqual({p["c"] for p in places}, {"GIB", "BES", "CXR", "TKL", "ANT", "SCG", "MYT", "CCK", "XAS"})
        for p in places:
            self.assertTrue(p["name"])
        index = load_json("data", "countries", "index.json")
        self.assertEqual(len(index), 239)
        self.assertFalse({p["c"] for p in places} & {c["c"] for c in index})

    def test_M08_transit(self):
        for g, o, d in (("crude-oil", "KAZ", "ITA"), ("potash", "UZB", "BRA"),
                        ("copper-ore", "SRB", "CHN"), ("coffee", "UGA", "ITA")):
            m = modes.mode_of(o, d, g)
            self.assertEqual(m.kind, "transit", (g, o, d))
        self.assertMt("crude-oil", "KAZ", "ITA", 15.38, 0.01)
        self.assertMt("potash", "UZB", "BRA", 1.41, 0.01)

    def test_M09_land_unchanged(self):
        for g, o, d, v in (("coal", "MNG", "CHN", 82.91), ("crude-oil", "KAZ", "CHN", 2.79),
                           ("soybeans", "PRY", "ARG", 6.83), ("wheat", "KAZ", "AFG", 0.25)):
            self.assertEqual(kind(o, d, g), "land", (g, o, d))
            self.assertMt(g, o, d, v, 0.01)

    def test_M10_totals_by_mode(self):
        y = frame()[lambda d: d.year == 2024]
        tot = y.groupby("kind").t.sum() / 1e6
        # + W3M1, see below; + 153.8 Mt of the ten groups of fertilisers and sulphur of package NC1
        # + 88.8 Mt sea and transit, 5.0 mixed and 38.6 land of the eight groups of grains, oilseeds and pulses of package NC2 (M-023)
        # + 142.9 Mt sea and transit, 0.3 mixed and 61.2 land of the nine groups of metal bulks of package NC3 (A-010)
        # the twenty-third release: the 346.5 Mt traded between two mainland countries of the European Union follow Eurostat's port statistics:
        # 66.4 Mt by sea, 57.7 overland, 174.6 cut by a known share (mixed) and 47.8 of cargoes the statistics do not tell apart (unknown)
        self.assertAlmostEqual(tot["sea"] + tot["transit"], 7873 + 24 + 153.8 + 88.8 + 142.9 - 58.0 - 1.4, delta=1)  # - 1.4: ore of Corumba for Uruguay, by barge
        self.assertAlmostEqual(tot["mixed"], 309.8 + 5.0 + 0.3 + 169.1, delta=1)
        self.assertAlmostEqual(tot["land"], 935 + 38.6 + 61.2 - 136.4 + 1.4, delta=1)
        self.assertAlmostEqual(tot["unknown"], 47.8, delta=0.1)
        # 9,117.8 Mt before package W3M1, which adds 9.0 Mt of Chilean copper concentrate (clean.py rule 8) and the
        # groups nickel-fe (10.1 Mt) and spodumene (5.6 Mt); review GR1.1 takes 1.5 Mt of the Chilean estimate back
        # (Peru's unit value times Chile's usual ratio to it)
        # package L1 adds the eight groups of minor metals, 13.7 Mt after clean() (9.8 sea, 0.5 transit, 0.4 mixed,
        # 3.0 land), and reads Belarusian potash to China (2.9 Mt) as mixed instead of transit
        # package NC1 adds the ten groups of fertilisers and sulphur, 149.5 Mt after clean()
        # package NC2 adds the eight groups of grains, oilseeds and pulses, 132.4 Mt after clean()
        # package NC3 adds the nine groups of metal bulks, 204.5 Mt after clean()
        # package FNCB adds the two fertiliser groups (ammonium nitrate with limestone 9.2 Mt, two-nutrient compounds 11.0 Mt), 20.2 Mt after clean(), and keeps
        # 0.1 Mt of sunflower seed as reported where rule 3 had estimated it (UV_KEPT_GROUPS): 20.1 Mt more in all
        # package FNCF leaves Mozambique's coke out of the frame (clean.DROP): 1.6 Mt of 2024 (1.63 Mt in the extract), by sea or overland
        # the seventh release: cleaning rule 10 takes 4.05 Mt off the United States to Mexico LPG pair (9.33 Mt reported, 5.28 Mt) and rule 11 adds 0.08 Mt
        # of tin concentrate from Myanmar to China (test_w3a.py)
        self.assertAlmostEqual(tot.sum(), 9140.4 + 13.7 + 149.5 + 132.4 + 204.5 + 20.1 - 1.6 - 4.05 + 0.08, delta=1)
        self.assertEqual(set(tot.index), {"sea", "transit", "mixed", "land", "unknown"})

    def test_M11_seaborne_by_group(self):
        y = frame()[lambda d: d.year == 2024]
        sb = y[y.kind.isin(["sea", "transit"])].groupby("group").t.sum() / 1e6
        self.assertGreaterEqual(sb["iron-ore"], 1629)  # 1,630 and more before Eurostat's port statistics took the overland part out of the trade between mainland EU countries
        self.assertTrue(365 <= sb["lng"] <= 375, sb["lng"])
        self.assertLessEqual(sb["wheat"], 170)
        self.assertLessEqual(sb["steel"], 290)
        self.assertTrue(940 <= sb["refined-products"] <= 975, sb["refined-products"])
        self.assertTrue(120 <= sb["lpg"] <= 130, sb["lpg"])

    def test_M12_sea_neighbours(self):
        for g, o, d, v in (("crude-oil", "COL", "PAN", 8.11), ("crude-oil", "NOR", "FIN", 6.70),
                           ("coal", "COL", "BRA", 3.21), ("phosphate-rock", "PER", "BRA", 1.16)):
            self.assertEqual(kind(o, d, g), "sea", (g, o, d))
            self.assertMt(g, o, d, v, 0.01)

    def test_M13_families_outside_the_lane_model(self):
        self.assertEqual(kind("KAZ", "RUS", "uranium"), "land")
        self.assertEqual(kind("KAZ", "CHN", "uranium"), "land")
        for g in ("gold", "silver", "pgm"):
            self.assertIsNone(modes.family_of(g), g)
            self.assertIsNone(modes.mode_of("CHE", "USA", g), g)
        # every lane group has a family, and so do the other metals of M-100
        for g in LANE_GROUPS | {"uranium", "lithium", "cobalt", "rare-earths", "tin-ore", "tin-metal", "lead-ore",
                                "lead-metal", "zinc-metal"}:
            self.assertIsNotNone(modes.family_of(g), g)

    def test_M14_every_list_entry_has_a_reason(self):
        for name in ("SEA_NEIGHBOURS", "MIXED", "FLOW_OVERRIDES", "OVERSEAS_BORDERS", "LAND_NOTES", "SEA_OUTLET", "BLOCS"):
            table = getattr(modes, name)
            self.assertTrue(table, name)
            items = table.items() if isinstance(table, dict) else [(e[0], e) for e in table]
            for key, entry in items:
                self.assertTrue(entry.reason and entry.reason.strip(), (name, key))

    # ---- fixes after the review of group GE1 (package FE1)
    def test_GE1_2_sea_outlet_to_landlocked_buyers(self):
        # Kazakh and Azeri crude to landlocked Europe leaves by CPC or BTC and sails
        for o, d in (("KAZ", "AUT"), ("AZE", "CZE"), ("KAZ", "CZE"), ("KAZ", "SRB"), ("AZE", "SVK"), ("KAZ", "CHE")):
            m = modes.mode_of(o, d, "crude-oil")
            self.assertEqual((m.kind, m.basis), ("transit", "pair"), (o, d))
            self.assertTrue(m.url)
        self.assertAlmostEqual(mt("crude-oil", "KAZ", "AUT"), 4.28, delta=0.01)
        self.assertEqual(kind("ZMB", "CHE", "copper-refined"), "transit")
        # neighbours and landlocked buyers of the exporter's own bloc stay land
        self.assertEqual(kind("KAZ", "CHN", "crude-oil"), "land")
        self.assertEqual(kind("KAZ", "UZB", "crude-oil"), "land")
        self.assertEqual(kind("KAZ", "BLR", "crude-oil"), "land")
        self.assertEqual(kind("KAZ", "AFG", "wheat"), "land")
        # a coastal buyer of the same bloc still gets the cargo by sea, as before
        self.assertEqual(kind("KAZ", "ITA", "crude-oil"), "transit")
        self.assertEqual(kind("KAZ", "POL", "crude-oil"), "transit")
        # no land pair left whose landlocked exporter has a sea outlet for the group, except neighbours and bloc buyers
        y = frame()[lambda d: (d.year == 2024) & (d.kind == "land")]
        for o, d, g in set(zip(y.o, y.d, y.group)):
            so = modes.SEA_OUTLET.get(o)
            if so and g in so.families and d not in modes.NEIGHBOURS.get(o, ()):
                self.assertFalse(modes.coastal(d), (g, o, d))
                self.assertTrue(modes.BLOC.get(o, set()) & modes.BLOC.get(d, set()), (g, o, d))

    def test_GE1_8_blocs(self):
        # Central Asia reaches Western Europe through foreign ports, not by a land bloc
        for g, o, d in (("refined-products", "KAZ", "NLD"), ("coal", "KAZ", "ITA"), ("coal", "KAZ", "DEU"),
                        ("refined-products", "TKM", "GRC")):
            self.assertEqual(kind(o, d, g), "transit", (g, o, d))
        # the broad-gauge rail network stays overland
        for g, o, d in (("coal", "KAZ", "FIN"), ("coal", "KAZ", "POL"), ("wheat", "KAZ", "UKR")):
            self.assertEqual(kind(o, d, g), "land", (g, o, d))
        self.assertNotIn("europe-cis", modes.BLOCS)
        self.assertFalse({"KAZ", "UZB", "TKM", "KGZ", "TJK", "AZE", "ARM", "GEO"} & set(modes.BLOCS["europe"].members.split()))
        m = modes.mode_of("KAZ", "FIN", "coal")
        self.assertEqual(m.basis, "bloc")
        self.assertTrue(m.note)
        for name, b in modes.BLOCS.items():
            for c in b.members.split():
                self.assertIn(name, modes.BLOC[c])

    def test_GE1_9_sourced_and_removed_entries(self):
        # an entry whose reason could not be supported was removed: India-Bangladesh is a land border
        self.assertNotIn(frozenset(("IND", "BGD")), modes.SEA_NEIGHBOURS)
        m = modes.mode_of("IND", "BGD", "refined-products")
        self.assertEqual(m.kind, "land")
        self.assertIn("Friendship Pipeline", m.note)
        self.assertTrue(m.url)
        self.assertEqual(kind("ECU", "PER", "crude-oil"), "sea")
        self.assertEqual(kind("ECU", "PER", "steel"), "land")
        m = modes.mode_of("CAN", "USA", "crude-oil")
        self.assertEqual(m.kind, "land")
        self.assertIn("Westridge", m.note)
        for name in ("SEA_NEIGHBOURS", "MIXED", "LAND_NOTES", "SEA_OUTLET", "BLOCS", "FLOW_OVERRIDES"):
            for key, entry in getattr(modes, name).items():
                self.assertNotIn("not read", entry.reason, (name, key))
                self.assertTrue(entry.url is None or entry.url.startswith("https://"), (name, key))
        for e in modes.SEA_OUTLET.values():
            self.assertTrue(e.url)

    def test_GE1_6_lng_terminal_opening_year(self):
        self.assertEqual(modes.LNG_OPENED["MOZ"], 2022)
        self.assertIsNone(modes.LNG_OPENED["QAT"])
        self.assertFalse(modes.lng_exporter("MOZ", 2019))
        self.assertTrue(modes.lng_exporter("MOZ", 2022))
        self.assertTrue(modes.lng_exporter("MOZ"))  # no year: every terminal of the layer counts
        self.assertEqual(modes.mode_of("RUS", "CHN", "lng", 2010).kind, "sea")  # terminals without an opening year count
        # the importer's regasification terminal counts from its opening year too (Klaipeda, Lithuania, 2014)
        self.assertEqual(modes.mode_of("RUS", "LTU", "lng", 2013).kind, "land")
        self.assertEqual(modes.mode_of("RUS", "LTU", "lng", 2014).kind, "sea")

    def test_GE5_4_lng_between_neighbours_needs_both_terminals(self):
        # Mozambique to South Africa: pipeline gas declared as LNG, in every year (South Africa has no import terminal)
        for year in (2019, 2022, 2024, None):
            m = modes.mode_of("MOZ", "ZAF", "lng", year)
            self.assertEqual((m.kind, m.basis), ("land", "product"), year)
            self.assertIn("piped from Mozambique", m.note)
            self.assertEqual(m.url, "https://en.wikipedia.org/wiki/Sasol")
        self.assertFalse(modes.lng_importer("ZAF"))
        # the importers the layer lacks come from the list read (Map Ta Phut 2011, Finnish terminals 2016)
        self.assertEqual(modes.mode_of("MYS", "THA", "lng", 2010).kind, "land")
        self.assertEqual(modes.mode_of("MYS", "THA", "lng", 2024).kind, "sea")
        self.assertEqual(modes.mode_of("NOR", "FIN", "lng", 2024).kind, "sea")
        m = modes.mode_of("IDN", "MYS", "lng", 2024)  # no Malaysian import terminal in the layer or on the list read
        self.assertEqual(m.kind, "land")
        self.assertEqual(m.url, modes.LNG_LIST_URL)
        # the layer wins over the list for a country it has
        self.assertFalse(set(modes.LNG_IMPORT_LISTED) & set(modes.LNG_IMPORT_OPENED))
        # not neighbours: sea whatever the terminals
        self.assertEqual(modes.mode_of("QAT", "ZAF", "lng", 2024).kind, "sea")

    def test_GE1_7_historical_territories(self):
        self.assertTrue(modes.coastal("ANT"))
        self.assertEqual(kind("VEN", "ANT", "crude-oil"), "sea")
        self.assertEqual(kind("ANT", "USA", "refined-products"), "sea")
        self.assertIn("SCG", modes.NEIGHBOURS["HUN"])
        self.assertEqual(kind("SCG", "HUN", "steel"), "land")
        self.assertEqual(kind("SCG", "AUT", "steel"), "land")
        self.assertEqual(kind("SCG", "ITA", "steel"), "sea")
        # every code of the cleaned frame with 1 Mt of flows or more is a country of the index or an extra place
        known = {c["c"] for c in load_json("data", "countries", "index.json")} | {
            p["c"] for p in load_json("pipeline", "geo", "places_extra.json")}
        df = frame()
        for col in ("o", "d"):
            t = df[~df[col].isin(known)].groupby(col).t.sum()
            self.assertFalse(list(t[t >= 1e6].index), col)

    # ---- additional checks on the rule itself
    def test_two_landlocked_ends_are_land(self):
        self.assertEqual(kind("AUT", "CZE", "steel"), "land")
        self.assertEqual(kind("KAZ", "UZB", "wheat"), "land")

    def test_pseudo_place_is_seaborne_not_land(self):
        self.assertEqual(kind("IRN", "XAS", "crude-oil"), "sea")

    def test_mode_has_basis(self):
        self.assertEqual(modes.mode_of("RUS", "CHN", "crude-oil").basis, "pair")
        self.assertEqual(modes.mode_of("MNG", "CHN", "coal").kind, "land")
        self.assertIn(modes.mode_of("IND", "CHN", "iron-ore").basis, ("pair", "flow", "product"))
        for d in ("ARG", "URY"):  # the ore of Corumba, by barge
            self.assertEqual(modes.mode_of("BRA", d, "iron-ore").kind, "land")
        self.assertEqual(modes.mode_of("BRA", "URY", "steel").kind, "sea")

    def test_places_extra_matches_adjacency(self):
        adj = load_json("pipeline", "cache", "adjacency.json")
        extra = load_json("pipeline", "geo", "places_extra.json")
        self.assertEqual({p["c"] for p in adj["extra"]}, {p["c"] for p in extra})
        for p in extra:
            self.assertEqual(p["c"] in adj["coastal"], bool(p["coastal"]), p["c"])


if __name__ == "__main__":
    unittest.main()
