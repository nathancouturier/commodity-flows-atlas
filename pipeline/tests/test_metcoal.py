"""Tests of the Main flows block of the Metallurgical coal page: metallurgical coal by pair of countries, from the exporters' own statistics
(Queensland's coal sales by destination, EIA's exports of rank metallurgical of the United States), kept apart from the customs group `coal`.

1  the tracked cache (pipeline/cache/metcoal_*.csv, metcoal_meta.json) and its totals
2  the definition guard: PCI counted with the coking coals, or the series breaks in 2022
3  the meta file: the credit words, the dates, the hash of the raw file; the guard on the 2024 totals (a tolerance, not an exact figure)
4  the page: the flows of data/commodities/met-coal.json and the definitions printed under them
5  the notes of the page: every figure they print is recomputed here from the cache, and no other percentage is printed
6  the registry: the two sources, their licence texts, DATA_SOURCES.md and NOTICE.md
7  the layer is not a part of customs coal (why no builder may subtract one from the other)
8  without raw/: the reader names no path under raw/, and the extractor leaves the cache as it is
9  the web: the rules of the Main flows block are tested on fixtures in web/scripts/flow-sources.test.mjs (npm test)
10 the figures that METHODOLOGY types for the layer are the cache's and the page's
11 the export price: pipeline/cache/metcoal_price.json against COAL.txt, the extractor's --price path and its stops, the quoted definition, the registry text

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_*.py"
No test reads raw/: they read the cache and the data files as the builders last wrote them. The tests of 11 that compare the cache with the bulk file read
COAL.zip when it is on the machine (raw/eia/coal/COAL.zip, or the path in the environment variable METCOAL_COAL_ZIP) and skip otherwise.
"""
import contextlib
import csv
import hashlib
import html as H
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
for sub in ("trade", "freight", "commodities"):
    sys.path.insert(0, os.path.join(ROOT, "pipeline", sub))
sys.path.insert(0, os.path.join(ROOT, "pipeline"))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "tests"))

import build_commodities as B  # noqa: E402
import clean as C  # noqa: E402
import extract_metcoal as X  # noqa: E402
import metcoal  # noqa: E402
import saved_pages  # noqa: E402
from common import constants as CN  # noqa: E402

DATA = os.path.join(ROOT, "data")
CACHE = os.path.join(ROOT, "pipeline", "cache")
QLD, EIA = "qld-coal-sales", "eia-coal"
YEAR = 2024


def load(*parts):
    with open(os.path.join(DATA, *parts), encoding="utf-8") as f:
        return json.load(f)


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


def open_bytes(path):
    with open(path, "rb") as f:
        return f.read()


def page():
    return load("commodities", "met-coal.json")


class Cache(unittest.TestCase):
    """1"""

    def test_the_three_files_and_their_columns(self):
        for name in ("metcoal_pairs.csv", "metcoal_ports.csv", "metcoal_meta.json"):
            self.assertTrue(os.path.exists(os.path.join(CACHE, name)), name)
        head = lambda n: read("pipeline", "cache", n).splitlines()[0]  # noqa: E731
        self.assertEqual(head("metcoal_pairs.csv"), "src,o,d,year,coal_type,kind,tonnes")
        self.assertEqual(head("metcoal_ports.csv"), "src,year,d,port,kind,tonnes")

    def test_sources_kinds_and_countries(self):
        iso = {c["c"] for c in load("countries", "index.json")} | {p["c"] for p in json.loads(read("pipeline", "geo", "places_extra.json"))}
        d = metcoal.load()
        self.assertEqual({r[0] for r in d["pairs"]}, {QLD, EIA})
        self.assertEqual({r[5] for r in d["pairs"]}, {"metallurgical", "thermal"})
        self.assertEqual({(r[0], r[1]) for r in d["pairs"]}, {(QLD, "AUS"), (EIA, "USA")})
        for r in d["pairs"]:
            self.assertIn(r[2], iso, r)  # no aggregate, no "Unknown", no world row
            self.assertGreater(r[6], 0, r)
        self.assertEqual({(r[0], r[4]) for r in d["pairs"]},
                         {(QLD, "hard-coking"), (QLD, "semi-soft"), (QLD, "pci"), (QLD, "thermal"), (EIA, "metallurgical"), (EIA, "steam")})
        self.assertEqual(len({(r[0], r[1], r[2], r[3], r[4]) for r in d["pairs"]}), len(d["pairs"]), "one row per source, destination, year and coal type")

    def test_queensland_2024(self):
        # consistency of the cache with itself: the figures of the publisher are not typed here (a revision of the workbook changes them)
        pairs = metcoal.pairs(QLD, YEAR)
        ct = {k: sum(metcoal.coal_types(QLD, YEAR, d).get(k, 0) for d in pairs) for k in ("hard-coking", "semi-soft", "pci")}
        self.assertEqual(sum(ct.values()), sum(pairs.values()), "the metallurgical coal is the three types, nothing else")
        self.assertGreater(len(pairs), 20)
        ports = metcoal.ports(QLD, YEAR)
        self.assertEqual(sorted(ports), ["Abbot Point", "Dalrymple Bay", "Gladstone Port", "Hay Point"])
        self.assertLessEqual(abs(sum(ports.values()) - sum(pairs.values()) - metcoal.meta(QLD)["unallocated"].get(f"{YEAR}-metallurgical", 0)), len(pairs))

    def test_eia_2024(self):
        m = metcoal.meta(EIA)["totals"][f"{YEAR}-metallurgical"]
        self.assertEqual(m["tonnes"], round(m["short_tons"] * CN.TONNES_PER_SHORT_TON), "the factor of common/constants.py")
        pairs = metcoal.pairs(EIA, YEAR)
        self.assertLessEqual(abs(sum(pairs.values()) - m["tonnes"]), len(pairs))  # each row is rounded to a tonne
        ds = metcoal.ports(EIA, YEAR)
        self.assertLessEqual(abs(sum(ds.values()) - m["tonnes"]), 0.005 * m["tonnes"])
        for name in ("Norfolk, VA", "Mobile, AL", "Baltimore, MD", "Buffalo, NY", "New Orleans, LA"):
            self.assertIn(name, ds)
        self.assertGreater(ds["Norfolk, VA"], max(v for k, v in ds.items() if k != "Norfolk, VA"))
        ind, chn = metcoal.districts(EIA, YEAR, "IND"), metcoal.districts(EIA, YEAR, "CHN")
        self.assertGreater(ind["Norfolk, VA"] / sum(ind.values()), 0.5)
        self.assertGreater(chn["Baltimore, MD"] / sum(chn.values()), 0.3)

    def test_queensland_ports_add_to_the_pairs_2022_to_2025(self):
        for y in (2022, 2023, 2024, 2025):
            for kind in ("metallurgical", "thermal"):
                pairs = sum(metcoal.pairs(QLD, y, kind).values()) + metcoal.meta(QLD)["unallocated"].get(f"{y}-{kind}", 0)
                self.assertLessEqual(abs(pairs - sum(metcoal.ports(QLD, y, kind).values())), 3, f"{y} {kind}")  # one tonne of rounding per row

    def test_eia_districts_add_to_the_destinations(self):
        for kind in ("metallurgical", "thermal"):
            self.assertLessEqual(abs(sum(metcoal.pairs(EIA, YEAR, kind).values()) - sum(metcoal.ports(EIA, YEAR, kind).values())), 0.005 * 5e7, kind)
        # the destination-by-district rows of one destination add to the pair
        rows = [r for r in metcoal.load()["ports"] if r[0] == EIA and r[1] == YEAR and r[2] == "IND" and r[4] == "metallurgical"]
        self.assertAlmostEqual(sum(r[5] for r in rows), metcoal.pairs(EIA, YEAR)["IND"], delta=len(rows))

    def test_a_year_the_cache_does_not_hold_raises(self):
        with self.assertRaises(ValueError) as cm:
            metcoal.pairs(QLD, 2031)
        self.assertIn("extract_metcoal.py", str(cm.exception))
        with self.assertRaises(ValueError):
            metcoal.pairs(EIA, 2031)


class Definition(unittest.TestCase):
    """2"""

    def test_pci_with_the_coking_coals_is_continuous_across_2022_and_semi_soft_alone_is_not(self):
        def tot(y, types):
            return sum(metcoal.coal_types(QLD, y, d).get(k, 0) for d in metcoal.pairs(QLD, y) for k in types)
        whole = tot(2022, ("hard-coking", "semi-soft", "pci")) / tot(2021, ("hard-coking", "semi-soft", "pci")) - 1
        semi = tot(2022, ("semi-soft",)) / tot(2021, ("semi-soft",)) - 1
        self.assertLess(abs(whole), 0.06, "the three metallurgical types together move by less than 6% from 2021 to 2022")
        self.assertGreater(abs(semi), 0.20, "semi-soft coking alone breaks in 2022: PCI was inside it before")
        self.assertEqual(tot(2021, ("pci",)), 0, "PCI is reported apart from 2022 only")
        self.assertGreater(tot(2022, ("pci",)), 0)


