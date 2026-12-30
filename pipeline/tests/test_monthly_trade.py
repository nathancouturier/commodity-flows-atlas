"""Tests of the monthly customs statistics (Eurostat's Comext): the crosswalk of codes and partners, the reader (parse, the five checks, the robots
rule, the pace), the cache, the builder of the lane files, its comparison with the yearly CEPII BACI sums, the registry entry and the documents.
No test makes a request: the downloader is mocked, and the answers are fixtures cut from the real answers of the first reading
(pipeline/tests/fixtures/comext_*_answer.json).

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_monthly_trade.py"
"""
import copy
import csv
import gzip
import io
import inspect
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from decimal import Decimal, ROUND_HALF_UP
from unittest import mock

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "pipeline"))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "trade"))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "freight"))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "tests"))

import build_lanes_monthly as B  # noqa: E402
import fetch_comext as F  # noqa: E402
import fetch_comtrade as T  # noqa: E402
import saved_pages as SP  # noqa: E402
from dated import undated, without_factor_years, without_measurements  # noqa: E402
import monthly_codes as MC  # noqa: E402
from clean import CODE_FIX  # noqa: E402
from common import fetch  # noqa: E402
from hs_map import HS  # noqa: E402

FIX = os.path.join(ROOT, "pipeline", "tests", "fixtures")
OUT = os.path.join(ROOT, "data", "freight", "lanes-monthly")
CHECKS = os.path.join(ROOT, "pipeline", "cache", "monthly_trade_checks.json")
GROUPS = list(MC.GROUPS["eurostat"])
ENV = dict(os.environ, GITHUB_ACTIONS="true", CI="true")


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def slurp(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def flat(text):
    """Text with its white space collapsed and the space before a comma or a full stop removed (the saved pages break lines at links)."""
    return re.sub(r"\s+", " ", text).replace(" ,", ",").replace(" .", ".")


_FIRST = []


def first_load():
    """The fixture of the first reading of the other groups (comext_first_load_answers.json), with the partner dimension, which is written once,
    put back in every answer."""
    if not _FIRST:
        doc = load(os.path.join(FIX, "comext_first_load_answers.json"))
        index = {p: i for i, p in enumerate(doc["partners"])}
        for a in doc["answers"].values():
            assert a["dimension"]["partner"]["category"] == {"shared": True}
            a["dimension"]["partner"]["category"] = {"index": dict(index)}
        _FIRST.append(doc)
    return _FIRST[0]


def fixture(group):
    """{"requests": {code: address}, "answers": {code: answer}, ...} of a group: the real answers to the codes the group is asked for now. The
    three groups of the first reading have a file of their own; the others are in the fixture of the first reading."""
    path = os.path.join(FIX, f"comext_{group.replace('-', '_')}_answer.json")
    if os.path.exists(path):
        return load(path)
    doc = first_load()
    codes = [c for c in MC.codes_for("eurostat", group) if c in doc["answers"]]
    return {"requests": {c: doc["requests"][c] for c in codes}, "read": doc["read"], "answers": {c: doc["answers"][c] for c in codes}}


def retried_answers():
    """{code: (group, answer)} of the answers of the first reading to codes that the group is not asked for now because they had no value in the
    base year of the lane file, and the heading was asked instead."""
    doc = first_load()
    out = {}
    for g, codes in doc["groups"].items():
        for c in codes:
            if c not in MC.codes_for("eurostat", g) and str(lanes_of(g)["y"]) not in F.parse(doc["answers"][c]).years:
                out[c] = (g, doc["answers"][c])
    return out


def lanes_of(group):
    return load(os.path.join(ROOT, "data", "freight", "lanes", f"{group}.json"))


QUOTES = load(os.path.join(FIX, "customs_terms_quotations.json"))
SAVED_PAGE = QUOTES["saved"]               # bare file names: SAVED_PAGES names the folders that hold the copies
SAVED_METADATA = QUOTES["metadata"]["saved"]


def independent_values(answer):
    """[(reporter, partner, month, value)] decoded by hand from the answer's own id and size (a second reading of the layout)."""
    ids, sizes = answer["id"], answer["size"]
    names = {k: sorted(answer["dimension"][k]["category"]["index"], key=answer["dimension"][k]["category"]["index"].get) for k in ids}
    out = []
    for pos, v in answer["value"].items():
        pos, digits = int(pos), []
        for n in reversed(sizes):
            digits.append(pos % n)
            pos //= n
        d = dict(zip(ids, reversed(digits)))
        out.append((names["reporter"][d["reporter"]], names["partner"][d["partner"]], names["time"][d["time"]], v))
    return out


def make_answer(code, cells, reporters=("EU27_2020", "DE"), partners=("US", "SA", "GF", "ZZ", "WORLD"), months=("2026-06", "2026-07", "2026-08", "2026-09", "2026-10"),
                updated="2026-11-13T11:00:00+0100"):
    """A JSON-stat answer made from {(reporter, partner, month): value}, with the layout of the real ones."""
    dims = {"freq": ["M"], "reporter": list(reporters), "partner": list(partners), "product": [code], "flow": ["1"],
            "indicators": ["QUANTITY_IN_100KG"], "time": list(months)}
    sizes = [len(dims[k]) for k in F.EXPECTED_ID]
    value = {}
    for (r, p, m), v in cells.items():
        pos = 0
        for k, n in zip(F.EXPECTED_ID, sizes):
            at = {"reporter": r, "partner": p, "time": m}.get(k)
            pos = pos * n + (dims[k].index(at) if at is not None else 0)
        value[str(pos)] = v
    return {"version": "2.0", "class": "dataset", "label": "made for a test", "source": "ESTAT", "updated": updated, "id": list(F.EXPECTED_ID), "size": sizes,
            "dimension": {k: {"label": k, "category": {"index": {c: i for i, c in enumerate(dims[k])}}} for k in F.EXPECTED_ID}, "value": value}


def scaled(answer, factor):
    out = copy.deepcopy(answer)
    out["value"] = {k: v * factor for k, v in answer["value"].items()}
    return out


def fixture_cache(group, read="2026-12-02"):
    """A cache holding every fixture answer of a group, read through take() as the reader reads a real answer."""
    cache = F.Cache()
    for code, answer in fixture(group)["answers"].items():
        out = F.take(code, group, answer, cache, read)
        assert out["status"] == "read", out
    return cache


class TheCrosswalk(unittest.TestCase):
    def test_every_group_is_a_group_of_the_yearly_flows_and_has_a_lane_file(self):
        for g, e in MC.CODES["eurostat"].items():
            self.assertIn(g, HS)
            self.assertTrue(os.path.exists(os.path.join(ROOT, "data", "freight", "lanes", f"{g}.json")), g)
            self.assertEqual(e["codes"], HS[g] if g not in MC.OVERRIDES.get("eurostat", {}) else MC.OVERRIDES["eurostat"][g]["codes"])
            self.assertTrue(e["codes"] and all(re.fullmatch(r"\d{4}|\d{6}", c) for c in e["codes"]), g)

    def test_no_code_belongs_to_two_groups(self):
        seen = {}
        for g, e in MC.CODES["eurostat"].items():
            for c in e["codes"]:
                self.assertNotIn(c, seen, f"{c} is in {seen.get(c)} and {g}")
                seen[c] = g
                self.assertEqual(MC.group_of_code("eurostat", c), g)

    def test_a_split_code_is_asked_for_by_an_override_with_its_reason(self):
        for source, table in MC.OVERRIDES.items():
            for g, o in table.items():
                self.assertTrue(o["codes"] and o["reason"], (source, g))

    def test_every_code_of_a_group_is_the_one_the_fixture_answer_of_that_group_names(self):
        for g in GROUPS:
            fx = fixture(g)
            self.assertEqual(sorted(fx["answers"]), sorted(MC.CODES["eurostat"][g]["codes"]), g)
            for code, answer in fx["answers"].items():
                self.assertEqual(list(answer["dimension"]["product"]["category"]["index"]), [code])
                self.assertIn(f"product={code}", fx["requests"][code])

    def test_the_factor_is_the_one_of_a_unit_of_a_hundred_kilograms(self):
        self.assertEqual(MC.UNIT["eurostat"]["indicator"], "QUANTITY_IN_100KG")
        self.assertEqual(MC.KT_PER_UNIT, MC.UNIT["eurostat"]["kt_per_unit"])
        # a unit is 100 kg = 0.1 t = 0.0001 kt, so ten thousand units are one thousand tonnes
        self.assertAlmostEqual(10000 * MC.KT_PER_UNIT, 1.0)

    def test_every_member_state_has_a_reporter_code_and_greece_is_gr(self):
        self.assertEqual(len(set(MC.EU27)), len(MC.EU27))
        self.assertEqual(set(MC.COMEXT_REPORTER), set(MC.EU27))
        self.assertEqual(MC.COMEXT_REPORTER["GRC"], "GR")
        self.assertEqual(MC.BLOC_REPORTER, "EU27_2020")
        a2 = MC.atlas_a2()
        for iso3, code in MC.COMEXT_REPORTER.items():
            self.assertEqual(a2.get(code), iso3, f"{iso3}: the atlas's list gives {code} to {a2.get(code)}")
            self.assertEqual(MC.reporter_atlas(code), iso3)
        self.assertEqual(MC.reporter_atlas("EU27_2020"), "EU27")
        self.assertIsNone(MC.reporter_atlas("EL"))

    def test_every_reporter_of_the_fixtures_is_the_bloc_or_a_member_state(self):
        for g in GROUPS:
            for answer in fixture(g)["answers"].values():
                for r in answer["dimension"]["reporter"]["category"]["index"]:
                    self.assertIsNotNone(MC.reporter_atlas(r), r)

    def test_every_two_letter_partner_of_the_fixtures_is_mapped_an_aggregate_or_dropped_with_a_reason(self):
        known = {c["c"] for c in load(os.path.join(ROOT, "data", "countries", "index.json"))} | {c["c"] for c in load(os.path.join(ROOT, "data", "countries", "places.json"))}
        seen = set()
        for g in GROUPS:
            for answer in fixture(g)["answers"].values():
                seen |= set(answer["dimension"]["partner"]["category"]["index"])
        self.assertGreater(len(seen), 200)
        for p in sorted(seen):
            kind, value = MC.classify_partner(p)
            self.assertIn(kind, ("country", "aggregate", "dropped"), f"{p} is not named, not an aggregate and not dropped on purpose")
            if kind == "country":
                self.assertIn(value, known, p)
            if kind == "dropped":
                self.assertTrue(value, p)

    def test_the_traps_of_the_partner_codes(self):
        self.assertEqual(MC.partner_iso3("NA"), "NAM")     # Namibia: the two letters read as a missing value
        self.assertEqual(MC.partner_iso3("XS"), "SRB")     # Serbia: Comext's XS, the list has RS
        self.assertEqual(MC.partner_iso3("TW"), "TWN")
        self.assertEqual(MC.partner_iso3("XK"), "KOS")
        self.assertEqual(MC.partner_iso3("FO"), "FRO")
        self.assertEqual(MC.partner_iso3("GR"), "GRC")
        self.assertEqual(MC.partner_iso3("QA"), "QAT")     # Q* is not an aggregate for Qatar
        self.assertEqual(MC.classify_partner("QP")[0], "aggregate")
        for agg in ("WORLD", "EXT_EU27_2020", "INT_EU27_2020", "EXT_EA", "QZ"):
            self.assertEqual(MC.classify_partner(agg), ("aggregate", None), agg)
        self.assertEqual(MC.classify_partner("ZZ"), ("unknown", None))
        self.assertEqual(MC.partner_codes("MNE"), ["ME", "XM"])
        self.assertEqual(MC.partner_codes("SRB"), ["RS", "XS"])

    def test_the_tables_do_not_overlap(self):
        a2 = MC.atlas_a2()
        self.assertFalse(set(MC.DROPPED) & set(a2), "a dropped code that the atlas's list names would never be reached")
        self.assertFalse(set(MC.DROPPED) & set(MC.PARTNER_EXTRA))
        self.assertFalse([c for c in list(MC.DROPPED) + list(MC.PARTNER_EXTRA) if MC.AGGREGATE.search(c)])

    def test_no_origin_of_a_lane_of_the_groups_is_dropped_or_unnamed(self):
        names = {}
        for g in GROUPS:
            for answer in fixture(g)["answers"].values():
                for p in answer["dimension"]["partner"]["category"]["index"]:
                    iso = MC.partner_iso3(p)
                    if iso:
                        names.setdefault(iso, set()).add(p)
        for g in GROUPS:
            for lane in lanes_of(g)["lanes"]:
                if lane["set"] in ("main", "history") and lane["d"] in MC.EU27 and lane["o"] not in MC.EU27:
                    self.assertIn(lane["o"], names, f"{lane['id']}: no partner code of Comext is named {lane['o']}")


class ThePlan(unittest.TestCase):
    def test_the_reporters_are_the_bloc_and_the_destinations_read_from_the_lane_files(self):
        lane_files = F.load_lane_files(GROUPS)
        requests = F.plan(GROUPS, lane_files)
        self.assertEqual(len(requests), sum(len(MC.CODES["eurostat"][g]["codes"]) for g in GROUPS))
        for g in GROUPS:
            dest = {MC.COMEXT_REPORTER[l["d"]] for l in lane_files[g]["lanes"] if l["set"] in ("main", "history") and l["d"] in MC.EU27 and l["o"] not in MC.EU27}
            asked = [r for r in requests if r["group"] == g]
            self.assertEqual([r["code"] for r in asked], MC.CODES["eurostat"][g]["codes"])
            for r in asked:
                self.assertEqual(r["reporters"], ["EU27_2020"] + sorted(dest))

    def test_a_destination_added_to_a_lane_file_is_asked_for(self):
        lane_files = copy.deepcopy(F.load_lane_files(["crude-oil"]))
        before = F.plan(["crude-oil"], lane_files)[0]["reporters"]
        spare = next(c for c in MC.EU27 if MC.COMEXT_REPORTER[c] not in before)
        lane_files["crude-oil"]["lanes"].append({"id": f"crude-oil:USA-{spare}", "o": "USA", "d": spare, "set": "main"})
        self.assertEqual(F.plan(["crude-oil"], lane_files)[0]["reporters"], sorted(before + [MC.COMEXT_REPORTER[spare]], key=lambda r: (r != "EU27_2020", r)))

    def test_the_address_of_a_request(self):
        url = F.plan(["crude-oil"], F.load_lane_files(["crude-oil"]))[0]["url"]
        self.assertTrue(url.startswith("https://ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/DS-045409?format=JSON&freq=M&reporter=EU27_2020"))
        for part in ("product=270900", "flow=1", "indicators=QUANTITY_IN_100KG", f"sinceTimePeriod={F.WINDOW_FROM}"):
            self.assertIn(part, url)
        self.assertNotIn("partner=", url, "no partner parameter: every partner")

    def test_the_window_starts_at_a_constant_that_the_cache_records(self):
        self.assertEqual(F.WINDOW_FROM, load(F.CACHE_META)["window_from"])
        self.assertRegex(F.WINDOW_FROM, r"^\d{4}-\d{2}$")


class TheParser(unittest.TestCase):
    def test_the_positions_come_from_the_answers_own_id_and_size(self):
        for g in GROUPS:
            for code, answer in fixture(g)["answers"].items():
                parsed = F.parse(answer)
                hand = {}
                for r, p, m, v in independent_values(answer):
                    if MC.classify_partner(p)[0] == "country":
                        hand[(m, r, p)] = round(v, 2)
                kept = {(m, r, p): h for m, r, p, c, h in parsed.rows}
                for k, h in kept.items():
                    self.assertEqual(hand[k], h, k)

    def test_a_reordered_answer_gives_the_same_rows(self):
        code, answer = next(iter(fixture("crude-oil")["answers"].items()))
        cells = {(r, p, m): v for r, p, m, v in independent_values(answer)}
        reporters = sorted(answer["dimension"]["reporter"]["category"]["index"], reverse=True)
        partners = sorted(answer["dimension"]["partner"]["category"]["index"], reverse=True)
        months = sorted(answer["dimension"]["time"]["category"]["index"], reverse=True)
        again = make_answer(code, cells, reporters, partners, months)
        self.assertNotEqual(answer["id"] and list(answer["dimension"]["reporter"]["category"]["index"]), reporters)
        a, b = F.parse(answer), F.parse(again)
        self.assertEqual(sorted(a.rows), sorted(b.rows))
        self.assertEqual(a.to, b.to)

    def test_the_latest_month_is_the_last_with_a_value_not_the_last_position(self):
        for g in GROUPS:
            for code, answer in fixture(g)["answers"].items():
                months = sorted(answer["dimension"]["time"]["category"]["index"])
                last_with_value = max(m for _, _, m, _ in independent_values(answer))
                parsed = F.parse(answer)
                self.assertEqual(parsed.to, last_with_value)
                self.assertLess(parsed.to, months[-1], "the dimension runs to December of the year, past the latest month")

    def test_aggregates_are_not_kept(self):
        seen = 0
        for g in GROUPS:
            for answer in fixture(g)["answers"].values():
                parsed = F.parse(answer)
                self.assertFalse([r for r in parsed.rows if MC.AGGREGATE.search(r[2])])
                self.assertGreater(parsed.aggregates, 0)
                seen += bool(parsed.rows)
        self.assertGreater(seen, 40, "the fixtures hold answers with rows to keep")

    def test_a_value_is_kept_as_the_answer_gives_it_with_two_decimals(self):
        decimals = 0
        for g in GROUPS:
            for answer in fixture(g)["answers"].values():
                raw = {(r, p, m): v for r, p, m, v in independent_values(answer)}
                for m, r, p, code, h in F.parse(answer).rows:
                    self.assertEqual(h, round(raw[(r, p, m)], 2))
                    self.assertAlmostEqual(h, raw[(r, p, m)], places=6, msg="a value is not truncated")
                    decimals += h != int(h)
        self.assertGreater(decimals, 0, "the fixtures hold values with decimals: an int() would truncate them")

    def test_the_conversion_to_thousand_tonnes_is_the_factor_of_the_table(self):
        # 54,749,200.75 units of 100 kg are 5,474,920.075 t, which is 5,474.920075 kt, worked by hand from the raw text of an answer
        self.assertAlmostEqual(54749200.75 * MC.KT_PER_UNIT, 5474.920075, places=6)
        self.assertEqual(B.kt_value(B.hundredths(54749200.75), 2), 5474.92)
        self.assertEqual(B.kt_value(B.hundredths(54749200.75), 1), 5474.9)
        self.assertEqual(B.kt_value(B.hundredths(12500.0), 1), 1.3, "half up: 1.25 kt is 1.3 at one decimal")
        # and one value of a fixture, read from its own text
        code, answer = next(iter(fixture("crude-oil")["answers"].items()))
        r, p, m, v = max(independent_values(answer), key=lambda t: t[3] if MC.classify_partner(t[1])[0] == "country" else 0)
        self.assertAlmostEqual(v * MC.KT_PER_UNIT, v / 10000, places=6)

    def test_a_month_without_a_value_stays_absent(self):
        code, answer = next(iter(fixture("lng")["answers"].items()))
        parsed = F.parse(answer)
        by_series = {}
        for m, r, p, c, h in parsed.rows:
            by_series.setdefault((r, p), set()).add(m)
        months = sorted(answer["dimension"]["time"]["category"]["index"])
        self.assertTrue(any(len(ms) < len([x for x in months if x <= parsed.to]) for ms in by_series.values()), "a series with a gap exists in the fixture")
        self.assertFalse([r for r in parsed.rows if r[4] is None])

    def test_every_value_is_traced_kept_dropped_unnamed_or_an_aggregate(self):
        """No partner is lost without a trace: the totals of the answer and of what parse() reports add up."""
        for g in GROUPS:
            for code, answer in fixture(g)["answers"].items():
                parsed = F.parse(answer)
                total = sum(round(v, 2) for _, _, _, v in independent_values(answer))
                traced = sum(r[4] for r in parsed.rows) + parsed.aggregates + sum(parsed.dropped.values()) + sum(parsed.unnamed.values())
                self.assertAlmostEqual(total, traced, places=1, msg=f"{code}")

    def test_a_partner_the_table_cannot_name_is_listed_with_its_tonnage_and_nothing_is_kept(self):
        cells = {("EU27_2020", "US", "2026-09"): 1000000.0, ("EU27_2020", "ZZ", "2026-08"): 250000.5, ("EU27_2020", "ZZ", "2026-09"): 100.0,
                 ("DE", "GF", "2026-09"): 12345.67, ("EU27_2020", "WORLD", "2026-09"): 5.0}
        parsed = F.parse(make_answer("270900", cells))
        self.assertEqual(parsed.unnamed, {"ZZ": 250100.5})
        self.assertEqual(parsed.dropped, {"GF": 12345.67})
        self.assertEqual([r[2] for r in parsed.rows], ["US"])
        self.assertEqual(parsed.aggregates, 5.0)

    def test_a_partner_keeps_every_row_of_a_large_code_and_of_a_small_code(self):
        """The reader takes one code at a time: a partner that is large in one code of a group and small in another keeps the rows of both."""
        big = make_answer("720219", {("EU27_2020", "BR", "2026-08"): 600000.0, ("EU27_2020", "BR", "2026-09"): 700000.0}, partners=("BR",))
        small = make_answer("720211", {("EU27_2020", "BR", "2026-07"): 3000.0, ("EU27_2020", "BR", "2026-08"): 2500.0, ("EU27_2020", "BR", "2026-09"): 1000.0},
                            partners=("BR",))
        self.assertLess(sum(small["value"].values()) * MC.KT_PER_UNIT, 1.0, "the small code totals under a kilotonne over the window")
        cache = F.Cache()
        for code, answer in (("720219", big), ("720211", small)):
            self.assertEqual(F.take(code, "ferro-manganese", answer, cache, "2026-12-02")["status"], "read")
        self.assertEqual(sorted((r[0], r[4]) for r in cache.rows["720219"]), [("2026-08", 600000.0), ("2026-09", 700000.0)])
        self.assertEqual(sorted((r[0], r[4]) for r in cache.rows["720211"]), [("2026-07", 3000.0), ("2026-08", 2500.0), ("2026-09", 1000.0)])

    def test_a_partner_of_a_few_kilograms_is_kept(self):
        cells = {("DE", "US", "2026-08"): 0.04, ("DE", "US", "2026-09"): 0.02, ("DE", "SA", "2026-09"): 100.0, ("EU27_2020", "SA", "2026-09"): 0.5}
        parsed = F.parse(make_answer("270900", cells))
        self.assertEqual(sorted((r[1], r[2], r[0], r[4]) for r in parsed.rows),
                         [("DE", "SA", "2026-09", 100.0), ("DE", "US", "2026-08", 0.04), ("DE", "US", "2026-09", 0.02), ("EU27_2020", "SA", "2026-09", 0.5)])

    def test_a_value_of_zero_is_a_row_and_a_month_with_no_value_is_not(self):
        cells = {("DE", "US", "2026-07"): 0.0, ("DE", "US", "2026-09"): 5.0}
        parsed = F.parse(make_answer("270900", cells))
        self.assertEqual(sorted((r[0], r[4]) for r in parsed.rows), [("2026-07", 0.0), ("2026-09", 5.0)], "2026-08 has no value and no row")

    def test_the_rows_of_a_series_do_not_depend_on_its_size_or_on_the_lanes_of_the_group(self):
        """parse() takes the answer alone: a series is kept whatever its total, and nothing in its signature is a set of lane origins."""
        self.assertEqual(list(inspect.signature(F.parse).parameters), ["answer", "a2"])
        self.assertFalse([n for n in vars(F.Parsed()) if "floor" in n], "a read reports no series left out for its size")
        for g in GROUPS:
            for code, answer in fixture(g)["answers"].items():
                parsed = F.parse(answer)
                named = {(m, r, p) for r, p, m, v in independent_values(answer) if v is not None and MC.classify_partner(p)[0] == "country"}
                self.assertEqual({(m, r, p) for m, r, p, c, h in parsed.rows}, named, f"{g} {code}: every value of a named partner is a row")


class TheParserOnARealCutAnswer(unittest.TestCase):
    """pipeline/tests/fixtures/comext_cut_two_reporters_2025.json is one real answer of Eurostat's Comext (dataset DS-045409, imports of liquefied
    natural gas, heading 271111, net mass in units of 100 kg), as it was saved, cut to two reporters (EU27_2020 and NL) and the twelve months of
    2025; the partner dimension is whole, and no value was changed. Eurostat's data may be reused with the source named: the source is Eurostat,
    Comext, and the answer's own `updated` says when it was published. The cells below were typed by hand from the file's text, not read by code."""

    PATH = os.path.join(FIX, "comext_cut_two_reporters_2025.json")

    def test_the_file_is_small_and_holds_the_two_reporters_and_the_twelve_months(self):
        self.assertLess(os.path.getsize(self.PATH), 150_000)
        answer = load(self.PATH)
        self.assertEqual(answer["size"], [1, 2, 278, 1, 1, 1, 12])
        self.assertEqual(sorted(answer["dimension"]["reporter"]["category"]["index"]), ["EU27_2020", "NL"])
        self.assertEqual(sorted(answer["dimension"]["time"]["category"]["index"]), [f"2025-{m:02d}" for m in range(1, 13)])

    def test_the_parser_gives_the_cells_typed_by_hand(self):
        parsed = F.parse(load(self.PATH))
        rows = {(m, r, p): h for m, r, p, c, h in parsed.rows}
        typed = {
            ("2025-01", "NL", "US"): 6357989.57,
            ("2025-09", "NL", "NG"): 900896.9,
            ("2025-05", "EU27_2020", "NG"): 6251514.85,
            ("2025-06", "EU27_2020", "PE"): 2092821.43,
            ("2025-10", "EU27_2020", "PE"): 0.0,
        }
        for key, hkg in typed.items():
            self.assertIn(key, rows, key)
            self.assertEqual(rows[key], hkg, key)
        self.assertEqual({c for _, _, _, c, _ in parsed.rows}, {"271111"})
        self.assertEqual(parsed.to, "2025-12")
        self.assertEqual(parsed.years, {"2025"})
        self.assertEqual(parsed.reporters, ["EU27_2020", "NL"])

    def test_a_month_of_zero_quantity_is_a_row_and_a_partner_that_is_an_aggregate_is_not(self):
        parsed = F.parse(load(self.PATH))
        zero = [(m, r, p) for m, r, p, c, h in parsed.rows if h == 0.0]
        self.assertIn(("2025-10", "EU27_2020", "PE"), zero)
        self.assertEqual(sum(1 for m, r, p, c, h in parsed.rows if p.startswith(("EXT_", "INT_"))), 0)
        self.assertGreater(parsed.aggregates, 0)


class TheFiveChecks(unittest.TestCase):
    def setUp(self):
        self.code, self.answer = next(iter(fixture("crude-oil")["answers"].items()))
        self.cache = fixture_cache("crude-oil")

    def take(self, answer):
        return F.take(self.code, "crude-oil", answer, self.cache, "2026-12-16")

    def test_the_fixture_answer_passes_all_five(self):
        self.assertEqual(F.shape_ok(self.answer, self.code), (True, ""))
        self.assertEqual(self.take(self.answer)["status"], "read")

    def test_shape(self):
        bad = copy.deepcopy(self.answer)
        bad["id"] = list(reversed(bad["id"]))
        self.assertFalse(F.shape_ok(bad)[0])
        for mutate in (lambda a: a.update(updated="soon"), lambda a: a.update(value=None), lambda a: a.update(version="1.0"),
                       lambda a: a["dimension"]["indicators"]["category"].update(index={"VALUE_IN_EUROS": 0}),
                       lambda a: a["dimension"]["flow"]["category"].update(index={"2": 0}),
                       lambda a: a["dimension"]["time"]["category"].update(index={"soon": 0}),
                       lambda a: a.update(size=a["size"][:-1] + [1])):
            bad = copy.deepcopy(self.answer)
            mutate(bad)
            self.assertFalse(F.shape_ok(bad, self.code)[0])
        self.assertFalse(F.shape_ok("<html>", self.code)[0])
        self.assertFalse(F.shape_ok(self.answer, "271111")[0], "the product is the one asked for")
        out = self.take({"id": ["x"]})
        self.assertEqual((out["status"], out["check"]), ("refused", "shape"))

    def test_empty(self):
        empty = copy.deepcopy(self.answer)
        empty["value"] = {}
        self.assertFalse(F.not_empty(empty, True)[0])
        self.assertTrue(F.not_empty(empty, False)[0])
        out = self.take(empty)
        self.assertEqual((out["status"], out["check"]), ("refused", "empty"))

    def test_behind(self):
        self.assertEqual(F.not_behind("2026-09", "2026-09"), (True, ""))
        self.assertEqual(F.not_behind("2026-10", "2026-09"), (True, ""))
        self.assertFalse(F.not_behind("2026-08", "2026-09")[0])
        self.assertFalse(F.not_behind(None, "2026-09")[0])
        self.assertTrue(F.not_behind("2026-08", None)[0])
        last = F.parse(self.answer).to
        short = copy.deepcopy(self.answer)
        months = list(short["dimension"]["time"]["category"]["index"])
        last_pos = months.index(last)
        short["value"] = {k: v for k, v in short["value"].items() if int(k) % len(months) != last_pos}
        out = self.take(short)
        self.assertEqual((out["status"], out["check"]), ("refused", "behind"))

    def test_fewer_series(self):
        self.assertTrue(F.not_fewer({("A", "B"): 9.0}, {("A", "B"): 9.0})[0])
        big = {(f"R{i}", "P"): 9.0 for i in range(10)}
        self.assertTrue(F.not_fewer(dict(list(big.items())[:9]), big)[0], "nine of ten is the share asked for")
        self.assertFalse(F.not_fewer(dict(list(big.items())[:8]), big)[0])
        self.assertTrue(F.not_fewer({}, {("A", "B"): 1.0})[0], "a series under the floor does not count")
        thin = copy.deepcopy(self.answer)
        keep = sorted(thin["value"], key=int)[: len(thin["value"]) // 3]
        thin["value"] = {k: thin["value"][k] for k in keep}
        out = self.take(thin)
        self.assertIn(out["check"], ("fewer series", "behind"))
        self.assertEqual(out["status"], "refused")

    def test_a_unit_read_wrong_is_refused(self):
        for factor in (10, 1000):
            out = self.take(scaled(self.answer, factor))
            self.assertEqual((out["status"], out["check"]), ("refused", "unit trap"), f"a factor {factor}")
        for factor in (0.1, 0.001):   # the series fall under the floor of the cache: refused by the check on series, or by the total
            out = self.take(scaled(self.answer, factor))
            self.assertEqual(out["status"], "refused", f"a factor {factor}")
            self.assertIn(out["check"], ("unit trap", "fewer series"))
        self.assertFalse(F.unit_trap(10.0, 1.0)[0])
        self.assertTrue(F.unit_trap(1.5, 1.0)[0])
        self.assertTrue(F.unit_trap(1.0, 2.0)[0], "a factor of two is the limit")
        self.assertFalse(F.unit_trap(0.0, 1.0)[0])
        self.assertTrue(F.unit_trap(0.0, 0.0)[0])

    def test_a_revision_is_not_refused(self):
        out = self.take(scaled(self.answer, 1.05))
        self.assertEqual(out["status"], "read")

    def test_a_refusal_keeps_the_rows_of_the_code(self):
        before = list(self.cache.rows[self.code])
        meta = json.dumps(self.cache.meta, sort_keys=True)
        self.take(scaled(self.answer, 1000))
        self.assertEqual(self.cache.rows[self.code], before)
        self.assertEqual(json.dumps(self.cache.meta, sort_keys=True), meta)

    def test_the_cache_bytes_are_untouched_after_a_refusal(self):
        with tempfile.TemporaryDirectory() as tmp:
            src, files = os.path.join(tmp, "answers"), {}
            os.makedirs(src)
            csv_path, meta_path = os.path.join(tmp, "c.csv.gz"), os.path.join(tmp, "m.json")
            for g in ("crude-oil",):
                for code, answer in fixture(g)["answers"].items():
                    with open(os.path.join(src, f"{code}.json"), "w") as f:
                        json.dump(answer, f)
            lanes = os.path.join(tmp, "lanes")   # the lane file of the group, with the year the fixture has values for (it holds the last months only)
            os.makedirs(lanes)
            doc = lanes_of("crude-oil")
            doc["y"] = 2025
            with open(os.path.join(lanes, "crude-oil.json"), "w") as f:
                json.dump(doc, f)
            args = ["--from-file", src, "--groups", "crude-oil", "--cache", csv_path, "--meta", meta_path, "--lanes-dir", lanes, "--read", "2026-12-02"]
            with contextlib_redirect():
                self.assertEqual(F.main(args), 0)
            before = (open(csv_path, "rb").read(), open(meta_path, "rb").read())
            for code, answer in fixture("crude-oil")["answers"].items():
                with open(os.path.join(src, f"{code}.json"), "w") as f:
                    json.dump(scaled(answer, 10), f)
            with contextlib_redirect():
                self.assertEqual(F.main(args[:-2] + ["--read", "2027-01-15"]), 1)
            self.assertEqual((open(csv_path, "rb").read(), open(meta_path, "rb").read()), before)


class contextlib_redirect:
    """Silence the reader's report while a test calls main()."""

    def __enter__(self):
        self.old, sys.stdout = sys.stdout, io.StringIO()

    def __exit__(self, *exc):
        sys.stdout = self.old


ROBOTS_TEXT = slurp(os.path.join(FIX, "eurostat_robots.txt"))


class Recorder:
    """A mocked downloader: records every call with its keywords, answers the robots file and the answers of a dict."""

    def __init__(self, robots=ROBOTS_TEXT, answers=None, error=None):
        self.calls, self.robots, self.answers, self.error = [], robots, answers or {}, error

    def get_text(self, url, **kw):
        self.calls.append(("text", url, kw))
        if isinstance(self.robots, Exception):
            raise self.robots
        return self.robots

    def get_json(self, url, **kw):
        self.calls.append(("json", url, kw))
        if self.error:
            raise self.error
        return self.answers[re.search(r"product=(\d+)", url).group(1)]


def request_list(groups):
    lane_files = F.load_lane_files(groups)
    return F.plan(groups, lane_files)


class TheRobotsRule(unittest.TestCase):
    def test_a_path_the_file_disallows_is_not_requested(self):
        reqs = request_list(["crude-oil"])
        rec = Recorder(robots="User-agent: *\nDisallow: /eurostat/api/\n")
        with self.assertRaises(F.HostStopped) as ctx:
            F.run_live(reqs, F.Cache(), get_text=rec.get_text, get_json=rec.get_json)
        self.assertIn("disallows", str(ctx.exception))
        self.assertEqual([c[0] for c in rec.calls], ["text"], "the robots file was asked, the path never")

    def test_an_answer_to_the_robots_file_other_than_200_or_404_stops_the_host(self):
        reqs = request_list(["crude-oil"])
        for err in ("HTTP 500 after 2 attempts (ec.europa.eu)", "HTTP 403 for ec.europa.eu/robots.txt", "HTTP 410 for ec.europa.eu/robots.txt", "empty response"):
            rec = Recorder(robots=fetch.FetchError(err))
            with self.assertRaises(F.HostStopped):
                F.run_live(reqs, F.Cache(), get_text=rec.get_text, get_json=rec.get_json)
            self.assertEqual([c[0] for c in rec.calls], ["text"], err)

    def test_a_host_with_no_robots_file_is_asked(self):
        reqs = request_list(["crude-oil"])
        rec = Recorder(robots=fetch.FetchError("HTTP 404 for ec.europa.eu/robots.txt"), answers={reqs[0]["code"]: fixture("crude-oil")["answers"][reqs[0]["code"]]})
        out = F.run_live(reqs, F.Cache(), get_text=rec.get_text, get_json=rec.get_json)
        self.assertEqual([o["status"] for o in out], ["read"])

    def test_the_saved_robots_file_allows_every_request_of_the_module(self):
        rules = F.robots_rules(Recorder().get_text)
        for r in request_list(GROUPS):
            self.assertTrue(F.allowed(rules, r["url"]), r["url"])

    def test_the_portlet_rules_of_the_file_do_not_concern_the_api_path(self):
        """RobotFileParser reads the `*` of a rule differently from one Python version to the next (older ones read it as a plain character).
        Whatever it does with the rules of the portlets of the site, none of them can match the path of the API: read as wildcards, they
        do not match it. A rule is read here as the robots standard reads it, and the parser is not "fixed" to agree."""
        path = "/eurostat/api/comext/dissemination/statistics/1.0/data/DS-045409?format=JSON&freq=M&reporter=EU27_2020&product=270900"
        rules = [l.split(":", 1)[1].strip() for l in ROBOTS_TEXT.splitlines() if l.startswith("Disallow:") and "/eurostat/" in l]
        wild = [r for r in rules if "*" in r]
        self.assertTrue(wild, "the file holds wildcard rules for the portlets of the site")
        for r in rules:
            pattern = "^" + ".*".join(re.escape(part) for part in r.split("*"))
            self.assertIsNone(re.match(pattern, path), f"the rule {r} would match the API path")


class ThePaceAndTheClient(unittest.TestCase):
    def test_every_request_passes_the_pace_and_the_attempts(self):
        reqs = request_list(["crude-oil", "lng"])
        answers = {code: a for g in ("crude-oil", "lng") for code, a in fixture(g)["answers"].items()}
        rec = Recorder(answers=answers)
        out = F.run_live(reqs, F.Cache(), get_text=rec.get_text, get_json=rec.get_json)
        self.assertEqual([o["status"] for o in out], ["read"] * len(reqs))
        self.assertEqual(len(rec.calls), len(reqs) + 1)
        for kind, url, kw in rec.calls:
            self.assertGreaterEqual(kw.get("min_interval", 0), 3, url)
            self.assertEqual(kw.get("attempts"), 2, url)
        self.assertEqual(rec.calls[0][1], F.ROBOTS, "the robots file first")
        self.assertEqual([c[0] for c in rec.calls], ["text"] + ["json"] * len(reqs))
        self.assertGreaterEqual(F.MIN_INTERVAL, 3)
        self.assertEqual(F.ATTEMPTS, 2)

    def test_three_codes_in_a_row_that_failed_stop_the_host_and_what_was_read_stays(self):
        reqs = request_list(["coal"])
        good = fixture("coal")["answers"]
        order = [r["code"] for r in reqs]
        seq = iter([good[order[0]], fetch.FetchError("HTTP 500 after 2 attempts (ec.europa.eu)"), fetch.FetchError("HTTP 500 after 2 attempts (ec.europa.eu)"),
                    fetch.FetchError("HTTP 500 after 2 attempts (ec.europa.eu)"), good[order[4]]])
        calls = []

        def get_json(url, **kw):
            calls.append(url)
            item = next(seq)
            if isinstance(item, Exception):
                raise item
            return item

        cache = F.Cache()
        with self.assertRaises(F.HostStopped) as ctx:
            F.run_live(reqs, cache, get_text=Recorder().get_text, get_json=get_json)
        self.assertEqual(len(calls), 4, "the fifth code is not asked")
        self.assertEqual([o["status"] for o in ctx.exception.outcomes], ["read", "failed", "failed", "failed"])
        self.assertEqual(list(cache.rows), [order[0]], "the rows read before the stop are in the cache")

    def test_two_failures_then_a_success_do_not_stop_the_host(self):
        reqs = request_list(["coal"])
        good = fixture("coal")["answers"]
        order = [r["code"] for r in reqs]
        seq = iter([fetch.FetchError("HTTP 500"), fetch.FetchError("HTTP 500"), good[order[2]], good[order[3]], good[order[4]]])

        def get_json(url, **kw):
            item = next(seq)
            if isinstance(item, Exception):
                raise item
            return item

        out = F.run_live(reqs, F.Cache(), get_text=Recorder().get_text, get_json=get_json)
        self.assertEqual([o["status"] for o in out], ["failed", "failed", "read", "read", "read"])

    def test_the_modules_ask_through_the_shared_downloader_only(self):
        for rel in ("pipeline/trade/fetch_comext.py", "pipeline/trade/monthly_codes.py", "pipeline/freight/build_lanes_monthly.py"):
            src = slurp(os.path.join(ROOT, rel))
            for forbidden in ("urllib.request", "urlopen(", "requests.get(", "requests.post(", "requests.Session(", "http.client", "socket."):
                self.assertNotIn(forbidden, src, f"{rel}: {forbidden}")
        src = slurp(os.path.join(ROOT, "pipeline", "trade", "fetch_comext.py"))
        self.assertIn("from common import fetch", src)
        self.assertNotIn("User-Agent", src, "the client's name is the helper's")
        self.assertNotIn("headers=", src)
        self.assertEqual(fetch.USER_AGENT, "data-update-script/1.0 (python-requests)")

    def test_the_builder_reads_no_raw_file_and_no_clock(self):
        src = slurp(os.path.join(ROOT, "pipeline", "freight", "build_lanes_monthly.py"))
        code = "\n".join(l for l in src.splitlines() if not l.lstrip().startswith("#"))
        body = code.split('"""', 2)[2]
        for forbidden in ('"raw"', "'raw'", "raw/", "datetime", "time.time", "today", "get_json", "get_text", "fetch."):
            self.assertNotIn(forbidden, body, forbidden)

    def test_no_scheduled_workflow_runs_the_reader(self):
        wf = os.path.join(ROOT, ".github", "workflows")
        for name in os.listdir(wf):
            text = slurp(os.path.join(wf, name))
            self.assertNotIn("fetch_comext", text, name)


class TheCache(unittest.TestCase):
    def test_the_same_rows_give_the_same_bytes_and_no_time_stamp(self):
        cache = fixture_cache("lng")
        a = F.cache_bytes(cache)
        import time
        time.sleep(1.1)
        b = F.cache_bytes(cache)
        self.assertEqual(a, b)
        self.assertEqual(a[:2], b"\x1f\x8b")
        self.assertEqual(a[4:8], b"\0\0\0\0", "the header's modification time is zero")
        self.assertEqual(a[3], 0, "no file name in the archive")
        with tempfile.TemporaryDirectory() as tmp:
            p1, p2 = os.path.join(tmp, "a.csv.gz"), os.path.join(tmp, "b.csv.gz")
            F.write_cache(cache, p1, os.path.join(tmp, "a.json"))
            time.sleep(1.1)
            F.write_cache(cache, p2, os.path.join(tmp, "b.json"))
            self.assertEqual(open(p1, "rb").read(), open(p2, "rb").read())
            self.assertEqual(open(os.path.join(tmp, "a.json"), "rb").read(), open(os.path.join(tmp, "b.json"), "rb").read())
            self.assertFalse([n for n in os.listdir(tmp) if n.endswith(".tmp")])

    def test_the_file_is_sorted_and_reads_back(self):
        cache = fixture_cache("coal")
        with tempfile.TemporaryDirectory() as tmp:
            p, m = os.path.join(tmp, "c.csv.gz"), os.path.join(tmp, "m.json")
            F.write_cache(cache, p, m)
            with gzip.open(p, "rt", newline="") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(list(rows[0]), F.FIELDS)
            keys = [(r["code"], r["r"], r["p"], r["m"]) for r in rows]
            self.assertEqual(keys, sorted(keys))
            self.assertEqual({r["f"] for r in rows}, {"M"})
            self.assertTrue(all(re.fullmatch(r"-?\d+\.\d\d", r["hkg"]) for r in rows))
            back = F.read_cache(p, m)
            self.assertEqual({c: sorted(v) for c, v in back.rows.items()}, {c: sorted(v) for c, v in cache.rows.items()})
            self.assertEqual(back.meta, cache.meta)

    def test_a_code_read_again_replaces_its_rows_and_no_other(self):
        cache = fixture_cache("coal")
        codes = MC.CODES["eurostat"]["coal"]["codes"]
        first, other = codes[0], codes[1]
        other_rows, other_meta = list(cache.rows[other]), cache.meta["read"][other]
        answer = fixture("coal")["answers"][first]
        # the same answer with one partner's figures gone: its rows leave the cache with the replaced code
        drop = next(p for _, _, p, _, _ in cache.rows[first])
        again = copy.deepcopy(answer)
        names = list(again["dimension"]["partner"]["category"]["index"])
        gone = names.index(drop)
        n_t = again["size"][-1]
        again["value"] = {k: v for k, v in again["value"].items() if (int(k) // n_t) % len(names) != gone}
        out = F.take(first, "coal", again, cache, "2027-01-15")
        if out["status"] == "refused":      # the check on series may refuse a thin answer: then nothing changes
            self.assertEqual(cache.meta["read"][first], "2026-12-02")
        else:
            self.assertFalse([r for r in cache.rows[first] if r[2] == drop])
            self.assertEqual(cache.meta["read"][first], "2027-01-15")
        self.assertEqual(cache.rows[other], other_rows)
        self.assertEqual(cache.meta["read"][other], other_meta)

    def test_replace_takes_every_row_of_the_code_and_leaves_the_others(self):
        cache = F.Cache({"A": [("2026-01", "DE", "US", "A", 1.0)], "B": [("2026-01", "DE", "US", "B", 2.0)]})
        parsed = F.Parsed()
        parsed.rows, parsed.updated, parsed.to, parsed.reporters = [("2026-02", "DE", "SA", "A", 3.0)], "2026-11-13T11:00:00+0100", "2026-02", ["DE"]
        cache.replace("A", parsed, "2026-12-02")
        self.assertEqual(cache.rows, {"A": [("2026-02", "DE", "SA", "A", 3.0)], "B": [("2026-01", "DE", "US", "B", 2.0)]})
        self.assertEqual(cache.meta["read"], {"A": "2026-12-02"})


def build_tree(tmp, lane_year=None):
    """A tree of tracked inputs only (symbolic links to the real files, no raw/), so that the builder is run as GitHub's checks run it."""
    for rel in ("pipeline/cache/monthly_comext.csv.gz", "pipeline/cache/monthly_comext_meta.json", "pipeline/cache/baci_flows.csv.gz", "data/countries/index.json",
                "pipeline/cache/monthly_census.csv.gz", "pipeline/cache/monthly_census_meta.json", "pipeline/cache/census_country_iso.csv",
                "pipeline/cache/monthly_comtrade.csv.gz", "pipeline/cache/monthly_comtrade_meta.json", "pipeline/cache/eia_barrels_per_tonne.json",
                "pipeline/cache/us_lpg_volumes.json"):
        os.makedirs(os.path.join(tmp, os.path.dirname(rel)), exist_ok=True)
        os.symlink(os.path.join(ROOT, rel), os.path.join(tmp, rel))
    for d in ("lanes", "pairs"):
        os.makedirs(os.path.join(tmp, "data", "freight", d), exist_ok=True)
        for name in sorted(os.listdir(os.path.join(ROOT, "data", "freight", d))):
            src = os.path.join(ROOT, "data", "freight", d, name)
            dst = os.path.join(tmp, "data", "freight", d, name)
            if d == "lanes" and lane_year is not None:
                doc = load(src)
                doc["y"] = lane_year
                with open(dst, "w", encoding="utf-8") as f:
                    json.dump(doc, f, separators=(",", ":"))
            else:
                os.symlink(src, dst)
    return tmp


def eurostat_part(text):
    """The part of a group file that the importers of Eurostat wrote: the file without the readings of the United States and of India, or None for a group
    that only they speak for (the Census part is tested in test_census_first_load.py, India's in test_comtrade_builder.py). The file's ``to`` is the
    latest month of all its reporters, whichever source they are from; the part's ``to`` is that of the reporters that are left."""
    doc = json.loads(text)
    if not any(r["r"] == "EU27" for r in doc["reporters"]):
        return None
    doc["reporters"] = [r for r in doc["reporters"] if r["r"] not in ("USA", "IND")]
    doc["series"] = [s for s in doc["series"] if s["r"] not in ("USA", "IND")]
    doc["to"] = max(r["to"] for r in doc["reporters"])
    return doc


class TheBuilder(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        build_tree(cls.tmp)
        cls.files = B.build(cls.tmp)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_a_rebuild_from_the_tracked_inputs_alone_is_the_tracked_files_byte_for_byte(self):
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "raw")))
        r = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "pipeline", "freight", "build_lanes_monthly.py"), "--root", self.tmp], capture_output=True, text=True, env=ENV, cwd=self.tmp)
        self.assertEqual(r.returncode, 0, r.stderr)
        out = os.path.join(self.tmp, "data", "freight", "lanes-monthly")
        self.assertEqual(sorted(os.listdir(out)), sorted(os.listdir(OUT)))
        for name in os.listdir(OUT):
            self.assertEqual(open(os.path.join(out, name), "rb").read(), open(os.path.join(OUT, name), "rb").read(), name)
        self.assertEqual(open(os.path.join(self.tmp, "pipeline", "cache", "monthly_trade_checks.json"), "rb").read(), open(CHECKS, "rb").read())

    def test_check_passes_on_the_tracked_files_and_fails_on_a_difference(self):
        r = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "pipeline", "freight", "build_lanes_monthly.py"), "--check"], capture_output=True, text=True, env=ENV)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "lanes-monthly")
            shutil.copytree(OUT, out)
            with open(os.path.join(out, "lng.json"), "a") as f:
                f.write(" ")
            self.assertEqual(B.main(["--check", "--out", out]), 1)
            self.assertEqual(B.differences(out, CHECKS, OUT, CHECKS), ["lng.json"])

    def test_the_first_month_is_the_caches_and_does_not_follow_the_year_of_the_lane_files(self):
        meta = load(F.CACHE_META)
        with tempfile.TemporaryDirectory() as tmp:
            build_tree(tmp, lane_year=load(os.path.join(ROOT, "data", "freight", "lanes", "crude-oil.json"))["y"] + 1)
            moved = B.build(tmp)
        for g in GROUPS:
            a, b = eurostat_part(self.files["files"][f"{g}.json"]), eurostat_part(moved["files"][f"{g}.json"])
            self.assertEqual(a["from"], meta["window_from"])
            self.assertEqual(b["from"], meta["window_from"])
            if g == "crude-oil":
                self.assertEqual(b["base"], a["base"] + 1)
                self.assertEqual(b["reporters"][0]["cover"]["y"], a["base"] + 1)
            b["base"] = a["base"]
            b["reporters"][0]["cover"]["y"] = a["reporters"][0]["cover"]["y"]
            for doc in (a, b):
                for s in doc["series"]:
                    s.pop("x", None)   # the ratio to the yearly flow is that of the base year: it moves with it
                    s.pop("xk", None)
            self.assertEqual(a, b, "only the base year (and the year of the cover, and the ratios to the yearly flow) moved: the series do not")

    def test_every_group_file_has_the_shape_and_every_series_is_a_lane_or_a_bloc_series(self):
        index = json.loads(self.files["files"]["index.json"])
        self.assertEqual(index["groups"], sorted(index["groups"]))
        self.assertEqual(sorted(f[:-5] for f in self.files["files"] if f != "index.json"), index["groups"])
        self.assertEqual(index["to"], max(json.loads(self.files["files"][f"{g}.json"])["to"] for g in index["groups"]))
        for g in index["groups"]:
            doc, lane_doc = eurostat_part(self.files["files"][f"{g}.json"]), lanes_of(g)
            if doc is None:
                continue
            self.assertEqual(list(doc), ["group", "label", "u", "unit", "dec", "from", "base", "to", "reporters", "series"])
            self.assertEqual((doc["group"], doc["u"], doc["unit"], doc["base"]), (g, "kt", lane_doc["unit"], lane_doc["y"]))
            self.assertEqual(doc["label"], lane_doc.get("label") or g)
            self.assertEqual(doc["dec"], B.DEC, "every value is in thousand tonnes to the tonne, whatever the unit the page prints")
            lanes = {(l["o"], l["d"]) for l in lane_doc["lanes"] if l["set"] in ("main", "history")}
            n_months = B.month_index(doc["to"], doc["from"]) + 1
            blocs = 0
            for s in doc["series"]:
                self.assertEqual(s["f"], "M")
                self.assertIn(list(s), (["r", "f", "p", "v"], ["r", "f", "p", "v", "x", "xk"]))
                if s["r"] == "EU27":
                    blocs += 1
                    self.assertNotIn(s["p"], MC.EU27)
                else:
                    self.assertIn((s["p"], s["r"]), lanes, f"{g}: {s['p']} to {s['r']} is no lane of the group")
                    self.assertIn(s["r"], MC.EU27)
                    self.assertNotIn(s["p"], MC.EU27)
                self.assertGreaterEqual(sum(v is not None for v in s["v"]), 3)
                self.assertIsNotNone(s["v"][-1], "trailing months with no figure are cut")
                self.assertLessEqual(len(s["v"]), n_months)
                self.assertTrue(all(v is None or (isinstance(v, (int, float)) and v >= 0) for v in s["v"]))
            self.assertLessEqual(blocs, B.BLOC_PARTNERS)
            self.assertEqual({r["r"] for r in doc["reporters"]}, {s["r"] for s in doc["series"]})
            destinations = {d for o, d in lanes if d in MC.EU27}
            self.assertLessEqual({r["r"] for r in doc["reporters"]} - {"EU27"}, destinations, "a member state that is the destination of no lane of the group is not a reporter of its file")
            self.assertEqual(doc["reporters"][0]["r"], "EU27")
            whole = json.loads(self.files["files"][f"{g}.json"])
            self.assertEqual(whole["to"], max(r["to"] for r in whole["reporters"]), "the file's latest month is the latest of its reporters, whichever source")
            for r in doc["reporters"]:
                self.assertEqual(r["s"], MC.SOURCE_ID)
                self.assertLessEqual(r["to"], doc["to"])
                self.assertGreaterEqual(r["to"], B.month_name(doc["from"], max(len(s["v"]) for s in doc["series"] if s["r"] == r["r"]) - 1), "no series runs past its reporter's latest month")
            self.assertEqual([("cover" in r) for r in doc["reporters"]], [True] + [False] * (len(doc["reporters"]) - 1))

    def test_a_lane_series_is_the_sum_of_the_codes_and_partner_codes_read_by_hand(self):
        """Recomputed from the text of the cache, with no code of the builder: month by month, units of 100 kg to thousand tonnes."""
        rows = {}
        with gzip.open(F.CACHE_CSV, "rt", newline="") as f:
            for rec in csv.DictReader(f):
                rows.setdefault((rec["r"], rec["p"], rec["m"]), {})[rec["code"]] = float(rec["hkg"])
        meta = load(F.CACHE_META)
        a2 = MC.atlas_a2()
        checked = 0
        for g in json.loads(self.files["files"]["index.json"])["groups"]:
            doc = eurostat_part(self.files["files"][f"{g}.json"])
            if doc is None:
                continue
            codes = MC.CODES["eurostat"][g]["codes"]
            for s in doc["series"]:
                reporter = "EU27_2020" if s["r"] == "EU27" else MC.COMEXT_REPORTER[s["r"]]
                partners = [c for c, iso in list(a2.items()) + list(MC.PARTNER_EXTRA.items()) if iso == s["p"]]
                for i, v in enumerate(s["v"]):
                    month = B.month_name(doc["from"], i)
                    got = [rows[(reporter, p, month)][c] for p in partners for c in codes if (reporter, p, month) in rows and c in rows[(reporter, p, month)]]
                    got = [x for x in got if x != 0]    # a record with no net mass is no figure
                    if v is None:
                        self.assertEqual(got, [], f"{g} {s['r']} {s['p']} {month}: a figure is in the cache, the file says no figure")
                    else:
                        want = sum(got) * 0.0001
                        self.assertAlmostEqual(v, want, delta=10 ** -doc["dec"] / 2 + 1e-9, msg=f"{g} {s['r']} {s['p']} {month}")
                        checked += 1
            self.assertEqual(set(doc["reporters"][0]["codes"]), set(codes))
            for r in doc["reporters"]:
                mine = [c for c in codes if (("EU27_2020" if r["r"] == "EU27" else MC.COMEXT_REPORTER[r["r"]]) in meta["reporters"][c])]
                self.assertEqual(r["codes"], mine)
                self.assertEqual(r["upd"], min(meta["updated"][c][:10] for c in mine))
                self.assertEqual(r["read"], min(meta["read"][c] for c in mine))
        self.assertGreater(checked, 500)

    def test_the_cover_is_the_share_of_the_groups_pairs_read_by_hand(self):
        for g in json.loads(self.files["files"]["index.json"])["groups"]:
            doc, pairs, lane_doc = eurostat_part(self.files["files"][f"{g}.json"]), load(os.path.join(ROOT, "data", "freight", "pairs", f"{g}.json")), lanes_of(g)
            if doc is None:
                continue
            ix = {c: i for i, c in enumerate(pairs["cols"])}
            total = sum(r[ix["kt"]] for r in pairs["rows"])
            eu = sum(r[ix["kt"]] for r in pairs["rows"] if r[ix["d"]] in MC.EU27 and r[ix["o"]] not in MC.EU27)
            cover = doc["reporters"][0]["cover"]
            self.assertAlmostEqual(cover["v"], eu / total, delta=0.0006)
            self.assertEqual(cover["y"], lane_doc["y"])
            self.assertAlmostEqual(cover["tot"], total / (1000 if lane_doc["unit"] == "Mt" else 1), delta=0.06 if lane_doc["unit"] == "Mt" else 0.5)

    def test_the_tracked_data_folder_is_what_the_builder_gives(self):
        for name, text in self.files["files"].items():
            self.assertEqual(slurp(os.path.join(OUT, name)), text, name)
        self.assertEqual(slurp(CHECKS), self.files["checks"])


