"""Tests of the last package of the correction round (FNCE): ports, routes and the web.

E1  a port up a river that the sea network does not follow (Rouen) has a river leg: its routes start at the river's mouth, the leg is added to
    every distance, the drawn line starts at the port, and the pages say so
E2  the basis "page names the plant, not the cargo" for the rows whose page names the steel works or the refinery, not the cargo
E3  the chip of a lane or a generated route that is one product of a commodity page names the product (the logic is tested in
    web/scripts/cargo-chips.test.mjs; here the data it reads)
E4  the search ranks a whole word before a prefix of another word (web/scripts/search-aliases.test.mjs)

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_*.py"
The tests of the data files read the files as the builders last wrote them.
"""
import json
import os
import re
import sys
import unittest
from collections import defaultdict
from unittest import mock

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
for sub in ("trade", "freight"):
    sys.path.insert(0, os.path.join(ROOT, "pipeline", sub))
sys.path.insert(0, os.path.join(ROOT, "pipeline"))

import ports as P  # noqa: E402
import river_legs as RL  # noqa: E402
import routing as RT  # noqa: E402

DATA = os.path.join(ROOT, "data")


def load(*parts):
    with open(os.path.join(DATA, *parts), encoding="utf-8") as f:
        return json.load(f)


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


def at(code):
    return P.port(code)["at"]


ROUEN, HONFLEUR = at("FRURO"), RL.RIVER_LEGS["FRURO"]["mouth"]


