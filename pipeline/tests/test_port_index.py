"""Tests of the port index of the search field (pipeline/freight/build_port_index.py), built from fixture pairs files.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_port_index.py"
"""
import glob
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "freight"))

import build_port_index as BPI  # noqa: E402

COLS = ["o", "d", "kt", "m", "load", "dis", "nm", "cls", "via", "alt", "f"]


def pairs_file(group, ports, rows, y=2024):
    return {"group": group, "k": group, "y": y, "s": "baci", "unit": "kt", "ports": ports, "cols": COLS, "rows": rows}


def row(o, d, kt, load, dis, flag):
    return [o, d, kt, 0, load, dis, 1000, 0, 0, 0, flag]


class PortIndex(unittest.TestCase):
    def build(self, files):
        with tempfile.TemporaryDirectory() as tmp:
            pdir = os.path.join(tmp, "pairs")
            os.mkdir(pdir)
            for name, doc in files.items():
                with open(os.path.join(pdir, f"{name}.json"), "w", encoding="utf-8") as fh:
                    json.dump(doc, fh)
            out = os.path.join(tmp, "ports.json")
            doc = BPI.build(pairs_dir=pdir, out=out)
            with open(out, encoding="utf-8") as fh:
                self.assertEqual(json.load(fh), doc)
            return {p["id"]: p for p in doc["ports"]}

    def test_counts_groups_and_largest_lane(self):
        wheat = pairs_file(
            "wheat",
            [["UAODS", "Odessa", "UKR", "bs", 0, None], ["EGALY", "Alexandria", "EGY", "med", None, 1]],
            [row("UKR", "EGY", 500, 0, 1, 4), row("UKR", "EGY", 900, 0, 1, 0)],
        )
        corn = pairs_file(
            "corn",
            [["UAODS", "Odessa", "UKR", "bs", 0, None], ["ESBCN", "Barcelona", "ESP", "med", None, 1]],
            [row("UKR", "ESP", 700, 0, 1, 4)],
        )
        p = self.build({"wheat": wheat, "corn": corn})
        self.assertEqual(set(p), {"UAODS", "EGALY", "ESBCN"})
        odessa = p["UAODS"]
        # n: the pairs that use the port, over every file; g: its groups, the largest tonnage first
        self.assertEqual(odessa["n"], 3)
        self.assertEqual(odessa["g"], ["wheat", "corn"])
        # the largest pair that has a lane page (flag 4): 700 kt of corn, not the 900 kt pair without one
        self.assertEqual(odessa["lane"], "corn:UKR-ESP")
        self.assertEqual(p["EGALY"]["lane"], "wheat:UKR-EGY")

    def test_a_port_with_no_lane_page_has_none(self):
        steel = pairs_file("steel", [["ANKRA", "Kralendijk", "ANT", "car", None, 0]], [row("CHN", "ANT", 10, None, 0, 0)])
        self.assertIsNone(self.build({"steel": steel})["ANKRA"]["lane"])

    def test_a_port_the_pairs_no_longer_use_is_not_kept(self):
        before = pairs_file("lpg", [["QAHLL", "Halul", "QAT", "g", 0, None]], [row("QAT", "CHN", 50, 0, None, 4)])
        after = pairs_file("lpg", [["QAHLL", "Halul", "QAT", "g", 0, None]], [row("QAT", "CHN", 50, None, None, 4)])
        self.assertIn("QAHLL", self.build({"lpg": before}))
        self.assertNotIn("QAHLL", self.build({"lpg": after}))

    def test_a_port_page_that_is_several_ports_has_the_lanes_of_all_of_them(self):
        """Los Angeles and Long Beach are two ports of the lanes and one page: its five largest lanes are those of both, whichever of the two is the page's own code."""
        crude = pairs_file("crude", [["USLGB", "Long Beach", "USA", "p", None, 0], ["USLAX", "Los Angeles", "USA", "p", None, 0], ["USHOU", "Houston", "USA", "g", None, 0]],
                           [row("BRA", "USA", 900, None, 0, 4), row("GUY", "USA", 800, None, 1, 4), row("MEX", "USA", 700, None, 2, 4), row("ECU", "USA", 50, None, 0, 0)])
        steel = pairs_file("steel", [["USLGB", "Long Beach", "USA", "p", None, 0]], [row("KOR", "USA", 850, None, 0, 4)])
        with tempfile.TemporaryDirectory() as tmp:
            os.mkdir(os.path.join(tmp, "pairs"))
            port = lambda i, name, code, engine: {"properties": {"id": i, "name": name, "locode": code, **({"engine": engine} if engine else {})}}
            for name, doc in (("pairs/crude.json", crude), ("pairs/steel.json", steel),
                              ("ports.geojson", {"features": [port("la-lb", "Los Angeles / Long Beach", "USLAX", ["USLGB"]), port("houston", "Houston", "USHOU", None)]})):
                with open(os.path.join(tmp, name), "w", encoding="utf-8") as fh:
                    json.dump(doc, fh)
            doc = BPI.build(pairs_dir=os.path.join(tmp, "pairs"), out=os.path.join(tmp, "p.json"), infra_ports=os.path.join(tmp, "ports.geojson"), routes_def=None)
        self.assertEqual(doc["assets"], {"port:la-lb": {"g": ["crude", "steel"], "lanes": ["crude:BRA-USA", "steel:KOR-USA", "crude:GUY-USA"]}})
        self.assertEqual({p["id"]: p.get("asset") for p in doc["ports"]}, {"USLGB": "port:la-lb", "USLAX": "port:la-lb", "USHOU": "port:houston"})

    def test_the_file_has_the_port_pages_that_are_several_ports(self):
        path = os.path.join(ROOT, "data", "freight", "ports.json")
        if not os.path.exists(path):
            self.skipTest("the index is not in this tree")
        with open(path, encoding="utf-8") as fh:
            doc = json.load(fh)
        by = {}
        for p in doc["ports"]:
            if p.get("asset"):
                by.setdefault(p["asset"], []).append(p)
        self.assertEqual(set(doc["assets"]), {a for a, rows in by.items() if len(rows) > 1})
        # every group of a port, not its three largest: the largest of the page can be the fourth of each of its ports
        served = {}
        for f in glob.glob(os.path.join(ROOT, "data", "freight", "pairs", "*.json")):
            with open(f, encoding="utf-8") as fh:
                d = json.load(fh)
            c = {k: i for i, k in enumerate(d["cols"])}
            for i in {r[c[col]] for r in d["rows"] for col in ("load", "dis")} - {None, -1}:
                served.setdefault(d["ports"][i][0], set()).add(d["group"])
        for a, x in doc["assets"].items():
            self.assertLessEqual(set(x["lanes"]), {lane for p in by[a] for lane in p.get("lanes", [])}, a)
            self.assertIn(x["lanes"][0], [p["lanes"][0] for p in by[a] if p.get("lanes")], a)
            self.assertLessEqual(set(x["g"]), {g for p in by[a] for g in {*p["g"], *served.get(p["id"], ())}}, a)

    def test_years_and_note(self):
        a = pairs_file("a", [["XX1", "One", "AAA", "z", 0, None]], [row("AAA", "BBB", 1, 0, None, 4)], y=2023)
        b = pairs_file("b", [["XX2", "Two", "BBB", "z", None, 0]], [row("AAA", "BBB", 1, None, 0, 4)], y=2024)
        with tempfile.TemporaryDirectory() as tmp:
            os.mkdir(os.path.join(tmp, "pairs"))
            for n, d in (("a", a), ("b", b)):
                with open(os.path.join(tmp, "pairs", f"{n}.json"), "w") as fh:
                    json.dump(d, fh)
            doc = BPI.build(pairs_dir=os.path.join(tmp, "pairs"), out=os.path.join(tmp, "p.json"))
        self.assertEqual(doc["y"], "2023-2024")
        self.assertEqual(doc["s"], "atlas")


if __name__ == "__main__":
    unittest.main()