class Meta(unittest.TestCase):
    """3"""

    def test_queensland_credit_and_dates(self):
        m = metcoal.meta(QLD)
        self.assertIn("Department of Natural Resources and Mines, Manufacturing and Regional and Rural Development (NRMMRRD)", m["credit"])
        # the dates are the workbook's own, read by the extractor: compared with the meta file where they are printed (Words, NoPrintedDate), not typed here
        self.assertRegex(m["current_as_at"], r"^Current as at [A-Z][a-z]+ \d{4}$")
        self.assertRegex(m["data_through"], r"^Data through to \d{1,2} [A-Z][a-z]+ \d{4}$")
        self.assertIn("may be revised", m["revised"])
        self.assertIn("not to be considered attributable to the Department", m["disclaimer"])
        self.assertEqual(m["credit"], "Source: Department of Natural Resources and Mines, Manufacturing and Regional and Rural Development (NRMMRRD)", "the About sheet's words")
        self.assertTrue(m["disclaimer_full"].endswith(m["disclaimer"]), "the whole disclaimer of the About sheet ends with the sentence on derived conclusions")
        self.assertIn("The Department is not responsible for data that is misrepresented, misinterpreted or altered in any way.", m["disclaimer_full"])
        self.assertRegex(m["file"]["sha256"], r"^[0-9a-f]{64}$")
        # a year with fewer than four quarters is no calendar year: the years kept start at FIRST_YEAR and run to the last full one, the others come after
        first, last = re.fullmatch(r"coal-sales-data-(\d{4})-(\d{4})\.xlsx", m["file"]["name"]).groups()
        self.assertEqual((int(first), int(last)), (X.FIRST_YEAR, max(m["years"] + m["excluded_years"])), "the file name says the years it holds")
        self.assertEqual(m["years"], list(range(X.FIRST_YEAR, max(m["years"]) + 1)))
        self.assertTrue(all(y > max(m["years"]) for y in m["excluded_years"]), "a year left out has fewer than four quarters: it comes after the last full year")
        self.assertIn(str(max(m["years"] + m["excluded_years"])), m["data_through"])
        self.assertIn("PCI", m["definition"])
        self.assertIn("New South Wales", m["definition"])

    def test_eia_definition_and_file(self):
        m = metcoal.meta(EIA)
        self.assertRegex(m["file"]["sha256"], r"^[0-9a-f]{64}$")
        self.assertRegex(m["file_date"], r"^\d{4}-\d{2}-\d{2}$")
        self.assertEqual(m["file_date"], X.EIA_FILE_DATE, "the constant of the extractor is what the meta file holds")
        self.assertEqual(m["tonnes_per_short_ton"], CN.TONNES_PER_SHORT_TON)
        self.assertIn("does not define the rank", m["definition"])
        self.assertEqual(m["credit"], "Source: U.S. Energy Information Administration")
        self.assertEqual(m["years"], list(range(X.FIRST_YEAR, max(m["years"]) + 1)), "every year from the first one the page reads, with none missing")
        for k, v in m["checks"].items():  # the checks of the extractor, for every year kept
            self.assertLessEqual(abs(v["destinations_gap"]) / v["world_short_tons"], 0.005, k)
            self.assertLessEqual(abs(v["districts_gap"]) / v["world_short_tons"], 0.005, k)

    def test_the_guard_on_2024_is_a_tolerance_recorded_in_the_meta_file(self):
        """The 2024 total is a guard against a changed definition, not against a revision (a new workbook may revise 2024)."""
        for src in (QLD, EIA):
            g = metcoal.meta(src)["guard_2024"]
            self.assertEqual(g["reference"], X.GUARD_2024[src])
            self.assertLessEqual(abs(g["read"] / g["reference"] - 1), X.GUARD_TOLERANCE, src)
            self.assertAlmostEqual(g["difference_pct"], (g["read"] / g["reference"] - 1) * 100, places=3)
        self.assertEqual(X.GUARD_TOLERANCE, 0.02)

    def _guard(self, qld, eia):
        """check_2024 on a cache whose 2024 totals are the given ones: returns (stops or None, meta)."""
        pairs = [(QLD, "AUS", "IND", 2024, "hard-coking", "metallurgical", qld), (EIA, "USA", "IND", 2024, "metallurgical", "metallurgical", round(eia * CN.TONNES_PER_SHORT_TON))]
        meta = {QLD: {"years": [2024]}, EIA: {"years": [2024], "tonnes_per_short_ton": CN.TONNES_PER_SHORT_TON, "totals": {"2024-metallurgical": {"short_tons": eia}}}}
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                X.check_2024(pairs, meta)
        except SystemExit as e:
            return str(e), meta
        return None, meta

    def test_a_revision_inside_the_tolerance_goes_on_and_is_written_to_the_meta_file(self):
        stop, meta = self._guard(round(X.GUARD_2024[QLD] * 1.01), round(X.GUARD_2024[EIA] * 0.985))
        self.assertIsNone(stop)
        self.assertAlmostEqual(meta[QLD]["guard_2024"]["difference_pct"], 1.0, places=1)
        self.assertAlmostEqual(meta[EIA]["guard_2024"]["difference_pct"], -1.5, places=1)
        stop, meta = self._guard(X.GUARD_2024[QLD], X.GUARD_2024[EIA])
        self.assertIsNone(stop)
        self.assertEqual(meta[QLD]["guard_2024"]["difference_pct"], 0)

    def test_a_change_beyond_the_tolerance_stops_with_what_to_look_at(self):
        stop, _ = self._guard(round(X.GUARD_2024[QLD] * 1.03), X.GUARD_2024[EIA])
        self.assertIn("qld-coal-sales", stop)
        self.assertIn("+3.0%", stop)
        self.assertIn("what the file counts as metallurgical", stop)
        self.assertIn("GUARD_2024", stop)
        stop, _ = self._guard(X.GUARD_2024[QLD], round(X.GUARD_2024[EIA] * 0.97))
        self.assertIn("eia-coal", stop)
        self.assertIn("rank codes", stop)


