"""Check K16: one cargo that stands under two customs codes, because its seller and its buyer declare it under one each (the case it was written for: the coal that Australia
declares as HS 270112 and India as HS 270119, 58 Mt in the atlas in 2024 for the 42 that Australia declares). In order: the pattern and its limits, the reduction of the answers
to the tracked cache, the check and its texts on a small customs file, then the real files: the control on the cargoes that hold a single code, the cache against the customs
file, the findings against the cache, and the figures of the texts. No test asks for anything on the network.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_two_codes.py"
"""
import collections
import contextlib
import copy
import io
import json
import os
import sys
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
for sub in (os.path.join(ROOT, "pipeline"), os.path.join(ROOT, "pipeline", "trade"), os.path.join(ROOT, "pipeline", "commodities"), HERE):
    sys.path.insert(0, sub)

import pandas as pd  # noqa: E402

import build_commodities as BC  # noqa: E402
import checks as K  # noqa: E402
import comtrade_mirror as CM  # noqa: E402
import fetch_comtrade_mirror as F  # noqa: E402
import hs_map as H  # noqa: E402
import test_counted_twice as T  # noqa: E402  (the rows of an answer, and the small world of check K15)

Y, row = T.Y, T.row


def both(o, d, seller, buyer):
    """The rows of the two sides of a pair: {code: kt} that the seller and the buyer declare."""
    return [row(o, "X", d, c, kt) for c, kt in seller.items()] + [row(d, "M", o, c, kt) for c, kt in buyer.items()]


# ------------------------------------------------------------------------------------------------ a small world, every figure made up
# coal under six digits: Australia to India, two codes and a little of the one under the other; the Philippines to China, hard coal and lignite; the United States to Canada, one
# code for both and a customs file above both declarations all the same; Colombia to the Netherlands, one code and nothing to find; Bulgaria to Spain, two codes and too small
SIX = (both("AUS", "IND", {"270112": 4000}, {"270119": 3900, "270112": 20}) + both("PHL", "CHN", {"270119": 800}, {"270210": 770}) + both("USA", "CAN", {"270112": 500}, {"270112": 520})
       + both("COL", "NLD", {"270112": 1000}, {"270112": 950}) + both("BGR", "ESP", {"270111": 0.6}, {"270119": 0.5}))
# the same by heading, as BATCHES reads them, with the cargoes that it alone reads: steel under one heading, refined products
MIRRORS = [r for (o, d), (s, b) in {("AUS", "IND"): ({"2701": 4000}, {"2701": 3920}), ("PHL", "CHN"): ({"2701": 800}, {"2702": 770}), ("USA", "CAN"): ({"2701": 500}, {"2701": 520}),
                                    ("COL", "NLD"): ({"2701": 1000}, {"2701": 950}), ("BGR", "ESP"): ({"2701": 0.6}, {"2701": 0.5}),
                                    ("MYS", "HKG"): ({"7214": 300}, {"7214": 200, "7213": 1}), ("BGR", "SGP"): ({"2710": 2}, {"2710": 90})}.items() for r in both(o, d, s, b)]
HELD = {("coal", "AUS", "IND"): 5600, ("coal", "PHL", "CHN"): 1570, ("coal", "USA", "CAN"): 700, ("coal", "COL", "NLD"): 980, ("coal", "BGR", "ESP"): 1.1,
        ("steel", "MYS", "HKG"): 501, ("refined-products", "BGR", "SGP"): 312}


def customs(change=None):
    """The customs file of the small world; the tonnage of Bulgaria's refined products is one that the atlas estimated."""
    df = T.customs([(Y, *k, v) for k, v in {**HELD, **(change or {})}.items()])
    return df.assign(imputed=(df["group"] == "refined-products"))


def block(mirrors=MIRRORS, six=SIX, df=None):
    return T.block(customs() if df is None else df, mirrors=mirrors, six=six, procedures={"M": [], "X": []}, detail={"M": [], "X": []}, heads=[])


def k16(b=None, df=None, year=Y):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        found = K.k16(customs() if df is None else df, year, {"years": {str(Y): b or block()}})
    return {(r["group"], r["o"], r["d"]): r for r in found}, out.getvalue()


