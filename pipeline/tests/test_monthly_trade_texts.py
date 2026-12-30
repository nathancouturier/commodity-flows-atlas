"""The words about the latest months of trade in the About window (AboutDialog.tsx) and in METHODOLOGY.md, against the constant the page prints.
The two new list items exist and are the ones the work added, the disclaimer of Eurostat's copyright notice is the constant of
web/src/lib/monthlyTrade.ts in every place that carries it, and the bullets that other tests pin word for word are untouched.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_monthly_trade_texts.py"
"""
import html
import json
import os
import re
import sys
import types
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "tests"))

import test_borders as TB  # noqa: E402
from dated import MONTH_NAMES, undated, without_factor_years, without_measurements  # noqa: E402


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as fh:
        return fh.read()


def flat(text):
    return " ".join(text.split())


def unspaced(text):
    """The text with no white space at all: a line of code is found however it is wrapped or spaced."""
    return "".join(text.split())


ABOUT = read("web", "src", "components", "AboutDialog.tsx")
MODULE = read("web", "src", "lib", "monthlyTrade.ts")
DISCLAIMER = re.search(r"MONTHLY_DISCLAIMER = '([^']+)'", MODULE).group(1)


def item(lead):
    """The text of the list item of AboutDialog.tsx that holds `lead`, as the page prints it: tags and braces resolved."""
    i = ABOUT.index(lead)
    li = ABOUT.rindex("<li>", 0, i)
    raw = ABOUT[li + len("<li>"):ABOUT.index("</li>", i)]
    raw = raw.replace("{MONTHLY_DISCLAIMER}", DISCLAIMER)
    return flat(html.unescape(re.sub(r"<[^>]+>", " ", raw)).replace(" ,", ",").replace(" .", "."))


class AboutItems(unittest.TestCase):
    def test_the_credit_is_a_list_item_of_the_attribution_after_the_trade_flows(self):
        i = ABOUT.index("<b>Latest months of trade.</b>")
        self.assertLess(ABOUT.index("<b>Trade flows.</b>"), i)
        self.assertLess(i, ABOUT.index("<b>Cocoa production.</b>"))
        # in the list "Attribution and notices"
        self.assertGreater(i, ABOUT.index("<h3>Attribution and notices</h3>"))
        text = item("<b>Latest months of trade.</b>")
        self.assertEqual(
            text,
            "Latest months of trade. Eurostat, Comext dataset DS-045409, customised by reporter, product and partner (the imports of the European Union and of its member states); "
            "the US Census Bureau's monthly export and import files (the Bureau is cited as the source of the original data only: the sums, the conversions and the estimates "
            "are the atlas's); UN Comtrade (India's imports, read by hand). Converted and summed by the atlas; the source line of each block gives the date its source was read. "
            + DISCLAIMER,
        )
        # the three sources of the monthly files are named, each by what it is
        for words in ("Eurostat, Comext dataset", "the US Census Bureau's monthly export and import files", "UN Comtrade (India's imports, read by hand)"):
            self.assertIn(words, text)

    def test_the_method_item_follows_the_bullet_on_the_classes_of_flows_by_mode(self):
        method = ABOUT[ABOUT.index("function MethodTabView()"):]
        classes = method.index("Each flow is classed from coastlines")
        mine = method.index("The latest months of some lanes are the monthly customs statistics")
        nxt = method.index("Sea lanes and benchmark routes follow")
        self.assertLess(classes, mine)
        self.assertLess(mine, nxt)
        # a list item of its own: the bullet before it ends where it did
        self.assertIn("known\" and no ship is drawn for it.\n        </li>\n        <li>\n          The latest months", method)
        self.assertEqual(
            item("The latest months of some lanes are the monthly customs statistics"),
            "The latest months of some lanes are the monthly customs statistics of one reporting country, as that country declares them, in net mass and all "
            "modes of transport; they are shown beside the yearly CEPII BACI figure and never added to it. "
            "A sum is the sum of the months that have a record, with the number of months it holds when that is under twelve; a month with no record is never a zero. "
            "The exports of the United States are domestic exports: goods of foreign origin shipped out again are not counted. "
            "Where the Census Bureau gives a volume in place of a mass, the atlas converts it to tonnes and labels the result an Atlas estimate. "
            "UN Comtrade marks part of the net weights of India as its own estimates, and the block says how large that part is.",
        )

    def test_the_two_items_state_a_fact_and_tell_the_visitor_nothing_to_do(self):
        for lead in ("<b>Latest months of trade.</b>", "The latest months of some lanes are the monthly customs statistics"):
            text = item(lead)
            self.assertNotRegex(text, r"\b(see|click|choose|select|try|please|should|you|your)\b", lead)
            self.assertNotRegex(text, r"\b(public domain|open licence|free to reuse)\b", lead)
            self.assertNotRegex(text, r"\d{4}-\d{2}", lead)

    def test_no_item_names_a_month_a_count_or_a_figure(self):
        for lead in ("<b>Latest months of trade.</b>", "The latest months of some lanes are the monthly customs statistics"):
            # the dataset's own code is the one number the credit holds
            text = item(lead).replace("DS-045409", "")
            self.assertNotRegex(text, r"\d", lead)

    def test_the_two_items_are_imported_constants_not_typed_disclaimers(self):
        self.assertIn("import { MONTHLY_DISCLAIMER } from '../lib/monthlyTrade';", ABOUT)
        self.assertEqual(ABOUT.count("{MONTHLY_DISCLAIMER}"), 1)
        self.assertNotIn(DISCLAIMER, ABOUT)


class Disclaimer(unittest.TestCase):
    def test_it_is_the_sentence_of_the_registry_the_notice_and_the_method_text(self):
        entry = [s for s in json.loads(read("data", "sources.json")) if s["id"] == "eurostat-comext"]
        self.assertEqual(len(entry), 1)
        self.assertIn(DISCLAIMER, entry[0]["licence"])
        self.assertIn(DISCLAIMER, flat(read("NOTICE.md")))
        self.assertIn(DISCLAIMER, flat(read("METHODOLOGY.md")))

    def test_it_is_one_sentence_that_says_who_is_not_responsible(self):
        self.assertTrue(DISCLAIMER.startswith("Eurostat is not responsible for"))
        self.assertTrue(DISCLAIMER.endswith("."))
        self.assertEqual(DISCLAIMER.count("."), 1)


class Methodology(unittest.TestCase):
    def setUp(self):
        text = read("METHODOLOGY.md")
        start = text.index("### Latest months, as declared by the reporter")
        self.sub = flat(text[start:text.index("\n## 2. ", start)])

    def test_the_lane_block_is_a_lead_of_the_subsection(self):
        self.assertIn("**The lane block.**", self.sub)
        block = self.sub[self.sub.index("**The lane block.**"):]
        block = block[:block.index("- **", 4)] if "- **" in block[4:] else block
        for phrase in (
            "the last twelve months",
            "the base year as the same reporter declared it",
            "an Atlas calc",
            "no figure",
            "fewer than three months",
            "on a lane with two reporters the line of each stands under its own strip of sums and carries the name of its reporter",
            "never added to, subtracted from or shown as a share of the yearly CEPII BACI figure",
        ):
            self.assertIn(phrase, block)

    def test_the_whole_subsection_types_no_month_no_count_and_no_ratio(self):
        """The subsection says "the latest month of the file", never a month; a number of series, lanes or groups is read from the files."""
        text = re.sub(r"https?://\S+", "", self.sub.replace("DS-045409", ""))
        outside_a_dated_sentence = re.sub(r"https?://\S+", "", undated(self.sub).replace("DS-045409", ""))
        outside_a_dated_sentence = without_factor_years(outside_a_dated_sentence)
        self.assertIsNone(re.search(rf"\b({MONTH_NAMES}) \d{{4}}\b", outside_a_dated_sentence), "a month typed")
        self.assertIsNone(re.search(r"\b20\d\d-\d\d\b", text), "an ISO month typed")
        self.assertIsNone(re.search(r"\b(?:19|20)\d\d\b", outside_a_dated_sentence), "a year typed")
        self.assertIsNone(re.search(r"\b\d[\d,.]*\s+(?:lanes?|groups?|series|requests?|codes?|partners?|reporters?|files?|months?|countries|pairs?)\b", text), "a count typed")
        self.assertIsNone(re.search(r"\b0\.\d+\b|\b\d+(?:\.\d+)?\s*%|\b\d+(?:\.\d+)?\s*(?:x|times)\b", without_measurements(text)), "a ratio or a share typed")

    def test_the_lane_block_lead_types_no_month_year_or_count(self):
        text = self.sub[self.sub.index("**The lane block.**"):]
        text = text[:text.index("- **", 4)]
        self.assertNotRegex(text, r"\d")


