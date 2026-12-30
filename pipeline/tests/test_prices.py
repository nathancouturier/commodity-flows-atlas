"""Price series (package P1): the basis notes and breaks read from the World Bank "Description" sheet, the iron ore
split, annual values repeated over the months, the changes and 52-week position of the price board, the freshness
check and the shape check of the Pink Sheet workbook; plus checks on the data the builder wrote.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_*.py"
"""
import builtins
import contextlib
import io
import json
import os
import re
import shutil
import sys
import tempfile
import types
import unittest
from datetime import date

import openpyxl

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "prices"))
sys.path.insert(0, os.path.join(ROOT, "pipeline"))

import basis as B  # noqa: E402
import build_prices as P  # noqa: E402

DATA = os.path.join(ROOT, "data", "prices")

# rows of the Description sheet, as the workbook words them
SOYBEANS = ("Soybeans, from January 2025, U.S. Soybeans, FOB U.S. Gulf ;January 2021-December 2024, U.S Gulf Yellow Soybean #2, "
            "CIF Rotterdam; December 2007 to December 2020, U.S. No. 2 yellow meal, CIF Rotterdam; previously US origin, nearest forward")
UREA = "Urea, (Ukraine), prill spot f.o.b. Middle East, beginning March 2022; previously, f.o.b. Black Sea."
POTASH = "Potassium chloride (muriate of potash), Brazil CFR granular spot price from January 2020; previously, f.o.b. Vancouver"
PALM = ("Palm oil (Malaysia), from January 2026, RBD, average export price FOB;February-December 2025, Crude, DAP; "
        "November 2024-January 2025, 5% Bulk, CIF North West Europe; January 2021 to October 2024, RBD, FOB Malaysia Ports; "
        "December 2001 to December 2020, RBD, CIF Rotterdam; previously Malaysia 5%,  c.i.f. N.W. Europe, bulk, nearest forward .")
HRW = ("Wheat (U.S.), no. 2 hard red winter Gulf export price; June 2020 backwards, no. 1, hard red winter, ordinary protein, "
       "export price delivered at the US Gulf port for prompt or 30 days shipment")
DUBAI = "Crude oil, Dubai Fateh 32` API for years 1985-present; 1960-84 refer to Saudi Arabian Light, 34` API."
SILVER = "Silver (UK), 99.9% refined, London afternoon fixing; prior to July 1976 Handy & Harman.  Grade prior to 1962 unrefined silver."
COAL_AUS = ("Coal (Australia), from February 2022, port thermal, f.o.b. Newcastle, 6000 kcal/kg futures price. From 2015 to January 2022, "
            "port thermal, f.o.b. Newcastle, 6000 kcal/kg spot price. 2002-2014, thermal GAR, f.o.b. piers, Newcastle/Port Kembla , "
            "6,300 kcal/kg (11,340 btu/lb), less than 0.8%, sulfur 13% ash; previously 6,667 kcal/kg (12,000 btu/lb), less than 1.0% sulfur, 14%  ash")
COAL_ZAF = ("Coal (South Africa), from January 2015, f.o.b. Richards Bay, NAR, 6,000 kcal/kg, sulfur less than 1%, forward month 1; "
            "from February 13, 2017 to December 2017, thermal NAR netback assessment f.o.b. Richards Bay 6,000 kcal/kg; "
            "during 2006-February 10, 2017 thermal NAR; during 2002-2005 6,200 kcal/kg (11,200 btu/lb), less than 1.0%, sulfur 16% ash; "
            "years 1990-2001 6390 kcal/kg (11,500 btu/lb)")
COCONUT = ("Coconut oil, from January 2025, CFR Europe; (Philippines/Indonesia) from November 2024, bulk, CIF Rotterdam; "
           "January 2021 to October 2024, crude, CIF Rotterdam; January 1999 to December 2020, crude, CIF NW Europe; previously, bulk, c.i.f. Rotterdam")
COPPER = "Copper (LME), grade A, minimum 99.9935% purity, cathodes and wire bar shapes, settlement price"
IRON = ("Iron ore, spot in US dollar/dry ton and contract in US cents/dmtu. For years 2008 (December) to present, spot, (any origin) fines, "
        "62% Fe, c.f.r. China; during 2006 to 2008 (November) spot, 63.5%Fe.  Earlier data refer to annual contract prices (Brazil for Europe,) "
        "VALE Carajas mines sinter feed, f.o.b. Ponta da Madeira during years 1987-2009; Itabira mines f.o.b. Tubarão for years 1960-86.  "
        "Unit dmtu denotes dry metric ton unit , i.e. 1% Fe-unit. ")
SA_NOTE = ("Coal (South Africa), June to November 2022, March, April, June to September, December 2023, and January-May 2024 are estimates "
           "based on similar benchmarks, December 2022 to February 2023, May, and October-November 2023 replaced with source data.")
LNG = "Liquefied natural gas (Japan), LNG, import price, cif; recent two months' averages are estimates."


def jload(name):
    with open(os.path.join(DATA, name), encoding="utf-8") as f:
        return json.load(f)


def breaks(text, first="1960-01", last="2026-10"):
    return B.basis_and_breaks(B.parse_clauses(text), first, last)


class BasisFromDescription(unittest.TestCase):
    def test_breaks_of_the_documented_changes(self):
        for text, want in [
            (SOYBEANS, ["2007-12", "2021-01", "2025-01"]),
            (UREA, ["2022-03"]),
            (POTASH, ["2020-01"]),
            (PALM, ["2001-12", "2021-01", "2024-11", "2025-02", "2026-01"]),
            (HRW, ["2020-07"]),
            (DUBAI, ["1985-01"]),
            (SILVER, ["1962-01", "1976-07"]),
            (COAL_AUS, ["2002-01", "2015-01", "2022-02"]),
            (COPPER, []),
        ]:
            self.assertEqual([b["at"] for b in breaks(text)[1]], want, text[:30])

    def test_what_each_break_replaces(self):
        _, br = breaks(SOYBEANS)
        self.assertIn("FOB U.S. Gulf", br[-1]["now"])
        self.assertIn("CIF Rotterdam", br[-1]["before"])
        self.assertEqual(breaks(UREA)[1][0]["before"], "f.o.b. Black Sea")
        # the grade was the old one until June 2020: the new basis starts in July
        self.assertIn("no. 1", breaks(HRW)[1][0]["before"])
        self.assertIn("Saudi Arabian Light", breaks(DUBAI)[1][0]["before"])

    def test_current_basis_is_the_newest_clause(self):
        self.assertEqual(breaks(SOYBEANS)[0], "Soybeans, U.S. Soybeans, FOB U.S. Gulf")
        self.assertEqual(breaks(PALM)[0], "Palm oil (Malaysia), RBD, average export price FOB")
        self.assertIn("futures price", breaks(COAL_AUS)[0])
        self.assertEqual(breaks(COPPER)[0], COPPER)

    def test_the_first_month_of_the_data_is_not_a_break(self):
        self.assertEqual([b["at"] for b in breaks(SILVER, first="1962-01")[1]], ["1976-07"])
        self.assertEqual(breaks(DUBAI, first="1985-01")[1], [])

    def test_a_row_is_found_by_its_start_and_only_one(self):
        descs = ["Soybeans, from January 2025", "Soybean oil, from January 2025", "Soybean meal, from January 2025"]
        self.assertEqual(B.find(descs, "Soybeans,"), descs[0])
        with self.assertRaises(LookupError):
            B.find(descs, "Soybean")  # three rows
        with self.assertRaises(LookupError):
            B.find(descs, "Sunflower")  # none

    def test_estimates_marked_by_the_source(self):
        self.assertEqual(B.estimate_ranges("Coal (South Africa)", [], [SA_NOTE], "2026-10"),
                         [("2022-06", "2022-11"), ("2023-03", "2023-04"), ("2023-06", "2023-09"), ("2023-12", "2024-05")])
        self.assertEqual(B.estimate_ranges("Liquefied natural gas (Japan)", [LNG], [], "2026-10"), [("2026-09", "2026-10")])
        self.assertEqual(B.estimate_ranges("Copper (LME)", [COPPER], [SA_NOTE], "2026-10"), [])


class OverlappingClauses(unittest.TestCase):
    """GP1.5: the source's own periods overlap in the Richards Bay row; they are not chained."""

    def test_richards_bay_breaks_are_in_date_order_and_chained(self):
        cur, br = breaks(COAL_ZAF)
        self.assertEqual([b["at"] for b in br], ["1990-01", "2002-01", "2006-01", "2017-02"])
        self.assertNotIn("2015-01", [b["at"] for b in br])
        for prev, b in zip(br, br[1:]):
            self.assertEqual(b["before"], prev["now"], b["at"])
        last = br[-1]
        self.assertEqual((last["now"], last["before"], last["to"]), ("thermal NAR netback assessment f.o.b. Richards Bay 6,000 kcal/kg", "thermal NAR", "2017-12"))
        self.assertIn("forward month 1", cur)  # the current basis stays the source's first clause

    def test_the_overlap_is_found_and_quoted_from_the_source(self):
        clauses = B.parse_clauses(COAL_ZAF)
        clash, dropped = B.overlapping(clauses)
        self.assertEqual([c["from"] for c in dropped], ["2015-01"])
        note = P.basis_note(breaks(COAL_ZAF)[0], clauses)
        self.assertIn("The dates in the source overlap", note)
        self.assertIn("\u201cCoal (South Africa), from January 2015, f.o.b. Richards Bay", note)
        self.assertIn("\u201cduring 2006-February 10, 2017 thermal NAR\u201d", note)

    def test_a_row_without_overlap_has_no_such_note(self):
        for text in (SOYBEANS, UREA, PALM, COCONUT, COAL_AUS, DUBAI, SILVER, HRW):
            self.assertEqual(B.overlapping(B.parse_clauses(text))[0], [], text[:25])
            self.assertNotIn("overlap", P.basis_note(breaks(text)[0], B.parse_clauses(text)))

    def test_periods_that_meet_in_one_month_do_not_overlap(self):
        # "February 10, 2017" ends a period and "February 13, 2017" starts the next one: the same month
        a = {"from": "2006-01", "to": "2017-02", "before": False}
        b = {"from": "2017-02", "to": "2017-12", "before": False}
        self.assertFalse(B._overlap(a, b))
        self.assertTrue(B._overlap(a, {"from": "2016-12", "to": None, "before": False}))

    def test_a_from_clause_runs_until_the_next_one_starts(self):
        # coconut oil: "from January 2025" and "from November 2024" are not an overlap
        self.assertEqual([b["at"] for b in breaks(COCONUT)[1]], ["1999-01", "2021-01", "2024-11", "2025-01"])

    def test_two_earlier_prior_clauses_chain_into_each_other(self):
        # silver: unrefined before 1962, Handy & Harman before July 1976, then the London fixing
        _, br = breaks(SILVER)
        self.assertEqual([(b["at"], b["before"], b["now"]) for b in br],
                         [("1962-01", "unrefined silver", "Handy & Harman"), ("1976-07", "Handy & Harman", "Silver (UK), 99.9% refined, London afternoon fixing")])

    def test_every_series_of_the_real_workbook_chains(self):
        path = os.path.join(ROOT, "raw", "worldbank", "CMO-Historical-Data-Monthly.xlsx")
        if not os.path.exists(path):
            self.skipTest("raw/ is not tracked: the workbook is not on this machine")
        p = P.Pink(path)
        overlapping = []
        for col, prefix in P.PINK_DESC.items():
            clauses = B.parse_clauses(B.find(p.descs, prefix))
            if B.overlapping(clauses)[0]:
                overlapping.append(col)
            br = B.basis_and_breaks(clauses, "1960-01", "2026-10")[1]
            self.assertEqual([b["at"] for b in br], sorted(b["at"] for b in br), col)
            for prev, b in zip(br, br[1:]):
                self.assertEqual(b["before"], prev["now"], f"{col} {b['at']}")
        # the rows whose own dates overlap: the coal row, and the barley row since M-023 published it ("from May 2012 onwards; during
        # 1980 - 2012 April Canadian ...": the atlas draws no break from the clause that starts inside another period)
        self.assertEqual(overlapping, ["Coal, South African", "Barley"])

    def test_every_built_series_chains(self):
        for m in jload("index.json"):
            br = m.get("breaks", [])
            self.assertEqual([b["at"] for b in br], sorted(b["at"] for b in br), m["id"])
            for prev, b in zip(br, br[1:]):
                self.assertEqual(b["before"], prev["now"], f"{m['id']} {b['at']}")
        coal = {m["id"]: m for m in jload("index.json")}["coal-zaf-m"]
        self.assertIn("overlap", coal["basis"])
        self.assertEqual([b["at"] for b in coal["breaks"]], ["1990-01", "2002-01", "2006-01", "2017-02"])


class IronOre(unittest.TestCase):
    def test_spot_starts_where_the_sheet_says(self):
        self.assertEqual(P.contract_split(IRON), "2006-01")
        with self.assertRaises(P.BuildError):
            P.contract_split("Iron ore, spot in US dollar/dry ton.")

    def test_contract_years_are_their_own_annual_series(self):
        old = [(f"{y}-{m:02d}", 10.0 + (y - 1960)) for y in range(1960, 2006) for m in range(1, 13)]
        old[(1965 - 1960) * 12 + 4] = ("1965-05", 99.0)  # one month of 1965 differs in the source
        doc, meta = P._contract_series(old, IRON, "Updated on November 03, 2026")
        self.assertEqual((doc["freq"], doc["start"], len(doc["v"])), ("A", "1960", 46))
        self.assertEqual(doc["v"][5], 15.0)  # the value of eleven months, not the odd one
        self.assertEqual(meta["unit"], "US cents/dmtu")
        self.assertTrue(meta["closed"])
        self.assertIn("May 1965 reads 99 in the source", meta["basis"])
        self.assertEqual([b["at"] for b in meta["breaks"]], ["1987-01"])
        with self.assertRaises(P.BuildError):
            bad = [(m, v) for m, v in old]
            for i in range(0, 12, 2):
                bad[i] = (bad[i][0], 1.0 + i)  # a year of real monthly variation is not an annual price
            P._contract_series(bad, IRON, "")

    def test_built_data_never_joins_the_two_bases(self):
        idx = {m["id"]: m for m in jload("index.json")}
        spot, contract = idx["iron-ore-m"], idx["iron-ore-contract-a"]
        self.assertEqual(spot["start"], "2006-01")
        self.assertEqual(spot["unit"], "USD/dry t")
        self.assertEqual((contract["freq"], contract["unit"], contract["start"], contract["end"]), ("A", "US cents/dmtu", "1960", "2005"))
        doc = jload("iron-ore-contract-a.json")
        self.assertEqual(len(doc["v"]), 46)
        self.assertEqual(doc["v"][2005 - 1960], 65.0)
        self.assertEqual(jload("iron-ore-m.json")["v"][0], 67.2)
        self.assertEqual([b["at"] for b in spot["breaks"]], ["2008-12"])  # 63.5% Fe to 62% Fe


class AnnualRuns(unittest.TestCase):
    def test_years_of_twelve_identical_values(self):
        v = [5.0] * 12 + [1.0, 2.0] * 6 + [7.0] * 12 + [7.0] * 12 + [3.0] * 5
        self.assertEqual(P.annual_runs("1990-01", v), [[1990, 1990], [1992, 1993]])

    def test_a_partial_year_is_not_a_run(self):
        self.assertEqual(P.annual_runs("1990-07", [4.0] * 18), [[1991, 1991]])

    def test_none_is_not_a_value(self):
        self.assertEqual(P.annual_runs("1990-01", [None] * 12), [])

    def test_counts_on_the_built_files(self):
        idx = {m["id"]: m for m in jload("index.json")}
        self.assertEqual(idx["urea-m"]["annual"], [[1960, 1976]])
        self.assertEqual(idx["ttf-m"]["annual"], [[1960, 1990]])
        self.assertEqual(idx["gold-m"]["annual"], [[1960, 1967]])
        self.assertNotIn("annual", idx["copper-m"])


