"""What the crude oil customs tables say beside their gaps: the Iran and Malaysia caveats (sentences and figures of two EIA pages, read from
pipeline/cache/eia_crude_statements.json), the note of the importers table for a country whose imports are large against its own oil demand (Panama), and
the note of the United States row of the exporters table (customs districts, from pipeline/cache/us_crude_districts.json).

Each test starts from the files and asserts only what holds for every state the jobs can leave: a rule over the rows of the published file ("every importer
that passes the limits has the note and no other has") rather than a count; a text is compared with the cache it is read from, never with a figure typed
here. The texts are built in the tests from a made context where the real one needs raw files.

Mutations each of these tests catches: the Malaysia text keeping the hypothesis clause; a figure of the statements file altered by one digit; the date dropped;
`_above_production` called with `stated` for the Emirates; the ratio limit of the Panama note at 2.9; the tonnage limit dropped; the Iran sentence put in a flow
note; the registry's `use` or `access` of the Census file left unextended.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_crude_notes.py"
"""
import copy
import datetime
import html
import json
import os
import re
import sys
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
for sub in ("trade", "commodities", "freight"):
    sys.path.insert(0, os.path.join(ROOT, "pipeline", sub))
import caveats as C  # noqa: E402
import checks as K  # noqa: E402
import us_crude_districts as USD  # noqa: E402
import us_lpg as LPG  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "pipeline", "tests"))
import saved_pages  # noqa: E402

STATEMENTS = os.path.join(ROOT, "pipeline", "cache", "eia_crude_statements.json")
# the file names of the two EIA pages as saved when they were read; they are not in the repository, so the comparison with them runs only where SAVED_PAGES
# names a folder that holds them (saved_pages.py)
SAVED_IRAN = "iran_cab.html"
SAVED_MALAYSIA = "tie64544.html"
QUOTATIONS = os.path.join(ROOT, "pipeline", "tests", "fixtures", "eia_crude_quotations.json")
CRUDE = os.path.join(ROOT, "data", "commodities", "crude-oil.json")
CAVEATS = os.path.join(ROOT, "data", "freight", "caveats.json")
# the end of the sentence of a hypothesis, in the singular and in the plural of the entries of the registry
ESTABLISHED = "it is not established here."
# the words that begin a sentence that tells the reader what to do
IMPERATIVE = re.compile(r"^(see|click|select|use|note|check|read|compare|look|open|press|choose|refer|consider|take|find|go|try|add|remove|filter)\b", re.I)


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def long_date(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d.day} {d.strftime('%B')} {d.year}"


def squash(s):
    return " ".join(s.split())


def sentences(text):
    return [s for s in re.split(r"(?<=[.;])\s+(?=[A-Z])", text) if s]


def no_imperative(test, text, where):
    for s in sentences(text):
        test.assertIsNone(IMPERATIVE.match(s.strip()), f"{where}: {s[:80]}")


class FakeCtx:
    """What an entry of the registry reads of its context: the build year, the findings of the checks, the exports by origin and the flows by pair."""

    def __init__(self, y=2024, findings=None, exports=None):
        self.y, self.findings, self._ex = y, findings or {}, exports or {}

    def finding(self, check, **kw):
        return self.findings.get((check, kw.get("country")))

    def exports(self, g, o, y):
        return self._ex.get((o, y), 0.0)

    def flow(self, g, o, d, y):
        return 0.0


def k3(value, ratio, reference, level="flag", est=None):
    r = {"check": "K3", "level": level, "value": value, "ratio": ratio, "reference": reference}
    if est:
        r["est"] = est
    return r


def entry(cid):
    return next(e for e in C.REGISTRY if e[0] == cid)


class WithStatements:
    """Point the reader of the statements at a file for the length of a test, and put it back."""

    def __init__(self, path):
        self.path = path

    def __enter__(self):
        self.old = C.STATEMENTS_FILE
        C.STATEMENTS_FILE = self.path
        C._STATEMENTS.clear()

    def __exit__(self, *a):
        C.STATEMENTS_FILE = self.old
        C._STATEMENTS.clear()