class MethodologyCommodityBlock(unittest.TestCase):
    """The lead of METHODOLOGY.md on the commodity page's table: what it lists, what it never does, and no figure typed."""

    def setUp(self):
        text = read("METHODOLOGY.md")
        start = text.index("### Latest months, as declared by the reporter")
        sub = flat(text[start:text.index("\n## 2. ", start)])
        at = sub.index("**The commodity block.**")
        rest = sub[at:]
        self.lead = rest[:rest.index("- **", 4)] if "- **" in rest[4:] else rest
        self.sub = sub

    def test_it_follows_the_lane_block(self):
        leads = re.findall(r"- \*\*([^*]+)\*\*", self.sub)
        self.assertEqual(leads[leads.index("The lane block.") + 1], "The commodity block.")

    def test_it_says_what_the_table_lists_and_that_the_partners_are_never_added(self):
        for phrase in (
            "ordered by the sum of their last twelve months, the largest first",
            "the sum of the base year as the same reporter declared it",
            "an Atlas calc on the reporter's own figures",
            "no figure",
            "never adds the partners together",
            "no total is printed",
            "the coverage line is an Atlas calc on the `cover` of the reporter",
            "CEPII BACI",
            "It is printed even where that share is small",
            "closed when the page opens",
            "offers no download",
        ):
            self.assertIn(phrase, self.lead)

    def test_it_says_how_the_table_prints_a_count_an_empty_window_and_the_two_marks(self):
        for phrase in (
            "how many of the twelve months have a figure, without the word \"months\"",
            "it is read aloud only",
            "a window with no month prints \"none recorded\" and no count under it",
            "the word \"no figure\" for a volume converted by the atlas",
            "carries a double dagger beside its base-year figure",
            "printed only when a row in view carries the mark",
            "the atlas does not establish why",
            "never the hover text of the cell alone",
            "carries a dagger beside the partner's name",
        ):
            self.assertIn(phrase, self.lead)

    def test_it_types_no_month_year_count_or_share(self):
        self.assertNotRegex(self.lead, r"\d")

    def test_it_tells_the_visitor_nothing_to_do(self):
        self.assertNotRegex(self.lead, r"\b(see|click|choose|select|please|you|your)\b")


# ---------------------------------------------------------------------------------------------------------------- the words agree
QUOTES = json.loads(read("pipeline", "tests", "fixtures", "customs_terms_quotations.json"))
ENTRY = [s for s in json.loads(read("data", "sources.json")) if s["id"] == "eurostat-comext"][0]
LANE_SOURCE = read("web", "src", "components", "MonthlyTrade.tsx")


def notice_bullet():
    """The bullet of NOTICE.md that credits Eurostat Comext: from its bold lead to the next bullet."""
    text = read("NOTICE.md")
    start = text.index("- **Eurostat Comext**")
    return flat(text[start:text.index("\n- **", start + 4)])


def methodology_subsection():
    text = read("METHODOLOGY.md")
    start = text.index("### Latest months, as declared by the reporter")
    return flat(text[start:text.index("\n## 2. ", start)])


def lead(sub, name):
    """The text of one lead of the subsection, up to the next lead."""
    at = sub.index(f"**{name}**")
    rest = sub[at:]
    return rest[:rest.index("- **", 4)] if "- **" in rest[4:] else rest


def function_source(name, until):
    """The source of a component of MonthlyTrade.tsx, from its declaration to the next declaration named `until`."""
    start = LANE_SOURCE.index(name)
    return flat(LANE_SOURCE[start:LANE_SOURCE.index(until, start)])


def module_source(name):
    """The source of an exported function of web/src/lib/monthlyTrade.ts, from its declaration to the closing brace at the start of a line."""
    start = MODULE.index(f"export function {name}(")
    return flat(MODULE[start:MODULE.index("\n}\n", start)])


class TheWordsAgree(unittest.TestCase):
    """The places that say what the layer is: the lane block, the commodity block, the About credit and the Method item, METHODOLOGY's subsection,
    NOTICE.md's bullet and the registry entry. A sentence of the registry is quoted from the page it names; every other place quotes it again from the
    same fixture or from the constant of web/src/lib/monthlyTrade.ts, so that nothing is typed twice."""

    @classmethod
    def setUpClass(cls):
        cls.registry = flat(" ".join(ENTRY[k] for k in ("name", "licence", "update", "access", "use")))
        cls.notice = notice_bullet()
        cls.sub = methodology_subsection()
        cls.credit = item("<b>Latest months of trade.</b>")
        cls.method_item = item("The latest months of some lanes are the monthly customs statistics")
        # the note of every source line (the group, the flow, what the atlas did, the date read, the stale months) is written once, by sourceNote of
        # web/src/lib/monthlyTrade.ts, which the component's srcNote calls for the three blocks; the source line itself is the component Src (the reporter's
        # source, with the atlas beside it for a converted volume)
        cls.note = function_source("function srcNote", "function Sums") + " " + " ".join(module_source(n) for n in ("sourceNote", "volumeNote", "domesticClause"))
        cls.gaps = module_source("gapText")
        cls.lane = function_source("function Sums", "export function LaneMonthly") + " " + cls.note
        cls.commodity = function_source("function PartnerTable", "export function CommodityMonthly") + " " + function_source("export function CommodityMonthly", "\n}\n") + " " + cls.note
        cls.definition = re.search(r'MONTHLY_DEFINITION = "([^"]+)"', MODULE).group(1)

    # -- the dataset's name and the three quoted sentences
    def test_the_dataset_is_named_the_same_way_in_every_place(self):
        name = ENTRY["name"]
        code = re.search(r"DS-\d+", name).group(0)
        custom = "customised by reporter, product and partner"
        title = re.search(r'"([^"]+)"', read("NOTICE.md")[read("NOTICE.md").index("- **Eurostat Comext**"):]).group(1)
        self.assertIn(title, name, "the dataset's title is the registry's")
        self.assertIn(custom, name)
        self.assertIn(f'dataset {code}, "{title}", {custom}', self.notice)
        self.assertIn(f"Comext dataset {code}, {custom}", self.credit)
        self.assertIn(f"dataset {code}", self.sub)
        self.assertIn("Eurostat Comext", name)
        self.assertEqual(self.credit.count(code), 1)
        # the source line of both blocks takes the registry's own name: the page prints the entry, it does not type one
        self.assertIn("<SourceLine", LANE_SOURCE)
        self.assertIn("<SourcesLine", LANE_SOURCE)
        self.assertNotIn(code, LANE_SOURCE)
        self.assertNotIn("Comext", LANE_SOURCE)
        self.assertNotIn(code, MODULE)
        self.assertNotIn("Comext", MODULE)

    def test_the_three_quoted_sentences_are_whole_in_the_registry_the_notice_and_methodology(self):
        s = QUOTES["sentences"]
        for place, text in (("registry", ENTRY["licence"]), ("NOTICE.md", self.notice), ("METHODOLOGY.md", self.sub)):
            text = flat(text)
            for key in ("reuse", "modification", "disclaimer", "citation"):
                self.assertIn(s[key], text, f"{place}: {key}")
            self.assertIn(f"{s['modification']} {s['disclaimer']}", text, f"{place}: the sentence and its disclaimer, whole")
            self.assertIn(QUOTES["page"], text, f"{place}: the address of the page")
            self.assertIn("1 December 2026", text, f"{place}: the date read")

    def test_the_about_window_reaches_the_quoted_sentences_through_the_registry(self):
        # the Sources tab prints the licence text of every entry as it is; the credit adds the dataset and the disclaimer, and says where the date is
        self.assertIn("<LicenceText text={s.licence} />", ABOUT)
        self.assertIn(QUOTES["sentences"]["disclaimer"], ENTRY["licence"])
        self.assertIn("the source line of each block gives the date its source was read", self.credit)

    # -- the disclaimer
    def test_the_disclaimer_is_the_constant_everywhere_it_is_printed_or_quoted(self):
        self.assertEqual(DISCLAIMER, QUOTES["atlas"]["disclaimer"])
        for place, text in (("registry", ENTRY["licence"]), ("NOTICE.md bullet", self.notice), ("METHODOLOGY.md Terms", lead(self.sub, "Terms.")), ("About credit", self.credit)):
            self.assertEqual(flat(text).count(DISCLAIMER), 1, place)
        # the three blocks (a lane with one reporter, a lane with two, the commodity page's table) print what the source asks for (disclaimerFor:
        # Eurostat's sentence under Eurostat's figures only), once each, after their source line, and none types the words
        self.assertEqual(LANE_SOURCE.count("{disclaimer && "), 3)
        self.assertNotIn("is not responsible", LANE_SOURCE)
        self.assertNotIn("MONTHLY_DISCLAIMER", LANE_SOURCE, "the constant is the library's, asked of the source")
        one = LANE_SOURCE[LANE_SOURCE.index("function MonthlyOne"):LANE_SOURCE.index("function ReadingRow")]
        self.assertLess(one.index("<Src"), one.index("{disclaimer && "))
        two = LANE_SOURCE[LANE_SOURCE.index("function MonthlyTwo"):LANE_SOURCE.index("export function LaneMonthly")]
        self.assertEqual(two.count("{disclaimer && "), 1, "the two declarations of a lane print the disclaimer once, for the reporter whose source asks for it")
        self.assertLess(two.rindex("<Src"), two.index("{disclaimer && "), "after both source lines")
        table = LANE_SOURCE[LANE_SOURCE.index("export function CommodityMonthly"):]
        self.assertLess(table.rindex("groupsShown.map"), table.index("{disclaimer && "))
        self.assertLess(LANE_SOURCE.index("<SourcesLine"), LANE_SOURCE.rindex("{disclaimer && "))
        lib = read("web", "src", "lib", "monthlyTrade.ts")
        self.assertIn("return source === 'eurostat-comext' ? MONTHLY_DISCLAIMER : null;", lib, "only the source whose terms ask for it")

    def test_the_atlas_statement_of_the_conversion_is_the_same_in_the_registry_and_the_notice(self):
        statement = QUOTES["atlas"]["statement"]
        self.assertIn(statement, ENTRY["licence"])
        self.assertIn(statement, self.notice)
        # the methodology says the same thing in its own words, and the three blocks print it in their source line
        self.assertIn("converts the unit and sums months and codes", lead(self.sub, "Terms."))
        self.assertEqual(len(re.findall(r"converted to \$\{[a-z.]+\} and summed by the atlas", MODULE)), 1, "written once, in the note that the three blocks print")
        self.assertEqual(len(re.findall(r"converted to .* and summed by the atlas", LANE_SOURCE)), 0, "the component types no note of its own")
        self.assertEqual(len(re.findall(r"\bsourceNote\(", LANE_SOURCE)), 1, "the component's note is the module's, called once")
        self.assertEqual(len(re.findall(r"function srcNote\(", LANE_SOURCE)), 1)
        for block in ("function MonthlyOne", "function MonthlyTwo", "function GroupMonthly"):
            self.assertIn("srcNote(", function_source(block, "\n}\n"), f"{block} prints the note")
        self.assertIn("converted and summed by the atlas", self.credit)

    # -- the facts every place that states them states in the same words
    FACTS = {
        "the figures are the reporter's own declaration": {
            "registry": r"The series are declarations of EU member states",
            "notice": r"as those reporters declared them",
            "method": r"as declared by the reporter",
            "method-item": r"as that country declares them",
            "lane": r"declares them",
            "commodity": r"Each reporter declares its own trade",
        },
        "net mass, all modes of transport": {
            "registry": r"net mass",
            "notice": r"in net mass and all modes of transport",
            "method": r"net mass, all modes of transport",
            "method-item": r"in net mass and all modes of transport",
            "lane": r"in net mass and all modes of transport",
        },
        "imports, by country of origin": {
            "registry": r"imports of the member states and of the European Union by country of origin",
            "notice": r"imports of the member states of the European Union, and of the Union as a bloc, by country of origin",
            "method": r"Imports by country of origin",
            "lane": r"imports by country of origin",
            "commodity": r"imports by country of origin",
        },
        "never added to the yearly CEPII BACI flows": {
            "registry": r"never added to them",
            "notice": r"never adds them to those",
            "method": r"never summed with it, subtracted from it or shown as a share of it",
            "method-item": r"never added to it",
            "lane": r"not added to the CEPII BACI figure",
            "commodity": r"are not added to the BACI flows",
        },
        "not reconciled with the other side's declaration": {
            "method": r"not a reconciled flow",
            "lane": r"Not reconciled with the other side's declaration",
            "commodity": r"are not reconciled with the other side's",
        },
        "the date the dataset was read is printed": {
            "notice": r"the date the cache was read",
            "method": r"the date the dataset was accessed",
            "credit": r"the date its source was read",
            "lane": r"readText\(rep\.read\)",
            "commodity": r"readText\(rep\.read\)",
        },
    }

    def places(self):
        return {"registry": self.registry, "notice": self.notice, "method": self.sub, "method-item": self.method_item, "credit": self.credit,
                "lane": self.lane, "commodity": self.commodity + " " + self.definition}

    def test_each_shared_fact_is_stated_in_the_same_words_in_every_place_that_states_it(self):
        places = self.places()
        missing = []
        for fact, where in self.FACTS.items():
            for place, pattern in where.items():
                if not re.search(pattern, places[place]):
                    missing.append(f"{fact}: {place}: /{pattern}/")
        self.assertEqual(missing, [])

    def test_the_methodology_lead_on_each_block_says_what_the_block_prints(self):
        # the lane block's note and the lead of METHODOLOGY name the same three figures and the same limit
        lane = lead(self.sub, "The lane block.")
        for words in ("the sum of the last twelve months", "the sum of the base year as the same reporter declared it", "the change", "no figure", "date the dataset was accessed"):
            self.assertIn(words, lane)
        for words in ("Last 12 months", "same source", "Change"):
            self.assertIn(words, self.lane)
        # the line under the chart that names the months with no figure says "no quantity recorded", and "no figure" for an estimate; a sum no month backs says none recorded
        for words in ("No quantity recorded", "No figure"):
            self.assertIn(words, self.gaps)
        self.assertIn("none recorded", MODULE)
        for words in ("no quantity recorded", "none recorded", "no figure"):
            self.assertIn(words, lane)
        commodity = lead(self.sub, "The commodity block.")
        for words in ("Latest months, as declared", "closed when the page opens", "never adds the partners together", "no total is printed"):
            self.assertIn(words, commodity)
        self.assertIn("Latest months, as declared", self.commodity)


