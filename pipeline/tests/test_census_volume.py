"""
The exports of the United States in a volume unit: crude oil in barrels, LNG and LPG in cubic metres. The reader keeps them in the file's own unit,
the cache holds them as they were read, and the builder converts them to tonnes with a factor that is named in the figure ("Atlas estimate").

No test makes a request: the downloader is mocked and the ZIPs are built here from rows made up for these tests (codes, countries and quantities
of the synthetic fixture's kind, in the layout of EXP_DETL.txt; none is a row of a file of the Bureau). The expected values are worked out in the tests
from the rows they build, with their own code: no density, count or ratio of the tracked files is typed.
"""
import json
import os
import re
import shutil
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
from test_census_first_load import HAS_CACHE, Base, build_tree  # noqa: E402
from test_monthly_trade import Hosted, census_zip, load, slurp  # noqa: E402

CACHE = os.path.join(ROOT, "pipeline", "cache")

# made-up codes of the kind of the fixture's (the suffix 99 is never a code of the Bureau's)
CRUDE, LNG_A, LNG_B, CORN = "2709009901", "2711119901", "2711129901", "1005909901"
TABLE = {CRUDE: "BBL", LNG_A: "M3", LNG_B: "M3", CORN: "KG"}
VOLUME = {"crude-oil": {"unit": "BBL", "factor": "eia", "codes": {CRUDE: "BBL"}},
          "lng": {"unit": "M3", "factor": "vessel", "codes": {LNG_A: "M3"}},
          "lpg": {"unit": "M3", "factor": "vessel", "codes": {LNG_B: "M3"}}}


def every_group_published():
    """The switch of the builder set to every volume group, for a test that needs the groups built whatever the constant names."""
    return mock.patch.object(MC, "PUBLISHED_VOLUME_GROUPS", tuple(MC.VOLUME_GROUPS))


def row(code, cty, qty_mo, qty_yr=None, district="01", **values):
    return dict(df="1", commodity=code, cty=cty, district=district, qty_mo=qty_mo, qty_yr=3 * qty_mo if qty_yr is None else qty_yr, **values)


def vessel(code, cty, qty, weight, district="01"):
    """A record whose whole value went by vessel: the total value and the vessel value are the same, the year to date is three times the month."""
    return row(code, cty, qty, district=district, all_val=50, ves_val=50, ves_wgt=weight, all_val_yr=150, ves_val_yr=150, ves_wgt_yr=3 * weight)


ROWS = [
    row(CRUDE, "9991", 1000), row(CRUDE, "9991", 500, district="02"), row(CRUDE, "9992", 700), row(CRUDE, "9993", 0, 0),
    vessel(LNG_A, "9991", 1000, 450), vessel(LNG_A, "9991", 2000, 900, district="02"), vessel(LNG_B, "9992", 600, 300),
    row(LNG_A, "9992", 4000, all_val=100, ves_val=60, ves_wgt=99999, all_val_yr=300, ves_val_yr=180, ves_wgt_yr=99999),   # a part of its value went by air
    row(LNG_B, "9993", 300),                                                                                               # no value at all
    row(CORN, "9991", 40),
]


def by_code(rows, field="qty_mo"):
    """{(group, code, country code): quantity} of the volume rows, worked out here."""
    out = {}
    for r in rows:
        for g, v in VOLUME.items():
            if r["commodity"] in v["codes"] and r[field] > 0:
                k = (g, r["commodity"], r["cty"])
                out[k] = out.get(k, 0) + r[field]
    return out


def whole_by_vessel(rows, suffix=""):
    """{(group, code): [vessel weight, quantity, rows]} of the rows whose vessel value is their total value (and not zero), worked out here."""
    out = {}
    for r in rows:
        for g, v in VOLUME.items():
            if v["factor"] == "vessel" and r["commodity"] in v["codes"] and r["qty_mo" if not suffix else "qty_yr"] > 0:
                if r.get("ves_val" + suffix, 0) == r.get("all_val" + suffix, 0) > 0:
                    e = out.setdefault((g, r["commodity"]), [0, 0, 0])
                    e[0] += r["ves_wgt" + suffix]
                    e[1] += r["qty_mo" if not suffix else "qty_yr"]
                    e[2] += 1
    return out


