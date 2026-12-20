"""The registry entry of the ECB's exchange rates (`ecb-fx`) and the texts that quote the ECB's terms: data/sources.json, NOTICE.md, DATA_SOURCES.md,
METHODOLOGY.md and the licence rule of the site (web/src/lib/licence.ts).

The three sentences of the ECB's copyright page and the sentence of its rates page are typed once, in pipeline/tests/fixtures/ecb_terms_quotations.json, with the
address and the day each page was read; this file compares every text with them. Where a copy of a page is saved on the machine of the person who read it, the
fixture is compared with the page too (skipped elsewhere: the copies are not on GitHub).

How the licence rule is read: web/src/lib/licence.ts is a TypeScript file with no import, which node loads as it is (the web tests do the same); `licence_of()`
below runs it with node and asks licenceAllows() and licenceShort() about the registry's text. Without node the test is skipped, and a second test reads the
pattern from the source.

The places a source of the weekly prices job is named (the staleness check, the About window's freshness table and its "Prices" group, the digest's job
and words, the workflow's `sources`, `steps` and `paths`, the short name of the footnotes) are read here, as test_portwatch_sources.py reads them for the
port traffic. Before the job has recorded the source once, nothing says it is late or failing.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_ecb_sources.py"
"""
import json
import os
import re
import shutil
import subprocess
import sys
import unittest
from datetime import datetime, timezone

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "common"))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "prices"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import changes as C  # noqa: E402
import fx  # noqa: E402
import sources_table  # noqa: E402
import staleness as S  # noqa: E402
from test_governance import drift  # noqa: E402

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
        self.assertEqual(ENTRY["access"], "eurofxref-hist.zip, once a month when the month comes on time (the first weekly run after a month ends whose "
                         "file holds a rate of the new month; after a run that comes before that rate, whose download fails or whose file the script "
                         "refuses, the next run asks again), pipeline/prices/fx.py")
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
        self.assertIn("On the file of 30 November 2026 (the daily rates are not kept beyond those 65 rows, so no test holds the figure)", b)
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

    @staticmethod
    def day_of_the_count():
        """The three largest of each import and export table on the day the bullet counts (pipeline/tests/fixtures/commodity_top3_2026_12_01.json), and
        the counts that they give: how many tables each country is among the three largest of."""
        record = json.loads(read("pipeline", "tests", "fixtures", "commodity_top3_2026_12_01.json"))
        imp, exp = {}, {}
        tables = 0
        for name, doc in record["tables"].items():
            for key, count in (("imports", imp), ("exports", exp)):
                tables += 1 if doc[key] else 0
                for c in doc[key]:
                    count[c] = count.get(c, 0) + 1
        return record, len(record["tables"]), tables, imp, exp

    def test_the_counts_that_choose_the_six_are_the_ones_the_record_of_the_day_gives(self):
        """The bullet records a count made on 1 December 2026 on the tables of that day. The USDA revises its file every month and moves the three largest
        of some tables, so the sentence is held to the record of that day, not to the tables of today (the next test looks at today with a wide margin)."""
        record, files, tables, imp, exp = self.day_of_the_count()
        b = currencies_bullet()
        self.assertIn("were counted as they stood on 1 December 2026", b)
        self.assertIn("The tables move with each monthly update of the data and the count is not made again with them", b)
        self.assertIn("`pipeline/tests/fixtures/commodity_top3_2026_12_01.json`", b)
        self.assertIn("in the %d import and export tables of the %d commodity files of `data/commodities`" % (tables, files), b)
        for code, word in (("CHN", "China was one of the three largest importers %d times"), ("USA", "the United States %d"), ("IND", "India %d"), ("JPN", "Japan %d"),
                           ("KOR", "Korea %d")):
            self.assertIn(word % imp[code], b, code)
        for code, word in (("RUS", "Russia was one of the three largest exporters %d times"), ("AUS", "Australia %d"), ("BRA", "Brazil %d"), ("CAN", "Canada %d")):
            self.assertIn(word % exp[code], b, code)
        self.assertIn("the United States %d" % exp["USA"], b)
        self.assertIn("China %d." % exp["CHN"], b)
        self.assertIn("the EU %d" % imp["EU27"], b)
        self.assertIn("The Canadian dollar (%d times among the exporters), the Korean won (%d among the importers) and the Indonesian rupiah (%d among the importers)"
                      % (exp["CAN"], imp["KOR"], imp["IDN"]), b)

    def test_the_record_of_the_day_is_one_entry_for_each_table_with_its_commit(self):
        record, files, tables, imp, exp = self.day_of_the_count()
        self.assertRegex(record["commit"], r"^[0-9a-f]{40}$")
        self.assertIn(record["commit"], record["command"])
        self.assertIn("1 December 2026", record["about"])
        for name, doc in record["tables"].items():
            self.assertEqual(sorted(doc), ["exports", "imports"], name)
            for key, codes in doc.items():
                self.assertLessEqual(len(codes), 3, (name, key))
                self.assertEqual(len(set(codes)), len(codes), (name, key))
                for code in codes:
                    self.assertRegex(code, r"^[A-Z0-9]{3,4}$", (name, key))
        # the record was written by its command from the history of the repository: where the commit is there, the command writes it again
        try:
            there = subprocess.run(["git", "-C", ROOT, "cat-file", "-e", record["commit"] + "^{commit}"], capture_output=True).returncode == 0
        except OSError:
            there = False
        if not there:
            self.skipTest("the commit of the record is not in this clone")
        done = subprocess.run(["bash", "-c", record["command"]], cwd=ROOT, capture_output=True, check=True)
        self.assertEqual(json.loads(done.stdout), record["tables"])

    @drift
    def test_the_six_economies_are_still_among_the_largest_of_the_commodity_tables_of_today(self):
        """A look at today's tables with a wide margin: each country of the bullet is still among the three largest of at least half as many tables as on the
        day of the count. After a data update a failure here is a warning (COVERAGE_CHECKS=warn): the sentence does not depend on it."""
        import glob
        record, files, tables, imp, exp = self.day_of_the_count()
        live_imp, live_exp = {}, {}
        for path in sorted(glob.glob(os.path.join(ROOT, "data", "commodities", "*.json"))):
            doc = json.loads(read_abs(path))
            if not isinstance(doc, dict) or "imports" not in doc:
                continue
            for key, count in (("imports", live_imp), ("exports", live_exp)):
                for row in ((doc.get(key) or {}).get("rows") or [])[:3]:
                    count[row["c"]] = count.get(row["c"], 0) + 1
        for code in ("CHN", "USA", "IND", "JPN", "EU27", "KOR"):
            self.assertGreaterEqual(2 * live_imp.get(code, 0), imp[code], ("importers", code))
        for code in ("RUS", "USA", "AUS", "BRA", "CAN", "CHN"):
            self.assertGreaterEqual(2 * live_exp.get(code, 0), exp[code], ("exporters", code))


