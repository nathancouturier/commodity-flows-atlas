"""The official notices of the passage pages: the hand-kept file (pipeline/freight/passage_notices.json), the step that checks it and writes
data/freight/passage-notices.json (pipeline/freight/build_passage_notices.py), the quotations the sentences rest on
(fixtures/passage_notices_quotations.json), the three registry entries of the authorities' pages and the Panama figure of fiscal year 2026.

What each test catches (the mutation that makes it fail):
  a figure of a `statistics` or `operations` text edited          test_every_figure_of_a_statistics_or_operations_text_is_in_the_quotations_of_its_page
  a record with an unknown source id                              Refusals.test_a_page_with_an_unknown_source_id
  a date in 2028 (after the day of the build)                     Refusals.test_a_date_after_today (the clock is patched)
  the word "currently" (or another) added to a text               Refusals.test_each_forbidden_word and test_no_text_holds_a_word_that_reads_as_a_present_state
  a record moved to a passage id that does not exist              Refusals.test_a_key_that_is_not_a_passage and test_the_hand_kept_file_passes_the_checks_against_the_catalogue
  the data file edited by hand                                    test_the_data_file_is_what_the_step_makes_from_the_hand_kept_file
  the Panama figure left at fiscal year 2025                      test_the_panama_figure_is_the_one_of_the_quotation_of_the_release
  a `link` record with a figure                                   Refusals.test_a_digit_in_the_text_of_a_link and test_no_text_of_a_link_holds_a_digit
  a sentence that copies the page                                 test_no_text_shares_a_run_of_more_than_five_words_with_its_quotations
                                                                  and, where the page is saved, SavedPages.test_no_text_shares_a_run_..._saved_page

THE COMPARISON OF THE QUOTATIONS WITH THE SAVED PAGES RUNS ONLY WHERE THE VARIABLE SAVED_PAGES NAMES THE FOLDER THAT HOLDS THE COPIES (see saved_pages.py): where the variable
is not set, or none of the copies is in the folder, it is skipped; where only some are, it fails and names the missing ones (a partial set never passes as a full
comparison). Everything else reads tracked files.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_passage_notices.py"
(with the comparison: SAVED_PAGES=<folder> .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_passage_notices.py")
"""
import copy
import datetime
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "pipeline", "freight"))
import saved_pages  # noqa: E402
from shared_text_runs import MAX_SHARED, copies, longest_shared_run  # noqa: E402
import build_passage_notices as PN  # noqa: E402

SOURCE = os.path.join(ROOT, "pipeline", "freight", "passage_notices.json")
DATA = os.path.join(ROOT, "data", "freight", "passage-notices.json")
FIXTURE = os.path.join(HERE, "fixtures", "passage_notices_quotations.json")
REGISTRY = os.path.join(ROOT, "data", "sources.json")
MIRROR = os.path.join(ROOT, "pipeline", "freight", "sources_chokepoints.json")
SPEC = os.path.join(ROOT, "pipeline", "freight", "chokepoints.json")
BUILT = os.path.join(ROOT, "data", "freight", "chokepoints.json")
BUILD_FREIGHT = os.path.join(ROOT, "pipeline", "freight", "build_freight.py")
LICENCE_TS = os.path.join(ROOT, "web", "src", "lib", "licence.ts")
IDS = ("pca-stats", "pca-notices", "sca-notices")
FIGURE = re.compile(r"\d+(?:,\d{3})*(?:\.\d+)?")


def load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def registry():
    return {s["id"]: s for s in load(REGISTRY)}


def squash(s):
    return " ".join(s.split())


def page_text(raw):
    """A saved page as the text a reader sees: tags dropped, entities read, spaces squashed."""
    raw = re.sub(r"(?s)<(script|style|noscript)[^>]*>.*?</\1>", "", raw)
    return squash(html.unescape(re.sub(r"<[^>]+>", " ", raw)).replace("\xa0", " "))


def quotes_of(fixture, url):
    return next(p["quotes"] for p in fixture["pages"] if p["url"] == url)