class E1RiverLegTable(unittest.TestCase):
    def test_every_row_has_its_port_its_mouth_on_the_network_and_the_page_that_gives_the_length(self):
        net = RT.graph()
        for code, leg in RL.RIVER_LEGS.items():
            with self.subTest(code):
                self.assertTrue(P._known(code))
                self.assertIn(tuple(leg["mouth"]), net.adj, "the mouth is a node of the sea network")
                self.assertGreater(leg["km"], 0)
                self.assertTrue(leg["url"].startswith("https://"))
                self.assertIn(leg["s"], ("wikipedia", "public-agencies"))
                figures = [int(x) for x in re.findall(r"(\d+) km", leg["sentence"])]
                x, y = at(code)
                straight = P._km(x, y, *leg["mouth"])
                # GV9A.1: a leg is never shorter than the straight line between the port and the mouth, which is how it is drawn
                self.assertGreaterEqual(leg["km"] + 0.05, straight)
                if leg.get("measure") == "straight":
                    # no page read gives the length by river (Bremen: the page's 50 km is a distance to the north, under the straight line):
                    # the leg is the straight line itself, typed once and recomputed here from the two points
                    self.assertAlmostEqual(leg["km"], straight, delta=0.01)
                    if figures:
                        self.assertLess(figures[0], straight)
                    self.assertIn("straight line", leg["sentence"])
                else:
                    # the sentence of the page gives the length the table uses
                    self.assertEqual(figures[0], leg["km"])
                    # FNCH H6: where the page gives a second figure (Rouen: 80 km to the estuary), the sentence says what each one is
                    self.assertEqual(set(figures[1:]), {80, 120} if code == "FRURO" else set())
                self.assertIn(leg["river"], leg["sentence"])
                self.assertIn(leg["mouth_name"], leg["sentence"])
                # the gateway row of Rouen cites the same page (Bremen's leg comes from the page of the river, its row cites the page of the port)
                rows = [r for rs in P.G.values() for r in rs if r.code == code]
                if code == "FRURO":
                    self.assertIn(leg["url"], {r.url for r in rows})

    def test_rouen_is_the_65_nm_of_120_km(self):
        self.assertEqual(RL.RIVER_LEGS["FRURO"]["km"], 120)
        self.assertEqual(RL.nm_of(RL.RIVER_LEGS["FRURO"]), 65)
        self.assertEqual(RL.leg_at(ROUEN)["code"], "FRURO")
        self.assertIsNone(RL.leg_at(at("FRLEH")))
        self.assertIsNone(RL.leg_at(HONFLEUR))

    def test_a_port_far_from_the_network_has_a_leg(self):
        """The rule that replaces the exemption of test_ports.py: a port of the tables (not a manual terminal, an island or an offshore
        plant) farther than 50 km from the coast and the sea network is routed from the mouth of its river."""
        codes = {r.code for rs in P.G.values() for r in rs} | {c for t in P.LEGACY_P.values() for c in t.values()}
        far = sorted(c for c in codes if P._known(c) and c not in P.MANUAL and P.sea_km(c) > 50)
        self.assertTrue(set(far) <= set(RL.RIVER_LEGS), far)
        for c, leg in RL.RIVER_LEGS.items():
            if "near" in leg:
                self.assertLessEqual(P.sea_km(c), 50, c)
                nearest = min(RT.graph().nodes, key=lambda n: P._km(*at(c), n[0], n[1]))
                if tuple(leg["mouth"]) == nearest:  # Stockton: the coast of the map is near the port, the network is not
                    self.assertGreater(P._km(*at(c), *nearest), 50, c)
                    self.assertIn("down the river", leg["near"], c)
                else:  # Convent and Gramercy: the nearest node is not on the river, the leg starts the route on it
                    self.assertIn("another water", leg["near"], c)
            else:
                self.assertGreater(P.sea_km(c), 50, c)

    def test_the_ports_of_the_tables_between_20_and_50_km_are_listed_and_have_no_leg(self):
        """Ho Chi Minh City and the like: reported, not changed (FNCE). A port that comes into a table in this band is a decision for the owner:
        add it here with its distance, or give it a leg."""
        codes = {r.code for rs in P.G.values() for r in rs} | {c for t in P.LEGACY_P.values() for c in t.values()} \
            | {row[0] for t in P.TRANSIT.values() for row in t.values() if row} | {r.code for rs in P.RULE_ROWS.values() for r in rs} \
            | {code for code, _ in P.ARRIVAL_PORTS.values() if code not in RL.RIVER_LEGS}
        inland = {c: round(P.sea_km(c)) for c in codes if P._known(c) and c not in P.MANUAL and 20 <= P.sea_km(c) <= 50}
        # Izmail stands on the Kiliya arm of the Danube: it has its leg down the river to the Black Sea, so it is not one of the band
        self.assertEqual({c: km for c, km in inland.items() if c in RL.RIVER_LEGS}, {"UAIZM": 46})
        band = {c: km for c, km in inland.items() if c not in RL.RIVER_LEGS}
        manual = {c: round(P.sea_km(c)) for c in codes if c in P.MANUAL and P.sea_km(c) >= 20 and c not in RL.RIVER_LEGS}
        # Calcutta (transit port of Nepal and Bhutan), Ho Chi Minh City, Campana, Kashima, Yangon, and Das Island (an island: the terminal is the island);
        # since the pages of December 2026 also Ghent (its canal), Sauda (its fjord) and Savannah (its river)
        self.assertEqual(band, {"INCCU": 48, "VNSGN": 44, "ARCMP": 42, "JPKSM": 26, "MMRGN": 22, "AEDAS": 41, "BEGNE": 31, "NOSAU": 29, "USSAV": 21})
        # typed by hand, no leg: islands, an anchorage and offshore fields, where the terminal is in open water (the network has no node nearer), and Mo i Rana
        offshore = {"AUITH": 238, "THNYO": 93, "MYEOP": 78, "GYLIZ": 68, "MZCSL": 58, "SNSGM": 55, "GHJUB": 47, "VNSTD": 45, "GQCBA": 29, "CDMOT": 24, "USLPT": 30}
        self.assertEqual(manual, {**offshore, "QAHAL": 36, "PHHMH": 27, "PHSMR": 22, "NOMQN": 46})

    def test_narvik_leaves_by_its_fjord_and_not_round_the_lofoten_islands(self):
        """The nearest node of the network is on the straits north of Harstad: the ore of Kiruna went up to 70 degrees north before it turned south."""
        leg = RL.RIVER_LEGS["NONVK"]
        self.assertEqual((RL.nm_of(leg), leg["measure"], leg["by"]), (110, "straight", "water"))
        r = RT.route(at("NONVK"), at("NLRTM"))
        self.assertEqual(r.nm, RT.route(leg["mouth"], at("NLRTM")).nm + 110)
        self.assertLess(max(y for _, y in r.coords), 68.5)
        self.assertTrue(1130 <= r.nm <= 1190, r.nm)  # by the straits of Harstad: 1,294
        self.assertEqual(RL.note(leg, "Narvik"), "Narvik is up the Ofotfjord and the Vestfjord from the sea off Bodo: the distance includes 110 nm, the straight line drawn "
                                                 "between the two (204 km, an Atlas measure: no page read gives the length by water).")

    def test_bremen_has_a_leg_of_the_weser_and_the_distance_of_its_options_includes_it(self):
        """FNCH H2 (GV7B.1), corrected after review GV9A.1: Bremen is 55 km from the network. No page read gives the length of the Weser between
        Bremen and Bremerhaven (the river's page gives 50 km to the north, less than the straight line), so the leg is the straight line between
        the port and the node of Bremerhaven, the one the router already used: 56.5 km, 30 nm, an Atlas measure. Bremen is the other port of an
        open choice of German lanes, never the main port of a lane or a pair, and a lane that offers it carries the note of the leg."""
        leg = RL.RIVER_LEGS["DEBRE"]
        self.assertEqual((leg["river"], leg["mouth_name"], leg["km"], leg["measure"], RL.nm_of(leg)), ("Weser", "Bremerhaven", 56.47, "straight", 30))
        self.assertEqual(RL.leg_at(at("DEBRE"))["code"], "DEBRE")
        sea = RT.route(at("DEHAM"), at("NLRTM")).nm
        brm = RT.route(at("DEBRE"), at("NLRTM"))
        self.assertEqual(brm.nm, RT.route(leg["mouth"], at("NLRTM")).nm + 30)
        self.assertEqual(brm.coords[0], at("DEBRE"))
        self.assertEqual((sea, brm.nm), (310, 294))  # Bremen to Rotterdam was 264 nm, 46 nm shorter than Hamburg, with the Weser left out
        n = RL.note(leg, "Bremen")
        self.assertEqual(n, "Bremen is up the Weser from Bremerhaven: the distance includes 30 nm, the straight line drawn between the two "
                            "(56 km, an Atlas measure: no page read gives the length by river).")
        self.assertLess(len(n), 180)
        self.assertNotIn("Wikipedia", n)
        d = os.path.join(DATA, "freight")
        seen = 0
        for f in sorted(os.listdir(os.path.join(d, "pairs"))):
            self.assertNotIn("DEBRE", {p[0] for p in load("freight", "pairs", f)["ports"]}, f)
        for f in sorted(os.listdir(os.path.join(d, "lanes"))):
            doc = load("freight", "lanes", f)
            offered = 0
            for lane in doc["lanes"]:
                self.assertNotIn("DEBRE", lane["load"] + lane["discharge"], lane["id"])
                if "DEBRE" in [x for o in lane.get("opts") or [] for x in (o["load"], o["discharge"])]:
                    offered += 1
            seen += offered
            if offered:  # the page of such a lane prints the note of the leg
                self.assertEqual(doc["ports"]["DEBRE"]["river"]["n"], n, f)
        self.assertGreater(seen, 20)

    def test_the_note_names_the_leg_the_mouth_the_length_and_the_straight_line(self):
        n = RL.note(RL.RIVER_LEGS["FRURO"], "Rouen")
        for part in ("Rouen is 65 nm up the Seine from Honfleur", "120 km", "Port de Rouen page", "included in the distance", "the line runs straight from the port to Honfleur"):
            self.assertIn(part, n)
        # GV7B.7: one sentence and no second naming of the page (the link follows the note): about a line and a half at 1440 px
        self.assertEqual(n, "Rouen is 65 nm up the Seine from Honfleur (120 km, Port de Rouen page): included in the distance; the line runs straight from the port to Honfleur.")
        self.assertLess(len(n), 160)
        self.assertNotIn("Wikipedia", n)
        pub = RL.public("FRURO", "Rouen")
        self.assertEqual((pub["nm"], pub["km"], pub["river"], pub["mouth"]), (65, 120, "Seine", "Honfleur"))
        self.assertIsNone(RL.public("FRLEH", "Le Havre"))


