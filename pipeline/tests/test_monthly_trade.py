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
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "pipeline"))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "trade"))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "freight"))

import build_lanes_monthly as B  # noqa: E402
import fetch_comext as F  # noqa: E402
import monthly_codes as MC  # noqa: E402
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


def fixture(group):
    return load(os.path.join(FIX, f"comext_{group.replace('-', '_')}_answer.json"))


def lanes_of(group):
    return load(os.path.join(ROOT, "data", "freight", "lanes", f"{group}.json"))


QUOTES = load(os.path.join(FIX, "customs_terms_quotations.json"))
SAVED_PAGE = QUOTES["saved"]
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
    """A cache holding every fixture answer of a group, read through take() as the reader reads a real answer; with the pairs of the group's lanes."""
    cache, pairs = F.Cache(), F.lane_pairs(lanes_of(group))
    for code, answer in fixture(group)["answers"].items():
        out = F.take(code, group, answer, cache, pairs, read)
        assert out["status"] == "read", out
    return cache, pairs


class TheCrosswalk(unittest.TestCase):
    def test_every_group_is_a_group_of_the_yearly_flows_and_has_a_lane_file(self):
        for g, e in MC.CODES["eurostat"].items():
            self.assertIn(g, HS)
            self.assertTrue(os.path.exists(os.path.join(ROOT, "data", "freight", "lanes", f"{g}.json")), g)
            self.assertEqual(e["codes"], HS[g] if g not in MC.OVERRIDES.get("eurostat", {}) else MC.OVERRIDES["eurostat"][g]["codes"])
            self.assertTrue(e["codes"] and all(re.fullmatch(r"\d{6}", c) for c in e["codes"]), g)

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
                parsed = F.parse(answer, frozenset())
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
        a, b = F.parse(answer, frozenset()), F.parse(again, frozenset())
        self.assertEqual(sorted(a.rows), sorted(b.rows))
        self.assertEqual(a.to, b.to)

    def test_the_latest_month_is_the_last_with_a_value_not_the_last_position(self):
        for g in GROUPS:
            for code, answer in fixture(g)["answers"].items():
                months = sorted(answer["dimension"]["time"]["category"]["index"])
                last_with_value = max(m for _, _, m, _ in independent_values(answer))
                parsed = F.parse(answer, frozenset())
                self.assertEqual(parsed.to, last_with_value)
                self.assertLess(parsed.to, months[-1], "the dimension runs to December of the year, past the latest month")

    def test_aggregates_are_not_kept(self):
        for g in GROUPS:
            for answer in fixture(g)["answers"].values():
                parsed = F.parse(answer, frozenset())
                self.assertTrue(parsed.rows)
                self.assertFalse([r for r in parsed.rows if MC.AGGREGATE.search(r[2])])
                self.assertGreater(parsed.aggregates, 0)

    def test_a_value_is_kept_as_the_answer_gives_it_with_two_decimals(self):
        decimals = 0
        for g in GROUPS:
            for answer in fixture(g)["answers"].values():
                raw = {(r, p, m): v for r, p, m, v in independent_values(answer)}
                for m, r, p, code, h in F.parse(answer, frozenset()).rows:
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
        parsed = F.parse(answer, frozenset())
        by_series = {}
        for m, r, p, c, h in parsed.rows:
            by_series.setdefault((r, p), set()).add(m)
        months = sorted(answer["dimension"]["time"]["category"]["index"])
        self.assertTrue(any(len(ms) < len([x for x in months if x <= parsed.to]) for ms in by_series.values()), "a series with a gap exists in the fixture")
        self.assertFalse([r for r in parsed.rows if r[4] is None])

    def test_every_value_is_traced_kept_below_the_floor_dropped_unnamed_or_an_aggregate(self):
        """No partner is lost without a trace: the totals of the answer and of what parse() reports add up."""
        for g in GROUPS:
            for code, answer in fixture(g)["answers"].items():
                parsed = F.parse(answer, frozenset())
                total = sum(round(v, 2) for _, _, _, v in independent_values(answer))
                traced = sum(r[4] for r in parsed.rows) + parsed.below_floor["hkg"] + parsed.aggregates + sum(parsed.dropped.values()) + sum(parsed.unnamed.values())
                self.assertAlmostEqual(total, traced, places=1, msg=f"{code}")

    def test_a_partner_the_table_cannot_name_is_listed_with_its_tonnage_and_nothing_is_kept(self):
        cells = {("EU27_2020", "US", "2026-09"): 1000000.0, ("EU27_2020", "ZZ", "2026-08"): 250000.5, ("EU27_2020", "ZZ", "2026-09"): 100.0,
                 ("DE", "GF", "2026-09"): 12345.67, ("EU27_2020", "WORLD", "2026-09"): 5.0}
        parsed = F.parse(make_answer("270900", cells), frozenset())
        self.assertEqual(parsed.unnamed, {"ZZ": 250100.5})
        self.assertEqual(parsed.dropped, {"GF": 12345.67})
        self.assertEqual([r[2] for r in parsed.rows], ["US"])
        self.assertEqual(parsed.aggregates, 5.0)

    def test_the_origin_of_a_lane_is_kept_at_its_reporter_even_when_it_is_small(self):
        cells = {("DE", "SA", "2026-09"): 100.0, ("DE", "US", "2026-09"): 100.0, ("EU27_2020", "SA", "2026-09"): 100.0}
        answer = make_answer("270900", cells)
        self.assertEqual(F.parse(answer, frozenset()).rows, [])
        parsed = F.parse(answer, frozenset({("DE", "SAU")}))
        self.assertEqual([(r[1], r[2]) for r in parsed.rows], [("DE", "SA")])
        self.assertEqual(parsed.below_floor["series"], 2)

    def test_a_series_totalling_the_floor_is_kept(self):
        floor_units = MC.MIN_KT_KEPT / MC.KT_PER_UNIT
        cells = {("DE", "US", "2026-08"): floor_units / 2, ("DE", "US", "2026-09"): floor_units / 2, ("DE", "SA", "2026-09"): floor_units / 2}
        self.assertEqual([(r[1], r[2]) for r in F.parse(make_answer("270900", cells), frozenset()).rows], [("DE", "US"), ("DE", "US")])


