"""The sources of the chokepoint flows (data/freight/chokepoints.json, `shares`): the rows that cite the EIA's own tables (oil through eight passages,
LNG through seven, two or three quarters each) equal the cells of its cache (pipeline/cache/eia_steo_security.json, written by pipeline/freight/read_eia_security.py), no note names a third party the figure was
read through, the registry entry that replaces the news article is tied to the pages quoted in it, the sentences of the two events that quote the
table agree with the cache, and the documents say where the figures come from. The numbers are typed nowhere: the cache is the only place they stand.

The sentences quoted from the EIA's pages are kept, with their address and the day they were read, in fixtures/eia_steo_security_quotations.json.

The limits and the alternatives of the chokepoint pages stand on pages, each with an address and a date: every sentence of a `limits` text and of an
alternative's note is in fixtures/chokepoint_limits_quotations.json with the passage of the page it rests on, word for word (the figures of the sentence
must be in it), and the pages named by `limitsSrc` and `src` are the ones the fixture quotes, with the dates it records. A sentence that is the
atlas's own (`atlasNote` in the fixture) quotes nothing and holds no figure; where it says that a page gives no such thing, the fixture lists words
(`notOnPage`) that the saved page must not contain, and where it says that a page gives something, words (`onPage`) that it must contain. A sentence
that rests on a page states its fact in the atlas's own words and shares no run of more than five words with the passage, unless the page's publisher
lets its text be reused (class NoSentenceCopiesItsPage, by the rule of shared_text_runs.py): the passages are the words of the page.

THE COMPARISON OF THE QUOTATIONS WITH THE PAGES RUNS ONLY WHERE THE PAGES ARE SAVED. The pages are not in the repository (SAVED_PAGES names the folders
that hold the copies, see saved_pages.py), so on the machines of GitHub, which hold none of them, the comparisons (the EIA's registry quotations, and
the limits and alternatives) are skipped and the check that each quotation is on its page is not made there.
Where some of the pages are saved and others are not, the test fails and names the missing pages: a partial set never passes as a full comparison.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_chokepoints_sources.py"
"""
import datetime
import html
import json
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import saved_pages  # noqa: E402
from shared_text_runs import MAX_SHARED, copies, longest_shared_run, may_be_quoted, run_words  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CACHE = os.path.join(ROOT, "pipeline", "cache", "eia_steo_security.json")
FIXTURE = os.path.join(ROOT, "pipeline", "tests", "fixtures", "eia_steo_security_quotations.json")
REGISTRY = os.path.join(ROOT, "data", "sources.json")
SOURCES_FILE = os.path.join(ROOT, "pipeline", "freight", "sources_chokepoints.json")
SPEC = os.path.join(ROOT, "pipeline", "freight", "chokepoints.json")
DATA = os.path.join(ROOT, "data", "freight", "chokepoints.json")
EVENTS = os.path.join(ROOT, "data", "freight", "events.json")
VALIDATOR = os.path.join(ROOT, "web", "scripts", "validate-freight.mjs")
ID = "eia-steo-security"
READ = "read 25 November 2026"
LIMITS_FIXTURE = os.path.join(ROOT, "pipeline", "tests", "fixtures", "chokepoint_limits_quotations.json")
SUMMARIES_FIXTURE = os.path.join(ROOT, "pipeline", "tests", "fixtures", "chokepoint_summaries_quotations.json")
PIPELINES = os.path.join(ROOT, "data", "infrastructure", "pipelines.geojson")
WATCH = os.path.join(ROOT, "pipeline", "common", "release_watch.json")
SOURCES_FREIGHT = os.path.join(ROOT, "pipeline", "freight", "sources_freight.json")
# the file names of the copies of the pages the sentences rest on, saved outside the repository (GitHub's machines do not hold them, and the comparison is
# skipped there). A Wikipedia article is saved under the title of its address.
SAVED_EIA = {"https://www.eia.gov/international/analysis/special-topics/World_Oil_Transit_Chokepoints": "eia_chokepoints.html",
             "https://www.eia.gov/todayinenergy/detail.php?id=18011": "eia_tie18011.html",
             "https://www.eia.gov/outlooks/steo/report/energysecurity/article.php": "eia_energysecurity.html",
             "https://www.eia.gov/about/copyrights_reuse.php": "eia_copyright.html"}
# the Panama Canal Authority's release of 14 June 2021, read on 1 December 2026 (the page the vessel pages cite for the Neopanamax draft)
SAVED_OTHER = {"https://pancanal.com/en/panama-canal-extends-maximum-length-overall-and-increases-draft-for-neopanamax-locks/": "page-2026-12-01.html"}
DATE_FIELDS = ("y", "published", "updated", "read")


