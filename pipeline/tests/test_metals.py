"""Tests of the metals pages (audit M-017, M-018, A-013, A-014, C-043): apparent consumption, concentration, unit value, the
six-digit split, the unit-value check K13 and the files that were built.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_metals.py"
The classes that read the data files are skipped when they are absent.
"""
import json
import os
import re
import sys
import unittest
from unittest import mock

import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
for sub in ("commodities", "trade"):
    p = os.path.join(ROOT, "pipeline", sub)
    if p not in sys.path:
        sys.path.insert(0, p)

import metals as M  # noqa: E402
import checks as K  # noqa: E402
import build_commodities as B  # noqa: E402

COMMOD = os.path.join(ROOT, "data", "commodities")


class ApparentConsumption(unittest.TestCase):
    """production + imports - exports, worked by hand; a country with a missing term or a negative result is dropped and counted."""

    def test_refined_copper(self):
        # kt of refined copper: Japan 1,570 + 8 - 607 = 971; Germany 597 + 441 - 123 = 915
        rows, missing, negative = M.apparent_consumption({"JPN": 1570.0, "DEU": 597.0}, {"JPN": 8.0, "DEU": 441.0}, {"JPN": 607.0, "DEU": 123.0})
        self.assertEqual([(c, v) for c, v, _ in rows], [("JPN", 971.0), ("DEU", 915.0)])
        self.assertEqual((missing, negative), ([], []))

    def test_primary_aluminium(self):
        # kt: India 4,200 + 394 - 1,950 = 2,644
        rows, _, _ = M.apparent_consumption({"IND": 4200.0}, {"IND": 394.0}, {"IND": 1950.0})
        self.assertEqual(rows[0][0], "IND")
        self.assertAlmostEqual(rows[0][1], 2644.0)
        self.assertEqual(rows[0][2], (4200.0, 394.0, 1950.0))  # the three inputs travel with the row, for its note

    def test_crude_steel(self):
        # Mt: United States 79.5 + 23.9 - 7.2 = 96.2
        rows, _, _ = M.apparent_consumption({"USA": 79.5}, {"USA": 23.9}, {"USA": 7.2})
        self.assertAlmostEqual(rows[0][1], 96.2)

    def test_a_country_with_a_missing_term_or_a_negative_result_is_dropped(self):
        prod = {"AAA": 10.0, "BBB": 10.0, "CCC": 10.0, "DDD": 10.0}
        imp = {"AAA": 1.0, "BBB": 1.0, "DDD": 0.0}  # CCC has no import row
        exp = {"AAA": 2.0, "BBB": 30.0, "CCC": 1.0, "DDD": 0.0}
        rows, missing, negative = M.apparent_consumption(prod, imp, exp)
        self.assertEqual([c for c, _, _ in rows], ["DDD", "AAA"])  # 10 + 0 - 0 = 10; 10 + 1 - 2 = 9
        self.assertEqual(missing, ["CCC"])
        self.assertEqual(negative, ["BBB"])

    def test_a_trading_country_without_production_is_not_listed(self):
        rows, missing, negative = M.apparent_consumption({"AAA": 5.0}, {"AAA": 1.0, "ZZZ": 4.0}, {"AAA": 0.5, "ZZZ": 0.0})
        self.assertEqual([c for c, _, _ in rows], ["AAA"])
        self.assertEqual(missing + negative, [])