class TheFiveChecks(unittest.TestCase):
    def setUp(self):
        self.code, self.answer = next(iter(fixture("crude-oil")["answers"].items()))
        self.cache, self.pairs = fixture_cache("crude-oil")

    def take(self, answer):
        return F.take(self.code, "crude-oil", answer, self.cache, self.pairs, "2026-12-16")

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
            args = ["--from-file", src, "--groups", "crude-oil", "--cache", csv_path, "--meta", meta_path, "--read", "2026-12-02"]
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
    return F.plan(groups, lane_files), {g: F.lane_pairs(d) for g, d in lane_files.items()}


class TheRobotsRule(unittest.TestCase):
    def test_a_path_the_file_disallows_is_not_requested(self):
        reqs, pairs = request_list(["crude-oil"])
        rec = Recorder(robots="User-agent: *\nDisallow: /eurostat/api/\n")
        with self.assertRaises(F.HostStopped) as ctx:
            F.run_live(reqs, pairs, F.Cache(), get_text=rec.get_text, get_json=rec.get_json)
        self.assertIn("disallows", str(ctx.exception))
        self.assertEqual([c[0] for c in rec.calls], ["text"], "the robots file was asked, the path never")

    def test_an_answer_to_the_robots_file_other_than_200_or_404_stops_the_host(self):
        reqs, pairs = request_list(["crude-oil"])
        for err in ("HTTP 500 after 2 attempts (ec.europa.eu)", "HTTP 403 for ec.europa.eu/robots.txt", "HTTP 410 for ec.europa.eu/robots.txt", "empty response"):
            rec = Recorder(robots=fetch.FetchError(err))
            with self.assertRaises(F.HostStopped):
                F.run_live(reqs, pairs, F.Cache(), get_text=rec.get_text, get_json=rec.get_json)
            self.assertEqual([c[0] for c in rec.calls], ["text"], err)

    def test_a_host_with_no_robots_file_is_asked(self):
        reqs, pairs = request_list(["crude-oil"])
        rec = Recorder(robots=fetch.FetchError("HTTP 404 for ec.europa.eu/robots.txt"), answers={reqs[0]["code"]: fixture("crude-oil")["answers"][reqs[0]["code"]]})
        out = F.run_live(reqs, pairs, F.Cache(), get_text=rec.get_text, get_json=rec.get_json)
        self.assertEqual([o["status"] for o in out], ["read"])

    def test_the_saved_robots_file_allows_every_request_of_the_module(self):
        rules = F.robots_rules(Recorder().get_text)
        for r in request_list(GROUPS)[0]:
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
        reqs, pairs = request_list(["crude-oil", "lng"])
        answers = {code: a for g in ("crude-oil", "lng") for code, a in fixture(g)["answers"].items()}
        rec = Recorder(answers=answers)
        out = F.run_live(reqs, pairs, F.Cache(), get_text=rec.get_text, get_json=rec.get_json)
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
        reqs, pairs = request_list(["coal"])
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
            F.run_live(reqs, pairs, cache, get_text=Recorder().get_text, get_json=get_json)
        self.assertEqual(len(calls), 4, "the fifth code is not asked")
        self.assertEqual([o["status"] for o in ctx.exception.outcomes], ["read", "failed", "failed", "failed"])
        self.assertEqual(list(cache.rows), [order[0]], "the rows read before the stop are in the cache")

    def test_two_failures_then_a_success_do_not_stop_the_host(self):
        reqs, pairs = request_list(["coal"])
        good = fixture("coal")["answers"]
        order = [r["code"] for r in reqs]
        seq = iter([fetch.FetchError("HTTP 500"), fetch.FetchError("HTTP 500"), good[order[2]], good[order[3]], good[order[4]]])

        def get_json(url, **kw):
            item = next(seq)
            if isinstance(item, Exception):
                raise item
            return item

        out = F.run_live(reqs, pairs, F.Cache(), get_text=Recorder().get_text, get_json=get_json)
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
        cache, _ = fixture_cache("lng")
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
        cache, _ = fixture_cache("coal")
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
        cache, pairs = fixture_cache("coal")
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
        out = F.take(first, "coal", again, cache, pairs, "2027-01-15")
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
    for rel in ("pipeline/cache/monthly_comext.csv.gz", "pipeline/cache/monthly_comext_meta.json", "pipeline/cache/baci_flows.csv.gz", "data/countries/index.json"):
        os.makedirs(os.path.join(tmp, os.path.dirname(rel)), exist_ok=True)
        os.symlink(os.path.join(ROOT, rel), os.path.join(tmp, rel))
    for d in ("lanes", "pairs"):
        os.makedirs(os.path.join(tmp, "data", "freight", d), exist_ok=True)
        for g in GROUPS:
            src = os.path.join(ROOT, "data", "freight", d, f"{g}.json")
            dst = os.path.join(tmp, "data", "freight", d, f"{g}.json")
            if d == "lanes" and lane_year is not None:
                doc = load(src)
                doc["y"] = lane_year
                with open(dst, "w", encoding="utf-8") as f:
                    json.dump(doc, f, separators=(",", ":"))
            else:
                os.symlink(src, dst)
    return tmp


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
            a, b = json.loads(self.files["files"][f"{g}.json"]), json.loads(moved["files"][f"{g}.json"])
            self.assertEqual(a["from"], meta["window_from"])
            self.assertEqual(b["from"], meta["window_from"])
            if g == "crude-oil":
                self.assertEqual(b["base"], a["base"] + 1)
                self.assertEqual(b["reporters"][0]["cover"]["y"], a["base"] + 1)
            b["base"] = a["base"]
            b["reporters"][0]["cover"]["y"] = a["reporters"][0]["cover"]["y"]
            self.assertEqual(a, b, "only the base year (and the year of the cover) moved: the series do not")

    def test_every_group_file_has_the_shape_and_every_series_is_a_lane_or_a_bloc_series(self):
        index = json.loads(self.files["files"]["index.json"])
        self.assertEqual(index["groups"], sorted(index["groups"]))
        self.assertEqual(sorted(f[:-5] for f in self.files["files"] if f != "index.json"), index["groups"])
        self.assertEqual(index["to"], max(json.loads(self.files["files"][f"{g}.json"])["to"] for g in index["groups"]))
        for g in index["groups"]:
            doc, lane_doc = json.loads(self.files["files"][f"{g}.json"]), lanes_of(g)
            self.assertEqual(list(doc), ["group", "label", "u", "unit", "dec", "from", "base", "to", "reporters", "series"])
            self.assertEqual((doc["group"], doc["u"], doc["unit"], doc["base"]), (g, "kt", lane_doc["unit"], lane_doc["y"]))
            self.assertEqual(doc["label"], lane_doc.get("label") or g)
            self.assertEqual(doc["dec"], 1 if lane_doc["unit"] == "Mt" else 2)
            lanes = {(l["o"], l["d"]) for l in lane_doc["lanes"] if l["set"] in ("main", "history")}
            n_months = B.month_index(doc["to"], doc["from"]) + 1
            blocs = 0
            for s in doc["series"]:
                self.assertEqual(s["f"], "M")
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
            self.assertEqual(doc["reporters"][0]["r"], "EU27")
            self.assertEqual(doc["to"], max(r["to"] for r in doc["reporters"]))
            for r in doc["reporters"]:
                self.assertEqual(r["s"], MC.SOURCE_ID)
                self.assertLessEqual(r["to"], doc["to"])
                self.assertEqual(r["to"], B.month_name(doc["from"], max(len(s["v"]) for s in doc["series"] if s["r"] == r["r"]) - 1))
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
            doc = json.loads(self.files["files"][f"{g}.json"])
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
            doc, pairs, lane_doc = json.loads(self.files["files"][f"{g}.json"]), load(os.path.join(ROOT, "data", "freight", "pairs", f"{g}.json")), lanes_of(g)
            ix = {c: i for i, c in enumerate(pairs["cols"])}
            total = sum(r[ix["kt"]] for r in pairs["rows"])
            eu = sum(r[ix["kt"]] for r in pairs["rows"] if r[ix["d"]] in MC.EU27 and r[ix["o"]] not in MC.EU27)
            cover = doc["reporters"][0]["cover"]
            self.assertAlmostEqual(cover["v"], eu / total, delta=0.0006)
            self.assertEqual(cover["y"], lane_doc["y"])
            self.assertAlmostEqual(cover["tot"], total / (1000 if lane_doc["unit"] == "Mt" else 1), delta=0.06)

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
        rows += [(m, "EU27_2020", "US", "270900", h) for m, h in zip(months, [1000000.0, 5.0, 2000000.0, 3000000.0, 4000000.0])]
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


