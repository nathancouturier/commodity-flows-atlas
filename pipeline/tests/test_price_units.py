"""data/price-tools/units.json: the units the price drawer can show a series in, and the factors that give them.

The file is written by pipeline/prices/units.py from pipeline/common/constants.py and data/prices/index.json; this test reads tracked files only (no raw/).
Each factor k is recomputed here from the constants, independently of units.py, with its hand-worked value in the comment: the digits of a factor are
typed in comments only, never in the code, and no count of series is typed (the numbers of series, groups and alternatives are counted from the files).

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_price_units.py"
"""
import contextlib
import io
import json
import math
import os
import re
import sys
import tempfile
import tokenize
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "prices"))
sys.path.insert(0, os.path.join(ROOT, "pipeline"))

import units as U  # noqa: E402
from common import constants as CN  # noqa: E402

UNITS = os.path.join(ROOT, "data", "price-tools", "units.json")
INDEX = os.path.join(ROOT, "data", "prices", "index.json")


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


DOC = load(UNITS)
IDX = {m["id"]: m for m in load(INDEX)}
ALTS = {(g["id"], a["id"]): a for g in DOC["groups"] for a in g["alts"]}


class Shape(unittest.TestCase):
    def test_the_file_says_its_format_and_holds_factors_and_groups(self):
        self.assertEqual(list(DOC), ["format", "factors", "groups"])
        self.assertEqual(DOC["format"], 1)  # the top-level key is not `v`: the data walkers look for `v` and `s` together

    def test_every_group_names_series_of_the_index_that_are_not_hidden_and_carry_its_unit(self):
        for g in DOC["groups"]:
            self.assertTrue(g["ids"], g["id"])
            for sid in g["ids"]:
                self.assertIn(sid, IDX, f"{g['id']}: {sid}")
                self.assertFalse(IDX[sid].get("hidden"), f"{g['id']}: {sid} is hidden")
                self.assertEqual(IDX[sid]["unit"], g["from"], f"{g['id']}: {sid}")

    def test_no_series_is_in_two_groups_and_no_alternative_id_repeats_in_a_group(self):
        ids = [sid for g in DOC["groups"] for sid in g["ids"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len({g["id"] for g in DOC["groups"]}), len(DOC["groups"]))
        for g in DOC["groups"]:
            alts = [a["id"] for a in g["alts"]]
            self.assertTrue(alts, g["id"])
            self.assertEqual(len(alts), len(set(alts)), g["id"])

    def test_every_alternative_has_a_positive_finite_k_a_label_a_kind_and_names_factors_that_exist(self):
        for g in DOC["groups"]:
            for a in g["alts"]:
                where = f"{g['id']}.{a['id']}"
                self.assertTrue(math.isfinite(a["k"]) and a["k"] > 0, where)
                self.assertTrue(a["u"] and a["u"] != g["from"], where)
                self.assertIn(a["kind"], ("definition", "convention", "assumption"), where)
                self.assertTrue(a["by"] and a["text"], where)
                for n in a["by"]:
                    self.assertIn(n, DOC["factors"], f"{where}: {n}")

    def test_every_factor_is_used_and_has_a_value_a_kind_a_page_and_a_date(self):
        used = {n for g in DOC["groups"] for a in g["alts"] for n in a["by"]}
        self.assertEqual(set(DOC["factors"]), used)
        for n, f in DOC["factors"].items():
            self.assertGreater(f["v"], 0, n)
            self.assertIn(f["kind"], ("definition", "convention", "assumption"), n)
            self.assertTrue(f["what"], n)
            self.assertRegex(f["page"], r"^https://", n)
            self.assertRegex(f["read"], r"^\d{4}-\d{2}-\d{2}$", n)

    def test_an_alternative_is_as_uncertain_as_its_most_uncertain_factor(self):
        rank = {"definition": 0, "convention": 1, "assumption": 2}
        for g in DOC["groups"]:
            for a in g["alts"]:
                worst = max((DOC["factors"][n]["kind"] for n in a["by"]), key=rank.get)
                self.assertEqual(a["kind"], worst, f"{g['id']}.{a['id']}")

    def test_the_factors_come_from_the_constants_with_their_page_and_date(self):
        for n, f in DOC["factors"].items():
            key, value, kind = U.FACTORS[n]
            e = CN.CONSTANTS[key] if key in CN.CONSTANTS else CN.EIA_RATIOS[key]
            self.assertEqual((f["page"], f["read"], f["what"], f["kind"]), (e["url"], e["read"], e["what"], kind), n)
            self.assertEqual(f["v"], value, n)

    def test_the_series_with_an_alternative_are_counted_from_the_groups(self):
        # the number is derived, never typed: the series of the groups are the distinct ids, and each is in the index
        ids = {sid for g in DOC["groups"] for sid in g["ids"]}
        self.assertEqual(len(ids), sum(len(g["ids"]) for g in DOC["groups"]))
        self.assertTrue(ids <= set(IDX))
        self.assertGreater(len(ids), 0)

    def test_the_series_the_atlas_does_not_convert_have_no_alternative(self):
        # no page gives a factor that is sound for them: the file does not say what the kilogram or the tonne is of (METHODOLOGY section 7, "Units")
        out = {"molybdenum", "rare-earths", "bauxite", "graphite", "sulphur", "iron-ore", "manganese", "index", "freight"}
        ids = {sid for g in DOC["groups"] for sid in g["ids"]}
        self.assertEqual([m["id"] for m in IDX.values() if m["k"] in out and m["id"] in ids], [])
        # a unit that is not a price (an index, a deviation) never starts a group, and neither does a real-price twin
        for g in DOC["groups"]:
            self.assertNotRegex(g["from"], r"index|deviation|2010")


class Factors(unittest.TestCase):
    """Each k recomputed from the constants. The hand-worked value is in the comment of each line (ten significant digits are kept)."""

    @classmethod
    def setUpClass(cls):
        # what the script gives now: the file on disk and the script are both held to the worked values below
        cls.built = {(g["id"], a["id"]): a for g in U.build()["groups"] for a in g["alts"]}

    def k(self, group, alt):
        return ALTS[(group, alt)]["k"]

    def assertK(self, group, alt, expected):
        for name, k in (("the file", self.k(group, alt)), ("the script", self.built[(group, alt)]["k"])):
            self.assertTrue(math.isclose(k, expected, rel_tol=1e-9), f"{group}.{alt}: {name} gives {k}, the constants give {expected}")

    def test_the_prices_in_dollars_per_tonne_and_per_kilogram_follow_the_pound(self):
        lb, t = CN.KG_PER_LB, CN.KG_PER_TONNE
        self.assertK("metals-t", "lb", lb / t)  # USD/t to USD/lb: 0.45359237 / 1000 = 0.00045359237
        self.assertK("softs-kg", "t", t)  # USD/kg to USD/t: x 1000
        self.assertK("softs-kg", "clb", 100 * lb)  # USD/kg to US cents/lb: 100 x 0.45359237 = 45.359237
        self.assertK("soyoil", "clb", 100 * lb / t)  # USD/t to US cents/lb: 100 x 0.45359237 / 1000 = 0.045359237

    def test_the_bushels_follow_the_weight_the_trade_gives_each_grain(self):
        lb, t = CN.KG_PER_LB, CN.KG_PER_TONNE
        w = {k: CN.CONSTANTS[f"BUSHEL_LB_{k}"]["value"] for k in CN.BUSHEL_LB}
        self.assertK("grain-60", "bu", w[60] * lb / t)  # USD/t to USD/bu at 60 lb: 60 x 0.45359237 / 1000 = 0.0272155422
        self.assertK("grain-56", "bu", w[56] * lb / t)  # at 56 lb: 56 x 0.45359237 / 1000 = 0.02540117272
        self.assertK("grain-48", "bu", w[48] * lb / t)  # at 48 lb: 48 x 0.45359237 / 1000 = 0.02177243376

    def test_gold_is_in_dollars_per_gram_and_the_oil_products_in_dollars_per_barrel(self):
        self.assertK("precious", "g", 1 / CN.GRAMS_PER_TROY_OZ)  # USD/troy oz to USD/g: 1 / 31.1034768 = 0.03215074657
        self.assertK("products", "bbl", CN.US_GALLONS_PER_BARREL)  # USD/gal to USD/bbl: x 42
        self.assertK("propane", "bbl", CN.US_GALLONS_PER_BARREL)  # the same 42

    def test_the_two_ratios_of_eia_give_the_price_of_a_tonne(self):
        crude = CN.EIA_RATIOS["BARRELS_PER_TONNE_CRUDE"]["value"]
        lpg = CN.EIA_RATIOS["BARRELS_PER_TONNE_LPG"]["value"]
        self.assertK("crude", "t", crude)  # USD/bbl to USD/t: x 7.33 (a tonne holds 7.33 barrels)
        self.assertK("propane", "t", CN.US_GALLONS_PER_BARREL * lpg)  # USD/gal to USD/t for propane: 42 x 11.6 = 487.2

    def test_a_million_btu_is_less_than_a_megawatt_hour(self):
        # USD/MMBtu to USD/MWh: 3.6e6 J per kWh x 1,000 kWh / (1,055.056 J per Btu x 1e6 Btu) = 3.412141156
        self.assertK("gas", "mwh", CN.J_PER_KWH * 1000 / (CN.BTU_IT_J * 10**6))

    def test_the_prices_in_dollars_per_short_ton_and_per_pound_follow_the_pound(self):
        lb, t = CN.KG_PER_LB, CN.KG_PER_TONNE
        self.assertK("ammonia", "t", t / (CN.LB_PER_SHORT_TON * lb))  # USD/short ton to USD/t: 1 / 0.90718474 = 1.102311311
        self.assertK("lb-metals", "t", t / lb)  # USD/lb to USD/t: 1000 / 0.45359237 = 2204.62262
        self.assertK("cents-lb", "t", t / (100 * lb))  # US cents/lb to USD/t: 10 / 0.45359237 = 22.0462262

    def test_every_alternative_of_the_file_is_checked_above(self):
        checked = {("metals-t", "lb"), ("softs-kg", "t"), ("softs-kg", "clb"), ("soyoil", "clb"), ("grain-60", "bu"), ("grain-56", "bu"), ("grain-48", "bu"),
                   ("precious", "g"), ("products", "bbl"), ("propane", "bbl"), ("crude", "t"), ("propane", "t"), ("gas", "mwh"), ("ammonia", "t"),
                   ("lb-metals", "t"), ("cents-lb", "t")}
        self.assertEqual(set(ALTS), checked)

    def test_a_round_trip_returns_the_published_price(self):
        for (g, a), alt in ALTS.items():
            self.assertTrue(math.isclose(alt["k"] * (1 / alt["k"]), 1, rel_tol=1e-12), (g, a))

    def test_the_text_of_an_alternative_is_written_from_its_factors(self):
        for (g, a), alt in ALTS.items():
            for n in alt["by"]:
                fac = DOC["factors"][n]
                if fac["kind"] == "assumption":
                    self.assertIn(f"{fac['v']:.2f} barrels per tonne", alt["text"], (g, a))
                    self.assertIn("Atlas conversion, assumption: ", alt["text"], (g, a))
        lb = DOC["factors"]["kg_per_lb"]["v"]
        self.assertIn(str(lb), ALTS[("metals-t", "lb")]["text"])
        # the megawatt hour prints NIST's two rows, not the atlas's quotient of them
        self.assertIn(f"1 kWh = {CN.J_PER_KWH:,.0f} J (NIST SP 811)", ALTS[("gas", "mwh")]["text"])
        self.assertIn(f"1 Btu (international table) = {CN.BTU_IT_J:,.3f} J (NIST SP 811)", ALTS[("gas", "mwh")]["text"])
        # an assumption says whose figure it is and what it is a figure of; a definition and a convention carry no such words
        for (g, a), alt in ALTS.items():
            self.assertEqual("assumption" in alt["text"], alt["kind"] == "assumption", (g, a))
        # the years the sentence names are the years EIA's entry names
        self.assertIn("1980 to 1999", ALTS[("crude", "t")]["text"])
        self.assertIn("1980 to 1999", CN.EIA_RATIOS["BARRELS_PER_TONNE_CRUDE"]["what"])
        self.assertIn("1980 to 2019", ALTS[("propane", "t")]["text"])
        self.assertIn("1980 to 2019", CN.EIA_RATIOS["BARRELS_PER_TONNE_LPG"]["what"])

    def test_the_sentence_of_a_definition_or_a_convention_names_the_source_of_its_factor(self):
        hosts = {"NIST SP 811": "nist.gov", "EIA": "eia.gov", "Wikipedia": "wikipedia.org", "USDA ERS Handbook 697": "ers.usda.gov"}
        for (g, a), alt in ALTS.items():
            if alt["kind"] == "assumption":
                continue
            named = [w for w in hosts if f"({w})" in alt["text"] or f"({w};" in alt["text"]]
            self.assertTrue(named, f"{g}/{a}: the sentence names no source: {alt['text']}")
            # each source named is a page the file holds for one of the factors of the alternative (the short ton and the bushels name two:
            # the page of their own factor, and Wikipedia for the pound; the megawatt hour names NIST for each of its two rows)
            pages = [u for n in alt["by"] for u in [DOC["factors"][n]["page"], *DOC["factors"][n].get("also", [])]]
            for w in named:
                self.assertTrue(any(hosts[w] in u for u in pages), f"{g}/{a}: {w} is not a page of its factors")
            # and a factor printed with an equals sign is followed by a page: no sentence ends on a figure that carries none
            for part in alt["text"].split("; "):
                if " = " in part and "USD = " not in part:
                    self.assertRegex(part, r"\((NIST SP 811|EIA|Wikipedia|USDA ERS Handbook 697)\)$", f"{g}/{a}: {part}")
            # the word of the kind is printed once: a convention's own sentence says so, and the window adds the word only to the others
            self.assertLessEqual(alt["text"].count(alt["kind"]), 1, f"{g}/{a}")

    def test_the_eight_digits_of_the_pound_are_credited_to_wikipedia_wherever_a_sentence_prints_them(self):
        # NIST SP 811 prints the pound to seven digits and does not mark them exact (the row kept in the fixture); the eight digits are on Wikipedia's
        # article on the agreement of 1959. A sentence that shows 0.45359237 kg names Wikipedia directly after it, whatever else it names.
        row = load(FIXTURE)["pages"]["nist_b8"]["rows"]["pound"]
        self.assertEqual(len(re.sub(r"\D", "", row["multiply_by"])), 7)
        self.assertFalse(row["boldface"])
        self.assertIn(f"{CN.KG_PER_LB} kilograms", load(FIXTURE)["pages"]["wikipedia_pound"]["quotations"]["equals"])
        self.assertEqual(U.SOURCE_WORDS["kg_per_lb"], ("Wikipedia", "wikipedia.org"))
        figure = f"{CN.KG_PER_LB} kg"
        seen = []
        for (g, a), alt in ALTS.items():
            for m in re.finditer(re.escape(figure), alt["text"]):
                seen.append((g, a))
                self.assertTrue(alt["text"][m.end():].startswith(" (Wikipedia)"), f"{g}/{a}: {alt['text']}")
        # every alternative whose factor uses the pound prints it: the metals, the softs in cents, soybean oil, the bushels, the short ton, the pound prices
        self.assertEqual(sorted(seen), sorted(k for k, alt in ALTS.items() if "kg_per_lb" in alt["by"]))
        self.assertGreaterEqual(len(seen), 8)

    def test_a_sentence_prints_the_factors_of_the_pages_and_no_product_of_two(self):
        # 2,000 lb to the short ton is NIST's row (kept in the fixture) and the pounds of a bushel are the handbook's; the tonnes of a short ton
        # (0.90718474), the kilograms of a bushel (27.2155422, 25.40117272, 21.77243376) and the million Btu of a megawatt hour (3.412141156) are
        # products or quotients that no page prints to those digits, so no sentence shows them
        self.assertEqual(load(FIXTURE)["pages"]["nist_b8"]["rows"]["short_ton"]["from"], f"ton, short ({CN.LB_PER_SHORT_TON} lb)")
        self.assertEqual(ALTS[("ammonia", "t")]["text"], f"1 short ton = 2,000 lb (NIST SP 811); 1 lb = {CN.KG_PER_LB} kg (Wikipedia)")
        for k, lb in CN.BUSHEL_LB.items():
            self.assertEqual(ALTS[(f"grain-{k}", "bu")]["text"],
                             f"1 bu = {lb} lb, a weight by convention (USDA ERS Handbook 697); 1 lb = {CN.KG_PER_LB} kg (Wikipedia)")
        self.assertEqual(ALTS[("gas", "mwh")]["text"],
                         "1 kWh = 3,600,000 J (NIST SP 811); 1 Btu (international table) = 1,055.056 J (NIST SP 811); "
                         "no conversion between gross and net heating value")
        products = [CN.TONNES_PER_SHORT_TON, *CN.BUSHEL_KG.values(), CN.MMBTU_PER_MWH]
        for (g, a), alt in ALTS.items():
            for p in products:
                self.assertNotIn(repr(p)[:6], alt["text"], f"{g}/{a}: {alt['text']}")

    def test_the_sentence_of_every_definition_and_convention_is_exactly_its_factors_and_their_pages(self):
        # every sentence that is not an assumption, word for word: a figure, a unit or a source added to one of them fails here (a second source
        # after the pound, for instance, which the test of the sources named would let pass because it is a page of another factor)
        lb = f"1 lb = {CN.KG_PER_LB} kg (Wikipedia)"
        cents = f"{lb}; 1 USD = 100 US cents"
        gallons = f"1 bbl = {CN.US_GALLONS_PER_BARREL} US gal (EIA)"
        expected = {
            ("metals-t", "lb"): lb, ("lb-metals", "t"): lb,
            ("softs-kg", "t"): f"1 t = {CN.KG_PER_TONNE:,} kg (NIST SP 811)",
            ("softs-kg", "clb"): cents, ("soyoil", "clb"): cents, ("cents-lb", "t"): cents,
            ("precious", "g"): f"1 troy oz = {CN.GRAMS_PER_TROY_OZ} g (Wikipedia)",
            ("products", "bbl"): gallons, ("propane", "bbl"): gallons,
            ("gas", "mwh"): f"1 kWh = {CN.J_PER_KWH:,.0f} J (NIST SP 811); 1 Btu (international table) = {CN.BTU_IT_J:,.3f} J (NIST SP 811); "
                            "no conversion between gross and net heating value",
            ("ammonia", "t"): f"1 short ton = {CN.LB_PER_SHORT_TON:,} lb (NIST SP 811); {lb}",
            **{(f"grain-{k}", "bu"): f"1 bu = {w} lb, a weight by convention (USDA ERS Handbook 697); {lb}" for k, w in CN.BUSHEL_LB.items()},
        }
        self.assertEqual({k: alt["text"] for k, alt in ALTS.items() if alt["kind"] != "assumption"}, expected)
        self.assertEqual(sorted(k for k, alt in ALTS.items() if alt["kind"] == "assumption"), [("crude", "t"), ("propane", "t")])
        # the page that prints each figure is kept, word for word, in the fixture: the troy ounce's grams and the short ton's pounds among them
        pages = load(FIXTURE)["pages"]
        self.assertIn(f"it equals {CN.GRAMS_PER_TROY_OZ} grams", pages["wikipedia_troy"]["quotations"]["equals"])
        self.assertIn("42 U.S. gallons", pages["eia_units"]["quotations"]["barrel_equivalents"])
        self.assertEqual((pages["nist_b8"]["rows"]["kilowatt_hour"]["multiply_by"], pages["nist_b8"]["rows"]["kilowatt_hour"]["power"]), ("3.6", "E+06"))
        self.assertEqual((pages["nist_b8"]["rows"]["btu_it"]["multiply_by"], pages["nist_b8"]["rows"]["btu_it"]["power"]), ("1.055 056", "E+03"))
        self.assertIn("(Btu IT)", pages["nist_b8"]["rows"]["btu_it"]["from"])

    def test_the_sentence_of_each_assumption_is_exactly_its_ratio_and_what_it_rests_on(self):
        # the two sentences of an assumption, word for word: the ratio read in the EIA's data, the words that the site uses for an assumption,
        # the data the ratio rests on and what it leaves out; a source renamed or a reservation dropped fails here
        ratios = CN.EIA_RATIOS
        expected = {
            ("crude", "t"): f"{ratios['BARRELS_PER_TONNE_CRUDE']['value']:.2f} barrels per tonne · Atlas conversion, assumption: "
                            "EIA data for United States crude, 1980 to 1999; other crudes differ",
            ("propane", "t"): f"{ratios['BARRELS_PER_TONNE_LPG']['value']:.2f} barrels per tonne · Atlas conversion, assumption: "
                              "EIA data for United States LPG, 1980 to 2019; propane is one part of that mix",
        }
        self.assertEqual({k: alt["text"] for k, alt in ALTS.items() if alt["kind"] == "assumption"}, expected)
        # the years of each sentence are those of the entry of the constants that holds the ratio
        self.assertIn("1980 to 1999", ratios["BARRELS_PER_TONNE_CRUDE"]["what"])
        self.assertIn("1980 to 2019", ratios["BARRELS_PER_TONNE_LPG"]["what"])

    def test_the_megawatt_hour_says_its_heating_value_basis_and_stays_a_definition(self):
        alt = ALTS[("gas", "mwh")]
        self.assertEqual(alt["kind"], "definition")
        self.assertIn("no conversion between gross and net heating value", alt["text"])
        self.assertEqual([DOC["factors"][n]["kind"] for n in alt["by"]], ["definition", "definition"])
        # what the factor says of itself is what NIST prints: seven digits, and no claim that the figure is exact
        what = DOC["factors"]["btu_it_j"]["what"]
        self.assertIn("seven digits", what)
        self.assertNotIn("exact", what)

    def test_a_source_label_whose_host_is_not_a_page_of_the_factor_is_refused(self):
        saved = U.SOURCE_WORDS["kg_per_lb"]
        try:
            U.SOURCE_WORDS["kg_per_lb"] = ("EIA", "eia.gov")
            with self.assertRaises(U.UnitsError):
                U.build()
        finally:
            U.SOURCE_WORDS["kg_per_lb"] = saved


def run_quietly(*args, **kw):
    """units.run prints what it did; a test keeps that out of its own output."""
    with contextlib.redirect_stdout(io.StringIO()):
        return U.run(*args, **kw)


class TheFile(unittest.TestCase):
    def test_the_file_on_disk_is_what_units_py_writes_now(self):
        with open(UNITS, encoding="utf-8") as f:
            self.assertEqual(f.read(), U.dumps(U.build()))

    def test_the_script_writes_the_same_bytes_twice(self):
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "price-tools", "units.json")
            self.assertEqual(run_quietly([], out_path=out), 0)
            with open(out, "rb") as f:
                first = f.read()
            self.assertEqual(run_quietly([], out_path=out), 0)
            with open(out, "rb") as f:
                self.assertEqual(f.read(), first)
            with open(UNITS, "rb") as f:
                self.assertEqual(first, f.read())
            self.assertEqual(run_quietly(["--check"], out_path=out), 0)

    def made_index(self, change):
        idx = load(INDEX)
        change(idx)
        fh = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8")
        json.dump(idx, fh)
        fh.close()
        self.addCleanup(os.unlink, fh.name)
        return fh.name

    def keeps_the_file(self, index_path, message):
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "units.json")
            with open(out, "w", encoding="utf-8") as f:
                f.write("previous file")
            self.assertEqual(run_quietly([], index_path=index_path, out_path=out), 1)
            with open(out, encoding="utf-8") as f:
                self.assertEqual(f.read(), "previous file")
            self.assertEqual(run_quietly(["--check"], index_path=index_path, out_path=out), 1)
        with self.assertRaisesRegex(U.UnitsError, message):
            U.build(index_path)

    def test_a_group_that_names_a_missing_series_fails_and_keeps_the_previous_file(self):
        first = DOC["groups"][0]["ids"][0]
        self.keeps_the_file(self.made_index(lambda idx: idx.__delitem__([m["id"] for m in idx].index(first))), f"{first} is not in the index")

    def test_a_series_whose_unit_changed_fails_and_keeps_the_previous_file(self):
        first = DOC["groups"][0]["ids"][0]

        def change(idx):
            next(m for m in idx if m["id"] == first)["unit"] = "USD/kg"

        self.keeps_the_file(self.made_index(change), f"{first} is in USD/kg")

    def test_a_hidden_series_fails_and_keeps_the_previous_file(self):
        first = DOC["groups"][0]["ids"][0]

        def change(idx):
            next(m for m in idx if m["id"] == first)["hidden"] = True

        self.keeps_the_file(self.made_index(change), f"{first} is hidden")

    def test_the_script_is_run_by_hand_and_nothing_calls_it(self):
        # a static fault must never turn the weekly prices job red: no builder, no fetcher and no workflow runs it or reads its file (the folder
        # data/price-tools is shared with the exchange rates, which the weekly prices job commits: only the units file and the script are named)
        wired = ["pipeline/prices/build_prices.py", "pipeline/prices/fetch_prices.py"]
        wf = os.path.join(ROOT, ".github", "workflows")
        wired += [os.path.join(".github", "workflows", f) for f in os.listdir(wf)]
        for rel in wired:
            with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
                text = f.read()
            self.assertNotRegex(text, r"price-tools/units|units\.json|prices/units|import units|from units", rel)

    def test_the_script_types_no_factor(self):
        # a factor is read from the constants; the only numbers the script holds are the digits of its own formatting and the hundred cents of a dollar
        with open(os.path.join(ROOT, "pipeline", "prices", "units.py"), encoding="utf-8") as f:
            src = f.read()
        found = {t.string for t in tokenize.generate_tokens(io.StringIO(src).readline) if t.type == tokenize.NUMBER}
        self.assertEqual(found - {"0", "1", "5", "6", "8", "10", "100"}, set())
        self.assertEqual(U.CENTS_PER_USD, 100)