class BoardStats(unittest.TestCase):
    def test_daily_changes_and_range(self):
        times = [date(2025, 11, 17), date(2025, 12, 31), date(2026, 8, 17), date(2026, 10, 16), date(2026, 11, 10), date(2026, 11, 17)]
        st = P.board_stats("D", times, [80, 100, 120, 140, 150, 165])
        self.assertEqual(st["last"], {"v": 165, "t": "2026-11-17"})
        self.assertEqual(st["chg"], {"m": 17.86, "q": 37.5, "ytd": 65.0, "y": 106.25, "w": 10.0})
        # the 52-week window starts after 17 Nov 2025, so the year-ago price is outside it
        self.assertEqual(st["rng"], {"lo": 100, "hi": 165, "pos": 1.0})

    def test_a_reference_too_far_back_gives_no_change(self):
        st = P.board_stats("D", [date(2026, 11, 17), date(2026, 11, 3)], [165, 150])
        self.assertNotIn("w", st.get("chg", {}))  # nothing within 7 days before 10 Nov
        self.assertEqual(P.board_stats("D", [date(2026, 11, 17)], [165])["rng"], {"lo": 165, "hi": 165})

    def test_monthly_changes_and_range(self):
        times = P.month_times("2025-10", 13)
        st = P.board_stats("M", times, [50, 60, 70, 80, 90, 100, 110, 120, 130, 140, 150, 160, 170])
        self.assertEqual(st["last"], {"v": 170, "t": "2026-10"})
        self.assertEqual(st["chg"], {"m": 6.25, "q": 21.43, "ytd": 142.86, "y": 240.0})
        self.assertEqual(st["rng"], {"lo": 60, "hi": 170, "pos": 1.0})

    def test_trailing_gaps_and_non_positive_references(self):
        st = P.board_stats("M", P.month_times("2026-08", 4), [0, 0, 20, None])
        self.assertEqual(st["last"]["t"], "2026-10")
        self.assertNotIn("chg", st)  # a zero reference gives no percentage
        self.assertIsNone(P.board_stats("M", P.month_times("2026-08", 2), [None, None]))

    def test_month_arithmetic_stops_at_the_end_of_a_short_month(self):
        self.assertEqual(P._add_months(date(2026, 3, 31), -1), date(2026, 2, 28))
        self.assertEqual(P._add_months(date(2026, 1, 15), -12), date(2025, 1, 15))

    def test_built_index_carries_the_board(self):
        idx = jload("index.json")
        for m in idx:
            if m["freq"] in ("D", "M"):
                self.assertIn("stats", m, m["id"])
                self.assertEqual(m["stats"]["last"]["t"][:7], m["end"][:7], m["id"])
                self.assertEqual("w" in m["stats"].get("chg", {}) or m["freq"] == "M", True, m["id"])
        wti = next(m for m in idx if m["id"] == "wti-d")
        doc = jload("wti-d.json")
        self.assertEqual(wti["stats"]["last"]["v"], doc["v"][-1])


class Freshness(unittest.TestCase):
    def meta(self, sid, freq, end, s="eia-spot", **kw):
        return {"id": sid, "freq": freq, "end": end, "s": s, **kw}

    def test_a_daily_series_that_stopped_is_reported(self):
        metas = [self.meta("a-d", "D", "2026-11-17"), self.meta("b-d", "D", "2026-09-30")]
        late = P.check_freshness(metas, date(2026, 11, 23))
        self.assertEqual([(s, i) for s, i, _ in late], [("eia-spot", "b-d")])

    def test_a_week_old_daily_series_is_not_late(self):
        self.assertEqual(P.check_freshness([self.meta("a-d", "D", "2026-11-17")], date(2026, 11, 30)), [])

    def test_a_monthly_series_is_late_when_the_next_month_is_overdue(self):
        m = [self.meta("a-m", "M", "2026-10", "wb-pink")]
        self.assertEqual(P.check_freshness(m, date(2026, 12, 14)), [])
        self.assertEqual(len(P.check_freshness(m, date(2026, 12, 16))), 1)

    def test_a_series_far_behind_its_source_is_late_even_when_the_file_is_new(self):
        metas = [self.meta("a-m", "M", "2026-10", "wb-pink"), self.meta("b-m", "M", "2026-02", "wb-pink")]
        late = P.check_freshness(metas, date(2026, 11, 23))
        self.assertEqual([i for _, i, _ in late], ["b-m"])

    def test_closed_hidden_and_annual_series_are_not_checked(self):
        metas = [self.meta("c-a", "A", "2005", "wb-pink", closed=True), self.meta("r-a", "A", "2025", "wb-pink", hidden=True),
                 self.meta("x-m", "M", "2005-12", "wb-pink", closed=True)]
        self.assertEqual(P.check_freshness(metas, date(2026, 11, 23)), [])

    def test_message_per_source(self):
        out = P.stale_by_source([self.meta("b-d", "D", "2026-09-30"), self.meta("a-m", "M", "2026-01", "wb-pink")], date(2026, 11, 23))
        self.assertEqual(sorted(out), ["eia-spot", "wb-pink"])
        self.assertIn("b-d ends 2026-09-30", out["eia-spot"])

    def test_the_built_index_has_no_late_series(self):
        idx = jload("index.json")
        # the checkout date is not the build date: a fixed date
        late = P.check_freshness(idx, date(2026, 11, 23))
        self.assertEqual(late, [])


def price_value(col, m):
    """The value of Monthly Prices column `col` (0-based among the mapped columns) in month number m: distinct per column."""
    return 100.0 * (col + 1) + m * 0.01


def index_value(label, m):
    """The value of the Monthly Indices column `label` in month number m: distinct per column and from every price."""
    known = list(P.INDEX_SERIES)
    return 90000.0 + 1000.0 * (known.index(label) if label in known else len(known)) + m * 0.01


def workbook(path, header_overrides=None, drop_description=None, index_order=None, index_months=None, index_title=None, cells=None):
    """A minimal Pink Sheet workbook with every mapped column, description row and index column. Every column of
    every sheet holds its own numbers, so a series read from the wrong column or the wrong sheet is seen. The header
    of Monthly Indices is spread over four rows, as in the real workbook (a column is named by the text above it).
    `cells` puts what it holds in a cell instead: {(sheet, column label, month number counted from 1960M01): content}."""
    cells = cells or {}
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Monthly Prices"
    cols = ["Crude oil, Brent"] + [c for c in P.PINK if c != "Crude oil, Brent"]
    header = {c: c for c in cols}
    header.update(header_overrides or {})
    ws.append(["World Bank Commodity Price Data (The Pink Sheet)"])
    ws.append(["Updated on November 03, 2026"])
    ws.append([None] + [header[c] for c in cols])
    ws.append([None] + ["($/mt)"] * len(cols))
    n = 0
    for y in range(1960, 2027):
        for m in range(1, 13):
            # iron ore repeats one value over the twelve months of a year, as its contract years do in the sheet
            ws.append([f"{y}M{m:02d}"] + [cells.get(("Monthly Prices", cols[j], n), price_value(j, n // 12 * 12 if cols[j] == "Iron ore, cfr spot" else n))
                                           for j in range(len(cols))])
            n += 1
    wi = wb.create_sheet("Monthly Indices")
    labels = list(index_order or P.INDEX_SERIES)
    wi.append(["World Bank Commodity Price Data (The Pink Sheet)"])
    wi.append([index_title or "monthly indices based on nominal US dollars, 2010=100, 1960 to present"])
    wi.append(["(monthly series are available only in nominal US dollar terms)"])
    wi.append(["Updated on November 03, 2026"])
    for level in range(4):  # the label of column j sits on the row of its level: the header is a staircase
        wi.append([None] + [(label + (" **" if level == 0 else "") if k % 4 == level else None) for k, label in enumerate(labels)])
    n = 0
    for y in range(1960, 2027):
        for m in range(1, 13):
            if index_months is None or n < index_months:
                wi.append([f"{y}M{m:02d}"] + [cells.get(("Monthly Indices", label, n), index_value(label, n)) for label in labels])
            n += 1
    wd = wb.create_sheet("Description")
    rows = list(P.PINK_DESC.values()) + [P.IRON_ORE_ROW]
    for r in rows:
        if r != drop_description:
            wd.append([None, (IRON if r == P.IRON_ORE_ROW else r + " (description text of the row)"), None] + [None] * 16 + ["Source"])
    wb.save(path)


class WorkbookShape(unittest.TestCase):
    def check(self, **kw):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "w.xlsx")
            workbook(p, **kw)
            return P.Pink(p).check()

    def test_a_complete_workbook_has_no_problem(self):
        self.assertEqual(self.check(), [])

    def test_decorations_of_the_header_do_not_matter(self):
        self.assertEqual(self.check(header_overrides={"Urea": "Urea ", "Potassium chloride": "Potassium chloride **", "Coal, South African": "Coal, South African **"}), [])
        self.assertEqual(P.norm("Rice, Thai 5% "), "Rice, Thai 5%")

    def test_one_renamed_column_is_a_problem(self):
        problems = self.check(header_overrides={"Urea": "Urea (prill)"})
        self.assertEqual(problems, ["column 'Urea' missing"])

    def test_one_missing_description_row_is_a_problem(self):
        problems = self.check(drop_description="Sunflower oil")
        self.assertEqual(len(problems), 1)
        self.assertIn("Sunflower oil", problems[0])

    def test_the_download_check_refuses_it(self):
        import fetch_prices  # noqa: F401  (pipeline/prices on the path)

        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "w.xlsx")
            workbook(p, header_overrides={"Urea": "Urea (prill)"})
            with self.assertRaises(ValueError) as e:
                fetch_prices.check_pink(p)
            self.assertIn("missing", str(e.exception))

    def test_every_column_of_the_real_workbook_is_mapped_or_left_out_on_purpose(self):
        path = os.path.join(ROOT, "raw", "worldbank", "CMO-Historical-Data-Monthly.xlsx")
        if not os.path.exists(path):
            self.skipTest("raw/ is not tracked: the workbook is not on this machine")
        p = P.Pink(path)
        self.assertEqual(p.check(), [])
        unknown = [c for c in p.header if c not in P.PINK and c not in P.PINK_LEFT_OUT]
        self.assertEqual(unknown, [])


class UsgsPrices(unittest.TestCase):
    HEAD = "MCS chapter,Section,Commodity,Country,Statistics,Statistics_detail,Unit,Year,Value,Notes,Is critical mineral 2025,Other notes\n"

    def csv(self, rows):
        body = ""
        for com, stat, detail, year, value, notes in rows:
            body += f'X,Salient Statistics\u2014United States,{com},United States,{stat},"{detail}",dollars per metric ton,{year},"{value}","{notes}",No,"(Data)"\n'
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "MCS2026_Commodities_Data.csv")
            with open(p, "wb") as f:
                f.write((self.HEAD + body).encode("cp1252"))
            return P.usgs_series(p)

    def test_annual_prices_keep_the_files_unit_and_mark_the_estimated_year(self):
        detail = "Price, annual average-real, battery-grade lithium carbonate, dollars per metric ton"
        rows = [("Lithium", "Price", detail, y, v, n) for y, v, n in
                [(2021, "11,700", "Source: Benchmark."), (2022, "63,700", "Source: Benchmark."), (2023, "39,000", "Source: Benchmark."),
                 (2024, "11,800", "Source: Benchmark."), (2025, "9,000", "Estimated. -- Source: Benchmark.")]]
        rows.append(("Lithium", "Production", "Production", 2021, "1", ""))  # not a price
        found, missing = self.csv(rows)
        doc, meta = next((d, m) for d, m in found if m["id"] == "usgs-lithium-carbonate-a")
        self.assertEqual((doc["freq"], doc["start"], doc["v"]), ("A", "2021", [11700.0, 63700.0, 39000.0, 11800.0, 9000.0]))
        self.assertEqual((meta["unit"], meta["s"], meta["est"]), ("USD/t", "usgs-mcs", [["2025-01", "2025-12"]]))
        self.assertIn("battery-grade lithium carbonate", meta["basis"])
        self.assertNotIn("Estimated", meta["basis"])
        self.assertIn("usgs-manganese-ore-a", missing)  # no rows for it in this file: said, not skipped silently

    def test_a_series_with_a_hole_in_its_years_is_refused(self):
        detail = "Price, average, dollars per kilogram: Dysprosium oxide, 99.5% minimum"
        rows = [("Dysprosium", "Price", detail, y, "5", "") for y in (2021, 2022, 2024)]
        found, missing = self.csv(rows)
        self.assertIn("usgs-dy-oxide-a", missing)

    def test_annual_board_figures(self):
        st = P.board_stats("A", [date(2023, 1, 1), date(2024, 1, 1), date(2025, 1, 1)], [100.0, 120.0, 90.0])
        self.assertEqual(st, {"last": {"v": 90.0, "t": "2025"}, "chg": {"y": -25.0}})

    def test_built_files(self):
        idx = {m["id"]: m for m in jload("index.json")}
        with open(os.path.join(ROOT, "data", "commodities", "index.json"), encoding="utf-8") as f:
            commodities = {c["id"] for c in json.load(f)}
        usgs = [m for m in idx.values() if m["s"] == "usgs-mcs"]
        self.assertEqual(len(usgs), len(P.USGS_PRICES))
        for m in usgs:
            self.assertIn(m["k"], commodities, m["id"])  # a page to link to
            self.assertEqual(m["freq"], "A")
            self.assertEqual([m["start"], m["end"]], ["2021", "2025"])
        self.assertEqual(jload("usgs-lithium-carbonate-a.json")["v"], [11700.0, 63700.0, 39000.0, 11800.0, 9000.0])
        self.assertEqual(jload("usgs-alumina-import-a.json")["v"][0], 462.0)
        self.assertEqual({m["k"] for m in usgs}, {"lithium", "manganese", "rare-earths", "bauxite", "cobalt", "pgm",
                                                      "chromium", "ferro-alloys", "ferrous-scrap", "molybdenum", "graphite",
                                                      "sulphur", "urea", "steel"})  # the five before the last two: FNCC, GNC3.5; sulphur and ammonia (urea page): FNCD, D5; steel: the index of the steel mill products


class WeeklyJobRecordsFrozenSeries(unittest.TestCase):
    """fetch_prices.main() with the network and the build stubbed: what it records in data/_status for a series that froze."""

    class FakeStatus:
        def __init__(self):
            self.calls = []

        def get(self, source):
            return {}

        def record_success(self, source, **kw):
            self.calls.append(("ok", source))

        def record_failure(self, source, error, **kw):
            self.calls.append(("fail", source, str(error)))

    def run_job(self, late, build_error=None):
        import fetch_prices as F

        fake = self.FakeStatus()
        saved = {k: getattr(F, k) for k in ("status", "fetch_pink", "fetch_eia", "fetch_fx", "fetch_freight", "rebuild", "late_series")}
        try:
            F.status = fake
            F.fetch_pink = lambda stage: ({"records": 800, "data_to": "2026-10", "state": {}}, None)
            F.fetch_eia = lambda stage: ({"records": 9, "data_to": "2026-11-17", "state": {"last": {}}}, None, 8)
            F.fetch_fx = lambda stage: (None, "not tested here", False)  # the rates would be downloaded: test_fx_ecb.py
            F.fetch_freight = lambda stage: {s: (None, None, False) for s in F.FREIGHT_SOURCES}
            F.late_series = lambda: late

            def rebuild():
                if build_error:
                    raise RuntimeError(build_error)

            F.rebuild = rebuild
            with open(os.devnull, "w") as dn, __import__("contextlib").redirect_stdout(dn):
                F.main()
        finally:
            for k, v in saved.items():
                setattr(F, k, v)
        return [c for c in fake.calls if c[1] in ("wb-pink", "eia-spot")]  # the freight sources: test_freight_indicators.py

    def test_nothing_late_is_a_success(self):
        self.assertEqual(self.run_job({}), [("ok", "wb-pink"), ("ok", "eia-spot")])

    def test_a_frozen_eia_series_is_a_failure_even_though_the_download_worked(self):
        calls = self.run_job({"eia-spot": "late series: wti-d ends 2026-09-30, 54 days ago"})
        self.assertEqual(calls[0], ("ok", "wb-pink"))
        self.assertEqual(calls[1][:2], ("fail", "eia-spot"))
        self.assertIn("wti-d", calls[1][2])

    def test_a_frozen_pink_series_is_a_failure(self):
        calls = self.run_job({"wb-pink": "late series: copper-m ends 2026-01"})
        self.assertEqual(calls[0][:2], ("fail", "wb-pink"))
        self.assertIn("copper-m", calls[0][2])

    def test_a_failed_build_is_recorded_for_both_sources(self):
        calls = self.run_job({}, build_error="build_prices failed: pink sheet does not have the expected shape")
        self.assertEqual([c[:2] for c in calls], [("fail", "wb-pink"), ("fail", "eia-spot")])
        self.assertIn("expected shape", calls[0][2])

    def test_late_series_reads_the_index_and_alerts_the_freight_sources_too(self):
        import fetch_prices as F

        with tempfile.TemporaryDirectory() as d:
            idx = [{"id": "x-d", "freq": "D", "s": "eia-spot", "end": "2020-01-01", "k": "k"},
                   {"id": "freight-ppi-m", "freq": "M", "s": "bls", "end": "2020-01", "k": "freight"},
                   {"id": "other-m", "freq": "M", "s": "elsewhere", "end": "2020-01", "k": "k"}]
            with open(os.path.join(d, "index.json"), "w") as f:
                json.dump(idx, f)
            saved = F.DATA_PRICES
            F.DATA_PRICES = d
            try:
                with open(os.devnull, "w") as dn, __import__("contextlib").redirect_stdout(dn):
                    late = F.late_series()
            finally:
                F.DATA_PRICES = saved
        self.assertEqual(sorted(late), ["bls", "eia-spot"])