class TheZeroOfAReporterThatGivesNoQuantity(unittest.TestCase):
    """The real answers hold records whose net mass is 0 for every month (a reporter that gives the record and no quantity): that is no figure,
    never a series of zeros."""

    def build(self, rows):
        cache = F.Cache()
        cache.meta.update(to={"270900": "2026-05"}, reporters={"270900": ["DE", "FR", "EU27_2020"]}, updated={"270900": "2026-11-13T11:00:00+0100"}, read={"270900": "2026-12-02"})
        cache.rows = {"270900": rows}
        lane_doc = {"group": "crude-oil", "label": None, "unit": "Mt", "y": 2024, "lanes": [{"o": "USA", "d": "DEU", "set": "main"}, {"o": "USA", "d": "FRA", "set": "main"}]}
        pairs_doc = {"cols": ["o", "d", "kt"], "rows": [["USA", "DEU", 100], ["USA", "FRA", 100], ["USA", "CHN", 100]]}
        return B.build_group("crude-oil", lane_doc, pairs_doc, cache, MC.atlas_a2())

    def test_zero_months_are_no_figure_and_a_reporter_of_zeros_has_no_series(self):
        months = ["2024-01", "2024-02", "2024-03", "2024-04", "2024-05"]
        rows = [(m, "DE", "US", "270900", h) for m, h in zip(months, [1000000.0, 0.0, 2000000.0, 3000000.0, 4000000.0])]
        rows += [(m, "FR", "US", "270900", 0.0) for m in months]
        rows += [(m, "EU27_2020", "US", "270900", h) for m, h in zip(months, [1000000.0, 4.0, 2000000.0, 3000000.0, 4000000.0])]
        doc, vals = self.build(rows)
        series = {(s["r"], s["p"]): s["v"] for s in doc["series"]}
        self.assertEqual(series[("DEU", "USA")], [100, None, 200, 300, 400])
        self.assertNotIn(("FRA", "USA"), series)
        self.assertEqual(series[("EU27", "USA")], [100, 0, 200, 300, 400], "a small figure that rounds to the decimals kept stays a figure")
        self.assertEqual([r["r"] for r in doc["reporters"]], ["EU27", "DEU"])
        self.assertNotIn("FRA", vals)

    def test_a_series_with_fewer_than_three_figures_is_not_written(self):
        rows = [("2024-01", "DE", "US", "270900", 1000000.0), ("2024-02", "DE", "US", "270900", 1000000.0), ("2024-03", "DE", "US", "270900", 0.0)]
        doc, _ = self.build(rows + [("2024-04", "EU27_2020", "US", "270900", 1000000.0)])
        self.assertEqual(doc["series"], [])


