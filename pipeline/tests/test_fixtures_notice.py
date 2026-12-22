"""NOTICE.md says what the files that the tests read hold (the folder pipeline/tests/fixtures): its entry, in the list of the data files kept in the
repository, names every file of the folder (the quotation files by their pattern), names no file that is not there, and gives counts that are those of
the files. No file of the folder is served: none has its name or its bytes under data/ or web/public.

A file added to the folder is named in that entry, with its publisher and what was cut or quoted (a quotation file named `<subject>_quotations.json`
is covered by the pattern); a file removed from the folder is removed from the entry.

No file of the tests, fixtures included, and no script of web/scripts names a place in the temporary folder or in a home folder of one machine.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_fixtures_notice.py"
"""
import csv
import fnmatch
import hashlib
import json
import os
import re
import unittest
import zipfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FIXTURES = os.path.join(ROOT, "pipeline", "tests", "fixtures")
LEAD = "- the files that the tests read, under `pipeline/tests/fixtures/`"
NAME = re.compile(r"`([A-Za-z0-9_*-]+(?:\.[A-Za-z0-9]+)+)`")
HOW = "name it in the entry of NOTICE.md on the files that the tests read, with its publisher and what it holds"


def notice():
    with open(os.path.join(ROOT, "NOTICE.md"), encoding="utf-8") as f:
        return f.read()


def entry():
    text = notice()
    assert text.count(LEAD) == 1, "one entry on the files of the tests"
    start = text.index(LEAD)
    return text[start:text.index("\n## ", start)]


def flat(text):
    return re.sub(r"\s+", " ", text)


def files():
    return sorted(n for n in os.listdir(FIXTURES) if not n.startswith(".") and os.path.isfile(os.path.join(FIXTURES, n)))


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


