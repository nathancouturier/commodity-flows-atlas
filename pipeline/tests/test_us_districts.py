"""Tests of the reader of the Census Bureau's export file by customs district (pipeline/trade/us_districts.py) and of the tracked cache it writes
(pipeline/cache/us_district_exports.csv.gz, us_district_names.csv, us_district_exports_meta.json).

1  the sums, on a synthetic file of the layout (pipeline/tests/fixtures/exdb_district_excerpt.txt: eight made-up records whose commodity codes start with 99, and
   district_excerpt.txt, three lines of the DISTRICT.txt layout); the expected sums are computed here by a loop of the test's own
2  the headings of SCHEDULE_B against the groups of pipeline/trade/hs_map.py
3  the guards: each makes the run stop, naming the record, and writes nothing
4  the files written: deterministic bytes, the header of the cache, no value in dollars, no container weight
5  the names of the districts in sentence case
6  the layout against the Bureau's own structure file (skips where raw/ is not on disk), against the other reader of the same file that is in the tree (pipeline/trade/us_lpg.py,
   whose positions are read from its source, so it runs everywhere) and against the reader of crude oil by district (skips while that module is absent)
7  the tracked cache alone (it runs where raw/ does not exist)
8  the module downloads nothing; without the zip it exits 0 and leaves the cache as it is

Nothing here types a count, a total or a year of the real files: they are read from the cache, the meta file and the atlas's own files.
Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_us_districts.py"
"""
import ast
import csv
import gzip
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from collections import defaultdict
from contextlib import redirect_stderr, redirect_stdout

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "trade"))

import census_countries  # noqa: E402
import hs_map  # noqa: E402
import us_districts as U  # noqa: E402

def read_bytes(path):
    with open(path, "rb") as f:
        return f.read()


# The fields that pipeline/trade/us_lpg.py reads from the same record (its function _census slices the line with a lambda `sl(line, first, last)`, 1-based, both ends
# included), by the name of the variable that takes the slice, to the name of the field in LAYOUTS.
LPG_VARIABLES = {"code": "commodity", "cty": "country", "val": "all_val_yr", "ves_val": "ves_val_yr", "ves_wgt": "ves_wgt_yr"}


def lpg_positions(source):
    """The positions that _census of us_lpg.py slices, read from its source text: {field of LAYOUTS: (first, last)}. The year and the month are the two slices of the
    pair that it adds to `years`."""
    fn = next(n for n in ast.walk(ast.parse(source)) if isinstance(n, ast.FunctionDef) and n.name == "_census")

    def cut(node):
        for c in ast.walk(node):
            if isinstance(c, ast.Call) and isinstance(c.func, ast.Name) and c.func.id == "sl":
                return (c.args[1].value, c.args[2].value)
        return None

    out = {}
    for n in ast.walk(fn):
        if isinstance(n, ast.Assign):
            target, value = n.targets[0], n.value
            pairs = zip(target.elts, value.elts) if isinstance(target, ast.Tuple) and isinstance(value, ast.Tuple) else [(target, value)]
            for t, v in pairs:
                if isinstance(t, ast.Name) and t.id in LPG_VARIABLES and cut(v):
                    out[LPG_VARIABLES[t.id]] = cut(v)
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "add" and isinstance(n.func.value, ast.Name) and n.func.value.id == "years":
            year, month = n.args[0].elts
            out["year"], out["month"] = cut(year), cut(month)
    return out


def layout_differences(theirs, ours):
    """The fields that two readers do not take from the same positions (or that one of them no longer names)."""
    shared = {"commodity", "country", "year", "month", "all_val_yr", "ves_val_yr", "ves_wgt_yr"}
    found = [f"the reader does not read the field {f}" for f in sorted(shared - set(theirs))]
    return found + [f"{f}: {tuple(theirs[f])} against {tuple(ours[f])}" for f in sorted(shared & set(theirs)) if tuple(theirs[f]) != tuple(ours[f])]


FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")
CACHE = os.path.join(ROOT, "pipeline", "cache")
REAL_ZIP = U.DEFAULT_ZIP
# the made-up groups of the fixture: their headings start with 99, a chapter no real code of these groups starts with
TABLE = {"alpha": ["9901"], "beta": ["9902", "990311"]}


def fixture_lines():
    with open(os.path.join(FIXTURES, "exdb_district_excerpt.txt"), "rb") as f:
        return [raw.decode("ascii") for raw in f]


