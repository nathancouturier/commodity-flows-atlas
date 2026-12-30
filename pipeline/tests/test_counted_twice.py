"""Check K15 and the warning that rests on it: a cargo that a country probably declares twice to UN Comtrade (the case it was written for: Morocco's imports of sulphur and of
ammonia in 2024). In order: the pattern and its limits, the codes read, the reduction of the answers to the tracked cache and the rules of the reading by hand (on small answers
made here), the check and the texts on a small customs file, then the real files: the findings against the cache, the figures of the texts against the cache and against the two
Moroccan publications, and the places of the warning. The site's side is in web/scripts/caveats.test.mjs. No test asks for anything on the network.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_counted_twice.py"
"""
import contextlib
import copy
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
CASES = {"double-sulphur-mar": "sulphur", "double-ammonia-mar": "ammonia"}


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


# Morocco declares 1,000 kt of sulphur, 500 kt under each of two procedures: Kazakhstan 600 (it declares 300), Saudi Arabia 300 (150), the United Arab Emirates 100 (nothing)
MIRRORS = [row("MAR", "M", None, "2503", 1000), row("MAR", "M", "KAZ", "2503", 600), row("MAR", "M", "SAU", "2503", 300), row("MAR", "M", "ARE", "2503", 100),
           row("KAZ", "X", "MAR", "2503", 300), row("SAU", "X", "MAR", "2503", 150),
           # Brazil declares 900 kt of potash, 800 of them on pairs that the sellers declare at 400: far apart, and no breakdown by procedure
           row("BRA", "M", None, "310420", 900), row("BRA", "M", "CAN", "310420", 800), row("BRA", "M", "LAO", "310420", 100), row("CAN", "X", "BRA", "310420", 400),
           # India's wheat rises too, and the two sides agree
           row("IND", "M", None, "1001", 700), row("IND", "M", "AUS", "1001", 700), row("AUS", "X", "IND", "1001", 690),
           # Hungary: 200 kt outside the Union (C03) and 198 kt to its members, for which no procedure is named (C20); the buyers declare half
           row("HUN", "X", None, "2710", 398), row("HUN", "X", "AUT", "2710", 398), row("AUT", "M", "HUN", "2710", 199)]
PROCEDURES = {"M": [row("MAR", "M", None, "2503", 1000), row("MAR", "M", None, "2503", 500, "C01"), row("MAR", "M", None, "2503", 500, "C06")],
              "X": [row("HUN", "X", None, "2710", 398), row("HUN", "X", None, "2710", 200, "C03"), row("HUN", "X", None, "2710", 198, "C20")]}
DETAIL = [row("MAR", "M", p, "2503", v, c) for p, kt in ((None, 1000), ("KAZ", 600), ("SAU", 300), ("ARE", 100)) for c, v in (("C00", kt), ("C01", kt / 2), ("C06", kt / 2))]


def answers(mirrors=MIRRORS, procedures=PROCEDURES, detail=DETAIL):
    """The answers of a reading by their names, as they would stand on disk."""
    out = {f"availability_{Y}": {"data": [{"reporterCode": NUM[c], "isExtendedCustomsCode": c in ("MAR", "HUN"), "firstReleased": f"{Y + 1}-02-03T00:00:00"}
                                          for c in ("MAR", "HUN", "KAZ", "SAU", "BRA", "CAN", "IND", "AUS", "AUT")]}}
    for i, codes in enumerate(F.BATCHES, 1):
        out[f"mirror_{Y}_{i:02d}"] = doc([r for r in mirrors if r["cmdCode"] in codes])
    for flow, rows in procedures.items():
        out[f"procedures_{Y}_{flow}"] = doc(rows)
    out[f"detail_{Y}_MAR"] = doc(detail)
    return out


def customs(rows=None):
    """The customs file of the small world: Kazakhstan as it declares itself, the United Arab Emirates as Morocco declares it, Saudi Arabia with both declarations added."""
    rows = rows or [(Y - 1, "sulphur", "KAZ", "MAR", 300), (Y - 1, "sulphur", "SAU", "MAR", 150), (Y - 1, "sulphur", "ARE", "MAR", 50),
                    (Y, "sulphur", "KAZ", "MAR", 300), (Y, "sulphur", "SAU", "MAR", 450), (Y, "sulphur", "ARE", "MAR", 100),
                    (Y - 1, "potash", "CAN", "BRA", 300), (Y, "potash", "CAN", "BRA", 800), (Y, "potash", "LAO", "BRA", 100),
                    (Y - 1, "wheat", "AUS", "IND", 100), (Y, "wheat", "AUS", "IND", 695),
                    (Y - 1, "refined-products", "HUN", "AUT", 100), (Y, "refined-products", "HUN", "AUT", 398)]
    return pd.DataFrame([{"year": y, "group": g, "o": o, "d": d, "t": kt * 1e3} for y, g, o, d, kt in rows])