class E1Routing(unittest.TestCase):
    """The distance is the leg plus the sea route from the mouth, for every option and every alternative; the line starts at the port."""

    def test_rouen_to_rotterdam_is_the_leg_longer_than_the_sea_route_from_the_mouth_and_longer_than_le_havre_by_the_leg_and_the_estuary(self):
        rtm = at("NLRTM")
        r = RT.route(ROUEN, rtm)
        from_mouth = RT.route(HONFLEUR, rtm)
        self.assertEqual(r.nm, from_mouth.nm + 65)
        havre = RT.route(at("FRLEH"), rtm).nm
        self.assertEqual(havre, 246)
        # Honfleur is 8 to 10 nm up the estuary from the node of Le Havre: the difference is the leg and that stretch of the network
        self.assertGreaterEqual(r.nm - havre, 65)
        self.assertLessEqual(r.nm - havre, 65 + 12)
        # the old snap to the coast near Dieppe gave 196 nm
        self.assertGreater(r.nm, 300)

    def test_both_directions_and_the_line(self):
        rtm = at("NLRTM")
        out, back = RT.route(ROUEN, rtm), RT.route(rtm, ROUEN)
        self.assertEqual(out.nm, back.nm)
        self.assertEqual(out.coords[0], list(ROUEN))
        self.assertEqual(out.coords[1], list(HONFLEUR))          # one straight segment, then the sea path
        self.assertEqual(back.coords[-1], list(ROUEN))
        self.assertEqual(back.coords[-2], list(HONFLEUR))
        self.assertEqual(RT.route(ROUEN, rtm).coords[0], list(ROUEN))  # the memo does not change it

    def test_the_published_line_starts_at_the_port_and_goes_to_the_mouth_before_the_sea_path(self):
        p = RT.plan(ROUEN, at("NLRTM"), ["supramax"])
        g = RT.summary(p, geometry=True)["g"]
        self.assertEqual(g[0], [round(ROUEN[0], 2), round(ROUEN[1], 2)])
        self.assertEqual(g[1], [round(HONFLEUR[0], 2), round(HONFLEUR[1], 2)])
        q = RT.plan(at("NLRTM"), ROUEN, ["supramax"])
        g = RT.summary(q, geometry=True)["g"]
        self.assertEqual((g[-1], g[-2]), ([round(ROUEN[0], 2), round(ROUEN[1], 2)], [round(HONFLEUR[0], 2), round(HONFLEUR[1], 2)]))
        # a port with no leg keeps the plain simplification
        h = RT.summary(RT.plan(at("FRLEH"), at("NLRTM"), ["supramax"]), geometry=True)["g"]
        node = RT.route(at("FRLEH"), at("NLRTM")).coords[0]   # the node the port snaps to: the line of a port with no leg starts there, as before
        self.assertEqual(h[0], [round(node[0], 2), round(node[1], 2)])

    def test_every_alternative_and_every_parallel_option_carries_the_leg(self):
        china = at("CNTAO")
        base = RT.plan(HONFLEUR, china, ["supramax"])
        p = RT.plan(ROUEN, china, ["supramax"])
        self.assertEqual(p.main.nm, base.main.nm + 65)
        self.assertEqual(len(p.alts), len(base.alts))
        self.assertTrue(p.alts, "the Suez route of Rouen to China has the Cape as an alternative")
        for a, b in zip(p.alts, base.alts):
            self.assertEqual(a["distanceNm"], b["distanceNm"] + 65)
            self.assertEqual(a["extraDays"], b["extraDays"])   # the leg is in both: the days of the difference do not move
            self.assertEqual(a["g"][0], [round(ROUEN[0], 2), round(ROUEN[1], 2)])
        for (_, o1), (_, o2) in zip(p.parallel, base.parallel):
            self.assertEqual([nm for _, nm in o1], [nm + 65 for _, nm in o2])
        self.assertEqual(p.via, base.via)

    def test_the_leg_is_in_the_days_of_the_lane_through_the_class_speed(self):
        s = RT.summary(RT.plan(ROUEN, at("NLRTM"), ["supramax"]))
        self.assertEqual(s["nm"], RT.route(ROUEN, at("NLRTM")).nm)

    def test_the_caches_are_keyed_by_the_table(self):
        before = RT.version()
        with mock.patch.dict(RL.RIVER_LEGS, {"FRURO": {**RL.RIVER_LEGS["FRURO"], "km": 130}}):
            self.assertNotEqual(RT.version(), before)
        self.assertEqual(RT.version(), before)
        self.assertEqual(RT.VERSION, before)

    def test_no_other_port_is_changed_by_the_leg(self):
        """A route between two ports with no leg is the plain route: the memo of route() does not mix the mouth with the port."""
        a, b = at("FRLEH"), at("NLRTM")
        self.assertEqual(RT.route(a, b).nm, 246)
        self.assertEqual(RT.route(a, b).coords[0], RT.route(a, b).coords[0])
        near = RT.route(HONFLEUR, b)
        self.assertEqual(near.coords[0], list(HONFLEUR))
        self.assertEqual(near.nm, RT.route(ROUEN, b).nm - 65)


