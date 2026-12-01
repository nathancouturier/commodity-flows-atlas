"""The sources of the chokepoint flows (data/freight/chokepoints.json, `shares`): the five rows that cite the EIA's own table equal the cells of
its cache (pipeline/cache/eia_steo_security.json, written by pipeline/freight/read_eia_security.py), no note names a third party the figure was
read through, the registry entry that replaces the news article is tied to the pages quoted in it, the sentences of the two events that quote the
table agree with the cache, and the documents say where the figures come from. The numbers are typed nowhere: the cache is the only place they stand.

The sentences quoted from the EIA's pages are kept, with their address and the day they were read, in fixtures/eia_steo_security_quotations.json;
when the pages saved on 25 November 2026 are on the machine they are compared with them (and the comparison is skipped otherwise).

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_chokepoints_sources.py"
"""
import datetime
import html
import json
import os
import re
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CACHE = os.path.join(ROOT, "pipeline", "cache", "eia_steo_security.json")
FIXTURE = os.path.join(ROOT, "pipeline", "tests", "fixtures", "eia_steo_security_quotations.json")
REGISTRY = os.path.join(ROOT, "data", "sources.json")
SOURCES_FILE = os.path.join(ROOT, "pipeline", "freight", "sources_chokepoints.json")
SPEC = os.path.join(ROOT, "pipeline", "freight", "chokepoints.json")
DATA = os.path.join(ROOT, "data", "freight", "chokepoints.json")
EVENTS = os.path.join(ROOT, "data", "freight", "events.json")
VALIDATOR = os.path.join(ROOT, "web", "scripts", "validate-freight.mjs")
SAVED = "/tmp/claude-0/audit/work/7A/C111/dl"
ID = "eia-steo-security"
READ = "read 25 November 2026"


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


class TheRowsEqualTheCache(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cache = load(CACHE)
        cls.spec = [(cid, i, s) for cid, i, s in shares(SPEC) if "from" in s]
        cls.data = [(cid, i, s) for cid, i, s in shares(DATA) if s["f"]["s"] == ID]

    def cell(self, frm):
        t = self.cache["tables"][frm["table"]]
        return t["rows"][frm["row"]][t["quarters"].index(frm["quarter"])], t.get("rowUnits", {}).get(frm["row"], t["u"])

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

    def test_no_published_row_keeps_the_specification(self):
        for cid, i, s in shares(DATA):
            self.assertNotIn("from", s, cid)
            self.assertNotIn("note", s, cid)

    def test_the_table_is_the_one_the_note_names_and_the_quarter_is_one_of_its_quarters(self):
        for cid, i, spec in self.spec:
            self.assertIn(spec["from"]["quarter"], self.cache["tables"][spec["from"]["table"]]["quarters"], cid)
            self.assertIn(spec["from"]["row"], self.cache["tables"][spec["from"]["table"]]["rows"], cid)

    def test_the_suez_row_says_it_is_the_canal_and_the_pipeline_together(self):
        suez = [r for cid, _, r in self.data if cid == "suez"]
        self.assertTrue(suez)
        for r in suez:
            self.assertIn("Suez Canal and SUMED pipeline", r["f"]["n"])

    def test_the_hormuz_rows_of_2026_carry_the_pages_caution_word_for_word_and_the_pre_war_row_the_date_of_the_event(self):
        quotes = {q["key"]: q["quotation"] for q in load(FIXTURE)["quotations"]}
        hormuz = {r["f"]["y"]: r["f"] for cid, _, r in self.data if cid == "hormuz"}
        self.assertEqual(sorted(hormuz), ["2Q26", "4Q25"])
        self.assertIn(f'"{quotes["page-hormuz-revised"]}"', hormuz["2Q26"]["n"])
        war = next(e for e in load(EVENTS) if e["id"] == "iran-war-hormuz-2026")
        self.assertIn(f"before the strikes of {long_date(war['date'])}", hormuz["4Q25"]["n"])
        self.assertNotIn("revised", hormuz["4Q25"]["n"], "the caution is about the 2026 volumes")

    def test_the_rows_that_the_decision_leaves_out_are_not_added(self):
        for cid, _, spec in self.spec:
            self.assertNotEqual(spec["from"]["quarter"], "3Q26", cid)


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
            if q["key"] == "page-hormuz-revised":
                continue  # it belongs to the note of the row, tested with the rows
            self.assertIn(f'"{q["quotation"]}"', licence, q["key"])
        self.assertIn(self.fixture["quotations"][0]["address"], licence)
        self.assertIn("https://www.eia.gov/about/copyrights_reuse.php", licence)
        self.assertIn(READ[len("read "):], licence)
        self.assertIn(f"Read on {READ[len('read '):]}", licence)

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
        files = {"https://www.eia.gov/outlooks/steo/report/energysecurity/article.php": "eia_energysecurity.html",
                 "https://www.eia.gov/about/copyrights_reuse.php": "eia_copyright.html"}
        for name in files.values():
            if not os.path.exists(os.path.join(SAVED, name)):
                self.skipTest(f"the page saved on 25 November 2026 ({name}) is not on this machine")
        pages = {addr: plain(os.path.join(SAVED, name)) for addr, name in files.items()}
        for q in self.fixture["quotations"]:
            self.assertIn(q["quotation"], pages[q["address"]], q["key"])


class TheEventsAgreeWithTheCache(unittest.TestCase):
    """The impact sentences of two events quote the table. They are found after fixed phrases; a reworded sentence fails here, so that it is read again."""

    @classmethod
    def setUpClass(cls):
        cls.cache = load(CACHE)
        cls.events = {e["id"]: e for e in load(EVENTS)}

    def cell(self, table, row, quarter):
        t = self.cache["tables"][table]
        return t["rows"][row][t["quarters"].index(quarter)]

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
        self.assertEqual(self.cell("4", "Total oil flows through the Strait of Hormuz", "2Q26"), oil[1])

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

    def test_notice_quotes_the_acknowledgment_whole_with_its_address_and_the_day_read_and_lists_the_table(self):
        n = squash(text(os.path.join(ROOT, "NOTICE.md")))
        self.assertIn(f'"{self.fixture["reuse-acknowledgment"]}"', n)
        self.assertIn("https://www.eia.gov/about/copyrights_reuse.php, read 25 November 2026", n)
        self.assertIn("Data to", n)
        self.assertIn("Last successful update", n)
        self.assertIn(f"the supplement of {self.date}", n)
        self.assertIn("Vortexa tanker tracking and Panama Canal Authority data", n)
        self.assertIn("not vessel positions", n)
        self.assertIn("eia-steo-security", n)

    def test_the_updating_guide_and_the_watcher_header_name_the_page_and_the_script(self):
        u = squash(text(os.path.join(ROOT, "docs", "UPDATING.md")))
        for needle in ("EIA Global Energy Security Data page", ".venv/bin/python -I pipeline/freight/read_eia_security.py", "robots file",
                       "build_freight.py", "--from-file PAGE.html --read YYYY-MM", "nothing is scheduled"):
            self.assertIn(needle, u)
        self.assertIn("EIA Global Energy Security Data page", squash(text(os.path.join(ROOT, ".github", "workflows", "watch-releases.yml"))))


if __name__ == "__main__":
    unittest.main()
