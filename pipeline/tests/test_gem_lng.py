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
import glob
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


def same_extract(a, b):
    """Two gzipped extracts by content: the compressed bytes depend on the zlib that wrote them, the rows do not."""
    return gzip.decompress(a) == gzip.decompress(b)


def unit(country, kind, status, mtpa, terminal="Test Terminal", fid=None, capacity=None, units="mtpa", uid="G001"):
    """One row of the extract as load_units gives it; `capacity` is the workbook's own figure (the Mtpa figure when not given)."""
    u = {c: None for c in G.COLUMNS}
    u.update({"UnitID": uid, "Country/Area": country, "TerminalName": terminal, "FacilityType": kind, "Status": status, "CapacityinMtpa": mtpa,
              "Capacity": capacity if capacity is not None else mtpa, "CapacityUnits": units if mtpa is not None else None, "FIDStatus": fid,
              "LastUpdated": "2026-09-01"})
    return u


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

    def test_a_country_with_no_row_is_listed_by_why_it_has_none(self):
        add = lambda country, mtpa, **kw: unit(country, "import", "construction", mtpa, **kw)
        more = [add("Spain", None),                                   # its only unit has no figure
                add("Japan", None),                                   # beside the sized unit of Bay Two
                add("Gibraltar", None),                               # a place that is not in the list
                add("Spain", 0, capacity=7, units="tpa"),             # a country that is listed for the unit with no figure already
                add("Japan", 0, capacity=7, units="tpa"),             # a country that has a row
                add("Qatar", 0, capacity=100, units="tpa"),           # Mtpa 0 and a capacity above 0
                add("Dominican Republic", 0, capacity=0),             # Mtpa 0 and no capacity
                add(None, 0, capacity=5), add("Atlantis", 0, capacity=5), add("Gibraltar", 0, capacity=5)]  # passed over, never raising
        t = G.country_table(self.units + more, "import", "construction", self.atlas)
        self.assertEqual(t["no_row"], ["ESP"])
        self.assertEqual(t["zero"], [{"c": "QAT", "capacity": 100, "unit": "tpa"}])
        self.assertEqual([r["c"] for r in t["rows"]], ["JPN"])
        self.assertEqual(t["rows"], self.table("import", "construction")["rows"][:0] + [{"c": "JPN", "v": 1.5, "n": 1}])
        self.assertEqual(t["unsized"], {"ESP": 1, "JPN": 1})
        self.assertEqual(t["units"], {"ATG": 1, "DOM": 1, "ESP": 2, "JPN": 3, "QAT": 1})

    def test_the_fid_status_of_the_units_that_make_the_rows_is_counted(self):
        add = lambda country, mtpa, fid, terminal: unit(country, "export", "construction", mtpa, fid=fid, terminal=terminal)
        more = [add("Spain", 1.25, "FID", "A"), add("Spain", 2.5, "Pre-FID", "B"), add("Spain", 4.0, None, "C"), add("Spain", None, "Pre-FID", "D"),
                add("Gibraltar", 8.0, "Pre-FID", "E"), add("Japan", 0, "Pre-FID", "F")]
        base = [u for u in self.units if not (u["FacilityType"] == "export" and u["Status"] == "construction")]
        t = G.country_table(base + more, "export", "construction", self.atlas)
        self.assertEqual(t["fid"], {"FID": {"n": 1, "mtpa": 1.25}, "Pre-FID": {"n": 1, "mtpa": 2.5}, "": {"n": 1, "mtpa": 4.0}})
        self.assertEqual(t["pre_fid"], [{"c": "ESP", "terminal": "B", "unit": None, "mtpa": 2.5}])
        self.assertEqual(t["rows"], [{"c": "ESP", "v": 7.75, "n": 1}], "`n` still counts the units with no figure and nothing else")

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
        import build_commodities as B
        cls.B = B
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
            self.assertTrue(same_extract(f.read(), G.gz_bytes(G.csv_bytes(rows))), "the rows, written again, are the tracked file's content")

    def test_the_extract_check_does_not_depend_on_the_compressor(self):
        with open(G.UNITS_FILE, "rb") as f:
            tracked = f.read()
        content = gzip.decompress(tracked)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "other.csv.gz")
            with open(path, "wb") as f, gzip.GzipFile(filename="", mode="wb", fileobj=f, compresslevel=6, mtime=0) as g:
                g.write(content)
            with open(path, "rb") as f:
                other = f.read()
        self.assertNotEqual(other, tracked, "another level gives other bytes")
        self.assertTrue(same_extract(tracked, other))
        self.assertFalse(same_extract(tracked, G.gz_bytes(content.replace(b"export", b"exporT", 1))))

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
                    if name.endswith(".gz"):
                        self.assertTrue(same_extract(a.read(), b.read()), name)
                    else:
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
            # a row has a note for units with no figure, for a Pre-FID unit counted in it (construction) or for an asset of the atlas's map (operating)
            unsized = {r["c"]: r["n"] for r in t["rows"] if "n" in r}
            pre = self.pre_fid(kind) if status == "construction" else {}
            layer = self.layer_clauses(table) if status == "operating" else {}
            self.assertEqual({r["c"] for r in table["rows"] if "n" in r}, set(unsized) | set(pre) | set(layer), key)
            for r in table["rows"]:
                c, said = r["c"], r.get("n", "")
                self.assertIn(c, {v for v in self.atlas.values()}, f"{key}: {c} is in the atlas's list")
                if c in unsized:
                    self.assertTrue(said.startswith(f"at least: {unsized[c]} {status} unit"), (key, c, said))
                else:
                    self.assertNotIn("at least", said)
                if c in pre:
                    k = len(pre[c])
                    lead = ". Includes" if c in unsized else "includes"
                    want = f"{lead} {k} unit{'s' if k != 1 else ''} that GEM marks Pre-FID: " + ", and ".join(f"{x['TerminalName']}, {x['CapacityinMtpa']:g} Mtpa" for x in pre[c])
                    self.assertTrue(said.endswith(want) if c in unsized else said == want, (key, c, said))
                else:
                    self.assertNotIn("Pre-FID", said)
                if c in layer:
                    want = ". ".join(layer[c])
                    self.assertTrue(said.endswith(". " + want) if c in unsized else said == want, (key, c, said))
                else:
                    self.assertNotIn("map of LNG terminals", said)

    def pre_fid(self, kind):
        """{ISO3: the extract's Pre-FID construction units of that kind that have a figure above 0, in a country of the list}."""
        out = defaultdict(list)
        for u in sorted(self.units, key=lambda u: (u["TerminalName"] or "", u["UnitName"] or "")):
            if (u["FacilityType"], u["Status"], u["FIDStatus"]) == (kind, "construction", "Pre-FID") and (u["CapacityinMtpa"] or 0) > 0 and u["Country/Area"] not in G.OUTSIDE:
                out[self.atlas[G.ALIAS.get(u["Country/Area"], u["Country/Area"])]].append(u)
        return out

    def layer_clauses(self, table):
        """{ISO3: the sentences of the table's note about assets of the atlas's map in that country, in the note's order, each without the country's name
        that opens it in the table's note}."""
        out = defaultdict(list)
        for c in table["n"].split("; "):
            if "map of LNG terminals" in c:
                country, sentence = c.split(": ", 1)
                out[self.atlas[country]].append(sentence)
        return out

    def test_the_rows_that_are_a_floor_are_the_rows_of_countries_with_a_unit_with_no_figure(self):
        flagged = 0
        for key, e in self.tables.items():
            what, status = key.split("-")[1:3]
            t = G.country_table(self.units, "export" if what == "liquefaction" else "import", status, self.atlas)
            table = e["table"]
            floors = {r["c"] for r in table["rows"] if "floor" in r}
            self.assertEqual(floors, {r["c"] for r in t["rows"] if "n" in r}, key)
            self.assertTrue(all(r["floor"] is True for r in table["rows"] if "floor" in r), key)
            self.assertEqual("marked ≥" in table["n"], bool(floors), key)
            if t["missing"]:
                k = len(t["missing"])
                self.assertIn(f"{k} {status} unit{'s' if k != 1 else ''} give{'' if k != 1 else 's'} no capacity figure in the workbook and add{'' if k != 1 else 's'} nothing", table["n"].split("; "), key)
            self.assertEqual("a row whose country has a unit with no capacity figure is a floor and is marked ≥" in table["n"].split("; "), bool(floors), key)
            flagged += len(floors)
        self.assertGreater(flagged, 0)

    def test_a_rule_that_several_tables_share_is_a_clause_of_its_own(self):
        """The page prints once a clause that several tables have word for word: a rule holds no count and no date of one table."""
        rule = "GEM's statuses are its own and each unit was last researched on the date GEM gives"
        dates = {}
        for key, e in self.tables.items():
            clauses = e["table"]["n"].split("; ")
            operating = key.split("-")[2] == "operating"
            self.assertEqual([c for c in clauses if "statuses are its own" in c], [rule + (": a unit it lists as operating may be damaged or idle" if operating else "")], key)
            said = [m for m in (re.fullmatch(r"GEM last researched the units of this table between (\d{4}-\d\d-\d\d) and (\d{4}-\d\d-\d\d)", c) for c in clauses) if m]
            t = G.country_table(self.units, "export" if key.split("-")[1] == "liquefaction" else "import", key.split("-")[2], self.atlas)
            self.assertEqual([m.groups() for m in said], [tuple(t["dated"])], key)
            dates[key] = said[0].groups()
            self.assertIn("data adapted, CC BY 4.0", clauses[0], key)
        self.assertEqual(len(set(dates.values())), 4, "the dates are those of the units of each table")

    def test_the_construction_notes_name_the_countries_that_have_no_row(self):
        name = {v: k for k, v in self.atlas.items()}
        iso = lambda u: self.atlas.get(G.ALIAS.get(u["Country/Area"], u["Country/Area"]))
        found = []
        for key, e in self.tables.items():
            what, status = key.split("-")[1:3]
            kind = "export" if what == "liquefaction" else "import"
            units = [u for u in self.units if (u["FacilityType"], u["Status"]) == (kind, status) and iso(u)]
            have = {r["c"] for r in e["table"]["rows"]}
            unsized = {iso(u) for u in units if u["CapacityinMtpa"] is None} - have
            zero = [u for u in units if u["CapacityinMtpa"] == 0 and (u["Capacity"] or 0) > 0 and iso(u) not in have | unsized]
            clauses = [c for c in e["table"]["n"].split("; ") if c.startswith("no row for ")]
            said_unsized = [c for c in clauses if c.endswith("no capacity figure in the workbook")]
            said_zero = [c for c in clauses if c.endswith("which GEM's Mtpa column gives as 0")]
            self.assertEqual(len(said_unsized) + len(said_zero), len(clauses), key)
            listed = lambda cs: self.B._and(sorted(name[c] for c in cs))
            if unsized:
                # today: more than one country, each with one unit of the kind and status
                self.assertEqual(said_unsized, [f"no row for {listed(unsized)}: their only units under construction give no capacity figure in the workbook"], key)
                self.assertEqual(sum(1 for u in units if iso(u) in unsized), len(unsized))
                found.append("unsized")
            else:
                self.assertEqual(said_unsized, [], key)
            if zero:
                self.assertEqual(len(zero), 1)
                self.assertEqual(sum(1 for u in units if iso(u) == iso(zero[0])), 1)
                self.assertEqual(said_zero, [f"no row for {listed([iso(zero[0])])}: its only unit under construction has a capacity of "
                                             f"{zero[0]['Capacity']:,} {zero[0]['CapacityUnits']}, which GEM's Mtpa column gives as 0"], key)
                found.append("zero")
            else:
                self.assertEqual(said_zero, [], key)
        self.assertEqual(sorted(found), ["unsized", "zero"], "one table of the four has each clause")

    def test_the_construction_notes_count_the_units_by_fid_status(self):
        for key, e in self.tables.items():
            what, status = key.split("-")[1:3]
            kind = "export" if what == "liquefaction" else "import"
            clauses = [c for c in e["table"]["n"].split("; ") if "FID" in c or "final investment decision" in c]
            if status == "operating":
                self.assertEqual(clauses, [], key)
                continue
            units = [u for u in self.units if (u["FacilityType"], u["Status"]) == (kind, status) and (u["CapacityinMtpa"] or 0) > 0 and u["Country/Area"] not in G.OUTSIDE]
            by = defaultdict(int)
            for u in units:
                by[u["FIDStatus"] or ""] += 1
            pre = [u for _, us in sorted(self.pre_fid(kind).items()) for u in us]  # the builder's order: country code, then terminal and unit
            self.assertEqual(len(pre), by["Pre-FID"])
            self.assertLessEqual(len(pre), 3, "more than three are given by their count and total, not by name")
            names = ", and ".join(f"{u['TerminalName']}, {self.B.cname(self.atlas[G.ALIAS.get(u['Country/Area'], u['Country/Area'])])}, {u['CapacityinMtpa']:g} Mtpa" for u in pre)
            parts = []
            if by["FID"]:
                parts.append(f"{by['FID']} {'is' if by['FID'] == 1 else 'are'} marked FID")
            if by["Pre-FID"]:
                verb = "" if by["FID"] else ("is marked " if by["Pre-FID"] == 1 else "are marked ")
                parts.append(f"{by['Pre-FID']} {verb}Pre-FID (decision not yet taken: {names})")
            if by[""]:
                parts.append(f"{by['']} {'carries' if by[''] == 1 else 'carry'} no FID information")
            self.assertEqual(clauses, [f"'Construction' is GEM's status for a unit being built, whether or not a final investment decision has been taken: "
                                       f"of the {len(units)} units counted {self.B._and(parts)}"], key)

    def test_the_country_lines_under_construction_name_the_pre_fid_units(self):
        lines = {}
        for iso in ("IDN", "VNM"):
            with open(os.path.join(ROOT, "data", "countries", "profiles", f"{iso}.json"), encoding="utf-8") as f:
                lines[iso] = {e.get("label"): e.get("n", "") for e in json.load(f)["capacity"]}
        for iso, key, label in (("IDN", "lng-liquefaction-construction-capacity", "Liquefaction capacity (construction)"),
                                ("VNM", "lng-regasification-construction-capacity", "Regasification capacity (construction)")):
            self.assertEqual(lines[iso][label], next(r["n"] for r in self.tables[key]["table"]["rows"] if r["c"] == iso))
        self.assertIn("that GEM marks Pre-FID: Abadi LNG Terminal", lines["IDN"]["Liquefaction capacity (construction)"])
        self.assertRegex(lines["VNM"]["Regasification capacity (construction)"],
                         r"^at least: 1 construction unit has no capacity figure in the workbook\. Includes 1 unit that GEM marks Pre-FID: Son My LNG Terminal, ")

    def test_an_asset_of_the_layer_is_on_its_countrys_operating_line_and_on_no_other(self):
        want = {}
        for key, label in (("lng-liquefaction-operating-capacity", "Liquefaction capacity (operating)"), ("lng-regasification-operating-capacity", "Regasification capacity (operating)")):
            for iso, clauses in self.layer_clauses(self.tables[key]["table"]).items():
                want[(iso, label)] = clauses
        self.assertTrue(want)
        got = {}
        for path in sorted(glob.glob(os.path.join(ROOT, "data", "countries", "profiles", "*.json"))):
            with open(path, encoding="utf-8") as f:
                p = json.load(f)
            for e in p.get("capacity") or []:
                if "map of LNG terminals" in e.get("n", ""):
                    got[(p["c"], e["label"])] = e["n"]
        self.assertEqual(set(got), set(want))
        for k, clauses in want.items():
            self.assertTrue(got[k].endswith(". ".join(clauses)), k)

    def test_no_served_capacity_note_speaks_of_a_layer(self):
        """A visitor knows a map of LNG terminals, not a layer of the atlas: neither the four tables of the LNG page nor a country's capacity line says "own layer"."""
        notes = []
        for key, e in self.tables.items():
            notes.append((key, e["table"]["n"]))
            notes += [(f"{key} {r['c']}", r["n"]) for r in e["table"]["rows"] if "n" in r]
        for path in sorted(glob.glob(os.path.join(ROOT, "data", "countries", "profiles", "*.json"))):
            with open(path, encoding="utf-8") as f:
                p = json.load(f)
            notes += [(f"{p['c']} {e.get('label')}", e["n"]) for e in p.get("capacity") or [] if e.get("s") == "gem-ggit-lng" and e.get("n")]
        self.assertGreater(len(notes), 4)
        for where, n in notes:
            self.assertNotRegex(n, r"own layer|layer's assets", where)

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
    """The note of an operating table names each asset of the atlas's map of LNG terminals that the map records as damaged or suspended, in a country
    whose GEM capacity is counted as operating, and says that the country's figure counts the units GEM lists as operating, without matching them to the
    asset (it asserts nothing of the asset's own units). The assets of one country that share a status and its date are named in one sentence."""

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

    TAIL = "and the country's figure counts the units that GEM lists as operating, which the atlas does not match to"

    def sentence(self, names, status, as_of):
        """The sentence of the assets `names` of one country that share a status and its date, as a row's note and a country's line print it."""
        one = len(names) == 1
        who = names[0] if one else ", ".join(names[:-1]) + " and " + names[-1]
        return (f"{who} {'is' if one else 'are'} marked {status} on the atlas's map of LNG terminals ({as_of}), "
                f"{self.TAIL} {'that terminal' if one else 'those terminals'}")

    def clause(self, iso, names, status, as_of):
        """The same sentence in the note of a table, which holds many countries: it opens with the country's name."""
        return f"{self.B.cname(iso)}: {self.sentence(names, status, as_of)}"

    @staticmethod
    def said_of_the_map(clauses):
        return [c for c in clauses if "map of LNG terminals" in c]

    def test_an_asset_set_to_suspended_is_named_and_one_set_to_damaged_too(self):
        for status in ("suspended", "damaged"):
            layer = copy.deepcopy(self.layer)
            f = self.candidate("export")
            target = next(x for x in layer if x["properties"]["id"] == f["properties"]["id"] and x["properties"]["type"] == f["properties"]["type"])
            target["properties"]["status"], target["properties"]["statusAsOf"] = status, "2026-11"
            p = target["properties"]
            said = self.said_of_the_map(self.notes_of("lng-liquefaction-operating-capacity", layer))
            mine = [c for c in said if p["name"] in c]
            self.assertEqual(len(mine), 1, said)
            self.assertRegex(mine[0], rf"^{re.escape(self.B.cname(p['c']))}: .*marked {status} on the atlas's map of LNG terminals \(2026-11\), ")

    def test_every_asset_the_published_layer_records_as_damaged_or_suspended_in_a_counted_country_is_named(self):
        for key, kind in (("lng-liquefaction-operating-capacity", "export"), ("lng-regasification-operating-capacity", "import")):
            rows = {r["c"] for r in G.country_table(self.units, kind, "operating", self.atlas)["rows"]}
            together = {}
            for f in self.layer:
                p = f["properties"]
                if p["type"] == f"lng-{kind}" and p["status"] in ("damaged", "suspended") and p["c"] in rows:
                    together.setdefault((p["c"], p["status"], p["statusAsOf"]), []).append(p["name"])
            want = [self.clause(iso, names, status, as_of) for (iso, status, as_of), names in together.items()]
            self.assertEqual(self.said_of_the_map(self.notes_of(key, self.layer)), want)

    def test_the_sentence_claims_nothing_of_the_assets_own_units(self):
        """The workbook's terminal names are not the layer's asset names (Vysotsk's three unit rows are idled, no terminal of Qatar is called Ras Laffan), and
        the atlas matches no unit to an asset: the clause says what the country's figure counts, and never that the workbook counts the asset as operating."""
        for key in ("lng-liquefaction-operating-capacity", "lng-regasification-operating-capacity"):
            for c in self.said_of_the_map(self.notes_of(key, self.layer)):
                self.assertNotRegex(c, r"(?i)workbook counts (it|the asset|them)")
                self.assertIn("the country's figure counts the units that GEM lists as operating", c)
                self.assertRegex(c, r"which the atlas does not match to (that terminal|those terminals)$")

    def test_an_operating_asset_and_an_asset_of_a_country_without_capacity_are_not_named(self):
        layer = copy.deepcopy(self.layer)
        counted = {r["c"] for r in G.country_table(self.units, "export", "operating", self.atlas)["rows"]}
        outside = next(f for f in layer if f["properties"]["type"] == "lng-export" and f["properties"]["c"] not in counted)
        outside["properties"]["status"], outside["properties"]["statusAsOf"] = "damaged", "2026-11"
        wrong_kind = next(f for f in layer if f["properties"]["type"] == "lng-import" and f["properties"]["c"] in counted)
        wrong_kind["properties"]["status"], wrong_kind["properties"]["statusAsOf"] = "damaged", "2026-11"
        said = " ".join(self.said_of_the_map(self.notes_of("lng-liquefaction-operating-capacity", layer)))
        self.assertNotIn(outside["properties"]["name"], said)
        self.assertNotIn(wrong_kind["properties"]["name"], said)

    def row_notes(self, key, layer):
        tables, _ = self.B.lng_capacity_tables(self.units, self.meta, layer)
        return {r["c"]: r.get("n", "") for r in next(t["table"]["rows"] for t in tables if t["key"] == key)}

    def asset(self, iso, name, kind="export", status="damaged"):
        return {"properties": {"type": f"lng-{kind}", "status": status, "statusAsOf": "2026-11", "c": iso, "name": name}}

    def test_the_sentence_of_an_asset_is_the_note_of_its_countrys_operating_row(self):
        counted = [r["c"] for r in G.country_table(self.units, "export", "operating", self.atlas)["rows"] if "n" not in r]
        iso, other = counted[0], counted[1]
        layer = [self.asset(iso, "First Test"), self.asset(other, "Other Test", status="suspended"), self.asset(iso, "Second Test")]
        notes = self.row_notes("lng-liquefaction-operating-capacity", layer)
        both = self.sentence(["First Test", "Second Test"], "damaged", "2026-11")
        one = self.sentence(["Other Test"], "suspended", "2026-11")
        self.assertEqual(notes[iso], both)
        self.assertEqual(notes[other], one)
        self.assertEqual([k for k, v in notes.items() if "map of LNG terminals" in v], [k for k in notes if k in (iso, other)])
        self.assertEqual(self.said_of_the_map(self.notes_of("lng-liquefaction-operating-capacity", layer)),
                         [self.clause(iso, ["First Test", "Second Test"], "damaged", "2026-11"), self.clause(other, ["Other Test"], "suspended", "2026-11")],
                         "the note keeps the layer's order")
        for key in ("lng-liquefaction-construction-capacity", "lng-regasification-construction-capacity", "lng-regasification-operating-capacity"):
            self.assertEqual([v for v in self.row_notes(key, layer).values() if "map of LNG terminals" in v], [], key)

    def test_assets_of_one_country_keep_a_sentence_each_where_their_status_or_its_date_differs(self):
        iso = next(r["c"] for r in G.country_table(self.units, "export", "operating", self.atlas)["rows"] if "n" not in r)
        for change in ({"status": "suspended"}, {"statusAsOf": "2025-01"}):
            layer = [self.asset(iso, "First Test"), self.asset(iso, "Second Test")]
            layer[1]["properties"].update(change)
            a, b = (self.sentence([f["properties"]["name"]], f["properties"]["status"], f["properties"]["statusAsOf"]) for f in layer)
            self.assertEqual(self.row_notes("lng-liquefaction-operating-capacity", layer)[iso], f"{a}. {b}", change)

    def test_three_assets_of_one_status_and_date_are_named_with_commas_and_and(self):
        iso = next(r["c"] for r in G.country_table(self.units, "export", "operating", self.atlas)["rows"] if "n" not in r)
        layer = [self.asset(iso, f"{w} Test") for w in ("First", "Second", "Third")]
        note = self.row_notes("lng-liquefaction-operating-capacity", layer)[iso]
        self.assertTrue(note.startswith("First Test, Second Test and Third Test are marked damaged on the atlas's map of LNG terminals (2026-11), "), note)
        self.assertEqual(note.count("the country's figure counts"), 1, note)

    def test_the_count_of_units_with_no_figure_stays_first_in_a_rows_note(self):
        row = next(r for r in G.country_table(self.units, "import", "operating", self.atlas)["rows"] if "n" in r)
        layer = [self.asset(row["c"], "Test", kind="import")]
        note = self.row_notes("lng-regasification-operating-capacity", layer)[row["c"]]
        self.assertTrue(note.startswith(f"at least: {row['n']} operating unit"), note)
        self.assertTrue(note.endswith("in the workbook. " + self.sentence(["Test"], "damaged", "2026-11")), note)

    def test_the_construction_tables_do_not_name_assets_of_the_layer(self):
        layer = copy.deepcopy(self.layer)
        for f in layer:
            f["properties"]["status"], f["properties"]["statusAsOf"] = "suspended", "2026-11"
        for key in ("lng-liquefaction-construction-capacity", "lng-regasification-construction-capacity"):
            self.assertEqual(self.said_of_the_map(self.notes_of(key, layer)), [])


