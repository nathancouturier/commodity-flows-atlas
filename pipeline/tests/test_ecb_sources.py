"""The registry entry of the ECB's exchange rates (`ecb-fx`) and the texts that quote the ECB's terms: data/sources.json, NOTICE.md, DATA_SOURCES.md,
METHODOLOGY.md and the licence rule of the site (web/src/lib/licence.ts).

The three sentences of the ECB's copyright page and the sentence of its rates page are typed once, in pipeline/tests/fixtures/ecb_terms_quotations.json, with the
address and the day each page was read; this file compares every text with them. Where a copy of a page is saved on the machine of the person who read it, the
fixture is compared with the page too (skipped elsewhere: the copies are not on GitHub).

How the licence rule is read: web/src/lib/licence.ts is a TypeScript file with no import, which node loads as it is (the web tests do the same); `licence_of()`
below runs it with node and asks licenceAllows() and licenceShort() about the registry's text. Without node the test is skipped, and a second test reads the
pattern from the source.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_ecb_sources.py"
"""
import json
import os
import re
import shutil
import subprocess
import sys
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "common"))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "prices"))

import fx  # noqa: E402
import sources_table  # noqa: E402

SOURCE = "ecb-fx"
OLD_COPYRIGHT_ADDRESS = "https://www.ecb.europa.eu/services/disclaimer/html/index.en.html"


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as fh:
        return fh.read()


def flat(text):
    return " ".join(text.split())


REGISTRY = {s["id"]: s for s in json.loads(read("data", "sources.json"))}
QUOTES = json.loads(read("pipeline", "tests", "fixtures", "ecb_terms_quotations.json"))["pages"]
COPYRIGHT = QUOTES["copyright"]
RATES = QUOTES["rates"]
ENTRY = REGISTRY[SOURCE]
NO_CLAIM = re.compile(r"public domain|open licen[cs]e|free to reuse", re.I)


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


class Quotations(unittest.TestCase):
    def test_the_fixture_has_the_three_sentences_the_page_and_the_day_each_page_was_read(self):
        self.assertEqual(COPYRIGHT["address"], "https://www.ecb.europa.eu/services/using-our-site/disclaimer/html/index.en.html")
        self.assertEqual(len(COPYRIGHT["sentences"]), 3)
        self.assertEqual((COPYRIGHT["read"], RATES["read"]), ("2026-12-01", "2026-12-01"))
        self.assertTrue(RATES["address"].startswith("https://www.ecb.europa.eu/stats/policy_and_exchange_rates/"))

    def test_the_fixture_is_what_the_saved_pages_say(self):
        for page in (COPYRIGHT, RATES):
            if not os.path.exists(page["saved"]):
                self.skipTest("the saved page is not on this machine: " + page["saved"])
            text = flat(read_abs(page["saved"]))
            for s in page["sentences"] + ([page["rouble"]] if "rouble" in page else []):
                self.assertIn(s, text)