class TheLatestMonthOfAReporter(unittest.TestCase):
    """A reporter's `to` is the latest month it reported, not the last month of its series. Every state is built here from a few records."""

    FIRST = F.WINDOW_FROM

    def build(self, rows, to):
        """``to`` is the latest month of the group's code in the meta, or {code: month} for a state with several codes."""
        cache = F.Cache()
        tos = to if isinstance(to, dict) else {"270900": to}
        cache.meta.update(to=tos, reporters={c: ["DE", "FR", "EU27_2020"] for c in tos}, updated={c: "2026-11-13T11:00:00+0100" for c in tos}, read={c: "2026-12-02" for c in tos})
        cache.rows = {}
        for row in rows:
            cache.rows.setdefault(row[3], []).append(row)
        lane_doc = {"group": "crude-oil", "label": None, "unit": "Mt", "y": 2024, "lanes": [{"o": "USA", "d": "DEU", "set": "main"}, {"o": "SAU", "d": "DEU", "set": "main"},
                                                                                            {"o": "USA", "d": "FRA", "set": "main"}]}
        pairs_doc = {"cols": ["o", "d", "kt"], "rows": [["USA", "DEU", 100], ["USA", "FRA", 100]]}
        return B.build_group("crude-oil", lane_doc, pairs_doc, cache, MC.atlas_a2())[0]

    def months(self, first, last):
        return [B.month_name(self.FIRST, i) for i in range(B.month_index(first, self.FIRST), B.month_index(last, self.FIRST) + 1)]

    def rows(self, reporter, partner, first, last, code="270900", h=1000000.0):
        return [(m, reporter, partner, code, h) for m in self.months(first, last)]

    def state(self):
        """The bloc and Germany report to May 2025; France is one month behind; Germany's lane from Saudi Arabia ends a year before its latest month; Germany's
        record of May 2025 is a record with no quantity under the code of another group."""
        rows = self.rows("EU27_2020", "US", "2024-01", "2025-05") + self.rows("EU27_2020", "SA", "2024-01", "2025-05")
        rows += self.rows("DE", "US", "2024-01", "2025-04") + self.rows("DE", "SA", "2024-01", "2024-05")
        rows += [("2025-05", "DE", "US", "271012", 0.0)]
        rows += self.rows("FR", "US", "2024-01", "2025-04")
        return rows

    def tos(self, doc):
        return {r["r"]: r["to"] for r in doc["reporters"]}

    def test_the_latest_month_is_the_reporters_own_and_a_series_can_end_before_it(self):
        doc = self.build(self.state(), "2025-05")
        self.assertEqual(self.tos(doc), {"EU27": "2025-05", "DEU": "2025-05", "FRA": "2025-04"})
        self.assertEqual(doc["to"], "2025-05")
        series = {(s["r"], s["p"]): len(s["v"]) for s in doc["series"]}
        self.assertEqual(series[("DEU", "USA")], B.month_index("2025-04", self.FIRST) + 1, "a series is cut after its last figure")
        self.assertEqual(series[("DEU", "SAU")], B.month_index("2024-05", self.FIRST) + 1, "a lane whose series ends a year before its reporter's latest month")
        self.assertLess(series[("DEU", "SAU")], series[("DEU", "USA")])

    def test_a_record_with_no_quantity_under_another_code_counts_and_without_it_the_month_does_not(self):
        rows = [r for r in self.state() if r[3] == "270900"]
        self.assertEqual(self.tos(self.build(rows, "2025-05"))["DEU"], "2025-04")
        self.assertEqual(self.tos(self.build(self.state(), "2025-05"))["DEU"], "2025-05")

    def test_no_reporter_is_later_than_the_latest_month_of_the_groups_codes(self):
        rows = [r for r in self.state() if r[0] <= "2025-04" or r[3] != "270900"] + [("2025-05", "EU27_2020", "US", "271012", 0.0)]
        doc = self.build(rows, "2025-04")
        self.assertEqual(self.tos(doc), {"EU27": "2025-04", "DEU": "2025-04", "FRA": "2025-04"}, "records of May under another code do not move a reporter past the group's codes")

    def test_the_latest_month_is_not_the_one_of_the_longest_series(self):
        doc = self.build(self.state(), "2025-05")
        longest = max(len(s["v"]) for s in doc["series"] if s["r"] == "DEU")
        self.assertNotEqual(B.month_name(self.FIRST, longest - 1), self.tos(doc)["DEU"])

    def test_the_bloc_keeps_the_twelve_origins_of_largest_total_over_its_own_window(self):
        """The ranking is recomputed with a few lines of this test, not with the builder's function: the window is the twelve months that end with the bloc's
        latest month; an origin with figures only before the window is not ranked by that total; a tie is broken by the origin's code."""
        a2 = MC.atlas_a2()
        small = ["CN", "JP", "KR", "IN", "BR", "AR", "AU", "CA", "MX", "NO", "RU", "TR"]
        rows = self.rows("EU27_2020", "US", "2024-01", "2024-03", h=900000000.0)               # a huge total, all of it before the window
        for i, c in enumerate(small):
            rows += self.rows("EU27_2020", c, "2024-01", "2025-05", h=1000000.0 * (1 + i // 2))   # pairs of origins with the same figures: ties
        rows += self.rows("EU27_2020", "SA", "2025-03", "2025-05", h=1000000.0 * 99)
        doc = self.build(rows, "2025-05")
        window = set(self.months("2024-06", "2025-05"))
        total = {}
        for m, r, p, code, h in rows:
            if m in window:
                total[a2[p]] = total.get(a2[p], 0) + h
        order = sorted(total, key=lambda k: (-total[k], k))
        got = sorted(s["p"] for s in doc["series"] if s["r"] == "EU27")
        self.assertEqual(got, sorted(order[:12]))
        self.assertNotIn("USA", got, "figures before the window only")
        tie = [k for k in order if total[k] == total[order[11]]]
        self.assertGreater(len(tie), 1, "the state has a tie at the twelfth place")
        self.assertEqual([k for k in tie if k in got], tie[:sum(k in got for k in tie)], "the tie is broken by the code, the smaller first")
        self.assertNotIn(tie[-1], got)

    def test_the_cap_is_the_latest_month_over_the_codes_of_the_group(self):
        """A group of two codes whose latest months differ: the cap is the later one, so that a reporter whose latest record is under the code that
        reaches the later month is not held back by the code that stops earlier, and none goes past the later one."""
        cache = F.Cache()
        cache.meta["to"] = {"a": "2025-03", "b": "2025-05", "c": None}
        self.assertEqual(B.group_latest(cache, ["a", "b"]), "2025-05")
        self.assertEqual(B.group_latest(cache, ["b", "a", "c"]), "2025-05", "the order of the codes does not matter and a code with no month is not one")
        self.assertEqual(B.group_latest(cache, ["a", "c", "unknown"]), "2025-03")
        self.assertIsNone(B.group_latest(cache, ["c", "unknown"]))
        rows = self.rows("EU27_2020", "US", "2024-01", "2025-04") + self.rows("DE", "US", "2024-01", "2025-04")
        rows += [("2025-05", "EU27_2020", "US", "271012", 0.0), ("2025-05", "DE", "US", "271012", 0.0)]
        rows += [("2025-06", "DE", "US", "271012", 0.0)]
        with mock.patch.object(MC, "codes_for", return_value=["270900", "271012"]):
            doc = self.build(rows, {"270900": "2025-04", "271012": "2025-05"})
        self.assertEqual(self.tos(doc), {"EU27": "2025-05", "DEU": "2025-05"}, "the later of the two codes: a record of May under the second code counts, one of June does not")

    def test_the_bloc_ranks_its_origins_over_the_twelve_months_that_end_with_its_latest_month_even_when_its_last_figure_is_earlier(self):
        """The bloc reported May 2025 with a record of no quantity, so its last figure is April: the window is June 2024 to May 2025. An origin with its
        only large figure in May 2024 is in the window of April and out of the window of May."""
        others = ["CN", "JP", "KR", "IN", "BR", "AR", "AU", "CA", "MX", "NO", "RU", "TR"]
        rows = []
        for c in others:
            rows += self.rows("EU27_2020", c, "2024-01", "2025-04", h=1000000.0)
        rows += self.rows("EU27_2020", "SA", "2024-03", "2024-04", h=1.0) + self.rows("EU27_2020", "SA", "2024-05", "2024-05", h=1000000.0 * 999)
        rows += [("2025-05", "EU27_2020", "US", "271012", 0.0)]
        doc = self.build(rows, "2025-05")
        self.assertEqual(self.tos(doc)["EU27"], "2025-05")
        longest = max(len(s["v"]) for s in doc["series"] if s["r"] == "EU27")
        self.assertEqual(B.month_name(self.FIRST, longest - 1), "2025-04", "the last figure of the bloc is April")
        got = {s["p"] for s in doc["series"] if s["r"] == "EU27"}
        self.assertEqual(got, {MC.atlas_a2()[c] for c in others}, "the origin of May 2024 is outside the window of the bloc's latest month")

    def test_the_window_of_the_bloc_ends_with_its_latest_month_and_not_with_the_files(self):
        """An origin that the bloc declared only in the last months of the file but after the bloc's own latest month is not ranked by those months: the
        bloc's latest month is capped by the group's codes."""
        rows = self.rows("EU27_2020", "US", "2024-01", "2025-04", h=1000000.0)
        rows += self.rows("EU27_2020", "SA", "2024-01", "2024-03", h=1000000.0 * 999)
        rows += self.rows("EU27_2020", "SA", "2025-04", "2025-04", h=1.0)
        doc = self.build(rows, "2025-04")
        self.assertEqual(self.tos(doc)["EU27"], "2025-04")


class TheLatestMonthOfTheCensusAndOfIndia(unittest.TestCase):
    def lane(self, o, d):
        return {"y": 2024, "unit": "Mt", "lanes": [{"o": o, "d": d, "set": "main"}]}

    def test_the_bureaus_latest_month_is_the_latest_file_of_the_flow_that_was_read(self):
        info = {"read": "2026-12-02", "last_modified": "Wed, 04 Nov 2026 13:33:51 GMT", "domestic": True}
        names = [CM.file_name(f"2025-0{m}", "X") for m in range(1, 7)] + [CM.file_name("2025-09", "M")]
        meta = {"window_from": F.WINDOW_FROM, "files": {n: dict(info) for n in names}}
        rows = [(f"2025-0{m}", "1220", 10_000_000) for m in range(1, 5)] + [("2024", "1220", 9 * 10_000_000)]
        cache = CM.Cache(meta=meta)
        lane = self.lane("USA", "CAN")
        pairs = {"cols": ["o", "d", "kt"], "rows": [["USA", "CAN", 100]]}
        doc = B.add_census(B.census_skeleton("corn", lane, F.WINDOW_FROM), "corn", lane, pairs, cache, rows, {"1220": "CAN"}, {})
        rep = doc["reporters"][0]
        self.assertEqual(rep["to"], "2025-06", "the file of June of the exports was read; the imports' file of September is another flow")
        self.assertEqual(doc["to"], "2025-06")
        self.assertEqual(len(doc["series"][0]["v"]), B.month_index("2025-04", F.WINDOW_FROM) + 1, "the series is cut after its last figure")
        self.assertEqual(doc["dec"], B.DEC)
        self.assertEqual([v for v in doc["series"][0]["v"] if v is not None], [10.0] * 4)

    def test_a_file_before_the_window_is_not_a_latest_month_and_a_cache_with_no_file_has_none(self):
        meta = {"window_from": "2025-01", "files": {CM.file_name("2024-11", "X"): {"read": "2026-12-02"}}}
        self.assertIsNone(B.census_latest(CM.Cache(meta=meta), "X"))
        meta["files"][CM.file_name("2025-02", "X")] = {"read": "2026-12-02"}
        self.assertEqual(B.census_latest(CM.Cache(meta=meta), "X"), "2025-02")

    def test_the_latest_month_of_india_is_the_latest_the_reading_holds_and_the_shares_of_estimated_weight_follow_the_months(self):
        kg = 10_000_000
        rows = [(B.month_name("2024-01", i), "AUS", kg) for i in range(15)] + [(B.month_name("2024-01", i), "IDN", kg) for i in range(3)]
        est = {("2024-02", "coal", "AUS"): kg // 2, ("2024-06", "coal", "AUS"): kg // 2, ("2025-01", "coal", "AUS"): kg, ("2024-02", "coal", "IDN"): 1}
        meta = {"by": "hand", "window_from": "2024-01", "groups": {"coal": {"codes": ["270111"], "read": "2026-12-03"}}, "released": {}}
        cache = T.Cache({(m, "coal", p): v for m, p, v in rows}, meta, est)
        lane = self.lane("AUS", "IND")
        lane["lanes"].append({"o": "IDN", "d": "IND", "set": "main"})
        pairs = {"cols": ["o", "d", "kt"], "rows": [["AUS", "IND", 100]]}
        doc = B.add_comtrade(B.census_skeleton("coal", lane, "2024-01"), "coal", lane, pairs, cache, B.comtrade_rows_by_group(cache)["coal"], {})
        self.assertEqual(doc["reporters"][0]["to"], "2025-03")
        by = {s["p"]: s for s in doc["series"]}
        self.assertEqual(len(by["IDN"]["v"]), 3, "a series that ends long before its reporter's latest month")
        # the twelve months that end in March 2025 hold 120 kt of Australia, 15 kt of them estimated; the twelve of 2024 hold 120 kt, 10 kt of them estimated
        self.assertEqual((by["AUS"]["e12"], by["AUS"]["eb"]), (0.125, 0.083))
        self.assertNotIn("e12", by["IDN"], "a share under 0.005 is not written")
        self.assertNotIn("eb", by["IDN"])

    def test_the_two_windows_of_the_shares_of_estimated_weight_are_the_twelve_months_that_end_with_the_latest_month_and_the_twelve_of_the_base_year(self):
        """An estimated month sits on each edge of each window, with a mass that tells the cases apart (powers of two of one unit), so that a window moved by
        one month either way, or of eleven or of thirteen months, gives another share. The months run from 2024-01 to 2026-12, the base year is 2025: the
        twelve months of the base year (2025-01 to 2025-12) and the twelve that end with the latest month (2026-01 to 2026-12) touch each other. 2027-01, the month after the latest, holds an estimate and no weight."""
        mass, unit = 10_000_000, 300_000
        months = [B.month_name("2024-01", i) for i in range(36)]
        edges = {"2024-12": 1, "2025-01": 2, "2025-12": 4, "2026-01": 8, "2026-12": 16, "2027-01": 32}   # the multiples of the unit estimated in those months
        est = {(m, "coal", "AUS"): k * unit for m, k in edges.items()}
        meta = {"by": "hand", "window_from": "2024-01", "groups": {"coal": {"codes": ["270111"], "read": "2026-12-03"}}, "released": {}}
        cache = T.Cache({(m, "coal", "AUS"): mass for m in months}, meta, est)
        lane = {"y": 2025, "unit": "Mt", "lanes": [{"o": "AUS", "d": "IND", "set": "main"}]}
        pairs = {"cols": ["o", "d", "kt"], "rows": [["AUS", "IND", 100]]}
        doc = B.add_comtrade(B.census_skeleton("coal", lane, "2024-01"), "coal", lane, pairs, cache, B.comtrade_rows_by_group(cache)["coal"], {})
        self.assertEqual(doc["reporters"][0]["to"], "2026-12")
        s = doc["series"][0]
        # 2026-01 and 2026-12 (8 + 16 units) of twelve months of 10,000,000 kg; 2025-01 and 2025-12 (2 + 4 units) of the twelve of 2025
        self.assertEqual(s["e12"], round((8 + 16) * unit / (12 * mass), 3))
        self.assertEqual(s["eb"], round((2 + 4) * unit / (12 * mass), 3))
        self.assertEqual((s["e12"], s["eb"]), (0.06, 0.015))


class TheMonthsWithNoRecordInTheCommittedFiles(unittest.TestCase):
    """In a committed group file a month with no record of a series is `null`, never 0, whichever source speaks. What `null` and 0 mean, source by source,
    in terms of the cache the file is built from (each cache is read with its own reader; the expected months are summed here from the cache's rows, with no
    group, month or count typed):
      * Eurostat: a month with no row of the reporter, of the partner and of any code of the group is `null`; so is a month whose rows all hold a quantity
        of 0 (the reporter gave the record and no net mass); 0 needs rows with a quantity above 0 whose sum is under half a tonne.
      * the Census Bureau, a group in mass: `null` when the cache holds no row of positive mass of any of the partner's country codes in the month; 0 when
        it holds such rows and they sum to under half a tonne.
      * the Census Bureau, a group of volumes that the atlas converts (crude oil, LNG, LPG): the same rule over the converted rows, but a month can hold
        volume rows and still be `null`: a period is converted only if every code that has a quantity in it has a factor for that period, and a quantity
        that converts to 0 kg is no row.
      * UN Comtrade (India): `null` when the cache holds no row of positive weight of the partner in the month; 0 when it holds such rows under half a tonne."""

    SOURCES = ("eurostat-comext", "census-trade-monthly", "comtrade-monthly")

    @classmethod
    def setUpClass(cls):
        cls.docs = {n: load(os.path.join(OUT, n)) for n in sorted(os.listdir(OUT)) if n.endswith(".json") and n != "index.json"}
        cls.eurostat, cls.census, cls.comtrade = F.read_cache(), CM.read_cache(), T.read_cache()
        cls.a2 = MC.atlas_a2()
        with open(os.path.join(ROOT, "pipeline", "cache", "census_country_iso.csv"), encoding="utf-8") as f:
            cls.iso = {r["code"]: r["iso3"] or None for r in csv.DictReader(f)}

    def records(self, doc, rep):
        """({(partner, month index): the sum of the rows, in the source's own unit}, thousand tonnes in one unit, {(partner, month index) that converted to
        0 kg}, the periods of a volume group that no factor converts) for the rows that the series of one reporter and flow of a group file are made from."""
        g, first, source = doc["group"], doc["from"], rep["s"]
        out, zero, left = {}, set(), set()

        def add(p, m, q):
            if p is None or len(m) != 7 or B.month_index(m, first) < 0:
                return
            i = B.month_index(m, first)
            if q > 0:
                out[(p, i)] = out.get((p, i), 0) + q
            else:
                zero.add((p, i))

        if source == "eurostat-comext":
            for code in MC.codes_for("eurostat", g):
                for m, r, p, _, hkg in self.eurostat.rows.get(code, []):
                    pa = MC.partner_iso3(p, self.a2)
                    if MC.reporter_atlas(r) == rep["r"] and pa not in MC.EU27:
                        add(pa, m, int(round(hkg * 100)))
            return out, Decimal(str(MC.KT_PER_UNIT)) / 100, zero, left
        if source == "census-trade-monthly":
            if g in MC.VOLUME_GROUPS and rep["f"] == "X":
                rows, gone, _ = B.volume_rows(self.census, g, MC.eia_barrels_per_tonne(), MC.lpg_density())
                left = set(gone)
            else:
                rows = [(m, cty, kg) for (m, grp, cty), kg in self.census.rows_of(rep["f"]).items() if grp == g]
            for m, cty, kg in rows:
                add(self.iso.get(cty), m, kg)
            return out, Decimal(1) / 1000000, zero, left
        for (m, grp, p), kg in self.comtrade.rows.items():
            if grp == g:
                add(p, m, kg)
        return out, Decimal(1) / 1000000, zero, left

    def test_a_month_with_no_record_is_null_and_a_zero_has_rows_that_sum_to_under_half_a_tonne(self):
        seen = {s: {"null": 0, "zero": 0, "figure": 0} for s in self.SOURCES}
        for name, doc in self.docs.items():
            by_reporter = {(r["r"], r["f"]): r for r in doc["reporters"]}
            records = {}
            for s in doc["series"]:
                rep = by_reporter[(s["r"], s["f"])]
                if (s["r"], s["f"]) not in records:
                    records[(s["r"], s["f"])] = self.records(doc, rep)
                got, size, zero, left = records[(s["r"], s["f"])]
                self.assertIn(rep["s"], self.SOURCES)
                self.assertEqual(len(s["v"]) - 1 - max(i for i, v in enumerate(s["v"]) if v is not None), 0, f"{name} {s['r']} {s['p']}: a series is cut after its last figure")
                for i, v in enumerate(s["v"]):
                    q = got.get((s["p"], i))
                    month = B.month_name(doc["from"], i)
                    where = f"{name} {s['r']} {s['f']} {s['p']} {month}"
                    if v is None:
                        seen[rep["s"]]["null"] += 1
                        self.assertIsNone(q, f"{where}: the cache holds rows of a month that has no figure")
                        if "conv" in s and any(self.iso.get(cty) == s["p"] and m == month and grp == doc["group"] and n > 0 for (m, grp, _, cty), n in self.census.vol.items()):
                            self.assertTrue(month in left or (s["p"], i) in zero, f"{where}: volume rows and no figure, in a period that has a factor")
                    else:
                        self.assertIsNotNone(q, f"{where}: a month with no record has a figure ({v}), never a zero")
                        self.assertEqual(v, float((q * size).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)), where)
                        seen[rep["s"]]["zero" if v == 0 else "figure"] += 1
        for source in self.SOURCES:
            self.assertGreater(seen[source]["figure"], 0, f"{source}: the committed files hold figures")
            self.assertGreater(seen[source]["null"], 0, f"{source}: the committed files hold a month with no figure, or this test proves nothing")


class TheCodeOfTaiwanIsMappedInOnePlace(unittest.TestCase):
    """CEPII BACI's code for Taiwan and UN Comtrade's partner 490 are read as Taiwan through clean.CODE_FIX: no other source of the pipeline types the
    code of BACI or a mapping of 490 (the sources are read, not the data)."""

    def sources(self):
        for dirpath, dirs, names in os.walk(os.path.join(ROOT, "pipeline")):
            dirs[:] = [d for d in dirs if d not in ("tests", "__pycache__", "cache", "fixtures")]
            for n in names:
                if n.endswith((".py", ".mjs", ".js", ".sh")):
                    yield os.path.join(dirpath, n)

    def test_no_source_types_the_code_of_baci_or_a_mapping_of_490_but_the_one_that_defines_it(self):
        code = next(iter(CODE_FIX))
        typed = re.compile(r"[\"']" + re.escape(code) + r"[\"']|[\"']?\b490\b[\"']?\s*(?::|==|=>|,\s*[\"'](?:TWN|XAS)[\"'])|==\s*[\"']?490\b|[\"']490[\"']")
        seen = 0
        for path in self.sources():
            seen += 1
            if os.path.relpath(path, ROOT) == os.path.join("pipeline", "trade", "clean.py"):
                continue
            hits = [m.group(0) for m in typed.finditer(slurp(path))]
            self.assertEqual(hits, [], f"{os.path.relpath(path, ROOT)} types the code of Taiwan: it is read through clean.CODE_FIX")
        self.assertGreater(seen, 20)

    def test_the_one_place_maps_the_code_to_taiwan_and_the_builder_and_the_reader_use_it(self):
        self.assertEqual(set(CODE_FIX.values()), {"TWN"})
        for rel in ("pipeline/freight/build_lanes_monthly.py", "pipeline/trade/monthly_codes.py"):
            self.assertIn("CODE_FIX", slurp(os.path.join(ROOT, rel)), rel)


class TheComparisonOfPairs(unittest.TestCase):
    def test_a_pair_is_tested_when_the_larger_of_its_two_sides_reaches_the_floor_and_only_the_pairs_of_the_yearly_flow_draw_the_band(self):
        floor = B.PAIR_KT
        side = {"A": floor + 100, "B": floor * 0.6, "C": floor * 0.2}
        declared = {"A": floor + 150, "B": floor * 1.04, "C": floor * 0.8, "D": floor * 1.4, "E": None}
        pairs, exact = B.pair_rows(side, set(declared), lambda p: declared[p])
        self.assertEqual([p["p"] for p in pairs], ["A", "B", "D"], "C is under the floor on both sides, E has no declared sum; the order is the yearly figure, then none")
        a, b, d = pairs
        self.assertNotIn("draws_band", a)
        self.assertIs(b["draws_band"], False)
        self.assertEqual((d["baci_kt"], d["ratio"], d["note"]), (None, None, B.NOT_IN_EXTRACT))
        self.assertEqual(sorted(exact), ["A", "B"], "a pair with nothing on the yearly side has no ratio")
        self.assertAlmostEqual(exact["B"][0], declared["B"] / side["B"])
        self.assertEqual(exact["B"][1], side["B"])
        self.assertEqual(B.x_fields(1.3849, 812.34), {"x": 1.38, "xk": 812.3})
        self.assertIsNone(B.x_fields(0.004, 812.3), "an x that rounds to zero is not written")
        self.assertIsNone(B.x_fields(2.0, 0.04), "an xk that rounds to zero is not written")

    def test_the_floor_itself_is_in_and_a_thousandth_of_a_kt_under_it_is_out_on_either_side(self):
        floor = B.PAIR_KT
        under = floor - 0.001
        side = {"AT": floor, "BT": under, "CT": 1.0, "DT": under, "ET": floor, "FT": 1.0}
        declared = {"AT": 1.0, "BT": 1.0, "CT": floor, "DT": under, "ET": floor, "FT": under, "GT": floor, "HT": under}
        pairs, exact = B.pair_rows(side, set(declared), lambda p: declared[p])
        self.assertEqual(sorted(p["p"] for p in pairs), ["AT", "CT", "ET", "GT"], "a larger side of exactly the floor is tested, one a thousandth under is not")
        by = {p["p"]: p for p in pairs}
        self.assertNotIn("draws_band", by["AT"], "the yearly flow at the floor draws the band")
        self.assertIs(by["CT"]["draws_band"], False, "the declared sum at the floor tests the pair, the yearly flow under it does not draw the band")
        self.assertNotIn("draws_band", by["ET"])
        self.assertEqual(by["GT"]["note"], B.NOT_IN_EXTRACT, "the declared sum alone at the floor lists the pair with nothing on the yearly side")
        self.assertEqual(sorted(exact), ["AT", "CT", "ET"])

    def test_the_limits_do_not_move_with_a_pair_that_the_yearly_flow_does_not_draw_and_the_pair_is_listed_outside(self):
        ratios = [0.5, 0.9, 0.95, 1.0, 1.0, 1.02, 1.05, 1.1, 1.3, 2.0, 2.5, 3.0]

        def rec(extra):
            pairs = [{"p": f"P{i}", "declared_kt": 1.0, "baci_kt": 600.0, "ratio": x} for i, x in enumerate(ratios)]
            return {"group": "a", "r": "EU27", "f": "M", "base": 2000, "declared_kt": 1.0, "baci_kt": 1.0, "ratio": 1.0, "pairs": pairs + extra}

        plain = B.band_of([rec([])])
        more = B.band_of([rec([{"p": "Z", "declared_kt": 900.0, "baci_kt": 20.0, "ratio": 45.0, "draws_band": False}])])
        self.assertEqual((plain["lo"], plain["hi"], plain["quantiles"], plain["pairs"]), (more["lo"], more["hi"], more["quantiles"], more["pairs"]))
        self.assertEqual((plain["tested"], more["tested"]), (12, 13))
        self.assertIn("Z", [d["p"] for d in more["pairs_outside"]])

    def test_the_code_of_taiwan_in_the_extract_is_read_through_the_one_mapping(self):
        code = next(iter(CODE_FIX))
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "extract.csv.gz")
            with gzip.open(path, "wt", newline="") as f:
                f.write("year,group,o,d,t,usd\n" + f"2024,corn,USA,{code},700.0,5\n2024,corn,{code},DEU,300.0,5\n2024,corn,USA,JPN,100.0,5\n")
            got = B.baci_sums(path, {"corn"}, {"corn": 2024})
        self.assertEqual(got, {("corn", "USA", CODE_FIX[code]): 700.0, ("corn", CODE_FIX[code], "DEU"): 300.0, ("corn", "USA", "JPN"): 100.0})


class TheComparisonWithTheYearlyFlows(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.checks = load(CHECKS)
        cls.baci = {}
        with gzip.open(os.path.join(ROOT, "pipeline", "cache", "baci_flows.csv.gz"), "rt", newline="") as f:
            for rec in csv.DictReader(f):
                if rec["group"] in GROUPS and rec["t"]:
                    key = (rec["group"], int(rec["year"]), CODE_FIX.get(rec["o"], rec["o"]), CODE_FIX.get(rec["d"], rec["d"]))
                    cls.baci[key] = cls.baci.get(key, 0.0) + float(rec["t"])
        cls.a2 = MC.atlas_a2()
        cls.rows = {}   # (reporter, month) -> [(code, atlas partner, units of 100 kg)]
        with gzip.open(F.CACHE_CSV, "rt", newline="") as f:
            for rec in csv.DictReader(f):
                iso = MC.partner_iso3(rec["p"], cls.a2)
                if iso and iso not in MC.EU27:
                    cls.rows.setdefault((rec["r"], rec["m"]), []).append((rec["code"], iso, float(rec["hkg"])))

    def declared(self, g, base, reporter, partner_iso=None):
        """The base-year sum in kt, or None unless each of the twelve months has a figure: from the cache's text."""
        codes = MC.CODES["eurostat"][g]["codes"]
        rep = "EU27_2020" if reporter == "EU27" else MC.COMEXT_REPORTER[reporter]
        total = 0.0
        for k in range(1, 13):
            got = [h for code, iso, h in self.rows.get((rep, f"{base}-{k:02d}"), []) if code in codes and (partner_iso is None or iso == partner_iso) and h != 0]   # a record with no net mass is no figure
            if not got:
                return None
            total += sum(got) * MC.KT_PER_UNIT
        return total

    def declared_by_partner(self, g, base, reporter):
        """{partner: the base-year sum in kt, or None unless each of the twelve months has a figure} of a reporter, for the partners it has any figure for."""
        codes = MC.CODES["eurostat"][g]["codes"]
        rep = "EU27_2020" if reporter == "EU27" else MC.COMEXT_REPORTER[reporter]
        total, months = {}, {}
        for k in range(1, 13):
            month = {}
            for code, iso, h in self.rows.get((rep, f"{base}-{k:02d}"), []):
                if code in codes and h != 0:
                    month[iso] = month.get(iso, 0.0) + h * MC.KT_PER_UNIT
            for iso, v in month.items():
                total[iso] = total.get(iso, 0.0) + v
                months[iso] = months.get(iso, 0) + 1
        return {iso: (total[iso] if months[iso] == 12 else None) for iso in total}

    def test_the_ratios_of_the_file_are_the_declared_sums_over_the_raw_yearly_sums(self):
        self.assertTrue(self.checks["records"])
        for rec in self.checks["records"]:
            g, base, rep = rec["group"], rec["base"], rec["r"]
            self.assertEqual(base, lanes_of(g)["y"])
            dest = set(MC.EU27) if rep == "EU27" else {rep}
            side = {}
            for (grp, y, o, d), t in self.baci.items():
                if grp == g and y == base and d in dest and o not in MC.EU27:
                    side[o] = side.get(o, 0.0) + t / 1000
            self.assertAlmostEqual(rec["baci_kt"], sum(side.values()), delta=0.06, msg=f"{g} {rep}")
            declared = self.declared(g, base, rep)
            if declared is None:
                self.assertIsNone(rec["declared_kt"])
                self.assertIsNone(rec["ratio"])
            else:
                self.assertAlmostEqual(rec["declared_kt"], declared, delta=0.06)
                if sum(side.values()):
                    self.assertAlmostEqual(rec["ratio"], declared / sum(side.values()), delta=0.0011, msg=f"{g} {rep}")
                else:
                    self.assertIsNone(rec["ratio"], "no yearly figure of the side: no ratio")
            decl = self.declared_by_partner(g, base, rep)
            tested = {p for p in set(side) | set(decl) if max(side.get(p, 0.0), decl.get(p) or 0.0) >= B.PAIR_KT}
            self.assertEqual(sorted(p["p"] for p in rec["pairs"]), sorted(tested), "a pair is tested when the larger of its two sides is at least the floor")
            for pair in rec["pairs"]:
                d = decl.get(pair["p"])
                if side.get(pair["p"]):
                    self.assertAlmostEqual(pair["baci_kt"], side[pair["p"]], delta=0.06)
                    self.assertEqual(pair.get("draws_band", True), side[pair["p"]] >= B.PAIR_KT)
                    self.assertNotIn("note", pair)
                    if d is None:
                        self.assertIsNone(pair["ratio"])
                    else:
                        self.assertAlmostEqual(pair["ratio"], d / side[pair["p"]], delta=0.0011)
                else:
                    self.assertEqual((pair["baci_kt"], pair["ratio"], pair["note"]), (None, None, B.NOT_IN_EXTRACT), "nothing in the extract: no ratio, and it says so")
                    self.assertNotIn("draws_band", pair)
                if d is None:
                    self.assertIsNone(pair["declared_kt"])
                else:
                    self.assertAlmostEqual(pair["declared_kt"], d, delta=0.06)

    def test_every_reporter_asked_for_has_a_record_even_when_it_gave_no_figure(self):
        meta = load(F.CACHE_META)
        for g in json.loads(slurp(os.path.join(OUT, "index.json")))["groups"]:
            if g not in MC.CODES["eurostat"]:
                continue   # a group that only the United States speaks for
            asked = {MC.reporter_atlas(r) for c in MC.CODES["eurostat"][g]["codes"] for r in meta["reporters"][c]}
            self.assertEqual([r["r"] for r in self.checks["records"] if r["group"] == g], sorted(asked, key=lambda x: (x != "EU27", x)))
            written = {r["r"] for r in load(os.path.join(OUT, f"{g}.json"))["reporters"] if r["r"] not in ("USA", "IND")}
            self.assertLessEqual(written, asked)

    def test_a_ratio_is_a_number_or_null_never_missing(self):
        for rec in self.checks["records"]:
            self.assertIn("ratio", rec)
            self.assertTrue(rec["ratio"] is None or rec["ratio"] > 0)


def rule_groups():
    """The scope rule, recomputed here from the lane files: at least five main lanes into a member state from outside the EU, and codes that can
    be written down (a prefix cannot)."""
    out, directory = {}, os.path.join(ROOT, "data", "freight", "lanes")
    for name in sorted(os.listdir(directory)):
        doc = load(os.path.join(directory, name))
        n = sum(1 for l in doc["lanes"] if l["set"] == "main" and l["d"] in MC.EU27 and l["o"] not in MC.EU27)
        out[doc["group"]] = n
    return {g for g, n in out.items() if n >= 5 and g in HS and not any(c.endswith("*") for c in HS[g])}, set(out)


CHECKS_DOC = load(CHECKS)


def checks_records():
    return CHECKS_DOC["records"]


class TheScope(unittest.TestCase):
    def test_the_groups_read_are_the_output_of_the_rule_not_a_list(self):
        rule, every = rule_groups()
        self.assertEqual(tuple(sorted(rule)), MC.GROUPS["eurostat"])
        self.assertEqual(MC.MIN_LANES, 5)
        self.assertIn("steel", every)
        self.assertNotIn("steel", rule, "a prefix of more than a hundred codes is left out")
        self.assertEqual(set(MC.scope()["in"]) | set(MC.scope()["out"]), every, "every group with a lane file is in the scope or out of it, with a reason")
        self.assertTrue(all(MC.scope()["out"].values()))

    def test_the_groups_built_are_the_groups_the_rule_gives_minus_the_ones_dropped_with_a_reason(self):
        rule, every = rule_groups()
        built, dropped = set(CHECKS_DOC["scope"]["built"]), {d["group"]: d["reason"] for d in CHECKS_DOC["scope"]["dropped"]}
        self.assertEqual(CHECKS_DOC["scope"]["min_lanes"], MC.MIN_LANES)
        self.assertEqual(built, rule - set(dropped))
        self.assertFalse(built & set(dropped))
        self.assertEqual(built | set(dropped), every, "every group with a lane file is built or dropped, once")
        self.assertTrue(all(isinstance(r, str) and r for r in dropped.values()))
        self.assertIn("steel", dropped)
        index = load(os.path.join(OUT, "index.json"))
        # a group that only the United States speaks for is in the folder too (the Census part is read in test_census_first_load.py)
        census = set(CHECKS_DOC["census"]["scope"]["built"]) if "census" in MC.PUBLISHED_REPORTERS else set()
        census |= set(CHECKS_DOC["census_imports"]["scope"]["built"]) if "census" in MC.PUBLISHED_REPORTERS else set()
        self.assertEqual(sorted(index["groups"]), sorted(built | census))
        self.assertEqual(sorted(f[:-5] for f in os.listdir(OUT) if f != "index.json"), sorted(built | census), "index.json equals the folder")
        self.assertEqual(CHECKS_DOC["scope"]["built"], sorted(built))

    def test_a_group_whose_code_is_not_in_the_cache_or_has_no_value_in_the_base_year_is_dropped_with_that_reason(self):
        cache = F.read_cache()
        base = lanes_of("coal")["y"]
        self.assertIsNone(B.not_ready(cache, "coal", base))
        self.assertIn("no value in the base year", B.not_ready(cache, "coal", base - 5))
        gone = copy.deepcopy(cache)
        gone.meta["to"].pop("270111")
        self.assertIn("270111 is not in the cache", B.not_ready(gone, "coal", base))

    def test_the_scope_is_read_from_the_lane_files_of_the_tree_it_is_given(self):
        with tempfile.TemporaryDirectory() as tmp:
            lanes = os.path.join(tmp, "data", "freight", "lanes")
            os.makedirs(lanes)
            few = {"group": "wheat", "lanes": [{"o": "USA", "d": "NLD", "set": "main"}] * 4 + [{"o": "USA", "d": "NLD", "set": "history"}, {"o": "FRA", "d": "NLD", "set": "main"}]}
            enough = {"group": "corn", "lanes": [{"o": "USA", "d": "NLD", "set": "main"}] * 5}
            for g, d in (("wheat", few), ("corn", enough)):
                with open(os.path.join(lanes, f"{g}.json"), "w") as f:
                    json.dump(d, f)
            scope = MC.scope(tmp)
            self.assertEqual(list(scope["in"]), ["corn"], "five main lanes from outside the EU are the rule: history lanes and intra-EU lanes do not count")
            self.assertIn("wheat", scope["out"])


class TheCrosswalkOfEveryGroup(unittest.TestCase):
    def test_no_code_of_one_group_is_the_prefix_of_a_code_of_another(self):
        codes = [(c, g) for g, e in MC.CODES["eurostat"].items() for c in e["codes"]]
        for a, ga in codes:
            for b, gb in codes:
                if ga != gb:
                    self.assertFalse(a.startswith(b) or b.startswith(a), f"{a} ({ga}) and {b} ({gb}): a heading would count the code of the other group")

    def test_a_heading_is_asked_only_where_it_holds_no_code_outside_the_group(self):
        headings = {}
        with open(MC.HEADINGS_FILE, encoding="utf-8", newline="") as f:
            for rec in csv.DictReader(f):
                headings.setdefault(rec["hs4"], set()).add(rec["hs6"])
        used = 0
        for g, e in MC.CODES["eurostat"].items():
            for c in e["codes"]:
                if len(c) == 4:
                    used += 1
                    self.assertTrue(headings[c] <= set(HS[g]), f"{g}: the heading {c} holds {sorted(headings[c] - set(HS[g]))}, which the group does not")
                    self.assertTrue(MC.OVERRIDES["eurostat"][g]["reason"])
        self.assertGreater(used, 4, "the four splits and the codes that answered with no value are asked as their heading")

    def test_the_headings_of_the_two_groups_of_the_brief_hold_a_code_outside_the_group_and_are_not_used(self):
        coal, iron = set(HS["coal"]), set(HS["iron-ore"])
        self.assertTrue(set(MC.hs92_codes("2701")) - coal, "the heading 2701 holds coal briquettes, which the group coal does not")
        self.assertTrue(set(MC.hs92_codes("2601")) - iron, "the heading 2601 holds roasted pyrites, which the group iron-ore does not")
        self.assertFalse(MC.heading_holds_only_the_group("coal", "2701"))
        self.assertFalse(MC.heading_holds_only_the_group("iron-ore", "2601"))
        self.assertIsNone(MC.heading_retry("coal", "270111"))
        self.assertIsNone(MC.heading_retry("iron-ore", "260111"))
        self.assertNotIn("2701", MC.CODES["eurostat"]["coal"]["codes"])
        self.assertNotIn("2601", MC.CODES["eurostat"]["iron-ore"]["codes"])
        self.assertIsNone(MC.heading_retry("barley", "1003"), "a heading is not asked as its own heading")

    def test_the_four_splits_of_1992_are_asked_directly_as_the_heading_they_became(self):
        for g, heading in (("soybeans", "1201"), ("wheat", "1001"), ("rapeseed", "1205"), ("refined-products", "2710")):
            self.assertEqual(MC.CODES["eurostat"][g]["codes"], [heading])
            self.assertTrue(MC.heading_holds_only_the_group(g, heading))
            self.assertIn("became", MC.OVERRIDES["eurostat"][g]["reason"])

    def test_every_code_of_every_built_group_is_in_the_cache_with_a_value_in_the_base_year(self):
        meta, years = load(F.CACHE_META), {}
        with gzip.open(F.CACHE_CSV, "rt", newline="") as f:
            for rec in csv.DictReader(f):
                years.setdefault(rec["code"], set()).add(rec["m"][:4])
        for g in CHECKS_DOC["scope"]["built"]:
            base = str(lanes_of(g)["y"])
            for c in MC.CODES["eurostat"][g]["codes"]:
                self.assertIn(c, meta["to"], f"{g}: {c} is not in the cache")
                self.assertIn(base, meta["years"][c], f"{g}: {c} has no value in {base}")
                self.assertLessEqual(years.get(c, set()), set(meta["years"][c]))

    def test_the_cache_holds_the_codes_the_groups_ask_for_and_no_other(self):
        meta = load(F.CACHE_META)
        wanted = {c for g in MC.GROUPS["eurostat"] for c in MC.CODES["eurostat"][g]["codes"]}
        self.assertEqual(set(meta["to"]), wanted)
        self.assertEqual(set(F.read_cache().rows) - wanted, set())
        for key in ("updated", "read", "to", "years", "reporters", "dropped", "unnamed"):
            self.assertEqual(set(meta[key]), wanted, key)

    def test_a_request_plan_with_every_code_and_every_retry_stays_within_the_requests_the_first_reading_may_make(self):
        plan = F.plan(MC.GROUPS["eurostat"], F.load_lane_files(MC.GROUPS["eurostat"]))
        self.assertEqual(len(plan), sum(len(MC.CODES["eurostat"][g]["codes"]) for g in MC.GROUPS["eurostat"]))
        self.assertLessEqual(len(plan) + MC.MAX_RETRIES, 75)
        held = F.plan(MC.GROUPS["eurostat"], F.load_lane_files(MC.GROUPS["eurostat"]), held=set(load(F.CACHE_META)["to"]))
        self.assertEqual(held, [], "with every code in the cache, nothing is asked for by --only-missing")

    def test_every_origin_of_a_main_or_history_lane_of_a_built_group_is_named_in_the_partner_dimension(self):
        partners = first_load()["partners"]
        names = {}
        for p in partners:
            iso = MC.partner_iso3(p)
            if iso:
                names.setdefault(iso, set()).add(p)
        for g in CHECKS_DOC["scope"]["built"]:
            for lane in lanes_of(g)["lanes"]:
                if lane["set"] in ("main", "history") and lane["d"] in MC.EU27 and lane["o"] not in MC.EU27:
                    self.assertIn(lane["o"], names, f"{lane['id']}: no partner code of Comext is named {lane['o']}")

    def test_no_partner_of_the_first_reading_is_unnamed_and_what_is_dropped_is_not_a_lane_origin(self):
        meta = load(F.CACHE_META)
        origins = set()
        for g in CHECKS_DOC["scope"]["built"]:
            origins |= {l["o"] for l in lanes_of(g)["lanes"] if l["set"] in ("main", "history") and l["d"] in MC.EU27}
        for code, dropped in meta["dropped"].items():
            for p in dropped:
                self.assertIn(MC.classify_partner(p)[0], ("dropped",), f"{code}: {p}")
                self.assertTrue(MC.partner_iso3(p) is None and p not in origins)
            self.assertEqual(meta["unnamed"][code], {}, f"{code}: a partner that nothing names")


class TheRetryAsAHeading(unittest.TestCase):
    def setUp(self):
        self.retried = retried_answers()

    def test_the_first_reading_retried_codes_that_answered_with_no_value_in_the_base_year(self):
        self.assertTrue(self.retried)
        self.assertLessEqual(len(self.retried), MC.MAX_RETRIES)
        for code, (g, answer) in self.retried.items():
            base = lanes_of(g)["y"]
            out = F.take(code, g, answer, F.Cache(), "2026-12-02", base)
            self.assertEqual((out["status"], out["check"]), ("refused", "base year"), code)
            heading = MC.heading_retry(g, code)
            self.assertIsNotNone(heading, f"{g}: {code} has a heading that holds only the group")
            self.assertIn(heading, MC.CODES["eurostat"][g]["codes"], "the heading the reading asked is what the group is asked for now")
            self.assertEqual(MC.CODES["eurostat"][g]["codes"], [heading])
            heading_answer = fixture(g)["answers"][heading]
            self.assertEqual(F.take(heading, g, heading_answer, F.Cache(), "2026-12-02", base)["status"], "read")

    def test_the_answer_with_no_value_is_refused_by_the_check_of_the_base_year_only_when_the_year_is_missing(self):
        code, answer = next(iter(fixture("iron-ore")["answers"].items()))
        years = F.parse(answer).years
        base = lanes_of("iron-ore")["y"]
        self.assertIn(str(base), years)
        self.assertEqual(F.base_year_valued(years, base), (True, ""))
        self.assertEqual(F.base_year_valued(years, None), (True, ""))
        self.assertFalse(F.base_year_valued(years, base - 3)[0])
        self.assertFalse(F.base_year_valued(set(), base)[0])
        out = F.take(code, "iron-ore", answer, F.Cache(), "2026-12-02", base - 3)
        self.assertEqual((out["status"], out["check"]), ("refused", "base year"))
        self.assertEqual(F.take(code, "iron-ore", answer, F.Cache(), "2026-12-02", base)["status"], "read")

    def reading(self, group, code, answers, errors=()):
        lane_files = F.load_lane_files([group])
        reporters = [MC.BLOC_REPORTER] + F.destinations(lane_files[group])
        req = {"code": code, "group": group, "reporters": reporters, "url": F.request_url(code, reporters)}
        rec = Recorder(answers=answers)
        cache = F.Cache()
        out = F.run_live([req], cache, get_text=rec.get_text, get_json=rec.get_json, bases={group: lane_files[group]["y"]})
        return out, rec, cache

    def test_a_code_with_no_value_in_the_base_year_is_asked_for_once_more_as_its_heading(self):
        code, (g, answer) = next((c, v) for c, v in self.retried.items() if v[0] == "barley")
        heading = MC.heading_retry(g, code)
        out, rec, cache = self.reading(g, code, {code: answer, heading: fixture(g)["answers"][heading]})
        self.assertEqual([(o["code"], o["status"], o.get("retry_of")) for o in out], [(code, "refused", None), (heading, "read", code)])
        self.assertEqual([c[0] for c in rec.calls], ["text", "json", "json"], "the robots file, the code, its heading: nothing more")
        self.assertIn(f"product={heading}&", rec.calls[2][1])
        self.assertEqual(list(cache.rows), [heading], "the rows of the code that had no value are not kept")

    def test_a_code_the_dataset_does_not_know_is_asked_for_as_its_heading_too(self):
        code, (g, answer) = next((c, v) for c, v in self.retried.items() if v[0] == "barley")
        heading = MC.heading_retry(g, code)
        lane_files = F.load_lane_files([g])
        reporters = [MC.BLOC_REPORTER] + F.destinations(lane_files[g])
        req = {"code": code, "group": g, "reporters": reporters, "url": F.request_url(code, reporters)}
        calls = []

        def get_json(url, **kw):
            calls.append(url)
            if f"product={code}&" in url:
                raise fetch.FetchError("HTTP 404 for ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/DS-045409")
            return fixture(g)["answers"][heading]

        out = F.run_live([req], F.Cache(), get_text=Recorder().get_text, get_json=get_json, bases={g: lane_files[g]["y"]})
        self.assertEqual([(o["status"], o["code"]) for o in out], [("failed", code), ("read", heading)])
        self.assertEqual(len(calls), 2)
        calls.clear()
        out = F.run_live([req], F.Cache(), get_text=Recorder().get_text,
                         get_json=lambda url, **kw: (_ for _ in ()).throw(fetch.FetchError("HTTP 500 after 2 attempts (ec.europa.eu)")), bases={g: lane_files[g]["y"]})
        self.assertEqual([o["status"] for o in out], ["failed"], "a server error is not a code that the dataset does not know: no retry")

    def test_a_heading_that_holds_a_code_outside_the_group_is_not_asked(self):
        lane_files = F.load_lane_files(["coal"])
        reporters = [MC.BLOC_REPORTER] + F.destinations(lane_files["coal"])
        req = {"code": "270111", "group": "coal", "reporters": reporters, "url": F.request_url("270111", reporters)}
        empty = make_answer("270111", {}, months=("2025-01",))
        rec = Recorder(answers={"270111": empty})
        out = F.run_live([req], F.Cache(), get_text=rec.get_text, get_json=rec.get_json, bases={"coal": lane_files["coal"]["y"]})
        self.assertEqual([(o["code"], o["status"], o["check"]) for o in out], [("270111", "refused", "base year")])
        self.assertEqual(len(rec.calls), 2, "the robots file and the code: the heading 2701 is not asked")

    def test_a_heading_that_replaces_several_codes_is_asked_once(self):
        g = "pig-iron"
        lane_files = F.load_lane_files([g])
        reporters = [MC.BLOC_REPORTER] + F.destinations(lane_files[g])
        reqs = [{"code": c, "group": g, "reporters": reporters, "url": F.request_url(c, reporters)} for c in ("720130", "720140")]
        answers = {c: self.retried[c][1] for c in ("720130", "720140")}
        answers["7201"] = fixture(g)["answers"]["7201"]
        rec = Recorder(answers=answers)
        out = F.run_live(reqs, F.Cache(), get_text=rec.get_text, get_json=rec.get_json, bases={g: lane_files[g]["y"]})
        asked = [re.search(r"product=(\d+)", c[1]).group(1) for c in rec.calls if c[0] == "json"]
        self.assertEqual(asked, ["720130", "7201", "720140"], "the heading 7201 is not asked a second time")
        self.assertEqual([o["status"] for o in out], ["refused", "read", "refused", "read"])
        self.assertEqual([o.get("retry_of") for o in out], [None, "720130", None, "720140"])

    def test_no_more_than_the_limit_of_retries_are_made(self):
        lane_files = F.load_lane_files(["barley"])
        reporters = [MC.BLOC_REPORTER] + F.destinations(lane_files["barley"])
        reqs = [{"code": "100300", "group": "barley", "reporters": reporters, "url": F.request_url("100300", reporters)}] * 3
        out = F.retry_request(reqs[0], {"check": "base year", "why": ""}, MC.MAX_RETRIES)
        self.assertIsNone(out, "the limit of retries is reached")
        self.assertIsNotNone(F.retry_request(reqs[0], {"check": "base year", "why": ""}, MC.MAX_RETRIES - 1))
        self.assertIsNone(F.retry_request(reqs[0], {"check": "unit trap", "why": ""}, 0), "only a code with no value in the base year, or unknown, is retried")

    def test_an_answer_with_values_but_none_of_a_partner_that_is_kept_is_a_code_that_was_read(self):
        cache = F.Cache()
        small = make_answer("740312", {("DE", "WORLD", "2024-12"): 10.0, ("DE", "ZZ", "2025-01"): 10.0}, months=("2024-12", "2025-01"))
        out = F.take("740312", "copper-refined", small, cache, "2026-12-02", 2024)
        self.assertEqual(out["status"], "empty")
        self.assertEqual(cache.rows["740312"], [])
        self.assertEqual(cache.meta["years"]["740312"], ["2024", "2025"])
        self.assertEqual(cache.meta["to"]["740312"], "2025-01")
        self.assertEqual(cache.years_of("740312"), {"2024", "2025"}, "the code was read and has a value in the base year, though no row is kept")
        self.assertEqual(F.take("740312", "copper-refined", make_answer("740312", {("DE", "US", "2024-12"): 10.0}, months=("2024-12",)), F.Cache(), "2026-12-02", 2024)["status"], "read",
                         "a partner of ten units (a kilogram) is a row")
        none = make_answer("740312", {}, months=("2024-12",))
        again = F.Cache()
        self.assertEqual(F.take("740312", "copper-refined", none, again, "2026-12-02", 2024)["check"], "base year")
        self.assertNotIn("740312", again.rows)


class ThePruneAndOnlyMissing(unittest.TestCase):
    def test_prune_drops_the_codes_no_group_asks_for_and_no_other(self):
        cache = F.read_cache()
        extra = copy.deepcopy(cache)
        extra.rows["720110"] = [("2024-01", "DE", "CN", "720110", 1.0)]
        for k in ("updated", "read", "to"):
            extra.meta[k]["720110"] = "x"
        wanted = {c for g in MC.GROUPS["eurostat"] for c in MC.CODES["eurostat"][g]["codes"]}
        self.assertEqual(extra.prune(wanted), ["720110"])
        self.assertNotIn("720110", extra.rows)
        self.assertEqual(json.dumps(extra.meta, sort_keys=True), json.dumps(cache.meta, sort_keys=True))
        self.assertEqual(extra.rows, cache.rows)
        self.assertEqual(cache.prune(wanted), [])

    def test_the_prune_option_writes_the_cache_and_asks_for_nothing(self):
        cache = F.read_cache()
        with tempfile.TemporaryDirectory() as tmp:
            c, m = os.path.join(tmp, "c.csv.gz"), os.path.join(tmp, "m.json")
            cache.rows["720110"] = [("2024-01", "DE", "CN", "720110", 1.0)]
            for k in ("updated", "read", "to"):
                cache.meta[k]["720110"] = "x"
            F.write_cache(cache, c, m)
            with contextlib_redirect():
                self.assertEqual(F.main(["--prune", "--cache", c, "--meta", m]), 0)
            self.assertEqual(open(c, "rb").read(), open(F.CACHE_CSV, "rb").read(), "the pruned cache is the tracked one, byte for byte")
            self.assertEqual(open(m, "rb").read(), open(F.CACHE_META, "rb").read())


def derived_band(ratios):
    """The 10th and the 90th percentile and the others, by linear interpolation: an independent reading of the quantiles (statistics, not the builder)."""
    import statistics
    q4 = statistics.quantiles(ratios, n=4, method="inclusive")
    q10 = statistics.quantiles(ratios, n=10, method="inclusive")
    return {"p10": q10[0], "p25": q4[0], "p50": q4[1], "p75": q4[2], "p90": q10[8]}


class TheBand(unittest.TestCase):
    """The band is a regression detector, not a test against CEPII BACI: it is derived by the builder from the pairs it is then used on, so it can
    only flag a change of the data. These tests read it from the file and recompute it; none types it."""

    @classmethod
    def setUpClass(cls):
        cls.band = CHECKS_DOC["band"]
        cls.pairs = [(rec["group"], rec["r"], p) for rec in checks_records() for p in rec["pairs"] if p["ratio"] is not None]

    def test_the_quantiles_are_those_of_the_ratios_of_the_pairs_that_draw_the_band(self):
        ratios = [p["ratio"] for _, _, p in self.pairs if p.get("draws_band", True)]
        self.assertEqual(self.band["tested"], len(self.pairs), "the pairs tested are those that have a ratio")
        self.assertEqual(self.band["pairs"], len(ratios))
        self.assertGreaterEqual(len(ratios), B.MIN_PAIRS)
        want = derived_band(ratios)
        for k, v in want.items():
            self.assertAlmostEqual(self.band["quantiles"][k], v, delta=0.0006, msg=k)
        self.assertEqual((self.band["lo"], self.band["hi"]), (self.band["quantiles"]["p10"], self.band["quantiles"]["p90"]))
        self.assertEqual(self.band["pair_kt"], B.PAIR_KT)

    def test_the_pairs_that_draw_the_band_are_those_of_at_least_the_floor_of_the_yearly_flow_and_the_band_is_not_the_groups(self):
        for rec in checks_records():
            for p in rec["pairs"]:
                if p.get("draws_band", True) and p["ratio"] is not None:
                    self.assertGreaterEqual(p["baci_kt"], B.PAIR_KT - 0.06)
                else:
                    self.assertTrue(p["ratio"] is None or p["baci_kt"] < B.PAIR_KT + 0.06, "a pair that does not draw the band has a yearly figure under the floor")
        groups = [rec["ratio"] for rec in checks_records() if rec["r"] == "EU27" and rec["ratio"] is not None]
        self.assertNotEqual({k: round(v, 3) for k, v in derived_band(groups).items()}, self.band["quantiles"], "the band is that of the pairs, not of the groups")

    def test_the_groups_and_the_pairs_outside_the_band_are_listed(self):
        lo, hi = self.band["lo"], self.band["hi"]
        groups = {rec["group"]: rec["ratio"] for rec in checks_records() if rec["r"] == "EU27"}
        outside = {g for g, r in groups.items() if r is not None and not lo <= r <= hi}
        self.assertEqual({d["group"] for d in self.band["groups_outside"]}, outside)
        self.assertEqual({d["group"] for d in self.band["groups_without_ratio"]}, {g for g, r in groups.items() if r is None})
        pairs = {(g, r, p["p"]) for g, r, p in self.pairs if not lo <= p["ratio"] <= hi}   # every pair tested, drawing the band or not
        self.assertEqual({(d["group"], d["r"], d["p"]) for d in self.band["pairs_outside"]}, pairs)
        for d in self.band["groups_outside"] + self.band["pairs_outside"]:
            self.assertEqual(d["side"], "below" if d["ratio"] < lo else "above")

    def test_every_group_outside_the_band_or_without_a_ratio_carries_a_statement_that_claims_no_cause(self):
        """True in every state a reading can leave: the band moves with the data, so a group may be outside it with no row in EXCEPTIONS. Its reason
        is then the general statement (``named`` false); a row of the table wins (``named`` true)."""
        for d in self.band["groups_outside"] + self.band["groups_without_ratio"]:
            row = MC.EXCEPTIONS.get(("eurostat", "group", d["group"]))
            self.assertEqual(d["named"], bool(row), d["group"])
            self.assertEqual(d["reason"], row or MC.general_reason("eurostat", d.get("side")), d["group"])
            self.assertTrue(d["reason"] and not re.search(r"\d", d["reason"]), "a reason types no figure")
            self.assertRegex(d["reason"], r"does not establish why")
            self.assertNotRegex(d["reason"], r"\b(because|due to|caused|owing)\b")

    def test_an_exception_names_a_group_or_a_pair_of_the_file_and_claims_no_cause(self):
        groups = {rec["group"] for rec in checks_records()}
        pairs = {f"{g}:{r}:{p['p']}" for rec in checks_records() for g in (rec["group"],) for r in (rec["r"],) for p in rec["pairs"]}
        for key, reason in MC.EXCEPTIONS.items():
            source, kind, name = key
            self.assertNotRegex(reason, r"\b(because|due to|caused|owing)\b", f"{key}: no cause is claimed")
            self.assertIn(source, ("eurostat", "census", "census-imports", "comtrade"))
            self.assertIn(kind, ("group", "pair"))
            if source in ("census", "census-imports", "comtrade"):
                # no figure of the data is typed in a reason: it would go stale with the next reading or the next base year
                self.assertTrue(reason and re.search(r"does not establish|not established", reason), key)
                self.assertFalse(re.search(r"\d", reason), f"{key}: a reason types no figure")
                part = CHECKS_DOC.get({"census": "census", "census-imports": "census_imports", "comtrade": "comtrade"}[source])
                if part:
                    scope = set(part["scope"]["built"]) | {d["group"] for d in part["scope"]["dropped"]}
                    self.assertIn(name, scope, f"{key}: a row of EXCEPTIONS names a group of the scope of its source")
                continue   # the rows of the Census are read against its own comparison in test_census_first_load.py, those of India in test_comtrade_monthly.py
            self.assertIn(name, groups if kind == "group" else pairs)
            self.assertTrue(reason and not re.search(r"\d", reason), "a reason names a fact that was read, and types no figure")
            self.assertRegex(reason, r"does not establish|not established", "no cause is claimed")

    def test_the_band_follows_the_data_it_is_given(self):
        def rec(g, ratio, pairs):
            return {"group": g, "r": "EU27", "f": "M", "base": 2000, "declared_kt": 1.0, "baci_kt": 1.0, "ratio": ratio,
                    "pairs": [{"p": f"P{i}", "declared_kt": 1.0, "baci_kt": 600.0, "ratio": x} for i, x in enumerate(pairs)]}

        ratios = [0.5, 0.9, 0.95, 1.0, 1.0, 1.02, 1.05, 1.1, 1.3, 2.0, 2.5, 3.0]
        got = B.band_of([rec("a", 1.0, ratios[:6]), rec("b", 0.2, ratios[6:])])
        want = derived_band(ratios)
        for k, v in want.items():
            self.assertAlmostEqual(got["quantiles"][k], round(v, 3), delta=0.0006, msg=k)
        self.assertEqual((got["lo"], got["hi"]), (got["quantiles"]["p10"], got["quantiles"]["p90"]))
        self.assertEqual([d["group"] for d in got["groups_outside"]], ["b"], "a group below the band is listed")
        self.assertEqual(sorted(d["ratio"] for d in got["pairs_outside"] if d["side"] == "below"), [x for x in ratios if x < want["p10"] - 0.0006])
        self.assertEqual(sorted(d["ratio"] for d in got["pairs_outside"] if d["side"] == "above"), [x for x in ratios if x > want["p90"] + 0.0006])
        none = B.band_of([rec("a", 1.0, ratios[:3])])
        self.assertIsNone(none["lo"], "fewer ratios than the minimum give no band")
        self.assertEqual(none["pairs_outside"], [])
        self.assertAlmostEqual(B.quantile([1, 2, 3, 4], 0.5), 2.5)
        self.assertAlmostEqual(B.quantile([1, 2, 3, 4], 0.1), 1.3)

    def test_a_group_that_a_later_reading_puts_outside_the_band_is_listed_with_the_general_statement_and_the_build_goes_on(self):
        """The state a revision of the base year can leave, built here from a few pairs: the same groups, read twice. In the first reading every group
        is inside the band; in the second a group that has no row in EXCEPTIONS has crossed its lower limit, another has crossed its upper limit, a
        third has no ratio, and a fourth, with a row, is outside. None of them stops the build; each carries a statement that claims no cause, the
        row of the table where there is one, and ``named`` says which."""
        def rec(g, ratio, base=1.0):
            return {"group": g, "r": "EU27", "f": "M", "base": 2000, "declared_kt": base, "baci_kt": 1.0, "ratio": ratio,
                    "pairs": [{"p": f"P{i}", "declared_kt": 1.0, "baci_kt": 600.0, "ratio": x} for i, x in enumerate((0.9, 0.95, 1.0, 1.0, 1.02, 1.05, 1.1, 1.0, 0.97, 1.03))]}

        first = [rec("alpha", 1.0), rec("beta", 1.0), rec("gamma", 1.0), rec("lng", 1.0)]
        second = [rec("alpha", 0.2), rec("beta", 5.0), rec("gamma", None), rec("lng", 0.2)]
        self.assertEqual(B.band_of(first)["groups_outside"] + B.band_of(first)["groups_without_ratio"], [])
        got = B.band_of(second)
        by = {d["group"]: d for d in got["groups_outside"] + got["groups_without_ratio"]}
        self.assertEqual(sorted(by), ["alpha", "beta", "gamma", "lng"])
        self.assertEqual((by["alpha"]["side"], by["beta"]["side"]), ("below", "above"))
        self.assertEqual(by["alpha"]["reason"], MC.general_reason("eurostat", "below"))
        self.assertEqual(by["beta"]["reason"], MC.general_reason("eurostat", "above"))
        self.assertEqual(by["gamma"]["reason"], MC.general_reason("eurostat"))
        self.assertEqual(by["lng"]["reason"], MC.EXCEPTIONS[("eurostat", "group", "lng")], "the row of the table wins")
        self.assertEqual({g: d["named"] for g, d in by.items()}, {"alpha": False, "beta": False, "gamma": False, "lng": True})
        for g in ("alpha", "beta", "gamma"):
            r = by[g]["reason"]
            self.assertTrue(r and not re.search(r"\d", r) and "does not establish why" in r, g)
            self.assertNotRegex(r, r"\b(because|due to|caused|owing)\b")
        self.assertNotEqual(by["alpha"]["reason"], by["beta"]["reason"], "the side is said")
        self.assertEqual(MC.unnamed_groups({"band": got}), [("eurostat", "alpha", "below"), ("eurostat", "beta", "above"), ("eurostat", "gamma", None)])
        self.assertEqual(MC.unnamed_text(MC.unnamed_groups({"band": got})), "alpha (eurostat, below), beta (eurostat, above), gamma (eurostat, no ratio)")

    def test_the_general_statement_has_a_side_for_each_source_and_matches_the_rows_of_the_table(self):
        for source in ("eurostat", "census", "census-imports", "comtrade"):
            below, above, none = (MC.general_reason(source, "below"), MC.general_reason(source, "above"), MC.general_reason(source))
            self.assertEqual(len({below, above, none}), 3, source)
            for text in (below, above, none):
                self.assertIn("yearly CEPII BACI figure", text)
                self.assertIn("the atlas does not establish why", text)
                self.assertIsNone(re.search(r"\d", text), source)
        # the rows of the table that say nothing more than the general statement are the general statement itself
        for (source, kind, key), reason in MC.EXCEPTIONS.items():
            if reason in {MC.general_reason(source, "below"), MC.general_reason(source, "above")}:
                continue
            self.assertTrue(reason.startswith(MC.general_reason(source, "below")[:40]), key)

    def test_the_build_names_in_the_tracked_file_only_what_is_true_whatever_the_state(self):
        for part, source in ((CHECKS_DOC, "eurostat"), (CHECKS_DOC.get("census"), "census"), (CHECKS_DOC.get("census_imports"), "census-imports"),
                             (CHECKS_DOC.get("comtrade"), "comtrade")):
            if not part:
                continue
            for d in part["band"]["groups_outside"] + part["band"]["groups_without_ratio"]:
                row = MC.EXCEPTIONS.get((source, "group", d["group"]))
                self.assertEqual((d["named"], d["reason"]), (bool(row), row or MC.general_reason(source, d.get("side"))), (source, d["group"]))

    def test_the_x_of_a_series_is_the_declared_base_year_sum_over_the_raw_yearly_sum_of_its_pair(self):
        comparison = TheComparisonWithTheYearlyFlows
        comparison.setUpClass()
        outside = {(d["group"], d["r"], d["p"]) for d in self.band["pairs_outside"]}
        listed, seen = 0, 0
        for g in CHECKS_DOC["scope"]["built"]:
            doc = load(os.path.join(OUT, f"{g}.json"))
            base = doc["base"]
            for s in doc["series"]:
                key = (g, s["r"], s["p"])
                if "x" not in s or s["r"] in ("USA", "IND"):   # the United States and India have their own bands (test_census_first_load.py, test_comtrade_monthly.py)
                    continue
                seen += 1
                self.assertIn(key, outside, f"{key}: x on a series whose pair is inside the band")
                dest = set(MC.EU27) if s["r"] == "EU27" else {s["r"]}
                yearly = sum(t / 1000 for (grp, y, o, d), t in comparison.baci.items() if grp == g and y == base and d in dest and o == s["p"])
                declared = comparison.declared(comparison, g, base, s["r"], s["p"])
                self.assertIsNotNone(declared, f"{key}: x on a series with no full base year")
                self.assertGreaterEqual(max(yearly, declared), B.PAIR_KT, f"{key}: a pair is tested when the larger of its two sides reaches the floor")
                self.assertAlmostEqual(s["x"], declared / yearly, delta=0.0051, msg=str(key))
                self.assertEqual(s["x"], round(s["x"], 2))
                self.assertEqual(s["xk"], round(yearly, 1), f"{key}: xk is the CEPII BACI figure of the pair")
        for key in outside:
            g, r, p = key
            doc = load(os.path.join(OUT, f"{g}.json"))
            found = [s for s in doc["series"] if (s["r"], s["p"]) == (r, p)]
            if found:
                listed += 1
                self.assertIn("x", found[0], f"{key}: a series outside the band carries its ratio")
        self.assertGreater(seen, 0)
        self.assertGreater(listed, 0)

    def test_a_series_inside_the_band_or_below_the_floor_has_no_x(self):
        lo, hi = self.band["lo"], self.band["hi"]
        for g in CHECKS_DOC["scope"]["built"]:
            doc = load(os.path.join(OUT, f"{g}.json"))
            rec = {r["r"]: r for r in checks_records() if r["group"] == g}
            for s in doc["series"]:
                if s["r"] in ("USA", "IND"):
                    continue
                pair = next((p for p in rec[s["r"]]["pairs"] if p["p"] == s["p"]), None)
                if pair is None or pair["ratio"] is None or lo <= pair["ratio"] <= hi:
                    self.assertNotIn("x", s, f"{g} {s['r']} {s['p']}")


class TheCutOffOfTheExtractInTheDocuments(unittest.TestCase):
    """The figure under which the atlas's extract of CEPII BACI leaves a pair out is the one of pipeline/trade/extract_baci.py: the documents quote it, and a
    test brings it from the script."""

    def cut_off(self):
        m = re.search(r'kept = \(g\["t"\] >= (\d+)\) \| \(g\["usd"\] >= (\d+)\)', slurp(os.path.join(ROOT, "pipeline", "trade", "extract_baci.py")))
        self.assertIsNotNone(m, "the line of the script that keeps a pair")
        tonnes, thousands = int(m.group(1)), int(m.group(2))   # the value of CEPII BACI is in thousands of US dollars
        return f"{tonnes:,} tonnes", f"USD {thousands // 1000:,} million"

    def test_methodology_and_the_updating_guide_quote_the_cut_off_of_the_script(self):
        tonnes, usd = self.cut_off()
        meth = flat(slurp(os.path.join(ROOT, "METHODOLOGY.md")))
        at = meth.index("The extract keeps a pair of a group and a year when it holds at least")
        self.assertIn(f"at least {tonnes} or {usd}", meth[at:at + 200])
        upd = flat(slurp(os.path.join(ROOT, "docs", "UPDATING.md")))
        at = upd.index('a pair that "is not in the atlas\'s extract"')
        paragraph = upd[at:upd.index("(METHODOLOGY,", at)]
        self.assertIn(f"under {tonnes} and under {usd}", paragraph)


class TheBaseYearMovesAlone(unittest.TestCase):
    def test_with_another_year_in_the_lane_files_the_base_changes_and_no_output_keeps_the_old_year_but_as_a_base_or_in_a_month(self):
        """A value of the data that equals the old year by chance is not a trace of it: v, b, tot, xk and the sums in kt are left out of the search. x and xk
        move with the shared band and are pinned elsewhere (TheBand, test_census_first_load.py, test_census_imports.py, test_comtrade_builder.py)."""
        base = lanes_of("crude-oil")["y"]
        old = str(base)
        with tempfile.TemporaryDirectory() as tmp:
            build_tree(tmp, lane_year=base + 1)
            built = B.build(tmp)
        index = json.loads(built["files"]["index.json"])
        self.assertEqual(sorted(index["groups"]), sorted(CHECKS_DOC["scope"]["built"]), "the groups still have a value in the new base year")
        month = re.compile(rf"^{old}-(0[1-9]|1[0-2])$")

        def walk(node, where, found):
            if isinstance(node, dict):
                for k, v in node.items():
                    walk(v, k, found)
            elif isinstance(node, list):
                for v in node:
                    walk(v, where, found)
            elif isinstance(node, str):
                if old in node and not month.match(node):
                    found.append((where, node))
            elif isinstance(node, (int, float)) and not isinstance(node, bool):
                if node == base and where not in ("base", "y", "v", "b", "tot", "xk") and not where.endswith("_kt"):
                    found.append((where, node))

        found = []
        for name, text in built["files"].items():
            doc = json.loads(text)
            if name != "index.json":
                self.assertEqual(doc["base"], base + 1, name)
                self.assertEqual(doc["reporters"][0]["cover"]["y"], base + 1, name)
            walk(doc, name, found)
        checks = json.loads(built["checks"])
        self.assertEqual({r["base"] for r in checks["records"]}, {base + 1})
        walk(checks, "checks", found)
        self.assertEqual(found, [], "the old year stays only as a base or inside a month")
        self.assertNotEqual(built["files"]["crude-oil.json"], slurp(os.path.join(OUT, "crude-oil.json")))


class TheUnitTrapOverAnotherGroup(unittest.TestCase):
    def test_a_factor_10_and_a_factor_1000_injected_into_an_answer_of_another_group_are_refused(self):
        for g in ("iron-ore", "soymeal", "refined-products"):
            lane_files = F.load_lane_files([g])
            base = lane_files[g]["y"]
            for code, answer in fixture(g)["answers"].items():
                cache = F.Cache()
                self.assertEqual(F.take(code, g, answer, cache, "2026-12-02", base)["status"], "read", f"{g} {code}")
                kept = list(cache.rows[code])
                for factor in (10, 1000):
                    out = F.take(code, g, scaled(answer, factor), cache, "2026-12-16", base)
                    self.assertEqual((out["status"], out["check"]), ("refused", "unit trap"), f"{g} {code} x{factor}")
                    self.assertEqual(cache.rows[code], kept, "the rows of the code are kept")
                self.assertEqual(F.take(code, g, scaled(answer, 1.05), cache, "2026-12-16", base)["status"], "read", "a revision is not refused")


class TheRegistry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entry = load(os.path.join(ROOT, "pipeline", "freight", "sources_monthly_trade.json"))
        cls.registry = load(os.path.join(ROOT, "data", "sources.json"))

    def test_the_entry_of_the_file_is_in_the_registry_identical(self):
        # one entry for each reporter: Eurostat's first, the Census Bureau's after it (its own tests are in TheCensusRegistry)
        self.assertEqual([x["id"] for x in self.entry], [MC.SOURCE_ID, "census-trade-monthly", MC.COMTRADE_SOURCE_ID])
        for x in self.entry:
            self.assertEqual([r for r in self.registry if r["id"] == x["id"]], [x])
        e = self.entry[0]
        self.assertEqual(e["id"], MC.SOURCE_ID)
        self.assertEqual([x for x in self.registry if x["id"] == e["id"]], [e])
        self.assertEqual(list(e), ["id", "name", "publisher", "url", "licence", "update", "access", "use"])
        self.assertIn(MC.DATASET, e["name"])

    def test_the_licence_holds_the_three_sentences_the_citation_and_the_disclaimers_verbatim(self):
        text = self.entry[0]["licence"]
        s, a = QUOTES["sentences"], QUOTES["atlas"]
        for key in ("reuse", "modification", "disclaimer", "citation"):
            self.assertIn(s[key], text, key)
        self.assertIn("the United States of America, Japan or China", text, "the examples of the page's exception")
        self.assertIn(f"{s['modification']} {s['disclaimer']}", text, "the sentence and its disclaimer, whole")
        self.assertIn(a["disclaimer"], text)
        self.assertIn(a["statement"], text)
        for words in ("Austrian exception", "six-digit codes and sells nothing", "not settled by the page", "countries' own statistics"):
            self.assertIn(words, text)

    def test_the_text_names_no_pattern_of_permission(self):
        text = self.entry[0]["licence"]
        licence_ts = slurp(os.path.join(ROOT, "web", "src", "lib", "licence.ts"))
        for needle in ("public domain", "CC BY", "CC0", "Etalab", "ODbL", "IMF terms of use", "Dallas Fed Terms of Use", "New York Fed Terms of Use", "Public-Use Statement"):
            self.assertIn(needle.lower(), licence_ts.lower(), f"{needle} is a pattern of web/src/lib/licence.ts")
            self.assertNotIn(needle.lower(), text.lower(), needle)
        for words in ("free to reuse", "open licen"):
            self.assertNotIn(words, text.lower())

    def test_the_registry_says_what_is_read_and_how(self):
        e = self.entry[0]
        self.assertEqual(e["publisher"], "Eurostat, European Commission")
        self.assertTrue(e["url"].startswith("https://ec.europa.eu/eurostat/"))
        lag = QUOTES["metadata"]["sentences"]["lag"]
        self.assertIn('"' + lag[lag.index("around"):].rstrip(".") + '"', e["update"], "the words of the page, quoted in the entry")
        self.assertIn("pipeline/trade/fetch_comext.py", e["access"])
        self.assertIn("never added to them", e["use"])
        self.assertIn("3 seconds", e["access"])

    def test_the_names_and_the_dates_are_in_the_fixture_and_in_the_files_the_documents_name(self):
        self.assertTrue(os.path.exists(os.path.join(ROOT, "pipeline", "trade", "fetch_comext.py")))
        self.assertEqual(QUOTES["datacode_page"]["used_instead"], self.entry[0]["url"])

    def test_the_sources_table_is_up_to_date(self):
        r = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "pipeline", "common", "sources_table.py"), "--check"], capture_output=True, text=True, env=ENV)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


