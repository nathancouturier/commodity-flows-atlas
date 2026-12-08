"""The LNG page's reference wording: the head sentence of the customs caveat holds the computed share of customs tonnage in the industry total of the same
year, and no GIIGNL figure beyond the ones the page already cites is added anywhere.

The share is an Atlas calc of two figures the page already cites: the customs world total of the table (data/commodities/lng.json, `exports.world`) over the
world total of GIIGNL's annual report for the same year (`LNG_REFERENCE` in build_commodities.py, the only place the industry figures are typed). With no GIIGNL
row of the year, the clause is not written. The head is also the discrepancy sentence that the page prints once (CommodityView seenAbove): it stays one piece.

The strings of the forbidden set are typed here and nowhere else: they are the figures of the GIIGNL report that the page does not cite (capacities and the
spot and short-term total), kept out by the atlas's rule (one headline figure of an industry report, no table: a choice made without the owner, listed in PROGRESS.md). A bare number such as
12.0 is not forbidden: it would match unrelated figures.

Mutations caught: the clause built from IGU's row (another percentage); the share rounded to another digit; the clause written when no GIIGNL row has the year;
a GIIGNL figure that LNG_REFERENCE does not hold added to lng.json, natural-gas.json or the registry; GIIGNL_LICENCE edited.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_lng_reference.py"
"""
import json
import os
import re
import sys
import types
import unittest
from unittest import mock

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
for sub in ("infrastructure", "commodities", "trade"):
    sys.path.insert(0, os.path.join(ROOT, "pipeline", sub))

import build_commodities as B  # noqa: E402

# the atlas's rule (one headline figure of an industry report, no table: a choice made without the owner, listed in PROGRESS.md): these figures of the GIIGNL report are not cited anywhere
FORBIDDEN = ["524 MTPA", "1,247", "182.6"]
CLAUSE = re.compile(r"\(customs tonnage is (\d+)% of the (\S+) (\S+) that (\S+) gives for (\d{4})\)")


