"""Tests of the products file of the Refined products page (data/commodities/products/refined-products.json, built by
pipeline/commodities/oil_products.py): demand by product of the 25 largest consumers and the world.

The expectations are read from the tracked files and from raw/eia/INTL.txt (skipped without it), never typed: the countries, the
years and the figures come from the files; each expected value is recomputed here with this file's own arithmetic. Each test names
the mutation it catches.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_oil_products.py"
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
for sub in ("commodities", "common"):
    sys.path.insert(0, os.path.join(ROOT, "pipeline", sub))

import inputs as I  # noqa: E402
import oil_products as OP  # noqa: E402

INTL = os.path.join(ROOT, "raw", "eia", "INTL.txt")
HAS_EIA = os.path.exists(INTL)
FILE = os.path.join(ROOT, OP.FILE)
PAGE = os.path.join(ROOT, "data", "commodities", "refined-products.json")


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def raw_signed(sid, year):
    """The number of one annual series of the EIA file for a year, whatever its sign, or None when there is none. Read line by line, not
    through the builder's class."""
    key = f'"series_id":"{sid}"'
    with open(INTL, encoding="utf-8") as f:
        for line in f:
            if key in line[:80]:
                for p, v in json.loads(line)["data"]:
                    if p == str(year):
                        return float(v) if isinstance(v, (int, float)) else None
                return None
    return None


def raw_year(sid, year):
    """raw_signed, but None for a value that is not above zero: the builder's helper reads positive values only (EIA gives a few small
    negative or zero figures for kerosene, which are no figure here)."""
    v = raw_signed(sid, year)
    return v if v is not None and v > 0 else None


def within(a, b, tol):
    return abs(a - b) <= tol * max(abs(b), 1e-9)


class Fake:
    """An object of the shape of the builder's `Eia` class: `s[(family, unit)][geography][year]`, `latest_year`, `country_values`."""

    def __init__(self, series):
        self.s = series

    def latest_year(self, *keys):
        years = None
        for k in keys:
            ys = set(self.s[k].get("WORL", {}))
            years = ys if years is None else years & ys
        return max(years)

    def country_values(self, key, year):
        return [(c, v[year]) for c, v in self.s[key].items() if c != "WORL" and year in v and v[year] > 0]

    def country_below_zero(self, key, year):
        return [(c, v[year]) for c, v in self.s[key].items() if c != "WORL" and year in v and v[year] < 0]


def fake(rows, year=2025):
    """`rows`: {code: {column: value or None}} -> the seven series of the demand table. The jet column is 63-2 and 64-2: a row's `jet` is
    written to the first and its `kerosene`, when it has one, to the second."""
    key = {"gasoline": ("62-2", "TBPD"), "jet": ("63-2", "TBPD"), "gasoil": ("65-2", "TBPD"), "fueloil": ("66-2", "TBPD"),
           "lpg": ("67-2", "TBPD"), "other": ("68-2", "TBPD"), "total": ("5-2", "TBPD")}
    key["kerosene"] = ("64-2", "TBPD")
    s = {k: {} for k in key.values()}
    for code, v in rows.items():
        for col, x in v.items():
            if x is not None:
                s[key[col]][code] = {year: x}
    for k in s:
        s[k]["WORL"] = {year: sum(v[year] for c, v in s[k].items() if c != "WORL")}
    return Fake(s)