class CustomsTerms(unittest.TestCase):
    """The imports and exports of the consumption tables are summed unrounded, and what is missing is said as it is (GM1.1, GM1.2)."""

    class B:
        EXTRA_CODES = {"XAS"}
        cname = staticmethod(lambda c: {"KAZ": "Kazakhstan", "CHL": "Chile", "JPN": "Japan", "ZMB": "Zambia"}.get(c, c))

    class Baci:
        def __init__(self, rows):
            self.df = pd.DataFrame(rows, columns=["group", "year", "o", "d", "t", "t_est"])

        def group(self, g, year=2024):
            return self.df[(self.df["group"] == g) & (self.df["year"] == year)]

        iso = staticmethod(lambda c: c)

    def test_a_flow_of_22_tonnes_is_not_lost_to_a_rounding(self):
        # Kazakhstan imports 22 t of refined copper: 0.000022 Mt rounds to 0.0 in a table of Mt, so it was lost; summed in tonnes it stays
        b = self.Baci([("g", 2024, "CHN", "KAZ", 22.0, 0.0), ("g", 2024, "KAZ", "CHN", 10222.0, 0.0), ("g", 2024, "XAS", "CHN", 5.0, 0.0)])
        im = M.customs_by_country(self.B, b, "g", "imports")
        self.assertEqual(im["KAZ"][0], 22.0)
        self.assertNotIn("XAS", M.customs_by_country(self.B, b, "g", "exports"))
        ex = {c: v[0] / 1e3 for c, v in M.customs_by_country(self.B, b, "g", "exports").items()}  # kt
        rows, missing, _ = M.apparent_consumption({"KAZ": 10.3}, {c: v[0] / 1e3 for c, v in im.items()}, ex)
        self.assertEqual(missing, [])
        self.assertAlmostEqual(rows[0][1], 10.3 + 0.022 - 10.222)  # listed, with its 22 t of imports

    def test_what_is_missing_is_named_by_side(self):
        txt = M.no_row_words(["CHL", "ZMB", "KAZ"], {"KAZ": 1.0}, {"JPN": 1.0, "CHL": 1.0}, self.B.cname)
        self.assertEqual(txt, "no import row: Chile; no export row: Kazakhstan; no import and no export row: Zambia")
        self.assertEqual(M.no_row_words([], {}, {}, str), "")

    def test_the_largest_countries_without_a_production_line_are_named_by_net_imports(self):
        out = M.not_listed({"CHN": 1.0}, {"JPN": 9.0, "DEU": 7.0, "CHN": 50.0, "TUR": 1.0, "ITA": 3.0}, {"DEU": 1.0, "TUR": 4.0, "ITA": 0.0}, k=2)
        self.assertEqual(out, [("JPN", 9.0), ("DEU", 6.0)])  # China has a production line; Turkey is a net exporter here: neither is named

    def test_an_unknown_production_is_not_counted_as_zero(self):
        rows, missing, negative = M.apparent_consumption({"AAA": 5.0}, {"AAA": 1.0, "JPN": 90.0}, {"AAA": 0.5, "JPN": 0.0})
        self.assertEqual([c for c, _, _ in rows], ["AAA"])


class Concentration(unittest.TestCase):
    def test_herfindahl_on_a_fixed_sample(self):
        # shares 50%, 30%, 20%: 2,500 + 900 + 400 = 3,800; one country: 10,000; four equal countries: 2,500
        self.assertAlmostEqual(M.herfindahl([0.5, 0.3, 0.2]), 3800.0)
        self.assertAlmostEqual(M.herfindahl([1.0]), 10000.0)
        self.assertAlmostEqual(M.herfindahl([0.25] * 4), 2500.0)

    def test_concentration_of_a_table(self):
        t = {"rows": [{"c": "AAA", "v": 50.0}, {"c": "BBB", "v": 30.0}, {"c": "CCC", "v": 10.0}, {"c": "DDD", "v": 5.0}], "world": 100.0, "s": "baci"}
        c = M.concentration(t)
        self.assertEqual(c["top1"], {"c": "AAA", "p": 0.5})
        self.assertAlmostEqual(c["top3"], 0.9)
        self.assertEqual(c["hhi"], round(2500 + 900 + 100 + 25))
        self.assertAlmostEqual(c["cov"], 0.95)  # 5% of the world is not in a listed country (the index is a lower bound)
        self.assertNotIn("est", c)

    def test_an_estimate_in_a_table_marks_its_concentration(self):
        t = {"rows": [{"c": "AAA", "v": 60.0, "est": True}, {"c": "BBB", "v": 40.0}], "world": 100.0, "s": "baci"}
        self.assertTrue(M.concentration(t)["est"])

    def test_no_world_total_no_concentration(self):
        self.assertIsNone(M.concentration({"rows": [{"c": "AAA", "v": 1.0}]}))


