"""The rule that the atlas's sentences are held to (shared_text_runs.py): a page of any host is compared unless it is in the list of the pages that may
be quoted at length, and a page is in the list only where the tree keeps its publisher's own statement that its text may be reused.

    .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_shared_text_runs.py"
"""
import json
import os
import sys
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "tests"))
from shared_text_runs import REUSABLE, copies, may_be_quoted, unstated  # noqa: E402

with open(os.path.join(ROOT, "data", "sources.json"), encoding="utf-8") as f:
    REGISTRY = {s["id"]: s for s in json.load(f)}
with open(os.path.join(ROOT, "NOTICE.md"), encoding="utf-8") as f:
    NOTICE = f.read()

# a made-up page and a sentence that copies it
PASSAGE = "The made-up harbour takes ships of up to 12 metres of draught at every state of the tide"
OWN_WORDS = "Ships drawing 12 m or less can call at the made-up harbour whatever the tide"
UNKNOWN = "https://harbour.example/entry"


class TheRule(unittest.TestCase):
    def test_a_text_that_copies_a_page_of_an_unknown_host_is_found_by_name(self):
        found = copies([("a copy", PASSAGE, UNKNOWN, [PASSAGE]), ("own words", OWN_WORDS, UNKNOWN, [PASSAGE])])
        self.assertEqual([line.split(":")[0] for line in found], ["a copy"])
        self.assertIn("harbour.example", found[0])

    def test_five_words_in_a_row_are_allowed_and_six_are_not_in_any_passage_of_the_page(self):
        other = "A sentence with nothing in common"
        self.assertEqual(copies([("five", "He says that takes ships of up to then stops", UNKNOWN, [other, PASSAGE])]), [])
        self.assertEqual(len(copies([("six", "He says that takes ships of up to 12 then stops", UNKNOWN, [other, PASSAGE])])), 1)

    def test_a_text_of_a_listed_page_may_copy_it(self):
        self.assertTrue(REUSABLE)
        for name in REUSABLE:
            self.assertEqual(copies([("quoted", PASSAGE, f"https://{name}/page", [PASSAGE])]), [], name)
        # a host that only holds the name of a listed one is another host
        for address in ("https://www.eia.gov.example/page", "https://harbour.example/www.eia.gov", "https://eia.gov.example/page"):
            self.assertFalse(may_be_quoted(address), address)
            self.assertEqual(len(copies([("a copy", PASSAGE, address, [PASSAGE])])), 1, address)

    def test_every_listed_page_has_its_publishers_statement_in_the_registry_and_in_the_notice(self):
        self.assertEqual(unstated(REUSABLE, REGISTRY, NOTICE), [])

    def test_a_listed_page_without_its_publishers_statement_is_found(self):
        words = "Anyone may reuse the texts of this harbour"
        registry = {"harbour": {"url": UNKNOWN, "licence": f'Its terms page says: "{words}."'}}
        listed = {"harbour.example": {"statement": words, "source": "harbour"}}
        notice = f"The harbour's terms say that {words}."
        self.assertEqual(unstated(listed, registry, notice), [])
        broken = {
            "no statement": ({"harbour.example": {"source": "harbour"}}, registry, notice),
            "no entry of the registry": ({"harbour.example": {"statement": words, "source": "absent"}}, registry, notice),
            "words the registry does not hold": (listed, {"harbour": {"url": UNKNOWN, "licence": "Terms to be confirmed"}}, notice),
            "words NOTICE.md does not hold": (listed, registry, "Terms to be confirmed"),
            "the statement of another publisher": (listed, {"harbour": {"url": "https://other.example/", "licence": words}}, notice),
        }
        for why, case in broken.items():
            self.assertEqual(unstated(*case), ["harbour.example"], why)


if __name__ == "__main__":
    unittest.main()
