"""
The imports of the United States, read from the US Census Bureau's monthly import files (IMDB<yy><mm>.ZIP): the layout of the import file, which is
not the exports' and is read from the file itself, the units, the reader of one file, a run with the two flows, the cache, the series that end in the
United States, their comparison with the yearly CEPII BACI flows, and the Census part of the monthly job.

No test makes a request: the downloader is mocked and the files are built from the synthetic rows of pipeline/tests/fixtures/census_import_rows.json
(made-up codes, countries and quantities, in the layout of IMP_DETL.txt; none is a row of a file of the Bureau). The tests of the cache, of the
builder and of the comparison read the tracked files and recompute their expected values here, from the cache and the extract of CEPII BACI, with
their own code: no month, count or ratio is typed.
"""
import contextlib
import copy
import csv
import io
import gzip
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
for sub in ("pipeline", "pipeline/trade", "pipeline/freight", "pipeline/tests"):
    sys.path.insert(0, os.path.join(ROOT, sub))

import build_lanes_monthly as B  # noqa: E402
import census_countries as CC  # noqa: E402
import fetch_census_monthly as CM  # noqa: E402
import monthly_codes as MC  # noqa: E402
import update_monthly_trade as U  # noqa: E402
from common import status as STATUS  # noqa: E402
from test_census_first_load import ENV, HAS_CACHE, HAS_NODE, build_tree, census_by_iso, census_sandbox, kt  # noqa: E402
from test_monthly_trade import (  # noqa: E402
    CODE_FIX, Hosted, census_doc, census_import_doc, census_zip, import_hand_sums, import_zip, load, slurp)

CACHE = os.path.join(ROOT, "pipeline", "cache")
OUT = os.path.join(ROOT, "data", "freight", "lanes-monthly")
CHECKS = os.path.join(CACHE, "monthly_trade_checks.json")


def listing_of(last_x, last_m):
    """The listing page of the Bureau: the files of exports up to ``last_x`` and the files of imports up to ``last_m``."""
    names = "".join(f'<a href="/trade/downloads/{m[:4]}/Merch/ex_m/EXDB{m[2:4]}{m[5:7]}.ZIP">x</a>' for m in CM.window(last_x))
    names += "".join(f'<a href="/trade/downloads/{m[:4]}/Merch/im_m/IMDB{m[2:4]}{m[5:7]}.ZIP">x</a>' for m in CM.window(last_m))
    return f"<html>{names}</html>"


def baci_into_us(group, base):
    """{origin: kt} of the raw extract of CEPII BACI for the imports of the United States, worked out here (the importer is the United States)."""
    out = {}
    with gzip.open(os.path.join(CACHE, "baci_flows.csv.gz"), "rt", encoding="utf-8", newline="") as f:
        for rec in csv.DictReader(f):
            if rec["group"] == group and rec["year"] == str(base) and rec["d"] == "USA" and rec["o"] != "USA" and rec["t"]:
                o = CODE_FIX.get(rec["o"], rec["o"])      # the extract's code for Taiwan is read as Taiwan
                out[o] = out.get(o, 0.0) + float(rec["t"]) / 1000.0
    return out


def us_series(doc, flow):
    return [s for s in doc["series"] if s["r"] == "USA" and s["f"] == flow]


def layout_lines(doc=None):
    return list((doc or census_import_doc())["layout"])


# ====================================================================================================================== the layout of the import file
class TheLayoutOfTheImportFile(unittest.TestCase):
    """The import file is not laid out as the export file: another record length, other positions, other names. The layout is read from the `.STR`
    inside each ZIP and checked against the positions the reader of that flow uses."""

    def setUp(self):
        self.doc = census_import_doc()
        self.text = "\n".join(self.doc["layout"])
        self.tmp = tempfile.mkdtemp(prefix="census-imports-")
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_the_layout_in_the_file_gives_the_positions_the_import_reader_uses_and_the_length_of_a_record(self):
        pos = CM.check_layout(self.text, "M")
        for name, want in CM.IMPORT_FIELDS.items():
            self.assertEqual(pos[name], want, name)
        self.assertEqual(CM.parse_layout(self.text)[1], CM.IMPORT_LENGTH)

    def test_the_positions_are_not_the_exports_and_each_flow_refuses_the_layout_of_the_other(self):
        shared = [n for n in CM.IMPORT_FIELDS if n in CM.READ_FIELDS]
        self.assertTrue(shared, "the two layouts share some names")
        self.assertTrue(all(CM.IMPORT_FIELDS[n] != CM.READ_FIELDS[n] for n in shared), "no shared field sits where it sits in the other file")
        self.assertNotEqual(CM.IMPORT_LENGTH, CM.RECORD_LENGTH)
        with self.assertRaises(CM.FileRefused) as cm:
            CM.check_layout(self.text, "X")
        self.assertIn("not at", str(cm.exception))
        with self.assertRaises(CM.FileRefused):
            CM.check_layout("\n".join(census_doc()["layout"]), "M")

    def test_the_names_of_the_fields_read_are_the_ones_the_layout_file_gives_for_the_quantity_of_general_imports(self):
        pos, _ = CM.parse_layout(self.text)
        self.assertEqual(CM.spec("M")["mo"], "GEN_QY1_MO")
        self.assertEqual(CM.spec("M")["yr"], "GEN_QY1_YR")
        for name in ("GEN_QY1_MO", "GEN_QY1_YR", "CON_QY1_MO", "CON_QY1_YR"):
            self.assertIn(name, pos, "the layout holds the general and the consumption quantities")
        self.assertNotEqual(pos["GEN_QY1_MO"], pos["CON_QY1_MO"])

    def test_a_field_added_before_the_quantity_shifts_it_and_the_file_is_refused_with_the_field_named(self):
        shifted = ["NEWFIELD  C  2 0"] + self.doc["layout"]
        with self.assertRaises(CM.FileRefused) as cm:
            CM.check_layout("\n".join(shifted), "M")
        self.assertIn("COMMODITY", str(cm.exception))
        path = import_zip(os.path.join(self.tmp, "a.ZIP"), layout=shifted)
        with self.assertRaises(CM.FileRefused):
            CM.read_zip(path, self.doc["month"], table=self.doc["table"], flow="M")

    def test_a_field_made_wider_and_a_line_the_reader_does_not_know_are_refused_too(self):
        lines = layout_lines(self.doc)
        i = next(k for k, l in enumerate(lines) if l.startswith("CARDS_MO"))
        self.assertIn(" 15 ", lines[i])
        widened = lines[:i] + [lines[i].replace(" 15 ", " 16 ", 1)] + lines[i + 1:]
        self.assertNotEqual(widened, lines)
        with self.assertRaises(CM.FileRefused):
            CM.check_layout("\n".join(widened), "M")
        with self.assertRaises(CM.FileRefused) as cm:
            CM.check_layout("\n".join(lines + ["this is not a field"]), "M")
        self.assertIn("does not know", str(cm.exception))

    def test_the_copies_of_the_layout_inside_one_file_must_agree(self):
        shifted = ["NEWFIELD  C  2 0"] + self.doc["layout"]
        path = import_zip(os.path.join(self.tmp, "a.ZIP"), extra_layout=shifted)
        with self.assertRaises(CM.FileRefused) as cm:
            CM.read_zip(path, self.doc["month"], table=self.doc["table"], flow="M")
        self.assertIn("differ", str(cm.exception))

    def test_the_import_reader_does_not_take_the_export_layout_for_its_own(self):
        """The import file read with the positions of the exports gives other sums: the layout of each flow is its own."""
        path = import_zip(os.path.join(self.tmp, "a.ZIP"))
        good = CM.read_zip(path, self.doc["month"], table=self.doc["table"], flow="M")
        self.assertEqual(good.sums, import_hand_sums())
        with mock.patch.dict(CM.spec.__globals__, {"IMPORT_FIELDS": CM.READ_FIELDS, "IMPORT_LENGTH": CM.RECORD_LENGTH, "IMPORT_DETAIL": CM.DETAIL, "IMPORT_LAYOUT": CM.LAYOUT}):
            with self.assertRaises(CM.FileRefused):
                CM.read_zip(path, self.doc["month"], table=self.doc["table"], flow="M")

    def test_a_zip_of_imports_is_not_read_as_exports_and_the_other_way_round(self):
        a = import_zip(os.path.join(self.tmp, "i.ZIP"))
        b = census_zip(os.path.join(self.tmp, "e.ZIP"), month="2025-01")
        with self.assertRaises(CM.FileRefused) as cm:
            CM.read_zip(a, self.doc["month"], table=census_doc()["table"], flow="X")
        self.assertIn("EXP_DETL", str(cm.exception))
        with self.assertRaises(CM.FileRefused) as cm:
            CM.read_zip(b, "2025-01", table=self.doc["table"], flow="M")
        self.assertIn("IMP_DETL", str(cm.exception))

    def test_the_ids_of_the_files_name_the_flow(self):
        self.assertEqual(CM.file_name("2025-01", "X"), "EXDB2501.ZIP")
        self.assertEqual(CM.file_name("2025-01", "M"), "IMDB2501.ZIP")
        self.assertEqual((CM.flow_of_name("IMDB2501.ZIP"), CM.flow_of_name("EXDB2501.ZIP"), CM.flow_of_name("x.zip")), ("M", "X", None))
        self.assertIn("/im_m/IMDB2501.ZIP", CM.file_url("2025-01", "M"))
        self.assertIn("/ex_m/EXDB2501.ZIP", CM.file_url("2025-01", "X"))
        self.assertEqual(CM.month_of_name("IMDB2512.ZIP"), "2025-12")


