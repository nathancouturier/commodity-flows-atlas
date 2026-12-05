"""The registry entries of the LNG and natural gas pages that are added to data/sources.json by hand are also kept, as the same objects, in
pipeline/freight/sources_gaslng.json (build_freight.py merges every pipeline/freight/sources_*.json into the registry for the ids it lacks). The two copies
are typed once and must stay equal: a text corrected in one place and not in the other would come back, or be lost, at the next merge. This file is the
identity test of that file. It iterates the file, so an entry added later is covered without a new line here (no count of entries is typed); the quotations
that an entry's text must hold are kept in a fixture of their own, named in QUOTATIONS, and a later entry adds its fixture there.

What fails without the change: an entry in the mirror file and not in the registry (or the other way round, by a changed word); an id missing from
DATA_SOURCES.md; a text that lost one of the quoted sentences of its fixture or the day they were read; a text that starts with "Copyright" (the licence
rule of web/src/lib/licence.ts would refuse it: no CSV, no printing) or holds an e-mail address.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_gas_sources.py"
"""
import datetime
import json
import os
import re
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
MIRROR = os.path.join(ROOT, "pipeline", "freight", "sources_gaslng.json")
REGISTRY = os.path.join(ROOT, "data", "sources.json")
TABLE = os.path.join(ROOT, "DATA_SOURCES.md")
FIXTURES = os.path.join(ROOT, "pipeline", "tests", "fixtures")
FIELDS = ["id", "name", "publisher", "url", "licence", "update", "access", "use"]
# id -> fixture of the sentences its licence text quotes: the pages (key of the fixture) with their address, the day read and the sentences
QUOTATIONS = {"gem-ggit-lng": "gem_lng_quotations.json"}


def load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def day(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d.day} {d.strftime('%B')} {d.year}"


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

    def test_no_other_file_of_the_folder_holds_an_id_of_this_file(self):
        folder = os.path.dirname(MIRROR)
        mine = {e["id"] for e in self.mirror}
        for f in sorted(os.listdir(folder)):
            if f.startswith("sources_") and f.endswith(".json") and f != os.path.basename(MIRROR):
                for e in load(os.path.join(folder, f)):
                    self.assertNotIn(e["id"], mine, f"{e['id']} is in {f} too")

    def test_every_id_is_in_the_generated_table(self):
        with open(TABLE, encoding="utf-8") as fh:
            table = fh.read()
        for e in self.mirror:
            self.assertIn(f"| `{e['id']}` |", table, f"{e['id']} is not in DATA_SOURCES.md: run pipeline/common/sources_table.py")


class Texts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mirror = load(MIRROR)

    def test_a_text_that_is_a_permission_begins_with_it_and_holds_no_address_of_a_person(self):
        for e in self.mirror:
            self.assertFalse(e["licence"].lstrip().startswith("Copyright"), f"{e['id']}: web/src/lib/licence.ts refuses a text that starts with 'Copyright'")
            self.assertNotIn("@", json.dumps(e, ensure_ascii=False), f"{e['id']}: an e-mail address")

    def test_each_text_holds_the_sentences_of_its_fixture_and_the_days_they_were_read(self):
        for e in self.mirror:
            if e["id"] not in QUOTATIONS:
                continue
            q = load(os.path.join(FIXTURES, QUOTATIONS[e["id"]]))
            for page, body in q.items():
                for k, sentence in (body.get("sentences") or {}).items():
                    self.assertIn(sentence, e["licence"], f"{e['id']}: the sentence {page}/{k} of the fixture is not in the licence text")
                if "address" in body and page != "project_page":
                    self.assertIn(body["address"], e["licence"], f"{e['id']}: the address of {page}")
                if page != "project_page":
                    self.assertIn(f"read on {day(body['read'])}", e["licence"], f"{e['id']}: the day {page} was read")
            self.assertEqual(e["url"], q["project_page"]["address"])

    def test_every_id_that_names_a_fixture_is_in_the_file(self):
        have = {e["id"] for e in self.mirror}
        self.assertIn("gem-ggit-lng", have)
        for i, name in QUOTATIONS.items():
            self.assertTrue(os.path.exists(os.path.join(FIXTURES, name)), name)

    def test_the_gem_entry_names_the_release_and_the_file_of_the_extract(self):
        e = next(x for x in self.mirror if x["id"] == "gem-ggit-lng")
        meta = load(os.path.join(ROOT, "pipeline", "cache", "gem_lng_meta.json"))
        self.assertIn(f"{meta['release']} release", e["name"])
        d = datetime.date.fromisoformat(meta["file_date"])
        self.assertIn(f"workbook of {d.day} {d.strftime('%B')} {d.year}", e["name"])
        self.assertIn(meta["citation"], e["licence"])
        self.assertTrue(e["licence"].startswith(meta["licence"] + "."))
        self.assertIsNone(re.search(r"(?i)terms to be confirmed|not read|proprietary|no licen[cs]e", e["licence"]))


if __name__ == "__main__":
    unittest.main()
