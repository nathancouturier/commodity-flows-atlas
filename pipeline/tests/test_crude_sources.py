"""The registry entries of the crude oil and natural gas pages that are added to data/sources.json by hand are also kept, as the same objects, in
pipeline/freight/sources_crude_oil.json (build_freight.py merges every pipeline/freight/sources_*.json into the registry for the ids it lacks).
The two copies are typed once and must stay equal: a text corrected in one place and not in the other would come back, or be lost, at the next
merge. This file is the identity test of that file; the entries it holds are checked one by one, so that a later entry is covered without a new line
here (no count of entries is typed).

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_crude_sources.py"
"""
import json
import os
import re
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
MIRROR = os.path.join(ROOT, "pipeline", "freight", "sources_crude_oil.json")
REGISTRY = os.path.join(ROOT, "data", "sources.json")
FIELDS = ["id", "name", "publisher", "url", "licence", "update", "access", "use"]
# the two entries of the reserves tables: the ids of the two reserves tables
RESERVES = ("wikipedia-reserves-oil", "wikipedia-reserves-gas")


def load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


class MirrorFile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mirror = load(MIRROR)
        cls.registry = {s["id"]: s for s in load(REGISTRY)}

    def test_every_object_of_the_file_is_in_the_registry_and_equal(self):
        self.assertTrue(self.mirror)
        for e in self.mirror:
            self.assertIn(e["id"], self.registry, f"{e['id']} is in {os.path.basename(MIRROR)} and not in data/sources.json")
            self.assertEqual(e, self.registry[e["id"]], f"{e['id']}: the two copies differ")

    def test_the_ids_are_unique_and_the_fields_are_the_registry_fields(self):
        ids = [e["id"] for e in self.mirror]
        self.assertEqual(len(ids), len(set(ids)))
        for e in self.mirror:
            self.assertEqual(list(e)[:len(FIELDS)], FIELDS, f"{e['id']}: the first fields of an entry")

    def test_the_two_reserves_entries_are_in_the_file(self):
        have = {e["id"] for e in self.mirror}
        for i in RESERVES:
            self.assertIn(i, have)

    def test_no_other_file_of_the_folder_holds_an_id_of_this_file(self):
        folder = os.path.dirname(MIRROR)
        mine = {e["id"] for e in self.mirror}
        for f in sorted(os.listdir(folder)):
            if f.startswith("sources_") and f.endswith(".json") and f != os.path.basename(MIRROR):
                for e in load(os.path.join(folder, f)):
                    self.assertNotIn(e["id"], mine, f"{e['id']} is in {f} too")


class ReservesEntries(unittest.TestCase):
    """What the two entries say, apart from the licence rule that web/scripts/licence.test.mjs applies to them."""

    @classmethod
    def setUpClass(cls):
        cls.registry = {s["id"]: s for s in load(REGISTRY)}

    def test_each_entry_names_the_revision_it_was_read_at_in_its_address_and_its_text(self):
        for i in RESERVES:
            e = self.registry[i]
            m = re.search(r"oldid=(\d+)$", e["url"])
            self.assertTrue(m, f"{i}: the address is the permalink of a revision")
            self.assertIn(f"Revision {m.group(1)} of the article", e["licence"])
            self.assertIn("read on 2 December 2026", e["licence"])

    def test_the_text_ends_with_the_closing_words_that_make_it_no_permission_and_says_nothing_that_no_page_says(self):
        for i in RESERVES:
            t = self.registry[i]["licence"]
            self.assertTrue(t.startswith("The text of the article"))
            self.assertTrue(t.rstrip().endswith("(terms to be confirmed)"), i)
            self.assertNotRegex(t, r"(?i)public domain|free to reuse|open licen[cs]e|decided|accepted")

    def test_the_cache_reads_the_same_revisions(self):
        cache = load(os.path.join(ROOT, "pipeline", "cache", "reserves_oil_gas.json"))
        for which, i in (("oil", RESERVES[0]), ("gas", RESERVES[1])):
            self.assertEqual(cache[which]["s"], i)
            self.assertTrue(self.registry[i]["url"].endswith(f"oldid={cache[which]['rev']}"), f"{i}: the registry's revision is the cache's")


if __name__ == "__main__":
    unittest.main()
