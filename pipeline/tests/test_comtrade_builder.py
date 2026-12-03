"""
India's imports in the monthly files of the lanes: the tracked cache of UN Comtrade's answers (read by hand) and what build_lanes_monthly.py makes of it.

The reader and its rules (the pace, the stops, the key that is nowhere) are tested in test_comtrade_monthly.py. Here nothing makes a request and the builder reads
tracked files only; the expected values are worked out in this file from the cache, the lane files and the extract of CEPII BACI with its own code, so that no
month, count or ratio is typed. A test that reads a page or a set of answers saved outside the repository finds it through the variable SAVED_PAGES (saved_pages.py)
and skips, with a message that says what to set, when the variable does not name a folder that holds it.
"""
import copy
import csv
import gzip
import json
import os
import re
import shutil
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
for sub in ("pipeline", "pipeline/trade", "pipeline/freight", "pipeline/tests"):
    sys.path.insert(0, os.path.join(ROOT, sub))

import build_lanes_monthly as B  # noqa: E402
import fetch_comtrade as T  # noqa: E402
import monthly_codes as MC  # noqa: E402
from common import fetch  # noqa: E402
import saved_pages as SP  # noqa: E402
from test_census_first_load import kt  # noqa: E402
from test_monthly_trade import CODE_FIX, build_tree  # noqa: E402

CACHE = os.path.join(ROOT, "pipeline", "cache")
OUT = os.path.join(ROOT, "data", "freight", "lanes-monthly")
CHECKS = os.path.join(CACHE, "monthly_trade_checks.json")
CSV = os.path.join(CACHE, "monthly_comtrade.csv.gz")
META = os.path.join(CACHE, "monthly_comtrade_meta.json")
AVAILABILITY = "availability_699.json"    # the answers as received on the day of the reading are kept outside the repository, in the folder that holds this file


def saved_answers():
    """The folder of the answers as received (the folder of SAVED_PAGES that holds the availability list), or None."""
    path = SP.find(AVAILABILITY)
    return os.path.dirname(path) if path else None


SAVED_ANSWERS = saved_answers()
HAS_CACHE = os.path.exists(CSV) and os.path.exists(META)


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def lane_doc(g):
    return load(os.path.join(ROOT, "data", "freight", "lanes", f"{g}.json"))


def quantile(values, q):
    """The q-quantile by linear interpolation between the order statistics, written here and not taken from the builder."""
    v = sorted(values)
    pos = (len(v) - 1) * q
    lo = int(pos)
    return v[lo] if lo == pos else v[lo] + (v[lo + 1] - v[lo]) * (pos - lo)


def by_partner(cache, g):
    """{partner: {month: kg}} of a group of the cache (a month with no weight is not in it)."""
    out = {}
    for (m, grp, p), kg in cache.rows.items():
        if grp == g and kg > 0:
            out.setdefault(p, {})[m] = kg
    return out


def baci_into_india(group, base):
    """{origin: kt} of the raw extract of CEPII BACI for the imports of India in the base year, worked out here."""
    out = {}
    with gzip.open(os.path.join(CACHE, "baci_flows.csv.gz"), "rt", encoding="utf-8", newline="") as f:
        for rec in csv.DictReader(f):
            if rec["group"] == group and rec["year"] == str(base) and rec["d"] == "IND" and rec["o"] != "IND" and rec["t"]:
                o = CODE_FIX.get(rec["o"], rec["o"])      # the extract's code for Taiwan is read as Taiwan
                out[o] = out.get(o, 0.0) + float(rec["t"]) / 1000.0
    return out


def india_series(doc):
    return [s for s in doc["series"] if s["r"] == "IND"]


def india_reporter(doc):
    return next((r for r in doc["reporters"] if r["r"] == "IND"), None)


