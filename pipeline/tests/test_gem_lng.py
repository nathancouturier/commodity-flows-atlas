"""Global Energy Monitor's LNG terminals workbook: the reader (pipeline/infrastructure/gem_lng.py), its tracked extract and the four capacity tables of the LNG
page (pipeline/commodities/build_commodities.py, lng_capacity_tables).

Three groups. The reader is run on a small workbook built here with openpyxl, with rows of every status, a unit with no figure, a unit of capacity 0, a row with
no country, a name that needs the alias, Gibraltar, an About sheet with the licence sentence, the citation and a contact cell (a made-up name and address): every
expected sum is a hand sum written from the rows built here. The tracked extract and the tables of data/commodities/lng.json are compared with each other and
with the meta file (nothing is typed: every figure is recomputed from the extract). The notes that name an asset the atlas's own layer records as damaged or
suspended are generated from a copy of the layer.

No test reads raw/, /tmp or a saved page, except the one that compares the extract with the workbook, which skips when the workbook is not on the machine.
The tests give the same result with and without GITHUB_ACTIONS=true CI=true.

Mutations the tests catch: a construction unit counted as operating (SumsByCountryAndStatus); a unit with no figure counted as zero in a count it should not be in,
or a country without such a unit given an `n`; a proposed or a cancelled unit included; a row of capacity 0 entering a table; the contact cell copied into a
written file; the release month changed in the check (the check accepting November where the sheet says it); a missing licence sentence or citation that no
longer refuses the write; an alias list that raises on an unused row; a damaged-only reading of the layer's statuses (DamagedAndSuspendedAssets).

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_gem_lng.py"
"""
import copy
import gzip
import hashlib
import json
import os
import re
import sys
import tempfile
import unittest
from collections import defaultdict
from unittest import mock

import openpyxl

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
for sub in ("infrastructure", "commodities", "trade"):
    sys.path.insert(0, os.path.join(ROOT, "pipeline", sub))

import gem_lng as G  # noqa: E402

LICENCE = ("Copyright © Global Energy Monitor. Global Gas Infrastructure Tracker, {release} release. "
           "Distributed under a Creative Commons Attribution 4.0 International License.")
CITATION = 'Recommended Citation: "Global Energy Monitor, Global Gas Infrastructure Tracker, {release} release." (See the CC license for attribution requirements if sharing or adapting the data set.)'
ADDRESS = "name.surname" + "@" + "example.invalid"  # made up, and written in parts
CONTACT = "Contact: Name Surname, " + ADDRESS
ISO = {"Qatar": "QAT", "Japan": "JPN", "Türkiye": "TUR", "Dominican Republic": "DOM", "Republic of the Congo": "COG", "Antigua and Barbuda": "ATG", "Spain": "ESP"}
OWNER_WORDS = ["Owner Holdings Ltd [100%]", "Parent Group plc [60.0%]", "Operator Marine SA"]

# (country, terminal, kind, status, capacity in Mtpa or None, last updated)
UNITS = [
    ("Qatar", "Ras Test", "export", "operating", 10.5, "2026-05-01"),
    ("Qatar", "Ras Test", "export", "operating", 20.25, "2026-07-01"),
    ("Qatar", "Ras Test", "export", "operating", None, "2026-03-02"),
    ("Qatar", "Ras Test", "export", "construction", 5.0, "2026-08-09"),
    ("Qatar", "Ras Test", "export", "proposed", 99.0, "2026-08-09"),
    ("Qatar", "Ras Test", "export", "cancelled", 98.0, "2026-08-09"),
    ("Qatar", "Ras Test", "export", "idled", 97.0, "2026-08-09"),
    ("Japan", "Ex Bay", "export", "operating", 0, "2026-08-10"),
    ("Japan", "Bay One", "import", "operating", 15.5, "2026-04-04"),
    ("Japan", "Bay One", "import", "operating", None, "2026-04-05"),
    ("Japan", "Bay Two", "import", "operating", 6.25, "2026-06-06"),
    ("Japan", "Bay Two", "import", "construction", 1.5, "2026-06-07"),
    ("Türkiye", "Aegean", "import", "operating", 7.0, "2026-02-01"),
    ("Türkiye", "Aegean", "import", "operating", 1.004, "2026-02-02"),
    ("Gibraltar", "The Rock", "import", "operating", 0.1, "2026-09-09"),
    ("Antigua and Barbuda", "Isle", "import", "construction", 0, "2026-09-10"),
    ("Dominican Republic", "Santo", "import", "operating", 2.0, "2026-09-11"),
    ("Republic of the Congo", "Pointe", "export", "operating", 3.0, "2026-09-12"),
    ("Spain", "Costa", "import", "operating", 4.0, "2026-01-13"),
    (None, "East Test Terminal", "import", "proposed", 3.0, "2026-09-14"),
]