def district_text():
    with open(os.path.join(FIXTURES, "district_excerpt.txt"), "rb") as f:
        return f.read().decode("ascii")


def country_text(codes):
    names = {c["code"]: c["name"] for c in census_countries.read()}
    return "".join(f"{c}{'':7s}{names[c]:50s}\r\n" for c in codes)


def put(line, field, text, layout=U.LAYOUTS[2024]):
    """The line with the field replaced by the text, right-aligned in the field's width (the numeric fields) or as it stands (the head)."""
    a, b = layout[field]
    return line[:a - 1] + text.rjust(b - a + 1) + line[b:]


def make_zip(path, lines=None, districts=None, countries=None):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("EXP_DETL.txt", "".join(fixture_lines() if lines is None else lines))
        z.writestr("DISTRICT.txt", district_text() if districts is None else districts)
        z.writestr("COUNTRY.txt", country_text(["5700", "5880", "2831"]) if countries is None else countries)


def expected_sums(lines, table=TABLE, layout=U.LAYOUTS[2024]):
    """The sums by group, country and district, by a loop of the test's own over the raw positions: the vessel weight (kilograms) of the rows that start a heading."""
    out = defaultdict(int)
    for line in lines:
        code, country, district = line[1:11], line[11:15], line[15:17]
        ves = int(line[278:293])
        for g, heads in table.items():
            if ves > 0 and any(code.startswith(h) for h in heads):
                out[(g, country, district)] += ves
    return dict(out)


class Sums(unittest.TestCase):
    def test_the_vessel_weight_is_summed_and_the_container_weight_is_not_added(self):
        """Mutation: adding cnt_wgt_yr to the weight. The first record of the fixture has the two fields equal (the container weight is all of the vessel weight)."""
        lines = fixture_lines()
        first = lines[0]
        self.assertEqual(first[278:293].strip(), first[308:323].strip(), "the fixture's first record has equal vessel and container weights")
        sums, n, year = U.read_rows(lines, U.LAYOUTS, TABLE)
        self.assertEqual(sums, expected_sums(lines))
        self.assertEqual((n, year), (len(lines), 2024))
        self.assertTrue(any(int(x[308:323]) > 0 for x in lines) and sums)

    def test_a_row_with_no_vessel_weight_is_dropped_and_the_air_weight_is_not_read(self):
        """Mutation: reading the air weight (air_wgt_yr, positions 249-263). The fifth record has an air weight and no vessel weight."""
        lines = fixture_lines()
        air = lines[4]
        self.assertGreater(int(air[248:263]), 0)
        self.assertEqual(int(air[278:293]), 0)
        sums, _, _ = U.read_rows(lines, U.LAYOUTS, TABLE)
        self.assertNotIn(("alpha", air[11:15], air[15:17]), sums)
        self.assertTrue(all(v > 0 for v in sums.values()))

    def test_a_heading_is_a_prefix_of_the_code_and_only_of_the_headings_of_the_table(self):
        """The record 990312... starts no heading of the table (beta has 990311 and 9902), and a record of another chapter starts none."""
        lines = fixture_lines()
        sums, _, _ = U.read_rows(lines, U.LAYOUTS, TABLE)
        self.assertNotIn(("beta", "5700", "53"), sums)
        self.assertIn(("beta", "2831", "53"), sums)
        self.assertEqual({g for g, _, _ in sums}, {"alpha", "beta"})

    def test_lpg_matches_271112_and_271113_and_not_271121_nor_the_heading_2711(self):
        """Mutation: matching LPG by the heading 2711, which would take natural gas (271121) and LNG (271111)."""
        index = U.heading_index()
        self.assertEqual(U.group_of("2711120010", index), "lpg")
        self.assertEqual(U.group_of("2711130000", index), "lpg")
        self.assertIsNone(U.group_of("2711210000", index))
        self.assertIsNone(U.group_of("2711110000", index))
        self.assertEqual(U.SCHEDULE_B["lpg"], ["271112", "271113"])
        self.assertEqual(U.group_of("2710192100", index), "refined-products")
        for left_out in ("2709000000", "2701120000", "3102100000", "3105200000"):
            self.assertIsNone(U.group_of(left_out, index), f"{left_out}: crude oil, coal and the fertilisers are not in the table")

    def test_a_heading_that_two_groups_share_is_an_error_of_the_table(self):
        with self.assertRaises(ValueError):
            U.heading_index({"a": ["1201"], "b": ["1201"]})
        with self.assertRaises(ValueError):
            U.group_of("12010000", [("1201", "a"), ("120", "b")])

    def test_a_layout_moved_by_one_position_is_not_read_the_same(self):
        """Mutation: one position of the layout moved by one. Each field of the layout moved to the left by one, the record is read differently or refused."""
        lines = fixture_lines()
        base = U.read_rows(lines, U.LAYOUTS, TABLE)
        for field, (a, b) in U.LAYOUTS[2024].items():
            moved = {2024: {**U.LAYOUTS[2024], field: (a - 1, b - 1)}}
            try:
                got = U.read_rows(lines, moved, TABLE)
            except U.Stop:
                continue
            self.assertNotEqual(got, base, f"the field {field} moved by one position is read as before")


