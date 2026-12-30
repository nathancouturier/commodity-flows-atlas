"""Fixes of the release review GR2 (package FR1b, data side) and of the documentation review GR3: shares of the tables
whose lines add up to more than the published world total (GR2.5), the rice conversion label (GR2.8), country names in
the notes (GR2.9), no repository path or code name in a text a visitor reads (GR2.11), thousands separators in notes
(GR2.12), the tonnages of the notes under the chokepoint estimates (three significant digits) and the 1 Mt floor of the
estimates (GR3.1).

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_final_fixes.py"
The tests of the data files read the files as the builders last wrote them.
"""
import glob
import json
import os
import re
import sys
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
for sub in ("trade", "freight", "commodities"):
    p = os.path.join(ROOT, "pipeline", sub)
    if p not in sys.path:
        sys.path.insert(0, p)

import build_commodities as B  # noqa: E402
import build_freight as BF  # noqa: E402

DATA = os.path.join(ROOT, "data")


def load(rel):
    return load_path(os.path.join(DATA, rel))


def load_path(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def tables(d):
    """Every Ranked table of a commodity file: (path, table)."""
    out = []

    def walk(o, path):
        if isinstance(o, dict):
            if isinstance(o.get("rows"), list) and "world" in o:
                out.append((path, o))
            for k, v in o.items():
                walk(v, f"{path}/{k}")
        elif isinstance(o, list):
            for i, v in enumerate(o):
                walk(v, f"{path}/{i}")

    walk(d, "")
    return out


class LinesOverTheWorldTotal(unittest.TestCase):
    """GR2.5: where the country lines add up to more than the published world total, the shares rest on the sum."""

    def test_ranked_moves_the_shares_to_the_sum(self):
        t = B.ranked([("CHN", 60.0), ("IND", 30.0), ("USA", 12.0)], 2025, "usgs-mcs", "kt", world=100.0, n="USGS")
        self.assertEqual((t["world"], t["worldPublished"]), (102.0, 100.0))
        self.assertIn("102 kt, more than the published world total of 100 kt", t["n"])
        self.assertTrue(t["n"].startswith("USGS; "))
        self.assertAlmostEqual(sum(r["v"] / t["world"] for r in t["rows"]), 1.0)

    def test_the_source_s_other_line_is_one_of_the_lines(self):
        t = B.ranked([("CHN", 60.0), ("IND", 30.0)], 2025, "usgs-mcs", "kt", world=100.0, other=15.0)
        self.assertEqual((t["world"], t["worldPublished"]), (105.0, 100.0))
        t = B.ranked([("CHN", 60.0), ("IND", 30.0)], 2025, "usgs-mcs", "kt", world=100.0, other=10.0)  # equal: unchanged
        self.assertEqual(t["world"], 100.0)
        self.assertNotIn("worldPublished", t)

    def test_a_table_within_the_rounding_of_the_world_total_is_left_alone(self):
        t = B.ranked([("CHN", 60.0), ("IND", 40.02)], 2025, "eia-intl", "kt", world=100.0)  # 0.02% over
        self.assertEqual(t["world"], 100.0)
        self.assertNotIn("worldPublished", t)

    def test_no_table_prints_shares_above_100_percent(self):
        checked = 0
        for p in sorted(glob.glob(os.path.join(DATA, "commodities", "*.json"))):
            d = load_path(p)
            if not isinstance(d, dict):
                continue
            for path, t in tables(d):
                lines = sum(r["v"] for r in t["rows"]) + (t.get("other") or 0)
                where = (os.path.basename(p), path)
                self.assertLessEqual(lines, t["world"] * (1 + B.LINES_OVER_WORLD) + 1e-6, where)
                if "worldPublished" in t and t["world"] > t["worldPublished"]:  # the table's own lines are only the drawn ones
                    self.assertIn("shares are computed on the sum", t["n"], where)
                    checked += 1
        self.assertGreaterEqual(checked, 17)

    def test_the_reviewed_tables(self):
        mn = load("commodities/manganese.json")
        self.assertEqual((mn["reserves"]["world"], mn["reserves"]["worldPublished"]), (1798000, 1700000))
        self.assertEqual(mn["summary"]["reserves"]["v"], 1700000)  # the key figure is the published total
        for cid, sec, pub in (("pgm", "reserves", 76000), ("rare-earths", "reserves", 85000000), ("bauxite", "refinery", 150)):
            t = load(f"commodities/{cid}.json")[sec]
            self.assertEqual(t["worldPublished"], pub, (cid, sec))
            self.assertGreater(t["world"], pub, (cid, sec))


class Labels(unittest.TestCase):
    def test_the_rice_conversion_is_not_an_estimate(self):
        """GR2.8: paddy to milled equivalent at a stated factor is an Atlas conversion; the factor's source stays in the note."""
        d = load("commodities/rice.json")
        f = next(x for x in d["flows"] if (x["o"], x["d"]) == ("KHM", "VNM"))
        self.assertEqual(f["s"], "atlas")
        self.assertNotIn("est", f)
        self.assertTrue(f["n"].startswith("Atlas conversion"), f["n"])
        self.assertIn("USDA PSD milling rate", f["n"])
        # no flow of any page is sourced `atlas` with the words of an estimate and no estimate mark
        for p in glob.glob(os.path.join(DATA, "commodities", "*.json")):
            doc = load_path(p)
            for x in (doc.get("flows") or []) if isinstance(doc, dict) else []:
                if x.get("s") == "atlas" and not x.get("est"):
                    self.assertFalse(x["n"].startswith("Atlas estimate"), (os.path.basename(p), x["o"], x["d"]))
        self.assertIn("marked Atlas conversion", " ".join(d["notes"]))

    def test_notes_name_countries_not_codes(self):
        """GR2.9: "top exporters DR Congo 2.21 Mt, Chile 2.16 Mt", and no pair of codes in a discrepancy."""
        cu = load("commodities/copper.json")
        self.assertTrue(any("top exporters DR Congo 2.21 Mt, Chile 2.16 Mt" in n for n in cu["notes"]), cu["notes"])
        codes = {c["c"] for c in load("countries/index.json")}
        for p in glob.glob(os.path.join(DATA, "commodities", "*.json")):
            doc = load_path(p)
            if not isinstance(doc, dict):
                continue
            for n in (doc.get("notes") or []) + (doc.get("discrepancies") or []):
                for m in re.finditer(r"(?<![A-Za-z0-9/_.-])([A-Z]{3})(?![A-Za-z0-9_-])", n):
                    self.assertNotIn(m.group(1), codes, (os.path.basename(p), n[:120]))


# what a visitor must not read: a repository path or a code name
CODE_WORDS = re.compile(r"data/|pipeline/|\.json\b|\.py\b|\.csv|\.gz\b|vessel_rules|METHODOLOGY\.md|README\.md|\b[a-z]+_[a-z_]+\(\)")


STATUS_FILE = os.path.join("_status", "updates.json")


def published_text_problems(data_dir):
    """[(file, place, word)] for every string of every .json and .geojson file under ``data_dir`` that holds a repository path or a code name.

    Three kinds of string are not read: a link (a `url` or `src` key, or a text that starts with http), the `access` and `use` of the source registry
    (they are for DATA_SOURCES.md and the site does not print them), and `last_error` of an entry of `sources` in `_status/updates.json`: that key, in that
    file, at that place only. `last_error` is the raw error of a failed run (an exception's text, the first line of a checker's errors) and keeps the names
    of the scripts and the paths of the files on purpose, for the person who reads the issue "Data update failing: <source>" and maintains the atlas. The
    site never reads it (the test that no file of web/src or of the scripts of web/scripts names it is below), so a visitor never meets it. Every other
    string of the status file, the `state` of an entry included, is read like any other text."""
    bad = []
    for p in sorted(glob.glob(os.path.join(data_dir, "**", "*.json"), recursive=True) + glob.glob(os.path.join(data_dir, "**", "*.geojson"), recursive=True)):
        registry = p.endswith("sources.json")
        status_file = os.path.relpath(p, data_dir) == STATUS_FILE

        def walk(o, path, keys):
            if isinstance(o, str):
                key = path.rsplit("/", 1)[-1]
                if key in ("url", "src") or o.startswith("http") or (registry and key in ("access", "use")):
                    return
                if status_file and len(keys) == 3 and keys[0] == "sources" and keys[2] == "last_error" and all(isinstance(k, str) for k in keys):
                    return
                text = re.sub(r"https?://\S+", "", o)  # a link inside a sentence is a link, not a repository path
                if CODE_WORDS.search(text):
                    bad.append((os.path.relpath(p, data_dir), path[-40:], CODE_WORDS.search(text).group(0)))
            elif isinstance(o, dict):
                for k, v in o.items():
                    walk(v, f"{path}/{k}", keys + (k,))
            elif isinstance(o, list):
                for i, v in enumerate(o):
                    walk(v, f"{path}/{i}", keys + (i,))

        walk(load_path(p), "", ())
    return bad


class NoRepositoryInTheTexts(unittest.TestCase):
    """No repository path or code name in a text of the published data that a visitor can read. A url is a link, not a text; the `access` and `use` of the
    registry are for DATA_SOURCES.md and are not printed by the site; the raw `last_error` of a failed run is for the maintainer and is never shown (see
    `published_text_problems`)."""

    def test_published_texts(self):
        self.assertEqual(published_text_problems(DATA)[:10], [])

    def test_the_site_never_reads_last_error(self):
        """The rule above does not read `last_error` of the status file because nothing that a visitor sees copies it. This holds that: no file of web/src, no
        script of web/scripts that is not a test (*.test.mjs), neither web/index.html nor a file of web/public (the data folder, which is linked there, apart)
        names the key. A page or a script that shows the raw error must first have the failure texts written in plain words (no script name, no path),
        because the rule would then have to read that field again."""
        web = os.path.join(ROOT, "web")
        paths = [os.path.join(web, "index.html")]
        for sub in ("src", "scripts", "public"):
            for base, dirs, files in os.walk(os.path.join(web, sub)):
                # web/public/data is the data folder itself: its status file holds the key, and the rule above is what reads the data
                dirs[:] = [d for d in dirs if d != "node_modules" and not (sub == "public" and base == os.path.join(web, sub) and d == "data")]
                paths += [os.path.join(base, name) for name in files if not (sub == "scripts" and name.endswith(".test.mjs"))]
        found = []
        for path in paths:
            try:
                with open(path, encoding="utf-8") as f:
                    if "last_error" in f.read():
                        found.append(os.path.relpath(path, ROOT))
            except (OSError, UnicodeDecodeError):
                continue  # a binary file (an image, a font) holds no source text
        self.assertEqual(found, [], "the raw error of a failed run, `last_error`, is not read by the site; the rule on the published texts leaves it out for that reason. "
                                    "Writing plain failure texts (no script name, no path) must come before web/index.html or any file under web/src, web/scripts "
                                    "or web/public reads it.")

    def test_the_atlas_source_label_is_plain(self):
        atlas = next(s for s in load("sources.json") if s["id"] == "atlas")
        self.assertEqual(atlas["name"], "Commodity Flows Atlas estimate (derived; method in the About window)")

    def test_class_notes_use_plain_words(self):
        for c in load("freight/vessel-classes.json"):
            self.assertNotRegex(c["notes"], r"vessel_rules|\(\)|pipeline/", c["id"])


class ChokepointNotes(unittest.TestCase):
    def test_thousands_separators(self):
        """GR2.12: a total of 1,000 or more is printed with the separator, in the route notes and elsewhere."""
        for rel in ("freight/routes.json", "freight/chokepoints.json"):
            txt = json.dumps(load(rel), ensure_ascii=False)
            self.assertEqual(re.findall(r"(?<![\d,.])\d{4,}(?:\.\d+)? Mt\b", txt)[:5], [], rel)
        routes = load("freight/routes.json")
        self.assertTrue(any("of 1,874 Mt seaborne crude oil" in json.dumps(r) for r in routes))

    def test_tonnages_of_the_notes_have_three_significant_digits(self):
        self.assertEqual([BF.mtn(v) for v in (40.64, 126.4, 0.906, 6.272, 1874.37, 9.999, 22.14)],
                         ["40.6 Mt", "126 Mt", "0.906 Mt", "6.27 Mt", "1,874 Mt", "10 Mt", "22.1 Mt"])
        chk = {c["id"]: c for c in load("freight/chokepoints.json")}
        lpg = next(e for e in chk["hormuz"]["estimates"] if e["p"] == "lpg")
        self.assertTrue(lpg["f"]["n"].startswith("at least 40.6 Mt of 129 Mt of seaborne LPG"), lpg["f"]["n"][:80])
        self.assertEqual(lpg["mt"][0], 40.6)  # the page prints the same figure

    def test_the_floor_applies_to_the_up_to_figure_the_page_prints(self):
        """GR3.1: an entry has 2% of its group or 1 Mt, on the "up to" figure after the PortWatch cap. The unit was
        right (Mt against Mt): four entries passed on the uncapped sum and were then capped under the floor."""
        n = passages = 0
        for c in load("freight/chokepoints.json"):
            for e in c.get("estimates") or []:
                up = e.get("hi", e["f"])["v"]  # share of the group, %
                self.assertTrue(e["mt"][1] >= BF.EST_MIN_MT or up >= 100 * BF.EST_MIN_SHARE - 0.05, (c["id"], e["p"], e["mt"], up))
                n += 1
            passages += bool(c.get("estimates"))
        # 490 entries before package L1; its eight groups of minor metals add 108 and its transit rows one (copper
        # concentrate at the Cape of Good Hope), under the same floor; the ten groups of fertilisers and sulphur of package NC1 add 122
        # package NC2: the eight groups of grains, oilseeds and pulses add 101 (822)
        # package NC3: the nine groups of metal bulks add 114 (936)
        # package FNCA: the Saudi and Russian fertiliser and sulphur lanes load at their legacy ports and Turkey's scrap, pig iron and DRI reach its steel works
        # (the Bosphorus entries of sulphur, ammonia and UAN went under the floor; the other estimates moved), and France loads on the Channel: 935
        # package FNCB: the cap of the "up to" figure is applied only below PW_NEAR (85%) of PortWatch's volume of the type, so the estimates that the new dry-bulk
        # groups had taken under the floor are back, and the two fertiliser groups (ammonium nitrate with limestone, two-nutrient compounds) add their own: 968
        # package FNCF: Mozambique's coke is left out of the frame (clean.DROP), and its Hormuz entry of coke goes under the floor: 967
        # block 7 of December 2026: the ports read again on their own pages move the estimates of several groups over or under the floor (test_fncb.py,
        # MOVED_ESTIMATES, names those that left): 969
        # block 8: between two mainland countries of the European Union only the tonnes that port statistics count sail, and a trade that no port statistic
        # splits has no ship: 961
        # the lanes into the United States end where the customs record of the imports says, and a pair of the United States counts by the share of each coast: rice at
        # Panama goes under the floor and cotton comes back over it: 961
        # the smaller trades into the United States end where the same record says, and the sugar of Colombia and of Guatemala and the fertilisers that Guatemala buys take a port on the Pacific:
        # sugar and diammonium phosphate at Panama and silico-manganese at Sunda come over the floor: 964
        # the nitrogen solutions of Russia, whose port was not known, may load at Novorossiysk, and come over the floor at the Turkish Straits: 965
        self.assertEqual((n, passages), (965, 20))
        # These four were under the floor on the released site because the PortWatch cap had emptied their "up to" figure (Suez and Bab el-Mandeb
        # dry bulk and tankers, Torres Strait tankers: the atlas's "at least" tonnage is above PortWatch's volume there). Since package FNCB the cap by
        # subtraction is not applied above 85% of PortWatch's volume (FNCD: the whole volume of the type caps it there, no cap under an alert) and the floor reads the
        # figure that is published, so they are published, with their note.
        # Block 7 of December 2026: Papua New Guinea's palm oil loads at Kimbe, the port of its plantations on New Britain, and no longer at Port Moresby,
        # so it leaves to the north and the entry of the Torres Strait is gone.
        back = {("suez", "soybeans"), ("bab-el-mandeb", "soybeans"), ("bab-el-mandeb", "soymeal")}
        have = {(c["id"], e["p"]) for c in load("freight/chokepoints.json") for e in c.get("estimates") or []}
        self.assertEqual(back & have, back)
        self.assertNotIn(("torres", "palm-oil"), have)
        png = [r for r in load("freight/pairs/palm-oil.json")["rows"] if r[0] == "PNG" and r[4] >= 0]
        ports = load("freight/pairs/palm-oil.json")["ports"]
        self.assertEqual({ports[r[4]][0] for r in png}, {"PGKIM"})
        self.assertEqual(BF.EST_MIN_MT, 1.0)  # Mt: the pairs table is read in Mt (kt / 1e3)


if __name__ == "__main__":
    unittest.main()