class CheckoutWithoutTheOtherDownloads(unittest.TestCase):
    """CI has no raw/ at the start: the annual workbook and the USGS file are absent, and the build keeps the series
    it cannot rebuild (real prices, USGS prices) from the previous files instead of dropping them."""

    def test_old_series_survive_and_stay_linked(self):
        import shutil

        pink = os.path.join(ROOT, "raw", "worldbank", "CMO-Historical-Data-Monthly.xlsx")
        eia = os.path.join(ROOT, "raw", "eia-spot")
        if not (os.path.exists(pink) and os.path.isdir(eia)):
            self.skipTest("raw/ is not tracked: the downloads are not on this machine")
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "prices")
            shutil.copytree(DATA, out)
            before = {m["id"]: m for m in jload("index.json")}
            saved = (P.OUT, P.usgs_file, sys.argv)
            P.OUT, P.usgs_file, sys.argv = out, (lambda _d: None), ["build_prices.py", pink, eia, os.path.join(d, "no-annual.xlsx")]
            try:
                with open(os.devnull, "w") as dn, __import__("contextlib").redirect_stdout(dn):
                    P.main()
            finally:
                P.OUT, P.usgs_file, sys.argv = saved
            with open(os.path.join(out, "index.json"), encoding="utf-8") as f:
                after = {m["id"]: m for m in json.load(f)}
        self.assertEqual(sorted(after), sorted(before))
        self.assertEqual(after["copper-m"]["real"], "copper-real-a")
        self.assertEqual(after["brent-d"]["real"], "brent-real-a")
        self.assertEqual(after["usgs-lithium-carbonate-a"]["stats"], before["usgs-lithium-carbonate-a"]["stats"])
        self.assertEqual(after["copper-m"], before["copper-m"])


class Validation(unittest.TestCase):
    def test_a_negative_last_price_is_a_price(self):
        self.assertTrue(P.valid([1.0] * 30 + [-36.98], "D"))

    def test_too_short_or_not_a_number_is_rejected(self):
        self.assertFalse(P.valid([1.0] * 10, "M"))
        self.assertFalse(P.valid([1.0] * 30 + [float("nan")], "M"))
        self.assertTrue(P.valid([1.0] * 12, "A"))

    def test_numbers_in_cells(self):
        self.assertEqual(P.num("1,234.5"), 1234.5)
        self.assertIsNone(P.num("…"))
        self.assertIsNone(P.num(".."))
        self.assertIsNone(P.num(True))


class BuiltData(unittest.TestCase):
    def setUp(self):
        self.idx = jload("index.json")
        self.by = {m["id"]: m for m in self.idx}

    def test_every_listed_series_has_a_file_of_the_same_range(self):
        for m in self.idx:
            doc = jload(m["id"] + ".json")
            self.assertEqual(doc["freq"], m["freq"], m["id"])
            if m["freq"] == "D":
                self.assertEqual(doc["d"], sorted(set(doc["d"])), m["id"])
                self.assertEqual(len(doc["d"]), len(doc["v"]), m["id"])
            elif m["freq"] == "M":
                self.assertEqual(doc["start"], m["start"], m["id"])
                y, mo = int(m["start"][:4]), int(m["start"][5:7])
                n = len(doc["v"]) - 1
                self.assertEqual(f"{y + (mo - 1 + n) // 12}-{(mo - 1 + n) % 12 + 1:02d}", m["end"], m["id"])
            else:
                self.assertEqual(int(m["end"]) - int(m["start"]) + 1, len(doc["v"]), m["id"])

    def test_the_documented_basis_changes_are_there(self):
        at = lambda sid: [b["at"] for b in self.by[sid].get("breaks", [])]  # noqa: E731
        self.assertIn("2020-01", at("potash-m"))
        self.assertIn("2022-03", at("urea-m"))
        self.assertIn("2025-01", at("soybeans-m"))
        self.assertIn("2025-01", at("soymeal-m"))
        self.assertIn("2025-01", at("soyoil-m"))
        self.assertEqual(at("palm-oil-m")[-4:], ["2021-01", "2024-11", "2025-02", "2026-01"])
        self.assertIn("2025-06", at("gold-m"))
        self.assertIn("2020-07", at("wheat-hrw-m"))
        self.assertIn("2022-02", at("coal-aus-m"))
        self.assertIn("1985-01", at("dubai-m"))

    def test_every_pink_series_has_a_basis(self):
        for m in self.idx:
            if m["s"] == "wb-pink" and not m.get("hidden"):
                self.assertTrue(m.get("basis"), m["id"])
            if m["s"] == "eia-spot":
                self.assertIn("EIA series", m["basis"], m["id"])

    def test_estimates_of_the_source_are_kept(self):
        self.assertEqual(self.by["coal-zaf-m"]["est"][0], ["2022-06", "2022-11"])
        # the Description sheet says "recent two months' averages are estimates": the two newest months of the series, whichever they are
        end = self.by["lng-japan-m"]["end"]
        y, mo = int(end[:4]), int(end[5:7])
        previous = f"{y - (mo == 1)}-{(mo - 2) % 12 + 1:02d}"
        self.assertEqual(self.by["lng-japan-m"]["est"], [[previous, end]])

    def test_real_prices_name_their_deflator(self):
        reals = [m for m in self.idx if m.get("hidden")]
        self.assertGreater(len(reals), 30)
        for m in reals:
            self.assertEqual(m["freq"], "A")
            self.assertIn("2010", m["unit"])
            self.assertIn("Manufacturers Unit Value Index", m["basis"])
            self.assertIn(m["realOf"] + "", self.by)
            self.assertEqual(self.by[m["realOf"]]["real"], m["id"])
        self.assertIn("muv-a", self.by)
        self.assertEqual(self.by["iron-ore-real-a"]["start"], "2006")  # the contract years are not deflated into the spot series

    def test_a_commodity_still_opens_on_its_original_benchmark(self):
        # the pages and the event pages open the first series of a commodity: added series come after it
        first = {}
        for m in self.idx:
            if not m.get("hidden"):
                first.setdefault(m["k"], m["id"])
        for k, sid in [("crude-oil", "brent-d"), ("natural-gas", "hh-d"), ("rice", "rice-thai-m"), ("sugar", "sugar-m"), ("phosphate", "dap-m"),
                       ("iron-ore", "iron-ore-m"), ("pgm", "platinum-m"), ("coffee", "arabica-m"), ("thermal-coal", "coal-aus-m")]:
            self.assertEqual(first[k], sid, k)

    def test_indices_and_new_series(self):
        self.assertEqual(len([m for m in self.idx if m["id"].startswith("idx-")]), 16)
        for sid in ("rice-thai25-m", "rice-viet-m", "sunflower-oil-m", "tsp-m", "sugar-eu-m", "sugar-us-m", "crude-avg-m"):
            self.assertIn(sid, self.by)
        # sunflower oil had no page in the atlas (grouped, not linked: family "softs"); the sunflower page (M-023) now holds it
        self.assertEqual(self.by["sunflower-oil-m"]["k"], "sunflower")
        self.assertNotIn("fam", self.by["sunflower-oil-m"])
        self.assertNotIn("fam", self.by["copper-m"])

    def test_the_series_that_existed_keep_their_numbers(self):
        # the other 44 files of the first build are unchanged; only iron ore was cut at the start of the spot series
        doc = jload("copper-m.json")
        end = self.by["copper-m"]["end"]  # one value a month from January 1960 to the newest month, whichever it is
        self.assertEqual((doc["start"], len(doc["v"])), ("1960-01", (int(end[:4]) - 1960) * 12 + int(end[5:7])))


class IndexColumnsAreRead(unittest.TestCase):
    """GP1.1: the 16 index series hold the columns of 'Monthly Indices', found by the text above them."""

    def build(self, **kw):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "w.xlsx")
            workbook(path, **kw)
            p = P.Pink(path)
            problems = p.check()
            if problems:  # main() refuses such a workbook before it writes anything (test below)
                return p, problems, {}
            return p, problems, {m["id"]: (doc, m) for doc, m in P.pink_series(p)}

    def test_each_index_series_is_its_own_column_of_the_index_sheet(self):
        _, problems, built = self.build()
        self.assertEqual(problems, [])
        for k, (label, (sid, _)) in enumerate(P.INDEX_SERIES.items()):
            doc, meta = built[sid]
            self.assertEqual(len(doc["v"]), 67 * 12, sid)
            self.assertEqual(doc["start"], "1960-01", sid)
            self.assertEqual(doc["v"][0], index_value(label, 0), sid)
            self.assertEqual(doc["v"][-1], index_value(label, 67 * 12 - 1), sid)
            self.assertEqual(meta["unit"], "index (2010 = 100)")
            # never the 'Monthly Prices' column of the same position
            self.assertNotEqual(doc["v"][0], price_value(k + 1, 0), sid)

    def test_a_column_is_found_by_its_header_not_by_its_position(self):
        order = list(reversed(list(P.INDEX_SERIES)))
        _, problems, built = self.build(index_order=order)
        self.assertEqual(problems, [])
        for label, (sid, _) in P.INDEX_SERIES.items():
            self.assertEqual(built[sid][0]["v"][0], index_value(label, 0), sid)  # index_value is keyed by the label

    def test_the_header_of_the_four_rows_is_read_as_one_name_per_column(self):
        p, _, _ = self.build()
        names = p.index_headers()
        self.assertEqual(sorted(names.values()), sorted(P.INDEX_SERIES))
        self.assertEqual(len(names), 16)

    def test_a_renamed_or_missing_index_column_refuses_the_workbook(self):
        order = list(P.INDEX_SERIES)
        order[3] = "Agricultural products"
        _, problems, _ = self.build(index_order=order)
        self.assertEqual(problems, ["Monthly Indices column 'Agriculture' missing"])

    def test_an_index_sheet_that_covers_other_months_than_the_price_sheet_is_refused(self):
        _, problems, _ = self.build(index_months=100)
        self.assertEqual(problems, ["Monthly Indices and Monthly Prices do not cover the same months"])

    def test_a_change_of_base_is_refused(self):
        _, problems, _ = self.build(index_title="monthly indices based on nominal US dollars, 2015=100")
        self.assertEqual(problems, ["Monthly Indices is no longer a 2010 = 100 index"])

    def test_the_build_exits_before_writing_anything(self):
        with tempfile.TemporaryDirectory() as d:
            path, out = os.path.join(d, "w.xlsx"), os.path.join(d, "out")
            workbook(path, index_months=100)
            saved = (P.OUT, sys.argv)
            P.OUT, sys.argv = out, ["build_prices.py", path, os.path.join(d, "no-eia")]
            try:
                with self.assertRaises(SystemExit) as e:
                    P.main()
            finally:
                P.OUT, sys.argv = saved
            self.assertIn("do not cover the same months", str(e.exception))
            self.assertEqual(os.listdir(out), [])

    def test_the_built_indices_are_on_the_base_the_atlas_says(self):
        for m in jload("index.json"):
            if m["id"].startswith("idx-") or m["id"] == "ng-index-m":
                doc = jload(m["id"] + ".json")
                base = [v for i, v in enumerate(doc["v"]) if P.month_times(doc["start"], len(doc["v"]))[i].year == 2010]
                self.assertEqual(len(base), 12, m["id"])
                self.assertAlmostEqual(sum(base) / 12, 100.0, delta=0.5, msg=m["id"])
        muv = jload("muv-a.json")
        self.assertEqual(muv["v"][2010 - int(muv["start"])], 100)


def month_number(y, m):
    return (y - 1960) * 12 + m - 1


RICE25 = "Rice, Thai 25%"


class ZeroIsNoQuotation(unittest.TestCase):
    """The sheet of prices writes 0 (or an error value) where it has no quotation: such a month is a missing value, and the series says so."""

    def cells(self, errors=(), zeros=(), dots=()):
        c = {("Monthly Prices", RICE25, month_number(*ym)): "#VALUE!" for ym in errors}
        c.update({("Monthly Prices", RICE25, month_number(*ym)): 0 for ym in zeros})
        c.update({("Monthly Prices", RICE25, month_number(*ym)): "\u2026" for ym in dots})
        return c

    def built(self, cells=None):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "w.xlsx")
            workbook(path, cells=cells)
            p = P.Pink(path)
            self.assertEqual(p.check(), [])
            return {m["id"]: (doc, m) for doc, m in P.pink_series(p)}

    def feb_to_june_2008(self):
        return self.cells(errors=[(2008, 2)], zeros=[(2008, m) for m in range(3, 7)])

    def test_a_zero_and_an_error_value_are_months_without_a_value_and_nothing_else_moves(self):
        doc, meta = self.built(self.feb_to_june_2008())["rice-thai25-m"]
        j = list(P.PINK).index(RICE25)
        # the file has a month for every month of the sheet: the five stay in their place, empty
        self.assertEqual((doc["start"], len(doc["v"]), meta["end"]), ("1960-01", 67 * 12, "2026-12"))
        for m in range(1, 13):
            i = month_number(2008, m)
            want = None if 2 <= m <= 6 else price_value(j, i)
            self.assertEqual(doc["v"][i], want, f"2008-{m:02d}")
        self.assertEqual(len([v for v in doc["v"] if v is None]), 5)
        self.assertFalse([v for v in doc["v"] if v is not None and v <= 0])

    def test_the_basis_says_which_months_the_workbook_gives_no_price_for(self):
        plain = self.built()["rice-thai25-m"][1]["basis"]
        basis = self.built(self.feb_to_june_2008())["rice-thai25-m"][1]["basis"]
        self.assertNotIn("gives no price", plain)
        self.assertEqual(basis, plain + " The World Bank's workbook gives no price for February to June 2008 (an error value and four zeros in its sheet): shown as no value.")

    def test_the_months_and_the_counts_are_the_ones_found(self):
        cells = self.cells(errors=[(1988, 8), (1989, 6)], zeros=[(2008, 12), (2009, 1), (2009, 2), (2012, 5)])
        basis = self.built(cells)["rice-thai25-m"][1]["basis"]
        self.assertTrue(basis.endswith("The World Bank's workbook gives no price for August 1988, June 1989, December 2008 to February 2009 and May 2012 "
                                       "(two error values and four zeros in its sheet): shown as no value."), basis)
        one = self.built(self.cells(zeros=[(2010, 7)]))["rice-thai25-m"][1]["basis"]
        self.assertTrue(one.endswith("gives no price for July 2010 (a zero in its sheet): shown as no value."), one)

    def test_no_other_series_changes(self):
        base, new = self.built(), self.built(self.feb_to_june_2008())
        self.assertEqual(sorted(base), sorted(new))
        for sid in base:
            if sid != "rice-thai25-m":
                self.assertEqual(json.dumps(base[sid]), json.dumps(new[sid]), sid)

    def test_a_zero_at_an_end_of_the_column_is_not_in_the_series_and_is_not_a_gap(self):
        n = 67 * 12
        cells = {("Monthly Prices", RICE25, 0): 0, ("Monthly Prices", RICE25, 1): 0, ("Monthly Prices", RICE25, n - 1): 0}
        doc, meta = self.built(cells)["rice-thai25-m"]
        self.assertEqual((doc["start"], meta["end"], len(doc["v"])), ("1960-03", "2026-11", n - 3))
        self.assertNotIn("gives no price", meta["basis"])
        self.assertNotIn(None, doc["v"])

    def test_a_cell_the_sheet_marks_not_available_is_a_missing_value_and_is_not_said_to_be_an_error_or_a_zero(self):
        doc, meta = self.built(self.cells(dots=[(2000, 3)]))["rice-thai25-m"]
        self.assertIsNone(doc["v"][month_number(2000, 3)])
        self.assertNotIn("gives no price", meta["basis"])

    def test_an_index_may_be_zero(self):
        i = month_number(2001, 5)
        doc, meta = self.built({("Monthly Indices", "Agriculture", i): 0})["idx-agriculture-m"]
        self.assertEqual(doc["v"][i], 0)
        self.assertNotIn("gives no price", meta["basis"])

    def test_months_are_worded_in_runs(self):
        self.assertEqual(P.months_word(["2008-02"]), "February 2008")
        self.assertEqual(P.months_word(["2008-02", "2008-03", "2008-04"]), "February to April 2008")
        self.assertEqual(P.months_word(["2008-11", "2008-12", "2009-01"]), "November 2008 to January 2009")
        self.assertEqual(P.months_word(["1988-08", "1989-06", "2008-02", "2008-03"]), "August 1988, June 1989 and February to March 2008")
        self.assertEqual(P.gaps_sentence([]), "")
        self.assertIn("13 zeros", P.gaps_sentence([(f"2000-{m:02d}", "zero") for m in range(1, 13)] + [("2001-01", "zero")]))

    @staticmethod
    def read_all(folder):
        out = {}
        for n in os.listdir(folder):
            with open(os.path.join(folder, n), "rb") as f:
                out[n] = f.read()
        return out

    def test_only_reads_the_workbook_of_the_series_it_is_given_and_refuses_one_older_than_the_index(self):
        with tempfile.TemporaryDirectory() as tmp:
            path, out = os.path.join(tmp, "w.xlsx"), os.path.join(tmp, "prices")
            workbook(path, cells=self.feb_to_june_2008())
            shutil.copytree(DATA, out)
            saved = P.PINK_XLSX
            P.PINK_XLSX = path
            try:
                before = self.read_all(out)
                with open(os.path.join(out, "index.json")) as f:
                    idx = json.load(f)
                # the workbook of the test ends in December 2026: put the published entry one month after it and the run refuses
                mine = next(m for m in idx if m["id"] == "rice-thai25-m")
                end = mine["end"]
                mine["end"] = "2027-01"
                with open(os.path.join(out, "index.json"), "w") as f:
                    json.dump(idx, f, separators=(",", ":"))
                with self.assertRaises(P.OnlyError) as e:
                    P.only_mode(["rice-thai25-m"], out)
                self.assertIn("before the published series", str(e.exception))
                mine["end"] = end
                with open(os.path.join(out, "index.json"), "w") as f:
                    json.dump(idx, f, separators=(",", ":"))
                lines = P.only_mode(["rice-thai25-m"], out)
                after = self.read_all(out)
            finally:
                P.PINK_XLSX = saved
        changed = sorted(n for n in after if before.get(n) != after[n] and n != "index.json")
        self.assertEqual(changed, ["rice-thai25-m.json"], "the index is the only other file written")
        doc = json.loads(after["rice-thai25-m.json"])
        self.assertEqual([i for i, v in enumerate(doc["v"]) if v is None], [month_number(2008, m) for m in range(2, 7)])
        new = {m["id"]: m for m in json.loads(after["index.json"])}
        self.assertIn("gives no price for February to June 2008", new["rice-thai25-m"]["basis"])
        self.assertTrue(lines[-1].startswith(f"{len(new)} entries (1 written"), lines[-1])


