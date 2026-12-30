"""The proved-reserves tables of the Crude oil and Natural gas pages: the reader of the two saved Wikipedia lists
(pipeline/commodities/read_reserves.py), its cache (pipeline/cache/reserves_oil_gas.json), the builder's helper that turns the cache into the `reserves`
table of each page (build_commodities.reserves_table), the files it wrote, the registry entries and the country profiles.

The tests read tracked files only (no raw/, no network). The one comparison that needs the saved pages of the articles skips itself when they are not
on the machine. Each class names, in its text, the mutation it catches: a change of one value of the cache, the unit prefix not divided, Canada kept in
the oil table, the gas world read from the page's World line, an alias that resolves to nothing, the licence text without its closing words, years of
production computed across units, the year dropped from a table, the caption check removed.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_reserves.py"
"""
import copy
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "commodities"))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "tests"))

import read_reserves as R  # noqa: E402
import build_commodities as B  # noqa: E402
from shared_text_runs import copies  # noqa: E402

CACHE = os.path.join(ROOT, "pipeline", "cache", "reserves_oil_gas.json")
# the folder that holds the two saved pages (oil.html, gas.html); unset on GitHub: the two tests that need them skip
SAVED = os.environ.get("RESERVES_SAVED_PAGES", "")
PAGES = {"crude-oil": "oil", "natural-gas": "gas"}
SOURCES = {"oil": "wikipedia-reserves-oil", "gas": "wikipedia-reserves-gas"}
SKIP_PAGES = ("the variable RESERVES_SAVED_PAGES does not name the folder that holds oil.html and gas.html: set it to run this test "
              "(docs/UPDATING.md, \"Proved reserves of oil and gas\", step 5)")
FORBIDDEN = re.compile(r"(?i)public domain|free to reuse|open licen[cs]e|decided|accepted")


