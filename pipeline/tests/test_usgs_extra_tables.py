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
import unittest
from unittest import mock

import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
for sub in ("freight", "trade", "geo", "commodities"):
    p = os.path.join(ROOT, "pipeline", sub)
    if p not in sys.path:
        sys.path.insert(0, p)

import build_commodities as B  # noqa: E402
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
        docs = {"aluminium": {"extra": []}, "ferro-alloys": {"extra": []}}
        warned = []
        with mock.patch.object(B, "warn", side_effect=warned.append):
            M.usgs_extra_tables(B, docs, self.raising_us())  # mutation: without the `try`, the SystemExit leaves here
        self.assertEqual(docs, {"aluminium": {"extra": []}, "ferro-alloys": {"extra": []}})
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


if __name__ == "__main__":
    unittest.main()