class WorldBankPricesHoldNoZero(unittest.TestCase):
    """The published World Bank price series (not the indices, whose values are real at any sign): a month the workbook gives no price for is a missing value,
    never a 0 or a negative price. It holds in every state the weekly, monthly and yearly jobs leave: they rebuild these files with the same reader."""

    def test_no_value_at_or_below_zero(self):
        checked = 0
        for m in jload("index.json"):
            if m["s"] != "wb-pink" or m["k"] == "index":
                continue
            checked += 1
            low = [v for v in jload(m["id"] + ".json")["v"] if v is not None and v <= 0]
            self.assertEqual(low, [], f"{m['id']}: a price at or below zero")
        self.assertGreater(checked, 60)


class OpeningSeries(unittest.TestCase):
    """GP1.2: the series a commodity opens on is chosen, and a commodity with a monthly or daily series never opens on an annual one."""

    def setUp(self):
        self.idx = jload("index.json")

    def first(self):
        out = {}
        for m in self.idx:
            if not m.get("hidden"):
                out.setdefault(m["k"], m)
        return out

    def test_the_commodities_that_were_opening_on_the_wrong_series(self):
        first = self.first()
        self.assertEqual(first["bauxite"]["id"], "usgs-bauxite-import-a")  # bauxite, not alumina (a product)
        self.assertEqual(first["rare-earths"]["id"], "usgs-ndpr-oxide-a")  # NdPr oxide, not dysprosium
        # cobalt and molybdenum open on the IMF's monthly series: a commodity with a monthly series never opens on an annual one (the choice of the USGS cathode row is replaced)
        self.assertEqual(first["cobalt"]["id"], "imf-cobalt-m")
        self.assertEqual(first["molybdenum"]["id"], "imf-molybdenum-m")

    def test_every_commodity_with_more_than_one_series_has_its_choice_and_it_is_applied(self):
        count = {}
        for m in self.idx:
            if not m.get("hidden") and m["k"] not in ("index", "freight"):
                count[m["k"]] = count.get(m["k"], 0) + 1
        many = sorted(k for k, n in count.items() if n > 1)
        self.assertEqual(sorted(P.OPENS_ON), many, "OPENS_ON names exactly the commodities that have more than one series")
        first = self.first()
        for k in many:
            with self.subTest(k):
                self.assertEqual(first[k]["id"], P.OPENS_ON[k], k)
        self.assertEqual(P.opening_problems(self.idx), [])

    def test_the_choice_never_opens_on_an_annual_series_when_a_faster_one_exists(self):
        for k, sid in P.OPENS_ON.items():
            series = [m for m in self.idx if m["k"] == k and not m.get("hidden")]
            best = min("DMA".index(m["freq"]) for m in series)
            self.assertEqual("DMA".index(next(m for m in series if m["id"] == sid)["freq"]), best, k)

    def test_a_series_added_later_without_a_choice_is_reported(self):
        metas = [{"id": "a-m", "k": "x", "freq": "M"}, {"id": "b-m", "k": "x", "freq": "M"}, {"id": "c-a", "k": "y", "freq": "A"}]
        self.assertEqual(P.opening_problems(metas), [("x", "2 series and no entry in OPENS_ON")])
        self.assertEqual(P.opening_problems([{"id": "usgs-alumina-import-a", "k": "bauxite", "freq": "A"}, {"id": "usgs-bauxite-import-a", "k": "bauxite", "freq": "A"}]),
                         [("bauxite", "opens on usgs-alumina-import-a, not on usgs-bauxite-import-a")])

    def test_the_order_of_the_builder(self):
        metas = [{"id": "usgs-alumina-import-a", "k": "bauxite", "freq": "A"}, {"id": "usgs-bauxite-import-a", "k": "bauxite", "freq": "A"},
                 {"id": "z-m", "k": "crude-oil", "freq": "M"}, {"id": "wti-d", "k": "crude-oil", "freq": "D"}, {"id": "brent-d", "k": "crude-oil", "freq": "D"}]
        metas.sort(key=P.order_key)
        self.assertEqual([m["id"] for m in metas], ["usgs-bauxite-import-a", "usgs-alumina-import-a", "brent-d", "wti-d", "z-m"])


class ClosedSeries(unittest.TestCase):
    """GP1.4: a series its publisher stopped is closed once, not a failure for ever."""

    def meta(self, sid, end, freq="M", s="wb-pink", **kw):
        return {"id": sid, "freq": freq, "end": end, "s": s, **kw}

    def test_a_monthly_series_seven_months_behind_its_source_is_closed(self):
        metas = [self.meta("a-m", "2026-10"), self.meta("tin-m", "2026-03"), self.meta("late-m", "2026-04")]
        self.assertEqual(P.mark_closed(metas), ["tin-m"])  # 7 months behind; 6 months behind is only late
        self.assertTrue(metas[1]["closed"])
        self.assertNotIn("closed", metas[2])

    def test_the_closed_series_no_longer_raises_the_freeze_alert_but_a_late_one_does(self):
        metas = [self.meta("a-m", "2026-10"), self.meta("tin-m", "2026-02"), self.meta("late-m", "2026-05")]
        today = date(2026, 11, 23)
        self.assertEqual([i for _, i, _ in P.check_freshness(metas, today)], ["tin-m", "late-m"])  # before the closing
        P.mark_closed(metas)
        self.assertEqual([i for _, i, _ in P.check_freshness(metas, today)], ["late-m"])  # a late series keeps its alert
        later = [i for _, i, _ in P.check_freshness(metas, date(2028, 1, 1))]
        self.assertIn("late-m", later)
        self.assertNotIn("tin-m", later)  # still not reported in a year
        self.assertEqual(P.stale_by_source(metas, today).keys(), {"wb-pink"})

    def test_a_source_that_is_late_as_a_whole_closes_nothing(self):
        metas = [self.meta("a-m", "2026-01"), self.meta("b-m", "2026-02")]  # the whole Pink Sheet is old
        self.assertEqual(P.mark_closed(metas), [])
        self.assertEqual(len(P.check_freshness(metas, date(2026, 11, 23))), 2)

    def test_a_daily_series_is_closed_after_120_days_behind_its_source(self):
        metas = [self.meta("a-d", "2026-11-17", "D", "eia-spot"), self.meta("b-d", "2026-07-20", "D", "eia-spot"), self.meta("c-d", "2026-07-10", "D", "eia-spot")]
        self.assertEqual(P.mark_closed(metas), ["c-d"])

    def test_annual_hidden_and_other_sources_are_left_alone(self):
        metas = [self.meta("a-m", "2026-10"), self.meta("x-a", "2005", "A", closed=True), self.meta("r-a", "2020", "A", hidden=True),
                 self.meta("f-m", "2020-01", s="fred")]
        self.assertEqual(P.mark_closed(metas), [])
        self.assertTrue(metas[1]["closed"])

    def test_a_series_that_resumes_is_no_longer_closed(self):
        metas = [self.meta("a-m", "2026-10"), self.meta("tin-m", "2026-10", closed=True)]
        P.mark_closed(metas)
        self.assertNotIn("closed", metas[1])

    def test_the_weekly_job_reports_the_closing_once(self):
        import fetch_prices as F

        class Status:
            def __init__(self):
                self.entries, self.calls = {}, []

            def get(self, source):
                return self.entries.get(source, {})

            def record_success(self, source, records=None, data_to=None, note="updated", state=None):
                self.calls.append(("ok", source, note))
                self.entries[source] = {"state": {**(self.entries.get(source, {}).get("state") or {}), **(state or {})}}

            def record_failure(self, source, error, **kw):
                self.calls.append(("fail", source, str(error)))

        fake = Status()
        saved = {k: getattr(F, k) for k in ("status", "fetch_pink", "fetch_eia", "fetch_fx", "fetch_freight", "rebuild", "late_series", "closed_series")}
        try:
            F.status = fake
            F.fetch_pink = lambda stage: ({"records": 800, "data_to": "2026-10", "state": {}}, None)
            F.fetch_eia = lambda stage: ({"records": 9, "data_to": "2026-11-17", "state": {"last": {}}}, None, 8)
            F.fetch_fx = lambda stage: (None, "not tested here", False)  # the rates would be downloaded: test_fx_ecb.py
            F.fetch_freight = lambda stage: {s: (None, None, False) for s in F.FREIGHT_SOURCES}
            F.rebuild = lambda: None
            F.late_series = lambda: {}  # a closed series is not late
            F.closed_series = lambda: {"wb-pink": {"tin-m": "2026-02"}}
            for _ in range(2):
                with open(os.devnull, "w") as dn, __import__("contextlib").redirect_stdout(dn):
                    F.main()
        finally:
            for k, v in saved.items():
                setattr(F, k, v)
        pink = [c for c in fake.calls if c[1] == "wb-pink"]
        self.assertEqual([c[0] for c in pink], ["ok", "ok"])  # never a failure
        self.assertEqual(pink[0][2], "updated; closed: tin-m (last period 2026-02)")
        self.assertEqual(pink[1][2], "updated")  # the second run does not report it again
        self.assertEqual(fake.entries["wb-pink"]["state"]["closed"], {"tin-m": "2026-02"})

    def test_the_built_index_has_none_closed_among_live_series_and_the_contract_series_is(self):
        idx = {m["id"]: m for m in jload("index.json")}
        self.assertTrue(idx["iron-ore-contract-a"]["closed"])
        # barley and sorghum (M-023): the World Bank stopped both in August 2020; they are published, closed, with their last month
        self.assertEqual([m["id"] for m in idx.values() if m.get("closed") and m["freq"] != "A"], ["barley-m", "sorghum-m"])
        for sid in ("barley-m", "sorghum-m"):
            self.assertEqual(idx[sid]["end"], "2020-08")


class AnnualJobRebuildsThePrices(unittest.TestCase):
    """The annual job rebuilds the prices after a new USGS edition (their annual series come from it)."""

    def run_process(self, changed, pending=()):
        sys.path.insert(0, os.path.join(ROOT, "pipeline", "annual"))
        import update_annual as U

        steps, commands = [], []
        saved = {k: getattr(U, k) for k in ("step", "run", "pending", "take_back_baci", "release_baci_backup", "sources_table")}
        try:
            U.step = lambda name, fn, paths: (steps.append((name, [os.path.relpath(p, ROOT) for p in paths])), fn(), True)[-1]
            U.run = lambda cmd, timeout, annotate=False: commands.append((os.path.basename(cmd[1]), timeout))
            U.pending = lambda name: name in pending
            U.take_back_baci = U.release_baci_backup = lambda: None
            U.sources_table = types.SimpleNamespace(write=lambda: None)  # or a stale DATA_SOURCES.md would be put right here, before the tests that must refuse it
            U.process(changed)
        finally:
            for k, v in saved.items():
                setattr(U, k, v)
        return steps, commands

    def test_a_new_usgs_edition_rebuilds_the_prices(self):
        steps, commands = self.run_process({"usgs-mcs"})
        self.assertIn(("build-prices", [os.path.join("data", "prices")]), steps)
        self.assertIn(("build_prices.py", 300), commands)

    def test_other_sources_and_a_quiet_month_do_not(self):
        self.assertNotIn("build-prices", [n for n, _ in self.run_process({"eia-intl"})[0]])
        self.assertNotIn("build-prices", [n for n, _ in self.run_process(set())[0]])

    def test_a_failed_rebuild_is_run_again_next_time(self):
        self.assertIn("build-prices", [n for n, _ in self.run_process(set(), pending=("build-prices",))[0]])


class WhatIsNotInTheSource(unittest.TestCase):
    """GP1.6 and GP1.7: no remark of the atlas inside a basis note; twelve identical values are described as observed."""

    def test_no_unsourced_remark_in_a_basis_note(self):
        for m in jload("index.json"):
            basis = m.get("basis", "")
            self.assertNotIn("posted-price", basis, m["id"])
            self.assertNotIn("oil-indexed", basis, m["id"])
        by = {m["id"]: m for m in jload("index.json")}
        self.assertEqual(by["brent-m"]["basis"], "Crude oil, UK Brent 38` API.")
        self.assertEqual(by["lng-japan-m"]["basis"], "Liquefied natural gas (Japan), LNG, import price, cif.")

    def test_the_deflator_is_quoted_as_the_sheet_words_it(self):
        by = {m["id"]: m for m in jload("index.json")}
        self.assertIn("The sheet \u201cDefinitions\u201d says: \u201cConstant prices are prices which are deflated by the Manufacturers Unit Value Index (MUV).", by["muv-a"]["basis"])
        self.assertIn("Pailand", by["muv-a"]["basis"])  # the source's own spelling, quoted as it is
        self.assertIn("Annual average in constant 2010 US dollars. The sheet", by["copper-real-a"]["basis"])

    def test_gold_before_1968_is_twelve_identical_values_nothing_more(self):
        by = {m["id"]: m for m in jload("index.json")}
        self.assertEqual(by["gold-m"]["annual"], [[1960, 1967]])
        self.assertNotIn("annual", by["gold-m"]["basis"].lower())


class FiguresFile(unittest.TestCase):
    """GP1.10: a commodity page loads a small file, and the index is written compactly."""

    def test_the_index_is_written_without_indentation(self):
        with open(os.path.join(DATA, "index.json"), encoding="utf-8") as f:
            text = f.read()
        self.assertEqual(text.count("\n"), 0)
        self.assertNotIn('", "', text[:2000])

    def test_one_figure_per_commodity_page_and_it_is_the_first_live_series(self):
        figures = jload("figures.json")
        idx = jload("index.json")
        self.assertLess(os.path.getsize(os.path.join(DATA, "figures.json")), 22000)  # the figure of a commodity carries its basis: a long definition is a kilobyte
        self.assertLess(os.path.getsize(os.path.join(DATA, "figures.json")), os.path.getsize(os.path.join(DATA, "index.json")) / 4)
        first = {}
        # a closed series gives way to a live one of its commodity; barley and sorghum have no other (M-023)
        for closed in (False, True):
            for m in idx:
                if not (m.get("hidden") or bool(m.get("closed")) != closed or m["k"] in P.NO_PAGE or m["k"] == "freight"):
                    first.setdefault(m["k"], m)
        self.assertEqual(sorted(figures), sorted(first))
        # FNCC (GNC2.1): a live annual series goes on after the closed monthly one, so the closed one is no longer the page's figure
        self.assertTrue(all(m.get("closed") for m in idx if m["id"] in ("barley-m", "sorghum-m")))
        self.assertEqual([figures[k]["id"] for k in ("barley", "sorghum")], ["barley-a", "sorghum-a"])
        for k, f in figures.items():
            m = first[k]
            self.assertEqual({a: b for a, b in f.items()}, {a: m[a] for a in f})
            self.assertEqual(f["id"], m["id"])
            self.assertIn("stats", f)
            for dropped in ("breaks", "annual", "note", "real"):
                self.assertNotIn(dropped, f)
        for k in ("bauxite", "rare-earths"):
            self.assertEqual(figures[k]["id"], P.OPENS_ON[k])
            self.assertEqual(figures[k]["freq"], "A")
        # the IMF's monthly series: cobalt and molybdenum open on them, uranium has no other, and the figure's source is the IMF
        for k in ("cobalt", "molybdenum"):
            self.assertEqual(figures[k]["id"], P.OPENS_ON[k])
        for k in ("cobalt", "molybdenum", "uranium"):
            self.assertEqual((figures[k]["freq"], figures[k]["s"]), ("M", "imf-pcps"), k)
            self.assertNotIn("kind", figures[k])