def stamp(day):
    return day + "T21:50:00Z"


def at(day):
    return datetime.strptime(day, "%Y-%m-%d").replace(tzinfo=timezone.utc)


class WeeklyJobRegistration(unittest.TestCase):
    def web_rows(self):
        text = read("web", "src", "lib", "status.ts")
        block = text[text.index("const TRACKED: Tracked[] = ["):]
        block = block[:block.index("];")]
        rows = re.findall(r"\{ key: '([^']+)', sources: \[([^\]]*)\], kind: '([\w-]+)', maxAge: ([\w +]+?)(?:,|\s*\})", block)
        return {k: ([x.strip(" '") for x in srcs.split(",")], kind, age) for k, srcs, kind, age in rows}

    def workflow(self):
        return read(".github", "workflows", "update-prices.yml")

    def test_the_staleness_check_tracks_the_rates_like_the_other_monthly_sources_of_the_job(self):
        self.assertEqual(S.TRACKED[SOURCE], ("month", S.WEEKLY))
        self.assertEqual(S.TRACKED[SOURCE], S.TRACKED["nyfed"])

    def test_the_freshness_table_holds_the_same_row(self):
        rows = self.web_rows()
        self.assertEqual(rows[SOURCE], ([SOURCE], "month", "WEEKLY"))
        self.assertIn("{ key: 'ecb-fx', sources: ['ecb-fx'], kind: 'month', maxAge: WEEKLY }", read("web", "src", "lib", "status.ts"))
        # the two tables are the same list of sources; for the sources of the weekly prices job they have the same kind and the same limit
        self.assertEqual(set(rows), set(S.TRACKED))
        for key in ("eia-spot", "wb-pink", "bls", "dallasfed", "nyfed", SOURCE):
            kind, age = S.TRACKED[key]
            self.assertEqual((rows[key][1], rows[key][2]), (kind, "WEEKLY" if age == S.WEEKLY else None), key)

    def test_the_prices_group_of_the_about_window_names_the_rates(self):
        text = read("web", "src", "components", "AboutFresh.tsx")
        m = re.search(r"\{ name: 'Prices', keys: \[([^\]]*)\] \}", text)
        self.assertIsNotNone(m)
        self.assertEqual([k.strip(" '") for k in m.group(1).split(",")], ["eia-spot", "wb-pink", "bls", "dallasfed", "nyfed", SOURCE])
        # every tracked key of the job is in exactly one group
        self.assertEqual(text.count("'%s'" % SOURCE), 1)

    def test_the_short_name_of_the_footnotes_is_the_ecb(self):
        self.assertIn("'ecb-fx': 'ECB',", read("web", "src", "components", "ui.tsx"))

    def test_the_digest_knows_the_job_and_has_a_word_for_the_source(self):
        self.assertIn(SOURCE, C.JOBS["update-prices"])
        self.assertEqual(C.SOURCE_WORDS[SOURCE], "ECB")
        self.assertEqual(C.reword("EUR (a price; ecb-fx)"), "EUR (a price; ECB)")

    def test_the_workflow_lists_the_source_in_sources_in_steps_and_both_paths(self):
        wf = self.workflow()
        sources = re.search(r'^\s*sources:\s*"([^"]+)"', wf, re.M).group(1).split()
        # the sources of the other steps of the job come between the rates and the digest, in the order of the steps
        self.assertEqual(sources[:6], ["wb-pink", "eia-spot", "bls", "dallasfed", "nyfed", SOURCE])
        self.assertEqual(sources[-1], "build-changes")
        paths = re.search(r'^\s*paths:\s*"([^"]+)"', wf, re.M).group(1).split()
        self.assertIn("data/price-tools", paths)
        self.assertIn("pipeline/cache/fx", paths)
        for old in ("data/prices", "data/_status", "pipeline/cache/bls", "web/public/changes.atom"):
            self.assertIn(old, paths)
        step = re.search(r"^\s*\$\{\{ steps\.update\.outcome \}\} (.+)$", wf, re.M).group(1).split()
        self.assertEqual(step, ["wb-pink", "eia-spot", "bls", "dallasfed", "nyfed", SOURCE])
        # the rates are read inside the existing step: no new step, and the same script
        self.assertEqual(wf.count("run: python pipeline/prices/fetch_prices.py"), 1)
        self.assertNotIn("run: python pipeline/prices/fx.py", wf)
        # the comment at the top says what the step reads and how often
        self.assertIn("one\n# request a month", wf)

    def test_the_registry_says_the_rates_are_read_once_a_month(self):
        self.assertIn("once a month", ENTRY["access"])
        self.assertIn("read monthly by the weekly prices job", ENTRY["update"])

    def test_the_downloader_is_the_one_the_other_sources_use(self):
        src = read("pipeline", "prices", "fetch_prices.py")
        self.assertIn("from common import fetch, status", src)
        self.assertIn("https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist.zip", src)
        self.assertIn(os.path.basename(fx.__file__), "fx.py")

    def test_before_its_first_run_the_rates_are_neither_late_nor_failing(self):
        """A status file that holds no entry for the source says nothing about it (as for the port traffic before its first load): the staleness check
        skips it, and the freshness table skips a tracked key the file does not hold."""
        doc = {"sources": {"wb-pink": {"last_success": stamp("2026-12-02"), "data_to": "2026-11", "consecutive_failures": 0}}}
        r = S.check(doc, now=at("2026-12-05"))
        self.assertNotIn(SOURCE, r["stale"])
        self.assertNotIn(SOURCE, r["fresh"])
        self.assertEqual(r["fresh"], ["wb-pink"])
        # the status file of the repository, as it stands: whether it holds the source or not, the rates are not reported late by the check at once
        real = json.loads(read("data", "_status", "updates.json"))
        out = S.check(real, now=at("2026-12-05"))
        if SOURCE not in real["sources"]:
            self.assertNotIn(SOURCE, out["stale"])
            self.assertNotIn(SOURCE, out["fresh"])
        # the table of the About window: a tracked key with no entry gets no row, so no "failing" and no "stale" word
        self.assertIn("if (!src[t.key] || typeof src[t.key] !== 'object') continue;", read("web", "src", "lib", "status.ts"))

    def test_a_first_run_that_fails_is_retrying_not_stale_until_the_alert_threshold(self):
        """The first runs of the source may fail (the ECB's front may turn the runners away): one or two failures are 'retrying' in the table and
        not stale for the check; at three the issue opens (the weekly threshold of status.py, unchanged for this source)."""
        import status
        self.assertEqual(status.ALERT_AFTER_SOURCE.get(SOURCE, status.ALERT_AFTER), 3)
        self.assertNotIn(SOURCE, status.MONTHLY_SOURCES)
        self.assertNotIn(SOURCE, status.BUILD_STEPS)
        for fails, stale in ((1, False), (2, False), (3, True)):
            entry = {"last_success": None, "consecutive_failures": fails, "alert_after": 3, "last_error": "download failed: HTTP 403"}
            r = S.check({"sources": {SOURCE: entry}}, now=at("2026-12-09"))
            self.assertEqual(SOURCE in r["stale"], stale, fails)
        # a source that is asked every week and answers "up to date" or "not yet" keeps recording a success, so it does not go stale for want of a request
        ok = {"last_success": stamp("2026-12-23"), "data_to": "2026-11", "consecutive_failures": 0}
        self.assertIn(SOURCE, S.check({"sources": {SOURCE: ok}}, now=at("2026-12-30"))["fresh"])
        self.assertIn(SOURCE, S.check({"sources": {SOURCE: dict(ok, last_success=stamp("2027-01-06"), data_to="2026-12")}}, now=at("2027-01-13"))["fresh"])
        # a source that stopped being read is stale after 16 days, and one that is read every week whose month did not come by the 25th of the month after the next is stale
        # (the 15th, when the month is published, and the seven days of the week that may pass before the next reading, with the margin of the job)
        self.assertIn("no successful check for 23 days", S.check({"sources": {SOURCE: ok}}, now=at("2027-01-16"))["stale"][SOURCE])
        late = dict(ok, last_success=stamp("2027-01-13"))
        self.assertIn(SOURCE, S.check({"sources": {SOURCE: late}}, now=at("2027-01-14"))["fresh"])
        self.assertIn(SOURCE, S.check({"sources": {SOURCE: late}}, now=at("2027-01-16"))["fresh"], "read on the 13th: not late on the 16th")
        self.assertIn(SOURCE, S.check({"sources": {SOURCE: dict(ok, last_success=stamp("2027-01-24"))}}, now=at("2027-01-24"))["fresh"], "the 24th is still on time")
        self.assertIn("the latest month is 2026-11", S.check({"sources": {SOURCE: dict(ok, last_success=stamp("2027-01-24"))}}, now=at("2027-01-25"))["stale"][SOURCE], "from 00:00 UTC of the 25th it is late")