class E1DataFiles(unittest.TestCase):
    @staticmethod
    def rows(group):
        p = load("freight", "pairs", group + ".json")
        cols = p["cols"]
        return p, [dict(zip(cols, r)) for r in p["rows"]]

    def test_french_barley_to_the_netherlands_is_longer_than_le_havre_to_rotterdam(self):
        p, rows = self.rows("barley")
        r = next(x for x in rows if (x["o"], x["d"]) == ("FRA", "NLD"))
        self.assertEqual((p["ports"][r["load"]][0], p["ports"][r["dis"]][0]), ("FRURO", "NLRTM"))
        self.assertEqual(r["nm"], RT.route(ROUEN, at("NLRTM")).nm)
        self.assertGreater(r["nm"], 246 + 65)

    def test_a_pairs_file_names_the_river_of_the_ports_it_uses_and_only_those(self):
        d = os.path.join(DATA, "freight", "pairs")
        used = 0
        for f in sorted(os.listdir(d)):
            p = load("freight", "pairs", f)
            legs = {x[0] for x in p["ports"]} & set(RL.RIVER_LEGS)
            self.assertEqual(set(p.get("rivers", {})), legs, f)
            if "FRURO" in legs:
                used += 1
                riv = p["rivers"]["FRURO"]
                self.assertEqual((riv["nm"], riv["km"], riv["river"], riv["mouth"]), (65, 120, "Seine", "Honfleur"), f)
                self.assertIn("the line runs straight from the port to Honfleur", riv["n"])
        self.assertGreaterEqual(used, 10)

    def test_every_lane_from_rouen_starts_at_rouen_and_the_lane_file_names_the_river(self):
        d = os.path.join(DATA, "freight", "lanes")
        n = 0
        for f in sorted(os.listdir(d)):
            doc = load("freight", "lanes", f)
            if "FRURO" in doc["ports"]:
                riv = doc["ports"]["FRURO"]["river"]
                self.assertEqual((riv["nm"], riv["river"]), (65, "Seine"), f)
            # a port with a leg carries the note of the table, and no other port has one (Bremen since FNCH)
            for code, port in doc["ports"].items():
                self.assertEqual(port.get("river"), RL.public(code, port["name"]), (f, code))
            for lane in doc["lanes"]:
                for alt in [lane] + list(lane.get("alts") or []):
                    if alt is lane and lane["load"][0] == "FRURO":
                        n += 1
                        self.assertEqual(alt["g"][0], [round(ROUEN[0], 2), round(ROUEN[1], 2)], lane["id"])
                        self.assertEqual(alt["g"][1], [round(HONFLEUR[0], 2), round(HONFLEUR[1], 2)], lane["id"])
                    elif alt is not lane and lane["load"][0] == "FRURO":
                        self.assertEqual(alt["g"][0], [round(ROUEN[0], 2), round(ROUEN[1], 2)], lane["id"])
                for o in lane.get("opts") or []:
                    pass
        self.assertGreaterEqual(n, 5)

    def test_the_generated_routes_through_a_port_with_a_leg_say_the_leg(self):
        """The ports up a river or a fjord (Sunndalsora): each entry of `rivers` is the record of the table for a port of the route, and a route with such a port has it.
        Rouen was one until West Africa ended at Douala: its wheat for Casablanca was then the largest pair of the route to West Africa, and that route now loads at La Pallice."""
        routes = load("freight", "routes.json")
        name = {code: P.port(code)["name"] for code in RL.RIVER_LEGS}
        said = {}
        for r in routes:
            ends = [*r["from"]["ports"], *r["to"]["ports"]]
            for x in r.get("rivers") or []:
                code = next(c for c in RL.RIVER_LEGS if name[c] == x["port"])
                self.assertIn(x["port"], ends, r["id"])
                self.assertEqual(x["nm"], RL.nm_of(RL.RIVER_LEGS[code]), r["id"])
                self.assertEqual(x["n"], RL.note(RL.RIVER_LEGS[code], x["port"]), r["id"])
                said.setdefault(x["port"], []).append(r["id"])
            if r["id"].startswith("gen-"):
                self.assertEqual({x["port"] for x in r.get("rivers") or []}, {n for n in name.values() if n in ends}, r["id"])
        self.assertIn("Sunndalsora", said)
        self.assertEqual(RL.nm_of(RL.RIVER_LEGS["FRURO"]), 65)

    def test_the_web_prints_the_note_where_the_ports_of_a_lane_a_route_and_a_pair_are_printed(self):
        for f in ("LaneView", "RouteView"):
            self.assertIn("<RiverNotes", read("web", "src", "components", "views", f + ".tsx"), f)
        self.assertIn("<RiverNotes", read("web", "src", "components", "RouteFinder.tsx"))
        self.assertIn("river: file.rivers?.[p[0]]", read("web", "src", "lib", "freight.ts"))
        self.assertIn("the line runs straight from the port to Honfleur", RL.note(RL.RIVER_LEGS["FRURO"], "Rouen"))