def fraction_digits(v):
    """The decimals of a number as the test counts them: the digits after the point of its text, once rounded to nine."""
    return len(f"{v:.9f}".rstrip("0").partition(".")[2])


def observations(name):
    """{period: value} of a series file, the values that exist (a month by its index, a day by its number)."""
    doc = jload(name + ".json")
    if doc["freq"] == "D":
        return {d: v for d, v in zip(doc["d"], doc["v"]) if v is not None}
    y, mo = int(doc["start"][:4]), int(doc["start"][5:7])
    return {y * 12 + mo - 1 + i: v for i, v in enumerate(doc["v"]) if v is not None}


def file_decimals(name):
    """The largest number of decimals in a series file, or None above three (the test's own count)."""
    top = max(fraction_digits(v) for v in jload(name + ".json")["v"] if v is not None)
    return top if top <= 3 else None


class PublishedDecimals(unittest.TestCase):
    """`dp`: the decimals a series publishes, written by the builder and read by the site to print a price."""

    def test_the_largest_count_of_the_series_wins(self):
        self.assertEqual(P.decimals_of([3061, 3055.5, 3050.25]), 2)
        self.assertEqual(P.decimals_of([1.019, 2.5, 3]), 3)

    def test_none_and_integers_and_x_dot_zero_count_nothing(self):
        self.assertEqual(P.decimals_of([None, 511, None, 496]), 0)
        self.assertEqual(P.decimals_of([None, 3061.0, 1100.0]), 0)
        self.assertEqual(P.decimals_of([None, 3061.0, 1100.5]), 1)

    def test_the_float_noise_of_a_sum_is_not_a_decimal(self):
        self.assertEqual(P.decimals_of([0.1 + 0.2]), 1)  # 0.30000000000000004
        self.assertEqual(P.decimals_of([0.30000000000000004, 2.0]), 1)
        # without round(v, 9) it would count seventeen
        self.assertGreater(len(repr(0.1 + 0.2).partition(".")[2]), 9)

    def test_more_than_three_decimals_gives_none(self):
        six = [0.123456, 1.5, None, 2.0]
        self.assertIsNone(P.decimals_of(six))
        self.assertEqual(P.decimals_of([0.001, 1.5]), 3)
        self.assertIsNone(P.decimals_of([0.0001]))
        self.assertIsNone(P.decimals_of([1e-05, 2]))

    def test_a_list_with_no_number_gives_none(self):
        self.assertIsNone(P.decimals_of([]))
        self.assertIsNone(P.decimals_of([None, None]))

    def test_negative_values_count_like_the_others(self):
        self.assertEqual(P.decimals_of([-36.98, 20.0]), 2)

    def test_write_sets_dp_from_the_document_it_writes(self):
        doc = {"id": "t-m", "freq": "M", "start": "2020-01", "v": [round(100 + i * 0.25, 2) for i in range(30)]}
        with tempfile.TemporaryDirectory() as d:
            metas = []
            meta = {"id": "t-m", "k": "copper", "name": "t", "unit": "USD/t", "freq": "M", "s": "wb-pink", "start": "2020-01", "end": "2022-06"}
            self.assertTrue(P.write(doc, meta, metas, d))
            self.assertEqual(metas[0]["dp"], 2)
            doc6 = {"id": "t6-m", "freq": "M", "start": "2020-01", "v": [round(1 + i * 0.000001, 6) for i in range(30)]}
            meta6 = {"id": "t6-m", "k": "copper", "name": "t", "unit": "index", "freq": "M", "s": "wb-pink", "start": "2020-01", "end": "2022-06", "dp": 2}
            self.assertTrue(P.write(doc6, meta6, metas, d))
            self.assertNotIn("dp", metas[1])  # a stale dp does not survive a series that now has more than three decimals

    def test_the_figure_of_a_commodity_carries_dp(self):
        m = {"id": "t-m", "k": "copper", "name": "t", "unit": "USD/t", "freq": "M", "s": "wb-pink", "start": "2020-01", "end": "2022-06",
             "stats": {"last": {"v": 1.5, "t": "2022-06"}}, "dp": 1}
        self.assertEqual(P.figures_of([m])["copper"]["dp"], 1)

    def test_every_dp_of_the_index_is_what_its_file_holds_when_it_has_one(self):
        # a series without `dp` is allowed (the web prints it as a price): presence is not asserted
        for m in jload("index.json"):
            if "dp" in m:
                self.assertEqual(m["dp"], file_decimals(m["id"]), m["id"])
                self.assertEqual(m["dp"], P.decimals_of(jload(m["id"] + ".json")["v"]), m["id"])
            self.assertIn(m.get("dp"), (None, 0, 1, 2, 3), m["id"])

    def test_a_series_that_holds_more_than_three_decimals_has_no_dp(self):
        for m in jload("index.json"):
            if file_decimals(m["id"]) is None:
                self.assertNotIn("dp", m, m["id"])

    def test_the_figures_carry_the_dp_of_their_entry(self):
        by = {m["id"]: m for m in jload("index.json")}
        for k, f in jload("figures.json").items():
            self.assertEqual(f.get("dp"), by[f["id"]].get("dp"), k)

    def test_dp_is_the_last_key_of_an_entry(self):
        for m in jload("index.json"):
            if "dp" in m:
                self.assertEqual(list(m)[-1], "dp", m["id"])

    def test_a_difference_of_two_series_fits_the_larger_dp_of_its_legs(self):
        # the rule of lib/prices.ts spreadMetas: a difference takes the larger dp of its two legs, a ratio none; read from the source of the site and the files
        with open(os.path.join(ROOT, "web", "src", "lib", "prices.ts"), encoding="utf-8") as f:
            src = f.read()
        legs = re.findall(r"kind: 'diff', a: '([a-z0-9-]+)', b: '([a-z0-9-]+)'", src)
        self.assertTrue(legs)
        self.assertIn("d.kind === 'diff' && a.dp != null && b.dp != null ? Math.max(a.dp, b.dp) : undefined", src)
        by = {m["id"]: m for m in jload("index.json")}
        checked = 0
        for a, b in legs:
            if "dp" not in by.get(a, {}) or "dp" not in by.get(b, {}) or by[a]["freq"] != by[b]["freq"] or by[a]["unit"] != by[b]["unit"]:
                continue
            va, vb = observations(a), observations(b)
            for key, x in va.items():
                if key in vb:
                    self.assertLessEqual(fraction_digits(x - vb[key]), max(by[a]["dp"], by[b]["dp"]), (a, b, key))
            checked += 1
        self.assertTrue(checked, "no difference with a dp on both legs to check")


class DpOnly(unittest.TestCase):
    """--dp-only: the index and the figures get `dp` from the series files, nothing else changes, and a second run changes nothing.

    Each rule is tested on three series written by the test itself (a monthly one with two decimals, a monthly one with four, an annual one
    with two), so that it is tested in every state of the published data. A series of the published index of each kind, chosen by what its
    file holds (the weekly job rewrites the files, and a series can gain or lose decimals), is added when there is one."""

    # what the test writes: id, entry of the index, values of the series file
    SYNTHETIC = (
        ("synthetic-with-m", {"k": "synthetic-with", "name": "Synthetic, two decimals", "unit": "USD/t", "freq": "M", "s": "wb-pink",
                              "start": "2020-01", "end": "2020-03", "stats": {"last": {"v": 12.0, "t": "2020-03"}}}, [10.5, 11.25, 12.0]),
        ("synthetic-without-m", {"k": "synthetic-without", "name": "Synthetic, four decimals", "unit": "USD/t", "freq": "M", "s": "wb-pink",
                                 "start": "2020-01", "end": "2020-03", "stats": {"last": {"v": 3.0, "t": "2020-03"}}}, [1.2345, 2.5, 3.0]),
        ("synthetic-annual-a", {"k": "synthetic-annual", "name": "Synthetic, annual", "unit": "USD/t", "freq": "A", "s": "wb-pink",
                                "start": "2020", "end": "2021", "stats": {"last": {"v": 101.5, "t": "2021"}}}, [100.25, 101.5]),
    )

    @classmethod
    def setUpClass(cls):
        index = jload("index.json")

        def pick(test):
            return next((m["id"] for m in index if not m.get("hidden") and test(m)), None)

        published = (
            pick(lambda m: m["freq"] == "M" and file_decimals(m["id"]) is not None),  # a monthly series with at most three decimals: it gets a dp
            pick(lambda m: file_decimals(m["id"]) is None),  # a series with more than three: it gets none
            pick(lambda m: m["freq"] == "A" and file_decimals(m["id"]) is not None),  # an annual series with a count
        )
        if not any(published):
            raise AssertionError("the published index was expected to hold visible series (a monthly one with at most three decimals, one with "
                                 "more than three, an annual one); it holds none, so --dp-only would be tested on nothing but the series this test writes")
        # the entries of the folder: (id, entry without dp, bytes of the series file)
        cls.ENTRIES = [(i, dict(m, id=i), json.dumps({"id": i, "freq": m["freq"], "start": m["start"], "v": v}).encode()) for i, m, v in cls.SYNTHETIC]
        by = {m["id"]: m for m in index}
        for i in dict.fromkeys(p for p in published if p):
            with open(os.path.join(DATA, i + ".json"), "rb") as f:
                cls.ENTRIES.append((i, {k: v for k, v in by[i].items() if k != "dp"}, f.read()))
        # the dp each entry must get, counted on its file by the test's own rule: None above three decimals
        cls.DP = {}
        for i, _, raw in cls.ENTRIES:
            top = max(fraction_digits(v) for v in json.loads(raw)["v"] if v is not None)
            cls.DP[i] = top if top <= 3 else None
        cls.IDS = tuple(i for i, _, _ in cls.ENTRIES)
        cls.WITH = [i for i in cls.IDS if cls.DP[i] is not None]
        cls.WITHOUT = [i for i in cls.IDS if cls.DP[i] is None]
        cls.ANNUAL = [i for i, m, _ in cls.ENTRIES if m["freq"] == "A" and cls.DP[i] is not None]

    def make(self, d):
        """A folder with the index cut to the entries (stripped of dp), their series files, and the figures as they were."""
        idx = [dict(m) for _, m, _ in self.ENTRIES]
        for i, _, raw in self.ENTRIES:
            with open(os.path.join(d, i + ".json"), "wb") as g:
                g.write(raw)
        with open(os.path.join(d, "index.json"), "w") as f:
            json.dump(idx, f, separators=(",", ":"))
        with open(os.path.join(d, "figures.json"), "w") as f:
            json.dump(P.figures_of(idx), f, separators=(",", ":"))
        return idx

    def read(self, d, name):
        with open(os.path.join(d, name), "rb") as f:
            return f.read()

    def test_the_folder_holds_each_kind_of_series(self):
        # the rules below are tested on a series of each kind in every state of the published data
        self.assertTrue(any(m["freq"] == "M" for i, m, _ in self.ENTRIES if self.DP[i] is not None))
        self.assertTrue(self.WITHOUT)
        self.assertTrue(self.ANNUAL)

    def test_a_count_that_no_longer_applies_is_taken_off_the_entry(self):
        # a series that gains a fourth decimal loses its dp; one that has at most three gets the largest count of its values
        self.assertNotIn("dp", P.with_dp({"id": "x", "dp": 2}, [1.2345, 2.5]))
        self.assertEqual(P.with_dp({"id": "x"}, [1.25, 2.5, None])["dp"], 2)
        self.assertEqual(P.with_dp({"id": "x", "dp": 3}, [1.0, 2.5])["dp"], 1)

    def test_it_adds_dp_and_only_dp_and_a_second_run_changes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            before = self.make(d)
            series = {m["id"]: self.read(d, m["id"] + ".json") for m in before}
            self.assertEqual(P.dp_only(d), len(self.WITH))  # the entries start without dp: those with more than three decimals get none
            index = json.loads(self.read(d, "index.json"))
            self.assertEqual([m["id"] for m in index], [m["id"] for m in before])
            for old, new in zip(before, index):
                self.assertEqual({k: v for k, v in new.items() if k != "dp"}, old)
                if "dp" in new:
                    self.assertEqual(list(new)[-1], "dp")
            by = {m["id"]: m for m in index}
            for i in self.WITH:
                self.assertEqual(by[i]["dp"], self.DP[i], i)
            for i in self.WITHOUT:
                self.assertNotIn("dp", by[i], i)
            figures = json.loads(self.read(d, "figures.json"))
            self.assertTrue(figures)
            for k, f in figures.items():
                self.assertEqual(f.get("dp"), by[f["id"]].get("dp"), k)
            for m in before:
                self.assertEqual(self.read(d, m["id"] + ".json"), series[m["id"]], "a series file was written")
            first = (self.read(d, "index.json"), self.read(d, "figures.json"))
            self.assertEqual(P.dp_only(d), 0)
            self.assertEqual((self.read(d, "index.json"), self.read(d, "figures.json")), first)
            self.assertEqual(sorted(os.listdir(d)), sorted(["index.json", "figures.json"] + [m["id"] + ".json" for m in before]))

    def test_a_stale_dp_is_refreshed_and_a_dp_that_no_longer_applies_is_removed(self):
        with tempfile.TemporaryDirectory() as d:
            idx = self.make(d)
            # a count that is not the one of the file, written first in the entry (it goes back to the end of it), and a dp on a series that has none
            idx = [{"dp": (self.DP[m["id"]] + 1) % 4, **m} if m["id"] in self.WITH else {**m, "dp": 2} for m in idx]
            with open(os.path.join(d, "index.json"), "w") as f:
                json.dump(idx, f, separators=(",", ":"))
            self.assertEqual(P.dp_only(d), len(idx))
            by = {m["id"]: m for m in json.loads(self.read(d, "index.json"))}
            for i in self.WITH:
                self.assertEqual(by[i]["dp"], self.DP[i], i)
                self.assertEqual(list(by[i])[-1], "dp", i)
            for i in self.WITHOUT:
                self.assertNotIn("dp", by[i], i)

    def test_the_command_line_flag_is_read_before_the_paths(self):
        with tempfile.TemporaryDirectory() as d:
            self.make(d)
            saved = (P.OUT, sys.argv)
            P.OUT, sys.argv = d, ["build_prices.py", "--dp-only"]
            try:
                with open(os.devnull, "w") as dn, __import__("contextlib").redirect_stdout(dn):
                    P.main()
            finally:
                P.OUT, sys.argv = saved
            by = {m["id"]: m for m in json.loads(self.read(d, "index.json"))}
            for i in self.WITH:
                self.assertEqual(by[i]["dp"], self.DP[i], i)
            for i in self.WITHOUT:
                self.assertNotIn("dp", by[i], i)
            self.assertEqual(sorted(os.listdir(d)), sorted(["index.json", "figures.json"] + [i + ".json" for i in self.IDS]))

    def test_the_series_the_run_did_not_rebuild_get_dp_from_their_file(self):
        # main() keeps the entries of series that failed this run (no raw input here: every input is missing) and gives them dp from their file
        with tempfile.TemporaryDirectory() as d:
            self.make(d)
            saved = (P.OUT, P.usgs_file, P.freight_series, P.IMF.series, P.metcoal_price_series, sys.argv)
            # the IMF series and the export price of metallurgical coal come from tracked caches and not from raw/: made empty here too, so that the entries of this folder are the ones that failed
            P.OUT, P.usgs_file, P.freight_series, P.IMF.series, P.metcoal_price_series, sys.argv = d, (lambda _d: None), (lambda *a, **k: []), (lambda *a, **k: []), (lambda *a, **k: []), ["build_prices.py", os.path.join(d, "no-pink.xlsx"), os.path.join(d, "no-eia")]
            try:
                with open(os.devnull, "w") as dn, __import__("contextlib").redirect_stdout(dn):
                    P.main()
            finally:
                P.OUT, P.usgs_file, P.freight_series, P.IMF.series, P.metcoal_price_series, sys.argv = saved
            by = {m["id"]: m for m in json.loads(self.read(d, "index.json"))}
            self.assertEqual(sorted(by), sorted(self.IDS))
            for i in self.WITH:
                self.assertEqual(by[i]["dp"], self.DP[i], i)
                self.assertEqual(list(by[i])[-1], "dp", i)
            for i in self.WITHOUT:
                self.assertNotIn("dp", by[i], i)


