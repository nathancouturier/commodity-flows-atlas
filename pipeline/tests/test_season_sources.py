"""The registry entries of the season items (today: `usda-fgis`, the Federal Grain Inspection Service's yearly files of export grain inspections), tied to the
sentences they quote: data/sources.json, its mirror pipeline/freight/sources_season.json, NOTICE.md and DATA_SOURCES.md.

The sentences, the addresses and the days the pages were read are typed once, in pipeline/tests/fixtures/season_sources_quotations.json; this file compares
every text with them. Where a saved copy of a page is on the machine, the fixture is compared with the page too (skipped elsewhere: the copies are not on
GitHub). Each later item of the season adds its pages to the fixture and its entries to the list SEASON_IDS below.

How the licence rule is read: web/src/lib/licence.ts is a TypeScript file with no import, which node loads as it is (the web tests do the same); `licence_of()`
runs it with node and asks licenceAllows() and licenceShort() about the registry's text. Without node the two tests that use it are skipped, and the pattern
list is read from the source in another test.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_season_sources.py"
"""
import csv
import json
import os
import re
import shutil
import subprocess
import sys
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "common"))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "tests"))

import sources_table  # noqa: E402
import saved_pages  # noqa: E402

SEASON_IDS = ["usda-fgis"]
ENDING = "(terms to be confirmed)"
# what no page read says: none of these may be in a text of the entry (the quoted sentence of the AMS page, which says "public information", is taken out first)
FORBIDDEN = re.compile(r"public domain|\bdecided\b|\baccepted\b|free to reuse|\bopen\b|public information", re.I)
WORDS_FOR_COUNTS = re.compile(r"\b(exports|shipments?|shipped|sales|sold|loaded)\b", re.I)
NEW_FILES = (
    "pipeline/season/__init__.py", "pipeline/season/fgis.py", "pipeline/season/pace.py", "pipeline/freight/sources_season.json",
    "pipeline/cache/fgis_weekly.csv", "pipeline/cache/fgis_monthly.csv", "pipeline/cache/fgis_meta.json",
    "data/commodities/pace/wheat.json", "data/commodities/pace/corn.json", "data/commodities/pace/soybeans.json", "data/commodities/pace/sorghum.json",
    "pipeline/tests/fixtures/fgis_listing.html", "pipeline/tests/fixtures/fgis_sample.csv", "pipeline/tests/fixtures/season_sources_quotations.json",
    "pipeline/tests/test_season_fgis.py", "pipeline/tests/test_pace_files.py", "pipeline/tests/test_season_sources.py",
)
ADDRESS_OF_A_PERSON = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as fh:
        return fh.read()


def flat(text):
    return " ".join(text.split())


def load(*parts):
    return json.loads(read(*parts))


REGISTRY = {s["id"]: s for s in load("data", "sources.json")}
MIRROR = {s["id"]: s for s in load("pipeline", "freight", "sources_season.json")}
PAGES = load("pipeline", "tests", "fixtures", "season_sources_quotations.json")["pages"]
ENTRY = REGISTRY["usda-fgis"]
AMS = PAGES["ams_privacy"]
LISTING = PAGES["fgis_listing"]
ROBOTS = PAGES["fgis_robots"]
BYLINE = PAGES["fgis_byline"]["text"]
QUOTED = " ".join(AMS["sentences"])


def licence_of(text):
    """(licenceAllows(text), licenceShort(text)) as the site's own rule gives them, by node; None without node."""
    node = shutil.which("node")
    if not node:
        return None
    program = (
        "import { licenceAllows, licenceShort } from %s;"
        "const t = JSON.parse(process.env.TEXT);"
        "console.log(JSON.stringify([licenceAllows(t), licenceShort(t)]));"
    ) % json.dumps("file://" + os.path.join(ROOT, "web", "src", "lib", "licence.ts"))
    r = subprocess.run([node, "--input-type=module", "-e", program], capture_output=True, text=True, env=dict(os.environ, TEXT=json.dumps(text)), timeout=60)
    if r.returncode != 0:
        raise AssertionError("node could not read licence.ts: " + r.stderr[-500:])
    return json.loads(r.stdout)