class TheStatementsFile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s, cls.q = load(STATEMENTS), load(QUOTATIONS)

    def test_the_sentences_equal_the_quotations_of_the_fixture(self):
        s, q = self.s, self.q
        self.assertEqual(s["iran"]["exports"]["quote"], q["iran"]["exports"])
        self.assertEqual(s["iran"]["tracked"]["quote"], q["iran"]["tracked"])
        self.assertEqual(s["iran"]["china"]["quote"], q["iran"]["china"])
        self.assertEqual(s["malaysia"]["imports"]["quote"], q["malaysia"]["imports"])
        self.assertEqual(s["malaysia"]["cause"], q["malaysia"]["cause"])

    def test_the_addresses_dates_and_reading_day_equal_the_fixture(self):
        s, q = self.s, self.q
        self.assertEqual(s["iran"]["url"], q["iran"]["url"])
        self.assertEqual(s["malaysia"]["url"], q["malaysia"]["url"])
        self.assertEqual(long_date(s["iran"]["lastUpdated"]), long_date(datetime.datetime.strptime(q["iran"]["lastUpdated"], "%B %d, %Y").date().isoformat()))
        self.assertEqual(long_date(s["malaysia"]["date"]), long_date(datetime.datetime.strptime(q["malaysia"]["date"], "%B %d, %Y").date().isoformat()))
        self.assertEqual(s["malaysia"]["dataSource"], q["malaysia"]["dataSource"])
        self.assertEqual(long_date(s["read"]), q["read"])
        self.assertEqual(q["iran"]["read"], q["read"])
        self.assertEqual(q["malaysia"]["read"], q["read"])
        for page in (s["iran"]["url"], s["malaysia"]["url"]):
            self.assertTrue(page.startswith("https://www.eia.gov/"), page)

    def test_every_figure_is_in_its_sentence_with_the_word_that_qualifies_it(self):
        s = self.s
        for part in (s["iran"]["exports"], s["iran"]["china"]):
            word = f"{part['approx']} {part['v']:g}"
            self.assertIn(word, part["quote"])
            self.assertIn(str(part["y"]), part["quote"])
        t = s["iran"]["tracked"]
        self.assertIn(f"{t['v']:g} {t['u']}", t["quote"])
        self.assertIn(t["y"], t["quote"])
        self.assertIn(t["basis"], t["quote"])
        m = s["malaysia"]
        self.assertIn(f"{m['imports']['v']:g} {m['imports']['u']}", m["imports"]["quote"])
        self.assertIn(f"{m['production']['approx']} {m['production']['v']:g} {m['production']['u']}", m["imports"]["quote"])
        self.assertEqual(m["imports"]["y"], int(m["date"][:4]) - 1, "the article says last year")
        self.assertIn("last year", m["imports"]["quote"])
        self.assertIn("Bloomberg", m["dataSource"])

    def test_the_sentence_of_the_percentage_is_about_the_exports_that_the_text_names(self):
        c = self.s["iran"]["china"]
        self.assertIn(c["what"].split(",")[0].replace("of ", ""), c["quote"].replace("’", "'"))
        self.assertEqual(c["u"], "%")

    def test_the_cache_names_no_path_of_a_machine_and_no_field_saved(self):
        def walk(o, where):
            if isinstance(o, dict):
                for k, v in o.items():
                    self.assertNotEqual(k, "saved", where)
                    walk(v, f"{where}/{k}")
            elif isinstance(o, list):
                for i, v in enumerate(o):
                    walk(v, f"{where}/{i}")
            elif isinstance(o, str):
                self.assertNotRegex(o, r"^(/|[A-Za-z]:\\)|/tmp/|/home/|/audit/", where)
        walk(self.s, "")

    def test_the_quotations_are_in_the_saved_pages_when_they_are_on_the_machine(self):
        pages = {"iran": SAVED_IRAN, "malaysia": SAVED_MALAYSIA}
        found = {k: path for k, path in ((k, saved_pages.find(name)) for k, name in pages.items()) if path}
        if not found:
            self.skipTest(saved_pages.message(*pages.values()))
        for k, path in found.items():
            with open(path, encoding="utf-8", errors="replace") as f:
                t = f.read()
            t = re.sub(r"(?s)<(script|style)[^>]*>.*?</\1>", "", t)
            t = re.sub(r"(?s)<sup>.*?</sup>", "", t)
            plain = squash(html.unescape(re.sub(r"<[^>]+>", " ", t)).replace("\xa0", " ")).replace(" .", ".").replace(" ,", ",")
            quotes = {"iran": [self.q["iran"]["exports"], self.q["iran"]["tracked"], self.q["iran"]["china"]],
                      "malaysia": [self.q["malaysia"]["imports"], self.q["malaysia"]["cause"]]}[k]
            for sentence in quotes:
                self.assertIn(squash(sentence), plain, k)