class Page(unittest.TestCase):
    """4"""

    @classmethod
    def setUpClass(cls):
        cls.d = page()
        cls.fl = cls.d["flows"]

    def test_every_flow_is_an_exporter_statistic(self):
        listed = lambda src: sum(1 for t in metcoal.pairs(src, YEAR).values() if t >= B.MET_FLOW_MIN)  # noqa: E731
        self.assertEqual(len(self.fl), listed(QLD) + listed(EIA))
        for f in self.fl:
            self.assertIn(f["s"], (QLD, EIA), f)
            self.assertIn(f["o"], ("AUS", "USA"), f)
            self.assertEqual(f["y"], YEAR)
            self.assertEqual(f["u"], "Mt")
            self.assertNotIn("usd", f, "no customs value: these are not customs data")
            self.assertNotIn("lane", f, "no lane of the layer yet: the rows open the page of the origin")
            self.assertNotEqual(f["s"], "baci")
            self.assertEqual((f["s"] == QLD), (f["o"] == "AUS"))

    def test_figures(self):
        by = {(f["o"], f["d"]): f for f in self.fl}
        for src, o in ((QLD, "AUS"), (EIA, "USA")):
            for d, t in metcoal.pairs(src, YEAR).items():
                if t >= B.MET_FLOW_MIN:
                    self.assertEqual(by[(o, d)]["v"], B.rnd(t / 1e6), (o, d))
        self.assertEqual(self.fl, sorted(self.fl, key=lambda f: -f["v"]))

    def test_flows_add_to_the_cache_totals_less_the_rows_under_1000_tonnes(self):
        for src, o in ((QLD, "AUS"), (EIA, "USA")):
            kept = sum(t for t in metcoal.pairs(src, YEAR).values() if t >= 1000)
            self.assertAlmostEqual(sum(f["v"] for f in self.fl if f["s"] == src), kept / 1e6, delta=0.0005 * len(metcoal.pairs(src, YEAR)))
            self.assertEqual(sum(1 for f in self.fl if f["s"] == src), sum(1 for t in metcoal.pairs(src, YEAR).values() if t >= 1000))

    def test_title_mode_and_year(self):
        self.assertEqual(self.d["labels"]["flows"], f"Main flows — metallurgical coal, exporters' statistics {YEAR}")
        us_ca = next(f for f in self.fl if f["o"] == "USA" and f["d"] == "CAN")
        self.assertEqual(us_ca["mode"], "land")
        self.assertIn("Buffalo, NY", us_ca["n"])
        self.assertTrue(all(f.get("mode") for f in self.fl))

    def test_the_canada_row_says_that_its_districts_include_lake_ports_and_that_the_overland_arc_is_a_reading(self):
        us_ca = next(f for f in self.fl if f["o"] == "USA" and f["d"] == "CAN")
        districts = metcoal.districts(EIA, YEAR, "CAN")
        for k in B.MET_LAKE_DISTRICTS:
            self.assertIn(k, districts, "the lake ports the note names are districts of the file")
            self.assertIn(k, us_ca["n"])
        self.assertIn("ports of the Great Lakes", us_ca["n"])
        self.assertIn("the file does not say by which mode", us_ca["n"])
        self.assertIn("reads the pair as overland", us_ca["n"])
        # a row of another destination does not carry the sentence
        self.assertFalse([f for f in self.fl if f["d"] != "CAN" and "Great Lakes" in f.get("n", "")])

    def test_the_exporters_without_a_source_by_destination_are_found_where_the_note_says(self):
        """Note of the coverage: for each exporter it names, the place it gives for its coal by pair exists in the files (a flow of the
        Thermal coal page, or the customs lanes of all coal), and no list of metallurgical coal holds it."""
        self.assertFalse({f["o"] for f in self.fl} - {"AUS", "USA"})
        th = load("commodities", "thermal-coal.json")
        self.assertEqual({f["s"] for f in th["flows"]}, {"baci"})
        self.assertEqual(th["labels"]["flows"], f"Main flows — all coal, customs data {YEAR}")
        lanes = [ln for ln in load("freight", "lanes", "coal.json")["lanes"] if ln["set"] == "main"]
        self.assertEqual(load("freight", "lanes", "coal.json")["label"], "Coal (all types)")
        text = next(n for n in self.d["notes"] if n.startswith("What these flows cover"))
        tail = text.split("list the customs lanes by sea. ")[1].rstrip(".")
        named = {c: seg for c, seg in (x.split(": ", 1) for x in tail.split("; "))}
        iso = {"Mongolia": "MNG", "Russia": "RUS", "Canada": "CAN", "Mozambique": "MOZ"}
        self.assertEqual(set(named), set(iso), "the four exporters of the table with no source by destination")
        for name, seg in named.items():
            flows = [f for f in th["flows"] if f["o"] == iso[name]]
            ln = [x for x in lanes if x["o"] == iso[name]]
            m = re.search(r"(\d+) of the (\d+) Main flows of the Thermal coal page", seg)
            self.assertEqual(bool(m), bool(flows), f"{name}: the note names the Thermal coal page exactly when it has a flow there")
            if m:
                self.assertEqual((int(m.group(1)), int(m.group(2))), (len(flows), len(th["flows"])), name)
                for f in flows[:3]:
                    self.assertIn(f"{B.cname(f['d'])} {B._fmt(f['v'])} Mt", seg, name)
            m = re.search(r"(\d+) lanes of the lane tables of both coal pages", seg)
            self.assertEqual(bool(m), bool(ln), f"{name}: the note names the lane tables exactly when it has a main lane there")
            if m:
                self.assertEqual(int(m.group(1)), len(ln), name)
            self.assertTrue(m or flows, f"{name}: the note names a place")
        # METHODOLOGY says the same of the four, in words: Mongolia and Russia have a Main flows row on the Thermal coal page, Canada and Mozambique the lanes only
        method = " ".join(read("METHODOLOGY.md").split())
        sentence = method[method.index("no list of metallurgical coal holds their coal by pair"):][:900]
        for name in ("Mongolia", "Russia", "Canada", "Mozambique"):
            self.assertIn(name, sentence)
        self.assertEqual({f["o"] for f in th["flows"]} & {"MNG", "RUS"}, {"MNG", "RUS"})
        self.assertFalse({f["o"] for f in th["flows"]} & {"CAN", "MOZ"})
        self.assertTrue({x["o"] for x in lanes} >= {"RUS", "CAN", "MOZ"})
        self.assertIn("Canada and Mozambique have no Main flows row", sentence)
        # the two pages whose lane table the note names: the Seaborne lanes of both read the coal file
        freight = read("web", "src", "lib", "laneGroups.ts")
        self.assertRegex(freight, r"'thermal-coal': \['coal'\]")
        self.assertRegex(freight, r"'met-coal': \['coal', 'coke'\]")