class TheComparisonWithTheYearlyFlows(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.checks = load(CHECKS)
        cls.baci = {}
        with gzip.open(os.path.join(ROOT, "pipeline", "cache", "baci_flows.csv.gz"), "rt", newline="") as f:
            for rec in csv.DictReader(f):
                if rec["group"] in GROUPS and rec["t"]:
                    cls.baci[(rec["group"], int(rec["year"]), rec["o"], rec["d"])] = float(rec["t"])
        cls.rows = {}
        with gzip.open(F.CACHE_CSV, "rt", newline="") as f:
            for rec in csv.DictReader(f):
                cls.rows.setdefault((rec["code"], rec["r"], rec["p"], rec["m"]), float(rec["hkg"]))
        cls.a2 = MC.atlas_a2()

    def declared(self, g, base, reporter, partner_iso=None):
        """The base-year sum in kt, or None unless each of the twelve months has a figure: from the cache's text."""
        codes = MC.CODES["eurostat"][g]["codes"]
        rep = "EU27_2020" if reporter == "EU27" else MC.COMEXT_REPORTER[reporter]
        total = 0.0
        for k in range(1, 13):
            month, got = f"{base}-{k:02d}", []
            for (code, r, p, m), h in self.rows.items():
                if code in codes and r == rep and m == month:
                    iso = MC.partner_iso3(p, self.a2)
                    if iso and iso not in MC.EU27 and (partner_iso is None or iso == partner_iso) and h != 0:   # a record with no net mass is no figure
                        got.append(h)
            if not got:
                return None
            total += sum(got) * MC.KT_PER_UNIT
        return total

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
                self.assertAlmostEqual(rec["ratio"], declared / sum(side.values()), delta=0.0011, msg=f"{g} {rep}")
            big = [o for o, kt in side.items() if kt >= B.PAIR_KT]
            self.assertEqual(sorted(p["p"] for p in rec["pairs"]), sorted(big))
            for pair in rec["pairs"]:
                d = self.declared(g, base, rep, pair["p"])
                self.assertAlmostEqual(pair["baci_kt"], side[pair["p"]], delta=0.06)
                if d is None:
                    self.assertIsNone(pair["ratio"])
                else:
                    self.assertAlmostEqual(pair["ratio"], d / side[pair["p"]], delta=0.0011)

    def test_every_reporter_asked_for_has_a_record_even_when_it_gave_no_figure(self):
        meta = load(F.CACHE_META)
        for g in json.loads(slurp(os.path.join(OUT, "index.json")))["groups"]:
            asked = {MC.reporter_atlas(r) for c in MC.CODES["eurostat"][g]["codes"] for r in meta["reporters"][c]}
            self.assertEqual([r["r"] for r in self.checks["records"] if r["group"] == g], sorted(asked, key=lambda x: (x != "EU27", x)))
            written = {r["r"] for r in load(os.path.join(OUT, f"{g}.json"))["reporters"]}
            self.assertLessEqual(written, asked)
            for rec in self.checks["records"]:
                if rec["group"] == g and rec["r"] not in written:
                    self.assertIsNone(rec["ratio"], "a reporter with no series declares no base-year sum that could be compared")

    def test_a_group_total_that_is_far_from_the_yearly_one_is_named_not_hidden(self):
        """No band is derived yet; the ratios are there to be read. A group's ratio is a number or null, never missing."""
        for rec in self.checks["records"]:
            self.assertIn("ratio", rec)
            self.assertTrue(rec["ratio"] is None or rec["ratio"] > 0)
        self.assertEqual(MC.EXCEPTIONS, {})


class TheRegistry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entry = load(os.path.join(ROOT, "pipeline", "freight", "sources_monthly_trade.json"))
        cls.registry = load(os.path.join(ROOT, "data", "sources.json"))

    def test_the_entry_of_the_file_is_in_the_registry_identical(self):
        self.assertEqual(len(self.entry), 1)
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
        self.assertIn(QUOTES["metadata"]["sentences"]["lag"], e["update"])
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

    def test_the_subsection_types_no_month_no_count_and_no_ratio(self):
        self.assertIsNone(re.search(r"20\d\d-\d\d", self.sub))
        self.assertIsNone(re.search(r"\b\d[\d,.]*\s+(?:lanes?|groups?|series|requests?|codes?|partners?|reporters?|files?|months?)\b", self.sub))
        self.assertIsNone(re.search(r"\b0\.\d+\b|\b\d+(?:\.\d+)?\s*%", self.sub), "no ratio and no share")
        self.assertIsNone(re.search(r"\b(?:19|20)\d\d\b", re.sub(r"https?://\S+", "", self.sub.replace("1 December 2026", ""))), "no year")

    def test_the_subsection_says_what_the_layer_is_not(self):
        t = self.method
        for words in ("not a reconciled flow", "never summed with it", "never an estimate", "no figure", "never read as zero", "as declared by the reporter",
                      "a choice made without the owner, listed in PROGRESS.md"):
            self.assertIn(words, t)
        self.assertNotIn("the owner decided", t)

    def test_the_sentences_of_the_metadata_page_are_quoted_whole(self):
        for key, sentence in QUOTES["metadata"]["sentences"].items():
            if key in ("quantity",):
                continue
            self.assertIn(sentence, self.method, key)

    def test_the_monthly_builder_is_in_the_hand_refresh_of_the_yearly_flows(self):
        text = flat(slurp(os.path.join(ROOT, "docs", "UPDATING.md")))
        i = text.index("### CEPII BACI")
        section = text[i: text.index("### Pages read by hand")]
        self.assertIn("pipeline/freight/build_lanes_monthly.py", section)
        self.assertIn("validate-freight.mjs", section)
        self.assertIn("`base` of the monthly files", section)

    @unittest.skipUnless(os.path.exists(SAVED_PAGE), "the saved copy of Eurostat's copyright notice is not on this machine")
    def test_the_quoted_sentences_are_on_the_saved_copy_of_the_page(self):
        page = flat(slurp(SAVED_PAGE))
        for key, sentence in QUOTES["sentences"].items():
            self.assertIn(sentence, page, key)

    @unittest.skipUnless(os.path.exists(SAVED_METADATA), "the saved copy of Eurostat's metadata page is not on this machine")
    def test_the_quoted_sentences_are_on_the_saved_copy_of_the_metadata_page(self):
        page = flat(slurp(SAVED_METADATA))
        for key, sentence in QUOTES["metadata"]["sentences"].items():
            self.assertIn(sentence, page, key)


if __name__ == "__main__":
    unittest.main()