def problems_of_text(text):
    """What is wrong with the licence text of the entry `usda-fgis`: an empty list when it is what the sources say."""
    out = []
    if not text.rstrip().endswith(ENDING):
        out.append("the text does not end with " + ENDING)
    if "\"%s\"" % QUOTED not in text:
        out.append("the sentences of the AMS page are not quoted word for word")
    for needle in (AMS["address"], ROBOTS["address"], LISTING["address"], "read on 1 December 2026", "no page read confirms", BYLINE):
        if needle not in text:
            out.append("missing: " + needle)
    if FORBIDDEN.search(text.replace(QUOTED, "")):
        out.append("a word that no page read says: " + FORBIDDEN.search(text.replace(QUOTED, "")).group(0))
    return out


class Fixture(unittest.TestCase):
    def test_the_fixture_gives_the_address_the_day_and_the_saved_copy_of_each_page(self):
        self.assertEqual(AMS["address"], "https://www.ams.usda.gov/about-ams/privacy")
        self.assertEqual(AMS["read"], "2026-12-01")
        self.assertEqual(len(AMS["sentences"]), 2)
        self.assertEqual(LISTING["address"], "https://fgisonline.ams.usda.gov/ExportGrainReport/")
        self.assertEqual(ROBOTS["answer"], 404)
        self.assertTrue(ROBOTS["address"].startswith("https://fgisonline.ams.usda.gov/"))
        for page in (AMS, LISTING):
            self.assertTrue(page["saved"])

    def test_the_fixture_is_what_the_saved_pages_say(self):
        found = False
        for page in (AMS, LISTING):
            # a path under raw/ is in the tree; a bare file name is a copy saved outside the repository (saved_pages.py)
            path = os.path.join(ROOT, page["saved"]) if page["saved"].startswith("raw/") else saved_pages.find(page["saved"])
            if not path or not os.path.exists(path):
                continue
            found = True
            with open(path, encoding="utf-8", errors="replace") as fh:
                text = flat(re.sub(r"<[^>]+>|&nbsp;", " ", fh.read()))
            for s in page.get("sentences", []):
                self.assertIn(s, text)
            for c in page.get("carriers", []):
                self.assertIn(c, text)
        if not found:
            self.skipTest("no saved page is on this machine: " + saved_pages.message(AMS["saved"]) + "; or " + LISTING["saved"] + " in the tree")


class Registry(unittest.TestCase):
    def test_the_entry_is_in_the_registry_with_the_fields_of_an_entry_and_no_key(self):
        for field in ("id", "name", "publisher", "url", "licence", "update", "access", "use"):
            self.assertTrue(str(ENTRY.get(field) or "").strip(), field)
        self.assertEqual(ENTRY["url"], LISTING["address"])
        self.assertEqual(ENTRY["publisher"], "USDA Agricultural Marketing Service")
        self.assertNotIn("key", ENTRY)

    def test_the_licence_quotes_the_sentences_with_the_address_and_the_day_read(self):
        text = ENTRY["licence"]
        self.assertIn('"%s"' % QUOTED, text)
        self.assertIn(AMS["address"], text)
        self.assertIn("read on 1 December 2026", text)
        self.assertIn(LISTING["address"], text)
        self.assertIn(ROBOTS["address"], text)
        self.assertIn("answered 404", text)
        self.assertIn("states no terms of use", text)
        self.assertIn(BYLINE, text)

    def test_the_licence_says_the_reading_is_the_atlas_s_and_no_page_confirms_it(self):
        text = flat(ENTRY["licence"])
        self.assertIn("the atlas reads it as covering this publication, on a host of the AMS domain, and no page read confirms that reading", text)
        self.assertIn("the same sentence is not read as covering the AgTransport datasets (see usda-ams)", text)
        self.assertIn("never a row, a destination, a port or a file", text)

    def test_the_licence_ends_with_the_mark_of_terms_not_confirmed(self):
        self.assertEqual(problems_of_text(ENTRY["licence"]), [])
        self.assertTrue(ENTRY["licence"].rstrip().endswith(ENDING))

    def test_no_text_of_the_entry_holds_a_word_that_no_page_read_says(self):
        for field in ("name", "publisher", "update", "access", "use"):
            self.assertIsNone(FORBIDDEN.search(str(ENTRY[field])), field)
        self.assertIsNone(FORBIDDEN.search(ENTRY["licence"].replace(QUOTED, "")))
        self.assertIn("public information", ENTRY["licence"])  # the one place the words occur is the quoted sentence

    def test_the_counts_are_never_called_exports_shipments_or_sales_in_the_texts_of_the_entry(self):
        for field in ("name", "access", "use", "update", "licence"):
            self.assertIsNone(WORDS_FOR_COUNTS.search(str(ENTRY[field])), field)
        self.assertIn("inspections", ENTRY["use"])

    def test_the_entry_names_the_script_the_cache_and_the_condition_of_a_download(self):
        self.assertIn("pipeline/season/fgis.py", ENTRY["access"])
        self.assertIn("pipeline/cache/fgis_weekly.csv", ENTRY["access"])
        self.assertIn("only when its 'last updated' text changed", ENTRY["access"])
        # the listing page states no day of rewriting: the registry gives the rhythm (weekly) and what the page does give, never a weekday as a fact of the publisher.
        # No test ties a text to the weekday of the dates of the cache: the weekly job rewrites that cache, and a file rewritten on a Tuesday must not stop a deployment.
        self.assertEqual(ENTRY["update"], "weekly (the listing gives each year's last update; the page states no day of the week)")
        self.assertNotIn("change on Mondays", ENTRY["update"])
        self.assertNotRegex(ENTRY["update"], r"(?i)\b(?:Mondays?|Tuesdays?|Wednesdays?|Thursdays?|Fridays?|Saturdays?|Sundays?)\b")