# ====================================================================================================================== units and codes
class TheCodesAndUnitsOfTheImports(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.table = MC.read_census_table(MC.CENSUS_HTS_TABLE)
        cls.exports_table = MC.read_census_table()

    def test_the_table_of_the_imports_is_the_tariff_schedule_s_own_and_not_the_one_of_the_exports(self):
        self.assertTrue(self.table)
        self.assertNotEqual(set(self.table), set(self.exports_table), "the Harmonized Tariff Schedule and Schedule B do not hold the same ten-digit codes")
        self.assertNotEqual({c: u for c, u in self.table.items() if c in self.exports_table}, {c: u for c, u in self.exports_table.items() if c in self.table},
                            "nor the same units, where a code is in both")

    def test_the_codes_of_a_group_start_with_a_prefix_of_the_group_are_in_kilograms_or_tonnes_and_belong_to_no_other_group(self):
        seen = {}
        for g, e in MC.CODES["census_imports"].items():
            prefixes = MC.census_prefixes(g)
            for c in e["codes"]:
                self.assertRegex(c, r"^\d{10}$")
                self.assertTrue(any(c.startswith(p) for p in prefixes), (g, c))
                self.assertIn(self.table[c], ("KG", "T"), (g, c))
                self.assertNotIn(c, seen, f"{c} is in {seen.get(c)} and {g}")
                seen[c] = g
                self.assertEqual(MC.census_group_of_code(c, "M"), g)

    def test_the_codes_in_another_unit_are_left_out_and_counted_by_group_and_unit(self):
        for g in MC.census_groups():
            prefixes = MC.census_prefixes(g)
            expect = {}
            for c, u in self.table.items():
                if any(c.startswith(p) for p in prefixes) and u not in ("KG", "T"):
                    expect[u] = expect.get(u, 0) + 1
            self.assertEqual(MC.CODES["census_imports"][g]["left_out"], dict(sorted(expect.items())), g)
        left = {u for e in MC.CODES["census_imports"].values() for u in e["left_out"]}
        self.assertTrue(left, "some group of the imports has a code in another unit")
        self.assertFalse(left & {"KG", "T"})

    def test_the_scope_of_the_imports_is_the_rule_applied_to_the_lane_files_with_the_us_as_the_destination(self):
        got = MC.census_scope(flow="M")
        lanes = {}
        for name in sorted(os.listdir(os.path.join(ROOT, "data", "freight", "lanes"))):
            doc = load(os.path.join(ROOT, "data", "freight", "lanes", name))
            lanes[doc["group"]] = sum(1 for l in doc["lanes"] if l.get("set") == "main" and l["d"] == "USA" and l["o"] != "USA")
        self.assertEqual(set(got["in"]) | set(got["out"]), set(lanes))
        for g, n in got["in"].items():
            self.assertEqual(n, lanes[g])
            self.assertGreaterEqual(n, MC.MIN_LANES_US)
            self.assertTrue(MC.CODES["census_imports"][g]["codes"])
            self.assertFalse(MC.CODES["census_imports"][g]["left_out"])
        for g, why in got["out"].items():
            self.assertTrue(why, g)
        self.assertNotEqual(got["in"], MC.census_scope()["in"], "the groups of the imports are not those of the exports")

    def test_the_base_years_of_the_imports_are_the_lane_files_and_none_is_typed(self):
        groups = sorted(MC.census_scope(flow="M")["in"])
        self.assertEqual(MC.census_base_years(groups=groups, flow="M"), sorted({load(os.path.join(ROOT, "data", "freight", "lanes", f"{g}.json"))["y"] for g in groups}))

    def test_a_unit_that_is_not_net_mass_is_never_read(self):
        self.assertEqual(MC.CENSUS_KG, {"KG": 1, "T": 1000})
        self.assertEqual(MC.UNIT["census_imports"]["kg_per_unit"], {"KG": 1, "T": 1000})


# ====================================================================================================================== the reader of one file of imports
class Base(unittest.TestCase):
    def setUp(self):
        self.doc = census_import_doc()
        self.table = self.doc["table"]
        self.tmp = tempfile.mkdtemp(prefix="census-imports-")
        self.work = os.path.join(self.tmp, "work")
        os.makedirs(self.work)
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.free = lambda path: 50 * 1024 ** 3

    def zip(self, name="a.ZIP", **kw):
        return import_zip(os.path.join(self.tmp, name), **kw)

    def read(self, path=None, month=None, **kw):
        kw.setdefault("flow", "M")
        return CM.read_zip(path or self.zip(), month or self.doc["month"], table=self.table, **kw)


class TheReaderOfOneFileOfImports(Base):
    def test_the_general_imports_are_summed_by_group_and_country_of_origin_over_districts_and_rate_provisions(self):
        res = self.read()
        self.assertEqual(res.sums, import_hand_sums())
        self.assertLess(len(res.sums), len(self.doc["rows"]), "records of the same code and country in other districts are one sum")
        self.assertEqual(res.rows, len(self.doc["rows"]))

    def test_the_quantity_read_is_the_one_of_general_imports_and_not_the_one_of_imports_for_consumption(self):
        res = self.read()
        self.assertNotEqual(import_hand_sums(field="con_mo"), import_hand_sums(field="gen_mo"), "the fixture's two quantities differ")
        self.assertEqual(res.sums, import_hand_sums(field="gen_mo"))
        self.assertNotEqual(res.sums, import_hand_sums(field="con_mo"))

    def test_a_tonne_is_a_thousand_kilograms_and_a_kilogram_is_one(self):
        res = self.read()
        by_unit = {}
        for r in self.doc["rows"]:
            by_unit.setdefault(self.table.get(r["commodity"]), []).append(r)
        self.assertTrue(by_unit.get("T") and by_unit.get("KG"), "the fixture holds codes in both units")
        t = by_unit["T"][-1]
        group = next(g for g in MC.census_groups() if any(t["commodity"].startswith(p) for p in MC.census_prefixes(g)))
        # the one record of this code and country in tonnes, with no other record of the group for that country in kilograms
        same = [r for r in self.doc["rows"] if r["cty"] == t["cty"] and r["commodity"].startswith(t["commodity"][:6])]
        self.assertEqual(res.sums[(group, t["cty"])], sum(r["gen_mo"] * (1000 if self.table[r["commodity"]] == "T" else 1) for r in same))

    def test_a_code_in_another_unit_is_left_out_counted_by_group_and_unit_and_not_summed(self):
        res = self.read()
        expect = {}
        for r in self.doc["rows"]:
            u = self.table.get(r["commodity"])
            if u not in ("KG", "T"):
                g = [g for g in MC.census_groups() if any(r["commodity"].startswith(p) for p in MC.census_prefixes(g))]
                if g:
                    expect[(g[0], u)] = expect.get((g[0], u), 0) + 1
        self.assertIn(("crude-oil", "BBL"), expect)
        self.assertIn(("gold", "GM"), expect)
        self.assertEqual(res.left_out, expect)
        self.assertEqual({g for g, _ in res.sums} & {"crude-oil", "gold"}, set())

    def test_a_record_with_no_general_quantity_is_no_figure_even_if_it_has_a_consumption_quantity(self):
        res = self.read()
        empty = [r for r in self.doc["rows"] if r["gen_mo"] == 0 and r["con_mo"] > 0]
        self.assertTrue(empty, "the fixture holds one")
        self.assertGreaterEqual(res.zero, len(empty))
        for r in empty:
            g = next(g for g in MC.census_groups() if any(r["commodity"].startswith(p) for p in MC.census_prefixes(g)))
            self.assertNotIn((g, r["cty"]), res.sums)

    def test_a_code_that_no_group_asks_for_is_neither_kept_nor_counted_as_left_out(self):
        res = self.read()
        asked = [r for r in self.doc["rows"] if any(r["commodity"].startswith(p) for g in MC.census_groups() for p in MC.census_prefixes(g))]
        self.assertLess(len(asked), len(self.doc["rows"]))
        self.assertEqual(res.kept + sum(res.left_out.values()), len([r for r in asked]))

    def test_the_year_to_date_fields_of_the_file_of_december_are_the_base_year_in_the_same_pass(self):
        path = self.zip(month="2024-12")
        res = self.read(path, "2024-12", both=True)
        self.assertEqual(res.year_sums, import_hand_sums(field="gen_yr"))
        self.assertEqual(res.sums, import_hand_sums(field="gen_mo"))
        self.assertNotEqual(res.year_sums, res.sums)
        self.assertEqual(self.read(self.zip(month="2025-01"), "2025-01").year_sums, {}, "a file that is not the base file does not read the year")

    def test_no_value_field_is_read_whatever_the_fields_of_values_hold(self):
        """The values in dollars, the charges and the second quantities are never read: they are filled with a large number and the sums do not move."""
        loud = self.zip("b.ZIP", field_value=987654321)
        self.assertEqual(self.read(loud).sums, import_hand_sums())
        self.assertEqual(self.read(loud, self.doc["month"], both=False).left_out, self.read().left_out)

    def test_the_value_of_the_month_is_not_taken_for_the_quantity(self):
        """Mutation guard: a reader pointed at the value of general imports (GEN_VAL_MO) gives other sums than the quantity of the fixture."""
        pos, _ = CM.parse_layout("\n".join(self.doc["layout"]))
        mutant = dict(CM.IMPORT_FIELDS, GEN_QY1_MO=pos["GEN_VAL_MO"])
        loud = self.zip("b.ZIP", field_value=7)
        with mock.patch.dict(CM.spec.__globals__, {"IMPORT_FIELDS": mutant}):
            with self.assertRaises(CM.FileRefused):
                self.read(loud)   # the layout check refuses a position the file does not give for the name
        self.assertEqual(self.read(loud).sums, import_hand_sums())

    def test_a_record_of_another_month_a_record_of_another_length_and_a_file_that_is_not_a_zip_are_refused(self):
        with self.assertRaises(CM.FileRefused) as cm:
            self.read(self.zip(), "2025-02")
        self.assertIn("not of the month", str(cm.exception))
        for delta in (1, -1):
            with self.assertRaises(CM.FileRefused) as cm:
                self.read(self.zip("d.ZIP", record_length_delta=delta))
            self.assertIn("characters", str(cm.exception))
        with self.assertRaises(CM.FileRefused):
            self.read(self.zip("n.ZIP", not_zip=True))
        with self.assertRaises(CM.FileRefused):
            self.read(self.zip("l.ZIP", drop=("DOCUMENTATION/IMP_DETL.STR", "REF/IMP_DETL.STR")))
        with self.assertRaises(CM.FileRefused):
            self.read(self.zip("c.ZIP", drop=("CONCORD.txt",)))

    def test_a_unit_table_that_changed_for_a_group_read_is_refused_and_one_that_changed_elsewhere_is_not(self):
        want = CM.table_sha(CM.restricted(self.table, flow="M"))
        self.assertEqual(self.read().units_sha, want)
        urea = next(c for c in self.table if c.startswith("3102"))
        changed = dict(self.table, **{urea: "T" if self.table[urea] == "KG" else "KG"})
        with self.assertRaises(CM.FileRefused) as cm:
            self.read(self.zip("b.ZIP", table=changed))
        self.assertIn("unit of 1 codes", str(cm.exception))
        elsewhere = dict(self.table, **{"1001999901": "KG"})   # wheat is not a group of this fixture's file, and is not asked for here
        self.assertEqual(self.read(self.zip("c.ZIP", table=elsewhere), groups={"urea"}).units_sha, CM.table_sha(CM.restricted(self.table, ["urea"], "M")))

    def test_a_file_in_another_edition_of_the_tariff_is_read_with_its_own_codes_and_the_codes_gained_and_lost_are_counted(self):
        used = [r for r in self.doc["rows"] if r["commodity"].startswith("310210") and self.table.get(r["commodity"]) in ("KG", "T")]
        self.assertTrue(used, "the fixture has a urea code with records")
        retired = used[0]["commodity"]
        added = retired[:6] + "9999"
        self.assertNotIn(added, self.table)
        ftable = {c: u for c, u in self.table.items() if c != retired}
        ftable[added] = "KG"
        rows = [dict(r) for r in self.doc["rows"]] + [dict(used[0], commodity=added)]
        res = self.read(self.zip("e.ZIP", table=ftable, rows=rows))
        self.assertEqual((res.added, res.retired), (1, 1))
        self.assertEqual(res.sums, import_hand_sums(dict(self.doc, table=ftable, rows=rows)), "the groups and units of the file are its own")
        self.assertNotEqual(res.sums, import_hand_sums(dict(self.doc, rows=rows)), "the tracked table would have read the records of the two codes otherwise")
        self.assertEqual((self.read().added, self.read().retired), (0, 0))

    def test_a_code_that_both_tables_have_with_another_unit_is_refused_whatever_codes_came_and_went(self):
        used = next(c for c in self.table if c.startswith("310210") and self.table[c] in ("KG", "T"))
        ftable = dict(self.table, **{used: "NO", used[:6] + "9999": "KG"})
        with self.assertRaises(CM.FileRefused) as cm:
            self.read(self.zip("u.ZIP", table=ftable))
        self.assertIn(used, str(cm.exception))

    def test_the_groups_asked_for_are_the_only_ones_read(self):
        everything = self.read().sums
        one = sorted({g for g, _ in everything})[0]
        self.assertEqual(self.read(groups={one}).sums, {k: v for k, v in everything.items() if k[0] == one})


# ====================================================================================================================== a run with the two flows
class TheRunWithTheTwoFlows(Base):
    def setUp(self):
        super().setUp()
        self.latest_x = CM.listing_months(slurp(os.path.join(HERE, "fixtures", "census_listing_excerpt.html")))[-1]
        self.latest_m = self.latest_x

    def host(self, **kw):
        return Hosted(self.tmp, listing=listing_of(self.latest_x, self.latest_m), build_imports=lambda dest, month: import_zip(dest, month=month), **kw)

    def run_live(self, host, cache=None, **kw):
        kw.setdefault("limit", 100)
        cache = cache if cache is not None else CM.Cache()
        out = CM.run_live(cache, get_text=host.get_text, head=host.head, download=host.download, workdir=self.work, read="2026-12-02", free=self.free,
                          table=census_doc()["table"], flows=("X", "M"), imports={"table": self.table, "bases": kw.pop("ibases", [2024]), "groups": None},
                          bases=kw.pop("bases", [2024]), **kw)
        return out, cache

    def downloads(self, host, flow=None):
        return [CM.month_of_name(c[1]) for c in host.calls if c[0] == "download" and (flow is None or CM.flow_of_name(c[1]) == flow)]

    def test_the_robots_file_and_the_listing_are_asked_once_for_the_two_flows_then_the_heads_of_each_then_the_downloads(self):
        host = self.host()
        self.run_live(host, limit=2)
        kinds = host.kinds()
        self.assertEqual(kinds[:2], ["get_text", "get_text"])
        self.assertEqual(kinds.count("get_text"), 2)
        heads = [c[1] for c in host.calls if c[0] == "head"]
        self.assertEqual([CM.flow_of_name(u) for u in heads], ["X"] * len(CM.plan_months(self.latest_x, [2024])) + ["M"] * len(CM.plan_months(self.latest_m, [2024])))
        self.assertTrue(all("/im_m/IMDB" in u for u in heads if CM.flow_of_name(u) == "M"))
        self.assertEqual(self.downloads(host, "X"), ["2024-12", CM.WINDOW_FROM])
        self.assertEqual(self.downloads(host, "M"), ["2024-12", CM.WINDOW_FROM], "the limit is the downloads of each flow")

    def test_one_file_at_a_time_a_zip_is_never_kept_and_each_request_is_at_least_three_seconds_after_the_last(self):
        host = self.host()
        out, cache = self.run_live(host, bases=[2024])
        self.assertEqual(host.max_active, 1)
        self.assertEqual(os.listdir(self.work), [])
        for kind, url, kw in host.calls:
            self.assertGreaterEqual(kw["min_interval"], 3.0, (kind, url))
            self.assertEqual(kw["attempts"], 2, (kind, url))
        self.assertEqual(len(out["requests"]), len(host.calls))

    def test_the_cache_holds_the_imports_under_their_own_flow_and_the_exports_are_what_a_run_of_the_exports_alone_gives(self):
        host = self.host()
        out, cache = self.run_live(host)
        self.assertEqual(cache.months("M"), cache.months("X"))
        for m in cache.months("M"):
            self.assertEqual({(g, c): kg for (mm, g, c), kg in cache.imports.items() if mm == m}, import_hand_sums(), m)
        self.assertEqual({(g, c): kg for (m, g, c), kg in cache.imports.items() if m == "2024"}, import_hand_sums(field="gen_yr"))
        alone = CM.Cache()
        host2 = Hosted(self.tmp, listing=listing_of(self.latest_x, self.latest_m))
        CM.run_live(alone, get_text=host2.get_text, head=host2.head, download=host2.download, workdir=self.work, read="2026-12-02", free=self.free,
                    table=census_doc()["table"], bases=[2024], limit=100)
        self.assertEqual(cache.rows, alone.rows, "reading the imports changes nothing of the exports")
        self.assertEqual(alone.imports, {})
        self.assertEqual(sorted(cache.files_of("X")), sorted(alone.files_of("X")))
        self.assertTrue(all(CM.flow_of_name(n) == "M" for n in cache.files_of("M")))
        info = cache.meta["files"]["IMDB2412.ZIP"]
        self.assertEqual(info["base"], 2024)
        self.assertNotIn("base", cache.meta["files"][CM.file_name(CM.WINDOW_FROM, "M")])

    def test_a_second_run_asks_the_heads_of_both_flows_and_downloads_nothing(self):
        host = self.host()
        _, cache = self.run_live(host)
        again = self.host()
        out, _ = self.run_live(again, cache=cache)
        self.assertEqual(sorted(set(again.kinds())), ["get_text", "head"])
        self.assertEqual(out["outcomes"], [])
        self.assertEqual(again.kinds().count("head"), len(CM.plan_months(self.latest_x, [2024])) + len(CM.plan_months(self.latest_m, [2024])))
        self.assertEqual(cache.meta["stale"], [])

    def test_a_file_of_imports_posted_again_is_stale_by_its_own_name_and_does_not_mark_the_exports(self):
        _, cache = self.run_live(self.host())
        class Posted(Hosted):
            def head(inner, url, **kw):
                inner.calls.append(("head", url, kw))
                if CM.flow_of_name(url) == "M":
                    return {"Last-Modified": "Wed, 02 Dec 2026 00:00:00 GMT", "Content-Length": "1000"}
                return {"Last-Modified": inner.last_modified, "Content-Length": "1000"}
        again = Posted(self.tmp, listing=listing_of(self.latest_x, self.latest_m))
        out, _ = self.run_live(again, cache=cache, limit=1)
        self.assertEqual(len(self.downloads(again, "M")), 1)
        self.assertEqual(self.downloads(again, "X"), [])
        self.assertTrue(cache.meta["stale"])
        self.assertTrue(all(CM.flow_of_name(n) == "M" for n in cache.meta["stale"]))

    def test_a_refusal_of_the_host_in_the_imports_stops_the_run_and_leaves_the_rows_of_the_exports_read_before(self):
        host = self.host(fail={("head", CM.file_url("2025-01", "M")): CM.fetch.FetchError("HTTP 403 for the file")})
        cache = CM.Cache()
        with self.assertRaises(CM.HostStopped) as cm:
            self.run_live(host, cache=cache)
        self.assertIn("refused the client", str(cm.exception))
        self.assertEqual(set(self.downloads(host)), set(CM.plan_months(self.latest_x, [2024])), "the exports come first and were read; the imports' heads stopped the run")
        self.assertEqual(self.downloads(host, "M"), [])
        self.assertTrue(cache.rows and not cache.imports, "what was read of the exports is in the cache; no import row")

    def test_each_flow_has_its_own_second_requests(self):
        """The host answers 404 and 200 in turn for a file it has: the limit of the second requests is that of the HEADs of each flow."""
        _, cache = self.run_live(self.host())
        w = CM.plan_months(self.latest_x, [2024])
        lost = w[::2]
        self.assertGreater(len(lost), CM.MAX_SECOND_REQUESTS)
        host = self.host(fail={("head", CM.file_url(m, f)): [CM.fetch.FetchError("HTTP 404 for the file"), None] for m in lost for f in ("X", "M")})
        out, _ = self.run_live(host, cache=cache)
        for flow in ("X", "M"):
            heads = [CM.month_of_name(c[1]) for c in host.calls if c[0] == "head" and CM.flow_of_name(c[1]) == flow]
            self.assertEqual(heads, w + lost[::-1][:CM.MAX_SECOND_REQUESTS], flow)
        self.assertEqual([(o["month"], o["flow"], o["status"]) for o in out["outcomes"]], [(m, f, "head failed") for f in ("X", "M") for m in lost[:-CM.MAX_SECOND_REQUESTS]])
        self.assertEqual(CM.asked_twice(out["requests"]), 2 * CM.MAX_SECOND_REQUESTS)
        self.assertLessEqual(len(host.calls), CM.plan_request_count(self.latest_x, [2024], [2024], 100))

    def test_a_file_of_imports_is_known_by_its_own_name_and_not_by_the_file_of_exports_of_its_month(self):
        _, cache = self.run_live(self.host())
        m = CM.window(self.latest_x)[2]
        del cache.meta["files"][CM.file_name(m, "M")]
        host = self.host(fail={("head", CM.file_url(m, f)): [CM.fetch.FetchError("HTTP 404 for the file"), None] for f in ("X", "M")})
        host.listing = host.listing.replace(CM.file_name(m, "X"), "gone").replace(CM.file_name(m, "M"), "gone")   # the page names neither file of the month
        out, _ = self.run_live(host, cache=cache, limit=0)
        asked = [CM.flow_of_name(c[1]) for c in host.calls if c[0] == "head" and CM.month_of_name(c[1]) == m]
        self.assertEqual(asked, ["X", "X", "M"], "the cache has read the file of exports and not the one of imports")
        self.assertEqual([(o["month"], o["flow"], o["status"]) for o in out["outcomes"]], [(m, "M", "head failed")])

    def test_the_plan_counts_the_requests_of_the_two_flows_and_a_run_makes_no_more_than_the_plan_says(self):
        host = self.host()
        out, _ = self.run_live(host, limit=3)
        plan = CM.plan_text(self.latest_x, None, 3, [2024], [2024])
        n = int(re.search(r"at most (\d+) requests", "\n".join(plan)).group(1))
        self.assertEqual(n, CM.plan_request_count(self.latest_x, [2024], [2024], 3))
        self.assertEqual(len(host.calls), 2 + len(CM.plan_months(self.latest_x, [2024])) + len(CM.plan_months(self.latest_m, [2024])) + len(self.downloads(host)))
        self.assertLessEqual(len(host.calls), n)
        text = "\n".join(plan)
        self.assertEqual(text.count("GET " + CM.ROBOTS), 1)
        self.assertEqual(text.count("GET " + CM.LISTING), 1)
        self.assertIn("of imports", text)

    def test_the_imports_that_lag_by_three_months_have_their_own_window_and_their_own_latest_month(self):
        self.latest_m = CM.window(self.latest_x)[-4]   # the Bureau has posted the exports of three months more than the imports
        self.assertEqual(CM.listing_months(listing_of(self.latest_x, self.latest_m), "M")[-1], self.latest_m)
        self.assertEqual(CM.listing_months(listing_of(self.latest_x, self.latest_m), "X")[-1], self.latest_x)
        host = self.host()
        out, cache = self.run_live(host)
        self.assertEqual(out["latest_by"], {"X": self.latest_x, "M": self.latest_m})
        self.assertEqual(max(cache.months("X")), self.latest_x)
        self.assertEqual(max(cache.months("M")), self.latest_m)
        self.assertEqual(sum(1 for c in host.calls if c[0] == "head" and CM.flow_of_name(c[1]) == "X") - sum(1 for c in host.calls if c[0] == "head" and CM.flow_of_name(c[1]) == "M"), 3)

    def test_the_time_given_to_the_reading_is_shared_by_the_two_flows(self):
        host = self.host()
        ticks = iter([0.0, 0.0, 0.0] + [1e9] * 200)
        with self.assertRaises(CM.HostStopped) as cm:
            CM.run_live(CM.Cache(), get_text=host.get_text, head=host.head, download=host.download, workdir=self.work, free=self.free, table=census_doc()["table"],
                        flows=("X", "M"), imports={"table": self.table, "bases": [], "groups": None}, clock=lambda: next(ticks), stop_at=10.0)
        self.assertIn("time", str(cm.exception))
        self.assertNotIn("download", host.kinds())

    def test_the_real_markup_of_the_listing_names_the_files_of_the_imports_apart_from_the_exports(self):
        page = slurp(os.path.join(HERE, "fixtures", "census_listing_excerpt.html"))
        x, m = CM.listing_months(page, "X"), CM.listing_months(page, "M")
        self.assertTrue(x and m)
        self.assertTrue(all(CM.MONTH.match(v) for v in m))
        self.assertEqual(m, x, "the page lists the two flows to the same month on the day it was read (the file of a month not yet posted is a comment)")
        self.assertNotIn("EXDB", " ".join(CM.file_name(v, "M") for v in m))

    def test_a_listing_with_no_file_of_imports_stops_the_run_before_any_request_for_a_file(self):
        page = slurp(os.path.join(HERE, "fixtures", "census_listing_excerpt.html"))
        host = Hosted(self.tmp, listing=page.split('<button class="collapsible">Merchandise Trade Imports')[0])   # the list of the imports cut off
        with self.assertRaises(CM.HostStopped) as cm:
            self.run_live(host)
        self.assertIn("imports", str(cm.exception))
        self.assertEqual([k for k in host.kinds() if k != "get_text"], [])


# ====================================================================================================================== the cache
class TheCacheOfTheTwoFlows(Base):
    def test_the_rows_of_each_flow_are_written_with_their_letter_and_read_back_apart(self):
        c = CM.Cache()
        c.replace("2025-01", {("urea", "9991"): 5}, {"last_modified": None})
        c.replace("2025-01", {("urea", "9992"): 7}, {"last_modified": None}, "M")
        c.replace_year(2024, {("urea", "9992"): 11}, "M")
        csv_path, meta_path = os.path.join(self.tmp, "c.csv.gz"), os.path.join(self.tmp, "c.json")
        CM.write_cache(c, csv_path, meta_path)
        with gzip.open(csv_path, "rt") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual([r["f"] for r in rows], ["X", "M", "M"], "the exports first, then the imports")
        back = CM.read_cache(csv_path, meta_path)
        self.assertEqual((back.rows, back.imports), (c.rows, c.imports))
        self.assertEqual((back.months("M"), back.years("M"), back.years("X")), (["2025-01"], ["2024"], []))
        self.assertEqual(sorted(back.meta["files"]), ["EXDB2501.ZIP", "IMDB2501.ZIP"])

    def test_a_file_of_imports_read_again_replaces_the_rows_of_its_month_in_the_imports_only(self):
        c = CM.Cache()
        c.replace("2025-01", {("urea", "9991"): 5}, {"last_modified": None})
        c.replace("2025-01", {("urea", "9992"): 7}, {"last_modified": None}, "M")
        c.replace("2025-01", {("urea", "9993"): 9}, {"last_modified": None}, "M")
        self.assertEqual(c.imports, {("2025-01", "urea", "9993"): 9})
        self.assertEqual(c.rows, {("2025-01", "urea", "9991"): 5})

    def test_the_groups_no_longer_read_are_dropped_by_flow(self):
        c = CM.Cache()
        c.replace("2025-01", {("urea", "9991"): 5}, {"last_modified": None})
        c.replace("2025-01", {("urea", "9992"): 7, ("coffee", "9992"): 3}, {"last_modified": None}, "M")
        self.assertTrue(c.prune({"urea"}, "M"))
        self.assertEqual(sorted(g for _, g, _ in c.imports), ["urea"])
        self.assertEqual(sorted(g for _, g, _ in c.rows), ["urea"], "the exports are untouched by the pruning of the imports")

    @unittest.skipUnless(HAS_CACHE, "the cache of the Census files is not in this tree")
    def test_the_tracked_cache_holds_the_imports_of_the_groups_of_the_scope_and_no_row_of_the_files(self):
        cache = CM.read_cache()
        self.assertTrue(cache.imports)
        scope = MC.census_scope(flow="M")["in"]
        self.assertEqual({g for _, g, _ in cache.imports}, {g for _, g, _ in cache.imports} & set(scope))
        self.assertTrue(set(cache.months("M")) and cache.months("M")[0] == CM.WINDOW_FROM)
        with gzip.open(CM.CACHE_CSV, "rt") as f:
            head = f.readline().strip().split(",")
        self.assertEqual(head, CM.FIELDS)
        names = cache.meta["files"]
        self.assertTrue(all(CM.flow_of_name(n) in ("X", "M") for n in names))
        for m in cache.months("M"):
            self.assertIn(CM.file_name(m, "M"), names, m)
        for y in cache.years("M"):
            self.assertEqual(names[CM.file_name(f"{y}-12", "M")]["base"], int(y))
        self.assertTrue(all(len(c) == 4 for _, _, c in cache.imports), "a row is a group, a month and the Bureau's four-digit country code: nothing of the records of the files")

    @unittest.skipUnless(HAS_CACHE, "the cache of the Census files is not in this tree")
    def test_no_zip_and_no_record_of_a_file_is_in_the_tracked_tree(self):
        for dirpath, _, names in os.walk(ROOT):
            if any(p in dirpath for p in (".git", "node_modules", ".venv", "dist")):
                continue
            for n in names:
                self.assertFalse(re.search(r"(IM|EX)DB\d{4}\.ZIP|IMP_DETL|EXP_DETL", n, re.I), os.path.join(dirpath, n))


# ====================================================================================================================== the series that end in the United States, built
@unittest.skipUnless(HAS_CACHE, "the cache of the Census files is not in this tree")
class TheSeriesThatEndInTheUnitedStates(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cache = CM.read_cache()
        cls.index = load(os.path.join(OUT, "index.json"))
        cls.part = load(CHECKS)["census_imports"]
        cls.files = {g: load(os.path.join(OUT, f"{g}.json")) for g in cls.index["groups"]}

    def built(self):
        return [g for g in self.part["scope"]["built"] if g in self.files]

    def lane_doc(self, g):
        return load(os.path.join(ROOT, "data", "freight", "lanes", f"{g}.json"))

    def test_every_group_of_the_scope_is_built_or_dropped_with_its_reason_and_the_drop_of_a_missing_base_year_is_named(self):
        scope = MC.census_scope(flow="M")
        listed = set(self.part["scope"]["built"]) | {d["group"] for d in self.part["scope"]["dropped"]}
        self.assertEqual(listed, set(scope["in"]) | set(scope["out"]))
        for d in self.part["scope"]["dropped"]:
            self.assertTrue(d["reason"], d["group"])
        for g in self.part["scope"]["built"]:
            self.assertFalse(MC.census_unbuilt(g, "M"))
            self.assertIn(g, self.files, f"{g} is built and has a file")
        self.assertTrue(self.part["scope"]["built"], "some group is built from the imports")

    def test_every_series_is_recomputed_from_the_cache_and_the_country_table(self):
        n = 0
        for g in self.built():
            doc, lane = self.files[g], self.lane_doc(g)
            by, years = census_by_iso(self.cache.imports, g)
            first = doc["from"]
            ends = {l["o"] for l in lane["lanes"] if l.get("set") in ("main", "history") and l["d"] == "USA" and l["o"] != "USA"}
            for s in us_series(doc, "M"):
                n += 1
                for i, v in enumerate(s["v"]):
                    month = B.month_name(first, i)
                    kg = by.get(s["p"], {}).get(month)
                    self.assertEqual(v, kt(kg, doc["dec"]) if kg else None, (g, s["p"], month))
                base = years.get(str(lane["y"]), {}).get(s["p"], 0)
                if "b" in s:
                    self.assertEqual(s["b"], kt(base, doc["dec"]), (g, s["p"]))
                else:
                    self.assertFalse(kt(base, doc["dec"]), (g, s["p"], "a base year with a figure has its `b`"))
                self.assertGreaterEqual(sum(1 for v in s["v"] if v is not None), B.MIN_FIGURES)
            for p in ends:
                have = sum(1 for m in by.get(p, {}) if by[p][m] > 0)
                self.assertEqual(any(s["p"] == p for s in us_series(doc, "M")), have >= B.MIN_FIGURES, (g, p, "a lane has its series when it has three months of figures"))
        self.assertGreater(n, 0)

    def test_the_partners_of_the_reporter_are_the_origins_of_the_lanes_and_the_twelve_largest_by_the_last_twelve_months(self):
        for g in self.built():
            doc, lane = self.files[g], self.lane_doc(g)
            by, _ = census_by_iso(self.cache.imports, g)
            rep = next(r for r in doc["reporters"] if r["r"] == "USA" and r["f"] == "M")
            last = max(m for d in by.values() for m in d)
            lo = B.month_name(last, -(B.MONTHS - 1))
            tot = {p: sum(kg for m, kg in d.items() if lo <= m <= last) for p, d in by.items()}
            top = sorted(tot, key=lambda p: (-tot[p], p))[:B.BLOC_PARTNERS]
            ends = {l["o"] for l in lane["lanes"] if l.get("set") in ("main", "history") and l["d"] == "USA" and l["o"] != "USA"}
            want = {p for p in set(top) | ends if sum(1 for kg in by.get(p, {}).values() if kg > 0) >= B.MIN_FIGURES}
            self.assertEqual({s["p"] for s in us_series(doc, "M")}, want, g)
            self.assertEqual(rep["to"], max(B.month_name(doc["from"], len(s["v"]) - 1) for s in us_series(doc, "M")))

    def test_the_reporter_names_its_source_its_codes_its_dates_and_the_share_of_the_group_whose_importer_is_the_united_states(self):
        files = self.cache.meta["files"]
        for g in self.built():
            doc = self.files[g]
            rep = next(r for r in doc["reporters"] if r["r"] == "USA" and r["f"] == "M")
            newest = files[CM.file_name(rep["to"], "M")]
            self.assertEqual((rep["f"], rep["s"], rep["name"]), ("M", "census-trade-monthly", "United States"))
            self.assertEqual(rep["codes"], MC.CODES["census_imports"][g]["codes"])
            hts = MC.read_census_table(MC.CENSUS_HTS_TABLE)
            self.assertTrue(set(rep["codes"]) <= set(hts), "the codes of the imports are the Tariff Schedule's: every one is in the table of the imports")
            self.assertEqual(rep["read"], newest["read"])
            self.assertEqual(rep["upd"], B.http_date(newest["last_modified"]))
            pairs = load(os.path.join(ROOT, "data", "freight", "pairs", f"{g}.json"))
            ix = {c: i for i, c in enumerate(pairs["cols"])}
            total = sum(r[ix["kt"]] for r in pairs["rows"])
            us = sum(r[ix["kt"]] for r in pairs["rows"] if r[ix["d"]] == "USA")
            self.assertEqual(rep["cover"]["v"], round(us / total, 3))
            self.assertEqual(rep["cover"]["y"], doc["base"])
            if rep.get("from"):
                self.assertEqual(rep["from"], self.cache.meta["window_from"])

    def test_the_reporters_of_a_file_come_in_the_order_of_eurostat_then_the_exports_then_the_imports_of_the_united_states(self):
        rank = {"EU": 0, "USAX": 1, "USAM": 2, "IND": 3}   # India, read from UN Comtrade, comes after the United States
        both = 0
        for g, doc in self.files.items():
            order = [rank["USA" + r["f"]] if r["r"] == "USA" else rank["IND"] if r["r"] == "IND" else rank["EU"] for r in doc["reporters"]]
            self.assertEqual(order, sorted(order), g)
            both += len({r["f"] for r in doc["reporters"] if r["r"] == "USA"}) == 2
        self.assertGreater(both, 0, "some group has the United States as exporter and as importer")

    def test_the_stale_months_of_the_imports_are_the_files_of_imports_the_meta_lists(self):
        stale = {CM.month_of_name(n): self.cache.meta["files"][n]["read"] for n in self.cache.meta.get("stale", []) if CM.flow_of_name(n) == "M"}
        for g in self.built():
            rep = next(r for r in self.files[g]["reporters"] if r["r"] == "USA" and r["f"] == "M")
            want = {m: d for m, d in stale.items() if self.cache.meta["window_from"] <= m <= rep["to"]}
            self.assertEqual(rep.get("stale", {}), want, g)

    def test_the_base_year_as_declared_is_the_file_of_december_for_each_group_built(self):
        for g in self.built():
            year = str(self.lane_doc(g)["y"])
            self.assertTrue(any(m == year and gg == g for (m, gg, _) in self.cache.imports), g)
        self.assertEqual(self.cache.years("M"), [str(y) for y in MC.census_base_years(groups=MC.census_scope(flow="M")["in"], flow="M") if str(y) in self.cache.years("M")])

    def test_a_lane_that_the_united_states_starts_and_a_member_state_ends_has_two_series_and_one_that_ends_in_the_united_states_has_one(self):
        two = ending = 0
        for g, doc in self.files.items():
            for lane in self.lane_doc(g)["lanes"]:
                if lane.get("set") not in ("main", "history"):
                    continue
                mine = [s for s in doc["series"] if (s["f"] == "M" and s["r"] == lane["d"] and s["p"] == lane["o"]) or (s["f"] == "X" and s["r"] == lane["o"] and s["p"] == lane["d"])]
                if lane["o"] == "USA" and len(mine) == 2:
                    two += 1
                    self.assertEqual(sorted(s["f"] for s in mine), ["M", "X"])
                if lane["d"] == "USA" and lane["o"] != "USA" and mine:
                    ending += 1
                    self.assertEqual([(s["r"], s["f"]) for s in mine], [("USA", "M")], lane["id"])
        self.assertGreater(two, 0)
        self.assertGreater(ending, 0)


@unittest.skipUnless(HAS_CACHE, "the cache of the Census files is not in this tree")
class TheComparisonOfTheImportsWithTheYearlyFlows(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cache = CM.read_cache()
        doc = load(CHECKS)
        cls.part = doc["census_imports"]
        cls.records = cls.part["records"]
        cls.exports = doc["census"]
        cls.exports_band = doc["census"]["band"]
        cls.eurostat_band = doc["band"]

    def lane_doc(self, g):
        return load(os.path.join(ROOT, "data", "freight", "lanes", f"{g}.json"))

    def test_the_ratio_of_each_group_is_the_base_year_of_the_file_of_december_over_the_raw_baci_sum_recomputed_here(self):
        self.assertTrue(self.records)
        for rec in self.records:
            g = rec["group"]
            lane = self.lane_doc(g)
            _, years = census_by_iso(self.cache.imports, g)
            declared = sum(years.get(str(lane["y"]), {}).values()) / 1e6
            baci = sum(baci_into_us(g, lane["y"]).values())
            self.assertEqual(rec["declared_kt"], round(declared, 1), g)
            self.assertEqual(rec["baci_kt"], round(baci, 1), g)
            self.assertEqual(rec["ratio"], round(declared / baci, 3) if baci and declared else None, g)
            self.assertEqual((rec["r"], rec["f"], rec["base"]), ("USA", "M", lane["y"]))

    def test_each_pair_of_which_a_side_reaches_the_threshold_has_its_ratio_recomputed_here(self):
        for rec in self.records:
            g = rec["group"]
            lane = self.lane_doc(g)
            _, years = census_by_iso(self.cache.imports, g)
            base = years.get(str(lane["y"]), {})
            baci = {o: v for o, v in baci_into_us(g, lane["y"]).items()}
            tested = {o for o in set(baci) | set(base) if max(baci.get(o, 0.0), base.get(o, 0.0) / 1e6) >= B.PAIR_KT}
            self.assertEqual({p["p"] for p in rec["pairs"]}, tested, g)
            for p in rec["pairs"]:
                d, b = base.get(p["p"]), baci.get(p["p"])
                self.assertEqual(p["declared_kt"], None if d is None else round(d / 1e6, 1), (g, p["p"]))
                if b is None:
                    self.assertEqual((p["baci_kt"], p["ratio"], p["note"]), (None, None, B.NOT_IN_EXTRACT), (g, p["p"]))
                    continue
                self.assertEqual(p["baci_kt"], round(b, 1))
                self.assertEqual(p.get("draws_band", True), b >= B.PAIR_KT, (g, p["p"]))
                if d is not None:
                    self.assertEqual(p["ratio"], round(d / 1e6 / b, 3), (g, p["p"]))
                else:
                    self.assertIsNone(p["ratio"])

    def test_the_band_is_the_one_of_the_bureaus_two_flows_and_not_eurostats(self):
        """The pairs of the exports (but those of a group whose figures are estimates) and of the imports are together the basis of one band."""
        converted = set(self.exports.get("volume", {}))
        basis = [p for rec in self.exports["records"] if rec["group"] not in converted for p in rec["pairs"]] + [p for rec in self.records for p in rec["pairs"]]
        ratios = [p["ratio"] for p in basis if p["ratio"] is not None and p.get("draws_band", True)]
        band = self.part["band"]
        pairs = [p for rec in self.records for p in rec["pairs"] if p["ratio"] is not None]
        self.assertEqual(band["source"], "census-imports")
        self.assertEqual(band["basis"], ["census", "census-imports"])
        self.assertEqual(self.exports_band["basis"], band["basis"])
        self.assertEqual((band["pairs"], band["tested"]), (len(ratios), len(pairs)))
        self.assertEqual(band["pairs"], self.exports_band["pairs"])
        q = {name: round(B.quantile(ratios, level), 3) for name, level in B.QUANTILES}
        self.assertEqual(band["quantiles"], q)
        self.assertEqual(self.exports_band["quantiles"], q)
        self.assertEqual((band["lo"], band["hi"]), (q["p10"], q["p90"]))
        self.assertEqual((band["lo"], band["hi"]), (self.exports_band["lo"], self.exports_band["hi"]))
        self.assertNotEqual((band["lo"], band["hi"]), (self.eurostat_band["lo"], self.eurostat_band["hi"]))
        inc = statistics.quantiles(ratios, n=10, method="inclusive")
        self.assertAlmostEqual(band["lo"], inc[0], places=2)
        self.assertAlmostEqual(band["hi"], inc[-1], places=2)

    def test_what_lies_outside_the_band_is_recomputed_and_each_group_outside_carries_a_named_reason_that_claims_no_cause(self):
        band = self.part["band"]
        lo, hi = band["lo"], band["hi"]
        out = [r["group"] for r in self.records if r["ratio"] is not None and not lo <= r["ratio"] <= hi]
        self.assertEqual([x["group"] for x in band["groups_outside"]], out)
        for x in band["groups_outside"]:
            # true in every state: the band moves with each reading, so a group outside it may have no row (the general statement, ``named`` false)
            row = MC.EXCEPTIONS.get(("census-imports", "group", x["group"]))
            self.assertEqual((x["named"], x["reason"]), (bool(row), row or MC.general_reason("census-imports", x["side"])), x["group"])
            self.assertNotRegex(x["reason"], r"\b(because|due to|caused|owing)\b", x["group"])
            self.assertIn("does not establish why", x["reason"])
        scope = set(self.part["scope"]["built"]) | {d["group"] for d in self.part["scope"]["dropped"]}
        for key in MC.EXCEPTIONS:
            if key[0] == "census-imports":
                self.assertIn(key[2], scope, "a row of EXCEPTIONS names a group of the scope")
        for key, reason in MC.EXCEPTIONS.items():
            if key[0] == "census-imports":
                self.assertNotRegex(reason, r"\b(because|due to|caused|owing)\b", key)
                self.assertIn("does not establish why", reason)
        for x in band["groups_without_ratio"]:
            row = MC.EXCEPTIONS.get(("census-imports", "group", x["group"]))   # a person may have added a row for a group that has no ratio
            self.assertEqual((x["named"], x["reason"]), (bool(row), row or MC.general_reason("census-imports")), x["group"])
        want = sorted((r["group"], p["p"]) for r in self.records for p in r["pairs"] if p["ratio"] is not None and not lo <= p["ratio"] <= hi)
        self.assertEqual(sorted((x["group"], x["p"]) for x in band["pairs_outside"]), want)

    def test_x_is_on_the_series_of_the_pairs_outside_the_band_and_on_no_other(self):
        outside = {(x["group"], x["p"]): x["ratio"] for x in self.part["band"]["pairs_outside"]}
        yearly = {(x["group"], x["p"]): x["baci_kt"] for x in self.part["band"]["pairs_outside"]}
        seen = set()
        index = load(os.path.join(OUT, "index.json"))["groups"]
        for g in index:
            doc = load(os.path.join(OUT, f"{g}.json"))
            for s in us_series(doc, "M"):
                if (g, s["p"]) in outside:
                    self.assertAlmostEqual(s["x"], outside[(g, s["p"])], delta=0.01 + 0.006 * outside[(g, s["p"])])
                    self.assertEqual(s["xk"], yearly[(g, s["p"])], f"{g} {s['p']}: xk is the CEPII BACI figure of the pair, to one decimal")
                    seen.add((g, s["p"]))
                else:
                    self.assertNotIn("x", s, (g, s["p"]))
        wanted = {k for k in outside if k[0] in set(index) and any(s["p"] == k[1] for s in us_series(load(os.path.join(OUT, f"{k[0]}.json")), "M"))}
        self.assertEqual(seen, wanted)

    def test_the_groups_with_a_unit_other_than_mass_are_not_built_and_say_so(self):
        named = [d for d in self.part["scope"]["dropped"] if "another unit" in d["reason"]]
        self.assertTrue(named, "some group of the imports has a code in another unit")
        for d in named:
            for u in MC.CODES["census_imports"][d["group"]]["left_out"]:
                self.assertIn(u, d["reason"])
            self.assertNotIn(d["group"], self.part["scope"]["built"])
        for g in self.part["scope"]["built"]:
            self.assertFalse(MC.CODES["census_imports"][g]["left_out"], g)

    def test_the_exceptions_of_the_two_sources_do_not_mix(self):
        keys = {(k[0], k[2]) for k in MC.EXCEPTIONS}
        self.assertTrue(any(k[0] == "census-imports" for k in keys) or not self.part["band"]["groups_outside"])
        for g in {k[1] for k in keys if k[0] == "census-imports"}:
            self.assertIn(g, [r["group"] for r in self.records])


# ====================================================================================================================== the builder
@unittest.skipUnless(HAS_CACHE, "the cache of the Census files is not in this tree")
class TheBuilderForTheImports(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        build_tree(cls.tmp)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_a_rebuild_with_raw_hidden_is_the_tracked_files_byte_for_byte_and_holds_the_imports(self):
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "raw")))
        r = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "pipeline", "freight", "build_lanes_monthly.py"), "--root", self.tmp], capture_output=True, text=True,
                           env=ENV, cwd=self.tmp)
        self.assertEqual(r.returncode, 0, r.stderr)
        out = os.path.join(self.tmp, "data", "freight", "lanes-monthly")
        self.assertEqual(sorted(os.listdir(out)), sorted(os.listdir(OUT)))
        holds = 0
        for name in os.listdir(OUT):
            with open(os.path.join(out, name), "rb") as a, open(os.path.join(OUT, name), "rb") as b:
                text = a.read()
                self.assertEqual(text, b.read(), name)
            if name != "index.json":
                holds += any(s["r"] == "USA" and s["f"] == "M" for s in json.loads(text)["series"])
        self.assertGreater(holds, 0, "the rebuilt files hold series of the imports of the United States")
        with open(os.path.join(self.tmp, "pipeline", "cache", "monthly_trade_checks.json"), "rb") as a, open(CHECKS, "rb") as b:
            self.assertEqual(a.read(), b.read())

    def test_without_census_in_the_published_reporters_the_imports_are_gone_with_the_exports_and_eurostat_is_untouched(self):
        with mock.patch.object(MC, "PUBLISHED_REPORTERS", ("eurostat",)):
            built = B.build(self.tmp)
        for name, text in built["files"].items():
            if name == "index.json":
                continue
            doc = json.loads(text)
            self.assertEqual([s for s in doc["series"] if s["r"] == "USA"], [], name)
            self.assertEqual([r for r in doc["reporters"] if r["r"] == "USA"], [], name)
            published = load(os.path.join(OUT, name))
            self.assertEqual(doc["series"], [s for s in published["series"] if s["r"] not in ("USA", "IND")], name)
        self.assertFalse(json.loads(built["checks"])["census_imports"]["published"])

    def test_the_part_of_the_imports_in_the_comparison_file_follows_the_part_of_the_exports_and_is_valid_json(self):
        text = slurp(CHECKS)
        self.assertLess(text.index('"census": {'), text.index('"census_imports": {'))
        self.assertEqual(json.loads(text)["census_imports"]["band"]["source"], "census-imports")

    def test_the_validator_passes_on_the_files(self):
        if not HAS_NODE:
            self.skipTest("node is not installed")
        r = subprocess.run(["node", os.path.join(ROOT, "web", "scripts", "validate-freight.mjs"), os.path.join(ROOT, "data")], capture_output=True, text=True, env=ENV)
        self.assertEqual(r.returncode, 0, r.stdout[-400:] + r.stderr[-400:])

    def test_imports_that_lag_three_months_behind_the_exports_end_where_their_own_files_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            build_tree(tmp)
            cache = CM.read_cache()
            months = cache.months("M")
            self.assertGreater(len(months), 4)
            # the imports' latest month is three months before the exports' (and never past the imports' own latest, whichever flow the tracked cache holds further)
            cut = min(cache.months("X")[-4], months[-1])
            cache.imports = {k: v for k, v in cache.imports.items() if not CM.MONTH.match(k[0]) or k[0] <= cut}
            cache.meta["files"] = {n: i for n, i in cache.meta["files"].items() if CM.flow_of_name(n) == "X" or CM.month_of_name(n) <= cut}
            for name in ("monthly_census.csv.gz", "monthly_census_meta.json"):
                os.remove(os.path.join(tmp, "pipeline", "cache", name))
            CM.write_cache(cache, os.path.join(tmp, "pipeline", "cache", "monthly_census.csv.gz"), os.path.join(tmp, "pipeline", "cache", "monthly_census_meta.json"))
            self.assertGreater(max(cache.months("X")), cut, "the exports go on past where the imports end")
            built = B.build(tmp)
            seen = 0
            for name, text in built["files"].items():
                if name == "index.json":
                    continue
                doc = json.loads(text)
                reps = {r["f"]: r for r in doc["reporters"] if r["r"] == "USA"}
                if "M" not in reps:
                    continue
                seen += 1
                self.assertLessEqual(reps["M"]["to"], cut, name)
                self.assertEqual(reps["M"]["to"], max(B.month_name(doc["from"], len(s["v"]) - 1) for s in us_series(doc, "M")), name)
                if "X" in reps:
                    self.assertEqual(reps["X"]["to"], max(B.month_name(doc["from"], len(s["v"]) - 1) for s in us_series(doc, "X")), name)
                    self.assertGreater(reps["X"]["to"], reps["M"]["to"], f"{name}: the exports go on where the imports stopped")
            self.assertGreater(seen, 0)


