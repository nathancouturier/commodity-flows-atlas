"""Tests of the list of origins that the European Union's bloc has on a commodity page (build_lanes_monthly.build_group): an origin is listed only when the
bloc's imports from it, over the whole window of the cache and all the codes of the group together, reach BLOC_MIN_KT; at most BLOC_PARTNERS origins are
listed, ranked by the last twelve months; what is not listed still counts in the matrix that the comparison with the yearly flows reads.
Every cache here is made of a few records; the tests of OnTheCommittedFiles read the tracked cache and recompute the lists from it.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_bloc_origins.py"
"""
import json
import os
import re
import sys
import unittest
from decimal import Decimal

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "pipeline"))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "trade"))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "freight"))

import build_lanes_monthly as B  # noqa: E402
import fetch_comext as F  # noqa: E402
import monthly_codes as MC  # noqa: E402

A2 = MC.atlas_a2()
FIRST = F.WINDOW_FROM
FLOOR = Decimal(str(B.BLOC_MIN_KT)) * 100 / Decimal(str(MC.KT_PER_UNIT))   # the floor in hundredths of units of 100 kg, worked out here from the constants
GROUPS = list(MC.GROUPS["eurostat"])
ONE_CODE = next(g for g in GROUPS if len(MC.codes_for(B.SOURCE, g)) == 1)
TWO_CODES = next(g for g in GROUPS if len(MC.codes_for(B.SOURCE, g)) >= 2)
# Comext partner codes of countries outside the Union that the atlas names, with their ISO3 code
PARTNERS = [(a, iso) for a, iso in sorted(A2.items()) if MC.partner_iso3(a, A2) == iso and iso not in MC.EU27 and len(a) == 2][:20]
MONTHS = [B.month_name(FIRST, i) for i in range(17)]     # the first month of the window to 17 months later; the last twelve are the months 5 to 16


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def kg_of(h):
    """A cache value (units of 100 kg) for a count of hundredths of such units."""
    assert h == int(h)
    return int(h) / 100


def rows_of(code, origin, by_month, reporter="EU27_2020"):
    """[(month, reporter, partner, code, value)] of one origin: ``by_month`` is {month index: hundredths of units of 100 kg}."""
    return [(MONTHS[i], reporter, origin, code, kg_of(h)) for i, h in sorted(by_month.items())]