def block(**kw):
    a = answers(**kw)
    with mock.patch.dict(CM.REVIEWED, {"MAR": ("sulphur",)}, clear=True):
        return F.reduce_year(Y, a.__getitem__, customs(), f"{Y + 1}-03-04")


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
        reviewed = {f"double-{g}-{d.lower()}": g for d, gs in CM.REVIEWED.items() for g in gs}
        self.assertEqual(reviewed, CASES)
        self.assertEqual({r[0]: (r[2], r[4]) for r in CV.REGISTRY if r[1] == "counted-twice"}, {cid: (g, cid[-3:].upper()) for cid, g in reviewed.items()})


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
        self.assertEqual(b["rising"], {"imports": 4, "exports": 5})
        cs = CM.cases(b)
        self.assertEqual({k: cs[("imports", "MAR", "sulphur")][k] for k in ("declared", "own", "partners", "pairs", "procedures")},
                         {"declared": 1000.0, "own": 900.0, "partners": 450.0, "pairs": 2, "procedures": {"C01": 500.0, "C06": 500.0}})
        self.assertEqual(cs[("imports", "BRA", "potash")]["pairs"], 1)
        self.assertIsNone(cs[("imports", "BRA", "potash")]["procedures"])
        self.assertEqual(cs[("exports", "HUN", "refined-products")]["procedures"], {"C03": 200.0, "C20": 198.0})
        self.assertEqual((b["reporters"], b["withProcedures"], b["firstReleased"], b["read"]), (9, 2, {"MAR": f"{Y + 1}-02-03"}, f"{Y + 1}-03-04"))
        self.assertEqual(b["detail"]["MAR"]["sulphur"], [["KAZ", 600.0, {"C01": 300.0, "C06": 300.0}, 300.0, False], ["SAU", 300.0, {"C01": 150.0, "C06": 150.0}, 150.0, False],
                                                         ["ARE", 100.0, {"C01": 50.0, "C06": 50.0}, None, False]])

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
        with mock.patch.object(fetch, "request", request), mock.patch.object(F, "customs_file", customs), mock.patch.dict(CM.REVIEWED, {"MAR": ("sulphur",)}, clear=True), \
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
                         {("imports", "MAR", "sulphur"): "flag", ("imports", "BRA", "potash"): "watch", ("exports", "HUN", "refined-products"): "watch"})
        self.assertEqual(said, "")
        r = next(x for x in found if x["country"] == "MAR")
        self.assertEqual((r["value"], r["before"], r["declared"], r["own"], r["reference"], r["pairs"], r["ratio"], r["cover"]), (0.85, 0.5, 1.0, 0.9, 0.45, 2, 2.0, 0.9))
        self.assertEqual(r["procedures"], {"C01": 0.5, "C06": 0.5})
        self.assertEqual(r["sellers"]["KAZ"], {"declared": 0.6, "procedures": {"C01": 0.3, "C06": 0.3}, "seller": 0.3})
        self.assertIsNone(r["sellers"]["ARE"]["seller"])
        self.assertIn("probably counted twice", r["text"])
        for w in found:
            if w["level"] == "watch":
                self.assertNotIn("twice", w["text"], "two declarations far apart do not prove a double count")
                self.assertNotIn("procedures", w)
                self.assertNotIn("sellers", w)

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
        self.assertEqual(len(found), 3, "the findings of the year read stay")
        more = pd.concat([customs(), customs([(Y, "corn", "USA", "MEX", 900)])])
        found, said = k15(df=more)
        self.assertIn("2 cargoes rise", said)
        self.assertIn("imports MEX corn", said)
        self.assertEqual(len(found), 3)

    def test_the_run_of_the_checks_goes_on_without_the_cache(self):
        with mock.patch.object(CM, "CACHE_FILE", "/nowhere/c.json"), mock.patch.object(CM, "load", side_effect=FileNotFoundError("x")), contextlib.redirect_stdout(io.StringIO()):
            ran = []
            found = K.run(SMALL(), Y, raw="/nowhere", ran=ran)
        self.assertNotIn("K15", ran)
        self.assertEqual([r for r in found if r["check"] == "K15"], [])