class TheDocuments(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.notice = flat(slurp(os.path.join(ROOT, "NOTICE.md")))
        text = slurp(os.path.join(ROOT, "METHODOLOGY.md"))
        start = text.index("### Latest months, as declared by the reporter")
        end = text.index("\n## 2. Seaborne or overland")
        cls.sub = text[start:end]
        cls.method = flat(cls.sub)

    def test_notice_and_methodology_hold_the_quoted_sentences(self):
        s, a = QUOTES["sentences"], QUOTES["atlas"]
        for name, text in (("NOTICE.md", self.notice), ("METHODOLOGY.md", self.method)):
            for key in ("reuse", "modification", "disclaimer", "citation", "other_countries", "austria"):
                self.assertIn(s[key], text, f"{name}: {key}")
            self.assertIn(a["disclaimer"], text, name)
            self.assertIn("Austria", text)
            self.assertIn("sells nothing", text)
        self.assertIn(a["statement"], self.notice)
        self.assertIn("eurostat-comext", self.notice)

    def test_the_subsection_follows_the_last_bullet_of_section_one_and_has_its_five_leads(self):
        text = slurp(os.path.join(ROOT, "METHODOLOGY.md"))
        self.assertEqual(text.count("### Latest months, as declared by the reporter"), 1)
        before = text[: text.index("### Latest months, as declared by the reporter")]
        self.assertTrue(before.rstrip().endswith("production and consumption."))
        leads = re.findall(r"^- \*\*([^*]+)\*\*", self.sub, re.M)
        # a later part of the work adds a lead of its own: these five stay, in this order
        first = ["What the layer is.", "Sources and codes.", "A figure.", "Revisions and lag.", "Terms."]
        self.assertEqual([x for x in leads if x in first], first)

    def test_what_the_files_cover_and_the_band_follow_the_lane_block_and_say_what_the_band_is_not(self):
        leads = re.findall(r"^- \*\*([^*]+)\*\*", self.sub, re.M)
        at = leads.index("The lane block.")
        # the commodity page's block is a lead of its own, between the lane block and the files' coverage
        self.assertEqual(leads[at:at + 5], ["The lane block.", "The commodity block.", "What the files cover.", "The band and the exceptions.", "Revisions and lag."])
        t = flat(self.method)
        for words in ("regression detector, not a test against CEPII BACI", "so it can only flag a change of the data", "a unit read wrong is a factor of 10, 100 or 1,000",
                      "always carries a reason in the comparison file and the build never fails for one", "the row of the table `EXCEPTIONS`", "`named: false`",
                      "No reason claims a cause", "pipeline/cache/monthly_trade_checks.json", "`MIN_LANES`",
                      "`PAIR_KT`", "is left out", "roasted pyrites", "an Atlas calc"):
            self.assertIn(words, t)

    def test_no_group_pair_ratio_or_reason_of_the_exceptions_is_typed_in_the_text(self):
        for (source, kind, key), reason in MC.EXCEPTIONS.items():
            if source != "eurostat":
                continue   # the exceptions of the Census are read in test_census_first_load.py (the lead on corn names the pair that the lane file names)
            for name in key.split(":"):
                self.assertIsNone(re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", self.sub), f"the exception {key} is named in the text: the table is read from the file")
            self.assertNotIn(reason, self.sub)
        band = CHECKS_DOC["band"]
        for v in (band["lo"], band["hi"], *band["quantiles"].values()):
            self.assertNotIn(str(v), self.sub, "the band is not typed in the text")

    def test_the_subsection_types_no_month_no_count_and_no_ratio(self):
        self.assertIsNone(re.search(r"20\d\d-\d\d", self.sub))
        self.assertIsNone(re.search(r"\b\d[\d,.]*\s+(?:lanes?|groups?|series|requests?|codes?|partners?|reporters?|files?|months?)\b", self.sub))
        self.assertIsNone(re.search(r"\b0\.\d+\b|\b\d+(?:\.\d+)?\s*%", without_measurements(self.sub)), "no ratio and no share")
        self.assertIsNone(re.search(r"\b(?:19|20)\d\d\b", re.sub(r"https?://\S+", "", without_factor_years(undated(self.sub)))), "no year outside a dated statement")

    def test_the_subsection_says_what_the_layer_is_not(self):
        t = self.method
        for words in ("not a reconciled flow", "never summed with it", "no figure", "never read as zero", "as declared by the reporter",
                      "a volume that the atlas converts to tonnes is called an Atlas estimate (see **Volume units**)",
                      "a choice made without the owner, listed in PROGRESS.md"):
            self.assertIn(words, t)
        # the owner's two decisions are stated, each with its day; no other decision is
        for at in [m.start() for m in re.finditer("the owner decided", t, re.I)]:
            self.assertTrue(t[at:].lower().startswith("the owner decided on 3 december 2026"), t[at: at + 60])

    def test_the_sentences_of_the_metadata_page_are_quoted_whole(self):
        for key, sentence in QUOTES["metadata"]["sentences"].items():
            if key in ("quantity",):
                continue
            if key == "lag":
                # the page says it of the monthly news release, not of the dataset: the entry quotes the words and says whose they are
                self.assertIn('"' + sentence[sentence.index("around"):].rstrip(".") + '"', self.method, key)
                self.assertIn("monthly news release", self.method)
                continue
            self.assertIn(sentence, self.method, key)

    def test_the_monthly_builder_is_in_the_hand_refresh_of_the_yearly_flows(self):
        text = flat(slurp(os.path.join(ROOT, "docs", "UPDATING.md")))
        i = text.index("### CEPII BACI")
        section = text[i: text.index("### Pages read by hand")]
        self.assertIn("pipeline/freight/build_lanes_monthly.py", section)
        self.assertIn("validate-freight.mjs", section)
        self.assertIn("`base` of the monthly files", section)
        for words in ("--only-missing", "--prune", "`OVERRIDES`", "`EXCEPTIONS`", "scope()"):
            self.assertIn(words, section)
        for option in ("--only-missing", "--prune"):
            self.assertIn(option, slurp(os.path.join(ROOT, "pipeline", "trade", "fetch_comext.py")))

    def test_the_quoted_sentences_are_on_the_saved_copy_of_the_page(self):
        (path,) = SP.require(self, SAVED_PAGE)
        page = flat(slurp(path))
        for key, sentence in QUOTES["sentences"].items():
            self.assertIn(sentence, page, key)

    def test_the_quoted_sentences_are_on_the_saved_copy_of_the_metadata_page(self):
        (path,) = SP.require(self, SAVED_METADATA)
        page = flat(slurp(path))
        for key, sentence in QUOTES["metadata"]["sentences"].items():
            self.assertIn(sentence, page, key)


# ---------------------------------------------------------------------------------------------------------------- the step of the job
import update_monthly_trade as U  # noqa: E402
from common import status as STATUS  # noqa: E402

STEP_GROUPS = ["crude-oil", "lng", "coal"]   # seven codes: enough to see a step through, short enough to run it many times
HAS_NODE = shutil.which("node") is not None


def bytes_of(path):
    with open(path, "rb") as f:
        return f.read()


def add_months(month, k):
    t = int(month[:4]) * 12 + int(month[5:]) - 1 + k
    return f"{t // 12}-{t % 12 + 1:02d}"


def month_list(first, last, extra=0):
    out, m = [], first
    while m <= add_months(last, extra):
        out.append(m)
        m = add_months(m, 1)
    return out


def reencode(cache, code, *, extra=0, factor=1.0, keep=None, upto=None, updated=None):
    """The answer of Comext that would give the rows of a code of the cache again: the same series, the same months, ``extra`` months more
    (each series repeats its last figure), every figure multiplied by ``factor``, only the series of ``keep`` (a share of them), the months to ``upto``.
    The date of the answer is the cache's own unless ``updated`` is given."""
    rows = cache.rows[code]
    first, last = cache.meta["window_from"], cache.meta["to"][code]
    months = month_list(first, last, extra)
    if upto is not None:
        months = [m for m in months if m <= upto]
    cells, tail = {}, {}
    for m, r, p, _, h in rows:
        if m in months:
            cells[(r, p, m)] = round(h * factor, 2)
        if m == last:
            tail[(r, p)] = round(h * factor, 2)
    for k in range(1, extra + 1):
        for (r, p), h in tail.items():
            cells[(r, p, add_months(last, k))] = h
    if keep is not None:
        series = sorted({(r, p) for r, p, _ in cells})
        gone = {s for i, s in enumerate(series) if i % keep != 0}
        cells = {k: v for k, v in cells.items() if (k[0], k[1]) not in gone}
    partners = sorted({p for _, p, _ in cells}) or ["US"]
    return make_answer(code, cells, reporters=tuple(cache.meta["reporters"][code]), partners=tuple(partners), months=tuple(months), updated=updated or cache.meta["updated"][code])


def step_tree(tmp):
    """A tree for the step: the cache, the monthly files and the comparison file as copies (the step writes them), everything else a link to the
    tracked file. No raw/, no data/_status."""
    cache = os.path.join(ROOT, "pipeline", "cache")
    os.makedirs(os.path.join(tmp, "pipeline", "cache"))
    for name in os.listdir(cache):
        src, dst = os.path.join(cache, name), os.path.join(tmp, "pipeline", "cache", name)
        if name in ("monthly_comext.csv.gz", "monthly_comext_meta.json", "monthly_trade_checks.json"):
            shutil.copy2(src, dst)
        else:
            os.symlink(src, dst)
    os.makedirs(os.path.join(tmp, "data", "freight"))
    for name in os.listdir(os.path.join(ROOT, "data")):
        if name not in ("freight", "_status"):
            os.symlink(os.path.join(ROOT, "data", name), os.path.join(tmp, "data", name))
    for name in os.listdir(os.path.join(ROOT, "data", "freight")):
        src, dst = os.path.join(ROOT, "data", "freight", name), os.path.join(tmp, "data", "freight", name)
        if name == "lanes-monthly":
            shutil.copytree(src, dst)
        else:
            os.symlink(src, dst)
    return tmp


class Scripted:
    """A mocked downloader for the step: the robots file, then an answer (or an exception to raise) for each code; every call is kept."""

    def __init__(self, answers, robots=ROBOTS_TEXT, after=None):
        self.answers, self.robots, self.calls, self.after = answers, robots, [], after

    def get_text(self, url, **kw):
        self.calls.append(("text", url, kw))
        if isinstance(self.robots, Exception):
            raise self.robots
        return self.robots

    def get_json(self, url, **kw):
        self.calls.append(("json", url, kw))
        item = self.answers[re.search(r"product=(\d+)", url).group(1)]
        if self.after:
            self.after()
        if isinstance(item, Exception):
            raise item
        return item

    def asked(self):
        return [re.search(r"product=(\d+)", u).group(1) for k, u, _ in self.calls if k == "json"]


class StepSandbox(unittest.TestCase):
    """A temporary tree for the step and a temporary status folder: nothing of the repository is written."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        step_tree(self.tmp)
        self.paths = U.Paths(self.tmp)
        self.paths.builder = os.path.join(ROOT, "pipeline", "freight", "build_lanes_monthly.py")
        self.paths.validator = os.path.join(ROOT, "web", "scripts", "validate-freight.mjs")
        # the guard finds its repository from its own place: a copy in the temporary tree, which is no repository (a test that wants one makes it), so that
        # the step's guard passes with its notice and never compares the real tree with its last commit
        self.paths.guard = os.path.join(self.tmp, "web", "scripts", "guard-data.mjs")
        os.makedirs(os.path.dirname(self.paths.guard))
        shutil.copy(os.path.join(ROOT, "web", "scripts", "guard-data.mjs"), self.paths.guard)
        self.status_dir = os.path.join(self.tmp, "status")
        self.patch = mock.patch.multiple(STATUS, UPDATES=os.path.join(self.status_dir, "updates.json"), LOG=os.path.join(self.status_dir, "log.jsonl"),
                                         JOURNAL=os.path.join(self.status_dir, "journal"))
        self.patch.start()
        self.git_ceiling = mock.patch.dict(os.environ, {"GIT_CEILING_DIRECTORIES": os.path.dirname(self.tmp)})
        self.git_ceiling.start()
        self.cache = F.read_cache(self.paths.csv, self.paths.meta)

    def tearDown(self):
        self.git_ceiling.stop()
        self.patch.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def codes(self):
        return [r["code"] for r in U.make_plan(self.paths, STEP_GROUPS)[0]]

    def answers(self, **kw):
        return {c: reencode(self.cache, c, **kw) for c in self.codes()}

    def snap(self):
        """{path: bytes} of what the step may write: the two cache files, the comparison file and every monthly file."""
        out = {}
        read = bytes_of
        for f in (self.paths.csv, self.paths.meta, self.paths.checks):
            out[os.path.relpath(f, self.tmp)] = read(f) if os.path.exists(f) else None
        for name in sorted(os.listdir(self.paths.out)):
            out[os.path.join("lanes-monthly", name)] = read(os.path.join(self.paths.out, name))
        return out

    def assert_same(self, before, message=None):
        """The snapshot is the one taken before; says which files differ and does not print the bytes."""
        now = self.snap()
        self.assertEqual(sorted(k for k in set(now) | set(before) if now.get(k) != before.get(k)), [], message)

    def same_day(self):
        """The one day on which the codes of the step were read, which a run on that day with the same answers writes again."""
        days = {self.cache.meta["read"][c] for c in self.codes()}
        self.assertEqual(len(days), 1, "the codes of the step were read on one day")
        return days.pop()

    def step(self, answers, read="2027-01-15", **kw):
        rec = Scripted(answers)
        res = U.run(self.paths, groups=STEP_GROUPS, get_text=rec.get_text, get_json=rec.get_json, read=read, **kw)
        return res, rec

    def settled(self):
        """Starts from the cache that a reading of its own answers leaves, whatever the tracked cache is: a cache that is not what a reading of
        the same answers writes (for instance a cache a month shorter than the tracked one) is written once by such a reading. The builder
        is not run and the statuses are forgotten, so that a test can then assert that the same reading writes nothing, runs nothing and
        leaves the status file empty."""
        self.step(self.answers(), read=self.same_day(), cmds=[("builder", [sys.executable, "-c", "pass"])])
        shutil.rmtree(self.status_dir, ignore_errors=True)
        self.cache = F.read_cache(self.paths.csv, self.paths.meta)

    def entry(self, source):
        return STATUS.get(source)


@unittest.skipUnless(HAS_NODE, "node is not installed: the monthly files are validated with validate-freight.mjs")
class TheMonthlyStepRefuses(StepSandbox):
    """Each way the five checks, the host or the answers can fail: the cache and the monthly files are the bytes they were, the failure is
    recorded with the code and the check, nothing is rebuilt, and the step comes back (it exits 0)."""

    def assert_untouched(self, before):
        self.assert_same(before)

    def refused(self, answers, check, expect_asked=None):
        before = self.snap()
        res, rec = self.step(answers)
        self.assert_untouched(before)
        self.assertFalse(res["changed"])
        self.assertIsNone(res["built"], "nothing changed: the builder does not run")
        e = self.entry(U.SOURCE)
        self.assertEqual(e["consecutive_failures"], 1)
        self.assertIsNone(e["last_success"], "no success was recorded")
        self.assertRegex(e["last_error"], r"^(?:.*; )?\d{4,6} " + re.escape(check), e["last_error"])
        self.assertEqual(self.entry(U.BUILD), {}, "the build step is not recorded when it did not run")
        if expect_asked is not None:
            self.assertEqual(len(rec.asked()), expect_asked)
        return res, rec

    def test_a_changed_shape(self):
        bad = self.answers()
        for a in bad.values():
            a["id"] = list(reversed(a["id"]))
        self.refused(bad, "shape")

    def test_a_code_that_had_values_and_answers_none(self):
        bad = self.answers()
        for a in bad.values():
            a["value"] = {}
        self.refused(bad, "empty")

    def test_a_short_answer_that_ends_before_the_cache(self):
        bad = {c: reencode(self.cache, c, upto=add_months(self.cache.meta["to"][c], -2)) for c in self.codes()}
        self.refused(bad, "behind")

    def test_an_answer_with_fewer_series(self):
        self.refused({c: reencode(self.cache, c, keep=3) for c in self.codes()}, "fewer series")

    def test_a_factor_ten_answer(self):
        self.refused({c: reencode(self.cache, c, factor=10) for c in self.codes()}, "unit trap")

    def test_a_refused_host_403_on_a_code_stops_the_run_at_once(self):
        answers = self.answers()
        first = self.codes()[0]
        answers[first] = fetch.FetchError("HTTP 403 for ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/DS-045409")
        res, rec = self.refused(answers, "request", expect_asked=1)
        self.assertIn("HTTP 403", res["stopped"])
        self.assertEqual(rec.asked(), [first], "the other codes are not asked")
        self.assertIn("6 codes not asked", self.entry(U.SOURCE)["last_error"])

    def test_a_429_stops_the_run_in_the_same_way(self):
        answers = self.answers()
        answers[self.codes()[0]] = fetch.FetchError("HTTP 429 for ec.europa.eu after 2 attempts")
        self.refused(answers, "request", expect_asked=1)

    def test_three_codes_in_a_row_that_failed_stop_the_host(self):
        answers = self.answers()
        order = self.codes()
        for c in order[:3]:
            answers[c] = fetch.FetchError("HTTP 500 after 2 attempts (ec.europa.eu)")
        res, rec = self.refused(answers, "request", expect_asked=3)
        self.assertIn("3 codes in a row", res["stopped"])
        self.assertEqual(rec.asked(), order[:3])

    def test_a_robots_file_that_disallows_the_path_means_no_request(self):
        before = self.snap()
        rec = Scripted(self.answers(), robots="User-agent: *\nDisallow: /eurostat/api/\n")
        res = U.run(self.paths, groups=STEP_GROUPS, get_text=rec.get_text, get_json=rec.get_json, read="2027-01-15")
        self.assertEqual([c[0] for c in rec.calls], ["text"])
        self.assert_same(before)
        self.assertIn("disallows", self.entry(U.SOURCE)["last_error"])
        self.assertEqual(len(res["unasked"]), len(self.codes()))

    def test_an_answer_to_the_robots_file_other_than_200_or_404_means_no_request(self):
        before = self.snap()
        rec = Scripted(self.answers(), robots=fetch.FetchError("HTTP 403 for ec.europa.eu/robots.txt"))
        U.run(self.paths, groups=STEP_GROUPS, get_text=rec.get_text, get_json=rec.get_json, read="2027-01-15")
        self.assertEqual([c[0] for c in rec.calls], ["text"])
        self.assert_same(before)
        self.assertEqual(self.entry(U.SOURCE)["consecutive_failures"], 1)

    def test_a_code_refused_among_good_ones_keeps_its_rows_and_the_others_are_replaced_then_rebuilt(self):
        answers = self.answers(extra=1)
        bad = self.codes()[0]
        answers[bad] = reencode(self.cache, bad, factor=10)
        before_rows = {c: list(self.cache.rows[c]) for c in self.codes()}
        res, _ = self.step(answers)
        now = F.read_cache(self.paths.csv, self.paths.meta)
        self.assertTrue(now.rows[bad] == before_rows[bad], "the refused code keeps its rows")
        self.assertEqual(now.meta["to"][bad], self.cache.meta["to"][bad])
        for c in self.codes()[1:]:
            self.assertNotEqual(now.rows[c], before_rows[c], c)
            self.assertEqual(now.meta["to"][c], add_months(self.cache.meta["to"][c], 1))
        e = self.entry(U.SOURCE)
        self.assertEqual(e["consecutive_failures"], 1, "one code was refused: the run is recorded as a failure")
        self.assertRegex(e["last_error"], rf"^{bad} unit trap")
        self.assertTrue(res["changed"] and res["built"], "what was accepted is written and built")
        self.assertEqual(self.entry(U.BUILD)["consecutive_failures"], 0)

    def test_the_step_comes_back_when_the_reading_itself_breaks(self):
        before = self.snap()
        with mock.patch.object(U.FC, "run_live", side_effect=RuntimeError("boom")):
            res = U.run(self.paths, groups=STEP_GROUPS, get_text=lambda *a, **k: "", get_json=lambda *a, **k: {}, read="2027-01-15")
        self.assert_same(before)
        self.assertIn("boom", self.entry(U.SOURCE)["last_error"])
        self.assertTrue(res["error"])
        with mock.patch.object(U, "run", side_effect=RuntimeError("boom")):
            self.assertEqual(U.main([]), 0)


@unittest.skipUnless(HAS_NODE, "node is not installed: the monthly files are validated with validate-freight.mjs")
class TheMonthlyStepSucceeds(StepSandbox):
    def test_a_successful_run_changes_only_the_codes_it_read_and_rebuilds_the_files(self):
        before = self.snap()
        other = {c: (list(self.cache.rows[c]), self.cache.meta["read"][c], self.cache.meta["to"][c]) for c in self.cache.rows if c not in self.codes()}
        self.assertTrue(other, "the cache holds codes this run does not read")
        answers = self.answers(extra=1)
        res, rec = self.step(answers)
        self.assertEqual(rec.asked(), self.codes())
        self.assertTrue(res["changed"] and res["built"] is True, res)
        now = F.read_cache(self.paths.csv, self.paths.meta)
        for c, (rows, read, to) in other.items():
            self.assertTrue((now.rows[c], now.meta["read"][c], now.meta["to"][c]) == (rows, read, to), f"{c} was not read and is as it was")
        for c in self.codes():
            self.assertEqual(now.meta["to"][c], add_months(self.cache.meta["to"][c], 1))
            self.assertEqual(now.meta["read"][c], "2027-01-15")
        # the files of the groups that were not read are the bytes they were; those of the groups that were read have the new month
        after = self.snap()
        for name, data in before.items():
            if name.startswith("lanes-monthly") and os.path.basename(name)[:-5] not in STEP_GROUPS + ["index"]:
                self.assertEqual(after[name], data, name)
        for g in STEP_GROUPS:
            old, new = eurostat_part(before[os.path.join("lanes-monthly", f"{g}.json")]), eurostat_part(after[os.path.join("lanes-monthly", f"{g}.json")])
            self.assertEqual(new["to"], add_months(old["to"], 1), g)
            self.assertEqual(new["from"], old["from"], g)
            self.assertEqual(new["base"], old["base"], g)
        e = self.entry(U.SOURCE)
        self.assertEqual((e["consecutive_failures"], e["last_error"]), (0, None))
        self.assertEqual(e["data_to"], max(now.meta["to"].values()))
        self.assertEqual(e["records"], sum(len(v) for v in now.rows.values()))
        self.assertEqual(e["state"]["codes"], len(now.meta["to"]))
        b = self.entry(U.BUILD)
        self.assertEqual((b["consecutive_failures"], b["last_error"]), (0, None))

    def test_an_unchanged_reading_writes_nothing_and_does_not_run_the_builder(self):
        self.settled()
        before = self.snap()
        with mock.patch.object(U, "build", side_effect=AssertionError("the builder ran")):
            res, _ = self.step(self.answers(), read=self.same_day())
        self.assertEqual(res["changed"], False)
        self.assertIsNone(res["built"])
        e = self.entry(U.SOURCE)
        self.assertEqual((e["consecutive_failures"], e["last_error"]), (0, None))
        self.assert_same(before, "the same bytes: the cache is not written again")
        self.assertEqual(self.entry(U.BUILD), {})

    def test_rows_newer_than_their_meta_are_read_again_and_the_run_ends_as_a_clean_one_does(self):
        """The state a step killed between the replacement of the rows and that of the meta leaves (the monthly files not built yet): the next run
        takes the same answers, finds a change in the meta, builds, and the tree is the one a run with no stop gives."""
        before = self.snap()
        answers = self.answers(extra=1)
        self.step(answers)
        clean = self.snap()
        self.assertNotEqual(clean[os.path.relpath(self.paths.meta, self.tmp)], before[os.path.relpath(self.paths.meta, self.tmp)])
        for name, data in before.items():
            if name.endswith("monthly_comext_meta.json") or name.startswith("lanes-monthly") or name.endswith("monthly_trade_checks.json"):
                with open(os.path.join(self.paths.out, name[len("lanes-monthly") + 1:]) if name.startswith("lanes-monthly") else os.path.join(self.tmp, name), "wb") as f:
                    f.write(data)
        half = self.snap()
        self.assertEqual(half[os.path.relpath(self.paths.csv, self.tmp)], clean[os.path.relpath(self.paths.csv, self.tmp)], "new rows")
        self.assertNotEqual(half[os.path.relpath(self.paths.meta, self.tmp)], clean[os.path.relpath(self.paths.meta, self.tmp)], "old meta")
        res, _ = self.step(answers)
        self.assertTrue(res["changed"] and res["built"] is True, res)
        self.assert_same(clean, "the run after the stop ends where the run with no stop ended")
        e = self.entry(U.SOURCE)
        self.assertEqual((e["consecutive_failures"], e["last_error"]), (0, None))

    def test_the_pace_and_the_client_of_every_request(self):
        res, rec = self.step(self.answers())
        self.assertEqual(len(rec.calls), len(self.codes()) + 1)
        self.assertEqual(rec.calls[0][1], F.ROBOTS, "the robots file first")
        for kind, url, kw in rec.calls:
            self.assertGreaterEqual(kw.get("min_interval", 0), 3, url)
            self.assertEqual(kw.get("attempts"), 2, url)
        src = slurp(os.path.join(ROOT, "pipeline", "trade", "update_monthly_trade.py"))
        self.assertNotIn("fetch.get", src, "the step asks through fetch_comext only")
        self.assertNotIn("min_interval", src, "the pace is that of fetch_comext, in one place")

    def test_the_step_stops_asking_after_its_time_and_records_the_codes_not_read(self):
        t = [1000.0]
        answers = self.answers(extra=1)
        rec = Scripted(answers, after=lambda: t.__setitem__(0, t[0] + 11 * 60))   # each answer takes eleven minutes
        before_rows = {c: list(self.cache.rows[c]) for c in self.codes()}
        res = U.run(self.paths, groups=STEP_GROUPS, get_text=rec.get_text, get_json=rec.get_json, read="2027-01-15", clock=lambda: t[0], read_seconds=30 * 60)
        asked = rec.asked()
        self.assertEqual(asked, self.codes()[:3], "three answers of eleven minutes fit in thirty, and the fourth request is not made")
        self.assertEqual([r["code"] for r in res["unasked"]], self.codes()[3:])
        self.assertIn("the time given", res["stopped"])
        e = self.entry(U.SOURCE)
        self.assertEqual(e["consecutive_failures"], 1)
        self.assertIn(f"{len(self.codes()) - 3} codes not asked, from {self.codes()[3]}", e["last_error"])
        now = F.read_cache(self.paths.csv, self.paths.meta)
        for c in self.codes()[3:]:
            self.assertTrue(now.rows[c] == before_rows[c], f"{c} was not asked: its rows are kept")
        for c in self.codes()[:3]:
            self.assertNotEqual(now.rows[c], before_rows[c], c)

    def test_the_read_time_is_inside_the_limit_of_the_workflow_step(self):
        self.assertLess(U.READ_MINUTES, U.STEP_MINUTES)
        self.assertGreaterEqual(U.STEP_MINUTES - U.READ_MINUTES, 2 * U.COMMAND_SECONDS // 60, "the builder and the validator fit in what the reading leaves")


@unittest.skipUnless(HAS_NODE, "node is not installed: the monthly files are validated with validate-freight.mjs")
class TheMonthlyBuild(StepSandbox):
    """What the step does when the builder, or the check of the files it wrote, fails: the previous files are put back."""

    def run_with(self, cmds, answers=None):
        res, _ = self.step(answers if answers is not None else self.answers(extra=1), cmds=cmds)
        return res

    def commands(self, *extra_before_validator):
        base = U.commands(self.paths)
        return [base[0], *extra_before_validator, base[1]]

    def test_a_builder_that_raises_puts_the_previous_files_back(self):
        out = self.paths.out
        bad = [("builder", [sys.executable, "-c", f"import os, sys; open(os.path.join({out!r}, 'crude-oil.json'), 'w').write('{{'); "
                f"os.remove(os.path.join({out!r}, 'lng.json')); open({self.paths.checks!r}, 'w').write('x'); sys.exit(3)"])]
        before = self.snap()
        res = self.run_with(bad)
        self.assertEqual(res["built"], False)
        after = self.snap()
        for name in before:
            if name.startswith("lanes-monthly") or name.endswith("monthly_trade_checks.json"):
                self.assertEqual(after[name], before[name], name)
        self.assertEqual(sorted(os.listdir(self.paths.out)), sorted(n[len("lanes-monthly") + 1:] for n in before if n.startswith("lanes-monthly")))
        b = self.entry(U.BUILD)
        self.assertEqual(b["consecutive_failures"], 1)
        self.assertIn("exit 3", b["last_error"])
        self.assertEqual(b["alert_after"], 1, "a build step alerts at its first failure")
        # the reading itself was good, and it is set aside: the cache is the bytes it was, the source is told as one that answered
        self.assertEqual(self.entry(U.SOURCE)["consecutive_failures"], 0)
        self.assertEqual(F.read_cache(self.paths.csv, self.paths.meta).meta["to"][self.codes()[0]], self.cache.meta["to"][self.codes()[0]])
        self.assert_same(before, "the cache and the monthly files are as they were")

    def test_a_file_that_fails_the_validator_puts_the_previous_files_back(self):
        out = self.paths.out
        corrupt = ("corrupt", [sys.executable, "-c", "import json, os; p = os.path.join(%r, 'crude-oil.json'); d = json.load(open(p)); d['u'] = 't'; json.dump(d, open(p, 'w'))" % out])
        before = self.snap()
        res = self.run_with(self.commands(corrupt))
        self.assertEqual(res["built"], False)
        self.assertIn("validate-freight.mjs exit 1", res["build_message"])
        after = self.snap()
        for name in before:
            if name.startswith("lanes-monthly") or name.endswith("monthly_trade_checks.json"):
                self.assertEqual(after[name], before[name], name)
        self.assertEqual(self.entry(U.BUILD)["consecutive_failures"], 1)

    def test_the_build_is_run_again_after_a_failure_and_reads_the_month_again(self):
        out = self.paths.out
        failing = [("builder", [sys.executable, "-c", "import sys; sys.exit(1)"])]
        self.run_with(failing)
        self.assertEqual(self.entry(U.BUILD)["consecutive_failures"], 1)
        before = self.snap()
        # a second run: the first run's reading was set aside, so the tree has the old cache and the run reads the new month again; the last build
        # failed, and this one builds, with the real builder
        res, _ = self.step(self.answers(extra=1))
        self.assertTrue(res["changed"], "the cache is the one before the first run: the reading is written again")
        self.assertTrue(res["built"], "the last build failed: the builder runs again")
        b = self.entry(U.BUILD)
        self.assertEqual((b["consecutive_failures"], b["last_error"]), (0, None))
        self.assertNotEqual(self.snap()[os.path.join("lanes-monthly", "crude-oil.json")], before[os.path.join("lanes-monthly", "crude-oil.json")])

    def test_the_build_is_run_again_after_a_failure_even_when_the_next_reading_changes_nothing(self):
        failing = [("builder", [sys.executable, "-c", "import sys; sys.exit(1)"])]
        self.settled()
        self.run_with(failing)
        self.assertEqual(self.entry(U.BUILD)["consecutive_failures"], 1)
        # the source went back to what the tree holds: this reading is the same bytes as the cache, nothing is written, and the last build failed
        res, _ = self.step(self.answers(), read=self.same_day())
        self.assertFalse(res["changed"])
        self.assertTrue(res["built"], "the last build failed: the builder runs again on the cache that is in the tree")
        self.assertEqual(self.entry(U.BUILD)["consecutive_failures"], 0)

    def test_the_note_of_a_good_build_names_the_groups_that_carry_the_general_statement(self):
        """A group that a reading put outside the band is no failure; the success of the build says which groups carry the general statement."""
        doc = {"band": {"groups_outside": [{"group": "alpha", "side": "below", "named": False}, {"group": "lng", "side": "below", "named": True}],
                        "groups_without_ratio": [{"group": "gamma", "named": False}]},
               "census": {"band": {"groups_outside": [{"group": "corn", "side": "above", "named": False}], "groups_without_ratio": []}}}
        write = ("import json; json.dump(%r, open(%r, 'w'))" % (doc, self.paths.checks))
        res = self.run_with([("builder", [sys.executable, "-c", write])])
        self.assertTrue(res["built"], res)
        want = ["alpha (eurostat, below)", "gamma (eurostat, no ratio)", "corn (census, above)"]
        b = self.entry(U.BUILD)
        self.assertEqual((b["consecutive_failures"], b["state"]["unnamed"]), (0, want))
        with open(STATUS.LOG, encoding="utf-8") as f:
            note = [json.loads(l)["note"] for l in f if json.loads(l)["source"] == U.BUILD][-1]
        self.assertEqual(note, "rebuilt; outside the band with the general statement: " + ", ".join(want))
        res = self.run_with([("builder", [sys.executable, "-c", "import json; json.dump({'band': {}}, open(%r, 'w'))" % self.paths.checks])], self.answers(extra=2))
        self.assertTrue(res["built"], res)
        self.assertEqual(self.entry(U.BUILD)["state"]["unnamed"], [], "the next good build clears the list")

    def test_the_note_of_a_good_build_names_the_export_files_read_before_the_domestic_exports_were_told_apart(self):
        """A Census cache with such a file gives no export series of the United States: the build is a success (the previous files are not kept for it) and its
        note and its state say which files stand in the way."""
        files = ["EXDB2501.ZIP", "EXDB2502.ZIP", "EXDB2503.ZIP", "EXDB2504.ZIP"]
        doc = {"band": {}, "census": {"band": {}, "not_domestic": files}}
        res = self.run_with([("builder", [sys.executable, "-c", "import json; json.dump(%r, open(%r, 'w'))" % (doc, self.paths.checks)])])
        self.assertTrue(res["built"], res)
        b = self.entry(U.BUILD)
        self.assertEqual((b["consecutive_failures"], b["state"]["not_domestic"], b["state"]["unnamed"]), (0, files, []))
        with open(STATUS.LOG, encoding="utf-8") as f:
            note = [json.loads(l)["note"] for l in f if json.loads(l)["source"] == U.BUILD][-1]
        self.assertEqual(note, "rebuilt; the United States' exports are not built: 4 export files of the cache read before domestic exports were told apart "
                               "(EXDB2501.ZIP, EXDB2502.ZIP, EXDB2503.ZIP, ...)")
        res = self.run_with([("builder", [sys.executable, "-c", "import json; json.dump({'band': {}}, open(%r, 'w'))" % self.paths.checks])], self.answers(extra=2))
        self.assertTrue(res["built"], res)
        self.assertEqual(self.entry(U.BUILD)["state"]["not_domestic"], [], "the next good build clears the list")

    def test_the_files_that_stand_in_the_way_are_read_from_the_comparison_file_and_none_when_it_cannot_be_read(self):
        self.assertEqual(U.not_domestic_files(self.paths), [], "the tracked comparison file names none")
        with open(self.paths.checks, "w", encoding="utf-8") as f:
            f.write("{not json")
        self.assertEqual(U.not_domestic_files(self.paths), [])
        os.remove(self.paths.checks)
        self.assertEqual(U.not_domestic_files(self.paths), [])

    def test_a_build_that_is_not_needed_is_not_run(self):
        self.settled()
        spy = [("builder", [sys.executable, "-c", f"open({os.path.join(self.tmp, 'ran')!r}, 'w').write('x')"])]
        res, _ = self.step(self.answers(), read=self.same_day(), cmds=spy)
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "ran")))
        self.assertIsNone(res["built"])

    def test_a_build_that_hangs_is_stopped_and_the_previous_files_come_back(self):
        hang = [("builder", [sys.executable, "-c", "import time; time.sleep(30)"])]
        before = self.snap()
        res, _ = self.step(self.answers(extra=1), cmds=hang, timeout=1)
        self.assertEqual(res["built"], False)
        self.assertIn("timed out", res["build_message"])
        after = self.snap()
        self.assertEqual(sorted(k for k in after if k.startswith("lanes-monthly") and after[k] != before.get(k)), [])


@unittest.skipUnless(HAS_NODE, "node is not installed: the monthly files are validated with validate-freight.mjs")
class TheFailedBuildLeavesTheTreeAsItWas(StepSandbox):
    """A step whose two readings (Eurostat's Comext and the US Census Bureau's files) each bring a new month, and whose build then fails: the four
    cache files, the monthly files and the comparison file are, byte for byte, those of before the step; the job exits 0; the two sources are told as
    ones that answered and whose reading was set aside (no failure of their own, so no issue "failing" on their account); the failure is the build's.
    A tree in that state passes the rebuild check: the finish action commits it and the checks of the repository stay green."""

    def setUp(self):
        super().setUp()
        for name in ("monthly_census.csv.gz", "monthly_census_meta.json"):
            dst = os.path.join(self.tmp, "pipeline", "cache", name)
            if os.path.islink(dst):
                os.remove(dst)
            shutil.copy2(os.path.join(ROOT, "pipeline", "cache", name), dst)
        self.census = CM.read_cache(self.paths.census_csv, self.paths.census_meta)
        self.latest = {f: max(self.census.months(f)) for f in ("X", "M")}
        self.groups = {f: sorted(CM.groups_and_bases(self.tmp, f)[0])[0] for f in ("X", "M")}
        self.work = os.path.join(self.tmp, "work")
        os.makedirs(self.work)

    def listing(self):
        nxt = {f: add_months(m, 1) for f, m in self.latest.items()}
        names = "".join(f'<a href="/trade/downloads/{m[:4]}/Merch/ex_m/EXDB{m[2:4]}{m[5:7]}.ZIP">x</a>' for m in CM.window(nxt["X"]))
        names += "".join(f'<a href="/trade/downloads/{m[:4]}/Merch/im_m/IMDB{m[2:4]}{m[5:7]}.ZIP">x</a>' for m in CM.window(nxt["M"]))
        return f"<html>{names}</html>"

    def host(self):
        """A source whose files are the ones the cache holds, with one month more of each flow."""
        files = self.census.meta["files"]

        class Host(Hosted):
            def head(inner, url, **kw):
                inner.calls.append(("head", url, kw))
                name = CM.file_name(CM.month_of_name(url), CM.flow_of_name(url))
                return {"Last-Modified": files[name]["last_modified"] if name in files else "Wed, 02 Dec 2026 00:00:00 GMT", "Content-Length": "1000"}

        return Host(self.tmp, listing=self.listing())

    def fake_read(self, month, flow="X"):
        res = CM.Read()
        res.sums = {(self.groups[flow], "2010"): 123456789}
        rows = max(i["rows"] for n, i in self.census.meta["files"].items() if CM.flow_of_name(n) == flow)
        res.rows, res.kept, res.units_sha = rows, 1, self.census.meta.get("units_sha", "x")
        return res

    def digests(self):
        """{relative path: sha256} of every file of the tree that a step may write: the cache folder (the temporary files too) and the monthly files."""
        import hashlib
        out = {}
        for folder in (os.path.join(self.tmp, "pipeline", "cache"), self.paths.out):
            for name in sorted(os.listdir(folder)):
                if os.path.isfile(os.path.join(folder, name)):
                    out[os.path.relpath(os.path.join(folder, name), self.tmp)] = hashlib.sha256(bytes_of(os.path.join(folder, name))).hexdigest()
        return out

    def step_with(self, cmds, timeout=U.COMMAND_SECONDS, call=None):
        """The step as the job runs it (``main``: it returns the exit code), the two readings each a month further, ``cmds`` for the build."""
        host, rec = self.host(), Scripted(self.answers(extra=1))
        census = dict(get_text=host.get_text, head=host.head, download=host.download, workdir=self.work, free=lambda p: 50 * 1024 ** 3)
        with mock.patch.object(CM, "read_zip", side_effect=lambda path, month, **kw: self.fake_read(month, kw.get("flow", "X"))):
            code = (call or U.main)([], paths=self.paths, groups=STEP_GROUPS, get_text=rec.get_text, get_json=rec.get_json, read="2027-01-15", census=census,
                                    cmds=cmds, timeout=timeout)
        self.assertEqual(rec.asked(), self.codes(), "Eurostat's codes were read")
        self.assertEqual(sorted((CM.flow_of_name(c[1]), CM.month_of_name(c[1])) for c in host.calls if c[0] == "download"),
                         [("M", add_months(self.latest["M"], 1)), ("X", add_months(self.latest["X"], 1))], "the Bureau's new month of each flow was read")
        return code

    def assert_set_aside(self):
        comext_to = max(self.cache.meta["to"].values())
        census_to = min(self.latest.values())
        for source, to in ((U.SOURCE, comext_to), (U.CENSUS, census_to)):
            e = self.entry(source)
            self.assertEqual((e["consecutive_failures"], e["last_error"], e["data_to"]), (0, None, to), source)
            self.assertEqual(e["state"]["set_aside"], "2027-01-15", source)
        self.assertEqual(self.entry(U.SOURCE)["records"], sum(len(v) for v in self.cache.rows.values()))
        b = self.entry(U.BUILD)
        self.assertEqual((b["consecutive_failures"], b["alert_after"]), (1, 1), "the build opens its issue at its first failure")
        self.assertIn("the new reading is set aside", b["last_error"])
        self.assertEqual(sorted(STATUS.failing()), [U.BUILD], "no issue 'failing' for a source that answered")
        with open(STATUS.LOG, encoding="utf-8") as f:
            log = [json.loads(l) for l in f]
        self.assertEqual([(l["source"], l["outcome"]) for l in log], [(U.SOURCE, "ok"), (U.CENSUS, "ok"), (U.BUILD, "fail")])
        self.assertEqual([l["note"] for l in log[:2]], [U.SET_ASIDE, U.SET_ASIDE])

    def assert_tree_as_before(self, before):
        self.assertEqual(self.digests(), before)
        self.assertEqual(os.listdir(self.work), [], "no ZIP is left")
        r = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "pipeline", "freight", "build_lanes_monthly.py"), "--check", "--root", self.tmp],
                           capture_output=True, text=True, env=ENV)
        self.assertEqual(r.returncode, 0, "the rebuild check passes on the tree after the failed run: " + r.stdout + r.stderr)

    def test_a_builder_that_fails(self):
        out = self.paths.out
        bad = [("builder", [sys.executable, "-c", f"import os, sys; open(os.path.join({out!r}, 'crude-oil.json'), 'w').write('{{'); "
                f"open({self.paths.checks!r}, 'w').write('x'); sys.exit(3)"])]
        before = self.digests()
        self.assertEqual(self.step_with(bad), 0, "the step exits 0 whatever happens")
        self.assert_tree_as_before(before)
        self.assert_set_aside()
        self.assertIn("exit 3", self.entry(U.BUILD)["last_error"])

    def test_a_file_that_fails_the_validator(self):
        out = self.paths.out
        corrupt = ("corrupt", [sys.executable, "-c", "import json, os; p = os.path.join(%r, 'crude-oil.json'); d = json.load(open(p)); d['u'] = 't'; json.dump(d, open(p, 'w'))" % out])
        base = U.commands(self.paths)
        before = self.digests()
        self.assertEqual(self.step_with([base[0], corrupt, base[1]]), 0)
        self.assert_tree_as_before(before)
        self.assert_set_aside()
        self.assertIn("validate-freight.mjs exit 1", self.entry(U.BUILD)["last_error"])

    def test_a_builder_that_passes_its_time_limit(self):
        hang = [("builder", [sys.executable, "-c", "import time; time.sleep(30)"])]
        before = self.digests()
        self.assertEqual(self.step_with(hang, timeout=1), 0)
        self.assert_tree_as_before(before)
        self.assert_set_aside()
        self.assertIn("timed out", self.entry(U.BUILD)["last_error"])

    def test_a_build_that_raises_an_ordinary_exception_is_set_aside_like_one_that_fails(self):
        """The build itself breaks (not a builder that exits with an error): the same tree, the same three statuses, the exit 0."""
        before = self.digests()
        with mock.patch.object(U, "build", side_effect=OSError("disk gone")):
            self.assertEqual(self.step_with(None), 0)
        self.assert_tree_as_before(before)
        self.assert_set_aside()
        self.assertIn("OSError: disk gone", self.entry(U.BUILD)["last_error"])

    def test_the_caches_go_back_meta_before_rows_so_that_a_stop_leaves_rows_newer_than_their_meta(self):
        """A stop in the middle of putting the caches back must never leave a meta that lists a month its rows lack (that month would be skipped for
        ever): the stop at each file leaves the old meta and the rows of the step, which the next run reads again."""
        kept = U.snapshot(self.paths)
        self.step_with(None)
        new = U.snapshot(self.paths)
        self.assertEqual([p for p in new if new[p] == kept[p]], [], "the step wrote the four files")
        for stop_at, meta, rows in ((2, self.paths.meta, self.paths.csv), (4, self.paths.census_meta, self.paths.census_csv)):
            for path, data in new.items():
                with open(path, "wb") as f:
                    f.write(data)
            real, calls = os.replace, []

            def stopped(src, dst):
                calls.append(dst)
                if len(calls) == stop_at:
                    raise KeyboardInterrupt
                return real(src, dst)

            with mock.patch.object(os, "replace", side_effect=stopped):
                with self.assertRaises(KeyboardInterrupt):
                    U.put_back(self.paths, kept)
            self.assertEqual(bytes_of(meta), kept[meta], f"stop {stop_at}: the meta is the one before the step")
            self.assertEqual(bytes_of(rows), new[rows], f"stop {stop_at}: the rows are still the step's")

    def test_a_step_that_is_stopped_during_the_build_puts_the_four_caches_back(self):
        """The runner's signal reaches the step as an exception in the build (main installs the handler of SIGTERM and SIGINT): the caches go back at once."""
        before = self.digests()
        with mock.patch.object(U, "build", side_effect=KeyboardInterrupt("signal 15")):
            with self.assertRaises(KeyboardInterrupt):
                self.step_with(None, call=lambda argv, **kw: U.run(**kw))
        self.assertEqual(self.digests(), before)
        # nothing was recorded for the two readings: the finish action records them as interrupted, with the build
        self.assertEqual({k: v for k, v in STATUS.load()["sources"].items()}, {})

    def test_a_sigterm_to_the_running_step_puts_the_four_caches_back_before_the_process_ends(self):
        import signal
        self.stop_the_running_step_with(signal.SIGTERM)

    def test_a_sigint_to_the_running_step_puts_the_four_caches_back_before_the_process_ends(self):
        import signal
        self.stop_the_running_step_with(signal.SIGINT)

    def stop_the_running_step_with(self, signum):
        """The process as the runner stops it: the answers are on disk, the step writes the cache and starts its build (here a call that waits), the
        signal comes while it waits, and the files are the bytes they were when the process has gone."""
        import time
        answers = os.path.join(self.tmp, "answers")
        os.makedirs(answers)
        for code, doc in self.answers(extra=1).items():
            with open(os.path.join(answers, f"{code}.json"), "w", encoding="utf-8") as f:
                json.dump(doc, f)
        mark = os.path.join(self.tmp, "building")
        script = os.path.join(self.tmp, "child.py")
        with open(script, "w", encoding="utf-8") as f:
            f.write("import sys, time\n"
                    f"sys.path[:0] = {[os.path.join(ROOT, 'pipeline'), os.path.join(ROOT, 'pipeline', 'trade')]!r}\n"
                    "import update_monthly_trade as U\n"
                    f"paths = U.Paths({self.tmp!r})\n"
                    f"def build(*a, **k):\n    open({mark!r}, 'w').write('x')\n    time.sleep(120)\n"
                    "U.build = build\n"
                    f"U.main(['--from-file', {answers!r}], paths=paths, groups={STEP_GROUPS!r})\n")
        before = self.digests()
        child = subprocess.Popen([sys.executable, "-I", script], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        try:
            for _ in range(600):
                if os.path.exists(mark) or child.poll() is not None:
                    break
                time.sleep(0.1)
            self.assertTrue(os.path.exists(mark), "the step reached its build: " + (child.stderr.read().decode()[-500:] if child.poll() is not None else ""))
            self.assertNotEqual(self.digests(), before, "the cache was written before the signal")
            child.send_signal(signum)
            child.wait(timeout=30)
        finally:
            if child.poll() is None:
                child.kill()
            child.stderr.close()
        self.assertNotEqual(child.returncode, 0, "the process ends with an error, so that the workflow sees an interrupted step")
        self.assertEqual(self.digests(), before)

    def test_the_next_run_reads_again_builds_and_takes_the_mark_off(self):
        failing = [("builder", [sys.executable, "-c", "import sys; sys.exit(1)"])]
        before = self.digests()
        self.step_with(failing)
        self.assertEqual(self.digests(), before)
        self.assertEqual(self.entry(U.SOURCE)["state"]["set_aside"], "2027-01-15")
        self.work = tempfile.mkdtemp(dir=self.tmp)
        self.step_with(None)
        for source in (U.SOURCE, U.CENSUS):
            e = self.entry(source)
            self.assertEqual((e["consecutive_failures"], e["state"]["set_aside"]), (0, None), source)
        self.assertEqual(self.entry(U.SOURCE)["data_to"], add_months(max(self.cache.meta["to"].values()), 1))
        self.assertEqual(self.entry(U.CENSUS)["data_to"], add_months(min(self.latest.values()), 1))
        b = self.entry(U.BUILD)
        self.assertEqual((b["consecutive_failures"], b["last_error"]), (0, None))
        self.assertNotEqual(self.digests(), before)


@unittest.skipUnless(HAS_NODE, "node is not installed: the monthly files are validated with validate-freight.mjs")
class AReadingThatGotOnlyAPart(StepSandbox):
    """One code of the plan, or one request to the Census Bureau, fails among good ones: the source stays failed, counted once, and its entry says
    what the tree holds when the step ends (the records and the latest month of the cache): the accepted part when the files were built from it, what
    was there before when a failed build set the reading aside."""

    BROKEN = [("builder", [sys.executable, "-c", "import sys; sys.exit(1)"])]
    listing = TheFailedBuildLeavesTheTreeAsItWas.listing
    host = TheFailedBuildLeavesTheTreeAsItWas.host
    fake_read = TheFailedBuildLeavesTheTreeAsItWas.fake_read

    def one_code_fails(self):
        answers = self.answers(extra=1)
        bad = self.codes()[1]
        answers[bad] = fetch.FetchError("HTTP 500 after 2 attempts (ec.europa.eu)")
        return answers, bad

    def comext_entry(self, bad):
        e = self.entry(U.SOURCE)
        records, to = U.comext_facts(self.paths)
        now = F.read_cache(self.paths.csv, self.paths.meta)
        self.assertEqual((records, to), (sum(len(v) for v in now.rows.values()), max(now.meta["to"].values())))
        self.assertEqual((e["consecutive_failures"], e["data_to"], e["records"]), (1, to, records))
        planned = len(self.codes())
        self.assertEqual(e["last_error"], f"{bad} request: HTTP 500 after 2 attempts (ec.europa.eu); {planned - 1} of {planned} codes read")
        return e

    def test_after_a_success_one_code_that_fails_leaves_the_latest_month_and_the_rows_of_the_tree(self):
        self.step(self.answers(), read=self.same_day())
        before = self.entry(U.SOURCE)
        self.assertEqual((before["consecutive_failures"], before["data_to"]), (0, max(self.cache.meta["to"].values())))
        answers, bad = self.one_code_fails()
        res, _ = self.step(answers)
        self.assertTrue(res["changed"] and res["built"] is True, res)
        e = self.comext_entry(bad)
        self.assertEqual(e["data_to"], add_months(before["data_to"], 1), "the codes that passed carry the new month")
        self.assertEqual(e["last_success"], before["last_success"])

    def test_one_code_that_fails_and_a_build_that_fails_leave_what_was_there_and_one_failure(self):
        was = (sum(len(v) for v in self.cache.rows.values()), max(self.cache.meta["to"].values()))
        answers, bad = self.one_code_fails()
        res, _ = self.step(answers, cmds=self.BROKEN)
        self.assertEqual((res["built"], res["set_aside"]), (False, []), "a source that failed is not turned into one that answered")
        e = self.comext_entry(bad)
        self.assertEqual((e["records"], e["data_to"]), was)
        self.assertIsNone(e["last_success"])
        with open(STATUS.LOG, encoding="utf-8") as f:
            self.assertEqual([(l["source"], l["outcome"]) for l in map(json.loads, f)], [(U.BUILD, "fail"), (U.SOURCE, "fail")])

    def test_the_count_of_the_codes_read_is_not_cut_off(self):
        refused = [{"code": f"27090{i}", "check": "unit trap", "status": "refused", "why": "w" * 100} for i in range(5)]
        unasked = [{"code": "310420"}] * 40
        with mock.patch.object(U, "MESSAGE_CODES", len(refused)):     # a message longer than what the status file keeps
            message = U.failure_message(refused, unasked, "s" * 200, planned=60)
        self.assertGreater(len(message), STATUS.ERROR_CHARS)
        self.assertIn("; 15 of 60 codes read; ", message[:STATUS.ERROR_CHARS])

    # ------------------------------------------------------------------------------------------ the Census Bureau
    def census_tree(self):
        for name in ("monthly_census.csv.gz", "monthly_census_meta.json"):
            dst = os.path.join(self.tmp, "pipeline", "cache", name)
            if os.path.islink(dst):
                os.remove(dst)
            shutil.copy2(os.path.join(ROOT, "pipeline", "cache", name), dst)
        self.census = CM.read_cache(self.paths.census_csv, self.paths.census_meta)
        self.latest = {f: max(self.census.months(f)) for f in ("X", "M")}
        self.groups = {f: sorted(CM.groups_and_bases(self.tmp, f)[0])[0] for f in ("X", "M")}
        self.work = os.path.join(self.tmp, "work")
        os.makedirs(self.work)

    def one_head_fails(self, cmds=None):
        """The step with a new month of each flow from both sources, and one HEAD of an earlier file that the Census Bureau's host does not answer."""
        host, rec = self.host(), Scripted(self.answers(extra=1))
        failed = CM.file_url(add_months(self.latest["X"], -3), "X")
        answered = host.head

        def head(url, **kw):
            if url == failed:
                raise fetch.FetchError("HTTP 500 after 2 attempts (census.gov)")
            return answered(url, **kw)

        census = dict(get_text=host.get_text, head=head, download=host.download, workdir=self.work, free=lambda p: 50 * 1024 ** 3)
        with mock.patch.object(CM, "read_zip", side_effect=lambda path, month, **kw: self.fake_read(month, kw.get("flow", "X"))):
            res = U.run(self.paths, groups=STEP_GROUPS, get_text=rec.get_text, get_json=rec.get_json, read="2027-01-15", census=census,
                        with_census=True, cmds=cmds)
        self.assertEqual([(o["status"], o["month"]) for o in res["census"]["refused"]], [("head failed", add_months(self.latest["X"], -3))])
        return res

    def census_entry(self):
        e = self.entry(U.CENSUS)
        records, to = U.census_facts(self.paths)
        self.assertEqual((e["consecutive_failures"], e["data_to"], e["records"]), (1, to, records))
        self.assertEqual(e["last_error"], f"{add_months(self.latest['X'], -3)} head failed: HTTP 500 after 2 attempts (census.gov)")
        return e

    def test_after_a_success_one_census_request_that_fails_leaves_the_latest_month_and_the_rows_of_the_tree(self):
        self.census_tree()
        records, to = U.census_facts(self.paths)
        STATUS.record_success(U.CENSUS, records=records, data_to=to)
        res = self.one_head_fails()
        self.assertIs(res["built"], True, res)
        e = self.census_entry()
        self.assertEqual(e["data_to"], add_months(to, 1))
        self.assertNotEqual(e["records"], records)

    def test_one_census_request_that_fails_and_a_build_that_fails_leave_what_was_there_and_one_failure(self):
        self.census_tree()
        was = U.census_facts(self.paths)
        res = self.one_head_fails(cmds=self.BROKEN)
        self.assertEqual((res["built"], res["set_aside"]), (False, [U.SOURCE]), "Comext's good reading is set aside, the Census one stays failed")
        e = self.census_entry()
        self.assertEqual((e["records"], e["data_to"]), was)
        with open(STATUS.LOG, encoding="utf-8") as f:
            self.assertEqual([(l["source"], l["outcome"]) for l in map(json.loads, f)], [(U.SOURCE, "ok"), (U.BUILD, "fail"), (U.CENSUS, "fail")])


class TheDryRun(StepSandbox):
    def test_it_asks_for_nothing_writes_nothing_and_prints_the_plans_count(self):
        import contextlib
        full, _ = U.make_plan(U.Paths())
        calls = []
        before = {p: bytes_of(p) for p in (U.Paths().csv, U.Paths().meta, U.Paths().checks)}
        out = io.StringIO()
        with mock.patch.object(fetch, "get_json", side_effect=lambda *a, **k: calls.append(a)), mock.patch.object(fetch, "get_text", side_effect=lambda *a, **k: calls.append(a)), \
                mock.patch.object(fetch, "request", side_effect=lambda *a, **k: calls.append(a)), mock.patch.object(fetch, "download", side_effect=lambda *a, **k: calls.append(a)), \
                contextlib.redirect_stdout(out):
            self.assertEqual(U.main(["--dry-run"]), 0)
        text = out.getvalue()
        self.assertEqual(calls, [], "no request")
        self.assertFalse(os.path.exists(self.status_dir), "no status written")
        self.assertEqual([p for p in before if bytes_of(p) != before[p]], [], "no file touched")
        self.assertIn(f"{len(full)} requests after the robots file", text)
        self.assertIn(f"at least {F.MIN_INTERVAL:g} s apart", text)
        self.assertIn(f"{len(full) * F.MIN_INTERVAL:.0f} s", text, "the earliest end is the count times the pause")
        self.assertIn(f"{U.READ_MINUTES} min", text)
        for r in full:
            self.assertIn(r["code"], text)

    def test_the_plan_counts_one_request_for_each_code_of_the_groups_in_scope(self):
        full, _ = U.make_plan(U.Paths())
        self.assertEqual(len(full), sum(len(MC.codes_for("eurostat", g)) for g in MC.GROUPS["eurostat"]))
        self.assertLessEqual(len(full) + 1 + MC.MAX_RETRIES, 80, "the robots file, the codes and the retries stay far from a load that would be a burden")

    def test_the_script_run_from_the_command_line_exits_zero(self):
        r = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "pipeline", "trade", "update_monthly_trade.py"), "--dry-run"], capture_output=True, text=True, env=ENV, cwd=self.tmp)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("nothing is asked and nothing is written", r.stdout)

    def test_the_step_returns_zero_when_every_code_is_refused_in_process_and_as_a_script(self):
        d = os.path.join(self.tmp, "bad")
        os.makedirs(d)
        for r in U.make_plan(U.Paths())[0]:
            with open(os.path.join(d, f"{r['code']}.json"), "w") as f:
                f.write("{}")   # an answer of no shape: every code is refused, so nothing of the tree can be written
        before = {p: bytes_of(p) for p in (U.Paths().csv, U.Paths().meta, U.Paths().checks)}
        out = io.StringIO()
        import contextlib
        with contextlib.redirect_stdout(out):
            self.assertEqual(U.main(["--from-file", d]), 0)
        self.assertIn("shape", out.getvalue())
        r = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "pipeline", "trade", "update_monthly_trade.py"), "--from-file", d], capture_output=True, text=True, env=ENV, cwd=self.tmp)
        self.assertEqual(r.returncode, 0, r.stderr[-500:])
        self.assertIn("shape", r.stdout)
        self.assertEqual([p for p in before if bytes_of(p) != before[p]], [], "nothing of the tree was written")

    def test_a_run_from_files_records_no_status_and_asks_nothing(self):
        d = os.path.join(self.tmp, "answers")
        os.makedirs(d)
        for c, a in self.answers().items():
            with open(os.path.join(d, f"{c}.json"), "w") as f:
                json.dump(a, f)
        calls = []
        with mock.patch.object(fetch, "get_json", side_effect=lambda *a, **k: calls.append(a)), mock.patch.object(fetch, "get_text", side_effect=lambda *a, **k: calls.append(a)):
            res = U.run(self.paths, groups=STEP_GROUPS, answers_dir=d, read="2027-01-15", record=False, cmds=[("nothing", [sys.executable, "-c", "pass"])])
        self.assertEqual(calls, [])
        self.assertEqual([o["status"] for o in res["outcomes"]], ["read"] * len(self.codes()))
        self.assertFalse(os.path.exists(self.status_dir), "no status recorded")
        self.assertTrue(res["changed"])