# ---------------------------------------------------------------------------------------------------------------- what the repository keeps, said three times
REGISTRY = {e["id"]: e for e in json.loads(read("data", "sources.json"))}
MONTHLY_FILE = {e["id"]: e for e in json.loads(read("pipeline", "freight", "sources_monthly_trade.json"))}


def piece(text, start, end):
    """The text of ``text`` from the one place that ``start`` occurs to the end of ``end`` after it: an anchor, never a number of characters."""
    assert text.count(start) == 1, f"{start!r} must occur once"
    i = text.index(start)
    return text[i: text.index(end, i) + len(end)]


class TheStatementOfWhatTheRepositoryKeeps(unittest.TestCase):
    """For each of the three customs sources the registry entry, NOTICE.md and METHODOLOGY.md say the same thing of what the repository keeps of the
    source's answers. The statement is read from the registry and each other place must hold it word for word: an edit of one of the three alone fails."""

    # (the entry, the first words of the statement, its last words)
    STATEMENTS = [
        ("eurostat-comext", "The repository keeps Eurostat's answers", "of these answers."),
        ("eurostat-comext", "The owner decided on 3 December 2026", "with the source acknowledged."),
        ("census-trade-monthly", "The cache that the repository keeps holds", "no value in dollars is kept."),
        ("comtrade-monthly", "The repository keeps the atlas's sums", "a folder that git ignores."),
        ("comtrade-monthly", "No file, no download, no CSV", "of these figures is offered."),
        ("comtrade-monthly", "The atlas shows these figures as a free", "not to ask for one."),
    ]

    @classmethod
    def setUpClass(cls):
        cls.notice = flat(read("NOTICE.md"))
        cls.method = methodology_subsection()

    def test_each_statement_is_in_the_registry_in_notice_and_in_methodology_word_for_word(self):
        for entry, start, end in self.STATEMENTS:
            said = flat(piece(REGISTRY[entry]["licence"], start, end))
            self.assertGreater(len(said), 60, entry)
            self.assertIn(said, self.notice, f"NOTICE.md lacks the statement of {entry} that begins {start!r}")
            self.assertIn(said, self.method, f"METHODOLOGY.md lacks the statement of {entry} that begins {start!r}")

    def test_the_statements_say_what_is_kept_and_what_is_not_offered(self):
        eurostat = flat(piece(REGISTRY["eurostat-comext"]["licence"], *self.STATEMENTS[0][1:]))
        for words in ("as received", "a description file beside it names the source", "with the source acknowledged", "the lane files that the pages read",
                      "leaves out", "keeps every row of the others", "offers no download, CSV or static page"):
            self.assertIn(words, eurostat)
        # the site prints the licence text of the registry: it names no file of the repository and no name of the code; they are in the entry's
        # `access`, which the site does not print, and in the two documents, after the statement
        self.assertIsNone(re.search(r"pipeline/|data/|[A-Z]{3,}_[A-Z_]+|\.json\b|\.gz\b|\.py\b", REGISTRY["eurostat-comext"]["licence"]))
        for words in ("pipeline/cache/monthly_comext.csv.gz", "pipeline/cache/monthly_comext_meta.json", "data/freight/lanes-monthly"):
            self.assertIn(words, REGISTRY["eurostat-comext"]["access"])
            self.assertIn(words, self.notice)
            self.assertIn(words, self.method)
        census = flat(piece(REGISTRY["census-trade-monthly"]["licence"], *self.STATEMENTS[2][1:]))
        for words in ("no record of them", "ten-digit code", "no value in dollars is kept"):
            self.assertIn(words, census)
        comtrade = flat(piece(REGISTRY["comtrade-monthly"]["licence"], *self.STATEMENTS[3][1:]))
        for words in ("atlas's sums", "kept apart", "20,000 rows", "git ignores"):
            self.assertIn(words, comtrade)

    def test_no_text_names_a_floor_of_the_reader_and_the_reader_has_none(self):
        """The reader of Eurostat's answers keeps every row of a partner that the table names: no document, no registry field and no module names a
        floor on the size of a series, and the sentence of METHODOLOGY.md says what is kept."""
        import inspect
        import fetch_comext
        import monthly_codes
        self.assertFalse(hasattr(monthly_codes, "MIN_KT_KEPT"))
        self.assertEqual(list(inspect.signature(fetch_comext.parse).parameters), ["answer", "a2"], "parse() takes the answer alone, no set of lane origins")
        for words in ("MIN_KT_KEPT", "under the floor", "below the floor", "origin of a lane at that reporter"):
            self.assertNotIn(words, fetch_comext.__doc__, "the reader's own description names no floor")
        entry = REGISTRY["eurostat-comext"]
        for where, text in (("the registry's licence", entry["licence"]), ("the registry's access", entry["access"]), ("the registry's use", entry["use"]),
                            ("NOTICE.md", self.notice), ("METHODOLOGY.md", self.method)):
            for words in ("MIN_KT_KEPT", "under a small floor", "no partner whose total", "under that floor", "that no lane of the atlas uses"):
                self.assertNotIn(words, flat(text), f"{where} names a floor of the reader")
        sentence = piece(self.method, "The reader keeps every row of every partner", "hold the small series too.")
        self.assertIn("whatever the size of its series", sentence)
        self.assertIn("base-year sums of the comparison", sentence)

    def test_the_reading_of_the_un_comtrade_page_names_both_places_where_the_sums_are_shown(self):
        """The atlas shows its sums of UN Comtrade's records on the lane pages and, on a commodity page, in India's table under the fold whose title
        the component prints: the sentence that states the atlas's reading of UN Comtrade's page names both, in the registry and in the two documents."""
        title = re.search(r'<Section fold latest title="([^"]+)"', read("web", "src", "components", "MonthlyTrade.tsx")).group(1)
        place = f'the table of India\'s origins under "{title}" on a commodity page'
        for text, where in ((flat(REGISTRY["comtrade-monthly"]["licence"]), "the registry"), (self.notice, "NOTICE.md"), (self.method, "METHODOLOGY.md")):
            self.assertEqual(text.count("short table on a lane page"), 1, where)
            lane = text.index("short table on a lane page")
            sentence = text[text.rindex("The atlas reads", 0, lane): text.index(". ", lane)]
            self.assertIn(place, sentence, where)
        self.assertIn(place, flat(REGISTRY["comtrade-monthly"]["use"]))
        self.assertIn(place, flat(piece(self.notice, "- **UN Comtrade, monthly imports of India**", "never added to them.")))

    def test_the_owner_decisions_are_the_two_of_3_december_2026_and_no_other(self):
        text = " ".join(REGISTRY[i]["licence"] for i in ("eurostat-comext", "census-trade-monthly", "comtrade-monthly"))
        decisions = re.findall(r"[Tt]he owner decided on ([^,.]*?\d{4})[^.]*\.", text)
        self.assertEqual(sorted(set(decisions)), ["3 December 2026"])
        self.assertEqual(len(decisions), 2, "one decision about Eurostat's answers, one about asking the United Nations")

    def test_the_two_places_of_the_registry_agree(self):
        for i in ("eurostat-comext", "census-trade-monthly", "comtrade-monthly"):
            self.assertEqual(MONTHLY_FILE[i], REGISTRY[i], i)

    def test_the_marker_of_the_terms_stays_at_the_end_of_both_licence_texts_and_no_permission_is_named(self):
        for i in ("eurostat-comext", "comtrade-monthly"):
            self.assertTrue(REGISTRY[i]["licence"].rstrip().endswith("(terms to be confirmed)"), i)
        licence = read("web", "src", "lib", "licence.ts")
        for i in ("eurostat-comext", "census-trade-monthly", "comtrade-monthly", "comtrade"):
            self.assertNotRegex(REGISTRY[i]["licence"], r"(?i)public" + r"\s+domain|CC BY|CC0|Etalab|ODbL|open licen[cs]e", i)
        self.assertIn("terms to be confirmed", licence.lower())


