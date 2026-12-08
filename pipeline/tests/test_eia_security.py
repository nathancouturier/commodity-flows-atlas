"""Tests of the reader of the EIA's "Global Energy Security Data" page (pipeline/freight/read_eia_security.py): the parser on a fragment
of the page (its two release dates and Tables 2 to 10, in fixtures/eia_steo_security_tables.html), what it refuses (a dash is "no figure" in an LNG
row and a refusal anywhere else), that a refusal writes nothing and keeps the old file, that the cache keeps only the cells the build names (after
the whole tables were validated), the robots rule with a mocked downloader, the release watcher's pattern, and the step that fills the chokepoint
rows from the cache. No test makes a request.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_eia_security.py"
"""
import contextlib
import datetime
import io
import json
import os
import re
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "freight"))

import read_eia_security as R  # noqa: E402

FRAGMENT = os.path.join(ROOT, "pipeline", "tests", "fixtures", "eia_steo_security_tables.html")
WATCH = os.path.join(ROOT, "pipeline", "common", "release_watch.json")
READ = "2026-11"


def slurp(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def page():
    return slurp(FRAGMENT)


def table_of(html, number):
    """The text of the fragment from the caption of Table `number` to the caption of the next table (or to its end)."""
    start = html.index(f"Table {number}. Volume")
    nxt = html.find("<caption", start)
    return html[start:] if nxt == -1 else html[start:nxt]


def row_of(html, name, table=None):
    """The <tr> of a row of a table of the fragment, found by its label (its first cell, white space normalised). The labels of the total, crude
    oil and products rows are the same in every passage's table: `table` (its number) says which one."""
    region = table_of(html, table) if table else html
    for m in re.finditer(r"<tr[^>]*>.*?</tr>", region, re.S):
        first = re.search(r"<t[dh][^>]*>(.*?)</t[dh]>", m.group(0), re.S)
        if first and " ".join(re.sub(r"<[^>]+>", "", first.group(1)).replace("&nbsp;", " ").split()).startswith(name):
            return m.group(0)
    raise AssertionError(f"no row {name!r} in the fragment")


def cells_of(row):
    """The text of the cells of a <tr> of the fragment (tags removed, white space normalised), the label first."""
    return [" ".join(re.sub(r"<[^>]+>", "", m.group(0)).replace("&nbsp;", " ").split()) for m in re.finditer(r"<t[dh][^>]*>.*?</t[dh]>", row, re.S)]


def with_cell(row, i, text):
    """`row` with the text of its cell number `i` (0 is the label) replaced, whatever markup (<strong>) wraps it."""
    m = list(re.finditer(r"<td[^>]*>.*?</td>", row, re.S))[i]
    cell = re.sub(r"(?s)(<td[^>]*>\s*(?:<strong>\s*)?)[^<]*?(\s*(?:</strong>\s*)?</td>)", lambda g: g.group(1) + text + g.group(2), m.group(0))
    assert cell != m.group(0) or text == cells_of(row)[i], "the cell was not changed"
    return row[:m.start()] + cell + row[m.end():]


def words_of(html, words, new):
    """`html` with the first run of `words` (the page's white space inside it is irregular) replaced by `new`."""
    return re.sub(r"\s+".join(map(re.escape, words.split())), lambda _: new, html, count=1)


def long_date(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d.strftime('%B')} {d.day}, {d.year}"


class TheParser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = R.parse(page(), READ)

    def test_the_tables_are_found_by_their_captions_and_the_dates_and_the_month_read_are_kept(self):
        self.assertEqual(sorted(self.doc["tables"], key=int), [str(n) for n in range(2, 11)])
        self.assertEqual(sorted(self.doc["tables"]), sorted(R.CAPTIONS))
        self.assertEqual(self.doc["s"], "eia-steo-security")
        self.assertEqual(self.doc["url"], "https://www.eia.gov/outlooks/steo/report/energysecurity/article.php")
        self.assertEqual((self.doc["released"], self.doc["steo"], self.doc["read"]), ("2026-11-16", "2026-11-10", READ))
        self.assertTrue(self.doc["tables"]["2"]["title"].startswith("Table 2. Volume of crude oil and petroleum liquids"))
        for key, t in self.doc["tables"].items():
            if key != "2":
                self.assertTrue(t["title"].startswith(f"Table {key}. Volume of crude oil, condensate, petroleum products, and liquefied natural gas transported "), key)
        self.assertIn("through the Strait of Malacca", self.doc["tables"]["3"]["title"])
        self.assertIn("around the Cape of Good Hope", self.doc["tables"]["10"]["title"])

    def test_six_quarters_in_order_and_six_values_in_every_row(self):
        for t in self.doc["tables"].values():
            self.assertEqual(t["quarters"], ["2Q25", "3Q25", "4Q25", "1Q26", "2Q26", "3Q26"])
            for name, vals in t["rows"].items():
                self.assertEqual(len(vals), 6, name)
                # a cell is a number, or None where the page has a dash in a row of billion cubic feet a day
                self.assertTrue(all(v is None or (isinstance(v, float) and 0 <= v <= R.MAX_CELL) for v in vals), name)
                if None in vals:
                    self.assertEqual(t["rowUnits"].get(name), "bcf/d", name)

    def test_the_eight_passages_and_the_world_row_are_in_table_2_and_each_passage_has_its_table_with_its_four_rows(self):
        self.assertEqual(list(self.doc["tables"]["2"]["rows"]), R.PASSAGES + [R.WORLD])
        self.assertEqual(list(self.doc["tables"]["4"]["rows"]), R.HORMUZ_ROWS)
        self.assertEqual(sorted(R.PASSAGE_ROWS, key=int), [str(n) for n in range(3, 11)])
        for key, names in R.PASSAGE_ROWS.items():
            self.assertEqual(list(self.doc["tables"][key]["rows"]), names, key)
            self.assertEqual(len(names), 4, key)
            self.assertTrue(names[0].startswith("Total oil flows"), key)
            self.assertTrue(names[3].startswith("LNG flows"), key)
        self.assertEqual(sorted(R.TOTAL_OF), sorted(R.PASSAGE_ROWS))
        self.assertEqual(sorted(R.TOTAL_OF.values()), sorted(R.PASSAGES))

    def test_the_footnote_letter_glued_to_danish_straits_is_removed(self):
        self.assertIn("<sup>a</sup>", page(), "the fragment keeps the footnote mark of the page")
        rows = self.doc["tables"]["2"]["rows"]
        self.assertIn("Danish Straits", rows)
        self.assertFalse([n for n in rows if n.startswith("Danish Straits") and n != "Danish Straits"])
        # the mark flattened into the text ("Danish Straitsa") is removed as well
        flat = R.parse(page().replace("<sup>a</sup>", "a"), READ)
        self.assertEqual(flat, self.doc)

    def test_the_unit_of_a_row_is_read_from_its_own_label_the_lng_row_is_in_billion_cubic_feet_a_day(self):
        t4 = self.doc["tables"]["4"]
        self.assertEqual(t4["u"], "mb/d")
        self.assertEqual(t4["rowUnits"], {"LNG flows through the Strait of Hormuz": "bcf/d"})
        self.assertNotIn("rowUnits", self.doc["tables"]["2"])
        for key, names in R.PASSAGE_ROWS.items():
            t = self.doc["tables"][key]
            self.assertEqual((t["u"], t["rowUnits"]), ("mb/d", {names[3]: "bcf/d"}), key)
        kept = R.keep(self.doc, R.wanted_cells())
        v, u = R.cell(kept, "4", "LNG flows through the Strait of Hormuz", "4Q25")
        self.assertEqual((v, u), (10.5, "bcf/d"))
        self.assertEqual(R.cell(kept, "2", "Strait of Hormuz", "2Q26")[1], "mb/d")
        # the products of Table 4 are in mb/d (the table's own unit) whatever the cache keeps of them
        only = R.keep(self.doc, {("4", "Petroleum products", "4Q25")})
        self.assertEqual(R.cell(only, "4", "Petroleum products", "4Q25")[1], "mb/d")

    def test_the_values_are_the_cells_of_the_fragment(self):
        for key, name in (("2", "Strait of Hormuz"), ("2", "Cape of Good Hope"), ("4", "LNG flows through the Strait of Hormuz")):
            html_row = row_of(page(), name, key)
            cells = [float(c) for c in re.findall(r"<td>\s*(?:<strong>)?\s*(\d+(?:\.\d+)?)\s*(?:</strong>)?\s*</td>", html_row)]
            self.assertEqual(self.doc["tables"][key]["rows"][name], cells, name)
        # every row of every table of the fragment: the numbers of its cells, a dash as None
        for key, t in self.doc["tables"].items():
            for name, vals in t["rows"].items():
                cells = cells_of(row_of(page(), name, key))[1:]
                self.assertEqual(vals, [None if c == "-" else float(c) for c in cells], f"Table {key}, {name}")

    def test_the_dashes_of_the_bab_el_mandeb_lng_row_are_no_figure_and_the_other_cells_of_the_row_are_read(self):
        t6 = self.doc["tables"]["6"]
        self.assertEqual(t6["rows"]["LNG flows through the Bab el-Mandeb Strait"], [None, None, 1.1, 3.0, None, None])
        self.assertEqual((t6["quarters"][1], t6["quarters"][-1]), ("3Q25", "3Q26"))
        self.assertEqual(cells_of(row_of(page(), "LNG flows through the Bab el-Mandeb Strait", "6"))[1:].count("-"), 4, "the fragment keeps the dashes of the page")


class WhatItRefuses(unittest.TestCase):
    def refused(self, html, fragment):
        with self.assertRaises(R.Refused) as ctx:
            R.parse(html, READ)
        self.assertIn(fragment, str(ctx.exception))

    def test_a_table_renamed_is_not_found(self):
        self.refused(page().replace("Table 2. Volume of crude oil and petroleum liquids", "Table 2. Volumes of oil"), "Table 2 was not found")
        self.refused(page().replace("transported through the Strait of Hormuz", "transported through Hormuz"), "Table 4 was not found")

    def test_each_table_of_a_passage_is_found_by_its_caption_and_a_renamed_one_is_refused(self):
        where = {"3": "through the Strait of Malacca", "5": "through the Suez Canal and SUMED pipeline", "6": "through the Bab el-Mandeb Strait",
                 "7": "through the Danish Straits", "8": "through the Turkish Straits (Dardanelles)", "9": "through the Panama Canal",
                 "10": "around the Cape of Good Hope"}
        for key, words in where.items():
            self.assertIn(f"transported {words}", " ".join(table_of(page(), key).split()), key)
            self.refused(page().replace(f"Table {key}. Volume of crude oil", f"Table {key}. Volumes of oil", 1), f"Table {key} was not found")
            self.refused(words_of(page(), f"transported {words}", "transported somewhere"), f"Table {key} was not found")
        # a table that the page numbers differently is not read by its number: the table under the caption of Malacca is looked for as Table 3
        self.refused(page().replace("Table 3. Volume of crude oil", "Table 13. Volume of crude oil", 1), "Table 3 was not found")
        # a caption twice is refused
        caption = " ".join(table_of(page(), 3).split()).split("</caption>")[0]
        self.refused(page() + f"<table><caption>{caption}</caption></table>", "Table 3 is on the page twice")

    def test_a_cell_that_is_not_a_number_an_empty_cell_and_a_dash_are_refused(self):
        hormuz = row_of(page(), "Strait of Hormuz")
        for bad in ("n/a", "", "-", "5,1", "-5.1"):
            changed = page().replace(hormuz, hormuz.replace("<td>5.1</td>", f"<td>{bad}</td>", 1))
            self.assertNotEqual(changed, page())
            self.refused(changed, "is not a number")

    def test_a_dash_is_read_as_no_figure_in_an_lng_row_and_never_as_zero(self):
        lng = row_of(page(), "LNG flows through the Strait of Malacca", "3")
        self.assertEqual(cells_of(lng)[2], "9.0")
        changed = page().replace(lng, with_cell(lng, 2, "-"))
        self.assertNotEqual(changed, page())
        row = R.parse(changed, READ)["tables"]["3"]["rows"]["LNG flows through the Strait of Malacca"]
        self.assertIsNone(row[1])
        self.assertNotEqual(row[1], 0.0)
        self.assertEqual(row[0], 9.6, "the cells next to it are read")
        # the dashes of the page itself (Table 6, four of six cells) are read too: None, not 0.0
        six = R.parse(page(), READ)["tables"]["6"]["rows"]["LNG flows through the Bab el-Mandeb Strait"]
        self.assertEqual([v for v in six if v is None], [None] * 4)
        self.assertEqual([v for v in six if v is not None], [1.1, 3.0])

    def test_a_dash_in_table_2_or_in_an_oil_row_is_refused_whatever_the_table(self):
        for key in ("2", "3", "4", "5", "6", "7", "8", "9", "10"):
            names = ["Strait of Malacca"] if key == "2" else R.PASSAGE_ROWS[key][:3]
            for name in names:
                r = row_of(page(), name, key)
                self.refused(page().replace(r, with_cell(r, 2, "-")), "is not a number")
        # the rule is the row's own unit: a dash in a row that states mb/d, or states no unit, is refused even where another row of the table is in bcf/d
        lng3 = row_of(page(), "LNG flows through the Strait of Malacca", "3")
        no_unit = re.sub(r"\s*\(billion\s+cubic feet per day\)", "", lng3)
        self.assertNotEqual(no_unit, lng3)
        self.refused(page().replace(lng3, with_cell(no_unit, 2, "-")), "is not a number")

    def test_anything_but_a_single_hyphen_in_an_lng_row_is_refused(self):
        lng = row_of(page(), "LNG flows through the Strait of Malacca", "3")
        for bad in ("--", "\u2013", "n/a", "", "-0"):
            self.refused(page().replace(lng, with_cell(lng, 2, bad)), "is not a number")

    def test_a_number_outside_the_range_is_refused(self):
        hormuz = row_of(page(), "Strait of Hormuz")
        self.refused(page().replace(hormuz, hormuz.replace("<td>5.1</td>", "<td>251.0</td>", 1)), "is outside 0 to")

    def test_a_missing_row_is_refused_in_each_table(self):
        self.refused(page().replace(row_of(page(), "Strait of Hormuz"), ""), "rows ['Strait of Hormuz'] are missing")
        self.refused(page().replace(row_of(page(), "World total oil supply"), ""), "World total oil supply")
        self.refused(page().replace(row_of(page(), "Petroleum products", "4"), "", 1), "Petroleum products")
        for key, names in R.PASSAGE_ROWS.items():
            for name in names:
                self.refused(page().replace(row_of(page(), name, key), "", 1), f"Table {key}: the rows [{name!r}] are missing")

    def test_a_row_with_five_cells_is_refused(self):
        hormuz = row_of(page(), "Strait of Hormuz")
        self.refused(page().replace(hormuz, re.sub(r"\s*<td>9\.1</td>", "", hormuz)), "5 cells, not six")
        lng = row_of(page(), "LNG flows through the Suez Canal", "5")
        self.refused(page().replace(lng, re.sub(r"\s*<td><strong>2\.3</strong></td>", "", lng)), "5 cells, not six")

    def test_quarters_not_six_in_order_are_refused(self):
        self.refused(page().replace("<th>3Q25</th>", "<th>4Q25</th>", 1), "not six in order")
        self.refused(page().replace("<th>2Q25</th>", "<th>year</th>", 1), "is not a quarter")
        self.refused(re.sub(r"\s*<th>3Q26</th>", "", page(), count=1), "six quarters")

    def test_tables_that_cover_other_quarters_are_refused(self):
        shift = {"2Q25": "3Q25", "3Q25": "4Q25", "4Q25": "1Q26", "1Q26": "2Q26", "2Q26": "3Q26", "3Q26": "4Q26"}
        for key in ("3", "4", "5", "6", "7", "8", "9", "10"):
            i = page().find(f"Table {key}. Volume")
            tail = re.sub(r"<th>(\dQ\d\d)</th>", lambda m: f"<th>{shift[m.group(1)]}</th>", page()[i:], count=6)
            self.refused(page()[:i] + tail, f"Tables 2 and {key} do not cover the same quarters")

    def test_hormuz_and_malacca_both_zero_are_refused(self):
        changed = page()
        for name in ("Strait of Malacca", "Strait of Hormuz"):
            r = row_of(changed, name)
            changed = changed.replace(r, re.sub(r"<td>\d+\.\d+</td>", "<td>0.0</td>", r))
        total = row_of(changed, "Total oil flows", "4")
        self.refused(changed.replace(total, re.sub(r"<td><strong>\d+\.\d+</strong></td>", "<td><strong>0.0</strong></td>", total)), "both zero")

    def test_a_total_of_table_4_that_differs_from_table_2_is_refused(self):
        total = row_of(page(), "Total oil flows", "4")
        self.refused(page().replace(total, total.replace("<strong>5.1</strong>", "<strong>4.9</strong>", 1)), "differs from Table 2")

    def test_the_total_row_of_every_passage_table_equals_table_2s_row_and_a_column_that_slipped_is_refused(self):
        doc = R.parse(page(), READ)
        for key, names in R.PASSAGE_ROWS.items():
            self.assertEqual(doc["tables"][key]["rows"][names[0]], doc["tables"]["2"]["rows"][R.TOTAL_OF[key]], key)
        for key, names in R.PASSAGE_ROWS.items():
            total = row_of(page(), names[0], key)
            cells = cells_of(total)[1:]
            self.assertEqual(len(cells), 6, key)
            i = next(i for i in range(5) if cells[i] != cells[i + 1])  # two neighbouring columns that differ (the Danish row holds two equal ones)
            slipped = with_cell(with_cell(total, i + 1, cells[i + 1]), i + 2, cells[i])
            self.assertNotEqual(slipped, total, key)
            self.refused(page().replace(total, slipped), f"Table {key}'s total for {R.TOTAL_OF[key]} differs from Table 2's row for {R.TOTAL_OF[key]}")
        # within 0.05 is the same: a rounding of the other table does not refuse
        total = row_of(page(), "Total oil flows through the Danish Straits", "7")
        R.parse(page().replace(total, with_cell(total, 1, "4.82")), READ)
        self.refused(page().replace(total, with_cell(total, 1, "4.86")), "differs from Table 2")

    def test_an_unknown_unit_is_refused(self):
        self.refused(page().replace("million barrels per day", "thousand barrels per day", 1), "is not one the atlas knows")
        lng = row_of(page(), "LNG flows through", "4")
        self.refused(page().replace(lng, lng.replace("billion  cubic feet per day", "million cubic metres per day")), "is not known")

    def test_the_release_dates_must_be_found_once_and_be_dates(self):
        self.refused(page().replace('<span class="releasedate">Release Date: November 16, 2026</span>', ""), "found 0 times")
        self.refused(page().replace("<strong>Release Date:</strong> November 10, 2026", "<strong>Release Date:</strong> 10 November 2026"), "Short-Term Energy Outlook was found 0 times")
        self.refused(page().replace("November 16, 2026</span>", "November 31, 2026</span>"), "is not a date")
        self.refused(page().replace("November 16, 2026</span>", "November 9, 2026</span>"), "dated before")

    def test_the_month_read_must_be_a_month(self):
        for bad in (None, "", "2026", "2026-13", "November 2026"):
            with self.assertRaises(R.Refused):
                R.parse(page(), bad)

    def test_a_page_with_no_table_is_refused(self):
        self.refused("<html><body><p>Page not found</p></body></html>", "was not found by its caption")


class NothingIsWrittenOnARefusal(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.cache = os.path.join(self.dir.name, "eia_steo_security.json")
        self.saved = os.path.join(self.dir.name, "saved.html")
        self.old = '{"old": "kept"}\n'

    def keep(self):
        with open(self.cache, "w", encoding="utf-8") as f:
            f.write(self.old)

    def save(self, html):
        with open(self.saved, "w", encoding="utf-8") as f:
            f.write(html)

    def test_a_good_page_writes_the_cache_and_a_second_read_writes_the_same_bytes(self):
        self.save(page())
        doc = R.read_file(self.saved, READ, self.cache)
        with open(self.cache, "rb") as f:
            first = f.read()
        self.assertEqual(json.loads(first), doc)
        R.read_file(self.saved, READ, self.cache)
        with open(self.cache, "rb") as f:
            self.assertEqual(f.read(), first)
        self.assertEqual(os.listdir(self.dir.name).count("eia_steo_security.json.part"), 0)

    def test_a_corrupted_page_is_refused_and_the_old_file_is_untouched(self):
        self.keep()
        self.save(page().replace("Table 2. Volume of crude oil and petroleum liquids", "Table 2. Something else"))
        with self.assertRaises(R.Refused):
            R.read_file(self.saved, READ, self.cache)
        self.assertEqual(slurp(self.cache), self.old)
        self.assertEqual(sorted(os.listdir(self.dir.name)), ["eia_steo_security.json", "saved.html"])

    def test_a_refusal_with_no_old_file_creates_none(self):
        self.save(page().replace("<td>5.1</td>", "<td>n/a</td>", 1))
        with self.assertRaises(R.Refused):
            R.read_file(self.saved, READ, self.cache)
        self.assertEqual(os.listdir(self.dir.name), ["saved.html"])

    def test_the_command_line_says_why_prints_nothing_to_stdout_and_exits_1(self):
        self.keep()
        self.save("<html></html>")
        err, out = io.StringIO(), io.StringIO()
        with mock.patch.object(R, "CACHE", self.cache), contextlib.redirect_stderr(err), contextlib.redirect_stdout(out):
            status = R.main(["--from-file", self.saved, "--read", READ])
        self.assertEqual(status, 1)
        self.assertIn("nothing written", err.getvalue())
        self.assertEqual(out.getvalue(), "")
        self.assertEqual(slurp(self.cache), self.old)

    def test_the_command_line_writes_a_good_page_and_wants_the_month_with_a_saved_file(self):
        self.save(page())
        out = io.StringIO()
        with mock.patch.object(R, "CACHE", self.cache), contextlib.redirect_stdout(out):
            self.assertEqual(R.main(["--from-file", self.saved, "--read", READ]), 0)
        self.assertEqual(json.loads(slurp(self.cache)), R.keep(R.parse(page(), READ), R.wanted_cells()))
        with mock.patch.object(R, "CACHE", self.cache), contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                R.main(["--from-file", self.saved])
            with self.assertRaises(SystemExit):
                R.main(["--read", READ])


class TheCacheKeepsOnlyWhatTheBuildUses(unittest.TestCase):
    """The whole of Tables 2 and 4 is validated, and the cache then keeps the cells that chokepoints.json (`from`) and the events name."""

    @classmethod
    def setUpClass(cls):
        cls.whole = R.parse(page(), READ)
        cls.cells = R.wanted_cells()

    def test_the_cells_wanted_are_those_of_the_specification_and_of_the_events(self):
        with open(R.SPEC, encoding="utf-8") as f:
            spec = json.load(f)
        named = {(s["from"]["table"], s["from"]["row"], s["from"]["quarter"]) for c in spec for s in c.get("shares", []) if "from" in s}
        self.assertTrue(named)
        self.assertEqual(self.cells, named | set(R.EVENT_CELLS))
        self.assertTrue(set(R.EVENT_CELLS) <= self.cells)

    def test_only_the_cells_named_are_kept_each_row_as_quarter_and_value_with_its_unit(self):
        kept = R.keep(self.whole, self.cells)
        got = {(key, name, q) for key, t in kept["tables"].items() for name, row in t["rows"].items() for q in row}
        self.assertEqual(got, self.cells)
        for key, name, q in self.cells:
            self.assertEqual(kept["tables"][key]["rows"][name][q], self.whole["tables"][key]["rows"][name][self.whole["tables"][key]["quarters"].index(q)])
        # the world's supply, the Hormuz products, the crude and product rows of every passage, and a table no row of which is named, are not kept
        self.assertNotIn(R.WORLD, kept["tables"]["2"]["rows"])
        self.assertEqual(sorted(kept["tables"]["4"]["rows"]), ["LNG flows through the Strait of Hormuz"])
        self.assertEqual(kept["tables"]["4"]["rowUnits"], {"LNG flows through the Strait of Hormuz": "bcf/d"})
        self.assertNotIn("rowUnits", kept["tables"]["2"])
        for key, names in R.PASSAGE_ROWS.items():
            for name in names[:3]:
                self.assertNotIn(name, kept["tables"].get(key, {"rows": {}})["rows"], f"Table {key}, {name}")
        self.assertNotIn("6", kept["tables"], "the Bab el-Mandeb has no LNG row: no cell of its table is named, and none is kept")
        for t in kept["tables"].values():
            for row in t["rows"].values():
                self.assertNotIn(None, row.values(), "a dash is never kept")
        # a quarter nobody names is not kept either (the quarters of a row are only those the rows name)
        self.assertNotIn("2Q25", kept["tables"]["2"]["rows"]["Strait of Malacca"])
        for key in ("s", "url", "released", "steo", "read"):
            self.assertEqual(kept[key], self.whole[key])
        for key, t in kept["tables"].items():
            self.assertEqual((t["title"], t["u"], t["quarters"]), tuple(self.whole["tables"][key][k] for k in ("title", "u", "quarters")))

    def test_less_than_a_fifth_of_the_cells_of_the_two_tables_are_kept(self):
        whole = sum(len(r) for t in self.whole["tables"].values() for r in t["rows"].values())
        kept = sum(len(r) for t in R.keep(self.whole, self.cells)["tables"].values() for r in t["rows"].values())
        self.assertEqual(whole, 6 * sum(len(t["rows"]) for t in self.whole["tables"].values()))
        self.assertEqual(kept, len(self.cells))
        self.assertLess(kept * 5, whole)

    def test_a_cell_named_that_the_page_lacks_is_refused_and_nothing_is_written(self):
        for bad in (("2", "Strait of Hormuz", "4Q26"), ("2", "Strait of Nowhere", "2Q26"), ("3", "Strait of Hormuz", "2Q26")):
            with self.assertRaises(R.Refused) as ctx:
                R.keep(self.whole, self.cells | {bad})
            self.assertIn(bad[1], str(ctx.exception))
        with tempfile.TemporaryDirectory() as d:
            saved, cache = os.path.join(d, "saved.html"), os.path.join(d, "cache.json")
            with open(saved, "w", encoding="utf-8") as f:
                f.write(page())
            with self.assertRaises(R.Refused):
                R.read_file(saved, READ, cache, cells=self.cells | {("2", "Strait of Hormuz", "4Q26")})
            self.assertEqual(os.listdir(d), ["saved.html"])

    def test_a_cell_named_that_is_a_dash_on_the_page_is_refused_naming_it_and_nothing_is_written(self):
        dash = ("6", "LNG flows through the Bab el-Mandeb Strait", "3Q26")
        with self.assertRaises(R.Refused) as ctx:
            R.keep(self.whole, self.cells | {dash})
        self.assertIn(f"the cell {dash} is a dash on the page", str(ctx.exception))
        # a cell of the same row that is a figure is kept, and the dashes that nothing names are read and left out: they do not stop the reading
        kept = R.keep(self.whole, self.cells | {("6", "LNG flows through the Bab el-Mandeb Strait", "4Q25")})
        self.assertEqual(kept["tables"]["6"]["rows"], {"LNG flows through the Bab el-Mandeb Strait": {"4Q25": 1.1}})
        with tempfile.TemporaryDirectory() as d:
            saved, cache = os.path.join(d, "saved.html"), os.path.join(d, "cache.json")
            with open(saved, "w", encoding="utf-8") as f:
                f.write(page())
            err = io.StringIO()
            with mock.patch.object(R, "wanted_cells", return_value=self.cells | {dash}), mock.patch.object(R, "CACHE", cache), contextlib.redirect_stderr(err):
                self.assertEqual(R.main(["--from-file", saved, "--read", READ]), 1)
            self.assertIn("is a dash on the page", err.getvalue())
            self.assertEqual(os.listdir(d), ["saved.html"])

    def test_a_dash_cell_read_as_zero_would_be_kept_as_a_figure_and_is_not(self):
        """The mutation "a dash read as 0.0": the whole table holds None where the page has a dash, never 0.0, and the cache keeps no cell of a dash."""
        six = self.whole["tables"]["6"]["rows"]["LNG flows through the Bab el-Mandeb Strait"]
        self.assertEqual(six.count(None), 4)
        self.assertNotIn(0.0, six)
        for key, t in R.load_cache()["tables"].items():
            for name, row in t["rows"].items():
                for q, v in row.items():
                    self.assertIsNotNone(v, (key, name, q))
                    self.assertNotEqual(cells_of(row_of(page(), name, key))[1:][t["quarters"].index(q)], "-", (key, name, q))

    def test_a_row_the_cache_does_not_keep_is_still_validated_before_the_cut(self):
        malacca = row_of(page(), "Strait of Malacca")
        self.assertNotIn(("2", "Strait of Malacca", "2Q26"), self.cells)
        with self.assertRaises(R.Refused) as ctx:
            R.parse(page().replace(malacca, malacca.replace("<td>16.7</td>", "<td>n/a</td>", 1)), READ)
        self.assertIn("is not a number", str(ctx.exception))
        world = row_of(page(), "World total oil supply")
        with self.assertRaises(R.Refused):
            R.parse(page().replace(world, ""), READ)

    def test_the_committed_cache_holds_exactly_the_cells_the_build_names(self):
        cache = R.load_cache()
        got = {(key, name, q) for key, t in cache["tables"].items() for name, row in t["rows"].items() for q in row}
        self.assertEqual(got, self.cells)
        for key, name, q in self.cells:
            R.cell(cache, key, name, q)

    def test_a_cell_the_cache_does_not_keep_is_a_key_error_that_says_to_read_the_page_again(self):
        cache = R.load_cache()
        for args in (("2", "Strait of Malacca", "2Q26"), ("2", "World total oil supply", "2Q26"), ("2", "Strait of Hormuz", "3Q25")):
            with self.assertRaises(KeyError) as ctx:
                R.cell(cache, *args)
            self.assertIn("read the page again", str(ctx.exception))


class TheLiveModeAsksTheRobotsFileFirst(unittest.TestCase):
    ROBOTS_OPEN = "User-agent: *\nAllow: /\nDisallow: /archive/\nDisallow: /oil_gas/\n"
    ROBOTS_CLOSED = "User-agent: *\nDisallow: /outlooks/steo/\n"

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.cache = os.path.join(self.dir.name, "eia_steo_security.json")
        self.calls = []

    def downloader(self, answers):
        def get_text(url, **kw):
            self.calls.append(url)
            a = answers[url]
            if isinstance(a, Exception):
                raise a
            return a
        return get_text

    def run_live(self, answers, today=datetime.date(2026, 12, 9)):
        return R.read_live(get_text=self.downloader(answers), today=today, cache=self.cache)

    def test_the_robots_file_is_asked_first_then_the_page_and_the_month_is_the_day_of_the_run(self):
        doc = self.run_live({R.ROBOTS: self.ROBOTS_OPEN, R.URL: page()})
        self.assertEqual(self.calls, [R.ROBOTS, R.URL])
        self.assertEqual(doc["read"], "2026-12")
        self.assertEqual(json.loads(slurp(self.cache)), doc)

    def test_a_disallowed_path_is_refused_and_the_page_is_never_asked_for(self):
        with open(self.cache, "w", encoding="utf-8") as f:
            f.write("old")
        with self.assertRaises(R.Refused) as ctx:
            self.run_live({R.ROBOTS: self.ROBOTS_CLOSED, R.URL: page()})
        self.assertIn("robots.txt disallows", str(ctx.exception))
        self.assertEqual(self.calls, [R.ROBOTS])
        self.assertEqual(slurp(self.cache), "old")

    def test_a_host_with_no_robots_file_is_allowed_but_any_other_failure_stops_the_run(self):
        doc = self.run_live({R.ROBOTS: R.fetch.FetchError("HTTP 404 for www.eia.gov/robots.txt"), R.URL: page()})
        self.assertEqual(doc["released"], "2026-11-16")
        self.calls.clear()
        with self.assertRaises(R.Refused) as ctx:
            self.run_live({R.ROBOTS: R.fetch.FetchError("HTTP 503 after 4 attempts (www.eia.gov)"), R.URL: page()})
        self.assertIn("robots file could not be read", str(ctx.exception))
        self.assertEqual(self.calls, [R.ROBOTS])

    def test_a_page_that_is_down_or_has_a_new_layout_writes_nothing(self):
        for answer in (R.fetch.FetchError("HTTP 503 after 4 attempts (www.eia.gov)"), "<html><body>a new layout</body></html>"):
            self.calls.clear()
            with self.assertRaises(R.Refused):
                self.run_live({R.ROBOTS: self.ROBOTS_OPEN, R.URL: answer})
            self.assertEqual(self.calls, [R.ROBOTS, R.URL])
            self.assertFalse(os.path.exists(self.cache))

    def test_the_script_asks_through_the_shared_downloader_and_nothing_schedules_it(self):
        with open(os.path.join(ROOT, "pipeline", "freight", "read_eia_security.py"), encoding="utf-8") as f:
            src = f.read()
        self.assertIn("from common import fetch", src)
        for forbidden in ("urllib.request", "urlopen(", "requests.get(", "requests.Session("):
            self.assertNotIn(forbidden, src)
        wf = os.path.join(ROOT, ".github", "workflows")
        for name in os.listdir(wf):
            with open(os.path.join(wf, name), encoding="utf-8") as f:
                text = f.read()
            self.assertNotIn("read_eia_security", text, name)
            self.assertNotIn("eia_steo_security", text, name)


class TheReleaseWatcher(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(WATCH, encoding="utf-8") as f:
            cls.entry = next(e for e in json.load(f) if e["id"] == "eia-steo-security")
        with open(R.CACHE, encoding="utf-8") as f:
            cls.cache = json.load(f)

    def test_the_pattern_finds_the_release_date_of_the_supplement_once_in_the_fragment(self):
        found = re.findall(self.entry["pattern"], page())
        self.assertEqual(found, ["November 16, 2026"])

    def test_the_pattern_does_not_take_the_date_of_the_outlook_in_the_page_head(self):
        self.assertEqual(re.findall(self.entry["pattern"], "<strong>Release Date:</strong> November 10, 2026"), [])

    def test_the_known_release_is_the_date_of_the_cache_written_as_the_page_writes_it(self):
        self.assertEqual(self.entry["known"], long_date(self.cache["released"]))
        self.assertEqual(self.entry["url"], R.URL)
        self.assertEqual(self.entry["rule"], "text")

    def test_the_entry_says_how_to_read_the_page_and_the_date_of_the_registry(self):
        todo = " ".join(self.entry["todo"])
        self.assertIn("read_eia_security.py", todo)
        self.assertIn("build_freight.py", todo)
        self.assertIn("known", todo)

    def test_the_watcher_reports_a_new_date_and_not_the_known_one(self):
        sys.path.insert(0, os.path.join(ROOT, "pipeline", "common"))
        import watch_releases as W
        same = W.check([self.entry], get_text=lambda u: page())
        self.assertEqual((same["changed"], same["same"], same["errors"]), ({}, ["eia-steo-security"], {}))
        new = W.check([self.entry], get_text=lambda u: page().replace("November 16, 2026</span>", "December 14, 2026</span>"))
        self.assertEqual(new["changed"]["eia-steo-security"]["now"], "December 14, 2026")


class TheFillOfTheRows(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cache = R.keep(R.parse(page(), READ), R.wanted_cells())

    def spec(self, **over):
        s = {"k": "petroleum-liquids", "from": {"table": "2", "row": "Strait of Hormuz", "quarter": "2Q26"}}
        s.update(over)
        return s

    def fill(self, share, events=()):
        chk = [{"id": "hormuz", "shares": [share, {"k": "crude-oil", "f": {"v": 14.7, "u": "mb/d", "y": "1H25", "s": "eia-chokepoints"}}]}]
        n = R.fill_shares(chk, self.cache, list(events))
        return n, chk[0]["shares"]

    def test_a_row_takes_value_unit_quarter_source_and_note_from_the_cache(self):
        n, shares = self.fill(self.spec(note="A note."))
        self.assertEqual(n, 1)
        self.assertEqual(shares[0], {"k": "petroleum-liquids", "f": {
            "v": 5.1, "u": "mb/d", "y": "2Q26", "s": "eia-steo-security", "n": "EIA, Global Energy Security Data, 16 November 2026, Table 2. A note."}})
        self.assertEqual(shares[1]["f"]["s"], "eia-chokepoints", "a row with no `from` is left as it is")

    def test_a_row_with_no_note_has_the_citation_alone(self):
        _, shares = self.fill(self.spec())
        self.assertEqual(shares[0]["f"]["n"], "EIA, Global Energy Security Data, 16 November 2026, Table 2")

    def test_the_unit_of_a_row_of_table_4_is_the_unit_of_its_label(self):
        _, shares = self.fill({"k": "lng", "from": {"table": "4", "row": "LNG flows through the Strait of Hormuz", "quarter": "4Q25"}})
        self.assertEqual((shares[0]["f"]["v"], shares[0]["f"]["u"]), (10.5, "bcf/d"))
        self.assertTrue(shares[0]["f"]["n"].endswith("Table 4"))

    def test_the_date_of_an_event_in_a_note_is_written_out_from_the_events_file(self):
        _, shares = self.fill(self.spec(note="Before the strikes of {date:ev}"), [{"id": "ev", "date": "2026-02-08"}])
        self.assertTrue(shares[0]["f"]["n"].endswith("Before the strikes of 8 February 2026"), shares[0]["f"]["n"])

    def test_a_row_or_quarter_or_table_the_cache_lacks_stops_the_build(self):
        for frm in ({"table": "2", "row": "Strait of Nowhere", "quarter": "2Q26"}, {"table": "2", "row": "Strait of Hormuz", "quarter": "4Q26"},
                    {"table": "3", "row": "Strait of Hormuz", "quarter": "2Q26"},
                    {"table": "2", "row": "Strait of Hormuz", "quarter": "3Q25"}):  # a quarter of the table the cache does not keep
            with self.assertRaises(KeyError) as ctx:
                self.fill(self.spec(**{"from": frm}))
            self.assertIn("chokepoint hormuz, share 0", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