def SMALL():
    """The small customs file with the columns that the other checks read."""
    df = customs()
    return df.assign(usd=df["t"] * 100.0, mode="sea", imputed=False, flag="", uv=100.0)


# ------------------------------------------------------------------------------------------------ the texts
SMALL_TEXT = (
    f"Morocco's sulphur imports of {Y} are probably counted twice: 0.85 Mt here, against 0.5 Mt in {Y - 1} (CEPII BACI). On the 2 pairs that both sides declare, the sellers "
    f"declare 0.45 Mt and Morocco 0.9 Mt: Kazakhstan 0.3 against 0.6 Mt, Saudi Arabia 0.15 against 0.3 Mt (source: UN Comtrade, read on 4 March {Y + 1}). Morocco's total in UN "
    "Comtrade, 1 Mt, is the sum of 0.5 Mt cleared for home use and 0.5 Mt in inward processing (goods to be processed and exported again): nearly the same tonnes from the same "
    "sellers. Counted once, the imports are 0.5 Mt in UN Comtrade. The atlas keeps the customs figures; those of Kazakhstan match the sellers' own declarations and are not doubled.")


class TheTexts(unittest.TestCase):
    def entry(self, b=None, df=None, year=Y, national=CV._national):
        df = customs() if df is None else df
        return CV._counted_twice("sulphur", "MAR", national)(CV.Ctx(df, k15(b, df)[0], year, None))

    def test_the_text_says_what_was_read_and_nothing_else(self):
        e = self.entry()
        self.assertEqual(e["text"], SMALL_TEXT)
        self.assertEqual(e["short"], f"Morocco's sulphur imports of {Y} are probably counted twice: 0.85 Mt here (CEPII BACI). Counted once, they are 0.5 Mt in Morocco's declaration "
                                     "to UN Comtrade")
        self.assertEqual(e["exporters"], f"Morocco's sulphur imports of {Y} are probably counted twice, so the exports of most of its sellers are too high here (CEPII BACI). Against "
                                         "Morocco's declaration to UN Comtrade counted once, the excess is about 0.3 Mt for Saudi Arabia and 0.05 Mt for the United Arab Emirates (the "
                                         "warning of the table of importers has the sellers' own declarations). The figures of Kazakhstan match their own declarations.")
        self.assertEqual(e["y"], Y)

    def test_each_pair_says_which_figure_the_customs_file_has(self):
        p = self.entry()["pairs"]
        self.assertEqual({o: (x.get("v"), x.get("once")) for o, x in p.items()}, {"KAZ": (None, None), "SAU": (0.45, 0.15), "ARE": (0.1, 0.05)})
        self.assertEqual(p["KAZ"]["n"], f"The 0.3 Mt to Morocco in {Y} match Kazakhstan's own declaration (CEPII BACI). In UN Comtrade Morocco declares 0.6 Mt from Kazakhstan, 0.3 Mt "
                                        "cleared for home use and 0.3 Mt in inward processing, probably the same cargo twice, and Kazakhstan declares 0.3 Mt")
        self.assertEqual(p["SAU"]["n"], f"The 0.45 Mt to Morocco in {Y} are probably counted more than once (CEPII BACI). In UN Comtrade Morocco declares 0.3 Mt from Saudi Arabia, 0.15 Mt "
                                        "cleared for home use and 0.15 Mt in inward processing, and Saudi Arabia declares 0.15 Mt")
        self.assertTrue(p["ARE"]["n"].endswith("and there is no declaration by the United Arab Emirates"))
        self.assertIn("probably counted twice (CEPII BACI)", p["ARE"]["n"])

    def test_the_entry_lives_only_while_the_check_fires_for_the_latest_year(self):
        self.assertIsNone(self.entry(year=Y + 1), "the reading is about another year")
        b = block()
        for r in b["cases"]:
            if r[1] == "MAR":
                r[-1] = {"C01": 990.0, "C06": 10.0}
        self.assertIsNone(self.entry(b), "the two procedures no longer hold the same tonnes: a watch is not shown")
        plain = CV.build(SMALL(), [], Y, psd=None)
        self.assertEqual([c for c, e in plain.items() if e["kind"] == "counted-twice"], [])
        made = CV.build(SMALL(), k15()[0], Y, psd=None)
        self.assertEqual([c for c, e in made.items() if e["kind"] == "counted-twice"], ["double-sulphur-mar"])
        self.assertEqual({k: made["double-sulphur-mar"][k] for k in ("group", "o", "d", "check")}, {"group": "sulphur", "o": None, "d": "MAR", "check": "K15"})

    def test_a_customs_file_that_was_corrected_has_no_warning(self):
        once = {o: v["declared"] - v["procedures"].get("C06", 0.0) for o, v in CM.partners_of(block(), "MAR", "sulphur").items()}
        df = customs()
        mine = (df["year"] == Y) & (df["group"] == "sulphur") & (df["d"] == "MAR")
        df.loc[mine, "t"] = df[mine]["o"].map(once) * 1e3
        found, _ = k15(df=df)
        self.assertIn(("imports", "MAR", "sulphur", "flag"), {(r["side"], r["country"], r["group"], r["level"]) for r in found}, "the reading of the declaration is what it was")
        self.assertEqual((CV.counted_twice(df, found), CV.twice_totals(df, found), CV.twice_marks(df, found)), ({}, {}, {}))
        self.assertIsNone(self.entry(df=df))

    def test_the_national_figures_stand_in_clauses_of_their_own(self):
        said = {"oc": {"publisher": "Office des Changes", "who": "Morocco's exchange office", "report": Y + 1, "y": Y, "sulphur": {"v": 1100, "inward": 1099, "u": "million dirhams", "price": 2000}},
                "ocp": {"publisher": "OCP S.A.", "who": "the phosphate company", "report": Y + 1, "y": Y, "sulphur": {"v": 0.6, "approx": "about", "u": "Mt", "what": "imported"}}}
        with mock.patch.object(CV, "morocco", lambda: said):
            text = self.entry()["text"]
        for clause in (f" The Office des Changes, Morocco's exchange office, counts them once: 1,100 million dirhams, of which 1,099 in inward processing (annual report {Y + 1}).",
                       "; 0.55 Mt at the average price of the Office des Changes (Atlas calculation)",
                       f"; OCP S.A., the phosphate company, gives about 0.6 Mt imported in {Y} (reference document for {Y + 1})"):
            self.assertEqual(text.count(clause), 1, clause)
            text = text.replace(clause, "")
        self.assertEqual(text, SMALL_TEXT, "nothing else of the text rests on them")
        for broken in ({}, {"oc": {}, "ocp": {}}, {**said, "ocp": {**said["ocp"], "y": Y - 1}}):
            with mock.patch.object(CV, "morocco", lambda b=broken: b):
                self.assertEqual(self.entry()["text"], SMALL_TEXT)

    def test_an_entry_for_the_pair_wins_over_one_for_the_cargo_and_that_over_one_for_the_origin(self):
        active = {"origin": {"group": "sulphur", "o": "KAZ", "d": None}, "cargo": {"group": "sulphur", "o": None, "d": "MAR", "pairs": {"KAZ": {}, "SAU": {}}},
                  "pair": {"group": "sulphur", "o": "SAU", "d": "MAR"}}
        for turned in (active, dict(reversed(list(active.items())))):
            self.assertEqual(CV.lookup(turned, "sulphur", "KAZ", "MAR"), "cargo")
            self.assertEqual(CV.lookup(turned, "sulphur", "SAU", "MAR"), "pair")
            self.assertEqual(CV.lookup(turned, "sulphur", "KAZ", "CHN"), "origin")
            self.assertIsNone(CV.lookup(turned, "sulphur", "POL", "MAR"), "a seller whose cargo is not in question")
            self.assertIsNone(CV.lookup(turned, "ammonia", "KAZ", "MAR"))


