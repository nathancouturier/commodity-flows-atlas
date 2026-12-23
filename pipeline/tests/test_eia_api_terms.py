"""The EIA's API Terms of Service Agreement, tied to the sentences of it that the atlas quotes.

The owner of the atlas read the agreement's page in a browser on 22 December 2026. Five sentences of it are kept, with the address of the page, in
fixtures/eia_api_terms_quotations.json, so that they are typed once: four are quoted in the registry entry `eia-spot` (data/sources.json), one in
docs/UPDATING.md. The tests hold each text to its quotations, the documents to the one address of the agreement, NOTICE.md to what its row of the
EIA says of the agreement, and the site to using no logo of the EIA. The last test compares the quotations with the text of the agreement itself,
which is kept outside the repository: it runs when the variable SAVED_PAGES names the folder that holds the copy, and says so when it is skipped.

Run: SAVED_PAGES=<folder of the saved copy> .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_eia_api_terms.py"
"""
import hashlib
import json
import os
import re
import sys
import unittest
from urllib.parse import urlsplit

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import saved_pages  # noqa: E402

FIXTURE = os.path.join(ROOT, "pipeline", "tests", "fixtures", "eia_api_terms_quotations.json")
DOCUMENTS = ("NOTICE.md", "docs/UPDATING.md", "README.md", "METHODOLOGY.md")
TITLE_WORDS = "Terms of Service Agreement"
NEW_PART = "The atlas now reads the same series"
ADDRESS = r"https?://[^\s()<>\"]+"  # an address of a text: it stops at white space, a bracket or a quotation mark
BLOCKS = r"\n\s*\n|\n(?=\s*(?:[-*|#]|\d+\.)\s)"  # a document is cut at its blank lines and before a list item, a table row or a heading
SENTENCES = r'(?<=\.)(?=[\s"])'  # a block is cut after a full stop that stands before white space or a quotation mark


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as fh:
        return fh.read()


def fold(text):
    return " ".join(text.split())


def addresses(text, also=""):
    """The addresses of a text, each without the punctuation that may end it. `also`: more characters that end an address (a backtick in a document)."""
    pattern = ADDRESS if not also else ADDRESS[:-2] + re.escape(also) + "]+"
    return [a.rstrip(".,;:") for a in re.findall(pattern, text)]


def sentences(document):
    """The sentences of a document, each with its runs of white space folded to one space."""
    return [s.strip() for block in re.split(BLOCKS, document) for s in re.split(SENTENCES, fold(block)) if s.strip()]