class Demand(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = load(FILE)
        cls.d = cls.doc["demand"]
        cls.page = load(PAGE)

    def test_every_row_adds_up_to_its_total_and_the_total_is_the_pages_consumption(self):
        """Mutation: a total read from 54-2 for one country (the page's consumption row is 5-2) fails the second assertion."""
        cons = {r["c"]: r["v"] for r in self.page["consumption"]["rows"]}
        self.assertEqual(self.d["y"], self.page["consumption"]["y"])
        for r in self.d["rows"]:
            v = r["v"]
            have = sum(x for k, x in v.items() if k != "total" and x is not None)
            self.assertTrue(within(have, v["total"], OP.TOLERANCE), f"{r['c']}: {have} against {v['total']}")
            self.assertAlmostEqual(v["total"], cons[r["c"]], delta=0.051, msg=r["c"])

    def test_the_gasoline_gas_oil_and_fuel_oil_columns_are_the_top_consumers_tables(self):
        """Mutation: a column read from another series (65-2 for 66-2) fails against the table of the same page."""
        tables = {x["key"]: x["table"] for x in self.page["extra"]}
        for col, key in (("gasoline", "motor-gasoline-consumption"), ("gasoil", "distillate-fuel-oil-consumption"), ("fueloil", "residual-fuel-oil-consumption")):
            t = tables[key]
            self.assertEqual(t["y"], self.d["y"])
            by = {r["c"]: r["v"] for r in t["rows"]}
            for r in self.d["rows"]:
                self.assertAlmostEqual(r["v"][col], by[r["c"]], delta=0.051, msg=f"{col} {r['c']}")

    def test_the_rows_are_the_largest_consumers_once_each_sorted_by_total(self):
        """Mutation: a row twice, or rows in another order."""
        totals = [r["v"]["total"] for r in self.d["rows"]]
        self.assertEqual(totals, sorted(totals, reverse=True))
        codes = [r["c"] for r in self.d["rows"]]
        self.assertEqual(len(codes), len(set(codes)))
        self.assertLessEqual(len(codes), OP.DEMAND_ROWS)
        # no country of the page's consumption table that is not in the rows is larger than the smallest row
        smallest = min(totals)
        shown = set(codes)
        for r in self.page["consumption"]["rows"]:
            if r["c"] not in shown:
                self.assertLessEqual(r["v"], smallest + 0.051, r["c"])

    def test_the_file_is_what_the_module_writes(self):
        """Mutation: a file edited by hand, or a module that writes other bytes than the tracked ones."""
        with open(FILE, "rb") as f:
            self.assertEqual(f.read(), OP.render(OP.build(eia=None)).encode("utf-8"))
        self.assertEqual(self.doc["grouping"], "Atlas grouping")
        self.assertEqual(self.doc["products"], OP.PRODUCTS)
        self.assertEqual(self.d["cols"], OP.DEMAND_COLS)
        self.assertEqual(self.d["series"], {c: [k[0] for k in ks] for c, ks in OP.DEMAND_KEYS.items()})
        self.assertEqual({p["k"]: p["g"] for p in OP.PRODUCTS if p["g"] == "dirty"}, {"fueloil": "dirty"})
        self.assertNotIn("naphtha", self.d["cols"])


@unittest.skipUnless(HAS_EIA, "raw/eia/INTL.txt is not on this machine")
class AgainstTheEiaFile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = load(FILE)["demand"]

    def test_the_world_is_the_eia_series_and_not_the_sum_of_the_rows(self):
        """Mutation: a world row that is the sum of the 25 rows."""
        y = self.d["y"]
        for col, ks in OP.DEMAND_KEYS.items():
            got = [raw_year(f"INTL.{k[0]}-WORL-{k[1]}.A", y) for k in ks]
            got = [g for g in got if g is not None]
            self.assertAlmostEqual(self.d["world"][col], round(sum(got), 1), places=1, msg=col)
        self.assertGreater(self.d["world"]["total"], sum(r["v"]["total"] for r in self.d["rows"]) + 1, "the rows are not the world")

    def test_a_country_with_no_kerosene_series_has_its_jet_figure_from_the_jet_series_alone(self):
        """Countries are chosen by what the file holds ("has 63-2 and no 64-2"), never by name. Mutation: dropping 64-2 from the jet column
        fails the second half (a country with both); reading 64-2 as a missing jet fails the first."""
        y = self.d["y"]
        alone, both = [], []
        for r in self.d["rows"]:
            jet, kero = raw_year(f"INTL.63-2-{r['c']}-TBPD.A", y), raw_year(f"INTL.64-2-{r['c']}-TBPD.A", y)
            if jet is not None and kero is None:
                alone.append((r, jet))
            elif jet is not None and kero:
                both.append((r, jet, kero))
        for r, jet in alone:
            self.assertAlmostEqual(r["v"]["jet"], jet, delta=0.051, msg=f"{r['c']}: jet from 63-2 alone")
        self.assertTrue(both, "no row has both series: the second half cannot be proved on this file")
        for r, jet, kero in both:
            self.assertAlmostEqual(r["v"]["jet"], jet + kero, delta=0.101, msg=f"{r['c']}: 63-2 and 64-2 added")
            self.assertGreater(r["v"]["jet"], jet + 0.5 * kero - 0.1, r["c"])

    def test_a_row_has_a_jet_note_exactly_when_a_jet_or_kerosene_value_of_its_year_is_below_zero(self):
        """Read by this test's own reader, which also gives a value of zero or less. Mutation: a note left out, a note on a row with no such
        value, or another value in the note. No country is named: a revision or the next year moves the rows that have one."""
        y = self.d["y"]
        for r in self.d["rows"]:
            signed = [raw_signed(f"INTL.{s}-{r['c']}-TBPD.A", y) for s in ("63-2", "64-2")]
            below = [v for v in signed if v is not None and v < 0]
            note = r.get("n", {}).get("jet")
            self.assertEqual(note is not None, bool(below), r["c"])
            for v in below:
                self.assertIn("below zero" if round(v, 2) == 0 else f"{v:.2f} kb/d", note, r["c"])
            self.assertLessEqual(set(r.get("n", {})), {"jet"}, r["c"])

    def test_every_figure_of_every_row_is_the_series_of_its_column(self):
        """Mutation: a column read from the wrong series, or a unit converted."""
        y = self.d["y"]
        for r in self.d["rows"]:
            for col, ks in OP.DEMAND_KEYS.items():
                got = [raw_year(f"INTL.{k[0]}-{r['c']}-{k[1]}.A", y) for k in ks]
                got = [g for g in got if g is not None]
                want = round(sum(got), 1) if got else None
                if want is None:
                    self.assertIsNone(r["v"][col], f"{r['c']} {col}")
                else:
                    self.assertAlmostEqual(r["v"][col], want, delta=0.051, msg=f"{r['c']} {col}")


class Block(unittest.TestCase):
    """`demand_block` on an object of the `Eia` shape written here: three countries and a fourth, the seven series, one country with a product
    that has no series, one whose products do not add up."""

    ROWS = {
        "AAA": {"gasoline": 400.0, "jet": 100.0, "gasoil": 300.0, "fueloil": 50.0, "lpg": 60.0, "other": 90.0, "total": 1000.0},
        "BBB": {"gasoline": 400.0, "jet": 100.0, "gasoil": 300.0, "fueloil": 50.0, "lpg": 60.0, "other": 40.0, "total": 900.0},  # adds up to 950
        "CCC": {"gasoline": 300.0, "jet": 80.0, "gasoil": 200.0, "fueloil": None, "lpg": 50.0, "other": 70.0, "total": 700.0},  # no fuel oil series
        "DDD": {"gasoline": 100.0, "jet": 20.0, "gasoil": 80.0, "fueloil": 10.0, "lpg": 5.0, "other": 5.0, "total": 220.0},
    }

    def block(self, rows=None, limit=None):
        ctx = OP.Ctx(fake(rows or self.ROWS))
        if limit is None:
            return OP.demand_block(ctx), ctx
        with mock.patch.object(OP, "DEMAND_ROWS", limit):
            return OP.demand_block(ctx), ctx

    def test_a_row_that_does_not_add_up_is_left_out_and_warned_about(self):
        """Mutation: keeping the row that does not add up."""
        b, ctx = self.block()
        self.assertNotIn("BBB", [r["c"] for r in b["rows"]])
        self.assertEqual(len(ctx.warnings), 1)
        self.assertIn("BBB", ctx.warnings[0])
        self.assertIn("kb/d", ctx.warnings[0])

    def test_a_product_with_no_series_is_null_not_zero_and_the_row_is_kept_when_the_rest_adds_up(self):
        """Mutation: a missing product read as 0 (the row would also keep, but the figure would print 0), or the row dropped."""
        b, _ = self.block()
        ccc = next(r for r in b["rows"] if r["c"] == "CCC")
        self.assertIsNone(ccc["v"]["fueloil"])
        self.assertEqual(ccc["v"]["jet"], 80.0)
        self.assertEqual(ccc["v"]["total"], 700.0)

    def test_the_limit_is_respected_and_the_next_rows_fill_in_for_a_dropped_one(self):
        """Mutation: the limit counted before the check (BBB would take the second place and leave only one row)."""
        b, _ = self.block(limit=2)
        self.assertEqual([r["c"] for r in b["rows"]], ["AAA", "CCC"])
        b, _ = self.block(limit=1)
        self.assertEqual([r["c"] for r in b["rows"]], ["AAA"])

    def test_the_world_row_is_the_source_world_not_the_sum_of_the_rows(self):
        """Mutation: a world row built from the rows (here the series' world is the sum of all four countries, and BBB is not in the rows)."""
        b, _ = self.block()
        self.assertEqual(b["world"]["total"], sum(v["total"] for v in self.ROWS.values()))
        self.assertNotEqual(b["world"]["total"], sum(r["v"]["total"] for r in b["rows"]))
        self.assertEqual(b["world"]["jet"], sum(v["jet"] for v in self.ROWS.values()))

    def test_the_block_says_where_it_comes_from_and_what_it_holds(self):
        b, _ = self.block()
        self.assertEqual((b["s"], b["u"], b["y"]), ("eia-intl", "kb/d", 2025))
        self.assertEqual(b["cols"], OP.DEMAND_COLS)
        self.assertEqual(b["series"]["jet"], ["63-2", "64-2"])
        self.assertIn("EIA does not say what 'other' holds", b["n"])
        self.assertIn("two EIA series added", b["n"])

    def test_a_row_whose_kerosene_is_below_zero_says_so_and_no_other_row_does(self):
        """Mutation: no note; a note for a zero or for no kerosene figure; a note that names the pair and not the series that was added."""
        row = {"gasoline": 400.0, "jet": 100.0, "gasoil": 300.0, "fueloil": 50.0, "lpg": 60.0, "other": 90.0, "total": 1000.0}
        rows = {"AAA": dict(row, kerosene=-0.07), "BBB": dict(row, kerosene=0.0, total=999.0), "CCC": dict(row, total=998.0)}
        b, _ = self.block(rows)
        got = {r["c"]: r.get("n") for r in b["rows"]}
        self.assertEqual(sorted(got), ["AAA", "BBB", "CCC"])
        self.assertEqual(got["AAA"], {"jet": f"EIA's kerosene series ({b['series']['jet'][1]}) is -0.07 kb/d for this country in {b['y']}; "
                                             "a figure of zero or less is not used, so this figure is jet fuel alone."})
        self.assertEqual((got["BBB"], got["CCC"]), (None, None))
        self.assertNotIn("n", next(r for r in b["rows"] if r["c"] == "BBB"), "no empty field on a row that needs none")
        self.assertEqual(next(r for r in b["rows"] if r["c"] == "AAA")["v"]["jet"], 100.0, "the figure is the jet series alone, unchanged")

    def test_the_note_names_the_series_that_the_figure_adds(self):
        """Mutation: "jet fuel alone" typed; a value that rounds to zero printed as -0.00; "alone" said when there is no figure."""
        self.assertEqual(OP.left_out_note(2031, [("63-2", -1.5)], ["64-2"]),
                         "EIA's jet fuel series (63-2) is -1.50 kb/d for this country in 2031; a figure of zero or less is not used, so this figure is kerosene alone.")
        self.assertEqual(OP.left_out_note(2031, [("64-2", -0.001)], ["63-2"]),
                         "EIA's kerosene series (64-2) is below zero for this country in 2031; a figure of zero or less is not used, so this figure is jet fuel alone.")
        self.assertEqual(OP.left_out_note(2031, [("63-2", -2.0), ("64-2", -0.25)], []),
                         "EIA's jet fuel series (63-2) is -2.00 kb/d for this country in 2031; EIA's kerosene series (64-2) is -0.25 kb/d for this country in 2031; "
                         "a figure of zero or less is not used, so there is no figure.")

    def test_without_the_eia_reading_the_function_returns_none(self):
        self.assertIsNone(OP.demand_block(OP.Ctx(None)))


class WithoutRaw(unittest.TestCase):
    def tree(self, with_file=True):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        if with_file:
            os.makedirs(os.path.join(tmp, os.path.dirname(OP.FILE)))
            shutil.copy(FILE, os.path.join(tmp, OP.FILE))
        return tmp

    def test_without_the_eia_reading_the_demand_block_of_the_file_already_written_is_kept(self):
        """Mutation: a build without raw/ that drops the block (the document would have no `demand`)."""
        tmp = self.tree()
        before = load(os.path.join(tmp, OP.FILE))
        doc = OP.build(eia=None, root=tmp)
        self.assertEqual(doc["demand"], before["demand"])
        lines, warnings = OP.build_and_write(None, None, tmp)
        self.assertEqual(warnings, [])
        self.assertTrue(any("kept" in x and x.startswith("demand:") for x in lines), lines)
        self.assertEqual(load(os.path.join(tmp, OP.FILE)), before)
        # no file before and no reading: no block, and nothing invented
        empty = self.tree(with_file=False)
        self.assertNotIn("demand", OP.build(eia=None, root=empty))

    def test_writing_the_same_document_changes_no_byte_and_does_not_touch_the_file(self):
        """Mutation: a writer that rewrites an unchanged file (its time would move)."""
        tmp = self.tree()
        path = os.path.join(tmp, OP.FILE)
        doc = OP.build(eia=None, root=tmp)
        before = os.stat(path).st_mtime_ns
        self.assertFalse(OP.write(doc, tmp))
        self.assertEqual(os.stat(path).st_mtime_ns, before)
        doc["demand"] = dict(doc["demand"], y=doc["demand"]["y"] - 1)
        self.assertTrue(OP.write(doc, tmp))
        self.assertEqual(load(path)["demand"]["y"], doc["demand"]["y"])

    def test_the_command_line_runs_on_a_copy_without_raw_and_changes_no_byte_on_a_second_run(self):
        """The module is copied with the tracked file into a folder that has no `raw` link: the command line is what the proof rests on."""
        tmp = self.tree()
        os.makedirs(os.path.join(tmp, "pipeline", "commodities"))
        shutil.copy(os.path.join(ROOT, "pipeline", "commodities", "oil_products.py"), os.path.join(tmp, "pipeline", "commodities", "oil_products.py"))
        self.assertFalse(os.path.exists(os.path.join(tmp, "raw")))
        with open(os.path.join(tmp, OP.FILE), "rb") as f:
            tracked = f.read()
        outs = []
        for _ in range(2):
            r = subprocess.run([sys.executable, "-I", os.path.join(tmp, "pipeline", "commodities", "oil_products.py")], capture_output=True, text=True, timeout=60, cwd=tmp)
            self.assertEqual(r.returncode, 0, r.stderr)
            outs.append(r.stdout)
            with open(os.path.join(tmp, OP.FILE), "rb") as f:
                self.assertEqual(f.read(), tracked)
        self.assertIn("kept: no raw", outs[0])
        self.assertIn("unchanged", outs[1])

    def test_the_module_has_no_network_code(self):
        """The scheduled-job test fails a script that downloads by itself: this one never does."""
        with open(os.path.join(ROOT, "pipeline", "commodities", "oil_products.py"), encoding="utf-8") as f:
            text = f.read()
        for bad in ("urllib.request", "urlopen(", "requests.get(", "import fetch", "from fetch"):
            self.assertNotIn(bad, text)
        self.assertIsNone(re.search(r"^\s*(import|from)\s+build_commodities", text, re.M), "the builder imports this module, not the other way round")


class Notes(unittest.TestCase):
    def test_the_two_corrected_sentences_and_the_two_new_notes(self):
        """Mutation: the old sentences back ("do not add up to total oil demand", "in total oil demand only"); a note that loses HS 2710 or the grouping's name."""
        notes = load(PAGE)["notes"]
        text = " ".join(notes)
        self.assertNotIn("do not add up to total oil demand", text)
        self.assertNotIn("in total oil demand only", text)
        world = next(n for n in notes if n.startswith("World consumption by product"))
        self.assertIn("add up to total oil demand", world)
        self.assertIn("Products by country", world)
        prod = next(n for n in notes if n.startswith("Production by country is EIA's refined petroleum products production"))
        self.assertIn("Products by country", prod)
        one_code = next(n for n in notes if "HS 2710" in n)
        self.assertIn("one code for refined products", one_code)
        self.assertIn("LR2, LR1, MR", one_code)
        grouping = next(n for n in notes if "Atlas grouping" in n)
        # naphtha is in neither group: the table has no column for it, and its clean share counts three products
        self.assertIn("motor gasoline, jet fuel and kerosene, and gas oil and diesel as clean products", grouping)
        self.assertIn("naphtha, LPG and other products are in neither group, and the clean share of the table counts none of them", grouping)
        self.assertNotIn("motor gasoline, naphtha", grouping)
        self.assertIn("fuel oil as dirty", grouping)
        self.assertIn("LPG and other products are in neither group", grouping)
        self.assertIn("not a figure of any source", grouping)
        # the table has no column for naphtha, and the note says why (EIA's file has no series for it); what the clean share leaves out is the grouping's
        # doing, said above, so the missing series is not given as the reason for it
        self.assertIn('EIA has no series for naphtha, so the table "Products by country" has no column for it.', grouping)
        self.assertNotRegex(grouping, r"leaves naphtha out because")
        self.assertNotIn("inside other", grouping)
        for n in (world, prod, one_code, grouping):
            self.assertNotRegex(n, r"\b(see|click|choose|select)\b", "no sentence tells the visitor what to do")
        self.assertNotIn("public domain", " ".join((one_code, grouping)).lower())


class Series(unittest.TestCase):
    def test_the_builders_series_list_holds_the_two_new_series_and_the_content_check_requires_them(self):
        """Mutation: a NEED without 64-2 or 68-2 (the check of a new INTL file would not notice them missing)."""
        need = I.eia_expected()
        for key in (("64-2", "TBPD"), ("68-2", "TBPD")):
            self.assertIn(key, need)
        for ks in OP.DEMAND_KEYS.values():
            for k in ks:
                self.assertIn(k, need, k)
        lines = ['{"series_id":"INTL.%s-USA-%s.A","name":"x"}' % (f, u) for f, u in need]
        I.eia_content(I.eia_found(lines), need)
        for key in (("64-2", "TBPD"), ("68-2", "TBPD")):
            without = [x for x in lines if f"INTL.{key[0]}-USA-{key[1]}.A" not in x]
            self.assertEqual(len(without), len(lines) - 1)
            with self.assertRaises(ValueError) as e:
                I.eia_content(I.eia_found(without), need)
            self.assertIn(f"INTL.{key[0]}-*-{key[1]}.A", str(e.exception))


if __name__ == "__main__":
    unittest.main()