def records():
    for pid, recs in load(SOURCE).items():
        for i, r in enumerate(recs):
            yield pid, i, r


# ---------------------------------------------------------------------------------------------------------------- the step's refusals

NOW = datetime.date(2026, 12, 8)
ENTRIES = [
    {"id": "pca-stats", "url": "https://pancanal.com/en/panama-canal-reports-growth-in-transits-and-tonnage-in-fiscal-year-2026/",
     "licence": "The site's terms restrict commercial use (https://pancanal.com/en/terms-of-use/). ... (terms to be confirmed)"},
    {"id": "pca-notices", "url": "https://pancanal.com/en/tolls/",
     "licence": "The site's terms ... Its Gatun Lake indicators page (https://evtms-rpts.pancanal.com/eng/h2o/index.html, read on 1 December 2026) ... (terms to be confirmed)"},
]


def page(**kw):
    p = {"s": "pca-stats", "url": "https://pancanal.com/en/some-release/", "label": "Panama Canal Authority, news release", "published": "2026-10-21"}
    p.update(kw)
    return {k: v for k, v in p.items() if v is not None}


def rec(kind="statistics", text="The Authority reports a result.", **kw):
    return {"kind": kind, "text": text, "page": page(**kw)}


class Refusals(unittest.TestCase):
    """The step stops, naming the record, on each of these (small files made here; the real ones are held to the same checks below)."""

    def make(self, doc, today=NOW, passages=("panama", "suez")):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        src, dst = os.path.join(d, "src.json"), os.path.join(d, "out", "passage-notices.json")
        with open(src, "w", encoding="utf-8") as fh:
            json.dump(doc, fh)
        with mock.patch.object(PN, "today", return_value=today):
            return PN.build(src=src, dst=dst, catalogue=[{"id": p} for p in passages], registry=copy.deepcopy(ENTRIES)), dst

    def refused(self, doc, *words, **kw):
        with self.assertRaises(PN.NoticeError) as cm:
            self.make(doc, **kw)
        for w in words:
            self.assertIn(w, str(cm.exception))
        return str(cm.exception)

    def test_a_valid_file_is_written_and_the_record_is_named_nowhere(self):
        doc = {"panama": [rec(published="2026-12-02"), rec("link", "The page holds a table.", published=None, read="2026-12"), rec()]}
        built, dst = self.make(doc)
        self.assertEqual(built, doc)
        with open(dst, encoding="utf-8") as fh:
            self.assertEqual(json.load(fh), doc)

    def test_the_output_is_deterministic_and_carries_no_date(self):
        doc = {"panama": [rec(published="2026-12-02"), rec("link", "The page holds a table.", published=None, read="2026-12"), rec()], "suez": [rec("link", "Links a page.", published=None, read="2026-12")]}
        _, a = self.make(doc)
        with mock.patch.object(PN, "today", return_value=datetime.date(2027, 3, 1)):
            _, b = self.make(doc, today=datetime.date(2027, 3, 1))
        with open(a, "rb") as fa, open(b, "rb") as fb:
            first, second = fa.read(), fb.read()
        self.assertEqual(first, second)
        self.assertNotIn(b"2027", first)

    def test_a_key_that_is_not_a_passage(self):
        self.refused({"atlantis": [rec()]}, "atlantis", "not a passage")

    def test_an_unknown_kind(self):
        self.refused({"panama": [rec("rumour")]}, "panama[0]", "unknown kind", "rumour")

    def test_a_record_with_a_key_that_is_not_kind_text_or_page(self):
        r = rec()
        r["date"] = "2026-10-21"
        self.refused({"panama": [r]}, "panama[0]", "keys")

    def test_a_page_with_an_unknown_source_id(self):
        self.refused({"panama": [rec(s="pca-nonsense")]}, "panama[0]", "pca-nonsense", "not in the registry")

    def test_a_host_the_registry_entry_does_not_hold(self):
        self.refused({"panama": [rec(url="https://example.org/page/")]}, "panama[0]", "example.org")

    def test_a_host_that_the_licence_text_names_is_held(self):
        built, _ = self.make({"panama": [rec(s="pca-notices", url="https://evtms-rpts.pancanal.com/eng/h2o/index.html", published=None, read="2026-12", kind="link", text="A page.")]})
        self.assertEqual(len(built["panama"]), 1)

    def test_an_address_that_is_not_https(self):
        self.refused({"panama": [rec(url="http://pancanal.com/en/x/")]}, "panama[0]", "https")

    def test_a_page_with_no_date(self):
        self.refused({"panama": [rec(published=None)]}, "panama[0]", "no date")

    def test_a_page_with_two_dates(self):
        self.refused({"panama": [rec(read="2026-12")]}, "panama[0]", "published, read")

    def test_a_date_that_is_not_a_real_day(self):
        self.refused({"panama": [rec(published="2026-02-30")]}, "panama[0]", "2026-02-30", "real day")
        self.refused({"panama": [rec(published="21 October 2026")]}, "real day")

    def test_a_month_that_is_not_a_month(self):
        self.refused({"panama": [rec(published=None, read="2026-13")]}, "panama[0]", "month")

    def test_a_date_after_today(self):
        # the clock of the build is patched: today is 8 December 2026
        self.refused({"panama": [rec(published="2028-01-05")]}, "panama[0]", "after today")
        self.refused({"panama": [rec(published=None, read="2027-01")]}, "after today")
        self.refused({"panama": [rec(published=None, y=2028)]}, "after today")
        built, _ = self.make({"panama": [rec(published="2028-01-05")]}, today=datetime.date(2028, 1, 5))
        self.assertEqual(len(built["panama"]), 1)

    def test_seven_records_for_a_passage(self):
        self.refused({"panama": [rec() for _ in range(7)]}, "panama", "7 records", "at most 6")
        built, _ = self.make({"panama": [rec() for _ in range(6)]})
        self.assertEqual(len(built["panama"]), 6)

    def test_a_list_that_is_not_newest_first(self):
        self.refused({"panama": [rec(published="2026-10-21"), rec(published="2026-12-02")]}, "panama[1]", "newest first")
        self.refused({"panama": [rec(published=None, read="2026-10"), rec(published="2026-12-02")]}, "newest first")
        # the same day twice is not an order broken
        built, _ = self.make({"panama": [rec(published="2026-10-21"), rec(published="2026-10-21")]})
        self.assertEqual(len(built["panama"]), 2)

    def test_each_forbidden_word(self):
        for word in ("current", "currently", "now", "latest", "until further notice", "Currently", "NOW"):
            with self.subTest(word=word):
                self.refused({"panama": [rec(text=f"The page says that the draft is {word} 49 feet.")]}, "panama[0]", "state of the world")
        # a word that holds one of them is not the word
        built, _ = self.make({"panama": [rec(text="The Authority knows a nowhere and a currentless case, and a known one.")]})
        self.assertEqual(len(built["panama"]), 1)

    def test_a_digit_in_the_text_of_a_link(self):
        self.refused({"panama": [rec("link", "The page holds 3 tables.", published=None, read="2026-12")]}, "panama[0] (link)", "digit")
        built, _ = self.make({"panama": [rec("statistics", "The page holds 3 tables.")]})
        self.assertEqual(len(built["panama"]), 1)

    def test_a_record_with_no_text(self):
        self.refused({"panama": [rec(text="  ")]}, "panama[0]", "no text")

    def test_a_passage_with_no_record(self):
        self.refused({"panama": []}, "panama", "non-empty")