class WeeklyJobDocuments(unittest.TestCase):
    def test_the_workflow_table_names_the_rates_and_the_section_exists(self):
        doc = read("docs", "UPDATING.md")
        row = [line for line in doc.splitlines() if line.startswith("| `update-prices.yml`")][0]
        self.assertIn("euro reference rates (ECB, monthly)", row)
        self.assertIn("### Exchange rates: the weekly prices job reads the ECB once a month", doc)
        self.assertEqual(doc.count("### Exchange rates"), 1)

    def test_the_section_says_when_it_asks_what_it_refuses_how_to_reseed_and_the_first_dates(self):
        doc = flat(read("docs", "UPDATING.md"))
        sec = doc[doc.index("### Exchange rates"):doc.index("## Releasing")]
        for text in ("the month before the current UTC month", "a success, \"up to date\", with no request", "a success too, \"not yet\"",
                     "(`fx.check`)", "fewer than 6,500 rows", "more than 0.5%", "recording one failure of `ecb-fx` only",
                     "the other sources of the job are recorded as they would have been", "not in `rebuild()`",
                     "The ECB may refuse GitHub's runners", "A site that refuses the downloader", "not worked around",
                     "pipeline/prices/fx.py --from-zip", "fx.py --build",
                     "ends at October 2026", "(the 6th: the 1st is a closed day)", "Only confirmed by a real run on GitHub",
                     "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist.zip", "a pause of 5 seconds"):
            self.assertIn(text, sec)
        self.assertIsNone(NO_CLAIM.search(sec))
        # the by-hand route names the two files that travel together
        self.assertIn("git add pipeline/cache/fx data/price-tools", read("docs", "UPDATING.md"))
        # the real-run paragraph lists the first request
        tail = doc[doc.index("## Only confirmed by a real run on GitHub"):]
        self.assertIn("the first request to the ECB for the exchange rates", tail)

    def test_the_bullet_of_the_methodology_says_what_a_failure_leaves(self):
        b = flat(currencies_bullet())
        self.assertIn("The job asks for the file only when the cache does not hold the month before the current one", b)
        self.assertIn("A failure of the rates is recorded for the rates alone", b)
        self.assertIn("the converted series end at the last month that has a rate", b)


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