class UnitValue(unittest.TestCase):
    def test_usd_per_tonne(self):
        # 553,676 thousand USD for 535,511 t: 1,034 USD per tonne (USA to Malaysia, aluminium, 2024)
        self.assertEqual(M.unit_value(553676, 535511), 1030)

    def test_unit_value_is_hidden_on_an_estimated_row(self):
        self.assertIsNone(M.unit_value(553676, 535511, est_share=0.5))
        self.assertIsNone(M.unit_value(553676, 535511, est_share=0.10))
        self.assertIsNotNone(M.unit_value(553676, 535511, est_share=0.09))

    def test_a_small_row_shows_fewer_digits(self):
        # customs give whole tonnes and whole thousands of USD: 146 t and 1,269 thousand USD carry three digits (8,692 -> 8,690),
        # 22 t and 189 thousand USD carry two (8,591 -> 8,600), 5 thousand USD for 100 t one digit (50)
        self.assertEqual(M.unit_value(1269, 146), 8690)
        self.assertEqual(M.unit_value(189, 22), 8600)
        self.assertEqual(M.unit_value(5, 100), 50)

    def test_the_table_unit_value_is_computed_from_the_unrounded_tonnage(self):
        # the table row says 0.0001 Mt (100 t); the customs frame says 146 t: the unit value is the one of 146 t, as the flows compute it
        t = {"u": "Mt", "s": "baci", "world": 1.0, "rows": [{"c": "IRQ", "v": 0.0001}], "_usd": {"IRQ": 1269.0}, "_t": {"IRQ": 146.0}, "_es": {}}
        M.add_values(None, {"copper": {"exports": t}}, [{"id": "copper", "family": "metals"}])
        self.assertEqual(t["rows"][0]["uv"], 8690)
        self.assertEqual(t["rows"][0]["usd"], 1269000)

    def test_no_value_or_no_tonnage_no_unit_value(self):
        self.assertIsNone(M.unit_value(0, 100))
        self.assertIsNone(M.unit_value(100, 0))


class HubNotes(unittest.TestCase):
    class B:
        cname = staticmethod(lambda c: {"BEL": "Belgium", "CHN": "China"}.get(c, c))
        joinn = staticmethod(lambda a, b: b if not a else f"{a}; {b}")

    def docs(self):
        t = lambda rows: {"u": "Mt", "world": 10.0, "rows": [{"c": c, "v": v} for c, v in rows]}
        return {"tin": {"production": t([("CHN", 1.0)]), "exports": t([("CHN", 0.9), ("BEL", 0.5)]), "imports": t([("CHN", 0.9), ("BEL", 0.6)])}}

    def test_a_country_that_imports_and_exports_alike_and_is_no_listed_producer_gets_a_note(self):
        d = self.docs()
        done = M.hub_notes(self.B, d)
        self.assertEqual(done, ["tin/exports/BEL"])
        note = d["tin"]["exports"]["rows"][1]["n"]
        self.assertIn("exporter (rank 2", note)
        self.assertIn("not established here", note)
        self.assertEqual(d["tin"]["imports"]["rows"][1]["n"], note)  # both rows carry it
        self.assertNotIn("n", d["tin"]["exports"]["rows"][0])  # China is a listed producer: no note

    def test_the_wording_fits_what_the_table_counts(self):
        self.assertIn("ore or concentrate bought, blended or shipped on", M.hub_reading("copper", "ores and concentrates, gross weight"))
        self.assertIn("ore or concentrate", M.hub_reading("iron-ore", None))
        self.assertIn("ore or concentrate", M.hub_reading("bauxite", "bauxite, gross weight"))
        self.assertIn("metal bought, stored or shipped on", M.hub_reading("tin", "unwrought metal, gross weight"))
        self.assertIn("metal bought, stored or shipped on", M.hub_reading("aluminium", None))

    def test_no_note_when_the_tonnages_differ(self):
        d = self.docs()
        d["tin"]["imports"]["rows"][1]["v"] = 0.1
        self.assertEqual(M.hub_notes(self.B, d), [])