def built(units):
    """The four tables of the builder on made-up units and no layer: {key: (table, clauses of its note)}."""
    import build_commodities as B
    tables, _ = B.lng_capacity_tables(units, B.GEM.meta(), [])
    return {t["key"]: (t["table"], t["table"]["n"].split("; ")) for t in tables}


class APlaceOutsideTheCountryList(unittest.TestCase):
    """A place that is not in the atlas's list has no row and is in no total: the note of the table says how much it leaves out, under construction as
    in operation."""

    def setUp(self):
        self.place = sorted(G.OUTSIDE)[0]
        self.units = [unit(c, "import", s, v) for s in ("operating", "construction") for c, v in (("Japan", 2.0), (self.place, 0.4))]
        self.said = f"0.4 Mtpa in {self.place}, not in the atlas's list of countries, is not in the table"

    def test_the_place_has_no_row_and_the_note_of_each_table_says_how_much_is_left_out(self):
        tables = built(self.units)
        for status in ("operating", "construction"):
            table, clauses = tables[f"lng-regasification-{status}-capacity"]
            self.assertEqual([(r["c"], r["v"]) for r in table["rows"]], [("JPN", 2.0)], status)
            self.assertEqual(table["world"], 2.0, status)
            self.assertEqual([c for c in clauses if self.place in c], [self.said], status)
            self.assertNotIn(self.place, " ".join(tables[f"lng-liquefaction-{status}-capacity"][1]))

    def test_a_unit_of_the_place_with_no_figure_is_counted_and_has_no_row(self):
        tables = built(self.units + [unit(self.place, "import", s, None) for s in ("operating", "construction")])
        for status in ("operating", "construction"):
            table, clauses = tables[f"lng-regasification-{status}-capacity"]
            self.assertIn(f"1 {status} unit gives no capacity figure in the workbook and adds nothing", clauses)
            self.assertEqual([r for r in table["rows"] if "n" in r or "floor" in r], [], status)
            self.assertEqual([r["c"] for r in table["rows"]], ["JPN"], status)
            self.assertEqual([c for c in clauses if c.startswith("no row for")], [], status)

    def test_a_place_that_is_no_longer_listed_as_outside_stops_the_build(self):
        with mock.patch.object(G, "OUTSIDE", set()), self.assertRaises(ValueError):
            built(self.units)