class EiaApiTerms(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = read("pipeline", "tests", "fixtures", "eia_api_terms_quotations.json")
        cls.fixture = json.loads(cls.raw)
        cls.page = cls.fixture.get("page", "")
        cls.entry = {s["id"]: s for s in json.loads(read("data", "sources.json"))}["eia-spot"]
        cls.licence = cls.entry["licence"]
        cls.texts = {"data/sources.json": cls.licence, "docs/UPDATING.md": fold(read("docs", "UPDATING.md"))}

    def test_each_quotation_stands_between_quotation_marks_in_the_text_that_it_names(self):
        for q in self.fixture["quotations"]:
            self.assertIn(q["where"], self.texts, q["key"])
            self.assertEqual(self.texts[q["where"]].count(f'"{q["quotation"]}"'), 1, f"{q['key']}: once, word for word, in {q['where']}")
        self.assertEqual(self.licence.count("read by the owner in a browser on 22 December 2026"), 1)
        # the guide gives the same day of reading, and its command for a new reading names the folder of the saved text
        self.assertEqual(self.texts["docs/UPDATING.md"].count("read by the owner in a browser on 22 December 2026"), 1)
        self.assertIn(f'`{saved_pages.VARIABLE}=<that folder> .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_eia_api_terms.py"`',
                      self.texts["docs/UPDATING.md"])
        self.assertIn(f"under the name that the fixture gives (`saved`: `{self.fixture['saved']}`)", self.texts["docs/UPDATING.md"])
        self.assertIn("`.venv/bin/python -I pipeline/common/sources_table.py --check` says whether `DATA_SOURCES.md` was written again",
                      self.texts["docs/UPDATING.md"])
        self.assertIn("nobody read, for the atlas, the privacy statement and security policy", self.licence)
        self.assertIn("is not endorsed or approved by the EIA", self.licence)
        self.assertTrue(self.licence.startswith("Not settled"))
        self.assertTrue(self.licence.rstrip().endswith("(terms to be confirmed)"))

    def test_the_agreement_has_one_address_and_it_is_the_fixtures(self):
        page = self.page
        parts = urlsplit(page)
        self.assertEqual((parts.scheme, parts.hostname), ("https", "www.eia.gov"))
        self.assertTrue(parts.path.startswith("/opendata/"), page)
        self.assertIsNone(re.search(r"[\s()\[\]<>]", page), "no white space and no bracket in the address")
        for part in ("http", "www.", ".gov"):
            self.assertEqual(self.raw.count(part), 1, f"the fixture holds {part!r} once, in its field page")
        self.assertNotIn("@", self.raw)
        # the registry: six addresses, of which the page of the agreement twice (the reading of 25 November 2026, and beside the title of the agreement)
        self.assertEqual(self.licence.count("https://"), 6)
        self.assertEqual(self.licence.count(page), 2)
        self.assertEqual(self.licence.count(NEW_PART), 1)
        before, after = self.licence.split(NEW_PART)
        self.assertEqual((before.count(page), after.count(page)), (1, 1))
        self.assertIn(f"The EIA's API {TITLE_WORDS} ({page}), read by the owner in a browser on 22 December 2026", after)
        for part in ("http", "www.", ".php"):
            self.assertEqual(after.count(part), 1, f"after the words {NEW_PART!r}, {part!r} once")
        # the documents: a sentence that names the agreement gives no other address
        for name in DOCUMENTS:
            document = read(*name.split("/"))
            for sentence in sentences(document):
                if TITLE_WORDS in sentence:
                    self.assertEqual([a for a in addresses(sentence, "`") if a != page], [], f"{name}: {sentence[:160]}")
        updating = read("docs", "UPDATING.md")
        self.assertEqual(updating.count(page), 1)
        self.assertEqual(len([s for s in sentences(updating) if page in s and TITLE_WORDS in s]), 1, "the one address of the document is in a sentence that names the agreement")

    def test_the_fixture_holds_the_five_passages_and_nothing_more_of_the_agreement(self):
        fixture = self.fixture
        self.assertEqual(sorted(fixture), ["about", "digest", "page", "quotations", "read", "saved", "title"])
        self.assertEqual(fixture["saved"], os.path.basename(fixture["saved"]))
        self.assertRegex(fixture["saved"], r"^[\w.-]+$")
        self.assertEqual(fixture["read"], "2026-12-22")
        self.assertRegex(fixture["digest"], r"^[0-9a-f]{16}$")
        self.assertEqual([q["key"] for q in fixture["quotations"]], ["use", "attribution", "modification", "third-party", "limits"])
        for q in fixture["quotations"]:
            self.assertEqual(sorted(q), ["heading", "key", "quotation", "where"])
            self.assertEqual(q["quotation"], fold(q["quotation"]), f"{q['key']}: spacing is normalised")
        self.assertEqual([len(q["quotation"]) for q in fixture["quotations"]], [135, 302, 111, 102, 163])
        self.assertEqual(sum(len(q["quotation"]) for q in fixture["quotations"]), 813)
        self.assertEqual([q["where"] for q in fixture["quotations"]], ["data/sources.json"] * 4 + ["docs/UPDATING.md"])
        about = fixture["about"]
        self.assertIn("22 December 2026", about)
        self.assertIn("in a browser", about)
        self.assertIn(saved_pages.VARIABLE, about)
        self.assertIn("kept outside the repository", about)
        self.assertNotRegex(about, r"made[- ]up")
        self.assertIsNone(re.search(r"\b[\w-]+(?:\.[\w-]+)*\.(?:gov|com|org|net)\b", about), "no host name in the text: the one address of the file is its field page")
        self.assertLess(len(about), 600)

    def test_the_notice_says_what_the_agreement_asks_and_what_the_atlas_does(self):
        notice = fold(read("NOTICE.md"))
        start = notice.index("The EIA's daily spot prices (")
        row = notice[start:notice.index("- **Queensland Government**", start)]
        for words in ("The atlas is not endorsed or approved by the EIA.", f"EIA's API {TITLE_WORDS}", "22 December 2026", "may be subject to limits",
                      "The atlas now reads the twelve series through the EIA's programmatic interface", "uses no logo of the EIA", "keeps the EIA's values as it read them",
                      "its sentences are quoted in the registry entry `eia-spot`"):
            self.assertIn(words, row)
        for words in ("Since 22 December 2026", "The atlas follows it", "is subject to limits", "http"):
            self.assertNotIn(words, row)
        # the three sentences of the row that the tests of the prices read are still there
        self.assertRegex(row, r"The EIA's daily spot prices \(([^)]*?) and the (\w+) other series of the price drawer\)")
        self.assertRegex(row, r"The (\w+) series are published in full in `data/prices/\*-d\.json`")
        self.assertIn("Terms to be confirmed; the pages read, with their quotations, are in the registry entry `eia-spot` and in DATA_SOURCES.md.", row)
        self.assertLess(row.index("The owner decided on 25 November 2026"), row.index("The atlas now reads the twelve series"))

    def test_the_site_uses_no_logo_of_the_eia(self):
        web = os.path.join(ROOT, "web")
        marks = ("<img", "src=", "url(", ".png", ".svg", ".jpg", ".gif", ".webp")
        seen = 0
        for top in ("src", "public"):
            for dirpath, dirs, files in os.walk(os.path.join(web, top), followlinks=False):
                # web/public/data is a link to the data folder, where a price series is named after the EIA: it is not followed
                dirs[:] = [d for d in dirs if not os.path.islink(os.path.join(dirpath, d)) and not (top == "public" and dirpath == os.path.join(web, top) and d == "data")]
                for name in files + dirs:
                    seen += 1
                    self.assertNotIn("eia", name.lower(), os.path.join(dirpath, name))
                if top == "src":
                    for name in files:
                        if name.endswith((".ts", ".tsx", ".css")):
                            for line in read("web", os.path.relpath(os.path.join(dirpath, name), web)).splitlines():
                                if "eia" in line.lower():
                                    self.assertFalse([m for m in marks if m in line], f"{name}: {line.strip()[:160]}")
        self.assertGreater(seen, 50)

    def test_the_quotations_are_the_words_of_the_agreement_as_it_was_saved(self):
        fixture = self.fixture
        (path,) = saved_pages.require(self, fixture["saved"])
        with open(path, "rb") as fh:
            raw = fh.read()
        self.assertTrue(hashlib.sha256(raw).hexdigest().startswith(fixture["digest"]), "the saved text is not the one read on 22 December 2026")
        text = raw.decode("utf-8")
        lines = text.split("\n")
        self.assertEqual(lines[0].strip(), fixture["title"])
        compared = 0
        for q in fixture["quotations"]:
            at = [i for i, line in enumerate(lines) if line.strip() == q["heading"]]
            self.assertEqual(len(at), 1, f"{q['key']}: one line equal to its heading")
            paragraph = fold(lines[at[0] + 1])
            self.assertEqual(paragraph.count(q["quotation"]), 1, f"{q['key']}: once in the paragraph under its heading, word for word")
            compared += 1
        self.assertEqual(compared, 5)
        # the one address that the text of the agreement holds is another page, which nobody read for the atlas: it is written nowhere
        inside = addresses(text)
        self.assertEqual(len(inside), 1)
        self.assertTrue(inside[0].endswith(".php"), "the address is taken without the bracket that follows it")
        self.assertFalse(inside[0] == self.page, "the address inside the saved text is the fixture's page")
        self.assertNotIn(self.page, text, "the saved text does not hold the address of its own page")
        for name in ("pipeline/tests/fixtures/eia_api_terms_quotations.json", "data/sources.json", "NOTICE.md", "docs/UPDATING.md", "README.md", "METHODOLOGY.md",
                     "DATA_SOURCES.md"):
            # assertFalse and not assertNotIn: a failure names the document and prints neither the address nor the document
            self.assertFalse(inside[0] in read(*name.split("/")), f"{name} holds the address that the text of the agreement names")
        # what the registry says of the agreement: it names neither Refinitiv nor these prices
        self.assertNotRegex(text, r"(?i)refinitiv")
        self.assertNotRegex(text, r"(?i)price")


if __name__ == "__main__":
    unittest.main()