class Mirror(unittest.TestCase):
    def test_the_two_registry_files_hold_identical_objects_for_the_ids_of_the_items(self):
        for source_id in SEASON_IDS:
            self.assertIn(source_id, MIRROR)
            self.assertIn(source_id, REGISTRY)
            self.assertEqual(MIRROR[source_id], REGISTRY[source_id], source_id)
            self.assertEqual(list(MIRROR[source_id]), list(REGISTRY[source_id]), "the same keys in the same order")

    def test_the_mirror_file_holds_only_the_ids_of_the_items_and_is_written_like_the_other_mirrors(self):
        self.assertEqual(sorted(MIRROR), sorted(SEASON_IDS))
        text = read("pipeline", "freight", "sources_season.json")
        self.assertEqual(text, json.dumps(json.loads(text), indent=1, ensure_ascii=False))
        other = read("pipeline", "freight", "sources_freight.json")
        self.assertEqual(other, json.dumps(json.loads(other), indent=1, ensure_ascii=False))

    def test_the_entry_comes_after_the_entry_of_the_other_publication_of_the_same_service(self):
        ids = list(REGISTRY)
        self.assertGreater(ids.index("usda-fgis"), ids.index("usda-ams"))
        self.assertEqual(len(ids), len(set(ids)))


class Licence(unittest.TestCase):
    def test_the_site_reads_the_text_as_no_permission(self):
        got = licence_of(ENTRY["licence"])
        if got is None:
            self.skipTest("node is not on this machine")
        self.assertIs(got[0], False)

    def test_the_mark_is_what_makes_it_so_and_the_rule_lists_the_mark(self):
        source = read("web", "src", "lib", "licence.ts")
        self.assertIn("/terms to be confirmed/i", source)
        got = licence_of(ENTRY["licence"])
        if got is None:
            self.skipTest("node is not on this machine")
        # whatever a text holds, the mark makes it no permission
        self.assertIs(licence_of(ENTRY["licence"] + " " + "CC BY 4.0")[0], False)

    def test_the_registry_script_of_the_site_does_not_list_the_source_among_the_allowed(self):
        self.assertNotIn("usda-fgis", read("web", "scripts", "licence.test.mjs").split("allowed")[1].split("]")[0])