class TheWordsOfTheConstructionNotes(unittest.TestCase):
    """The forms of the clauses that count units, on made-up units: one and several, a status with no unit, the Pre-FID units by name or by total."""

    def construction(self, *units):
        table, clauses = built(list(units))["lng-liquefaction-construction-capacity"]
        head = "'Construction' is GEM's status for a unit being built, whether or not a final investment decision has been taken: "
        return {r["c"]: r.get("n") for r in table["rows"]}, [c[len(head):] for c in clauses if c.startswith(head)], clauses

    def add(self, mtpa, fid, terminal="T", country="Spain"):
        return unit(country, "export", "construction", mtpa, fid=fid, terminal=terminal)

    def test_one_unit_of_each_status(self):
        units = [self.add(1.25, "FID", "A"), self.add(2.5, "Pre-FID", "B"), self.add(4.0, None, "C")]
        notes, said, _ = self.construction(*units)
        self.assertEqual(said, ["of the 3 units counted 1 is marked FID, 1 Pre-FID (decision not yet taken: B, Spain, 2.5 Mtpa) and 1 carries no FID information"])
        self.assertEqual(notes, {"ESP": "includes 1 unit that GEM marks Pre-FID: B, 2.5 Mtpa"})
        fid = G.country_table(units, "export", "construction")["fid"]
        self.assertEqual({k: v["n"] for k, v in fid.items()}, {"FID": 1, "Pre-FID": 1, "": 1})

    def test_with_no_pre_fid_unit_the_clause_has_no_pre_fid_count_and_no_name(self):
        notes, said, _ = self.construction(self.add(1.25, "FID"), self.add(1.0, "FID"), self.add(4.0, None), self.add(3.0, None))
        self.assertEqual(said, ["of the 4 units counted 2 are marked FID and 2 carry no FID information"])
        self.assertEqual(notes, {"ESP": None})
        self.assertEqual(self.construction(self.add(4.0, None))[1], ["of the 1 unit counted 1 carries no FID information"])

    def test_two_pre_fid_units_of_one_country_are_both_named(self):
        notes, said, _ = self.construction(self.add(2.5, "Pre-FID", "B"), self.add(1.5, "Pre-FID", "A"))
        self.assertEqual(said, ["of the 2 units counted 2 are marked Pre-FID (decision not yet taken: A, Spain, 1.5 Mtpa, and B, Spain, 2.5 Mtpa)"])
        self.assertEqual(notes, {"ESP": "includes 2 units that GEM marks Pre-FID: A, 1.5 Mtpa, and B, 2.5 Mtpa"})

    def test_more_than_three_pre_fid_units_are_given_by_their_count_and_total(self):
        notes, said, _ = self.construction(*[self.add(v, "Pre-FID", t) for v, t in ((1.0, "A"), (2.0, "B"), (3.0, "C"), (4.5, "D"))])
        self.assertEqual(said, ["of the 4 units counted 4 are marked Pre-FID (decision not yet taken: 4 units, 10.5 Mtpa in all)"])
        self.assertEqual(notes, {"ESP": "includes 4 units that GEM marks Pre-FID: 10.5 Mtpa in all"})

    def test_a_status_that_the_note_has_no_words_for_stops_the_build(self):
        with self.assertRaises(ValueError):
            self.construction(self.add(1.0, "Post-FID"))

    def test_the_clause_on_countries_with_no_row_agrees_with_their_units(self):
        none = lambda country: unit(country, "export", "construction", None)
        zero = lambda country, cap: unit(country, "export", "construction", 0, capacity=cap, units="tpa")
        said = lambda *u: [c for c in self.construction(*u)[2] if c.startswith("no row for")]
        self.assertEqual(said(none("Japan")), ["no row for Japan: its only unit under construction gives no capacity figure in the workbook"])
        self.assertEqual(said(none("Japan"), none("Japan")), ["no row for Japan: its only units under construction give no capacity figure in the workbook"])
        self.assertEqual(said(none("Japan"), zero("Japan", 0)), ["no row for Japan: besides units of 0 Mtpa, its units under construction give no capacity figure in the workbook"])
        self.assertEqual(said(zero("Japan", 2000)), ["no row for Japan: its only unit under construction has a capacity of 2,000 tpa, which GEM's Mtpa column gives as 0"])
        self.assertEqual(said(zero("Japan", 100), zero("Japan", 0)),
                         ["no row for Japan: the only capacity above 0 of its units under construction is 100 tpa, which GEM's Mtpa column gives as 0"])
        self.assertEqual(said(zero("Spain", 50), zero("Japan", 100)),
                         ["no row for Japan and Spain: the capacities above 0 of their units under construction are 100 tpa and 50 tpa, which GEM's Mtpa column gives as 0"])
        rows, _, clauses = self.construction(none("Japan"), self.add(1.0, "FID"), none("Spain"))
        self.assertEqual(list(rows), ["ESP"], "a country with a row is not in the clause")
        self.assertIn("no row for Japan: its only unit under construction gives no capacity figure in the workbook", clauses)


if __name__ == "__main__":
    unittest.main()
