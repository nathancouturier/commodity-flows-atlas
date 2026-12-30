"""The LNG page's reference wording and its ranking: the head sentence of the customs caveat holds the computed share of customs tonnage in the industry total of the
same year, the exporters are ranked on the ten figures of GIIGNL_EXPORTERS, and no other GIIGNL figure is added anywhere.

The share is an Atlas calc of two figures the page already cites: the customs world total of the table (data/commodities/lng.json, `exports.world`) over the
world total of GIIGNL's annual report for the same year (`LNG_REFERENCE` in build_commodities.py, the only place the industry figures are typed). With no GIIGNL
row of the year, the clause is not written. The head is also the discrepancy sentence that the page prints once (web/src/lib/commodityNotes.ts): it stays one piece.

The ranking (`GIIGNL_EXPORTERS`): the report forbids the reproduction of its content without consent, so the atlas cites ten rows and the world total as facts, with
the source and the year, and nothing else of the table. The ten figures are typed a second time here: a figure changed in one place alone fails.

The strings of the forbidden set are typed here and nowhere else: they are the figures of the GIIGNL report that the page does not cite (capacities and the
spot and short-term total), kept out by the atlas's rule (the world totals and the ten largest exporters, no other figure of the report on the page). A bare number such as
12.0 is not forbidden: it would match unrelated figures.

Mutations caught: the clause built from IGU's row (another percentage); the share rounded to another digit; the clause written when no GIIGNL row has the year;
a GIIGNL figure that LNG_REFERENCE does not hold added to lng.json, natural-gas.json or the registry; GIIGNL_LICENCE edited; an eleventh exporter, a changed figure, the
world total of the customs data under GIIGNL's rows, the ranking after the customs table, the ranking in a country profile.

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

# the atlas's rule (the world totals and the ten largest exporters, no other figure of the report on the page): these figures of the GIIGNL report are not cited anywhere
FORBIDDEN = ["524 MTPA", "1,247", "182.6"]
# the ranking, typed again: GIIGNL annual report 2026, page 11 of the PDF, LNG received in 2025 by country of origin (Mt); Russia is the sum of the report's two columns
EXPORTERS_2025 = [("USA", 109.1), ("QAT", 80.5), ("AUS", 78.8), ("RUS", 30.7), ("MYS", 27.3), ("IDN", 15.9), ("NGA", 14.2), ("OMN", 11.5), ("DZA", 9.4), ("PNG", 8.7)]
WORLD_2025 = 427.9
CLAUSE = re.compile(r"\(customs tonnage is (\d+)% of the (\S+) (\S+) that (\S+) gives for (\d{4})\)")


def load(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return json.load(f)


def head_for(world, year, reference=None, rows=None):
    """The head sentence of the LNG caveat as caveats() builds it, for a customs table of `world` Mt in `year` and a given LNG_REFERENCE."""
    eia = types.SimpleNamespace(s={("67-2", "MT"): {}}, lpg_us=None)
    docs = {"lpg": {"consumption": {"y": 2000}}, "uranium": {"exports": {"y": 2000, "u": "kt", "rows": []}},  # the pages whose tables caveats() reads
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
        head, text = head_for(371.32, 2024)
        self.assertTrue(head.startswith("The exporters are ranked on GIIGNL's figures; the importers, the main flows, the lanes and the country pages are customs tonnage (CEPII BACI, "))
        self.assertIn("Customs data miss part of the trade: EIA (U.S. liquefied natural gas exports, series N9133US2, public domain) gives 4,367 bcf in 2024, about 90.9 Mt", text)
        self.assertIn("against 60.0 Mt in the customs table of the exporters, where Australia comes first (70.0 Mt) and the United States second.", text)
        self.assertIn("Country profiles show no world rank for LNG trade; their capacity lines show one.", text)
        self.assertNotIn("no world rank for LNG.", text)

    def test_the_sentence_on_what_customs_data_miss_rests_on_the_figures(self):
        """It is written while EIA's figure is above the customs one, and names a first exporter only when that is not the United States."""
        _, text = head_for(371.32, 2024, rows=[{"c": "USA", "v": 80.0}, {"c": "AUS", "v": 70.0}])
        self.assertIn("against 80.0 Mt in the customs table of the exporters. Country profiles", text)
        self.assertNotIn("comes first", text)
        _, text = head_for(371.32, 2024, rows=[{"c": "USA", "v": 95.0}, {"c": "AUS", "v": 70.0}])
        self.assertNotIn("Customs data miss part of the trade", text)
        _, text = head_for(371.32, 2024, rows=[{"c": "AUS", "v": 70.0}])
        self.assertNotIn("Customs data miss part of the trade", text)


