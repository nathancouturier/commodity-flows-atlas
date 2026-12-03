"""
The documents that say which references the atlas looked at and did not use, and how far its histories go: what they quote of the pages is word for word what the fixture
holds (each sentence with its address and the day it was read), the oldest dates they name are those of the price index, and the places where they stand are the places the
decisions of the item give them. The saved copies of the pages are compared with the fixture where they are on the machine (the checks of the repository run without them).

    .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_price_references.py"
"""
import glob
import html
import json
import os
import re
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FIXTURE = os.path.join(os.path.dirname(__file__), "fixtures", "references_quotations.json")
SAVED = os.environ.get("PRICE_REFERENCES_PAGES", "/tmp/claude-0/audit/work/W3L/U1/fetched")


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as fh:
        return fh.read()


METHODOLOGY = read("METHODOLOGY.md")
NOTICE = read("NOTICE.md")
FLAT = re.compile(r"\s*\n\s*")


def bullet(lead, text=METHODOLOGY):
    """The text of the bullet of section 7 that opens with the bold lead-in `lead`, on one line."""
    start = text.index(f"- **{lead}**")
    end = text.index("\n- ", start + 1)
    return FLAT.sub(" ", text[start:end])


def quotations(text):
    return [q for q in re.findall(r'"([^"]+)"', text) if len(q) >= 14]


class Quotations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(FIXTURE, encoding="utf-8") as fh:
            cls.doc = json.load(fh)
        cls.fixture = {e["sentence"] for e in cls.doc["quotations"]}
        cls.refs = bullet("References looked at and not used.")
        cls.both = cls.refs + " " + bullet("Long histories.")
        # what the bullet names itself, and is not the sentence of a page
        cls.own = {"Freight rates that are not stored", "Steel and metallurgical coal", "Monthly prices of the IMF", "From Boom to Bust",
                   "unit value of apparent consumption", "with the exception of"}

    def test_every_entry_has_an_address_a_day_and_a_saved_copy(self):
        for e in self.doc["quotations"]:
            self.assertRegex(e["address"], r"^https?://", e["sentence"])
            self.assertRegex(e["read"], r"^\d{4}-\d{2}-\d{2}$", e["sentence"])
            self.assertTrue(e["saved"], e["sentence"])

    def test_the_bullet_quotes_nothing_that_is_not_in_the_fixture(self):
        for q in quotations(self.both):
            if q in self.own:
                continue
            self.assertIn(q, self.fixture, f"quoted in METHODOLOGY.md and not in the fixture: {q[:80]}")

    def test_every_sentence_of_the_fixture_is_quoted_by_a_document(self):
        for s in self.fixture:
            self.assertTrue(s in self.both or FLAT.sub(" ", NOTICE).count(s) > 0, f"in the fixture and in no document: {s[:80]}")

    def test_the_date_the_pages_were_read_is_the_one_the_bullet_says(self):
        self.assertIn("On 1 December 2026 the atlas read the pages below", self.refs)
        self.assertEqual({e["read"] for e in self.doc["quotations"]}, {"2026-12-01"})

    def test_the_bullet_does_not_say_that_nothing_else_exists(self):
        self.assertIn("has not looked at the world", self.refs)
        self.assertIsNone(re.search(r"(?i)(?<!that )\bno other (free )?(reference|source|price)s? exists?\b", self.both), "the bullet says that no other reference exists")
        self.assertIsNone(re.search(r"(?i)\bpublic domain\b|\bopen licen[cs]e\b|\bfree to reuse\b|\bthe owner (decided|accepted)\b", self.both), "the bullet uses a word of the terms rule")

    def test_the_two_sentences_of_the_terms_of_ship_and_bunker_are_in_the_notice(self):
        notice = FLAT.sub(" ", NOTICE)
        for s in self.fixture:
            if s.startswith("Big Ranch") or s.startswith("Where our information"):
                self.assertIn(s, notice)
        self.assertIn("Ship & Bunker (bunker fuel prices: not stored)", NOTICE)

    def test_every_bullet_follows_the_one_before_it_in_the_order_of_the_section(self):
        order = [METHODOLOGY.index(f"- **{lead}**") for lead in ("What a price is.", "Monthly prices of the IMF.", "Steel and metallurgical coal.", "Where a price is quoted.",
                                                                "References looked at and not used.", "Long histories.")]
        self.assertEqual(order, sorted(order))
        self.assertLess(order[-1], METHODOLOGY.index("- Baltic Exchange freight indices are proprietary and are not shown."))
        for lead in ("References looked at and not used.", "Long histories."):
            self.assertEqual(METHODOLOGY.count(f"- **{lead}**"), 1)


class SavedPages(unittest.TestCase):
    """The fixture against the copies of the pages saved when they were read; skipped where the copies are not on the machine."""

    @staticmethod
    def text(name):
        with open(os.path.join(SAVED, name), encoding="utf-8", errors="ignore") as fh:
            t = fh.read()
        if name.endswith(".json"):
            t = t.replace('\\"', '"')
        t = re.sub(r"<script.*?</script>|<style.*?</style>", "", t, flags=re.S)
        t = html.unescape(re.sub(r"<[^>]+>", " ", t)).replace(" ", " ")
        return re.sub(r"\s+", " ", t)

    def test_each_sentence_is_on_the_saved_page(self):
        if not os.path.isdir(SAVED) or not glob.glob(os.path.join(SAVED, "*")):
            self.skipTest("the saved pages are not on this machine")
        with open(FIXTURE, encoding="utf-8") as fh:
            doc = json.load(fh)
        missing = []
        for e in doc["quotations"]:
            path = os.path.join(SAVED, e["saved"])
            if not os.path.exists(path):
                self.skipTest(f"{e['saved']} is not on this machine")
            page = self.text(e["saved"])
            s = re.sub(r"\s+", " ", e["sentence"]).strip()
            # a link that ends a sentence leaves a space before its full stop in the page's text: compare without the space
            if s not in page and s not in page.replace(" .", "."):
                missing.append((e["saved"], s[:70]))
        self.assertEqual(missing, [])


class Histories(unittest.TestCase):
    def test_the_longest_histories_are_the_ones_the_bullet_names(self):
        with open(os.path.join(ROOT, "data", "prices", "index.json"), encoding="utf-8") as fh:
            index = json.load(fh)
        wb = min(m["start"] for m in index if m["s"] == "wb-pink" and m["freq"] == "M")
        eia = min(m["start"] for m in index if m["s"] == "eia-spot" and m["freq"] == "D")
        text = bullet("Long histories.")
        self.assertIn(f"World Bank's monthly series (from {wb[:4]})", text)
        self.assertIn(f"EIA's daily series (from {eia[:4]})", text)
        longest = min(m["start"] for m in index if m["freq"] == "M")
        self.assertLessEqual(wb, longest)


if __name__ == "__main__":
    unittest.main()