class UsReliance(unittest.TestCase):
    def test_the_year_and_the_period_come_from_the_columns_of_the_file(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            for pct, src, (y, period) in (("Net_Import_Reliance_pct_2025", "Major_Import_Sources_2021_24", (2025, "2021 to 2024")),
                                          ("Net_Import_Reliance_pct_2026", "Major_Import_Sources_2022_25", (2026, "2022 to 2025"))):
                p = os.path.join(tmp, "fig2.csv")
                with open(p, "w", encoding="utf-8") as f:
                    f.write(f"Source,Import_Share_Order,Commodity,{pct},{src},Notes\nMCS,1,\"COPPER, refined\",57,\"Chile, Canada\",Note.\n")
                r = M.us_reliance(p, ["COPPER, refined"])[0]
                self.assertEqual((r["y"], r["srcYears"], r["pct"]), (y, period, "57"))

    def test_a_file_without_the_year_column_stops_the_build(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "fig2.csv")
            with open(p, "w", encoding="utf-8") as f:
                f.write("Source,Commodity,Reliance\nMCS,COPPER,57\n")
            with self.assertRaises(SystemExit):
                M.us_reliance(p, ["COPPER"])


class ConcentrationScope(unittest.TestCase):
    def test_a_table_of_the_eu_member_states_has_no_concentration_of_the_world(self):
        t = lambda **k: {"u": "Mt", "world": 10.0, "rows": [{"c": "FRA", "v": 4.0}, {"c": "DEU", "v": 3.0}], **k}
        docs = {"wheat": {"production": t(), "extra": [{"key": "eu-production", "table": t(scope="EU")}, {"key": "x", "table": t()}]}}
        M.add_concentration(docs)
        self.assertEqual(set(docs["wheat"]["concentration"]), {"production", "x"})


class K13(unittest.TestCase):
    def frame(self):
        rows = [("aluminium", 2024, "AAA", "BBB", 1e6, 2.6e6), ("aluminium", 2024, "CCC", "DDD", 1e6, 2.4e6), ("aluminium", 2024, "EEE", "FFF", 0.5e6, 0.5e6),
                ("aluminium", 2024, "GGG", "HHH", 1e3, 1.0)]
        df = pd.DataFrame(rows, columns=["group", "year", "o", "d", "t", "usd"])
        df["imputed"] = False
        return df

    def test_a_pair_far_below_the_others_is_flagged(self):
        f = K.k13(self.frame(), 2024)
        self.assertEqual([(r["o"], r["d"]) for r in f], [("EEE", "FFF")])  # 1,000 USD/t against a median of about 2,500
        self.assertEqual(f[0]["unitValue"], 1000)

    def test_an_estimated_pair_is_not_a_reference_and_is_not_flagged(self):
        df = self.frame()
        df.loc[df["o"] == "EEE", "imputed"] = True
        self.assertEqual(K.k13(df, 2024), [])


class SixDigitSplit(unittest.TestCase):
    @unittest.skipUnless(os.path.exists(M.HS6_DETAIL), "the six-digit extract is absent")
    def test_the_detail_adds_up_to_the_main_extract(self):
        c = pd.read_csv(os.path.join(ROOT, "pipeline", "cache", "baci_flows.csv.gz"))
        h = pd.read_csv(M.HS6_DETAIL, dtype={"hs6": str})
        for g in M.SPLITS:
            a = c[(c["group"] == g) & (c["year"] == 2024)]["t"].sum()
            b = h[(h["group"] == g) & (h["year"] == 2024)]["t"].sum()
            self.assertAlmostEqual(a / b, 1.0, places=3)


@unittest.skipUnless(os.path.exists(os.path.join(COMMOD, "copper.json")), "data/commodities is absent")
class LeftOutWords(unittest.TestCase):
    """The sentence of the note of a consumption table that counts the countries left out: its verb agrees with its count."""

    def words(self, missing, negative, gap="no import row: Greece"):
        return M.left_out_words(19, missing, gap if missing else "", negative)

    def test_none_one_and_two_negative_results(self):
        self.assertTrue(self.words(6, []).endswith("; 0 are left out because the result is negative."))
        self.assertTrue(self.words(6, ["Indonesia"]).endswith("; 1 is left out because the result is negative (Indonesia)."))
        self.assertTrue(self.words(6, ["Indonesia", "Peru"]).endswith("; 2 are left out because the result is negative (Indonesia, Peru)."))

    def test_the_clause_on_the_missing_customs_rows_agrees_too(self):
        self.assertIn("0 of them are left out for want of a customs row; ", self.words(0, []))
        self.assertIn("1 of them is left out for want of a customs row (no import row: Greece): the extract omits flows below 1,000 t", self.words(1, []))
        self.assertIn("6 of them are left out for want of a customs row (no import row: Greece): ", self.words(6, []))

    def test_the_rest_of_the_sentence_is_as_it_was(self):
        self.assertTrue(self.words(2, ["Indonesia"]).startswith("Only the countries for which USGS gives production are listed (19); this is not a ranking of the world's consumers. "))
        self.assertIn("so this is a small flow or none, not a gap in USGS production, and it is not counted as zero; 1 is left out", self.words(2, ["Indonesia"]))

    def test_every_served_consumption_note_has_a_verb_that_agrees_with_its_count(self):
        seen = 0
        for cid in ("copper", "aluminium", "steel", "bauxite"):
            with open(os.path.join(COMMOD, cid + ".json"), encoding="utf-8") as fh:
                note = json.load(fh)["consumption"]["n"]
            found = re.findall(r"(\d+)( of them)? (is|are) left out", note)
            self.assertEqual(len(found), 2, f"{cid}: the two clauses are in the note")
            for count, _, verb in found:
                self.assertEqual(verb, "is" if count == "1" else "are", f"{cid}: {count} {verb} left out")
            seen += len(found)
        self.assertEqual(seen, 8)
        bauxite = json.load(open(os.path.join(COMMOD, "bauxite.json"), encoding="utf-8"))["consumption"]["n"]
        self.assertIn("; 1 is left out because the result is negative (Indonesia).", bauxite)


class WorldOfConsumption(unittest.TestCase):
    """The world of an apparent-consumption table is USGS's published total where the shares rest on it, and the sum of USGS's lines where
    they do not: `consumption_tables` on made USGS lines, with a `ranked` of the real builder around them."""

    class Baci:
        df = pd.DataFrame([("copper-7403", 2024, "AAA", "BBB", 10_000.0, 0.0), ("copper-7403", 2024, "BBB", "AAA", 5_000.0, 0.0)],
                          columns=["group", "year", "o", "d", "t", "t_est"])

        def group(self, g, year=2024):
            return self.df[(self.df["group"] == g) & (self.df["year"] == year)]

        iso = staticmethod(lambda c: c)

    def table(self, published, lines, other, wnote=None):
        """The copper table built on a world line `published` (or None), countries AAA and BBB adding up to `lines` and an 'Other countries'
        line `other`, in kt; `wnote` is what the file notes on its world line."""
        us = B.Usgs.__new__(B.Usgs)  # no file: `table` gives the made lines, `ranked` is the builder's own
        us.table = lambda com, det, year=None, factor=1.0: {"rows": [("AAA", lines * 0.75), ("BBB", lines * 0.25)], "world": published, "wnote": wnote,
                                                             "missing": [], "other": other, "estimated": False, "est_isos": set(), "other_est": False}
        docs = {"copper": {"labels": {}}}
        with mock.patch.object(B, "cname", side_effect=lambda c: c), mock.patch.object(B, "warn"):
            M.consumption_tables(B, docs, us, self.Baci())
        return docs["copper"]["consumption"]

    def test_the_published_total_when_the_lines_agree_with_it(self):
        t = self.table(1000.0, 900.0, 100.2)  # the lines are above the total by 0.02%, within the 0.05% of a rounding
        self.assertEqual((t["world"], t["worldSrc"]), (1000, "usgs-mcs"))
        self.assertNotIn("worldSum", t)
        self.assertNotIn("worldPublished", t)
        self.assertIn("World: USGS's world total of the same product in 2024 (1,000 kt)", t["n"])
        self.assertNotIn("sum of USGS's", t["n"])

    def test_the_sum_of_the_lines_when_they_are_below_the_total_by_more(self):
        t = self.table(1100.0, 900.0, 100.0)
        self.assertEqual((t["world"], t["worldSum"], t["worldPublished"]), (1000, True, 1100))
        self.assertIn("World: the sum of USGS's country lines and its 'Other countries' line for the same product in 2024 "
                      "(1,000 kt; USGS prints a world total of 1,100 kt, which is 10.0% more than its lines add to, and its table gives no reason): ", t["n"])
        self.assertNotIn("rounded world total", t["n"])
        self.assertNotIn("as USGS gives it", t["n"])

    def test_a_sum_that_rounds_to_the_published_total_is_still_a_sum_and_stores_no_second_figure(self):
        t = self.table(1420.0, 1300.0, 118.5)  # 1,418.5 kt, 0.11% below the total; 1,420 to three digits
        self.assertEqual((t["world"], t["worldSum"]), (1420, True))
        self.assertNotIn("worldPublished", t)
        # the two figures print the same: the published total is not given as a second figure
        self.assertIn("the sum of USGS's country lines and its 'Other countries' line for the same product in 2024 (1,420 kt, which is also USGS's world total): ", t["n"])
        self.assertEqual(t["n"].count("1,420 kt"), 1)

    def test_the_sum_of_the_lines_when_they_are_above_the_total_by_more(self):
        t = self.table(1000.0, 900.0, 110.0)
        self.assertEqual((t["world"], t["worldSum"], t["worldPublished"]), (1010, True, 1000))
        self.assertIn("the sum of USGS's country lines", t["n"])
        self.assertIn("(1,010 kt; USGS prints a world total of 1,000 kt, which is 1.0% less than its lines add to, and its table gives no reason)", t["n"])

    def test_a_note_the_file_gives_on_its_world_line_is_said_and_the_table_is_not_said_to_give_no_reason(self):
        t = self.table(1100.0, 900.0, 100.0, wnote="Made note on the world line.")
        self.assertIn("(1,000 kt; USGS prints a world total of 1,100 kt, which is 10.0% more than its lines add to; "
                      "the note on that line: Made note on the world line): ", t["n"])
        self.assertNotIn("gives no reason", t["n"])

    def test_the_sum_of_the_lines_when_usgs_gives_no_total(self):
        t = self.table(None, 900.0, 0.0)
        self.assertEqual((t["world"], t["worldSum"]), (900, True))
        self.assertNotIn("worldPublished", t)
        self.assertIn("World: the sum of USGS's country lines for the same product in 2024 (900 kt)", t["n"])

    def test_the_served_steel_and_alumina_notes_give_two_figures_only_where_two_show(self):
        notes = {}
        for cid in ("steel", "bauxite"):
            with open(os.path.join(COMMOD, cid + ".json"), encoding="utf-8") as f:
                notes[cid] = json.load(f)["consumption"]
            self.assertTrue(notes[cid].get("worldSum"), cid)
            self.assertNotIn("USGS's rounded world total is", notes[cid]["n"], cid)
        steel, alumina = notes["steel"], notes["bauxite"]
        # the gap is that of USGS's lines, not of the table's three-digit world: the series by country keeps the sum of the lines and the published total
        with open(os.path.join(COMMOD, "history", "steel.json"), encoding="utf-8") as f:
            h = json.load(f)["t"]["production"]
        i = h["years"].index(int(B.BACI_YEAR))
        lines, published = h["world"][i], h["pub"][i]
        self.assertGreater(published, lines)
        self.assertIn(f"({M._n(steel['world'])} Mt; USGS prints a world total of {B._nf(published)} Mt, which is {published / lines - 1:.1%} more than its lines add to, "
                      "and its table gives no reason)", steel["n"])
        self.assertIn(f"({M._n(alumina['world'])} Mt, which is also USGS's world total)", alumina["n"])

    def test_every_served_table_says_whose_world_it_holds(self):
        """No table is named as a sum: a new USGS edition may change which one is."""
        for cid in M.CONSUMPTION:
            with open(os.path.join(COMMOD, cid + ".json"), encoding="utf-8") as f:
                t = json.load(f)["consumption"]
            self.assertEqual(t["worldSrc"], "usgs-mcs", cid)
            if "worldPublished" in t:
                self.assertNotEqual(t["worldPublished"], t["world"], cid)
            self.assertNotIn("as USGS gives it", t["n"], cid)
            if t.get("worldSum"):
                self.assertIn("sum of USGS's", t["n"], cid)
                self.assertNotIn("USGS's world total of the same product", t["n"], cid)
            else:
                self.assertIn("USGS's world total of the same product", t["n"], cid)
                self.assertNotIn("the sum of its countries", t["n"], cid)


class BuiltFiles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = {c: json.load(open(os.path.join(COMMOD, c + ".json"), encoding="utf-8")) for c in ("copper", "aluminium", "steel", "zinc", "gold", "iron-ore")}

    def test_consumption_tables_are_atlas_estimates_with_their_three_inputs(self):
        for cid in ("copper", "aluminium", "steel"):
            t = self.d[cid]["consumption"]
            self.assertEqual((t["s"], t["y"], t["est"]), ("atlas", 2024, True))
            self.assertTrue(t["n"].startswith("Atlas estimate"))
            for r in t["rows"]:
                self.assertTrue(r["est"] and r["s"] == "atlas")
                self.assertIn("production", r["n"])
                self.assertIn("imports", r["n"])
                self.assertIn("exports", r["n"])

    def test_one_row_reproduces_by_hand_from_the_tables_of_the_same_year(self):
        # steel, Japan: the USGS 2024 production + imports - exports of the page's own tables
        d = self.d["steel"]
        j = next(r for r in d["consumption"]["rows"] if r["c"] == "JPN")
        imp = next(r["v"] for r in d["imports"]["rows"] if r["c"] == "JPN")
        exp = next(r["v"] for r in d["exports"]["rows"] if r["c"] == "JPN")
        prod = float(j["n"].split("production ")[1].split(" Mt")[0].replace(",", ""))
        self.assertAlmostEqual(j["v"], prod + imp - exp, delta=0.02 * j["v"])

    def test_the_table_says_what_is_missing_for_each_dropped_country(self):
        n = self.d["copper"]["consumption"]["n"]
        self.assertIn("for want of a customs row (no import row: ", n)
        self.assertIn("not a gap in USGS production", n)
        self.assertIn("because the result is negative", n)
        self.assertIn("refined copper (HS 7403)", n)  # refined metal against refined metal, not HS 7402
        kaz = next(r for r in self.d["copper"]["consumption"]["rows"] if r["c"] == "KAZ")  # no longer lost to a rounding
        self.assertAlmostEqual(kaz["v"], 10.2, delta=0.05)
        self.assertNotIn("Kazakhstan", n.split("for want of a customs row")[1].split("; 0 are left out")[0])

    def test_the_consumption_tables_are_not_a_ranking_and_name_the_largest_countries_without_production(self):
        for cid, names in (("aluminium", ("Japan", "Germany", "Turkey")), ("copper", ("Italy", "Taiwan", "Turkey")), ("steel", ("Thailand", "Mexico", "Poland"))):
            t = self.d[cid]["consumption"]
            self.assertTrue(t["norank"])
            self.assertIn("this is not a ranking of the world's consumers", t["n"])
            self.assertIn("Not listed because USGS names no production for them", t["n"])
            for c in names:
                self.assertIn(c, t["n"])
            self.assertIn("'Countries not listed'", t["n"])
            self.assertNotIn("Rest of world", t["n"])

    def test_the_unit_value_of_a_small_row_is_the_one_of_its_unrounded_tonnage(self):
        t = next(x["table"] for x in self.d["copper"]["extra"] if x["key"] == "refined-imports")
        iraq = next(r for r in t["rows"] if r["c"] == "IRQ")
        self.assertEqual(iraq["uv"], 8690)  # 1,269 thousand USD for 146 t; computed from the rounded 0.0001 Mt it read 12,700

    def test_the_euro_member_tables_are_not_in_the_concentration_block(self):
        with open(os.path.join(COMMOD, "wheat.json"), encoding="utf-8") as f:
            w = json.load(f)
        self.assertFalse([k for k in w.get("concentration", {}) if k.startswith("eu-")])

    def test_the_hub_note_of_an_ore_table_speaks_of_ore(self):
        n = next(r["n"] for r in self.d["copper"]["exports"]["rows"] if r["c"] == "ESP")
        self.assertIn("ore or concentrate bought, blended or shipped on", n)
        self.assertNotIn("metal bought, stored", n)

    def test_every_usgs_table_with_an_other_line_has_shares_on_the_sum_of_its_lines(self):
        for cid in ("zinc", "gold", "steel"):
            t = self.d[cid]["production"]
            lines = sum(r["v"] for r in t["rows"]) + t["other"]
            self.assertAlmostEqual(lines, t["world"], delta=1e-9 * t["world"] + 0.05)

    def test_trade_rows_carry_value_and_unit_value_and_estimated_rows_no_unit_value(self):
        for cid in ("aluminium", "copper", "gold"):
            for sec in ("exports", "imports"):
                t = self.d[cid][sec]
                self.assertTrue(all("usd" in r for r in t["rows"]), (cid, sec))
                for r in t["rows"]:
                    if r.get("est"):
                        self.assertNotIn("uv", r, (cid, sec, r["c"]))
        al = self.d["aluminium"]["exports"]["rows"][0]
        self.assertAlmostEqual(al["uv"], al["usd"] / (al["v"] * 1e6), delta=0.01 * al["uv"])

    def test_flows_carry_value(self):
        f = next(f for f in self.d["aluminium"]["flows"] if f["o"] == "USA" and f["d"] == "MYS")
        self.assertEqual(f["uv"], 1030)
        # the K13 flag, worded as a hypothesis: its text is in the flow's note, or in data/freight/caveats.json once build_lanes.py has run
        text = f.get("n") or json.load(open(os.path.join(ROOT, "data", "freight", "caveats.json"), encoding="utf-8"))[f["caveat"]]["text"]
        self.assertIn("tonne-weighted median", text)
        self.assertIn("not established here", text)

    def test_aluminium_is_split_between_its_two_codes(self):
        keys = {x["key"] for x in self.d["aluminium"]["extra"]}
        self.assertTrue({"760110-exports", "760120-exports", "760110-imports", "760120-imports"} <= keys)
        tot = self.d["aluminium"]["exports"]["world"]
        parts = sum(x["table"]["world"] for x in self.d["aluminium"]["extra"] if x["key"].endswith("-exports"))
        self.assertAlmostEqual(parts, tot, delta=0.01 * tot)

    def test_concentration_is_computed_for_each_table_with_a_world_total(self):
        c = self.d["copper"]["concentration"]
        self.assertIn("production", c)
        self.assertIn("refinery", c)
        self.assertEqual(c["refinery"]["top1"]["c"], "CHN")

    def test_united_states_figures_carry_their_year_and_period(self):
        r = self.d["copper"]["us"]["reliance"][0]
        self.assertEqual((r["y"], r["srcYears"]), (2025, "2021 to 2024"))

    def test_united_states_figures_are_published_ones(self):
        u = self.d["copper"]["us"]
        self.assertEqual(u["s"], "usgs-mcs")
        self.assertEqual([v["v"] for v in u["consumption"][0]["vals"]], [1860.0, 2200.0])
        self.assertEqual(u["reliance"][0]["pct"], "57")

    def test_iron_content_tables_are_published_figures(self):
        keys = {x["key"]: x["table"] for x in self.d["iron-ore"]["extra"]}
        self.assertEqual(keys["fe-production"]["u"], "Mt Fe")
        self.assertEqual(keys["fe-production"]["s"], "usgs-mcs")


if __name__ == "__main__":
    unittest.main()