class Words(unittest.TestCase):
    """5"""

    @classmethod
    def setUpClass(cls):
        d = page()
        cls.notes = d["notes"]
        cls.text = "\n".join(cls.notes)
        # the notes the flows block writes: from the Australian note to the one on the lanes
        i = next(k for k, n in enumerate(cls.notes) if n.startswith("Australia, "))
        j = next(k for k, n in enumerate(cls.notes) if n.startswith("The seaborne lanes of this page"))
        cls.flow_text = "\n".join(cls.notes[i:j + 1])
        cls.shown = {src: sum(f["v"] for f in d["flows"] if f["s"] == src) for src in (QLD, EIA)}
        t = load("commodities", "history", "met-coal.json")["t"]["exports"]
        k = t["years"].index(YEAR)
        cls.cover = {QLD: cls.shown[QLD] / t["c"]["AUS"][k], EIA: cls.shown[EIA] / t["c"]["USA"][k]}
        raw = pd.read_csv(os.path.join(CACHE, "baci_flows.csv.gz"))
        cl = C.clean(raw)
        cls.cu = cl[(cl["group"] == "coal") & (cl["year"] == YEAR)].groupby(["o", "d"])["t"].sum()

    def test_definitions_dates_and_disclaimers(self):
        t = self.text
        self.assertIn("Queensland producers' sales to export of metallurgical coal", t)
        self.assertIn("exports of rank metallurgical as declared at export", t)
        mq, me = metcoal.meta(QLD), metcoal.meta(EIA)
        self.assertIn(mq["data_through"], t)
        self.assertIn(mq["current_as_at"], t)
        self.assertIn("may be revised", t)
        self.assertIn("not to be considered attributable to the Department", t)
        # said once on the page: under the table of the United States' pairs (data/commodities/coal/blocks.json)
        us = next(g for g in load("commodities", "coal", "blocks.json")["pairs"]["groups"] if g["id"] == "us")
        self.assertIn("the file does not define the rank", us["def"])
        self.assertNotIn("does not define the rank", t)
        self.assertIn("Source: U.S. Energy Information Administration", t)
        self.assertIn("not subtracted", t)
        d, m, y = (int(x) for x in me["file_date"].split("-")[::-1])
        self.assertIn(f"{d} {B.MONTHS[m - 1]} {y}", t)

    def test_the_definitions_are_printed_under_the_block_from_the_page_file(self):
        """The footer says what each source's own file says (the definition of the meta file), and gives the evidence that a destination of these
        statistics is not always the country where customs data record the coal. Whether the footer is printed is a rule of flowSources.ts, tested on
        fixtures in web/scripts/flow-sources.test.mjs."""
        defs = page()["flowDefs"]
        self.assertEqual(len(defs), 3, "one short sentence per source, and the evidence")
        self.assertIn("Queensland only", defs[0])
        for k in ("hard coking", "semi-soft coking", "PCI"):
            self.assertIn(k, defs[0])
        self.assertIn("rank metallurgical as declared", defs[1])
        # the words of each file: "by destination as the file gives it" (the Queensland sheet "Export by country and coal type"), "by destination country" (EIA)
        for d, src in ((defs[0], QLD), (defs[1], EIA)):
            by = re.search(r"by destination(?: country| as the file gives it)", metcoal.meta(src)["definition"])
            self.assertTrue(by, src)
            self.assertTrue(d.endswith(f", {by.group(0)}."), (d, by.group(0)))
        self.assertNotIn("first", " ".join(defs), "neither file says first destination")
        # the evidence is the largest gap of the page, recomputed from the cache and the customs data
        sgp = metcoal.pairs(QLD, YEAR)["SGP"] / 1e6
        self.assertIn(f"Australia to Singapore is {B._fmt(sgp)} Mt here and {B._fmt(float(self.cu[('AUS', 'SGP')]) / 1e6)} Mt of all coal in customs data", defs[2])
        self.assertLess(len(" ".join(defs)), 420, "the block stays compact")
        self.assertNotIn("first destination", json.dumps(page()), "no sentence of the page says first destination")

    def test_ports_and_exporters_without_a_source_by_destination(self):
        ports = metcoal.ports(QLD, YEAR)
        for name in ("Hay Point", "Gladstone Port", "Abbot Point", "Dalrymple Bay"):
            self.assertIn(f"{name} {ports[name] / 1e6:.1f} Mt", self.text)
        for c in ("Mongolia", "Russia", "Canada", "Mozambique"):
            self.assertIn(c, self.text.split("No free source loaded gives destinations for")[1])
        self.assertNotIn("Netherlands (", self.text.split("No free source loaded gives destinations for")[1], "the Netherlands re-exports: it mines nothing")

    def test_no_sum_of_the_two_exporters(self):
        both = (sum(metcoal.pairs(QLD, YEAR).values()) + sum(metcoal.pairs(EIA, YEAR).values())) / 1e6
        for s in (f"{both:.1f}", f"{both:,.0f} Mt", B._fmt(both)):
            self.assertNotIn(s, self.text)

    def test_no_percentage_but_the_two_coverages_the_builder_computes_from_the_cache(self):
        """The rule: a percentage in the notes of the flows is one the builder computes from the cache, and each is recomputed here."""
        got = re.findall(r"\d+(?:\.\d+)?%", self.flow_text)
        self.assertEqual(sorted(got), sorted(f"{self.cover[k]:.0%}" for k in (QLD, EIA)), "the coverage of each exporter against EIA International, and nothing else")

    def test_the_coverage_against_eia_international(self):
        """EIA International's exports of metallurgical coal, the figures of the notes: read from the tracked series by year."""
        t = load("commodities", "history", "met-coal.json")["t"]["exports"]
        i = t["years"].index(YEAR)
        aus, usa, world = t["c"]["AUS"][i], t["c"]["USA"][i], t["world"][i]
        n = next(n for n in self.notes if n.startswith("What these flows cover"))
        self.assertIn(f"exports of {B._fmt(aus)} Mt for Australia and {B._fmt(usa)} Mt for the United States, of {B._fmt(world)} Mt in the world", n)
        self.assertEqual(self.cover[QLD], self.shown[QLD] / aus, "recomputed with the builder's arithmetic: the rows listed over the figure of EIA")
        self.assertIn(f"The Queensland rows are {self.cover[QLD]:.0%} of the Australian figure", n)
        self.assertIn(f"the EIA rows {self.cover[EIA]:.0%} of the United States figure", n)
        # the exporters named with their figure are exporters of this table of EIA with at least B.MET_INTL_MIN_MT, in order of size
        big = {B.cname(c): v[i] for c, v in t["c"].items() if c not in ("AUS", "USA") and (v[i] or 0) >= B.MET_INTL_MIN_MT and B.cname(c) != c}
        named = n.split("No free source loaded gives destinations for ")[1].split(", and no list of metallurgical coal")[0]
        items = re.findall(r"([A-Z][A-Za-z ]+?) \(([\d.,]+) Mt\)", named)
        self.assertEqual({c for c, _ in items}, {"Mongolia", "Russia", "Canada", "Mozambique"})
        for c, v in items:
            self.assertEqual(v, B._fmt(big[c]), c)
        self.assertEqual([v for _, v in items], sorted((v for _, v in items), key=lambda x: -float(x.replace(",", ""))), "largest first")

    def test_the_counts_of_countries_and_the_queensland_total_of_the_next_year(self):
        q = next(n for n in self.notes if n.startswith("Australia, "))
        u = next(n for n in self.notes if n.startswith("United States, "))
        for n, src in ((q, QLD), (u, EIA)):
            allc, listed = len(metcoal.pairs(src, YEAR)), sum(1 for t in metcoal.pairs(src, YEAR).values() if t >= B.MET_FLOW_MIN)
            self.assertIn(f"to {allc} countries", n)
            sentence = f"{listed} of the {allc} countries have at least {B.MET_FLOW_MIN:,} t and are listed above"
            (self.assertIn if listed != allc else self.assertNotIn)(sentence, n)
        total = metcoal.meta(QLD)["totals"][f"{YEAR + 1}-metallurgical"]
        self.assertIn(f"Queensland's total of {YEAR + 1}: {B._fmt(total / 1e6)} Mt.", q)
        self.assertEqual(total, sum(metcoal.pairs(QLD, YEAR + 1).values()))

    def test_the_districts_of_the_notes_are_the_file_s_and_no_source_is_claimed_for_hampton_roads(self):
        u = next(n for n in self.notes if n.startswith("United States, "))
        du = sorted(metcoal.ports(EIA, YEAR).items(), key=lambda kv: -kv[1])
        self.assertIn("By customs district, as the file names them: " + ", ".join(f"{k} {B._fmt(v / 1e6)} Mt" for k, v in du[:5]), u)
        can = metcoal.districts(EIA, YEAR, "CAN")
        self.assertIn(f"of the {B._fmt(metcoal.pairs(EIA, YEAR)['CAN'] / 1e6)} Mt to Canada, {B._fmt(can['Buffalo, NY'] / 1e6)} Mt left through Buffalo, NY", u)
        self.assertIn("Cleveland, OH and Detroit, MI, ports of the Great Lakes", u)
        self.assertNotIn("Hampton Roads", self.text, "no file on disk states it: only the district's name is printed")

    def test_queensland_credit_and_disclaimer_in_the_publisher_s_words(self):
        q = next(n for n in self.notes if n.startswith("Australia, "))
        m = metcoal.meta(QLD)
        self.assertIn(f'Credit as the workbook\'s About sheet gives it: "{m["credit"]}"', q)
        self.assertIn(f'The disclaimer of the About sheet reads: "{m["disclaimer_full"]}"', q)
        self.assertIn("(CC BY 4.0)", q)

    def test_the_examples_of_the_destination_note_are_the_cache_s_figures(self):
        """The India and Singapore examples, the largest gap and the counts of pairs above the customs record: the builder's arithmetic, here from the cache."""
        n = next(n for n in self.notes if n.startswith("A destination of the exporter's statistics is not always the country where customs data record the coal"))
        above = [(o, d, t, float(self.cu.get((o, d), 0))) for o, src in (("AUS", QLD), ("USA", EIA)) for d, t in metcoal.pairs(src, YEAR).items()
                 if t >= B.MET_FLOW_MIN and t > float(self.cu.get((o, d), 0))]
        nq, nu = (sum(1 for t in metcoal.pairs(src, YEAR).values() if t >= B.MET_FLOW_MIN) for src in (QLD, EIA))
        self.assertIn(f"{sum(1 for r in above if r[0] == 'AUS')} of the {nq} Queensland pairs and {sum(1 for r in above if r[0] == 'USA')} of the {nu} United States pairs", n)
        big = max(above, key=lambda r: r[2] - r[3])
        self.assertIn(f"the largest gap is {B.cname(big[0])} to {B.cname(big[1])}, {B._fmt(big[2] / 1e6)} Mt against {B._fmt(big[3] / 1e6)} Mt in customs data", n)
        ind = metcoal.pairs(QLD, YEAR)["IND"]
        cq = float(self.cu[("AUS", "IND")])
        self.assertIn(f"customs data record {B._fmt(cq / 1e6)} Mt of all coal and Queensland {B._fmt(ind / 1e6)} Mt of metallurgical coal, and the difference ({B._fmt((cq - ind) / 1e6)} Mt)", n)
        self.assertEqual(big[1], "SGP", "Singapore: the largest gap")

    def test_a_visitor_reads_no_pipeline_words(self):
        for w in ("cache", "builder", "raw", "extractor", "package"):
            self.assertIsNone(re.search(rf"\b{w}\b", self.text, re.I), w)

    def test_the_old_notes_are_gone(self):
        self.assertNotIn("Flows are BACI coal flows", self.text)
        self.assertNotIn("Seaborne total omitted", self.text)
        self.assertIn("Exports/imports tables are EIA metallurgical coal (not BACI).", self.notes)
        self.assertIn("The seaborne lanes of this page are customs data for all coal, and coke: they are not the flows above.", self.notes)