class E2PlantBasis(unittest.TestCase):
    # FNCH H5 (GV7B.5): the loading of refined products at the refinery towns of the EIA briefs (the brief names the refinery, not the berth, and says
    # nothing of which refinery exports); FNCI adds Si Racha (Thailand), whose note says the same
    PLANT_ROWS = {("TUR", "TRERE"), ("TUR", "TRISK"), ("BRA", "BRVLC"), ("MYS", "MYPGG"), ("MYS", "MYPDI"), ("IND", "INBOM"), ("IND", "INVAD"), ("THA", "THSRI")}
    PLANT_NOTE = "(the page names the plant, not a cargo at a port)"  # the words that end the note of such a row of port_pages.py

    def test_turkish_exports_of_the_three_groups_load_at_the_steel_works_by_the_coast_rule(self):
        """The page gives no direction: Iskenderun is a row for both roles (it was a discharge row, and the exports to the Mediterranean loaded at
        Izmir, the general port of the country). The Black Sea partners take Eregli, the others Iskenderun, with the basis of the row."""
        roles = {r.code: r.role for r in P.G["TUR"] if r.code in ("TRERE", "TRISK") and r.basis}
        self.assertEqual(roles, {"TRERE": "both", "TRISK": "both"})
        for g in ("ferrous-scrap", "pig-iron", "dri"):
            self.assertEqual(P.assign("TUR", "ESP", g).main.load, "TRISK", g)
            self.assertEqual(P.assign("TUR", "ROU", g).main.load, "TRERE", g)
            self.assertEqual(P.basis_of("TUR", g, "load", "TRISK"), P.BASIS_PLANT)
        for g in ("ferro-silicon", "chromium-ore"):
            self.assertNotIn(P.assign("TUR", "ESP", g).main.load, ("TRERE", "TRISK"), g)

    def test_the_basis_is_after_the_other_direction_in_the_order_of_the_bases(self):
        self.assertEqual(P.BASIS_PLANT, "page names the plant, not the cargo")
        self.assertEqual(list(P.BASES).index(P.BASIS_PLANT), list(P.BASES).index(P.BASIS_OTHER) + 1)
        self.assertEqual(len(set(P.BASES)), len(P.BASES))

    def test_exactly_the_rows_that_say_so_carry_it(self):
        marked = {(iso, r.code) for iso, rs in P.G.items() for r in rs if r.basis and not r.note.endswith(self.PLANT_NOTE)}
        self.assertEqual(marked, self.PLANT_ROWS)
        from gateways import port_pages
        self.assertEqual({(iso, r.code) for iso, rs in P.G.items() for r in rs if r.basis} - self.PLANT_ROWS,
                         {(iso, row[0]) for iso, rows in port_pages.G.items() for row in rows if row[7] == "plant"})
        self.assertEqual({r.basis for rs in P.G.values() for r in rs if r.basis}, {P.BASIS_PLANT})

    def test_every_note_that_says_the_page_names_a_plant_and_not_the_cargo_is_marked_or_listed_as_left(self):
        """The sentences that decide, from the notes of every row of gateways/*.py (read for FNCE). A row whose note has one of the plant
        sentences takes the basis; the others of the scan are rows whose page names the cargo or the place and are left."""
        decided = ("the page names the plant, not its port or the cargo it takes",       # Iskenderun
                   "operates a large seaport, the Port of Erdemir, to import and export materials' (the page names no cargo)",  # Eregli
                   "That the cargo leaves from the Vila do Conde terminals is read from the two pages together",  # Alunorte
                   "and does not say which refinery exports",  # Pengerang, Port Dickson, Mumbai, Vadinar (FNCH)
                   "or says which refinery exports",  # Si Racha (FNCI: "No page names the berth or says which refinery exports")
                   self.PLANT_NOTE)  # the rows of December 2026
        for iso, rs in P.G.items():
            for r in rs:
                said = any(s in (r.note or "") for s in decided)
                self.assertEqual(bool(r.basis), said, (iso, r.code, r.families))

    def test_the_plant_rows_keep_their_port_and_basis_in_both_directions(self):
        for group in ("ferrous-scrap", "pig-iron", "dri"):
            for role in ("load", "discharge"):
                cands = {c: b for c, _, b in P.candidates("TUR", group, role)}
                self.assertEqual(cands["TRERE"], P.BASIS_PLANT, (group, role))
            self.assertEqual(P.candidates("TUR", group, "discharge")[0][0], "TRERE")
            self.assertEqual(P.basis_of("TUR", group, "load", "TRISK"), P.BASIS_PLANT)       # the page gives no direction
            self.assertEqual(P.basis_of("TUR", group, "discharge", "TRISK"), P.BASIS_PLANT)
            self.assertEqual(P.basis_of("TUR", group, "load", "TRERE"), P.BASIS_PLANT)
            self.assertEqual(P.source_of("TUR", group, "load", "TRISK"), ("wikipedia", "https://en.wikipedia.org/wiki/Erdemir"))
            self.assertEqual(P.source_of("TUR", group, "discharge", "TRISK"), ("wikipedia", "https://en.wikipedia.org/wiki/Erdemir"))
        # the source link stays, the groups the rows do not name are untouched
        self.assertNotEqual(P.basis_of("TUR", "steel", "load", P.gateway("TUR", "steel", "load")), P.BASIS_PLANT)
        self.assertEqual(P.basis_of("BRA", "alumina", "load", "BRVLC"), P.BASIS_PLANT)
        self.assertEqual(P.source_of("BRA", "alumina", "load", "BRVLC")[0], "wikipedia")
        self.assertEqual(P.basis_of("BRA", "iron-ore", "load", "BRTUB"), P.BASIS_PAGE)
        self.assertEqual(P.basis_of("BRA", "bauxite", "load", P.gateway("BRA", "bauxite", "load")) in (P.BASIS_PAGE, P.BASIS_LEGACY, P.BASIS_GENERAL), True)

    def test_a_row_takes_no_other_eighth_element(self):
        row = ("XXXXX", "z", ("a",), "load", "wikipedia", "u", "n")
        self.assertIsNone(P._gw(row).basis)
        self.assertEqual(P._gw(row + ("plant",)).basis, P.BASIS_PLANT)
        with self.assertRaises(ValueError):
            P._gw(row + ("page",))

    def test_the_files_name_the_new_basis_on_the_ports_that_use_it_and_nowhere_else(self):
        seen = set()
        for f in sorted(os.listdir(os.path.join(DATA, "freight", "pairs"))):
            p = load("freight", "pairs", f)
            self.assertEqual(p["bases"], list(P.PUBLIC_BASES), f)
            plant = p["bases"].index(P.BASIS_PLANT)
            for port in p["ports"]:
                if plant in port[4:6]:
                    seen.add((f[:-5], port[0]))
        groups = {g for g, _ in seen}
        self.assertTrue({"ferrous-scrap", "pig-iron", "dri", "alumina"} <= groups, seen)
        rows = defaultdict(set)
        for r in (r for rs in P.G.values() for r in rs if r.basis):
            for g in groups:
                if set(P._fams(g)) & r.families:
                    rows[g, r.code].add((r.src, r.url))
        self.assertLessEqual(seen, set(rows))
        self.assertLessEqual({"TRERE", "TRISK", "BRVLC", "MYPGG", "THSRI"}, {c for _, c in seen})
        for g, c in seen:
            lane = load("freight", "lanes", g + ".json")["ports"].get(c)
            if lane and lane["basis"] == P.BASIS_PLANT:  # the port's own record in a lane file is the weaker of its two roles (`as` holds both)
                self.assertIn((lane["s"], lane["url"]), rows[g, c], (g, c))

    def test_turkish_exports_load_at_the_steel_works_in_the_files_and_methodology_counts_them(self):
        n = 0
        for g in ("ferrous-scrap", "pig-iron", "dri"):
            p = load("freight", "pairs", g + ".json")
            cols = p["cols"]
            for r in p["rows"]:
                x = dict(zip(cols, r))
                if x["o"] == "TUR" and x["m"] in (0, 1) and x["load"] >= 0:
                    self.assertIn(p["ports"][x["load"]][0], ("TRISK", "TRERE"), (g, x["d"]))
                    n += 1
        self.assertGreaterEqual(n, 14)
        self.assertIn(f"no longer at Izmir alone: {n} pairs", read("METHODOLOGY.md"))

    def test_si_racha_loads_with_the_plant_basis_and_methodology_counts_its_pairs(self):
        """FNCI (FNCH's follow-up): the products row of Thailand, whose note says that no page says which refinery exports, takes the basis like the four of FNCH;
        the crude row of the same town (discharge) keeps the cargo basis."""
        self.assertEqual(P.basis_of("THA", "refined-products", "load", "THSRI"), P.BASIS_PLANT)
        self.assertNotEqual(P.basis_of("THA", "crude-oil", "discharge", "THSRI"), P.BASIS_PLANT)
        lane = load("freight", "lanes", "refined-products.json")
        self.assertEqual(lane["ports"]["THSRI"]["basis"], P.BASIS_PLANT)
        self.assertEqual([x["id"] for x in lane["lanes"] if x["load"] == ["THSRI"]], ["refined-products:THA-SGP"])
        p = load("freight", "pairs", "refined-products.json")
        i = [x[0] for x in p["ports"]].index("THSRI")
        rows = [dict(zip(p["cols"], r)) for r in p["rows"] if r[3] in (0, 1) and r[4] == i]
        self.assertEqual(p["bases"][p["ports"][i][4]], P.BASIS_PLANT)
        text = " ".join(read("METHODOLOGY.md").split())
        self.assertIn(f"it loads {len(rows)} pairs of Thailand's refined-products exports, {sum(r['kt'] for r in rows) / 1000:.2f} Mt in 2024", text)
        tha = load("countries", "profiles", "THA.json")["freight"]["exports"]
        self.assertEqual(next(x for x in tha if x["g"] == "refined-products")["ports"][0]["basis"], P.BASIS_PLANT)

    def test_the_methodology_shares_by_basis_are_the_files(self):
        """Share of 2024 pair-end tonnage by basis (METHODOLOGY section 3), recomputed from the pairs files as the text says."""
        tot, n = defaultdict(float), 0.0
        for f in sorted(os.listdir(os.path.join(DATA, "freight", "pairs"))):
            p = load("freight", "pairs", f)
            for r in p["rows"]:
                o, d, kt, m, lo, di = r[:6]
                if m not in (0, 1):
                    continue
                for idx, k in ((lo, 4), (di, 5)):
                    n += kt / 1000.0
                    tot["no port" if idx < 0 else (p["bases"][p["ports"][idx][k]] if p["ports"][idx][k] is not None else "none")] += kt / 1000.0
        meth = re.sub(r"\s+", " ", read("METHODOLOGY.md"))
        self.assertIn(f"two ends, {round(n):,} Mt", meth)
        self.assertLessEqual(set(tot), {*P.PUBLIC_BASES, "no port"})
        for key, word in (("page names the cargo", "page names the cargo"), ("general port of the country", "general port of the country"),
                          ("page names the cargo in the other direction", "other direction"), (P.BASIS_PLANT, "page names the plant"),
                          (P.BASIS_UNKNOWN, "port not known"), ("no port", "no port (not routed)")):
            self.assertIn(f"{word} {100 * tot[key] / n:.1f}%", meth, key)

    def test_the_web_lists_the_basis_wherever_it_lists_the_bases(self):
        self.assertIn("'page names the plant, not the cargo'", read("web", "src", "lib", "freight.ts"))
        freight = read("web", "src", "lib", "freight.ts")
        for basis in P.PUBLIC_BASES[1:4]:  # the words printed beside the port; the first basis needs none, and an unknown port has its own sentence
            self.assertIn(f"  '{basis}': '", freight)
        self.assertIn("const PORT_BASES = [" + ", ".join(f"'{b}'" for b in P.PUBLIC_BASES) + "];", read("web", "scripts", "validate-freight.mjs"))
        self.assertIn("'page names the plant, not the cargo'", read("web", "scripts", "validate-freight.mjs"))
        self.assertIn("page names the plant, not the cargo", read("web", "src", "types.ts"))
        self.assertIn("page names the plant, not the cargo", read("METHODOLOGY.md"))


class E3Data(unittest.TestCase):
    def test_the_generated_routes_that_are_one_product_of_a_page_carry_their_group(self):
        routes = load("freight", "routes.json")
        one = [r for r in routes if r.get("generated") and r["corridor"] and len({c["g"] for c in r["corridor"]}) == 1 and len({c["k"] for c in r["corridor"]}) == 1]
        self.assertEqual(len(one), len([r for r in routes if r.get("generated")]))
        self.assertIn("ammonia", {r["corridor"][0]["g"] for r in one})
        self.assertIn("coke", {r["corridor"][0]["g"] for r in one})


if __name__ == "__main__":
    unittest.main()