# ====================================================================================================================== the step of the job
@unittest.skipUnless(HAS_CACHE, "the cache of the Census files is not in this tree")
class TheStepWhenTheImportsLagByThreeMonths(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="census-step-")
        census_sandbox(self.tmp)
        self.paths = U.Paths(self.tmp)
        self.status_dir = os.path.join(self.tmp, "status")
        self.patch = mock.patch.multiple(STATUS, UPDATES=os.path.join(self.status_dir, "updates.json"), LOG=os.path.join(self.status_dir, "log.jsonl"),
                                         JOURNAL=os.path.join(self.status_dir, "journal"))
        self.patch.start()
        self.addCleanup(self.patch.stop)
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.work = os.path.join(self.tmp, "work")
        os.makedirs(self.work)
        cache = CM.read_cache(self.paths.census_csv, self.paths.census_meta)
        self.latest_x = max(cache.months("X"))
        months = cache.months("M")
        self.cut = months[-4]
        cache.imports = {k: v for k, v in cache.imports.items() if not CM.MONTH.match(k[0]) or k[0] <= self.cut}
        cache.meta["files"] = {n: i for n, i in cache.meta["files"].items() if CM.flow_of_name(n) == "X" or CM.month_of_name(n) <= self.cut}
        CM.write_cache(cache, self.paths.census_csv, self.paths.census_meta)
        self.cache = cache

    def host(self):
        files = self.cache.meta["files"]

        class Host(Hosted):
            def head(inner, url, **kw):
                inner.calls.append(("head", url, kw))
                name = CM.file_name(CM.month_of_name(url), CM.flow_of_name(url))
                return {"Last-Modified": files[name]["last_modified"] if name in files else "Wed, 02 Dec 2026 00:00:00 GMT", "Content-Length": "1000"}

        return Host(self.tmp, listing=listing_of(self.latest_x, self.cut))

    def test_the_success_names_the_older_of_the_two_latest_months_and_no_file_is_asked_for_beyond_what_each_listing_names(self):
        host = self.host()
        res = U.run_census(self.paths, U.Status(True), read="2027-01-15", census=dict(get_text=host.get_text, head=host.head, download=host.download, workdir=self.work))
        self.assertIsNone(res["error"])
        self.assertEqual(res["outcomes"], [])
        entry = STATUS.get("customs-census")
        self.assertEqual(entry["data_to"], self.cut, "the latest month of the source is the one both flows have reached")
        self.assertEqual(entry["consecutive_failures"], 0)
        heads = [CM.month_of_name(c[1]) for c in host.calls if c[0] == "head" and CM.flow_of_name(c[1]) == "M"]
        self.assertEqual(max(heads), self.cut)
        self.assertEqual(max(CM.month_of_name(c[1]) for c in host.calls if c[0] == "head" and CM.flow_of_name(c[1]) == "X"), self.latest_x)
        self.assertEqual(set(host.kinds()), {"get_text", "head"})

    def test_the_line_printed_gives_the_count_the_status_entry_records_and_names_its_parts(self):
        host = self.host()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            res = U.run_census(self.paths, U.Status(True), read="2027-01-15", census=dict(get_text=host.get_text, head=host.head, download=host.download, workdir=self.work))
        self.assertIsNone(res["error"])
        line = next(l for l in out.getvalue().splitlines() if l.startswith("customs-census: "))
        m = re.search(r"(\d+) records \((\d+) export and import rows, (\d+) volume rows\)", line)
        self.assertTrue(m, line)
        records, flow_rows, volume_rows = map(int, m.groups())
        self.assertEqual(records, STATUS.get("customs-census")["records"], "the line and the entry hold the one count")
        self.assertEqual(records, flow_rows + volume_rows)
        cache = CM.read_cache(self.paths.census_csv, self.paths.census_meta)
        self.assertEqual((flow_rows, volume_rows), (len(cache.rows) + len(cache.imports), len(cache.vol)))
        self.assertGreater(flow_rows, 0)

    def test_a_month_of_imports_posted_since_is_downloaded_read_into_the_imports_and_moves_the_latest_month_on(self):
        nxt = B.month_name(self.cut, 1)
        host = self.host()
        host.listing = listing_of(self.latest_x, nxt)
        groups, _ = CM.groups_and_bases(self.tmp, "M")

        def fake(path, month, **kw):
            res = CM.Read()
            res.sums = {(sorted(groups)[0], "2010"): 123456789}
            res.rows, res.kept = self.cache.meta["files"][CM.file_name(self.cut, "M")]["rows"], 1   # not under half of the previous month's
            res.units_sha = self.cache.meta.get("imports", {}).get("units_sha", "x")
            return res

        with mock.patch.object(CM, "read_zip", side_effect=fake):
            res = U.run_census(self.paths, U.Status(True), read="2027-01-15",
                               census=dict(get_text=host.get_text, head=host.head, download=host.download, workdir=self.work, free=lambda p: 50 * 1024 ** 3))
        self.assertTrue(res["changed"])
        self.assertEqual([(CM.month_of_name(c[1]), CM.flow_of_name(c[1])) for c in host.calls if c[0] == "download"], [(nxt, "M")])
        again = CM.read_cache(self.paths.census_csv, self.paths.census_meta)
        self.assertIn(nxt, again.months("M"))
        self.assertNotIn(nxt, again.months("X") if nxt > self.latest_x else [])
        self.assertEqual(again.meta["files"][CM.file_name(nxt, "M")]["read"], "2027-01-15")
        self.assertEqual(STATUS.get("customs-census")["data_to"], nxt)
        self.assertEqual(again.rows, self.cache.rows, "the exports are untouched")