# ------------------------------------------------------------------------------------------------ the pattern
class ThePattern(unittest.TestCase):
    def test_the_customs_file_holds_the_sum(self):
        self.assertTrue(CM.is_sum(300, 200, 100))
        self.assertTrue(CM.is_sum(306, 200, 100) and CM.is_sum(294, 100, 200), "within 2% of the sum, whichever side is the larger")
        self.assertFalse(CM.is_sum(306.1, 200, 100) or CM.is_sum(293.9, 200, 100))
        # the smaller must be a fifth of the larger: under it, the sum is not told from the usual gap between two declarations
        self.assertTrue(CM.is_sum(240, 200, 40))
        self.assertFalse(CM.is_sum(239, 200, 39))

    def test_a_pair_is_kept_by_either_sign_and_from_a_thousand_tonnes_too_much(self):
        self.assertTrue(CM.too_high(300, 200, 100), "the sum")
        self.assertTrue(CM.too_high(5600, 4000, 3920), "well above both and not the sum")
        self.assertFalse(CM.too_high(5199, 4000, 3920), "under 1.3 times the larger one")
        self.assertFalse(CM.too_high(299, 200, 210), "under 100 kt more than the larger one, and not the sum")
        self.assertTrue(CM.too_high(2.0, 1.0, 1.0))
        self.assertFalse(CM.too_high(1.9, 0.95, 0.95), "the sum, but under a thousand tonnes too much")
        self.assertFalse(CM.too_high(200, 200, 100), "as the seller declares it")

    def test_how_far_the_two_sides_use_the_same_codes(self):
        self.assertEqual(CM.shared({"270112": 10}, {"270119": 9}), 0)
        self.assertEqual(CM.shared({"270112": 10}, {"270112": 8}), 1)
        self.assertEqual(CM.shared({"270119": 27, "270112": 12}, {"270112": 38}), 12 / 38)
        # two codes of a later edition that are one in the edition of 1992, the one of CEPII BACI, are one code here
        self.assertEqual([CM.shared({a: 5}, {b: 5}) for a, b in (("100199", "100191"), ("100119", "100111"))], [1, 1])
        # nor do two sides stand apart when one of them still declares in the edition that has the two codes of 1992
        self.assertEqual([CM.shared({a: 5}, {b: 5}) for a, b in (("100190", "100199"), ("100119", "100110"))], [1, 1])
        self.assertEqual(CM.shared({"100199": 5}, {"100119": 5}), 0, "durum wheat and the others are two codes in 1992 too")
        self.assertEqual([CM.shared(a, b) for a, b in ((None, {"1": 1}), ({}, {"1": 1}), ({"1": 1}, None))], [None] * 3)

    def test_the_two_codes_of_1992_are_those_of_the_group(self):
        self.assertEqual(set(CM.ONE_IN_1992.values()), set(H.HS["wheat"]))
        self.assertLessEqual(set(CM.ONE_IN_1992), set(F.SIX_DIGITS["wheat"]))