class Mutation(unittest.TestCase):
    def test_the_text_without_the_mark_is_refused(self):
        text = ENTRY["licence"]
        bare = text.rstrip()[: -len(ENDING)].rstrip()
        self.assertNotEqual(problems_of_text(bare), [])
        self.assertIn("the text does not end with " + ENDING, problems_of_text(bare))

    def test_a_text_that_calls_the_data_free_to_reuse_open_or_public_domain_is_refused(self):
        for word in ("The data are free to reuse.", "It is open data.", "It is in the public domain.", "The owner decided to show it.", "The owner accepted it."):
            text = ENTRY["licence"][: -len(ENDING)].rstrip() + " " + word + " " + ENDING
            self.assertNotEqual(problems_of_text(text), [], word)

    def test_a_text_without_the_quoted_sentences_is_refused(self):
        text = ENTRY["licence"].replace(AMS["sentences"][1], "Credits are welcome.")
        self.assertIn("the sentences of the AMS page are not quoted word for word", problems_of_text(text))


class Notice(unittest.TestCase):
    def paragraph(self):
        notice = flat(read("NOTICE.md"))
        i = notice.index("- **USDA Agricultural Marketing Service, Federal Grain Inspection Service, Export Grain Inspections**")
        return notice[i:notice.index("The use of data from the U.S. Bureau of Labor Statistics", i)]

    def test_the_paragraph_quotes_the_sentences_with_the_address_and_the_day_read(self):
        p = self.paragraph()
        self.assertIn('"%s"' % QUOTED, p)
        self.assertIn(AMS["address"], p)
        self.assertIn(LISTING["address"], p)
        self.assertIn("read on 1 December 2026", p)
        self.assertIn(BYLINE, p)
        self.assertIn("source id `usda-fgis`", p)

    def test_the_paragraph_says_what_the_atlas_adds_up_what_it_keeps_and_what_it_reads_into_the_sentence(self):
        p = self.paragraph()
        self.assertIn('the column "Metric Ton"', p)
        self.assertIn("only those sums", p)
        self.assertIn("never a row of a file, a destination, a port or a carrier", p)
        self.assertIn("the atlas reads it as covering this publication on a host of the AMS domain, a reading that no page confirms", p)
        self.assertIn("No decision of the owner names this source", p)
        self.assertIn("not sales and not customs exports", p)
        self.assertTrue(p.rstrip().endswith(ENDING + "."))
        self.assertIsNone(FORBIDDEN.search(p.replace(QUOTED, "")), FORBIDDEN.search(p.replace(QUOTED, "")))

    def test_the_paragraph_names_the_rows_of_the_files_that_the_tests_keep(self):
        """The paragraph says that the files stay outside the repository: the cut that the tests read is named with its size."""
        p = self.paragraph()
        with open(os.path.join(ROOT, "pipeline", "tests", "fixtures", "fgis_sample.csv"), encoding="utf-8", newline="") as f:
            rows = list(csv.reader(f))
        words = {11: "eleven"}
        self.assertIn(len(rows[0]), words, "the count of columns changed: write the new word here and in NOTICE.md")
        self.assertIn("except for what the tests read", p)
        self.assertIn("`pipeline/tests/fixtures/fgis_listing.html`", p)
        self.assertIn("%d rows of the files of 2025 and 2026, cut to %s columns (`pipeline/tests/fixtures/fgis_sample.csv`" % (len(rows) - 1, words[len(rows[0])]), p)
        # a file is named for the calendar year of the certificate's date, not for the year of the week's Thursday
        self.assertEqual(sorted({r[rows[0].index("Cert Date")][:4] for r in rows[1:]}), ["2025", "2026"])
        self.assertIn("no destination and no port", p)
        self.assertEqual([c for c in rows[0] if re.search(r"dest|port|country|city", c, re.I)], [])
        self.assertIn("no page serves them", p)
        served = []
        for base, _dirs, files in list(os.walk(os.path.join(ROOT, "data"))) + list(os.walk(os.path.join(ROOT, "web", "public"))):
            served += [n for n in files if n.startswith("fgis_sample") or n.startswith("fgis_listing")]
        self.assertEqual(served, [])
        methodology = flat(read("METHODOLOGY.md"))
        self.assertIn("apart from a cut that the tests read (`pipeline/tests/fixtures/fgis_sample.csv`: %d rows of the files of 2025 and 2026, %s columns of each, "
                      "with no destination and no port)" % (len(rows) - 1, words[len(rows[0])]), methodology)
        # the registry says the same of what is kept: the sums of the two caches for the pages, the rows of the fixture for the tests
        self.assertIn("pipeline/cache/fgis_monthly.csv", ENTRY["access"])
        self.assertIn("%d rows of them for the tests (pipeline/tests/fixtures/fgis_sample.csv)" % (len(rows) - 1), ENTRY["access"])

    def test_the_maintenance_guide_says_what_the_tests_keep_of_the_files_and_names_the_tests_that_read_it(self):
        """docs/UPDATING.md: the first load keeps the files outside the repository apart from the two cuts, and the bullet on the cuts names their readers."""
        guide = read("docs", "UPDATING.md")
        part = guide[guide.index("### US export inspections"):guide.index("### Latest months of trade: the monthly customs step")]
        first_load = flat(part[part.index("**The first load, by hand.**"):part.index("**If the host changes its files.**")])
        self.assertNotIn("outside the repository. The first run", first_load)
        for name in ("fgis_listing.html", "fgis_sample.csv"):
            self.assertIn(name, first_load)
        bullet = part[part.index("- `pipeline/tests/fixtures/fgis_listing.html`"):]
        bullet = flat(bullet[:bullet.index("\n\n")])
        # a reader opens one of the two files (its name is an argument of its own, not part of a listed path) or imports from the test that does
        opens = re.compile(r"""["']fgis_(listing\.html|sample\.csv)["']|^from test_season_fgis import|^import test_season_fgis""", re.M)
        folder = os.path.join(ROOT, "pipeline", "tests")
        readers = sorted(n for n in os.listdir(folder) if n.startswith("test_") and n.endswith(".py") and opens.search(read("pipeline", "tests", n)))
        self.assertGreaterEqual(len(readers), 2)
        self.assertEqual(sorted(set(re.findall(r"test_\w+\.py", bullet.split("The count of rows")[0]))), readers)

    def test_the_question_of_the_host_is_among_the_questions_still_open(self):
        text = flat(read("NOTICE.md"))
        i = text.index("Questions of terms still open")
        self.assertIn("registry entry `usda-fgis`", text[i:])
        self.assertIn("the atlas shows weekly totals by grain only, offers no file of them and prints none on a static page", text[i:])

    def test_the_paragraph_is_in_the_third_party_datasets_after_the_search_route_library(self):
        notice = flat(read("NOTICE.md"))
        self.assertLess(notice.index("eurostat-searoute"), notice.index("- **USDA Agricultural Marketing Service, Federal Grain Inspection Service"))
        self.assertLess(notice.index("- **USDA Agricultural Marketing Service, Federal Grain Inspection Service"), notice.index("The use of data from the U.S. Bureau of Labor Statistics"))