# ------------------------------------------------------------------------------------------------ the builders
class TheBuilders(unittest.TestCase):
    def test_the_second_count_of_a_passage_or_a_corridor(self):
        import build_freight as BF
        again = BF.second_counts(customs(), k15()[0])
        self.assertEqual({k: round(v, 3) for k, v in again.items()}, {("sulphur", "SAU", "MAR", Y): 0.667, ("sulphur", "ARE", "MAR", Y): 0.5})
        rows = [("sulphur", "SAU", "MAR", 0.45), ("sulphur", "ARE", "MAR", 0.1), ("sulphur", "KAZ", "MAR", 0.3), ("sulphur", "SAU", "CHN", 9.0)]
        v, words = BF.second_count(again, rows, Y)
        self.assertAlmostEqual(v, 0.35)
        self.assertEqual(words, f"Morocco's sulphur imports of {Y} are probably counted twice")
        self.assertIsNone(BF.second_count(again, rows, Y - 1), "another year")
        self.assertIsNone(BF.second_count(again, [("sulphur", "ARE", "MAR", 0.08)], Y), "too little to say")
        self.assertIsNone(BF.second_count({}, rows, Y))

    def test_the_history_of_a_lane_tells_the_two_reasons_of_a_checked_year_apart(self):
        import build_lanes as BL
        years = [2022, 2023, 2024]
        self.assertEqual(BL.hist_note({"2024": "check"}, years, twice=("2024",)), "Probably counted twice in 2024 (see the notes)")
        self.assertEqual(BL.hist_note({"2023": "check"}, years), "Checked against USDA PSD for 2023 (see the notes)")
        self.assertEqual(BL.hist_note({"2023": "check", "2024": "check"}, years, twice=("2024",)),
                         "Checked against USDA PSD for 2023 (see the notes); probably counted twice in 2024 (see the notes)")
        marks = CV.twice_marks(customs(), k15()[0])
        self.assertEqual({k[1] for k in marks}, {"SAU", "ARE"}, "the seller whose own declaration the customs file has is not marked")
        self.assertEqual(marks[("sulphur", "SAU", "MAR", Y)][1], "Probably counted twice: 0.15 Mt counted once (Morocco's declaration, UN Comtrade)")
        self.assertEqual(list(CV.twice_totals(customs(), k15()[0])), [("sulphur", Y)])

    def tables(self, y=Y):
        fig = lambda v: {"v": v, "u": "Mt", "y": y, "s": "baci"}  # noqa: E731
        table = lambda rows: {"y": y, "s": "baci", "n": "the table", "rows": [{"c": c, "v": v} for c, v in rows]}  # noqa: E731
        return {"exports": table([("SAU", 9.0), ("KAZ", 5.0), ("CHN", 1.0)]), "imports": table([("MAR", 0.85), ("CHN", 0.5)]), "summary": {"exports": fig(15.0)}}

    def test_the_two_tables_of_a_page_have_a_warning_each_and_no_figure_changes(self):
        import build_commodities as B
        made = CV.build(SMALL(), k15()[0], Y, psd=None)
        baci = mock.Mock(caveats=made)
        docs = {"sulphur": self.tables()}
        before = copy.deepcopy(docs)
        B.counted_twice_notes(docs, baci)
        d, e = docs["sulphur"], made["double-sulphur-mar"]
        self.assertEqual((d["imports"]["caveat"], d["exports"]["caveat"]), (e["text"], e["exporters"]))
        self.assertEqual((d["imports"]["caveatYears"], d["exports"]["caveatYears"]), ([Y], [Y]))
        self.assertEqual({r["c"]: r.get("n") for r in d["exports"]["rows"]}, {"SAU": e["pairs"]["SAU"]["n"], "KAZ": None, "CHN": None})
        self.assertTrue(d["summary"]["exports"]["n"].endswith(e["short"]))
        figures = lambda x: [[(r["c"], r["v"]) for r in x["sulphur"][s]["rows"]] for s in ("exports", "imports")] + [x["sulphur"]["summary"]["exports"]["v"]]  # noqa: E731
        self.assertEqual(figures(docs), figures(before))
        # a table of another year than the reading keeps its figures and gets nothing
        docs = {"sulphur": self.tables(Y + 1)}
        before = copy.deepcopy(docs)
        B.counted_twice_notes(docs, baci)
        self.assertEqual(docs, before)
        # the general rule of the registry leaves these entries to the function above
        B.registry_caveats(docs, baci)
        self.assertEqual(docs, before)

    def test_the_warning_of_a_table_goes_on_the_line_of_the_country_it_opens_with(self):
        import build_profiles as P
        e, names = CV.build(SMALL(), k15()[0], Y, psd=None)["double-sulphur-mar"], {"MAR": "Morocco", "SAU": "Saudi Arabia", "KAZ": "Kazakhstan"}
        for text in (e["text"], e["exporters"]):
            self.assertTrue(P.caveat_concerns({"caveat": text}, "MAR", names))
            self.assertFalse(P.caveat_concerns({"caveat": text}, "SAU", names))