def dump_json(path, doc):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, separators=(",", ":"))


def finish_repo(tmp):
    """A git repository holding the published data and the scripts of the data checks: what the finish action of the job compares with."""
    repo = os.path.join(tmp, "finish")
    shutil.copytree(os.path.join(ROOT, "data"), os.path.join(repo, "data"))
    os.makedirs(os.path.join(repo, "web", "scripts"))
    for f in os.listdir(os.path.join(ROOT, "web", "scripts")):
        if f.endswith(".mjs") and not f.endswith(".test.mjs"):
            shutil.copy(os.path.join(ROOT, "web", "scripts", f), os.path.join(repo, "web", "scripts", f))
    for ln in (["git", "init", "-q", "-b", "main"], ["git", "config", "user.email", "t@example.invalid"], ["git", "config", "user.name", "t"],
               ["git", "config", "commit.gpgsign", "false"], ["git", "add", "-A"], ["git", "commit", "-q", "-m", "base"]):
        subprocess.run(ln, cwd=repo, check=True, capture_output=True)
    return repo


@unittest.skipUnless(HAS_NODE, "node is not installed: the data checks of the finish action are run with node")
class WhatTheStepWritesPassesTheFinishChecks(StepSandbox):
    """The finish action discards every path the job owns when validate-data.mjs or guard-data.mjs refuses a file, and records a failure for every
    source of the job. The step validates its own files first, runs the guard on them (test_monthly_step_stops.py) and puts the previous ones back, so that the checks
    never meet a file of it that they would refuse: what a successful step leaves passes them, with the months it read and with a year of the lane files that moved."""

    def checks(self, repo):
        v = subprocess.run(["node", "web/scripts/validate-data.mjs"], cwd=repo, capture_output=True, text=True)
        g = subprocess.run(["node", "web/scripts/guard-data.mjs", "data/freight", "data/_status"], cwd=repo, capture_output=True, text=True)
        return v, g

    def test_a_month_more_passes_the_validator_and_the_guard_and_a_lost_lane_series_does_not(self):
        repo = finish_repo(self.tmp)
        res, _ = self.step(self.answers(extra=1))
        self.assertTrue(res["built"], res)
        shutil.rmtree(os.path.join(repo, "data", "freight", "lanes-monthly"))
        shutil.copytree(self.paths.out, os.path.join(repo, "data", "freight", "lanes-monthly"))
        v, g = self.checks(repo)
        self.assertEqual((v.returncode, g.returncode), (0, 0), v.stdout + v.stderr + g.stdout + g.stderr)
        # the checks do refuse a monthly file that lost a lane series: the step is what keeps one from reaching them
        path = os.path.join(repo, "data", "freight", "lanes-monthly", "crude-oil.json")
        doc = load(path)
        lane = next(s for s in doc["series"] if s["r"] != "EU27")
        doc["series"] = [s for s in doc["series"] if s is not lane]
        dump_json(path, doc)
        v, g = self.checks(repo)
        self.assertEqual(g.returncode, 1, g.stdout + g.stderr)
        self.assertIn(f"{lane['r']} from {lane['p']}", g.stderr)

    def test_a_rebuild_for_a_new_base_year_of_the_lane_files_passes_the_guard(self):
        """The guard holds `from` and the lane series, and lets `base` move: the base year of the files follows the lane files."""
        repo = finish_repo(self.tmp)
        out = os.path.join(self.tmp, "rebased")
        os.makedirs(os.path.join(out, "data", "freight", "lanes"))
        # a tree whose lane file of one group has the next year: the builder gives the same series and the next base. The group is one that only the importers of
        # Eurostat speak for (a group with a series of the United States or of India has none for a base year whose files the cache does not hold)
        tracked = os.path.join(ROOT, "data", "freight", "lanes-monthly")
        group = next(n[:-5] for n in sorted(os.listdir(tracked)) if n != "index.json"
                     and not any(r["r"] in ("USA", "IND") for r in load(os.path.join(tracked, n))["reporters"]))
        for rel in ("pipeline/cache",):
            shutil.copytree(os.path.join(self.tmp, rel), os.path.join(out, rel), symlinks=True)
        for name in os.listdir(os.path.join(ROOT, "data")):
            if name not in ("freight", "_status"):
                os.symlink(os.path.join(ROOT, "data", name), os.path.join(out, "data", name))
        for name in os.listdir(os.path.join(ROOT, "data", "freight")):
            if name not in ("lanes", "lanes-monthly"):
                os.symlink(os.path.join(ROOT, "data", "freight", name), os.path.join(out, "data", "freight", name))
        for name in os.listdir(os.path.join(ROOT, "data", "freight", "lanes")):
            src, dst = os.path.join(ROOT, "data", "freight", "lanes", name), os.path.join(out, "data", "freight", "lanes", name)
            if name == f"{group}.json":
                doc = load(src)
                doc["y"] += 1
                dump_json(dst, doc)
            else:
                os.symlink(src, dst)
        r = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "pipeline", "freight", "build_lanes_monthly.py"), "--root", out], capture_output=True, text=True, env=ENV)
        self.assertEqual(r.returncode, 0, r.stderr)
        new = os.path.join(repo, "data", "freight", "lanes-monthly")
        shutil.rmtree(new)
        shutil.copytree(os.path.join(out, "data", "freight", "lanes-monthly"), new)
        base = load(os.path.join(new, f"{group}.json"))["base"]
        self.assertEqual(base, load(os.path.join(ROOT, "data", "freight", "lanes", f"{group}.json"))["y"] + 1)
        g = subprocess.run(["node", "web/scripts/guard-data.mjs", "data/freight"], cwd=repo, capture_output=True, text=True)
        self.assertEqual(g.returncode, 0, g.stdout + g.stderr)