def unit_value_by_the_tests_rule(m):
    """The rule of `kind`, written again in the simplest way: a USGS row whose own text begins "Price, average unit value", that is not a real-price twin."""
    return m.get("s") == "usgs-mcs" and m.get("basis", "").startswith("Price, average unit value") and not m.get("realOf") and not m.get("hidden")


def made_meta(sid="x-a", **kw):
    m = {"id": sid, "k": "bauxite", "name": "n", "unit": "USD/t", "freq": "A", "s": "usgs-mcs", "start": "2000", "end": "2010",
         "note": "n", "basis": "Price, average unit value of imports, free alongside ship (f.a.s.), dollars per metric ton.",
         "est": [["2010-01", "2010-12"]], "stats": {"last": {"v": 1.0, "t": "2010"}}, "dp": 0}
    m.update(kw)
    return m


class KindOfASeries(unittest.TestCase):
    """`kind`: what a price is when it is not a quote or an average of quotes, derived by a rule and not typed per series."""

    def test_a_usgs_row_that_begins_with_average_unit_value_is_a_unit_value(self):
        self.assertEqual(P.kind_of(made_meta()), "unit-value")

    def test_the_words_unit_value_elsewhere_in_the_text_are_not_enough(self):
        # the Manufactures Unit Value Index is quoted in the basis of the World Bank's real prices and of muv-a
        self.assertIsNone(P.kind_of(made_meta(basis="Price, average, dollars per pound; the unit value of imports is not this")))
        self.assertIsNone(P.kind_of(made_meta(s="wb-pink", basis="MUV is the unit value index in U.S. dollar terms of manufactures exported from fifteen countries")))
        self.assertIsNone(P.kind_of(made_meta(s="wb-pink", basis="Price, average unit value of imports")))  # the text, but not the source

    def test_a_real_price_twin_has_none_whatever_its_text_says(self):
        self.assertIsNone(P.kind_of(made_meta(realOf="y-m")))
        self.assertIsNone(P.kind_of(made_meta(hidden=True)))

    def test_an_id_of_the_table_has_the_kind_the_table_gives(self):
        saved = P.KIND_OF_ID
        P.KIND_OF_ID = {"x-a": "index", "z-m": "unit-value"}
        try:
            self.assertEqual(P.kind_of(made_meta(basis="Producer price index")), "index")
            self.assertEqual(P.kind_of(made_meta("z-m", s="eia-coal", basis="whatever")), "unit-value")
            self.assertIsNone(P.kind_of(made_meta("w-m", s="eia-coal", basis="whatever")))
            self.assertIsNone(P.kind_of(made_meta(realOf="y-m")))  # a twin never has one
        finally:
            P.KIND_OF_ID = saved

    def test_the_table_holds_only_the_two_kinds(self):
        self.assertEqual(P.KINDS, ("unit-value", "index"))
        self.assertTrue(set(P.KIND_OF_ID.values()) <= set(P.KINDS))

    def test_apply_kind_sets_it_in_one_place_and_touches_nothing_else(self):
        m = made_meta()
        keys = list(m)
        out = P.apply_kind([m])[0]
        self.assertEqual(list(m), keys, "the argument was changed")
        self.assertNotIn("kind", m)
        self.assertEqual(list(out), ["id", "k", "name", "unit", "freq", "s", "start", "end", "note", "basis", "kind", "est", "stats", "dp"])
        self.assertEqual({k: v for k, v in out.items() if k != "kind"}, m)
        self.assertEqual(out["kind"], "unit-value")

    def test_the_place_does_not_depend_on_how_the_entry_arrived(self):
        want = list(P.apply_kind([made_meta()])[0])
        late = made_meta()
        late["kind"] = "unit-value"  # a kind written last, as a path that appends it would
        self.assertEqual(list(P.apply_kind([late])[0]), want)
        early = {"kind": "unit-value", **made_meta()}
        self.assertEqual(list(P.apply_kind([early])[0]), want)
        bare = {k: v for k, v in made_meta().items() if k not in ("stats", "dp", "est")}
        self.assertEqual(list(P.apply_kind([bare])[0])[-1], "kind")  # nothing after the descriptive keys: it is last

    def test_a_stale_kind_is_removed_and_a_second_pass_changes_nothing(self):
        stale = made_meta(basis="Price, average, dollars per pound", kind="unit-value")
        out = P.apply_kind([stale])[0]
        self.assertNotIn("kind", out)
        self.assertEqual({k: v for k, v in stale.items() if k != "kind"}, out)
        once = P.apply_kind([made_meta()])
        self.assertEqual(json.dumps(P.apply_kind(once)), json.dumps(once))

    def test_write_sets_it_where_apply_kind_does(self):
        doc = {"id": "x-a", "freq": "A", "start": "2000", "v": [float(10 + i) for i in range(11)]}
        meta = {k: v for k, v in made_meta().items() if k not in ("stats", "dp")}
        with tempfile.TemporaryDirectory() as d:
            metas = []
            self.assertTrue(P.write(doc, meta, metas, d))
        self.assertEqual(list(metas[0]), list(P.apply_kind(metas)[0]))
        self.assertEqual(metas[0]["kind"], "unit-value")
        self.assertEqual(list(metas[0])[-1], "dp")

    def test_the_figure_of_a_commodity_carries_kind_and_dp(self):
        m = made_meta(kind="unit-value")
        f = P.figures_of([m])["bauxite"]
        self.assertEqual((f["kind"], f["dp"]), ("unit-value", 0))
        self.assertEqual(list(f), [k for k in m if k in f])  # the keys of the entry, in the entry's order
        self.assertNotIn("kind", P.figures_of([made_meta()])["bauxite"])


class KindInThePublishedIndex(unittest.TestCase):
    """The index as the builder left it: kind where the rule says, nowhere else."""

    def test_a_kind_is_the_rule_or_the_table_and_nothing_else(self):
        for m in jload("index.json"):
            want = P.KIND_OF_ID.get(m["id"]) if not m.get("realOf") else None
            if want is None and unit_value_by_the_tests_rule(m):
                want = "unit-value"
            self.assertEqual(m.get("kind"), want, m["id"])

    def test_a_unit_value_is_not_named_a_price_and_an_index_is_named_an_index(self):
        # the name says what the series is: the source's own title of a series (the EIA calls its export unit value an export price) is in its basis, in quotation marks
        for m in jload("index.json"):
            if m.get("kind") == "unit-value":
                self.assertNotRegex(m["name"], r"(?i)\bprices?\b", m["id"])
                self.assertIn("unit value", m["name"].lower(), m["id"])
            elif m.get("kind") == "index":
                self.assertRegex(m["name"], r"(?i)\bindex\b", m["id"])

    def test_the_unit_values_are_found_by_their_text_and_there_are_some(self):
        found = [m["id"] for m in jload("index.json") if unit_value_by_the_tests_rule(m)]
        self.assertTrue(found)
        self.assertTrue(all(m["s"] == "usgs-mcs" for m in jload("index.json") if m["id"] in found))

    def test_every_series_of_the_steel_page_is_an_index_and_the_page_opens_on_the_first(self):
        idx = jload("index.json")
        steel = [m for m in idx if m["k"] == "steel" and not m.get("hidden")]
        self.assertTrue(steel)
        for m in steel:
            self.assertEqual(m.get("kind"), "index", m["id"])  # the table says so: nothing in the series' text would
            self.assertIn(m["id"], P.KIND_OF_ID)
            self.assertTrue(m["unit"].startswith("index"), m["id"])
            self.assertNotIn("average", m["name"].lower(), m["id"])
        figure = jload("figures.json")["steel"]
        self.assertEqual(figure["id"], steel[0]["id"])  # the first series of the commodity
        self.assertEqual(figure["kind"], "index")
        # the USGS row is the file's own words: the row names the BLS and the NAICS codes, and the series' text quotes them
        usgs = next(m for m in steel if m["s"] == "usgs-mcs")
        self.assertTrue(usgs["basis"].startswith("Producer price index, steel mill products (1982=100)."))
        self.assertIn("North American Industry Classification System Code 331100 and 332100", usgs["basis"])
        self.assertEqual(usgs["freq"], "A")

    def test_no_real_price_twin_and_no_atlas_index_has_a_kind(self):
        idx = jload("index.json")
        twins = [m for m in idx if m.get("realOf")]
        self.assertTrue(twins)
        self.assertFalse([m["id"] for m in twins if "kind" in m])
        # their text is the counterexample of a rule on the words "unit value": it says so and they have none
        self.assertTrue([m for m in idx if "Unit Value" in m.get("basis", "") and "kind" not in m], "no series quotes the Manufactures Unit Value Index")
        for m in idx:
            if m["k"] in ("index", "freight"):
                self.assertNotIn("kind", m, m["id"])

    def test_kind_stands_between_the_text_keys_and_stats_and_dp_stays_last(self):
        for m in jload("index.json"):
            keys = list(m)
            if "kind" in m:
                self.assertEqual(keys.index("kind"), keys.index("basis") + 1, m["id"])
                self.assertLess(keys.index("kind"), keys.index("stats"), m["id"])
            if "dp" in m:
                self.assertEqual(keys[-1], "dp", m["id"])

    def test_the_figures_equal_their_entries_key_by_key(self):
        by = {m["id"]: m for m in jload("index.json")}
        figures = jload("figures.json")
        for k, f in figures.items():
            for key, value in f.items():
                self.assertEqual(json.dumps(value), json.dumps(by[f["id"]].get(key)), (k, key))
            self.assertEqual("kind" in f, "kind" in by[f["id"]], k)  # the figure of an entry that has a kind carries it
            self.assertEqual("dp" in f, "dp" in by[f["id"]], k)
        self.assertTrue([f for f in figures.values() if "kind" in f], "no figure carries a kind")


# a cp1252 file in the shape of the USGS commodities file, with the columns the builder reads (an em dash in a section name makes the encoding matter)
USGS_HEADER = ["Source", "Section", "Commodity", "Country", "Statistics", "Statistics_detail", "Unit", "Year", "Value", "Notes", "Other notes"]


def usgs_csv(path, rows):
    """rows: (commodity, statistics detail, {year: value}) -> a cp1252 csv at path."""
    import csv

    with open(path, "w", encoding="cp1252", newline="") as f:
        w = csv.writer(f)
        w.writerow(USGS_HEADER)
        for com, detail, by in rows:
            for year, value in by.items():
                w.writerow(["MCS2026", "Salient Statistics — United States", com, "United States", "Price", detail, "$/t", year, value, "", ""])


def fixture_row(sid, k, commodity, detail="Price, average unit value of imports"):
    return (sid, k, f"{commodity} fixture", "USD/t", commodity, detail)