def build_workbook(path, units=UNITS, release="October 2026", licence=True, citation=True, file_date=True, drop_column=None, contact=True,
                   licence_release=None, citation_release=None):
    wb = openpyxl.Workbook()
    about = wb.active
    about.title = G.ABOUT
    about.append(["Global Gas Infrastructure Tracker, LNG terminals"])
    if licence:
        about.append([LICENCE.format(release=licence_release or release)])
    if citation:
        about.append([CITATION.format(release=citation_release or release)])
    if contact:
        about.append([CONTACT])
    about.append(["Notes: units are rows."])
    if file_date:
        about.append(["File creation date: November 25, 2026"])
    ws = wb.create_sheet(G.SHEET)
    header = list(G.COLUMNS) + ["Owner", "Parent", "Operator"]
    if drop_column:
        header.remove(drop_column)
    ws.append(header)
    for i, (country, terminal, kind, status, mt, upd) in enumerate(units):
        row = {c: None for c in G.COLUMNS}
        row.update({"ProjectID": f"T{i:03d}", "UnitID": f"G{i:03d}", "Country/Area": country, "Wiki": f"https://wiki.test/{i}", "TerminalName": terminal,
                    "UnitName": None, "FacilityType": kind, "Status": status, "Capacity": mt, "CapacityUnits": "mtpa" if mt is not None else None,
                    "CapacityinMtpa": mt, "Latitude": 1.5 + i, "Longitude": 2.5, "Accuracy": "exact", "Floating": True if i % 2 else None, "LastUpdated": upd})
        out = dict(row, Owner=OWNER_WORDS[0], Parent=OWNER_WORDS[1], Operator=OWNER_WORDS[2])
        ws.append([out[h] for h in header])
    wb.save(path)


def read_folder(folder):
    out = {}
    for n in sorted(os.listdir(folder)):
        with open(os.path.join(folder, n), "rb") as f:
            out[n] = f.read()
    return out


def hand_sum(kind, status, units=UNITS):
    """{ISO3: Mtpa}, {ISO3: units with no figure}, the units outside the atlas's list, dates: written from the rows, with no use of the module under test."""
    sums, none, outside, dates = defaultdict(float), defaultdict(int), defaultdict(float), []
    for country, _, k, st, mt, upd in units:
        if k != kind or st != status:
            continue
        if country == "Gibraltar":
            if mt:
                outside[country] += mt
            continue
        if mt is None:
            none[ISO[country]] += 1
        elif mt > 0:
            sums[ISO[country]] += mt
            dates.append(upd)
    return dict(sums), dict(none), dict(outside), sorted(dates)