@unittest.skipUnless(HAS_CACHE, "the cache of the reading by hand is not here")
class TheTrackedCache(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cache = T.read_cache(CSV, META)
        cls.scope = MC.comtrade_scope(ROOT)

    def test_the_cache_is_the_atlas_own_sums_in_the_columns_of_the_reader_with_no_value_in_dollars_and_under_the_rows_the_go_allows(self):
        with gzip.open(CSV, "rt", encoding="utf-8", newline="") as f:
            rows = list(csv.reader(f))
        self.assertEqual(rows[0], T.FIELDS)
        self.assertFalse(re.search(r"usd|value|cif|fob|qty|wgt", ",".join(rows[0]), re.I))
        self.assertGreater(len(rows) - 1, 0)
        self.assertLess(len(rows) - 1, 20_000, "the go: the sums of a limited amount, never the records as received")
        self.assertLessEqual(T.MAX_CACHE_ROWS, 20_000)
        for r in rows[1:]:
            self.assertEqual(r[1:3], ["IND", "M"])
            self.assertTrue(r[5].isdigit() and int(r[5]) > 0, r)

    def test_the_file_is_the_one_the_reader_writes_byte_for_byte_from_its_own_rows(self):
        data, meta = T.cache_bytes(self.cache)
        with open(CSV, "rb") as f:
            self.assertEqual(f.read(), data)
        with open(META, "rb") as f:
            self.assertEqual(f.read(), meta)

    def test_every_row_is_a_group_of_the_scope_and_a_partner_the_atlas_carries_that_is_not_india(self):
        known = MC.atlas_iso3(ROOT)
        for (m, g, p), kg in self.cache.rows.items():
            self.assertIn(g, self.scope["in"], (m, g, p))
            self.assertIn(p, known)
            self.assertNotEqual(p, MC.IND)
            self.assertRegex(m, r"^\d{4}-(0[1-9]|1[0-2])$")
            self.assertGreaterEqual(m, self.cache.meta["window_from"])

    def test_the_meta_says_that_it_was_read_by_hand_and_what_the_first_answer_showed_of_the_filters(self):
        meta = self.cache.meta
        self.assertEqual(meta["by"], "hand")
        self.assertEqual(meta["reporter"], {"code": MC.COMTRADE_REPORTER, "iso3": MC.IND})
        self.assertEqual(meta["window_from"], T.WINDOW_FROM)
        f = meta["filters"]
        self.assertEqual([f["partner2Code"], f["motCode"], f["customsCode"]], [v for _, v in T.FILTERS])
        self.assertIs(f["honoured"], True)
        self.assertEqual(f["periods_asked"], T.PERIODS_PER_REQUEST)
        self.assertIs(f["window_honoured"], True)

    def test_every_group_of_the_cache_is_described_in_the_meta_as_the_rows_show_it(self):
        meta = self.cache.meta
        self.assertEqual(sorted(meta["groups"]), self.cache.groups())
        for g in self.cache.groups():
            info = meta["groups"][g]
            months = self.cache.months(g)
            self.assertEqual(info["to"], months[-1], g)
            self.assertEqual(info["months"], len(months), g)
            self.assertEqual(info["rows"], sum(1 for k in self.cache.rows if k[1] == g), g)
            self.assertEqual(info["asked"], MC.comtrade_codes_of(g), g)
            self.assertEqual(len(info["codes"]), len(info["asked"]), g)
            self.assertRegex(info["read"], r"^\d{4}-\d{2}-\d{2}$")
            self.assertTrue(set(info["codes"]) <= set(sum(meta["read"].values(), [])), f"{g}: its codes are listed under a date of reading")
            self.assertIn(info["read"], meta["read"], g)
            self.assertIn(info["to"].replace("-", ""), meta["released"], f"{g}: the availability list gives the day its latest month was released")
            base = lane_doc(g)["y"]
            self.assertTrue(any(m.startswith(str(base)) for m in months), f"{g}: a group is written only with a value in the base year")

    def test_a_partner_the_atlas_cannot_name_is_listed_with_its_weight_and_is_not_in_the_cache(self):
        for g, listed in self.cache.meta["dropped"].items():
            for iso, e in listed.items():
                self.assertGreater(e["kg"], 0, (g, iso))
                self.assertFalse(any(k[1] == g and k[2] == iso for k in self.cache.rows), (g, iso))

    @unittest.skipUnless(SAVED_ANSWERS, SP.message(AVAILABILITY))
    def test_the_cache_is_what_the_readers_own_logic_gives_from_the_answers_as_received_and_no_request_is_made(self):
        avail = load(os.path.join(SAVED_ANSWERS, "availability_699.json"))
        periods, released = T.availability_periods(avail)
        groups = self.cache.groups()
        dates = sorted({i["read"] for i in self.cache.meta["groups"].values()})
        self.assertEqual(len(dates), 1, "one reading made the cache")
        fresh = T.Cache()
        refused = mock.Mock(side_effect=AssertionError("a rebuild from the answers on disk asks for nothing"))
        with mock.patch.object(fetch, "request", refused), mock.patch.object(fetch, "get_json", refused), mock.patch.object(fetch, "get_text", refused):
            out = T.run(fresh, [g for g in self.scope["first"] if g in groups] + [g for g in groups if g not in self.scope["first"]], periods, released,
                        T.ask_from_files(SAVED_ANSWERS), root=ROOT, raw_dir=None, read_date=dates[0])
        self.assertEqual(out["refused"], {})
        self.assertEqual(sorted(out["read"]), groups)
        self.assertEqual(T.cache_bytes(fresh), T.cache_bytes(self.cache))
        refused.assert_not_called()

    @unittest.skipUnless(SAVED_ANSWERS, SP.message(AVAILABILITY))
    def test_the_sums_are_recomputed_from_the_answers_as_received_with_a_second_reading_of_them(self):
        # worked out here, not with the reader: the rows of partner2 World, every mode of transport and customs procedure C00, summed over the codes of the group
        by_code = {}
        for name in sorted(os.listdir(SAVED_ANSWERS)):
            m = re.match(r"^(\d+)_\d{6}-\d{6}\.json$", name)
            if m:
                by_code.setdefault(m.group(1), []).append(load(os.path.join(SAVED_ANSWERS, name)))
        from clean import CODE_FIX
        numeric = MC.partner_numeric(ROOT)
        known = MC.atlas_iso3(ROOT)
        for g in self.cache.groups():
            info = self.cache.meta["groups"][g]
            want = {}
            for code in info["codes"]:
                for doc in by_code[code]:
                    for r in doc["data"]:
                        if r["partner2Code"] == 0 and r["motCode"] == 0 and r["customsCode"] == "C00" and r["partnerCode"] not in (0, MC.COMTRADE_REPORTER) and int(round(r["netWgt"] or 0)) >= 1:
                            iso = numeric.get(r["partnerCode"], (None,))[0]
                            iso = CODE_FIX.get(iso, iso)   # Comtrade's 490 is BACI's S19, which the atlas reads as Taiwan
                            if iso in known and iso != MC.IND:
                                k = (f"{str(r['period'])[:4]}-{str(r['period'])[4:]}", iso)
                                want[k] = want.get(k, 0) + int(round(r["netWgt"]))
            got = {(m, p): kg for (m, grp, p), kg in self.cache.rows.items() if grp == g}
            self.assertEqual(got, want, g)


class TheBuilderForIndia(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        build_tree(cls.tmp)
        cls.built = B.build(cls.tmp)
        cls.files = {n: json.loads(t) for n, t in cls.built["files"].items() if n != "index.json"}
        cls.checks = json.loads(cls.built["checks"])
        cls.cache = T.read_cache(CSV, META)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def groups(self):
        return [g for g in self.checks["comtrade"]["scope"]["built"]]

    def doc(self, g):
        return self.files[f"{g}.json"]

    def test_a_rebuild_from_the_tracked_inputs_with_no_raw_folder_is_the_tracked_files_byte_for_byte(self):
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "raw")))
        self.assertEqual(sorted(self.built["files"]), sorted(os.listdir(OUT)))
        for name, text in self.built["files"].items():
            with open(os.path.join(OUT, name), encoding="utf-8", newline="") as f:
                self.assertEqual(f.read(), text, name)
        with open(CHECKS, encoding="utf-8", newline="") as f:
            self.assertEqual(f.read(), self.built["checks"])

    def test_the_published_reporters_decide_whether_india_is_in_the_files(self):
        self.assertIn("comtrade", MC.PUBLISHED_REPORTERS)
        self.assertTrue(any(india_series(d) for d in self.files.values()))
        self.assertIs(self.checks["comtrade"]["published"], True)
        with mock.patch.object(MC, "PUBLISHED_REPORTERS", tuple(s for s in MC.PUBLISHED_REPORTERS if s != "comtrade")):
            off = B.build(self.tmp)
        offs = {n: json.loads(t) for n, t in off["files"].items() if n != "index.json"}
        for name, doc in offs.items():
            self.assertEqual(india_series(doc), [], name)
            self.assertIsNone(india_reporter(doc), name)
        self.assertIs(json.loads(off["checks"])["comtrade"]["published"], False)
        # a group file that exists only because India speaks for the group is gone, and every file that stays is the other reporters' own
        for name in set(self.files) - set(offs):
            self.assertTrue(all(s["r"] == "IND" for s in self.files[name]["series"]), f"{name}: only India's series made this file")
        for name, doc in offs.items():
            kept = {**self.files[name], "reporters": [r for r in self.files[name]["reporters"] if r["r"] != "IND"], "series": [s for s in self.files[name]["series"] if s["r"] != "IND"]}
            kept["to"], doc["to"] = None, None
            self.assertEqual(kept, doc, f"{name}: leaving India out changes nothing else")
        # the index lists India's group only when India is published
        idx_on, idx_off = json.loads(self.built["files"]["index.json"]), json.loads(off["files"]["index.json"])
        self.assertTrue(set(idx_off["groups"]) <= set(idx_on["groups"]))
        self.assertEqual(set(idx_on["groups"]) - set(idx_off["groups"]), {n[:-5] for n in set(self.files) - set(offs)})

    def test_every_series_of_india_is_a_lane_that_ends_in_india_or_one_of_the_twelve_largest_origins_and_is_recomputed_from_the_cache(self):
        n = 0
        for g in self.groups():
            doc, lane = self.doc(g), lane_doc(g)
            by = by_partner(self.cache, g)
            first = doc["from"]
            ends = {l["o"] for l in lane["lanes"] if l.get("set") in ("main", "history") and l["d"] == "IND" and l["o"] != "IND"}
            last = max(m for d in by.values() for m in d)
            lo = B.month_name(last, -(B.MONTHS - 1))
            tot = {p: sum(kg for m, kg in d.items() if lo <= m <= last) for p, d in by.items()}
            top = sorted(tot, key=lambda p: (-tot[p], p))[:B.BLOC_PARTNERS]
            want = {p for p in set(top) | ends if len(by.get(p, {})) >= B.MIN_FIGURES}
            mine = india_series(doc)
            self.assertEqual({s["p"] for s in mine}, want, g)
            self.assertEqual(len(mine), len({s["p"] for s in mine}), f"{g}: one series for each origin")
            for s in mine:
                n += 1
                self.assertEqual(s["f"], "M", "India's series are imports")
                self.assertNotEqual(s["p"], "IND")
                self.assertNotIn("b", s, "the window starts in the base year: the base year is the twelve months of the series")
                for i, v in enumerate(s["v"]):
                    kg = by[s["p"]].get(B.month_name(first, i))
                    self.assertEqual(v, kt(kg, doc["dec"]) if kg else None, (g, s["p"], B.month_name(first, i)))
                self.assertIsNotNone(s["v"][-1], f"{g} {s['p']}: trailing months with no figure are cut")
            # a lane that ends in India and has a series is a lane of the lane file
            self.assertTrue({s["p"] for s in mine} & ends, g)
        self.assertGreater(n, 0)

    def test_the_first_month_is_the_caches_and_does_not_follow_the_year_of_the_lane_files(self):
        base = lane_doc(self.groups()[0])["y"]
        with tempfile.TemporaryDirectory() as tmp:
            build_tree(tmp, lane_year=base + 1)
            moved = {n: json.loads(t) for n, t in B.build(tmp)["files"].items() if n != "index.json"}
        for g in self.groups():
            a, b = self.doc(g), moved[f"{g}.json"]
            ra, rb = copy.deepcopy(india_reporter(a)), india_reporter(b)
            self.assertEqual((a["from"], b["from"]), (self.cache.meta["window_from"],) * 2, g)
            self.assertEqual(b["base"], a["base"] + 1, g)
            self.assertEqual(rb["cover"]["y"], ra["cover"]["y"] + 1, g)
            # the series do not move with the base year; only the ratios to the yearly flow of the base year (`x`) do
            self.assertEqual([(s["p"], s["v"]) for s in india_series(a)], [(s["p"], s["v"]) for s in india_series(b)], g)
            ra["cover"]["y"] = rb["cover"]["y"]
            self.assertEqual(ra, rb, g)

    def test_the_reporter_names_its_source_its_codes_the_day_of_the_reading_and_the_share_of_the_group_whose_importer_is_india(self):
        meta = self.cache.meta
        for g in self.groups():
            doc, info = self.doc(g), meta["groups"][g]
            rep = india_reporter(doc)
            self.assertEqual((rep["f"], rep["s"], rep["name"], rep["hand"]), ("M", MC.COMTRADE_SOURCE_ID, "India", True), g)
            self.assertEqual(rep["codes"], info["codes"], g)
            self.assertEqual(rep["read"], info["read"], g)
            last = max(B.month_name(doc["from"], len(s["v"]) - 1) for s in india_series(doc))
            self.assertEqual(rep["to"], last, g)
            self.assertLessEqual(rep["to"], doc["to"], g)
            self.assertEqual(rep["upd"], meta["released"][rep["to"].replace("-", "")][:10], g)
            self.assertEqual("from" in rep, meta["window_from"] != doc["from"], g)
            pairs = load(os.path.join(ROOT, "data", "freight", "pairs", f"{g}.json"))
            ix = {c: i for i, c in enumerate(pairs["cols"])}
            total = sum(r[ix["kt"]] for r in pairs["rows"])
            ind = sum(r[ix["kt"]] for r in pairs["rows"] if r[ix["d"]] == "IND")
            self.assertEqual(rep["cover"]["v"], round(ind / total, 3), g)
            self.assertEqual(rep["cover"]["y"], doc["base"], g)
            for other in doc["reporters"]:
                if other["r"] != "IND":
                    self.assertNotIn("hand", other, f"{g} {other['r']}: only a reading by hand says so")

    def test_the_reporters_of_a_file_put_india_last(self):
        for g, doc in self.files.items():
            if india_reporter(doc):
                self.assertEqual(doc["reporters"][-1]["r"], "IND", g)

    def test_the_comparison_with_the_yearly_flows_is_worked_out_again_from_the_cache_and_the_extract_of_cepii_baci(self):
        part = self.checks["comtrade"]
        recs = {r["group"]: r for r in part["records"]}
        self.assertEqual(sorted(recs), sorted(self.groups()))
        for g, rec in recs.items():
            base = lane_doc(g)["y"]
            side = baci_into_india(g, base)
            by = by_partner(self.cache, g)
            months = [f"{base}-{k:02d}" for k in range(1, 13)]

            def declared(partners):
                tot = 0
                for m in months:
                    got = [by[p][m] for p in partners if p in by and m in by[p]]
                    if not got:
                        return None
                    tot += sum(got)
                return tot / 1e6

            d = declared(sorted(by))
            self.assertEqual((rec["r"], rec["f"], rec["base"]), ("IND", "M", base), g)
            self.assertEqual(rec["baci_kt"], round(sum(side.values()), 1), g)
            self.assertEqual(rec["declared_kt"], None if d is None else round(d, 1), g)
            self.assertEqual(rec["ratio"], None if d is None else round(d / sum(side.values()), 3), g)
            want = []
            got = {}
            for o in set(side) | set(by):
                dp = declared([o]) if o in by else None
                if max(side.get(o, 0.0), dp or 0.0) >= B.PAIR_KT:
                    got[o] = (side.get(o, 0.0), dp)
            for o in sorted(got, key=lambda k: (-got[k][0], -(got[k][1] or 0.0), k)):
                b, dp = got[o]
                row = {"p": o, "declared_kt": None if dp is None else round(dp, 1), "baci_kt": round(b, 1) if b else None,
                       "ratio": None if dp is None or not b else round(dp / b, 3)}
                if not b:
                    row["note"] = B.NOT_IN_EXTRACT
                elif b < B.PAIR_KT:
                    row["draws_band"] = False
                want.append(row)
            self.assertEqual(rec["pairs"], want, g)

    def test_the_band_is_the_quantiles_of_the_ratios_of_indias_own_pairs_and_a_group_outside_it_carries_its_reason(self):
        part = self.checks["comtrade"]
        band = part["band"]
        pairs = [p for r in part["records"] for p in r["pairs"] if p["ratio"] is not None]
        ratios = [p["ratio"] for p in pairs if p.get("draws_band", True)]
        self.assertEqual((band["source"], band["pairs"], band["pair_kt"]), ("comtrade", len(ratios), B.PAIR_KT))
        self.assertEqual(band["tested"], len(pairs))
        self.assertGreaterEqual(len(ratios), B.MIN_PAIRS)
        want = {name: round(quantile(ratios, q), 3) for name, q in B.QUANTILES}
        self.assertEqual(band["quantiles"], want)
        lo, hi = want[B.BAND[0]], want[B.BAND[1]]
        self.assertEqual((band["lo"], band["hi"]), (lo, hi))
        # not borrowed: the other readings' bands are their own
        for other in ("census", "census_imports"):
            if other in self.checks:
                self.assertNotEqual((band["lo"], band["hi"]), (self.checks[other]["band"]["lo"], self.checks[other]["band"]["hi"]), other)
        outside = {r["group"]: r["ratio"] for r in part["records"] if r["ratio"] is not None and not lo <= r["ratio"] <= hi}
        self.assertEqual({e["group"]: e["ratio"] for e in band["groups_outside"]}, outside)
        for e in band["groups_outside"]:
            self.assertEqual(e["side"], "below" if e["ratio"] < lo else "above")
            # true in every state: the band moves with each reading, so a group outside it may have no row (the general statement, ``named`` false)
            row = MC.EXCEPTIONS.get(("comtrade", "group", e["group"]))
            self.assertEqual((e["named"], e["reason"]), (bool(row), row or MC.general_reason("comtrade", e["side"])), e["group"])
        without = {r["group"] for r in part["records"] if r["ratio"] is None}
        self.assertEqual({e["group"] for e in band["groups_without_ratio"]}, without)
        for e in band["groups_without_ratio"]:
            row = MC.EXCEPTIONS.get(("comtrade", "group", e["group"]))
            self.assertEqual((e["named"], e["reason"]), (bool(row), row or MC.general_reason("comtrade")), e["group"])
        # a row of the table names a group of the scope of the source (the scope's groups are the records' and the dropped ones)
        scope = set(part["scope"]["built"]) | {d["group"] for d in part["scope"]["dropped"]}
        self.assertLessEqual({k[2] for k in MC.EXCEPTIONS if k[0] == "comtrade" and k[1] == "group"}, scope)
        for key, reason in MC.EXCEPTIONS.items():   # every row of the table, whether or not its group is outside the band now
            if key[0] == "comtrade":
                self.assertNotRegex(reason, r"\b(because|due to|caused|owing)\b", key)
                self.assertIn("does not establish why", reason, key)
        pairs_out = {(r["group"], p["p"]) for r in part["records"] for p in r["pairs"] if p["ratio"] is not None and not lo <= p["ratio"] <= hi}
        self.assertEqual({(e["group"], e["p"]) for e in band["pairs_outside"]}, pairs_out)
        for e in band["pairs_outside"]:
            self.assertEqual(e["r"], "IND")

    def test_a_series_carries_x_exactly_when_its_pair_is_outside_the_band_and_x_is_the_unrounded_ratio_to_two_decimals(self):
        band = self.checks["comtrade"]["band"]
        outside = {(e["group"], e["p"]) for e in band["pairs_outside"]}
        seen = 0
        for g in self.groups():
            doc, lane = self.doc(g), lane_doc(g)
            side = baci_into_india(g, lane["y"])
            by = by_partner(self.cache, g)
            for s in india_series(doc):
                if "x" not in s:
                    continue
                seen += 1
                self.assertIn((g, s["p"]), outside, f"{g} {s['p']}: x on a series whose pair is inside the band")
                dp = sum(by[s["p"]][f"{lane['y']}-{k:02d}"] for k in range(1, 13)) / 1e6
                self.assertEqual(s["x"], round(dp / side[s["p"]], 2), (g, s["p"]))
                self.assertEqual(s["xk"], round(side[s["p"]], 1), f"{g} {s['p']}: xk is the CEPII BACI figure of the pair, to one decimal")
            for (grp, p) in outside:
                if grp == g and any(s["p"] == p for s in india_series(doc)):
                    self.assertTrue(any(s["p"] == p and "x" in s for s in india_series(doc)), f"{g} {p}: a pair outside the band has its x")
        self.assertGreater(seen, 0, "some pair of India is outside its own band")

    def test_every_group_of_the_lane_files_is_built_or_dropped_with_its_reason_and_the_energy_groups_come_first(self):
        part = self.checks["comtrade"]["scope"]
        scope = MC.comtrade_scope(ROOT)
        listed = set(part["built"]) | {d["group"] for d in part["dropped"]}
        self.assertEqual(listed, set(scope["in"]) | set(scope["out"]) | set(self.cache.groups()))
        self.assertEqual(part["min_lanes"], MC.MIN_LANES_IND)
        for d in part["dropped"]:
            self.assertTrue(d["reason"], d["group"])
        self.assertEqual(set(part["built"]), set(self.cache.groups()) & set(scope["in"]))
        # a group of the scope that was not read yet says so and is not built
        for d in part["dropped"]:
            if d["group"] in scope["in"] and d["group"] not in self.cache.groups():
                self.assertIn("not read yet", d["reason"])
        self.assertTrue(set(scope["first"]) <= set(part["built"]) | {d["group"] for d in part["dropped"]})

    def test_the_comparison_file_holds_one_record_a_line_for_every_part_and_the_part_of_india_comes_after_the_others(self):
        text = self.built["checks"]
        parts = [self.checks] + [self.checks[k] for k in ("census", "census_imports", "comtrade") if k in self.checks]
        self.assertEqual(len([l for l in text.splitlines() if l.startswith('{"group"')]), sum(len(p["records"]) for p in parts))
        keys = [k for k in self.checks if k in ("census", "census_imports", "comtrade")]
        self.assertEqual(keys[-1], "comtrade")