class Registry(unittest.TestCase):
    """6"""

    def test_sources(self):
        src = {s["id"]: s for s in load("sources.json")}
        for i in (QLD, EIA):
            self.assertIn(i, src)
            for k in ("name", "publisher", "url", "licence", "update", "access", "use"):
                self.assertTrue(src[i].get(k), (i, k))
        self.assertIn("CC BY 4.0", src[QLD]["licence"])
        self.assertIn("Source: Department of Natural Resources and Mines, Manufacturing and Regional and Rural Development (NRMMRRD)", src[QLD]["licence"])
        self.assertIn("not attributable to the Department", src[QLD]["licence"])
        self.assertIn("Public domain", src[EIA]["licence"])
        self.assertIn("Source: U.S. Energy Information Administration", src[EIA]["licence"])
        self.assertNotIn("terms to be confirmed", src[QLD]["licence"] + src[EIA]["licence"])
        table = read("DATA_SOURCES.md")
        for i in (QLD, EIA):
            self.assertIn(i, table)

    def test_the_licence_rule_of_the_site_accepts_them(self):
        lic = read("web", "scripts", "licence.test.mjs")
        self.assertRegex(lic, r"'qld-coal-sales'.*'eia-coal'|'eia-coal'.*'qld-coal-sales'", "the list of sources the rule must allow")

    def test_notice_carries_the_credit_and_the_cache_files(self):
        n = " ".join(read("NOTICE.md").split())  # the file is wrapped at 120 columns
        self.assertIn("Department of Natural Resources and Mines, Manufacturing and Regional and Rural Development", n)
        self.assertIn("Quarterly Coal Sales", n)
        self.assertIn("metcoal_pairs.csv", n)
        self.assertIn("Source: U.S. Energy Information Administration", n)
        self.assertIn("COAL.zip", n)


    def test_no_page_prints_a_date_the_files_do_not_have(self):
        """The dates of the two files are in the meta file (written by the extractor from the workbook's About sheet and from EIA_FILE_DATE). The registry's
        update texts are built from it; NOTICE.md and METHODOLOGY quote them: a refresh that forgets one of them fails here."""
        mq, me = metcoal.meta(QLD), metcoal.meta(EIA)
        src = {s["id"]: s for s in load("sources.json")}
        self.assertIn(mq["data_through"][0].lower() + mq["data_through"][1:], src[QLD]["update"])
        self.assertIn(mq["current_as_at"][0].lower() + mq["current_as_at"][1:], src[QLD]["update"])
        d, m, y = (int(x) for x in me["file_date"].split("-")[::-1])
        eia_date = f"{d} {B.MONTHS[m - 1]} {y}"
        self.assertIn(eia_date, src[EIA]["update"])
        notice, method = " ".join(read("NOTICE.md").split()), " ".join(read("METHODOLOGY.md").split())
        for text in (notice, method):
            self.assertIn(f'"{mq["data_through"]}" and "{mq["current_as_at"]}"', text)
        self.assertIn(f"file dated {eia_date}", notice)
        self.assertEqual(X.EIA_FILE_DATE, me["file_date"], "the constant of the extractor is what the meta file holds")
        self.assertIn(eia_date, " ".join(page()["notes"]))


class NotAPartOfCustomsCoal(unittest.TestCase):
    """7: why no builder may subtract one of these figures from the customs coal: the difference is a figure with no definition."""

    @classmethod
    def setUpClass(cls):
        raw = pd.read_csv(os.path.join(CACHE, "baci_flows.csv.gz"))
        cl = C.clean(raw)
        cls.cu = cl[(cl["group"] == "coal") & (cl["year"] == YEAR)].groupby(["o", "d"])["t"].sum()

    def test_many_pairs_of_the_layer_exceed_the_customs_pair(self):
        n = 0
        for src, o in ((QLD, "AUS"), (EIA, "USA")):
            for d, t in metcoal.pairs(src, YEAR).items():
                if t >= 1000 and t > float(self.cu.get((o, d), 0)):
                    n += 1
        self.assertGreaterEqual(n, 10, "the destination of an exporter's statistics is not always where customs data record the coal: a flow of the layer can exceed the whole customs coal of its pair")
        self.assertGreater(float(self.cu[("AUS", "SGP")]) , 0)
        self.assertGreater(metcoal.pairs(QLD, YEAR)["SGP"], 10 * float(self.cu[("AUS", "SGP")]), "Singapore: 1.66 Mt of Queensland coal against 0.14 Mt in customs data")

    def test_customs_coal_less_the_layer_is_not_the_thermal_coal_of_the_pair(self):
        diff = float(self.cu[("AUS", "IND")]) - metcoal.pairs(QLD, YEAR)["IND"]
        self.assertGreater(diff / 1e6, 15, "Australia to India: customs all coal less Queensland metallurgical coal is 22.8 Mt; Australia's own thermal figure to India is 3.8 Mt")

    def test_the_customs_group_is_not_touched(self):
        self.assertEqual(load("freight", "lanes", "coal.json")["seaborne"][-1], 1377.61)
        for sub in ("lanes", "pairs"):
            self.assertFalse([f for f in os.listdir(os.path.join(DATA, "freight", sub)) if "metcoal" in f or "met-coal" in f], sub)


class MethodologyFigures(unittest.TestCase):
    """10: the figures that the paragraph of METHODOLOGY on the metallurgical coal layer types are the cache's and the page's, so that a revised
    workbook (inside the 2% of the guard) or a new year cannot leave the document with the old ones."""

    @classmethod
    def setUpClass(cls):
        text = " ".join(read("METHODOLOGY.md").split())
        i = text.index("*Metallurgical coal by pair of countries*")
        cls.sec = text[i:text.index("## 11. Infrastructure layer", i)]
        cls.notes = page()["notes"]
        raw = pd.read_csv(os.path.join(CACHE, "baci_flows.csv.gz"))
        cl = C.clean(raw)
        cls.cu = cl[(cl["group"] == "coal") & (cl["year"] == YEAR)].groupby(["o", "d"])["t"].sum()
        cls.pq, cls.pu = metcoal.pairs(QLD, YEAR), metcoal.pairs(EIA, YEAR)

    def test_totals_countries_and_rows(self):
        pq, pu = self.pq, self.pu
        self.assertIn(f"({sum(pq.values()) / 1e6:.2f} Mt to {len(pq)} countries in {YEAR};", self.sec)
        self.assertIn(f"({sum(pu.values()) / 1e6:.2f} Mt to {len(pu)} countries in {YEAR},", self.sec)
        nq, nu = (sum(1 for t in p.values() if t >= B.MET_FLOW_MIN) for p in (pq, pu))
        self.assertIn(f"{nq + nu} rows, {nq} of Queensland and {nu} of the United States (", self.sec)
        under = re.search(r"\((\w+) of its (\d+) destinations are under 1,000 t\)", self.sec)
        words = {"no": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5}
        self.assertEqual((words[under.group(1)], int(under.group(2))), (len(pu) - nu, len(pu)))
        self.assertEqual(len(page()["flows"]), nq + nu)
        # the same totals, as the notes of the page print them
        self.assertTrue([n for n in self.notes if f"{B._fmt(sum(pq.values()) / 1e6)} Mt to {len(pq)} countries" in n])
        self.assertTrue([n for n in self.notes if f"to {len(pu)} countries, {B._fmt(sum(pu.values()) / 1e6)} Mt" in n])

    def test_the_gaps_with_customs_data_and_the_pairs_above_the_customs_record(self):
        sgp, cust = self.pq["SGP"] / 1e6, float(self.cu[("AUS", "SGP")]) / 1e6
        self.assertIn(f"Queensland sells {sgp:.2f} Mt to Singapore against {cust:.2f} Mt of customs coal", self.sec)
        above = {o: sum(1 for d, t in p.items() if t >= B.MET_FLOW_MIN and t > float(self.cu.get((o, d), 0))) for o, p in (("AUS", self.pq), ("USA", self.pu))}
        nq, nu = (sum(1 for t in p.values() if t >= B.MET_FLOW_MIN) for p in (self.pq, self.pu))
        self.assertIn(f"{above['AUS']} of its {nq} pairs and {above['USA']} of the {nu} United States pairs exceed the customs record", self.sec)
        n = next(n for n in self.notes if n.startswith("A destination of the exporter's statistics"))
        self.assertIn(f"{above['AUS']} of the {nq} Queensland pairs and {above['USA']} of the {nu} United States pairs", n)

    def test_australia_to_india(self):
        cq, iq = float(self.cu[("AUS", "IND")]) / 1e6, self.pq["IND"] / 1e6
        self.assertIn(f"customs data record {cq:.2f} Mt of all coal, Queensland sold {iq:.2f} Mt of metallurgical coal, and the difference, {cq - iq:.2f} Mt, is "
                      "six times Australia's own figure", self.sec)
        n = next(n for n in self.notes if n.startswith("A destination of the exporter's statistics"))
        self.assertIn(f"customs data record {B._fmt(cq)} Mt of all coal and Queensland {B._fmt(iq)} Mt of metallurgical coal, and the difference ({B._fmt(cq - iq)} Mt)", n)
        # Australia's own figure for thermal coal to India (Resources and Energy Quarterly, table 41), read from the workbook when it is on disk
        path = os.path.join(ROOT, "raw", "australia", "disr-req", "resources-and-energy-quarterly-december-2025-historical-data.xlsx")
        if not os.path.exists(path):
            self.skipTest("the Resources and Energy Quarterly workbook is not on disk (raw/ is not tracked): the figure of 3.78 Mt is not recomputed")
        import openpyxl
        rows = list(openpyxl.load_workbook(path, read_only=True, data_only=True)["41"].iter_rows(values_only=True))
        head = next(i for i, r in enumerate(rows) if r[6] == "Unit")
        col = rows[head].index(YEAR)
        thermal = next(i for i, r in enumerate(rows) if isinstance(r[5], str) and r[5].strip() == "Thermal coal")
        india = next(r for r in rows[thermal + 1:] if isinstance(r[5], str) and r[5].strip() == "India")
        self.assertEqual(india[6].strip(), "Mt")
        self.assertIn(f"({india[col]:.2f} Mt in calendar {YEAR}, table 41", self.sec)
        self.assertEqual(round((cq - iq) / india[col]), 6, "'six times'")

    def test_the_coverage_and_the_figures_of_eia_international(self):
        t = load("commodities", "history", "met-coal.json")["t"]["exports"]
        k = t["years"].index(YEAR)
        aus, usa = t["c"]["AUS"][k], t["c"]["USA"][k]
        shown = {s: sum(v for v in p.values() if v >= B.MET_FLOW_MIN) / 1e6 for s, p in ((QLD, self.pq), (EIA, self.pu))}
        self.assertIn(f"(the tables of the page: Australia {B._fmt(aus)} Mt and the United States {B._fmt(usa)} Mt in {YEAR})", self.sec)
        self.assertIn(f"The Queensland rows are {shown[QLD] / aus:.0%} of EIA International's Australian figure", self.sec)
        self.assertIn(f"the EIA rows {shown[EIA] / usa:.0%} of its United States figure", self.sec)

    def test_the_break_of_2022(self):
        def tot(y, types):
            return sum(metcoal.coal_types(QLD, y, d).get(k, 0) for d in self.pq for k in types) if y == YEAR else sum(
                metcoal.coal_types(QLD, y, d).get(k, 0) for d in metcoal.pairs(QLD, y) for k in types)
        three = ("hard-coking", "semi-soft", "pci")
        self.assertIn(f"({tot(2022, three) / 1e6:.1f} Mt to the named destinations in 2022 against {tot(2021, three) / 1e6:.1f} Mt in 2021, whereas semi-soft coking alone falls from "
                      f"{tot(2021, ('semi-soft',)) / 1e6:.1f} to {tot(2022, ('semi-soft',)) / 1e6:.1f} Mt)", self.sec)