class TheRankingOfTheExporters(unittest.TestCase):
    """The LNG page ranks the exporters on GIIGNL's figures of 2025, ten rows and the world total, and keeps the customs table under them."""

    @classmethod
    def setUpClass(cls):
        cls.lng = load("data", "commodities", "lng.json")
        cls.entry = cls.lng["extra"][0]
        cls.table = cls.entry["table"]

    def test_the_table_is_the_ten_figures_and_the_world_total_of_the_report(self):
        t = self.table
        self.assertEqual([(r["c"], r["v"]) for r in t["rows"]], EXPORTERS_2025)
        self.assertEqual((t["y"], t["s"], t["u"], t["world"]), (2025, "giignl-2026", "Mt", WORLD_2025))
        self.assertEqual([r["v"] for r in t["rows"]], sorted((r["v"] for r in t["rows"]), reverse=True))
        # the constant gives the table, and Russia is the sum of the report's two columns, said in the note
        self.assertEqual(self.entry, B.giignl_exporters())
        self.assertEqual(dict(B.GIIGNL_EXPORTERS["rows"])["RUS"], (20.9, 9.8))
        self.assertIn("Russia is the sum of the report's two regions (20.9 and 9.8 Mt)", t["n"])
        # the rest of the total is countries that the atlas does not list
        self.assertTrue(t["partial"])
        self.assertAlmostEqual(t["world"] - sum(r["v"] for r in t["rows"]), 41.8, places=1)
        self.assertNotIn("other", t)
        # the headline total of the page is the same figure as the report's text prints it
        head = self.lng["summary"]["exports"]
        self.assertEqual((head["v"], head["y"], head["s"]), (round(WORLD_2025), t["y"], t["s"]))

    def test_the_block_says_giignl_the_year_and_what_the_figures_measure(self):
        self.assertEqual(self.entry["title"], "Top exporters, GIIGNL 2025")
        self.assertTrue(self.table["n"].startswith("LNG received by importing markets in 2025, by country of origin"))
        self.assertLessEqual(len(self.table["n"]), 130, "a longer note goes behind a click (ui.tsx INLINE_NOTE)")

    def test_it_is_the_only_ranking_and_the_customs_table_is_named_as_such(self):
        self.assertEqual(self.entry["key"], "giignl-exports")
        self.assertNotIn("norank", self.table)
        self.assertNotIn("shareOf", self.table)
        self.assertEqual(self.lng["labels"]["exports"], "Exporters (customs data)")
        for side in ("exports", "imports"):
            self.assertTrue(self.lng[side]["norank"], side)
            self.assertEqual(self.lng[side]["s"], "baci", side)
        rankings = [e["key"] for e in self.lng["extra"] if e["key"].endswith("exports") and not e["table"].get("norank")]
        self.assertEqual(rankings, ["giignl-exports"])
        # its row stands first in the concentration block too, a floor: the countries that the atlas does not list are not in the index
        conc = self.lng["concentration"]
        self.assertEqual(list(conc)[:3], ["giignl-exports", "exports", "imports"])
        self.assertEqual((conc["giignl-exports"]["top1"], conc["giignl-exports"]["k"]), ({"c": "USA", "p": round(109.1 / 427.9, 4)}, 10))
        self.assertLess(conc["giignl-exports"]["cov"], 0.995)

    def test_no_other_table_and_no_country_page_carries_giignl_figures(self):
        d = os.path.join(ROOT, "data", "commodities")
        found = []
        for name in sorted(os.listdir(d)):
            doc = load("data", "commodities", name) if name.endswith(".json") else None
            if isinstance(doc, dict):
                tables = [(k, v) for k, v in doc.items() if isinstance(v, dict) and "rows" in v] + [(e["key"], e["table"]) for e in doc.get("extra") or []]
                found += [(name, k) for k, t in tables if t.get("s") == "giignl-2026" or any(r.get("s") == "giignl-2026" for r in t["rows"])]
        self.assertEqual(found, [("lng.json", "giignl-exports")])
        for folder in (os.path.join("commodities", "history"), os.path.join("countries", "profiles")):
            for name in sorted(os.listdir(os.path.join(ROOT, "data", folder))):
                if not name.endswith(".json"):
                    continue
                doc = load("data", folder, name)
                doc.pop("infra", None)  # the terminals of a country, whose capacities the report gives
                self.assertNotIn('"giignl-2026"', json.dumps(doc), (folder, name))

    def test_the_registry_says_what_is_cited_and_when_it_was_read(self):
        reg = {s["id"]: s for s in load("data", "sources.json")}["giignl-2026"]
        self.assertIn("the ten largest exporters of 2025", reg["use"])
        self.assertIn("the ten largest exporters and the world total of 2025: page 11 of the PDF, read in December 2026", reg["access"])

    def test_the_notes_claim_no_more_and_no_less_than_the_page_has(self):
        """GIIGNL's figures are those of the ten rows, not of every other exporter; and the page has monthly figures, the declarations of "Latest months, as declared"
        (data/freight/lanes-monthly/lng.json), so no note says that it has none."""
        notes = " ".join(self.lng["notes"])
        self.assertIn("For the other exporters the atlas has the customs figures of 2024 and, for those in the ranking, GIIGNL's figures of 2025. ", notes)
        self.assertTrue(load("data", "freight", "lanes-monthly", "lng.json")["series"])
        self.assertIn("The EIA data the atlas uses give natural gas trade by year and hold no monthly LNG series.", notes)
        self.assertNotIn("no monthly LNG figures on this page", notes)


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
        self.assertTrue(reg["licence"].startswith("Public PDF, (c) GIIGNL; cited as facts, with attribution: the world totals, the ten largest exporters of 2025 and the capacities of the "
                                                  "terminals of the infrastructure layer. "))
        self.assertIn("No other row of its country tables is copied.", reg["licence"])
        self.assertIn("prohibited without prior consent of the copyright owners", reg["licence"])

    def test_the_capacity_tables_say_nothing_of_giignl(self):
        lng = load("data", "commodities", "lng.json")
        for e in lng["extra"]:
            if e["key"].endswith("-capacity"):
                self.assertNotIn("GIIGNL", json.dumps(e))
                self.assertNotIn("giignl", json.dumps(e))


if __name__ == "__main__":
    unittest.main()