class TheVolumeReader(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="census-volume-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.path = os.path.join(self.tmp, "EXDB2501.ZIP")

    def read(self, rows=None, month="2025-01", volume=VOLUME, layout=None, table=None, **kw):
        census_zip(self.path, month=month, table=table or TABLE, rows=ROWS if rows is None else rows, layout=layout)
        return CM.read_zip(self.path, month, table=table or TABLE, volume=volume, **kw)

    def test_the_codes_of_a_volume_group_are_read_in_the_files_own_unit_by_group_code_and_country(self):
        res = self.read()
        self.assertEqual(res.vol, by_code(ROWS))
        self.assertEqual(res.vol[("crude-oil", CRUDE, "9991")], 1500, "two districts of one country are added")
        self.assertEqual(res.vol_kept, sum(1 for r in ROWS if r["commodity"] in (CRUDE, LNG_A, LNG_B)))
        self.assertEqual(res.vol_zero, sum(1 for r in ROWS if r["commodity"] in (CRUDE, LNG_A, LNG_B) and r["qty_mo"] == 0))

    def test_a_volume_is_never_added_to_the_mass_sums_nor_counted_as_a_unit_left_out(self):
        res = self.read()
        self.assertEqual(res.sums, {("corn", "9991"): 40})
        self.assertEqual(res.left_out, {})
        again = self.read(volume=None)
        self.assertEqual(again.vol, {})
        self.assertEqual(again.density, {})
        volume_rows = [r for r in ROWS if r["commodity"] in (CRUDE, LNG_A, LNG_B)]
        self.assertEqual(sum(again.left_out.values()), len(volume_rows), "read without them, the volume codes are counted as units left out, as before")
        self.assertEqual({u for _, u in again.left_out}, {"BBL", "M3"})

    def test_the_year_to_date_is_read_in_the_same_pass_for_the_file_of_december(self):
        res = self.read(month="2024-12", both=True)
        self.assertEqual(res.year_vol, by_code(ROWS, "qty_yr"))
        self.assertEqual(res.vol, by_code(ROWS))
        self.assertNotEqual(res.year_vol, res.vol)
        self.assertEqual(self.read(month="2025-01").year_vol, {}, "the year to date is read for the file of December only")

    def test_the_density_rests_on_the_records_whose_whole_value_went_by_vessel_and_on_no_other(self):
        res = self.read()
        self.assertEqual(res.density, whole_by_vessel(ROWS))
        self.assertEqual(res.density[("lng", LNG_A)], [450 + 900, 1000 + 2000, 2])
        self.assertEqual(res.density[("lpg", LNG_B)], [300, 600, 1], "the record of the code with no value is not in")
        self.assertNotIn(("crude-oil", CRUDE), res.density, "the density of crude oil is the EIA's, not the Bureau's")
        self.assertNotIn(99999, [e[0] for e in res.density.values()], "a record with a part of its value by air is not in")

    def test_the_vessel_rows_of_the_year_are_the_year_to_date_fields(self):
        res = self.read(month="2024-12", both=True)
        self.assertEqual(res.year_density, whole_by_vessel(ROWS, "_yr"))
        self.assertEqual(res.year_density[("lng", LNG_A)][0], 3 * res.density[("lng", LNG_A)][0])

    def test_a_vessel_value_above_the_total_value_refuses_the_file(self):
        bad = ROWS + [row(LNG_A, "9991", 100, all_val=10, ves_val=20, ves_wgt=5)]
        with self.assertRaises(CM.FileRefused) as cm:
            self.read(rows=bad)
        self.assertIn("vessel value above", str(cm.exception))

    def test_a_vessel_value_above_the_total_of_the_year_refuses_the_file_of_december(self):
        bad = ROWS + [row(LNG_A, "9991", 100, all_val_yr=10, ves_val_yr=20, ves_wgt_yr=5)]
        with self.assertRaises(CM.FileRefused):
            self.read(rows=bad, month="2024-12", both=True)

    def test_a_volume_code_that_the_file_gives_in_another_unit_refuses_the_file(self):
        table = dict(TABLE, **{LNG_A: "KG"})
        with self.assertRaises(CM.FileRefused) as cm:
            self.read(table=table)
        self.assertIn(LNG_A, str(cm.exception))

    def test_the_layout_is_checked_for_the_fields_that_the_density_reads(self):
        layout = list(census_layout())
        swapped = [l for l in layout]
        i, j = [k for k, l in enumerate(layout) if l.startswith(("VES_VAL_MON", "VES_WGT_MON"))]
        swapped[i], swapped[j] = layout[j], layout[i]
        with self.assertRaises(CM.FileRefused) as cm:
            self.read(layout=swapped)
        self.assertIn("VES_", str(cm.exception))
        year = list(layout)
        i, j = [k for k, l in enumerate(layout) if l.startswith(("AIR_WGT_YR", "VES_WGT_YR"))]
        year[i], year[j] = layout[j], layout[i]
        with self.assertRaises(CM.FileRefused):
            self.read(layout=year)

    def test_the_layout_as_the_bureau_lists_it_is_read_with_the_year_pair_in_its_order_or_the_other(self):
        layout = list(census_layout())
        wgt = next(k for k, l in enumerate(layout) if l.startswith("VES_WGT_YR"))
        val = next(k for k, l in enumerate(layout) if l.startswith("VES_VAL_YR"))
        self.assertLess(wgt, val, "the listing puts the vessel weight of the year before its value")
        self.assertEqual(self.read().vol, by_code(ROWS))
        both = list(layout)
        both[wgt], both[val] = layout[val], layout[wgt]
        self.assertEqual(self.read(layout=both).vol, by_code(ROWS))

    def test_no_volume_group_asked_for_reads_no_vessel_field(self):
        res = self.read(volume=None)
        self.assertEqual((res.vol, res.year_vol, res.density, res.year_density, res.vol_kept, res.vol_zero), ({}, {}, {}, {}, 0, 0))


def census_layout():
    from test_monthly_trade import census_doc
    return census_doc()["layout"]


class TheVolumeCache(unittest.TestCase):
    def cache(self):
        c = CM.Cache(rows={("2025-01", "corn", "9991"): 40}, vol={("2025-01", "crude-oil", CRUDE, "9991"): 1500, ("2025-01", "lng", LNG_A, "9991"): 3000,
                                                                      ("2025-02", "crude-oil", CRUDE, "9992"): 700, ("2024", "lng", LNG_B, "9992"): 600})
        c.meta["files"] = {CM.file_name("2025-01"): {"read": "2026-12-02"}, CM.file_name("2025-02"): {"read": "2026-12-02"}}
        return c

    def test_the_volume_rows_are_written_with_their_unit_and_code_and_read_back_as_they_were(self):
        import gzip
        import io
        import csv
        c = self.cache()
        raw = gzip.decompress(CM.cache_bytes(c)[0]).decode()
        self.assertEqual(raw.splitlines()[0], ",".join(CM.FIELDS))
        rows = list(csv.DictReader(io.StringIO(raw)))
        vols = [r for r in rows if r["unit"]]
        self.assertEqual(len(vols), len(c.vol))
        for r in vols:
            self.assertEqual((r["kg"], r["f"]), ("", "X"))
            self.assertEqual(r["unit"], MC.VOLUME_GROUPS[r["group"]]["unit"])
            self.assertEqual(int(r["vol"]), c.vol[(r["m"], r["group"], r["code"], r["cty"])])
        for r in rows:
            if not r["unit"]:
                self.assertEqual((r["vol"], r["code"]), ("", ""))
        with tempfile.TemporaryDirectory() as tmp:
            p, q = os.path.join(tmp, "c.csv.gz"), os.path.join(tmp, "m.json")
            CM.write_cache(c, p, q)
            back = CM.read_cache(p, q)
            self.assertEqual(back.vol, c.vol)
            self.assertEqual(back.rows, c.rows)
            self.assertEqual(CM.cache_bytes(back)[0], CM.cache_bytes(c)[0], "the same rows give the same bytes")

    def test_a_file_read_again_replaces_the_volume_rows_of_its_month_and_no_other(self):
        c = self.cache()
        c.replace("2025-01", {}, {"read": "x"}, vol={("crude-oil", CRUDE, "9993"): 5})
        self.assertEqual({k for k in c.vol if k[0] == "2025-01"}, {("2025-01", "crude-oil", CRUDE, "9993")})
        self.assertEqual(c.vol[("2025-02", "crude-oil", CRUDE, "9992")], 700)
        self.assertEqual(c.vol[("2024", "lng", LNG_B, "9992")], 600)

    def test_a_replacement_without_volume_rows_leaves_them_and_one_with_none_clears_the_month(self):
        c = self.cache()
        c.replace("2025-01", {}, {"read": "x"})
        self.assertIn(("2025-01", "crude-oil", CRUDE, "9991"), c.vol)
        c.replace("2025-01", {}, {"read": "x"}, vol={})
        self.assertEqual({k for k in c.vol if k[0] == "2025-01"}, set())

    def test_a_year_is_replaced_as_a_month_is(self):
        c = self.cache()
        c.replace_year("2024", {}, vol={("lng", LNG_A, "9991"): 9})
        self.assertEqual({k for k in c.vol if k[0] == "2024"}, {("2024", "lng", LNG_A, "9991")})
        self.assertEqual(len({k for k in c.vol if k[0] == "2025-01"}), 2)

    def test_a_volume_group_that_is_no_longer_read_goes_with_its_rows_and_its_densities(self):
        c = self.cache()
        c.meta["files"][CM.file_name("2025-01")].update(volume=["crude-oil", "lng"], density={"lng": {LNG_A: {"kg": 1, "qty": 2, "rows": 3}}},
                                                        year_density={"lng": {LNG_A: {"kg": 1, "qty": 2, "rows": 3}}})
        self.assertTrue(c.prune({"corn"}, volume={"crude-oil"}))
        self.assertEqual({k[1] for k in c.vol}, {"crude-oil"})
        info = c.meta["files"][CM.file_name("2025-01")]
        self.assertEqual(info["volume"], ["crude-oil"])
        self.assertNotIn("density", info)
        self.assertNotIn("year_density", info)
        self.assertFalse(c.prune({"corn"}, volume={"crude-oil"}), "nothing more to drop")

    def test_the_mass_rows_of_a_group_read_in_mass_are_not_touched_by_the_volume_groups(self):
        c = self.cache()
        c.prune({"corn"}, volume=())
        self.assertEqual(c.vol, {})
        self.assertEqual(c.rows, {("2025-01", "corn", "9991"): 40})


class TheVolumeReread(unittest.TestCase):
    def head(self, month="2025-01"):
        return {"last_modified": "Tue, 30 Jun 2026 18:55:11 GMT"}

    def test_a_file_read_without_the_volume_groups_is_read_again_for_them_and_a_file_read_with_them_is_current(self):
        c = CM.Cache()
        c.meta["files"][CM.file_name("2025-01")] = {"last_modified": "Tue, 30 Jun 2026 18:55:11 GMT"}
        self.assertEqual(CM.status_of("2025-01", self.head(), c), "current")
        self.assertEqual(CM.status_of("2025-01", self.head(), c, volume=["crude-oil"]), "volume")
        c.meta["files"][CM.file_name("2025-01")]["volume"] = ["crude-oil"]
        self.assertEqual(CM.status_of("2025-01", self.head(), c, volume=["crude-oil"]), "current")
        self.assertEqual(CM.status_of("2025-01", self.head(), c, volume=["crude-oil", "lng"]), "volume", "a group that is asked for now and was not then")

    def test_a_file_that_changed_or_is_missing_keeps_its_own_status(self):
        c = CM.Cache()
        self.assertEqual(CM.status_of("2025-01", self.head(), c, volume=["lng"]), "missing")
        c.meta["files"][CM.file_name("2025-01")] = {"last_modified": "Mon, 01 Jun 2026 00:00:00 GMT"}
        self.assertEqual(CM.status_of("2025-01", self.head(), c, volume=["lng"]), "changed")

    def test_the_imports_are_not_read_again_for_a_volume(self):
        c = CM.Cache()
        c.meta["files"][CM.file_name("2025-01", "M")] = {"last_modified": "Tue, 30 Jun 2026 18:55:11 GMT"}
        self.assertEqual(CM.status_of("2025-01", self.head(), c, "M", volume=["lng"]), "current")

    def test_the_order_is_the_missing_files_then_the_changed_ones_then_the_files_read_before_the_volume_groups(self):
        st = {"2025-01": "volume", "2025-02": "changed", "2025-03": "missing", "2025-04": "volume", "2025-05": "current", "2025-06": "missing", "2025-07": "changed"}
        self.assertEqual(CM.order_downloads(st, limit=100), ["2025-03", "2025-06", "2025-07", "2025-02", "2025-01", "2025-04"])
        self.assertEqual(CM.order_downloads(st, limit=4), ["2025-03", "2025-06", "2025-07", "2025-02"])
        self.assertEqual(CM.order_downloads(st, only="2025-04"), ["2025-04"])


class TheVolumeRun(Base):
    """A run of the downloader with a volume group: the files already read are read once more, and then they are current."""
    VOL = {"crude-oil": {"unit": "BBL", "factor": "eia", "codes": {"2709009901": "BBL"}}}

    def test_files_read_before_are_read_again_once_and_then_no_file_is_asked_for(self):
        host = Hosted(self.tmp, listing=slurp(os.path.join(ROOT, "pipeline", "tests", "fixtures", "census_listing_excerpt.html")))
        cache = CM.Cache()
        self.run_live(host, cache)
        first = self.downloads(host)
        self.assertTrue(first)
        self.assertEqual(cache.vol, {}, "read without a volume group")
        host.calls.clear()
        self.run_live(host, cache, volume=self.VOL)
        self.assertEqual(sorted(self.downloads(host)), sorted(first), "each file is read again for the volume group")
        self.assertTrue(cache.vol)
        self.assertEqual({k[1] for k in cache.vol}, {"crude-oil"})
        for name, info in cache.meta["files"].items():
            if CM.flow_of_name(name) == "X":
                self.assertEqual(info["volume"], ["crude-oil"], name)
        host.calls.clear()
        self.run_live(host, cache, volume=self.VOL)
        self.assertEqual(self.downloads(host), [], "the files read for the group are current")

    def test_the_monthly_step_reads_the_volume_groups_of_the_files_it_reads_and_asks_for_no_file_because_of_them(self):
        host = Hosted(self.tmp)
        cache = CM.Cache()
        self.run_live(host, cache)
        host.calls.clear()
        self.run_live(host, cache, volume=self.VOL, reread_volume=False)
        self.assertEqual(self.downloads(host), [], "the files read before are current for the step")
        self.assertEqual(cache.vol, {})
        self.assertIn("reread_volume=False", slurp(os.path.join(ROOT, "pipeline", "trade", "update_monthly_trade.py")))

    def test_the_quantities_in_the_cache_are_the_files_own_and_the_unit_is_no_longer_left_out(self):
        host = Hosted(self.tmp)
        cache = CM.Cache()
        self.run_live(host, cache, volume=self.VOL, only=self.latest)
        for k, q in cache.vol.items():
            self.assertEqual(k[1], "crude-oil")
        expect = by_code_fixture(self.doc, "qty_mo")
        self.assertEqual({k[2:]: q for k, q in cache.vol.items() if k[0] == self.latest}, expect)
        left = cache.meta["files"][CM.file_name(self.latest)].get("left_out", {})
        self.assertNotIn("crude-oil", left)


def by_code_fixture(doc, field):
    out = {}
    for r in doc["rows"]:
        if r["commodity"] == "2709009901" and r[field] > 0:
            k = (r["commodity"], r["cty"])
            out[k] = out.get(k, 0) + r[field]
    return out


# ====================================================================================================================== the scope
class TheVolumeScope(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.table = MC.read_census_table()
        cls.scope = MC.census_volume_scope(published=False)    # what the reader reads: the groups that the builder publishes are another question

    def test_each_group_with_a_code_in_a_volume_unit_is_read_or_has_a_reason_not_to(self):
        with_lanes = {l[:-5] for l in os.listdir(os.path.join(ROOT, "data", "freight", "lanes")) if l.endswith(".json")}
        every = {g for g in MC.HS if g in with_lanes and not any(c.endswith("*") for c in MC.HS[g]) and any(u in MC.VOLUME_UNITS for u in MC.census_volume_codes(g, self.table).values())}
        self.assertEqual(set(self.scope["in"]) | set(self.scope["out"]), every)
        self.assertFalse(set(self.scope["in"]) & set(self.scope["out"]))
        for g, why in self.scope["out"].items():
            self.assertTrue(why, g)

    def test_a_group_read_has_a_factor_one_unit_and_every_code_in_it(self):
        self.assertTrue(self.scope["in"], "the atlas reads some volume group")
        for g in self.scope["in"]:
            spec = MC.VOLUME_GROUPS[g]
            codes = MC.census_volume_codes(g, self.table)
            self.assertEqual(set(codes.values()), {spec["unit"]}, g)
            self.assertIn(spec["unit"], MC.VOLUME_UNITS)
            self.assertIn(spec["factor"], ("eia", "vessel"))
            self.assertEqual(MC.census_volume_unbuilt(g, self.table), "")

    def test_a_group_with_no_factor_in_the_atlas_is_left_out_and_says_so(self):
        for g, why in self.scope["out"].items():
            if g not in MC.VOLUME_GROUPS:
                self.assertIn("no factor", why, g)

    def test_the_plan_carries_the_codes_and_the_unit_of_each_group_read(self):
        plan = MC.census_volume_plan()
        self.assertEqual(sorted(plan), sorted(self.scope["in"]))
        for g, v in plan.items():
            self.assertEqual(v["codes"], MC.census_volume_codes(g, self.table))
            self.assertEqual({v["unit"]}, set(v["codes"].values()))

    def test_the_builder_and_the_commodity_pages_read_one_crude_oil_factor_from_one_file_and_one_key(self):
        import build_freight as BF
        self.assertEqual(os.path.abspath(BF.EIA_CACHE), os.path.abspath(MC.EIA_FACTOR_FILE))
        self.assertIn(f'.get("{MC.EIA_FACTOR_KEY}")', slurp(os.path.join(ROOT, "pipeline", "freight", "build_freight.py")))
        with tempfile.TemporaryDirectory() as raw:
            self.assertEqual(BF.eia_barrels_per_tonne(raw=raw), MC.eia_barrels_per_tonne(), "the same figure, read from the same file")
        built = slurp(os.path.join(ROOT, "pipeline", "freight", "build_lanes_monthly.py"))
        self.assertIn("MC.eia_barrels_per_tonne(", built)
        self.assertEqual(len(re.findall(r"barrels_per_tonne\.json", built.split("def build(")[1])), 1, "the builder names the file once")

    def test_the_crude_oil_factor_is_the_one_the_commodity_pages_read_and_no_density_is_written_in_the_code(self):
        factor = MC.eia_barrels_per_tonne()
        self.assertEqual(factor, load(MC.EIA_FACTOR_FILE)[MC.EIA_FACTOR_KEY])
        self.assertIsNone(MC.eia_barrels_per_tonne(os.path.join(ROOT, "pipeline", "cache", "no-such-file.json")))
        for name in ("monthly_codes.py", os.path.join("..", "freight", "build_lanes_monthly.py")):
            src = slurp(os.path.join(ROOT, "pipeline", "trade", name))
            self.assertIsNone(re.search(r"\b(density|barrels_per_tonne|bpt)\w*\s*=\s*[0-9]", src), name)
        dens, year = MC.lpg_density()
        self.assertEqual(year, load(MC.LPG_DENSITY_FILE)["census"]["year"])
        self.assertEqual(dens, load(MC.LPG_DENSITY_FILE)["census"]["density_kg_m3"])
        self.assertEqual(MC.lpg_density(os.path.join(ROOT, "pipeline", "cache", "no-such-file.json")), ({}, None))


# ====================================================================================================================== the conversion
def cache_with(vol, files=None):
    c = CM.Cache(vol=vol)
    c.meta["files"] = dict(files or {})
    return c


def month_file(month, group=None, code=None, kg=450, qty=1000, rows=None, year=None):
    info = {}
    if group:
        e = {"kg": kg, "qty": qty, "rows": MC.MIN_VESSEL_ROWS if rows is None else rows}
        info["density" if year is None else "year_density"] = {group: {code: e}}
    return CM.file_name(month), info


class TheConversion(unittest.TestCase):
    BPT = 4.0

    def test_crude_oil_is_converted_at_the_eia_factor_and_the_figure_says_so(self):
        c = cache_with({("2025-01", "crude-oil", CRUDE, "9991"): 1000, ("2025-01", "crude-oil", CRUDE, "9992"): 400, ("2025-02", "crude-oil", CRUDE, "9991"): 777})
        rows, left, how = B.volume_rows(c, "crude-oil", self.BPT, ({}, None))
        self.assertEqual(sorted(rows), sorted([(m, cty, int(round(q * 1000 / self.BPT))) for (m, _, _, cty), q in c.vol.items()]))
        self.assertEqual(left, {})
        self.assertIn(f"{self.BPT:.2f}", how)
        self.assertIn("EIA", how)

    def test_crude_oil_is_converted_at_the_factor_as_the_commodity_pages_print_and_use_it(self):
        # build_commodities.py rounds the file's factor to two decimals and converts with the rounded one; the note of a figure prints that number
        page = slurp(os.path.join(ROOT, "pipeline", "commodities", "build_commodities.py"))
        self.assertIn("bpt = round(K.barrels_per_tonne(eia.s), 2)", page)
        file_factor = MC.eia_barrels_per_tonne()
        shown = round(file_factor, 2)
        self.assertNotEqual(shown, file_factor, "the file holds more decimals than the page prints, so the two readings can differ")
        c = cache_with({("2025-01", "crude-oil", CRUDE, "9991"): 1000})
        rows, _, how = B.volume_rows(c, "crude-oil", file_factor, ({}, None))
        self.assertEqual(rows, [("2025-01", "9991", int(round(1000 * 1000 / shown)))])
        self.assertIn(f"{shown:.2f}", how)

    def test_without_the_eia_factor_no_period_of_crude_oil_is_converted(self):
        c = cache_with({("2025-01", "crude-oil", CRUDE, "9991"): 1000})
        rows, left, how = B.volume_rows(c, "crude-oil", None, ({}, None))
        self.assertEqual((rows, left, how), ([], {"2025-01": [CRUDE]}, None))

    def test_each_month_is_converted_with_the_density_of_its_own_vessel_rows(self):
        c = cache_with({("2025-01", "lng", LNG_A, "9991"): 1000, ("2025-02", "lng", LNG_A, "9991"): 1000},
                       dict([month_file("2025-01", "lng", LNG_A, kg=400, qty=1000), month_file("2025-02", "lng", LNG_A, kg=800, qty=1000)]))
        rows, left, how = B.volume_rows(c, "lng", self.BPT, ({}, None))
        self.assertEqual(sorted(rows), [("2025-01", "9991", 400), ("2025-02", "9991", 800)])
        self.assertEqual(left, {})
        self.assertIn("vessel", how)
        self.assertIn("period", how)

    def test_a_density_rests_on_the_whole_of_the_rows_it_holds_not_on_their_mean_of_ratios(self):
        c = cache_with({("2025-01", "lng", LNG_A, "9991"): 10}, dict([month_file("2025-01", "lng", LNG_A, kg=3000, qty=2000, rows=MC.MIN_VESSEL_ROWS + 5)]))
        rows, _, _ = B.volume_rows(c, "lng", None, ({}, None))
        self.assertEqual(rows, [("2025-01", "9991", int(round(10 * 3000 / 2000)))])

    def test_a_density_of_fewer_than_the_minimum_of_rows_is_not_one(self):
        few = dict([month_file("2025-01", "lng", LNG_A, rows=MC.MIN_VESSEL_ROWS - 1)])
        c = cache_with({("2025-01", "lng", LNG_A, "9991"): 10}, few)
        self.assertEqual(B.volume_rows(c, "lng", None, ({}, None))[:2], ([], {"2025-01": [LNG_A]}))
        one = dict([month_file("2025-01", "lng", LNG_A, rows=1)])
        c = cache_with({("2025-01", "lng", LNG_A, "9991"): 10}, one)
        self.assertEqual(B.volume_rows(c, "lng", None, ({}, None))[:2], ([], {"2025-01": [LNG_A]}), "the density of one record is not a density")
        enough = dict([month_file("2025-01", "lng", LNG_A, rows=MC.MIN_VESSEL_ROWS)])
        c = cache_with({("2025-01", "lng", LNG_A, "9991"): 10}, enough)
        self.assertEqual(len(B.volume_rows(c, "lng", None, ({}, None))[0]), 1)
        no_qty = dict([month_file("2025-01", "lng", LNG_A, qty=0)])
        c = cache_with({("2025-01", "lng", LNG_A, "9991"): 10}, no_qty)
        self.assertEqual(B.volume_rows(c, "lng", None, ({}, None))[1], {"2025-01": [LNG_A]})

    def test_the_density_of_a_month_is_never_lent_to_another_month(self):
        c = cache_with({("2025-01", "lng", LNG_A, "9991"): 1000, ("2025-02", "lng", LNG_A, "9991"): 1000, ("2025-03", "lng", LNG_A, "9991"): 1000},
                       dict([month_file("2025-02", "lng", LNG_A, kg=800)]))
        rows, left, _ = B.volume_rows(c, "lng", None, ({}, None))
        self.assertEqual(rows, [("2025-02", "9991", 800)])
        self.assertEqual(left, {"2025-01": [LNG_A], "2025-03": [LNG_A]})

    def test_a_month_with_a_code_short_of_a_density_has_no_figure_at_all_for_the_group(self):
        c = cache_with({("2025-01", "lng", LNG_A, "9991"): 1000, ("2025-01", "lng", LNG_B, "9992"): 50, ("2025-02", "lng", LNG_A, "9991"): 1000},
                       dict([month_file("2025-01", "lng", LNG_A), month_file("2025-02", "lng", LNG_A)]))
        rows, left, _ = B.volume_rows(c, "lng", None, ({}, None))
        self.assertEqual({m for m, _, _ in rows}, {"2025-02"}, "a month with part of its codes would be a partial figure")
        self.assertEqual(left, {"2025-01": [LNG_B]})

    def test_the_base_year_of_lpg_uses_the_density_of_the_year_the_page_estimate_holds_when_it_is_the_same_year(self):
        c = cache_with({("2024", "lpg", LNG_A, "9991"): 1000})
        rows, left, _ = B.volume_rows(c, "lpg", None, ({LNG_A: 0.5}, 2024))
        self.assertEqual((rows, left), ([("2024", "9991", 500)], {}))

    def test_that_density_is_not_used_for_another_year_nor_for_lng(self):
        c = cache_with({("2024", "lpg", LNG_A, "9991"): 1000})
        self.assertEqual(B.volume_rows(c, "lpg", None, ({LNG_A: 0.5}, 2023))[:2], ([], {"2024": [LNG_A]}))
        c = cache_with({("2024", "lng", LNG_A, "9991"): 1000})
        self.assertEqual(B.volume_rows(c, "lng", None, ({LNG_A: 0.5}, 2024))[:2], ([], {"2024": [LNG_A]}))

    def test_the_base_year_falls_back_on_the_vessel_rows_of_the_year_to_date_of_the_file_of_december(self):
        name, info = month_file("2024-12", "lpg", LNG_A, kg=300, qty=1000, year=True)
        c = cache_with({("2024", "lpg", LNG_A, "9991"): 1000}, {name: info})
        self.assertEqual(B.volume_rows(c, "lpg", None, ({LNG_A: 0.5}, 2023))[0], [("2024", "9991", 300)])
        c = cache_with({("2024", "lng", LNG_A, "9991"): 1000}, {name: dict(info, year_density={"lng": info["year_density"]["lpg"]})})
        self.assertEqual(B.volume_rows(c, "lng", None, ({}, None))[0], [("2024", "9991", 300)])

    def test_the_density_of_a_year_is_never_lent_to_a_month_that_has_none(self):
        name, info = month_file("2025-12", "lng", LNG_A, kg=300, qty=1000, year=True)
        c = cache_with({("2025-03", "lng", LNG_A, "9991"): 1000, ("2025", "lng", LNG_A, "9991"): 1000}, {name: info})
        rows, left, _ = B.volume_rows(c, "lng", None, ({}, None))
        self.assertEqual(rows, [("2025", "9991", 300)], "the year is converted with the year's density")
        self.assertEqual(left, {"2025-03": [LNG_A]}, "the month has no density of its own and gets none")

    def test_a_month_takes_the_density_of_the_month_and_not_the_one_of_the_year(self):
        name, info = month_file("2025-01", "lng", LNG_A, kg=400)
        info["year_density"] = {"lng": {LNG_A: {"kg": 999, "qty": 1000, "rows": MC.MIN_VESSEL_ROWS}}}
        c = cache_with({("2025-01", "lng", LNG_A, "9991"): 1000}, {name: info})
        self.assertEqual(B.volume_rows(c, "lng", None, ({}, None))[0], [("2025-01", "9991", 400)])

    def test_the_groups_that_are_not_converted_have_no_row_in_what_a_group_gets(self):
        c = cache_with({("2025-01", "crude-oil", CRUDE, "9991"): 10, ("2025-01", "lng", LNG_A, "9991"): 10})
        self.assertEqual([r[0] for r in B.volume_rows(c, "crude-oil", self.BPT, ({}, None))[0]], ["2025-01"])
        self.assertEqual(B.volume_rows(c, "lng", self.BPT, ({}, None))[0], [])


# ====================================================================================================================== the files built
def volume_tree(tmp, drop=None):
    """A tree for the builder with a Census cache that holds made-up volume rows for each group the atlas reads in a volume unit, and the vessel rows of every
    month's file; ``drop`` is a month whose file holds none. Returns (the tree, {group: [(partner, quantity of the first month)]}, the months)."""
    build_tree(tmp)
    csv_p, meta_p = (os.path.join(tmp, "pipeline", "cache", n) for n in ("monthly_census.csv.gz", "monthly_census_meta.json"))
    cache = CM.read_cache(csv_p, meta_p)
    os.remove(csv_p)
    os.remove(meta_p)
    # the made-up rows stand alone: whatever volume rows and densities the tracked cache holds (it holds none, or those of every month) are cleared first
    cache.vol.clear()
    for info in cache.meta["files"].values():
        info.pop("density", None)
        info.pop("year_density", None)
    code_of = {}
    for r in CC.read():
        if r["iso3"]:
            code_of.setdefault(r["iso3"], r["code"])
    months = sorted(m for m in cache.months() if m >= cache.meta["window_from"])
    partners = {}
    for g in MC.census_volume_scope(tmp, published=False)["in"]:
        lane = load(os.path.join(tmp, "data", "freight", "lanes", f"{g}.json"))
        dests = sorted({l["d"] for l in lane["lanes"] if l.get("set") == "main" and l["o"] == MC.US and l["d"] in code_of})[:2]
        code = sorted(MC.census_volume_codes(g))[0]
        partners[g] = dests
        for n, p in enumerate(dests):
            for i, m in enumerate(months + [str(lane["y"])]):
                cache.vol[(m, g, code, code_of[p])] = 1000 * (i + 1) + n
        if MC.VOLUME_GROUPS[g]["factor"] == "vessel":
            for m in months:
                if m != drop:
                    cache.meta["files"][CM.file_name(m)].setdefault("density", {})[g] = {code: {"kg": 450, "qty": 1000, "rows": MC.MIN_VESSEL_ROWS}}
            dec = cache.meta["files"].setdefault(CM.file_name(f"{lane['y']}-12"), {})
            dec.setdefault("year_density", {})[g] = {code: {"kg": 450, "qty": 1000, "rows": MC.MIN_VESSEL_ROWS}}
    CM.write_cache(cache, csv_p, meta_p)
    return partners, months, code_of


@unittest.skipUnless(HAS_CACHE, "the cache of the Census files is not in this tree")
class TheFilesBuiltFromVolumeRows(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="census-volume-build-")
        published = every_group_published()      # these tests need the groups built, whatever the constant names
        published.start()
        cls.addClassCleanup(published.stop)
        cls.partners, cls.months, cls.code_of = volume_tree(cls.tmp)
        cls.built = B.build(cls.tmp)
        cls.checks = json.loads(cls.built["checks"])
        cls.bpt = MC.eia_barrels_per_tonne()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def us(self, g):
        doc = json.loads(self.built["files"][f"{g}.json"])
        return doc, next(r for r in doc["reporters"] if r["r"] == MC.US and r["f"] == "X"), [s for s in doc["series"] if s["r"] == MC.US and s["f"] == "X"]

    def groups(self):
        return [g for g in self.partners if self.partners[g]]

    def test_the_atlas_reads_a_volume_group_here(self):
        self.assertTrue(self.groups())

    def test_each_converted_series_carries_its_mark_and_its_reporter_says_it_is_an_estimate_and_how(self):
        for g in self.groups():
            doc, rep, series = self.us(g)
            self.assertTrue(series, g)
            self.assertEqual({s["conv"] for s in series}, {MC.VOLUME_GROUPS[g]["conv"]}, g)
            self.assertIs(rep["est"], True)
            self.assertTrue(rep["how"] and isinstance(rep["how"], str), g)
            if MC.VOLUME_GROUPS[g]["factor"] == "eia":
                self.assertIn(f"{self.bpt:.2f}", rep["how"])
            self.assertEqual(rep["codes"], sorted(MC.census_volume_codes(g)))

    def test_a_month_is_the_quantity_times_the_factor_of_its_own_period(self):
        for g in self.groups():
            doc, rep, series = self.us(g)
            code = sorted(MC.census_volume_codes(g))[0]
            for n, p in enumerate(self.partners[g]):
                s = next((s for s in series if s["p"] == p), None)
                if s is None:
                    continue
                for i, m in enumerate(self.months):
                    idx = B.month_index(m, doc["from"])
                    q = 1000 * (i + 1) + n
                    kg = q * 1000 / round(self.bpt, 2) if MC.VOLUME_GROUPS[g]["factor"] == "eia" else q * 450 / 1000
                    self.assertEqual(s["v"][idx], B.kg_value(int(round(kg)), doc["dec"]), (g, p, m))

    def test_the_base_year_is_converted_with_the_factor_of_the_year(self):
        for g in self.groups():
            doc, rep, series = self.us(g)
            lane = load(os.path.join(self.tmp, "data", "freight", "lanes", f"{g}.json"))
            for n, p in enumerate(self.partners[g]):
                s = next((s for s in series if s["p"] == p), None)
                if s is None or "b" not in s:
                    continue
                q = 1000 * (len(self.months) + 1) + n
                spec = MC.VOLUME_GROUPS[g]
                dens, year = MC.lpg_density()
                code = sorted(MC.census_volume_codes(g))[0]
                if spec["factor"] == "eia":
                    kg = q * 1000 / round(self.bpt, 2)
                elif g == "lpg" and year == lane["y"] and code in dens:
                    kg = q * dens[code]
                else:
                    kg = q * 450 / 1000
                self.assertEqual(s["b"], B.kg_value(int(round(kg)), doc["dec"]), (g, p))

    def test_the_comparison_file_names_the_converted_groups_and_the_periods_with_no_factor(self):
        vol = self.checks["census"]["volume"]
        self.assertEqual(sorted(vol), sorted(g for g in self.groups() if g in self.checks["census"]["scope"]["built"]))
        for g, v in vol.items():
            self.assertEqual(v["conv"], MC.VOLUME_GROUPS[g]["conv"])
            self.assertEqual(v["unit"], MC.VOLUME_GROUPS[g]["unit"])
            self.assertEqual(v["periods_without_factor"], {})
        self.assertNotIn("volume", self.checks["census_imports"])

    def test_the_band_of_the_census_is_taken_from_the_groups_in_a_mass_unit_only(self):
        converted = set(self.checks["census"]["volume"])
        self.assertTrue(converted)
        # the Bureau's two flows share one band: the pairs of the imports are in its basis, those of a converted group of the exports are not
        records = [rec for rec in self.checks["census"]["records"] if rec["group"] not in converted] + self.checks["census_imports"]["records"]
        ratios = [p["ratio"] for rec in records for p in rec["pairs"] if p["ratio"] is not None and p.get("draws_band", True)]
        self.assertEqual(self.checks["census"]["band"]["pairs"], len(ratios))
        self.assertTrue(any(rec["group"] in converted for rec in self.checks["census"]["records"]), "the converted groups are compared with the yearly figures")

    def test_a_month_whose_file_holds_no_density_has_no_figure_for_a_vessel_group_and_the_comparison_file_counts_it(self):
        with tempfile.TemporaryDirectory(prefix="census-volume-drop-") as tmp:
            partners, months, _ = volume_tree(tmp, drop=self.months[3])
            built = B.build(tmp)
            checks = json.loads(built["checks"])
            seen = 0
            for g, v in checks["census"]["volume"].items():
                if MC.VOLUME_GROUPS[g]["factor"] == "vessel":
                    code = sorted(MC.census_volume_codes(g))[0]
                    self.assertEqual(v["periods_without_factor"], {months[3]: [code]}, g)
                    doc = json.loads(built["files"][f"{g}.json"])
                    idx = B.month_index(months[3], doc["from"])
                    for s in doc["series"]:
                        if s["r"] == MC.US and s["f"] == "X":
                            seen += 1
                            self.assertIsNone(s["v"][idx], (g, s["p"]))
                else:
                    self.assertEqual(v["periods_without_factor"], {}, g)
            self.assertTrue(seen)


    def test_a_group_with_months_but_no_base_year_is_not_built_and_the_comparison_file_says_why(self):
        # what a cache holds after the monthly step read a new month while the files before it were not yet read for the volume groups
        with tempfile.TemporaryDirectory(prefix="census-volume-nobase-") as tmp:
            partners, months, _ = volume_tree(tmp)
            csv_p, meta_p = (os.path.join(tmp, "pipeline", "cache", n) for n in ("monthly_census.csv.gz", "monthly_census_meta.json"))
            cache = CM.read_cache(csv_p, meta_p)
            for k in [k for k in cache.vol if len(k[0]) == 4]:
                del cache.vol[k]
            CM.write_cache(cache, csv_p, meta_p)
            built = B.build(tmp)
            part = json.loads(built["checks"])["census"]
            self.assertTrue([g for g in partners if partners[g]])
            for g in partners:
                if not partners[g]:
                    continue
                self.assertNotIn(g, part["scope"]["built"])
                why = {d["group"]: d["reason"] for d in part["scope"]["dropped"]}[g]
                self.assertIn("base year", why)
                doc = json.loads(built["files"].get(f"{g}.json", '{"reporters": [], "series": []}'))
                self.assertEqual([r for r in doc["reporters"] if r["r"] == MC.US and r["f"] == "X"], [], g)
                self.assertEqual([s for s in doc["series"] if s["r"] == MC.US and s["f"] == "X"], [], g)


@unittest.skipUnless(HAS_CACHE, "the cache of the Census files is not in this tree")
class TheSwitchOfTheVolumeGroups(unittest.TestCase):
    """PUBLISHED_VOLUME_GROUPS names the volume groups whose series the builder writes: a group it does not name is left out of the builder's scope with a
    stated reason and nothing changes for the reader."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="census-volume-switch-")
        with every_group_published():
            cls.partners, cls.months, cls.code_of = volume_tree(cls.tmp)
        cls.groups = sorted(g for g in cls.partners if cls.partners[g])

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def build(self, named):
        with mock.patch.object(MC, "PUBLISHED_VOLUME_GROUPS", tuple(named)):
            built = B.build(self.tmp)
        return built, json.loads(built["checks"])

    def written(self, built, g):
        doc = json.loads(built["files"].get(f"{g}.json", '{"reporters": [], "series": []}'))
        return ([r for r in doc["reporters"] if r["r"] == MC.US and r["f"] == "X"], [s for s in doc["series"] if s["r"] == MC.US and s["f"] == "X"])

    def test_the_constant_names_groups_that_the_atlas_converts(self):
        self.assertIsInstance(MC.PUBLISHED_VOLUME_GROUPS, tuple)
        self.assertTrue(set(MC.PUBLISHED_VOLUME_GROUPS) <= set(MC.VOLUME_GROUPS))
        self.assertTrue(set(MC.VOLUME_NOT_PUBLISHED) <= set(MC.VOLUME_GROUPS))
        for g, why in MC.VOLUME_NOT_PUBLISHED.items():
            self.assertNotIn(g, MC.PUBLISHED_VOLUME_GROUPS, "a group that is published has no reason not to be")
            self.assertFalse(re.search(r"\d", why), "a reason holds no figure of the data")

    def test_the_three_positions_of_the_switch_all_the_groups_two_of_them_and_none(self):
        self.assertGreaterEqual(len(self.groups), 2)
        some, rest = self.groups[:-1], self.groups[-1:]
        for named, left in ((self.groups, []), (some, rest), ([], self.groups)):
            built, checks = self.build(named)
            part = checks["census"]
            dropped = {d["group"]: d["reason"] for d in part["scope"]["dropped"]}
            self.assertEqual(sorted(part.get("volume", {})), sorted(g for g in named if g in part["scope"]["built"]), named)
            for g in named:
                self.assertIn(g, part["scope"]["built"], g)
                reporters, series = self.written(built, g)
                self.assertTrue(reporters and series, g)
            for g in left:
                self.assertNotIn(g, part["scope"]["built"], g)
                self.assertEqual(dropped[g], MC.VOLUME_NOT_PUBLISHED.get(g) or dropped[g], g)
                self.assertTrue(dropped[g], g)
                self.assertEqual(self.written(built, g), ([], []), "the United States' export series of a group left out are not written")
                self.assertNotIn(g, part.get("volume", {}))

    def test_a_group_left_out_with_no_reason_of_its_own_gets_the_general_one(self):
        with mock.patch.dict(MC.VOLUME_NOT_PUBLISHED, {}, clear=True):
            built, checks = self.build([])
        dropped = {d["group"]: d["reason"] for d in checks["census"]["scope"]["dropped"]}
        for g in self.groups:
            self.assertIn("PUBLISHED_VOLUME_GROUPS", dropped[g])

    def test_the_reader_reads_the_volume_groups_whatever_the_switch_names(self):
        seen = {}
        for named in (tuple(MC.VOLUME_GROUPS), tuple(self.groups[:1]), ()):
            with mock.patch.object(MC, "PUBLISHED_VOLUME_GROUPS", named):
                seen[named] = (MC.census_volume_plan(self.tmp), MC.census_volume_scope(self.tmp, published=False), MC.census_volume_scope(self.tmp))
        every, one, none = (seen[k] for k in (tuple(MC.VOLUME_GROUPS), tuple(self.groups[:1]), ()))
        self.assertEqual(every[0], one[0])
        self.assertEqual(every[0], none[0])
        self.assertTrue(every[0])
        self.assertEqual(sorted(every[0]), sorted(every[1]["in"]))
        self.assertEqual(every[1], one[1])
        self.assertEqual(every[1], none[1])
        self.assertEqual(every[2]["in"], every[1]["in"])
        self.assertEqual(sorted(one[2]["in"]), sorted(self.groups[:1]))
        self.assertEqual(none[2]["in"], {})
        self.assertEqual(sorted(none[2]["out"]), sorted(set(every[1]["out"]) | set(every[1]["in"])))

    def test_the_other_groups_of_the_census_are_the_same_whatever_the_switch_names(self):
        files = {}
        for named in (tuple(self.groups), (), tuple(self.groups[:1])):
            built, _ = self.build(named)
            files[named] = {n: t for n, t in built["files"].items() if n[:-5] not in self.groups and n != "index.json"}
        for named in files:
            self.assertEqual(files[named], files[tuple(self.groups)])


class TheNamesAndTheTexts(unittest.TestCase):
    def test_no_text_of_the_volume_figures_calls_an_estimate_a_conversion(self):
        for rel in ("pipeline/freight/build_lanes_monthly.py", "pipeline/trade/monthly_codes.py", "pipeline/trade/fetch_census_monthly.py",
                    "web/src/components/MonthlyTrade.tsx", "web/src/lib/monthlyTrade.ts"):
            self.assertNotRegex(slurp(os.path.join(ROOT, rel)), r"Atlas conversion", rel)

    def test_the_label_is_written_once_in_the_page_code_and_never_in_the_data(self):
        # the label is one constant of the page code: a comment may name it, no second string of the code holds it
        code = re.sub(r"/\*.*?\*/|(?m:(?:^|\s)//[^\n]*)", " ", slurp(os.path.join(ROOT, "web", "src", "lib", "monthlyTrade.ts")), flags=re.S)
        self.assertEqual(code.count("Atlas estimate"), 1)
        self.assertIn("export const ESTIMATE = 'Atlas estimate';", code)
        for name in sorted(os.listdir(os.path.join(ROOT, "data", "freight", "lanes-monthly"))):
            self.assertNotIn("Atlas estimate", slurp(os.path.join(ROOT, "data", "freight", "lanes-monthly", name)), name)


if __name__ == "__main__":
    unittest.main()