class ReaderOnASmallWorkbook(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.dir = os.path.join(cls.tmp.name, "2026-12-01")
        os.makedirs(cls.dir)
        cls.path = os.path.join(cls.dir, "GEM-GGIT-LNG-Terminals-test.xlsx")
        build_workbook(cls.path)
        cls.cache = os.path.join(cls.tmp.name, "cache")
        cls.meta = G.build(cls.path, cache=cls.cache)
        cls.units = G.load_units(os.path.join(cls.cache, "gem_lng_units.csv.gz"))
        cls.atlas = G.atlas_countries()

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def table(self, kind, status):
        return G.country_table(self.units, kind, status, self.atlas)

    def test_the_sums_by_country_and_status_equal_a_hand_sum_of_the_rows(self):
        for kind in ("export", "import"):
            for status in ("operating", "construction"):
                sums, none, outside, dates = hand_sum(kind, status)
                t = self.table(kind, status)
                got = {r["c"]: r["v"] for r in t["rows"]}
                self.assertEqual(got, {c: round(v, 2) for c, v in sums.items() if round(v, 2) > 0}, f"{kind} {status}")
                self.assertEqual(t["world"], round(sum(got.values()), 2))
                self.assertEqual({r["c"]: r["n"] for r in t["rows"] if "n" in r}, {c: n for c, n in none.items() if c in got})
                self.assertEqual(len(t["missing"]), sum(none.values()), "the units with no figure of this kind and status, not of another status")
                self.assertEqual(dict(t["outside"]), {k: round(v, 2) for k, v in outside.items()})
                self.assertEqual(t["dated"], [dates[0], dates[-1]] if dates else None)
                self.assertEqual([r["v"] for r in t["rows"]], sorted((r["v"] for r in t["rows"]), reverse=True))

    def test_a_unit_of_another_status_or_kind_is_never_counted(self):
        # the rows of proposed, cancelled and idled units are built with figures that no real sum could reach (97 to 99 Mtpa)
        t = self.table("export", "operating")
        self.assertTrue(all(r["v"] < 90 for r in t["rows"]))
        self.assertNotIn(5.0, [r["v"] for r in t["rows"] if r["c"] == "QAT"], "a construction unit counted as operating")
        c = self.table("export", "construction")
        self.assertEqual([(r["c"], r["v"]) for r in c["rows"]], [("QAT", 5.0)])
        self.assertEqual(self.table("export", "operating")["world"], round(10.5 + 20.25 + 3.0, 2))

    def test_a_unit_with_no_figure_adds_nothing_and_is_counted_only_where_it_is(self):
        t = self.table("export", "operating")
        qat = next(r for r in t["rows"] if r["c"] == "QAT")
        self.assertEqual((qat["v"], qat["n"]), (30.75, 1))
        self.assertTrue(all("n" not in r for r in t["rows"] if r["c"] != "QAT"), "a country with no such unit has no count")
        jp = next(r for r in self.table("import", "operating")["rows"] if r["c"] == "JPN")
        self.assertEqual((jp["v"], jp["n"]), (21.75, 1))

    def test_a_row_of_capacity_zero_enters_no_table(self):
        everything = {r["c"] for k in ("export", "import") for s in ("operating", "construction") for r in self.table(k, s)["rows"]}
        self.assertNotIn("ATG", everything)
        self.assertNotIn("JPN", {r["c"] for r in self.table("export", "operating")["rows"]})

    def test_the_alias_names_and_gibraltar(self):
        t = self.table("import", "operating")
        self.assertEqual({r["c"] for r in t["rows"]} >= {"TUR", "DOM"}, True)
        self.assertEqual(next(r["v"] for r in t["rows"] if r["c"] == "TUR"), 8.0)
        self.assertEqual(self.table("export", "operating")["rows"][-1]["c"], "COG")
        self.assertEqual(t["outside"], [("Gibraltar", 0.1)])
        self.assertNotIn("Gibraltar", json.dumps(t["rows"]))

    def test_an_unmatched_name_among_the_used_rows_raises_and_a_row_nobody_uses_does_not(self):
        bad = copy.deepcopy(self.units)
        bad.append(dict(bad[0], **{"Country/Area": "Atlantis", "UnitID": "G999"}))
        with self.assertRaises(ValueError) as cm:
            G.country_table(bad, "export", "operating", self.atlas)
        self.assertIn("Atlantis", str(cm.exception))
        # the same row in a table of another status is not looked at
        G.country_table(bad, "export", "construction", self.atlas)
        # the row with no country is proposed: no table that is built reads it
        for kind in ("export", "import"):
            for status in ("operating", "construction"):
                self.assertIsInstance(self.table(kind, status)["rows"], list)
        # asked for the status it has, the row is used and the reader names it
        with self.assertRaises(ValueError):
            G.country_table(self.units, "import", "proposed", self.atlas)

    def test_a_row_of_capacity_zero_is_not_looked_at_by_name(self):
        extra = [dict(self.units[0], **{"Country/Area": name, "CapacityinMtpa": 0, "Capacity": 0, "UnitID": "G900"}) for name in (None, "Atlantis")]
        t = G.country_table(self.units + extra, "export", "operating", self.atlas)
        self.assertEqual(t["rows"], self.table("export", "operating")["rows"])

    def test_the_extract_has_the_columns_in_order_and_no_owner_parent_or_operator(self):
        with gzip.open(os.path.join(self.cache, "gem_lng_units.csv.gz"), "rt", encoding="utf-8") as f:
            head = f.readline().rstrip("\n").split(",")
            body = f.read()
        self.assertEqual(head, G.COLUMNS)
        self.assertEqual(self.meta["columns"], G.COLUMNS)
        for w in OWNER_WORDS:
            self.assertNotIn(w, body)
        self.assertEqual(self.meta["rows"], len(UNITS))
        self.assertEqual(len(self.units), len(UNITS))

    def test_numbers_come_back_as_numbers(self):
        u = next(x for x in self.units if x["CapacityinMtpa"] == 20.25)
        self.assertIsInstance(u["CapacityinMtpa"], float)
        self.assertIsInstance(next(x for x in self.units if x["CapacityinMtpa"] == 5.0)["Latitude"], float)
        self.assertIsNone(next(x for x in self.units if x["CapacityinMtpa"] is None)["Capacity"])
        self.assertIn(True, [x["Floating"] for x in self.units])
        self.assertIn(None, [x["Floating"] for x in self.units])

    def test_the_meta_file_is_read_from_the_workbook_and_never_from_the_clock(self):
        m = self.meta
        self.assertEqual(m["release"], "October 2026")
        self.assertEqual(m["citation"], "Global Energy Monitor, Global Gas Infrastructure Tracker, October 2026 release.")
        self.assertEqual(m["file_date"], "2026-11-25")
        self.assertEqual(m["downloaded"], "2026-12-01", "the name of the folder that holds the workbook")
        with open(self.path, "rb") as f:
            self.assertEqual(m["sha256"], hashlib.sha256(f.read()).hexdigest())
        self.assertEqual(m["file"], os.path.basename(self.path))
        self.assertEqual((m["source"], m["licence"]), ("gem-ggit-lng", "CC BY 4.0"))

    def test_a_second_run_changes_no_byte_and_the_gzip_header_has_no_time(self):
        before = read_folder(self.cache)
        again = G.build(self.path, cache=self.cache)
        self.assertFalse(again["_changed"])
        self.assertEqual(read_folder(self.cache), before)
        self.assertEqual(before["gem_lng_units.csv.gz"][4:8], b"\x00\x00\x00\x00", "mtime 0 in the gzip header")
        self.assertEqual(before["gem_lng_units.csv.gz"][3] & 0x08, 0, "no file name in the gzip header")

    def test_no_at_sign_and_no_cell_of_the_about_sheet_is_in_a_written_file(self):
        written = ""
        for n, raw in read_folder(self.cache).items():
            if n.endswith(".gz"):
                raw = gzip.decompress(raw)
            self.assertNotIn(b"@", raw, n)
            written += raw.decode("utf-8")
        squashed = G.squash(written)
        wb = openpyxl.load_workbook(self.path, read_only=True)
        cells = [G.squash(c) for r in wb[G.ABOUT].iter_rows(values_only=True) for c in r if isinstance(c, str)]
        self.assertTrue(cells)
        for c in cells:
            self.assertNotIn(c, squashed, "an About cell is copied")
        # the contact cell, word by word (a mutation that copies it would be caught by the cell test above; this one names the words)
        for w in ("Surname", "example.invalid", "Contact"):
            self.assertNotIn(w, squashed)
        # what the About sheet gives is in the meta file as the citation sentence alone
        self.assertIn(self.meta["citation"], squashed)
        self.assertNotIn("See the CC license", squashed)
        self.assertNotIn("Copyright", squashed)


class TheAboutSheetIsChecked(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = os.path.join(self.tmp.name, "2026-12-01")
        os.makedirs(self.dir)
        self.cache = os.path.join(self.tmp.name, "cache")
        good = os.path.join(self.dir, "good.xlsx")
        build_workbook(good)
        G.build(good, cache=self.cache)
        self.before = self.snapshot()

    def snapshot(self):
        return read_folder(self.cache)

    def refused(self, **kw):
        path = os.path.join(self.dir, "other.xlsx")
        build_workbook(path, **kw)
        with self.assertRaises(ValueError) as cm:
            G.build(path, cache=self.cache)
        self.assertEqual(self.snapshot(), self.before, "a refused workbook writes nothing")
        return str(cm.exception)

    def test_a_missing_licence_sentence_refuses_the_write(self):
        self.assertIn("no longer holds the licence sentence", self.refused(licence=False))

    def test_a_missing_citation_refuses_the_write(self):
        self.assertIn("no longer holds the recommended citation", self.refused(citation=False))

    def test_a_licence_sentence_that_changed_its_words_refuses_the_write(self):
        path = os.path.join(self.dir, "other.xlsx")
        build_workbook(path)
        wb = openpyxl.load_workbook(path)
        ws = wb[G.ABOUT]
        for r in ws.iter_rows():
            for c in r:
                if isinstance(c.value, str) and c.value.startswith("Copyright"):
                    c.value = c.value.replace("Attribution 4.0", "Attribution-NonCommercial 4.0")
        wb.save(path)
        with self.assertRaises(ValueError):
            G.build(path, cache=self.cache)
        self.assertEqual(self.snapshot(), self.before)

    def test_the_release_month_is_compared_with_the_expected_one(self):
        msg = self.refused(release="November 2026")
        self.assertIn("November 2026", msg)
        self.assertIn(G.EXPECTED_RELEASE, msg)
        # the check reads the constant: another expected release refuses the October workbook
        path = os.path.join(self.dir, "oct.xlsx")
        build_workbook(path)
        with mock.patch.object(G, "EXPECTED_RELEASE", "November 2026"):
            with self.assertRaises(ValueError):
                G.build(path, cache=self.cache)
        self.assertEqual(self.snapshot(), self.before)

    def test_each_of_the_two_sentences_is_compared_with_the_expected_release_on_its_own(self):
        self.assertIn("licence sentence names the release November 2026", self.refused(licence_release="November 2026"))
        self.assertIn("citation names the release November 2026", self.refused(citation_release="November 2026"))

    def test_a_missing_file_date_refuses_the_write(self):
        self.assertIn("file creation date", self.refused(file_date=False))

    def test_a_column_missing_from_the_header_row_is_named(self):
        self.assertIn("CapacityinMtpa", self.refused(drop_column="CapacityinMtpa"))

    def test_a_folder_that_is_no_day_needs_the_day_to_be_given(self):
        path = os.path.join(self.tmp.name, "loose.xlsx")
        build_workbook(path)
        with self.assertRaises(ValueError):
            G.build(path, cache=self.cache)
        self.assertEqual(self.snapshot(), self.before)
        self.assertEqual(G.build(path, "2026-12-02", cache=self.cache)["downloaded"], "2026-12-02")

    def test_the_check_never_looks_at_a_cell_with_an_address(self):
        # a cell that holds an address and the licence sentence is not read: the check says the sentence is missing
        path = os.path.join(self.dir, "other.xlsx")
        build_workbook(path, licence=False, contact=False)
        wb = openpyxl.load_workbook(path)
        wb[G.ABOUT].append([LICENCE.format(release="October 2026") + " " + ADDRESS])
        wb.save(path)
        with self.assertRaises(ValueError):
            G.build(path, cache=self.cache)


class TheTrackedExtract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.units = G.load_units()
        cls.meta = G.meta()
        cls.atlas = G.atlas_countries()
        with open(os.path.join(ROOT, "data", "commodities", "lng.json"), encoding="utf-8") as f:
            cls.lng = json.load(f)
        cls.tables = {e["key"]: e for e in cls.lng["extra"] if re.fullmatch(r"lng-.*-capacity", e["key"])}

    def test_the_columns_of_the_extract_are_the_constant_and_the_meta_file_says_so(self):
        with gzip.open(G.UNITS_FILE, "rt", encoding="utf-8") as f:
            head = f.readline().rstrip("\n").split(",")
        self.assertEqual(head, G.COLUMNS)
        self.assertEqual(self.meta["columns"], G.COLUMNS)
        self.assertEqual(self.meta["rows"], len(self.units))
        for banned in ("Owner", "Parent", "Operator", "OtherNames", "LocalNames", "Notes"):
            self.assertNotIn(banned, head)
        self.assertEqual(self.meta["source"], "gem-ggit-lng")

    def test_the_extract_is_byte_identical_when_written_again_from_its_own_rows(self):
        rows = [[u[c] for c in G.COLUMNS] for u in self.units]
        with open(G.UNITS_FILE, "rb") as f:
            self.assertEqual(G.gz_bytes(G.csv_bytes(rows)), f.read())

    def test_the_extract_holds_no_address_and_no_time_stamp(self):
        with open(G.UNITS_FILE, "rb") as f:
            raw = f.read()
        self.assertEqual(raw[4:8], b"\x00\x00\x00\x00")
        self.assertNotIn(b"@", gzip.decompress(raw))
        with open(G.META_FILE, "rb") as f:
            self.assertNotIn(b"@", f.read())

    def test_the_meta_file_names_the_sentence_the_reader_checked(self):
        self.assertEqual(self.meta["citation"], f"Global Energy Monitor, Global Gas Infrastructure Tracker, {self.meta['release']} release.")
        self.assertEqual(self.meta["release"], G.EXPECTED_RELEASE)
        self.assertRegex(self.meta["file_date"], r"^\d{4}-\d{2}-\d{2}$")
        self.assertRegex(self.meta["downloaded"], r"^\d{4}-\d{2}-\d{2}$")
        self.assertRegex(self.meta["sha256"], r"^[0-9a-f]{64}$")

    def test_the_extract_equals_the_one_made_from_the_workbook_when_the_workbook_is_there(self):
        path = G.newest_raw()
        if not path:
            self.skipTest("raw/gem holds no LNG terminals workbook on this machine")
        with tempfile.TemporaryDirectory() as tmp:
            made = G.build(path, cache=tmp)
            for name in ("gem_lng_units.csv.gz", "gem_lng_meta.json"):
                with open(os.path.join(tmp, name), "rb") as a, open(os.path.join(ROOT, "pipeline", "cache", name), "rb") as b:
                    self.assertEqual(a.read(), b.read(), name)
        self.assertEqual(made["sha256"], self.meta["sha256"])

    def test_four_tables_in_the_order_the_page_draws_them(self):
        self.assertEqual(list(self.tables), ["lng-liquefaction-operating-capacity", "lng-liquefaction-construction-capacity",
                                             "lng-regasification-operating-capacity", "lng-regasification-construction-capacity"])
        keys = [e["key"] for e in self.lng["extra"]]
        self.assertEqual(keys[-4:], list(self.tables), "the four tables follow the page's other extra tables")

    def test_every_table_equals_the_sums_of_the_extract_for_its_kind_and_status(self):
        for key, e in self.tables.items():
            what, status = key.split("-")[1:3]
            kind = "export" if what == "liquefaction" else "import"
            t = G.country_table(self.units, kind, status, self.atlas)
            table = e["table"]
            self.assertEqual([(r["c"], r["v"]) for r in table["rows"]], [(r["c"], r["v"]) for r in t["rows"]], key)
            self.assertEqual(table["world"], t["world"], key)
            self.assertEqual(table["world"], round(sum(r["v"] for r in table["rows"]), 2), f"{key}: the world total is the sum of the rows")
            self.assertEqual({r["c"] for r in table["rows"] if "n" in r}, {r["c"] for r in t["rows"] if "n" in r}, key)
            for r in table["rows"]:
                self.assertIn(r["c"], {v for v in self.atlas.values()}, f"{key}: {r['c']} is in the atlas's list")
                if "n" in r:
                    k = next(x for x in t["rows"] if x["c"] == r["c"])["n"]
                    self.assertIn(f"at least: {k} {status} unit", r["n"])

    def test_the_counts_in_the_notes_are_the_units_counted(self):
        for key, e in self.tables.items():
            what, status = key.split("-")[1:3]
            kind = "export" if what == "liquefaction" else "import"
            t = G.country_table(self.units, kind, status, self.atlas)
            clauses = e["table"]["n"].split("; ")
            m = [re.match(r"(\d+) \w+ units? gives? no capacity figure", c) for c in clauses]
            m = [x for x in m if x]
            if t["missing"]:
                self.assertEqual([int(x.group(1)) for x in m], [len(t["missing"])], key)
            else:
                self.assertEqual(m, [], key)
            if t["dated"]:
                self.assertTrue(any(f"between {t['dated'][0]} and {t['dated'][1]}" in c for c in clauses), key)
            for name, v in t["outside"]:
                self.assertTrue(any(f"{v:g} Mtpa in {name}, not in the atlas's list of countries" in c for c in clauses), key)

    def test_the_year_the_title_and_the_source_carry_the_release_of_the_meta_file(self):
        short = G.short_release(self.meta["release"])
        for key, e in self.tables.items():
            self.assertEqual(e["table"]["y"], short)
            self.assertTrue(e["title"].endswith(f"Mtpa, GEM {short}"), e["title"])
            self.assertEqual((e["table"]["s"], e["table"]["u"]), ("gem-ggit-lng", "Mtpa"))
            self.assertNotIn("srcs", e["table"])
            self.assertIn(self.meta["release"], e["table"]["n"])

    def test_no_giignl_figure_in_a_note_and_no_vocabulary_of_a_start_year_or_utilisation(self):
        for key, e in self.tables.items():
            self.assertNotIn("GIIGNL", json.dumps(e, ensure_ascii=False))
            self.assertNotRegex(e["table"]["n"], r"(?i)utili[sz]ation|forecast")
        self.assertTrue(any(self.meta["citation"] in n for n in self.lng["notes"]))
        self.assertTrue(any("The capacity tables are nameplate capacity, not output." in n for n in self.lng["notes"]))


class DamagedAndSuspendedAssets(unittest.TestCase):
    """The note of an operating table names each asset of the atlas's own layer that the layer records as damaged or suspended, in a country whose GEM
    capacity is counted as operating, and says that the country's figure counts the units GEM lists as operating, without matching them to the asset (it asserts nothing of the asset's own units)."""

    @classmethod
    def setUpClass(cls):
        import build_commodities as B
        cls.B = B
        cls.units = G.load_units()
        cls.meta = G.meta()
        with open(os.path.join(ROOT, "data", "infrastructure", "lng.geojson"), encoding="utf-8") as f:
            cls.layer = json.load(f)["features"]
        cls.atlas = G.atlas_countries()

    def notes_of(self, key, layer):
        tables, _ = self.B.lng_capacity_tables(self.units, self.meta, layer)
        return next(t["table"]["n"] for t in tables if t["key"] == key).split("; ")

    def candidate(self, kind, status="operating"):
        rows = {r["c"] for r in G.country_table(self.units, kind, status, self.atlas)["rows"]}
        for f in self.layer:
            p = f["properties"]
            if p["type"] == f"lng-{kind}" and p["status"] == "operating" and p["c"] in rows:
                return f
        self.fail("no operating asset of a counted country in the layer")

    def sentence(self, p, status, as_of):
        return f"{self.B.cname(p['c'])}: {p['name']} is {status} in the atlas's own layer ({as_of}), and the country's figure counts the units that GEM lists as operating, which the atlas does not match to the layer's assets"

    def test_an_asset_set_to_suspended_is_named_and_one_set_to_damaged_too(self):
        for status in ("suspended", "damaged"):
            layer = copy.deepcopy(self.layer)
            f = self.candidate("export")
            target = next(x for x in layer if x["properties"]["id"] == f["properties"]["id"] and x["properties"]["type"] == f["properties"]["type"])
            target["properties"]["status"], target["properties"]["statusAsOf"] = status, "2026-11"
            self.assertIn(self.sentence(target["properties"], status, "2026-11"), self.notes_of("lng-liquefaction-operating-capacity", layer))

    def test_every_asset_the_published_layer_records_as_damaged_or_suspended_in_a_counted_country_is_named(self):
        for key, kind in (("lng-liquefaction-operating-capacity", "export"), ("lng-regasification-operating-capacity", "import")):
            rows = {r["c"] for r in G.country_table(self.units, kind, "operating", self.atlas)["rows"]}
            want = [self.sentence(f["properties"], f["properties"]["status"], f["properties"]["statusAsOf"]) for f in self.layer
                    if f["properties"]["type"] == f"lng-{kind}" and f["properties"]["status"] in ("damaged", "suspended") and f["properties"]["c"] in rows]
            clauses = self.notes_of(key, self.layer)
            self.assertEqual([c for c in clauses if "in the atlas's own layer" in c], want)

    def test_the_sentence_claims_nothing_of_the_assets_own_units(self):
        """The workbook's terminal names are not the layer's asset names (Vysotsk's three unit rows are idled, no terminal of Qatar is called Ras Laffan), and
        the atlas matches no unit to an asset: the clause says what the country's figure counts, and never that the workbook counts the asset as operating."""
        for key in ("lng-liquefaction-operating-capacity", "lng-regasification-operating-capacity"):
            for c in [c for c in self.notes_of(key, self.layer) if "in the atlas's own layer" in c]:
                self.assertNotRegex(c, r"(?i)workbook counts (it|the asset|them)")
                self.assertIn("the country's figure counts the units that GEM lists as operating", c)
                self.assertIn("does not match to the layer's assets", c)

    def test_an_operating_asset_and_an_asset_of_a_country_without_capacity_are_not_named(self):
        layer = copy.deepcopy(self.layer)
        counted = {r["c"] for r in G.country_table(self.units, "export", "operating", self.atlas)["rows"]}
        outside = next(f for f in layer if f["properties"]["type"] == "lng-export" and f["properties"]["c"] not in counted)
        outside["properties"]["status"], outside["properties"]["statusAsOf"] = "damaged", "2026-11"
        wrong_kind = next(f for f in layer if f["properties"]["type"] == "lng-import" and f["properties"]["c"] in counted)
        wrong_kind["properties"]["status"], wrong_kind["properties"]["statusAsOf"] = "damaged", "2026-11"
        clauses = self.notes_of("lng-liquefaction-operating-capacity", layer)
        self.assertNotIn(self.sentence(outside["properties"], "damaged", "2026-11"), clauses)
        self.assertNotIn(self.sentence(wrong_kind["properties"], "damaged", "2026-11"), clauses)

    def test_the_construction_tables_do_not_name_assets_of_the_layer(self):
        layer = copy.deepcopy(self.layer)
        for f in layer:
            f["properties"]["status"], f["properties"]["statusAsOf"] = "suspended", "2026-11"
        for key in ("lng-liquefaction-construction-capacity", "lng-regasification-construction-capacity"):
            self.assertEqual([c for c in self.notes_of(key, layer) if "in the atlas's own layer" in c], [])


if __name__ == "__main__":
    unittest.main()