def load(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
        return json.load(f)


COUNTRIES = {c["c"]: c["name"] for c in load("data", "countries", "index.json")}
REGISTRY = {s["id"]: s for s in load("data", "sources.json")}


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def rounded(v):
    """The value as the commodity files hold it (the builder's own rule of figures)."""
    return B.rnd(v)


# ----------------------------------------------------------------------------------------------------------- a page made for the tests
def page(which="oil", caption=None, header=None, rows=None, rev=1373322550, world=None, note="Excludes oil sands", ref=True, edited="5 September 2026",
         link="https://en.wikipedia.org/wiki/Oil_reserves_in_Venezuela", ref_text=None, head_year="(2021)"):
    """A small page in the form of the saved ones: a caption, a header row whose cells cite a reference and a note, a row per country, a World line."""
    if which == "oil":
        caption = caption or "Proven reserves (millions of barrels)"
        header = header or "OPEC"
        rows = rows if rows is not None else [("Venezuela * ( OPEC )", "303,221"), ("Saudi Arabia * ( OPEC )", "267,200"), ("Canada *", "4,344"),
                                              ("Somalia *", ""), ("Congo *(OPEC)", "1,811")]
        world = world or "1,566,869"
        ref_text = ref_text or '"2025 OPEC Annual Statistical Bulletin" (PDF). Archived from the original (PDF) on 4 July 2025.'
        cites = ('<sup><a href="#cite_note-10">[10]</a></sup>' if ref else "") + ('<sup><a href="#cite_note-11" data-mw-group="note">[note 1]</a></sup>' if note else "")
        head = f"<th>Country</th><th>U.S. EIA</th><th>{header}<br/>{cites}</th><th>BP</th>"
        cell = lambda name, v: (f'<th><a href="{link if name.startswith("Venezuela") else "https://en.wikipedia.org/wiki/Economy_of_Republic_of_the_Congo"}">{name}</a></th>'
                                f"<td>1</td><td>{v}</td><td>2</td>")
        world_row = f"<tr><th>World</th><th>1,720,000</th><th>{world}</th><th>1,732,400</th></tr>"
        foot = (f'<li id="cite_note-10"><span class="mw-reference-text reference-text"><cite>{ref_text}</cite></span></li>'
                f'<li id="cite_note-11"><span class="mw-reference-text reference-text">{note or ""}</span></li>')
    else:
        caption = caption or "Proven reserves (in billions of cubic metres)"
        header = header or f"U.S. EIA<br/><small>{head_year}</small>"
        rows = rows if rows is not None else [("Russia *", "47,800"), ("Iran *", "34,000"), ("Morocco", "1.44"), ("Senegal", "–"), ("Ivory Coast *", "30"),
                                              ("Czech Republic", "3"), ("Congo *", "300")]
        world = world or "205,500 (2020)"
        ref_text = ref_text or '"International Energy Statistics". U.S. Energy Information Administration. Retrieved 17 January 2019.'
        cites = '<sup><a href="#cite_note-6">[6]</a></sup>' if ref else ""
        head = f"<th>Country</th><th>{header}{cites}</th><th>OPEC (2018-2024)</th>"
        cell = lambda name, v: (f'<td><a href="https://en.wikipedia.org/wiki/Natural_resources_of_the_Republic_of_the_Congo#Natural_gas">{name}</a></td>'
                                f"<td>{v}</td><td>9</td>")
        world_row = f"<tr><th>World</th><th>{world}</th><th>208,890 (2024)</th></tr>"
        foot = f'<li id="cite_note-6"><span class="mw-reference-text reference-text"><cite>{ref_text}</cite></span></li>'
    body = "".join(f"<tr>{cell(n, v)}</tr>" for n, v in rows)
    rev_js = f'"wgRevisionId":{rev},' if rev else ""
    return (f'<html><head><title>List - Wikipedia</title><script>RLCONF={{{rev_js}"wgTitle":"List"}};</script></head><body>'
            f"<table><caption>{caption}</caption><tbody><tr>{head}</tr>{body}{world_row}</tbody></table><ol>{foot}</ol>"
            f'<li id="footer-info-lastmod"> This page was last edited on {edited}, at 08:28 (UTC).</li></body></html>')


# ----------------------------------------------------------------------------------------------------------- the reader
class ReaderReads(unittest.TestCase):
    """What the reader takes from a page of the form the saved ones have."""

    def test_oil_rows_markers_world_note_reference_revision_and_date(self):
        p = R.parse(page("oil"), "oil")
        self.assertEqual([r[0] for r in p["rows"]], ["Venezuela", "Saudi Arabia", "Canada", "Congo"])  # "Venezuela * ( OPEC )" is "Venezuela"; Somalia has no value
        self.assertEqual(p["skipped"], ["Somalia"])
        self.assertEqual(p["world"], "1,566,869")
        self.assertEqual((p["rev"], p["revDate"]), (1373322550, "2026-09-05"))
        self.assertEqual(p["colNote"], "Excludes oil sands")
        self.assertEqual(p["colRef"], "2025 OPEC Annual Statistical Bulletin")
        self.assertEqual(p["uPage"], "millions of barrels")

    def test_the_unit_prefix_is_divided_and_the_year_is_the_editions_less_one(self):
        """Mutation: the prefix not divided (divisor 1) gives 303221, and the test fails."""
        doc, _ = R.build_all(page("oil"), page("gas"), "2026-12-02")
        rows = {r["c"]: r["v"] for r in doc["oil"]["rows"]}
        self.assertEqual(rows["VEN"], 303.221)
        self.assertEqual(rows["CAN"], 4.344)  # the cache keeps Canada: the builder leaves it out
        self.assertEqual(doc["oil"]["world"], 1566.869)
        self.assertEqual((doc["oil"]["u"], doc["oil"]["y"], doc["oil"]["yBasis"]), ("Gbbl", 2024, "inferred from the edition"))
        self.assertEqual(doc["oil"]["colNote"], "Excludes oil sands")
        self.assertEqual({r["c"]: r["v"] for r in doc["gas"]["rows"]}["MAR"], 1.44)  # gas as the page gives it

    def test_the_gas_year_is_the_headings_and_the_page_world_line_is_read_apart(self):
        """Mutation: the gas world read from the page's World line: the table would carry `world` 205500 of the year 2020."""
        doc, _ = R.build_all(page("oil"), page("gas"), "2026-12-02")
        g = doc["gas"]
        self.assertEqual((g["y"], g["yBasis"], g["u"]), (2021, "the column's heading", "bcm"))
        self.assertEqual((g["worldPublished"], g["worldPublishedY"]), (205500, 2020))
        self.assertNotIn("world", g)
        self.assertEqual(g["colRef"], "International Energy Statistics, U.S. Energy Information Administration, retrieved 17 January 2019 (the article's reference)")
        self.assertNotIn("World", [r["c"] for r in g["rows"]])

    def test_the_names_of_the_page_map_to_the_atlas_and_the_alias_gives_the_republic_of_the_congo(self):
        doc, _ = R.build_all(page("oil"), page("gas"), "2026-12-02")
        self.assertEqual({r["c"] for r in doc["oil"]["rows"]}, {"VEN", "SAU", "CAN", "COG"})
        self.assertEqual({r["c"] for r in doc["gas"]["rows"]}, {"RUS", "IRN", "MAR", "CIV", "CZE", "COG"})

    def test_a_cell_without_a_figure_is_a_row_left_out_and_a_cell_that_says_something_else_refuses(self):
        for empty in ("", "–", "—", "—N/a", "N/a"):
            p = R.parse(page("oil", rows=[("Venezuela *", "303,221"), ("Somalia *", empty)]), "oil")
            self.assertEqual([r[0] for r in p["rows"]], ["Venezuela"], repr(empty))
        for bad in ("abc", "about 300", "3,03,221", "1e3", "300 (2019)"):
            with self.assertRaisesRegex(R.ReservesError, "no number"):
                R.parse(page("oil", rows=[("Venezuela *", bad)]), "oil")

    def test_the_cache_is_written_with_sorted_keys_once_and_the_second_run_changes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            oil, gas = (os.path.join(d, n) for n in ("oil.html", "gas.html"))
            write(oil, page("oil"))
            write(gas, page("gas"))
            out = os.path.join(d, "cache.json")
            argv = ["--from-file", oil, gas, "--read", "2026-12-02", "--cache", out]
            self.assertEqual(R.main(argv), 0)
            first = read(out)
            self.assertTrue(first.endswith("}\n"))
            self.assertEqual(json.loads(first)["read"], "2026-12-02")
            self.assertEqual(first, R.dumps(json.loads(first)))  # indent 1, sorted keys, a trailing newline
            self.assertEqual(json.dumps(json.loads(first), indent=1, sort_keys=True, ensure_ascii=False) + "\n", first)
            mtime = os.stat(out).st_mtime_ns
            self.assertEqual(R.main(argv), 0)
            self.assertEqual(read(out), first)
            self.assertEqual(os.stat(out).st_mtime_ns, mtime, "an unchanged cache is not written again")


class ReaderRefuses(unittest.TestCase):
    """A page that is not what is expected is refused, with a message that says what."""

    def refuses(self, html, which, pattern):
        with self.assertRaisesRegex(R.ReservesError, pattern):
            R.parse(html, which)

    def test_a_caption_that_states_another_unit(self):
        """Mutation: the caption check removed: a page in billions of barrels would be read as millions."""
        self.refuses(page("oil", caption="Proven reserves (billions of barrels)"), "oil", "billions of barrels")
        self.refuses(page("gas", caption="Proven reserves (in millions of cubic metres)"), "gas", "millions of cubic metres")
        self.refuses(page("oil", caption="Proven reserves"), "oil", "states no unit")
        self.refuses(page("oil", caption="Something else (millions of barrels)"), "oil", "no table whose caption")

    def test_a_header_that_is_not_the_expected_text(self):
        self.refuses(page("oil", header="Eni"), "oil", "no column whose header starts")
        self.refuses(page("gas", header="CIA World Factbook<br/><small>(2006-18)</small>"), "gas", "no column whose header starts")

    def test_a_missing_revision_id(self):
        self.refuses(page("oil", rev=0), "oil", "revision id")
        self.refuses(page("gas", rev=0), "gas", "revision id")

    def test_a_heading_without_a_year(self):
        self.refuses(page("gas", head_year="from 2019"), "gas", "gives no year")

    def test_a_column_that_cites_no_reference(self):
        self.refuses(page("oil", ref=False), "oil", "cites no reference")

    def test_a_name_that_maps_to_nothing_is_named_and_nothing_is_guessed(self):
        html = page("oil", rows=[("Venezuela *", "303,221"), ("Atlantis *", "10"), ("Mu *", "5")])
        with self.assertRaises(R.ReservesError) as cm:
            R.build_all(html, page("gas"), "2026-12-02")
        self.assertIn('"Atlantis"', str(cm.exception))
        self.assertIn('"Mu"', str(cm.exception))
        # a name without a value maps to nothing and matters to nobody
        R.build_all(page("oil", rows=[("Venezuela *", "303,221"), ("Atlantis *", "")]), page("gas"), "2026-12-02")

    def test_the_congo_alias_holds_only_while_the_page_links_the_republic(self):
        wrong = page("oil", rows=[("Congo *", "1,811")]).replace("Economy_of_Republic_of_the_Congo", "Economy_of_Democratic_Republic_of_the_Congo")
        with self.assertRaisesRegex(R.ReservesError, '"Congo"'):
            R.build_all(wrong, page("gas"), "2026-12-02")

    def test_an_oil_column_whose_note_no_longer_says_oil_sands(self):
        """Canada's figure is left out for the reason the page's note gives: without that note the builder's list needs a person."""
        with self.assertRaisesRegex(R.ReservesError, "oil sands"):
            R.build_all(page("oil", note=None), page("gas"), "2026-12-02")
        with self.assertRaisesRegex(R.ReservesError, "oil sands"):
            R.build_all(page("oil", note="Includes everything"), page("gas"), "2026-12-02")

    def test_a_reference_that_does_not_name_the_edition(self):
        with self.assertRaisesRegex(R.ReservesError, "edition"):
            R.build_all(page("oil", ref_text='"OPEC bulletin" (PDF).'), page("gas"), "2026-12-02")

    def test_a_date_that_is_not_a_date(self):
        for bad in ("2026-13-02", "02/12/2026", "", "today", None):
            with self.assertRaisesRegex(R.ReservesError, "--read"):
                R.build_all(page("oil"), page("gas"), bad)

    def test_the_command_line_refuses_without_writing(self):
        with tempfile.TemporaryDirectory() as d:
            oil, gas = (os.path.join(d, n) for n in ("oil.html", "gas.html"))
            write(oil, page("oil", caption="Proven reserves (billions of barrels)"))
            write(gas, page("gas"))
            out = os.path.join(d, "cache.json")
            self.assertEqual(R.main(["--from-file", oil, gas, "--read", "2026-12-02", "--cache", out]), 1)
            self.assertFalse(os.path.exists(out))


class AliasTable(unittest.TestCase):
    def test_every_alias_resolves_to_a_country_of_the_atlas_and_says_why(self):
        """Mutation: an alias that resolves to nothing (an ISO3 the atlas does not hold) fails here."""
        self.assertTrue(R.ALIASES)
        for name, (iso, reason) in R.ALIASES.items():
            self.assertEqual(name, name.casefold(), "an alias is written in lower case")
            self.assertIn(iso, COUNTRIES, f"the alias {name!r} resolves to {iso}, which the atlas does not hold")
            self.assertGreater(len(reason.split()), 3, f"the alias {name!r} needs its reason")
            self.assertNotIn(name, R.atlas_names(), f"{name!r} is an atlas name already: no alias needed")

    def test_the_congo_alias_says_which_link_the_page_gives(self):
        self.assertEqual(R.ALIASES["congo"][0], "COG")
        self.assertIn("Republic of the Congo", R.ALIASES["congo"][1])
        self.assertIn("Republic_of_the_Congo", R.LINK_MUST_HAVE["congo"][0])

    def test_an_alias_that_points_nowhere_is_refused_by_the_reader(self):
        saved = dict(R.ALIASES)
        try:
            R.ALIASES["ivory coast"] = ("XXX", "mutated")
            with self.assertRaises(AssertionError):
                self.test_every_alias_resolves_to_a_country_of_the_atlas_and_says_why()
        finally:
            R.ALIASES.clear()
            R.ALIASES.update(saved)


class SaveChecks(unittest.TestCase):
    """Nothing is written when a check fails; the old cache stays."""

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.path = os.path.join(self.dir, "cache.json")
        self.doc, _ = R.build_all(page("oil"), page("gas"), "2026-12-02")

    def tearDown(self):
        shutil.rmtree(self.dir)

    def test_first_write_then_unchanged(self):
        self.assertEqual(R.save(self.doc, self.path)[0], "written")
        self.assertEqual(R.save(copy.deepcopy(self.doc), self.path)[0], "unchanged")

    def test_fewer_than_half_of_the_previous_rows_is_refused_and_the_old_cache_stays(self):
        R.save(self.doc, self.path)
        before = read(self.path)
        short = copy.deepcopy(self.doc)
        short["gas"]["rows"] = short["gas"]["rows"][:2]
        with self.assertRaisesRegex(R.ReservesError, "fewer than half"):
            R.save(short, self.path)
        self.assertEqual(read(self.path), before)

    def test_a_value_that_is_not_positive_or_not_finite_is_refused(self):
        for bad in (0, -1, float("nan"), float("inf"), None):
            doc = copy.deepcopy(self.doc)
            doc["oil"]["rows"][0]["v"] = bad
            with self.assertRaisesRegex(R.ReservesError, "positive finite"):
                R.save(doc, self.path)
        self.assertFalse(os.path.exists(self.path))

    def test_a_row_that_moves_by_more_than_three_times_is_listed_not_refused(self):
        R.save(self.doc, self.path)
        moved = copy.deepcopy(self.doc)
        moved["oil"]["rows"][0]["v"] = moved["oil"]["rows"][0]["v"] * 4
        moved["gas"]["rows"][1]["v"] = moved["gas"]["rows"][1]["v"] / 4
        status, moves = R.save(moved, self.path)
        self.assertEqual(status, "written")
        self.assertEqual(len(moves), 2)
        self.assertTrue(any(m.startswith("oil VEN") for m in moves))
        near = copy.deepcopy(moved)
        near["oil"]["rows"][0]["v"] = near["oil"]["rows"][0]["v"] / 2
        self.assertEqual(R.save(near, self.path)[1], [])

    def test_the_reader_makes_no_request_and_does_not_read_the_clock(self):
        src = read(os.path.join(ROOT, "pipeline", "commodities", "read_reserves.py"))
        for bad in ("urllib", "urlopen(", "requests", "import fetch", "from fetch", "socket", "http.client", "subprocess", "date.today", "datetime.now", "time.time"):
            self.assertNotIn(bad, src, bad)


# ----------------------------------------------------------------------------------------------------------- the cache and the files
class CacheShape(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cache = load("pipeline", "cache", "reserves_oil_gas.json")

    def test_the_keys_are_exactly_the_documented_ones(self):
        c = self.cache
        self.assertEqual(set(c), {"read", "oil", "gas"})
        self.assertRegex(c["read"], r"^\d{4}-\d{2}-\d{2}$")
        self.assertEqual(set(c["oil"]), {"s", "article", "rev", "revDate", "u", "uPage", "col", "colRef", "colNote", "y", "yBasis", "world", "rows"})
        self.assertEqual(set(c["gas"]), {"s", "article", "rev", "revDate", "u", "uPage", "col", "colRef", "y", "yBasis", "worldPublished", "worldPublishedY", "rows"})
        for which in ("oil", "gas"):
            self.assertEqual(c[which]["s"], SOURCES[which])
            self.assertRegex(c[which]["revDate"], r"^\d{4}-\d{2}-\d{2}$")
            self.assertIsInstance(c[which]["rev"], int)

    def test_every_row_has_a_country_of_the_atlas_a_positive_value_the_unit_and_a_year(self):
        """Mutation: the year dropped from a table (the cache's `y`) fails here and in the page tables below."""
        for which, unit in (("oil", "Gbbl"), ("gas", "bcm")):
            t = self.cache[which]
            self.assertEqual(t["u"], unit)
            self.assertIsInstance(t["y"], int)
            self.assertTrue(t["rows"])
            seen = set()
            for r in t["rows"]:
                self.assertEqual(set(r), {"c", "v"})
                self.assertIn(r["c"], COUNTRIES)
                self.assertGreater(r["v"], 0)
                self.assertNotIn(r["c"], seen)
                seen.add(r["c"])
            self.assertEqual([r["v"] for r in t["rows"]], sorted((r["v"] for r in t["rows"]), reverse=True))

    def test_the_years_are_the_ones_the_cache_says_they_rest_on(self):
        o, g = self.cache["oil"], self.cache["gas"]
        m = re.match(r"^(\d{4}) OPEC Annual Statistical Bulletin", o["colRef"])
        self.assertEqual(o["y"], int(m.group(1)) - 1)
        self.assertEqual(o["yBasis"], "inferred from the edition")
        self.assertEqual(g["yBasis"], "the column's heading")
        self.assertIn(f"({g['y']})", REGISTRY[SOURCES["gas"]]["name"], "the registry names the column by the year its heading gives")
        self.assertGreater(g["worldPublishedY"], 1999)
        self.assertNotEqual(g["worldPublishedY"], g["y"], "the page's own world line is of another year than the table")

    def test_the_cache_and_the_registry_read_the_same_revisions(self):
        for which in ("oil", "gas"):
            e = REGISTRY[SOURCES[which]]
            self.assertTrue(e["url"].endswith(f"oldid={self.cache[which]['rev']}"))
            self.assertIn(f"Revision {self.cache[which]['rev']} of the article", e["licence"])

    def test_the_oil_world_line_is_at_least_the_largest_row_and_canada_is_in_the_cache(self):
        o = self.cache["oil"]
        self.assertGreaterEqual(o["world"], max(r["v"] for r in o["rows"]))
        self.assertIn("CAN", {r["c"] for r in o["rows"]})
        self.assertIn("oil sands", o["colNote"].lower())

    def test_the_cache_equals_the_saved_pages_when_they_are_on_the_machine(self):
        """Mutation: the unit prefix not divided, an alias changed, a value edited: the cache no longer equals what the reader makes of the pages."""
        oil, gas = os.path.join(SAVED, "oil.html"), os.path.join(SAVED, "gas.html")
        if not (SAVED and os.path.exists(oil) and os.path.exists(gas)):
            self.skipTest(SKIP_PAGES)
        built = R.build(read(oil), read(gas), self.cache["read"])
        self.assertEqual(built, self.cache)


class PageTables(unittest.TestCase):
    """The `reserves` of crude-oil.json and natural-gas.json, computed from the cache and the builder's list of what is left out."""

    @classmethod
    def setUpClass(cls):
        cls.cache = load("pipeline", "cache", "reserves_oil_gas.json")
        cls.files = {cid: load("data", "commodities", cid + ".json") for cid in PAGES}

    def test_the_table_of_each_page_equals_the_cache_row_by_row(self):
        """Mutation: one value changed in the cache; the unit prefix not divided; Canada kept in the oil table."""
        for cid, which in PAGES.items():
            t, c = self.files[cid]["reserves"], self.cache[which]
            left = B.LEFT_OUT.get(cid, {})
            want = sorted(((r["c"], rounded(r["v"])) for r in c["rows"] if r["c"] not in left), key=lambda x: -x[1])
            self.assertEqual([(r["c"], r["v"]) for r in t["rows"]], want, cid)
            self.assertEqual((t["y"], t["s"], t["u"]), (c["y"], c["s"], c["u"]), cid)
            self.assertEqual(t, B.reserves_table(cid), f"{cid}: the file is what the builder's helper makes of the cache")

    def test_the_year_unit_and_source_are_on_every_table_and_key_figure(self):
        for cid, which in PAGES.items():
            d = self.files[cid]
            for part in (d["reserves"], d["summary"]["reserves"]):
                self.assertIsInstance(part["y"], int)
                self.assertTrue(part["u"] and part["s"] in REGISTRY)
            self.assertIn("reserves", d["labels"])
            self.assertIn("reserves", d["kpis"])
            self.assertEqual(d["summary"]["reserves"]["y"], self.cache[which]["y"])

    def test_canada_is_in_the_cache_and_not_in_the_oil_table_and_the_note_says_why(self):
        self.assertIn("CAN", {r["c"] for r in self.cache["oil"]["rows"]})
        self.assertIn("CAN", B.LEFT_OUT["crude-oil"])
        t = self.files["crude-oil"]["reserves"]
        self.assertNotIn("CAN", {r["c"] for r in t["rows"]})
        self.assertRegex(t["n"], r"Canada is not shown")
        self.assertRegex(t["n"], r"oil sands")
        # the other table keeps Canada: its column leaves nothing out
        self.assertIn("CAN", {r["c"] for r in self.files["natural-gas"]["reserves"]["rows"]})

    def test_the_oil_note_says_what_the_world_line_leaves_out_and_that_the_last_row_holds_canada_as_the_cache_gives_it(self):
        """Mutation: the old note (only "Canada is not shown"); the 4.3 typed instead of read from the cache."""
        t = self.files["crude-oil"]["reserves"]
        canada = next(r["v"] for r in self.cache["oil"]["rows"] if r["c"] == "CAN")
        for text in (t["n"], self.files["crude-oil"]["summary"]["reserves"]["n"]):
            self.assertIn("The world figure is that column's own world line, which leaves out oil sands as well, so the shares are of a smaller total than other publishers' world figures.", text)
            self.assertIn(f'it also holds the {canada:.1f} Gbbl that the column gives for Canada', text)
            self.assertIn('The last row, "Not given by country", is that line less the rows shown', text)
        self.assertNotIn("Gbbl that the column gives for Canada", B.reserves_table("natural-gas")["n"])
        # the figure follows the cache: another value for Canada, another number in the note
        changed = copy.deepcopy(self.cache)
        for r in changed["oil"]["rows"]:
            if r["c"] == "CAN":
                r["v"] = 12.34
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "c.json")
            write(p, json.dumps(changed))
            self.assertIn("it also holds the 12.3 Gbbl that the column gives for Canada", B.reserves_table("crude-oil", path=p)["n"])
        # the last row of the table is the world line less the rows shown, and it holds Canada's figure
        shown = sum(r["v"] for r in t["rows"])
        self.assertGreater(t["world"] - shown, canada)

    def test_the_gas_note_names_the_heading_as_the_source_of_the_year(self):
        """Mutation: the sentence on the heading dropped."""
        y = self.cache["gas"]["y"]
        for text in (self.files["natural-gas"]["reserves"]["n"], self.files["natural-gas"]["summary"]["reserves"]["n"]):
            self.assertIn(f"the year, {y}, is the one in the heading of that column", text)
        self.assertEqual(self.cache["gas"]["yBasis"], "the column's heading")

    def test_no_row_of_a_table_carries_a_note_that_was_not_in_the_cache(self):
        for cid in PAGES:
            for r in self.files[cid]["reserves"]["rows"]:
                self.assertNotIn("n", r, f"{cid} {r['c']}: the cache carries no row note, so no row note is invented")

    def test_the_oil_world_is_the_pages_line_and_at_least_the_largest_row(self):
        t = self.files["crude-oil"]["reserves"]
        self.assertGreaterEqual(t["world"], max(r["v"] for r in t["rows"]))
        self.assertEqual(t["world"], rounded(self.cache["oil"]["world"]))
        self.assertEqual(self.files["crude-oil"]["summary"]["reserves"]["v"], t["world"])

    def test_the_gas_world_is_the_sum_of_the_rows_and_not_the_pages_line(self):
        """Mutation: the gas world read from the page's World line (205,500 bcm of the year 2020) fails here."""
        t = self.files["natural-gas"]["reserves"]
        self.assertEqual(t["world"], rounded(sum(r["v"] for r in self.cache["gas"]["rows"])))
        self.assertNotEqual(t["world"], self.cache["gas"]["worldPublished"])
        self.assertNotIn("worldPublished", t)
        self.assertRegex(t["n"], r"the sum of the rows listed, not a published total")

    def test_the_two_notes_say_where_the_table_comes_from_and_that_the_eia_file_has_none(self):
        for cid in PAGES:
            notes = [n for n in self.files[cid]["notes"] if "proved-reserves series" in n]
            self.assertEqual(len(notes), 1, cid)
            self.assertRegex(notes[0], r"^The EIA international data the atlas uses have no proved-reserves series; the reserves table is ")
            self.assertIn("Wikipedia's list", notes[0])

    def test_the_helper_leaves_a_page_without_a_table_and_warns_when_the_cache_is_missing_or_unparsable(self):
        with tempfile.TemporaryDirectory() as d:
            before = len(B.QA_WARN)
            self.assertIsNone(B.reserves_table("crude-oil", path=os.path.join(d, "absent.json")))
            bad = os.path.join(d, "bad.json")
            write(bad, "{not json")
            self.assertIsNone(B.reserves_table("natural-gas", path=bad))
            empty = os.path.join(d, "empty.json")
            write(empty, "{}")
            self.assertIsNone(B.reserves_table("natural-gas", path=empty))
            self.assertEqual(len(B.QA_WARN), before + 3)
            del B.QA_WARN[before:]
        self.assertEqual(B.reserves_note("crude-oil", None), "The EIA international data the atlas uses have no proved-reserves series.")

    def test_the_helper_drops_exactly_the_countries_of_left_out_and_reads_only_the_cache(self):
        c = copy.deepcopy(self.cache)
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "c.json")
            write(p, json.dumps(c))
            t = B.reserves_table("crude-oil", path=p)
            self.assertEqual({r["c"] for r in c["oil"]["rows"]} - {r["c"] for r in t["rows"]}, set(B.LEFT_OUT["crude-oil"]))
            saved = dict(B.LEFT_OUT)
            try:
                B.LEFT_OUT["crude-oil"] = {}
                self.assertIn("CAN", {r["c"] for r in B.reserves_table("crude-oil", path=p)["rows"]})
            finally:
                B.LEFT_OUT.clear()
                B.LEFT_OUT.update(saved)