# ------------------------------------------------------------------------------------------------ the codes read, and the reduction to the cache
class TheReduction(unittest.TestCase):
    def test_the_six_digit_codes_are_those_of_the_atlas(self):
        for g, codes in F.SIX_DIGITS.items():
            self.assertTrue(all(len(c) == 6 and any(c.startswith(h) for h in CM.CODES[g]) for c in codes), g)
            self.assertLessEqual({c for c in H.HS[g]}, set(codes), f"{g}: every code of 1992 is read")
        self.assertEqual(len(F.GROUP_OF_SIX), sum(map(len, F.SIX_DIGITS.values())), "no code belongs to two groups")

    def test_they_are_one_request_more_in_the_plan(self):
        steps = F.plan(Y)
        name, url, params = next(s for s in steps if s[0] == f"codes_{Y}")
        self.assertEqual(url, F.DATA_URL)
        self.assertEqual(dict(params)["cmdCode"].split(","), list(F.GROUP_OF_SIX))
        mirror = dict(next(s for s in steps if s[0] == f"mirror_{Y}_01")[2])
        self.assertEqual({k: v for k, v in params if k != "cmdCode"}, {k: v for k, v in mirror.items() if k != "cmdCode"}, "the same declarations, under finer codes")

    def test_the_pairs_that_are_kept_and_what_is_kept_of_them(self):
        b = block()
        self.assertEqual(b["pairColumns"], F.PAIR_COLUMNS)
        self.assertEqual(b["customs"], round(sum(HELD.values()), 1))
        self.assertEqual(list(CM.pairs_of(b)), [("coal", "AUS", "IND"), ("coal", "PHL", "CHN"), ("coal", "USA", "CAN"), ("refined-products", "BGR", "SGP"), ("steel", "MYS", "HKG")])
        self.assertEqual(b["pairs"][0], ["coal", "AUS", "IND", 5600.0, 4000.0, {"270112": 4000.0}, False, 3920.0, {"270119": 3900.0}, False], "a code of under 1% of a side is left out")
        self.assertEqual(b["pairs"][1], ["coal", "PHL", "CHN", 1570.0, 800.0, {"270119": 800.0}, False, 770.0, {"270210": 770.0}, False])
        # a cargo that is read by heading alone has its headings
        self.assertEqual(b["pairs"][4][5:9], [{"7214": 300.0}, False, 201.0, {"7214": 200.0}])
        self.assertEqual(CM.pairs_of({"columns": []}), {}, "a year that was read before the check")

    def test_a_pair_that_one_side_does_not_declare_in_tonnes_is_not_compared(self):
        for gone in ([r for r in MIRRORS if r["flowCode"] == "X"], [{**r, "netWgt": None} if r["flowCode"] == "M" else r for r in MIRRORS]):
            self.assertEqual(block(mirrors=gone)["pairs"], [])

    def test_a_weight_that_un_comtrade_estimated_is_marked_by_the_codes_that_hold_it(self):
        def marks(heading, six):
            """The marks of Australia's and of India's side, when India's rows of the two answers are estimated or not."""
            of = lambda rows, est: [{**r, "isNetWgtEstimated": est(r)} if (r["reporterCode"], r["partnerCode"]) == (T.NUM["IND"], T.NUM["AUS"]) else r for r in rows]  # noqa: E731
            r = CM.pairs_of(block(mirrors=of(MIRRORS, lambda r: heading), six=of(SIX, six)))[("coal", "AUS", "IND")]
            return r["seller_estimated"], r["buyer_estimated"]
        self.assertEqual(marks(False, lambda r: False), (False, False))
        self.assertEqual(marks(True, lambda r: r["cmdCode"] == "270112"), (False, False), "the heading is marked for 20 kt of 3,920: its codes say that the rest was weighed")
        self.assertEqual(marks(True, lambda r: r["cmdCode"] == "270119"), (False, True))
        # where the codes do not hold the tonnes of the heading (a weight that is missing at six digits), it is the mark of the heading that counts
        thin = [r for r in SIX if (r["reporterCode"], r["cmdCode"]) != (T.NUM["IND"], "270119")]
        r = CM.pairs_of(block(mirrors=[{**r, "isNetWgtEstimated": r["reporterCode"] == T.NUM["IND"]} for r in MIRRORS], six=thin))[("coal", "AUS", "IND")]
        self.assertEqual((r["buyer"], r["buyer_codes"], r["buyer_estimated"]), (3920.0, {"270112": 20.0}, True))