# ------------------------------------------------------------------------------------------------ the real files
_FRAME = {}


def real():
    if not _FRAME:
        _FRAME["df"] = C.customs_frame(C.clean(pd.read_csv(os.path.join(ROOT, "pipeline", "cache", "baci_flows.csv.gz"))))
    return _FRAME["df"]


def printed(v):
    """Three significant digits and the unit, as the texts print a tonnage given in thousand tonnes."""
    return f"{v / 1e3:.3g} Mt"


class TheRealFiles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cache, cls.caveats, cls.checks = CM.load(), load(DATA, "freight", "caveats.json"), [r for r in K.load() if r["check"] == "K15"]
        cls.latest = load(DATA, "freight", "lanes", "sulphur.json")["y"]
        cls.said = load(CV.MOROCCO_FILE)

    def test_the_cache_holds_sums_with_the_credit_of_the_source(self):
        self.assertEqual((self.cache["source"], self.cache["credit"], self.cache["unit"]), ("UN Comtrade", "Source: UN Comtrade.", "thousand tonnes, net weight"))
        self.assertLess(os.path.getsize(CM.CACHE_FILE), 60_000, "a few hundred sums, not records")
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
        for g in CM.REVIEWED["MAR"]:
            r = CM.cases(b)[("imports", "MAR", g)]
            self.assertEqual(CM.same_tonnes(r["procedures"]), ("C01", "C06"), g)
            sellers = CM.partners_of(b, "MAR", g)
            self.assertAlmostEqual(sum(x["declared"] for x in sellers.values()), r["declared"], delta=0.01 * r["declared"])
            both = [x for x in sellers.values() if x["seller"] is not None]
            self.assertIn(r["pairs"] - len(both), (0, 1), "a pair of less than 50 tonnes has no row of its own")
            self.assertAlmostEqual(sum(x["declared"] for x in both), r["own"], delta=0.5)
            self.assertAlmostEqual(sum(x["seller"] for x in both), r["partners"], delta=0.5)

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
        shown = {cid: e["group"] for cid, e in self.caveats.items() if e["kind"] == "counted-twice"}
        self.assertEqual(shown, CASES if str(self.latest) in self.cache["years"] else {})
        flagged = {(r["country"], r["group"]) for r in self.checks if r["level"] == "flag" and r["side"] == "imports"}
        for cid, g in shown.items():
            self.assertIn((cid[-3:].upper(), g), flagged)
        qa = read(ROOT, "pipeline", "commodities", "QA.md")
        for r in self.checks:
            self.assertIn(r["text"], qa, "the others are listed for the owner")

    def test_the_file_of_the_pages_is_what_the_registry_builds_today(self):
        built = CV.build(C.clean(pd.read_csv(os.path.join(ROOT, "pipeline", "cache", "baci_flows.csv.gz"))), K.load(), self.latest)
        for cid in CASES:
            self.assertEqual(json.loads(json.dumps(built.get(cid))), self.caveats.get(cid), cid)

    def test_every_figure_of_the_warning_is_one_that_was_read(self):
        for cid, g in CASES.items():
            e = self.caveats.get(cid)
            if not e:
                continue
            b = self.cache["years"][str(e["y"])]
            r, sellers = CM.cases(b)[("imports", "MAR", g)], CM.partners_of(b, "MAR", g)
            text = e["text"]
            self.assertIn(f"On the {r['pairs']} pairs that both sides declare, the sellers declare {printed(r['partners'])} and Morocco {printed(r['own'])}: ", text)
            self.assertIn(f"Morocco's total in UN Comtrade, {printed(r['declared'])}, is the sum of {printed(r['procedures']['C01'])} cleared for home use and "
                          f"{printed(r['procedures']['C06'])} in inward processing", text)
            named = re.findall(r"(?:: |, )(?:the )?([A-Z][\w ]+?) ([\d.]+) against ([\d.]+) Mt", text)
            self.assertEqual(len(named), CV.NAMED)
            by_name = {re.sub("^the ", "", CV.name(o)): x for o, x in sellers.items()}
            for who, theirs, ours in named:
                self.assertEqual((theirs + " Mt", ours + " Mt"), (printed(by_name[who]["seller"]), printed(by_name[who]["declared"])), who)
            self.assertIn(f"Counted once, the imports are {printed(r['declared'] - r['procedures']['C06'])} in UN Comtrade", text)
            # the customs file's own figures, before and after the jump
            x = real()[(real()["group"] == g) & (real()["d"] == "MAR")].groupby("year")["t"].sum() / 1e6
            self.assertIn(f"{CV._printed(x[e['y']])} here, against {CV._printed(x[e['y'] - 1])} in {e['y'] - 1} (CEPII BACI)", text)
            # each pair: the customs figure is kept, and what it would be once is the importer's own declaration without the second procedure
            for o, p in e["pairs"].items():
                if "v" in p:
                    v = real()[(real()["group"] == g) & (real()["d"] == "MAR") & (real()["o"] == o) & (real()["year"] == e["y"])]["t"].sum() / 1e6
                    self.assertAlmostEqual(p["v"], v, places=3)
                    self.assertAlmostEqual(p["once"], (sellers[o]["declared"] - sellers[o]["procedures"]["C06"]) / 1e3, places=2)
                    self.assertGreaterEqual(p["v"], CV.TWICE * p["once"])

    def test_the_moroccan_figures_are_the_cells_of_two_publications(self):
        number = lambda s: float(s.replace(".", "").replace(",", "."))  # noqa: E731  (the thousands have a point, the decimals a comma)
        oc, ocp = self.said["oc"], self.said["ocp"]
        for x in (oc, ocp):
            self.assertTrue(x["url"].startswith("https://"))
            self.assertTrue(x["page"] and x["publisher"] and x["who"])
        cells = lambda x: [number(c["cell"]) for c in x["cells"]]  # noqa: E731
        self.assertEqual(cells(oc["imports"]), [oc["imports"]["v"], *oc["imports"]["inward"]])
        self.assertEqual(cells(oc["sulphur"]), [oc["sulphur"][k] for k in ("v", "price", "inward")])
        self.assertEqual(cells(oc["ammonia"]), [oc["ammonia"][k] for k in ("v", "inward")])
        self.assertEqual(cells(ocp["ammonia"]), [ocp["ammonia"]["v"]])
        self.assertIn(f"environ {str(ocp['sulphur']['v']).replace('.', ',')} millions de tonnes à 112 dollars par tonne CFR en {ocp['y']}", ocp["sulphur"]["quote"])
        for x in [*oc["imports"]["cells"], *oc["sulphur"]["cells"], *oc["ammonia"]["cells"], *ocp["ammonia"]["cells"]]:
            self.assertEqual(set(x), {"p", "table", "column", "row", "cell"})
        # the national statistics count the goods in inward processing inside the total, once: a part of it is never more than it
        self.assertLess(sum(oc["imports"]["inward"]), oc["imports"]["v"])
        for g in CASES.values():
            self.assertLessEqual(oc[g]["inward"], oc[g]["v"])
            self.assertGreater(oc[g]["inward"], 0.99 * oc[g]["v"])

    def test_the_two_national_figures_agree_with_the_tonnage_counted_once(self):
        once = {g: CM.cases(self.cache["years"]["2024"])[("imports", "MAR", g)]["procedures"]["C01"] / 1e3 for g in CASES.values()}
        oc, ocp = self.said["oc"], self.said["ocp"]
        self.assertAlmostEqual(oc["sulphur"]["v"] / oc["sulphur"]["price"], once["sulphur"], delta=0.01 * once["sulphur"])
        for g in once:
            self.assertAlmostEqual(ocp[g]["v"], once[g], delta=0.06 * once[g])

    def test_the_customs_figures_are_kept_on_every_page(self):
        df, y = real(), self.latest
        for g in CASES.values():
            pairs = df[(df["group"] == g) & (df["d"] == "MAR") & (df["year"] == y)].groupby("o")["t"].sum() / 1e6
            lanes = {l["o"]: l["flow"]["v"] for l in load(DATA, "freight", "lanes", g + ".json")["lanes"] if l["d"] == "MAR"}
            self.assertTrue(lanes)
            for o, v in lanes.items():  # a lane drawn for its history has no tonnage in the year
                self.assertAlmostEqual(v, float(pairs.get(o, 0.0)), places=2, msg=f"{g} {o}")


if __name__ == "__main__":
    unittest.main()