def load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def text(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def long_date(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d.day} {d.strftime('%B')} {d.year}"


def squash(s):
    return " ".join(s.split())


def plain_text(markup):
    """The text of a piece of a page: tags removed without a space, entities read, white space normalised."""
    return squash(html.unescape(re.sub(r"<[^>]+>", "", markup)).replace("\xa0", " "))


def plain(path):
    """The text of a saved page: scripts and styles dropped, tags removed without a space, entities read, white space normalised."""
    t = re.sub(r"(?s)<(script|style)[^>]*>.*?</\1>", "", text(path))
    return squash(html.unescape(re.sub(r"<[^>]+>", "", t)).replace("\xa0", " "))


def the_rule():
    """The regular expression of the validator that refuses a note naming a third party: typed once, in validate-freight.mjs."""
    m = re.search(r"^export const THIRD_PARTY_NOTE = /(.+)/;$", text(VALIDATOR), re.M)
    assert m, "THIRD_PARTY_NOTE is not in validate-freight.mjs"
    return re.compile(m.group(1))


def shares(path):
    return [(c["id"], i, s) for c in load(path) for i, s in enumerate(c.get("shares", []))]


def require_saved(test, found):
    """`found` maps what a comparison needs (an address or a file name) to the path of its saved page or None. No page saved: the test is skipped
    (GitHub's machines hold none). Some saved and some not: the test fails and names the missing ones, so that the comparison is never made on a part
    of its pages and reported as a pass. All saved: nothing happens."""
    missing = sorted(k for k, path in found.items() if path is None)
    if not missing:
        return
    if len(missing) == len(found):
        test.skipTest(saved_pages.message(*[saved_name(k) or k for k in missing]))
    test.fail(f"{len(missing)} of {len(found)} saved pages are missing, so the comparison with them was not made: {missing}")


def quarter_of(iso):
    """The quarter ("1Q26") that holds an ISO date, and the quarter before it."""
    d = datetime.date.fromisoformat(iso)
    q = (d.month - 1) // 3 + 1
    before = (q - 1, d.year) if q > 1 else (4, d.year - 1)
    return f"{q}Q{d.year % 100:02d}", f"{before[0]}Q{before[1] % 100:02d}"


class TheRowsEqualTheCache(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cache = load(CACHE)
        cls.spec = [(cid, i, s) for cid, i, s in shares(SPEC) if "from" in s]
        cls.data = [(cid, i, s) for cid, i, s in shares(DATA) if s["f"]["s"] == ID]

    def cell(self, frm):
        t = self.cache["tables"][frm["table"]]
        return t["rows"][frm["row"]][frm["quarter"]], t.get("rowUnits", {}).get(frm["row"], t["u"])

    def test_the_rows_are_written_as_a_table_a_row_and_a_quarter_never_as_a_value(self):
        self.assertTrue(self.spec, "the specification file has rows that cite the table")
        for cid, i, s in shares(SPEC):
            if s.get("f", {}).get("s") == ID or "from" in s:
                self.assertNotIn("f", s, f"{cid} shares[{i}]: the value of a row of the EIA table is read from the cache")
                self.assertEqual(sorted(s["from"]), ["quarter", "row", "table"])
                self.assertIn(s["from"]["table"], self.cache["tables"])

    def test_every_row_of_the_source_equals_the_cell_of_its_table_row_and_quarter(self):
        self.assertEqual(len(self.data), len(self.spec), "one published row for each specification")
        released = long_date(self.cache["released"])
        for (cid, i, spec), (cid2, j, row) in zip(self.spec, self.data):
            self.assertEqual((cid, spec["k"]), (cid2, row["k"]))
            v, u = self.cell(spec["from"])
            f = row["f"]
            self.assertEqual((f["v"], f["u"], f["y"], f["s"]), (v, u, spec["from"]["quarter"], self.cache["s"]), f"{cid}: {spec['from']}")
            self.assertTrue(f["n"].startswith(f"EIA, Global Energy Security Data, {released}, Table {spec['from']['table']}"), f["n"])
            # the unit of a row is the unit of its own label: billion cubic feet a day for an LNG row, million barrels a day for a total of oil
            self.assertEqual(u, "bcf/d" if spec["from"]["row"].startswith("LNG flows") else "mb/d", f"{cid}: {spec['from']}")
            self.assertEqual(spec["k"], "lng" if u == "bcf/d" else "petroleum-liquids", f"{cid}: the key of a row says what the row is")
            self.assertIsNotNone(v, f"{cid}: a dash is no figure and no row names it")

    def test_the_unit_of_a_row_is_the_unit_of_its_label_in_the_cache_and_a_row_swapped_between_the_two_units_is_found(self):
        for key, t in self.cache["tables"].items():
            for name in t["rows"]:
                unit = t.get("rowUnits", {}).get(name, t["u"])
                self.assertEqual(unit, "bcf/d" if name.startswith("LNG flows") else "mb/d", f"Table {key}, {name}")
        # a published row whose unit is the other one is not a cell of the cache: the comparison above fails on it
        oil = next((cid, s) for cid, _, s in self.spec if s["k"] == "petroleum-liquids")
        lng = next((cid, s) for cid, _, s in self.spec if s["k"] == "lng")
        self.assertNotEqual(self.cell(oil[1]["from"])[1], self.cell(lng[1]["from"])[1])

    def test_the_new_rows_are_the_latest_quarter_and_the_same_quarter_a_year_earlier_and_the_old_rows_are_as_they_were(self):
        last = self.cache["tables"]["2"]["quarters"][-1]
        year_earlier = last[:2] + f"{int(last[2:]) - 1:02d}"
        self.assertEqual((last, year_earlier), ("3Q26", "3Q25"))
        quarters = {}
        for cid, _, spec in self.spec:
            quarters.setdefault((cid, spec["k"]), []).append(spec["from"]["quarter"])
        for cid in ("malacca", "danish-straits", "bosphorus", "panama"):
            self.assertEqual(quarters[(cid, "petroleum-liquids")], [last, year_earlier], cid)
        for cid in ("hormuz", "malacca", "suez", "danish-straits", "bosphorus", "panama", "cape-good-hope"):
            self.assertEqual(sorted(quarters[(cid, "lng")]), sorted([last, year_earlier]), cid)
        # the oil rows that were shown before are the same rows
        self.assertEqual(quarters[("hormuz", "petroleum-liquids")], ["3Q26", "2Q26", "4Q25"])
        for cid in ("suez", "bab-el-mandeb", "cape-good-hope"):
            self.assertEqual(quarters[(cid, "petroleum-liquids")], ["3Q26", "2Q26"], cid)

    def test_no_bab_el_mandeb_lng_row_exists_its_cells_of_the_quarters_shown_are_dashes(self):
        for path in (SPEC, DATA):
            self.assertEqual([s for cid, _, s in shares(path) if cid == "bab-el-mandeb" and s["k"] == "lng"], [], path)
        for cid, _, spec in self.spec:
            self.assertNotIn("Bab el-Mandeb Strait", spec["from"]["row"], cid)
        self.assertNotIn("6", self.cache["tables"], "no cell of the Bab el-Mandeb table is kept")
        # the page's dashes: the quarters the other passages show are dashes in this row (read from the saved page when it is on the machine)
        saved, = saved_pages.require(self, "eia_energysecurity.html")
        import sys
        sys.path.insert(0, os.path.join(ROOT, "pipeline", "freight"))
        import read_eia_security as R
        with open(saved, encoding="utf-8", errors="replace") as f:
            doc = R.parse(f.read(), "2026-11")
        row = dict(zip(doc["tables"]["6"]["quarters"], doc["tables"]["6"]["rows"]["LNG flows through the Bab el-Mandeb Strait"]))
        self.assertIsNone(row[self.cache["tables"]["2"]["quarters"][-1]])
        self.assertIsNone(row["3Q25"])

    def test_the_danish_oil_row_says_it_excludes_the_kiel_canal_and_the_page_footnote_says_it(self):
        quotes = {q["key"]: q["quotation"] for q in load(FIXTURE)["quotations"]}
        footnote = quotes["page-danish-straits-kiel-canal"]
        self.assertEqual(footnote, "The Danish Straits do not include flows through the Kiel Canal.")
        oil = [r for cid, _, r in self.data if cid == "danish-straits" and r["k"] == "petroleum-liquids"]
        self.assertEqual([r["f"]["y"] for r in oil], ["3Q26", "3Q25"])
        for r in oil:
            self.assertIn("Kiel Canal", r["f"]["n"])
            self.assertRegex(r["f"]["n"], r"excludes? the flows? through the Kiel Canal")
            self.assertNotIn(footnote, r["f"]["n"], "the note is in the atlas's words, not the page's")
        # the sentence is on the saved page where the page is on the machine (the comparison of every quotation is in TheRegistryEntry)
        path, = saved_pages.require(self, "eia_energysecurity.html")
        self.assertIn(footnote, plain(path))

    def test_the_turkish_and_panama_rows_say_which_row_of_the_table_they_are(self):
        by = {(cid, r["k"], r["f"]["y"]): r["f"]["n"] for cid, _, r in self.data}
        for q in ("3Q26", "3Q25"):
            self.assertIn("the Turkish Straits (Dardanelles)", by[("bosphorus", "petroleum-liquids", q)])
            self.assertIn("the Turkish Straits (Dardanelles)", by[("bosphorus", "lng", q)])
            self.assertIn("Vortexa tanker tracking and Panama Canal Authority data", by[("panama", "petroleum-liquids", q)])
            self.assertIn("source line", by[("panama", "petroleum-liquids", q)])

    def test_no_published_row_keeps_the_specification(self):
        for cid, i, s in shares(DATA):
            self.assertNotIn("from", s, cid)
            self.assertNotIn("note", s, cid)

    def test_the_table_is_the_one_the_note_names_and_the_quarter_is_one_of_its_quarters(self):
        for cid, i, spec in self.spec:
            self.assertIn(spec["from"]["quarter"], self.cache["tables"][spec["from"]["table"]]["quarters"], cid)
            self.assertIn(spec["from"]["row"], self.cache["tables"][spec["from"]["table"]]["rows"], cid)

    def test_the_suez_oil_row_says_it_is_the_canal_and_the_pipeline_together_and_the_lng_row_says_it_is_the_canal_alone(self):
        suez = [r for cid, _, r in self.data if cid == "suez"]
        self.assertTrue(suez)
        for r in suez:
            self.assertIn("Suez Canal and SUMED pipeline" if r["k"] == "petroleum-liquids" else "the Suez Canal alone", r["f"]["n"])
            if r["k"] == "lng":
                self.assertIn("the canal and the SUMED pipeline together", r["f"]["n"], "it says what the oil rows of the passage are")

    def test_the_hormuz_rows_of_2026_carry_the_pages_caution_word_for_word_and_the_pre_war_row_is_the_atlas_own_note_with_the_date_of_the_event(self):
        quotes = {q["key"]: q["quotation"] for q in load(FIXTURE)["quotations"]}
        hormuz = {r["f"]["y"]: r["f"] for cid, _, r in self.data if cid == "hormuz" and r["k"] == "petroleum-liquids"}
        self.assertEqual(sorted(hormuz), ["2Q26", "3Q26", "4Q25"])
        for y in ("2Q26", "3Q26"):
            self.assertIn(f'"{quotes["page-hormuz-revised"]}"', hormuz[y]["n"], y)
        # the LNG row of the quarter that is in 2026 carries the same caution (it is a 2026 Hormuz volume); the quarter a year earlier does not
        lng = {r["f"]["y"]: r["f"] for cid, _, r in self.data if cid == "hormuz" and r["k"] == "lng"}
        self.assertEqual(sorted(lng), ["3Q25", "3Q26"])
        self.assertIn(f'"{quotes["page-hormuz-revised"]}"', lng["3Q26"]["n"])
        self.assertNotIn("revised", lng["3Q25"]["n"])
        war = next(e for e in load(EVENTS) if e["id"] == "iran-war-hormuz-2026")
        inside, before = quarter_of(war["date"])
        self.assertEqual(before, "4Q25")
        head = "EIA, Global Energy Security Data, " + long_date(self.cache["released"]) + ", Table 2. "
        self.assertEqual(hormuz[before]["n"], f"{head}Atlas note: {before} is the last full quarter before the strikes of {long_date(war['date'])}")
        self.assertNotIn(inside, hormuz, "the quarter that holds the strikes is not the pre-war row")
        self.assertNotIn("revised", hormuz["4Q25"]["n"], "the caution is about the 2026 volumes")
        self.assertNotRegex(hormuz["4Q25"]["n"], r"(?i)pre-war level", "it was read as the EIA's own phrase")

    def test_every_passage_that_shows_a_row_of_the_table_shows_the_latest_quarter_the_table_holds(self):
        """The page tags the latest period of a passage 'latest' (ChokepointView.tsx; chokepoint-flows.test.mjs holds that rule to the view's code): a
        passage whose rows stop before the table's last quarter would say 'latest' of a quarter the table has passed."""
        last = {k: t["quarters"][-1] for k, t in self.cache["tables"].items()}
        self.assertEqual(set(last.values()), {"3Q26"}, "every table the cache keeps ends on the same quarter")
        by = {}
        for cid, i, spec in self.spec:
            by.setdefault((cid, spec["from"]["table"]), set()).add(spec["from"]["quarter"])
        self.assertEqual(sorted({c for c, _ in by}), ["bab-el-mandeb", "bosphorus", "cape-good-hope", "danish-straits", "hormuz", "malacca", "panama", "suez"])
        for (cid, table), quarters in by.items():
            self.assertIn(last[table], quarters, f"{cid}: a row for {last[table]}, the last quarter of Table {table}")


class NoNoteNamesAThirdParty(unittest.TestCase):
    def test_the_rule_of_the_validator_is_the_one_tested_here(self):
        rule = the_rule()
        for bad in ("EIA via Newswire", "EIA estimate via Newswire, 12 Aug 2026", "Pre-war level per EIA STEO, as reported by Newswire", "As reported by a newspaper"):
            self.assertTrue(rule.search(bad), bad)
        for fine in ("crude oil via the Cape", "EIA, Global Energy Security Data, 16 November 2026, Table 2", "Total oil; EIA 1H25 20.9"):
            self.assertFalse(rule.search(fine), fine)

    def test_no_note_of_a_share_row_names_a_third_party(self):
        rule = the_rule()
        for path in (DATA, SPEC):
            for cid, i, s in shares(path):
                for n in (s.get("f", {}).get("n", ""), s.get("note", "")):
                    self.assertFalse(rule.search(n), f"{os.path.basename(os.path.dirname(path))} {cid} shares[{i}]: {n}")

    def test_the_name_of_the_news_site_is_in_no_file_of_the_repository(self):
        word = "Rig" + "zone"  # not written in one piece: this file is part of the repository
        skip_dirs = {".git", ".venv", "node_modules", "dist", "raw", "__pycache__", ".claude"}
        skip_files = {"PROGRESS.md", "CHANGELOG.md"}  # the history of the releases, which says what was removed
        text_ext = {".json", ".py", ".md", ".ts", ".tsx", ".mjs", ".js", ".cjs", ".yml", ".yaml", ".css", ".html", ".txt", ".csv", ".geojson", ".svg"}
        found = []
        for base, dirs, files in os.walk(ROOT):
            dirs[:] = [d for d in dirs if d not in skip_dirs and not os.path.islink(os.path.join(base, d))]
            for name in files:
                path = os.path.join(base, name)
                if name in skip_files or os.path.splitext(name)[1] not in text_ext or os.path.islink(path) or os.path.getsize(path) > 16_000_000:
                    continue
                with open(path, encoding="utf-8", errors="replace") as fh:
                    if word.lower() in fh.read().lower():
                        found.append(os.path.relpath(path, ROOT))
        self.assertEqual(found, [], "the files that still name the news site")

    def test_the_entry_of_the_news_article_is_gone_from_the_registry_and_from_the_source_file_and_nothing_cites_it(self):
        for path in (REGISTRY, SOURCES_FILE):
            self.assertNotIn("eia-tie", {s["id"] for s in load(path)}, path)
        for path in (DATA, SPEC):
            self.assertNotIn("eia-tie", {s["f"]["s"] for _, _, s in shares(path) if "f" in s})
        self.assertNotIn("'eia-tie'", text(os.path.join(ROOT, "web", "src", "components", "ui.tsx")))
        self.assertIn(f"'{ID}': 'EIA'", text(os.path.join(ROOT, "web", "src", "components", "ui.tsx")))


class TheRegistryEntry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cache = load(CACHE)
        cls.entry = next(s for s in load(REGISTRY) if s["id"] == ID)
        cls.fixture = load(FIXTURE)

    def test_the_entry_of_the_registry_and_of_the_source_file_say_the_same(self):
        other = next(s for s in load(SOURCES_FILE) if s["id"] == ID)
        self.assertEqual(self.entry, other)

    def test_its_release_date_is_the_date_of_the_cache_and_its_address_the_page_read(self):
        self.assertEqual(self.entry["released"], self.cache["released"])
        self.assertEqual(self.entry["url"], self.cache["url"])
        self.assertRegex(self.entry["released"], r"^\d{4}-\d{2}-\d{2}$")
        self.assertEqual(self.entry["publisher"], "U.S. Energy Information Administration")
        self.assertIn("read_eia_security.py", self.entry["access"])
        self.assertIn("robots", self.entry["access"])

    def test_the_fixture_says_what_it_is_and_when_the_pages_were_read(self):
        self.assertTrue(self.fixture["about"].startswith("Quotations of a few sentences, with their address"))
        self.assertEqual(self.fixture["read"], "2026-11-25")
        keys = [q["key"] for q in self.fixture["quotations"]]
        self.assertEqual(len(keys), len(set(keys)))
        for q in self.fixture["quotations"]:
            self.assertEqual(q["registry"], ID)
            self.assertRegex(q["address"], r"^https://www\.eia\.gov/", q["key"])
            self.assertEqual(q["quotation"], squash(q["quotation"]), f"{q['key']}: spacing is normalised")

    def test_the_licence_text_holds_every_quotation_with_its_address_and_the_day_it_was_read(self):
        licence = self.entry["licence"]
        for q in self.fixture["quotations"]:
            if q["key"] in ("page-hormuz-revised", "page-ais-turned-off", "page-hormuz-ais-unreliable", "page-danish-straits-kiel-canal",
                            "page-chokepoints-vortexa-estimates", "page-panama-previous-publications"):
                continue  # they belong to the notes of the rows, to the reason of the passage's `ais` and to METHODOLOGY, tested with them
            self.assertIn(f'"{q["quotation"]}"', licence, q["key"])
        self.assertIn(self.fixture["quotations"][0]["address"], licence)
        self.assertIn("https://www.eia.gov/about/copyrights_reuse.php", licence)
        self.assertIn(READ[len("read "):], licence)
        self.assertIn(f"Read on {READ[len('read '):]}", licence)

    def test_the_use_and_the_licence_say_what_the_atlas_shows_of_the_tables_now(self):
        use, licence = self.entry["use"], self.entry["licence"]
        for passage in ("Strait of Hormuz", "Suez Canal and SUMED pipeline", "Bab el-Mandeb", "Cape of Good Hope", "Strait of Malacca", "Danish Straits",
                        "Turkish Straits (Dardanelles)", "Panama Canal"):
            self.assertIn(passage, use)
        self.assertIn("LNG", use)
        self.assertIn("billion cubic feet a day", use)
        self.assertIn("the oil totals of eight passages", licence)
        self.assertIn("the LNG row of seven of them", licence)
        self.assertIn("without the Bab el-Mandeb", licence)
        self.assertIn("never converted", licence)
        self.assertNotIn("quarterly totals of this table", licence)
        self.assertNotRegex(use, r"^Quarterly volumes of oil through chokepoints \(Strait of Hormuz, Suez Canal and SUMED pipeline, Bab el-Mandeb, Cape of Good Hope\)$")

    def test_the_licence_is_not_settled_and_offers_no_download(self):
        licence = self.entry["licence"]
        self.assertTrue(licence.startswith("Not settled:"))
        self.assertTrue(licence.rstrip().endswith("(terms to be confirmed)"))
        self.assertIn("Vortexa tanker tracking", licence)
        self.assertIn("no download of them is offered", licence)

    def test_the_text_calls_nothing_public_domain_open_or_free_to_reuse_outside_the_quotations(self):
        quoted = [q["quotation"] for q in self.fixture["quotations"]]
        for field in ("name", "licence", "access", "use", "update"):
            t = self.entry[field]
            for q in quoted:
                t = t.replace(f'"{q}"', "")
            self.assertNotRegex(t, r"(?i)public domain|\bopen\b|open licen[cs]e|free to reuse|free to use|\bfree\b", field)
            self.assertNotRegex(t, r"(?i)decided|accepted|approved", field)

    def test_the_entry_is_in_the_generated_table_and_the_watch_list(self):
        self.assertRegex(text(os.path.join(ROOT, "DATA_SOURCES.md")), rf"(?m)^\| `{ID}` \|")
        watch = load(os.path.join(ROOT, "pipeline", "common", "release_watch.json"))
        self.assertIn(ID, [w["id"] for w in watch])

    def test_the_quotations_are_on_the_saved_pages_when_the_pages_are_on_the_machine(self):
        paths = {addr: saved_page(addr) for addr in ("https://www.eia.gov/outlooks/steo/report/energysecurity/article.php",
                                                     "https://www.eia.gov/about/copyrights_reuse.php")}
        require_saved(self, paths)
        pages = {addr: plain(path) for addr, path in paths.items()}
        for q in self.fixture["quotations"]:
            self.assertIn(q["quotation"], pages[q["address"]], q["key"])


class TheEventsAgreeWithTheCache(unittest.TestCase):
    """The impact sentences of two events quote the table. They are found after fixed phrases; a reworded sentence fails here, so that it is read again."""

    @classmethod
    def setUpClass(cls):
        cls.cache = load(CACHE)
        cls.events = {e["id"]: e for e in load(EVENTS)}

    def cell(self, table, row, quarter):
        return self.cache["tables"][table]["rows"][row][quarter]

    @staticmethod
    def number(x):
        return float(x)

    def test_the_hormuz_event_quotes_three_quarters_of_oil_and_of_lng(self):
        impact = self.events["iran-war-hormuz-2026"]["impact"]
        m = re.search(r"Global Energy Security Data \(([^)]+)\) put oil flows through Hormuz, crude oil and petroleum products together, "
                      r"at ([\d.]+) million barrels a day in the fourth quarter of 2025, ([\d.]+) in the second quarter of 2026 and ([\d.]+) in the third, "
                      r"and LNG flows at ([\d.]+), ([\d.]+) and ([\d.]+) billion cubic feet a day", impact)
        self.assertIsNotNone(m, "the sentence of the Hormuz event was reworded: read it against the cache again")
        self.assertEqual(m.group(1), long_date(self.cache["released"]))
        oil = [self.cell("2", "Strait of Hormuz", q) for q in ("4Q25", "2Q26", "3Q26")]
        lng = [self.cell("4", "LNG flows through the Strait of Hormuz", q) for q in ("4Q25", "2Q26", "3Q26")]
        self.assertEqual([float(x) for x in m.group(2, 3, 4)], oil)
        self.assertEqual([float(x) for x in m.group(5, 6, 7)], lng)
        self.assertEqual(self.cache["tables"]["4"]["rowUnits"]["LNG flows through the Strait of Hormuz"], "bcf/d")
        # Table 4's total for Hormuz equals Table 2's row: the reader checks it on the whole table before it cuts the cache down

    def test_the_hormuz_collapse_event_gives_the_tables_figures_for_the_third_quarter_and_the_fourth_of_2025(self):
        impact = self.events["hormuz-collapse-2026"]["impact"]
        m = re.search(r"estimated oil flows through the strait at ([\d.]+) million barrels a day in the third quarter of 2026 against ([\d.]+) in the fourth quarter of 2025", impact)
        self.assertIsNotNone(m, "the sentence of the Hormuz event was reworded: read it against the cache again")
        self.assertEqual([float(x) for x in m.groups()], [self.cell("2", "Strait of Hormuz", q) for q in ("3Q26", "4Q25")])

    def test_the_bab_el_mandeb_event_quotes_three_quarters(self):
        impact = self.events["houthi-saudi-2026"]["impact"]
        m = re.search(r"estimated oil flows through the Bab el-Mandeb at ([\d.]+) million barrels a day in the second quarter of 2026, "
                      r"up from ([\d.]+) in the first, and ([\d.]+) in the third quarter", impact)
        self.assertIsNotNone(m, "the sentence of the Bab el-Mandeb event was reworded: read it against the cache again")
        want = [self.cell("2", "Bab el-Mandeb", q) for q in ("2Q26", "1Q26", "3Q26")]
        self.assertEqual([float(x) for x in m.groups()], want)

    def test_both_events_name_the_supplement_by_its_own_release_date(self):
        date = long_date(self.cache["released"])
        label = f"EIA, Global Energy Security Data ({date})"
        also = [a for a in self.events["houthi-saudi-2026"]["also"] if a["url"] == self.cache["url"]]
        self.assertEqual([a["label"] for a in also], [label])
        self.assertIn(f"({date})", self.events["iran-war-hormuz-2026"]["impact"])
        hormuz = [a for a in self.events["iran-war-hormuz-2026"]["also"] if a["url"] == self.cache["url"]]
        self.assertEqual(len(hormuz), 1)
        for e in (self.events["houthi-saudi-2026"], self.events["iran-war-hormuz-2026"]):
            self.assertNotIn(long_date(self.cache["steo"]).rsplit(" ", 1)[0], json.dumps(e), "the date of the outlook is not the date of the supplement")


class TheDocumentsSayWhereTheFiguresComeFrom(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cache = load(CACHE)
        cls.fixture = {q["key"]: q["quotation"] for q in load(FIXTURE)["quotations"]}
        cls.date = long_date(cls.cache["released"])

    def test_methodology_names_the_table_the_script_the_cache_and_the_date_of_the_supplement(self):
        m = text(os.path.join(ROOT, "METHODOLOGY.md"))
        i = m.index("**The EIA's quarterly flows through four passages**")
        block = squash(m[i:i + 2600])
        for needle in ("Table 2", "read_eia_security.py", "pipeline/cache/eia_steo_security.json", f"released on {self.date}",
                       "Suez Canal and SUMED Pipeline", "are being revised frequently", "Vortexa", "no download of them is offered"):
            self.assertIn(needle, block)
        self.assertIn(long_date(self.cache["steo"]).rsplit(" ", 1)[0], block)  # the outlook's day and month, "10 November"

    def test_section_24_of_methodology_describes_the_eia_rows_and_the_dash_rule(self):
        m = text(os.path.join(ROOT, "METHODOLOGY.md"))
        self.assertEqual(m.count("\n## 24. Passages and risks at sea\n"), 1)
        section = squash(m[m.index("\n## 24. Passages and risks at sea\n"):])
        i = section.index("**The EIA's quarterly rows**")
        block = section[i:i + 6000]
        for needle in ("tanker tracking", "not a customs statistic", "not a canal statistic", "Kiel Canal", self.fixture["page-danish-straits-kiel-canal"],
                       "Vortexa tanker tracking and Panama Canal Authority data",
                       "EIA estimates based on Vortexa data", self.fixture["page-panama-previous-publications"].rstrip("."),
                       "dash is no figure", "never zero", "Bab el-Mandeb has no LNG row",
                       "billion cubic feet a day", "never converted", "the latest quarter", "the same quarter a year earlier", "Before",
                       "yearly breakdown by ship type", "PortWatch's estimate", "read_eia_security.py"):
            self.assertIn(needle, block)

    def test_the_documents_say_which_passages_show_which_quarters_as_the_data_does(self):
        """The quarters of each EIA row are read from data/freight/chokepoints.json, never typed: the passages that METHODOLOGY section 24 and the NOTICE
        bullet name for a group of rows are the passages whose rows of the data are in that group, and no other."""
        names = {"hormuz": "Strait of Hormuz", "malacca": "Strait of Malacca", "suez": "Suez Canal and SUMED pipeline", "bab-el-mandeb": "Bab el-Mandeb",
                 "danish-straits": "Danish Straits", "bosphorus": "Turkish Straits", "panama": "Panama Canal", "cape-good-hope": "Cape of Good Hope"}
        oil, lng = {}, {}
        for c in load(DATA):
            for share in c.get("shares", []):
                f = share.get("f", {})
                if f.get("s") == ID:
                    (lng if share["k"] == "lng" else oil).setdefault(c["id"], []).append(f["y"])
        with_3q25 = sorted(p for p, q in oil.items() if "3Q25" in q)
        without_3q25 = sorted(p for p, q in oil.items() if "3Q25" not in q)
        self.assertEqual(with_3q25, ["bosphorus", "danish-straits", "malacca", "panama"])
        self.assertEqual(without_3q25, ["bab-el-mandeb", "cape-good-hope", "hormuz", "suez"])
        self.assertEqual(sorted(lng), ["bosphorus", "cape-good-hope", "danish-straits", "hormuz", "malacca", "panama", "suez"])
        self.assertTrue(all(q == ["3Q26", "3Q25"] for q in lng.values()), "every LNG row is 3Q26 and 3Q25")
        # NOTICE: the clause on the quarters, cut at the supplement's date
        n = squash(text(os.path.join(ROOT, "NOTICE.md")))
        clause = n[n.index('for the latest quarter of the "Global Energy Security Data"'):n.index("the supplement of " + self.date)]
        shown, others = clause.split(" and in every LNG row; ")
        for p in with_3q25:
            self.assertIn(names[p], shown, p)
        for p in without_3q25:
            self.assertIn(names[p], others, p)
            self.assertNotIn(names[p], shown, p)
        self.assertIn("(3Q25)", shown)
        self.assertIn("those of 3Q26 and 2Q26, and of 4Q25 for Hormuz", others)
        self.assertNotIn("first four passages", n)
        # METHODOLOGY: the passages that keep their first rows and show LNG beside them, and the one that has none
        m = text(os.path.join(ROOT, "METHODOLOGY.md"))
        section = squash(m[m.index("\n## 24. Passages and risks at sea\n"):])
        i = section.index("the four passages whose oil rows were shown first")
        sentence = section[i:section.index(". The yearly breakdown", i)]
        first_four = sorted(without_3q25)
        with_lng = [p for p in first_four if p in lng]
        self.assertEqual(with_lng, ["cape-good-hope", "hormuz", "suez"])
        self.assertIn("and three of them (Hormuz, the Suez Canal and the Cape of Good Hope) show the LNG of 3Q26 and 3Q25 beside them", sentence)
        self.assertIn("the Bab el-Mandeb has none", sentence)
        self.assertEqual([p for p in first_four if p not in lng], ["bab-el-mandeb"])
        self.assertNotIn("and show the LNG of 3Q26 and 3Q25 beside them", section)

    def test_notice_quotes_the_acknowledgment_whole_with_its_address_and_the_day_read_and_lists_the_table(self):
        n = squash(text(os.path.join(ROOT, "NOTICE.md")))
        self.assertIn(f'"{self.fixture["reuse-acknowledgment"]}"', n)
        self.assertIn("https://www.eia.gov/about/copyrights_reuse.php, read 25 November 2026", n)
        self.assertIn("Data to", n)
        self.assertIn("Last successful update", n)
        self.assertIn(f"the supplement of {self.date}", n)
        self.assertIn("Vortexa tanker tracking and Panama Canal Authority data", n)
        self.assertIn("not vessel positions", n)
        for passage in ("Strait of Malacca", "Danish Straits", "Turkish Straits (Dardanelles)", "Panama Canal", "Strait of Hormuz", "Suez Canal and SUMED pipeline",
                        "Bab el-Mandeb", "Cape of Good Hope"):
            self.assertIn(passage, n[n.index("the supplement of " + self.date) - 700:n.index("the supplement of " + self.date) + 900], passage)
        self.assertIn("billion cubic feet a day", n)
        self.assertIn("eia-steo-security", n)

    def test_the_updating_guide_and_the_watcher_header_name_the_page_and_the_script(self):
        u = squash(text(os.path.join(ROOT, "docs", "UPDATING.md")))
        for needle in ("EIA Global Energy Security Data page", ".venv/bin/python -I pipeline/freight/read_eia_security.py", "robots file",
                       "build_freight.py", "--from-file PAGE.html --read YYYY-MM", "nothing is scheduled"):
            self.assertIn(needle, u)
        # the tables the reading keeps, the dash rule, the watcher and the stop of the build when a quarter has moved
        for needle in ("Tables 2 to 10", "Table 1 is not read", "a dash", "never zero", "no figure", "the monthly watcher no longer asks the EIA's two pages", "total of each passage's table equals",
                       "Bab el-Mandeb has no LNG row", "billion cubic feet a day"):
            self.assertIn(needle, u)
        header = squash(text(os.path.join(ROOT, ".github", "workflows", "watch-releases.yml")).split("\nname:")[0])
        self.assertIn("EIA Global Energy Security Data page", header)
        # the EIA's site refuses the update jobs' client since 22 December 2026: the watcher no longer asks its two pages, and no text says it does
        self.assertIn("The two EIA pages are in the list but are not asked", header)
        self.assertIn("so the watch is of the two others", header)
        self.assertNotIn("One request per page", header)
        m = squash(text(os.path.join(ROOT, "METHODOLOGY.md")))
        for old in ("watcher says when", "watcher already reads", "watcher also reads"):
            self.assertNotIn(old, u)
            self.assertNotIn(old, m)
        self.assertIn("The two EIA pages are no longer asked", u)
        self.assertIn("The release watcher no longer asks that page", u)
        self.assertIn("which the monthly release watcher compared with the page until the EIA's site refused the update jobs' client, on 22 December 2026", m)
        sys.path.insert(0, os.path.join(ROOT, "pipeline", "freight"))
        import read_eia_security
        self.assertNotIn("says when)", read_eia_security.__doc__)
        self.assertIn("nothing says when", squash(read_eia_security.__doc__))
        self.assertIn("--from-file", read_eia_security.__doc__)

    def test_the_table_of_build_failures_has_the_stop_of_build_freight_for_a_quarter_the_cache_lacks(self):
        """The row of "When something fails" for a failed build step says that `build-freight` also stops, with the message the code writes, when the cache
        of the EIA's table lacks a quarter that a row of chokepoints.json names. The words of the message are read from read_eia_security.py (a message
        edited there changes the row's expectation, so they are typed once): `fill_shares` prefixes the passage and the share, `cell` names the table and the quarter."""
        source = text(os.path.join(ROOT, "pipeline", "freight", "read_eia_security.py"))
        prefix = re.search(r'raise KeyError\(f"(chokepoint \{c\[\'id\'\]\}, share \{i\}): \{e\.args\[0\]\}"\)', source)
        lacks = re.search(r'raise KeyError\(f"(Table \{table\} of the cache has no quarter \{quarter!r\})', source)
        self.assertTrue(prefix and lacks, "the two messages of read_eia_security.py are found")
        shown = {"{c['id']}": "<id>", "{i}": "<i>", "{table}": "<n>", "{quarter!r}": "'<quarter>'"}

        def written(f_string):
            for braces, placeholder in shown.items():
                f_string = f_string.replace(braces, placeholder)
            return f_string

        message = f"{written(prefix.group(1))}: {written(lacks.group(1))}"
        self.assertEqual(message, "chokepoint <id>, share <i>: Table <n> of the cache has no quarter '<quarter>'")
        rows = [line for line in text(os.path.join(ROOT, "docs", "UPDATING.md")).splitlines() if line.startswith("| a build step fails")]
        self.assertEqual(len(rows), 1)
        row = squash(rows[0])
        self.assertIn(f"`{message}`", row)
        self.assertIn("pipeline/cache/eia_steo_security.json", row)
        self.assertIn("a row of `pipeline/freight/chokepoints.json` names", row)
        self.assertIn('(see "Pages read by hand")', row)
        # the existing stop of the same row is still there
        self.assertIn("a PortWatch counter of its own has no full year", row)
        self.assertIn("The step also stops", row)
        self.assertLess(row.index("a PortWatch counter of its own"), row.index("The step also stops"))


def saved_name(address):
    """The file name of the copy of a page a sentence rests on, or None."""
    if address in SAVED_OTHER:
        return SAVED_OTHER[address]
    if address in SAVED_EIA:
        return SAVED_EIA[address]
    if address.startswith("https://en.wikipedia.org/wiki/"):
        return address.rsplit("/", 1)[1] + ".html"
    return None


def saved_page(address):
    """The local copy of a page a sentence rests on, or None."""
    name = saved_name(address)
    return saved_pages.find(name) if name else None


def squeeze(s):
    """A text as the comparison with a saved page reads it: entities read, citation marks ("[ 3 ]", "[a]") and the shape of quotes ignored, no white space."""
    s = html.unescape(s).replace("\xa0", " ")
    s = re.sub(r"\[[^\]]{1,14}\]", "", s)
    s = s.translate(str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"', "–": "-", "−": "-"}))
    return re.sub(r"\s+", "", s)


def squeezed_page(path):
    t = re.sub(r"(?s)<(script|style)[^>]*>.*?</\1>", "", text(path))
    return squeeze(re.sub(r"<[^>]+>", "", t))


def figures(sentence):
    """The digit strings of a sentence: "20.1", "300,000"; "1H25" gives "1" and "25"."""
    return re.findall(r"\d+(?:[.,]\d+)*", sentence)


def passages_with_limits(path):
    return {c["id"]: c for c in load(path) if c.get("limits")}


def spec_notes(path):
    return {(c["id"], i): a["note"] for c in load(path) for i, a in enumerate(c.get("alternatives", [])) if a.get("note")}


def layer_label(props):
    """The label the builder gives a page of the pipeline layer: "Wikipedia" and the title of the article of its address."""
    from urllib.parse import unquote
    return f"Wikipedia, {unquote(props['url'].rsplit('/', 1)[1]).replace('_', ' ')}"


class TheSentencesOfTheLimitsAndAlternativesStandOnPages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fx = load(LIMITS_FIXTURE)
        cls.entries = cls.fx["quotations"]
        cls.data = load(DATA)

    def sentences_of(self, prefix):
        """The sentences of the fixture under keys that start with `prefix`, in key order: {key: sentence}."""
        keys = {}
        for q in self.entries:
            if q["key"].startswith(prefix):
                keys.setdefault(q["key"], q["sentence"])
        return dict(sorted(keys.items(), key=lambda kv: [int(x) if x.isdigit() else x for x in kv[0].split(".")]))

    def test_the_fixture_says_what_it_is_and_every_entry_is_there_once(self):
        self.assertTrue(self.fx["about"].startswith("Quotations of the sentences of the limits and alternatives of the chokepoint pages"))
        pairs = [(q["key"], q["address"]) for q in self.entries]
        self.assertEqual(len(pairs), len(set(pairs)), "one entry for a sentence and a page")
        every = [(q["address"], quote) for q in self.entries for quote in q["quotations"]]
        self.assertEqual(len(every), len(set(every)), "a passage of a page is quoted once")
        for q in self.entries:
            self.assertEqual(sum(1 for f in DATE_FIELDS if f in q), 1, f"{q['key']}: exactly one date field")
            self.assertTrue(q["address"].startswith("https://"), q["key"])
            if q.get("atlasNote"):
                # the atlas's own sentence: it quotes no passage and holds no figure; it says what the page does not give, and the words listed are
                # the ones the saved page must not hold (compared in the test of the saved pages)
                self.assertEqual(q["quotations"], [], q["key"])
                self.assertTrue(q["sentence"].startswith("Atlas note: "), q["key"])
                self.assertEqual(figures(q["sentence"]), [], f"{q['key']}: a figure needs a quotation")
                self.assertTrue(q.get("notOnPage"), q["key"])
            else:
                self.assertTrue(q["quotations"], q["key"])
                self.assertNotIn("notOnPage", q, q["key"])
                self.assertNotIn("onPage", q, q["key"])
            for quote in q["quotations"]:
                self.assertEqual(quote, squash(quote), f"{q['key']}: spacing is normalised")
            same = {x["sentence"] for x in self.entries if x["key"] == q["key"]}
            self.assertEqual(len(same), 1, f"{q['key']}: one sentence under a key")

    def test_the_sentences_of_the_fixture_are_the_limits_of_the_passages_word_for_word(self):
        for path in (SPEC, DATA):
            for cid, c in passages_with_limits(path).items():
                mine = self.sentences_of(f"{cid}.limits.")
                self.assertTrue(mine, f"{cid}: no sentence of its limits is in the fixture")
                self.assertEqual(" ".join(mine.values()), c["limits"], f"{os.path.basename(os.path.dirname(path))} {cid}")
        keys = {q["key"].split(".")[0] for q in self.entries if ".limits." in q["key"]}
        self.assertEqual(keys, set(passages_with_limits(SPEC)), "a fixture entry for a passage with no limits, or the other way round")

    def test_the_sentences_of_the_fixture_are_the_notes_of_the_alternatives_word_for_word(self):
        notes = spec_notes(SPEC)
        for (cid, i), note in notes.items():
            mine = self.sentences_of(f"{cid}.alt.{i}.")
            if mine:
                self.assertEqual(" ".join(mine.values()), note, f"{cid} alternative {i}")
            else:
                # only the atlas's own wording has no page: a note with a figure or a page's name needs its quotation
                self.assertNotRegex(note, r"\d|EIA|Wikipedia", f"{cid} alternative {i}: a note with a figure or a page's name has no quotation")

    def test_every_figure_of_a_sentence_is_in_the_passages_quoted_for_it(self):
        sentences = {q["key"]: q["sentence"] for q in self.entries}
        for key, sentence in sentences.items():
            quoted = " ".join(quote for q in self.entries if q["key"] == key for quote in q["quotations"])
            for f in figures(sentence):
                self.assertIn(f, quoted, f"{key}: the figure {f} is not in the quotation")

    def test_a_figure_a_quotation_lacks_is_found(self):
        # the rule above, on a sentence whose figure the quotation does not hold
        self.assertEqual([f for f in figures("a depth of 21 m and 300,000 dwt") if f not in "a depth of 20 m and 300,000 dwt"], ["21"])

    def test_no_sentence_of_the_limits_tells_the_visitor_what_to_do_or_names_a_year_of_reading_in_brackets(self):
        verb = re.compile(r"(?:^|(?<=[.;:] ))(Check|See|Read|Use|Consult|Note|Ask|Look|Visit|Refer|Contact|Verify|Confirm)\b")
        for path in (SPEC, DATA):
            for cid, c in passages_with_limits(path).items():
                self.assertNotRegex(c["limits"], r"\bCheck ", cid)
                self.assertIsNone(verb.search(c["limits"]), f"{cid}: an imperative addressed to the visitor")
                self.assertNotRegex(c["limits"], r"\([A-Z][^()]*, \d{4}\)", f"{cid}: the page and its date belong to limitsSrc, not to the sentence")
                self.assertNotIn("PortWatch", c["limits"], cid)

    def test_the_sentences_the_audit_found_missing_from_the_eia_page_are_gone_or_re_sourced(self):
        gone = {"hormuz": "deep and wide enough for the largest crude tankers", "suez": "larger ballast VLCCs transit", "bab-el-mandeb": "About 18 miles wide",
                "bosphorus": "Daylight-only transit"}
        data = {c["id"]: c for c in self.data}
        for cid, old in gone.items():
            self.assertNotIn(old, data[cid]["limits"], cid)
        self.assertNotIn("Check", data["suez"]["limits"])
        # the Omani sentence comes back with its own page, Wikipedia's article, and the EIA page is cited only for what it says
        self.assertIn("Omani", data["hormuz"]["limits"])
        self.assertEqual([q["address"] for q in self.entries if q["key"] == "hormuz.limits.2"], ["https://en.wikipedia.org/wiki/Strait_of_Hormuz"])
        self.assertEqual([q["address"] for q in self.entries if q["key"] == "hormuz.limits.1"], [data["hormuz"]["limitsSrc"][0]["url"]])
        for q in self.entries:
            if q["key"].startswith(("suez.limits", "bab-el-mandeb.limits", "panama.limits")):
                self.assertNotIn("eia.gov/international", q["address"], q["key"])

    def test_the_quotations_are_on_the_saved_pages_when_the_pages_are_on_the_machine(self):
        """Run only where the pages are saved (see the header): none saved, skipped; some saved and some not, failed with the missing ones named."""
        addresses = sorted({q["address"] for q in self.entries})
        require_saved(self, {a: saved_page(a) for a in addresses})
        pages = {}
        for q in self.entries:
            path = saved_page(q["address"])
            pages.setdefault(path, squeezed_page(path))
            for quote in q["quotations"]:
                self.assertIn(squeeze(quote), pages[path], f"{q['key']}: {quote[:80]}")
            for word in q.get("notOnPage", []):
                self.assertIsNone(re.search(r"\b" + re.escape(word), plain(path), re.I), f"{q['key']}: {word!r} is on the page the atlas note says gives no such thing")
            for word in q.get("onPage", []):
                self.assertIn(word.lower(), plain(path).lower(), f"{q['key']}: {word!r} is not on the page the atlas note says gives it")

    def test_the_figure_of_the_two_hormuz_pipelines_carries_the_endnote_that_names_its_two_sources_when_the_page_is_on_the_machine(self):
        """The atlas note says that the EIA's page cites a Middle East Economic Survey article and Vortexa tanker tracking for the 4.7 million b/d of the
        two pipelines together: the superscript that follows that sentence on the saved page is the endnote the fixture names, and the endnote holds both."""
        note = next(q for q in self.entries if q["key"] == "hormuz.alt.0.0")
        sentence = next(q for q in self.entries if q["key"] == "hormuz.alt.0.1")
        self.assertEqual(sentence["endnote"], 9)
        self.assertEqual(note["onPage"], ["Middle East Economic Survey", "Vortexa"])
        self.assertIn("cites a Middle East Economic Survey article and Vortexa tanker tracking", note["sentence"])
        self.assertNotIn("its own", note["sentence"])
        path = saved_page(sentence["address"])
        if path is None:
            self.skipTest(saved_pages.message(saved_name(sentence["address"])))
        raw = re.sub(r"(?s)<(script|style)[^>]*>.*?</\1>", "", text(path))
        words = squeeze(sentence["quotations"][0]).replace("\u2019", "'")
        after = None
        for m in re.finditer(r"<sup>\s*(\d+)\s*</sup>", raw):
            before = squeeze(re.sub(r"<[^>]+>", "", raw[:m.start()]))
            if before.endswith(words):
                after = int(m.group(1))
                break
        self.assertEqual(after, sentence["endnote"], "the superscript that follows the sentence on the page")
        items = re.findall(r"(?s)<li>(.*?)</li>", raw[raw.index('<ol class="footnotes sup">'):])
        endnote = plain_text(items[sentence["endnote"] - 1])
        for word in note["onPage"]:
            self.assertIn(word, endnote, f"endnote {sentence['endnote']} of the page")

    def test_a_partial_set_of_saved_pages_fails_naming_the_missing_ones_and_none_skips(self):
        case = unittest.TestCase()
        with self.assertRaises(unittest.SkipTest):
            require_saved(case, {"a": None, "b": None})
        with self.assertRaises(AssertionError) as ctx:
            require_saved(case, {"https://x/a": "a.html", "https://x/b": None, "https://x/c": None})
        self.assertIn("2 of 3 saved pages are missing", str(ctx.exception))
        self.assertIn("https://x/b", str(ctx.exception))
        self.assertIn("https://x/c", str(ctx.exception))
        self.assertNotIn("https://x/a", str(ctx.exception))
        require_saved(case, {"a": "a.html", "b": "b.html"})
        require_saved(case, {})


class EveryPageNamedIsRegisteredAddressedAndDated(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries = load(LIMITS_FIXTURE)["quotations"]
        cls.registry = {s["id"]: s for s in load(REGISTRY)}
        cls.data = load(DATA)
        cls.spec = load(SPEC)

    def pages(self, chokepoints):
        for c in chokepoints:
            for i, p in enumerate(c.get("limitsSrc", [])):
                yield c["id"], f"limitsSrc[{i}]", p, "limits"
            for j, a in enumerate(c.get("alternatives", [])):
                for i, p in enumerate(a.get("src", [])):
                    yield c["id"], f"alternatives[{j}].src[{i}]", p, f"alt.{j}"

    def test_every_passage_with_limits_has_pages_and_no_passage_has_the_old_field(self):
        for chokepoints in (self.spec, self.data):
            for c in chokepoints:
                self.assertNotIn("limitsS", c, c["id"])
                if c.get("limits"):
                    self.assertTrue(c.get("limitsSrc"), f"{c['id']}: limits and no limitsSrc")
                else:
                    self.assertNotIn("limitsSrc", c, c["id"])

    def test_every_page_has_a_registry_id_an_address_and_exactly_one_date(self):
        n = 0
        for cid, where, p, _ in self.pages(self.data):
            n += 1
            self.assertIn(p["s"], self.registry, f"{cid} {where}")
            self.assertRegex(p["url"], r"^https://\S+$", f"{cid} {where}")
            self.assertEqual(sum(1 for f in DATE_FIELDS if p.get(f) is not None), 1, f"{cid} {where}: exactly one of y, published, updated, read")
            for f, rule in (("published", r"^\d{4}-\d{2}-\d{2}$"), ("updated", r"^\d{4}-\d{2}-\d{2}$"), ("read", r"^\d{4}-(0[1-9]|1[0-2])$")):
                if f in p:
                    self.assertRegex(p[f], rule, f"{cid} {where}")
                    if f != "read":
                        datetime.date.fromisoformat(p[f])
            if "y" in p:
                self.assertIsInstance(p["y"], int)
        self.assertGreater(n, 20)

    def test_the_pages_of_a_passage_are_the_pages_its_sentences_were_read_on_with_the_dates_recorded_there(self):
        for cid, where, p, kind in self.pages(self.spec):
            key = f"{cid}.{kind}."
            quoted = [q for q in self.entries if q["key"].startswith(key) and q["address"] == p["url"]]
            self.assertTrue(quoted, f"{cid} {where}: no sentence of its text is quoted from {p['url']}")
            for q in quoted:
                for f in DATE_FIELDS:
                    self.assertEqual(q.get(f), p.get(f), f"{cid} {where}: {f}")
        # and the other way round: a page quoted for a sentence is listed for it
        listed = {(cid, kind, p["url"]) for cid, _, p, kind in self.pages(self.spec)}
        for q in self.entries:
            cid, rest = q["key"].split(".", 1)
            kind = "limits" if rest.startswith("limits") else "alt." + rest.split(".")[1]
            self.assertIn((cid, kind, q["address"]), listed, f"{q['key']}: quoted from a page its box does not list")

    def test_the_built_file_carries_the_pages_of_the_specification_and_those_of_the_pipeline_layer(self):
        built = {c["id"]: c for c in self.data}
        for c in self.spec:
            b = built[c["id"]]
            self.assertEqual(b.get("limitsSrc"), c.get("limitsSrc"), c["id"])
            self.assertEqual(b.get("limits"), c.get("limits"), c["id"])
            for i, a in enumerate(c.get("alternatives", [])):
                src = b["alternatives"][i].get("src", [])
                for p in a.get("src", []):
                    self.assertIn(p, src, f"{c['id']} alternative {i}")
                if not a.get("pipelines"):
                    self.assertEqual(src, a.get("src", []), f"{c['id']} alternative {i}")

    def test_the_hormuz_alternative_shows_the_layers_capacities_and_the_eias_bypass_figure_each_with_its_definition_and_page(self):
        layer = {f["properties"]["id"]: f["properties"] for f in load(PIPELINES)["features"]}
        a = next(c for c in self.data if c["id"] == "hormuz")["alternatives"][0]
        note = a["note"]
        self.assertTrue(note.startswith("Stated capacities in the atlas's pipeline layer: "))
        for i in ("east-west-petroline", "adcop"):
            cap = layer[i]["capacity"]
            self.assertIn(f"{layer[i]['name']} {cap['v']:,} {cap['u']}", note)
            self.assertIn({"s": layer[i]["s"], "url": layer[i]["url"], "label": layer_label(layer[i]), "read": layer[i]["read"]}, a["src"])
        quoted = " ".join(q for e in self.entries if e["key"] == "hormuz.alt.0.1" for q in e["quotations"])
        self.assertIn("together could provide about 4.7 million b/d of capacity to bypass the strait", note)
        self.assertIn("4.7 million b/d", quoted)
        self.assertIn("EIA: ", note)
        self.assertIn(f"Wikipedia, read {layer['adcop']['read'][:4]})", note, "the layer's own reading year is in the note, said to be the year it was read")
        self.assertNotRegex(note, r"\(Wikipedia, 2026\)")  # a year that does not say it is the year of reading


class TheSummariesStandOnPages(unittest.TestCase):
    """The `summary` of a passage says only what a page says: every sentence is in fixtures/chokepoint_summaries_quotations.json with the passage of
    its page, word for word (the figures of the sentence must be in it), and the pages are printed under it (`summarySrc`). A summary that states
    only what the atlas's own data hold, that the passage is one of the 28 that IMF PortWatch counts, has none."""
    PORTWATCH = "One of the 28 passages counted by IMF PortWatch."
    # statements the earlier summaries made that no saved page holds (or that a saved page contradicts)
    CUT = ["volcanic", "Capesizes and VLCCs", "too deep for Malacca", "Preferred for Australian iron ore", "largest oil supply disruption on record",
           "daylight-only", "LNG carriers may not transit", "Primorsk", "Ust-Luga", "ultra-large vessels", "very high local traffic density",
           "has been recovering in 2026", "Saudi bypass crude", "shortest sea route", "notably from the Cape", "hazards limit size", "Traffic collapsed"]

    @classmethod
    def setUpClass(cls):
        cls.fx = load(SUMMARIES_FIXTURE)
        cls.entries = cls.fx["quotations"]
        cls.registry = {s["id"]: s for s in load(REGISTRY)}
        cls.spec = {c["id"]: c for c in load(SPEC)}
        cls.data = {c["id"]: c for c in load(DATA)}

    def sentences(self, cid):
        keys = {}
        for q in self.entries:
            if q["key"].startswith(f"{cid}.summary."):
                keys.setdefault(q["key"], q["sentence"])
        return [v for _, v in sorted(keys.items(), key=lambda kv: int(kv[0].rsplit(".", 1)[1]))]

    def test_the_fixture_says_what_it_is_and_each_entry_has_one_date_and_quotations_in_normal_spacing(self):
        self.assertTrue(self.fx["about"].startswith("Quotations of the sentences of the summaries of the chokepoint pages"))
        pairs = [(q["key"], q["address"]) for q in self.entries]
        self.assertEqual(len(pairs), len(set(pairs)), "one entry for a sentence and a page")
        for q in self.entries:
            self.assertEqual(sum(1 for f in DATE_FIELDS if f in q), 1, f"{q['key']}: exactly one date field")
            self.assertTrue(q["address"].startswith("https://"), q["key"])
            self.assertTrue(q["quotations"], q["key"])
            for quote in q["quotations"]:
                self.assertEqual(quote, squash(quote), f"{q['key']}: spacing is normalised")
            self.assertEqual(len({x["sentence"] for x in self.entries if x["key"] == q["key"]}), 1, f"{q['key']}: one sentence under a key")

    def test_every_summary_is_the_sentences_of_the_fixture_word_for_word_or_the_portwatch_sentence(self):
        quoted = 0
        for cid, c in self.spec.items():
            mine = self.sentences(cid)
            for where in (c, self.data[cid]):
                if mine:
                    quoted += 1
                    self.assertEqual(" ".join(mine), where["summary"], cid)
                else:
                    self.assertTrue(where["summary"].startswith(self.PORTWATCH), f"{cid}: a summary with no page must say only what the atlas's data hold")
                    self.assertNotIn("summarySrc", where, cid)
        self.assertGreater(quoted, 20)
        self.assertEqual(sorted({q["key"].split(".")[0] for q in self.entries}), sorted(cid for cid in self.spec if self.sentences(cid)))

    def test_the_number_of_passages_in_the_portwatch_sentence_is_the_number_that_have_a_counter(self):
        counted = sum(1 for c in self.spec.values() if c.get("portwatch"))
        self.assertEqual(self.PORTWATCH, f"One of the {counted} passages counted by IMF PortWatch.")
        for cid, c in self.spec.items():
            if c["summary"].startswith("One of the "):
                self.assertTrue(c.get("portwatch"), f"{cid}: said to be counted by PortWatch and has no counter")
                self.assertEqual(c["s"], "portwatch", cid)

    def test_every_figure_of_a_sentence_is_in_the_passages_quoted_for_it(self):
        for key in {q["key"] for q in self.entries}:
            quoted = " ".join(quote for q in self.entries if q["key"] == key for quote in q["quotations"])
            for f in figures(next(q["sentence"] for q in self.entries if q["key"] == key)):
                self.assertIn(f, quoted, f"{key}: the figure {f} is not in the quotations")

    def test_the_pages_of_a_summary_are_the_pages_its_sentences_were_read_on_with_the_dates_recorded_there(self):
        for path_name, passages in (("specification", self.spec), ("built file", self.data)):
            for cid, c in passages.items():
                quoted = {q["address"]: q for q in self.entries if q["key"].startswith(f"{cid}.summary.")}
                listed = {p["url"]: p for p in c.get("summarySrc", [])}
                self.assertEqual(sorted(listed), sorted(quoted), f"{path_name} {cid}: the pages listed and the pages quoted")
                for url, p in listed.items():
                    for f in DATE_FIELDS:
                        self.assertEqual(quoted[url].get(f), p.get(f), f"{path_name} {cid} {url}: {f}")
                    self.assertIn(p["s"], self.registry, cid)
                    self.assertTrue(p.get("label"), f"{cid}: a page of a summary is labelled with its article")

    def test_the_registry_entry_of_wikipedia_names_every_article_a_summary_rests_on(self):
        use = self.registry["wikipedia-vessel-classes"]["use"]
        for q in self.entries:
            if q["address"].startswith("https://en.wikipedia.org/wiki/"):
                title = q["address"].rsplit("/", 1)[1].replace("_", " ")
                self.assertIn(title, use, f"{q['key']}: {title} is not in the entry's list of articles")

    def test_no_summary_tells_the_visitor_what_to_do_or_keeps_a_statement_no_page_holds(self):
        verb = re.compile(r"(?:^|(?<=[.;:] ))(Check|See|Read|Use|Consult|Note|Ask|Look|Visit|Refer|Contact|Verify|Confirm)\b")
        for path in (SPEC, DATA):
            for c in load(path):
                self.assertIsNone(verb.search(c["summary"]), f"{c['id']}: an imperative addressed to the visitor")
                for words in self.CUT:
                    self.assertNotIn(words, c["summary"], c["id"])

    def test_the_quotations_are_on_the_saved_pages_when_the_pages_are_on_the_machine(self):
        """Run only where the pages are saved (see the header): none saved, skipped; some saved and some not, failed with the missing ones named."""
        require_saved(self, {a: saved_page(a) for a in sorted({q["address"] for q in self.entries})})
        pages = {}
        for q in self.entries:
            path = saved_page(q["address"])
            pages.setdefault(path, squeezed_page(path))
            for quote in q["quotations"]:
                self.assertIn(squeeze(quote), pages[path], f"{q['key']}: {quote[:80]}")


def records_of(records):
    """(name, sentence, address, passages) of every record of the two fixtures."""
    for q in records:
        yield q["key"], q["sentence"], q["address"], q["quotations"]


class NoSentenceCopiesItsPage(unittest.TestCase):
    """The rule of shared_text_runs.py for the passage pages: a sentence of a summary, of a limits text or of the note of an alternative shares no run of
    more than MAX_SHARED words with the passage quoted for it in the fixtures, nor, where the page is saved on the machine, with the saved page, whatever
    the page, unless its publisher lets its text be reused."""
    # sentences the corrected texts replace, as they were: each shares a long run with its quotation (the mutation of this test)
    COPIES = [
        ("The Strait of Hormuz provides the only sea passage from the Persian Gulf to the open ocean.",
         "It provides the only sea passage from the Persian Gulf to the open ocean"),
        ("The waters around Cape Horn are particularly hazardous, owing to strong winds, large waves, strong currents and icebergs.",
         "The waters around Cape Horn are particularly hazardous, owing to strong winds, large waves, strong currents and icebergs"),
        ("Its narrowness, shallowness and lack of accurate charting make it unsuitable for many modern, large ships, most of which use the Strait of Malacca instead.",
         "its narrowness, shallowness, and lack of accurate charting make it unsuitable for many modern, large ships, most of which use the Strait of Malacca instead."),
    ]

    @classmethod
    def setUpClass(cls):
        cls.records = [q for path in (SUMMARIES_FIXTURE, LIMITS_FIXTURE) for q in load(path)["quotations"]]
        cls.entries = [q for q in cls.records if q["address"].startswith("https://en.wikipedia.org/wiki/") and not q.get("atlasNote")]

    def test_the_fixtures_hold_wikipedia_sentences_to_check(self):
        self.assertGreater(len(self.entries), 30)
        self.assertEqual({q["key"].split(".")[0] for q in self.entries if ".summary." in q["key"]},
                         {"hormuz", "malacca", "singapore", "sunda", "lombok", "bab-el-mandeb", "dover", "cape-horn"})

    def test_no_sentence_shares_a_run_of_six_words_with_the_passage_quoted_for_it(self):
        self.assertEqual(copies(records_of(self.records)), [])

    def test_a_sentence_that_copies_its_quotation_is_found(self):
        for sentence, quotation in self.COPIES:
            self.assertGreater(longest_shared_run(sentence, quotation)[0], MAX_SHARED, sentence)
        # five words in common are allowed, six are not
        self.assertEqual(longest_shared_run("a b c d e f", "x a b c d e y")[0], 5)
        self.assertEqual(longest_shared_run("a b c d e f", "x a b c d e f y")[0], 6)
        # a name or a figure keeps its point and its comma, a hyphen separates the words
        self.assertEqual(run_words("A draught of 20.5 m, 300,000 dwt in the so-called post-Malaccamax world's"),
                         ["a", "draught", "of", "20.5", "m", "300,000", "dwt", "in", "the", "so", "called", "post", "malaccamax", "world's"])

    def test_a_sentence_that_copies_a_page_of_any_host_that_is_not_listed_is_found_by_its_key(self):
        """One record of each host of the two fixtures whose text may not be reused, its passage put in the place of its sentence."""
        by_host = {q["address"].split("/")[2]: q for q in self.records if not may_be_quoted(q["address"])}
        self.assertLessEqual({"en.wikipedia.org", "pancanal.com"}, set(by_host))
        for q in by_host.values():
            passage = max(q["quotations"], key=len)
            self.assertEqual([line.split(":")[0] for line in copies(records_of([dict(q, sentence=passage)]))], [q["key"]])

    def test_no_sentence_shares_a_run_of_six_words_with_the_saved_page_when_the_page_is_on_the_machine(self):
        """Run only where the pages are saved (see the header): none saved, skipped; some saved and some not, failed with the missing ones named."""
        records = [q for q in self.records if not may_be_quoted(q["address"])]
        require_saved(self, {a: saved_page(a) for a in sorted({q["address"] for q in records})})
        pages = {a: plain(saved_page(a)) for a in {q["address"] for q in records}}
        self.assertEqual(copies((q["key"], q["sentence"], q["address"], [pages[q["address"]]]) for q in records), [])


def wikipedia_articles_of_the_passages(passages):
    """The titles of the Wikipedia articles that the pages of the texts name (`summarySrc`, `limitsSrc`, the `src` of the alternatives), read from the label
    "Wikipedia, <title>" of the page reference; each label must be the title its address gives."""
    from urllib.parse import unquote
    pages = []
    for c in passages:
        pages += c.get("summarySrc", []) + c.get("limitsSrc", [])
        for a in c.get("alternatives", []):
            pages += a.get("src", [])
    titles = set()
    for p in pages:
        if p["url"].startswith("https://en.wikipedia.org/wiki/"):
            title = unquote(p["url"].rsplit("/", 1)[1]).replace("_", " ")
            assert p["label"] == f"Wikipedia, {title}", f"the label {p['label']!r} is not the article of {p['url']}"
            titles.add(title)
    return titles


NOTICE_BULLET = "- `data/freight/chokepoints.json`"


def the_wikipedia_bullet_of_the_notice(notice):
    """The articles the NOTICE bullet for `data/freight/chokepoints.json` lists, "(articles A, B and C)": the bullet is found by its text (it opens with the
    file's name and names `summarySrc`) and runs to the next bullet or blank line."""
    lines = notice.splitlines()
    for i, line in enumerate(lines):
        if line.startswith(NOTICE_BULLET) and "`summarySrc`" in " ".join(lines[i:i + 3]):
            end = i + 1
            while end < len(lines) and lines[end].strip() and not lines[end].startswith("- "):
                end += 1
            bullet = " ".join(l.strip() for l in lines[i:end])
            break
    else:
        raise AssertionError("NOTICE.md has no bullet that lists the Wikipedia articles of data/freight/chokepoints.json")
    listed = re.search(r"\(articles ([^()]+)\)", bullet)
    assert listed, "the bullet of data/freight/chokepoints.json lists no '(articles ...)'"
    return {t.strip() for t in re.split(r",\s*|\s+and\s+", listed.group(1)) if t.strip()}


class TheNoticeListsTheWikipediaArticlesOfThePassages(unittest.TestCase):
    """What NOTICE.md says that the passage file adapts from Wikipedia is the set of articles its pages name: an article a page names and the bullet omits
    is an attribution missing, an article the bullet lists and no page names is a stale entry."""
    @classmethod
    def setUpClass(cls):
        cls.notice = text(os.path.join(ROOT, "NOTICE.md"))
        cls.named = wikipedia_articles_of_the_passages(load(DATA))

    def test_the_built_file_names_every_article_of_the_specification_and_those_of_the_pipeline_layer(self):
        # the built file is what the site publishes: the pages of the two oil pipelines are added to it by the builder, from the pipeline layer
        self.assertEqual(self.named - wikipedia_articles_of_the_passages(load(SPEC)), {"East–West Crude Oil Pipeline", "Habshan–Fujairah oil pipeline"})
        self.assertGreater(len(self.named), 10)

    def test_every_article_a_page_names_is_in_the_bullet_of_the_notice(self):
        listed = the_wikipedia_bullet_of_the_notice(self.notice)
        self.assertEqual(sorted(self.named - listed), [], "named by a page of the data and missing from NOTICE.md")

    def test_every_article_the_bullet_lists_is_named_by_a_page(self):
        listed = the_wikipedia_bullet_of_the_notice(self.notice)
        self.assertEqual(sorted(listed - self.named), [], "listed in NOTICE.md and named by no page of the data (a stale entry)")

    def test_an_article_removed_from_a_copy_of_the_notice_or_added_to_it_is_found(self):
        # the copy is changed inside the bullet only: some titles are listed in other bullets too
        head, bullet_and_rest = self.notice.split(NOTICE_BULLET, 1)
        self.assertEqual(the_wikipedia_bullet_of_the_notice(self.notice) ^ self.named, set())
        for title in ("Singapore Strait", "Cape Horn", "Suezmax", "Bab-el-Mandeb", "Strait of Hormuz"):
            self.assertIn(f"{title}, ", bullet_and_rest)
            without = head + NOTICE_BULLET + bullet_and_rest.replace(f"{title}, ", "", 1)
            self.assertEqual(self.named - the_wikipedia_bullet_of_the_notice(without), {title}, title)
        extra = head + NOTICE_BULLET + bullet_and_rest.replace("Suezmax, Sunda Strait)", "Suezmax, Sunda Strait, Strait of Gibraltar)", 1)
        self.assertEqual(the_wikipedia_bullet_of_the_notice(extra) - self.named, {"Strait of Gibraltar"})
        with self.assertRaises(AssertionError):
            the_wikipedia_bullet_of_the_notice(head + bullet_and_rest)  # the bullet's opening text is gone: no bullet is found
        self.assertEqual(wikipedia_articles_of_the_passages([{"summarySrc": [{"url": "https://en.wikipedia.org/wiki/Strait_of_Gibraltar", "label": "Wikipedia, Strait of Gibraltar"}]}]),
                         {"Strait of Gibraltar"})
        with self.assertRaises(AssertionError):
            wikipedia_articles_of_the_passages([{"summarySrc": [{"url": "https://en.wikipedia.org/wiki/Strait_of_Gibraltar", "label": "Wikipedia, Gibraltar"}]}])


class TheEiaPageDateIsWrittenOnce(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = {s["id"]: s for s in load(REGISTRY)}
        cls.data = load(DATA)

    def test_every_updated_date_of_the_eia_page_is_the_registrys_page_date_and_the_watchers_known_date(self):
        entry = self.registry["eia-chokepoints"]
        known = next(w for w in load(WATCH) if w["id"] == "eia-chokepoints")["known"]
        d = datetime.date.fromisoformat(entry["pageUpdated"])
        self.assertEqual(known, f"{d.strftime('%B')} {d.day}, {d.year}")
        self.assertIn(f"last updated {long_date(entry['pageUpdated'])}", entry["update"])
        seen = 0
        for c in self.data:
            pages = list(c.get("limitsSrc", [])) + [p for a in c.get("alternatives", []) for p in a.get("src", [])]
            for p in pages:
                if p["s"] == "eia-chokepoints":
                    seen += 1
                    self.assertEqual(p["updated"], entry["pageUpdated"], f"{c['id']}: {p['url']}")
                    self.assertEqual(p["url"], entry["url"], c["id"])
        self.assertGreater(seen, 5)
        for q in load(LIMITS_FIXTURE)["quotations"]:
            if q["address"] == entry["url"]:
                self.assertEqual(q["updated"], entry["pageUpdated"], q["key"])

    def test_the_registry_copies_of_the_two_entries_say_the_same_in_all_three_files(self):
        for entry_id in ("eia-chokepoints", "sca-rules"):
            # `cite` is built by the registry's writer from recorded facts (pipeline/common/cite.py), not copied into the fragments
            main = {k: v for k, v in self.registry[entry_id].items() if k != "cite"}
            for path in (SOURCES_FILE, SOURCES_FREIGHT):
                copies = [s for s in load(path) if s["id"] == entry_id]
                if copies:
                    self.assertEqual(copies[0], main, f"{os.path.basename(path)}: {entry_id}")
        self.assertIn("eia-chokepoints", [s["id"] for s in load(SOURCES_FILE)])
        self.assertIn("sca-rules", [s["id"] for s in load(SOURCES_FREIGHT)])

    def test_the_entry_of_the_2014_article_is_named_for_the_article_it_links_and_says_where_the_wetted_section_is(self):
        e = self.registry["sca-rules"]
        quotations = load(LIMITS_FIXTURE)["quotations"]
        article = next(q for q in quotations if q["address"] == e["url"])
        self.assertTrue(e["name"].startswith("EIA, Today in Energy: Panama Canal expansion will allow transit of larger ships with greater volumes"))
        self.assertTrue(e["name"].endswith(long_date(article["published"])))
        self.assertEqual(e["publisher"], "U.S. Energy Information Administration")
        # the entry is an article of the EIA: its licence text is the EIA's own sentence on its publications (test_vessel_classes.py quotes it against the page)
        self.assertIn('"U.S. government publications are in the public domain and are not subject to copyright protection.', e["licence"])
        self.assertIn("https://www.eia.gov/about/copyrights_reuse.php, read on 25 November 2026", e["licence"])
        self.assertNotIn("No licence stated", e["licence"])
        quoted = " ".join(q for x in quotations if x["key"].startswith("suez.limits") for q in x["quotations"])
        for f in figures(e["use"]):
            if f != "2026":
                self.assertIn(f.replace(",", ""), quoted.replace(",", ""), f"the figure {f} of the entry's use is not in a quotation about Suez")
        self.assertIn("Wikipedia's Suezmax article (read November 2026)", e["use"])
        self.assertNotIn("Suez Canal Authority", e["name"] + e["use"])
        suez_pages = [p for c in self.data if c["id"] == "suez" for p in c["limitsSrc"]]
        self.assertEqual([p["s"] for p in suez_pages].count("sca-rules"), 1)
        self.assertEqual(next(p for p in suez_pages if p["s"] == "sca-rules")["published"], article["published"])

    def test_panama_limits_no_longer_cite_the_authoritys_fiscal_year_statistics(self):
        panama = next(c for c in self.data if c["id"] == "panama")
        self.assertNotIn("pca-stats", [p["s"] for p in panama["limitsSrc"]])
        self.assertEqual(panama["s"], "pca-stats")  # the traffic reference of the page keeps its source: it is not a limit


if __name__ == "__main__":
    unittest.main()