class Entry(unittest.TestCase):
    def setUp(self):
        self.entry = entry()
        self.flat = flat(self.entry)
        names = set(NAME.findall(self.entry))
        self.patterns = sorted(n for n in names if "*" in n)
        self.plain = sorted(n for n in names if "*" not in n)

    def test_the_entry_is_in_the_list_of_the_data_files_kept_in_the_repository(self):
        text = flat(notice())
        a = text.index("Data files kept in the repository follow the terms of this notice, wherever they sit:")
        b = text.index("## The atlas's own figures: CC BY 4.0")
        self.assertLess(a, text.index(LEAD))
        self.assertLess(text.index(LEAD), b)

    def test_every_file_of_the_folder_is_named(self):
        self.assertEqual(self.patterns, ["*_quotations.json"])
        for name in files():
            self.assertTrue(name in self.plain or any(fnmatch.fnmatch(name, p) for p in self.patterns), f"{name}: {HOW}")

    def test_every_name_of_the_entry_is_a_file_of_the_folder(self):
        there = files()
        for name in self.plain:
            self.assertIn(name, there, f"{name} is named in the entry and is not in the folder")
            self.assertFalse(any(fnmatch.fnmatch(name, p) for p in self.patterns), f"{name} is covered by the pattern: it need not be named")
        for pattern in self.patterns:
            self.assertTrue(fnmatch.filter(there, pattern), pattern)

    def test_the_four_kinds_are_said_and_a_file_is_named_once(self):
        kinds = ("  - quotations (", "  - cuts of publishers' files, pages and answers, as received:",
                 "  - rows made up for the tests in the layout of a publisher's file, none of them a row of that file:", "  - the atlas's own records:")
        at = [self.entry.index(k) for k in kinds]
        self.assertEqual(at, sorted(at))
        self.assertEqual(sum(1 for line in self.entry.split("\n") if line.startswith("  - ")), len(kinds))
        for name in self.plain:
            self.assertEqual(self.entry.count("`%s`" % name), 1, name)

    def test_a_quotation_file_is_a_json_file_and_the_made_up_rows_say_that_they_are(self):
        for name in files():
            if fnmatch.fnmatch(name, "*_quotations.json") or name == "eia_export_price_quotation.json":
                with open(os.path.join(FIXTURES, name), encoding="utf-8") as f:
                    self.assertIsInstance(json.load(f), (dict, list), name)
        made_up = self.entry[self.entry.index("  - rows made up for the tests"):self.entry.index("  - the atlas's own records:")]
        for name in NAME.findall(made_up):
            if name.endswith(".json"):
                with open(os.path.join(FIXTURES, name), encoding="utf-8") as f:
                    about = json.load(f)["about"]
                self.assertRegex(about, r"made[- ]up", name)

    def test_the_counts_of_the_entry_are_those_of_the_files(self):
        with open(os.path.join(FIXTURES, "eurofxref_hist_excerpt.csv"), encoding="utf-8", newline="") as f:
            rates = [r for r in csv.reader(f) if r]
        self.assertEqual(rates[0][0], "Date")
        self.assertIn("`eurofxref_hist_excerpt.csv` (the header and %d daily rows of its file of reference rates)" % (len(rates) - 1), self.flat)
        for doc in ("NOTICE.md", "METHODOLOGY.md"):
            with open(os.path.join(ROOT, doc), encoding="utf-8") as f:
                self.assertIn("no copy of the ECB's file beyond the header and %d daily rows of it that the tests read" % (len(rates) - 1), flat(f.read()), doc)
        with open(os.path.join(FIXTURES, "fgis_sample.csv"), encoding="utf-8", newline="") as f:
            inspections = [r for r in csv.reader(f) if r]
        self.assertIn("`fgis_listing.html` and `fgis_sample.csv` (a part of its listing page and %d rows of its files)" % (len(inspections) - 1), self.flat)
        with zipfile.ZipFile(os.path.join(FIXTURES, "census_export_records_2609.zip")) as z:
            detail = [n for n in z.namelist() if n.upper().endswith("EXP_DETL.TXT")]
            self.assertEqual(len(detail), 1)
            records = sum(1 for line in z.open(detail[0]) if line.strip())
        self.assertIn("`census_export_records_2609.zip` (the %d records of its export file of September 2026" % records, self.flat)
        with open(os.path.join(ROOT, "data", "sources.json"), encoding="utf-8") as f:
            access = {s["id"]: s.get("access", "") for s in json.load(f)}
        self.assertIn("the tests keep %d records of one file" % records, access["census-trade-monthly"])
        with open(os.path.join(FIXTURES, "wpi_ras_lanuf_entries.json"), encoding="utf-8") as f:
            self.assertEqual(len(json.load(f)["entries"]), 2)
        self.assertIn("`wpi_ras_lanuf_entries.json` (the names and positions of two entries)", self.flat)
        self.assertIn("the names and positions of two further entries, `pipeline/tests/fixtures/wpi_ras_lanuf_entries.json`", flat(notice()))

    def test_the_entry_says_where_the_files_are_public_and_whose_terms_they_keep(self):
        for words in ("No page shows them and no build copies them into the site",
                      "they are public as files of this repository only",
                      "Every quotation and every cut keeps the terms of its publisher",
                      "the files of this folder are the exception"):
            self.assertIn(words, self.flat)
        self.assertIsNone(re.search(r"public domain|free to (?:re)?use|\bopen\b|\bfreely\b|\bmay\b|\bpermission\b|\ballowed\b|\bpermitted\b", self.flat, re.I),
                          "the entry says what is kept, it grants nothing and reads no terms")

    def test_the_entry_claims_no_bound_on_the_words_shared_with_a_passage(self):
        """METHODOLOGY.md and this notice quote many of these pages word for word (test_price_references.py holds them to it): the entry may not say
        that the atlas's sentences share only a few words with the passages."""
        self.assertIsNone(re.search(r"\bmore than \w+ words\b|\bwords in a row\b", self.flat))


def wikipedia_passages():
    """The strings of 40 characters or more that the quotation files hold under an address of en.wikipedia.org."""
    found = set()

    def walk(node, wikipedia):
        if isinstance(node, dict):
            here = wikipedia or any(isinstance(v, str) and v.startswith("http") and "en.wikipedia.org" in v for v in node.values())
            for value in node.values():
                walk(value, here)
        elif isinstance(node, list):
            for value in node:
                walk(value, wikipedia)
        elif isinstance(node, str) and wikipedia and len(node) >= 40 and not node.startswith("http"):
            found.add(node)

    for name in files():
        if fnmatch.fnmatch(name, "*_quotations.json"):
            with open(os.path.join(FIXTURES, name), encoding="utf-8") as f:
                walk(json.load(f), False)
    return found