class TheKeyParagraph(unittest.TestCase):
    """What the documents say of the key of UN Comtrade's free account: the same sentence in the four places, with no date, no owner, no proxy and no secret."""

    SENTENCE = "A free UN Comtrade account is needed for a reading by hand; the key is kept outside the repository and written in no file"
    FORBIDDEN = re.compile(r"(?i)\bowner\b|proxy|secret|network|environment|\b(?:19|20)\d\d\b|" + MONTH_NAMES)

    def places(self):
        """(place, the sentence as that place prints it, its first letter folded)."""
        out = [("the registry", REGISTRY["comtrade-monthly"]["key"]),
               ("the table of sources", next(l for l in read("DATA_SOURCES.md").splitlines() if l.startswith("- `comtrade-monthly`:")).split(": ", 1)[1].rstrip("."))]
        for name, text in (("NOTICE.md", read("NOTICE.md")), ("METHODOLOGY.md", read("METHODOLOGY.md")), ("docs/UPDATING.md", read("docs", "UPDATING.md"))):
            hit = re.search(r"(?i)a free UN Comtrade account is needed[^.]*?written in no file", flat(text))
            self.assertIsNotNone(hit, name)
            out.append((name, hit.group(0)))
        return out

    def test_the_sentence_is_the_same_in_every_place(self):
        for place, text in self.places():
            self.assertEqual(text[0].upper() + text[1:], self.SENTENCE, place)

    def test_the_sentence_carries_no_date_no_owner_no_proxy_and_no_secret(self):
        for place, text in self.places():
            self.assertIsNone(self.FORBIDDEN.search(text), f"{place}: {text}")

    def test_the_lead_of_the_updating_section_does_not_say_where_the_key_lives_beyond_the_sentence(self):
        raw = read("docs", "UPDATING.md")
        lead_text = piece(raw, "No workflow, cron line, status source or staleness rule exists for it.", "on a machine that holds the key:")
        self.assertIn("A free UN Comtrade account is needed", lead_text)
        self.assertIsNone(re.search(r"(?i)\bowner\b|proxy|secret|cloud|environment", lead_text), lead_text)

    def test_no_text_about_un_comtrade_holds_a_key(self):
        # the shape of a key of the service: 32 hexadecimal characters; looked for in each text that speaks of UN Comtrade (a document holds other identifiers of that shape)
        bullets = lambda text: [b for b in re.split(r"\n(?=- \*\*)", text) if b.startswith("- **UN Comtrade")]
        texts = {
            "the registry": json.dumps([REGISTRY["comtrade-monthly"], REGISTRY["comtrade"]]),
            "the table of sources": "\n".join(l for l in read("DATA_SOURCES.md").splitlines() if "comtrade" in l.lower()),
            "NOTICE.md": "\n".join(bullets(read("NOTICE.md"))),
            "METHODOLOGY.md": "\n".join(bullets(read("METHODOLOGY.md"))),
            "docs/UPDATING.md": piece(read("docs", "UPDATING.md"), "### Latest months of trade: UN Comtrade, India", "\n## "),
            "the meta of the cache": read("pipeline", "cache", "monthly_comtrade_meta.json"),
            "the figures of the tin page": read("pipeline", "cache", "comtrade_tin_china.json"),
        }
        for place, text in texts.items():
            self.assertTrue(text.strip(), place)
            self.assertIsNone(re.search(r"\b[0-9a-f]{32}\b", text), place)


class TheWordsAboutTheUnitedNationsAreTheirsAndNotAnAddress(unittest.TestCase):
    """The sentences of the United Nations' pages that the registry, NOTICE.md and METHODOLOGY.md quote are typed once in a fixture and are in each of them;
    when SAVED_PAGES names the folder that holds the saved copies of the two pages, each is compared with its page."""

    UN = json.loads(read("pipeline", "tests", "fixtures", "un_terms_quotations.json"))

    @classmethod
    def setUpClass(cls):
        cls.places = {"registry": flat(REGISTRY["comtrade-monthly"]["licence"]), "NOTICE.md": flat(read("NOTICE.md")), "METHODOLOGY.md": methodology_subsection()}

    @staticmethod
    def folded(text):
        return " ".join(text.replace("“", '"').replace("”", '"').replace("’", "'").replace("‘", "'").split())

    def test_the_quoted_sentences_are_in_the_registry_in_notice_and_in_methodology(self):
        agreement = self.UN["agreement"]["sentences"]
        terms = self.UN["terms_of_use"]["sentences"]
        # the registry quotes the passage of section 5 that forbids and the passage of section 11, whole; the sentence of clause (a) of the terms of use, whole
        wanted = {"the agreement's section 5": agreement["usage_prohibited"], "the agreement's section 11": agreement["entire_agreement"], "clause (a)": terms["clause_a"]}
        for place, text in self.places.items():
            for what, sentence in wanted.items():
                self.assertIn(sentence, text, f"{place}: {what}")
            self.assertIn(self.UN["agreement"]["page"], text, f"{place}: the address of the agreement")
            self.assertIn(self.UN["terms_of_use"]["page"], text, f"{place}: the address of the terms of use")
            director = agreement["usage_requests"].split("directed to ", 1)[1].rstrip(":")
            self.assertIn(f'"{director}"', text, f"{place}: the office that receives requests, named and never an address")

    def test_no_file_prints_an_address_for_requests_for_permission(self):
        for rel in (("NOTICE.md",), ("METHODOLOGY.md",), ("DATA_SOURCES.md",), ("data", "sources.json"), ("pipeline", "tests", "fixtures", "un_terms_quotations.json"),
                    ("docs", "UPDATING.md"), ("README.md",)):
            self.assertIsNone(re.search(r"[\w.+-]+@[\w.-]*\bun\.org\b", read(*rel), re.I), "/".join(rel))

    def test_no_paragraph_of_the_three_customs_sources_prints_any_e_mail_address(self):
        """The three registry entries (and the tin entry), the customs bullets of NOTICE.md and the subsection of METHODOLOGY.md: no address at all, on any domain.
        NOTICE.md holds one address of another source elsewhere in the file, so the file is not scanned whole."""
        notice = read("NOTICE.md")
        bullets = []
        for lead_in in ("- **Eurostat Comext**", "- **UN Comtrade** (", "- **US Census Bureau** (", "- **US Census Bureau, monthly export files**", "- **UN Comtrade, monthly imports of India**"):
            self.assertEqual(notice.count(lead_in), 1, lead_in)
            at = notice.index(lead_in)
            nxt = notice.find("\n- **", at + 4)
            bullets.append((lead_in, notice[at:nxt if nxt > 0 else len(notice)]))
        places = [(f"registry {i}", json.dumps(REGISTRY[i], ensure_ascii=False)) for i in ("eurostat-comext", "census-trade-monthly", "comtrade-monthly", "comtrade")]
        places += [(f"mirror {i}", json.dumps(MONTHLY_FILE[i], ensure_ascii=False)) for i in ("eurostat-comext", "census-trade-monthly", "comtrade-monthly")]
        places += [(f"NOTICE.md {name}", text) for name, text in bullets] + [("METHODOLOGY.md", methodology_subsection())]
        for name, text in places:
            self.assertIsNone(re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", text), name)

    def test_each_sentence_is_on_the_saved_copy_of_its_page(self):
        import saved_pages as SP
        names = [self.UN["agreement"]["saved"], self.UN["terms_of_use"]["saved"]]
        for name in names:
            self.assertEqual(os.path.basename(name), name, "a bare file name, never a path")
        paths = SP.require(self, *names)
        checked = 0
        for key, path in zip(("agreement", "terms_of_use"), paths):
            with open(path, encoding="utf-8") as fh:
                page = self.folded(fh.read())
            for name, sentence in self.UN[key]["sentences"].items():
                self.assertIn(self.folded(sentence), page, f"{key}: {name}")
                checked += 1
        self.assertEqual(checked, len(self.UN["agreement"]["sentences"]) + len(self.UN["terms_of_use"]["sentences"]))


# ---------------------------------------------------------------------------------------------------------------- the cache names its source, the status file its jobs
sys.path.insert(0, os.path.join(ROOT, "pipeline"))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "trade"))
import fetch_comext as FC  # noqa: E402
from common import changes as CHANGES  # noqa: E402