class WhereThePagesAreListed(unittest.TestCase):
    def test_the_index_lists_reserves_for_exactly_the_pages_whose_file_holds_the_table(self):
        index = load("data", "commodities", "index.json")
        listed = {e["id"] for e in index if "reserves" in e.get("has", [])}
        holding = {e["id"] for e in index if isinstance(load("data", "commodities", e["id"] + ".json").get("reserves"), dict)}
        self.assertEqual(listed, holding)
        self.assertLessEqual(set(PAGES), listed)

    def test_the_coverage_table_has_reserves_present_for_the_two_pages(self):
        cov = load("data", "coverage.json")
        cell = {p["id"]: p["cells"]["reserves"] for p in cov["pages"]}
        for cid in PAGES:
            self.assertEqual(cell[cid], "p", cid)
            self.assertTrue(load("data", "commodities", cid + ".json")["reserves"]["rows"])
            self.assertNotIn("reserves", cov["work"].get(cid, []), cid)
        floor = load("pipeline", "commodities", "coverage_floor.json")["present"]
        for cid in PAGES:
            self.assertIn("reserves", floor[cid])


class Profiles(unittest.TestCase):
    """The country pages: a "Reserves, share of world" line with its unit and year for every country of a table, and no years of production."""

    @classmethod
    def setUpClass(cls):
        cls.cache = load("pipeline", "cache", "reserves_oil_gas.json")
        cls.tables = {cid: load("data", "commodities", cid + ".json")["reserves"] for cid in PAGES}

    def lines(self, iso, k):
        return [e for e in load("data", "countries", "profiles", iso + ".json")["reserves"] if e["k"] == k]

    def test_a_country_of_a_table_has_its_line_with_unit_year_value_and_share(self):
        for cid, t in self.tables.items():
            for r in t["rows"]:
                found = self.lines(r["c"], cid)
                self.assertEqual(len(found), 1, f"{cid} {r['c']}")
                e = found[0]
                self.assertEqual((e["v"], e["u"], e["y"], e["s"]), (r["v"], t["u"], t["y"], t["s"]))
                self.assertAlmostEqual(e["share"], r["v"] / t["world"], delta=5e-5)

    def test_canada_has_a_gas_line_and_no_oil_line(self):
        self.assertEqual(len(self.lines("CAN", "natural-gas")), 1)
        self.assertEqual(self.lines("CAN", "crude-oil"), [])

    def test_no_reserves_line_of_the_two_pages_carries_years_of_production(self):
        """Mutation: years of production computed across units (reserves of one publisher over production of another): an `rp` appears here."""
        n = 0
        for iso in COUNTRIES:
            path = os.path.join(ROOT, "data", "countries", "profiles", iso + ".json")
            if not os.path.exists(path):
                continue
            for e in load("data", "countries", "profiles", iso + ".json").get("reserves", []):
                if e["k"] in PAGES or e.get("s") in SOURCES.values():
                    n += 1
                    self.assertNotIn("rp", e, f"{iso} {e['k']}")
                    self.assertNotIn("rpY", e, f"{iso} {e['k']}")
        self.assertGreater(n, 100)


