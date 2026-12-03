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
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "tests"))

import test_borders as TB  # noqa: E402


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as fh:
        return fh.read()


def flat(text):
    return " ".join(text.split())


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
            "Latest months of trade. Eurostat, Comext dataset DS-045409, customised by reporter, product and partner, converted and summed by the atlas; "
            "the source line of each block gives the date the dataset was accessed. " + DISCLAIMER,
        )

    def test_the_method_item_follows_the_bullet_on_the_classes_of_flows_by_mode(self):
        method = ABOUT[ABOUT.index("function MethodTabView()"):]
        classes = method.index("Each flow is classed from coastlines")
        mine = method.index("The latest months of some lanes are the monthly customs statistics")
        nxt = method.index("Sea lanes and benchmark routes follow")
        self.assertLess(classes, mine)
        self.assertLess(mine, nxt)
        # a list item of its own: the bullet before it ends where it did
        self.assertIn("Only the first two count as seaborne.\n        </li>\n        <li>\n          The latest months", method)
        self.assertEqual(
            item("The latest months of some lanes are the monthly customs statistics"),
            "The latest months of some lanes are the monthly customs statistics of one reporting country, as that country declares them, in net mass and all "
            "modes of transport; they are shown beside the yearly CEPII BACI figure and never added to it.",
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
            "never added to, subtracted from or shown as a share of the yearly CEPII BACI figure",
        ):
            self.assertIn(phrase, block)

    def test_the_whole_subsection_types_no_month_no_count_and_no_ratio(self):
        """The subsection says "the latest month of the file", never a month; a number of series, lanes or groups is read from the files."""
        text = re.sub(r"https?://\S+", "", self.sub.replace("1 December 2026", "").replace("DS-045409", ""))
        months = r"January|February|March|April|May|June|July|August|September|October|November|December"
        self.assertIsNone(re.search(rf"\b({months}) \d{{4}}\b", text), "a month typed")
        self.assertIsNone(re.search(r"\b20\d\d-\d\d\b", text), "an ISO month typed")
        self.assertIsNone(re.search(r"\b(?:19|20)\d\d\b", text), "a year typed")
        self.assertIsNone(re.search(r"\b\d[\d,.]*\s+(?:lanes?|groups?|series|requests?|codes?|partners?|reporters?|files?|months?|countries|pairs?)\b", text), "a count typed")
        self.assertIsNone(re.search(r"\b0\.\d+\b|\b\d+(?:\.\d+)?\s*%|\b\d+(?:\.\d+)?\s*(?:x|times)\b", text), "a ratio or a share typed")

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
        # the note of every source line (the group, the flow, what the atlas did, the date read, the stale months) is written once, in srcNote, which the
        # three blocks call; the source line itself is the component Src (the reporter's source, with the atlas beside it for a converted volume)
        cls.note = function_source("function srcNote", "function MonthlyOne")
        cls.lane = function_source("function MonthlyOne", "export function LaneMonthly") + " " + cls.note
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
        self.assertIn("the source line of each block gives the date the dataset was accessed", self.credit)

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
        self.assertEqual(len(re.findall(r"converted to \$\{[a-z.]+\} and summed by the atlas", LANE_SOURCE)), 1, "written once, in the note that the three blocks print")
        self.assertEqual(len(re.findall(r"srcNote\(", LANE_SOURCE)), 1 + 3, "the note and its three uses")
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
            "credit": r"the date the dataset was accessed",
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
        for words in ("Last 12 months", "same source", "Change", "No figure:"):
            self.assertIn(words, self.lane)
        commodity = lead(self.sub, "The commodity block.")
        for words in ("Latest months, as declared", "closed when the page opens", "never adds the partners together", "no total is printed"):
            self.assertIn(words, commodity)
        self.assertIn("Latest months, as declared", self.commodity)


class PinnedBullets(unittest.TestCase):
    """The two bullets that test_borders.py pins verbatim are not touched by the new items."""

    def test_the_first_bullet_of_the_method_tab(self):
        self.assertEqual(TB.jsx_text(TB.about_item("Trade flows between countries come from")), TB.FIRST_BULLET)

    def test_the_known_limits_bullet(self):
        self.assertEqual(TB.known_limits_bullet(), TB.BULLET)


if __name__ == "__main__":
    unittest.main()
