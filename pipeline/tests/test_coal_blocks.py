"""Tests of the coal blocks of the two coal pages (data/commodities/coal/blocks.json, built by pipeline/commodities/coal_blocks.py inside
build_commodities.py): coal exports by type, thermal and metallurgical coal by pair, coal exported by port, production by rank.

1  the file as built: its structure always; its figures against the tracked caches and page files only when `inputs` names the years those files give
2  the builder on fixtures (no raw/): the split by type, the ranks, the check sentence, the three separate groups of the pair block
3  a build that fails keeps the file byte for byte and the run goes on
4  the words a visitor reads, the notes of the two pages, the registry

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_coal_blocks.py"
Nothing here reads raw/ or /tmp files of another run: the expectations come from the tracked caches (pipeline/cache) and the page files, and
every expected figure is recomputed here with this file's own arithmetic. Each test names the mutation it catches.
"""
import copy
import json
import os
import re
import shutil
import sys
import tempfile
import unittest
from collections import defaultdict

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
for sub in ("commodities", "trade", "freight"):
    sys.path.insert(0, os.path.join(ROOT, "pipeline", sub))
sys.path.insert(0, os.path.join(ROOT, "pipeline"))

import aus_req_coal  # noqa: E402
import build_commodities as B  # noqa: E402
import coal_blocks as CB  # noqa: E402
import metcoal  # noqa: E402

