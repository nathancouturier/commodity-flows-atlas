"""Tests of the reader of the Census Bureau's port file of the imports (pipeline/trade/us_port_imports.py) and of the tracked cache it writes
(pipeline/cache/us_port_imports.csv.gz, us_port_names.csv, us_port_imports_meta.json).

1  the sums, on made-up records of the layout: the vessel weight by group, country and port, never the container weight, never a code of no group
2  the codes of a group in the file: no code is in two groups, and the steel headings that are scrap or ferro-alloys stay out of steel
3  the guards: each makes the run stop with its reason and writes nothing
4  the files written: the same bytes on a second run, one decimal, no value in dollars, no container weight, the names in sentence case
5  the tracked cache alone (it runs where raw/ does not exist): its sums are the totals of the meta file, every port and every country has a name
6  the module downloads nothing; without the file it exits 0 and leaves the cache as it is

Nothing here types a figure of the real file. The made-up records use codes that start with 99.
Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_us_port_imports.py"
"""
import csv
import gzip
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
import zipfile
from collections import defaultdict
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "trade"))

import census_countries  # noqa: E402
import hs_map  # noqa: E402
import us_port_imports as U  # noqa: E402

TABLE = {"alpha": ["9901"], "beta": ["9902", "990311"]}
PORTS = '"01","","PORTLAND, ME"\r\n"","0101","PORTLAND. ME"\r\n"","5301","HOUSTON,TX"\r\n"","4909","SAN JUAN, PR"\r\n'
LAYOUT = U.LAYOUTS[2024]


def record(code, country, port, ves_wgt=0, cnt_wgt=0, all_val=0, ves_val=0, year="2024", month="12"):
    """One record of the file: the fields that the reader takes, at the positions of the Bureau's layout, zeros elsewhere."""
    line = list(f"{code}{country}{port}{year}{month}".ljust(230, "0"))
    for (a, b), v in (((126, 140), all_val), ((171, 185), ves_val), ((186, 200), ves_wgt), ((216, 230), cnt_wgt)):
        line[a - 1:b] = str(v).rjust(b - a + 1, "0")
    return "".join(line) + "\r\n"


def lines():
    return [
        record("990110", "5700", "5301", ves_wgt=2_000_040, cnt_wgt=2_000_040, all_val=9, ves_val=9),
        record("990120", "5700", "5301", ves_wgt=1_000_000, all_val=7, ves_val=5),
        record("990110", "5880", "0101", ves_wgt=500_000, all_val=1, ves_val=1),
        record("990311", "5880", "4909", ves_wgt=300, all_val=1, ves_val=1),
        record("990312", "5880", "4909", ves_wgt=900_000, all_val=1, ves_val=1),  # a code of no group
        record("990110", "2831", "0101", ves_wgt=0, all_val=4),  # by air: no vessel weight
    ]


def make_zip(path, rows=None, members=("dporths6ir2412.txt",)):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name in members:
            z.writestr(name, "".join(lines() if rows is None else rows))


def read_bytes(path):
    with open(path, "rb") as f:
        return f.read()


class Sums(unittest.TestCase):
    def test_the_vessel_weight_is_summed_by_group_country_and_port(self):
        """Mutations: the container weight added (the first record has both), a code of no group kept, a record by air kept."""
        sums, n, year = U.read_rows(lines(), TABLE)
        self.assertEqual(sums, {("alpha", "5700", "5301"): 3_000_040, ("alpha", "5880", "0101"): 500_000, ("beta", "5880", "4909"): 300})
        self.assertEqual((n, year), (6, 2024))

    def test_a_layout_moved_by_one_position_does_not_read_the_same(self):
        for k in ("ves_wgt_yr", "port", "country"):
            a, b = LAYOUT[k]
            moved = {2024: {**LAYOUT, k: (a - 1, b - 1)}}
            try:
                got = U.read_rows(lines(), TABLE, moved)[0]
            except U.UD.Stop:
                continue  # the guards of a record see it first
            self.assertNotEqual(got, U.read_rows(lines(), TABLE)[0], k)


class Codes(unittest.TestCase):
    def test_a_code_that_two_groups_claim_is_an_error_of_the_table(self):
        with self.assertRaisesRegex(ValueError, "two groups"):
            U.group_of("990110", {"a": ["99"], "b": ["9901"]})
        self.assertIsNone(U.group_of("880110", TABLE))

    def test_no_code_of_the_atlas_is_in_two_groups_of_the_table(self):
        prefixes = {g: U.codes_of(g) for g in self.meta()["groups"]}
        for g in prefixes:
            for p in prefixes[g]:
                self.assertIn(U.group_of(p.ljust(6, "0"), prefixes), (g, None), (g, p))  # raises when two groups claim it

    def test_steel_is_its_chapter_without_the_headings_of_other_groups(self):
        prefixes = {"steel": U.codes_of("steel")}
        self.assertEqual(U.group_of("720839", prefixes), "steel")
        self.assertTrue(hs_map.STEEL_EXCLUDE)
        for h in hs_map.STEEL_EXCLUDE:
            self.assertIsNone(U.group_of(h.ljust(6, "0"), prefixes), h)

    def test_the_codes_of_the_cache_are_those_of_the_table_today(self):
        """A code changed in the table (or in the ones it is made from) without the file being read again."""
        for g, e in self.meta()["groups"].items():
            self.assertEqual(e["codes"], U.codes_of(g), g)

    @staticmethod
    def meta():
        with open(U.META_FILE, encoding="utf-8") as f:
            return json.load(f)