def read_abs(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


class Registry(unittest.TestCase):
    def test_the_entry_is_after_the_new_york_fed_and_has_the_fields_of_an_entry(self):
        ids = list(REGISTRY)
        self.assertEqual(ids.index(SOURCE), ids.index("nyfed") + 1)
        for field in ("id", "name", "publisher", "url", "licence", "update", "access", "use"):
            self.assertTrue(str(ENTRY.get(field) or "").strip(), field)
        self.assertEqual(ENTRY["name"], "Euro foreign exchange reference rates (ECB)")
        self.assertEqual(ENTRY["publisher"], "European Central Bank")
        self.assertEqual(ENTRY["url"], RATES["address"])
        self.assertEqual(ENTRY["update"], "every TARGET working day; read monthly by the weekly prices job")
        self.assertEqual(ENTRY["access"], "eurofxref-hist.zip, once a month (the first weekly run after a month ends), pipeline/prices/fx.py")
        self.assertEqual(ENTRY["use"], "Monthly average rates for the currency switch of the price drawer")
        self.assertNotIn("key", ENTRY)  # no account and no key

    def test_the_licence_quotes_the_three_sentences_with_the_final_address_and_the_day_read(self):
        text = ENTRY["licence"]
        for s in COPYRIGHT["sentences"]:
            self.assertIn('"%s"' % s, text)
        self.assertIn(COPYRIGHT["address"], text)
        self.assertIn("read 1 December 2026", text)
        # the address that answers 301 is never cited (the final address contains "using-our-site/" between "services/" and "disclaimer")
        self.assertNotIn(OLD_COPYRIGHT_ADDRESS, text)
        self.assertNotIn(OLD_COPYRIGHT_ADDRESS, read("NOTICE.md"))
        self.assertNotIn(OLD_COPYRIGHT_ADDRESS, read("METHODOLOGY.md"))

    def test_the_licence_says_the_rates_are_for_information_and_that_the_atlas_modifies_them(self):
        text = ENTRY["licence"]
        for s in RATES["sentences"]:
            self.assertIn('"%s"' % s, text)
        self.assertIn(RATES["address"], text)
        self.assertEqual(text.count("read 1 December 2026"), 2)
        self.assertIn("The atlas modifies the rates (a monthly average of the daily rates and, for a currency other than the euro, the quotient of two monthly averages) and says so on each converted line", text)

    def test_no_text_calls_the_rates_public_domain_open_or_free_to_reuse(self):
        self.assertIsNone(NO_CLAIM.search(ENTRY["licence"]), ENTRY["licence"])
        self.assertIsNone(NO_CLAIM.search(" ".join(str(ENTRY[f]) for f in ("name", "update", "access", "use"))))
        self.assertIsNone(NO_CLAIM.search(ecb_paragraph()))
        self.assertIsNone(NO_CLAIM.search(currencies_bullet()))

    def test_the_site_reads_the_licence_as_a_permission_and_names_it(self):
        got = licence_of(ENTRY["licence"])
        if got is None:
            self.skipTest("node is not on this machine")
        self.assertEqual(got, [True, "ECB free use, source cited"])
        # the sentence is a permission only while the text carries no mark of "terms not read" and the like
        self.assertEqual(licence_of(ENTRY["licence"] + " (terms to be confirmed)")[0], False)

    def test_the_pattern_is_in_the_source_of_the_licence_rule_and_the_rule_is_not_widened(self):
        source = read("web", "src", "lib", "licence.ts")
        self.assertIn("may make free use of the information obtained directly from it", source)
        self.assertIn("'ECB free use, source cited'", source)
        self.assertIn("'ecb-fx'", read("web", "scripts", "licence.test.mjs"))

    def test_the_rates_are_never_offered_as_a_file(self):
        # the CSV button lists series of the price index, each with its source; the rates are not one of them (the licence pattern above only keeps the
        # About window's licence column right)
        index = json.loads(read("data", "prices", "index.json"))
        self.assertNotIn(SOURCE, {m["s"] for m in index})


def ecb_paragraph():
    notice = flat(read("NOTICE.md"))
    i = notice.index("- **European Central Bank**")
    return notice[i:notice.index("- **Unit definitions**", i)]


def currencies_bullet():
    text = flat(read("METHODOLOGY.md"))
    i = text.index("- **Currencies.**")
    return text[i:text.index("- **Analysis options.**", i)]


class Notice(unittest.TestCase):
    def test_the_paragraph_is_after_the_new_york_fed_and_before_the_unit_definitions(self):
        notice = flat(read("NOTICE.md"))
        a = notice.index("- **Federal Reserve Bank of New York**")
        b = notice.index("- **European Central Bank**")
        c = notice.index("- **Unit definitions**")
        self.assertLess(a, b)
        self.assertLess(b, c)

    def test_the_paragraph_quotes_the_sentences_cites_the_ecb_and_says_the_atlas_modifies_the_rates(self):
        p = ecb_paragraph()
        self.assertIn(COPYRIGHT["address"], p)
        self.assertIn(RATES["address"], p)
        self.assertEqual(p.count("read on 1 December 2026"), 2)
        self.assertIn('"Subject to the exception below, users of this website may make free use of the information obtained directly from it subject to the following conditions:"', p)
        self.assertIn('"%s"' % COPYRIGHT["sentences"][1], p)
        self.assertIn('"%s"' % COPYRIGHT["sentences"][2], p)
        self.assertIn('"%s"' % RATES["sentences"][0], p)
        self.assertIn("it modifies the rates", p)
        self.assertIn("quotient of two monthly averages", p)
        self.assertIn("says so on each converted line", p)
        self.assertIn("cites the ECB as the source", p)
        self.assertIn("no copy of the ECB's file", p)
        self.assertNotIn("public domain", p.lower())

    def test_no_public_domain_is_written_of_nist_or_the_economic_research_service(self):
        notice = flat(read("NOTICE.md"))
        i = notice.index("- **Unit definitions**")
        para = notice[i:notice.index("- **World Port Index", i)]
        # the one place the words occur says that the atlas does NOT write it
        for m in re.finditer(r"public domain", para, re.I):
            self.assertIn("does not write that the pages are in the public domain", para[max(0, m.start() - 60):m.end() + 5])
        self.assertIn("considered public information", para)


class Methodology(unittest.TestCase):
    def test_the_bullet_is_between_the_units_and_the_analysis_options(self):
        text = flat(read("METHODOLOGY.md"))
        self.assertLess(text.index("- **Units.**"), text.index("- **Currencies.**"))
        self.assertLess(text.index("- **Currencies.**"), text.index("- **Analysis options.**"))

    def test_the_bullet_says_what_the_rates_are_and_what_they_are_not(self):
        b = currencies_bullet()
        self.assertIn(COPYRIGHT["address"], b)
        self.assertIn(RATES["address"], b)
        self.assertIn(COPYRIGHT["sentences"][0], b)
        self.assertIn(RATES["sentences"][0], b)
        self.assertIn("read on 1 December 2026", b)
        self.assertIn("the arithmetic mean of the daily rates published in that month", b)
        self.assertIn("five significant digits", b)
        self.assertIn("a quotient of two monthly means, which is not the mean of the daily quotients", b)
        self.assertIn("The cross rate is an assumption", b)
        self.assertIn("nothing is interpolated or carried forward", b)
        self.assertIn("it is not the mean of the daily prices converted day by day", b)
        self.assertIn("A daily series and an annual series are not converted", b)
        self.assertIn("a converted price is an indication, not a quotation", b)
        self.assertIn("the weekly prices job", b)
        self.assertIn("The last rule is an assumption: no page read says that the ECB does not revise a rate it has published", b)
        self.assertIn("no copy of the ECB's file", b)
        # nothing that says whose choice it is, and no name of a package, a review or an agent
        self.assertIsNone(re.search(r"owner (decided|accepted|chose)|\bPX\d|\bpackage\b|\breview\b|\bagent\b", b, re.I))

    def test_the_gap_of_the_cross_rate_is_said_with_the_file_it_was_measured_on(self):
        b = currencies_bullet()
        self.assertIn("On the file of 30 November 2026 (the daily rates are not kept, so no test holds the figure)", b)
        self.assertIn("by at most 0.21%", b)

    def test_the_first_month_of_each_currency_is_the_one_the_cache_gives(self):
        cache = json.loads(read("pipeline", "cache", "fx", "ecb-monthly.json"))
        months = fx.months_between(cache["start"], cache["to"])
        name = lambda m: ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")[int(m[5:]) - 1] + " " + m[:4]  # noqa: E731
        first = {c: months[next(i for i, v in enumerate(cache["ccy"][c]) if v is not None)] for c in fx.CURRENCIES}
        b = currencies_bullet()
        self.assertIn("The US dollar, the yen and the Australian dollar from %s; the real from %s; the yuan from %s; the rupee from %s" % (
            name(first["USD"]), name(first["BRL"]), name(first["CNY"]), name(first["INR"])), b)
        self.assertEqual(first["USD"], first["JPY"])
        self.assertEqual(first["USD"], first["AUD"])

    def test_the_counts_that_choose_the_six_are_the_ones_the_commodity_tables_give(self):
        """The importers and exporters counted in the tables of data/commodities (the three largest of each table), as the bullet writes them. A table
        added later changes the counts and this test then asks for the text to be written again."""
        import glob
        imp, exp = {}, {}
        tables = 0
        for path in sorted(glob.glob(os.path.join(ROOT, "data", "commodities", "*.json"))):
            doc = json.loads(read_abs(path))
            if not isinstance(doc, dict) or "imports" not in doc:
                continue
            tables += 1
            for key, count in (("imports", imp), ("exports", exp)):
                for row in ((doc.get(key) or {}).get("rows") or [])[:3]:
                    count[row["c"]] = count.get(row["c"], 0) + 1
        b = currencies_bullet()
        self.assertIn("in the %d tables of `data/commodities`" % tables, b)
        for code, word in (("CHN", "China is one of the three largest importers %d times"), ("USA", "the United States %d"), ("IND", "India %d"), ("JPN", "Japan %d"),
                           ("KOR", "Korea %d")):
            self.assertIn(word % imp[code], b, code)
        for code, word in (("RUS", "Russia is one of the three largest exporters %d times"), ("AUS", "Australia %d"), ("BRA", "Brazil %d"), ("CAN", "Canada %d")):
            self.assertIn(word % exp[code], b, code)
        self.assertIn("the United States %d" % exp["USA"], b)
        self.assertIn("China %d." % exp["CHN"], b)
        self.assertIn("the EU %d" % imp["EU27"], b)
        self.assertIn("The Canadian dollar (%d times among the exporters), the Korean won (%d among the importers) and the Indonesian rupiah (%d among the importers)"
                      % (exp["CAN"], imp["KOR"], imp["IDN"]), b)


class DataSources(unittest.TestCase):
    def test_the_table_carries_the_row_and_is_what_the_generator_writes(self):
        doc = read("DATA_SOURCES.md")
        rows = [line for line in doc.splitlines() if line.startswith("| `%s` |" % SOURCE)]
        self.assertEqual(len(rows), 1)
        self.assertIn("Euro foreign exchange reference rates (ECB)", rows[0])
        self.assertIn("European Central Bank", rows[0])
        self.assertEqual(doc[doc.index(sources_table.START):doc.index(sources_table.END) + len(sources_table.END)], sources_table.render(list(REGISTRY.values())))
        r = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "pipeline", "common", "sources_table.py"), "--check"], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_the_source_id_of_the_data_file_is_the_registrys(self):
        self.assertEqual(json.loads(read("data", "price-tools", "fx-monthly.json"))["s"], SOURCE)
        self.assertEqual(fx.SOURCE_ID, SOURCE)
        self.assertIn(SOURCE, REGISTRY)


if __name__ == "__main__":
    unittest.main()