DATA = os.path.join(ROOT, "data")
QLD, US, AUS = "qld-coal-sales", "eia-coal", "disr-req"
NUMBER_WORDS = ["none", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"]  # this file's own list


def load(*parts):
    with open(os.path.join(DATA, *parts), encoding="utf-8") as f:
        return json.load(f)


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


def raw_bytes(path):
    with open(path, "rb") as f:
        return f.read()


def strings(x):
    """Every string of a JSON value."""
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for v in x.values():
            yield from strings(v)
    elif isinstance(x, list):
        for v in x:
            yield from strings(v)


def keys(x):
    """Every key of every object of a JSON value."""
    if isinstance(x, dict):
        for k, v in x.items():
            yield k
            yield from keys(v)
    elif isinstance(x, list):
        for v in x:
            yield from keys(v)


def eia_with(series):
    """An `Eia` of build_commodities.py without its file: {(family, unit): {code: {year: thousand metric tons}}} as the class holds them."""
    e = B.Eia.__new__(B.Eia)
    e.s = defaultdict(dict)
    for k, v in series.items():
        e.s[k] = v
    return e


BLOCKS = load("commodities", "coal", "blocks.json")
INPUTS = BLOCKS["inputs"]
THERMAL, MET = load("commodities", "thermal-coal.json"), load("commodities", "met-coal.json")
# the years the tracked caches give today: the figures of the file are compared only when `inputs` says it was built from these
CACHE_YEARS = {"qld": list(metcoal.meta(QLD)["years"]), "us": list(metcoal.meta(US)["years"])}
CURRENT = INPUTS["metcoal"] == CACHE_YEARS and INPUTS["aus"] == aus_req_coal.load()["y"] and INPUTS["customs"] == B.BACI_YEAR


def the_flows():
    return THERMAL["flows"]


class FileStructure(unittest.TestCase):
    """1: always, whatever the years of the caches."""

    def test_blocks_and_inputs(self):
        self.assertEqual(BLOCKS["id"], "coal")
        for k in ("types", "pairs", "ports", "rank", "grades"):
            self.assertIn(k, BLOCKS)
        self.assertEqual(set(INPUTS), {"eia", "customs", "aus", "metcoal"})
        self.assertEqual(BLOCKS["types"]["y"], INPUTS["eia"])
        self.assertEqual(BLOCKS["rank"]["y"], INPUTS["eia"])
        self.assertEqual(BLOCKS["ports"]["y"], INPUTS["customs"])

    def test_three_groups_three_sources_and_no_total(self):
        """Mutation: a key `total` across the groups, or two groups from one source (a sum of two sources)."""
        g = BLOCKS["pairs"]["groups"]
        self.assertEqual([x["id"] for x in g], ["aus", "us", "qld"])
        self.assertEqual([x["s"] for x in g], [AUS, US, QLD])
        self.assertEqual(len({x["s"] for x in g}), 3)
        self.assertNotIn("total", set(keys(BLOCKS["pairs"])))
        self.assertNotIn("total", set(keys(BLOCKS["ports"])))

    def test_thermal_and_metallurgical_add_up_and_a_missing_kind_is_null(self):
        for r in BLOCKS["types"]["rows"]:
            self.assertTrue(abs(r["thermal"] + r["met"] - r["all"]) <= 0.002 or (r["thermal"] == 0 and r["met"] > r["all"]), r["c"])
            self.assertGreaterEqual(min(r["all"], r["thermal"], r["met"]), 0)
            self.assertTrue(0 <= r["share"] <= 1, r["c"])
        for g in BLOCKS["pairs"]["groups"]:
            for r in g["rows"]:
                self.assertTrue(r["met"] is None or r["met"] >= 0)
                self.assertTrue(r["thermal"] is None or r["thermal"] >= 0)
                self.assertFalse(r["met"] is None and r["thermal"] is None, r["d"])
        for g in BLOCKS["ports"]["groups"]:
            for r in g["rows"]:
                self.assertAlmostEqual((r["met"] or 0) + (r["thermal"] or 0), r["all"], delta=0.002, msg=r["p"])

    def test_rows_are_sorted_and_listed_once(self):
        for rows, key, name in [(BLOCKS["types"]["rows"], lambda r: r["all"], "c"), (BLOCKS["rank"]["rows"], lambda r: r["all"], "c")]:
            self.assertEqual([key(r) for r in rows], sorted((key(r) for r in rows), reverse=True))
            self.assertEqual(len({r[name] for r in rows}), len(rows))
        for g in BLOCKS["pairs"]["groups"]:
            tot = [(r["met"] or 0) + (r["thermal"] or 0) for r in g["rows"]]
            self.assertEqual(tot, sorted(tot, reverse=True), g["id"])
            self.assertEqual(len({r["d"] for r in g["rows"]}), len(g["rows"]))
        self.assertEqual(len(BLOCKS["types"]["rows"]), CB.TOP_EXPORTERS)
        self.assertEqual(len(BLOCKS["rank"]["rows"]), CB.TOP_PRODUCERS)

    def test_the_ranks_add_up_or_the_row_says_why_not(self):
        b = BLOCKS["rank"]
        self.assertEqual(b["ranks"], ["anthracite", "bituminous", "subbituminous", "lignite", "metallurgical"])
        for r in b["rows"]:
            have = sum(r[k] or 0 for k in b["ranks"])
            if "n" not in r:
                self.assertLessEqual(abs(have - r["all"]), 0.005 * r["all"] + 0.002, r["c"])
        w = b["world"]
        self.assertLessEqual(abs(sum(w[k] for k in b["ranks"]) - w["all"]), 0.005 * w["all"])

    def test_the_check_is_counted_not_typed(self):
        """Mutation: a typed "four of the five" (or any count). The count and its word are recomputed here from the rows and the customs record of the page."""
        g = BLOCKS["pairs"]["groups"][0]
        flows = {(f["o"], f["d"], f["y"]): f["v"] for f in the_flows() if f["o"] == "AUS"}
        within = 0
        for r in g["rows"]:
            cust = flows.get(("AUS", r["d"], INPUTS["customs"]))
            if cust and abs((r["met"] + r["thermal"]) / cust - 1) <= g["check"]["tolerance"]:
                within += 1
        c = g["check"]
        self.assertEqual((c["within"], c["of"]), (within, len(g["rows"])))
        self.assertTrue(c["text"].startswith(f"For {NUMBER_WORDS[within]} of the {NUMBER_WORDS[len(g['rows'])]} markets the Department's two figures add to within 2% "))
        self.assertTrue(c["text"].endswith("(Atlas calc)"))

    def test_no_newcastle_figure_and_the_two_queensland_ports_are_two_rows(self):
        q = BLOCKS["ports"]["groups"][0]["rows"]
        names = [r["p"] for r in q]
        self.assertIn("Hay Point", names)
        self.assertIn("Dalrymple Bay", names)
        self.assertNotIn("Newcastle", " ".join(n for g in BLOCKS["ports"]["groups"] for n in (r["p"] for r in g["rows"])))
        self.assertIn("Newcastle", BLOCKS["ports"]["nsw"]["text"])
        self.assertNotRegex(json.dumps(BLOCKS["ports"]["groups"]), r"Kembla|Newcastle")
        # the sentence about the New South Wales ports holds no figure at all: no tonnage, no share, no year (mutation: a Newcastle figure typed into it)
        self.assertNotRegex(BLOCKS["ports"]["nsw"]["text"], r"\d", "no Newcastle figure")

    def test_the_grades_line_is_the_price_series_own_first_sentences(self):
        """Mutation: a grade line typed in the component or the builder: the line is read from data/prices/index.json."""
        idx = {s["id"]: s for s in load("prices", "index.json")}
        g = BLOCKS["grades"]
        self.assertEqual(g["credit"], "World Bank Pink Sheet")
        sentences = []
        for sid in CB.GRADE_SERIES:
            basis = idx[sid]["basis"]
            # this test's own cut: up to the first ". " (or the end of the text), a full stop after "f.o.b" not counting
            end = len(basis)
            for m in re.finditer(r"\.(?: |$)", basis):
                if not basis[:m.start()].endswith("f.o.b"):
                    end = m.end() - (1 if basis[m.end() - 1:m.end()] == " " else 0)
                    break
            sentences.append(basis[:end])
        self.assertEqual(g["text"], "Quoted grades: " + " ".join(sentences))  # the whole line: a changed figure or an added word fails
        self.assertEqual(g["s"], idx[CB.GRADE_SERIES[0]]["s"])
        self.assertIn(g["s"], {s["id"] for s in load("sources.json")})


@unittest.skipUnless(CURRENT, "blocks.json was built from other years than the caches give today: the structure tests above still apply")
class FileFigures(unittest.TestCase):
    """1: the figures, when `inputs` equals the years the tracked files give."""

    def test_pairs_are_the_caches(self):
        """Mutation: the Queensland rows added to the Department's Australian rows (or any group to another): each group is its own source."""
        y = INPUTS["customs"]
        a = aus_req_coal.load()
        g = {x["id"]: x for x in BLOCKS["pairs"]["groups"]}
        self.assertEqual({r["d"]: (r["met"], r["thermal"]) for r in g["aus"]["rows"]}, {d: (a["met"]["markets"][d], a["thermal"]["markets"][d]) for d in a["met"]["markets"]})
        self.assertEqual(g["aus"]["y"], a["y"])
        for src, gid in ((US, "us"), (QLD, "qld")):
            m, t = metcoal.pairs(src, y, "metallurgical"), metcoal.pairs(src, y, "thermal")
            want = {d: (round(m[d] / 1e6, 3) if d in m else None, round(t[d] / 1e6, 3) if d in t else None) for d in set(m) | set(t) if max(m.get(d, 0), t.get(d, 0)) / 1e6 >= 0.5}
            self.assertEqual({r["d"]: (r["met"], r["thermal"]) for r in g[gid]["rows"]}, want, gid)
        # the Australian group is not the Queensland group: the sources differ in Japan's figure
        jpn_a = next(r for r in g["aus"]["rows"] if r["d"] == "JPN")
        jpn_q = next(r for r in g["qld"]["rows"] if r["d"] == "JPN")
        self.assertNotEqual(jpn_a["met"], jpn_q["met"])

    def test_ports_are_the_caches(self):
        y = INPUTS["customs"]
        for src, gid in ((QLD, "qld"), (US, "us")):
            m, t = metcoal.ports(src, y, "metallurgical"), metcoal.ports(src, y, "thermal")
            grp = next(x for x in BLOCKS["ports"]["groups"] if x["id"] == gid)
            listed = [r for r in grp["rows"] if not r.get("other")]
            for r in listed:
                self.assertAlmostEqual((m.get(r["p"], 0)) / 1e6, r["met"] or 0, delta=0.0006, msg=r["p"])
                self.assertAlmostEqual((t.get(r["p"], 0)) / 1e6, r["thermal"] or 0, delta=0.0006, msg=r["p"])
            # every tonne of the source is in a row: the listed ports and the row of the others add up to the source's total
            self.assertAlmostEqual(sum(r["all"] for r in grp["rows"]), (sum(m.values()) + sum(t.values())) / 1e6, delta=0.01 * len(grp["rows"]), msg=gid)
        us = next(x for x in BLOCKS["ports"]["groups"] if x["id"] == "us")
        other = us["rows"][-1]
        self.assertTrue(other["other"])
        self.assertEqual(other["count"], len(set(metcoal.ports(US, y, "metallurgical")) | set(metcoal.ports(US, y, "thermal"))) - len(us["rows"]) + 1)

    def test_the_check_figures_are_the_page_flows(self):
        g = BLOCKS["pairs"]["groups"][0]
        text = g["check"]["text"]
        flows = {f["d"]: f["v"] for f in the_flows() if f["o"] == "AUS" and f["y"] == INPUTS["customs"]}
        top = max((r for r in g["rows"] if r["d"] in flows and abs((r["met"] + r["thermal"]) / flows[r["d"]] - 1) <= 0.02), key=lambda r: flows[r["d"]], default=None)
        if top:
            self.assertIn(f"{CB.name_of(top['d'])} {top['met'] + top['thermal']:.1f} against {flows[top['d']]:.1f} Mt", text)

    def test_the_whole_check_sentence_is_the_two_files(self):
        """Mutation: a percentage, the word below/above or a market name changed in the clause after '; the others: ' (South Korea 5% -> 6% below,
        India 28% below -> 38% above). The whole sentence is rebuilt here, with this file's own arithmetic, from the Department's cache, the customs
        flows of the thermal coal page and the country names, and compared with the file's."""
        g = BLOCKS["pairs"]["groups"][0]
        names = {c["c"]: c["name"] for c in load("countries", "index.json")}
        flows = {f["d"]: f["v"] for f in the_flows() if f["o"] == "AUS" and f["y"] == INPUTS["customs"]}
        markets = aus_req_coal.load()
        met, thermal = markets["met"]["markets"], markets["thermal"]["markets"]
        within, others = [], []
        for d in met:
            both = met[d] + thermal[d]
            if d not in flows:
                others.append((float("inf"), f"{names[d]}: no customs row on the page"))
                continue
            gap = both / flows[d] - 1
            if abs(gap) <= 0.02:
                within.append((flows[d], f"{names[d]} {both:.1f} against {flows[d]:.1f} Mt"))
            else:
                others.append((abs(gap), f"{names[d]} {abs(gap):.0%} {'above' if gap > 0 else 'below'}"))
        n, m = len(within), len(met)
        self.assertTrue(0 < n < m and others, "the three clauses of the sentence are all there to compare")
        want = (f"For {NUMBER_WORDS[n]} of the {NUMBER_WORDS[m]} markets the Department's two figures add to within 2% of the customs record of all coal "
                f"({max(within)[1]}); the others: " + ", ".join(t for _, t in sorted(others)) + " (Atlas calc)")
        c = g["check"]
        self.assertEqual(c["text"], want)
        self.assertEqual((c["within"], c["of"]), (n, m))

    def test_the_blocks_other_than_the_compare_sentence_are_rebuilt_from_the_tracked_files(self):
        """Mutation: any word, figure or link of the port block or of the United States and Queensland groups changed in the file ('six principal' in
        the Australian definition, 'one row' in a port note, a changed url, a changed group title, 'bituminous +1 Mt' in a rank row). Rebuilt here by the
        builder's functions on the tracked inputs alone (no EIA, no raw/)."""
        y = INPUTS["customs"]
        self.assertEqual(CB.ports_block(y), BLOCKS["ports"])
        built = CB.pairs_block(y, the_flows(), aus_req_coal.load(), None)
        self.assertEqual(built["groups"][1:], BLOCKS["pairs"]["groups"][1:])
        own = {k: v for k, v in BLOCKS["pairs"]["groups"][0].items() if k != "compare"}
        self.assertEqual(built["groups"][0], own)

    def test_the_compare_sentence_is_the_two_tables(self):
        """Mutation: a figure of the sentence under the Australian group changed in the file (EIA's metallurgical 171.1, the Department's 153.0 or the all coal
        362.0). Recomputed here from the Department's cache and the exports tables of the two coal histories (EIA's metallurgical, and its thermal coal = all minus metallurgical)."""
        a = aus_req_coal.load()
        g = BLOCKS["pairs"]["groups"][0]
        hist = {}
        for name in ("met-coal", "thermal-coal"):
            e = load("commodities", "history", name + ".json")["t"]["exports"]
            if a["y"] not in e["years"] or "AUS" not in e["c"]:
                self.skipTest("the history of " + name + " has no Australian figure for the year of the Department's table")
            hist[name] = e["c"]["AUS"][e["years"].index(a["y"])]
        d_met = a["met"]["total"]
        d_all = d_met + a["thermal"]["total"]
        e_met = hist["met-coal"]
        e_all = e_met + hist["thermal-coal"]
        text = g.get("compare")
        self.assertIsInstance(text, str, "EIA and the Department are both read for this year: the file holds the sentence")
        self.assertTrue(text.startswith(f"Australia {a['y']}: EIA's metallurgical coal exports are "), text)
        self.assertTrue(text.endswith("(Atlas calc). The atlas does not explain the difference."), text)
        # the figures are printed to one decimal from tables rounded to three: a figure may differ from this test's by the rounding
        if abs(d_all / e_all - 1) <= 0.005:
            m = re.fullmatch(r"Australia \d+: EIA's metallurgical coal exports are ([\d.]+) Mt and the Department's ([\d.]+) Mt; the two add to the same ([\d.]+) Mt of all coal \(Atlas calc\)\. The atlas does not explain the difference\.", text)
            self.assertIsNotNone(m, text)
            figures = (float(m.group(1)), float(m.group(2)), float(m.group(3)))
            wanted = (e_met, d_met, e_all)
        else:
            m = re.fullmatch(r"Australia \d+: EIA's metallurgical coal exports are ([\d.]+) Mt and the Department's ([\d.]+) Mt; the Department's two figures add to ([\d.]+) Mt, EIA's all coal is ([\d.]+) Mt \(Atlas calc\)\. The atlas does not explain the difference\.", text)
            self.assertIsNotNone(m, text)
            figures = tuple(float(x) for x in m.groups())
            wanted = (e_met, d_met, d_all, e_all)
        for got, want in zip(figures, wanted):
            self.assertAlmostEqual(got, want, delta=0.06, msg=text)

    def test_types_against_the_exports_tables_of_the_pages(self):
        """The thermal figure of a row is the page's own table of thermal coal exports (all minus metallurgical), the metallurgical figure the other page's."""
        t = BLOCKS["types"]
        if THERMAL["exports"]["y"] != t["y"] or MET["exports"]["y"] != t["y"]:
            self.skipTest("the exports tables of the pages are of another year")
        th = {r["c"]: r["v"] for r in THERMAL["exports"]["rows"]}
        me = {r["c"]: r["v"] for r in MET["exports"]["rows"]}
        for r in t["rows"]:
            self.assertAlmostEqual(r["thermal"], th.get(r["c"], 0), delta=0.006, msg=r["c"])
            self.assertAlmostEqual(r["met"], me.get(r["c"], 0), delta=0.006, msg=r["c"])
        self.assertAlmostEqual(t["world"]["met"], MET["exports"]["world"], delta=0.006)
        self.assertAlmostEqual(t["world"]["all"] - t["world"]["met"], THERMAL["exports"]["world"], delta=0.06)
        for r in t["rows"]:
            self.assertAlmostEqual(r["share"], r["met"] / r["all"], delta=6e-5)

    def test_rank_against_the_production_tables_of_the_pages(self):
        r = BLOCKS["rank"]
        lig = next(x for x in THERMAL["extra"] if x["key"] == "lignite-production")["table"]
        if lig["y"] != r["y"] or MET["production"]["y"] != r["y"]:
            self.skipTest("the production tables of the pages are of another year")
        lg = {x["c"]: x["v"] for x in lig["rows"]}
        me = {x["c"]: x["v"] for x in MET["production"]["rows"]}
        for row in r["rows"]:
            self.assertAlmostEqual(row["lignite"] or 0, lg.get(row["c"], 0), delta=0.006, msg=row["c"])
            self.assertAlmostEqual(row["metallurgical"] or 0, me.get(row["c"], 0), delta=0.006, msg=row["c"])
        self.assertAlmostEqual(r["world"]["lignite"], lig["world"], delta=0.06)
        self.assertAlmostEqual(r["world"]["metallurgical"], MET["production"]["world"], delta=0.06)
        # all coal minus metallurgical coal is the thermal coal production table of the page
        th = {x["c"]: x["v"] for x in THERMAL["production"]["rows"]}
        for row in r["rows"]:
            if THERMAL["production"]["y"] == r["y"]:
                self.assertAlmostEqual(row["all"] - (row["metallurgical"] or 0), th[row["c"]], delta=0.06, msg=row["c"])  # the page table is rounded to 0.1 Mt above 100


class Builder(unittest.TestCase):
    """2: the builder on fixtures. No raw/, no cache of EIA's file: the `Eia` object of build_commodities.py is made with the series the case needs."""

    def types_eia(self):
        # 16 exporters of all coal in 2025; ZAF has no metallurgical series; COL reports more metallurgical coal than all coal; 2024 is older
        all_ = {"IDN": 500000, "AUS": 350000, "RUS": 190000, "USA": 84000, "ZAF": 73000, "MNG": 70000, "COL": 40000, "CAN": 37000, "KAZ": 32000, "NLD": 19000,
                "MOZ": 15000, "PHL": 12000, "POL": 4800, "CHN": 4000, "TZA": 3400, "IND": 1900}
        met = {"AUS": 168000, "RUS": 40000, "USA": 45000, "MNG": 53000, "COL": 41000, "CAN": 30000, "KAZ": 600, "NLD": 7800, "MOZ": 9000, "POL": 2700, "CHN": 3900}
        a = {c: {2024: v * 0.9, 2025: float(v)} for c, v in all_.items()}
        m = {c: {2024: v * 0.9, 2025: float(v)} for c, v in met.items()}
        a["WORL"] = {2024: 1.3e6, 2025: 1.4e6}
        m["WORL"] = {2024: 3.0e5, 2025: 3.5e5}
        return eia_with({CB.ALL_EXPORTS: a, CB.MET_EXPORTS: m}), all_, met

    def test_types_split(self):
        """Mutations: a thermal figure negative or equal to all coal for a country missing from the metallurgical table, a thermal figure that is not all minus
        metallurgical, a share that is not metallurgical over all, a 15th row."""
        eia, all_, met = self.types_eia()
        b = CB.types_block(eia)
        self.assertEqual(b["y"], 2025)
        self.assertEqual(len(b["rows"]), 14)
        self.assertEqual([r["c"] for r in b["rows"]], [c for c, _ in sorted(all_.items(), key=lambda kv: -kv[1])][:14])
        by = {r["c"]: r for r in b["rows"]}
        zaf = by["ZAF"]
        self.assertEqual((zaf["all"], zaf["met"], zaf["thermal"], zaf["share"]), (73.0, 0.0, 73.0, 0.0))  # missing in the metallurgical table: no metallurgical coal
        for r in b["rows"]:
            self.assertGreaterEqual(r["thermal"], 0, r["c"])
            self.assertGreaterEqual(r["met"], 0, r["c"])
        col = by["COL"]
        self.assertEqual((col["thermal"], col["met"], col["share"]), (0.0, 41.0, 1.0))  # more metallurgical than all: thermal is 0, never negative, share at most 1
        aus = by["AUS"]
        self.assertEqual((aus["all"], aus["met"], aus["thermal"]), (350.0, 168.0, 182.0))
        self.assertAlmostEqual(aus["share"], 168 / 350, places=4)
        self.assertEqual(b["world"], {"all": 1400.0, "met": 350.0})
        self.assertNotIn("IND", by)

    def test_types_year_is_the_latest_year_both_series_have(self):
        eia, _, _ = self.types_eia()
        del eia.s[CB.MET_EXPORTS]["WORL"][2025]
        self.assertEqual(CB.types_block(eia)["y"], 2024)

    def test_rank_rows_and_the_note_of_a_row_that_does_not_add_up(self):
        rows = {"CHN": (4400.0, 490.0, 3190.0, None, 232.0, 523.0), "IND": (1000.0, 0.1, 38.0, 867.0, 40.0, 59.0), "USA": (480.0, 2.7, 167.0, 215.0, 35.6, 58.5),
                "DEU": (84.0, None, None, None, 84.0, None), "XXX": (100.0, 10.0, 10.0, 10.0, 10.0, 10.0)}
        names = ["7-1", "11-1", "12-1", "119-1", "14-1", "130-1"]
        series = {(n, "MT"): {} for n in names}
        for c, vals in rows.items():
            if c == "XXX":
                continue
            for n, v in zip(names, vals):
                if v is not None:
                    series[(n, "MT")].setdefault(c, {})[2025] = v * 1000
        for n, tot in zip(names, (9000, 600, 4400, 1750, 960, 1050)):
            series[(n, "MT")]["WORL"] = {2025: tot * 1000.0}
        b = CB.rank_block(eia_with(series))
        self.assertEqual([r["c"] for r in b["rows"]], ["CHN", "IND", "USA", "DEU"])
        by = {r["c"]: r for r in b["rows"]}
        self.assertIsNone(by["CHN"]["subbituminous"])  # a rank EIA gives as zero, or does not give for the country, is a dash
        self.assertEqual(by["IND"]["bituminous"], 38.0)
        self.assertNotIn("n", by["IND"])
        # a row whose ranks do not add up within 0.5% is kept as EIA gives it and says so (CHN: 4400 against 4435)
        self.assertIn("n", by["CHN"])
        self.assertIn("The five ranks add to 4435.0 Mt", by["CHN"]["n"])
        self.assertEqual(b["world"]["all"], 9000.0)
        self.assertEqual(b["ranks"], ["anthracite", "bituminous", "subbituminous", "lignite", "metallurgical"])

    def aus_cache(self):
        return {"y": 2024, "met": {"total": 100.0, "markets": {"JPN": 30.0, "CHN": 20.0, "IND": 10.0, "KOR": 5.0, "TWN": 4.0}},
                "thermal": {"total": 200.0, "markets": {"JPN": 80.0, "CHN": 70.0, "IND": 5.0, "KOR": 12.0, "TWN": 20.0}}, "table_source": "Source: a fixture."}

    def flows(self, cust):
        return [{"o": "AUS", "d": d, "y": 2024, "v": v} for d, v in cust.items()] + [{"o": "AUS", "d": "JPN", "y": 2023, "v": 999.0}, {"o": "IDN", "d": "JPN", "y": 2024, "v": 999.0}]

    def test_check_sentence_counts_and_words(self):
        """Mutation: a typed count ("four of the five", "three of the five"): five fixtures with five different counts, and the words follow the count."""
        rows = [{"d": d, "met": self.aus_cache()["met"]["markets"][d], "thermal": self.aus_cache()["thermal"]["markets"][d]} for d in ("JPN", "CHN", "IND", "KOR", "TWN")]
        both = {r["d"]: r["met"] + r["thermal"] for r in rows}
        for n in range(0, 6):
            cust = {d: (both[d] * 1.01 if i < n else both[d] * 1.3) for i, d in enumerate(both)}
            s, within, of = CB.check_sentence(rows, self.flows(cust), 2024)
            self.assertEqual((within, of), (n, 5))
            head = "For all five markets" if n == 5 else "For none of the five markets" if n == 0 else f"For {NUMBER_WORDS[n]} of the five markets"
            self.assertTrue(s.startswith(head + " the Department's two figures add to within 2% of the customs record of all coal"), s)
            self.assertTrue(s.endswith("(Atlas calc)"))
            self.assertEqual("the others" in s, n < 5)

    def test_check_sentence_names_the_largest_market_within_and_the_gaps_of_the_others(self):
        rows = [{"d": "JPN", "met": 30.0, "thermal": 80.0}, {"d": "CHN", "met": 20.0, "thermal": 70.0}, {"d": "IND", "met": 10.0, "thermal": 5.0}, {"d": "KOR", "met": 5.0, "thermal": 12.0}]
        cust = {"JPN": 111.0, "CHN": 90.5, "IND": 30.0}  # JPN +1.0% below, CHN within, IND -50%, KOR no customs row
        s, within, of = CB.check_sentence(rows, self.flows(cust), 2024)
        self.assertEqual((within, of), (2, 4))
        self.assertIn("(Japan 110.0 against 111.0 Mt)", s)  # the largest customs market within the tolerance is the example
        self.assertIn("India 50% below", s)
        self.assertIn("South Korea: no customs row on the page", s)
        self.assertLess(s.index("India"), s.index("South Korea"))  # the gaps in ascending order, the market with no row last

    def test_the_three_groups_are_three_sources_never_added(self):
        """Mutation: the Queensland rows summed with the Department's Australian rows (or the United States' with either)."""
        aus = self.aus_cache()
        cust = {"JPN": 110.0, "CHN": 90.0, "IND": 15.0, "KOR": 17.0, "TWN": 24.0}
        eia, _, _ = self.types_eia()
        p = CB.pairs_block(2024, self.flows(cust), aus, None)
        g = {x["id"]: x for x in p["groups"]}
        self.assertEqual([x["id"] for x in p["groups"]], ["aus", "us", "qld"])
        self.assertEqual({r["d"]: (r["met"], r["thermal"]) for r in g["aus"]["rows"]}, {d: (aus["met"]["markets"][d], aus["thermal"]["markets"][d]) for d in aus["met"]["markets"]})
        q = metcoal.pairs(QLD, 2024, "metallurgical")
        jpn_q = next(r for r in g["qld"]["rows"] if r["d"] == "JPN")
        self.assertEqual(jpn_q["met"], round(q["JPN"] / 1e6, 3))
        self.assertNotEqual(jpn_q["met"], g["aus"]["rows"][0]["met"] + jpn_q["met"])
        self.assertNotIn("total", set(keys(p)))
        self.assertNotIn("compare", g["aus"])  # no EIA instance: no comparison note
        self.assertEqual(len({x["s"] for x in p["groups"]}), 3)

    def test_the_comparison_note_when_the_totals_agree_and_when_they_do_not(self):
        aus = self.aus_cache()  # 100 + 200 = 300 Mt
        same = CB._compare_note(aus, eia_with({CB.ALL_EXPORTS: {"AUS": {2024: 300100.0}}, CB.MET_EXPORTS: {"AUS": {2024: 110000.0}}}))
        self.assertIn("EIA's metallurgical coal exports are 110.0 Mt and the Department's 100.0 Mt; the two add to the same 300.1 Mt of all coal (Atlas calc)", same)
        diff = CB._compare_note(aus, eia_with({CB.ALL_EXPORTS: {"AUS": {2024: 320000.0}}, CB.MET_EXPORTS: {"AUS": {2024: 110000.0}}}))
        self.assertIn("the Department's two figures add to 300.0 Mt, EIA's all coal is 320.0 Mt", diff)
        for n in (same, diff):
            self.assertTrue(n.endswith("The atlas does not explain the difference."))
        self.assertIsNone(CB._compare_note(aus, eia_with({CB.ALL_EXPORTS: {"AUS": {2023: 1.0}}, CB.MET_EXPORTS: {"AUS": {2023: 1.0}}})))  # another year: no note

    def test_ports(self):
        p = CB.ports_block(2024)
        qld, us = p["groups"]
        self.assertEqual([r["p"] for r in qld["rows"]], sorted((r["p"] for r in qld["rows"]), key=lambda n: -next(r["all"] for r in qld["rows"] if r["p"] == n)))
        self.assertIn("Hay Point", [r["p"] for r in qld["rows"]])
        self.assertEqual(len(us["rows"]), CB.TOP_DISTRICTS + 1)
        self.assertTrue(us["rows"][-1].get("other"))
        self.assertEqual(us["rows"][-1]["p"], "All other districts")
        self.assertNotRegex(p["nsw"]["text"], r"\d", "no Newcastle figure: the builder's sentence holds no number (mutation: a figure typed into it)")
        # a row is its two kinds added, the row of the other districts too (mutation: the row of the other districts without its thermal coal)
        for g in p["groups"]:
            for r in g["rows"]:
                self.assertAlmostEqual(r["all"], (r["met"] or 0) + (r["thermal"] or 0), delta=0.0011, msg=f"{g['id']} {r['p']}")
        other = us["rows"][-1]
        self.assertEqual(other["count"], len(CB.metcoal.ports(CB.US, 2024, "metallurgical").keys() | CB.metcoal.ports(CB.US, 2024, "thermal").keys()) - CB.TOP_DISTRICTS)


class FailingBuild(unittest.TestCase):
    """3: a block that cannot be built leaves the file as it is (all or the previous), and the run goes on."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.path = os.path.join(self.tmp, "blocks.json")

    def docs(self):
        return {"thermal-coal": {"flows": copy.deepcopy(THERMAL["flows"])}}

    def test_a_failing_build_keeps_the_file_byte_for_byte(self):
        """Mutation: the file rewritten without the block (or truncated) when its input is missing."""
        shutil.copyfile(os.path.join(DATA, "commodities", "coal", "blocks.json"), self.path)
        before = raw_bytes(self.path)
        problems = []
        with self.assertRaises(CB.Kept):
            CB.build(self.docs(), eia_with({}), B.BACI_YEAR, self.tmp, problems)  # no series of EIA at all: the types and the ranks cannot be built
        self.assertEqual(raw_bytes(self.path), before)
        self.assertTrue(any(p.startswith("types:") for p in problems) and any(p.startswith("rank:") for p in problems), problems)
        with self.assertRaises(CB.Kept):
            CB.build({}, None, B.BACI_YEAR, self.tmp, [])  # no Main flows on the page: no pair block
        self.assertEqual(raw_bytes(self.path), before)

    def test_without_a_file_the_blocks_that_can_be_built_are_written_and_the_others_left_out(self):
        problems = []
        out = CB.build(self.docs(), eia_with({}), B.BACI_YEAR, self.tmp, problems)
        doc = json.loads(raw_bytes(out))
        self.assertEqual(out, self.path)
        self.assertEqual(set(doc) - {"id", "inputs", "grades"}, {"pairs", "ports"})  # EIA's blocks are not there, not empty
        self.assertTrue(problems)

    def test_nothing_to_build_writes_no_file(self):
        with mock_patch_metcoal_missing():
            out = CB.build({}, None, B.BACI_YEAR, os.path.join(self.tmp, "sub"), [])
        self.assertIsNone(out)
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "sub", "blocks.json")))

    def test_an_unchanged_build_does_not_rewrite_the_file(self):
        shutil.copyfile(os.path.join(DATA, "commodities", "coal", "blocks.json"), self.path)
        before = os.stat(self.path).st_mtime_ns
        eia, _, _ = Builder().types_eia()
        # the same blocks again (pairs and ports only: nothing else changes, so the call raises Kept for the missing EIA blocks and the file is the same)
        with self.assertRaises(CB.Kept):
            CB.build(self.docs(), eia, B.BACI_YEAR, self.tmp, [])
        self.assertEqual(os.stat(self.path).st_mtime_ns, before)

    def test_the_run_goes_on_when_the_blocks_fail(self):
        """The hook of build_commodities.py: the call of the builder is inside a try, the failure is a warning, and the page notes follow the file's existence."""
        src = read("pipeline", "commodities", "build_commodities.py")
        i = src.index("CB.build(docs, eia, BACI_YEAR")
        before, after = src[:i], src[i:i + 900]
        self.assertTrue(before.rstrip().endswith("try:"), "the call is the first line of a try")
        self.assertRegex(after, r"except Exception as e:.*\n\s+warn\(f\"coal blocks NOT rebuilt")
        self.assertIn("keeps its previous content", after)
        self.assertNotIn("sys.exit", after.split("# ------------------------------------------------------------ series by country")[0])


class mock_patch_metcoal_missing:
    """The caches of the pairs are not available: `metcoal.pairs` and `metcoal.ports` raise, as when a year is not held."""

    def __enter__(self):
        self.pairs, self.ports, self.meta = metcoal.pairs, metcoal.ports, metcoal.meta

        def refuse(*a, **k):
            raise ValueError("the cache does not hold the year")

        metcoal.pairs = metcoal.ports = refuse
        aus_req_coal._DOC.clear()
        self.load = aus_req_coal.load
        aus_req_coal.load = refuse
        return self

    def __exit__(self, *a):
        metcoal.pairs, metcoal.ports, metcoal.meta = self.pairs, self.ports, self.meta
        aus_req_coal.load = self.load


class Words(unittest.TestCase):
    """4: the words a visitor reads, the notes of the pages and the registry."""

    def visitor_strings(self):
        out = list(strings(BLOCKS))
        out += [CB.page_note("thermal-coal"), CB.page_note("met-coal")]
        for cid, doc in (("thermal-coal", THERMAL), ("met-coal", MET)):
            out += [n for n in doc["notes"] if "Coal exports by type" in n]
        return out

    def test_no_pipeline_word_in_what_a_visitor_reads(self):
        """Mutation: a sentence that says cache, builder, raw or extract (the file names are those of the registry, not printed)."""
        for s in self.visitor_strings():
            self.assertIsNone(re.search(r"\b(cache|caches|builder|raw|extract\w*)\b", s, re.I), s)

    def test_the_notes_of_the_pages_and_their_titles(self):
        for cid, doc in (("thermal-coal", THERMAL), ("met-coal", MET)):
            note = CB.page_note(cid)
            self.assertEqual(doc["notes"].count(note), 1, cid)
            self.assertTrue(doc["notes"][-1] == note, cid)
        self.assertIn('"Production by rank"', CB.page_note("thermal-coal"))
        self.assertNotIn("Production by rank", CB.page_note("met-coal"))
        self.assertIn("are customs data for all coal", CB.page_note("thermal-coal"))
        self.assertIn("they are not the flows above, which are metallurgical coal only", CB.page_note("met-coal"))
        for t in ("Coal exports by type", "Thermal and metallurgical coal by pair", "Coal exported by port"):
            self.assertIn(f'"{t}"', CB.page_note("met-coal"))

    def test_no_forbidden_figure_and_no_estimate_for_the_departments_rows(self):
        text = json.dumps(BLOCKS, ensure_ascii=False)
        self.assertNotRegex(text, r"\bestimate", "the Department's rows are not estimates (the label of a coal total carries no footnote letter)")
        self.assertNotRegex(json.dumps(BLOCKS["pairs"]), r"[Mm]onthly", "the workbook is a calendar-year table, not a monthly one")  # (the Port of Newcastle's reports, in the ports block, are monthly)
        self.assertEqual({g["s"] for g in BLOCKS["pairs"]["groups"]}, {AUS, US, QLD})

    def test_the_documents_type_the_builders_constants_and_nothing_else(self):
        """METHODOLOGY.md types the constants of the builder (the count of exporters, the floor, the tolerances, the sizes of the lists); a change of a constant fails here."""
        text = " ".join(read("METHODOLOGY.md").split())
        i = text.index("### Coal by type, by port and by rank")
        sec = text[i:text.index("## 11. Infrastructure layer", i)]
        self.assertIn(f"The {CB.TOP_EXPORTERS} largest exporters of all coal", sec)
        self.assertIn(f"listed from {CB.PAIR_MIN} Mt of either kind", sec)
        self.assertIn(f"within {CB.PAIR_TOLERANCE:.0%} of the customs record", sec)
        self.assertIn(f"within {CB.RANK_TOLERANCE:.1%} (an atlas check)", sec)
        self.assertIn("The ten largest producers" if CB.TOP_PRODUCERS == 10 else "?", sec)
        self.assertIn("the five largest, then one row for the others" if CB.TOP_DISTRICTS == 5 else "?", sec)
        # the sections of the documents that describe the blocks
        guide = " ".join(read("docs", "UPDATING.md").split())
        head = "### Coal by type, by port and by rank (by hand, when the Department's workbook or the coal caches are newer)"
        self.assertEqual(guide.count(head), 1)
        self.assertLess(guide.index("### Metallurgical coal by pair of countries"), guide.index(head))
        self.assertLess(guide.index(head), guide.index("### Proved reserves of oil and gas"))
        for f in ("pipeline/trade/aus_req_lng.py", "pipeline/trade/aus_req_coal.py", "pipeline/commodities/build_commodities.py", "NOTICE.md", "METHODOLOGY.md", "test_w3a.py", "test_fw3a.py", "test_metcoal.py"):
            self.assertIn(f, guide[guide.index(head):], f)
        for cmd in ("aus_req_coal.py", "build_commodities.py", "sources_table.py", "notice_lists.py"):
            self.assertIn(f".venv/bin/python -I pipeline/{'trade' if cmd.startswith('aus') else 'commodities' if cmd.startswith('build') else 'common'}/{cmd}", guide[guide.index(head):])
        notice = " ".join(read("NOTICE.md").split())
        for bullet in ("**Queensland Government**", "**EIA coal exports**", "**Department of Industry, Science and Resources, Commonwealth of Australia**"):
            j = notice.index(bullet)
            self.assertIn("coal blocks", notice[j:j + 400], bullet)

    def test_the_update_guide_says_what_the_annual_job_does_with_the_file(self):
        """Mutation: the guide saying that no scheduled job renews the file, while the annual job's commodity build rewrites it."""
        job = read("pipeline", "annual", "update_annual.py")
        self.assertRegex(job, r'chain\.append\(\("build-commodities", lambda: build_commodities\(commodities\)')
        self.assertRegex(read("pipeline", "commodities", "build_commodities.py"), r"\bCB\.build\(")
        guide = " ".join(read("docs", "UPDATING.md").split())
        head = "### Coal by type, by port and by rank"
        sec = guide[guide.index(head):guide.index("### Proved reserves of oil and gas")]
        self.assertIn("The annual job rewrites it, in its commodity build", sec)
        self.assertNotRegex(sec, r"no scheduled job renews it")
        self.assertIn("no scheduled job reads the Department's workbook or renews the `metcoal_*` caches", sec)

    def test_the_registry_texts(self):
        reg = {s["id"]: s for s in load("sources.json")}
        self.assertIn("metallurgical coal and thermal coal exports", reg[AUS]["use"])
        self.assertIn("pairs of the coal pages", reg[AUS]["use"])
        self.assertIn("aus_req_coal.py", reg[AUS]["access"])
        self.assertTrue(reg[AUS]["licence"].startswith("CC BY 4.0 "))
        self.assertEqual(aus_req_coal.licence(), "CC BY 4.0")
        self.assertIn("destination and customs district", reg[US]["use"])
        self.assertIn("steam coal", reg[US]["use"])


if __name__ == "__main__":
    unittest.main()