class TheMetaOfTheEurostatCache(unittest.TestCase):
    def test_the_committed_meta_names_the_source_the_reader_writes(self):
        meta = json.loads(read("pipeline", "cache", "monthly_comext_meta.json"))
        self.assertEqual(meta["source"], FC.META_SOURCE)
        for words in ("Eurostat", FC.DATASET, "customised by reporter, product and partner", "as received", "hundreds of kilograms", '"read"'):
            self.assertIn(words, meta["source"])

    def test_every_writing_of_the_cache_puts_the_source_in_the_meta(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            for meta in ({}, {"window_from": FC.WINDOW_FROM, "source": "another words"}, {"window_from": FC.WINDOW_FROM}):
                cache = FC.Cache({}, dict(meta) if meta else None)
                cache.meta.pop("source", None)
                csv_path, meta_path = os.path.join(tmp, "c.csv.gz"), os.path.join(tmp, "m.json")
                FC.write_cache(cache, csv_path, meta_path)
                with open(meta_path, encoding="utf-8") as fh:
                    self.assertEqual(json.load(fh)["source"], FC.META_SOURCE)

    def test_a_new_cache_has_the_source_before_anything_is_written(self):
        self.assertEqual(FC.Cache().meta["source"], FC.META_SOURCE)


class TheJobsOfTheStatusFile(unittest.TestCase):
    def test_the_committed_jobs_are_what_the_workflow_files_give(self):
        doc = json.loads(read("data", "_status", "changes.json"))
        self.assertEqual(doc["jobs"], CHANGES.jobs())

    def test_the_annual_job_names_the_two_customs_sources_it_reads_and_the_weekly_ones_do_not(self):
        by_id = {j["id"]: j for j in json.loads(read("data", "_status", "changes.json"))["jobs"]}
        self.assertIn("eurostat-comext", by_id["update-annual"]["sources"])
        self.assertIn("census-trade-monthly", by_id["update-annual"]["sources"])
        for sid in ("update-prices", "update-portwatch"):
            self.assertNotIn("eurostat-comext", by_id[sid]["sources"])
            self.assertNotIn("census-trade-monthly", by_id[sid]["sources"])
        self.assertNotIn("comtrade-monthly", json.dumps(by_id), "UN Comtrade is read by hand: no job names it")

    def test_the_readme_row_of_the_annual_workflow_names_the_monthly_customs_step(self):
        row = next(l for l in read("README.md").splitlines() if l.startswith("| `update-annual.yml`"))
        workflow = read(".github", "workflows", "update-annual.yml")
        step = re.search(r"- name: (Read the monthly customs statistics)\n", workflow).group(1)
        self.assertIn(f'"{step}"', row)
        self.assertIn("update_monthly_trade.py", row)
        self.assertIn("by hand and by no workflow", row)


# ---------------------------------------------------------------------------------------------------------------- the fixtures hold no path and no answer of a service
FIXTURES = os.path.join(ROOT, "pipeline", "tests", "fixtures")
QUOTATION_FIXTURES = ("customs_terms_quotations.json", "census_terms_quotations.json", "un_terms_quotations.json", "eia_api_terms_quotations.json")
# the folders of a machine that an author worked on and the two common nouns of such work; written in pieces so that this file does not hold the words it searches for
WORKING_FOLDER_WORDS = (r"/tmp/" "claude", r"audit/" "work", r"\bthe " "brief\\b", r"\bthe " "orchestrator\\b")
FILES_WITHOUT_A_WORKING_FOLDER = ("test_monthly_trade.py", "test_comtrade_builder.py", "test_comtrade_monthly.py", "test_monthly_trade_texts.py", "test_census_first_load.py",
                                  "test_census_imports.py", "saved_pages.py", "test_eia_api_terms.py", "test_eia_api.py", "test_eia_spot_window.py",
                                  "test_weekly_prices_job.py")


def strings(node):
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for k, v in node.items():
            yield k
            yield from strings(v)
    elif isinstance(node, list):
        for v in node:
            yield from strings(v)


class TheFixturesAndTheTestsNameNoWorkingFolder(unittest.TestCase):
    def test_a_fixture_of_quotations_names_its_saved_copies_by_bare_file_names(self):
        for name in QUOTATION_FIXTURES:
            doc = json.loads(read("pipeline", "tests", "fixtures", name))
            found = 0

            def walk(node):
                nonlocal found
                if isinstance(node, dict):
                    for k, v in node.items():
                        if k == "saved" or k == "saved_pages":
                            for copy_name in ([v] if isinstance(v, str) else v.values()):
                                found += 1
                                self.assertEqual(os.path.basename(copy_name), copy_name, f"{name}: {copy_name}")
                                self.assertNotIn("\\", copy_name)
                        walk(v)
                elif isinstance(node, list):
                    for v in node:
                        walk(v)
            walk(doc)
            self.assertGreater(found, 0, name)
            for text in strings(doc):
                self.assertNotRegex(text, r"(?<![\w.:])/(?:tmp|home|root|Users|var|mnt)/", f"{name}: a path of a machine")

    def test_no_test_file_of_the_customs_sources_names_a_working_folder_or_the_work_that_made_it(self):
        for name in FILES_WITHOUT_A_WORKING_FOLDER:
            text = read("pipeline", "tests", name)
            # the paths of the temporary folders that the tests make themselves are made with tempfile, never typed
            self.assertNotRegex(text, "|".join(WORKING_FOLDER_WORDS), name)

    def test_the_saved_pages_are_found_through_one_variable_with_no_default_and_a_skip_that_says_what_to_set(self):
        import saved_pages as SP
        text = read("pipeline", "tests", "saved_pages.py")
        self.assertEqual(SP.VARIABLE, "SAVED_PAGES")
        self.assertIsNone(re.search(r"environ\.get\(VARIABLE,\s*[\"'][^\"']", text), "a default that names a folder")
        old = os.environ.pop(SP.VARIABLE, None)
        try:
            self.assertEqual(SP.folders(), [])
            self.assertIsNone(SP.find("a.txt"))
            self.assertIn(SP.VARIABLE, SP.message("a.txt"))

            class Case:
                skipped = None

                def skipTest(self, why):
                    self.skipped = why
                    raise unittest.SkipTest(why)
            case = Case()
            with self.assertRaises(unittest.SkipTest):
                SP.require(case, "a.txt")
            self.assertIn("a.txt", case.skipped)
            import tempfile
            with tempfile.TemporaryDirectory() as one, tempfile.TemporaryDirectory() as two:
                with open(os.path.join(two, "a.txt"), "w", encoding="utf-8") as fh:
                    fh.write("x")
                os.environ[SP.VARIABLE] = one + os.pathsep + two
                self.assertEqual(SP.find("a.txt"), os.path.join(two, "a.txt"))
                self.assertEqual(SP.require(case, "a.txt"), [os.path.join(two, "a.txt")])
        finally:
            if old is None:
                os.environ.pop(SP.VARIABLE, None)
            else:
                os.environ[SP.VARIABLE] = old


class NoFixtureHoldsARowOfAnAnswerOfUnComtrade(unittest.TestCase):
    """The atlas commits no row of an answer of UN Comtrade, whatever its size: the one fixture with the shape of the answers is made of values written for the test, and so are
    the rows that test_counted_twice.py makes for the second reader (the yearly declarations of both sides), whose tracked cache holds sums only."""

    def test_a_fixture_with_comtrade_in_its_name_says_its_rows_are_made_up_and_names_no_sitting(self):
        names = [n for n in os.listdir(FIXTURES) if "comtrade" in n.lower()]
        self.assertTrue(names, "the test of the reader needs a fixture of the shape")
        for name in names:
            doc = json.loads(read("pipeline", "tests", "fixtures", name))
            self.assertIn("made up", doc.get("about", ""), name)
            self.assertNotIn("read", doc, f"{name}: a date read is the date of a sitting")
            self.assertNotIn("request", doc, f"{name}: an address asked is the address of a sitting")
            self.assertNotIn("request", json.dumps(doc).lower().replace("requested", ""), f"{name}: no address of a request")

    def test_the_old_fixture_made_of_a_real_answer_is_gone(self):
        self.assertFalse(os.path.exists(os.path.join(FIXTURES, "comtrade_answer_excerpt.json")))
        self.assertNotIn("comtrade_answer_excerpt", read("pipeline", "tests", "test_comtrade_monthly.py"))

    def test_no_tracked_file_other_than_the_reader_the_tests_and_the_shape_holds_a_field_of_an_answer(self):
        import subprocess
        out = subprocess.run(["git", "grep", "-l", "-e", "isNetWgtEstimated", "-e", "refPeriodId", "-e", "partner2Code"], cwd=ROOT, capture_output=True, text=True).stdout.split()
        allowed = {"pipeline/trade/fetch_comtrade.py", "pipeline/trade/comtrade_tin.py", "pipeline/cache/monthly_comtrade_meta.json",
                   "pipeline/trade/fetch_comtrade_mirror.py", "pipeline/tests/test_counted_twice.py", "pipeline/tests/test_two_codes.py",
                   "pipeline/tests/test_comtrade_monthly.py", "pipeline/tests/test_comtrade_builder.py", "pipeline/tests/test_monthly_trade_texts.py",
                   "pipeline/tests/fixtures/comtrade_answer_shape.json", "pipeline/trade/monthly_codes.py", "docs/UPDATING.md", "METHODOLOGY.md", "NOTICE.md"}
        self.assertEqual([f for f in out if f not in allowed and not f.startswith("pipeline/tests/__pycache__")], [])


class PinnedBullets(unittest.TestCase):
    """The two bullets that test_borders.py pins verbatim are not touched by the new items."""

    def test_the_first_bullet_of_the_method_tab(self):
        self.assertEqual(TB.jsx_text(TB.about_item("Trade flows between countries come from")), TB.FIRST_BULLET)

    def test_the_known_limits_bullet(self):
        self.assertEqual(TB.known_limits_bullet(), TB.BULLET)


import zipfile  # noqa: E402

import fetch_census_monthly as FM  # noqa: E402
import monthly_codes as MC  # noqa: E402


class WhatTheDocumentsSayOfTheReadersAgainstTheCode(unittest.TestCase):
    """Sentences of the registry (which the About window prints), of NOTICE.md, METHODOLOGY.md and docs/UPDATING.md that state a fact of the code."""

    @classmethod
    def setUpClass(cls):
        cls.notice = flat(read("NOTICE.md"))
        cls.method = flat(read("METHODOLOGY.md"))
        cls.updating = flat(read("docs", "UPDATING.md"))

    def test_the_volume_groups_said_to_be_shown_are_the_ones_the_builder_publishes(self):
        use = flat(REGISTRY["census-trade-monthly"]["use"])
        shown = use[use.index("the exports of crude oil"):use.index("shown as an Atlas estimate")]
        rest = use[use.index("shown as an Atlas estimate"):]
        names = {"crude-oil": "crude oil", "lng": "liquefied natural gas", "lpg": "liquefied petroleum gas"}
        self.assertEqual(set(names), set(MC.VOLUME_GROUPS), "a name for every group the reader takes in its own unit")
        for group, words in names.items():
            self.assertEqual(words in shown, group in MC.PUBLISHED_VOLUME_GROUPS, f"{group}: said to be shown as an estimate")
            if group not in MC.PUBLISHED_VOLUME_GROUPS:
                self.assertIn(f"the exports of {words} are read into the working file and give no monthly series", rest)
        self.assertTrue(set(MC.VOLUME_GROUPS) - set(MC.PUBLISHED_VOLUME_GROUPS) or "give no monthly series" not in use)

    def test_the_files_read_again_in_a_run_are_counted_by_flow(self):
        words = {1: "one file", 2: "two files", 3: "three files", 4: "four files", 5: "five files", 6: "six files"}[FM.MAX_DOWNLOADS]
        for text, where in ((flat(REGISTRY["census-trade-monthly"]["update"]), "the registry"), (self.method, "METHODOLOGY.md"), (self.updating, "docs/UPDATING.md")):
            self.assertIn(f"at most {words} of each flow a run", text, where)
            self.assertNotIn(f"at most {words} a run", text, where)

    def test_the_fixture_of_the_bureaus_own_records_is_said_where_the_cache_is_described(self):
        with zipfile.ZipFile(os.path.join(ROOT, "pipeline", "tests", "fixtures", "census_export_records_2609.zip")) as z:
            detail = [n for n in z.namelist() if n.upper().endswith("EXP_DETL.TXT")]
            self.assertEqual(len(detail), 1)
            records = sum(1 for line in z.open(detail[0]) if line.strip())
        for text, where in ((flat(REGISTRY["census-trade-monthly"]["licence"]), "the registry"), (self.notice, "NOTICE.md")):
            self.assertIn(f"{records} records of two ten-digit codes cut from the", text, where)
            self.assertIn("kept for tests only", text, where)
        licence = flat(REGISTRY["census-trade-monthly"]["licence"])
        self.assertLess(licence.index("no value in dollars is kept."), licence.index(f"{records} records of two ten-digit codes"))

    def test_the_page_the_atlas_relies_on_is_named(self):
        for text, where in ((flat(REGISTRY["comtrade-monthly"]["licence"]), "the registry"), (self.notice, "NOTICE.md")):
            self.assertIn("The atlas reads UN Comtrade's page on re-dissemination as covering a chart and a short table on a lane page", text, where)
            self.assertNotIn("The atlas reads the first page", text, where)
        self.assertIn("The atlas reads the page on re-dissemination as covering a chart and a short table on a lane page", self.method)
        # no sentence turns the policy page into a permission given to the atlas
        for text, where in ((flat(REGISTRY["comtrade-monthly"]["licence"]), "the registry, monthly"), (flat(REGISTRY["comtrade"]["licence"]), "the registry, tin"),
                            (self.notice, "NOTICE.md"), (self.method, "METHODOLOGY.md")):
            self.assertIsNone(re.search(r"re-dissemination (allows|permits|authorises|authorizes)|as allowing a chart", text), where)

    def test_the_tin_entry_says_what_the_tracked_file_keeps(self):
        tin = json.loads(read("pipeline", "cache", "comtrade_tin_china.json"))
        year = next(iter(tin["years"].values()))
        self.assertEqual((set(year), len(year["top"])), ({"world", "myanmar", "top"}, 5), "the shape the sentence describes")
        self.assertTrue({"t", "usd", "est"} <= set(year["top"][0]))
        words = "China's declared total and the figures of Myanmar and of the five largest origins as UN Comtrade gives them"
        self.assertIn("pipeline/cache/comtrade_tin_china.json keeps, for each year read, " + words, flat(REGISTRY["comtrade"]["access"]))
        self.assertGreaterEqual(self.notice.count(words), 2)
        self.assertIn("the full statement is in the entry comtrade-monthly", read("pipeline", "commodities", "build_commodities.py"),
                      "the entry the builder would add carries the registry's sentence on the two texts read on 3 December 2026")

    def test_the_lead_on_the_checks_points_at_a_lead_that_exists(self):
        self.assertNotIn("the previous lead", self.method)
        self.assertIn("the band of the comparison with the yearly flows (see **The band and the exceptions**) is a check of the build, not of the reading", self.method)
        self.assertIn("- **The band and the exceptions.**", read("METHODOLOGY.md"))

    def test_the_section_of_the_monthly_step_names_both_sources_it_reads(self):
        raw = read("docs", "UPDATING.md")
        a = raw.index("### Latest months of trade: the monthly customs step")
        first = flat(raw[a:raw.index("**What it reads, and from where.**", a)])
        self.assertIn("reads Eurostat's monthly imports and the US Census Bureau's monthly export and import files again", first)
        what = flat(raw[raw.index("**What it reads, and from where.**", a):raw.index("\n\n", raw.index("**What it reads, and from where.**", a))])
        title = re.search(r"^### (Latest months of trade: the US Census Bureau's monthly export files and import files)", raw, re.M).group(1)
        self.assertIn(f'the section "{title}" describes below', what)

    def test_no_module_of_the_monthly_layer_speaks_for_the_owner(self):
        # a decision of the owner is cited in the documents, where the tests hold it against PROGRESS.md; a limit the atlas set itself is called that
        for rel in ("pipeline/trade/fetch_comtrade.py", "pipeline/trade/fetch_comext.py", "pipeline/trade/fetch_census_monthly.py", "pipeline/trade/monthly_codes.py",
                    "pipeline/trade/update_monthly_trade.py", "pipeline/freight/build_lanes_monthly.py"):
            self.assertIsNone(re.search(r"\bowner\b", read(*rel.split("/")), re.I), rel)


def published_reporters():
    """{registry source id: (the reporters' names, the flows)} read from the group files of the layer, for the reporters that monthly_codes publishes."""
    import glob
    sys.path.insert(0, os.path.join(ROOT, "pipeline", "trade"))
    import monthly_codes as MC
    found = {}
    for path in sorted(glob.glob(os.path.join(ROOT, "data", "freight", "lanes-monthly", "*.json"))):
        doc = json.load(open(path, encoding="utf-8"))
        for r in doc.get("reporters", []) if isinstance(doc, dict) else []:
            names, flows = found.setdefault(r["s"], (set(), set()))
            names.add(r.get("name") or r["r"])
            flows.add(r["f"])
    return found, MC.PUBLISHED_REPORTERS


class MethodologyLead(unittest.TestCase):
    """The first paragraph of the section names every reporter of the layer and the flow each declares."""

    @classmethod
    def setUpClass(cls):
        text = read("METHODOLOGY.md")
        start = text.index("### Latest months, as declared by the reporter")
        cls.first = flat(text[start:text.index("\n- **", start)])

    def test_it_names_each_reporter_of_the_files_and_its_flows(self):
        found, published = published_reporters()
        # one source of the files for each reporter that the builder publishes: a reporter added to one and not to the other is seen here
        self.assertEqual(len(found), len(published), (sorted(found), published))
        for source, (names, flows) in found.items():
            if len(names) > 1:
                # the member states and the bloc: the paragraph names the Union and says imports, whatever the member states are
                self.assertIn("European Union", self.first)
                self.assertEqual(flows, {"M"}, "the reporters of the Union declare imports")
                continue
            (name,) = names
            self.assertIn(name, self.first, source)
            if flows == {"M", "X"}:
                self.assertIn(f"{name} (its imports and its exports", self.first)
            else:
                self.assertIn("its imports", self.first)
        # each source of the files is named by the paragraph as the publisher it is
        for words in ("Eurostat's Comext", "monthly files of the Census Bureau", "UN Comtrade"):
            self.assertIn(words, self.first)

    def test_it_does_not_name_the_union_as_the_only_reporter(self):
        self.assertNotIn("For the lanes that end in a member state of the European Union", self.first)
        self.assertNotIn("the importers' own monthly customs", self.first)


class MethodologySaysWhatTheBlocksPrint(unittest.TestCase):
    """What the lane block, the commodity block and section 17 say of the words and the tables of the blocks, against the page's own constants."""

    @classmethod
    def setUpClass(cls):
        cls.sub = methodology_subsection()
        cls.lane = lead(cls.sub, "The lane block.")
        cls.commodity = lead(cls.sub, "The commodity block.")
        text = flat(read("METHODOLOGY.md"))
        cls.s17 = text[text.index("## 17. What assistive technology gets"):text.index("## 18. ")]
        cls.not_loaded = re.search(r"const NOT_LOADED = '([^']+)'", LANE_SOURCE).group(1)
        cls.head = re.search(r"export function baseHead\([^)]*\): string \{\s*return est \? `([^`]+)` : `([^`]+)`;", MODULE)

    def test_the_header_of_the_base_year_is_the_page_s(self):
        # the page writes "<year>, same source" for an estimate and "<year> as declared" for a declaration; the commodity block says both
        self.assertIsNotNone(self.head)
        est, declared = self.head.groups()
        self.assertEqual((est, declared), ("${base}, same source", "${base} as declared"))
        self.assertIn('"<year> as declared"', self.commodity)
        self.assertIn('"<year>, same source"', self.commodity)
        self.assertIn('"against <year>, same source"', self.commodity)
        self.assertIn('"against <year>, same source"', self.s17)
        self.assertIn('"against <year> as declared"', self.s17)

    def test_the_estimate_and_the_ratio_are_printed_as_the_blocks_say(self):
        self.assertIn("x.toFixed(2)", MODULE)
        self.assertIn("with two decimals", self.lane)
        self.assertIn("two significant digits", self.lane)
        self.assertIn("computed from the sums before they are rounded", self.lane)
        self.assertIn("Computed from the sums before they are rounded to two significant digits", MODULE)
        self.assertIn("two significant digits", self.commodity)

    def test_the_sentence_about_the_goods_of_foreign_origin_is_in_the_lane_block_and_under_the_table(self):
        self.assertIn("Not counted here: the exports of goods of foreign origin shipped out again, which the Census Bureau records apart.", MODULE)
        for text in (self.lane, self.commodity):
            self.assertIn("goods of foreign origin shipped out again", text)
            self.assertIn("**Domestic and foreign exports**", text)
        self.assertIn("an estimated", self.lane)
        # the page prints it in the three places
        self.assertEqual(len(re.findall(r"<Foreign ", LANE_SOURCE)), 3)

    def test_the_failure_sentence_is_the_page_s_and_is_in_the_lane_block_and_the_commodity_block(self):
        self.assertEqual(self.not_loaded, "The latest months could not be loaded.")
        for text in (self.lane, self.commodity):
            self.assertIn(f'"{self.not_loaded}"', text)
            self.assertIn("status region", text)

    def test_section_17_names_the_table_of_the_monthly_chart(self):
        at = self.s17.index("The monthly chart of the \"Latest months\" block")
        para = self.s17[at:self.s17.index("The weekly charts", at)]
        for words in ("hidden table", "one column for each declaration", "\"Note\" column", "\"none recorded\"", "\"no figure\"", "\"Atlas estimate\""):
            self.assertIn(words, para)
        # the page asks for it, and the words of its notes are the library's
        self.assertEqual(len(re.findall(r"\btable\b[^=]*notes=\{notes\}|\n\s*table\n\s*notes=\{notes\}", LANE_SOURCE)), 2)
        self.assertIn("export function monthNotes", MODULE)


class FocusOfARowOfSection17(unittest.TestCase):
    """Section 17 says that the heading of a page that a key opened takes the focus from a button that stays, and from a row that leaves the document with the page it was in.
    The paragraph follows the rule of web/src/lib/pageFocus.ts, of web/src/lib/store.ts and of DetailPanel.tsx: when that rule changes, this fails and the paragraph is written again."""

    @classmethod
    def setUpClass(cls):
        text = flat(read("METHODOLOGY.md"))
        s17 = text[text.index("## 17. What assistive technology gets"):text.index("## 18. ")]
        at = s17.index("**A row that leaves with its page.**")
        # the paragraph of the row: from its lead to the end of the sentence that names the file
        end = "`web/src/lib/pageFocus.ts` holds the one rule that every page follows."
        cls.para = s17[at:s17.index(end, at) + len(end)]

    def test_the_paragraph_says_the_rule_in_the_present_tense(self):
        for words in (
            "A button that stays",
            "a row of \"Top exporters\" of a commodity page",
            "the name of a reporter or of a partner in a \"Latest months\" block",
            "leaves the document with that page, and the focus is then on the body",
            "`keyboardActivated` still counts the key when the element that held the focus has left the document and nothing else has taken the focus, and the heading takes it",
            "The store ends the key itself (`endKey`) before it applies the address of a move in the history, or an edited one",
        ):
            self.assertIn(words, self.para)
        self.assertNotRegex(self.para, r"\b(will|should|fixed|not yet|no longer|was|were)\b")

    def test_it_is_the_rule_of_the_code(self):
        page_focus = read("web", "src", "lib", "pageFocus.ts")
        # the key stands while the focus is where it was, or while nothing holds it because the element that held it has left the document;
        # a focus that moved anywhere else is read as a visitor who went elsewhere
        self.assertIn("heldBy = typeof document === 'undefined' ? null : document.activeElement;", page_focus)
        rule = page_focus[page_focus.index("export function keyboardActivated("):page_focus.index("export function endKey()")]
        self.assertIn("document.activeElement === heldBy) return true;", rule)
        self.assertIn("return !heldBy.isConnected && focusIdle();", rule)
        self.assertEqual(rule.count("return "), 3, "the bound, the focus where it was, the element that has left: no other answer")
        store = read("web", "src", "lib", "store.ts")
        navigate = store[store.index("function onNavigate() {"):store.index("export const routeFinderOpen")]
        self.assertLess(navigate.index("endKey();"), navigate.index("applyHash(st);"))
        detail = read("web", "src", "components", "DetailPanel.tsx")
        self.assertIn("document.activeElement === keyHeld.current", detail)
        self.assertIn("keyHeld.current = document.activeElement;", detail)
        # the two kinds of row the paragraph names are the ones that select a page from inside a page
        self.assertIn("select({ kind: 'country', id: rep.r })", LANE_SOURCE)
        self.assertIn("select({ kind: 'country', id: r.p })", LANE_SOURCE)


TENTHS = {1: "a tenth", 9: "nine tenths"}   # the shares the document writes as words; a constant that moves to another share fails the tests below


class TheSeriesCheckIsSaidAsTheCodeHasIt(unittest.TestCase):
    """The reader of Eurostat's answers refuses an answer that has lost more than a tenth of the series that the cache holds for its code and that total
    SERIES_FLOOR_KT or more over the window: the two bullets of METHODOLOGY.md say that, with the two figures of the constants, and say what the check does not notice."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, os.path.join(ROOT, "pipeline", "trade"))
        import fetch_comext
        cls.F = fetch_comext
        cls.sub = methodology_subsection()
        cls.revisions = lead(cls.sub, "Revisions and lag.")
        cls.schedule = lead(cls.sub, "Schedule and checks.")

    def share_words(self):
        keep = round(self.F.KEEP_SHARE * 10)
        self.assertAlmostEqual(self.F.KEEP_SHARE * 10, keep, msg="the share is a whole number of tenths")
        return TENTHS[10 - keep], TENTHS[keep]

    def test_the_two_bullets_say_the_check_with_the_two_figures_of_the_constants(self):
        lost, kept = self.share_words()
        floor = f"{self.F.SERIES_FLOOR_KT:g} kt"
        self.assertIn(f"an answer that has lost more than {lost} of the series that the cache holds for its code and that total {floor} or more over the window", self.revisions)
        self.assertIn(f"keeps at least {kept} of the series that the cache holds for its code and that total {floor} or more over the window (a smaller series that is gone is not noticed)", self.schedule)
        # the code refuses by those two figures and by no others
        self.assertIn("lost more than a tenth of the series that the cache holds for its code and that total SERIES_FLOOR_KT or more over the window", flat(self.F.__doc__))
        ok, _ = self.F.not_fewer({("DE", "CN"): 100.0, ("DE", "US"): 4.0}, {("DE", "CN"): 100.0, ("DE", "US"): self.F.SERIES_FLOOR_KT - 0.1, ("DE", "BR"): 1.0})
        self.assertTrue(ok, "a series under the total that is gone is not noticed")
        big = {(f"R{i}", "CN"): self.F.SERIES_FLOOR_KT for i in range(10)}
        self.assertFalse(self.F.not_fewer({k: 1.0 for k in list(big)[:8]}, big)[0], "two of ten larger series gone is more than a tenth")
        self.assertTrue(self.F.not_fewer({k: 1.0 for k in list(big)[:9]}, big)[0], "one of ten larger series gone is a tenth, not more")

    def test_the_bullets_say_what_the_check_does_not_notice_and_what_holds_the_rest(self):
        lost, _ = self.share_words()
        floor = f"{self.F.SERIES_FLOOR_KT:g} kt"
        self.assertIn(f"The check of the series is made for each code on its own: it does not notice a series that totals less than {floor} for the code and is gone from "
                      f"the answer (a series that reaches {floor} only over the several codes of its group is one), nor up to {lost} of the larger ones", self.revisions)
        self.assertIn("The before-and-after guard of the data files (see `docs/UPDATING.md`) holds a series of a member state that is a lane of the lane file, "
                      "and refuses a rebuilt monthly file that has lost one; it holds no series of the bloc", self.revisions)
        for old in ("fewer series than the cache holds", "keeps the series the cache holds"):
            self.assertNotIn(old, self.sub)

    def test_the_check_is_made_for_each_code_on_its_own(self):
        """Two series are gone from the answer for a code. With their whole total in that code they are two of ten larger series, and the answer is refused;
        with the same total spread over two codes of the group they are under the total in each, and the answer for the code passes."""
        F = self.F
        month = "2026-01"

        def rows(code, pairs, kt):
            return [(month, r, p, code, kt / F.MC.KT_PER_UNIT) for r, p in pairs]

        stay = [(f"R{i}", "CN") for i in range(8)]
        gone = [("DE", "BR"), ("FR", "BR")]
        large, part = 2 * F.SERIES_FLOOR_KT, 0.6 * F.SERIES_FLOOR_KT
        answer = F.Parsed()
        answer.rows, answer.to, answer.years = rows("A", stay, large), month, {month[:4]}

        def refusal(cached):
            return F.refusal("A", {"value": {"0": 1.0}}, answer, types.SimpleNamespace(rows=cached, meta={"to": {"A": month}}))

        whole = refusal({"A": rows("A", stay, large) + rows("A", gone, large)})
        self.assertIsNotNone(whole)
        self.assertEqual(whole[0], "fewer series")
        self.assertLess(part, F.SERIES_FLOOR_KT)
        self.assertGreater(2 * part, F.SERIES_FLOOR_KT, "the two codes together pass the total")
        self.assertIsNone(refusal({"A": rows("A", stay, large) + rows("A", gone, part), "B": rows("B", gone, part)}))

    def test_the_guard_holds_the_lane_series_of_a_file_and_no_series_of_the_bloc(self):
        guard = unspaced(read("web", "scripts", "guard-data.mjs"))
        self.assertIn(unspaced("export const MONTHLY_BLOCS = ['EU27'];"), guard)
        self.assertIn(unspaced("(before.series ?? []).filter((s) => !MONTHLY_BLOCS.includes(s.r) && lanes?.has(laneOfSeries(s)))"), guard)
        self.assertIn(unspaced("lane series of the last commit are gone, though their lanes are still in the lane file"), guard)
        updating = flat(read("docs", "UPDATING.md"))
        self.assertIn("A series of the bloc (the origins of the moment, which come and go)", updating)


class TheForeignExportsParagraphClaimsNoCause(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sub = methodology_subsection()
        at = cls.sub.index("`FOREIGN_SHARE`")
        cls.para = cls.sub[cls.sub.rindex("The Bureau marks each record of its export file", 0, at): cls.sub.index("A mark that is neither of the two refuses the file.", at)]

    def test_the_paragraph_states_the_two_totals_and_says_the_atlas_does_not_establish_why(self):
        self.assertIn("the page states the two totals beside the series; the atlas does not establish why a lane of the group shows a base-year figure far under "
                      "the yearly CEPII BACI flow, and the row of the exceptions for the group says that too", self.para)
        self.assertNotIn("say why", self.para)
        self.assertNotIn("says so too", self.para)

    def test_the_row_of_the_exceptions_for_potash_says_the_same(self):
        sys.path.insert(0, os.path.join(ROOT, "pipeline", "trade"))
        import monthly_codes
        row = flat(monthly_codes.EXCEPTIONS[("census", "group", "potash")])
        self.assertIn("the atlas does not establish why", row)

    def test_no_sentence_of_the_section_gives_a_cause_for_a_difference_with_the_yearly_figure(self):
        causes = re.compile(r"\b(?:say|says|said|explain|explains|explained|show|shows)\s+why\b|\bwhich is why\b|\bthat is why\b|\bthe reason (?:is|for)\b[^.]*\bCEPII BACI\b")
        for sentence in re.split(r"(?<=[.])\s+(?=[A-Z\"(*`])", self.sub):
            self.assertIsNone(causes.search(sentence), sentence)


class TheLayerIsNamedByItsReporters(unittest.TestCase):
    """The bullet "What the layer is." names the reporters as the lead of the section does, says imports from or exports to one partner country, and calls a
    converted volume an Atlas estimate."""

    @classmethod
    def setUpClass(cls):
        cls.sub = methodology_subsection()
        cls.bullet = lead(cls.sub, "What the layer is.")

    def test_it_names_each_reporter_of_the_files_and_the_flows_they_declare(self):
        found, published = published_reporters()
        if not found:
            self.skipTest("no monthly file of the layer is tracked")
        self.assertEqual(len(found), len(published), (sorted(found), published))
        flows = set()
        for source, (names, fl) in found.items():
            flows |= fl
            if len(names) > 1:
                self.assertIn("a member state of the Union, the Union as a bloc", self.bullet, source)
                continue
            (name,) = names
            self.assertIn(name, self.bullet, source)
        self.assertEqual(flows, {"M", "X"})
        self.assertIn("declared as its imports from, or its exports to, one partner country", self.bullet)
        self.assertNotIn("one country of origin", self.bullet)

    def test_it_calls_a_converted_volume_an_atlas_estimate_and_the_reading_as_declared(self):
        sys.path.insert(0, os.path.join(ROOT, "pipeline", "trade"))
        import monthly_codes
        self.assertTrue(monthly_codes.PUBLISHED_VOLUME_GROUPS, "the files carry volumes that the atlas converts")
        self.assertIn('It is called "as declared by the reporter"; a volume that the atlas converts to tonnes is called an Atlas estimate (see **Volume units**)', self.bullet)
        self.assertNotIn("never an estimate", self.sub)
        self.assertIn("- **Volume units.**", read("METHODOLOGY.md"))
        self.assertIn('labelled "Atlas estimate"', self.sub)


class TheCrudeOilFactorIsCalledOneThing(unittest.TestCase):
    """The factor is the atlas's median of the ratio of two EIA series: no sentence of METHODOLOGY.md calls it a ratio that the EIA publishes."""

    @classmethod
    def setUpClass(cls):
        cls.text = flat(read("METHODOLOGY.md"))
        cache = json.loads(read("pipeline", "cache", "eia_barrels_per_tonne.json"))
        cls.years = f"over {cache['years'][0]} to {cache['years'][1]}"
        cls.bpt = f"{cache['barrels_per_tonne']:.2f}"

    def test_no_sentence_calls_it_a_ratio_of_the_eia(self):
        for words in ("EIA's own ratio", "EIA's ratio of its own series", "EIA's ratio for United States LPG"):
            self.assertNotIn(words, self.text)

    def test_the_row_of_the_check_and_the_paragraph_of_the_conversions_name_it_as_the_volume_units_do(self):
        row = next(r for r in self.text.split(" | K3 | ")[1:2])
        row = row[: row.index(" | exports above")]
        self.assertIn(f"converted at {self.bpt} barrels per tonne, the atlas's median, {self.years}, of the ratio of two EIA series for United States crude oil production, in barrels and in tonnes", row)
        at = self.text.index("as the commodity pages call the same ratio")
        para = self.text[at: self.text.index("applied to Mont Belvieu propane alone", at)]
        self.assertIn(f"{self.bpt} barrels per tonne of crude oil, which is the atlas's median, {self.years}, of the ratio of two EIA series for United States crude oil production, in barrels and in tonnes", para)
        self.assertIn("the atlas's median of the ratio of two EIA series for United States LPG consumption, in barrels and in tonnes", para)
        # the volume units paragraph says the same of the factor
        self.assertIn(f"it is the atlas's median, {self.years}, of the ratio of two series of the EIA for the United States' crude oil production, in barrels and in tonnes", self.text)

    def test_the_commodity_pages_call_each_ratio_an_atlas_conversion_as_the_sentence_says(self):
        self.assertIn('called an "Atlas conversion" with its assumption in the same line, as the commodity pages call the same ratio', self.text)
        # a page prints a ratio only while its builder converts a figure with it: where it does, it calls it an Atlas conversion
        pages = {page: read("data", "commodities", f"{page}.json") for page in ("crude-oil", "lpg")}
        printed = [page for page, text in pages.items() if "barrels per tonne" in text]
        if not printed:
            self.skipTest("no commodity page prints a barrels-per-tonne ratio")
        for page in printed:
            self.assertIn("Atlas conversion", pages[page], page)


class TheFloorOfTheReaderIsNotNamedAndTheJobRowNamesBothSources(unittest.TestCase):
    def test_the_reader_keeps_every_row_of_the_partners_it_names_in_the_document_and_the_docstring(self):
        sys.path.insert(0, os.path.join(ROOT, "pipeline", "trade"))
        import fetch_comext
        text = flat(read("METHODOLOGY.md"))
        for where, said in (("METHODOLOGY.md", text), ("the docstring of the reader", flat(fetch_comext.__doc__))):
            for words in ("applies no floor", "no floor on the size"):
                self.assertNotIn(words, said, where)
        self.assertIn("keeps every row of every partner that the table names, whatever the size of its series, so that the cache and the base-year sums of the comparison below hold the small series too", text)
        self.assertIn("every row of every partner that monthly_codes.py names, whatever the size of its series, so that the cache and the base-year sums of the comparison hold the small series too", flat(fetch_comext.__doc__))

    def test_the_rows_of_the_annual_workflow_in_the_two_documents_name_both_sources_the_step_reads(self):
        for rel in (("README.md",), ("docs", "UPDATING.md")):
            row = next(l for l in read(*rel).splitlines() if l.startswith("| `update-annual.yml`"))
            self.assertIn("Eurostat", row, rel)
            self.assertIn("US Census Bureau's monthly files", row, rel)
        self.assertIn("customs-census", read("pipeline", "trade", "update_monthly_trade.py"))
        self.assertIn("customs-comext", read("pipeline", "trade", "update_monthly_trade.py"))


if __name__ == "__main__":
    unittest.main()