# ------------------------------------------------------------------------------------------------ the check
class TheCheck(unittest.TestCase):
    def test_what_fires_and_at_which_level(self):
        found, said = k16()
        self.assertEqual({k: (r["level"], r["sum"]) for k, r in found.items()},
                         {("coal", "AUS", "IND"): ("flag", False), ("coal", "PHL", "CHN"): ("flag", True), ("steel", "MYS", "HKG"): ("flag", True),
                          ("coal", "USA", "CAN"): ("watch", False), ("refined-products", "BGR", "SGP"): ("watch", False)})
        self.assertEqual(said, "")
        r = found[("coal", "AUS", "IND")]
        self.assertEqual({k: r[k] for k in ("check", "year", "read", "value", "seller", "buyer", "reference", "ratio", "excess", "sellerCodes", "buyerCodes")},
                         {"check": "K16", "year": Y, "read": f"{Y + 1}-03-04", "value": 5.6, "seller": 4.0, "buyer": 3.92, "reference": 4.0, "ratio": 1.4, "excess": 1.6,
                          "sellerCodes": {"270112": 4.0}, "buyerCodes": {"270119": 3.9}})

    def test_the_texts(self):
        found, _ = k16()
        say = lambda *k: found[k]["text"]  # noqa: E731
        self.assertEqual(say("coal", "AUS", "IND"), f"Coal from Australia to India: 5.6 Mt in {Y} (CEPII BACI), 1.6 Mt above the larger of the two declarations to UN Comtrade: Australia declares "
                         "4 Mt (HS 270112) and India 3.92 Mt (HS 270119); the two sides use different codes, so one cargo probably stands under both")
        self.assertEqual(say("coal", "PHL", "CHN"), f"Coal from the Philippines to China: 1.57 Mt in {Y} (CEPII BACI), the sum of the two declarations to UN Comtrade: the Philippines declares "
                         "0.8 Mt (HS 270119) and China 0.77 Mt (HS 270210); the two sides use different codes, so one cargo probably stands under both")
        self.assertEqual(say("steel", "MYS", "HKG"), f"Steel from Malaysia to Hong Kong: 501 kt in {Y} (CEPII BACI), the sum of the two declarations to UN Comtrade: Malaysia declares 300 kt "
                         "(HS 7214) and Hong Kong 201 kt (HS 7214); the sum comes from two six-digit codes, so one cargo probably stands under both")
        self.assertTrue(say("coal", "USA", "CAN").endswith("; both use the same code, and the cause is not established"), say("coal", "USA", "CAN"))
        # the tonnage that the atlas estimated is not credited to the customs file, and a small declaration is in tonnes
        self.assertEqual(say("refined-products", "BGR", "SGP"), f"Refined products from Bulgaria to Singapore: 312 kt in {Y} (an Atlas estimate from the declared value), 222 kt above the larger "
                         "of the two declarations to UN Comtrade: Bulgaria declares 2 kt (HS 2710) and Singapore 90 kt (HS 2710); both use the same code, and neither supports the estimate")
        for r in found.values():
            self.assertNotIn("twice", r["text"] if r["level"] == "watch" else "", "a gap alone does not prove a double count")

    def test_several_codes_and_an_estimated_weight_are_named(self):
        six = [r for r in SIX if r["partnerCode"] != T.NUM["IND"]] + [row("AUS", "X", "IND", c, kt, est=True) for c, kt in (("270119", 1500), ("270112", 2100), ("270111", 400))]
        text = k16(block(six=six))[0][("coal", "AUS", "IND")]["text"]
        self.assertIn("Australia declares 4 Mt (HS 270112, 270119 and 270111, a weight that UN Comtrade estimates) and India 3.92 Mt (HS 270119)", text)

    def test_a_pair_that_the_customs_file_no_longer_holds_twice_goes(self):
        # a later CEPII BACI with the seller's figure for one pair: the finding goes, the others stay, and the build says that the file is not the one that was compared
        found, said = k16(block(), customs({("coal", "AUS", "IND"): 4000}))
        self.assertNotIn(("coal", "AUS", "IND"), found)
        self.assertEqual(len(found), 4)
        self.assertIn(f"K16: the customs file of {Y} is not the one that was compared with UN Comtrade", said)
        found, _ = k16(block(), customs({("coal", "AUS", "IND"): 7920}))
        self.assertEqual((found[("coal", "AUS", "IND")]["value"], found[("coal", "AUS", "IND")]["sum"]), (7.92, True), "the figure of the file of the day, not that of the reading")
        gone = customs()
        found, _ = k16(block(), gone[gone["o"] != "PHL"])
        self.assertNotIn(("coal", "PHL", "CHN"), found, "a pair that left the file")

    def test_a_year_with_no_reading_is_said_and_the_year_read_stays(self):
        found, said = k16(year=Y + 1)
        self.assertIn(f"checks: K16 has no reading of UN Comtrade for {Y + 1}", said)
        self.assertEqual({r["year"] for r in found.values()}, {Y})
        old = copy.deepcopy(block())
        for k in ("pairs", "pairColumns", "customs"):
            del old[k]
        found, said = k16(old)
        self.assertEqual(found, {})
        self.assertIn(f"checks: K16 has no reading of UN Comtrade for {Y}", said, "a year that was read before the check existed")

    def test_the_run_of_the_checks_has_it_and_goes_on_without_the_cache(self):
        df = customs().assign(usd=1.0, mode="sea", flag="", uv=100.0)
        with contextlib.redirect_stdout(io.StringIO()):
            ran = set()
            with mock.patch.object(CM, "load", return_value={"years": {str(Y): block()}}):
                found = K.run(df, Y, raw="/nowhere", ran=ran)
            self.assertIn("K16", ran)
            self.assertEqual(sum(r["check"] == "K16" for r in found), 5)
            ran = set()
            with mock.patch.object(CM, "load", side_effect=FileNotFoundError("x")):
                found = K.run(df, Y, raw="/nowhere", ran=ran)
        self.assertNotIn("K16", ran)
        self.assertEqual([r for r in found if r["check"] == "K16"], [])

    def test_the_file_for_the_owner_has_a_table_by_cargo(self):
        lines = BC.two_codes_table(list(k16()[0].values()))
        self.assertIn(f"| {Y} | coal | 2 | 1 | 7.87 | 5.32 | 2.55 |", lines)
        self.assertIn(f"| {Y} | refined products | 0 | 1 | 0.31 | 0.09 | 0.22 |", lines)
        self.assertEqual([x.split(" | ")[1] for x in lines if x.startswith(f"| {Y}")], ["coal", "refined products", "steel"], "the largest excess first")
        self.assertIn("K16", BC.CHECK_TITLES)


