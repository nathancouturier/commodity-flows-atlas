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


class PinnedBullets(unittest.TestCase):
    """The two bullets that test_borders.py pins verbatim are not touched by the new items."""

    def test_the_first_bullet_of_the_method_tab(self):
        self.assertEqual(TB.jsx_text(TB.about_item("Trade flows between countries come from")), TB.FIRST_BULLET)

    def test_the_known_limits_bullet(self):
        self.assertEqual(TB.known_limits_bullet(), TB.BULLET)


if __name__ == "__main__":
    unittest.main()