class Headings(unittest.TestCase):
    def test_no_heading_of_the_table_starts_a_code_of_another_group_of_hs_map(self):
        """Mutation: a heading that is too short (2710 written 27, 7204 written 72) would start the codes of other groups."""
        for g, heads in U.SCHEDULE_B.items():
            for h in heads:
                for g2, codes in hs_map.HS.items():
                    if g2 == g:
                        continue
                    for c in codes:
                        self.assertFalse(c.rstrip("*").startswith(h), f"the heading {h} of {g} starts the code {c} of {g2}")

    def test_the_headings_of_a_group_cover_its_codes_of_hs_map(self):
        """Mutation: a heading that does not start the group's own HS 1992 codes (a typed heading of another product)."""
        for g, heads in U.SCHEDULE_B.items():
            self.assertIn(g, hs_map.HS, f"{g} is a group of hs_map.py")
            for c in hs_map.HS[g]:
                self.assertTrue(any(c.startswith(h) for h in heads), f"the code {c} of {g} starts no heading of the table")

    def test_the_groups_left_out_are_not_in_the_table(self):
        for g in ("crude-oil", "coal", "lng", "urea", "dap", "potash", "ammonia", "npk"):
            self.assertNotIn(g, U.SCHEDULE_B)

    def test_every_heading_is_four_or_six_digits(self):
        for heads in U.SCHEDULE_B.values():
            for h in heads:
                self.assertRegex(h, r"^(\d{4}|\d{6})$")