# ----------------------------------------------------------------------------------------------------------- the registry
def licence_allows_by_node(texts):
    """The rule of the CSV download (web/src/lib/licence.ts), called through node on each text: {text: bool}; None when node is not here."""
    node = shutil.which("node")
    if not node:
        return None
    js = ("import { licenceAllows } from 'file://%s'; const t = JSON.parse(process.argv[1]); console.log(JSON.stringify(t.map((x) => licenceAllows(x))));"
          % os.path.join(ROOT, "web", "src", "lib", "licence.ts"))
    out = subprocess.run([node, "--input-type=module", "-e", js, json.dumps(texts)], capture_output=True, text=True, timeout=60, cwd=ROOT)
    if out.returncode:
        raise AssertionError("node could not run the licence rule: " + out.stderr[-300:])
    return dict(zip(texts, json.loads(out.stdout.strip().splitlines()[-1])))


class Registry(unittest.TestCase):
    def test_the_two_entries_exist_equal_their_copies_and_hold_no_forbidden_word(self):
        mirror = {e["id"]: e for e in load("pipeline", "freight", "sources_crude_oil.json")}
        for i in SOURCES.values():
            self.assertIn(i, REGISTRY)
            self.assertEqual(REGISTRY[i], mirror[i])
            self.assertNotRegex(" ".join(str(v) for v in REGISTRY[i].values()), FORBIDDEN, i)

    def test_the_access_of_the_two_entries_says_how_the_pages_were_read_and_not_that_a_person_saved_them(self):
        """Mutation: the old words back ("saved by a person"): the two pages of this cache were fetched once, on the day the cache's `read` holds."""
        read_day = load("pipeline", "cache", "reserves_oil_gas.json")["read"]
        y, m, d = (int(x) for x in read_day.split("-"))
        month = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"][m - 1]
        for i in SOURCES.values():
            a = REGISTRY[i]["access"]
            self.assertNotIn("saved by a person", a, i)
            self.assertIn(f"as fetched on {d} {month} {y} (one request, after the site's robots file)", a, i)
            self.assertIn("no scheduled job and no request by a script of the repository", a, i)
            self.assertIn("a refresh starts from a page saved by hand (docs/UPDATING.md)", a, i)

    def test_the_gas_licence_says_why_the_eia_own_terms_are_not_relied_on_and_the_oil_licence_does_not(self):
        sentence = ("The figures are the EIA's as the article gives them; the atlas has not taken them from an EIA file (the EIA file it uses holds no such series), "
                    "so the EIA's own terms are not relied on here.")
        self.assertIn(sentence, REGISTRY["wikipedia-reserves-gas"]["licence"])
        self.assertNotIn("the EIA's own terms", REGISTRY["wikipedia-reserves-oil"]["licence"])
        self.assertTrue(REGISTRY["wikipedia-reserves-gas"]["licence"].rstrip().endswith("(terms to be confirmed)"))

    def test_no_use_of_the_entries_of_the_energy_release_looks_ahead_to_a_later_release(self):
        for i in list(SOURCES.values()) + ["gem-ggit-lng"]:
            self.assertNotRegex(REGISTRY[i]["use"], r"(?i)later release|will be|future", i)
        self.assertEqual(REGISTRY["gem-ggit-lng"]["use"], "Liquefaction and regasification capacity by country and status (sums of unit rows), as adapted material; "
                         "the position of five floating terminals of the map, in Congo and Brazil, and the opening year of the one of Bahia")

    def test_no_public_text_about_the_gem_extract_announces_a_later_release(self):
        """Mutation: "a later release can draw them" back in pipeline/infrastructure/README.md (or in one of the other texts that describe the extract)."""
        for rel in ("pipeline/infrastructure/README.md", "METHODOLOGY.md", "pipeline/infrastructure/gem_lng.py", "DATA_SOURCES.md"):
            with open(os.path.join(ROOT, *rel.split("/")), encoding="utf-8") as f:
                self.assertNotRegex(f.read(), r"(?i)later release", rel)
        with open(os.path.join(ROOT, "pipeline", "infrastructure", "README.md"), encoding="utf-8") as f:
            self.assertIn("every status, so that the terminals could be drawn from it.", f.read())

    def test_neither_entry_is_a_permission_by_the_rule_of_the_csv_download(self):
        """Mutation: the licence text losing "(terms to be confirmed)": the rule then finds CC BY-SA 4.0 and says yes."""
        texts = [REGISTRY[i]["licence"] for i in SOURCES.values()]
        got = licence_allows_by_node(texts)
        if got is None:
            self.skipTest("node is not on this machine")
        for i in SOURCES.values():
            t = REGISTRY[i]["licence"]
            self.assertFalse(got[t], i)
            self.assertTrue(t.rstrip().endswith("(terms to be confirmed)"), i)
        stripped = [t.replace("(terms to be confirmed)", "") for t in texts]
        self.assertTrue(all(licence_allows_by_node(stripped).values()), "without its closing words the text would be a permission: those words are what refuse it")