PRICE_SERIES = "COAL.EXPORT_PRICE.MET-TOT-TOT.A"
PRICE_CACHE = os.path.join(CACHE, "metcoal_price.json")
PRICE_FIXTURE = os.path.join(ROOT, "pipeline", "tests", "fixtures", "eia_export_price_quotation.json")
COAL_ZIP = os.environ.get("METCOAL_COAL_ZIP") or X.RAW_EIA
# the description of the series as the file words it (the sentences the extractor cuts out of it)
MADE_DESCRIPTION = ("The U.S. coal data is collected and prepared for release by the Office of Oil, Gas, and Coal Supply Statistics. The data are compiled from the following sources: "
                    "Exports: U.S. Department of Commerce, Bureau of the Census, \"Monthly Report 545;\" and Imports: U.S. Department of Commerce, Bureau of the Census, \"Monthly Report IM 145.\" "
                    "Note that data for the most current time periods typically represent preliminary estimates based on samples collected by the surveys. After the end of a calendar year "
                    "the estimates are replaced by actual values from a final data collection, except in the case of missing values. Normally all data are final by the fall following the "
                    "data collection year (e.g., data for 2012 should be final by the fall of 2013). ")


def made_price_line(**kw):
    o = {"series_id": PRICE_SERIES, "name": "Export price : metallurgical : total world : all terminals : annual", "units": "$/short ton", "f": "A",
         "description": MADE_DESCRIPTION, "copyright": "None", "source": "EIA, U.S. Energy Information Administration; U.S. Census Bureau", "start": "2000", "end": "2004",
         "last_updated": "2026-09-28T16:28:08-04:00", "data": [["2004", 63.63], ["2003", 44.55], ["2002", 45.41], ["2001", 41.63], ["2000", 38.99]]}
    o.update(kw)
    return json.dumps(o, separators=(",", ":"))  # compact, as the file is: the extractor finds the line by its first bytes


def made_zip(path, price_line=None, name="COAL.txt"):
    """A zip with a few lines in the format of the file: an export quantity series, the export price series (or none), another price series."""
    other = json.dumps({"series_id": "COAL.EXPORT_PRICE.STM-TOT-TOT.A", "name": "Export price : steam coal", "units": "$/short ton", "f": "A", "start": "2000", "end": "2001",
                        "data": [["2001", 1.0], ["2000", 2.0]]}, separators=(",", ":"))
    qty = json.dumps({"series_id": "COAL.EXPORT_QTY.MET-TOT-TOT.A", "name": "Exports : metallurgical", "units": "short tons", "data": [["2001", 5]]}, separators=(",", ":"))
    lines = [qty, other] + ([price_line] if price_line is not None else [])
    with zipfile.ZipFile(path, "w") as z:
        z.writestr(name, "\n".join(lines) + "\n")
    return path


