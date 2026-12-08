"""The tables of the USGS file that the metal pages show beside their own: the aluminium smelter capacity, the ferrosilicon production,
the apparent consumption of alumina (an Atlas estimate, with the map's colouring), the United States blocks of molybdenum and graphite,
and the clause that names the countries a table marks NA (not available).

The classes that read the published files (`data/commodities`) run everywhere; those that read the USGS file (`raw/usgs`, not tracked)
are skipped when it is absent. No year, count or figure is typed: each is read from the files, and each comparison is a function that the
mutation tests apply to a table changed on purpose (the column of the other year, two countries' values swapped, the unit label dropped).

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_usgs_extra_tables.py"   (also with GITHUB_ACTIONS=true CI=true)
"""
import copy
import json
import os
import re
import sys
import tempfile
import unittest
from unittest import mock

import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
for sub in ("freight", "trade", "geo", "commodities"):
    p = os.path.join(ROOT, "pipeline", sub)
    if p not in sys.path:
        sys.path.insert(0, p)

import build_commodities as B  # noqa: E402
import history as H  # noqa: E402
import metals as M  # noqa: E402

COMMOD = os.path.join(ROOT, "data", "commodities")
HAS_PAGES = os.path.exists(os.path.join(COMMOD, "aluminium.json"))
HAS_USGS = os.path.exists(B.USGS_FILE)
# the pages whose reserves tables name countries that the file marks NA, and the commodity name of each in the file
NA_PAGES = {"rare-earths": "Rare Earths", "tin": "Tin", "silver": "Silver", "zinc": "Zinc", "lead": "Lead", "manganese": "Manganese"}


def page(cid):
    with open(os.path.join(COMMOD, cid + ".json"), encoding="utf-8") as f:
        return json.load(f)


def history(cid):
    with open(os.path.join(COMMOD, "history", cid + ".json"), encoding="utf-8") as f:
        return json.load(f)["t"]


def extra(doc, key):
    return next(x["table"] for x in doc["extra"] if x["key"] == key)


def usgs_frame():
    """The file read with the options of the builder: "NA" stays a text and a blank cell stays empty."""
    return pd.read_csv(B.USGS_FILE, encoding="latin-1", dtype=str, keep_default_na=False)


def usgs_lines(frame, commodity, detail, year):
    """({iso: value}, other, [names of the countries with no number], {name: code}) of one statistic of the world tables of the file."""
    x = frame[frame["Section"].str.startswith("World") & frame["Commodity"].str.startswith(commodity)
              & (frame["Statistics_detail"] == detail) & (frame["Year"] == str(year))]
    vals, other, nonnum = {}, None, {}
    for _, r in x.iterrows():
        name, v = r["Country"].strip(), r["Value"].strip().replace(",", "")
        if name == "World total":
            continue
        if name == "Other countries":
            other = float(v) if re.fullmatch(r"\d+(\.\d+)?", v) else None
        elif re.fullmatch(r"\d+(\.\d+)?", v):
            vals[B.iso_from_name(name, "usgs")] = float(v)
        elif re.search(r"\w", v):  # a dash or an empty cell is no figure at all, as the builder reads it; W, NA, a range or a word is named
            nonnum[name.replace(chr(0x92), "'")] = v
    return vals, other, nonnum


def compare(table, vals, other):
    """{iso: (table, file)} for each country whose figure differs, with 'other' for the line of that name."""
    got = {r["c"]: r["v"] for r in table["rows"]}
    bad = {c: (got.get(c), vals.get(c)) for c in set(got) | set(vals) if got.get(c) != vals.get(c)}
    if table.get("other") != other:
        bad["other"] = (table.get("other"), other)
    return bad


def by_hand(cons, refinery, imports, exports):
    """The rows of the consumption table that production + imports - exports of the page's own tables does not give, within the rounding of
    the three inputs (the table keeps three significant digits, the trade tables four decimals): [(iso, table, computed)]."""
    y = cons["y"]
    i = refinery["years"].index(y)
    imp = {r["c"]: r["v"] for r in imports["rows"]}
    exp = {r["c"]: r["v"] for r in exports["rows"]}
    bad, checked = [], 0
    for r in cons["rows"]:
        c = r["c"]
        if c not in refinery["c"] or c not in imp or c not in exp:
            continue  # a flow below the smallest figure of a trade table is not a row of it: that row is not checked by hand
        checked += 1
        v = refinery["c"][c][i] + imp[c] - exp[c]
        if abs(r["v"] - v) > 0.006 * r["v"] + 0.0003:
            bad.append((c, r["v"], v))
    return bad, checked