class Guards(unittest.TestCase):
    def stop(self, words, rows=None, **kw):
        with tempfile.TemporaryDirectory() as d:
            z, p = os.path.join(d, "X.ZIP"), os.path.join(d, "dist3.txt")
            make_zip(z, rows, kw.pop("members", ("dporths6ir2412.txt",)))
            with open(p, "w", encoding="latin-1", newline="") as f:
                f.write(kw.pop("ports", PORTS))
            with self.assertRaisesRegex(U.UD.Stop, words):
                U.extract(z, p, kw.pop("read", "2026-12-30"), prefixes=kw.pop("prefixes", TABLE), **kw)

    def test_each_guard_stops_the_run_with_its_reason(self):
        ok = lines()
        self.stop("LAYOUTS has an entry for", [record("990110", "5700", "5301", 1, year="2031")])
        self.stop("the record is of 2024-11", [*ok, record("990110", "5700", "5301", 1, month="11")])
        self.stop("the record is of 2023-12", [*ok, record("990110", "5700", "5301", 1, year="2023")])
        self.stop("is above the vessel weight", [*ok, record("990110", "5700", "5301", ves_wgt=5, cnt_wgt=6)])
        self.stop("is above the total value", [*ok, record("990110", "5700", "5301", ves_wgt=5, ves_val=2, all_val=1)])
        self.stop("shorter than the layout", [*ok, ok[0][:180] + "\r\n"])
        self.stop("is not a number", [*ok, ok[0].replace("000000002000040", "00000000200004x", 1)])
        self.stop("the group gamma .* has no row", ok, prefixes={**TABLE, "gamma": ["9907"]})
        self.stop("does not list: 0000", [*ok, record("990110", "0000", "5301", 1000)])
        self.stop("Schedule D does not list: 9999", [*ok, record("990110", "5700", "9999", 1000)])
        self.stop("the file has no record", [])
        self.stop("has 2 members", ok, members=("dporths6ir2412.txt", "dporths6ir2411.txt"))
        self.stop("lists the port 5301 twice", ok, ports=PORTS + '"","5301","AGAIN, TX"\r\n')
        self.stop("--read is the day", ok, read="30 December")

    def test_a_cache_that_loses_a_fifth_of_its_rows_stops_unless_accepted(self):
        before = [("alpha", f"{n:04d}", "5301", 10) for n in range(4)]
        self.stop("3 rows against 4 in the cache", previous_rows=before)
        with tempfile.TemporaryDirectory() as d:
            z, p = os.path.join(d, "X.ZIP"), os.path.join(d, "dist3.txt")
            make_zip(z)
            with open(p, "w", encoding="latin-1", newline="") as f:
                f.write(PORTS)
            files, _ = U.extract(z, p, "2026-12-30", previous_rows=before, accept=True, prefixes=TABLE)
            self.assertEqual(len(files), 3)