class Guards(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def stops(self, lines, *needles, table=TABLE, **kw):
        z = os.path.join(self.tmp, "x.zip")
        make_zip(z, lines, **{k: v for k, v in kw.items() if k in ("districts", "countries")})
        with self.assertRaises(U.Stop) as cm:
            U.extract(z, "2026-11-24", table=table, **{k: v for k, v in kw.items() if k in ("previous_rows", "accept")})
        for n in needles:
            self.assertIn(n, str(cm.exception))

    def test_a_container_weight_above_the_vessel_weight_stops_the_run_and_names_the_row(self):
        lines = fixture_lines()
        lines[2] = put(lines[2], "cnt_wgt_yr", "3500001")
        self.stops(lines, "9901000001", "district 30", "containerised vessel weight")

    def test_a_vessel_value_above_the_total_value_stops_the_run(self):
        """The check that shows the two vessel fields are read in the order the file has them (the layout member of the zip lists them the other way)."""
        lines = fixture_lines()
        lines[3] = put(lines[3], "ves_val_yr", "1501")
        self.stops(lines, "9902000001", "district 20", "vessel value")

    def test_a_record_of_another_month_or_of_another_year_stops_the_run(self):
        lines = fixture_lines()
        july = list(lines)
        july[5] = put(july[5], "month", "07")
        self.stops(july, "9903119999", "district 53", "December")
        other = list(lines)
        other[6] = put(other[6], "year", "2023")
        self.stops(other, "9903129999", "December of 2024")

    def test_a_file_of_a_year_with_no_layout_stops_the_run_and_names_the_year(self):
        lines = [put(x, "year", "2025") for x in fixture_lines()]
        self.stops(lines, "2025", "LAYOUTS")

    def test_a_record_shorter_than_the_layout_stops_the_run(self):
        lines = fixture_lines()
        lines[1] = lines[1][:250] + "\r\n"
        self.stops(lines, "shorter than the layout")

    def test_a_field_that_is_not_a_number_stops_the_run(self):
        lines = fixture_lines()
        lines[1] = put(lines[1], "ves_wgt_yr", "12x4")
        self.stops(lines, "not a number", "9901000002")

    def test_an_empty_file_stops_the_run(self):
        self.stops([], "no record")

    def test_a_group_of_the_table_with_no_row_stops_the_run(self):
        self.stops(fixture_lines(), "gamma", table={**TABLE, "gamma": ["9977"]})

    def test_a_country_code_that_the_country_file_does_not_list_stops_the_run(self):
        self.stops(fixture_lines(), "5880", countries=country_text(["5700", "2831"]))

    def test_a_district_that_the_district_file_does_not_list_stops_the_run(self):
        self.stops(fixture_lines(), "30", districts="\r\n".join(district_text().splitlines()[:1] + district_text().splitlines()[2:]))

    def test_a_cache_that_loses_a_fifth_of_its_rows_stops_the_run_unless_accepted(self):
        """Mutation: a floor of 80% removed. The fixture gives four rows against a cache of ten."""
        z = os.path.join(self.tmp, "x.zip")
        make_zip(z)
        previous = [("alpha", "5700", "20", 1)] * 10
        with self.assertRaises(U.Stop):
            U.extract(z, "2026-11-24", previous, False, TABLE)
        files, _ = U.extract(z, "2026-11-24", previous, True, TABLE)
        self.assertIn(U.EXPORTS_FILE, files)
        files, _ = U.extract(z, "2026-11-24", [("alpha", "5700", "20", 1)] * 4, False, TABLE)
        self.assertIn(U.EXPORTS_FILE, files)

    def test_the_day_read_is_given_and_is_a_day(self):
        z = os.path.join(self.tmp, "x.zip")
        make_zip(z)
        for bad in (None, "", "2026-11", "yesterday"):
            with self.assertRaises(U.Stop):
                U.extract(z, bad, table=TABLE)

    def test_a_stop_writes_nothing_and_the_command_fails(self):
        """The three files stay as they were, byte for byte, when a guard stops the run."""
        paths = {name: os.path.join(self.tmp, name) for name in ("e.csv.gz", "n.csv", "m.json")}
        before = {paths["e.csv.gz"]: U.gz_bytes(b"group,census_country,district,vessel_t\n"), paths["n.csv"]: b"before", paths["m.json"]: b"before"}
        for p, data in before.items():
            with open(p, "wb") as f:
                f.write(data)
        bad = fixture_lines()
        bad[2] = put(bad[2], "cnt_wgt_yr", "9999999")
        z = os.path.join(self.tmp, "x.zip")
        make_zip(z, bad)
        saved = (U.EXPORTS_FILE, U.NAMES_FILE, U.META_FILE, U.SCHEDULE_B)
        U.EXPORTS_FILE, U.NAMES_FILE, U.META_FILE = paths["e.csv.gz"], paths["n.csv"], paths["m.json"]
        try:
            err = io.StringIO()
            with redirect_stderr(err), redirect_stdout(io.StringIO()):
                code = U.main(["--zip", z, "--read", "2026-11-24"])
        finally:
            U.EXPORTS_FILE, U.NAMES_FILE, U.META_FILE, U.SCHEDULE_B = saved
        self.assertEqual(code, 1)
        self.assertIn("nothing was written", err.getvalue())
        for p, data in before.items():
            with open(p, "rb") as f:
                self.assertEqual(f.read(), data)


class Outputs(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.zip = os.path.join(self.tmp, "EXDB2412.ZIP")
        make_zip(self.zip)

    def files(self):
        files, report = U.extract(self.zip, "2026-11-24", table=TABLE)
        return {os.path.basename(p): data for p, data in files.items()}, report

    def test_the_cache_holds_the_sums_in_tonnes_with_one_decimal_sorted(self):
        files, _ = self.files()
        rows = list(csv.reader(io.StringIO(gzip.decompress(files["us_district_exports.csv.gz"]).decode("ascii"))))
        self.assertEqual(rows[0], ["group", "census_country", "district", "vessel_t"])
        want = {k: v for k, v in expected_sums(fixture_lines()).items()}
        got = {(g, c, d): t for g, c, d, t in rows[1:]}
        self.assertEqual(got, {k: f"{v / 1000:.1f}" for k, v in want.items()})
        self.assertEqual(rows[1:], sorted(rows[1:]))
        self.assertTrue(all(re.fullmatch(r"\d+\.\d", r[3]) and float(r[3]) > 0 for r in rows[1:]))

    def test_the_bytes_are_the_same_on_a_second_run_and_the_gzip_has_no_time(self):
        a, _ = self.files()
        b, _ = self.files()
        self.assertEqual(a, b)
        gz = a["us_district_exports.csv.gz"]
        self.assertEqual(gz[:2], b"\x1f\x8b")
        self.assertEqual(gz[4:8], b"\x00\x00\x00\x00", "mtime 0")
        self.assertEqual(gz[3], 0, "no file name in the header")

    def test_the_command_writes_the_three_files_and_a_second_run_changes_no_byte(self):
        paths = (U.EXPORTS_FILE, U.NAMES_FILE, U.META_FILE, U.SCHEDULE_B)
        U.EXPORTS_FILE, U.NAMES_FILE, U.META_FILE, U.SCHEDULE_B = tuple(os.path.join(self.tmp, n) for n in ("e.csv.gz", "n.csv", "m.json")) + (TABLE,)
        try:
            with redirect_stdout(io.StringIO()):
                self.assertEqual(U.main(["--zip", self.zip, "--read", "2026-11-24"]), 0)
                first = [read_bytes(p) for p in (U.EXPORTS_FILE, U.NAMES_FILE, U.META_FILE)]
                self.assertEqual(U.main(["--zip", self.zip, "--read", "2026-11-24"]), 0)
                second = [read_bytes(p) for p in (U.EXPORTS_FILE, U.NAMES_FILE, U.META_FILE)]
        finally:
            U.EXPORTS_FILE, U.NAMES_FILE, U.META_FILE, U.SCHEDULE_B = paths
        self.assertEqual(first, second)
        self.assertEqual(sorted(os.listdir(self.tmp)), sorted(["EXDB2412.ZIP", "e.csv.gz", "n.csv", "m.json"]), "no temporary file is left behind")

    def test_the_meta_file_names_the_file_the_layout_and_the_totals(self):
        files, _ = self.files()
        meta = json.loads(files["us_district_exports_meta.json"])
        self.assertEqual(set(meta), {"file", "sha256", "bytes", "layout", "year", "read", "groups"})
        self.assertEqual((meta["file"], meta["layout"], meta["year"], meta["read"]), ("EXDB2412.ZIP", 2024, 2024, "2026-11-24"))
        self.assertEqual(meta["bytes"], os.path.getsize(self.zip))
        self.assertRegex(meta["sha256"], r"^[0-9a-f]{64}$")
        want = expected_sums(fixture_lines())
        for g, heads in TABLE.items():
            self.assertEqual(meta["groups"][g]["headings"], heads)
            self.assertAlmostEqual(meta["groups"][g]["kt"], sum(v for (gg, _, _), v in want.items() if gg == g) / 1e6, places=1)

    def test_the_names_are_those_of_the_district_file_in_sentence_case(self):
        files, _ = self.files()
        rows = list(csv.reader(io.StringIO(files["us_district_names.csv"].decode("utf-8"))))
        self.assertEqual(rows, [["code", "name"], ["20", "New Orleans, LA"], ["30", "Seattle, WA"], ["53", "Houston-Galveston, TX"]])

    def test_a_country_code_with_weight_and_no_iso3_is_reported_with_its_weight(self):
        _, report = self.files()
        table = {r["code"]: r for r in census_countries.read()}
        self.assertEqual(table["2831"]["iso3"], "", "the fixture's code 2831 has no ISO3 in the atlas's table")
        kg = expected_sums(fixture_lines())[("beta", "2831", "53")]
        line = [x for x in report if "2831" in x]
        self.assertEqual(len(line), 1, report)
        self.assertIn(f"{kg / 1e6:,.1f} kt", line[0])
        self.assertFalse([x for x in report if "5700" in x or "5880" in x], "a code with an ISO3 is not reported")

    def test_the_cache_has_no_value_column_no_container_column_and_the_module_no_usd(self):
        """Mutation: adding a column of values to the cache. The Bureau's no-dollar condition: no `usd` key anywhere in the module, no value or container column in a cache."""
        files, _ = self.files()
        header = gzip.decompress(files["us_district_exports.csv.gz"]).decode("ascii").splitlines()[0].split(",")
        self.assertEqual(header, U.EXPORTS_HEADER)
        for col in header:
            self.assertFalse(re.search(r"usd|val|cnt|container|card", col), col)
        with open(U.__file__, encoding="utf-8") as f:
            source = f.read()
        self.assertNotRegex(source, r"(?i)\busd\b")
        self.assertNotIn("usd", U.EXPORTS_HEADER + U.NAMES_HEADER)
        meta = json.loads(files["us_district_exports_meta.json"])
        self.assertNotRegex(json.dumps(meta), r"usd|cnt_wgt|container")


class Names(unittest.TestCase):
    def test_the_rule_on_the_examples_of_the_file(self):
        for raw, want in {"NEW ORLEANS, LA": "New Orleans, LA", "COLUMBIA-SNAKE, OR": "Columbia-Snake, OR", "ST. ALBANS, VT": "St. Albans, VT",
                          "DALLAS-FORT WORTH, TX": "Dallas-Fort Worth, TX", "U.S. VIRGIN ISLANDS": "U.S. Virgin Islands", "WASHINGTON, DC": "Washington, DC",
                          "NORFOLK/MOBILE/CHARLESTON": "Norfolk/Mobile/Charleston", "EL PASO, TX": "El Paso, TX"}.items():
            self.assertEqual(U.sentence_case(raw), want)

    def test_the_rule_adds_no_word_the_file_lacks(self):
        """The page never invents a word such as "River": every word of the result is a word of the file's name, whatever the case."""
        for raw in ("COLUMBIA-SNAKE, OR", "HOUSTON-GALVESTON, TX", "SAN FRANCISCO, CA", "VESSELS UNDER OWN POWER"):
            self.assertEqual(re.findall(r"[a-z]+", U.sentence_case(raw).lower()), re.findall(r"[a-z]+", raw.lower()))

    def test_the_names_of_the_tracked_cache_that_the_rule_cannot_place_are_the_ones_reviewed(self):
        """A name with no state after a comma is not a place of a state: the rule can only capitalise it. A new one is a name a person reads before this list changes."""
        with open(os.path.join(CACHE, "us_district_names.csv"), encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        unplaced = sorted(r["name"] for r in rows if not re.search(r", [A-Z]{2}$", r["name"]))
        self.assertEqual(unplaced, ["Low Value", "Mail Shipments", "Norfolk/Mobile/Charleston", "Savannah/Wilmington", "U.S. Virgin Islands", "Vessels Under Own Power"])

    def test_a_district_file_with_the_same_code_twice_stops(self):
        with self.assertRaises(U.Stop):
            U.parse_districts("20NEW ORLNEW ORLEANS, LA\r\n20NEW ORLNEW ORLEANS, LA\r\n")


class Layout(unittest.TestCase):
    @unittest.skipUnless(os.path.exists(REAL_ZIP), "raw/census/exdb2412/EXDB2412.ZIP is not on disk (raw/ is not tracked)")
    def test_the_positions_are_those_of_the_structure_file_of_the_zip(self):
        """The head fields, the total value and the container weight are at the positions that the widths of DOCUMENTATION/EXP_DETL.STR add up to. The structure file lists the vessel
        value and the vessel weight in the other order than the file has them, so the pair is compared as a pair of positions. Mutation: one position moved by one."""
        with zipfile.ZipFile(REAL_ZIP) as z:
            lines = z.read("DOCUMENTATION/EXP_DETL.STR").decode("latin-1").splitlines()
        pos, at = {}, 1
        for line in lines:
            tokens = line.split()
            if not tokens:
                continue
            # "NAME TYPE WIDTH DECIMALS": the name runs into the type when it fills its column (ALL_VAL_YRN 15 0N)
            name = tokens[0] if len(tokens) == 4 else tokens[0][:-1]
            width = int(tokens[-2])
            pos[name] = (at, at + width - 1)
            at += width
        want = U.LAYOUTS[2024]
        self.assertEqual(want["commodity"], pos["COMMODITY"])
        self.assertEqual(want["country"], pos["CTY_CODE"])
        self.assertEqual(want["district"], pos["DISTRICT"])
        self.assertEqual(want["year"], pos["YEAR"])
        self.assertEqual(want["month"], pos["MONTH"])
        self.assertEqual(want["all_val_yr"], pos["ALL_VAL_YR"])
        self.assertEqual(want["cnt_wgt_yr"], pos["CNT_WGT_YR"])
        self.assertEqual({want["ves_val_yr"], want["ves_wgt_yr"]}, {pos["VES_WGT_YR"], pos["VES_VAL_YR"]})
        self.assertEqual(want["ves_wgt_yr"], pos["VES_VAL_YR"], "the file's own order is the other one than the structure file lists")

    def test_the_other_reader_of_the_same_file_in_the_tree_reads_the_same_positions_in_the_fields_both_read(self):
        """The reader of LPG (pipeline/trade/us_lpg.py) slices the same member of the same file with positions typed in its own function: this module's layout must be the same
        on every field both read (commodity, country, year, month, total value, vessel value, vessel weight). The positions are read from the source text of us_lpg.py, so the
        test needs no file of raw/. Mutation: one position moved by one in either module (proved below on a copy of the source and on a copy of the layout)."""
        with open(os.path.join(ROOT, "pipeline", "trade", "us_lpg.py"), encoding="utf-8") as f:
            source = f.read()
        theirs = lpg_positions(source)
        self.assertEqual(layout_differences(theirs, U.LAYOUTS[2024]), [])
        # the comparison does fail when one position moves by one, in either module
        moved = source.replace("sl(line, 264, 278)", "sl(line, 265, 279)")
        self.assertNotEqual(moved, source, "the slice of the vessel value is no longer typed as sl(line, 264, 278) in us_lpg.py: update this mutation")
        self.assertEqual(len(layout_differences(lpg_positions(moved), U.LAYOUTS[2024])), 1)
        ours = dict(U.LAYOUTS[2024], ves_wgt_yr=(280, 294))
        self.assertEqual(len(layout_differences(theirs, ours)), 1)
        # and it fails when the other reader no longer names a field (a renamed variable would otherwise leave the comparison empty)
        renamed = source.replace("ves_wgt = ", "vessel_weight = ", 1)
        self.assertNotEqual(renamed, source)
        self.assertEqual(len(layout_differences(lpg_positions(renamed), U.LAYOUTS[2024])), 1)

    def test_the_other_reader_of_the_same_file_reads_the_same_positions_in_the_fields_both_read(self):
        """Mutation: one position moved by one in either module. The reader of crude oil by district (pipeline/trade/us_crude_districts.py) reads the same member of the same file. It
        types no position: it reads them from the layout file that comes with the data (`read_layout`, 0-based, the end excluded), so the positions are read here from the tracked
        excerpt of that layout (and from the file itself where raw/ holds it), turned into this module's 1-based first and last positions, and every field both modules read is the
        same position; where the module is not in the tree the test is skipped."""
        path = os.path.join(ROOT, "pipeline", "trade", "us_crude_districts.py")
        if not os.path.exists(path):
            self.skipTest("pipeline/trade/us_crude_districts.py is not in this tree: the two readers cannot disagree yet")
        spec = importlib.util.spec_from_file_location("us_crude_districts", path)
        other = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(other)
        self.assertTrue(callable(getattr(other, "read_layout", None)), "us_crude_districts.py must expose read_layout, the positions it reads from the layout file, so that this test can compare them")
        sources = [os.path.join(ROOT, "pipeline", "tests", "fixtures", "exdb_crude_layout.str")]
        if os.path.isfile(getattr(other, "LAYOUT", "")):
            sources.append(other.LAYOUT)

        def positions(lines):
            return {k.lower(): (a + 1, b) for k, (a, b) in other.read_layout(lines).items()}
        for src in sources:
            with open(src, encoding="ascii") as f:
                lines = f.read().splitlines()
            theirs = positions(lines)
            shared = set(theirs) & set(U.LAYOUTS[2024])
            self.assertTrue({"commodity", "district", "year", "month"} <= shared, f"the two modules share these fields: {sorted(shared)}")
            for field in sorted(shared):
                self.assertEqual(theirs[field], U.LAYOUTS[2024][field], (os.path.basename(src), field))
            # the comparison does fail when one position moves by one: a first field one character wider moves every position after it
            self.assertEqual(lines[0][:2], "DF")
            widened = positions(["DF        C  2  0N"] + lines[1:])
            self.assertEqual([f for f in sorted(shared) if widened[f] != U.LAYOUTS[2024][f]], sorted(shared))


class TrackedCache(unittest.TestCase):
    """The cache in the tree, by itself: it runs where raw/ does not exist."""

    @classmethod
    def setUpClass(cls):
        cls.rows = U.read_cache_rows()
        with open(U.META_FILE, encoding="utf-8") as f:
            cls.meta = json.load(f)
        with open(U.NAMES_FILE, encoding="utf-8", newline="") as f:
            cls.names = {r["code"]: r["name"] for r in csv.DictReader(f)}

    def test_the_header_and_the_rows(self):
        with gzip.open(U.EXPORTS_FILE, "rt", encoding="ascii", newline="") as f:
            self.assertEqual(f.readline().rstrip("\n").split(","), ["group", "census_country", "district", "vessel_t"])
        self.assertEqual(self.rows, sorted(self.rows))
        self.assertTrue(all(r[3] > 0 for r in self.rows))
        self.assertEqual(len(set((g, c, d) for g, c, d, _ in self.rows)), len(self.rows), "one row for a group, a country and a district")
        with open(U.EXPORTS_FILE, "rb") as f:
            head = f.read(10)
        self.assertEqual(head[4:8], b"\x00\x00\x00\x00", "gzip with mtime 0")

    def test_the_groups_of_the_cache_are_the_groups_of_the_table(self):
        self.assertEqual({r[0] for r in self.rows}, set(U.SCHEDULE_B))
        self.assertEqual(set(self.meta["groups"]), set(U.SCHEDULE_B))
        for g, e in self.meta["groups"].items():
            self.assertEqual(e["headings"], U.SCHEDULE_B[g])

    def test_the_totals_of_the_meta_file_are_the_sums_of_the_cache(self):
        for g, e in self.meta["groups"].items():
            self.assertAlmostEqual(e["kt"], sum(r[3] for r in self.rows if r[0] == g) / 10000, places=1)

    def test_every_district_has_a_name_and_every_country_code_is_in_the_atlas_table(self):
        table = {r["code"] for r in census_countries.read()}
        self.assertFalse({d for _, _, d, _ in self.rows} - set(self.names))
        self.assertFalse({c for _, c, _, _ in self.rows} - table, "a Census country code of the cache that the table of codes does not list")

    def test_the_meta_file_names_the_file_and_the_year(self):
        m = self.meta
        self.assertEqual(set(m), {"file", "sha256", "bytes", "layout", "year", "read", "groups"})
        self.assertIn(m["layout"], U.LAYOUTS)
        self.assertEqual(m["file"], f"EXDB{str(m['year'])[2:]}12.ZIP")
        self.assertRegex(m["read"], r"^\d{4}-\d{2}-\d{2}$")
        self.assertRegex(m["sha256"], r"^[0-9a-f]{64}$")

    def test_no_value_in_dollars_and_no_container_weight_in_the_tracked_files(self):
        for path in (U.EXPORTS_FILE, U.NAMES_FILE, U.META_FILE):
            if path.endswith(".gz"):
                with gzip.open(path, "rt", encoding="ascii") as f:
                    data = f.readline()
            else:
                with open(path, encoding="utf-8") as f:
                    data = f.read()
            self.assertNotRegex(data.lower(), r"usd|container|cnt_|_val|dollar")


class NoNetwork(unittest.TestCase):
    def test_the_module_has_no_code_that_downloads(self):
        with open(U.__file__, encoding="utf-8") as f:
            text = f.read()
        for bad in ("urllib.request", "urlopen(", "requests.get(", "requests.Session(", "import fetch", "fetch.get_", "fetch.download", "socket"):
            self.assertNotIn(bad, text)

    def test_without_the_zip_the_command_says_so_exits_0_and_leaves_the_cache(self):
        before = {p: read_bytes(p) for p in (U.EXPORTS_FILE, U.NAMES_FILE, U.META_FILE)}
        run = subprocess.run([sys.executable, "-I", U.__file__, "--zip", os.path.join(tempfile.gettempdir(), "no-such-census-file.zip")], capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("is not here", run.stdout)
        self.assertIn("cache stays as it is", run.stdout)
        self.assertEqual({p: read_bytes(p) for p in before}, before)

    def test_the_default_zip_is_the_december_file_under_raw(self):
        self.assertTrue(U.DEFAULT_ZIP.endswith(os.path.join("raw", "census", "exdb2412", "EXDB2412.ZIP")))

    def test_the_command_needs_the_day_read_when_the_zip_is_there(self):
        with tempfile.TemporaryDirectory() as d:
            z = os.path.join(d, "x.zip")
            make_zip(z)
            err = io.StringIO()
            with redirect_stderr(err), redirect_stdout(io.StringIO()):
                self.assertEqual(U.main(["--zip", z]), 1)
            self.assertIn("--read", err.getvalue())


if __name__ == "__main__":
    unittest.main()