class TheScheduleInTheDocuments(unittest.TestCase):
    """docs/UPDATING.md and METHODOLOGY.md say what the monthly step does; each number they hold is a constant of the code, and none is a count of
    what a job rewrites."""

    @classmethod
    def setUpClass(cls):
        cls.updating = flat(slurp(os.path.join(ROOT, "docs", "UPDATING.md")))
        raw = slurp(os.path.join(ROOT, "docs", "UPDATING.md"))
        i = raw.index("### Latest months of trade: the monthly customs step")
        cls.section = flat(raw[i: raw.index("\n### ", i + 1)])
        meth = slurp(os.path.join(ROOT, "METHODOLOGY.md"))
        j = meth.index("### Latest months, as declared by the reporter")
        cls.sub = meth[j: meth.index("\n## 2. Seaborne or overland", j)]

    def test_the_section_says_what_the_brief_lists(self):
        for words in ("Read the monthly customs statistics", "not a workflow of its own and has no cron line", "the 15th at 22:17 UTC", "on the 16th",
                      "A month that Eurostat publishes after the run is read at the next one", "--dry-run", "prints the count", "the earliest end",
                      "`fetch_comext.py --only-missing`", "shape:", "empty:", "behind:", "fewer series:", "unit trap:", "base year:", "returns 0",
                      "Data update failing: customs-comext", "`build-customs-monthly`", "puts the copies back", "`month-lag4`", "`month-lag3`",
                      "`pipeline/tests/fixtures/month_lag_cases.json`", "discards every path the job owns", "records a failure for every source of the job",
                      "validates its own files first", "--from-file <folder>", "Run workflow", "not worked around"):
            self.assertTrue(words in self.section, words)

    def test_the_hand_rebuild_after_a_failed_build_writes_the_answers_into_the_caches_first(self):
        """A step run on saved answers puts the caches back when its build fails, so a builder run after it is on the old caches and shows nothing:
        the section sends a person to the readers, which write the caches and build nothing, and says why not to use the step."""
        s = self.section
        i = s.index("**When `build-customs-monthly` fails.**")
        paragraph = s[i: s.index("**The band and the groups outside it.**", i)]
        for words in ("Write the answers into the caches with the readers, which do not build", "pipeline/trade/fetch_comext.py --live --groups <group>`",
                      "`--from-zip <file>`", "Do not use `update_monthly_trade.py --from-file <folder>` for this", "puts the four caches back when its build fails",
                      "a builder run afterwards is on the old caches and shows nothing"):
            self.assertIn(words, paragraph)
        self.assertLess(paragraph.index("Write the answers into the caches"), paragraph.index("pipeline/freight/build_lanes_monthly.py` and `node web/scripts/validate-freight.mjs data`"))

    def test_the_numbers_of_the_section_are_the_constants_of_the_step(self):
        sys.path.insert(0, os.path.join(ROOT, "pipeline", "trade"))
        s = self.section
        self.assertTrue(f"after {U.READ_MINUTES} minutes" in s, f"after {U.READ_MINUTES} minutes")
        self.assertTrue(f"the step's own limit in the workflow is {U.STEP_MINUTES}" in s)
        self.assertTrue(f"at least {int(F.MIN_INTERVAL)} seconds" in s, f"at least {int(F.MIN_INTERVAL)} seconds")
        words = {2: "two", 3: "three"}
        self.assertTrue(f"with {words[F.ATTEMPTS]} attempts" in s, f"with {words[F.ATTEMPTS]} attempts")
        self.assertTrue(f"{words[F.STOP_AFTER]} codes in a row" in s, f"{words[F.STOP_AFTER]} codes in a row")
        self.assertEqual(F.UNIT_FACTOR, 2.0)
        self.assertTrue("by more than a factor of two either way" in s, "by more than a factor of two either way")
        self.assertAlmostEqual(F.KEEP_SHARE, 0.9)
        self.assertTrue("lost more than a tenth of the series" in s, "lost more than a tenth of the series")
        wf = slurp(os.path.join(ROOT, ".github", "workflows", "update-annual.yml"))
        self.assertRegex(wf, rf"id: monthly\n(?:.*\n)*?\s+timeout-minutes: {U.STEP_MINUTES}\n")

    def test_no_count_month_or_year_is_typed_in_the_section_or_the_lead(self):
        for name, text in (("the section of UPDATING", self.section), ("the lead of METHODOLOGY", self.sub[self.sub.index("- **Schedule and checks.**"): self.sub.index("- **Terms.**")])):
            self.assertIsNone(re.search(r"\d+ (?:requests|codes|groups|series|reporters|files|partners|lanes)", text), f"{name}: a count")
            self.assertIsNone(re.search(r"\b20\d\d\b", text), f"{name}: a year")
            self.assertIsNone(re.search(r"\b(?:January|February|March|April|May|June|July|August|September|October|November|December) 20", text), f"{name}: a month")

    def test_the_lead_of_methodology_follows_the_revisions_and_precedes_the_terms(self):
        leads = re.findall(r"^- \*\*([^*]+)\*\*", self.sub, re.M)
        self.assertEqual(leads[leads.index("Revisions and lag.") + 1: leads.index("Terms.")], ["Schedule and checks."])
        lead = self.sub[self.sub.index("- **Schedule and checks.**"): self.sub.index("- **Terms.**")]
        for words in ("the 15th of each month", "assumptions of the atlas, not Eurostat's", "`SERIES_FLOOR_KT`", "`KEEP_SHARE`", "`UNIT_FACTOR`",
                      "keeps its earlier rows", "put back when they fail", "month with no figure adds nothing to a sum on the page and is never a zero",
                      "a month later than the other monthly series"):
            self.assertTrue(words in flat(lead), words)
        for name in ("SERIES_FLOOR_KT", "KEEP_SHARE", "UNIT_FACTOR"):
            self.assertTrue(hasattr(F, name), name)

    def test_the_table_the_baci_paragraph_and_the_fresh_clone_say_it(self):
        u = self.updating
        self.assertIn("then, a step of its own, Eurostat's monthly customs statistics and the US Census Bureau's monthly files -> `data/freight/lanes-monthly`", u)
        self.assertIn("a failure of `customs-comext` that names the first code and its check", u)
        self.assertIn("the previous files are put back, and so is the reading they were built from (the two caches)", u)
        self.assertIn("a failure of `build-customs-monthly`", u)
        self.assertIn("**When `build-customs-monthly` fails.**", u)
        self.assertIn("The first command rebuilds the monthly files of the lanes too", u)
        self.assertIn("as the step `build-customs-monthly`, after `build-freight`", u)
        self.assertIn("`bootstrap.sh` does not run the step", u)
        self.assertIn("a monthly customs file (`data/freight/lanes-monthly/<group>.json`), for its lane series only", u)
        self.assertIn("the first month (`from`) must not move", u)


# ====================================================================================================================== the US Census Bureau
# The monthly export files: the codes and units, the layout check, the reader of one file, a run (robots, listing, HEADs, downloads), the cache, the registry.
# No test makes a request: the downloader is mocked, and the files are built here from twenty synthetic rows (pipeline/tests/fixtures/census_synthetic_rows.json:
# made-up codes, countries and quantities, in the layout of EXP_DETL.txt; none is a row of a file of the Bureau).
import fetch_census_monthly as CM  # noqa: E402
import zipfile  # noqa: E402

CENSUS_FIX = os.path.join(FIX, "census_synthetic_rows.json")
CENSUS_LISTING = os.path.join(FIX, "census_listing_excerpt.html")
CENSUS_ROBOTS = os.path.join(FIX, "census_robots.txt")
CENSUS_QUOTES = os.path.join(FIX, "census_terms_quotations.json")
# the words of a permission that no text about these files may use: written in parts, because another test of the repository forbids that phrase near the Bureau's name
NO_PERMISSION_WORDS = re.compile("pub" + "lic dom" + "ain|CC BY|CC0|open licen[cs]e|free to reuse|Public-Use Statement", re.IGNORECASE)


def census_doc():
    return load(CENSUS_FIX)


def fixed_row(r, month, field_value=0):
    """One record of EXP_DETL.txt (323 characters) from a row of the fixture: the fields this reader does not read are filled with a number."""
    y, m = month.split("-")
    head = r["df"] + r["commodity"] + r["cty"] + r["district"] + y + m
    f = lambda n: f"{n:>15d}"  # noqa: E731
    mo = f(1) + f(r["qty_mo"]) + f(0) + "".join(f(field_value) for _ in range(7))
    yr = f(1) + f(r["qty_yr"]) + f(0) + "".join(f(field_value) for _ in range(7))
    line = head + mo + yr
    assert len(line) == CM.RECORD_LENGTH, len(line)
    # a row of the fixture may carry the values that the tests of the volume groups need: the total value, the vessel value and the vessel weight of the
    # month and of the year (the positions are those of the Bureau's layout page, written here and not taken from the reader)
    for key, (a, b) in (("all_val", (69, 83)), ("ves_val", (114, 128)), ("ves_wgt", (129, 143)),
                        ("all_val_yr", (219, 233)), ("ves_val_yr", (264, 278)), ("ves_wgt_yr", (279, 293))):
        if key in r:
            line = line[:a - 1] + f"{r[key]:>15d}" + line[b:]
    assert len(line) == CM.RECORD_LENGTH, len(line)
    return line


def concord_text(table):
    out = []
    for code, unit in sorted(table.items()):
        out.append(code + "SYNTHETIC".ljust(150) + "SYNTHETIC".ljust(50) + unit.ljust(3) + " " * 19)
    return "\r\n".join(out) + "\r\n"


def census_zip(path, doc=None, *, month=None, table=None, layout=None, rows=None, drop=(), extra_layout=None, record_length_delta=0, not_zip=False):
    """Write a ZIP with the members of a monthly file (EXP_DETL.txt, CONCORD.txt, COUNTRY.txt and two copies of the layout), built from the fixture."""
    doc = doc or census_doc()
    month = month or doc["month"]
    if not_zip:
        with open(path, "wb") as f:
            f.write(b"<html><title>Request Rejected</title></html>")
        return path
    lines = [fixed_row(r, month) for r in (doc["rows"] if rows is None else rows)]
    if record_length_delta:
        lines[0] = lines[0] + "0" * record_length_delta if record_length_delta > 0 else lines[0][:record_length_delta]
    layout = layout if layout is not None else doc["layout"]
    members = {
        "EXP_DETL.txt": "\r\n".join(lines) + "\r\n",
        "CONCORD.txt": concord_text(table or doc["table"]),
        "COUNTRY.txt": "\r\n".join(doc["countries"]) + "\r\n",
        "DOCUMENTATION/EXP_DETL.STR": "\r\n".join(layout) + "\r\n",
        "REF/EXP_DETL.STR": "\r\n".join(extra_layout if extra_layout is not None else layout) + "\r\n",
        "Documentation/EXP_DETL.lay": "FILENAME: EXP_DETL.TXT\r\n",
    }
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, text in members.items():
            if name not in drop:
                z.writestr(name, text.encode("latin-1"))
    return path


CENSUS_IMPORT_FIX = os.path.join(FIX, "census_import_rows.json")


def census_import_doc():
    return load(CENSUS_IMPORT_FIX)


def import_row(r, month, fields=None, field_value=0):
    """One record of IMP_DETL.txt (688 characters) from a row of the fixture: the positions are taken from the layout lines of the fixture itself
    (not from the reader); the fields this reader does not read are filled with a number. ``gen_mo`` and ``gen_yr`` are the general imports,
    ``con_mo`` and ``con_yr`` those for consumption."""
    pos, length = CM.parse_layout("\n".join(fields))
    line = ["0"] * length
    y, m = month.split("-")

    def put(name, text, number=False):
        a, b = pos[name]
        text = str(text)
        text = text.rjust(b - a + 1) if number else text.ljust(b - a + 1)
        assert len(text) == b - a + 1, (name, text)
        line[a - 1:b] = list(text)

    for name, (a, b) in pos.items():   # the fields this reader does not read (the values, the charges, the quantities of consumption of the second unit...)
        line[a - 1:b] = list(str(field_value).rjust(b - a + 1)[-(b - a + 1):])
    put("COMMODITY", r["commodity"])
    put("CTY_CODE", r["cty"])
    put("CTY_SUBCO", r["subco"])
    put("DIST_ENTRY", r["entry"])
    put("DIST_UNLAD", r["unlad"])
    put("RATE_PROV", r["rate"])
    put("YEAR", y)
    put("MONTH", m)
    for name, key in (("GEN_QY1_MO", "gen_mo"), ("GEN_QY1_YR", "gen_yr"), ("CON_QY1_MO", "con_mo"), ("CON_QY1_YR", "con_yr")):
        put(name, r[key], number=True)
    out = "".join(line)
    assert len(out) == length
    return out