class OnlyMode(unittest.TestCase):
    """--only: the named series are built from their own inputs and merged into the existing index; nothing else is read or written."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.d = os.path.join(self.tmp.name, "prices")
        shutil.copytree(DATA, self.d)
        self.usgs = os.path.join(self.tmp.name, "usgs")
        os.mkdir(self.usgs)
        self.saved = (P.USGS_PRICES, P.USGS_DIR, P.EIA_DIR, P.OUT)
        P.USGS_DIR = self.usgs
        P.EIA_DIR = os.path.join(self.tmp.name, "eia")
        os.mkdir(P.EIA_DIR)
        self.addCleanup(self.restore)

    def restore(self):
        P.USGS_PRICES, P.USGS_DIR, P.EIA_DIR, P.OUT = self.saved

    def fixture(self, rows):
        """Make the USGS input hold `rows` ((id, k, name, unit, commodity, detail), {year: value}) and the builder know them."""
        P.USGS_PRICES = [r for r, _ in rows]
        usgs_csv(os.path.join(self.usgs, "MCS2026_Commodities_Data.csv"), [(r[4], r[5], by) for r, by in rows])

    def snapshot(self, folder=None):
        folder = folder or self.d
        out = {}
        for name in sorted(os.listdir(folder)):
            with open(os.path.join(folder, name), "rb") as f:
                out[name] = f.read()
        return out

    def run_only(self, ids, **kw):
        return P.only_mode(ids, self.d, **kw)

    def index(self, folder=None):
        with open(os.path.join(folder or self.d, "index.json")) as f:
            return json.load(f)

    YEARS = {y: 100.5 + y - 2015 for y in range(2015, 2023)}

    # ---- a new series

    def test_a_new_series_is_written_and_every_other_file_is_byte_for_byte_the_same(self):
        before = self.snapshot()
        self.fixture([(fixture_row("usgs-fixture-a", "bauxite", "Bauxite"), self.YEARS)])
        lines = self.run_only(["usgs-fixture-a"])
        after = self.snapshot()
        self.assertEqual(sorted(set(after) - set(before)), ["usgs-fixture-a.json"])
        self.assertEqual([n for n in before if before[n] != after[n]], ["index.json"])  # figures.json: the new series is not the figure of its commodity
        for name in before:
            if name != "index.json":
                self.assertEqual(before[name], after[name], f"{name} was written")
        doc = json.loads(after["usgs-fixture-a.json"])
        self.assertEqual((doc["id"], doc["freq"], doc["start"], doc["v"]), ("usgs-fixture-a", "A", "2015", list(self.YEARS.values())))
        self.assertTrue(any("usgs-fixture-a" in l for l in lines))
        self.assertTrue(lines[-1].endswith("files changed: index.json, usgs-fixture-a.json"), lines[-1])

    def test_the_index_differs_in_exactly_the_new_entry_and_it_is_in_the_order_of_order_key(self):
        old = self.index()
        self.fixture([(fixture_row("usgs-fixture-a", "bauxite", "Bauxite"), self.YEARS)])
        self.run_only(["usgs-fixture-a"])
        new = self.index()
        self.assertEqual(len(new), len(old) + 1)
        added = [m for m in new if m["id"] == "usgs-fixture-a"]
        self.assertEqual(len(added), 1)
        self.assertEqual(added[0]["kind"], "unit-value")
        self.assertEqual(list(added[0])[-1], "dp")
        self.assertEqual(json.dumps([m for m in new if m["id"] != "usgs-fixture-a"]), json.dumps(old))
        self.assertEqual(new, sorted(new, key=P.order_key))
        ids = [m["id"] for m in new]
        self.assertGreater(ids.index("usgs-fixture-a"), ids.index("usgs-bauxite-import-a"))  # the annual series of its commodity, by id

    def test_with_the_kinds_stripped_the_run_gives_the_published_bytes_and_the_new_entry(self):
        # the index as it was before `kind` existed: the run puts the field where the rule says and adds the entry, and moves nothing else
        tracked = self.snapshot()
        stripped = [{k: v for k, v in m.items() if k != "kind"} for m in self.index()]
        with open(os.path.join(self.d, "index.json"), "w") as f:
            json.dump(stripped, f, separators=(",", ":"))
        with open(os.path.join(self.d, "figures.json"), "w") as f:
            json.dump(P.figures_of(stripped), f, separators=(",", ":"))
        self.assertNotEqual(self.snapshot()["index.json"], tracked["index.json"])
        self.fixture([(fixture_row("usgs-fixture-a", "fixture-commodity", "Uranium"), self.YEARS)])  # a commodity that has no series
        self.run_only(["usgs-fixture-a"])
        new = self.index()
        self.assertEqual(json.dumps([m for m in new if m["id"] != "usgs-fixture-a"], separators=(",", ":")), tracked["index.json"].decode())
        with open(os.path.join(self.d, "figures.json")) as f:
            figures = json.load(f)
        self.assertEqual(figures["fixture-commodity"]["id"], "usgs-fixture-a")
        self.assertEqual(figures["fixture-commodity"]["kind"], "unit-value")
        self.assertEqual(json.dumps({k: v for k, v in figures.items() if k != "fixture-commodity"}, separators=(",", ":")), tracked["figures.json"].decode())

    def test_a_series_that_already_exists_is_replaced_not_repeated(self):
        old = self.index()
        before = self.snapshot()
        self.fixture([(fixture_row("usgs-bauxite-import-a", "bauxite", "Bauxite"), self.YEARS)])
        self.run_only(["usgs-bauxite-import-a"])
        new = self.index()
        self.assertEqual([m["id"] for m in new], [m["id"] for m in old])
        for a, b in zip(old, new):
            if a["id"] != "usgs-bauxite-import-a":
                self.assertEqual(json.dumps(a), json.dumps(b), a["id"])
        self.assertEqual(json.loads(self.snapshot()["usgs-bauxite-import-a.json"])["v"], list(self.YEARS.values()))
        after = self.snapshot()
        self.assertEqual([n for n in before if before[n] != after[n]], sorted(["usgs-bauxite-import-a.json", "index.json", "figures.json"]))

    # ---- what stops it, with nothing written

    def assert_refused(self, ids, pattern, **kw):
        before = self.snapshot()
        with self.assertRaisesRegex(P.OnlyError, pattern):
            self.run_only(ids, **kw)
        self.assertEqual(self.snapshot(), before, "something was written")

    def test_an_id_that_no_reader_builds_stops_the_run_and_names_it(self):
        self.fixture([(fixture_row("usgs-fixture-a", "bauxite", "Bauxite"), self.YEARS)])
        self.assert_refused(["usgs-fixture-a", "no-such-series-m"], "no-such-series-m")
        self.assertFalse(os.path.exists(os.path.join(self.d, "usgs-fixture-a.json")), "the series that could be built was written")

    def test_an_input_that_is_missing_stops_the_run_and_names_the_series(self):
        P.USGS_PRICES = [fixture_row("usgs-fixture-a", "bauxite", "Bauxite")]
        self.assert_refused(["usgs-fixture-a"], "usgs-fixture-a")  # no file in the folder
        self.fixture([(fixture_row("usgs-fixture-a", "bauxite", "Bauxite"), self.YEARS)])
        P.USGS_PRICES = [fixture_row("usgs-fixture-a", "bauxite", "Bauxite", detail="Price, a text no row begins with")]
        self.assert_refused(["usgs-fixture-a"], "usgs-fixture-a")  # a row not found
        with contextlib.redirect_stdout(io.StringIO()):
            self.assert_refused(["brent-d"], "brent-d")  # the EIA folder holds no file

    def test_a_series_that_fails_validation_stops_the_run(self):
        self.fixture([(fixture_row("usgs-fixture-a", "bauxite", "Bauxite"), {2015: 1.0, 2016: 2.0, 2017: 3.0})])  # three years: too short to be a series
        self.assert_refused(["usgs-fixture-a"], "usgs-fixture-a")

    def test_the_run_refuses_when_the_merge_would_change_an_entry_that_was_not_named(self):
        self.fixture([(fixture_row("usgs-fixture-a", "bauxite", "Bauxite"), self.YEARS)])
        victim = next(m["id"] for m in self.index() if m["freq"] == "M" and not m.get("closed") and not m.get("hidden"))
        saved = P.mark_closed

        def closes_one(metas):
            saved(metas)
            next(m for m in metas if m["id"] == victim)["closed"] = True
            return []

        P.mark_closed = closes_one
        try:
            self.assert_refused(["usgs-fixture-a"], f"{victim} \\(closed\\)")
            self.assert_refused([], f"{victim} \\(closed\\)")
        finally:
            P.mark_closed = saved

    def test_the_run_refuses_when_a_pairing_would_move_and_when_an_entry_changes_its_keys_order(self):
        self.fixture([(fixture_row("usgs-fixture-a", "bauxite", "Bauxite"), self.YEARS)])
        victim = next(m["id"] for m in self.index() if m.get("real"))
        saved = P.ANNUAL_TWIN, P.finish_index

        def breaks_a_pairing(metas):
            saved[1](metas)
            for m in metas:
                if m["id"] == victim:
                    m["real"] = "somewhere-else-a"
            return metas

        P.finish_index = breaks_a_pairing
        try:
            self.assert_refused([], f"{victim} \\(real\\)")
        finally:
            P.finish_index = saved[1]

        def reorders(metas):
            saved[1](metas)
            for m in metas:
                if m["id"] == victim:
                    m["real"] = m.pop("real")
                    m["name"] = m.pop("name")
            return metas

        P.finish_index = reorders
        try:
            self.assert_refused([], f"{victim} \\(order of keys\\)")
        finally:
            P.finish_index = saved[1]

    # ---- no id

    def test_with_no_id_only_the_two_index_files_change_and_a_second_run_changes_nothing(self):
        stripped = [{k: v for k, v in m.items() if k != "kind"} for m in self.index()]
        with open(os.path.join(self.d, "index.json"), "w") as f:
            json.dump(stripped, f, separators=(",", ":"))
        before = self.snapshot()
        lines = self.run_only([])
        mid = self.snapshot()
        self.assertEqual([n for n in before if before[n] != mid[n]], ["index.json"])  # figures.json was not stripped: it is the same
        self.assertEqual(mid["index.json"], self.snapshot(DATA)["index.json"], "the result is not the published index")
        self.assertEqual(sorted(before), sorted(mid))
        self.assertIn("kind gained by", lines[-1])
        again = self.run_only([])
        self.assertEqual(self.snapshot(), mid)
        self.assertIn("files changed: none", again[-1])

    def test_with_no_id_no_reader_is_called(self):
        def boom(*a, **k):
            raise AssertionError("an input was read")

        readers = {"usgs-mcs": (lambda: {"a"}, boom), "eia-spot": (lambda: {"b"}, boom), "bls": (lambda: {"c"}, boom)}
        self.run_only([], readers=readers)

    # ---- nothing else is read

    def test_a_run_that_names_one_usgs_series_opens_no_other_input(self):
        self.fixture([(fixture_row("usgs-fixture-a", "bauxite", "Bauxite"), self.YEARS), (fixture_row("usgs-fixture-b", "bauxite", "Alumina"), self.YEARS)])
        opened = []
        real_open = builtins.open

        def spy(file, *a, **k):
            opened.append(os.path.abspath(str(file)) if not isinstance(file, int) else file)
            return real_open(file, *a, **k)

        def boom(*a, **k):
            raise AssertionError("an input of another series was read")

        saved = P.eia_series, P.freight_series, P.Pink, P.FI.bls_series, P.FI.dallasfed_series, P.FI.nyfed_series, P.usgs_series
        calls = []
        inner = P.usgs_series

        def usgs_spy(path, only=None):
            calls.append(only)
            return inner(path, only=only)

        P.eia_series = P.freight_series = P.Pink = P.FI.bls_series = P.FI.dallasfed_series = P.FI.nyfed_series = boom
        P.usgs_series = usgs_spy
        builtins.open = spy
        try:
            self.run_only(["usgs-fixture-a"])
        finally:
            builtins.open = real_open
            P.eia_series, P.freight_series, P.Pink, P.FI.bls_series, P.FI.dallasfed_series, P.FI.nyfed_series, P.usgs_series = saved
        self.assertEqual(calls, [{"usgs-fixture-a"}], "the reader was not limited to the id named")
        # the geojson files of the assets are read too: their price lists give the `at` of the index (tracked files, no raw/)
        allowed = {os.path.join(self.usgs, "MCS2026_Commodities_Data.csv"), *(os.path.join(self.d, n) for n in ("index.json", "figures.json", "usgs-fixture-a.json")),
                   *(os.path.join(P.INFRA_DIR, n) for n in os.listdir(P.INFRA_DIR) if n.endswith(".geojson"))}
        self.assertEqual(sorted(set(p for p in opened if isinstance(p, str))), sorted(allowed))
        self.assertFalse(os.path.exists(os.path.join(self.d, "usgs-fixture-b.json")))
        self.assertNotIn("usgs-fixture-b", [m["id"] for m in self.index()])

    def test_the_readers_open_no_file_of_a_series_that_was_not_named(self):
        # EIA: one window of the table (the files of the folder are the windows of recent days that the weekly job writes)
        saved = P.EIA_DIR
        for stem in P.EIA:
            with open(os.path.join(P.EIA_DIR, stem + ".json"), "w", encoding="utf-8") as fh:
                fh.write("{}")
        last = list(P.EIA.values())[-1][0]  # not the first file of the table: an unlimited reader would open another one first
        seen = []
        real = builtins.open

        def stop(path, *a, **kw):
            if isinstance(path, str) and os.path.dirname(path) == P.EIA_DIR:
                seen.append(os.path.basename(path))
                raise RuntimeError("stop")
            return real(path, *a, **kw)

        builtins.open = stop
        try:
            with self.assertRaises(RuntimeError):
                P.only_eia({last})
        finally:
            builtins.open = real
            P.EIA_DIR = saved
        self.assertEqual(seen, [next(s for s, v in P.EIA.items() if v[0] == last) + ".json"])
        # the freight reader: only the BLS cache, filtered to the ids
        fake = lambda cache_dir=None, series=None, sid=None, meta_of=None: [({"id": "a"}, {"id": "a"}), ({"id": "b"}, {"id": "b"})]
        saved_fi = P.FI.bls_series
        P.FI.bls_series = fake
        try:
            self.assertEqual([m["id"] for _, m in P.only_bls({"a"})], ["a"])
        finally:
            P.FI.bls_series = saved_fi

    def test_every_reader_names_ids_without_reading_anything_and_only_the_pink_sheet_reader_names_its_series(self):
        self.assertEqual(sorted(P.ONLY_READERS), ["bls", "eia-coal", "eia-spot", "imf-pcps", "usgs-mcs", "wb-pink"])
        for src, (known, reader) in P.ONLY_READERS.items():
            self.assertTrue(known(), src)
            self.assertTrue(callable(reader))
        pink = {v[0] for v in P.PINK.values()} | {v[0] for v in P.INDEX_SERIES.values()}
        self.assertEqual(P.ONLY_READERS["wb-pink"][0](), pink)
        for src, (known, _) in P.ONLY_READERS.items():
            if src != "wb-pink":
                self.assertFalse(known() & pink, src)
        # the ids the table names are the builder's own tables
        self.assertEqual(P.ONLY_READERS["eia-spot"][0](), {v[0] for v in P.EIA.values()})
        self.assertEqual(P.ONLY_READERS["eia-coal"][0](), {P.METCOAL_PRICE_ID})

    # ---- the command line, and the weekly build

    def run_main(self, argv):
        saved = sys.argv, P.OUT
        sys.argv, P.OUT = ["build_prices.py"] + argv, self.d
        out = io.StringIO()
        try:
            with contextlib.redirect_stdout(out):
                P.main()
        finally:
            sys.argv, P.OUT = saved
        return out.getvalue()

    def test_the_flag_is_read_before_the_paths(self):
        self.fixture([(fixture_row("usgs-fixture-a", "bauxite", "Bauxite"), self.YEARS)])
        text = self.run_main(["--only", "usgs-fixture-a"])
        self.assertIn("usgs-fixture-a", text)
        self.assertIn("usgs-fixture-a", [m["id"] for m in self.index()])
        before = self.snapshot()
        with self.assertRaises(SystemExit) as cm:
            self.run_main(["--only", "no-such-series-m"])
        self.assertIn("no-such-series-m", str(cm.exception))
        self.assertIn("nothing was written", str(cm.exception))
        with self.assertRaises(SystemExit):
            self.run_main(["--only", "--dp-only"])
        with self.assertRaises(SystemExit):
            self.run_main(["somewhere.xlsx", "--only"])
        self.assertEqual(self.snapshot(), before)

    def test_the_weekly_build_and_the_add_only_mode_write_the_same_bytes(self):
        # main() with every input missing but the USGS file keeps the old entries and rebuilds the one it can read: the same index as --only gives
        other = os.path.join(self.tmp.name, "other")
        shutil.copytree(self.d, other)
        self.fixture([(fixture_row("usgs-fixture-a", "bauxite", "Bauxite"), self.YEARS)])
        self.run_only(["usgs-fixture-a"])
        saved = P.OUT, P.usgs_file, P.freight_series, sys.argv
        P.OUT, P.usgs_file, P.freight_series = other, (lambda _d: os.path.join(self.usgs, "MCS2026_Commodities_Data.csv")), (lambda *a, **k: [])
        sys.argv = ["build_prices.py", os.path.join(other, "no-pink.xlsx"), os.path.join(other, "no-eia")]
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                P.main()
        finally:
            P.OUT, P.usgs_file, P.freight_series, sys.argv = saved
        for name in ("index.json", "figures.json", "usgs-fixture-a.json"):
            with open(os.path.join(other, name), "rb") as a, open(os.path.join(self.d, name), "rb") as b:
                self.assertEqual(a.read(), b.read(), name)

    def test_the_weekly_build_keeps_the_kind_of_a_series_it_does_not_rebuild(self):
        stripped = [{k: v for k, v in m.items() if k != "kind"} for m in self.index()]
        with open(os.path.join(self.d, "index.json"), "w") as f:
            json.dump(stripped, f, separators=(",", ":"))
        saved = P.OUT, P.usgs_file, P.freight_series, sys.argv
        P.OUT, P.usgs_file, P.freight_series = self.d, (lambda _d: None), (lambda *a, **k: [])
        sys.argv = ["build_prices.py", os.path.join(self.d, "no-pink.xlsx"), os.path.join(self.d, "no-eia")]
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                P.main()
        finally:
            P.OUT, P.usgs_file, P.freight_series, sys.argv = saved
        with open(os.path.join(self.d, "index.json"), "rb") as a, open(os.path.join(DATA, "index.json"), "rb") as b:
            self.assertEqual(a.read(), b.read())

    def test_dp_only_still_changes_nothing_on_the_published_index(self):
        before = self.snapshot()
        self.assertEqual(P.dp_only(self.d), 0)
        self.assertEqual(self.snapshot(), before)

    # ---- the table that the packages after this one add to

    def test_a_source_is_added_with_one_entry_of_the_table(self):
        doc = {"id": "fixture-m", "freq": "M", "start": "2020-01", "v": [100.0 + i for i in range(30)]}
        meta = P.meta_of("fixture-m", "steel", "Fixture", "index (1982 = 100)", "M", "bls", "2020-01", "2022-06", basis="Producer price index")
        readers = {"fixture": (lambda: {"fixture-m"}, lambda want: [(doc, meta)] if "fixture-m" in want else [])}
        saved = P.KIND_OF_ID
        P.KIND_OF_ID = {"fixture-m": "index"}
        try:
            self.run_only(["fixture-m"], readers=readers)
        finally:
            P.KIND_OF_ID = saved
        new = {m["id"]: m for m in self.index()}
        self.assertEqual(new["fixture-m"]["kind"], "index")
        self.assertEqual(list(new["fixture-m"])[list(new["fixture-m"]).index("basis") + 1], "kind")
        self.assertTrue(os.path.exists(os.path.join(self.d, "fixture-m.json")))


METCOAL_CACHE = os.path.join(ROOT, "pipeline", "cache", "metcoal_price.json")


def made_metcoal_cache(first=2001, last=2008, **kw):
    cache = {"source": "eia-coal", "series": "COAL.EXPORT_PRICE.MET-TOT-TOT.A", "name": "Export price : metallurgical : total world : all terminals : annual",
             "units": "$/short ton", "start": str(first), "end": str(last), "report": "Monthly Report 545",
             "preliminary": "Preliminary sentence.", "final_by": "Final sentence.",
             "definition": {"text": "A definition.", "page": "https://example.invalid/t12.pdf", "in": "Note under Table 12", "read": "2026-12-02"},
             "years": {str(y): 100.5 + y - first for y in range(first, last + 1)}}
    cache.update(kw)
    return cache


class MetcoalExportPrice(unittest.TestCase):
    """The EIA's annual export price of metallurgical coal: built from the tracked cache, a unit value, its last year estimated."""

    @classmethod
    def setUpClass(cls):
        with open(METCOAL_CACHE, encoding="utf-8") as f:
            cls.cache = json.load(f)
        cls.entry = {m["id"]: m for m in jload("index.json")}[P.METCOAL_PRICE_ID]

    def test_the_series_file_is_the_cache_year_by_year(self):
        doc = jload(P.METCOAL_PRICE_ID + ".json")
        years = list(self.cache["years"])
        self.assertEqual(years, [str(y) for y in range(int(self.cache["start"]), int(self.cache["end"]) + 1)])
        self.assertEqual(doc, {"id": P.METCOAL_PRICE_ID, "freq": "A", "start": self.cache["start"], "v": [self.cache["years"][y] for y in years]})
        self.assertEqual((self.entry["start"], self.entry["end"]), (self.cache["start"], self.cache["end"]))

    def test_the_entry_is_an_annual_unit_value_of_the_registry_source(self):
        e = self.entry
        self.assertEqual((e["freq"], e["s"], e["k"], e["unit"], e["kind"]), ("A", "eia-coal", "met-coal", "USD/short ton", "unit-value"))
        self.assertEqual(e["s"], self.cache["source"])
        with open(os.path.join(ROOT, "data", "sources.json"), encoding="utf-8") as f:
            self.assertIn(e["s"], {x["id"] for x in json.load(f)})
        self.assertEqual(e["name"], P.METCOAL_PRICE_NAME)
        self.assertEqual(e["name"], "Metallurgical coal, US export unit value", "the atlas's name; the EIA's title is in the basis")
        self.assertNotIn("average", e["name"].lower())
        self.assertNotIn("realOf", e)
        self.assertNotIn("hidden", e)

    def test_only_the_last_year_is_estimated(self):
        end = self.cache["end"]
        self.assertEqual(self.entry["est"], [[f"{end}-01", f"{end}-12"]])
        made = P.metcoal_price_series(made_metcoal_cache(2001, 2008))[0][1]
        self.assertEqual(made["est"], [["2008-01", "2008-12"]], "the rule is the last year of the cache, whatever it is")
        self.assertEqual(P.metcoal_price_series(made_metcoal_cache(1990, 2003))[0][1]["est"], [["2003-01", "2003-12"]])

    def test_the_words_of_the_entry_are_the_files_and_the_pages_own(self):
        c, e = self.cache, self.entry
        d = c["definition"]
        for text in (c["series"], c["name"], c["units"], d["text"], d["page"], d["read"], c["report"], "no grade and no contract"):
            self.assertIn(text, e["basis"])
        self.assertIn(f'which the EIA titles "{c["name"]}" ({c["units"]})', e["basis"], "the EIA's own title of the series, in quotation marks")
        self.assertIn(c["preliminary"], e["note"])
        self.assertIn(c["final_by"], e["note"])
        for word in ("market price", "benchmark", "quote", "public domain"):
            self.assertNotIn(word, (e["basis"] + e["note"]).lower(), "the entry does not call the series what it is not")

    def test_the_published_entry_is_what_the_builder_makes_of_the_cache(self):
        ((doc, meta),) = P.metcoal_price_series()
        self.assertTrue(P.prepare(doc, meta))
        self.assertEqual(json.dumps(meta), json.dumps(self.entry))
        self.assertEqual(list(meta)[-1], "dp")
        figure = jload("figures.json")["met-coal"]
        self.assertEqual({k: self.entry[k] for k in figure}, figure)

    def test_it_is_the_first_series_of_the_page_and_the_only_one(self):
        self.assertEqual([m["id"] for m in jload("index.json") if m["k"] == "met-coal"], [P.METCOAL_PRICE_ID])
        self.assertNotIn("met-coal", P.OPENS_ON, "one series needs no entry")

    def test_the_kind_is_the_table_and_the_table_names_the_series(self):
        self.assertEqual(P.KIND_OF_ID[P.METCOAL_PRICE_ID], "unit-value")
        ((_, meta),) = P.metcoal_price_series()
        saved = dict(P.KIND_OF_ID)
        try:
            del P.KIND_OF_ID[P.METCOAL_PRICE_ID]
            self.assertIsNone(P.kind_of(meta), "nothing else in the entry says it is a unit value: the table does")
        finally:
            P.KIND_OF_ID.clear()
            P.KIND_OF_ID.update(saved)

    def test_a_cache_that_is_not_what_the_extractor_writes_is_refused(self):
        for bad in (made_metcoal_cache(units="$/tonne"),
                    made_metcoal_cache(years={"2001": 1.0, "2002": 2.0, "2004": 3.0}, start="2001", end="2004"),
                    made_metcoal_cache(end="2009")):
            with self.assertRaises(P.BuildError):
                P.metcoal_price_series(bad)

    def test_no_cache_gives_no_series_and_the_add_only_mode_says_so(self):
        saved = P.METCOAL_PRICE_FILE
        try:
            P.METCOAL_PRICE_FILE = os.path.join(tempfile.gettempdir(), "no-such-metcoal-price.json")
            self.assertEqual(P.metcoal_price_series(), [])
            with self.assertRaises(P.OnlyError):
                P.only_metcoal({P.METCOAL_PRICE_ID})
        finally:
            P.METCOAL_PRICE_FILE = saved

    def test_the_add_only_mode_rebuilds_the_published_files_from_the_cache_alone(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = os.path.join(tmp, "prices")
            shutil.copytree(DATA, d)
            def snapshot():
                out = {}
                for n in os.listdir(d):
                    with open(os.path.join(d, n), "rb") as f:
                        out[n] = f.read()
                return out
            tracked = snapshot()
            idx = [m for m in jload("index.json") if m["id"] != P.METCOAL_PRICE_ID]
            os.remove(os.path.join(d, P.METCOAL_PRICE_ID + ".json"))
            for name, obj in (("index.json", idx), ("figures.json", P.figures_of(idx))):
                with open(os.path.join(d, name), "w") as f:
                    json.dump(obj, f, separators=(",", ":"))
            self.assertNotEqual(snapshot()["index.json"], tracked["index.json"])
            saved = (P.OUT, builtins.open)
            opened = []
            real_open = builtins.open

            def spy(file, *a, **k):
                opened.append(str(file))
                return real_open(file, *a, **k)
            try:
                builtins.open = spy
                lines = P.only_mode([P.METCOAL_PRICE_ID], d)
            finally:
                builtins.open = real_open
                P.OUT = saved[0]
            after = snapshot()
            self.assertEqual(after, tracked, "the same bytes as the published files")
            self.assertTrue(lines[-1].endswith("files changed: index.json, figures.json, " + P.METCOAL_PRICE_ID + ".json"), lines[-1])
            self.assertFalse([f for f in opened if os.sep + "raw" + os.sep in f], "no file of raw/ is opened")
            self.assertTrue(any(f.endswith("metcoal_price.json") for f in opened))

    def test_the_weekly_build_appends_it_and_the_job_does_not_extract_it(self):
        def text(*parts):
            with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
                return f.read()
        self.assertIn("produced += metcoal_price_series()", text("pipeline", "prices", "build_prices.py"))
        for f in ("fetch_prices.py", "update_annual.py"):
            for r, _, fs in os.walk(os.path.join(ROOT, "pipeline")):
                if f in fs:
                    self.assertNotIn("extract_metcoal", text(os.path.relpath(os.path.join(r, f), ROOT)), f"{f}: a job never extracts the file kept by hand")
        for name in os.listdir(os.path.join(ROOT, ".github", "workflows")):
            self.assertNotIn("extract_metcoal", text(".github", "workflows", name), name)


class OnlyModeIsDocumented(unittest.TestCase):
    def test_the_updating_guide_describes_the_mode_where_it_belongs(self):
        with open(os.path.join(ROOT, "docs", "UPDATING.md"), encoding="utf-8") as f:
            text = f.read()
        heading = "### Adding a price series without rebuilding the others (the add-only mode)"
        self.assertEqual(text.count(heading), 1)
        self.assertLess(text.index(heading), text.index("### Metallurgical coal by pair of countries"))
        section = text[text.index(heading):text.index("\n### ", text.index(heading) + 1)]
        self.assertIn("pipeline/prices/build_prices.py --only <series id>", section)
        for source in P.ONLY_READERS:  # every source a reader serves is named in the text
            self.assertIn(f"`{source}`", section)
        for word in ("ONLY_READERS", "KIND_OF_ID", "never merged by hand", "A second run", "nothing written", "weekly job keeps the full mode"):
            self.assertIn(word, section)
        self.assertNotRegex(section, r"(?i)public domain|\bPR[0-9]\b|\bPX[0-9]")


NUMBER_WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen",
                "seventeen", "eighteen", "nineteen", "twenty"]


