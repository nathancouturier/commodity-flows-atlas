"""The split files of the chokepoint pages (data/freight/chokepoint-lanes/<id>.json): one for every passage of the
catalogue, and together exactly the rows of the whole table. A passage page asks for its own file and falls back to the
whole table (1.8 MB) only when that file fails to load, so a missing file is a 404 on the public site and a download for
nothing.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_chokepoint_lanes.py"
"""
import glob
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FREIGHT = os.path.join(ROOT, "data", "freight")
SPLIT = os.path.join(FREIGHT, "chokepoint-lanes")
sys.path.insert(0, os.path.join(ROOT, "pipeline", "freight"))

import build_chokepoint_lanes as BCL  # noqa: E402


def load(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as f:
        return json.load(f)


class WriteSplit(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.doc = {"s": "atlas", "y": 2024, "unit": "Mt", "n": "note",
                    "groups": {"a": {"k": "x"}, "b": {"k": "y"}},
                    "chokepoints": {"one": [["a", "CHN", "JPN", 5.0, 1]], "two": [["a", "CHN", "KOR", 2.0, 0], ["b", "IND", "JPN", 1.0, 1]]}}

    def files(self):
        return sorted(os.path.basename(f)[:-5] for f in glob.glob(os.path.join(self.tmp.name, "*.json")))

    def test_a_passage_without_a_lane_gets_a_file_with_no_rows(self):
        BCL.write_split(self.doc, self.tmp.name, ["one", "two", "three"])
        self.assertEqual(self.files(), ["one", "three", "two"])
        three = load(self.tmp.name, "three.json")
        self.assertEqual(three["chokepoints"], {"three": []})
        self.assertEqual(three["groups"], {})
        self.assertEqual(three["n"], "note")
        self.assertEqual(set(load(self.tmp.name, "two.json")["groups"]), {"a", "b"})

    def test_a_file_of_a_passage_that_left_the_catalogue_and_has_no_rows_is_removed(self):
        BCL.write_split(self.doc, self.tmp.name, ["one", "two", "gone"])
        BCL.write_split(self.doc, self.tmp.name, ["one", "two"])
        self.assertEqual(self.files(), ["one", "two"])


class ByCoast(unittest.TestCase):
    """A pair of the United States whose coasts do not cross the same passages (`coasts` of the pairs file): the tonnage of the parts that cross, and two rows where a part
    has to cross the passage and another may, each with the tonnage of the whole pair after its own."""
    GATES = ["panama", "cape-horn", "suez"]
    PAIRS = {"group": "x", "k": "x", "y": 2024, "s": "cepii-baci", "seaborne": 40000.0, "gates": GATES,
             "cols": ["o", "d", "kt", "m", "load", "dis", "nm", "cls", "via", "alt", "f"],
             # the masks of a row are those of the lane it draws; the cut has its own
             "rows": [["BRA", "USA", 10000.0, 0, 0, 0, 4000, 0, 0, 0, 0], ["GUY", "USA", 8000.0, 0, 0, 0, 4300, 0, 0, 1, 0], ["CHL", "USA", 6000.0, 0, 0, 0, 5000, 0, 1, 0, 0],
                      ["ARG", "USA", 5000.0, 0, 0, 0, 7000, 0, 2, 0, 0], ["MEX", "USA", 4000.0, 2, 0, 0, 700, 0, 1, 0, 0]],
             "coasts": {"BRA-USA": [[0.6, 2, 0], [0.4, 0, 0]], "GUY-USA": [[0.75, 0, 1], [0.25, 0, 0]], "CHL-USA": [[0.5, 1, 0], [0.3, 0, 1], [0.2, 0, 0]],
                        "MEX-USA": [[0.9, 0, 0], [0.1, 1, 0]]}}
    WANT = {"cape-horn": [["x", "BRA", "USA", 6.0, 1, 10.0], ["x", "ARG", "USA", 5.0, 1]],
            "panama": [["x", "GUY", "USA", 6.0, 0, 8.0], ["x", "CHL", "USA", 3.0, 1, 6.0], ["x", "CHL", "USA", 1.8, 0, 6.0]]}

    def test_the_rows_of_the_passages(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name, doc in (("pairs/x.json", self.PAIRS), ("lanes/x.json", {"label": "X"}), ("catalogue.json", [{"id": g} for g in self.GATES])):
                os.makedirs(os.path.dirname(os.path.join(tmp, name)), exist_ok=True)
                with open(os.path.join(tmp, name), "w", encoding="utf-8") as f:
                    json.dump(doc, f)
            doc = BCL.build(os.path.join(tmp, "pairs"), os.path.join(tmp, "out.json"), os.path.join(tmp, "lanes"), None, os.path.join(tmp, "catalogue.json"))
            self.assertEqual(doc["chokepoints"], self.WANT)
            self.assertEqual(load(tmp, "out", "suez.json")["chokepoints"], {"suez": []})

    def test_the_estimates_and_the_country_profiles_cut_a_pair_in_the_same_way(self):
        import pandas as pd
        sys.path.insert(0, os.path.join(ROOT, "pipeline", "commodities"))
        import build_freight
        import build_profiles
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "x.json"), "w", encoding="utf-8") as f:
                json.dump({**self.PAIRS, "classes": ["x"], "ports": []}, f)
            rows = [r for r in build_freight.by_coast(build_freight.load_pairs(tmp)["x"]["rows"]) if r["m"] in (0, 1)]
        table = pd.DataFrame(self.PAIRS["rows"], columns=self.PAIRS["cols"])
        cut = build_profiles.by_coast(table[table["m"].isin([0, 1])], self.PAIRS["coasts"])
        self.assertAlmostEqual(sum(r["t"] for r in rows), 29, places=9)
        self.assertAlmostEqual(cut["kt"].sum(), 29000, places=6)
        for i, gate in enumerate(self.GATES):
            for sure in (1, 0):
                want = sum(r[3] for r in self.WANT.get(gate, []) if r[4] == sure)
                self.assertAlmostEqual(sum(r["t"] for r in rows if gate in r["via" if sure else "alt"]), want, places=9, msg=(gate, sure))
                masks = cut["via" if sure else "alt"].to_numpy().astype("int64")
                self.assertAlmostEqual(cut[masks >> i & 1 == 1]["kt"].sum() / 1000, want, places=6, msg=(gate, sure))
        self.assertIs(build_profiles.by_coast(table, None), table, "a group with no cut keeps its table")


@unittest.skipUnless(os.path.isdir(SPLIT) and os.path.exists(os.path.join(FREIGHT, "chokepoint-lanes.json")),
                     "the lane files are not in this tree")
class TrackedFiles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.whole = load(FREIGHT, "chokepoint-lanes.json")
        cls.passages = [c["id"] for c in load(ROOT, "pipeline", "freight", "chokepoints.json")]

    def test_every_passage_of_the_catalogue_has_its_file(self):
        have = {os.path.basename(f)[:-5] for f in glob.glob(os.path.join(SPLIT, "*.json"))}
        self.assertEqual(set(self.passages) - have, set())
        self.assertEqual(have - set(self.passages), set(), "a file for a passage that is not in the catalogue")

    def test_the_files_together_hold_exactly_the_rows_of_the_whole_table(self):
        rows = {}
        for cp in self.passages:
            part = load(SPLIT, cp + ".json")
            self.assertEqual(list(part["chokepoints"]), [cp])
            self.assertIsInstance(part["chokepoints"][cp], list)
            self.assertEqual(part["n"], self.whole["n"], cp)
            # the groups of a file are those its own rows use, with the entries of the whole table
            self.assertEqual(part["groups"], {g: self.whole["groups"][g] for g in {r[0] for r in part["chokepoints"][cp]}}, cp)
            rows[cp] = part["chokepoints"][cp]
        self.assertEqual({cp: r for cp, r in rows.items() if r}, self.whole["chokepoints"])
        self.assertEqual(sum(len(r) for r in rows.values()), sum(len(r) for r in self.whole["chokepoints"].values()))

    def test_a_pair_has_one_row_or_one_that_has_to_cross_and_one_that_may(self):
        """Two rows are rare (two in 2024) and a year may have none: ByCoast has the case."""
        for cp, rows in self.whole["chokepoints"].items():
            seen = {}
            for g, o, d, v, sure, *_ in rows:
                self.assertGreater(v, 0)
                seen.setdefault((g, o, d), []).append(sure)
            for pair, sures in seen.items():
                if len(sures) > 1:
                    self.assertEqual((sorted(sures), "USA" in pair), ([0, 1], True), (cp, pair))

    def test_a_row_that_is_a_part_of_its_pair_has_the_tonnage_of_the_pair_and_no_other_row_has_one(self):
        """The page of the passage prints "part of 9.96 Mt" beside such a row, whose link opens the page of the whole lane."""
        tables, n = {}, 0
        for cp, rows in self.whole["chokepoints"].items():
            for g, o, d, v, sure, *whole in rows:
                if g not in tables:
                    f = load(FREIGHT, "pairs", g + ".json")
                    c = {k: i for i, k in enumerate(f["cols"])}
                    tables[g] = (f.get("coasts") or {}, f["gates"], {(r[c["o"]], r[c["d"]]): r[c["kt"]] for r in f["rows"] if r[c["m"]] in (0, 1)})
                coasts, gates, kt = tables[g]
                parts = coasts.get(f"{o}-{d}")
                share = sum(p[0] for p in parts if p[1 if sure else 2] >> gates.index(cp) & 1) if parts else 1
                with self.subTest(cp=cp, pair=(g, o, d)):
                    self.assertAlmostEqual(v, kt[(o, d)] * share / 1000, delta=0.0006 + 0.0006 * v)
                    self.assertTrue(whole or abs(v - kt[(o, d)] / 1000) <= 0.0006 + 0.0006 * v, "a part that is less than its pair, as they are printed, says of what")
                    self.assertTrue(share < 1 or not whole, "a whole pair says nothing")
                    for w in whole:
                        self.assertAlmostEqual(w, kt[(o, d)] / 1000, delta=0.0006 + 0.0006 * w)
                        self.assertGreater(w, v)
                        n += 1
        self.assertGreater(n, 100)

    def test_the_rows_make_the_figures_of_the_passage(self):
        """The rows marked 1 of a cargo are its "at least" tonnage, with those marked 0 its "up to" where nothing caps it."""
        n = 0
        for c in load(FREIGHT, "chokepoints.json"):
            for e in c.get("estimates") or []:
                rows = [r for r in self.whole["chokepoints"].get(c["id"], []) if r[0] == e["p"]]
                least, most = sum(r[3] for r in rows if r[4]), sum(r[3] for r in rows)
                near = lambda v: 0.06 + 0.0006 * len(rows) if v >= 10 else 0.0006 * (1 + len(rows))  # the decimals the two files keep
                self.assertAlmostEqual(least, e["mt"][0], delta=near(least), msg=(c["id"], e["p"]))
                if "capped" not in (e.get("hi") or {}).get("n", ""):
                    self.assertAlmostEqual(most, e["mt"][1], delta=near(most), msg=(c["id"], e["p"]))
                n += 1
        self.assertGreater(n, 900)


if __name__ == "__main__":
    unittest.main()