def import_zip(path, doc=None, *, month=None, table=None, layout=None, rows=None, drop=(), extra_layout=None, record_length_delta=0, not_zip=False, field_value=0):
    """Write a ZIP with the members of a monthly file of imports (IMP_DETL.txt, CONCORD.txt, COUNTRY.txt and copies of IMP_DETL.STR), built from the
    fixture of imports."""
    doc = doc or census_import_doc()
    month = month or doc["month"]
    if not_zip:
        with open(path, "wb") as f:
            f.write(b"<html><title>Request Rejected</title></html>")
        return path
    lines = [import_row(r, month, doc["layout"], field_value) for r in (doc["rows"] if rows is None else rows)]
    if record_length_delta:
        lines[0] = lines[0] + "0" * record_length_delta if record_length_delta > 0 else lines[0][:record_length_delta]
    layout = layout if layout is not None else doc["layout"]
    members = {
        "IMP_DETL.txt": "\r\n".join(lines) + "\r\n",
        "CONCORD.txt": concord_text(table or doc["table"]),
        "COUNTRY.txt": "\r\n".join(doc["countries"]) + "\r\n",
        "DOCUMENTATION/IMP_DETL.STR": "\r\n".join(layout) + "\r\n",
        "REF/IMP_DETL.STR": "\r\n".join(extra_layout if extra_layout is not None else layout) + "\r\n",
        "Documentation/IMP_DETL.lay": "FILENAME: IMP_DETL.TXT\r\n",
    }
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, text in members.items():
            if name not in drop:
                z.writestr(name, text.encode("latin-1"))
    return path


def import_hand_sums(doc=None, field="gen_mo"):
    """{(group, country code): kg} from the rows of the import fixture, worked out here with the fixture's own table and the groups' prefixes."""
    doc = doc or census_import_doc()
    out = {}
    for r in doc["rows"]:
        unit = doc["table"].get(r["commodity"])
        if unit not in ("KG", "T"):
            continue
        group = [g for g in MC.census_groups() if any(r["commodity"].startswith(p) for p in MC.census_prefixes(g))]
        if not group:
            continue
        assert len(group) == 1
        q = r[field] * (1000 if unit == "T" else 1)
        if q > 0:
            out[(group[0], r["cty"])] = out.get((group[0], r["cty"]), 0) + q
    return out


def hand_sums(doc=None, month_field="qty_mo"):
    """{(group, country code): kg} from the domestic rows of the fixture (the foreign exports, DF 2, are in no sum), worked out here with the fixture's
    own table and the groups' prefixes, not with the reader."""
    doc = doc or census_doc()
    out = {}
    for r in doc["rows"]:
        unit = doc["table"].get(r["commodity"])
        if unit not in ("KG", "T") or r["df"] != "1":
            continue
        group = [g for g in MC.census_groups() if any(r["commodity"].startswith(p) for p in MC.census_prefixes(g))]
        if not group:
            continue
        assert len(group) == 1
        q = r[month_field] * (1000 if unit == "T" else 1)
        if q > 0:
            out[(group[0], r["cty"])] = out.get((group[0], r["cty"]), 0) + q
    return out