# ----------------------------------------------------------------------------------------------------------- the words
def article_text(path):
    html = read(path)
    html = re.sub(r"(?s)<(style|script)\b.*?</\1>", " ", html)
    return re.sub(r"<[^>]+>", " ", html)


def beside_the_article(cid, articles):
    """(name, text, address, passages) of every sentence that the page of a commodity writes on its proved reserves, beside the article it rests on."""
    d = load("data", "commodities", cid + ".json")
    sentences = [d["reserves"]["n"], d["labels"]["reserves"], d["kpis"]["reserves"], d["summary"]["reserves"]["n"]]
    sentences += [n for n in d["notes"] if "proved-reserves series" in n]
    for s in sentences:
        yield f"{cid} {s[:60]!r}", s, REGISTRY[SOURCES[PAGES[cid]]]["url"], [articles[cid]]


class WordsAreOurOwn(unittest.TestCase):
    def test_no_sentence_of_the_notes_or_labels_shares_a_run_of_more_than_five_words_with_the_saved_articles(self):
        saved = {"crude-oil": os.path.join(SAVED, "oil.html"), "natural-gas": os.path.join(SAVED, "gas.html")}
        if not (SAVED and all(os.path.exists(p) for p in saved.values())):
            self.skipTest(SKIP_PAGES)
        articles = {cid: article_text(path) for cid, path in saved.items()}
        self.assertEqual(copies(item for cid in saved for item in beside_the_article(cid, articles)), [])

    def test_a_sentence_that_copies_the_article_is_found(self):
        """With a made-up article that holds the reserves note of each page: the article's host is not one whose text may be reused, so the copy is found."""
        for cid in PAGES:
            note = load("data", "commodities", cid + ".json")["reserves"]["n"]
            found = copies(beside_the_article(cid, {cid: "Before the note. " + note + " After it."}))
            self.assertTrue(found, cid)
            self.assertIn("words in common with en.wikipedia.org", found[0])


if __name__ == "__main__":
    unittest.main()