# ------------------------------------------------------------------------------------------------ the real files
class TheRealFiles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cache, cls.checks = CM.load(), [r for r in K.load() if r["check"] == "K16"]
        cls.pairs = {int(y): CM.pairs_of(b) for y, b in cls.cache["years"].items()}

    def test_no_cargo_with_a_single_code_of_1992_holds_a_sum(self):
        # the control: where CEPII BACI has one code, the two declarations of a pair always meet, and no pair is their sum
        several = {g for g in CM.CODES if F.several_codes(g)}
        self.assertGreater(len(set(CM.CODES) - several), 30)
        self.assertTrue({"coal", "wheat", "steel", "sulphur", "phosphate-rock"} <= several and not {"corn", "refined-products", "iron-ore-pellets"} & several)
        for y, b in self.cache["years"].items():
            one, more = b["control"]["oneCode"], b["control"]["severalCodes"]
            self.assertGreater(min(one[0], more[0]), 5000)
            self.assertEqual(one[1], 0, f"{y}: a sum where the two sides have one code to choose from: the cause is not the two codes alone")
            self.assertGreaterEqual(more[1], sum(CM.is_sum(r["customs"], r["seller"], r["buyer"]) for r in self.pairs[int(y)].values()))
        for y, pairs in self.pairs.items():
            for (g, o, d), r in pairs.items():
                if CM.is_sum(r["customs"], r["seller"], r["buyer"]):
                    self.assertIn(g, several, (y, g, o, d))
                elif g not in several:
                    self.assertGreater(CM.shared(r["seller_codes"], r["buyer_codes"]), CM.SHARED, (y, g, o, d))

    def test_the_cache_is_what_the_reading_saw_and_holds_sums_alone(self):
        for y, pairs in self.pairs.items():
            self.assertGreater(len(pairs), 0)
            for (g, o, d), r in pairs.items():
                self.assertTrue(CM.too_high(r["customs"], r["seller"], r["buyer"]), (y, g, o, d))
                for side in ("seller", "buyer"):
                    codes = r[side + "_codes"]
                    self.assertTrue(codes and all(c in F.GROUP_OF_SIX or c in CM.CODES[g] for c in codes), (g, o, d))
                    self.assertEqual({F.GROUP_OF_SIX.get(c, g) for c in codes}, {g})
                    self.assertLessEqual(sum(codes.values()), r[side] * 1.001 + 0.01, (g, o, d))

    def test_the_findings_are_those_of_the_cache_and_of_the_customs_file(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            found = json.loads(json.dumps(K.k16(T.real(), T.load(T.DATA, "freight", "lanes", "coal.json")["y"])))
        self.assertEqual(sorted(found, key=K.order_key), sorted(self.checks, key=K.order_key))
        self.assertNotIn("is not the one that was compared", out.getvalue(), "the customs file has changed: make the cache again (fetch_comtrade_mirror.py --from-file)")
        qa = T.read(ROOT, "pipeline", "commodities", "QA.md")
        for r in self.checks:
            self.assertIn(f"- {r['level']}: {r['text']}", qa)
            self.assertGreaterEqual(r["excess"], CM.PAIR_KT / 1e3)

    def test_the_methodology_gives_the_figures_of_the_files(self):
        b = self.cache["years"].get("2024")
        if not b or "- **One cargo under two customs codes (check K16).**" not in T.read(ROOT, "METHODOLOGY.md"):
            self.fail("the paragraph on check K16 is not in METHODOLOGY.md")
        text = " ".join(T.read(ROOT, "METHODOLOGY.md").split("- **One cargo under two customs codes (check K16).**")[1].split("- **Pipeline gas tonnage**")[0].split())
        one, more = b["control"]["oneCode"], b["control"]["severalCodes"]
        self.assertIn(f"{one[0] + more[0]:,} pairs are declared by both sides in tonnes", text)
        self.assertIn(f"Of the {one[0]:,} pairs of the cargoes that hold a single code of 1992, none is the sum of its two declarations. Of the {more[0]:,} pairs of the cargoes that hold "
                      f"several, {more[1]} are.", text)
        found = [r for r in self.checks if r["year"] == 2024]
        flags = [r for r in found if r["level"] == "flag"]
        self.assertIn(f"{len(found)} pairs, listed in `pipeline/commodities/QA.md`", text)
        self.assertIn(f"{sum(r['sum'] for r in found)} of them are the sum of the two", text)
        by = collections.Counter()
        for r in flags:
            by[r["group"]] += r["excess"]
        first = by.most_common(6)
        self.assertEqual([g for g, _ in first], ["coal", "sulphur", "phosphate-rock", "wheat", "steel", "ferrous-scrap"])
        self.assertIn(f"{len(flags)} have two codes for their cause, and hold {sum(by.values()):.1f} Mt more than the larger of their two declarations: {first[0][1]:.1f} Mt of coal, "
                      f"{first[1][1]:.1f} of sulphur, {first[2][1]:.1f} of phosphate rock, {first[3][1]:.1f} of wheat, {first[4][1]:.1f} of steel, {first[5][1]:.1f} of ferrous scrap and "
                      f"{sum(by.values()) - sum(v for _, v in first):.1f} of the other cargoes", text)

    def test_the_first_case_and_the_level_of_the_others(self):
        of = {(r["group"], r["o"], r["d"]): r for r in self.checks if r["year"] == 2024}
        if not of:
            self.skipTest("the reading of 2024 is not in the cache any more")
        r = of[("coal", "AUS", "IND")]
        self.assertEqual((list(r["sellerCodes"]), list(r["buyerCodes"]), r["level"]), (["270112"], ["270119"], "flag"))
        by = collections.Counter(r["level"] for r in of.values())
        self.assertGreater(by["flag"], 20 * by["watch"], "nearly every pair has two codes for its cause")
        self.assertEqual({r["group"] for r in of.values() if r["level"] == "watch"}, {"refined-products"}, "one code of 1992, and another cause")


if __name__ == "__main__":
    unittest.main()
