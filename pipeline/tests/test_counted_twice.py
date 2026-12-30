"""Check K15 and the warning that rests on it: a cargo that a country probably declares twice to UN Comtrade (the case it was written for: Morocco's imports of sulphur and of
ammonia in 2024, and six cargoes that it exports). In order: the pattern and its limits, the codes read, the reduction of the answers to the tracked cache and the rules of the
reading by hand (on small answers made here), the check and the texts on a small customs file, the builders, then the real files: the findings against the cache, the figures of
the texts against the cache and against the two Moroccan publications, and the places of the warning. The site's side is in web/scripts/caveats.test.mjs. No test asks for
anything on the network.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_counted_twice.py"
"""
import collections
import contextlib
import copy
import glob
import io
import json
import os
import re
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
for sub in ("trade", "freight", "commodities", ""):
    sys.path.insert(0, os.path.join(ROOT, "pipeline", sub))

import pandas as pd  # noqa: E402

import caveats as CV  # noqa: E402
import checks as K  # noqa: E402
import clean as C  # noqa: E402
import comtrade_mirror as CM  # noqa: E402
import fetch_comtrade as FC  # noqa: E402
import fetch_comtrade_mirror as F  # noqa: E402
import hs_map as H  # noqa: E402
from common import fetch  # noqa: E402

DATA = os.path.join(ROOT, "data")
# the entry -> the side of Morocco's trade and the cargo
CASES = {"double-sulphur-mar": ("imports", "sulphur"), "double-ammonia-mar": ("imports", "ammonia"), "double-dap-mar": ("exports", "dap"),
         "double-monoammonium-phosphate-mar": ("exports", "monoammonium-phosphate"), "double-superphosphates-mar": ("exports", "superphosphates"),
         "double-phosphoric-acid-mar": ("exports", "phosphoric-acid"), "double-npk-two-nutrient-mar": ("exports", "npk-two-nutrient"), "double-sugar-mar": ("exports", "sugar")}