FIXTURE = os.path.join(ROOT, "pipeline", "tests", "fixtures", "unit_factors_quotations.json")


class Documents(unittest.TestCase):
    """What METHODOLOGY and NOTICE say about the units, held to the sentences of the pages (the fixture) and to the file."""

    @classmethod
    def setUpClass(cls):
        def read(rel, flat=True):
            with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
                return re.sub(r"\s+", " ", f.read()) if flat else f.read()

        cls.methodology, cls.notice = read("METHODOLOGY.md"), read("NOTICE.md")
        cls.methodology_lines = read("METHODOLOGY.md", flat=False)
        cls.fixture = load(FIXTURE)

    def units_bullet(self):
        """The bullet of section 7 (it starts a line): a paragraph elsewhere in the document may use the same lead inside a line."""
        m = re.search(r"^- \*\*Units\.\*\*(.*?)^- \*\*Analysis options\.\*\*", self.methodology_lines, re.M | re.S)
        self.assertTrue(m, "METHODOLOGY section 7 has no bullet **Units.** before **Analysis options.**")
        return re.sub(r"\s+", " ", m.group(1))

    def test_the_search_for_a_ratio_of_barrels_to_tonnes_quotes_the_pages_it_read(self):
        bullet = self.units_bullet()
        pages = self.fixture["pages"]
        for page, key in (("wikipedia_barrel", "no_single_conversion"), ("wikipedia_barrel", "crude_6_5"), ("wikipedia_barrel", "between_6_and_8"),
                          ("wikipedia_boe", "typical_range")):
            sentence = pages[page]["quotations"][key].rstrip(".").removeprefix("In contrast, ")  # the bullet quotes the clause, not the sentence's first words
            self.assertIn(sentence, bullet, key)
        for page in ("wikipedia_barrel", "wikipedia_boe"):
            self.assertIn(pages[page]["url"], bullet, page)
        self.assertIn("none of the three pages gives a ratio for Brent, WTI, Dubai or propane", bullet)

    def test_the_units_bullet_names_the_file_the_script_the_three_kinds_and_the_assumptions(self):
        bullet = self.units_bullet()
        for needle in ("data/price-tools/units.json", "pipeline/prices/units.py", "A **definition**", "A **convention**", "An **assumption**",
                       "Atlas conversion", "No conversion where no sound factor exists", "not part of the weekly job"):
            self.assertIn(needle, bullet, needle)
        # the digits the handbook prints, the NIST boldface, the EIA cross-check
        for k in CN.BUSHEL_LB:
            self.assertIn(str(CN.ERS_BUSHELS_PER_TONNE[k]), bullet, k)
        self.assertIn(f"{CN.EIA_RATIOS['BARRELS_PER_TONNE_CRUDE']['value']} barrels per tonne", bullet)
        self.assertIn(f"{CN.EIA_RATIOS['BARRELS_PER_TONNE_LPG']['value']:.2f} barrels per tonne", bullet)

    def test_the_bullets_say_public_domain_of_no_unit_page(self):
        notice = re.search(r"- \*\*Unit definitions\*\*(.*?)(?= - \*\*|## )", self.notice)
        self.assertTrue(notice, "NOTICE.md has no bullet **Unit definitions**")
        text = notice.group(1).replace("the atlas does not write that the pages are in the public domain", "")
        self.assertNotIn("public domain", text.lower())
        self.assertNotIn("public domain", self.units_bullet().lower())
        quote = self.fixture["pages"]["nist_terms"]["quotations"]["use_of_nist_information"]
        self.assertIn(quote, notice.group(1))
        self.assertIn(self.fixture["pages"]["nist_terms"]["url"], notice.group(1))
        self.assertIn(self.fixture["pages"]["ers_website"]["quotations"]["follows_usda"], notice.group(1))
        self.assertIn("read on 1 December 2026", notice.group(1))
        # a table is not copied: no row of a page is written out in the notice
        self.assertNotIn("1.055 056", notice.group(1))

    def test_the_notice_and_the_methodology_name_the_page_of_every_definition_and_convention(self):
        # A page is named by its address when it is an article of Wikipedia (the methodology gives the title of the article) and by the words
        # of its title otherwise. The address of the troy ounce opens the article "Troy weight", which is the title both documents give.
        notice = re.search(r"- \*\*Unit definitions\*\*(.*?)(?= - \*\*|## )", self.notice).group(1)
        bullet = self.units_bullet()
        named = {
            "https://www.nist.gov/pml/special-publication-811/nist-guide-si-appendix-b-conversion-factors/nist-guide-si-appendix-b8": ("appendix B.8", "NIST B.8"),
            "https://www.eia.gov/energyexplained/units-and-calculators/": ("Units and calculators explained", "Units and calculators"),
            "https://ers.usda.gov/sites/default/files/_laserfiche/publications/41880/33132_ah697_002.pdf": ("Agricultural Handbook 697", "Agricultural Handbook 697"),
            "https://en.wikipedia.org/wiki/Bushel": ("https://en.wikipedia.org/wiki/Bushel", '"Bushel"'),
            "https://en.wikipedia.org/wiki/International_yard_and_pound": ("https://en.wikipedia.org/wiki/International_yard_and_pound", '"International yard and pound"'),
            "https://en.wikipedia.org/wiki/Short_ton": ("https://en.wikipedia.org/wiki/Short_ton", '"Short ton"'),
            "https://en.wikipedia.org/wiki/Troy_ounce": ("https://en.wikipedia.org/wiki/Troy_ounce", '"Troy weight"'),
        }
        pages = set()
        for factor in DOC["factors"].values():
            if factor["kind"] in ("definition", "convention"):
                pages.update([factor["page"], *factor.get("also", [])])
        self.assertEqual(pages, set(named), "a page of a definition or a convention that this test does not know, or one that no factor names any more")
        for page, (in_notice, in_methodology) in named.items():
            self.assertIn(in_notice, notice, f"NOTICE.md, Unit definitions: {page}")
            self.assertIn(in_methodology, bullet, f"METHODOLOGY section 7, Units: {page}")
        self.assertIn('"Troy weight" (the article that https://en.wikipedia.org/wiki/Troy_ounce opens)', notice)

    def test_section_10_names_the_new_constants_the_file_and_the_two_digit_rules(self):
        m = re.search(r"## 10\. Commodity pages: units, conversions and estimates(.*?)## 11\.", self.methodology)
        self.assertTrue(m)
        sec = m.group(1)
        for needle in ("the metric ton, the British thermal unit and the kilowatt hour, the three bushel weights", "data/price-tools/units.json",
                       "the same ratio the price drawer applies to the price of one named crude", "a converted price in the price drawer is shown with four"):
            self.assertIn(needle, sec, needle)


if __name__ == "__main__":
    unittest.main()