class TheRegistryEntryAndTheSavedPages(unittest.TestCase):
    ID = "comtrade-monthly"

    @classmethod
    def setUpClass(cls):
        cls.registry = load(os.path.join(ROOT, "data", "sources.json"))
        cls.monthly = load(os.path.join(ROOT, "pipeline", "freight", "sources_monthly_trade.json"))
        cls.entry = next(s for s in cls.registry if s["id"] == cls.ID)

    def test_the_entry_is_the_same_object_in_the_registry_and_in_the_file_the_builder_of_the_registry_reads(self):
        self.assertEqual([s for s in self.monthly if s["id"] == self.ID], [self.entry])
        self.assertEqual(len([s for s in self.registry if s["id"] == self.ID]), 1)
        self.assertEqual(self.entry["id"], MC.COMTRADE_SOURCE_ID)

    def test_the_entry_says_not_settled_and_terms_to_be_confirmed_and_names_no_licence_the_pages_do_not_name(self):
        lic = self.entry["licence"]
        self.assertTrue(lic.startswith("Not settled"))
        self.assertTrue(lic.rstrip().endswith("(terms to be confirmed)"))
        self.assertNotRegex(lic, r"(?i)public domain|CC BY|CC0|open licen[cs]e|free to reuse|Etalab|ODbL")

    def test_the_entry_names_the_access_without_any_key_and_says_nothing_is_scheduled(self):
        e = self.entry
        self.assertIn("by hand", e["update"])
        self.assertIn("nothing is scheduled", e["update"])
        self.assertIn("kept outside the repository", e["access"])
        self.assertRegex(e["access"], r"no script, file or command holds the key")
        self.assertIn("at least ten seconds apart", e["access"])
        self.assertIn("the answers are not published", e["use"])
        self.assertEqual(e["key"], "A free UN Comtrade account is needed for a reading by hand; the key is kept outside the repository and written in no file")
        self.assertFalse(re.search(r"\b[0-9a-f]{32}\b", json.dumps(e)), "no key value")

    def test_the_quoted_sentences_are_on_the_pages_that_were_read_when_those_are_here(self):
        quotes = {
            "uncomtrade_redissem.txt": [
                "Re-dissemination means reusing UN Comtrade data as-is, without any transformation, in other data platforms (printed or online) and not for internal use.",
                "The license to distribute is not applied, and permission is not required for the following use cases: Publication of limited amounts of UN Comtrade data in "
                "a few tables, graphs, visualization in printed or digital platform, regardless for profit or not-for-profit purposes",
                "Free-of-charge data visualization and/or data analytics application",
                "A not-for-profit data visualization system can present actual figures of UN Comtrade. The restriction applies to systems that would disseminate a large "
                "amount of UN Comtrade data, such as streaming via API, file downloads, etc.",
                'Use "Source: UN Comtrade."',
            ],
            "uncomtrade_read-me-first-disclaimer.txt": [
                "The License Agreement specifies that the UN Comtrade data are copyrighted by the United Nations and are made available for your internal use only. They may "
                "not be re-disseminated in any form without prior written consent of the United Nations Statistics Division subject to the clarification at Policy on use "
                "and re-dissemination.",
            ],
        }
        checked, missing = 0, []
        for name, sentences in quotes.items():
            path = SP.find(name)
            for s in sentences:
                self.assertIn(f'"{s}"', self.entry["licence"], s[:60])
            if path is None:
                missing.append(name)
                continue
            with open(path, encoding="utf-8") as f:
                page = re.sub(r"\s+", " ", f.read().replace("“", '"').replace("”", '"').replace("’", "'"))
            page = page.replace("use cases: # ", "use cases: ").replace("dissemination .", "dissemination.")
            for s in sentences:
                self.assertIn(s, page, f"{name}: {s[:60]}")
                checked += 1
        if missing:
            self.skipTest(SP.message(*missing) + " (the sentences were compared with the registry text)")
        self.assertEqual(checked, sum(len(v) for v in quotes.values()), "every sentence was compared with its page")


class NothingIsScheduled(unittest.TestCase):
    def test_no_workflow_runs_or_names_the_reader_and_no_status_source_or_staleness_rule_exists_for_the_reading(self):
        wf = os.path.join(ROOT, ".github", "workflows")
        for name in sorted(os.listdir(wf)):
            with open(os.path.join(wf, name), encoding="utf-8") as f:
                self.assertNotRegex(f.read(), r"(?i)comtrade", name)
        from common import changes, staleness, status
        for table in (status.MONTHLY_SOURCES, status.BUILD_STEPS, staleness.TRACKED, changes.JOBS, changes.SOURCES_OF):
            self.assertFalse(re.search(r"(?i)comtrade", json.dumps(table, default=sorted)), "a source the job does not read has no status line")
        with open(os.path.join(ROOT, "pipeline", "trade", "update_monthly_trade.py"), encoding="utf-8") as f:
            self.assertNotRegex(f.read(), r"(?i)comtrade")
        with open(os.path.join(ROOT, "pipeline", "annual", "update_annual.py"), encoding="utf-8") as f:
            self.assertNotRegex(f.read(), r"(?i)comtrade")


if __name__ == "__main__":
    unittest.main()