def spread(total, months):
    """``total`` hundredths over the given month indexes, whole hundredths, the sum exact."""
    n = len(months)
    return {m: total // n + (1 if k < total % n else 0) for k, m in enumerate(months)}


def cache_of(rows, codes=None):
    codes = codes or sorted({r[3] for r in rows})
    cache = F.Cache()
    last = MONTHS[-1]
    cache.meta.update(to={c: last for c in codes}, reporters={c: ["EU27_2020", "DE"] for c in codes}, updated={c: "2026-11-13T11:00:00+0100" for c in codes},
                      read={c: "2026-12-02" for c in codes})
    cache.rows = {c: [r for r in rows if r[3] == c] for c in codes}
    return cache


def docs_for(g, lanes=()):
    lane_doc = {"group": g, "label": None, "unit": "kt", "y": 2024, "lanes": [{"o": o, "d": d, "set": "main"} for d, o in lanes]}
    pairs_doc = {"cols": ["o", "d", "kt"], "rows": [["USA", "DEU", 100]]}
    return lane_doc, pairs_doc


def build(rows, g=ONE_CODE, lanes=(), codes=None):
    lane_doc, pairs_doc = docs_for(g, lanes)
    return B.build_group(g, lane_doc, pairs_doc, cache_of(rows, codes or MC.codes_for(B.SOURCE, g)), A2)


def bloc_list(doc):
    return [s["p"] for s in doc["series"] if s["r"] == MC.BLOC]


class TheBoundary(unittest.TestCase):
    def test_the_floor_in_the_unit_of_the_matrix_is_the_constant_in_kt(self):
        floor = B.bloc_floor_hundredths()
        self.assertEqual(floor, FLOOR)
        self.assertEqual(B.kt_value(int(floor), 6), B.BLOC_MIN_KT)
        self.assertLess(B.kt_value(int(floor) - 1, 6), B.BLOC_MIN_KT)

    def test_a_total_one_hundredth_under_the_floor_is_not_listed_and_the_floor_itself_is(self):
        code = MC.codes_for(B.SOURCE, ONE_CODE)[0]
        iso = {}
        rows = []
        for (a, i), n in zip(PARTNERS[:3], (-1, 0, 1)):
            iso[i] = n
            rows += rows_of(code, a, spread(int(FLOOR) + n, [10, 11, 12]))
        doc, vals = build(rows)
        self.assertEqual(sorted(bloc_list(doc)), sorted(i for i, n in iso.items() if n >= 0), "under the floor by one hundredth: out; at it, and over it: in")
        for i, n in iso.items():
            self.assertEqual(sum(vals[MC.BLOC][i].values()), int(FLOOR) + n, "the matrix holds the exact integer total")


class TheTotalIsOverTheWholeWindowAndAllTheCodes(unittest.TestCase):
    def test_an_origin_with_its_tonnage_in_the_first_months_is_listed_at_the_floor(self):
        code = MC.codes_for(B.SOURCE, ONE_CODE)[0]
        (a, iso), (b, other) = PARTNERS[:2]
        rows = rows_of(code, a, spread(int(FLOOR), [0, 1, 2])) + rows_of(code, b, spread(10 * int(FLOOR), [10, 11, 12]))
        doc, _ = build(rows)
        self.assertEqual(bloc_list(doc), [other, iso], "ranked by the last twelve months (nothing for the first), listed by the whole window")

    def test_the_total_is_over_all_the_codes_of_the_group_together(self):
        codes = MC.codes_for(B.SOURCE, TWO_CODES)
        self.assertGreaterEqual(len(codes), 2)
        a, iso = PARTNERS[0]
        half = int(FLOOR) // 2
        self.assertEqual(2 * half, int(FLOOR), "the floor is an even count of hundredths")
        rows = rows_of(codes[0], a, spread(half, [0, 1, 2])) + rows_of(codes[1], a, spread(half, [3, 4, 5]))
        doc, vals = build(rows, g=TWO_CODES)
        self.assertEqual(bloc_list(doc), [iso])
        self.assertLess(half, FLOOR, "no code alone reaches the floor")


class WhatTheFloorLeavesOutStillCounts(unittest.TestCase):
    def state(self):
        """A group whose twelve months of the base year have a figure: one large origin and one origin under the floor in one month."""
        code = MC.codes_for(B.SOURCE, ONE_CODE)[0]
        (big, big_iso), (small, small_iso) = PARTNERS[:2]
        base = [i for i, m in enumerate(MONTHS) if m.startswith("2024")]
        rows = rows_of(code, big, {i: 100 * int(FLOOR) for i in base}) + rows_of(code, small, {base[0]: int(FLOOR) - 7})
        return rows, big_iso, small_iso

    def test_an_origin_under_the_floor_has_no_series_and_its_tonnes_are_in_the_comparison(self):
        rows, big_iso, small_iso = self.state()
        doc, vals = build(rows)
        self.assertEqual(bloc_list(doc), [big_iso])
        self.assertIn(small_iso, vals[MC.BLOC], "the matrix that the comparison reads holds the origin under the floor")
        recs, _ = B.checks_for(ONE_CODE, vals, {}, FIRST, 2024, [MC.BLOC])
        with_small = sum(sum(m.values()) for m in vals[MC.BLOC].values())
        self.assertEqual(recs[0]["declared_kt"], round(with_small * MC.KT_PER_UNIT / 100.0, 1))
        only_big = sum(vals[MC.BLOC][big_iso].values())
        self.assertGreater(with_small, only_big)
        self.assertEqual(with_small - only_big, int(FLOOR) - 7)
        self.assertEqual(recs[0]["declared_kt"], round(B.kt_value(with_small, 6), 1), "the declared total counts every origin")
        self.assertNotEqual(recs[0]["declared_kt"], round(B.kt_value(only_big, 6), 1), "the tonnes of the origin under the floor are in the declared total")

    def test_a_group_where_no_origin_reaches_the_floor_has_no_bloc_reporter_and_still_has_its_member_states(self):
        code = MC.codes_for(B.SOURCE, ONE_CODE)[0]
        (a, iso), = PARTNERS[:1]
        rows = rows_of(code, a, spread(int(FLOOR) - 1, [5, 6, 7])) + rows_of(code, a, spread(10 * int(FLOOR), [5, 6, 7]), reporter="DE")
        doc, vals = build(rows, lanes=[("DEU", iso)])
        self.assertEqual(bloc_list(doc), [])
        self.assertEqual([r["r"] for r in doc["reporters"]], ["DEU"], "a reporter exists only when it has a series")
        self.assertIn(iso, vals[MC.BLOC])


class ACrumbDoesNotTakeAPlace(unittest.TestCase):
    def test_twelve_origins_over_the_floor_are_the_twelve_listed(self):
        code = MC.codes_for(B.SOURCE, ONE_CODE)[0]
        self.assertGreaterEqual(len(PARTNERS), 13)
        rows, expect = [], []
        for k, (a, iso) in enumerate(PARTNERS[:12]):
            if k == 0:
                rows += rows_of(code, a, spread(5 * int(FLOOR), [0, 1, 2]))      # a supplier whose series ended before the last twelve months
            else:
                rows += rows_of(code, a, spread((20 + k) * int(FLOOR), [6 + k % 5, 11, 12]))
            expect.append(iso)
        crumb, crumb_iso = PARTNERS[12]
        rows += rows_of(code, crumb, {14: 3, 15: 3, 16: 3})                      # three hundredths of a unit of 100 kg in each of three months of the last twelve
        doc, vals = build(rows)
        self.assertEqual(sorted(bloc_list(doc)), sorted(expect))
        self.assertNotIn(crumb_iso, bloc_list(doc))
        self.assertIn(crumb_iso, vals[MC.BLOC])


class TheRankingComesBeforeTheCutByFiguresAndTiesGoByCode(unittest.TestCase):
    def test_a_top_origin_with_two_figures_is_not_written_and_leaves_its_place_empty(self):
        """The twelve are ranked first and the cut by months with a figure comes after: an origin ranked in the twelve that has too few figures is dropped, and the
        thirteenth origin does not take its place."""
        code = MC.codes_for(B.SOURCE, ONE_CODE)[0]
        self.assertGreater(B.MIN_FIGURES, 2)
        self.assertGreaterEqual(len(PARTNERS), B.BLOC_PARTNERS + 1)
        a0, iso0 = PARTNERS[0]
        rows = rows_of(code, a0, spread(500 * int(FLOOR), [14, 15]))        # the largest sum over the last twelve months, in two months only
        ranked = []
        for k, (a, iso) in enumerate(PARTNERS[1:B.BLOC_PARTNERS + 1], start=1):
            rows += rows_of(code, a, spread((40 - k) * int(FLOOR), [10, 11, 12]))
            ranked.append(iso)
        doc, _ = build(rows)
        self.assertEqual(sorted(bloc_list(doc)), sorted(ranked[:B.BLOC_PARTNERS - 1]), "twelve are ranked and one of them has two figures: eleven are written")

    def test_origins_with_the_same_sum_are_ranked_by_their_code_whatever_the_order_of_the_rows(self):
        """Origins with nothing in the last twelve months tie at zero; the code decides which of them are listed, whatever the order of the rows of the cache."""
        code = MC.codes_for(B.SOURCE, ONE_CODE)[0]
        self.assertGreaterEqual(len(PARTNERS), B.BLOC_PARTNERS + 2)
        tied = sorted(PARTNERS[:B.BLOC_PARTNERS + 1], key=lambda x: x[1], reverse=True)     # rows in descending order of the code
        rows = []
        for a, iso in tied:
            rows += rows_of(code, a, spread(5 * int(FLOOR), [0, 1, 2]))
        recent, recent_iso = PARTNERS[B.BLOC_PARTNERS + 1]
        rows += rows_of(code, recent, spread(5 * int(FLOOR), [10, 11, 12]))
        doc, _ = build(rows)
        isos = sorted(i for _, i in tied)
        self.assertEqual(sorted(bloc_list(doc)), sorted([recent_iso] + isos[:B.BLOC_PARTNERS - 1]))


class TheLanesOfTheMemberStatesAreNotUnderTheRule(unittest.TestCase):
    def test_a_lane_with_a_few_kilograms_keeps_its_series(self):
        code = MC.codes_for(B.SOURCE, ONE_CODE)[0]
        (a, iso), (b, other) = PARTNERS[:2]
        tonne = 10      # a tonne in units of 100 kg
        rows = rows_of(code, a, {i: tonne * 100 for i in (5, 6, 7)}, reporter="DE") + rows_of(code, b, spread(10 * int(FLOOR), [5, 6, 7]))
        doc, _ = build(rows, lanes=[("DEU", iso)])
        lane = [s for s in doc["series"] if s["r"] == "DEU"]
        self.assertEqual([s["p"] for s in lane], [iso])
        self.assertLess(sum(v for v in lane[0]["v"] if v), B.BLOC_MIN_KT)
        self.assertEqual(bloc_list(doc), [other])


class OnTheCommittedFiles(unittest.TestCase):
    """The lists of the tracked files are what the rule gives from the tracked cache, whatever the reading the cache holds."""

    @classmethod
    def setUpClass(cls):
        cls.cache = F.read_cache(os.path.join(ROOT, "pipeline", "cache", "monthly_comext.csv.gz"), os.path.join(ROOT, "pipeline", "cache", "monthly_comext_meta.json"))
        cls.checks = load(os.path.join(ROOT, "pipeline", "cache", "monthly_trade_checks.json"))
        cls.first = cls.cache.meta["window_from"]

    def expected(self, g, rep_to):
        """The listed origins in the order of the file: the candidates over the floor, ranked by the twelve months that end with ``rep_to``, the first twelve,
        and of them those with at least MIN_FIGURES months with a figure."""
        vals, _ = B.declared_matrix(g, self.cache, A2)
        bloc = vals.get(MC.BLOC, {})
        last = B.month_index(rep_to, self.first)
        lo = max(0, last - B.MONTHS + 1)
        floor = Decimal(str(B.BLOC_MIN_KT)) * 100 / Decimal(str(MC.KT_PER_UNIT))
        cands = [p for p in bloc if Decimal(sum(bloc[p].values())) >= floor]
        ranked = sorted(cands, key=lambda p: (-sum(h for i, h in bloc[p].items() if lo <= i <= last), p))[:B.BLOC_PARTNERS]
        return [p for p in ranked if len(bloc[p]) >= B.MIN_FIGURES], bloc, floor

    def test_every_group_lists_the_origins_that_the_rule_gives(self):
        built = self.checks["scope"]["built"]
        self.assertTrue(built)
        seen = 0
        for g in built:
            path = os.path.join(ROOT, "data", "freight", "lanes-monthly", f"{g}.json")
            if not os.path.exists(path):
                continue
            doc = load(path)
            reps = [r for r in doc["reporters"] if r["r"] == MC.BLOC]
            listed = bloc_list(doc)
            if not reps:
                self.assertEqual(listed, [])
                continue
            seen += 1
            want, bloc, floor = self.expected(g, reps[0]["to"])
            self.assertEqual(listed, want, g)
            for p in listed:
                self.assertGreaterEqual(Decimal(sum(bloc[p].values())), floor, f"{g} {p}: listed under the floor")
        self.assertGreater(seen, 0)

    def test_a_group_without_a_bloc_reporter_has_no_origin_that_the_rule_would_list(self):
        for g in self.checks["scope"]["built"]:
            path = os.path.join(ROOT, "data", "freight", "lanes-monthly", f"{g}.json")
            if not os.path.exists(path) or any(r["r"] == MC.BLOC for r in load(path)["reporters"]):
                continue
            vals, _ = B.declared_matrix(g, self.cache, A2)
            floor = B.bloc_floor_hundredths()
            self.assertFalse([p for p, m in vals.get(MC.BLOC, {}).items() if Decimal(sum(m.values())) >= floor and len(m) >= B.MIN_FIGURES], g)

    def test_the_comparison_file_counts_the_origins_that_are_not_listed(self):
        """The bloc's declared total of a group is the sum of every origin of the cache, listed or not (base_sum over the whole matrix)."""
        done = 0
        for rec in self.checks["records"]:
            if rec["r"] != MC.BLOC or rec["declared_kt"] is None:
                continue
            vals, _ = B.declared_matrix(rec["group"], self.cache, A2)
            by_partner = vals.get(MC.BLOC, {})
            total = B.base_sum(by_partner, sorted(by_partner), self.first, rec["base"])
            self.assertEqual(rec["declared_kt"], round(total * MC.KT_PER_UNIT / 100.0, 1), rec["group"])
            done += 1
        self.assertGreater(done, 0)


WORDS = {3: "three", 12: "twelve"}   # the counts the document writes as words; a constant that moves to another value fails the tests below


def bullet(lead):
    """A bullet of METHODOLOGY.md from its bold lead to the next bullet, white space folded."""
    with open(os.path.join(ROOT, "METHODOLOGY.md"), encoding="utf-8") as f:
        text = f.read()
    start = text.index(lead)
    end = text.find("\n- **", start + 1)
    return re.sub(r"\s+", " ", text[start:end if end > 0 else len(text)])


class TheDocument(unittest.TestCase):
    def test_the_figure_of_the_methodology_is_the_constant(self):
        with open(os.path.join(ROOT, "METHODOLOGY.md"), encoding="utf-8") as f:
            text = f.read()
        start = text.index("- **A figure.** Imports by country of origin: Eurostat")
        end = text.find("\n- **", start + 1)
        lead = re.sub(r"\s+", " ", text[start:end if end > 0 else len(text)])
        found = re.findall(r"reach ([0-9][0-9.,]*) kt", lead)
        self.assertEqual(found, [str(B.BLOC_MIN_KT)], "the figure of the document is BLOC_MIN_KT")
        self.assertIn("an Atlas assumption", lead)
        self.assertIn(f"at most {WORDS.get(B.BLOC_PARTNERS, B.BLOC_PARTNERS)} origins are listed", lead)

    def test_the_ranking_and_the_series_that_is_not_written_are_said_with_their_constants(self):
        lead = bullet("- **A figure.** Imports by country of origin: Eurostat")
        months = WORDS.get(B.MONTHS, B.MONTHS)
        self.assertIn(f"the ones among them with the largest sum over the {months} months that end with the bloc's latest month", lead)
        self.assertIn(f"A series with fewer than {WORDS.get(B.MIN_FIGURES, B.MIN_FIGURES)} months with a figure is not written and no other origin takes its place, "
                      f"so the table can list fewer than {WORDS.get(B.BLOC_PARTNERS, B.BLOC_PARTNERS)} origins while others reach that total", lead)

    def test_the_other_place_of_the_document_names_the_rule(self):
        months = WORDS.get(B.MONTHS, B.MONTHS)
        lead = bullet("- **The latest month of a reporter.**")
        self.assertIn(f"the origins of the bloc that reach the least total above are ranked by their sum over the {months} months that end with the bloc's latest month, "
                      f"the first {WORDS.get(B.BLOC_PARTNERS, B.BLOC_PARTNERS)} being kept (see **A figure**)", lead)

    def test_the_two_bullets_word_the_ranking_alike_and_use_window_for_the_months_of_the_file_only(self):
        first = bullet("- **A figure.** Imports by country of origin: Eurostat")
        second = bullet("- **The latest month of a reporter.**")
        rank = f"over the {WORDS.get(B.MONTHS, B.MONTHS)} months that end with the bloc's latest month"
        for lead in (first, second):
            self.assertEqual(lead.count(rank), 1)
            for words in ("bloc's own window", "window of a sum", "over the last twelve months"):
                self.assertNotIn(words, lead)
        # "window" is the months of the file or of a reporter, never a span of twelve months
        for lead in (first, second):
            for m in re.finditer(r"\bwindow\b", lead):
                near = lead[max(0, m.start() - 30): m.end() + 30]
                self.assertIsNone(re.search(r"\b(twelve|12)\b", near), near)


if __name__ == "__main__":
    unittest.main()