def read(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as f:
        return f.read()


def load(*parts):
    return json.loads(read(*parts))


# ------------------------------------------------------------------------------------------------ a small world, every figure made up
Y = 2031  # no publication of the statements file is about this year, and no reading is
NUM = {v: k for k, v in sorted(F.names().items(), reverse=True)}


def row(reporter, flow, partner, code, kt, customs="C00", usd=None, est=False):
    """A row of an answer of UN Comtrade; ``partner`` None is the World; ``kt`` None a row without a weight."""
    return {"period": str(Y), "reporterCode": NUM[reporter], "flowCode": flow, "partnerCode": 0 if partner is None else NUM[partner], "partner2Code": 0, "motCode": 0,
            "cmdCode": code, "customsCode": customs, "netWgt": None if kt is None else kt * 1e6, "isNetWgtEstimated": est, "primaryValue": (kt or 1) if usd is None else usd}


def doc(rows):
    return {"count": len(rows), "data": rows, "error": ""}


# Morocco declares 1,000 kt of sulphur, 500 kt under each of two procedures: Kazakhstan 600 (it declares 300), Saudi Arabia 300 (150), the United Arab Emirates 100 (UN Comtrade
# has no data of it). It exports 1,200 kt of DAP, 600 under each of two procedures: to Bangladesh 800 (no data either), India 300 (160) and Argentina 100 (60). A tonne of each
# is worth 100 dollars on both sides
MIRRORS = [row("MAR", "M", None, "2503", 1000), row("MAR", "M", "KAZ", "2503", 600), row("MAR", "M", "SAU", "2503", 300), row("MAR", "M", "ARE", "2503", 100),
           row("KAZ", "X", "MAR", "2503", 300, usd=30e6), row("SAU", "X", "MAR", "2503", 150, usd=15e6),
           row("MAR", "X", None, "310530", 1200), row("MAR", "X", "BGD", "310530", 800), row("MAR", "X", "IND", "310530", 300), row("MAR", "X", "ARG", "310530", 100),
           row("IND", "M", "MAR", "310530", 160, usd=16e6), row("ARG", "M", "MAR", "310530", 60, usd=6e6),
           # Brazil declares 900 kt of potash, 800 of them on pairs that the sellers declare at 400: far apart, and no breakdown by procedure
           row("BRA", "M", None, "310420", 900), row("BRA", "M", "CAN", "310420", 800), row("BRA", "M", "LAO", "310420", 100), row("CAN", "X", "BRA", "310420", 400),
           # India's wheat rises too, and the two sides agree
           row("IND", "M", None, "1001", 700), row("IND", "M", "AUS", "1001", 700), row("AUS", "X", "IND", "1001", 690),
           # Hungary: 200 kt outside the Union (C03) and 198 kt to its members, for which no procedure is named (C20); the buyers declare half
           row("HUN", "X", None, "2710", 398), row("HUN", "X", "AUT", "2710", 398), row("AUT", "M", "HUN", "2710", 199)]
PROCEDURES = {"M": [row("MAR", "M", None, "2503", 1000, usd=99e6), row("MAR", "M", None, "2503", 500, "C01", usd=50e6), row("MAR", "M", None, "2503", 500, "C06", usd=49e6)],
              "X": [row("HUN", "X", None, "2710", 398), row("HUN", "X", None, "2710", 200, "C03"), row("HUN", "X", None, "2710", 198, "C20"),
                    row("MAR", "X", None, "310530", 1200, usd=118e6), row("MAR", "X", None, "310530", 600, "C03", usd=60e6), row("MAR", "X", None, "310530", 600, "C06", usd=58e6)]}
DETAIL = {"M": [row("MAR", "M", p, "2503", v, c, usd=v * 1e5) for p, kt in ((None, 1000), ("KAZ", 600), ("SAU", 300), ("ARE", 100)) for c, v in (("C00", kt), ("C01", kt / 2), ("C06", kt / 2))],
          "X": [row("MAR", "X", p, "310530", v, c, usd=v * 1e5) for p, kt in ((None, 1200), ("BGD", 800), ("IND", 300), ("ARG", 100)) for c, v in (("C00", kt), ("C03", kt / 2), ("C06", kt / 2))]}
# what the partners declare with Morocco under the headings of the six-digit codes read: India its DAP alone, and Argentina other goods of the heading as well, under their code
HEADS = [row("IND", "M", "MAR", "3105", 160, usd=16e6), row("IND", "M", "MAR", "310530", 160, usd=16e6), row("ARG", "M", "MAR", "3105", 80, usd=9e6),
         row("ARG", "M", "MAR", "310530", 60, usd=6e6), row("ARG", "M", "MAR", "310540", 20, usd=3e6)]
# the value of all goods, by procedure
GOODS = [row("MAR", f, None, "TOTAL", None, c, usd=v * 1e6) for f, of in (("M", {"C00": 900, "C01": 700, "C06": 200}), ("X", {"C00": 750, "C03": 400, "C06": 350})) for c, v in of.items()]
# the wheat again, under the six-digit codes that check K16 reads (its own small world is in test_two_codes.py)
SIX = [row("IND", "M", None, "100199", 700), row("IND", "M", "AUS", "100199", 700), row("AUS", "X", "IND", "100199", 690)]
READ = {"MAR": {"imports": ("sulphur",), "exports": ("dap",)}}
THERE = ("MAR", "HUN", "KAZ", "SAU", "BRA", "CAN", "IND", "AUS", "AUT", "ARG")  # the countries of which UN Comtrade has data for the year


def answers(mirrors=MIRRORS, procedures=PROCEDURES, detail=DETAIL, heads=HEADS, there=THERE, six=SIX):
    """The answers of a reading by their names, as they would stand on disk."""
    out = {f"availability_{Y}": doc([{"reporterCode": NUM[c], "isExtendedCustomsCode": c in ("MAR", "HUN"), "firstReleased": f"{Y + 1}-02-03T00:00:00"} for c in there]
                                    + [{"reporterCode": 97, "isExtendedCustomsCode": True}]),  # the European Union as one reporter
           f"headings_{Y}_MAR": doc(heads), f"total_{Y}_MAR": doc(GOODS), f"codes_{Y}": doc(six)}
    for i, codes in enumerate(F.BATCHES, 1):
        out[f"mirror_{Y}_{i:02d}"] = doc([r for r in mirrors if r["cmdCode"] in codes])
    for flow, rows in procedures.items():
        out[f"procedures_{Y}_{flow}"] = doc(rows)
    for flow, rows in detail.items():
        out[f"detail_{Y}_MAR_{flow}"] = doc(rows)
    return out


def customs(rows=None):
    """The customs file of the small world. Sulphur: Kazakhstan as it declares itself, the United Arab Emirates as Morocco declares it, Saudi Arabia with both declarations
    added. DAP: Bangladesh as Morocco declares it, India between the two declarations, Argentina as it declares itself."""
    rows = rows or [(Y - 1, "sulphur", "KAZ", "MAR", 300), (Y - 1, "sulphur", "SAU", "MAR", 150), (Y - 1, "sulphur", "ARE", "MAR", 50),
                    (Y, "sulphur", "KAZ", "MAR", 300), (Y, "sulphur", "SAU", "MAR", 450), (Y, "sulphur", "ARE", "MAR", 100),
                    (Y - 1, "potash", "CAN", "BRA", 300), (Y, "potash", "CAN", "BRA", 800), (Y, "potash", "LAO", "BRA", 100),
                    (Y - 1, "wheat", "AUS", "IND", 100), (Y, "wheat", "AUS", "IND", 695),
                    (Y - 1, "refined-products", "HUN", "AUT", 100), (Y, "refined-products", "HUN", "AUT", 398),
                    (Y - 1, "dap", "MAR", "BGD", 300), (Y - 1, "dap", "MAR", "IND", 150), (Y - 1, "dap", "MAR", "ARG", 50),
                    (Y, "dap", "MAR", "BGD", 800), (Y, "dap", "MAR", "IND", 210), (Y, "dap", "MAR", "ARG", 60)]
    return pd.DataFrame([{"year": y, "group": g, "o": o, "d": d, "t": kt * 1e3} for y, g, o, d, kt in rows])


def block(df=None, **kw):
    a = answers(**kw)
    with mock.patch.dict(CM.REVIEWED, READ, clear=True):
        return F.reduce_year(Y, a.__getitem__, customs() if df is None else df, f"{Y + 1}-03-04")


def mirror(b=None):
    return {"years": {str(Y): b or block()}}


def k15(b=None, df=None, year=Y):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        found = K.k15(customs() if df is None else df, year, mirror(b))
    return found, out.getvalue()


# ------------------------------------------------------------------------------------------------ the pattern
class ThePattern(unittest.TestCase):
    def test_a_cargo_rises_by_half_and_by_the_floor(self):
        rows = lambda before, now: customs([(Y - 1, "sulphur", "KAZ", "MAR", before), (Y, "sulphur", "KAZ", "MAR", now)])  # noqa: E731
        key = ("imports", "MAR", "sulphur")
        self.assertIn(key, CM.rises(rows(200, 300), Y))
        self.assertEqual(CM.rises(rows(200, 300), Y)[key], (200.0, 300.0))
        self.assertNotIn(key, CM.rises(rows(210, 310), Y), "less than half as much again")
        self.assertNotIn(key, CM.rises(rows(100, 199), Y), "under the floor")
        self.assertIn(("exports", "KAZ", "sulphur"), CM.rises(rows(200, 300), Y), "the seller's side is compared too")
        self.assertIn(key, CM.rises(customs([(Y, "sulphur", "KAZ", "MAR", 100)]), Y), "a cargo with nothing the year before")

    def test_two_procedures_hold_the_same_tonnes(self):
        self.assertEqual(CM.same_tonnes({"C06": 8283.8, "C01": 8290.0}), ("C01", "C06"))
        self.assertEqual(CM.same_tonnes({"C01": 100.0, "C06": 95.0}), ("C01", "C06"))
        self.assertIsNone(CM.same_tonnes({"C01": 100.0, "C06": 94.0}), "further apart than the limit")
        self.assertIsNone(CM.same_tonnes({"C01": 49.0, "C06": 49.0}), "too small to say anything")
        self.assertIsNone(CM.same_tonnes({"C03": 1034.0, "C20": 995.0}), "C20 names no procedure: a member of the Union has its trade with the others there")
        self.assertIsNone(CM.same_tonnes({"C01": 100.0}))
        self.assertIsNone(CM.same_tonnes(None))

    def test_the_ratio_needs_both_sides(self):
        self.assertEqual(CM.ratio_of(900.0, 450.0), 2.0)
        for own, partners in ((900.0, None), (None, 450.0), (900.0, 0.0)):
            self.assertIsNone(CM.ratio_of(own, partners))

    def test_the_band_holds_twice(self):
        self.assertLess(CM.RATIO_MIN, 2)
        self.assertGreater(CM.RATIO_MAX, 2)


# ------------------------------------------------------------------------------------------------ the codes read
class TheCodes(unittest.TestCase):
    def test_every_group_with_lanes_is_read_or_named_with_the_reason(self):
        lanes = {f[:-5] for f in os.listdir(os.path.join(DATA, "freight", "lanes")) if f.endswith(".json") and f != "index.json"}
        self.assertEqual(set(CM.CODES) | set(CM.NOT_READ), lanes)
        self.assertEqual(set(CM.CODES) & set(CM.NOT_READ), set())
        self.assertTrue(all(CM.NOT_READ.values()))

    def test_a_group_is_read_under_the_codes_of_the_atlas(self):
        # each code of the 1992 edition that makes the group is under a code that is read; two of them were split by the later editions
        split = {"810510": ["810520", "810530"], "230640": ["230641", "230649"]}
        for g, codes in CM.CODES.items():
            for h in H.HS[g]:
                if h.endswith("*"):  # steel: a chapter less some headings
                    read = {str(x) for x in range(7201, 7230)} - set(H.STEEL_EXCLUDE)
                    self.assertEqual(set(codes), read, g)
                    continue
                self.assertTrue(any(h.startswith(c) for c in codes) or set(split.get(h, ["?"])) <= set(codes), (g, h))

    def test_each_code_is_asked_once_and_none_is_left_out(self):
        asked = [c for codes in F.BATCHES for c in codes]
        self.assertEqual(len(asked), len(set(asked)))
        self.assertEqual(set(asked), {c for cs in CM.CODES.values() for c in cs})
        self.assertEqual(len(F.GROUP_OF), len(asked), "no code belongs to two groups")

    def test_the_reviewed_cargoes_have_their_warnings(self):
        self.assertEqual({f"double-{g}-{c.lower()}": (side, g) for side, c, g in CM.reviewed()}, CASES)
        # an export has the country as its origin and an import as its destination, and no entry has both
        self.assertEqual({r[0]: r[2:5] for r in CV.REGISTRY if r[1] == "counted-twice"},
                         {cid: (g, "MAR" if side == "exports" else None, "MAR" if side == "imports" else None) for cid, (side, g) in CASES.items()})


# ------------------------------------------------------------------------------------------------ the answers and the cache
class TheReduction(unittest.TestCase):
    def rows(self, d, **kw):
        return F.rows_of(d, Y, ("M", "X"), {"2503"}, **kw)

    def test_an_answer_that_is_not_what_was_asked_is_refused(self):
        good = row("MAR", "M", "KAZ", "2503", 600)
        self.assertEqual(self.rows(doc([good])), [good])
        self.assertEqual(self.rows(doc([row("MAR", "M", "KAZ", "2709", 1)])), [], "a code that no group asks here")
        for name, bad in {"an error": {**doc([good]), "error": "x"}, "a count": {**doc([good]), "count": 2}, "a year": doc([{**good, "period": "2020"}]),
                          "a flow": doc([{**good, "flowCode": "RX"}]), "a second partner": doc([{**good, "partner2Code": 4}]), "a mode": doc([{**good, "motCode": 1}]),
                          "a list": [good], "no rows": {"count": 0, "error": ""}}.items():
            with self.subTest(name), self.assertRaises(FC.Shape):
                self.rows(bad)
        with self.assertRaises(FC.Shape):
            self.rows(doc([good]), reporters={NUM["HUN"]})
        with mock.patch.object(FC, "MAX_RECORDS", 1), self.assertRaises(FC.Shape):
            self.rows(doc([good]))
        with self.assertRaises(FC.Shape):
            F.declarations([good, good], F.names(), {})
        with self.assertRaises(FC.Shape):
            F.declarations([{**good, "customsCode": "C01"}], F.names(), {})

    def test_the_rising_cargoes_are_compared_pair_by_pair(self):
        b = block()
        self.assertEqual(b["rising"], {"imports": 5, "exports": 6})
        cs = CM.cases(b)
        self.assertEqual({k: cs[("imports", "MAR", "sulphur")][k] for k in ("declared", "own", "partners", "pairs", "procedures")},
                         {"declared": 1000.0, "own": 900.0, "partners": 450.0, "pairs": 2, "procedures": {"C01": 500.0, "C06": 500.0}})
        self.assertEqual(cs[("imports", "BRA", "potash")]["pairs"], 1)
        self.assertIsNone(cs[("imports", "BRA", "potash")]["procedures"])
        self.assertEqual(cs[("exports", "HUN", "refined-products")]["procedures"], {"C03": 200.0, "C20": 198.0})
        self.assertEqual((b["reporters"], b["withProcedures"], b["firstReleased"], b["read"]), (len(THERE), 2, {"MAR": f"{Y + 1}-02-03"}, f"{Y + 1}-03-04"),
                         "the European Union as one reporter is not a country")
        self.assertEqual(b["detail"]["MAR"]["imports"]["sulphur"],
                         [["KAZ", 600.0, {"C01": 300.0, "C06": 300.0}, {"C01": 30.0, "C06": 30.0}, 300.0, False, 30.0, None],
                          ["SAU", 300.0, {"C01": 150.0, "C06": 150.0}, {"C01": 15.0, "C06": 15.0}, 150.0, False, 15.0, None],
                          ["ARE", 100.0, {"C01": 50.0, "C06": 50.0}, {"C01": 5.0, "C06": 5.0}, None, False, None, None]])
        # what a country exports is compared with what its buyers declare
        self.assertEqual({k: cs[("exports", "MAR", "dap")][k] for k in ("declared", "own", "partners", "pairs", "procedures")},
                         {"declared": 1200.0, "own": 400.0, "partners": 220.0, "pairs": 2, "procedures": {"C03": 600.0, "C06": 600.0}})
        self.assertEqual(CM.partners_of(b, "exports", "MAR", "dap")["IND"],
                         {"partner": "IND", "declared": 300.0, "procedures": {"C03": 150.0, "C06": 150.0}, "usd": {"C03": 15.0, "C06": 15.0}, "theirs": 160.0, "theirs_estimated": False,
                          "theirs_usd": 16.0, "theirs_heading": None})
        self.assertEqual(CM.partners_of(b, "imports", "MAR", "dap"), {}, "the other side was not read")
        self.assertEqual((CM.values_of(b, "exports", "MAR", "dap"), CM.values_of(b, "imports", "MAR", "sulphur"), CM.values_of(b, "exports", "MAR", "sugar")),
                         ({"C03": 60.0, "C06": 58.0}, {"C01": 50.0, "C06": 49.0}, {}), "million USD, in the order of the tonnages")
        self.assertEqual((CM.goods_of(b, "MAR"), CM.goods_of(b, "HUN")), ({"imports": {"C00": 900.0, "C01": 700.0, "C06": 200.0}, "exports": {"C00": 750.0, "C03": 400.0, "C06": 350.0}}, {}))

    def test_a_partner_that_declares_no_tonnage_is_one_of_three_cases(self):
        def theirs(mirrors=(), heads=(), there=THERE):
            """What the cache has of Bangladesh, whose tonnage Morocco declares at 800 kt."""
            r = CM.partners_of(block(mirrors=[*MIRRORS, *mirrors], heads=[*HEADS, *heads], there=there), "exports", "MAR", "dap")["BGD"]
            return r["theirs"], r["theirs_usd"], r["theirs_heading"]
        with_bgd = (*THERE, "BGD")
        self.assertEqual(theirs(), (None, None, None), "UN Comtrade has no data of it for the year")
        self.assertEqual(theirs(there=with_bgd), (None, 0.0, None), "its data of the year have none of the cargo")
        value = [row("BGD", "M", "MAR", "310530", None, usd=74e6)]
        self.assertEqual(theirs(value, there=with_bgd), (None, 74.0, None), "a value with no weight")
        # a value under the heading and none of its six-digit codes: the cargo may be in it, and the sentence names the heading
        heading = row("BGD", "M", "MAR", "3105", None, usd=17e6)
        self.assertEqual(theirs(heads=[heading], there=with_bgd), (None, 17.0, "3105"))
        self.assertEqual(theirs(heads=[heading, row("BGD", "M", "MAR", "310540", None, usd=17e6)], there=with_bgd), (None, 0.0, None), "all of it is another cargo of the heading")
        self.assertEqual(theirs(heads=[heading, row("BGD", "M", "MAR", "310540", None, usd=12e6)], there=with_bgd), (None, 5.0, "3105"), "what no six-digit code of the heading holds")

    def test_the_other_pairs_of_a_partner_that_the_customs_file_holds_above_both_declarations(self):
        # Saudi Arabia sells 500 kt to China in the customs file, 200 in its own declaration and 300 in China's; to India nobody but India declares a tonnage
        more = [row("SAU", "X", None, "2503", 350), row("SAU", "X", "CHN", "2503", 200), row("CHN", "M", "SAU", "2503", 300), row("IND", "M", "SAU", "2503", 100)]
        df = pd.concat([customs(), customs([(Y, "sulphur", "SAU", "CHN", 500), (Y, "sulphur", "SAU", "IND", 400)])])

        def read(kt):
            df.loc[df["d"] == "CHN", "t"] = kt * 1e3
            return CM.others_of(block(mirrors=[*MIRRORS, *more], df=df), "imports", "MAR", "sulphur")
        self.assertEqual(read(500), {"SAU": {"declared": 350.0, "pairs": [["CHN", 200.0, 300.0]]}})
        self.assertEqual((read(389), read(399)), ({}, {}), "under 1.3 times the larger declaration; under 100 kt more than it")
        self.assertEqual(CM.others_of(block(), "imports", "MAR", "sulphur"), {})
        # the text of the table of the sellers says so, and what is left of its exports without the excess to Morocco when that is still well above its own declaration
        df.loc[df["d"] == "CHN", "t"] = 5e5
        b = block(mirrors=[*MIRRORS, *more], df=df)
        text = CV._counted_twice("imports", "MAR", "sulphur")(CV.Ctx(df, k15(b, df)[0], Y, None))["partners"]
        self.assertTrue(text.endswith(" Saudi Arabia's sales to China are probably too high here too; without the excess to Morocco its exports would still be about 1.1 Mt, against 0.35 Mt "
                                      "in its own declaration to UN Comtrade."), text)
        near = [r for r in more if r["partnerCode"]] + [row("SAU", "X", None, "2503", 1000)]
        b = block(mirrors=[*MIRRORS, *near], df=df)
        text = CV._counted_twice("imports", "MAR", "sulphur")(CV.Ctx(df, k15(b, df)[0], Y, None))["partners"]
        self.assertTrue(text.endswith(" Saudi Arabia's sales to China are probably too high here too."), text)
        # a seller whose total has no weight, nor most of what its pairs are worth, has no total to compare with: its pairs are listed all the same
        bare = [r for r in more if r["partnerCode"]] + [row("SAU", "X", None, "2503", None, usd=65e6), row("SAU", "X", "BRA", "2503", None, usd=30e6)]
        b = block(mirrors=[*MIRRORS, *bare], df=df)
        self.assertEqual(CM.others_of(b, "imports", "MAR", "sulphur"), {"SAU": {"declared": None, "pairs": [["CHN", 200.0, 300.0]]}})
        text = CV._counted_twice("imports", "MAR", "sulphur")(CV.Ctx(df, k15(b, df)[0], Y, None))["partners"]
        self.assertTrue(text.endswith(" Saudi Arabia's sales to China are probably too high here too."), text)

    def test_a_weight_that_un_comtrade_estimated_is_marked(self):
        b = block(mirrors=[row("IND", "M", "MAR", "310530", 160, est=True) if (r["reporterCode"], r["cmdCode"]) == (NUM["IND"], "310530") else r for r in MIRRORS])
        self.assertEqual([(x["theirs"], x["theirs_estimated"]) for x in CM.partners_of(b, "exports", "MAR", "dap").values()], [(None, False), (160.0, True), (60.0, False)])

    def test_a_cargo_that_stands_twice_under_two_procedures_is_a_case_even_when_it_does_not_rise(self):
        extra = {"M": PROCEDURES["M"] + [row("MAR", "M", None, "1701", 300), row("MAR", "M", None, "1701", 150, "C01"), row("MAR", "M", None, "1701", 150, "C06")], "X": PROCEDURES["X"]}
        self.assertIn(("imports", "MAR", "sugar"), CM.cases(block(procedures=extra)))
        self.assertNotIn(("imports", "MAR", "sugar"), CM.cases(block()))

    def test_a_declaration_without_weights_is_not_compared(self):
        # a twentieth of the value may stand in rows without a weight, no more
        few, many = [100.0, 95.0, 5.0, False], [100.0, 94.0, 6.0, False]
        self.assertEqual(F.weight(few), 100.0)
        self.assertIsNone(F.weight(many))
        self.assertIsNone(F.weight(None))
        # the total of a country without a weight is the sum of its partners
        self.assertEqual(F.total_of({"W00": [0.0, 0.0, 10.0, False], "KAZ": [60.0, 6.0, 0.0, False], "SAU": [40.0, 4.0, 0.0, False]}), 100.0)
        # the parts are kept only when they are the total
        whole = {"C00": [100.0, 1.0, 0.0, False], "C01": [50.0, 1.0, 0.0, False], "C06": [50.0, 1.0, 0.0, False]}
        self.assertIsNotNone(F.parts_of(whole))
        self.assertIsNone(F.parts_of({**whole, "C06": [40.0, 1.0, 0.0, False]}))
        self.assertIsNone(F.parts_of(whole, declared=90.0))
        self.assertIsNone(F.parts_of({"C00": [100.0, 1.0, 0.0, False]}))

    def test_the_cache_is_written_as_it_is_read_and_a_new_year_leaves_the_others(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "c.json")
            F.write(Y, block(), path)
            first = read(path)
            F.write(Y + 1, block(), path)
            both = load(path)
            self.assertEqual(sorted(both["years"]), [str(Y), str(Y + 1)])
            self.assertEqual(both["years"][str(Y)], json.loads(first)["years"][str(Y)])
            self.assertEqual(CM.load(path)["years"].keys(), both["years"].keys(), "the reader does not keep the file it read before")
        real = read(CM.CACHE_FILE)
        self.assertEqual(F.text_of(json.loads(real)), real)


# ------------------------------------------------------------------------------------------------ the reading by hand
class Resp:
    status_code = 200

    def __init__(self, d):
        self.d = d

    def json(self):
        return self.d

    def close(self):
        pass


class TheReadingIsByHand(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.raw, self.cache, self.calls = os.path.join(self.tmp.name, "raw"), os.path.join(self.tmp.name, "c.json"), []

    def main(self, argv, script=None, env=None):
        every = answers()

        def request(url, **kw):
            self.calls.append((url, kw))
            if script:
                return script(len(self.calls))
            p = dict(kw["params"])
            for name, asked, params in F.plan(Y, every[f"availability_{Y}"]["data"]):
                if (asked, params) == (url, kw["params"]):
                    return Resp(every[name])
            raise AssertionError(p)
        out = io.StringIO()
        with mock.patch.object(fetch, "request", request), mock.patch.object(F, "customs_file", customs), mock.patch.dict(CM.REVIEWED, READ, clear=True), \
                mock.patch.dict(os.environ, {}, clear=False), contextlib.redirect_stdout(out):
            os.environ.pop("GITHUB_ACTIONS", None)
            os.environ.update(env or {})
            rc = F.main(argv + ["--year", str(Y), "--raw", self.raw, "--cache", self.cache])
        return rc, out.getvalue()

    def test_it_asks_for_nothing_without_by_hand_on_github_or_for_a_plan(self):
        for argv, env, code in ([], None, 2), (["--by-hand"], {"GITHUB_ACTIONS": "true"}, 2), (["--dry-run"], {"GITHUB_ACTIONS": "true"}, 2), (["--dry-run"], None, 0), \
                (["--by-hand", "--max-requests", str(FC.MAX_REQUESTS + 1)], None, 2), (["--by-hand", "--max-requests", "0"], None, 2):
            with self.subTest(argv):
                rc, out = self.main(argv, env=env)
                self.assertEqual((rc, self.calls), (code, []), out)
        self.assertFalse(os.path.exists(self.cache))
        self.assertFalse(os.path.exists(self.raw))

    def test_a_whole_reading_fits_in_a_sitting_and_an_answer_on_disk_is_not_asked_again(self):
        steps = F.plan(Y, answers()[f"availability_{Y}"]["data"])
        self.assertLess(len(steps), FC.MAX_REQUESTS)
        rc, out = self.main(["--by-hand", "--max-requests", "5"])
        self.assertEqual((rc, len(self.calls)), (1, 5), out)
        self.assertIn("the 5 requests of the sitting are made", out)
        self.assertFalse(os.path.exists(self.cache), "nothing is written before the reading is whole")
        rc, out = self.main(["--by-hand"])
        self.assertEqual((rc, len(self.calls)), (0, len(steps)), out)
        self.assertEqual(len({json.dumps(kw["params"]) for _, kw in self.calls}), len(steps), "each request is made once")
        for url, kw in self.calls:
            self.assertGreaterEqual(kw["min_interval"], 10.0)
            self.assertEqual((kw["attempts"], set(kw)), (1, {"params", "attempts", "min_interval", "timeout"}), "no header is passed")
        written = load(self.cache)
        self.assertEqual(written["credit"], "Source: UN Comtrade.")
        # the same cache from the answers on disk, with no request
        n, first = len(self.calls), read(self.cache)
        rc, out = self.main(["--from-file", self.raw, "--read-date", written["years"][str(Y)]["read"]])
        self.assertEqual((rc, len(self.calls), read(self.cache)), (0, n, first))

    def test_an_answer_that_cannot_be_used_is_not_written(self):
        # a saved answer is never asked again: one that is an error, or that is not whole, would stay
        good = answers()[f"availability_{Y}"]
        for name, bad in {"an error": {"count": 0, "data": [], "error": "the service is busy"}, "a count": {**good, "count": 3}, "no object": ["x"], "no rows": {"count": 0, "error": ""}}.items():
            for at in (1, 3):  # the first answer of the sitting, and a later one
                with self.subTest(name, at=at), tempfile.TemporaryDirectory() as tmp:
                    self.calls.clear()
                    self.raw = os.path.join(tmp, "raw")
                    rc, out = self.main(["--by-hand"], script=lambda n: Resp(bad if n == at else good if n == 1 else doc([])))
                    self.assertEqual((rc, len(self.calls)), (1, at), out)
                    self.assertIn("it is not written, and nothing more is asked", out)
                    self.assertEqual(len([f for f in os.listdir(self.raw) if not f.startswith("_")]), at - 1, "the answers before it stay")
                    self.assertFalse(os.path.exists(self.cache))

    def test_a_refusal_ends_the_sitting_at_once(self):
        for status in sorted(FC.REFUSED):
            with self.subTest(status):
                self.calls.clear()

                def refuse(n):
                    raise fetch.FetchError(f"HTTP {status} for comtradeapi.un.org/data/v1/getDa/C/A/HS")
                rc, out = self.main(["--by-hand"], script=refuse)
                self.assertEqual((rc, len(self.calls)), (1, 1), out)
                self.assertIn("stopped:", out)
        self.calls.clear()
        rc, out = self.main(["--by-hand"], script=lambda n: Resp({"statusCode": 429, "message": "x"}))
        self.assertEqual((rc, len(self.calls)), (1, 1), "a refusal inside an answer of status 200")

    def test_the_script_holds_no_key_and_asks_only_through_the_helper(self):
        with open(F.__file__, encoding="utf-8") as f:
            src = f.read()
        self.assertEqual(re.findall(r"os\.environ\.get\(\"([A-Z_]+)\"", src), ["GITHUB_ACTIONS"])
        self.assertEqual(len(re.findall(r"os\.environ|getenv", src)), 1)
        self.assertNotRegex(src, r"headers\s*=|(?i:authorization|bearer)")
        for other in ("urllib.request", "urlopen(", "requests.get(", "requests.Session(", "http.client", "socket."):
            self.assertNotIn(other, src)


# ------------------------------------------------------------------------------------------------ the check
class TheCheck(unittest.TestCase):
    def test_what_fires_and_at_which_level(self):
        found, said = k15()
        # Hungary's two procedures hold the same tonnes too, and one of them is C20, which names none: the two declarations are far apart, and no more is said
        self.assertEqual({(r["side"], r["country"], r["group"]): r["level"] for r in found},
                         {("imports", "MAR", "sulphur"): "flag", ("exports", "MAR", "dap"): "flag", ("imports", "BRA", "potash"): "watch", ("exports", "HUN", "refined-products"): "watch"})
        self.assertEqual(said, "")
        r = next(x for x in found if x["group"] == "sulphur")
        self.assertEqual((r["value"], r["before"], r["declared"], r["own"], r["reference"], r["pairs"], r["ratio"], r["cover"]), (0.85, 0.5, 1.0, 0.9, 0.45, 2, 2.0, 0.9))
        self.assertEqual(r["procedures"], {"C01": 0.5, "C06": 0.5})
        self.assertEqual(r["partners"]["KAZ"], {"declared": 0.6, "procedures": {"C01": 0.3, "C06": 0.3}, "usd": {"C01": 0.03, "C06": 0.03}, "theirs": 0.3, "theirsUsd": 0.03})
        self.assertEqual((r["partners"]["ARE"]["theirs"], r["partners"]["ARE"]["theirsUsd"]), (None, None))
        self.assertNotIn("others", r)
        self.assertEqual(r["values"], {"C01": 0.05, "C06": 0.049})
        self.assertIn("probably counted twice", r["text"])
        x = next(x for x in found if x["group"] == "dap")
        self.assertEqual((x["value"], x["before"], x["declared"], x["own"], x["reference"], x["pairs"], x["procedures"]), (1.07, 0.5, 1.2, 0.4, 0.22, 2, {"C03": 0.6, "C06": 0.6}))
        self.assertEqual(x["partners"]["IND"], {"declared": 0.3, "procedures": {"C03": 0.15, "C06": 0.15}, "usd": {"C03": 0.015, "C06": 0.015}, "theirs": 0.16, "theirsUsd": 0.016})
        for w in found:
            if w["level"] == "watch":
                self.assertNotIn("twice", w["text"], "two declarations far apart do not prove a double count")
                self.assertNotIn("procedures", w)
                self.assertNotIn("partners", w)
                self.assertNotIn("values", w)

    def test_what_does_not_fire(self):
        def one(change, key=("imports", "BRA", "potash"), df=None):
            b = copy.deepcopy(block())
            for r in b["cases"]:
                if tuple(r[:3]) == key:
                    r[:] = list({**dict(zip(b["columns"], r)), **change}.values())
            return [r for r in k15(b, df)[0] if (r["side"], r["country"], r["group"]) == key]
        self.assertTrue(one({}))
        self.assertFalse(one({"partners": 800 / 1.5}), "under the band")
        self.assertFalse(one({"partners": 800 / 2.7}), "above the band: another reason than a second count")
        self.assertFalse(one({"declared": 2500.0}), "the pairs that both sides declare hold too little of the total")
        self.assertFalse(one({"partners": None}), "no pair that both sides declare")
        flat = customs([(Y - 1, "potash", "CAN", "BRA", 800), (Y, "potash", "CAN", "BRA", 800)])
        self.assertFalse(one({}, df=flat), "no rise")
        self.assertTrue(one({"procedures": {"C01": 450.0, "C06": 450.0}}, df=flat), "two procedures with the same tonnes need no rise")
        self.assertTrue(one({"procedures": {"C01": 450.0, "C06": 450.0}, "partners": 800 / 2.7}, df=flat), "nor the upper end of the band")
        self.assertFalse(one({"procedures": {"C01": 450.0, "C06": 450.0}, "partners": 800.0}, df=flat), "but the partners must declare less")

    def test_a_year_without_a_reading_and_a_cargo_that_is_not_in_it_are_said(self):
        found, said = k15(year=Y + 1)
        self.assertIn(f"no reading of UN Comtrade for {Y + 1}", said)
        self.assertEqual(len(found), 4, "the findings of the year read stay")
        more = pd.concat([customs(), customs([(Y, "corn", "USA", "MEX", 900)])])
        found, said = k15(df=more)
        self.assertIn("2 cargoes rise", said)
        self.assertIn("imports MEX corn", said)
        self.assertEqual(len(found), 4)

    def test_the_run_of_the_checks_goes_on_without_the_cache(self):
        with mock.patch.object(CM, "CACHE_FILE", "/nowhere/c.json"), mock.patch.object(CM, "load", side_effect=FileNotFoundError("x")), contextlib.redirect_stdout(io.StringIO()):
            ran = []
            found = K.run(SMALL(), Y, raw="/nowhere", ran=ran)
        self.assertNotIn("K15", ran)
        self.assertEqual([r for r in found if r["check"] == "K15"], [])


def SMALL():
    """The small customs file with the columns that the other checks read."""
    df = customs()
    return df.assign(usd=df["t"] * 0.1, mode="sea", imputed=False, flag="", uv=100.0)


# ------------------------------------------------------------------------------------------------ the texts
SULPHUR = (
    f"Morocco's sulphur imports of {Y} are probably counted twice for 2 of its 3 sellers here: 0.85 Mt, against 0.50 Mt in {Y - 1} (CEPII BACI); counted once, 0.50 Mt in its "
    "declaration to UN Comtrade. On the 2 pairs that both sides declare, the sellers declare 0.45 Mt and Morocco 0.90 Mt: Kazakhstan 0.30 against 0.60 Mt, Saudi Arabia 0.15 against "
    f"0.30 Mt (source: UN Comtrade, read on 4 March {Y + 1}). Morocco's total in UN Comtrade, 1 Mt, is the sum of 0.50 Mt cleared for home use and 0.50 Mt in inward processing "
    "(goods to be processed and exported again): nearly the same tonnes from the same sellers. The atlas keeps the customs figures; in tonnes, those of Kazakhstan match its own "
    "declaration.")
DAP = (
    f"Morocco's DAP exports of {Y} are probably counted twice for 2 of its 3 buyers here: 1.07 Mt, against 0.50 Mt in {Y - 1} (CEPII BACI); counted once, 0.60 Mt in its declaration "
    "to UN Comtrade, which holds 1.2 Mt. On the 2 pairs that both sides declare, the buyers declare 0.22 Mt and Morocco 0.40 Mt (source: UN Comtrade, read on 4 March "
    f"{Y + 1}). Morocco's totals in UN Comtrade add two customs procedures, exports outright and exports after inward processing (made from imported goods), that hold nearly the same "
    "tonnes to the same buyers.")
READ_ON = f"In UN Comtrade (read on 4 March {Y + 1})"
# what two publications of a country give of the small world
SAID = {"oc": {"publisher": "Office des Changes", "who": "Morocco's exchange office", "report": Y + 1, "y": Y, "sulphur": {"v": 1100, "inward": 1099, "u": "million dirhams", "price": 2000},
               "exports": {"fertilisers": {"product": "fertilisers", "v": 700, "value": 100, "inward": 99}, "dap": {"product": "DAP", "v": 610, "value": 80, "inward": 80},
                           "sugar": {"product": "sugar", "v": 5, "value": 1, "inward": 1}}},
        "ocp": {"publisher": "OCP S.A.", "who": "the phosphate company", "report": Y + 1, "y": Y, "sulphur": {"v": 0.6, "approx": "about", "u": "Mt", "what": "imported"},
                "sales": {"dap": {"v": 620}, "sugar": {"v": 1}}}}


class TheTexts(unittest.TestCase):
    def entry(self, b=None, df=None, year=Y, national=CV._national, of=("imports", "sulphur")):
        df, (side, g) = customs() if df is None else df, of
        made = CV._counted_twice(side, "MAR", g, national)(CV.Ctx(df, k15(b, df)[0], year, None))
        return made and {**made, "o": "MAR" if side == "exports" else None, "d": "MAR" if side == "imports" else None}  # as `build` adds them

    def test_the_text_says_what_was_read_and_nothing_else(self):
        e = self.entry()
        self.assertEqual(e["text"], SULPHUR)
        self.assertEqual(e["short"], "The total holds Morocco's sulphur imports, probably counted twice: 0.85 Mt (CEPII BACI); counted once, 0.50 Mt (UN Comtrade)")
        self.assertEqual(e["partners"], f"Morocco's sulphur imports of {Y} are probably counted twice, so the exports of 2 of its 3 sellers here are too high (CEPII BACI). Against "
                                        "Morocco's declaration to UN Comtrade counted once, the excess is about 0.30 Mt for Saudi Arabia and 0.050 Mt for the United Arab Emirates. In "
                                        "tonnes, the sales of Kazakhstan to Morocco match its own declaration.")
        self.assertEqual((e["y"], e["sum"]), (Y, {"v": 0.85, "once": 0.5, "rank": [1, 1], "declared": 1.0, "own": 0.9, "theirs": 0.45, "n": 2, "read": f"{Y + 1}-03-04"}),
                         "the customs file made here has no value")

    def test_the_text_on_an_export_compares_it_with_what_the_buyers_declare(self):
        e = self.entry(of=("exports", "dap"))
        self.assertEqual(e["text"], DAP)
        self.assertEqual(e["short"], "The total holds Morocco's DAP exports, probably counted twice: 1.07 Mt (CEPII BACI); counted once, 0.60 Mt (UN Comtrade)")
        self.assertEqual(e["partners"], f"Morocco's DAP exports of {Y} are probably counted twice, so the imports of 2 of its 3 buyers here are too high (CEPII BACI). Against Morocco's "
                                        "declaration to UN Comtrade counted once, the excess is about 0.40 Mt for Bangladesh and 0.060 Mt for India. In tonnes, the purchases of Argentina "
                                        "from Morocco match its own declaration.")
        self.assertEqual(self.entry(df=SMALL(), of=("exports", "dap"))["sum"],
                         {"v": 1.07, "once": 0.6, "usd": 0.107, "usdOnce": 0.06, "rank": [1, 1], "declared": 1.2, "own": 0.4, "theirs": 0.22, "n": 2, "read": f"{Y + 1}-03-04"})
        # every clause that quotes UN Comtrade names it: a static page and a CSV file leave those out, and the first one is whole without them
        first, *others = re.split(r"; |\. (?=[A-Z])", e["text"])
        self.assertTrue(first.endswith("(CEPII BACI)") and "Comtrade" not in first, first)
        self.assertTrue(all("UN Comtrade" in x for x in others), others)

    def test_the_weights_that_un_comtrade_estimated_are_said_from_a_tenth_of_what_the_partners_declare(self):
        def made(*estimated):
            buyers = {NUM[c] for c in estimated}
            b = block(mirrors=[{**r, "isNetWgtEstimated": r["cmdCode"] == "310530" and r["reporterCode"] in buyers} for r in MIRRORS])
            return self.entry(b, of=("exports", "dap"))
        e = made("IND")  # 160 of the 220 kt that India and Argentina declare
        self.assertIn("the buyers declare 0.22 Mt (73% of it weights estimated by UN Comtrade) and Morocco 0.40 Mt (source: UN Comtrade", e["text"])
        self.assertEqual(e["sum"]["est"], 0.727)
        self.assertIn(" 73% of what the buyers declare of DAP are weights estimated by UN Comtrade.", CV.country_note({"a": {**e, "kind": "counted-twice", "group": "dap"}}, "MAR")["notes"][0])
        self.assertEqual(made()["text"], DAP)
        self.assertNotIn("est", made()["sum"])
        with mock.patch.object(CV, "EST_SAID", 0.73):
            self.assertEqual(made("IND")["text"], DAP, "under the share from which it is said")
        self.assertNotIn("theirs", e["pairs"]["IND"], "nor is such a weight a figure beside the single count")

    def test_the_rank_with_the_single_count_leaves_the_other_countries_as_they_are(self):
        # China imports 700 kt of sulphur, between the 850 and the 500 kt of Morocco, and exports more DAP than either figure of Morocco
        df = pd.concat([customs(), pd.DataFrame([{"year": Y, "group": g, "o": o, "d": d, "t": kt * 1e3} for g, o, d, kt in
                                                 (("sulphur", "SAU", "CHN", 700), ("sulphur", "SAU", "BRA", 90), ("dap", "CHN", "BRA", 1100), ("dap", "SAU", "BRA", 599))])])
        self.assertEqual((self.entry(df=df)["sum"]["rank"], self.entry(df=df, of=("exports", "dap"))["sum"]["rank"]), ([1, 2], [2, 2]))

    def test_a_cargo_that_the_customs_file_holds_twice_in_part_says_so(self):
        # 750 kt here for 600 counted once: India 240 (one and a half times what it declares), Bangladesh 450 of the 800 declared, Argentina as it declares itself
        df = customs([(Y - 1, "dap", "MAR", "BGD", 300), (Y, "dap", "MAR", "BGD", 450), (Y, "dap", "MAR", "IND", 240), (Y, "dap", "MAR", "ARG", 60)])
        e = self.entry(df=df, of=("exports", "dap"))
        self.assertTrue(e["text"].startswith(f"Morocco's DAP exports of {Y} are probably counted twice in part, for 2 of its 3 buyers here: 0.75 Mt, against 0.30 Mt in {Y - 1} (CEPII BACI); "
                                             "counted once, 0.60 Mt"), e["text"])
        self.assertTrue(e["partners"].startswith(f"Morocco's DAP exports of {Y} are probably counted twice in part, so the imports of 2 of its 3 buyers here are too high (CEPII BACI)."), e["partners"])
        self.assertTrue(e["short"].startswith("The total holds Morocco's DAP exports, probably counted twice in part: 0.75 Mt"), e["short"])
        self.assertIs(e["sum"]["part"], True)
        # a cargo that did not rise says nothing of the year before
        flat = customs([(Y - 1, "dap", "MAR", "BGD", 700), (Y, "dap", "MAR", "BGD", 450), (Y, "dap", "MAR", "IND", 240), (Y, "dap", "MAR", "ARG", 60)])
        self.assertIn(", for 2 of its 3 buyers here: 0.75 Mt (CEPII BACI); counted once, 0.60 Mt", self.entry(df=flat, of=("exports", "dap"))["text"])
        # when the figures of all its partners are too high, none is counted
        every = customs([(Y, "dap", "MAR", "BGD", 800), (Y, "dap", "MAR", "IND", 300), (Y, "dap", "MAR", "ARG", 100)])
        self.assertTrue(self.entry(df=every, of=("exports", "dap"))["text"].startswith(f"Morocco's DAP exports of {Y} are probably counted twice: 1.2 Mt here (CEPII BACI); counted once,"))

    def test_each_pair_says_which_figure_the_customs_file_has(self):
        p = self.entry()["pairs"]
        self.assertEqual({o: (x.get("v"), x.get("once"), x.get("theirs"), x.get("said")) for o, x in p.items()},
                         {"KAZ": (None, None, None, None), "SAU": (0.45, 0.15, 0.15, "counted more than once"), "ARE": (0.1, 0.05, None, "counted twice")})
        self.assertEqual(p["KAZ"]["n"], f"The 0.30 Mt to Morocco in {Y} match Kazakhstan's own declaration (CEPII BACI). {READ_ON} Morocco declares 0.60 Mt from Kazakhstan, 0.30 Mt "
                                        "cleared for home use and 0.30 Mt in inward processing, probably the same cargo twice, and Kazakhstan declares 0.30 Mt")
        self.assertEqual(p["SAU"]["n"], f"The 0.45 Mt to Morocco in {Y} are probably counted more than once (CEPII BACI). {READ_ON} Morocco declares 0.30 Mt from Saudi Arabia, 0.15 Mt "
                                        "cleared for home use and 0.15 Mt in inward processing, and Saudi Arabia declares 0.15 Mt")
        self.assertTrue(p["ARE"]["n"].startswith(f"The 0.10 Mt to Morocco in {Y} are probably counted twice (CEPII BACI). "), p["ARE"]["n"])
        self.assertTrue(p["ARE"]["n"].endswith(f"in inward processing, and the United Arab Emirates has no data there for {Y}"), p["ARE"]["n"])

    def test_what_the_text_says_of_a_partner_that_declares_no_tonnage(self):
        def said(there=THERE, mirrors=(), heads=()):
            e = self.entry(block(mirrors=[*MIRRORS, *mirrors], heads=[*HEADS, *heads], there=there), of=("exports", "dap"))
            return e["pairs"]["BGD"]["n"].split(" after inward processing, and ")[1], CV.row_text(e, "BGD")
        with_bgd = (*THERE, "BGD")
        short = f"The 0.80 Mt from Morocco in {Y} are probably counted twice (CEPII BACI). Counted once, they are 0.40 Mt in Morocco's declaration to UN Comtrade"
        for want, given in ((f"Bangladesh has no data there for {Y}", {}), ("Bangladesh's own data have none from Morocco", {"there": with_bgd}),
                            ("Bangladesh declares a value alone, 74 million US dollars, and no tonnage", {"there": with_bgd, "mirrors": [row("BGD", "M", "MAR", "310530", None, usd=74e6)]}),
                            ("Bangladesh declares a value alone, 17 million US dollars under HS 3105 with no finer code, and no tonnage",
                             {"there": with_bgd, "heads": [row("BGD", "M", "MAR", "3105", None, usd=17e6)]}),
                            ("Bangladesh declares under 50 tonnes", {"there": with_bgd, "mirrors": [row("BGD", "M", "MAR", "310530", 0.014)]}),
                            ("Bangladesh declares 0.41 Mt (a weight estimated by UN Comtrade)", {"there": with_bgd, "mirrors": [row("BGD", "M", "MAR", "310530", 410, est=True)]})):
            self.assertEqual(said(**given), (want, short))

    def test_a_partner_whose_declaration_is_nearer_to_the_two_together(self):
        # Morocco declares 60 kt from Qatar, 30 under each procedure, and Qatar 57: two parts of one cargo rather than one cargo twice
        b = block(mirrors=[*MIRRORS, row("MAR", "M", "QAT", "2503", 60), row("QAT", "X", "MAR", "2503", 57)],
                  detail={**DETAIL, "M": DETAIL["M"] + [row("MAR", "M", "QAT", "2503", v, c) for c, v in (("C00", 60), ("C01", 30), ("C06", 30))]})
        text = self.entry(b, pd.concat([customs(), customs([(Y, "sulphur", "QAT", "MAR", 57)])]))["pairs"]["QAT"]["n"]
        self.assertEqual(text, f"The 0.057 Mt to Morocco in {Y} match Qatar's own declaration (CEPII BACI). {READ_ON} Morocco declares 0.060 Mt from Qatar, 0.030 Mt cleared for home use "
                               "and 0.030 Mt in inward processing, and Qatar declares 0.057 Mt, nearer to the two together than to one")

    def test_the_row_of_a_partner_has_its_value_where_that_is_too_high(self):
        df = SMALL()  # a tonne is worth 100 dollars on both sides, and in the customs file: only pairs of 0.01 bn USD too much or more are said to have too high a value
        e = self.entry(df=df)
        self.assertEqual({k: e["pairs"]["SAU"][k] for k in ("usd", "usdOnce", "usdTheirs", "usdSaid")}, {"usd": 0.045, "usdOnce": 0.015, "usdTheirs": 0.015, "usdSaid": "counted more than once"})
        self.assertEqual(CV.row_text(e, "SAU"), f"The 0.45 Mt to Morocco in {Y} are probably counted more than once, and so is their value, 0.045 bn USD (CEPII BACI). Counted once, they are "
                                                "0.15 Mt and 0.015 bn USD in Morocco's declaration to UN Comtrade, and 0.15 Mt and 0.015 bn USD in Saudi Arabia's")
        self.assertNotIn("usd", e["pairs"]["ARE"], "0.005 bn USD too much")
        self.assertIsNone(CV.row_text(e, "KAZ"), "neither its tonnage nor its value is too high")
        # the tonnage is the partner's own declaration and the value is not; the value is too high in part, and the tonnage twice
        df.loc[(df["year"] == Y) & (df["o"] == "KAZ"), "usd"] = 6e4
        df.loc[(df["year"] == Y) & (df["o"] == "SAU"), "usd"] = 2.6e4
        e = self.entry(df=df)
        self.assertEqual(CV.row_text(e, "KAZ"), f"The 0.30 Mt to Morocco in {Y} match Kazakhstan's own declaration, but their value, 0.060 bn USD, is probably counted twice (CEPII BACI). "
                                                "Counted once, it is 0.030 bn USD in Morocco's declaration to UN Comtrade and 0.030 bn USD in Kazakhstan's")
        self.assertNotIn("v", e["pairs"]["KAZ"], "its tonnage has no mark")
        self.assertIn(f"The 0.45 Mt to Morocco in {Y} are probably counted more than once, and their value, 0.026 bn USD, is probably counted twice (CEPII BACI).", CV.row_text(e, "SAU"))

    def test_the_sentence_on_a_value_alone(self):
        # a page whose tonnage comes from another source has the customs file's value beside it, and the sentence on the tonnes would be about a figure that is not there
        e = self.entry(df=SMALL())
        self.assertEqual(CV.value_text(e, "SAU"), f"Its value holds 0.045 bn USD to Morocco in {Y}, probably counted more than once (CEPII BACI); counted once, 0.015 bn USD in Morocco's "
                                                  "declaration to UN Comtrade and 0.015 in Saudi Arabia's")
        self.assertIsNone(CV.value_text(e, "ARE"), "0.005 bn USD too much")
        # the value that a partner declares under the code of the cargo stands beside the country's own, with a tonnage or without. Under a wider code, or beside a weight that
        # UN Comtrade estimated, it is not the same cargo for sure: the sentence on the pair says what it is
        with_bgd = (*THERE, "BGD")
        for given, theirs in (({"mirrors": [*MIRRORS, row("BGD", "M", "MAR", "310530", None, usd=30e6)]}, 0.03), ({"heads": [*HEADS, row("BGD", "M", "MAR", "3105", None, usd=17e6)]}, None),
                              ({"mirrors": [*MIRRORS, row("BGD", "M", "MAR", "310530", 410, usd=41e6, est=True)]}, None)):
            x = self.entry(block(there=with_bgd, **given), SMALL(), of=("exports", "dap"))["pairs"]["BGD"]
            self.assertEqual({k: x.get(k) for k in ("usd", "usdOnce", "usdTheirs", "usdSaid")}, {"usd": 0.08, "usdOnce": 0.04, "usdTheirs": theirs, "usdSaid": "counted twice"}, given)

    def test_a_pair_that_lies_between_the_two_declarations_is_too_high_and_not_twice(self):
        e = self.entry(of=("exports", "dap"))
        p = e["pairs"]
        self.assertEqual({d: (x.get("v"), x.get("once"), x.get("theirs"), x.get("said")) for d, x in p.items()},
                         {"BGD": (0.8, 0.4, None, "counted twice"), "IND": (0.21, 0.15, 0.16, "too high"), "ARG": (None, None, None, None)})
        self.assertEqual(p["BGD"]["n"], f"The 0.80 Mt from Morocco in {Y} are probably counted twice (CEPII BACI). {READ_ON} Morocco declares 0.80 Mt to Bangladesh, 0.40 Mt exported "
                                        f"outright and 0.40 Mt after inward processing, and Bangladesh has no data there for {Y}")
        self.assertEqual(p["IND"]["n"], f"The 0.21 Mt from Morocco in {Y} are probably too high (CEPII BACI). {READ_ON} Morocco declares 0.30 Mt to India, 0.15 Mt exported outright "
                                        "and 0.15 Mt after inward processing, and India declares 0.16 Mt")
        self.assertIn("match Argentina's own declaration (CEPII BACI)", p["ARG"]["n"])
        # the row of a table, which the page of the partner prints, has fewer words
        self.assertEqual(CV.row_text(e, "IND"), f"The 0.21 Mt from Morocco in {Y} are probably too high (CEPII BACI). Counted once, they are 0.15 Mt in Morocco's declaration to UN "
                                                "Comtrade and 0.16 Mt in India's")
        self.assertIsNone(CV.row_text(e, "ARG"), "the customs file made here has no value")
        # the pairs of an entry are named by the partner: the destination of an export, the origin of an import
        self.assertIs(CV.pair_of(e, "MAR", "IND"), p["IND"])
        self.assertIsNone(CV.pair_of(e, "IND", "MAR"))
        bought = self.entry()
        self.assertIs(CV.pair_of(bought, "SAU", "MAR"), bought["pairs"]["SAU"])

    def test_the_three_kinds_of_a_pair_and_what_is_left_out(self):
        def kinds(rows, b=None):
            df = customs([(Y, "dap", "MAR", d, kt) for d, kt in rows])
            c2 = CV.counted_twice(df, k15(b, df)[0]).get(("exports", "MAR", "dap", Y))
            return c2 and {d: x["kind"] for d, x in c2["pairs"].items()}
        whole = [("BGD", 800)]  # its second count is most of the cargo's
        self.assertEqual(kinds(whole + [("IND", 331)]), {"BGD": "twice", "IND": "more"}, "above 1.1 times what the country declares of it, the second procedure included")
        self.assertEqual(kinds(whole + [("IND", 330)]), {"BGD": "twice", "IND": "twice"})
        self.assertEqual(kinds(whole + [("IND", 240)]), {"BGD": "twice", "IND": "twice"}, "one and a half times the larger of the two single counts")
        self.assertEqual(kinds(whole + [("IND", 239)]), {"BGD": "twice", "IND": "raised"})
        self.assertEqual(kinds(whole + [("IND", 177)]), {"BGD": "twice", "IND": "raised"}, "1.1 times")
        self.assertEqual(kinds(whole + [("IND", 172)]), {"BGD": "twice"}, "under it: neither too high nor the partner's own figure")
        self.assertEqual(kinds(whole + [("IND", 167)]), {"BGD": "twice", "IND": "own"}, "within a twentieth of what the partner declares")
        # the warning stands while the customs file holds a fifth of the second count, 600 kt: what is above the single counts, 400 for Bangladesh and 150 for India
        self.assertEqual(kinds([("BGD", 441), ("IND", 229)]), {"BGD": "raised", "IND": "raised"}, "41 and 79 kt: no pair is counted twice, and the cargo is, in part")
        self.assertIsNone(kinds([("BGD", 441), ("IND", 228)]), "under a fifth")
        self.assertIsNone(kinds([("BGD", 400), ("IND", 239)]), "one pair alone")
        # a weight that UN Comtrade estimated is no second count: India's 160 kt no longer hold the figure down, nor match it
        b = block(mirrors=[row("IND", "M", "MAR", "310530", 160, est=True) if (r["reporterCode"], r["cmdCode"]) == (NUM["IND"], "310530") else r for r in MIRRORS])
        self.assertEqual(kinds(whole + [("IND", 230)], b), {"BGD": "twice", "IND": "twice"})
        self.assertEqual(kinds(whole + [("IND", 160)], b), {"BGD": "twice"})

    def test_the_entry_lives_only_while_the_check_fires_for_the_latest_year(self):
        self.assertIsNone(self.entry(year=Y + 1), "the reading is about another year")
        b = block()
        for r in b["cases"]:
            if r[2] == "sulphur":
                r[-1] = {"C01": 990.0, "C06": 10.0}
        self.assertIsNone(self.entry(b), "the two procedures no longer hold the same tonnes: a watch is not shown")
        plain = CV.build(SMALL(), [], Y, psd=None)
        self.assertEqual([c for c, e in plain.items() if e["kind"] == "counted-twice"], [])
        made = CV.build(SMALL(), k15()[0], Y, psd=None)
        self.assertEqual([c for c, e in made.items() if e["kind"] == "counted-twice"], ["double-sulphur-mar", "double-dap-mar"])
        self.assertEqual({k: made["double-sulphur-mar"][k] for k in ("group", "o", "d", "check")}, {"group": "sulphur", "o": None, "d": "MAR", "check": "K15"})
        self.assertEqual({k: made["double-dap-mar"][k] for k in ("group", "o", "d", "check")}, {"group": "dap", "o": "MAR", "d": None, "check": "K15"})

    def test_a_customs_file_that_was_corrected_has_no_warning(self):
        df, b = customs(), block()
        for side, g in (("imports", "sulphur"), ("exports", "dap")):
            mine, other = CV.SIDE[side][:2]
            once = {p: x["declared"] - x["procedures"]["C06"] for p, x in CM.partners_of(b, side, "MAR", g).items()}
            rows = (df["year"] == Y) & (df["group"] == g) & (df[mine] == "MAR")
            df.loc[rows, "t"] = df[rows][other].map(once) * 1e3
        found, _ = k15(df=df)
        self.assertEqual({(r["side"], r["group"]) for r in found if r["country"] == "MAR" and r["level"] == "flag"}, {("imports", "sulphur"), ("exports", "dap")},
                         "the reading of the declaration is what it was")
        self.assertEqual((CV.counted_twice(df, found), CV.twice_totals(df, found), CV.twice_marks(df, found)), ({}, {}, {}))
        self.assertIsNone(self.entry(df=df))
        self.assertIsNone(self.entry(df=df, of=("exports", "dap")))
        # nor has one in which a pair stays too high for another reason: Bangladesh's 510 kt for 400 are 110 of the 600 kt of the second count
        df.loc[(df["year"] == Y) & (df["d"] == "BGD"), "t"] = 5.1e5
        self.assertIsNone(self.entry(df=df, of=("exports", "dap")))

    def test_the_national_figures_stand_in_clauses_of_their_own(self):
        with mock.patch.object(CV, "morocco", lambda: SAID):
            text, sold = self.entry()["text"], self.entry(of=("exports", "dap"))["text"]
        # a sentence of its own, and in it a clause for each publication: a static page and a CSV file leave out each clause that names one of them
        for whole, of, plain in (
                (f" The Office des Changes, Morocco's exchange office, counts them once, 1,100 million dirhams in {Y}, of which 1,099 in inward processing, or 0.55 Mt at its average price "
                 f"(annual report {Y + 1}, Atlas calculation); OCP S.A., the phosphate company, gives about 0.6 Mt imported in {Y} (reference document for {Y + 1}).", text, SULPHUR),
                (f" The Office des Changes, Morocco's exchange office, gives 0.61 Mt in {Y} (annual report {Y + 1}); OCP S.A., the phosphate company, sold 0.62 Mt in {Y}, its sales in Morocco "
                 f"included (reference document for {Y + 1}).", sold, DAP)):
            self.assertEqual(of.count(whole), 1, of)
            self.assertEqual(of.replace(whole, ""), plain, "nothing else of the text rests on them")
        for broken in ({}, {"oc": {}, "ocp": {}}, {**SAID, "ocp": {**SAID["ocp"], "y": Y - 1}}):
            with mock.patch.object(CV, "morocco", lambda b=broken: b):
                self.assertEqual((self.entry()["text"], self.entry(of=("exports", "dap"))["text"]), (SULPHUR, DAP))

    def test_a_country_has_one_note_for_all_its_cargoes(self):
        made = CV.build(SMALL(), k15()[0], Y, psd=None)
        note = CV.country_note(made, "MAR")
        both, alone = (f" Counted once, the shares of {x} customers and suppliers would differ too." for x in ("their", "its"))
        self.assertEqual(note["text"], f"These cargoes of Morocco in {Y} are probably counted twice, so too high here (CEPII BACI): exports of DAP; imports of sulphur. So are their shares "
                                       f"of the world and their value.{both}")
        self.assertEqual(note["rows"], [{"side": "exports", "g": "dap", "label": "DAP", "declared": 1.2, "once": 0.6, "theirs": 0.22, "own": 0.4},
                                        {"side": "imports", "g": "sulphur", "label": "Sulphur", "declared": 1.0, "once": 0.5, "theirs": 0.45, "own": 0.9}])
        self.assertEqual((note["y"], note["read"]), (Y, f"{Y + 1}-03-04"))
        self.assertNotIn("goods", note, "the cache of the atlas has no reading of this year")
        with mock.patch.object(CM, "load", lambda: mirror()):
            total = ("{} probably too high: goods in inward processing are probably counted twice there, in whole or in part. Counted once, {} in Morocco's declaration to UN Comtrade.")
            self.assertEqual(CV.country_note(made, "MAR")["goods"], total.format("The two totals below, and some of their lines, are", "the exports are 0.40 bn USD and the imports 0.70 bn USD"))
            self.assertEqual(CV.country_note({"a": made["double-sulphur-mar"]}, "MAR")["goods"],
                             total.format("The total of the imports below, and some of its lines, are", "the imports are 0.70 bn USD"), "the side that holds such a cargo")
        self.assertEqual(note["notes"], ["Morocco's total in UN Comtrade adds two customs procedures that hold nearly the same tonnes with the same partners: for exports, exported outright "
                                         "and after inward processing (made from imported goods); for imports, cleared for home use and in inward processing (goods to be processed and "
                                         "exported again). The last two columns hold only the pairs that both sides declare."], "no publication is about this year")
        # one cargo; in part, and a value that is not too high
        one = CV.country_note({"a": made["double-sulphur-mar"]}, "MAR")
        self.assertEqual(one["text"], f"This cargo of Morocco in {Y} is probably counted twice, so too high here (CEPII BACI): imports of sulphur. So are its share of the world and its value.{alone}")
        dap, sulphur = copy.deepcopy(made["double-dap-mar"]), made["double-sulphur-mar"]
        dap["sum"].update(part=True, usd=0.0629)
        self.assertEqual(CV.country_note({"a": dap}, "MAR")["text"], f"This cargo of Morocco in {Y} is probably counted twice in part, so too high here (CEPII BACI): exports of DAP. So is its "
                                                                     f"share of the world.{alone}")
        self.assertEqual(CV.country_note({"a": dap, "b": sulphur}, "MAR")["text"], f"These cargoes of Morocco in {Y} are probably counted twice, in whole or in part, so too high here (CEPII "
                                                                                   f"BACI): exports of DAP; imports of sulphur. So are their shares of the world and, DAP apart, their value.{both}")
        # a rank that another country takes with the single count in its place
        def ranked(dap_rank, sulphur_rank, **more):
            a, b = copy.deepcopy(made["double-dap-mar"]), copy.deepcopy(made["double-sulphur-mar"])
            a["sum"].update(rank=dap_rank, **more)
            b["sum"]["rank"] = sulphur_rank
            return CV.country_note({"a": a, "b": b}, "MAR")["text"].split("; imports of sulphur. ")[1].removesuffix(both)
        self.assertEqual(ranked([1, 2], [3, 3]), "So are their shares of the world, some of their ranks and their value.")
        self.assertEqual(ranked([1, 2], [3, 4]), "So are their shares of the world, their ranks and their value.")
        self.assertEqual(ranked([1, 1], [3, 4], usd=0.0629), "So are their shares of the world, some of their ranks and, DAP apart, their value.")
        dap["sum"]["rank"] = [1, 2]
        self.assertTrue(CV.country_note({"a": dap}, "MAR")["text"].endswith(f" So are its share of the world and its rank.{alone}"))
        self.assertIsNone(CV.country_note(made, "KAZ"))
        # a line whose tonnage comes from another source: the value alone is the customs file's
        self.assertEqual(CV.country_note(made, "MAR", {"dap", "wheat"})["text"], note["text"] + " For DAP the value alone is concerned: its tonnage, share and rank here come from another source.")
        self.assertEqual(CV.country_note(made, "MAR", {"dap", "sulphur"})["text"],
                         note["text"] + " For DAP and sulphur the value alone is concerned: their tonnage, share and rank here come from another source.")
        # what the publications give stands in a sentence for each, and only the cargoes shown are in it
        with mock.patch.object(CV, "morocco", lambda: SAID):
            self.assertEqual(CV.country_note(made, "MAR")["notes"][1:], [
                f"The Office des Changes, Morocco's exchange office, counts them once in {Y}: exports of 0.70 Mt of fertilisers of every kind and 0.61 Mt of DAP, nearly all of it after inward "
                f"processing; imports of sulphur for 1,100 million dirhams (annual report {Y + 1}).",
                f"OCP S.A., the phosphate company, in {Y}: sold 0.62 Mt of DAP, its sales in Morocco included; imported about 0.6 Mt of sulphur (reference document for {Y + 1})."])
            # the figure of all fertilisers stands beside a fertiliser, and a publication that has none of the cargoes shown has no sentence
            self.assertEqual(CV.country_note({"a": made["double-sulphur-mar"]}, "MAR")["notes"][1:], [
                f"The Office des Changes, Morocco's exchange office, counts them once in {Y}: imports of sulphur for 1,100 million dirhams (annual report {Y + 1}).",
                f"OCP S.A., the phosphate company, in {Y}: imported about 0.6 Mt of sulphur (reference document for {Y + 1})."])
            self.assertEqual(CV._national_notes("MAR", Y, [("exports", "phosphoric-acid")]), [])

    def test_an_entry_for_the_pair_wins_over_one_for_the_cargo_and_that_over_one_for_the_origin(self):
        active = {"origin": {"group": "sulphur", "o": "KAZ", "d": None}, "cargo": {"group": "sulphur", "o": None, "d": "MAR", "pairs": {"KAZ": {"n": "x"}, "SAU": {"n": "x"}}},
                  "pair": {"group": "sulphur", "o": "SAU", "d": "MAR"}, "sold": {"group": "dap", "o": "MAR", "d": None, "pairs": {"IND": {"n": "x"}}},
                  "seller": {"group": "dap", "o": "MAR", "d": None}}
        for turned in (active, dict(reversed(list(active.items())))):
            self.assertEqual(CV.lookup(turned, "sulphur", "KAZ", "MAR"), "cargo")
            self.assertEqual(CV.lookup(turned, "sulphur", "SAU", "MAR"), "pair")
            self.assertEqual(CV.lookup(turned, "sulphur", "KAZ", "CHN"), "origin")
            self.assertIsNone(CV.lookup(turned, "sulphur", "POL", "MAR"), "a seller whose cargo is not in question")
            self.assertIsNone(CV.lookup(turned, "ammonia", "KAZ", "MAR"))
            self.assertEqual(CV.lookup(turned, "dap", "MAR", "IND"), "sold", "the cargo of an exporter names its buyers")
            self.assertEqual(CV.lookup(turned, "dap", "MAR", "BRA"), "seller")
            self.assertIsNone(CV.lookup(turned, "dap", "IND", "MAR"))


# ------------------------------------------------------------------------------------------------ the builders
class TheBuilders(unittest.TestCase):
    def test_the_second_count_of_a_passage_or_a_corridor(self):
        import build_freight as BF
        again = BF.second_counts(customs(), k15()[0])
        self.assertEqual({k: round(part, 3) for k, (part, _) in again.items()},
                         {("sulphur", "SAU", "MAR", Y): 0.667, ("sulphur", "ARE", "MAR", Y): 0.5, ("dap", "MAR", "BGD", Y): 0.5, ("dap", "MAR", "IND", Y): 0.286})
        rows = [("sulphur", "SAU", "MAR", 0.45), ("sulphur", "ARE", "MAR", 0.1), ("sulphur", "KAZ", "MAR", 0.3), ("sulphur", "SAU", "CHN", 9.0)]
        v, words, of = BF.second_count(again, rows, Y)
        self.assertAlmostEqual(v, 0.35)
        self.assertEqual((words, of), (f"Morocco's sulphur imports of {Y} are probably counted twice", ["MAR"]))
        v, words, _ = BF.second_count(again, [("dap", "MAR", "IND", 0.21), ("dap", "MAR", "ARG", 0.06)], Y)
        self.assertAlmostEqual(v, 0.06)
        self.assertEqual(words, f"Morocco's DAP exports of {Y} are probably counted twice", "the cargo, not the buyer")
        self.assertEqual(BF.second_count(again, rows + [("dap", "MAR", "BGD", 0.8)], Y)[1], f"Morocco's DAP exports and Morocco's sulphur imports of {Y} are probably counted twice")
        self.assertIsNone(BF.second_count(again, rows, Y - 1), "another year")
        self.assertIsNone(BF.second_count(again, [("sulphur", "ARE", "MAR", 0.08)], Y), "too little to say")
        self.assertAlmostEqual(BF.second_count(again, [("sulphur", "ARE", "MAR", 0.08)], Y, 0.0)[0], 0.04)
        self.assertIsNone(BF.second_count(again, [("sulphur", "SAU", "CHN", 9.0)], Y, 0.0), "a pair of nobody that is concerned")
        self.assertIsNone(BF.second_count({}, rows, Y))

    def test_a_share_is_given_with_the_cargo_counted_once_in_both_its_figures(self):
        import build_freight as BF
        again = BF.second_counts(customs(), k15()[0])
        whole = [("sulphur", "SAU", "MAR", 0.45), ("sulphur", "ARE", "MAR", 0.1), ("sulphur", "KAZ", "MAR", 0.3), ("sulphur", "SAU", "CHN", 1.15)]  # 2 Mt, 0.35 of them a second count
        mt = lambda v: f"{v:.2f} Mt"  # noqa: E731
        # the part holds the cargo: 0.85 of 2 Mt, and 0.50 of 1.65 with the single count
        x = BF.share_once(again, whole[:3], whole, 2.0, Y)
        self.assertEqual({**x, "v": round(x["v"], 3), "mt": [round(v, 3) for v in x["mt"]]},
                         {"v": 30.303, "mt": [0.5, 1.65], "whose": f"Morocco's sulphur imports of {Y} are probably counted twice", "of": ["MAR"]})
        self.assertEqual(BF.second_text(x, mt, "; see the notes of the lanes"),
                         f"Morocco's sulphur imports of {Y} are probably counted twice, here and in the seaborne total (CEPII BACI); counted once, the share would be about 30%: 0.50 Mt of "
                         "1.65 Mt (Atlas calculation from CEPII BACI and UN Comtrade; see the notes of the lanes)")
        # the total alone holds it: the share is too low, and no country is named for the part
        x = BF.share_once(again, whole[3:], whole, 2.0, Y)
        self.assertEqual((round(x["v"], 3), [round(v, 3) for v in x["mt"]], x["of"]), (69.697, [1.15, 1.65], []))
        self.assertEqual(BF.second_text(x, mt),
                         f"Morocco's sulphur imports of {Y} are probably counted twice in the seaborne total (CEPII BACI); counted once, the share would be about 70%: 1.15 Mt of 1.65 Mt "
                         "(Atlas calculation from CEPII BACI and UN Comtrade)")
        self.assertTrue(BF.second_text({**x, "whose": f"Morocco's MAP exports of {Y} are probably counted twice in part", "v": 9.64}, mt).startswith(
            f"Morocco's MAP exports of {Y} are probably counted twice in part, in the seaborne total (CEPII BACI); counted once, the share would be about 9.6%: "))
        # a part with a little of it is told as one whose total alone does, and a share that hardly moves is not told
        x = BF.share_once(again, [("sulphur", "ARE", "MAR", 0.08), whole[3]], whole, 2.0, Y)
        self.assertEqual((round(x["mt"][0], 3), x["of"]), (1.19, []))
        self.assertIsNone(BF.share_once(again, [("sulphur", "SAU", "CHN", 0.04)], whole, 2.0, Y), "2.0 and 2.4%")
        self.assertIsNone(BF.share_once(again, whole[3:], whole[3:], 1.15, Y), "nothing is counted twice")
        self.assertIsNone(BF.share_once(again, [], whole, 2.0, Y))
        self.assertIsNone(BF.share_once({}, whole[:3], whole, 2.0, Y))

    def test_the_history_of_a_lane_tells_the_reasons_of_a_checked_year_apart(self):
        import build_lanes as BL
        years = [2022, 2023, 2024]
        self.assertEqual(BL.hist_note({"2024": "check"}, years, twice={"2024": "counted twice"}), "Probably counted twice in 2024 (see the notes)")
        self.assertEqual(BL.hist_note({"2024": "check"}, years, twice={"2024": "too high"}), "Probably too high in 2024 (see the notes)")
        self.assertEqual(BL.hist_note({"2023": "check"}, years), "Checked against USDA PSD for 2023 (see the notes)")
        self.assertEqual(BL.hist_note({"2023": "check", "2024": "check"}, years, twice={"2024": "counted twice"}),
                         "Checked against USDA PSD for 2023 (see the notes); probably counted twice in 2024 (see the notes)")
        self.assertEqual(BL.hist_note({"2024": "check"}, years, twice={"2024": "counted more than once"}, see="see the corridor share"),
                         "Probably counted more than once in 2024 (see the corridor share)", "a route has no notes of its own on it")
        for word in CV.SAID.values():
            self.assertIn(word, BL.hist_note({"2024": "check"}, years, twice={"2024": word}), "no word of the registry is left out of the note")
        marks = CV.twice_marks(customs(), k15()[0])
        self.assertEqual({k: x[2] for k, x in marks.items()},
                         {("sulphur", "SAU", "MAR", Y): "counted more than once", ("sulphur", "ARE", "MAR", Y): "counted twice", ("dap", "MAR", "BGD", Y): "counted twice",
                          ("dap", "MAR", "IND", Y): "too high"}, "a partner whose own declaration the customs file has is not marked")
        self.assertEqual(marks[("sulphur", "SAU", "MAR", Y)][1], "Probably counted more than once; counted once, 0.15 Mt (Morocco's declaration, UN Comtrade)")
        self.assertEqual(marks[("dap", "MAR", "IND", Y)][1], "Probably too high; counted once, 0.15 Mt (Morocco's declaration, UN Comtrade)",
                         "the first clause is whole without the one that names UN Comtrade")
        self.assertEqual({k: len(v) for k, v in CV.twice_totals(customs(), k15()[0]).items()}, {("sulphur", Y): 1, ("dap", Y): 1})

    def test_a_change_from_a_year_that_was_counted_twice_says_so(self):
        # the year after, a pair falls by half: the sentence on the change stands, and so does what the earlier figure probably is
        import build_lanes as BL
        fall = {"check": "K8", "year": Y + 1, "text": f"The tonnage fell from 0.80 Mt in {Y} to 0.40 Mt in {Y + 1}."}
        said = BL.flow_notes(None, "sea", fall, None, before="counted twice")
        self.assertEqual(said, f"The tonnage fell from 0.80 Mt in {Y} to 0.40 Mt in {Y + 1}. The figure of {Y} is probably counted twice")
        self.assertEqual(BL.flow_notes(None, "sea", fall, None), f"The tonnage fell from 0.80 Mt in {Y} to 0.40 Mt in {Y + 1}")
        self.assertEqual(BL.flow_notes(None, "sea", fall, None, twice="The 0.40 Mt are probably counted twice", before="counted twice"),
                         f"The 0.40 Mt are probably counted twice. The tonnage fell from 0.80 Mt in {Y} to 0.40 Mt in {Y + 1}", "both years: the sentence on the pair says it")
        self.assertIsNone(BL.flow_notes(None, "sea", None, None, before="counted twice"), "nothing compares the two years")
        self.assertNotIn("probably", BL.flow_notes(None, "sea", {**fall, "check": "K3"}, None, before="counted twice") or "")

    def test_the_warnings_stay_when_the_reading_cannot_be_read(self):
        import build_lanes as BL
        found = k15()[0]
        other = {"check": "K2", "group": "wheat"}
        with mock.patch.object(K, "load", lambda: [*found, other]):
            self.assertEqual(BL.known_findings([other], {"K2"}), [*found, other], "K15 did not run: its saved findings are read, and those of another check are not")
            self.assertEqual(BL.known_findings([other], {"K2", "K15"}), [other], "K15 ran and found nothing")
        # what the lanes and the pages take from the findings is then what it was
        self.assertEqual([c for c, e in CV.build(SMALL(), found, Y, psd=None).items() if e["kind"] == "counted-twice"], ["double-sulphur-mar", "double-dap-mar"])

    def table(self, rows, y=Y, s="baci"):
        return {"y": y, "s": s, "n": "the table", "rows": [{"c": c, "v": v} for c, v in rows]}

    def docs(self, y=Y, s="baci"):
        """The sulphur page, whose main tables are the cargo, and the phosphate page, which holds DAP in tables of its own."""
        return {"sulphur": {"exports": self.table([("SAU", 9.0), ("KAZ", 5.0), ("CHN", 1.0)], y, s), "imports": self.table([("MAR", 0.85), ("CHN", 0.5)], y, s),
                            "summary": {"exports": {"v": 15.0, "u": "Mt", "y": y, "s": s}}},
                "phosphate": {"exports": self.table([("MAR", 9.0)], y, s), "extra": [{"key": "dap-exports", "table": self.table([("MAR", 1.07), ("CHN", 4.0)], y, s)},
                                                                                      {"key": "dap-imports", "table": self.table([("BGD", 0.8), ("IND", 0.21), ("ARG", 0.06)], y, s)}],
                              "summary": {"exports": {"v": 30.0, "u": "Mt", "y": y, "s": s}}}}

    def test_the_two_tables_of_a_cargo_have_a_warning_each_and_no_figure_changes(self):
        import build_commodities as B
        found = k15()[0]
        made = CV.build(SMALL(), found, Y, psd=None)
        baci = mock.Mock(caveats=made, df=SMALL())
        docs = self.docs()
        before = copy.deepcopy(docs)
        self.enterContext(mock.patch.object(K, "load", lambda: found))
        B.counted_twice_notes(docs, baci)
        d, e = docs["sulphur"], made["double-sulphur-mar"]
        self.assertEqual([t.get("_twice") for t in (d["exports"], d["imports"], docs["phosphate"]["exports"], *(x["table"] for x in docs["phosphate"]["extra"]))], [{Y}, {Y}, None, {Y}, {Y}],
                         "the series by year of the four tables say which year holds a cargo twice")
        self.assertEqual((d["imports"]["caveat"], d["exports"]["caveat"]), (e["text"], e["partners"]), "the table of the country's side, that of its sellers")
        self.assertEqual((d["imports"]["caveatYears"], d["exports"]["caveatYears"], d["imports"]["twice"], d["exports"]["twice"]), ([Y], [Y], Y, Y))
        self.assertEqual({r["c"]: r.get("n") for r in d["exports"]["rows"]}, {"SAU": CV.row_text(e, "SAU"), "KAZ": None, "CHN": None})
        self.assertNotIn("twice", docs["phosphate"]["exports"])
        self.assertTrue(all("n" not in r for r in d["imports"]["rows"]), "the page of the country has one note for all its cargoes")
        self.assertEqual(d["summary"]["exports"]["n"], e["short"])
        again = self.docs()
        again["sulphur"]["summary"]["exports"]["n"] = "What it counts."
        B.counted_twice_notes(again, baci)
        self.assertEqual(again["sulphur"]["summary"]["exports"]["n"], "What it counts; the" + e["short"][3:], "a clause of a note that says something else")
        d, e = {x["key"]: x["table"] for x in docs["phosphate"]["extra"]}, made["double-dap-mar"]
        self.assertEqual((d["dap-exports"]["caveat"], d["dap-imports"]["caveat"]), (e["text"], e["partners"]))
        self.assertEqual({r["c"]: r.get("n") for r in d["dap-imports"]["rows"]}, {"BGD": CV.row_text(e, "BGD"), "IND": CV.row_text(e, "IND"), "ARG": None})
        self.assertTrue(all("n" not in r for r in d["dap-exports"]["rows"]))
        self.assertEqual({k: docs["phosphate"][k] for k in ("exports", "summary")}, {k: before["phosphate"][k] for k in ("exports", "summary")}, "the rock of the page is another cargo")

        def figures(x):
            tables = [x["sulphur"]["exports"], x["sulphur"]["imports"], x["phosphate"]["exports"], *(t["table"] for t in x["phosphate"]["extra"])]
            return [[(r["c"], r["v"]) for r in t["rows"]] for t in tables] + [x[k]["summary"]["exports"]["v"] for k in ("sulphur", "phosphate")]
        self.assertEqual(figures(docs), figures(before))
        # a table of another year than the reading, or of another source, keeps its figures and gets nothing: in the first case its series by year still marks the year read
        for other, marked in (({"y": Y + 1}, {Y}), ({"s": "usda-psd"}, None)):
            docs = self.docs(**other)
            before = copy.deepcopy(docs)
            B.counted_twice_notes(docs, baci)
            tables = [docs["sulphur"]["exports"], docs["sulphur"]["imports"], *(x["table"] for x in docs["phosphate"]["extra"])]
            self.assertEqual([t.pop("_twice", None) for t in tables], [marked] * 4, other)
            self.assertEqual(docs, before, other)
        # the general rule of the registry leaves these entries to the function above
        B.registry_caveats(docs, baci)
        self.assertEqual(docs, before)
        # a partner whose tonnage is its own declaration has a note when its value is too high, which its page prints beside the tonnage
        df = SMALL()
        df.loc[(df["year"] == Y) & (df["o"] == "KAZ"), "usd"] = 6e4
        baci = mock.Mock(caveats=CV.build(df, found, Y, psd=None), df=df)
        docs = self.docs()
        B.counted_twice_notes(docs, baci)
        said = {r["c"]: r.get("n") for r in docs["sulphur"]["exports"]["rows"]}["KAZ"]
        self.assertIn("match Kazakhstan's own declaration, but their value, 0.060 bn USD, is probably counted twice (CEPII BACI).", said)

    def test_the_file_of_a_series_has_the_years_that_hold_a_cargo_twice(self):
        import history as HI
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(HI, "_tables", lambda d: d.items()), mock.patch.object(HI, "check", lambda t, h: []), \
                mock.patch.object(HI, "series", lambda t, name=None, pair_years=(): {"u": "Mt", "s": "baci", "years": [Y - 1, Y, Y + 1], "world": [1, 2, 3], "c": {}}):
            HI.write_all({"sulphur": {"exports": {"_hist": 1, "_twice": {Y, Y - 5}}, "imports": {"_hist": 1}, "production": {"_hist": 1, "_twice": {Y - 5}}}}, tmp)
            tabs = load(tmp, "sulphur.json")["t"]
        self.assertEqual({k: t.get("twice") for k, t in tabs.items()}, {"exports": [1], "imports": None, "production": None}, "the places of the years, and none for a year before the series")

    def test_a_sentence_of_a_page_on_a_total_says_that_it_holds_a_cargo_twice(self):
        # the phosphate page has the exports of phosphoric acid in a sentence, with the three largest exporters and the world
        import build_commodities as B
        made = CV.build(SMALL(), k15()[0], Y, psd=None)
        frame = pd.DataFrame([{"flag": "", "o": "MAR", "d": "IND"}])
        baci = mock.Mock(caveats=made, totals=lambda g, kind: {"MAR": 1.07, "CHN": 0.9, "SAU": 0.5, "RUS": 0.1}, iso=lambda c: c, group=lambda g: frame)
        self.assertIn("top exporters Morocco 1.07 Mt (probably counted twice, here and in the world figure), China 0.90 Mt, Saudi Arabia 0.50 Mt.", B._note_group(baci, "dap", "DAP"))
        self.assertIn("top exporters Morocco 1.07 Mt, China 0.90 Mt, Saudi Arabia 0.50 Mt.", B._note_group(baci, "potash", "Potash"), "another cargo")
        made["double-dap-mar"]["sum"]["part"] = True
        self.assertIn("Morocco 1.07 Mt (probably counted twice in part, here and in the world figure)", B._note_group(baci, "dap", "DAP"))
        self.assertNotIn("counted twice", B._note_group(baci, "sulphur", "Sulphur"), "the exports of a cargo that the country buys")

    def test_the_warning_of_a_table_is_not_on_the_line_of_a_country_page(self):
        import build_profiles as P
        made = CV.build(SMALL(), k15()[0], Y, psd=None)
        e = made["double-sulphur-mar"]
        self.assertEqual(P.without_twice(e["text"], made), "")
        self.assertEqual(P.without_twice(f"Another warning. {e['partners']}", made), "Another warning.", "the rest of the warning stays")
        self.assertEqual(P.without_twice("Another warning.", made), "Another warning.")
        self.assertFalse(P.without_twice(None, made))

    def test_the_lines_of_the_country_have_what_is_counted_once(self):
        import build_profiles as P
        made = CV.build(SMALL(), k15()[0], Y, psd=None)
        places = {"sulphur": ("sulphur", "exports", "imports"), "dap": ("phosphate", "dap-exports", "dap-imports")}
        line = lambda k, t, **more: {"k": k, "t": t, "v": 1.0, "y": Y, "s": "baci", "usd": 0.1, "usdY": Y, **more}  # noqa: E731
        p = {"exports": [line("phosphate", "dap-exports"), line("phosphate", "exports"), line("sulphur", "exports")], "imports": [line("sulphur", "imports"), line("phosphate", "dap-imports")]}
        P.counted_once(p, "MAR", made, places)
        self.assertEqual([x.get("once") for x in p["exports"]], [{"v": 0.6, "usd": 0.06}, None, None])
        self.assertEqual([x.get("once") for x in p["imports"]], [{"v": 0.5, "usd": 0.05}, None])
        # a tonnage of another source keeps no single count, and its customs value does; a year that was not read has none
        p = {"exports": [line("phosphate", "dap-exports", s="usda-psd", y=f"{Y + 2}/{(Y + 3) % 100}")], "imports": [line("sulphur", "imports", y=Y + 1, usdY=Y + 1)]}
        P.counted_once(p, "MAR", made, places)
        self.assertEqual((p["exports"][0].get("once"), p["imports"][0].get("once")), ({"usd": 0.06}, None))
        p = {"exports": [line("phosphate", "dap-exports")], "imports": []}
        P.counted_once(p, "IND", made, places)
        self.assertNotIn("once", p["exports"][0], "a partner's page has the sentence on its pair")
        # a value that is not too high by more than a twentieth stands alone: the note of the page does not say that it is
        near = copy.deepcopy(made)
        near["double-dap-mar"]["sum"]["usd"] = 0.0629
        p = {"exports": [line("phosphate", "dap-exports")], "imports": []}
        P.counted_once(p, "MAR", near, places)
        self.assertEqual(p["exports"][0]["once"], {"v": 0.6})
        part = copy.deepcopy(made)
        part["double-dap-mar"]["sum"]["part"] = True
        P.counted_once(p, "MAR", part, places)
        self.assertEqual(p["exports"][0]["once"], {"v": 0.6, "usd": 0.06, "part": True})

    def test_the_line_of_a_partner_has_the_sentence_on_its_pair_apart_from_its_other_notes(self):
        # it is about one year: a page that shows the line in another year leaves it out, and the other notes stay
        import build_commodities as B
        import build_profiles as P
        made = CV.build(SMALL(), k15()[0], Y, psd=None)
        docs = self.docs()
        tables = {x["key"]: x["table"] for x in docs["phosphate"]["extra"]}
        next(r for r in tables["dap-imports"]["rows"] if r["c"] == "BGD")["n"] = "Another note."
        with mock.patch.object(K, "load", lambda: []):
            B.counted_twice_notes(docs, mock.Mock(caveats=made, df=SMALL()))
        note = {r["c"]: r.get("n") for r in tables["dap-imports"]["rows"]}
        said = {c: CV.row_text(made["double-dap-mar"], c) for c in ("BGD", "IND")}
        self.assertEqual((note["BGD"], note["IND"]), (f"Another note; t{said['BGD'][1:]}", said["IND"]), "one capital in a note of two parts")
        places = {"sulphur": ("sulphur", "exports", "imports"), "dap": ("phosphate", "dap-exports", "dap-imports")}
        line = lambda t, n: {"k": "phosphate", "t": t, "s": "baci", **({"n": n} if n else {})}  # noqa: E731
        for c, rest in (("BGD", "Another note"), ("IND", None)):
            p = {"exports": [line("dap-exports", note[c])], "imports": [line("imports", note[c]), line("dap-imports", note[c]), line("dap-imports", "Another note.")]}
            others = copy.deepcopy([p["exports"][0], p["imports"][0], p["imports"][2]])
            P.pair_notes(p, c, made, places)
            self.assertEqual(p["imports"][1], {**line("dap-imports", rest), "pair": said[c]}, c)
            self.assertEqual([p["exports"][0], p["imports"][0], p["imports"][2]], others, "a line of another table, and one without the sentence")
        # a note that a later builder adds after the sentence (the entry on Djibouti's fertilisers does) stays as it was written
        p = {"exports": [], "imports": [line("dap-imports", said["IND"] + "; Customs data record 1 Mt")]}
        P.pair_notes(p, "IND", made, places)
        self.assertEqual(p["imports"], [{**line("dap-imports", "Customs data record 1 Mt"), "pair": said["IND"]}])
        # a partner whose figure is its own declaration has no sentence: its notes stay
        p = {"exports": [], "imports": [line("dap-imports", said["IND"])]}
        self.assertIsNone(CV.row_text(made["double-dap-mar"], "ARG"))
        P.pair_notes(p, "ARG", made, places)
        self.assertEqual(p["imports"], [line("dap-imports", said["IND"])])
        # a line whose tonnage is another source's has the sentence on its value, in the year of the reading and where that value is too high
        psd = {**line("dap-imports", "Another note."), "s": "usda-psd", "y": f"{Y}/{(Y + 1) % 100}", "usd": 0.1}
        value = CV.value_text(made["double-dap-mar"], "BGD")
        self.assertTrue(value.startswith(f"Its value holds 0.080 bn USD from Morocco in {Y}, probably counted twice (CEPII BACI); counted once, 0.040 bn USD in Morocco's"), value)
        for c, usd_y, want in (("BGD", Y, value), ("BGD", Y + 1, None), ("IND", Y, None)):
            p = {"exports": [], "imports": [{**psd, "usdY": usd_y}]}
            P.pair_notes(p, c, made, places)
            self.assertEqual(p["imports"], [{**psd, "usdY": usd_y, **({"pair": want} if want else {})}], (c, usd_y))


# ------------------------------------------------------------------------------------------------ the real files
_FRAME = {}


def real():
    if not _FRAME:
        _FRAME["df"] = C.customs_frame(C.clean(pd.read_csv(os.path.join(ROOT, "pipeline", "cache", "baci_flows.csv.gz"))))
    return _FRAME["df"]


def printed(v):
    """A tonnage given in thousand tonnes, as the texts print it."""
    return CV.smt(v / 1e3)


def customs_of(side, g, y=None):
    """Mt of a cargo of Morocco in the customs file: by year, or by partner in year ``y``."""
    mine, other = CV.SIDE[side][:2]
    df = real()[(real()["group"] == g) & (real()[mine] == "MAR")]
    return (df.groupby("year") if y is None else df[df["year"] == y].groupby(other))["t"].sum() / 1e6


class TheRealFiles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cache, cls.caveats, cls.checks = CM.load(), load(DATA, "freight", "caveats.json"), [r for r in K.load() if r["check"] == "K15"]
        cls.latest = load(DATA, "freight", "lanes", "sulphur.json")["y"]
        cls.said = load(CV.MOROCCO_FILE)
        # the cargoes that the customs file of today still holds twice in its latest year: fewer, or none, once a later file has corrected figures or a year that was not read
        cls.held = CV.counted_twice(real(), cls.checks)
        cls.shown = {cid: (side, g) for cid, (side, g) in CASES.items() if (side, "MAR", g, cls.latest) in cls.held}

    def test_the_cache_holds_sums_with_the_credit_of_the_source(self):
        self.assertEqual((self.cache["source"], self.cache["credit"], self.cache["unit"]), ("UN Comtrade", "Source: UN Comtrade.", "thousand tonnes, net weight"))
        self.assertLess(os.path.getsize(CM.CACHE_FILE), 70_000, "a few hundred sums, not records")
        for year, b in self.cache["years"].items():
            self.assertRegex(b["read"], r"^20\d\d-\d\d-\d\d$")
            self.assertEqual(b["columns"], F.COLUMNS)
            keys = [tuple(r[:3]) for r in b["cases"]]
            self.assertEqual(len(keys), len(set(keys)))
            for (side, c, g), r in CM.cases(b).items():
                self.assertIn(side, ("imports", "exports"))
                self.assertRegex(c, r"^[A-Z]{3}$")
                self.assertIn(g, CM.CODES)
                self.assertEqual(r["own"] is None, r["pairs"] == 0, (c, g))
                if r["own"] and r["declared"]:
                    self.assertLessEqual(r["own"], r["declared"] * 1.001 + 0.2, (c, g))
                if r["procedures"]:
                    self.assertAlmostEqual(sum(r["procedures"].values()), r["declared"], delta=0.002 * r["declared"] + 0.5)

    def test_morocco_declares_the_same_tonnes_under_two_procedures(self):
        b = self.cache["years"]["2024"]
        for side, c, g in CM.reviewed():
            r, partners = CM.cases(b)[(side, c, g)], CM.partners_of(b, side, c, g)
            first = {"imports": "C01", "exports": "C03"}[side]
            self.assertEqual(CM.same_tonnes(r["procedures"]), (first, "C06"), g)
            # the exports to "Areas, not elsewhere specified" have no partner to compare with, and no row
            self.assertAlmostEqual(sum(x["declared"] for x in partners.values()), r["declared"], delta=(0.05 if side == "exports" else 0.01) * r["declared"], msg=g)
            both = [x for x in partners.values() if x["theirs"] is not None]
            self.assertIn(r["pairs"] - len(both), range(5), f"{g}: a pair of less than 50 tonnes has no row of its own")
            self.assertAlmostEqual(sum(x["declared"] for x in both), r["own"], delta=1, msg=g)
            self.assertAlmostEqual(sum(x["theirs"] for x in both), r["partners"], delta=0.005 * r["partners"], msg=g)
            # the value too is the sum of the two procedures, and each holds nearly the same
            usd = CM.values_of(b, side, c, g)
            self.assertEqual(set(usd), {first, "C06"}, g)
            self.assertAlmostEqual(usd["C06"], usd[first], delta=CM.SAME * usd[first], msg=g)

    def test_the_findings_are_those_of_the_cache_and_of_the_customs_file(self):
        with contextlib.redirect_stdout(io.StringIO()):
            found = json.loads(json.dumps(K.k15(real(), self.latest)))
        key = lambda r: (r["year"], r["side"], r["group"], r["country"])  # noqa: E731
        self.assertEqual(sorted(found, key=key), sorted(self.checks, key=key))
        self.assertTrue(self.checks)
        for r in self.checks:
            self.assertGreaterEqual(r["ratio"], CM.RATIO_MIN)
            self.assertEqual(r["level"] == "flag", "procedures" in r)
            self.assertIn(CM.PROCEDURE["C06"] if r["level"] == "flag" else "times the", r["text"])
        self.assertEqual({r["country"] for r in self.checks if r["level"] == "flag" and r["year"] == 2024}, {"MAR"}, "the case is one dataset, not a habit of UN Comtrade")

    def test_only_the_reviewed_cargoes_are_on_the_pages(self):
        shown = {cid: ("exports" if e["o"] else "imports", e["group"]) for cid, e in self.caveats.items() if e["kind"] == "counted-twice"}
        self.assertEqual(shown, self.shown)
        flagged = {(r["side"], r["group"]) for r in self.checks if r["level"] == "flag" and r["country"] == "MAR" and r["year"] == self.latest}
        self.assertLessEqual(set(shown.values()), flagged)
        # its exports of steel (0.12 Mt), found when the answers were read again in the evening of 30 December 2026: METHODOLOGY.md names them, and no page does before the owner's word
        self.assertLessEqual(flagged, {*CASES.values(), ("exports", "steel")}, "every other cargo of Morocco that two procedures hold twice was reviewed: it is on the pages while the "
                             "customs file holds it")
        qa = read(ROOT, "pipeline", "commodities", "QA.md")
        for r in self.checks:
            self.assertIn(r["text"], qa, "the others are listed for the owner")

    def test_the_file_of_the_pages_is_what_the_registry_builds_today(self):
        built = CV.build(C.clean(pd.read_csv(os.path.join(ROOT, "pipeline", "cache", "baci_flows.csv.gz"))), K.load(), self.latest)
        for cid in CASES:
            self.assertEqual(json.loads(json.dumps(built.get(cid))), self.caveats.get(cid), cid)

    def test_every_figure_of_the_warning_is_one_that_was_read(self):
        for cid, (side, g) in CASES.items():
            e = self.caveats.get(cid)
            if not e:
                continue
            b, y, who = self.cache["years"][str(e["y"])], e["y"], CV.SIDE[side][2]
            r, partners, text = CM.cases(b)[(side, "MAR", g)], CM.partners_of(b, side, "MAR", g), e["text"]
            once = r["declared"] - r["procedures"]["C06"]
            est = sum(x["theirs"] for x in partners.values() if x["theirs"] and x["theirs_estimated"]) / r["partners"]
            guessed = f" ({est:.0%} of it weights estimated by UN Comtrade)" if est >= CV.EST_SAID else ""
            self.assertIn(f"On the {r['pairs']} pairs that both sides declare, the {who} declare {printed(r['partners'])}{guessed} and Morocco {printed(r['own'])}", text)
            self.assertIn(f"; counted once, {printed(once)} in its declaration to UN Comtrade", text)
            if side == "imports":
                self.assertIn(f"Morocco's total in UN Comtrade, {printed(r['declared'])}, is the sum of {printed(r['procedures']['C01'])} cleared for home use and "
                              f"{printed(r['procedures']['C06'])} in inward processing", text)
                named = re.findall(r"(?:: |, )(?:the )?([A-Z][\w ]+?) ([\d.]+) against ([\d.]+) Mt", text)
                self.assertEqual(len(named), CV.NAMED)
                by_name = {re.sub("^the ", "", CV.name(p)): x for p, x in partners.items()}
                for one, theirs, ours in named:
                    self.assertEqual((theirs + " Mt", ours + " Mt"), (printed(by_name[one]["theirs"]), printed(by_name[one]["declared"])), one)
            else:
                self.assertIn(f"in its declaration to UN Comtrade, which holds {printed(r['declared'])}. ", text)
            # the customs file's own figures: for how many of the partners that it holds, with the tonnage of the year before when the cargo rose; whether it has the whole twice
            x, now = customs_of(side, g), customs_of(side, g, y)
            rose = x[y] >= CM.RISE * x[y - 1]
            high, n = sum("v" in q for q in e["pairs"].values()), int((now > 0).sum())
            part = x[y] < CV.TWICE * once / 1e3
            opening = (" in part" if part else "") + (f"{',' if part else ''} for {high} of its {n} {who} here: {CV._printed(x[y])}" if high < n else f": {CV._printed(x[y])} here")
            self.assertIn(f"of {y} are probably counted twice{opening}{f', against {CV._printed(x[y - 1])} in {y - 1}' if rose else ''} (CEPII BACI); counted once", text)
            # each pair: the customs figure is kept, and what it would be once is the country's own declaration without the second procedure
            # the rank of the page, and what it would be with the single count in its place
            other_mt = real()[(real()["group"] == g) & (real()["year"] == y) & (real()[CV.SIDE[side][0]] != "MAR")].groupby(CV.SIDE[side][0])["t"].sum() / 1e6
            self.assertEqual(e["sum"]["rank"], [1 + int((other_mt > v).sum()) for v in (x[y], once / 1e3)], g)
            value = real()[(real()["group"] == g) & (real()["year"] == y) & (real()[CV.SIDE[side][0]] == "MAR")].groupby(CV.SIDE[side][1])["usd"].sum() / 1e6
            again = 0.0
            for p, q in e["pairs"].items():
                s = partners[p]
                if "usd" in q:  # the value is too high by itself: compared with the two values as the tonnage is with the two tonnages
                    self.assertAlmostEqual(q["usd"], value[p], places=3)
                    self.assertAlmostEqual(q["usdOnce"], (sum(s["usd"].values()) - s["usd"]["C06"]) / 1e3, places=3)
                    self.assertGreaterEqual(q["usd"] - max(q["usdOnce"], q.get("usdTheirs", 0.0)), CV.NAMED_EXCESS - 0.001, f"{g} {p}")
                if "v" not in q:
                    self.assertAlmostEqual(now[p], s["theirs"] / 1e3, delta=CV.OWN * s["theirs"] / 1e3, msg=f"{g} {p}")
                    self.assertNotIn("said", q)
                    continue
                self.assertAlmostEqual(q["v"], now[p], places=3)
                self.assertAlmostEqual(q["once"], (s["declared"] - s["procedures"]["C06"]) / 1e3, places=2)
                times = q["v"] / max(q["once"], q.get("theirs", 0.0))
                more = q["v"] > CV.MORE * s["declared"] / 1e3
                self.assertGreaterEqual(times, CV.RAISED - 0.01, f"{g} {p}")
                self.assertEqual(q["said"], "too high" if times < CV.TWICE else "counted more than once" if more else "counted twice", f"{g} {p}")
                again += min(now[p] - (s["declared"] - s["procedures"]["C06"]) / 1e3, s["procedures"]["C06"] / 1e3)
            self.assertGreaterEqual(again, CV.HELD * r["procedures"]["C06"] / 1e3, g)

    def test_the_methodology_gives_the_figures_of_the_files(self):
        # the paragraph is about the reading of 2024: its counts of pairs, its sums and its ranks are those of the files that the pages read
        if self.latest != 2024 or not all(cid in self.caveats for cid in CASES):
            self.skipTest("the warnings of 2024 are not on the pages any more")
        text = " ".join(read(ROOT, "METHODOLOGY.md").split("- **A cargo counted twice (check K15)")[1].split("- **Pipeline gas tonnage**")[0].split())
        b, words = self.cache["years"]["2024"], ("one", "two", "three", "four")
        rising = b["rising"]
        self.assertIn(f"the {sum(rising.values())} cargoes of a country, {rising['imports']} imported and {rising['exports']} exported,", text)
        self.assertIn(f"({b['withProcedures']} of the {b['reporters']} countries of the reading do)", text)
        cases = {(side, g): self.caveats[cid] for cid, (side, g) in CASES.items()}
        rows = re.findall(r"\| (Imports|Exports) of [^|]+? \| ([\d.,]+) \| ([\d.,]+) \| ([\d.,]+) \| (\d+) \| ([\d.,]+) \| ([\d.,]+) \|", text)
        self.assertEqual(len(rows), len(cases))
        found = [(side.lower(), *(float(x.replace(",", "")) for x in cells)) for side, *cells in rows]
        first = {"imports": "C01", "exports": "C03"}
        read_there = [(side, CM.cases(b)[(side, "MAR", g)]) for side, g in cases]
        self.assertEqual(sorted(found), sorted((side, r["declared"], r["procedures"][first[side]], r["procedures"]["C06"], r["pairs"], r["partners"], r["own"]) for side, r in read_there))
        # what is left in the customs file, and the ranks with the single count
        for (side, g), e in cases.items():
            self.assertIn(f"{e['sum']['v'] - e['sum']['once']:.2f}", text, g)
            self.assertIn(f"({e['sum']['v']:.3f} less {e['sum']['once']:.3f})", text, g)
        order = ("first", "second", "third", "fourth")
        for (side, g), of in {("imports", "sulphur"): "second and not first", ("exports", "dap"): "second and not first", ("imports", "ammonia"): "third and not first",
                              ("exports", "npk-two-nutrient"): "fourth and not second", ("exports", "sugar"): "13th and not 8th"}.items():
            now, once = cases[(side, g)]["sum"]["rank"]
            self.assertEqual(of, f"{order[once - 1]} and not {order[now - 1]}" if once <= 4 else f"{once}th and not {now}th", g)
            self.assertIn(of, text)
        self.assertEqual({g for (side, g), e in cases.items() if e["sum"]["rank"] == [1, 1]}, {"monoammonium-phosphate", "superphosphates", "phosphoric-acid"})
        self.assertEqual({g for (side, g), e in cases.items() if e["sum"].get("part")}, {"monoammonium-phosphate", "superphosphates", "phosphoric-acid"})
        # the pairs, by what is said of them
        pairs = [q for e in cases.values() for q in e["pairs"].values()]
        said = collections.Counter(q.get("said") for q in pairs)
        self.assertEqual(said["counted more than once"], 1)
        self.assertIn(f"In tonnes, {said['counted twice']} pairs are counted twice, {words[0]} more than once, {said['too high']} are too high and {said[None]} match. "
                      f"In value, {sum('usdSaid' in q for q in pairs)} are too high or counted twice or more", text)
        # the lists of all goods, in billion dollars, and the other findings
        goods, basket = b["goods"]["MAR"], load(DATA, "countries", "profiles", "MAR.json")["basket"]
        bn = lambda side, k: f"{goods[side][k] / 1e3:.2f}"  # noqa: E731
        self.assertIn(f"total of {bn('imports', 'C00')} billion dollars of imports is {bn('imports', 'C01')} cleared for home use and {bn('imports', 'C06')} in inward processing, that of "
                      f"{bn('exports', 'C00')} billion of exports {bn('exports', 'C03')} outright and {bn('exports', 'C06')} after inward processing", text)
        self.assertIn(f"the lists have {basket['imports']['total']:.1f} and {basket['exports']['total']:.1f} (CEPII BACI)", text)
        watch = [r for r in self.checks if r["level"] == "watch" and r["year"] == 2024]
        self.assertIn(f"The other {'ten' if len(watch) == 10 else len(watch)} findings of the check", text)
        others = {(r["side"], r["group"]) for r in watch if r["country"] == "MAR"}
        self.assertIn(f"{words[len(others) - 1].capitalize()} of them are Morocco's", text)
        self.assertEqual(others, {("exports", "npk"), ("imports", "potash")})
        for side, g in others:
            r = CM.cases(b)[(side, "MAR", g)]["procedures"]
            self.assertRegex(text, f"{r[first[side]]} kt (?:outright|cleared for home use) and {r['C06']} kt (?:after|in) inward processing", g)

    def test_the_moroccan_figures_are_the_cells_of_two_publications(self):
        # the thousands have a point in one and a space in the other, the decimals a comma
        number = lambda s: float(re.sub(r"[.\s]", "", s).replace(",", "."))  # noqa: E731
        oc, ocp = self.said["oc"], self.said["ocp"]
        for x in (oc, ocp):
            self.assertTrue(x["url"].startswith("https://"))
            self.assertTrue(x["page"] and x["publisher"] and x["who"])
        cells = lambda x: [number(c["cell"]) for c in x["cells"]]  # noqa: E731
        self.assertEqual(cells(oc["imports"]), [oc["imports"]["v"], *oc["imports"]["inward"]])
        self.assertEqual(cells(oc["sulphur"]), [oc["sulphur"][k] for k in ("v", "price", "inward")])
        self.assertEqual(cells(oc["ammonia"]), [oc["ammonia"][k] for k in ("v", "inward")])
        self.assertEqual(set(oc["exports"]), {"fertilisers", "phosphoric-acid", "sugar"})
        for g, x in oc["exports"].items():
            self.assertEqual(cells(x), [x[k] for k in ("v", "value", "inward")], g)
        self.assertEqual(cells(ocp["ammonia"]), [ocp["ammonia"]["v"]])
        self.assertIn(f"environ {str(ocp['sulphur']['v']).replace('.', ',')} millions de tonnes à 112 dollars par tonne CFR en {ocp['y']}", ocp["sulphur"]["quote"])
        self.assertEqual(set(ocp["sales"]), {"dap", "monoammonium-phosphate", "superphosphates", "npk-two-nutrient"})
        for g, x in ocp["sales"].items():  # a product has a row for each site and one for the trading companies
            self.assertEqual(sum(cells(x)), x["v"], g)
        for x in [oc["imports"], oc["sulphur"], oc["ammonia"], ocp["ammonia"], *oc["exports"].values(), *ocp["sales"].values()]:
            for cell in x["cells"]:
                self.assertEqual(set(cell), {"p", "table", "column", "row", "cell"})
        # the national statistics count the goods in inward processing inside the total, once: a part of it is never more than it
        self.assertLess(sum(oc["imports"]["inward"]), oc["imports"]["v"])
        for whole, x in [(oc[g]["v"], oc[g]) for g in ("sulphur", "ammonia")] + [(x["value"], x) for x in oc["exports"].values()]:
            self.assertLessEqual(x["inward"], whole)
            self.assertGreater(x["inward"], (1 - CM.SAME) * whole)

    def test_the_two_national_figures_agree_with_the_tonnage_counted_once(self):
        cases = CM.cases(self.cache["years"]["2024"])
        once = {(side, g): (cases[(side, "MAR", g)]["declared"] - cases[(side, "MAR", g)]["procedures"]["C06"]) / 1e3 for side, g in CASES.values()}
        oc, ocp = self.said["oc"], self.said["ocp"]
        self.assertAlmostEqual(oc["sulphur"]["v"] / oc["sulphur"]["price"], once[("imports", "sulphur")], delta=0.01 * once[("imports", "sulphur")])
        for g in ("sulphur", "ammonia"):
            self.assertAlmostEqual(ocp[g]["v"], once[("imports", g)], delta=0.06 * once[("imports", g)])
        for g in ("phosphoric-acid", "sugar"):
            self.assertAlmostEqual(oc["exports"][g]["v"] / 1e3, once[("exports", g)], delta=0.001 * once[("exports", g)], msg=g)
        for g, x in ocp["sales"].items():  # sales in Morocco included, and those of its trading companies abroad
            self.assertAlmostEqual(x["v"] / 1e3, once[("exports", g)], delta=0.06 * once[("exports", g)], msg=g)
        # the office gives one tonnage for all fertilisers: the four counted once are inside it, and their declared totals are nearly twice it
        four, declared = (sum(f(g) for g in ocp["sales"]) for f in (lambda g: once[("exports", g)], lambda g: cases[("exports", "MAR", g)]["declared"] / 1e3))
        self.assertLess(four, oc["exports"]["fertilisers"]["v"] / 1e3)
        self.assertGreater(four, 0.9 * oc["exports"]["fertilisers"]["v"] / 1e3)
        self.assertGreater(declared, 1.8 * oc["exports"]["fertilisers"]["v"] / 1e3)

    def test_the_registry_has_the_words_of_the_builder_for_the_three_sources(self):
        # an entry that stands in the registry is corrected only where the builder says so: a change of its words would otherwise stay in the code
        import build_commodities as B
        ids = (CM.SOURCE_ID, "office-des-changes", "ocp-reference-document")
        committed = load(DATA, "sources.json")
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "sources.json"), "w", encoding="utf-8") as f:
                json.dump([{**s, **{k: "an older text" for k in ("name", "url", "licence", "update", "access", "use")}} if s["id"] in ids else s for s in committed], f)
            with mock.patch.object(B, "DATA", tmp), contextlib.redirect_stdout(io.StringIO()):
                B.update_sources()
            written = {s["id"]: s for s in load(tmp, "sources.json")}
        said = {s["id"]: s for s in committed}
        for sid in ids:
            self.assertEqual(written[sid], said[sid], sid)
        self.assertIn("exports", said["office-des-changes"]["use"])
        self.assertIn("exports", said["ocp-reference-document"]["use"])

    def test_a_lost_file_of_the_moroccan_statements_stops_no_builder_and_leaves_their_addresses(self):
        # the registry is written in the turns of other sources of the monthly job too: a file that cannot be read must not stop them
        import build_commodities as B
        committed = load(DATA, "sources.json")
        both = ("office-des-changes", "ocp-reference-document")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "sources.json")

            def written(registry, statements):
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(registry, f)
                with mock.patch.object(B, "DATA", tmp), mock.patch.object(CV, "morocco", return_value=statements), contextlib.redirect_stdout(io.StringIO()):
                    B.update_sources()
                return {s["id"]: s for s in load(path)}
            for statements in ({}, {"oc": "a typing error", "ocp": {}}):
                found = written(committed, statements)
                self.assertEqual([found[sid] for sid in both], [s for sid in both for s in committed if s["id"] == sid], statements)
            # an entry with no address anywhere is not made, and the others are written
            found = written([s for s in committed if s["id"] not in both], {})
            self.assertFalse(set(both) & set(found))
            self.assertEqual(set(found), {s["id"] for s in committed} - set(both))

    def test_the_customs_figures_are_kept_on_every_page(self):
        y = self.latest
        for side, g in CASES.values():
            pairs = customs_of(side, g, y)
            mine, other = CV.SIDE[side][:2]
            lanes = {l[other]: l["flow"]["v"] for l in load(DATA, "freight", "lanes", g + ".json")["lanes"] if l[mine] == "MAR"}
            self.assertTrue(lanes)
            for p, v in lanes.items():  # a lane drawn for its history has no tonnage in the year
                self.assertAlmostEqual(v, float(pairs.get(p, 0.0)), places=2, msg=f"{g} {p}")

    def test_the_page_of_the_country_has_one_note_and_the_customs_figures(self):
        import build_profiles as P
        places = {g: (k, ek, ik) for k, ek, ik, g, _ in P.PRODUCTS if g} | {g: (g, "exports", "imports") for g in ("sulphur", "sugar")}  # the two cargoes with a page of their own
        page = load(DATA, "countries", "profiles", "MAR.json")
        at = lambda side, g: f"{places[g][0]}/{places[g][1 if side == 'exports' else 2]}"  # noqa: E731  the series of a line in the history files names its table
        elsewhere = {g for side, g in CASES.values() for x in page[side] if x.get("hk") == at(side, g) and x["s"] != "baci"}
        note = CV.country_note(self.caveats, "MAR", elsewhere)
        self.assertEqual(note is not None, bool(self.shown))
        if not note:
            self.assertNotIn("twice", page)
            return
        self.assertEqual({**page["twice"], "rows": [{k: v for k, v in r.items() if k != "k"} for r in page["twice"]["rows"]]}, json.loads(json.dumps(note)))
        pages = {"dap": "phosphate", "monoammonium-phosphate": "phosphate", "superphosphates": "phosphate", "phosphoric-acid": "phosphate", "npk-two-nutrient": "npk", "sugar": "sugar",
                 "sulphur": "sulphur", "ammonia": "urea"}
        self.assertEqual({(r["side"], r["g"], r["k"]) for r in page["twice"]["rows"]}, {(side, g, pages[g]) for side, g in self.shown.values()})
        # no line has a warning of its own on it, and none of the texts stands twice
        texts = [t for e in self.caveats.values() if e["kind"] == "counted-twice" for t in (e["text"], e["partners"])]
        self.assertFalse([t for t in texts if t in json.dumps(page, ensure_ascii=False)])
        self.assertFalse([x for x in page.get("gaps", []) if x["kind"] == "counted-twice"])
        lines = [(side, x) for side in ("exports", "imports") for x in page[side] if "once" in x]
        dear = lambda e: e["sum"].get("usd", 0) > (1 + CV.OWN) * e["sum"].get("usdOnce", 0)  # noqa: E731
        self.assertEqual(len(lines), sum(g not in elsewhere or dear(self.caveats[cid]) for cid, (_, g) in self.shown.items()))
        for side, x in lines:
            for key, was, y in (("v", x["v"], x["y"]), ("usd", x["usd"], x["usdY"])):
                if key in x["once"]:
                    self.assertEqual(y, self.latest)
                    self.assertGreater(was, x["once"][key], x.get("label", x["k"]))
            if "v" in x["once"]:
                self.assertEqual(x["once"].get("part", False), x["v"] < CV.TWICE * x["once"]["v"], x.get("label", x["k"]))
        # the page of a partner has the sentence on its pair on its line, for each pair that is too high and that has a line, and in a field of its own alone: the sentence on
        # its value where the tonnage of the line is another source's
        found, texts = 0, 0
        for path in sorted(glob.glob(os.path.join(DATA, "countries", "profiles", "*.json"))):
            iso, page = os.path.basename(path)[:-5], load(path)
            want = {}
            for cid, (side, g) in self.shown.items():
                if iso in self.caveats[cid]["pairs"]:
                    theirs = "imports" if side == "exports" else "exports"
                    want[theirs, at(theirs, g)] = self.caveats[cid]
            for side in ("exports", "imports"):
                for x in page.get(side) or []:
                    self.assertNotRegex(x.get("n", ""), r" (?:to|from) Morocco in \d{4} are probably", f"{iso} {x['k']}")
                    e = want.get((side, x.get("hk")))
                    said = e and (CV.row_text(e, iso) if x["s"] == "baci" else CV.value_text(e, iso) if x.get("usdY") == e["y"] else None)
                    self.assertEqual(x.get("pair"), said, f"{iso} {x['k']}")
                    found += said is not None
            texts += sum(CV.row_text(e, iso) is not None for e in want.values())
        self.assertGreater(found, 0.8 * texts, "a few partners have no line for so small a tonnage")


if __name__ == "__main__":
    unittest.main()