class Outputs(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = tmp.name
        self.zip, self.ports = os.path.join(self.tmp, "X.ZIP"), os.path.join(self.tmp, "dist3.txt")
        make_zip(self.zip)
        with open(self.ports, "w", encoding="latin-1", newline="") as f:
            f.write(PORTS)
        out = {k: os.path.join(self.tmp, n) for k, n in (("IMPORTS_FILE", "i.csv.gz"), ("NAMES_FILE", "n.csv"), ("META_FILE", "m.json"))}
        self.paths = list(out.values())
        for k, v in out.items():
            p = mock.patch.object(U, k, v)
            p.start()
            self.addCleanup(p.stop)
        p = mock.patch.object(U, "table", lambda: TABLE)
        p.start()
        self.addCleanup(p.stop)

    def run_main(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = U.main(["--zip", self.zip, "--ports", self.ports, *args])
        return code, out.getvalue(), err.getvalue()

    def test_the_command_writes_three_files_and_a_second_run_changes_no_byte(self):
        self.assertEqual(self.run_main("--read", "2026-12-30")[0], 0)
        first = [read_bytes(p) for p in self.paths]
        self.assertEqual(self.run_main("--read", "2026-12-30")[0], 0)
        self.assertEqual([read_bytes(p) for p in self.paths], first)
        self.assertEqual(sorted(os.listdir(self.tmp)), sorted(["X.ZIP", "dist3.txt", "i.csv.gz", "n.csv", "m.json"]), "no temporary file is left behind")

    def test_the_content_of_the_three_files(self):
        self.run_main("--read", "2026-12-30")
        rows = list(csv.reader(io.StringIO(gzip.decompress(read_bytes(self.paths[0])).decode("ascii"))))
        self.assertEqual(rows, [["group", "census_country", "port", "vessel_t"], ["alpha", "5700", "5301", "3000.0"], ["alpha", "5880", "0101", "500.0"], ["beta", "5880", "4909", "0.3"]])
        self.assertEqual(read_bytes(self.paths[1]).decode(), 'code,name\n0101,"Portland, ME"\n4909,"San Juan, PR"\n5301,"Houston, TX"\n')
        meta = json.loads(read_bytes(self.paths[2]))
        self.assertEqual((meta["file"], meta["year"], meta["read"], meta["ports"]["file"]), ("X.ZIP", 2024, "2026-12-30", "dist3.txt"))
        self.assertEqual(meta["groups"], {"alpha": {"codes": ["9901"], "kt": 3.5}, "beta": {"codes": ["9902", "990311"], "kt": 0.0}})
        self.assertEqual(U.read_cache_rows(), [("alpha", "5700", "5301", 30000), ("alpha", "5880", "0101", 5000), ("beta", "5880", "4909", 3)])

    def test_a_stop_writes_nothing_and_the_command_fails(self):
        make_zip(self.zip, [*lines(), record("990110", "5700", "9999", 1000)])
        code, _, err = self.run_main("--read", "2026-12-30")
        self.assertEqual(code, 1)
        self.assertIn("nothing was written", err)
        self.assertFalse(any(os.path.exists(p) for p in self.paths))


class TrackedCache(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = U.read_cache_rows()
        cls.meta = Codes.meta()
        with open(U.NAMES_FILE, encoding="utf-8", newline="") as f:
            cls.names = {r["code"]: r["name"] for r in csv.DictReader(f)}

    def test_the_rows_are_sorted_with_no_double_and_a_weight_each(self):
        keys = [r[:3] for r in self.rows]
        self.assertEqual(keys, sorted(set(keys)))
        self.assertTrue(all(r[3] > 0 for r in self.rows))

    def test_the_totals_of_the_meta_file_are_the_sums_of_the_rows(self):
        total = defaultdict(int)
        for g, _, _, t10 in self.rows:
            total[g] += t10
        self.assertEqual({g: round(t / 10000, 1) for g, t in total.items()}, {g: e["kt"] for g, e in self.meta["groups"].items()})

    def test_every_port_has_a_name_and_every_country_is_in_the_table_of_the_atlas(self):
        self.assertEqual({r[2] for r in self.rows}, set(self.names))
        self.assertLessEqual({r[1] for r in self.rows}, {c["code"] for c in census_countries.read()})
        for code, name in self.names.items():
            self.assertRegex(name, r"^[A-Z].*, [A-Z]{2}$", code)

    def test_the_meta_file_names_the_file_the_year_and_the_day(self):
        self.assertRegex(self.meta["file"], r"^PORTHS6MM\d{4}\.ZIP$")
        self.assertEqual(self.meta["file"][9:11], str(self.meta["year"])[2:])
        self.assertRegex(self.meta["read"], r"^\d{4}-\d\d-\d\d$")
        self.assertIn(self.meta["year"], U.LAYOUTS)
        for part in (self.meta, self.meta["ports"]):
            self.assertRegex(part["sha256"], r"^[0-9a-f]{64}$")

    def test_no_value_in_dollars_and_no_container_weight_is_kept(self):
        with gzip.open(U.IMPORTS_FILE, "rt", encoding="ascii") as f:
            self.assertEqual(f.readline().strip().split(","), U.IMPORTS_HEADER)
        self.assertNotRegex(json.dumps(self.meta).lower(), r"usd|dollar|container")


class NoNetwork(unittest.TestCase):
    def test_the_module_has_no_code_that_downloads(self):
        with open(U.__file__, encoding="utf-8") as f:
            text = f.read()
        for bad in ("urllib.request", "urlopen(", "requests.get(", "requests.Session(", "import fetch", "socket"):
            self.assertNotIn(bad, text)

    def test_without_the_file_the_command_says_so_exits_0_and_leaves_the_cache(self):
        paths = (U.IMPORTS_FILE, U.NAMES_FILE, U.META_FILE)
        before = [read_bytes(p) for p in paths]
        run = subprocess.run([sys.executable, "-I", U.__file__, "--zip", os.path.join(tempfile.gettempdir(), "no-such-census-file.zip"), "--read", "2026-12-30"],
                             capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertTrue(re.search("is not here; the cache stays as it is", run.stdout), run.stdout)
        self.assertEqual([read_bytes(p) for p in paths], before)


if __name__ == "__main__":
    unittest.main()