def load(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return json.load(f)


def head_for(world, year, reference=None, rows=None):
    """The head sentence of the LNG caveat as caveats() builds it, for a customs table of `world` Mt in `year` and a given LNG_REFERENCE."""
    eia = types.SimpleNamespace(s={("67-2", "MT"): {}}, lpg_us=None)
    docs = {"lpg": {"consumption": {"y": 2000}},
            "lng": {"exports": {"world": world, "y": year, "rows": rows or [{"c": "AUS", "v": 70.0}, {"c": "USA", "v": 60.0}]}}}
    with mock.patch.object(B, "LNG_REFERENCE", reference if reference is not None else B.LNG_REFERENCE):
        out = B.caveats(docs, eia)["lng"]
    return out["discrepancies"][0], out["exports"]


class TheShare(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lng = load("data", "commodities", "lng.json")

    def test_the_published_head_holds_the_share_of_the_giignl_row_of_the_same_year(self):
        lw, ly = self.lng["exports"]["world"], self.lng["exports"]["y"]
        row = [r for r in B.LNG_REFERENCE if r[0] == "GIIGNL" and r[5] == "world LNG trade" and r[4] == ly]
        self.assertEqual(len(row), 1, "one GIIGNL world-trade row for the year of the customs table")
        v, u = row[0][2], row[0][3]
        head = self.lng["discrepancies"][0]
        m = CLAUSE.search(head)
        self.assertTrue(m, head)
        self.assertEqual((m.group(1), m.group(2), m.group(3), m.group(4), m.group(5)), (f"{lw / v:.0%}"[:-1], f"{v:g}", u, "GIIGNL", str(ly)))
        # right after "below the industry totals", before the references
        self.assertIn(f"below the industry totals (customs tonnage is {lw / v:.0%} of the {v:g} {u} that GIIGNL gives for {ly}). ", head)

    def test_the_head_is_one_piece_the_page_prints_once(self):
        caveat = self.lng["exports"]["caveat"]
        head = self.lng["discrepancies"][0]
        self.assertTrue(caveat.startswith(head))
        self.assertEqual(len(self.lng["discrepancies"]), 1)
        self.assertEqual(head.count("customs tonnage is "), 1)

    def test_the_share_is_computed_from_the_reference_not_typed(self):
        for world, year in ((371.32, 2024), (100.0, 2025)):
            head, text = head_for(world, year)
            row = next(r for r in B.LNG_REFERENCE if r[0] == "GIIGNL" and r[5] == "world LNG trade" and r[4] == year)
            self.assertIn(f"(customs tonnage is {world / row[2]:.0%} of the {row[2]:g} {row[3]} that GIIGNL gives for {year})", head)
            self.assertTrue(text.startswith(head))

    def test_the_igu_row_of_the_same_year_is_not_the_one_used(self):
        igu = next(r for r in B.LNG_REFERENCE if r[0] == "IGU")
        giignl = next(r for r in B.LNG_REFERENCE if r[0] == "GIIGNL" and r[5] == "world LNG trade" and r[4] == igu[4])
        self.assertNotEqual(giignl[2], igu[2], "the two publishers give different totals for the year, so the test can tell them apart")
        head, _ = head_for(300.0, igu[4])
        self.assertIn(f"{300.0 / giignl[2]:.0%} of the {giignl[2]:g}", head)
        self.assertNotIn(f"{300.0 / igu[2]:.0%} of the {igu[2]:g}", head)

    def test_with_no_giignl_row_of_the_year_the_clause_is_not_written(self):
        head, text = head_for(371.32, 2024, [r for r in B.LNG_REFERENCE if not (r[0] == "GIIGNL" and r[5] == "world LNG trade" and r[4] == 2024)])
        self.assertNotIn("customs tonnage is", head)
        self.assertIn("below the industry totals. ", head)
        # a year that the reference does not hold at all
        head, _ = head_for(371.32, 1999)
        self.assertNotIn("customs tonnage is", head)
        # an IGU row alone is not a GIIGNL row
        head, _ = head_for(371.32, 2024, [("IGU", "World LNG Report 2026 edition", 437.0, "Mt", 2024, "world LNG trade")])
        self.assertNotIn("customs tonnage is", head)

    def test_the_share_is_rounded_to_the_whole_percent(self):
        row = next(r for r in B.LNG_REFERENCE if r[0] == "GIIGNL" and r[5] == "world LNG trade")
        year = row[4]
        for world in (row[2] * 0.4549, row[2] * 0.4551):
            head, _ = head_for(world, year)
            self.assertEqual(CLAUSE.search(head).group(1), f"{round(world / row[2] * 100):d}")

    def test_the_other_sentences_of_the_caveat_are_still_there(self):
        _, text = head_for(371.32, 2024)
        self.assertIn("dominant LNG exporter", text)
        self.assertIn("Country profiles show no world rank for LNG trade; their capacity lines show one.", text)
        self.assertNotIn("no world rank for LNG.", text)


class NoteOnWorldRankAgreesWithTheProfiles(unittest.TestCase):
    def test_no_note_of_the_lng_page_denies_a_rank_that_a_profile_shows(self):
        """Mutation: the old sentence back ("Country profiles show no world rank for LNG."), which the capacity lines of the profiles make false."""
        profiles = os.path.join(ROOT, "data", "countries", "profiles")
        ranked = []
        for name in sorted(os.listdir(profiles)):
            if name.endswith(".json"):
                lines = load("data", "countries", "profiles", name).get("capacity") or []
                if any(x.get("k") == "lng" and x.get("rank") for x in lines):
                    ranked.append(name)
        self.assertTrue(ranked, "the profiles carry LNG capacity lines with a world rank")
        text = json.dumps(load("data", "commodities", "lng.json"), ensure_ascii=False)
        self.assertNotIn("no world rank for LNG.", text)
        self.assertEqual(text.count("Country profiles show no world rank for LNG trade; their capacity lines show one."), 3)


class NoGiignlFigureBeyondTheOnesTheReferenceHolds(unittest.TestCase):
    def test_no_forbidden_figure_in_the_pages_or_the_registry(self):
        reg = {s["id"]: s for s in load("data", "sources.json")}
        texts = {"lng.json": json.dumps(load("data", "commodities", "lng.json"), ensure_ascii=False),
                 "natural-gas.json": json.dumps(load("data", "commodities", "natural-gas.json"), ensure_ascii=False),
                 "giignl-2026": json.dumps(reg["giignl-2026"], ensure_ascii=False)}
        for name, t in texts.items():
            for bad in FORBIDDEN:
                self.assertNotIn(bad, t, f"{bad} in {name}")

    def test_every_figure_of_the_industry_reports_in_the_caveat_is_a_row_of_the_reference(self):
        head = load("data", "commodities", "lng.json")["discrepancies"][0]
        held = {(f"{r[2]:g}", r[3], str(r[4])) for r in B.LNG_REFERENCE}
        found = re.findall(r"(\d[\d.,]*) (Mt) in (\d{4})", head)
        self.assertTrue(found)
        for fig in found:
            self.assertIn(fig, held, f"{fig} is not in LNG_REFERENCE")

    def test_the_registry_text_of_giignl_is_the_constant_and_has_not_been_widened(self):
        reg = {s["id"]: s for s in load("data", "sources.json")}["giignl-2026"]
        self.assertEqual(reg["licence"], B.GIIGNL_LICENCE)
        self.assertTrue(reg["licence"].startswith("Public PDF, (c) GIIGNL; one world total and the order the report gives are cited"))
        self.assertIn("none of its country tables is copied", reg["licence"])

    def test_the_capacity_tables_say_nothing_of_giignl(self):
        lng = load("data", "commodities", "lng.json")
        for e in lng["extra"]:
            if e["key"].endswith("-capacity"):
                self.assertNotIn("GIIGNL", json.dumps(e))
                self.assertNotIn("giignl", json.dumps(e))


if __name__ == "__main__":
    unittest.main()