# ---------------------------------------------------------------------------------------------------------------- the tracked files

class Tracked(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = load(FIXTURE)
        cls.reg = registry()
        cls.source = load(SOURCE)

    def test_the_hand_kept_file_passes_the_checks_against_the_catalogue(self):
        ids = {p["id"] for p in load(SPEC)}
        PN.check(self.source, ids, PN.load_registry(), now=PN.today())
        self.assertTrue(set(self.source) <= ids)
        # the passages of this file: Panama and Suez (the Hormuz, Bab el-Mandeb, Bosphorus, Danish Straits and Seaway records belong to other work)
        self.assertEqual(sorted(self.source), ["panama", "suez"])

    def test_the_data_file_is_what_the_step_makes_from_the_hand_kept_file(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        out = os.path.join(d, "passage-notices.json")
        PN.build(src=SOURCE, dst=out, catalogue=BUILT, registry=REGISTRY)
        with open(out, "rb") as a, open(DATA, "rb") as b:
            self.assertEqual(a.read(), b.read(), "data/freight/passage-notices.json is not what build_passage_notices.py makes from pipeline/freight/passage_notices.json")
        again = os.path.join(d, "again.json")
        PN.build(src=SOURCE, dst=again, catalogue=BUILT, registry=REGISTRY)
        with open(out, "rb") as a, open(again, "rb") as b:
            self.assertEqual(a.read(), b.read())
        self.assertEqual(load(DATA), self.source)

    def test_build_freight_calls_the_step_after_it_has_written_the_catalogue(self):
        with open(BUILD_FREIGHT, encoding="utf-8") as fh:
            src = fh.read()
        dump = src.index('json.dump(chk, open(os.path.join(OUT, "chokepoints.json"), "w"), indent=0)')
        self.assertEqual(src.count("PN.build()"), 1)
        self.assertGreater(src.index("PN.build()"), dump)
        self.assertIn("import build_passage_notices as PN", src)

    def test_the_fixtures_pages_are_the_pages_of_the_records(self):
        urls = {r["page"]["url"] for _, _, r in records()}
        self.assertEqual({p["url"] for p in self.fixture["pages"]}, urls)
        for _, _, r in records():
            entry = next(p for p in self.fixture["pages"] if p["url"] == r["page"]["url"])
            if "published" in r["page"]:
                self.assertEqual(entry.get("published"), r["page"]["published"], r["page"]["url"])
            else:
                self.assertNotIn("published", entry, r["page"]["url"])
            if "read" in r["page"]:
                self.assertTrue(r["page"]["read"] <= entry["read"][:7], f"{r['page']['url']}: read {r['page']['read']} after the copy of {entry['read']}")
            self.assertTrue(entry["quotes"], r["page"]["url"])

    def test_every_figure_of_a_statistics_or_operations_text_is_in_the_quotations_of_its_page(self):
        n = 0
        for pid, i, r in records():
            if r["kind"] not in ("statistics", "operations"):
                continue
            # the day of a page is printed with a zero ("02 December 2026"): a figure is read without it
            quoted = re.sub(r"\b0(\d)\b", r"\1", " ".join(quotes_of(self.fixture, r["page"]["url"])))
            for fig in FIGURE.findall(r["text"]):
                n += 1
                self.assertRegex(quoted, r"(?<![\d,.])" + re.escape(fig) + r"(?![\d])", f"{pid}[{i}]: the figure {fig} is not in the quotations of its page")
        self.assertGreaterEqual(n, 10)

    def test_no_text_shares_a_run_of_more_than_five_words_with_its_quotations(self):
        """The rule of shared_text_runs.py: every record is compared, unless the publisher of its page lets its text be reused."""
        def beside(rs):
            return ((f"{pid}[{i}]", r["text"], r["page"]["url"], quotes_of(self.fixture, r["page"]["url"])) for pid, i, r in rs)

        self.assertEqual(copies(beside(records())), [])
        # the check bites: a record whose text is the longest quotation of its page is refused, by its name, on each authority's site
        hosts = set()
        for pid, i, r in records():
            longest = max(quotes_of(self.fixture, r["page"]["url"]), key=len)
            if longest_shared_run(longest, longest)[0] > MAX_SHARED:
                hosts.add(r["page"]["url"].split("/")[2])
                self.assertEqual([line.split(":")[0] for line in copies(beside([(pid, i, dict(r, text=longest))]))], [f"{pid}[{i}]"])
        self.assertLessEqual({"pancanal.com", "www.suezcanal.gov.eg"}, hosts)

    def test_no_text_holds_a_word_that_reads_as_a_present_state(self):
        for pid, i, r in records():
            self.assertIsNone(PN.FORBIDDEN_RE.search(r["text"]), f"{pid}[{i}]")
            self.assertNotRegex(r["text"], r"(?i)\buntil further notice\b")
            # the notice of 28 September 2026 (its draft "until further notice" and its daily slots) is not printed, and no slot count is
            self.assertNotRegex(r["text"], r"(?i)28 September|daily slots|\bslots?\b")

    def test_no_text_of_a_link_holds_a_digit(self):
        n = 0
        for pid, i, r in records():
            if r["kind"] == "link":
                n += 1
                self.assertNotRegex(r["text"], r"\d", f"{pid}[{i}]")
        self.assertGreaterEqual(n, 4)

    def test_only_one_draft_is_printed_and_it_is_the_newest_notice_that_the_authority_published(self):
        drafts = [(pid, r) for pid, _, r in records() if re.search(r"(?i)\bdraft\b", r["text"])]
        self.assertEqual(len(drafts), 1)
        pid, r = drafts[0]
        self.assertEqual((pid, r["kind"], r["page"]["published"]), ("panama", "operations", "2026-12-02"))
        self.assertIn("49 feet (14.94 m)", r["text"])

    def test_the_panama_page_has_the_gatun_page_as_a_link_that_says_no_value_is_shown(self):
        gatun = [r for pid, _, r in records() if pid == "panama" and r["page"]["url"] == "https://evtms-rpts.pancanal.com/eng/h2o/index.html"]
        self.assertEqual(len(gatun), 1)
        self.assertEqual(gatun[0]["kind"], "link")
        self.assertIn("written consent", gatun[0]["text"])
        self.assertIn("shows none of its values", gatun[0]["text"])
        tolls = [r for pid, _, r in records() if r["page"]["url"] == "https://pancanal.com/en/tolls/"]
        self.assertEqual([r["kind"] for r in tolls], ["link"])
        self.assertIn("no toll value", tolls[0]["text"])

    def test_the_unit_of_the_authority_is_named_and_not_converted(self):
        stats = next(r for pid, _, r in records() if r["kind"] == "statistics")
        self.assertIn("PC/UMS tons", stats["text"])
        self.assertIn("does not convert", stats["text"])
        self.assertNotRegex(stats["text"], r"(?i)\bMt\b|million tonnes")

    # ---- the registry

    def test_the_registry_has_the_three_ids_and_the_two_files_agree(self):
        mirror = {s["id"]: s for s in load(MIRROR)}
        for i in IDS:
            self.assertIn(i, self.reg)
            self.assertEqual(self.reg[i], mirror[i], i)

    def test_each_text_starts_with_its_publisher_or_the_sites_terms_and_ends_with_terms_to_be_confirmed(self):
        for i in IDS:
            e = self.reg[i]
            self.assertTrue(e["licence"].startswith(("The site's terms", e["publisher"].split(" (")[0], "Suez Canal Authority")), i)
            self.assertTrue(e["licence"].rstrip().endswith("(terms to be confirmed)"), i)
            blob = " ".join(str(e.get(k, "")) for k in ("name", "licence", "update", "access", "use"))
            self.assertIsNone(re.search(r"(?i)public domain|\bopen\b|free to reuse|\bdecided\b|\baccepted\b", blob), f"{i}: {re.findall(r'(?i)public domain|open|free to reuse|decided|accepted', blob)}")

    def test_licence_allows_is_false_for_the_three_entries(self):
        """`licenceAllows` (web/src/lib/licence.ts) refuses a text that says "terms to be confirmed" whatever else it says: read here by a node call on the file
        itself where node is on the machine, and, everywhere, by the one pattern that makes it refuse."""
        for i in IDS:
            self.assertRegex(self.reg[i]["licence"], r"(?i)terms to be confirmed", i)
        node = shutil.which("node")
        if not node:
            self.skipTest("node is not on this machine: the pattern of licence.ts was compared above")
        script = ("import { licenceAllows } from %s;" % json.dumps("file://" + LICENCE_TS)
                  + "const r = JSON.parse(process.argv[1]); console.log(JSON.stringify(Object.fromEntries(Object.entries(r).map(([k, v]) => [k, licenceAllows(v)]))));")
        out = subprocess.run([node, "--input-type=module", "-e", script, json.dumps({i: self.reg[i]["licence"] for i in IDS})], capture_output=True, text=True, timeout=120)
        self.assertEqual(out.returncode, 0, out.stderr[-500:])
        self.assertEqual(json.loads(out.stdout), {i: False for i in IDS})

    def test_the_licence_texts_quote_the_terms_and_the_gatun_sentences_and_name_the_addresses_the_records_use(self):
        stats, notices, suez = (self.reg[i]["licence"] for i in IDS)
        terms = "their copying, distribution, transmission, reproduction or publication for commercial or lucrative purposes is prohibited"
        self.assertIn(terms, stats)
        self.assertIn(terms, notices)
        self.assertIn("https://pancanal.com/en/terms-of-use/, read on 25 November 2026", notices)
        gatun = quotes_of(self.fixture, "https://evtms-rpts.pancanal.com/eng/h2o/index.html")
        self.assertIn(gatun[3], notices)
        self.assertIn("an estimate provided for information purposes only", notices)
        self.assertIn("https://evtms-rpts.pancanal.com/eng/h2o/index.html", notices)
        self.assertIn("states no reuse terms", notices)
        self.assertIn("Copyright 2017 | All Right Reserved Suez Canal Authority", suez)
        self.assertIn("no statement of reuse", suez)
        self.assertIn("cites the transits of one fiscal year", stats)
        self.assertIn("copies no text", stats)
        self.assertIn("offers no download", stats)
        # what the entry of the statistics cites: the page of the figure and the page of the draft, by their addresses
        self.assertIn(self.reg["pca-stats"]["url"], stats)
        self.assertIn("https://pancanal.com/en/the-panama-canal-announces-draft-adjustment-as-part-of-its-operational-water-strategy/", stats)

    def test_no_registry_text_of_the_two_releases_shares_a_run_of_more_than_five_words_with_their_quotations(self):
        for url in ("https://pancanal.com/en/panama-canal-reports-growth-in-transits-and-tonnage-in-fiscal-year-2026/",
                    "https://pancanal.com/en/the-panama-canal-announces-draft-adjustment-as-part-of-its-operational-water-strategy/"):
            for q in quotes_of(self.fixture, url):
                for field in ("licence", "use", "name"):
                    # an address is not text: the words of a page's address are the words of its title
                    n, run = longest_shared_run(re.sub(r"https?://\S+", " ", self.reg["pca-stats"][field]), q)
                    self.assertLessEqual(n, MAX_SHARED, f"pca-stats {field}: {run!r}")

    def test_every_page_of_a_record_has_a_host_of_its_entry(self):
        for pid, i, r in records():
            e = self.reg[r["page"]["s"]]
            host = re.match(r"https://([^/]+)/", r["page"]["url"]).group(1)
            self.assertTrue(host in e["url"] or host in e["licence"], f"{pid}[{i}]: {host}")

    # ---- Panama's figure

    def test_the_panama_figure_is_the_one_of_the_quotation_of_the_release(self):
        """The fiscal-year figure is typed once, in the fixture's sentence of the release; the page's Kpi reads it from the catalogue and the note repeats the year
        before and the tonnage as the same sentences give them."""
        sentence = next(q for q in quotes_of(self.fixture, "https://pancanal.com/en/panama-canal-reports-growth-in-transits-and-tonnage-in-fiscal-year-2026/") if "transits in FY" in q)
        tonnage = next(q for q in quotes_of(self.fixture, "https://pancanal.com/en/panama-canal-reports-growth-in-transits-and-tonnage-in-fiscal-year-2026/") if "Tonnage reached" in q)
        m = re.search(r"handled ([\d,]+) transits in (FY\d{4}), up [\d.]+% from ([\d,]+) in (FY\d{4})", sentence)
        self.assertTrue(m)
        t = re.search(r"reached (\d+) million Panama Canal Universal Measurement System \(PC/UMS\) tons", tonnage)
        self.assertTrue(t)
        for path in (SPEC, BUILT):
            panama = next(p for p in load(path) if p["id"] == "panama")
            ref = panama["trafficRef"]
            self.assertEqual(ref["v"], int(m.group(1).replace(",", "")), path)
            self.assertEqual(ref["y"], m.group(2), path)
            self.assertEqual(ref["u"], "transits/year")
            self.assertEqual(ref["s"], "pca-stats")
            self.assertIn(f"{m.group(4)} {m.group(3)}", ref["n"], path)
            self.assertIn(f"tonnage {t.group(1)} million PC/UMS tons, the unit the Authority names, which the atlas does not convert", ref["n"], path)
            self.assertIn("Fiscal year ending 30 September 2026", ref["n"], path)
            # the split of the earlier year goes with its year
            self.assertNotRegex(ref["n"], r"Neopanamax|Panamax|3,342|10,062")
        # the figure the statistics notice prints is the same one
        stats = next(r for pid, _, r in records() if r["kind"] == "statistics")
        self.assertIn(f"{m.group(1)} vessel transits", stats["text"])
        self.assertIn(f"{m.group(3)} of the year before", stats["text"])

    def test_the_other_passages_have_no_fiscal_year_figure_of_the_authority(self):
        for p in load(SPEC):
            if p["id"] != "panama":
                self.assertNotEqual((p.get("trafficRef") or {}).get("s"), "pca-stats", p["id"])


# ---------------------------------------------------------------------------------------------------------------- the saved pages

class SavedPages(unittest.TestCase):
    def test_every_quotation_is_on_its_saved_page_where_the_pages_are_on_the_machine(self):
        fixture = load(FIXTURE)
        files = sorted({p["saved"] for p in fixture["pages"]})
        found = {f: saved_pages.find(f) for f in files}
        present = [f for f in files if found[f]]
        if not present:
            self.skipTest(saved_pages.message(*files))
        missing = [f for f in files if f not in present]
        self.assertFalse(missing, f"only some of the saved pages are on this machine, missing: {missing}")
        for p in fixture["pages"]:
            with open(found[p["saved"]], encoding="utf-8", errors="replace") as fh:
                raw = fh.read()
            text = page_text(raw) if p["saved"].endswith(".html") else squash(html.unescape(raw))
            for q in p["quotes"]:
                self.assertTrue(squash(q) in text or q in raw, f"{p['url']}: {q!r} is not on the saved page {p['saved']}")

    def test_no_text_shares_a_run_of_more_than_five_words_with_its_saved_page(self):
        """Run only where the pages are saved: none saved, skipped; some saved and some not, failed with the missing ones named."""
        saved = {p["url"]: p["saved"] for p in load(FIXTURE)["pages"]}
        files = sorted({saved[r["page"]["url"]] for _, _, r in records()})
        found = {f: saved_pages.find(f) for f in files}
        missing = [f for f in files if not found[f]]
        if len(missing) == len(files):
            self.skipTest(saved_pages.message(*files))
        self.assertFalse(missing, f"only some of the saved pages are on this machine, missing: {missing}")
        pages = {}
        for name, path in found.items():
            with open(path, encoding="utf-8", errors="replace") as fh:
                raw = fh.read()
            pages[name] = page_text(raw) if name.endswith(".html") else squash(html.unescape(raw))
        self.assertEqual(copies((f"{pid}[{i}]", r["text"], r["page"]["url"], [pages[saved[r["page"]["url"]]]]) for pid, i, r in records()), [])


if __name__ == "__main__":
    unittest.main()