class TheCensusCodesAndUnits(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.table = MC.read_census_table()
        cls.meta = load(MC.CENSUS_META)

    def test_the_groups_are_the_groups_of_the_yearly_flows_whose_codes_can_be_written_down(self):
        self.assertEqual(sorted(MC.CODES["census"]), sorted(g for g in HS if not any(c.endswith("*") for c in HS[g])))
        for g in HS:
            if any(c.endswith("*") for c in HS[g]):
                self.assertNotIn(g, MC.CODES["census"], g)

    def test_every_code_of_a_group_starts_with_a_prefix_of_the_group_and_has_a_unit_of_mass(self):
        for g, e in MC.CODES["census"].items():
            prefixes = MC.census_prefixes(g)
            for c in e["codes"]:
                self.assertRegex(c, r"^\d{10}$")
                self.assertTrue(any(c.startswith(p) for p in prefixes), (g, c))
                self.assertIn(self.table[c], ("KG", "T"), (g, c))

    def test_no_code_belongs_to_two_groups(self):
        seen = {}
        for g, e in MC.CODES["census"].items():
            for c in e["codes"]:
                self.assertNotIn(c, seen, f"{c} is in {seen.get(c)} and {g}")
                seen[c] = g
                self.assertEqual(MC.census_group_of_code(c), g)

    def test_a_code_of_another_unit_is_left_out_and_counted_by_group_and_unit(self):
        for g in MC.census_groups():
            prefixes = MC.census_prefixes(g)
            expect = {}
            for c, u in self.table.items():
                if any(c.startswith(p) for p in prefixes) and u not in ("KG", "T"):
                    expect[u] = expect.get(u, 0) + 1
            self.assertEqual(MC.CODES["census"][g]["left_out"], dict(sorted(expect.items())), g)
            for c in MC.CODES["census"][g]["codes"]:
                self.assertIn(self.table[c], ("KG", "T"))
        all_left = {u for e in MC.CODES["census"].values() for u in e["left_out"]}
        self.assertTrue({"BBL", "M3"} <= all_left, "barrels and cubic metres are left out of this reading and counted")
        self.assertFalse(all_left & {"KG", "T"})

    def test_one_six_digit_code_can_hold_both_kilograms_and_tonnes(self):
        units = {}
        for c, u in self.table.items():
            units.setdefault(c[:6], set()).add(u)
        mixed = sorted(k for k, v in units.items() if {"KG", "T"} <= v)
        self.assertTrue(mixed, "no six-digit code of the table holds both KG and T")
        k = mixed[0]
        group = next(g for g in MC.census_groups() if any(k.startswith(p) for p in MC.census_prefixes(g)))
        got = {self.table[c] for c in MC.CODES["census"][group]["codes"] if c.startswith(k)}
        self.assertEqual(got, {"KG", "T"}, "both units are read, each by its own factor")

    def test_the_factors_are_kilograms_for_a_kilogram_and_a_thousand_for_a_tonne(self):
        self.assertEqual(MC.UNIT["census"]["kg_per_unit"], {"KG": 1, "T": 1000})
        self.assertEqual(MC.CENSUS_KG, {"KG": 1, "T": 1000})

    def test_a_group_with_a_prefix_that_no_code_starts_with_says_so(self):
        for g, e in MC.CODES["census"].items():
            prefixes = MC.census_prefixes(g)
            expect = [p for p in prefixes if not any(c.startswith(p) for c in self.table)]
            self.assertEqual(e["missing"], expect, g)
            if not e["codes"] and not e["left_out"]:
                self.assertTrue(e["missing"], f"{g}: no code and nothing said")

    def test_a_split_code_is_read_as_its_heading_only_where_the_heading_holds_no_code_outside_the_group(self):
        for g, o in MC.CENSUS_OVERRIDES.items():
            self.assertTrue(o["reason"] and o["codes"], g)
            for h in o["codes"]:
                if len(h) == 4:
                    self.assertTrue(MC.heading_holds_only_the_group(g, h), f"{g}: the heading {h} holds a code outside the group")
                else:
                    self.assertIn(h, HS[g], f"{g}: {h} is neither a heading nor a code of the group")
            headings = [h for h in o["codes"] if len(h) == 4]
            self.assertTrue(headings, f"{g}: an override names a heading")
            covered = {c for c in HS[g] if any(c.startswith(h) for h in headings)}
            self.assertTrue(covered, f"{g}: the heading covers no code of the group")
            self.assertTrue(MC.CODES["census"][g]["codes"], f"{g}: the override gives no code")
            self.assertEqual(MC.CODES["census"][g]["note"], o["reason"])

    def test_the_split_codes_of_the_other_reporter_are_read_the_same_way(self):
        for g, o in MC.OVERRIDES["eurostat"].items():
            if g in MC.CENSUS_OVERRIDES:
                continue
            self.assertEqual(MC.census_prefixes(g), o["codes"], g)

    def test_the_tracked_table_is_the_one_the_reference_meta_names(self):
        self.assertEqual(self.meta["schedule_b"]["codes"], len(self.table))
        self.assertEqual(self.meta["schedule_b"]["sha"], CM.table_sha(self.table))
        self.assertRegex(self.meta["file"], r"^EXDB\d{4}\.ZIP$")
        self.assertTrue(self.meta["last_modified"] and self.meta["read"])

    def test_the_table_is_what_a_concord_file_gives(self):
        text = concord_text({"1005909901": "KG", "1005909902": "T", "2709009901": "BBL", "0101019901": "NO", "1234567890": "KG"})
        got = MC.census_table_from_concord(text.splitlines(True))
        self.assertEqual(got, {"1005909901": "KG", "1005909902": "T", "2709009901": "BBL"})

    def test_the_reporters_published_are_a_choice_of_one_constant(self):
        self.assertIsInstance(MC.PUBLISHED_REPORTERS, tuple)
        self.assertEqual(set(MC.PUBLISHED_REPORTERS), {"eurostat", "census", "comtrade"})
        for s in MC.PUBLISHED_REPORTERS:
            self.assertIn(s, MC.CODES)


class TheCensusLayout(unittest.TestCase):
    def setUp(self):
        self.layout = census_doc()["layout"]

    def text(self, lines):
        return "\r\n".join(lines)

    def test_the_layout_of_the_fixture_gives_the_positions_that_are_read(self):
        pos = CM.check_layout(self.text(self.layout))
        for name, want in CM.READ_FIELDS.items():
            self.assertEqual(pos[name], want)
        self.assertEqual(CM.parse_layout(self.text(self.layout))[1], CM.RECORD_LENGTH)

    def test_a_field_added_before_the_quantity_shifts_it_and_the_file_is_refused(self):
        i = next(k for k, l in enumerate(self.layout) if l.startswith("QTY1_MO"))
        shifted = self.layout[:i] + ["NEWFIELD  C  3  0N"] + self.layout[i:]
        with self.assertRaises(CM.FileRefused) as cm:
            CM.check_layout(self.text(shifted))
        self.assertIn("QTY1_MO", str(cm.exception))

    def test_a_wider_field_before_the_quantity_is_refused(self):
        wider = [l.replace("CARDS_MO  N 15", "CARDS_MO  N 16") for l in self.layout]
        with self.assertRaises(CM.FileRefused):
            CM.check_layout(self.text(wider))

    def test_a_longer_record_is_refused_even_when_the_fields_read_stay_where_they_are(self):
        with self.assertRaises(CM.FileRefused) as cm:
            CM.check_layout(self.text(self.layout + ["EXTRA     N 15  0N"]))
        self.assertIn("record", str(cm.exception))

    def test_a_line_the_reader_does_not_know_is_refused(self):
        with self.assertRaises(CM.FileRefused):
            CM.check_layout(self.text(self.layout + ["this is not a layout line"]))


class TheCensusReader(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="census-test-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.doc = census_doc()
        self.path = os.path.join(self.tmp, "EXDB2501.ZIP")

    def read(self, **kw):
        return CM.read_zip(self.path, kw.pop("month", self.doc["month"]), table=self.doc["table"], **kw)

    def test_the_sums_are_the_ones_worked_out_from_the_rows(self):
        census_zip(self.path)
        res = self.read()
        self.assertEqual(res.sums, hand_sums())
        self.assertEqual(res.rows, len(self.doc["rows"]))

    def test_a_code_with_two_units_is_split_by_unit_and_a_tonne_is_a_thousand_kilograms(self):
        census_zip(self.path)
        res = self.read()
        corn = [r for r in self.doc["rows"] if r["commodity"].startswith("100590")]
        by_unit = {"KG": sum(r["qty_mo"] for r in corn if self.doc["table"][r["commodity"]] == "KG" and r["cty"] == "9991"),
                   "T": sum(r["qty_mo"] for r in corn if self.doc["table"][r["commodity"]] == "T" and r["cty"] == "9991")}
        self.assertTrue(by_unit["KG"] and by_unit["T"])
        self.assertEqual(res.sums[("corn", "9991")], by_unit["KG"] + 1000 * by_unit["T"])

    def test_a_unit_outside_kilograms_and_tonnes_is_counted_and_left_out(self):
        census_zip(self.path)
        res = self.read()
        want = {}
        for r in self.doc["rows"]:
            u = self.doc["table"].get(r["commodity"])
            if u and u not in ("KG", "T"):
                g = next(g for g in MC.census_groups() if any(r["commodity"].startswith(p) for p in MC.census_prefixes(g)))
                want[(g, u)] = want.get((g, u), 0) + 1
        self.assertEqual(res.left_out, want)
        self.assertTrue(want)
        for (g, cty) in res.sums:
            self.assertNotIn(g, {k[0] for k in want})

    def test_a_record_with_no_quantity_is_not_a_figure(self):
        census_zip(self.path)
        res = self.read()
        self.assertEqual(res.zero, sum(1 for r in self.doc["rows"] if r["qty_mo"] == 0 and self.doc["table"].get(r["commodity"]) in ("KG", "T")))
        self.assertGreaterEqual(res.zero, 1)
        self.assertNotIn(("corn", "9993"), res.sums)

    def test_a_row_of_a_code_no_group_asks_for_is_counted_in_the_rows_and_kept_nowhere(self):
        census_zip(self.path)
        res = self.read()
        self.assertGreater(res.rows, res.kept + sum(res.left_out.values()))

    def test_the_year_to_date_field_is_read_when_asked_for(self):
        census_zip(self.path)
        res = self.read(field="yr")
        self.assertEqual(res.sums, hand_sums(month_field="qty_yr"))

    def test_no_value_is_read_into_the_result(self):
        census_zip(self.path)
        res = self.read()
        self.assertEqual(sorted(vars(res)), sorted(["sums", "left_out", "year_sums", "rows", "kept", "zero", "added", "retired", "units", "units_sha", "countries", "seconds",
                                                    "vol", "year_vol", "density", "year_density", "vol_kept", "vol_zero",
                                                    "foreign", "foreign_volume", "year_foreign", "year_foreign_volume", "foreign_records"]))
        census_zip(self.path, rows=[dict(r, qty_mo=r["qty_mo"]) for r in self.doc["rows"]])
        a = self.read().sums
        # the same rows with every other field of the record changed give the same sums: only the quantity is read
        real = fixed_row

        def with_other_fields(r, month, field_value=0):
            return real(r, month, field_value=987654321)
        with mock.patch(f"{__name__}.fixed_row", with_other_fields):
            census_zip(self.path)
        self.assertEqual(self.read().sums, a)

    def test_the_countries_of_the_file_are_returned_as_text(self):
        census_zip(self.path)
        self.assertIn("SYNTHETIC ONE", self.read().countries)

    def test_a_file_that_is_not_a_zip_is_refused(self):
        census_zip(self.path, not_zip=True)
        with self.assertRaises(CM.FileRefused) as cm:
            self.read()
        self.assertIn("not a ZIP", str(cm.exception))

    def test_a_zip_without_the_detail_file_is_refused(self):
        census_zip(self.path, drop=("EXP_DETL.txt",))
        with self.assertRaises(CM.FileRefused) as cm:
            self.read()
        self.assertIn("EXP_DETL.txt", str(cm.exception))

    def test_a_zip_without_a_layout_is_refused(self):
        census_zip(self.path, drop=("DOCUMENTATION/EXP_DETL.STR", "REF/EXP_DETL.STR"))
        with self.assertRaises(CM.FileRefused) as cm:
            self.read()
        self.assertIn("layout", str(cm.exception))

    def test_copies_of_the_layout_that_differ_are_refused(self):
        census_zip(self.path, extra_layout=self.doc["layout"] + ["EXTRA     N 15  0N"])
        with self.assertRaises(CM.FileRefused):
            self.read()

    def test_a_shifted_layout_is_refused_before_a_row_is_read(self):
        i = next(k for k, l in enumerate(self.doc["layout"]) if l.startswith("QTY1_MO"))
        shifted = self.doc["layout"][:i] + ["NEWFIELD  C  3  0N"] + self.doc["layout"][i:]
        census_zip(self.path, layout=shifted)
        with self.assertRaises(CM.FileRefused) as cm:
            self.read()
        self.assertIn("QTY1_MO", str(cm.exception))

    def test_a_record_of_another_length_is_refused(self):
        census_zip(self.path, record_length_delta=1)
        with self.assertRaises(CM.FileRefused):
            self.read()

    def test_rows_of_another_month_are_refused(self):
        census_zip(self.path)
        with self.assertRaises(CM.FileRefused) as cm:
            self.read(month="2025-02")
        self.assertIn("month", str(cm.exception))

    def test_a_changed_unit_table_is_refused(self):
        census_zip(self.path)
        with self.assertRaises(CM.FileRefused) as cm:
            self.read(expected_sha=CM.table_sha(dict(self.doc["table"], **{"1005909901": "T"})))
        self.assertIn("unit table", str(cm.exception))

    def test_a_unit_that_changed_in_the_file_itself_is_refused(self):
        census_zip(self.path, table=dict(self.doc["table"], **{"1005909901": "T"}))
        with self.assertRaises(CM.FileRefused):
            self.read()

    def test_a_new_code_under_a_prefix_of_a_group_is_a_changed_table(self):
        census_zip(self.path, table=dict(self.doc["table"], **{"1001999902": "KG"}))
        with self.assertRaises(CM.FileRefused):
            self.read()

    def test_a_file_with_no_record_is_refused(self):
        census_zip(self.path, rows=[])
        with self.assertRaises(CM.FileRefused):
            self.read()


class Hosted:
    """The three calls of a run, recorded: the robots file and the listing (get_text), a HEAD of each file, a download (writes a ZIP built from the fixture).
    ``fail`` is {(call, address, or None for any address): the error raised, or a list of what the calls get in turn, an error or None for the answer (the
    last of the list is what every later call gets)}."""

    def __init__(self, tmp, robots=None, listing=None, last_modified="Tue, 30 Jun 2026 18:55:11 GMT", build=None, fail=None, build_imports=None):
        self.calls, self.tmp = [], tmp
        self.build_imports = build_imports or (lambda dest, month: import_zip(dest, month=month))
        self.robots = slurp(CENSUS_ROBOTS) if robots is None else robots
        self.listing = slurp(CENSUS_LISTING) if listing is None else listing
        self.last_modified, self.build, self.fail = last_modified, build, fail or {}
        self.active = 0
        self.max_active = 0
        self.zips_seen = []

    def _fail(self, what, url):
        e = self.fail.get((what, url)) or self.fail.get((what, None))
        if isinstance(e, list):
            e = e.pop(0) if len(e) > 1 else e[0]
        if e is not None:
            raise e

    def get_text(self, url, **kw):
        self.calls.append(("get_text", url, kw))
        self._fail("get_text", url)
        if url == CM.ROBOTS:
            if isinstance(self.robots, Exception):
                raise self.robots
            return self.robots
        if url == CM.LISTING:
            return self.listing
        raise AssertionError(url)

    def head(self, url, **kw):
        self.calls.append(("head", url, kw))
        self._fail("head", url)
        return {"Last-Modified": self.last_modified, "Content-Length": "1000"}

    def download(self, url, dest, **kw):
        self.calls.append(("download", url, kw))
        self._fail("download", url)
        self.active += 1
        self.max_active = max(self.max_active, self.active)
        try:
            month = CM.month_of_name(url)
            flow = CM.flow_of_name(url)
            if self.build:
                self.build(dest, month) if flow == "X" else self.build_imports(dest, month)
            else:
                (census_zip if flow == "X" else import_zip)(dest, month=month)
            self.zips_seen.append(dest)
            return os.path.getsize(dest)
        finally:
            self.active -= 1

    def kinds(self):
        return [c[0] for c in self.calls]


class TheCensusRun(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="census-test-")
        self.work = os.path.join(self.tmp, "work")
        os.makedirs(self.work)
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.doc = census_doc()
        self.table = self.doc["table"]
        self.listing_months = CM.listing_months(slurp(CENSUS_LISTING))
        self.free = lambda path: 50 * 1024 ** 3

    def run_live(self, host, cache=None, **kw):
        kw.setdefault("limit", 2)
        return CM.run_live(cache or CM.Cache(), get_text=host.get_text, head=host.head, download=host.download, workdir=self.work, read="2026-12-02",
                           free=self.free, table=self.table, **kw)

    def test_the_listing_gives_the_latest_month_and_a_commented_link_is_not_a_month(self):
        months = CM.listing_months(slurp(CENSUS_LISTING))
        self.assertTrue(months and months == sorted(months))
        text = slurp(CENSUS_LISTING)
        commented = {CM.month_of_name(m) for m in __import__("re").findall(r"<!--.*?-->", text, flags=__import__("re").S)}
        self.assertTrue(commented, "the fixture holds links inside comments")
        self.assertFalse(commented & set(months))
        self.assertEqual(CM.listing_months("<a href=\"x/EXDB2503.ZIP\">"), ["2025-03"])

    def test_the_requests_are_the_robots_file_the_listing_a_head_for_each_month_of_the_window_then_the_downloads(self):
        host = Hosted(self.tmp)
        out = self.run_live(host)
        w = CM.window(self.listing_months[-1])
        self.assertEqual(w[0], CM.WINDOW_FROM)
        self.assertEqual(host.kinds(), ["get_text", "get_text"] + ["head"] * len(w) + ["download"] * 2)
        self.assertEqual([c[1] for c in host.calls[:2]], [CM.ROBOTS, CM.LISTING])
        self.assertEqual([c[1] for c in host.calls if c[0] == "head"], [CM.file_url(m) for m in w])
        self.assertEqual([r["what"] for r in out["requests"]][:2], ["GET robots", "GET listing"])

    def test_every_request_passes_a_pause_of_at_least_three_seconds_and_two_attempts(self):
        host = Hosted(self.tmp)
        self.run_live(host)
        for kind, url, kw in host.calls:
            self.assertGreaterEqual(kw["min_interval"], 3.0, (kind, url))
            self.assertEqual(kw["attempts"], 2, (kind, url))
        for kind, url, kw in host.calls:
            if kind == "download":
                self.assertEqual(kw["kind"], "zip")
                self.assertTrue(kw["resume"])

    def test_the_downloads_are_one_at_a_time_the_cache_lacks_first_oldest_first(self):
        host = Hosted(self.tmp)
        out = self.run_live(host, limit=3)
        self.assertEqual(host.max_active, 1)
        asked = [CM.month_of_name(c[1]) for c in host.calls if c[0] == "download"]
        self.assertEqual(asked, CM.window(self.listing_months[-1])[:3])
        self.assertEqual([o["month"] for o in out["outcomes"]], asked)

    def test_a_file_that_changed_is_read_again_newest_first_after_the_files_the_cache_lacks(self):
        w = CM.window(self.listing_months[-1])
        cache = CM.Cache()
        for k, m in enumerate(w):
            if k == 5:
                continue   # the one file the cache lacks
            stale = k < 4
            cache.meta["files"][CM.file_name(m)] = {"last_modified": "Mon, 01 Jan 2026 00:00:00 GMT" if stale else "Tue, 30 Jun 2026 18:55:11 GMT", "rows": 1,
                                                    "units_sha": CM.table_sha(self.table)}
        host = Hosted(self.tmp)
        self.run_live(host, cache=cache, limit=3)
        asked = [CM.month_of_name(c[1]) for c in host.calls if c[0] == "download"]
        self.assertEqual(asked, [w[5], w[3], w[2]], "the lacking file first, then the changed ones, newest first; a current file is not asked for")

    def test_a_file_whose_last_modified_is_the_recorded_one_is_not_asked_for(self):
        w = CM.window(self.listing_months[-1])
        cache = CM.Cache()
        for m in w:
            cache.meta["files"][CM.file_name(m)] = {"last_modified": "Tue, 30 Jun 2026 18:55:11 GMT", "rows": 1, "units_sha": CM.table_sha(self.table), "domestic": True}
        host = Hosted(self.tmp)
        out = self.run_live(host, cache=cache, limit=5)
        self.assertEqual([k for k in host.kinds() if k == "download"], [])
        self.assertEqual(out["outcomes"], [])

    def test_only_one_month_is_downloaded_when_asked(self):
        host = Hosted(self.tmp)
        self.run_live(host, only="2025-03", limit=5)
        self.assertEqual([CM.month_of_name(c[1]) for c in host.calls if c[0] == "download"], ["2025-03"])

    def test_a_file_that_is_read_enters_the_cache_with_its_last_modified_its_rows_and_its_unit_table(self):
        host = Hosted(self.tmp)
        cache = CM.Cache()
        out = self.run_live(host, cache=cache, limit=1)
        m = CM.WINDOW_FROM
        info = cache.meta["files"][CM.file_name(m)]
        self.assertEqual(info["last_modified"], host.last_modified)
        self.assertEqual(info["rows"], len(self.doc["rows"]))
        self.assertEqual(info["units_sha"], CM.table_sha(self.table))
        self.assertEqual(info["read"], "2026-12-02")
        self.assertEqual({(g, c): kg for (mm, g, c), kg in cache.rows.items() if mm == m}, hand_sums())
        self.assertEqual(out["outcomes"][0]["status"], "read")

    def test_a_zip_is_deleted_after_it_was_read(self):
        host = Hosted(self.tmp)
        seen = []
        real = CM.read_zip

        def spy(path, *a, **k):
            seen.append(os.path.exists(path))
            return real(path, *a, **k)

        with mock.patch.object(CM, "read_zip", spy):
            self.run_live(host, limit=3)
        self.assertEqual(seen, [True, True, True], "the file was on disk while it was read")
        self.assertEqual(os.listdir(self.work), [], "no ZIP is left behind")
        self.assertTrue(host.zips_seen)
        for p in host.zips_seen:
            self.assertFalse(os.path.exists(p))

    def test_a_zip_that_is_refused_is_deleted_too_and_keeps_the_rows_the_cache_had(self):
        host = Hosted(self.tmp, build=lambda dest, month: census_zip(dest, month=month, not_zip=True))
        cache = CM.Cache({("2025-01", "corn", "9991"): 5})
        cache.meta["files"][CM.file_name("2025-01")] = {"last_modified": "old", "rows": 20, "units_sha": CM.table_sha(self.table)}
        out = self.run_live(host, cache=cache, limit=1)
        self.assertEqual(out["outcomes"][0]["status"], "refused")
        self.assertEqual(cache.rows, {("2025-01", "corn", "9991"): 5})
        self.assertEqual(cache.meta["files"][CM.file_name("2025-01")]["last_modified"], "old")
        self.assertEqual(os.listdir(self.work), [])

    def test_a_file_with_under_half_the_rows_of_the_previous_month_is_refused_and_keeps_its_rows(self):
        cache = CM.Cache({("2025-02", "corn", "9991"): 7})
        cache.meta["files"][CM.file_name("2025-01")] = {"last_modified": "x", "rows": 5 * len(self.doc["rows"]), "units_sha": CM.table_sha(self.table)}
        cache.meta["files"][CM.file_name("2025-02")] = {"last_modified": "older", "rows": 1, "units_sha": CM.table_sha(self.table)}
        host = Hosted(self.tmp)
        out = self.run_live(host, cache=cache, only="2025-02", limit=1)
        self.assertEqual(out["outcomes"][0]["status"], "refused")
        self.assertIn("previous month", out["outcomes"][0]["why"])
        self.assertIn("50%", out["outcomes"][0]["why"])
        self.assertEqual(cache.rows, {("2025-02", "corn", "9991"): 7})
        self.assertEqual(cache.meta["files"][CM.file_name("2025-02")]["last_modified"], "older")

    def test_a_file_whose_unit_table_is_not_the_previous_ones_is_refused(self):
        cache = CM.Cache()
        cache.meta["files"][CM.file_name("2025-01")] = {"last_modified": "x", "rows": 1, "units_sha": "0" * 16}
        host = Hosted(self.tmp)
        out = self.run_live(host, cache=cache, only="2025-02", limit=1)
        self.assertEqual(out["outcomes"][0]["status"], "refused")
        self.assertIn("unit table", out["outcomes"][0]["why"])
        self.assertEqual(cache.rows, {})

    def test_the_other_files_are_read_when_one_is_refused(self):
        def build(dest, month):
            census_zip(dest, month=month, not_zip=(month == "2025-02"))
        host = Hosted(self.tmp, build=build)
        cache = CM.Cache()
        out = self.run_live(host, cache=cache, limit=3)
        self.assertEqual([o["status"] for o in out["outcomes"]], ["read", "refused", "read"])
        self.assertEqual({k[0] for k in cache.rows}, {"2025-01", "2025-03"})

    def test_three_files_in_a_row_that_are_refused_stop_the_host(self):
        host = Hosted(self.tmp, build=lambda dest, month: census_zip(dest, month=month, not_zip=True))
        with self.assertRaises(CM.HostStopped) as cm:
            self.run_live(host, limit=6)
        self.assertEqual(len([c for c in host.calls if c[0] == "download"]), CM.STOP_AFTER)
        self.assertEqual(len(cm.exception.outcomes), CM.STOP_AFTER)
        self.assertEqual(os.listdir(self.work), [])

    def test_the_disk_is_checked_before_each_file_and_a_full_disk_asks_for_nothing(self):
        host = Hosted(self.tmp)
        self.free = lambda path: CM.MIN_FREE_BYTES - 1
        with self.assertRaises(CM.HostStopped):
            self.run_live(host, limit=6)
        self.assertEqual([c for c in host.calls if c[0] == "download"], [])
        host2 = Hosted(self.tmp)
        out = self.run_live(host2, limit=0)
        self.assertEqual(out["outcomes"], [])
        with self.assertRaises(CM.DiskLow):
            CM.check_disk(self.work, free=lambda p: 1)
        self.assertEqual(CM.check_disk(self.work, minimum=5, free=lambda p: 10), 10)

    def test_the_disk_minimum_is_three_gigabytes(self):
        self.assertEqual(CM.MIN_FREE_BYTES, 3 * 1024 ** 3)

    def test_the_working_folder_is_never_inside_the_repository(self):
        with self.assertRaises(ValueError):
            CM.run_live(CM.Cache(), get_text=Hosted(self.tmp).get_text, head=Hosted(self.tmp).head, download=Hosted(self.tmp).download,
                        workdir=os.path.join(ROOT, "pipeline", "cache"), free=self.free, table=self.table)

    def test_the_default_working_folder_is_a_temporary_one_removed_after_the_run(self):
        host = Hosted(self.tmp)
        # the folder that the run makes itself is the one looked at: other processes of the machine make folders of the same name in the same place
        made = []
        real = tempfile.mkdtemp

        def recording(*args, **kwargs):
            made.append(real(*args, **kwargs))
            return made[-1]
        with mock.patch.object(tempfile, "mkdtemp", recording):
            CM.run_live(CM.Cache(), get_text=host.get_text, head=host.head, download=host.download, free=self.free, table=self.table, limit=1, read="2026-12-02")
        self.assertTrue(host.zips_seen)
        self.assertTrue(all(not os.path.exists(p) for p in host.zips_seen))
        self.assertEqual(len(made), 1, "one working folder, made by the run")
        self.assertTrue(os.path.basename(made[0]).startswith("census-"))
        self.assertFalse(os.path.exists(made[0]), "the working folder is gone after the run")
        self.assertFalse(os.path.realpath(made[0]).startswith(ROOT + os.sep), "the working folder lay outside the repository")

    # ----- robots
    def test_the_saved_robots_file_allows_every_planned_request(self):
        rules = CM.robots_rules(lambda url, **k: slurp(CENSUS_ROBOTS))
        for url in [CM.LISTING] + [CM.file_url(m) for m in CM.window(self.listing_months[-1])]:
            self.assertTrue(CM.allowed(rules, url), url)

    def test_a_disallowed_path_is_not_requested(self):
        host = Hosted(self.tmp, robots="User-agent: *\nDisallow: /trade/downloads/\n")
        with self.assertRaises(CM.HostStopped):
            self.run_live(host)
        self.assertEqual([c[0] for c in host.calls], ["get_text", "get_text", "head"][:len(host.calls)])
        self.assertEqual([c for c in host.calls if c[0] in ("head", "download")], [])

    def test_a_disallowed_listing_is_not_requested(self):
        host = Hosted(self.tmp, robots="User-agent: *\nDisallow: /foreign-trade/\n")
        with self.assertRaises(CM.HostStopped):
            self.run_live(host)
        self.assertEqual([c[1] for c in host.calls], [CM.ROBOTS])

    def test_an_answer_to_the_robots_file_other_than_200_or_404_stops_the_host(self):
        for status in ("HTTP 403 for www.census.gov/robots.txt", "HTTP 410", "HTTP 500", "timeout"):
            host = Hosted(self.tmp, robots=fetch.FetchError(status))
            with self.assertRaises(CM.HostStopped, msg=status):
                self.run_live(host)
            self.assertEqual([c[1] for c in host.calls], [CM.ROBOTS], status)

    def test_a_web_page_in_place_of_the_robots_file_stops_the_host(self):
        host = Hosted(self.tmp, robots="<html><head><title>Request Rejected</title></head></html>")
        with self.assertRaises(CM.HostStopped):
            self.run_live(host)
        self.assertEqual([c[1] for c in host.calls], [CM.ROBOTS])

    def test_a_host_without_a_robots_file_is_asked(self):
        host = Hosted(self.tmp, robots=fetch.FetchError("HTTP 404 for www.census.gov/robots.txt"))
        out = self.run_live(host, limit=1)
        self.assertEqual(out["outcomes"][0]["status"], "read")

    # ----- refusals
    def test_an_answer_of_403_or_429_stops_the_host_at_once(self):
        for status in ("HTTP 403 for www.census.gov/trade", "HTTP 429 after 2 attempts (www.census.gov)"):
            host = Hosted(self.tmp, fail={("head", CM.file_url("2025-02")): fetch.FetchError(status)})
            with self.assertRaises(CM.HostStopped):
                self.run_live(host)
            self.assertEqual(len([c for c in host.calls if c[0] == "head"]), 2, status)
            self.assertEqual([c for c in host.calls if c[0] == "download"], [])
            host = Hosted(self.tmp, fail={("download", CM.file_url("2025-01")): fetch.FetchError(status)})
            with self.assertRaises(CM.HostStopped):
                self.run_live(host, limit=4)
            self.assertEqual(len([c for c in host.calls if c[0] == "download"]), 1, status)

    def test_three_heads_in_a_row_that_fail_stop_the_host(self):
        host = Hosted(self.tmp, fail={("head", None): fetch.FetchError("HTTP 500 after 2 attempts")})
        with self.assertRaises(CM.HostStopped):
            self.run_live(host)
        self.assertEqual(len([c for c in host.calls if c[0] == "head"]), CM.STOP_AFTER)

    # ----- a file that is not found (the host answers 404 and 200 in turn for a file it has)
    NOT_FOUND = fetch.FetchError("HTTP 404 for www.census.gov/trade/downloads/file")
    BROKEN = fetch.FetchError("HTTP 500 after 2 attempts (www.census.gov)")

    def held(self, lacking=0):
        """(cache, the months of the window): the cache holds the file of each month but the first ``lacking``, in the posting that the mock host serves, with a
        row of its own."""
        w = CM.window(self.listing_months[-1])
        cache = CM.Cache()
        for k, m in enumerate(w):
            if k >= lacking:
                cache.rows[(m, "corn", "9991")] = 1000 + k
                cache.meta["files"][CM.file_name(m)] = {"last_modified": "Tue, 30 Jun 2026 18:55:11 GMT", "rows": 1, "units_sha": CM.table_sha(self.table), "domestic": True}
        return cache, w

    def failing(self, answers, what="head"):
        """The ``fail`` of a host: {month: the error, or what the requests for its file get in turn}."""
        return {(what, CM.file_url(m)): e for m, e in answers.items()}

    def asked(self, host, what="head"):
        return [CM.month_of_name(c[1]) for c in host.calls if c[0] == what]

    def ends(self, outcomes):
        return [(o["month"], o["status"]) for o in outcomes]

    def test_a_file_whose_head_answers_404_then_200_is_read_in_the_same_run(self):
        cache, w = self.held()
        new = w[-1]   # the file of the new month: the listing page names it, the cache does not hold it
        del cache.rows[(new, "corn", "9991")], cache.meta["files"][CM.file_name(new)]
        host = Hosted(self.tmp, fail=self.failing({w[1]: [self.NOT_FOUND, None], new: [self.NOT_FOUND, None]}))
        out = self.run_live(host, cache=cache)
        self.assertEqual(self.asked(host), w + [new, w[1]], "once more after the HEADs of all the files, the newest month first")
        self.assertEqual(host.kinds()[-3:], ["head", "head", "download"], "and before the downloads")
        self.assertEqual(self.ends(out["outcomes"]), [(new, "read")], "the new file is read, the other one is the file that the cache holds")
        self.assertEqual({(g, c): kg for (m, g, c), kg in cache.rows.items() if m == new}, hand_sums())
        self.assertEqual(sorted(out["statuses"]), w, "every file has its status")
        self.assertEqual(CM.asked_twice(out["requests"]), 2)
        self.assertEqual([(r["what"], r["status"]) for r in out["requests"] if r.get("again")], [("HEAD", 200)] * 2)

    def test_a_download_that_answers_404_then_200_is_read_after_the_other_downloads(self):
        cache, w = self.held(lacking=4)
        host = Hosted(self.tmp, fail=self.failing({w[0]: [self.NOT_FOUND, None]}, "download"))
        out = self.run_live(host, cache=cache, limit=3)
        self.assertEqual(self.asked(host, "download"), w[:3] + w[:1], "the second request is not a fourth file")
        self.assertEqual(sorted(self.ends(out["outcomes"])), [(m, "read") for m in w[:3]], "one outcome for each file")
        self.assertEqual({(g, c): kg for (m, g, c), kg in cache.rows.items() if m == w[0]}, hand_sums())
        self.assertEqual(os.listdir(self.work), [])
        self.assertEqual(CM.asked_twice(out["requests"]), 1)
        self.assertEqual(len(out["requests"]), len(host.calls), "the request that failed is in the list too")

    def test_a_file_whose_head_answers_404_twice_is_recorded_and_keeps_its_figures(self):
        cache, w = self.held()
        cache.meta["stale"] = [CM.file_name(w[2])]
        before = CM.cache_bytes(cache)
        host = Hosted(self.tmp, fail=self.failing({w[2]: self.NOT_FOUND}))
        out = self.run_live(host, cache=cache)
        self.assertEqual(self.asked(host), w + [w[2]], "asked for twice, and no more")
        self.assertEqual(self.ends(out["outcomes"]), [(w[2], "head failed")])
        self.assertIn("HTTP 404", out["outcomes"][0]["why"])
        self.assertEqual(CM.cache_bytes(cache), before, "its figures, its posting and its mark `stale` are the ones there were")

    def test_a_download_that_answers_404_twice_is_recorded_and_keeps_its_figures(self):
        cache, w = self.held()
        old = "Mon, 01 Jan 2026 00:00:00 GMT"
        for m in w[:2]:   # two files that the Bureau has posted again
            cache.meta["files"][CM.file_name(m)]["last_modified"] = old
        host = Hosted(self.tmp, fail=self.failing({w[1]: self.NOT_FOUND}, "download"))
        out = self.run_live(host, cache=cache)
        self.assertEqual(self.asked(host, "download"), [w[1], w[0], w[1]])
        self.assertEqual(self.ends(out["outcomes"]), [(w[1], "refused"), (w[0], "read")])
        self.assertIn("HTTP 404", out["outcomes"][0]["why"])
        self.assertEqual({k: v for k, v in cache.rows.items() if k[0] == w[1]}, {(w[1], "corn", "9991"): 1001})
        self.assertEqual(cache.meta["files"][CM.file_name(w[1])]["last_modified"], old)
        self.assertEqual(cache.meta["stale"], [CM.file_name(w[1])], "the next run asks for it")

    def test_a_404_in_a_row_does_not_end_the_run_however_many_there_are(self):
        n = CM.STOP_AFTER + 3
        for second, left in ((None, 0), (self.NOT_FOUND, n)):   # the second requests answer, or they get a 404 as the first ones did
            cache, w = self.held()
            host = Hosted(self.tmp, fail=self.failing({m: [self.NOT_FOUND, second] for m in w[:n]}))
            out = self.run_live(host, cache=cache)
            self.assertEqual(self.asked(host), w + w[:n][::-1])
            self.assertEqual(self.ends(out["outcomes"]), [(m, "head failed") for m in w[:left]])
        cache, w = self.held(lacking=n)
        host = Hosted(self.tmp, fail=self.failing({m: self.NOT_FOUND for m in w[:n - 1]}, "download"))
        out = self.run_live(host, cache=cache, limit=n)
        self.assertEqual(self.asked(host, "download"), w[:n] + w[:n - 1][::-1])
        self.assertEqual(self.ends(out["outcomes"]), [(m, "refused") for m in w[:n - 1]] + [(w[n - 1], "read")])

    def test_a_host_that_answers_404_for_every_file_is_asked_no_more_than_the_plan_says(self):
        cache, w = self.held()
        before = CM.cache_bytes(cache)
        host = Hosted(self.tmp, fail={("head", None): self.NOT_FOUND})
        out = self.run_live(host, cache=cache)
        self.assertEqual(self.asked(host), w + w[::-1][:CM.MAX_SECOND_REQUESTS])
        self.assertEqual(self.asked(host, "download"), [], "no file is downloaded without a HEAD that answered")
        self.assertEqual(self.ends(out["outcomes"]), [(m, "head failed") for m in w], "every file is recorded")
        self.assertEqual({k: v for k, v in cache.meta.items() if k != "stale"}, {k: v for k, v in json.loads(before[1]).items() if k != "stale"})
        self.assertEqual(CM.cache_bytes(cache)[0], before[0], "and keeps its figures")
        self.assertLessEqual(len(host.calls), CM.plan_request_count(w[-1], [], limit=2))

    def test_the_second_requests_of_a_pass_are_limited_and_the_newest_months_come_first(self):
        cache, w = self.held()
        lost = w[::2]
        self.assertGreater(len(lost), CM.MAX_SECOND_REQUESTS)
        host = Hosted(self.tmp, fail=self.failing({m: [self.NOT_FOUND, None] for m in lost}))
        out = self.run_live(host, cache=cache)
        self.assertEqual(self.asked(host), w + lost[::-1][:CM.MAX_SECOND_REQUESTS])
        over = lost[:-CM.MAX_SECOND_REQUESTS]
        self.assertEqual(self.ends(out["outcomes"]), [(m, "head failed") for m in over], "a file over the limit is recorded after its one request")
        self.assertEqual(CM.asked_twice(out["requests"]), CM.MAX_SECOND_REQUESTS)
        # the downloads have their own: the HEADs that failed do not use them up
        with mock.patch.object(CM, "MAX_SECOND_REQUESTS", 1):
            cache, w = self.held(lacking=3)
            host = Hosted(self.tmp, fail={**self.failing({m: [self.NOT_FOUND, None] for m in w[4:6]}), **self.failing({m: [self.NOT_FOUND, None] for m in w[:2]}, "download")})
            out = self.run_live(host, cache=cache, limit=3)
        self.assertEqual((self.asked(host), self.asked(host, "download")), (w + [w[5]], w[:3] + [w[1]]))
        self.assertEqual(sorted(self.ends(out["outcomes"])), [(w[0], "refused"), (w[1], "read"), (w[2], "read"), (w[4], "head failed")])

    def test_three_other_failures_in_a_row_still_stop_the_host_with_or_without_a_404_between_them(self):
        cache, w = self.held()
        host = Hosted(self.tmp, fail={("head", None): [self.BROKEN, self.NOT_FOUND, self.BROKEN, self.NOT_FOUND, self.BROKEN, None]})
        with self.assertRaises(CM.HostStopped) as cm:
            self.run_live(host, cache=cache)
        self.assertEqual(self.asked(host), w[:5], "the third failure stops the host: a 404 does not count and does not start the count again")
        self.assertEqual([o["month"] for o in cm.exception.outcomes], w[:5], "the files that waited for their second request are recorded")
        # a second request that fails in another way counts as every such failure does
        cache, w = self.held()
        host = Hosted(self.tmp, fail=self.failing({m: [self.NOT_FOUND, self.BROKEN] for m in w[:5]}))
        with self.assertRaises(CM.HostStopped) as cm:
            self.run_live(host, cache=cache)
        self.assertEqual(self.asked(host), w + [w[4], w[3], w[2]])
        self.assertEqual([(o["month"], o["why"][:8]) for o in cm.exception.outcomes], [(m, "HTTP 404") for m in w[:2]] + [(m, "HTTP 500") for m in w[2:5]])

    def test_an_answer_of_403_or_429_stops_the_host_on_a_second_request_too_and_is_never_asked_again(self):
        for status in ("HTTP 403 for www.census.gov/trade", "HTTP 429 after 2 attempts (www.census.gov)"):
            refused = fetch.FetchError(status)
            cache, w = self.held()
            host = Hosted(self.tmp, fail=self.failing({w[0]: self.NOT_FOUND, w[1]: [refused, None]}))
            with self.assertRaises(CM.HostStopped) as cm:
                self.run_live(host, cache=cache)
            self.assertEqual(self.asked(host), w[:2], "nothing after the refusal, not even the file that waits for its second request")
            self.assertEqual(self.ends(cm.exception.outcomes), [(w[0], "head failed")])
            cache, w = self.held()
            host = Hosted(self.tmp, fail=self.failing({w[0]: self.NOT_FOUND, w[1]: [self.NOT_FOUND, refused, None]}))
            with self.assertRaises(CM.HostStopped) as cm:
                self.run_live(host, cache=cache)
            self.assertIn("refused the client", str(cm.exception))
            self.assertEqual(self.asked(host), w + [w[1]], status)
            self.assertEqual(self.ends(cm.exception.outcomes), [(w[0], "head failed"), (w[1], "head failed")])
            cache, w = self.held(lacking=3)
            host = Hosted(self.tmp, fail=self.failing({w[0]: self.NOT_FOUND, w[1]: [self.NOT_FOUND, refused, None]}, "download"))
            with self.assertRaises(CM.HostStopped) as cm:
                self.run_live(host, cache=cache, limit=3)
            self.assertEqual(self.asked(host, "download"), w[:3] + [w[1]], status)
            self.assertEqual(self.ends(cm.exception.outcomes), [(w[0], "refused"), (w[1], "refused"), (w[2], "read")])

    def test_a_429_that_names_a_delay_stops_the_host_like_any_other(self):
        """fetch.download words such a refusal by the wait that it names, not by its status: the words are taken from the helper itself."""
        def refusal(delay, seen):
            with self.assertRaises(fetch.FetchError) as cm:
                fetch._quota_floor(delay, seen, "download")
            self.assertFalse(str(cm.exception).startswith("HTTP"), str(cm.exception))
            return cm.exception
        for refused in (refusal(3600.0, False), refusal(60.0, True)):
            host = Hosted(self.tmp, fail={("download", CM.file_url("2025-01")): refused})
            with self.assertRaises(CM.HostStopped) as cm:
                self.run_live(host, limit=4)
            self.assertIn("refused the client", str(cm.exception))
            self.assertEqual(len([c for c in host.calls if c[0] == "download"]), 1, str(refused))
            cache, w = self.held(lacking=3)
            host = Hosted(self.tmp, fail=self.failing({w[0]: self.NOT_FOUND, w[1]: [self.NOT_FOUND, refused, None]}, "download"))
            with self.assertRaises(CM.HostStopped):
                self.run_live(host, cache=cache, limit=3)
            self.assertEqual(self.asked(host, "download"), w[:3] + [w[1]], "a second request that is refused in this way ends the run too")

    def test_a_failure_that_follows_a_429_waited_out_does_not_stop_the_host(self):
        """fetch.head waits the delay that a 429 names and asks once more; the error keeps the delay when the second answer is another failure. The errors are made
        by the helper itself."""
        def last(*answers):
            session = mock.Mock()
            session.request.side_effect = [a if isinstance(a, Exception) else mock.Mock(status_code=a[0], headers=a[1], text="") for a in answers]
            with mock.patch.object(fetch, "_sess", return_value=session), mock.patch.object(fetch, "_pause"), mock.patch.object(fetch, "_sleep_backoff"):
                with self.assertRaises(fetch.FetchError) as cm:
                    fetch.head(CM.file_url("2025-01"), attempts=len(answers), min_interval=CM.MIN_INTERVAL)
            return cm.exception
        w, wait = CM.window(self.listing_months[-1]), (429, {"Retry-After": "60"})
        for second in ((503, {}), fetch.requests.ReadTimeout("late")):
            e = last(wait, second)
            self.assertEqual(e.retry_after, 60.0)
            self.assertFalse(CM.is_refusal(e), str(e))
            host = Hosted(self.tmp, fail={("head", CM.file_url(w[1])): e})
            out = self.run_live(host, limit=0)
            self.assertEqual(self.asked(host), w, str(e))
            self.assertEqual(self.ends(out["outcomes"]), [(w[1], "head failed")])
        for refused in (last(wait, wait), last(wait, (403, {})), last((429, {"Retry-After": "3600"}))):
            self.assertTrue(CM.is_refusal(refused), str(refused))

    def test_a_404_for_a_file_that_is_neither_named_nor_read_before_counts_as_any_other_failure(self):
        w, named = CM.window(self.listing_months[-1]), self.listing_months
        self.assertFalse(set(w[:CM.STOP_AFTER]) & set(named), "the page of the fixture names the files of the last year only")
        host = Hosted(self.tmp, fail={("head", None): self.NOT_FOUND})
        with self.assertRaises(CM.HostStopped):
            self.run_live(host)   # an empty cache
        self.assertEqual(self.asked(host), w[:CM.STOP_AFTER])
        host = Hosted(self.tmp, fail=self.failing({w[0]: [self.NOT_FOUND, None], named[0]: [self.NOT_FOUND, None]}))
        out = self.run_live(host, limit=0)
        self.assertEqual(self.asked(host), w + named[:1], "the file that the page names is asked for once more, the other one is not")
        self.assertEqual(self.ends(out["outcomes"]), [(w[0], "head failed")])

    def test_a_second_request_has_the_pause_the_attempts_and_the_robots_check_of_a_first_one(self):
        cache, w = self.held(lacking=2)
        host = Hosted(self.tmp, fail={**self.failing({w[4]: self.NOT_FOUND}), **self.failing({w[0]: self.NOT_FOUND}, "download")})
        checked = []
        with mock.patch.object(CM, "allowed", side_effect=lambda rules, url: checked.append(url) or True):
            self.run_live(host, cache=cache)
        for what, m in (("head", w[4]), ("download", w[0])):
            first, second = [kw for kind, u, kw in host.calls if (kind, u) == (what, CM.file_url(m))]
            self.assertEqual(first, second, what)
            self.assertGreaterEqual(second["min_interval"], 3.0)
            self.assertEqual(second["attempts"], 2)
        self.assertEqual(checked.count(CM.file_url(w[4])), 2, "the rules of the robots file are looked at before each request")
        self.assertEqual(host.max_active, 1)

    def test_a_file_that_waits_for_its_second_request_when_the_time_is_up_is_recorded(self):
        cache, w = self.held()
        host = Hosted(self.tmp, fail=self.failing({w[1]: self.NOT_FOUND}))
        with self.assertRaises(CM.HostStopped) as cm:
            self.run_live(host, cache=cache, clock=lambda: len(host.calls), stop_at=2 + len(w))   # time for the first requests, none for the second one
        self.assertIn("the time given to the reading is up", str(cm.exception))
        self.assertEqual(self.asked(host), w)
        self.assertEqual(self.ends(cm.exception.outcomes), [(w[1], "head failed")])

    def test_a_listing_with_no_file_stops_the_host(self):
        host = Hosted(self.tmp, listing="<html>no file here</html>")
        with self.assertRaises(CM.HostStopped):
            self.run_live(host)
        self.assertEqual(len(host.calls), 2)

    # ----- the plan
    def test_the_dry_run_prints_the_plan_and_asks_for_nothing(self):
        latest = self.listing_months[-1]
        boom = mock.Mock(side_effect=AssertionError("no request in a dry run"))
        out = io.StringIO()
        with mock.patch.object(fetch, "get_text", boom), mock.patch.object(fetch, "head", boom), mock.patch.object(fetch, "download", boom), mock.patch.object(fetch, "request", boom):
            with mock.patch("sys.stdout", out):
                self.assertEqual(CM.main(["--dry-run", "--latest", latest]), 0)
        text = out.getvalue()
        n = len(CM.plan_months(latest, MC.census_base_years()))
        self.assertIn(CM.ROBOTS, text)
        self.assertIn(CM.LISTING, text)
        self.assertIn(f"{n} HEAD", text)
        self.assertIn(f"at most {CM.MAX_SECOND_REQUESTS + CM.MAX_DOWNLOADS} second requests", text, "each download can be made twice, and so can as many HEADs as the limit says")
        self.assertIn(f"at most {2 + n + CM.MAX_DOWNLOADS + CM.MAX_SECOND_REQUESTS + CM.MAX_DOWNLOADS} requests", text)
        self.assertIn(f"{CM.MIN_INTERVAL:g} s", text)

    def test_the_plan_names_the_files_of_the_window(self):
        w = CM.window("2026-09")
        self.assertEqual(w[0], "2025-01")
        self.assertEqual(len(w), 21)
        self.assertEqual(CM.file_url("2025-01"), "https://www.census.gov/trade/downloads/2025/Merch/ex_m/EXDB2501.ZIP")
        self.assertEqual(CM.file_url("2026-09"), "https://www.census.gov/trade/downloads/2026/Merch/ex_m/EXDB2609.ZIP")
        self.assertEqual(CM.month_of_name("EXDB2609.ZIP"), "2026-09")


class TheCensusCache(unittest.TestCase):
    def cache(self):
        c = CM.Cache()
        c.replace("2025-02", {("wheat", "9991"): 5000, ("corn", "9992"): 7}, {"last_modified": "b", "rows": 3, "units_sha": "s"})
        c.replace("2025-01", {("corn", "9991"): 11000}, {"last_modified": "a", "rows": 2, "units_sha": "s"})
        return c

    def test_the_same_rows_give_the_same_bytes_and_no_time_stamp(self):
        a = CM.cache_bytes(self.cache())
        time.sleep(1.1)
        b = CM.cache_bytes(self.cache())
        self.assertEqual(a, b)
        self.assertEqual(a[0][4:8], b"\x00\x00\x00\x00", "the gzip header holds no time stamp")
        text = gzip.decompress(a[0]).decode()
        self.assertEqual(text.splitlines()[0], "m,f,group,cty,kg,vol,unit,code")
        self.assertEqual(text.splitlines()[1:], sorted(text.splitlines()[1:]))
        self.assertEqual(CM.FIELDS, ["m", "f", "group", "cty", "kg", "vol", "unit", "code"])

    def test_the_cache_reads_back_what_was_written(self):
        tmp = tempfile.mkdtemp(prefix="census-test-")
        self.addCleanup(shutil.rmtree, tmp, True)
        p, q = os.path.join(tmp, "c.csv.gz"), os.path.join(tmp, "m.json")
        c = self.cache()
        CM.write_cache(c, p, q)
        back = CM.read_cache(p, q)
        self.assertEqual(back.rows, c.rows)
        self.assertEqual(back.meta, c.meta)
        before = os.path.getmtime(p)
        time.sleep(0.05)
        CM.write_cache(back, p, q)
        self.assertEqual(os.path.getmtime(p), before, "an unchanged cache is not written again")

    def test_a_write_that_is_stopped_leaves_each_file_whole_and_no_temporary_file(self):
        tmp = tempfile.mkdtemp(prefix="census-test-")
        self.addCleanup(shutil.rmtree, tmp, True)
        p, q = os.path.join(tmp, "c.csv.gz"), os.path.join(tmp, "m.json")
        c = self.cache()
        CM.write_cache(c, p, q)
        self.assertEqual(sorted(os.listdir(tmp)), ["c.csv.gz", "m.json"], "no temporary file is left after a write")
        old = (bytes_of(p), bytes_of(q))
        c.replace("2025-03", {("corn", "9991"): 3}, {"last_modified": "c", "rows": 2, "units_sha": "s"})
        real, calls = os.replace, []

        def stopped(src, dst):
            calls.append(dst)
            if len(calls) == 2:   # the stop comes between the replacement of the rows and that of the meta
                raise KeyboardInterrupt
            return real(src, dst)

        with mock.patch.object(os, "replace", side_effect=stopped):
            with self.assertRaises(KeyboardInterrupt):
                CM.write_cache(c, p, q)
        self.assertEqual(calls, [p, q], "the rows first, the meta last")
        self.assertEqual(bytes_of(q), old[1], "the meta is whole and is the one before")
        self.assertEqual(CM.read_cache(p, q).months(), ["2025-01", "2025-02", "2025-03"], "the rows are whole and are the new ones: the file reads back")

    def test_a_file_read_again_replaces_its_month_and_no_other(self):
        c = self.cache()
        c.replace("2025-01", {("wheat", "9994"): 1}, {"last_modified": "a2", "rows": 9, "units_sha": "s"})
        self.assertEqual({k for k in c.rows if k[0] == "2025-01"}, {("2025-01", "wheat", "9994")})
        self.assertEqual({k for k in c.rows if k[0] == "2025-02"}, {("2025-02", "wheat", "9991"), ("2025-02", "corn", "9992")})
        self.assertEqual(c.previous("2025-02")["last_modified"], "a2")
        self.assertIsNone(c.previous("2025-01"))

    def test_the_cache_holds_no_value_column(self):
        for rel in ("pipeline/cache/monthly_census.csv.gz",):
            path = os.path.join(ROOT, rel)
            if os.path.exists(path):
                with gzip.open(path, "rt") as f:
                    header = f.readline().strip()
                    self.assertEqual(header, ",".join(CM.FIELDS))
                    self.assertNotRegex(header, r"val|usd|dollar", "no column of a value")


class TheCensusModule(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = slurp(os.path.join(ROOT, "pipeline", "trade", "fetch_census_monthly.py"))

    def test_no_value_field_of_the_file_is_read_anywhere(self):
        code = "\n".join(l for l in self.src.splitlines() if not l.lstrip().startswith("#"))
        # no value in dollars, and none of the air or containerised fields, is read; the total value, the vessel value and the vessel weight are read only
        # to tell the rows wholly by vessel and to take a density from them (the volume groups): they are named once, in VESSEL_FIELDS and VESSEL_YEAR, and
        # no cache or meta writer, no result attribute holds one
        for pattern in (r"usd", r"cnt_val", r"air_val", r"air_wgt", r"cnt_wgt"):
            self.assertIsNone(re.search(pattern, code, re.IGNORECASE), pattern)
        for pattern in (r"val_mo", r"val_yr", r"all_val", r"ves_val", r"ves_wgt", r"wgt_mo", r"wgt_yr"):
            for name in ("cache_bytes", "write_cache", "read_cache", "compact_density", "volume_info", "Read"):
                body = inspect.getsource(getattr(CM, name))
                self.assertIsNone(re.search(pattern, "\n".join(l for l in body.splitlines() if not l.lstrip().startswith(("#", '"""'))), re.IGNORECASE), (name, pattern))
        self.assertEqual(sorted(CM.READ_FIELDS), sorted(["DF", "COMMODITY", "CTY_CODE", "DISTRICT", "YEAR", "MONTH", "QTY1_MO", "QTY1_YR"]))

    def test_the_module_asks_through_the_shared_downloader_only(self):
        for forbidden in ("urllib.request", "urlopen(", "requests.get(", "requests.post(", "requests.Session(", "http.client", "socket."):
            self.assertNotIn(forbidden, self.src, forbidden)
        self.assertIn("from common import fetch", self.src)
        self.assertNotIn("User-Agent", self.src, "the client's name is the helper's")
        self.assertNotIn("headers=", self.src)

    def test_the_pace_is_three_seconds_and_two_attempts(self):
        self.assertGreaterEqual(CM.MIN_INTERVAL, 3.0)
        self.assertEqual(CM.ATTEMPTS, 2)
        self.assertEqual(CM.STOP_AFTER, 3)

    def test_the_module_keeps_no_file_in_the_tree(self):
        self.assertNotIn("EXDB", [n for n in os.listdir(os.path.join(ROOT, "pipeline", "cache"))])
        for dirpath, _, names in os.walk(ROOT):
            if any(part in (".git", ".venv", "node_modules") for part in dirpath.split(os.sep)):
                continue
            for n in names:
                self.assertFalse(n.upper().endswith(".ZIP") and n.upper().startswith("EXDB"), os.path.join(dirpath, n))
                self.assertNotEqual(n.upper(), "EXP_DETL.TXT", os.path.join(dirpath, n))

    def test_no_scheduled_workflow_runs_the_reader_yet(self):
        wf = os.path.join(ROOT, ".github", "workflows")
        for name in os.listdir(wf):
            self.assertNotIn("fetch_census_monthly", slurp(os.path.join(wf, name)), name)

    def test_the_fixture_says_its_rows_are_synthetic_and_holds_twenty(self):
        doc = census_doc()
        self.assertEqual(next(iter(doc)), "about")
        self.assertIn("Synthetic", doc["about"])
        self.assertEqual(len(doc["rows"]), 20)
        real = {c for c in MC.read_census_table()}
        self.assertFalse(set(doc["table"]) & real, "a made-up code of the fixture is a code of the file")
        self.assertFalse({r["commodity"] for r in doc["rows"]} & real)

    def test_the_other_scripts_of_the_pipeline_do_not_import_the_reader(self):
        for dirpath, _, names in os.walk(os.path.join(ROOT, "pipeline")):
            for n in names:
                # the builder reads the cache with it (no request) and the monthly step of the job runs it; the tests of the first load import it too
                if n.endswith(".py") and n not in ("fetch_census_monthly.py", "test_monthly_trade.py", "test_census_first_load.py", "test_census_imports.py", "build_lanes_monthly.py", "update_monthly_trade.py", "test_census_volume.py", "test_census_domestic.py", "test_census_foreign.py", "test_monthly_trade_texts.py"):
                    self.assertNotIn("import fetch_census_monthly", slurp(os.path.join(dirpath, n)), os.path.join(dirpath, n))


class TheCensusRegistry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entry = next(s for s in load(os.path.join(ROOT, "data", "sources.json")) if s["id"] == "census-trade-monthly")
        cls.quotes = load(CENSUS_QUOTES)

    def test_the_entry_is_the_same_object_in_the_two_files(self):
        mine = next(s for s in load(os.path.join(ROOT, "pipeline", "freight", "sources_monthly_trade.json")) if s["id"] == "census-trade-monthly")
        self.assertEqual(mine, self.entry)

    def test_the_licence_quotes_each_sentence_with_its_address_and_the_date_it_was_revised_and_read(self):
        text = self.entry["licence"]
        for key in ("citation", "open_government", "data_products"):
            q = self.quotes[key]
            self.assertIn(q["url"], text)
            self.assertIn(q["read"], text)
            if q["revised"]:
                self.assertIn(q["revised"], text)
            for s in q["sentences"]:
                self.assertIn(s, text, s)

    def test_the_licence_says_what_is_not_settled_and_what_is_not_endorsed(self):
        t = self.entry["licence"]
        self.assertTrue(t.startswith("Not settled"))
        self.assertTrue(t.rstrip().endswith("(terms to be confirmed)"))
        self.assertIn("Not endorsed or certified by the Census Bureau", t)
        self.assertIn("no page of the foreign-trade section", t)
        self.assertIn("could not be reached", t)
        self.assertIn("ask.census.gov", t)

    def test_the_licence_says_the_values_are_served_for_the_charts_and_that_a_cache_is_kept(self):
        t = self.entry["licence"]
        self.assertIn("The values are served to draw the charts and no download of them is offered", t)
        self.assertIn("The cache that the repository keeps holds the atlas's own sums of the Bureau's files and no record of them", t)
        self.assertNotIn("publishes no row", t, "that sentence of census-exports would be false for the cache and the served files")
        self.assertNotIn("offers none for download", t)

    def test_the_licence_names_no_permission_and_never_says_public_domain(self):
        for entry_text in (self.entry["licence"], self.entry["use"], self.entry["name"], self.entry["access"]):
            self.assertIsNone(NO_PERMISSION_WORDS.search(entry_text), entry_text[:60])

    def test_the_use_and_the_access_say_what_is_read_and_how(self):
        self.assertIn("net mass", self.entry["use"])
        self.assertIn("never added to them", self.entry["use"])
        self.assertIn("fetch_census_monthly.py", self.entry["access"])
        self.assertIn("3 seconds", self.entry["access"])
        self.assertTrue(self.entry["url"].startswith("https://www.census.gov/"))

    def test_the_quoted_sentences_are_those_of_the_saved_pages_when_the_pages_are_on_the_machine(self):
        import html as _html
        paths = SP.require(self, *self.quotes["saved_pages"].values())
        for key, path in zip(self.quotes["saved_pages"], paths):
            page = re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<script.*?</script>|<style.*?</style>", "", slurp(path), flags=re.S))))
            for s in self.quotes[key]["sentences"]:
                self.assertIn(s, page, f"{key}: {s}")
            if self.quotes[key]["revised"]:
                self.assertIn("Page Last Revised - " + self.quotes[key]["revised"].replace(" 0", " ").replace("24 February 2026", "February 24, 2026").replace("8 July 2026", "July 8, 2026"), page)

    def test_the_short_name_of_the_source_is_the_bureau(self):
        ui = slurp(os.path.join(ROOT, "web", "src", "components", "ui.tsx"))
        self.assertIn("'census-trade-monthly': 'US Census Bureau',", ui)

    def test_the_table_of_the_sources_lists_it(self):
        self.assertIn("census-trade-monthly", slurp(os.path.join(ROOT, "DATA_SOURCES.md")))
        r = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "pipeline", "common", "sources_table.py"), "--check"], capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_the_yearly_precedent_is_left_as_it_was(self):
        old = next(s for s in load(os.path.join(ROOT, "data", "sources.json")) if s["id"] == "census-exports")
        self.assertIn("The site publishes no row of the Census file and offers none for download", old["licence"])


class TheCensusDocuments(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.notice = flat(slurp(os.path.join(ROOT, "NOTICE.md")))
        text = slurp(os.path.join(ROOT, "METHODOLOGY.md"))
        start = text.index("- **US Census Bureau, monthly files.**")
        end = text.find("\n- **The first load and the window.**", start)   # the leads of the first load follow this one: it ends where they begin
        cls.lead = flat(text[start:end if end > 0 else text.index("\n## 2. Seaborne or overland")])
        cls.quotes = load(CENSUS_QUOTES)
        cls.updating = flat(slurp(os.path.join(ROOT, "docs", "UPDATING.md")))
        i = cls.updating.index("### Latest months of trade: the US Census Bureau's monthly export files and import files")
        cls.section = cls.updating[i:cls.updating.index("## Releasing", i)]

    def test_notice_has_a_bullet_for_the_files_next_to_the_one_of_the_lpg_page(self):
        raw = slurp(os.path.join(ROOT, "NOTICE.md"))
        a, b = raw.index("- **US Census Bureau** (the LPG page,"), raw.index("- **US Census Bureau, monthly export files**")
        self.assertLess(a, b)
        self.assertLess(b - a, 2500, "the two Census bullets are next to each other")
        self.assertNotIn("\n- **", raw[a + 4:b], "no other bullet stands between the two Census bullets")
        bullet = flat(raw[b:raw.index("- **Wikidata**", b)])
        for key in ("citation", "open_government", "data_products"):
            q = self.quotes[key]
            self.assertIn(q["url"], bullet)
            for sentence in q["sentences"]:
                self.assertIn(sentence, bullet)
        for words in ("not settled", "could not be reached", "no download of them is offered", "The cache that the repository keeps holds the atlas's own sums of the Bureau's files and no record of them",
                      "twenty synthetic rows", "none of them a row of a file of the Bureau", "Not endorsed or certified by the Census Bureau",
                      "a choice made without the owner, listed in PROGRESS.md", "census-trade-monthly"):
            self.assertIn(words, bullet)
        self.assertIsNone(NO_PERMISSION_WORDS.search(bullet))

    def test_methodology_has_the_lead_after_the_terms_of_the_other_reporter(self):
        text = slurp(os.path.join(ROOT, "METHODOLOGY.md"))
        leads = re.findall(r"^- \*\*([^*]+)\*\*", text[text.index("### Latest months, as declared by the reporter"):text.index("\n## 2. Seaborne or overland")], re.M)
        i = leads.index("US Census Bureau, monthly files.")
        self.assertEqual(leads[i - 1], "Terms.")
        self.assertEqual(leads[i + 1:], ["The first load and the window.", "Revisions of the Census files.", "Volume units.", "Corn from the United States to Mexico.",
                                         "The imports of the United States, and the lane with two reporters.", "UN Comtrade, India."])

    def test_the_lead_says_the_fields_the_units_the_base_year_the_revision_the_table_and_the_terms(self):
        t = self.lead
        for words in ("the value fields of the file are not read and nothing of them is kept", "layout is read from the file itself", "a layout that differs refuses the file",
                      "a six-digit code can hold both KG and T", "KG is kilograms and T is tonnes", "a tonne is a thousand kilograms",
                      "left out of the net mass and counted by group", "barrels and cubic metres are a volume and another reading",
                      "A record that gives no quantity is no figure", "year-to-date fields of the December file", "posts a file again after its annual revision",
                      "the base year is the revised one", "`Last-Modified`", "carry no ISO column", "census_country_iso.csv", "The match is checked, not trusted",
                      "census-trade-monthly", "No page of the foreign-trade section that was read names a licence", "could not be reached", "the terms are not settled",
                      "and no record of them", "Not endorsed or certified by the Census Bureau", "a choice made without the owner, listed in PROGRESS.md"):
            self.assertIn(words, t)
        self.assertIsNone(NO_PERMISSION_WORDS.search(t))
        self.assertNotIn("the owner decided", t)

    def test_the_lead_types_no_month_year_count_ratio_or_country_code(self):
        t = self.lead
        self.assertIsNone(re.search(r"20\d\d-\d\d", t))
        self.assertIsNone(re.search(r"\b(?:19|20)\d\d\b", t))
        self.assertIsNone(re.search(r"\b\d[\d,.]*\s+(?:lanes?|groups?|series|requests?|codes?|partners?|reporters?|files?|months?|countries)\b", t))
        self.assertIsNone(re.search(r"\b0\.\d+\b|\b\d+(?:\.\d+)?\s*%", t))
        self.assertIsNone(re.search(r"\b\d{4}\b", t), "no four-digit number: no Census country code and no year")

    def test_the_lead_names_no_group_of_the_exceptions_of_the_other_reporter(self):
        for (source, kind, key), reason in MC.EXCEPTIONS.items():
            self.assertIsNone(re.search(rf"(?<![\w-]){re.escape(key)}(?![\w-])", self.lead), key)

    def test_the_files_the_lead_names_exist(self):
        for rel in ("pipeline/cache/census_schedule_b.csv", "pipeline/cache/census_reference_meta.json", "pipeline/cache/census_country_iso.csv", "pipeline/trade/census_countries.py"):
            self.assertTrue(os.path.exists(os.path.join(ROOT, rel)), rel)
            self.assertIn(rel.split("/")[-1], self.lead + self.section)

    def test_the_section_of_updating_says_how_the_reader_runs_what_stops_it_and_what_a_changed_table_means(self):
        t = self.section
        for words in ("--dry-run --latest YYYY-MM", "the robots file of the host (once)", "the listing page", "a link inside an HTML comment", "at most `--max-downloads` downloads",
                      "at least three seconds", "two attempts", "one at a time", "`urllib.robotparser`", "an answer of 403 or 429", "three files in a row",
                      "never the tree", "deletes it as soon as it was read", "three gigabytes free", "The files the cache lacks are read first",
                      "`Last-Modified`", "--write-reference", "the unit table is not the previous file's", "the monthly customs step of the annual job"):
            self.assertIn(words, t)
        for option in ("--dry-run", "--latest", "--max-downloads", "--only", "--live", "--from-zip", "--write-reference", "--last-modified"):
            self.assertIn(option, slurp(os.path.join(ROOT, "pipeline", "trade", "fetch_census_monthly.py")))

    def test_the_numbers_of_the_section_are_constants_of_the_reader(self):
        self.assertEqual(CM.MIN_INTERVAL, 3.0)
        self.assertEqual(CM.ATTEMPTS, 2)
        self.assertEqual(CM.STOP_AFTER, 3)
        self.assertEqual(CM.MIN_FREE_BYTES, 3 * 1024 ** 3)


if __name__ == "__main__":
    unittest.main()