class ExportPrice(unittest.TestCase):
    """11: the annual export price of metallurgical coal, kept in its own file so that the page's three caches are never touched."""

    @classmethod
    def setUpClass(cls):
        with open(PRICE_CACHE, encoding="utf-8") as f:
            cls.cache = json.load(f)
        with open(PRICE_FIXTURE, encoding="utf-8") as f:
            cls.quoted = json.load(f)
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)

    def stop(self, line, fragment):
        z = made_zip(os.path.join(self.tmp.name, "stop.zip"), line)
        with self.assertRaises(SystemExit) as cm:
            X.extract_price(z)
        self.assertIn(fragment, str(cm.exception))
        self.assertIn("nothing was written" if "is not in" not in str(cm.exception) else "is not in", str(cm.exception))

    # ---- the tracked cache, as it stands

    def test_the_years_are_consecutive_from_the_start_to_the_end_and_the_values_are_positive_numbers(self):
        c = self.cache
        years = list(c["years"])
        self.assertEqual(years, [str(y) for y in range(int(years[0]), int(years[-1]) + 1)])
        self.assertEqual((c["start"], c["end"]), (years[0], years[-1]))
        self.assertGreaterEqual(len(years), 20)
        for y, v in c["years"].items():
            self.assertIsInstance(v, (int, float), y)
            self.assertGreater(v, 0, y)

    def test_the_cache_carries_its_own_dates_the_units_and_the_files_word_on_copyright(self):
        c = self.cache
        self.assertEqual((c["source"], c["series"], c["units"]), (EIA, PRICE_SERIES, "$/short ton"))
        self.assertRegex(c["last_updated"], r"^\d{4}-\d{2}-\d{2}T")
        self.assertEqual(c["file"]["name"], "COAL.zip")
        self.assertRegex(c["file"]["date"], r"^\d{4}-\d{2}-\d{2}$")
        self.assertEqual(c["copyright"], "None", "recorded as the file's word, nothing more")
        self.assertEqual(c["file"]["date"], X.EIA_FILE_DATE)
        self.assertEqual(c["file"]["date"], metcoal.meta(EIA)["file_date"], "one date for the file that gave the flows and the price")

    def test_the_sentences_on_preliminary_and_final_periods_are_the_files_and_the_last_year_is_what_they_are_about(self):
        c = self.cache
        self.assertTrue(c["preliminary"].startswith("Note that data for the most current time periods"))
        self.assertTrue(c["final_by"].startswith("Normally all data are final by the fall following the data collection year"))
        self.assertEqual(c["report"], "Monthly Report 545")

    def test_the_definition_is_the_quoted_sentence_with_its_address_and_the_date_read(self):
        d, q = self.cache["definition"], self.quoted["pages"]["table12"]
        self.assertEqual(d, X.PRICE_DEFINITION)
        self.assertEqual((d["text"], d["page"], d["read"]), (q["definition"], q["address"], q["read"]))
        self.assertIn(q["title"].split(". ", 1)[1].lower(), d["in"].lower())
        self.assertTrue(self.quoted["about"].startswith("The sentences of the EIA"), "the first field says what the file is")
        self.assertNotRegex(d["text"], r"(?i)divided|per unit|quantity", "the sentence says what the EIA says, and the atlas's reading of it is not put in its mouth")

    def test_the_page_that_was_read_says_which_years_are_final_and_does_not_define_the_price(self):
        q = self.quoted["pages"]["quarterly_coal_report"]
        self.assertIn("All data for 2024 and previous years are final.", q["sentences"]["final_and_preliminary"])
        self.assertIn("No sentence of this page says that the average price is a value divided by a quantity", q["not_on_the_page"])

    def test_the_quotations_are_the_saved_pages_when_those_are_on_the_machine(self):
        t, q = self.quoted["pages"]["table12"], self.quoted["pages"]["quarterly_coal_report"]
        table, report = saved_pages.require(self, t["saved"], q["saved"])
        with open(report, encoding="utf-8", errors="replace") as f:
            page_html = f.read()
        html = " ".join(H.unescape(re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", page_html, flags=re.S)).split())
        html = " ".join(H.unescape(re.sub(r"<[^>]+>", " ", html)).split())
        for sentence in q["sentences"].values():
            self.assertIn(sentence, html)
        self.assertIn("12. Average Price of U.S. Metallurgical Coal Exports", html)
        for bad in ("divided by", "unit value"):
            self.assertNotIn(bad, html, "the page the atlas read does not define the price: the quotation file says so")
        out = subprocess.run(["pdftotext", "-layout", table, "-"], capture_output=True, text=True)
        if out.returncode != 0:
            self.skipTest("pdftotext is not available")
        text = " ".join(out.stdout.split())
        for key in ("title", "unit_line", "footer", "definition", "source_line"):
            self.assertIn(" ".join(t[key].split()), text, key)

    # ---- the cache against the bulk file

    @unittest.skipUnless(os.path.exists(COAL_ZIP), "raw/ is not tracked in git: COAL.zip is not on this machine (set METCOAL_COAL_ZIP to run this)")
    def test_every_year_and_value_is_the_bulk_files_and_the_extractor_reproduces_the_cache(self):
        with zipfile.ZipFile(COAL_ZIP) as z, z.open("COAL.txt") as fh:
            line = next(json.loads(r) for r in fh if r.startswith(b'{"series_id":"' + PRICE_SERIES.encode() + b'"'))
        file_years = {p: v for p, v in line["data"]}
        self.assertEqual(self.cache["years"], {y: file_years[y] for y in sorted(file_years, key=int)})
        self.assertEqual(sorted(self.cache["years"], key=int), [str(y) for y in range(int(line["start"]), int(line["end"]) + 1)])
        self.assertEqual((self.cache["start"], self.cache["end"], self.cache["last_updated"]), (line["start"], line["end"], line["last_updated"]))
        self.assertEqual(self.cache["name"], line["name"])
        self.assertIn(self.cache["preliminary"], line["description"])
        self.assertIn(self.cache["final_by"], line["description"])
        self.assertIn(self.cache["report"], line["description"])
        self.assertEqual(self.cache["copyright"], line["copyright"])
        self.assertEqual(X.extract_price(COAL_ZIP), self.cache, "the extractor gives the tracked cache: a run changes nothing")

    @unittest.skipUnless(os.path.exists(COAL_ZIP), "raw/ is not tracked in git: COAL.zip is not on this machine (set METCOAL_COAL_ZIP to run this)")
    def test_the_zip_is_the_one_the_flows_of_the_page_were_read_from(self):
        h = hashlib.sha256()
        with open(COAL_ZIP, "rb") as f:
            for b in iter(lambda: f.read(1 << 20), b""):
                h.update(b)
        self.assertEqual(h.hexdigest(), metcoal.meta(EIA)["file"]["sha256"])

    # ---- the extractor on a made zip

    def test_extract_price_reads_the_series_in_order_and_keeps_the_files_words(self):
        z = made_zip(os.path.join(self.tmp.name, "ok.zip"), made_price_line())
        c = X.extract_price(z)
        self.assertEqual(list(c["years"].items()), [("2000", 38.99), ("2001", 41.63), ("2002", 45.41), ("2003", 44.55), ("2004", 63.63)])
        self.assertEqual((c["start"], c["end"], c["units"], c["series"], c["source"]), ("2000", "2004", "$/short ton", PRICE_SERIES, EIA))
        self.assertEqual(c["file"], {"name": "ok.zip", "date": X.EIA_FILE_DATE})
        self.assertEqual(c["definition"], X.PRICE_DEFINITION)
        self.assertEqual(c["report"], "Monthly Report 545")
        self.assertEqual(c["last_updated"], "2026-09-28T16:28:08-04:00")

    def test_the_price_path_writes_the_one_file_and_not_the_three_others(self):
        with tempfile.TemporaryDirectory() as tmp:
            for rel in ("pipeline/trade/extract_metcoal.py", "pipeline/common/constants.py", "pipeline/cache/metcoal_pairs.csv", "pipeline/cache/metcoal_ports.csv",
                        "pipeline/cache/metcoal_meta.json"):
                os.makedirs(os.path.dirname(os.path.join(tmp, rel)), exist_ok=True)
                shutil.copy(os.path.join(ROOT, rel), os.path.join(tmp, rel))
            base = os.path.join(tmp, "pipeline", "cache")
            others = ("metcoal_pairs.csv", "metcoal_ports.csv", "metcoal_meta.json")
            before = {n: (open_bytes(os.path.join(base, n)), os.stat(os.path.join(base, n)).st_mtime_ns) for n in others}
            z = made_zip(os.path.join(tmp, "COAL.zip"), made_price_line())
            run = lambda: subprocess.run([sys.executable, "-I", "-B", os.path.join(tmp, "pipeline", "trade", "extract_metcoal.py"), "--price", "--zip", z],  # noqa: E731
                                         capture_output=True, text=True, cwd=tmp)
            r = run()
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("metcoal_price.json written", r.stdout)
            self.assertEqual(sorted(os.listdir(base)), sorted(list(others) + ["metcoal_price.json"]))
            first = open_bytes(os.path.join(base, "metcoal_price.json"))
            text = first.decode()
            self.assertTrue(text.endswith("}\n"))
            self.assertEqual(json.loads(text), X.extract_price(z))
            self.assertEqual(text, json.dumps(json.loads(text), indent=1, ensure_ascii=False, sort_keys=True) + "\n")
            r = run()
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("no change", r.stdout)
            self.assertEqual(open_bytes(os.path.join(base, "metcoal_price.json")), first)
            for n, (b, t) in before.items():
                self.assertEqual(open_bytes(os.path.join(base, n)), b, n)
                self.assertEqual(os.stat(os.path.join(base, n)).st_mtime_ns, t, f"{n} was rewritten")

    def test_the_price_path_without_a_zip_stops_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = subprocess.run([sys.executable, "-I", "-B", os.path.join(ROOT, "pipeline", "trade", "extract_metcoal.py"), "--price", "--zip", os.path.join(tmp, "none.zip")],
                               capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("is not here", r.stdout + r.stderr)
            self.assertEqual(open_bytes(PRICE_CACHE), json.dumps(self.cache, indent=1, ensure_ascii=False, sort_keys=True).encode() + b"\n")

    def test_a_series_that_is_missing_stops_the_extraction(self):
        self.stop(None, f"the series {PRICE_SERIES} is not in")

    def test_units_other_than_dollars_per_short_ton_stop_the_extraction(self):
        for units in ("$/tonne", "short tons", "", None):
            self.stop(made_price_line(units=units), "the units of")

    def test_years_that_are_not_consecutive_stop_the_extraction(self):
        self.stop(made_price_line(data=[["2004", 63.63], ["2002", 45.41], ["2001", 41.63], ["2000", 38.99]]), "not consecutive")
        self.stop(made_price_line(data=[["2004", 63.63], ["2003", 44.55], ["2002", 45.41], ["2001", 41.63]]), "says it runs 2000 to 2004")
        self.stop(made_price_line(data=[["2004", 63.63], ["2004", 44.55], ["2003", 45.41], ["2002", 41.63], ["2001", 3.0], ["2000", 38.99]]), "year twice")

    def test_a_value_that_is_not_a_positive_number_stops_the_extraction(self):
        for bad in (0, -5.0, None, "63.63", True, float("nan")):
            self.stop(made_price_line(data=[["2004", bad], ["2003", 44.55], ["2002", 45.41], ["2001", 41.63], ["2000", 38.99]]), "not a positive number")

    def test_a_series_that_is_not_annual_or_has_no_date_or_lost_its_description_stops_the_extraction(self):
        self.stop(made_price_line(f="Q"), "is not annual")
        self.stop(made_price_line(last_updated=""), "no last_updated")
        self.stop(made_price_line(description=MADE_DESCRIPTION.replace("Normally all data are final", "All data are final")), "no longer says")
        self.stop(made_price_line(description=MADE_DESCRIPTION.replace("Note that data for the most current time periods", "Data for the most recent periods")), "no longer says")
        self.stop(made_price_line(description=MADE_DESCRIPTION.replace("Monthly Report 545", "a report")), "no longer says")

    def test_write_price_writes_only_when_the_text_changed(self):
        path = os.path.join(self.tmp.name, "w.json")
        c = X.extract_price(made_zip(os.path.join(self.tmp.name, "w.zip"), made_price_line()))
        self.assertTrue(X.write_price(c, path))
        stamp = os.stat(path).st_mtime_ns
        self.assertFalse(X.write_price(c, path))
        self.assertEqual(os.stat(path).st_mtime_ns, stamp)
        c2 = dict(c, years=dict(c["years"], **{"2004": 64.0}))
        self.assertTrue(X.write_price(c2, path))

    def test_the_existing_extraction_does_not_name_the_price_and_the_price_path_does_not_name_the_caches_of_the_flows(self):
        src = read("pipeline", "trade", "extract_metcoal.py")
        body = src[src.index("def extract_price"):src.index("def main():")]
        for name in ("PAIRS_FILE", "PORTS_FILE", "META_FILE", "write_csv", "read_cache"):
            self.assertNotIn(name, body, f"the export price path must not reach {name}")
        main_body = src[src.index("def main():"):]
        self.assertLess(main_body.index("--price"), main_body.index("read_cache()"), "the flag is read before the flows are touched")
        self.assertNotIn("PRICE_FILE", main_body.split("return price_main")[1], "the whole extraction does not write the price file")

    # ---- the registry and the documents

    def test_the_registry_text_of_the_source_names_the_price_and_the_builder_leaves_it_as_it_is(self):
        src = {s["id"]: s for s in load("sources.json")}[EIA]
        self.assertIn("COAL.EXPORT_PRICE.MET-TOT-TOT.A", src["access"])
        self.assertIn("COAL.EXPORT_QTY", src["access"])
        self.assertIn("never by a scheduled job", src["access"])
        self.assertIn("annual export unit value of metallurgical coal", src["use"])
        self.assertIn('"Export price : metallurgical : total world : all terminals : annual"', src["use"], "the EIA's own title is quoted, in quotation marks")
        self.assertNotIn("export price of", src["use"], "the atlas's own words do not call the unit value a price")
        self.assertIn("Public domain (US Government)", src["licence"], "the licence text is unchanged")
        # the writer also builds the citation of each entry from the facts the repository records (the status file, the file of editions, the uranium cache, the files of the coal meta):
        # a temporary folder that lacks them would make it drop every citation, so they are copied in, as test_cite.WriterOnCommittedState does
        with tempfile.TemporaryDirectory() as tmp:
            cache = os.path.join(tmp, "cache")
            os.makedirs(os.path.join(tmp, "_status"))
            os.makedirs(cache)
            shutil.copy(os.path.join(DATA, "sources.json"), os.path.join(tmp, "sources.json"))
            shutil.copy(os.path.join(DATA, "_status", "updates.json"), os.path.join(tmp, "_status", "updates.json"))
            for name in ("source_editions.json", "wna_uranium.json", "metcoal_meta.json", "metcoal_pairs.csv", "metcoal_ports.csv"):
                shutil.copy(os.path.join(CACHE, name), os.path.join(cache, name))
            saved = [(B, "DATA", B.DATA), (B, "CACHE", B.CACHE), (metcoal, "CACHE", metcoal.CACHE), (metcoal, "_DOC", metcoal._DOC)]
            B.DATA, B.CACHE, metcoal.CACHE, metcoal._DOC = tmp, cache, cache, {}
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    B.update_sources()
            finally:
                for mod, name, value in saved:
                    setattr(mod, name, value)
            with open(os.path.join(tmp, "sources.json"), encoding="utf-8") as f:
                written = {s["id"]: s for s in json.load(f)}
            committed = {s["id"]: s for s in load("sources.json")}
            self.assertEqual(written[EIA], committed[EIA],
                             "the next run of build_commodities.py rewrites the registry text of the source from its own literals: it must be the registry's")
            self.assertEqual(written, committed, "and no other entry of the registry changes")
            self.assertEqual(open_bytes(os.path.join(tmp, "sources.json")), open_bytes(os.path.join(DATA, "sources.json")), "nor does the file")

    def test_the_notice_the_methodology_and_the_updating_guide_quote_the_definition_and_name_the_hand_step(self):
        q = self.quoted["pages"]
        norm = lambda *p: " ".join(read(*p).split())  # noqa: E731
        method, notice, guide = norm("METHODOLOGY.md"), norm("NOTICE.md"), norm("docs", "UPDATING.md")
        for sentence in (q["table12"]["definition"], q["quarterly_coal_report"]["sentences"]["final_and_preliminary"], self.cache["preliminary"].rstrip(".")):
            self.assertIn(sentence, method)
        self.assertIn(q["table12"]["address"], method)
        self.assertIn(q["quarterly_coal_report"]["address"], method)
        self.assertIn(PRICE_SERIES, method)
        self.assertIn(PRICE_SERIES, notice)
        self.assertIn("The sources the atlas reads give no price of steel in dollars and no benchmark price of metallurgical coal.", method)
        self.assertIn("extract_metcoal.py --price", guide)
        self.assertIn("build_prices.py --only eia-metcoal-export-a", guide)
        self.assertIn("PRICE_DEFINITION", guide)
        d, m, y = (int(x) for x in metcoal.meta(EIA)["file_date"].split("-")[::-1])
        self.assertIn(f"file dated {d} {B.MONTHS[m - 1]} {y}", notice, "the sentence that carries the file date is untouched")
        for text in (method, notice, guide):
            self.assertNotRegex(text, r"(?i)public domain[^.]*export price|export price[^.]*public domain")

    def test_the_about_window_and_the_note_of_the_page_say_what_the_series_is(self):
        about = " ".join(read("web", "src", "components", "AboutDialog.tsx").split())
        self.assertIn("<b>Metallurgical coal unit value.</b>", about)
        self.assertIn("It is not a market price: the sources the atlas reads give no benchmark quotation of metallurgical coal.", about)
        self.assertIn("which the EIA titles an export price", about)  # the EIA's own title, said as the EIA's: the sentence of the atlas calls the series a unit value
        notes = read("web", "src", "lib", "priceNotes.ts")
        self.assertIn("'met-coal': 'Annual unit value of the metallurgical coal the United States exports (EIA), all destinations and terminals together. "
                      "The sources the atlas reads give no benchmark quotation of metallurgical coal.'", notes)



class WithoutRaw(unittest.TestCase):
    """8"""

    def test_the_reader_names_no_path_under_raw(self):
        src = read("pipeline", "trade", "metcoal.py")
        self.assertNotIn('"raw"', src)
        self.assertNotRegex(src, r"import (extract_metcoal|openpyxl)|from extract_metcoal")
        self.assertNotIn("openpyxl", src)

    def test_the_builder_reads_the_cache_not_the_workbooks(self):
        b = read("pipeline", "commodities", "build_commodities.py")
        self.assertIn("import metcoal", b)
        self.assertNotIn("import extract_metcoal", b)
        self.assertNotRegex(b, r'RAW, "australia"|os\.path\.join\(RAW, "eia", "coal"')

    def test_the_extractor_without_raw_exits_cleanly_and_leaves_the_cache_byte_for_byte(self):
        with tempfile.TemporaryDirectory() as tmp:
            for rel in ("pipeline/trade/extract_metcoal.py", "pipeline/common/constants.py", "pipeline/cache/metcoal_pairs.csv", "pipeline/cache/metcoal_ports.csv",
                        "pipeline/cache/metcoal_meta.json"):
                os.makedirs(os.path.dirname(os.path.join(tmp, rel)), exist_ok=True)
                shutil.copy(os.path.join(ROOT, rel), os.path.join(tmp, rel))
            cached = lambda base, n: open_bytes(os.path.join(base, n))  # noqa: E731
            before = {n: cached(os.path.join(tmp, "pipeline", "cache"), n) for n in ("metcoal_pairs.csv", "metcoal_ports.csv", "metcoal_meta.json")}
            r = subprocess.run([sys.executable, "-I", "-B", os.path.join(tmp, "pipeline", "trade", "extract_metcoal.py")], capture_output=True, text=True, cwd=tmp)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("is not here", r.stdout)
            for n, b in before.items():
                self.assertEqual(cached(os.path.join(tmp, "pipeline", "cache"), n), b, n)
                self.assertEqual(cached(CACHE, n), b, "the copy is the tracked cache")


if __name__ == "__main__":
    unittest.main()