class EiaDailyProductPrices(unittest.TestCase):
    """The daily product prices of the EIA that follow the first eight (US Gulf Coast gasoline and ultra-low sulphur diesel, Los Angeles RBOB gasoline and CARB
    diesel): their place in the tables of the builder and the index, the places that count the EIA's files in words, and the Los Angeles port."""

    # the hand-written expectation of this class: the series of the EIA that came after the first eight, and the commodity they sit in
    ADDED_DAILY = ("usgc-gasoline-d", "la-rbob-d", "usgc-ulsd-d", "la-carb-d")

    def setUp(self):
        self.idx = jload("index.json")
        self.by = {m["id"]: m for m in self.idx}

    @staticmethod
    def text(*parts):
        with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
            return " ".join(f.read().split())  # one line: the documents wrap their sentences

    def test_the_series_the_weekly_job_asks_for_are_the_keys_of_the_table_and_it_has_no_other_list(self):
        import fetch_prices as F
        from unittest import mock

        ids = {v[0] for v in P.EIA.values()}
        for sid in self.ADDED_DAILY:
            self.assertIn(sid, ids)
            self.assertIn(sid, P.ADDED, "listed after the original benchmark of the commodity")
        asked = []

        def no_row(url):  # no request is made by this test: the runner of the client answers "no row" to whatever is asked
            asked.append(url)
            return 200, json.dumps({"response": {"total": "0", "dateFormat": "YYYY-MM-DD", "frequency": "daily", "data": []}})

        with tempfile.TemporaryDirectory() as tmp, contextlib.ExitStack() as stack:
            for obj, name, value in ((F, "RAW_EIA", os.path.join(tmp, "raw")), (F.eia_api, "RUNNER", no_row), (F.eia_api, "_last_end", None),
                                     (F.eia_api.time, "sleep", lambda seconds: None), (F.status, "get", lambda source: {})):
                stack.enter_context(mock.patch.object(obj, name, value))
            stage = os.path.join(tmp, "stage")
            os.mkdir(stage)
            with open(os.devnull, "w") as dn, contextlib.redirect_stdout(dn):
                info, err, updated = F.fetch_eia(stage)
            self.assertFalse(os.path.exists(os.path.join(tmp, "raw")), "no window is written for a series that gave no row")
        self.assertEqual((updated, len(asked)), (0, 2), "two requests serve every key of the table")
        self.assertIn("series refused (no row for this series)", err)
        petroleum, henry_hub = asked
        self.assertTrue(petroleum.startswith("https://api.eia.gov/v2/petroleum/pri/spt/data?"), petroleum)
        self.assertEqual(re.findall(r"facets\[series\]\[\]=([^&]+)", petroleum), [stem[:-1] for stem in P.EIA if not stem.startswith("RNG")],
                         "one series for each key of the table, in its order, without the final d of the key")
        self.assertTrue(henry_hub.startswith("https://api.eia.gov/v2/natural-gas/pri/fut/data?"), henry_hub)
        self.assertEqual(re.findall(r"facets\[series\]\[\]=([^&]+)", henry_hub), ["RNGWHHD"])
        self.assertEqual([stem for stem in P.EIA if stem.startswith("RNG")], ["RNGWHHDd"])
        self.assertTrue(all(stem.endswith("d") for stem in P.EIA))
        self.assertFalse([u for u in asked if "www." in u])
        with open(F.__file__, encoding="utf-8") as fh:
            source = fh.read()
        self.assertNotIn("hist_xls", source)
        self.assertNotIn("www.eia.gov/dnav", source)
        self.assertIn(f"{len(P.EIA)} series", F.__doc__.split("eia-spot", 1)[1].split("\n", 1)[0], "the docstring counts the series of the table")

    def test_the_new_series_are_daily_quotes_of_the_eia_with_the_files_own_description(self):
        for sid in self.ADDED_DAILY:
            with self.subTest(sid):
                m = self.by[sid]
                self.assertEqual((m["s"], m["unit"], m["freq"], m["k"]), ("eia-spot", "USD/gal", "D", "refined-products"))
                self.assertNotIn("kind", m)
                self.assertNotIn("hidden", m)
                self.assertTrue(m["basis"].startswith("EIA series "))
                self.assertIn("(Dollars per Gallon)", m["basis"])
                self.assertEqual(jload(sid + ".json")["freq"], "D")

    def test_the_four_follow_the_four_original_daily_series_of_the_commodity_and_the_page_still_opens_on_the_first(self):
        daily = [m for m in self.idx if m["k"] == "refined-products" and m["freq"] == "D"]
        self.assertEqual([m["id"] for m in daily], [m["id"] for m in sorted(daily, key=P.order_key)], "the index is in the order of the builder")
        old = [m["id"] for m in daily if m["id"] not in P.ADDED]
        new = [m["id"] for m in daily if m["id"] in P.ADDED]
        self.assertEqual(sorted(new), sorted(self.ADDED_DAILY))
        self.assertEqual([m["id"] for m in daily], old + new, "every added series stands after every original one")
        self.assertEqual(old[0], P.OPENS_ON["refined-products"])
        fig = jload("figures.json")
        self.assertEqual(fig["refined-products"]["id"], P.OPENS_ON["refined-products"], "the key figure of the page is not changed by the new series")

    def test_the_documents_name_the_number_of_files_the_table_holds_in_words(self):
        n = len(P.EIA)
        self.assertLess(n, len(NUMBER_WORDS))
        notice = self.text("NOTICE.md")
        names = re.search(r"The EIA's daily spot prices \(([^)]*?) and the (\w+) other series of the price drawer\)", notice)
        self.assertTrue(names, "the NOTICE paragraph on the EIA's daily spot prices")
        listed = len(re.split(r", | and ", names.group(1)))  # Brent, WTI, Henry Hub: the series the sentence names itself
        self.assertEqual(names.group(2), NUMBER_WORDS[n - listed], "the other series of the price drawer")
        for pattern in (r"The (\w+) series are published in full in `data/prices/\*-d\.json`", r"the (\w+) series stay on the site with that credit"):
            found = re.search(pattern, notice)
            self.assertTrue(found, pattern)
            self.assertEqual(found.group(1), NUMBER_WORDS[n], pattern)
        methodology = self.text("METHODOLOGY.md")
        bullet = methodology[methodology.index("- Daily prices: EIA spot series"):]
        bullet = bullet[:bullet.index(" - Freight (the")]
        for name in ("US Gulf Coast gasoline", "ultra-low sulphur diesel", "Los Angeles reformulated RBOB gasoline", "CARB diesel"):
            self.assertIn(name, bullet)
        self.assertRegex(bullet, r"first read on \d+ \w+ 2026, are read by the weekly job like the other eight")
        self.assertIn("a choice made without the owner, listed in PROGRESS.md", bullet)
        self.assertNotRegex(methodology, r"(?i)\b(?:eight|8) daily EIA series")
        self.assertNotRegex(bullet, r"(?i)public domain")

    def test_the_registry_counts_its_files_in_words_and_names_the_new_series(self):
        with open(os.path.join(ROOT, "data", "sources.json"), encoding="utf-8") as f:
            entry = next(e for e in json.load(f) if e["id"] == "eia-spot")
        found = re.search(r'Of the (\w+) spot files the atlas downloaded until 17 December 2026 \(sheet "Contents"\), (\w+) gave "Source: U\.S\. Energy Information Administration" '
                          r"and (\w+) left the source cell empty\.", entry["licence"])
        self.assertTrue(found, "the sentence on the Contents sheets of the files that were downloaded")
        words = [NUMBER_WORDS.index(w) for w in found.groups()]
        self.assertEqual(words[0], len(P.EIA))
        self.assertEqual(words[1] + words[2], words[0], "every file either gives a source or leaves the cell empty")  # the counts themselves: test_prices_raw.py, from the files
        self.assertTrue(entry["licence"].rstrip().endswith("(terms to be confirmed)"))
        for words_of_use in ("US Gulf Coast gasoline", "ultra-low sulphur diesel", "Los Angeles reformulated gasoline and CARB diesel"):
            self.assertIn(words_of_use, entry["use"])

    def test_the_registry_says_how_the_daily_series_are_read_now_and_holds_nothing_that_could_be_a_key(self):
        with open(os.path.join(ROOT, "data", "sources.json"), encoding="utf-8") as f:
            entry = next(e for e in json.load(f) if e["id"] == "eia-spot")
        self.assertIn("whose price rows, read on 22 December 2026, give for each price its series, its description, its date and its unit, and have no field for a source.",
                      entry["licence"])
        self.assertIn("api.eia.gov", entry["access"])
        self.assertIn("15 December 2026", entry["access"], "the last day read from the files that were downloaded")
        self.assertNotIn("checked", entry["access"], "the files are no longer asked for")
        self.assertIn("two requests a run", entry["access"])
        self.assertIn("EIA_API_KEY", entry["key"])
        self.assertNotRegex(entry["key"], r"(?i)\bfree\b")
        for field in ("key", "access"):
            self.assertIsNone(re.search(r"[A-Za-z0-9]{24,}", entry[field]), f"{field}: a run of letters and digits that could be a key")
        self.assertEqual(list(entry), ["id", "name", "publisher", "url", "licence", "update", "access", "use", "key"])

    def test_the_los_angeles_port_lists_no_series_and_no_gulf_coast_series_has_a_place(self):
        # the EIA's "Los Angeles" is delivery in any port city in southern California: no port is named as the place of the two series
        with open(os.path.join(ROOT, "data", "infrastructure", "ports.geojson"), encoding="utf-8") as f:
            ports = {x["properties"]["id"]: x["properties"] for x in json.load(f)["features"]}
        named = sorted(m["id"] for m in self.idx if "Los Angeles" in m.get("basis", ""))
        self.assertTrue(named, "the index holds series quoted at Los Angeles")
        self.assertEqual(ports["los-angeles-long-beach"].get("prices", []), [])
        for place in ports.values():
            for sid in place.get("prices", []):
                self.assertIn(sid, self.by, f"{place['id']} names a series the index does not hold")
                self.assertNotIn(sid, ("usgc-gasoline-d", "usgc-ulsd-d"), "a coast is not a point")


if __name__ == "__main__":
    unittest.main()