class PassagesInScripts(unittest.TestCase):
    NUMBERS = ("no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve")

    def test_the_scripts_that_hold_wikipedia_passages_are_the_two_that_the_entry_names_and_their_count_is_the_entrys(self):
        """The entry says how many Wikipedia passages also stand word for word in test scripts, and in which: they are the passages of the quotation
        files that a script of pipeline/ or web/scripts holds whole (the copies that a test must catch). A script that takes one more is named there."""
        text = flat(entry())
        passages = wikipedia_passages()
        self.assertGreater(len(passages), 50)
        holders = {}
        for top in (os.path.join(ROOT, "pipeline"), os.path.join(ROOT, "web", "scripts")):
            for base, dirs, found in os.walk(top):
                dirs[:] = [d for d in dirs if d not in ("fixtures", "node_modules", "__pycache__", "cache")]
                for name in found:
                    if name.endswith((".py", ".mjs", ".cjs")):
                        with open(os.path.join(base, name), encoding="utf-8") as f:
                            script = f.read()
                        held = {p for p in passages if p in script}
                        if held:
                            holders[os.path.relpath(os.path.join(base, name), ROOT).replace(os.sep, "/")] = held
        named = sorted(re.findall(r"`(pipeline/tests/test_[a-z_]+\.py)`", text))
        self.assertEqual(sorted(holders), named, "the scripts that hold a Wikipedia passage are the ones that NOTICE.md names")
        count = len(set().union(*holders.values()))
        self.assertLess(count, len(self.NUMBERS))
        self.assertIn("(%s of the Wikipedia passages also stand word for word in two test scripts" % self.NUMBERS[count], text)
        self.assertIn("there too they are CC BY-SA 4.0, like their articles, not MIT", text)


class NotServed(unittest.TestCase):
    def test_no_file_of_the_folder_has_its_name_or_its_bytes_under_data_or_web_public(self):
        names = set(files())
        sizes = {}
        for name in names:
            sizes.setdefault(os.path.getsize(os.path.join(FIXTURES, name)), []).append(name)
        digests = {}
        seen = 0
        for top in (os.path.join(ROOT, "data"), os.path.join(ROOT, "web", "public")):
            for base, _dirs, found in os.walk(top):
                for name in found:
                    seen += 1
                    path = os.path.join(base, name)
                    self.assertNotIn(name, names, os.path.relpath(path, ROOT))
                    same_size = sizes.get(os.path.getsize(path))
                    if same_size:
                        for fixture in same_size:
                            if fixture not in digests:
                                digests[fixture] = sha256(os.path.join(FIXTURES, fixture))
                            self.assertNotEqual(sha256(path), digests[fixture], f"{os.path.relpath(path, ROOT)} is {fixture}")
        self.assertGreater(seen, 500, "the published files were walked")


# a text that begins with the temporary folder of a machine or with the home folder of a user; the pattern is written so that no line of this file holds one
PLACE = re.compile(r"(?<![\w.~%/-])(?:file://)?/(?:tmp|var/tmp|home|root|Users)/[\w.~-]")


def texts_of(top):
    """(name, text) of every file under `top`, the members of a zip file among them; the caches of Python and installed libraries are left out."""
    for base, dirs, found in os.walk(os.path.join(ROOT, top)):
        dirs[:] = sorted(d for d in dirs if d not in ("__pycache__", "node_modules"))
        for name in sorted(found):
            path = os.path.join(base, name)
            rel = os.path.relpath(path, ROOT).replace(os.sep, "/")
            if zipfile.is_zipfile(path):
                with zipfile.ZipFile(path) as z:
                    for member in z.namelist():
                        yield f"{rel}!{member}", z.read(member).decode("latin-1")
            else:
                with open(path, "rb") as f:
                    yield rel, f.read().decode("latin-1")


class NoPlaceOfOneMachine(unittest.TestCase):
    """A copy of a page saved outside the repository is named by its file name and found through SAVED_PAGES (saved_pages.py): a path typed in a test, a
    fixture or a script would be read on one machine only."""

    def test_no_file_of_the_tests_or_of_the_web_scripts_holds_a_path_of_a_working_folder(self):
        found, read = [], 0
        for top in ("pipeline/tests", "web/scripts"):
            for name, text in texts_of(top):
                read += 1
                found += [f"{name}:{text.count(chr(10), 0, m.start()) + 1}" for m in PLACE.finditer(text)]
        self.assertGreater(read, 200, "the two folders were walked")
        self.assertEqual(found, [], "name the copy by its file name and find it with saved_pages.py")

    def test_the_pattern_finds_a_typed_path_and_no_address_of_a_site(self):
        temporary, home = "/t" "mp/", "/ho" "me/"
        for text in ('"' + temporary + 'work/page.html"', "saved under " + home + "someone/pages", "SAVED=" + temporary + "x", "file://" + temporary + "x"):
            self.assertTrue(PLACE.search(text), text)
        for text in ("https://example.org" + home + "page.html", "pipeline" + temporary + "x", "Disallow: " + temporary):
            self.assertIsNone(PLACE.search(text), text)


if __name__ == "__main__":
    unittest.main()