class DataSources(unittest.TestCase):
    def test_the_table_carries_the_row_and_is_what_the_generator_writes(self):
        doc = read("DATA_SOURCES.md")
        rows = [line for line in doc.splitlines() if line.startswith("| `usda-fgis` |")]
        self.assertEqual(len(rows), 1)
        self.assertIn("Federal Grain Inspection Service", rows[0])
        self.assertEqual(doc[doc.index(sources_table.START):doc.index(sources_table.END) + len(sources_table.END)], sources_table.render(list(REGISTRY.values())))
        r = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "pipeline", "common", "sources_table.py"), "--check"], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


class NoAddress(unittest.TestCase):
    def test_no_new_file_holds_an_address_of_the_publisher_s_domain_or_any_address(self):
        needle = "@" + "usda.gov"
        for rel in NEW_FILES + ("data/sources.json", "NOTICE.md", "DATA_SOURCES.md"):
            path = os.path.join(ROOT, rel)
            if not os.path.exists(path):
                continue
            text = read(rel)
            self.assertNotIn(needle, text, rel)
            if rel not in ("data/sources.json", "NOTICE.md", "DATA_SOURCES.md"):
                self.assertIsNone(ADDRESS_OF_A_PERSON.search(text), rel)
        self.assertIsNone(ADDRESS_OF_A_PERSON.search(json.dumps(ENTRY)))

    def test_the_saved_listing_page_of_the_fixture_is_cut_without_one(self):
        self.assertNotIn("@", read("pipeline", "tests", "fixtures", "fgis_listing.html"))
        self.assertNotIn("mailto", read("pipeline", "tests", "fixtures", "fgis_listing.html").lower())


if __name__ == "__main__":
    unittest.main()