class TheIranText(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = load(STATEMENTS)
        cls.base = FakeCtx(exports={("IRN", 2024): 0.0, ("IRN", C.REF_YEAR): 88.9})
        cls.text = entry("crude-irn")[6](cls.base)

    def test_the_text_has_every_figure_and_date_of_the_file_after_the_existing_sentence(self):
        i, t = self.s["iran"], self.text
        for part in (i["exports"], i["china"]):
            self.assertIn(f"{part['approx']} {part['v']:g}", t)
            self.assertIn(str(part["y"]), t)
        self.assertIn(f"{i['tracked']['v']:g} {i['tracked']['u']}", t)
        self.assertIn(i["tracked"]["y"], t)
        self.assertIn(long_date(i["lastUpdated"]), t)
        self.assertIn("EIA Country Analysis Brief: Iran", t)
        self.assertLess(t.index(ESTABLISHED), t.index("EIA estimates"))

    def test_it_says_whose_estimate_it_is_and_that_the_figures_stay_out_of_the_flows(self):
        self.assertIn("EIA estimates", self.text)
        self.assertIn("Vortexa data", self.text)
        self.assertIn("tanker tracking data", self.text)
        self.assertIn("the atlas does not put these figures in the flows", self.text)

    def test_the_entry_is_still_an_unrecorded_exports_entry_with_no_check(self):
        e = entry("crude-irn")
        self.assertEqual((e[1], e[2], e[3], e[4], e[5]), ("unrecorded", "crude-oil", "IRN", None, None))

    def test_the_text_does_not_exist_where_the_base_does_not(self):
        back = FakeCtx(exports={("IRN", 2024): 80.0, ("IRN", C.REF_YEAR): 88.9})
        self.assertIsNone(entry("crude-irn")[6](back))

    def test_without_the_file_the_text_is_what_it_was(self):
        with WithStatements(os.path.join(ROOT, "pipeline", "cache", "no_such_statements.json")):
            bare = entry("crude-irn")[6](self.base)
        self.assertTrue(self.text.startswith(bare))
        self.assertNotIn("EIA estimates", bare)
        self.assertTrue(bare.endswith(ESTABLISHED))
        with WithStatements(QUOTATIONS):  # a file of another shape
            self.assertEqual(entry("crude-irn")[6](self.base), bare)

    def test_the_published_entry_carries_the_sentence_and_no_flow_nor_lane_does(self):
        caveats = load(CAVEATS)
        if "crude-irn" in caveats:
            self.assertIn(self.text.split(ESTABLISHED)[1].strip()[:40], caveats["crude-irn"]["text"])
            self.assertEqual(caveats["crude-irn"]["kind"], "unrecorded")
        crude = load(CRUDE)
        for f in crude.get("flows", []):
            self.assertNotIn("Vortexa", f.get("n", ""), f"flow {f.get('o')} to {f.get('d')}")
        for t in ("production", "consumption", "reserves", "imports", "exports"):
            for r in (crude.get(t) or {}).get("rows", []):
                self.assertNotIn("Vortexa", r.get("n", ""), f"{t} {r['c']}")
        lanes = load(os.path.join(ROOT, "data", "freight", "lanes", "crude-oil.json"))
        self.assertNotIn("Vortexa", json.dumps(lanes))

    def test_no_sentence_tells_the_reader_what_to_do(self):
        no_imperative(self, self.text, "Iran")


class TheMalaysiaText(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = load(STATEMENTS)
        cls.ctx = FakeCtx(findings={("K3", "MYS"): k3(54.2, 2.27, 23.9)})
        cls.text = entry("crude-mys")[6](cls.ctx)

    def test_the_text_states_the_atlas_figures_and_then_the_cause_the_source_states(self):
        t, m = self.text, self.s["malaysia"]
        self.assertTrue(t.startswith("Crude oil exports of Malaysia in customs data (" + K._mt(54.2) + " in 2024, CEPII BACI) are 227% of its production ("
                                     + K._mt(23.9) + ", EIA International Energy Data)."))
        self.assertIn(f"\"{m['cause']}\"", t)
        self.assertTrue(t.index("EIA states") > t.index("EIA International Energy Data"))
        self.assertTrue(t.endswith(f"(EIA, Today in Energy, {long_date(m['date'])})."))

    def test_it_says_that_the_figures_of_the_sentence_are_chinas_customs_data_and_not_the_atlas_figures(self):
        m = self.s["malaysia"]
        self.assertIn("of China's imports from Malaysia", self.text)
        self.assertIn("from China's customs data and Bloomberg", self.text)
        self.assertIn(f"{m['imports']['v']:g} {m['imports']['u']}", self.text)
        self.assertIn(f"{m['production']['approx']} {m['production']['v']:g} {m['production']['u']}", self.text)
        self.assertIn(str(m["imports"]["y"]), self.text)
        self.assertNotRegex(self.text, r"(?i)\b(iranian|from iran)\b.*\bthe atlas's\b")

    def test_no_hypothesis_and_not_the_old_clause(self):
        self.assertNotIn(C.HYPOTHESIS, self.text)
        self.assertNotIn("plausible", self.text)
        self.assertNotIn("Blending", self.text)
        self.assertNotIn("ship-to-ship transfers,", self.text)

    def test_the_estimate_clause_stays_before_the_cause(self):
        t = entry("crude-mys")[6](FakeCtx(findings={("K3", "MYS"): k3(54.2, 2.27, 23.9, est=3.1)}))
        self.assertIn("of these exports are Atlas estimates from declared value.", t)
        self.assertLess(t.index("Atlas estimates"), t.index("EIA states"))

    def test_without_the_file_the_text_is_the_hypothesis_as_before(self):
        with WithStatements(os.path.join(ROOT, "pipeline", "cache", "no_such_statements.json")):
            bare = entry("crude-mys")[6](self.ctx)
        self.assertTrue(bare.endswith("declared as Malaysian after ship-to-ship transfers, " + C.HYPOTHESIS))
        self.assertNotIn("EIA states", bare)

    def test_a_file_with_no_bloomberg_in_its_data_source_gives_no_stated_cause(self):
        doc = load(STATEMENTS)
        doc["malaysia"]["dataSource"] = "China General Administration of Customs"
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "s.json")
            with open(p, "w", encoding="utf-8") as f:
                json.dump(doc, f)
            with WithStatements(p):
                t = entry("crude-mys")[6](self.ctx)
        self.assertTrue(t.endswith(C.HYPOTHESIS))

    def test_the_cause_is_a_statement_of_a_cited_source_and_the_rule_of_the_hypotheses_exempts_nothing_else(self):
        """The sentence of the old rule (test_clean) that contains "relabel" is exempt only when it holds a cause sentence of the statements file and names its source."""
        cause = self.s["malaysia"]["cause"]
        for s in self.text.split(". "):
            if "relabel" in s.lower():
                self.assertIn(cause.rstrip("."), s)
                self.assertIn("EIA", s)
        # a sentence with the word and no source is not covered
        loose = "Cargoes were relabeled in the country."
        self.assertNotIn(cause.rstrip("."), loose)

    def test_the_published_entry_when_it_is_active(self):
        caveats = load(CAVEATS)
        if "crude-mys" in caveats:
            t = caveats["crude-mys"]["text"]
            self.assertIn(f"\"{self.s['malaysia']['cause']}\"", t)
            self.assertNotIn("HYPOTHESIS", t)
            self.assertNotIn(C.HYPOTHESIS, t)

    def test_no_sentence_tells_the_reader_what_to_do(self):
        no_imperative(self, self.text, "Malaysia")


class TheEmiratesText(unittest.TestCase):
    """The Emirates entry has no statement of a cited source: its text is what it was, byte for byte."""

    def test_the_text_is_the_two_sentences_of_the_atlas_and_the_hypothesis(self):
        ctx = FakeCtx(findings={("K3", "ARE"): k3(184.0, 1.0, 183.0, level="watch", est=24.5)})
        t = entry("crude-are")[6](ctx)
        want = ("Crude oil exports of " + C.name("ARE") + " in customs data (" + K._mt(184.0) + " in 2024, CEPII BACI) are 100% of its production ("
                + K._mt(183.0) + ", EIA International Energy Data). " + K._mt(24.5) + " of these exports are Atlas estimates from declared value. "
                "Crude of other origins loaded or blended in the country and declared as Emirati " + C.HYPOTHESIS)
        self.assertEqual(t, want)
        self.assertNotIn("EIA states", t)

    def test_a_stated_cause_given_to_the_function_is_the_only_way_to_change_it(self):
        ctx = FakeCtx(findings={("K3", "ARE"): k3(184.0, 1.0, 183.0, level="watch")})
        plain = C._above_production("ARE", "watch", "X")(ctx)
        given = C._above_production("ARE", "watch", "X", stated=C._malaysia_statement)(ctx)
        self.assertTrue(plain.endswith("X " + C.HYPOTHESIS))
        self.assertNotEqual(plain, given)
        self.assertEqual(C._above_production("ARE", "watch", "X", stated=lambda: None)(ctx), plain)

    def test_the_registry_does_not_give_the_emirates_a_statement(self):
        import inspect
        src = inspect.getsource(sys.modules["caveats"])
        i = src.index('("crude-are"')
        self.assertNotIn("stated", src[i:src.index("\n", src.index("\n", i) + 1)])

    def test_the_published_text_when_the_entry_is_active(self):
        caveats = load(CAVEATS)
        if "crude-are" in caveats:
            t = caveats["crude-are"]["text"]
            self.assertTrue(t.endswith("declared as Emirati " + C.HYPOTHESIS), t)
            self.assertNotIn("EIA states", t)


# ------------------------------------------------------------------ Panama
import build_commodities as B  # noqa: E402


def made_frame(ratio, tonnes_mt, bpt=7.33, year=2024, producers=(), exports=0.0545, demand_year=2025):
    """A page with one importer of `tonnes_mt` Mt whose barrels a day are `ratio` times its demand, and a larger importer that is far below the limits."""
    days = 366 if B._isleap(year) else 365
    kbd = tonnes_mt * 1e6 * bpt / days / 1e3
    return {"imports": {"y": year, "rows": [{"c": "CHN", "v": 500.0}, {"c": "PAN", "v": tonnes_mt, "n": "16% of tonnage estimated from value"}]},
            "consumption": {"y": demand_year, "rows": [{"c": "CHN", "v": 17000.0}, {"c": "PAN", "v": kbd / ratio}]},
            "exports": {"y": year, "rows": [{"c": "CHN", "v": 2.0}] + ([{"c": "PAN", "v": exports}] if exports else [])},
            "production": {"y": 2025, "rows": [{"c": "CHN", "v": 4000.0}] + [{"c": c, "v": 1.0} for c in producers]}}, bpt


class ThePanamaNote(unittest.TestCase):
    def note(self, d):
        return next(r for r in d["imports"]["rows"] if r["c"] == "PAN").get("n", "")

    def test_the_limits_are_the_assumptions_that_the_method_states(self):
        with open(os.path.join(ROOT, "METHODOLOGY.md"), encoding="utf-8") as f:
            text = squash(f.read())
        i = text.index("**Causes stated by a source, and figures given beside a gap (crude oil).**")
        bullet = text[i:text.index("- **Pipeline gas tonnage**", i)]
        self.assertIn(f"{B.IMPORT_DEMAND_RATIO:g} times and {B.IMPORT_DEMAND_MIN_MT:g} Mt", bullet)
        self.assertIn("assumptions of the Atlas", bullet)
        self.assertIn("IMPORT_DEMAND_RATIO", bullet)
        self.assertIn("IMPORT_DEMAND_MIN_MT", bullet)

    def test_the_note_is_written_above_both_limits(self):
        d, bpt = made_frame(3.1, 11)
        self.assertGreater(3.1, B.IMPORT_DEMAND_RATIO)
        self.assertGreater(11, B.IMPORT_DEMAND_MIN_MT)
        self.assertEqual(B.import_over_demand(d, bpt), ["PAN"])
        self.assertIn("total oil demand", self.note(d))

    def test_no_note_at_a_ratio_under_the_limit(self):
        d, bpt = made_frame(2.9, 11)
        self.assertLess(2.9, B.IMPORT_DEMAND_RATIO)
        self.assertEqual(B.import_over_demand(d, bpt), [])
        self.assertEqual(self.note(d), "16% of tonnage estimated from value")

    def test_no_note_at_a_tonnage_under_the_limit(self):
        d, bpt = made_frame(3.1, 9)
        self.assertLess(9, B.IMPORT_DEMAND_MIN_MT)
        self.assertEqual(B.import_over_demand(d, bpt), [])
        self.assertEqual(self.note(d), "16% of tonnage estimated from value")

    def test_the_limits_themselves_are_not_above_themselves(self):
        d, bpt = made_frame(B.IMPORT_DEMAND_RATIO, B.IMPORT_DEMAND_MIN_MT + 1)
        self.assertEqual(B.import_over_demand(d, bpt), [])
        d, bpt = made_frame(B.IMPORT_DEMAND_RATIO + 0.1, B.IMPORT_DEMAND_MIN_MT)
        self.assertEqual(B.import_over_demand(d, bpt), [])

    def test_a_country_with_no_demand_row_has_no_note_and_nothing_raises(self):
        d, bpt = made_frame(3.1, 11)
        d["consumption"]["rows"] = [r for r in d["consumption"]["rows"] if r["c"] != "PAN"]
        self.assertEqual(B.import_over_demand(d, bpt), [])
        self.assertEqual(B.import_over_demand({}, bpt), [])

    def test_the_note_follows_the_existing_note_and_its_numbers_are_the_tables(self):
        d, bpt = made_frame(3.1, 11)
        B.import_over_demand(d, bpt)
        n = self.note(d)
        self.assertTrue(n.startswith("16% of tonnage estimated from value; Customs data record 11 Mt of crude oil imports by Panama in 2024 (CEPII BACI), "))
        kbd = 11e6 * bpt / 366 / 1e3
        dem = next(r["v"] for r in d["consumption"]["rows"] if r["c"] == "PAN")
        self.assertIn(f"{kbd:,.0f} thousand barrels a day at {bpt:.2f} barrels per tonne", n)
        self.assertIn(f"{kbd / dem:.1f} times its total oil demand of {dem:,.0f} thousand barrels a day (EIA, 2025)", n)
        self.assertIn("and 0.0545 Mt of exports", n)
        self.assertTrue(n.endswith(C.HYPOTHESIS))
        self.assertIn("passes through the country", n)
        self.assertIn("or is stored there and is declared as imports", n)

    def test_the_clause_on_the_table_of_production_is_written_only_while_it_has_no_row(self):
        d, bpt = made_frame(3.1, 11)
        B.import_over_demand(d, bpt)
        self.assertIn("; the EIA table of production has no row for it. ", self.note(d))
        d, bpt = made_frame(3.1, 11, producers=("PAN",))
        B.import_over_demand(d, bpt)
        self.assertNotIn("table of production", self.note(d))

    def test_an_importer_with_no_exports_row_says_so(self):
        d, bpt = made_frame(3.1, 11, exports=0)
        B.import_over_demand(d, bpt)
        self.assertIn("and no row in the exports table", self.note(d))

    def test_the_days_are_those_of_the_year_of_the_imports_table(self):
        d, bpt = made_frame(3.1, 11, year=2023)
        B.import_over_demand(d, bpt)
        self.assertIn(f"{11e6 * bpt / 365 / 1e3:,.0f} thousand barrels a day", self.note(d))

    def test_the_pipeline_is_named_only_while_the_gateway_rows_say_it_carries_crude(self):
        rows = B.GATEWAYS_ENERGY.G["PAN"]
        self.assertTrue(B.trans_panama_pipeline_carries_crude())
        d, bpt = made_frame(3.1, 11)
        B.import_over_demand(d, bpt)
        self.assertIn("(the Trans-Panama pipeline, which the atlas's port pages say carries crude oil)", self.note(d))
        saved = list(rows)
        try:
            rows[:] = [r for r in rows if r[0] != "PACHG"]
            self.assertFalse(B.trans_panama_pipeline_carries_crude())
            d, bpt = made_frame(3.1, 11)
            B.import_over_demand(d, bpt)
            self.assertNotIn("Trans-Panama", self.note(d))
        finally:
            rows[:] = saved
        # the row stays, with its type and the name of the pipeline, but its text no longer says that the pipeline carries crude
        try:
            chg = next(r for r in saved if r[0] == "PACHG")
            self.assertIn("carries crude", chg[6])
            rows[:] = [r if r[0] != "PACHG" else r[:6] + ("Caribbean end of the Trans-Panama pipeline",) + r[7:] for r in saved]
            row = next(r for r in rows if r[0] == "PACHG")
            self.assertIn("crude", row[2])
            self.assertIn("Trans-Panama pipeline", row[6])
            self.assertNotIn("carries crude", row[6])
            self.assertFalse(B.trans_panama_pipeline_carries_crude())
            d, bpt = made_frame(3.1, 11)
            B.import_over_demand(d, bpt)
            self.assertNotIn("Trans-Panama", self.note(d))
            self.assertIn("passes through the country", self.note(d))
        finally:
            rows[:] = saved
        self.assertTrue(B.trans_panama_pipeline_carries_crude())

    def test_the_pipeline_is_not_named_for_another_country(self):
        d, bpt = made_frame(3.1, 11)
        for t in ("imports", "consumption", "exports", "production"):
            for r in d[t]["rows"]:
                if r["c"] == "PAN":
                    r["c"] = "BRN"
        B.import_over_demand(d, bpt)
        n = next(r for r in d["imports"]["rows"] if r["c"] == "BRN")["n"]
        self.assertNotIn("Trans-Panama", n)
        self.assertIn("by " + B.cname("BRN"), n)

    def test_no_sentence_tells_the_reader_what_to_do(self):
        d, bpt = made_frame(3.1, 11)
        B.import_over_demand(d, bpt)
        no_imperative(self, self.note(d).split("; ", 1)[1], "Panama")

    def test_the_published_page_has_the_note_on_every_importer_over_the_limits_and_on_no_other(self):
        d = load(CRUDE)
        bpt = float(re.search(r"([0-9.]+) barrels per tonne", d["notes"][0]).group(1))
        days = 366 if B._isleap(d["imports"]["y"]) else 365
        demand = {r["c"]: r["v"] for r in d["consumption"]["rows"]}
        exports = {r["c"]: r["v"] for r in d["exports"]["rows"]}
        producers = {r["c"] for r in d["production"]["rows"]}
        passed = []
        for r in d["imports"]["rows"]:
            kbd = r["v"] * 1e6 * bpt / days / 1e3
            over = r["c"] in demand and r["v"] > B.IMPORT_DEMAND_MIN_MT and kbd / demand[r["c"]] > B.IMPORT_DEMAND_RATIO
            self.assertEqual(over, "total oil demand" in r.get("n", ""), r["c"])
            if not over:
                continue
            passed.append(r["c"])
            n = r["n"]
            self.assertIn(f"{r['v']:g} Mt of crude oil imports by {B.cname(r['c'])} in {d['imports']['y']} (CEPII BACI)", n)
            self.assertIn(f"{kbd:,.0f} thousand barrels a day at {bpt:.2f} barrels per tonne, {kbd / demand[r['c']]:.1f} times its total oil demand of "
                          f"{demand[r['c']]:,.0f} thousand barrels a day (EIA, {d['consumption']['y']})", n)
            self.assertEqual(f"{exports[r['c']]:g} Mt of exports" in n, r["c"] in exports)
            self.assertEqual("the EIA table of production has no row for it" in n, r["c"] not in producers)
            self.assertEqual("Trans-Panama" in n, r["c"] == "PAN" and B.trans_panama_pipeline_carries_crude())
        self.assertTrue(passed, "the published page has at least one importer over the limits")

    def test_the_rule_does_not_touch_a_table_figure(self):
        d, bpt = made_frame(3.1, 11)
        before = copy.deepcopy(d)
        B.import_over_demand(d, bpt)
        for t in before:
            self.assertEqual([r["v"] for r in d[t]["rows"]], [r["v"] for r in before[t]["rows"]])
        self.assertEqual([r["c"] for r in d["imports"]["rows"]], [r["c"] for r in before["imports"]["rows"]])


# ------------------------------------------------------------------ the United States row
class TheUnitedStatesNote(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = USD.load()

    def page(self):
        return {"exports": {"rows": [{"c": "SAU", "v": 300.0}, {"c": "USA", "v": 200.0}, {"c": "CAN", "v": 100.0}]}}

    def test_the_districts_and_the_shares_are_the_cache(self):
        d = self.page()
        text = B.us_crude_note(d, self.doc)
        top, total = self.doc["rows"][:3], self.doc["total"]
        self.assertTrue(text.startswith(f"Census Bureau export file, {self.doc['y']}, crude petroleum (HS {self.doc['hs']}), quantity in barrels by customs district: "))
        self.assertIn(f"{USD.sentence_case(top[0]['name'])} {top[0]['v'] / total:.1%} of {total / 1e6:,.0f} million barrels", text)
        for r in top[1:]:
            self.assertIn(f"{USD.sentence_case(r['name'])} {r['v'] / total:.1%}", text)
        if len(self.doc["rows"]) > 3:
            self.assertNotIn(USD.sentence_case(self.doc["rows"][3]["name"]) + " ", text)
        usa = next(r for r in d["exports"]["rows"] if r["c"] == "USA")
        self.assertEqual(usa["n"], text)

    def test_what_the_note_says_about_ports_and_the_atlas_choice(self):
        text = B.us_crude_note(self.page(), self.doc)
        self.assertIn("A district is the unit of the file; it gives no port.", text)
        self.assertIn("The atlas loads United States crude at Corpus Christi, a choice of its own that these figures neither confirm nor contradict.", text)
        self.assertIn("Atlas calc", text)
        no_imperative(self, text, "United States")

    def test_it_is_added_after_a_note_the_row_has_and_only_to_the_row_of_the_united_states(self):
        d = self.page()
        d["exports"]["rows"][1]["n"] = "A note."
        B.us_crude_note(d, self.doc)
        self.assertTrue(d["exports"]["rows"][1]["n"].startswith("A note; Census Bureau export file"))
        self.assertTrue(all("n" not in r for r in d["exports"]["rows"] if r["c"] != "USA"))

    def test_a_missing_cache_leaves_the_row_as_it_is(self):
        d = self.page()
        before = copy.deepcopy(d)
        self.assertIsNone(B.us_crude_note(d, None))
        self.assertEqual(d, before)
        saved = USD.load
        try:
            USD.load = lambda path=None: None
            self.assertIsNone(B.us_crude_note(d))
        finally:
            USD.load = saved
        self.assertEqual(d, before)

    def test_a_page_without_the_united_states_row_is_left_alone(self):
        d = {"exports": {"rows": [{"c": "SAU", "v": 300.0}]}}
        before = copy.deepcopy(d)
        self.assertIsNone(B.us_crude_note(d, self.doc))
        self.assertEqual(d, before)

    def test_the_published_row_carries_the_note_of_the_cache(self):
        d = load(CRUDE)
        usa = next((r for r in d["exports"]["rows"] if r["c"] == "USA"), None)
        if usa is None:
            self.skipTest("no row of the United States in the exports table")
        want = B.us_crude_note({"exports": {"rows": [{"c": "USA"}]}}, self.doc)
        self.assertIn(want, usa["n"])

    def test_no_value_in_dollars_is_in_the_note(self):
        text = B.us_crude_note(self.page(), self.doc)
        self.assertNotRegex(text, r"(?i)\busd\b|\bdollar|\$|vessel|shipping weight")


# ------------------------------------------------------------------ the registry
class TheRegistry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reg = {s["id"]: s for s in load(os.path.join(ROOT, "data", "sources.json"))}

    def test_the_two_eia_entries_name_the_new_uses(self):
        cab, tie = self.reg["eia-cab"], self.reg["eia-todayinenergy"]
        self.assertIn("Iran's crude oil exports and their share to China, beside the customs figures", cab["use"])
        self.assertTrue(cab["use"].startswith("A port named for a cargo in a country's brief"))
        self.assertIn("the cause that EIA states for the gap between China's imports from Malaysia and Malaysia's production (11 February 2025)", tie["use"])
        self.assertTrue(tie["use"].startswith("Production figures of a shale play"))

    def test_the_licence_of_eia_cab_keeps_its_text_and_reserves_one_use_without_a_closing_question(self):
        t = self.reg["eia-cab"]["licence"]
        self.assertTrue(t.startswith("Public domain (US Government publications are in the public domain and not subject to copyright, EIA Copyrights and Reuse)."))
        self.assertIn("the figures of the Iran brief that EIA bases on Vortexa tanker tracking data are quoted singly, with their date, in a warning of the crude oil page", t)
        self.assertIn("no page read says whether such estimates may be redistributed in a table or a file, and the atlas offers none.", t)
        self.assertFalse(t.rstrip().endswith("(terms to be confirmed)"))
        for pat in (r"terms to be confirmed", r"terms not read", r"\bnot read\b", r"no licen[cs]e (is )?stated", r"states no reuse terms", r"\bproprietary\b", r"^copyright\b"):
            self.assertIsNone(re.search(pat, t, re.I), pat)  # the patterns of web/src/lib/licence.ts: the entry still states a permission
        self.assertIsNotNone(re.search("public domain", t, re.I))

    def test_the_licence_of_eia_todayinenergy_is_unchanged(self):
        self.assertTrue(self.reg["eia-todayinenergy"]["licence"].startswith("Public domain, as the EIA states on its \"Copyrights and Reuse\" page"))

    def test_the_census_entry_says_what_the_builder_writes(self):
        c = self.reg["census-exports"]
        self.assertEqual(c["use"], B.CENSUS_USE)
        self.assertEqual(c["access"], B.CENSUS_ACCESS)
        self.assertEqual(c["licence"], B.CENSUS_LICENCE)
        # the years are the ones the readers write (the crude oil cache's `y`, the LPG reader's CENSUS_YEAR), not typed here
        doc = USD.load()
        self.assertIsNotNone(doc)
        self.assertIn(f"the quantity of United States crude oil exports (HS 2709) by customs district in {doc['y']}, as shares", c["use"])
        self.assertIn(doc["src"], c["access"])
        self.assertIn("and by pipeline/trade/us_crude_districts.py for crude oil", c["access"])
        self.assertTrue(c["use"].startswith(f"Quantity and vessel shipping weight of United States LPG exports in {LPG.CENSUS_YEAR}"))

    def test_the_registry_has_one_key_for_the_census_entry_in_the_fixes(self):
        with open(os.path.join(ROOT, "pipeline", "commodities", "build_commodities.py"), encoding="utf-8") as f:
            src = f.read()
        self.assertEqual(len(re.findall(r'^\s*"census-exports": \{"licence"', src, re.M)), 1)
        self.assertEqual(len(re.findall(r'"census-exports": \{', src)), 1)


class TheDocuments(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(os.path.join(ROOT, "METHODOLOGY.md"), encoding="utf-8") as f:
            cls.m = f.read()
        with open(os.path.join(ROOT, "docs", "UPDATING.md"), encoding="utf-8") as f:
            cls.u = " ".join(f.read().split())

    def test_the_new_bullet_follows_the_caveats_bullet_and_is_not_in_the_subsection_of_the_latest_months(self):
        lead = "- **Causes stated by a source, and figures given beside a gap (crude oil).**"
        i = self.m.index(lead)
        self.assertGreater(i, self.m.index("- **Caveats** (`pipeline/trade/caveats.py`"))
        self.assertLess(i, self.m.index("- **Pipeline gas tonnage**"))
        self.assertLess(i, self.m.index("### Latest months, as declared by the reporter"))
        self.assertEqual(self.m.count(lead), 1)

    def test_the_subheading_of_section_10_is_before_section_11(self):
        h = "### United States crude, by customs district"
        self.assertEqual(self.m.count(h), 1)
        self.assertGreater(self.m.index(h), self.m.index("## 10. Commodity pages"))
        self.assertLess(self.m.index(h), self.m.index("## 11. Infrastructure layer"))
        body = self.m[self.m.index(h):self.m.index("## 11. Infrastructure layer")]
        for phrase in ("A district is not a port", "The unit is the barrel", "December records only", "What the note does not say"):
            self.assertIn(phrase, body)

    def test_the_method_types_no_figure_of_the_two_pages(self):
        s = load(STATEMENTS)
        i = self.m.index("- **Causes stated by a source, and figures given beside a gap (crude oil).**")
        bullet = self.m[i:self.m.index("- **Pipeline gas tonnage**", i)]
        for v in (s["iran"]["exports"]["v"], s["iran"]["tracked"]["v"], s["iran"]["china"]["v"], s["malaysia"]["imports"]["v"], s["malaysia"]["production"]["v"]):
            self.assertIsNone(re.search(rf"(?<![\w.]){re.escape(f'{v:g}')}(?![\w.])\s*(million|%)", bullet), v)

    def test_the_notice_bullet_of_the_census_file_names_every_page_that_prints_something_from_it(self):
        with open(os.path.join(ROOT, "NOTICE.md"), encoding="utf-8") as f:
            raw = f.read()
        i = raw.index("- **US Census Bureau** (")
        bullet = " ".join(raw[i:raw.index("\n- **", i + 4)].split())
        head = bullet[:bullet.index("):")]
        for page in ("the LPG page", "the Crude oil page", "the United States country page"):
            self.assertIn(page, head)
        # the pages that print the crude oil note: the exporters table of the crude oil page and the profile of the United States
        note = next(r["n"] for r in load(CRUDE)["exports"]["rows"] if r["c"] == "USA")
        profile = load(os.path.join(ROOT, "data", "countries", "profiles", "USA.json"))
        self.assertIn(note, [r.get("n") for r in profile["exports"]])
        for words in ("crude petroleum (HS 2709)", "quantity in barrels", "customs district", "publishes no row of the file", "no copyright and no public domain",
                      "Data users who create their own estimates using data from disseminated tables and other data should cite the Census Bureau as the source of the original data only."):
            self.assertIn(words, bullet)
        self.assertIn("crude petroleum (HS 2709)", note)
        # what is said of the Census file; the last sentence of the bullet is about EIA's files, which are in the public domain
        census_part = bullet[:bullet.index("EIA's exports by destination")]
        self.assertNotRegex(census_part.replace("no copyright and no public domain", ""), r"(?i)public[- ]domain|open (data|licen[cs]e)|free to reuse")

    def test_the_maintenance_line_names_the_files_where_the_file_and_its_year_are_typed(self):
        for phrase in ("EXDB<yy>12.ZIP", "raw/census/exdb<yy>12", ".venv/bin/python -I pipeline/trade/us_crude_districts.py", "pipeline/trade/us_lpg.py",
                       "CENSUS_USE", "CENSUS_ACCESS", "pipeline/commodities/build_commodities.py", "pipeline/common/sources_table.py"):
            self.assertIn(phrase, self.u)
        for const in ("RAW_DIR", "ARCHIVE", "DETAIL", "LAYOUT", "READ"):
            self.assertTrue(hasattr(USD, const), const)
            self.assertIn(f"`{const}`", self.u)


if __name__ == "__main__":
    unittest.main()