@unittest.skipUnless(HAS_PAGES, "data/commodities is absent")
class CapacityAndFerrosilicon(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.al, cls.fe = page("aluminium"), page("ferro-alloys")
        cls.cap = extra(cls.al, "capacity")
        cls.fs = extra(cls.fe, "ferro-silicon-production")

    def test_the_two_tables_are_usgs_tables_of_the_year_of_the_aluminium_production_table(self):
        for t in (self.cap, self.fs):
            self.assertEqual(t["s"], "usgs-mcs")
            self.assertEqual(t["y"], self.al["production"]["y"])  # the ferro-alloys page has no production table: the year of the edition
            self.assertIsNotNone(t.get("other"))
            self.assertTrue(t["world"] > 0)
            self.assertTrue(t["rows"])

    def test_the_tables_carry_their_series_of_two_years(self):
        for cid, key in (("aluminium", "capacity"), ("ferro-alloys", "ferro-silicon-production")):
            h = history(cid)[key]
            self.assertEqual(h["years"][-1], extra(page(cid), key)["y"])
            self.assertEqual(len(h["years"]), 2)
            self.assertEqual(h["s"], "usgs-mcs")

    def test_the_ferrosilicon_note_says_that_the_world_total_excludes_the_united_states(self):
        self.assertIn("Excludes U.S. production", self.fs["n"])  # USGS's own words, from the world row of the file
        self.assertIn("United States (W)", self.fs["n"])  # the United States figure is withheld
        self.assertEqual(self.fs["basis"], "silicon content")  # the file's own words for the chapter

    def test_a_page_with_a_usgs_production_table_among_its_extra_tables_does_not_deny_having_one(self):
        # a table of the extra list whose key ends in "-production" is the page's first production table when the page has no `production` section:
        # no note of such a page may begin "No production table" (the page would say both things at once)
        pages = [json.load(open(os.path.join(COMMOD, f), encoding="utf-8")) for f in sorted(os.listdir(COMMOD)) if f.endswith(".json") and f != "index.json"]
        seen = [d for d in pages if isinstance(d, dict) and any(x["key"].endswith("-production") and x["table"].get("s") == "usgs-mcs" for x in d.get("extra", []))]
        self.assertTrue(seen, "no page holds a USGS production table among its extra tables")
        for d in seen:
            self.assertEqual([n[:60] for n in d.get("notes", []) if n.startswith("No production table")], [], d["id"])
        # the ferro-alloys page is one of them, and its note says what USGS gives and what it does not
        fe = page("ferro-alloys")
        self.assertIn("ferro-alloys", [d["id"] for d in seen])
        self.assertTrue(any(n.startswith("Production: USGS gives a world table of ferrosilicon only") for n in fe["notes"]))

    def test_no_ratio_of_output_to_capacity_is_stored(self):
        self.assertFalse({"util", "ratio", "use"} & set(self.cap))
        self.assertFalse({"util", "ratio", "use"} & set(self.al))

    def test_the_capacity_table_is_a_year_end_table_in_kilotonnes_with_a_basis(self):
        self.assertEqual((self.cap["u"], self.cap["basis"]), ("kt", "year-end capacity"))
        self.assertIn("year-end", self.cap["n"])

    def test_the_two_tables_are_in_the_concentration_block(self):
        self.assertIn("capacity", self.al["concentration"])
        self.assertIn("ferro-silicon-production", self.fe["concentration"])


@unittest.skipUnless(HAS_PAGES, "data/commodities is absent")
class AluminaConsumption(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bx = page("bauxite")
        cls.c = cls.bx["consumption"]
        cls.h = history("bauxite")
        cls.imp, cls.exp = extra(cls.bx, "alumina-imports"), extra(cls.bx, "alumina-exports")

    def test_it_is_an_atlas_estimate_in_alumina_tonnes_that_is_not_a_ranking(self):
        c = self.c
        self.assertEqual((c["s"], c["u"], c["est"], c["norank"]), ("atlas", "Mt alumina", True, True))
        self.assertTrue(c["n"].startswith("Atlas estimate"))
        self.assertEqual(self.bx["labels"]["consumption"], f"Apparent consumption — alumina, {c['y']} (Atlas estimate)")
        self.assertEqual(c["basis"], "alumina, apparent consumption")
        for r in c["rows"]:
            self.assertTrue(r["est"] and r["s"] == "atlas")

    def test_the_year_is_the_year_before_the_usgs_year_of_the_page(self):
        self.assertEqual(self.c["y"], self.bx["refinery"]["y"] - 1)  # the guard of consumption_tables: the USGS column and the customs year agree

    def test_it_says_what_the_two_inputs_are(self):
        n = self.c["n"]
        for words in ("HS 281820", "gross weight", "calcined-equivalent weight", "chemicals and other non-metallurgical uses", "not metal"):
            self.assertIn(words, n)

    def test_the_rows_reproduce_by_hand_from_the_pages_own_tables(self):
        bad, checked = by_hand(self.c, self.h["refinery"], self.imp, self.exp)
        self.assertEqual(bad, [])
        self.assertTrue(checked, "no row could be checked by hand")

    def test_mutation_the_other_year_column_of_production_is_caught(self):
        r = copy.deepcopy(self.h["refinery"])
        r["c"] = {c: list(reversed(v)) for c, v in r["c"].items()}  # the column of the other year read as the table's year
        bad, _ = by_hand(self.c, r, self.imp, self.exp)
        self.assertTrue(bad)

    def test_every_country_left_out_is_named_in_the_note(self):
        listed = {r["c"] for r in self.c["rows"]}
        y = self.c["y"]
        i = self.h["refinery"]["years"].index(y)
        left = [c for c, v in self.h["refinery"]["c"].items() if v[i] is not None and c not in listed]
        self.assertTrue(left)
        for c in left:
            self.assertIn(B.cname(c), self.c["n"], c)

    def test_the_united_states_row_names_the_alumina_line_of_usgs(self):
        usa = next(r for r in self.c["rows"] if r["c"] == "USA")
        line = next(x for x in self.bx["us"]["consumption"] if x["label"].startswith("Alumina"))
        v = next(x["v"] for x in line["vals"] if x["y"] == self.c["y"])
        self.assertIn(f"{v:,.0f}", usa["n"])
        self.assertIn("a different definition", usa["n"])

    def test_the_map_has_the_measure_for_the_page_and_the_key_figures_do_not_change(self):
        with open(os.path.join(COMMOD, "index.json"), encoding="utf-8") as f:
            e = next(x for x in json.load(f) if x["id"] == "bauxite")
        self.assertIn("consumption", e["has"])
        self.assertNotIn("consumption", self.bx["summary"])

    def test_the_specification_names_the_unit_label_and_the_line_of_the_united_states(self):
        spec = M.CONSUMPTION["bauxite"]
        self.assertEqual((spec["ulabel"], spec["us_label"], spec["trade"][0], spec["prod"][0]), ("Mt alumina", "Alumina", "alumina", "Alumina"))
        self.assertTrue(all("ulabel" not in v for k, v in M.CONSUMPTION.items() if k != "bauxite"))  # the other three keep their own unit


class FewTablesAreNeverLeftHalfWritten(unittest.TestCase):
    """The helper skips a table whose statistic is absent; the year guard of the consumption tables removes the four together."""

    def raising_us(self):
        us = B.Usgs.__new__(B.Usgs)  # no file: its `table` is the one that stops the build when the rows are absent

        def table(*a, **k):
            raise SystemExit("USGS: no rows for X / Y / 2025")
        us.table = table
        return us

    def test_a_statistic_that_is_gone_is_a_warning_and_the_build_goes_on(self):
        docs = {e["page"]: {"extra": []} for e in M.USGS_EXTRA}
        warned = []
        with mock.patch.object(B, "warn", side_effect=warned.append):
            M.usgs_extra_tables(B, docs, self.raising_us())  # mutation: without the `try`, the SystemExit leaves here
        self.assertEqual(docs, {e["page"]: {"extra": []} for e in M.USGS_EXTRA})
        self.assertEqual(len(warned), len(M.USGS_EXTRA))
        for e, w in zip(M.USGS_EXTRA, warned):
            self.assertIn(f"{e['page']}/{e['key']}", w)

    def test_a_page_the_build_did_not_make_is_skipped(self):
        M.usgs_extra_tables(B, {}, self.raising_us())

    def test_the_entries_type_no_year_and_name_their_statistic(self):
        for e in M.USGS_EXTRA:
            self.assertEqual(set(e), {"page", "key", "title", "commodity", "detail", "u", "factor", "label", "rkind", "basis"})
            self.assertFalse(re.search(r"\b(19|20)\d\d\b", json.dumps(e)))

    def test_when_the_customs_year_differs_the_four_consumption_tables_are_not_built_at_all(self):
        docs = {c: {"labels": {}} for c in M.CONSUMPTION}
        before = copy.deepcopy(docs)
        with mock.patch.object(B, "USGS_YEAR", str(int(B.BACI_YEAR) + 5)):  # the USGS year before the edition is not the customs year
            self.assertEqual(M.consumption_tables(B, docs, None, None), {})
        self.assertEqual(docs, before)  # none of the four pages holds a half-written table
        self.assertEqual(set(M.CONSUMPTION), {"copper", "aluminium", "steel", "bauxite"})


@unittest.skipUnless(HAS_USGS and HAS_PAGES, "raw/usgs is not on disk")
class TablesAreTheFilesLines(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.f = usgs_frame()
        cls.al, cls.fe = page("aluminium"), page("ferro-alloys")

    def lines(self, commodity, detail, year):
        return usgs_lines(self.f, commodity, detail, year)

    def test_the_capacity_table_equals_the_lines_of_the_file_for_its_year(self):
        t = extra(self.al, "capacity")
        vals, other, _ = self.lines("Aluminum", "Yearend capacity", t["y"])
        self.assertEqual(compare(t, vals, other), {})
        self.assertTrue(vals)

    def test_the_ferrosilicon_table_equals_the_lines_of_the_file_for_its_year(self):
        t = extra(self.fe, "ferro-silicon-production")
        vals, other, nonnum = self.lines("Silicon", "Ferrosilicon", t["y"])
        self.assertEqual(compare(t, vals, other), {})
        self.assertIn("United States", nonnum)  # the file withholds it: W, and the note names it
        for name, code in nonnum.items():
            self.assertIn(f"{name} ({code})", t["n"])

    def test_mutation_the_column_of_the_other_year_is_caught(self):
        t = extra(self.al, "capacity")
        vals, other, _ = self.lines("Aluminum", "Yearend capacity", t["y"] - 1)
        self.assertTrue(compare(t, vals, other))  # the two columns of the file differ for at least one country

    def test_mutation_two_swapped_countries_are_caught(self):
        t = copy.deepcopy(extra(self.al, "capacity"))
        vals, other, _ = self.lines("Aluminum", "Yearend capacity", t["y"])
        a, b = next((x, y) for x in t["rows"] for y in t["rows"] if x["v"] != y["v"])
        a["v"], b["v"] = b["v"], a["v"]
        self.assertEqual(set(compare(t, vals, other)), {a["c"], b["c"]})

    def test_the_united_states_blocks_equal_the_lines_of_the_file(self):
        salient = self.f[self.f["Section"].str.contains("Salient")]
        years = {int(B.USGS_YEAR) - 1, int(B.USGS_YEAR)}
        for cid, com, det in (("molybdenum", "Molybdenum", "Consumption: Apparent"), ("graphite", "Graphite (Natural)", "Consumption, apparent")):
            line = page(cid)["us"]["consumption"]
            self.assertEqual(len(line), 1, cid)
            x = salient[(salient["Commodity"] == com) & (salient["Statistics"] == "Consumption") & (salient["Statistics_detail"] == det)
                        & salient["Year"].isin([str(y) for y in years])]
            want = {int(r["Year"]): float(r["Value"].replace(",", "")) for _, r in x.iterrows()}
            self.assertEqual({v["y"]: v["v"] for v in line[0]["vals"]}, want, cid)
            self.assertEqual(set(want), years)
        self.assertIn("Defined as imports - exports", page("graphite")["us"]["consumption"][0]["n"])
        self.assertNotIn("reliance", page("molybdenum")["us"])  # the file has no net import reliance line for molybdenum
        self.assertTrue(page("graphite")["us"]["reliance"])
        # gold's line is "Consumption, reported", a different statistic: it is not in its block
        self.assertFalse([c for c in page("gold").get("us", {}).get("consumption", []) if "reported" in c["label"].lower()])

    def test_the_countries_marked_NA_are_named_in_the_notes_with_their_code(self):
        for cid, com in NA_PAGES.items():
            t = page(cid)["reserves"]
            _, _, nonnum = self.lines(com, "Reserves", t["y"])
            na = [n for n, v in nonnum.items() if v == "NA"]
            self.assertTrue(na, cid)
            self.assertIn("NA = not available", t["n"], cid)
            for name in na:
                self.assertIn(f"{name} (NA)", t["n"], cid)
            self.assertNotIn("\x92", t["n"])  # the file's apostrophe is a cp1252 byte: it is written as an apostrophe

    def test_a_page_with_only_withheld_countries_keeps_its_words(self):
        n = page("graphite")["reserves"]["n"]
        self.assertIn("(W = withheld)", n)
        self.assertNotIn("NA = not available", n)

    def test_mutation_the_default_reading_of_NA_drops_the_countries_from_the_note(self):
        real = pd.read_csv

        def default_na(*a, **k):
            k.pop("keep_default_na", None)  # the reading before the change: "NA" is a missing cell
            return real(*a, **k)
        with mock.patch.object(B.pd, "read_csv", default_na):
            us = B.Usgs()
        r, _ = us.ranked("Zinc", "Reserves", "kt Zn", 1.0, "zinc reserves")
        self.assertNotIn("NA = not available", r["n"])
        self.assertNotIn("Bolivia", r["n"])
        r2, _ = B.Usgs().ranked("Zinc", "Reserves", "kt Zn", 1.0, "zinc reserves")
        self.assertIn("Bolivia (NA)", r2["n"])


@unittest.skipUnless(HAS_USGS, "raw/usgs is not on disk")
class TheClauseNamesWhatEachCodeIs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.us = B.Usgs()

    def clause(self, missing):
        t = {"rows": [("USA", 5.0)], "world": 10.0, "wnote": None, "missing": missing, "other": 0.0, "estimated": False, "est_isos": set(), "other_est": False}
        with mock.patch.object(self.us, "table", return_value=t):
            r, _ = self.us.ranked("X", "Y", "kt", 1.0, "x")
        return r["n"]

    def test_withheld_only_keeps_the_words_of_before(self):
        self.assertIn("not given as a number by USGS (W = withheld): Austria (W), Germany (W)", self.clause(["Germany (W)", "Austria (W)"]))

    def test_not_available_only(self):
        self.assertIn("not given as a number by USGS (NA = not available): Burma (NA)", self.clause(["Burma (NA)"]))

    def test_both_codes(self):
        self.assertIn("(W = withheld, NA = not available): Burma (NA), United States (W)", self.clause(["United States (W)", "Burma (NA)"]))

    def test_another_text_keeps_its_own_words_in_the_brackets(self):
        n = self.clause(["Chad (>5)", "Burma (NA)"])
        self.assertIn("Chad (>5)", n)
        self.assertIn("NA = not available", n)

    def test_the_names_are_in_the_order_of_before_and_cut_after_eight(self):
        n = self.clause([f"Country{i} (NA)" for i in range(10)])
        self.assertTrue(n.endswith("Country7 (NA)..."))


@unittest.skipUnless(HAS_USGS, "raw/usgs is not on disk")
class TablesFollowTheYearOfTheEdition(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.us = B.Usgs()
        cls.f = usgs_frame()

    def test_the_helper_reads_the_year_when_it_runs(self):
        previous = str(int(B.USGS_YEAR) - 1)  # the file holds both columns: the helper follows the patched year
        for year in (previous, B.USGS_YEAR):
            docs = {"aluminium": {"extra": []}, "ferro-alloys": {"extra": []}}
            with mock.patch.object(B, "USGS_YEAR", year):
                M.usgs_extra_tables(B, docs, self.us)
            t = extra(docs["aluminium"], "capacity")
            self.assertEqual(t["y"], int(year))
            vals, other, _ = usgs_lines(self.f, "Aluminum", "Yearend capacity", year)
            self.assertEqual(compare(t, vals, other), {})
            self.assertEqual(extra(docs["ferro-alloys"], "ferro-silicon-production")["y"], int(year))


def platinum_group_sum(pt, pd_):
    """{iso: [value per year]} of two series by year added country by country: the production series that platinum plus palladium must give."""
    out = {}
    for c in set(pt["c"]) | set(pd_["c"]):
        out[c] = [(a or 0) + (b or 0) for a, b in zip(pt["c"].get(c, [None] * len(pt["years"])), pd_["c"].get(c, [None] * len(pd_["years"])))]
    return out


def sum_differences(series, want, delta=0.01):
    """The countries and years at which the series is not the wanted sum, within the rounding of the table (a figure above 1 keeps three decimals)."""
    return {(c, i): (series["c"].get(c, [None] * len(series["years"]))[i], v) for c, vs in want.items() for i, v in enumerate(vs)
            if abs((series["c"].get(c, [None] * len(series["years"]))[i] or 0) - v) > delta}


@unittest.skipUnless(HAS_PAGES and os.path.exists(os.path.join(COMMOD, "history", "pgm.json")), "data/commodities/history/pgm.json is absent")
class PlatinumGroupProduction(unittest.TestCase):
    """The platinum-group page: its production table is platinum plus palladium, shown with the two tables it adds up and with two years."""

    @classmethod
    def setUpClass(cls):
        cls.pgm = page("pgm")
        cls.pt, cls.pd = extra(cls.pgm, "platinum-production"), extra(cls.pgm, "palladium-production")
        cls.prod = cls.pgm["production"]
        cls.h = history("pgm")

    def test_the_two_tables_have_the_keys_titles_and_words_that_other_blocks_read(self):
        keys = [x["key"] for x in self.pgm["extra"]]
        self.assertEqual(keys, ["platinum-production", "palladium-production"])
        self.assertEqual([x["title"] for x in self.pgm["extra"]],
                         ["Platinum mine production — t of platinum, as published by USGS", "Palladium mine production — t of palladium, as published by USGS"])
        for t, what in ((self.pt, "platinum"), (self.pd, "palladium")):
            self.assertEqual((t["s"], t["u"], t["y"]), ("usgs-mcs", "t", self.prod["y"]))
            self.assertIn("kg converted to t", t["n"])
            self.assertEqual(t["basis"], f"{what} content")
            self.assertIsNotNone(t.get("other"))
        entries = {e["key"]: e for e in M.USGS_EXTRA if e["page"] == "pgm"}
        self.assertEqual(set(entries), set(keys))
        for key, com in (("platinum-production", "Platinum"), ("palladium-production", "Palladium")):
            e = entries[key]
            self.assertEqual((e["commodity"], e["detail"], e["u"], e["factor"], e["rkind"]), (com, f"Mine production: {com}", "t", 1e-3, "production"))

    def test_the_production_table_has_the_other_line_the_hidden_rule_and_the_flags_of_every_usgs_table(self):
        p = self.prod
        self.assertAlmostEqual(p["other"], self.pt["other"] + self.pd["other"], places=6)  # the two lines of that name, added
        self.assertAlmostEqual(p["world"], sum(r["v"] for r in p["rows"]) + p["other"], delta=0.0005 * p["world"] + 0.05)
        self.assertTrue(p["n"].startswith("USGS MCS"))
        self.assertIn("world = sum of the USGS rounded world totals for platinum and palladium", p["n"])
        self.assertIn("excludes rhodium, ruthenium, iridium and osmium", p["n"])
        # the published total is the sum of the two published totals, and it is kept apart from the sum that the shares rest on
        published = sum(t.get("worldPublished", t["world"]) for t in (self.pt, self.pd))
        self.assertAlmostEqual(p.get("worldPublished", p["world"]), published, places=6)
        if "hidden" in p:
            self.assertEqual(p["hidden"]["k"], len(p["rows"]) - p["hidden"]["from"])

    def test_every_country_row_is_the_sum_of_the_two_tables(self):
        a, b = {r["c"]: r["v"] for r in self.pt["rows"]}, {r["c"]: r["v"] for r in self.pd["rows"]}
        got = {r["c"]: r["v"] for r in self.prod["rows"]}
        self.assertEqual(set(got), set(a) | set(b))
        for c, v in got.items():
            self.assertAlmostEqual(v, a.get(c, 0) + b.get(c, 0), delta=0.01, msg=c)

    def test_the_series_has_two_years_and_ends_on_the_table_of_the_page(self):
        for key, t in (("production", self.prod), ("platinum-production", self.pt), ("palladium-production", self.pd)):
            h = self.h[key]
            self.assertEqual(len(h["years"]), 2, key)
            self.assertEqual(h["years"][-1], t["y"], key)  # the validator's rule: the series ends on the table of the page
            self.assertEqual(h["years"][0], t["y"] - 1, key)
            self.assertEqual(H.check(t, h), [], key)

    def test_mutation_a_series_that_ends_on_the_other_year_is_caught(self):
        h = copy.deepcopy(self.h["production"])
        h["years"].reverse()  # the builder returning the other year for the latest one
        h["c"] = {c: list(reversed(v)) for c, v in h["c"].items()}
        h["world"].reverse()
        self.assertNotEqual(h["years"][-1], self.prod["y"])
        self.assertTrue(H.check(self.prod, h))

    def test_the_production_series_is_platinum_plus_palladium_year_by_year(self):
        want = platinum_group_sum(self.h["platinum-production"], self.h["palladium-production"])
        self.assertTrue(want)
        self.assertEqual(sum_differences(self.h["production"], want), {})
        # the line "Other countries" of each year is the sum of the two lines of each year
        for i in range(2):
            self.assertAlmostEqual(self.h["production"]["other"][i], self.h["platinum-production"]["other"][i] + self.h["palladium-production"]["other"][i], places=6)

    def test_mutation_the_series_without_palladium_is_caught(self):
        want = platinum_group_sum(self.h["platinum-production"], {"years": self.h["palladium-production"]["years"], "c": {}})  # palladium dropped from the sum
        self.assertTrue(sum_differences(self.h["production"], want))

    def test_mutation_without_its_other_line_the_production_table_is_far_from_its_world_total(self):
        p = copy.deepcopy(self.prod)
        del p["other"]
        self.assertGreater(abs(p["world"] - sum(r["v"] for r in p["rows"])), 0.0005 * p["world"] + 0.05)

    def test_the_index_says_the_page_has_a_history(self):
        with open(os.path.join(COMMOD, "index.json"), encoding="utf-8") as f:
            e = next(x for x in json.load(f) if x["id"] == "pgm")
        self.assertIn("history", e["has"])
        self.assertIn("production", e["has"])


@unittest.skipUnless(HAS_USGS and HAS_PAGES and os.path.exists(os.path.join(COMMOD, "history", "pgm.json")), "raw/usgs is not on disk")
class PlatinumGroupTablesAreTheFilesLines(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.f = usgs_frame()
        cls.pgm, cls.h = page("pgm"), history("pgm")
        cls.entries = {e["key"]: e for e in M.USGS_EXTRA if e["page"] == "pgm"}

    def lines(self, key, year):
        """{iso: value in the table's unit}, other of one of the two statistics for one year, read from the file as the entry converts it."""
        e = self.entries[key]
        vals, other, _ = usgs_lines(self.f, e["commodity"], e["detail"], year)
        return {c: B.rnd(v * e["factor"]) for c, v in vals.items()}, (B.rnd(other * e["factor"]) if other is not None else None)

    def test_the_two_tables_equal_the_lines_of_the_file_for_their_year(self):
        for key in self.entries:
            t = extra(self.pgm, key)
            vals, other = self.lines(key, t["y"])
            self.assertTrue(vals, key)
            self.assertEqual(compare(t, vals, other), {}, key)

    def test_mutation_two_swapped_countries_are_caught(self):
        t = copy.deepcopy(extra(self.pgm, "platinum-production"))
        vals, other = self.lines("platinum-production", t["y"])
        a, b = next((x, y) for x in t["rows"] for y in t["rows"] if x["v"] != y["v"])
        a["v"], b["v"] = b["v"], a["v"]
        self.assertEqual(set(compare(t, vals, other)), {a["c"], b["c"]})

    def test_the_column_of_each_year_is_platinum_plus_palladium_of_the_file_country_by_country(self):
        y = self.pgm["production"]["y"]
        for i, year in enumerate((y - 1, y)):
            pv, po = self.lines("platinum-production", year)
            dv, do = self.lines("palladium-production", year)
            want = {c: pv.get(c, 0) + dv.get(c, 0) for c in set(pv) | set(dv)}
            got = {c: v[i] for c, v in self.h["production"]["c"].items() if v[i] is not None}
            self.assertEqual(set(got), set(want), year)
            for c, v in want.items():
                self.assertAlmostEqual(got[c], v, delta=0.01, msg=f"{c} {year}")
            self.assertAlmostEqual(self.h["production"]["other"][i], po + do, places=6, msg=year)

    def test_mutation_the_latest_column_used_for_the_earlier_year_is_caught(self):
        y = self.pgm["production"]["y"]
        pv, _ = self.lines("platinum-production", y)  # the table's own year
        dv, _ = self.lines("palladium-production", y)
        want = {c: pv.get(c, 0) + dv.get(c, 0) for c in set(pv) | set(dv)}
        earlier = {c: v[0] for c, v in self.h["production"]["c"].items() if v[0] is not None}
        self.assertTrue([c for c in want if abs(earlier.get(c, 0) - want[c]) > 0.01])


class FakeUsgs:
    """What `Usgs.table` gives for the two platinum-group statistics: no file is read, so the proofs of the builder run without `raw/`."""

    PT = {"rows": [("ZAF", 100.0), ("RUS", 20.0)], "world": 125.0, "other": 3.0, "est": {"RUS"}}
    PD = {"rows": [("RUS", 80.0), ("ZAF", 50.0)], "world": 140.0, "other": 2.0, "est": {"ZAF"}}

    def __init__(self, failing=()):
        self.asked, self.failing = [], set(failing)

    def table(self, commodity, detail, year=None, factor=1.0):
        self.asked.append((detail, None if year is None else str(year)))
        if year is not None and str(year) in self.failing:
            raise SystemExit(f"USGS: no rows for {commodity} / {detail} / {year}")
        if detail == "PGM reserves":
            return {"rows": [("ZAF", 90.0)], "world": 100.0, "wnote": None, "missing": [], "other": 5.0, "estimated": False, "est_isos": set(), "other_est": False}
        s = self.PT if detail.endswith("Platinum") else self.PD
        return {"rows": list(s["rows"]), "world": s["world"], "wnote": None, "missing": [], "other": s["other"], "estimated": True,
                "est_isos": set(s["est"]), "other_est": detail.endswith("Platinum")}


def build_pgm_page(us):
    """The page document as `_pgm` leaves it for a given `us`; the trade and fine-metal parts are replaced by stubs (they read `raw/`)."""
    d, notes, disc = {}, [], []

    def add_baci_trade(doc, cid, nn, dd):
        doc["exports"] = {"rows": []}
        return "group"
    with mock.patch.object(B, "_fine_metal", return_value=False), mock.patch.object(B, "_prec_disc", return_value={}):
        B._pgm(d, us, None, notes, lambda *a, **k: None, lambda *a, **k: None, add_baci_trade, disc, "pgm")
    return d


class PlatinumGroupBuilder(unittest.TestCase):
    """`_pgm` on a stand-in for the file: the fields, the two years, the year that is skipped, and the year that moves."""

    def test_the_production_table_has_the_fields_of_a_usgs_table_with_other_and_the_two_estimate_marks(self):
        t = build_pgm_page(FakeUsgs())["production"]
        self.assertEqual(t["other"], 5.0)  # 3 + 2
        self.assertEqual(t["rows"][0]["c"], "ZAF")
        self.assertEqual([r["v"] for r in t["rows"]], [150.0, 100.0])
        self.assertEqual(t["world"], 255.0)  # the countries and the two lines: the lines are the whole
        self.assertEqual(t["worldPublished"], 265.0)  # 125 + 140, the two published totals
        self.assertIn("shares are computed on the sum", t["n"])
        self.assertEqual(t["_srcest"], {"RUS", "ZAF"})  # the union of the two tables'
        self.assertTrue(t["_otherest"])
        self.assertEqual(sorted(t["_hist"][0]), [int(B.USGS_YEAR) - 1, int(B.USGS_YEAR)])
        self.assertEqual(sorted(t["_yl"]), [int(B.USGS_YEAR) - 1, int(B.USGS_YEAR)])
        self.assertEqual(t["y"], int(B.USGS_YEAR))
        self.assertEqual(H.check(t, H.series(t)), [])  # the series ends on the table

    def test_the_reserves_table_and_the_rest_of_the_page_are_as_before(self):
        d = build_pgm_page(FakeUsgs())
        self.assertEqual(d["reserves"]["rows"][0]["c"], "ZAF")
        self.assertNotIn("_hist", d["reserves"])  # the reserves table is built as it was: no series by year

    def test_a_year_whose_rows_are_absent_leaves_one_year_a_warning_and_no_history_file(self):
        earlier = str(int(B.USGS_YEAR) - 1)
        us = FakeUsgs(failing={earlier})  # mutation: without the `warn` and the skip, the SystemExit stops the build or the series
        warned = []
        with mock.patch.object(B, "warn", side_effect=warned.append):
            d = build_pgm_page(us)
            self.assertEqual(d["production"]["y"], int(B.USGS_YEAR))  # the page still has its one-year table
            self.assertIsNone(H.series(d["production"]))  # a series below two years is None
            with tempfile.TemporaryDirectory() as tmp:
                lines, mism = H.write_all({"pgm": {"production": d["production"]}}, tmp)
                self.assertEqual(os.listdir(tmp), [])  # and no file of history
                self.assertEqual(mism, [])
        self.assertTrue([w for w in warned if "pgm" in w and earlier in w], warned)

    def test_a_missing_year_of_the_page_itself_still_stops_the_build(self):
        # the page's own year is not optional: as before, a file without it is not built
        with self.assertRaises(SystemExit):
            build_pgm_page(FakeUsgs(failing={B.USGS_YEAR}))

    def test_a_moved_usgs_year_moves_both_years(self):
        moved = str(int(B.USGS_YEAR) + 3)
        us = FakeUsgs()
        with mock.patch.object(B, "USGS_YEAR", moved):
            d = build_pgm_page(us)
            h = H.series(d["production"])
        self.assertEqual(d["production"]["y"], int(moved))
        self.assertEqual(h["years"], [int(moved) - 1, int(moved)])
        asked = {y for det, y in us.asked if det.startswith("Mine production") and y}
        self.assertEqual(asked, {moved, str(int(moved) - 1)})

    def test_no_year_is_typed_in_the_page_builder(self):
        with open(os.path.join(ROOT, "pipeline", "commodities", "build_commodities.py"), encoding="utf-8") as f:
            src = f.read()
        body =src[src.index("def _pgm("):src.index("# ====================================================================== sources, QA")]
        self.assertFalse(re.search(r"\b(19|20)\d\d\b", body))


if __name__ == "__main__":
    unittest.main()
