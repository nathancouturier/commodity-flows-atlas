"""
The exports of goods of foreign origin that the monthly series of the United States leave out, and the factor of crude oil as the reporter names it.

A reporter of the United States' exports carries `foreign` ({"b", "d"}: the Bureau's exports of foreign goods and its domestic exports of the group in the
base year, to all destinations, in thousand tonnes) when the foreign exports reach FOREIGN_SHARE of the two together. The expected values are worked out in
the tests from the cache and its meta (the tracked ones, or made-up ones), with their own code: no group name, no total and no share of the tracked files is
typed. The `how` of the crude oil reporter is built from the fields of the factor file, and METHODOLOGY.md says what the factor is and states a measurement of
one file; the tests hold those figures to the factor file and to each other.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_census_foreign.py"
"""
import contextlib
import io
import json
import os
import re
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
for sub in ("pipeline", "pipeline/trade", "pipeline/freight", "pipeline/tests"):
    sys.path.insert(0, os.path.join(ROOT, sub))

import build_lanes_monthly as B  # noqa: E402
import census_countries as CC  # noqa: E402
import fetch_census_monthly as CM  # noqa: E402
import monthly_codes as MC  # noqa: E402
from test_census_first_load import HAS_CACHE, build_tree  # noqa: E402
from test_monthly_trade import OUT, load, slurp  # noqa: E402

CACHE = os.path.join(ROOT, "pipeline", "cache")
EIA_FILE = os.path.join(CACHE, "eia_barrels_per_tonne.json")
DECEMBER = CM.file_name("2024-12")
BASE = 2024


def cache_of(rows=None, files=None, vol=None):
    c = CM.Cache(rows=rows, vol=vol)
    c.meta["files"] = dict(files or {})
    return c


def december(foreign=None, volume=None, density=None):
    info = {}
    if foreign is not None:
        info["year_foreign"] = foreign
    if volume is not None:
        info["year_foreign_volume"] = volume
    if density is not None:
        info["year_density"] = density
    return {DECEMBER: info}


def rows_of(cache, g):
    return [(m, cty, kg) for (m, grp, cty), kg in cache.rows.items() if grp == g]


def mass(g, base_kg, foreign_kg, files=None):
    """(cache, rows) of a mass group with ``base_kg`` of domestic exports in the base year (by destination) and the meta of the file of December."""
    c = cache_of({(str(BASE), g, cty): kg for cty, kg in base_kg.items()}, files if files is not None else december(foreign={g: foreign_kg}))
    return c, rows_of(c, g)


class TheFieldFromAFixture(unittest.TestCase):
    def test_at_the_share_and_above_the_two_totals_are_written_in_thousand_tonnes(self):
        for foreign_kg, domestic_kg in ((1_000_000, 99_000_000), (5_000_000, 95_000_000), (4_330_071_000, 104_062_000)):
            c, rows = mass("potash", {"1220": domestic_kg}, foreign_kg)
            got, why = B.foreign_exports(c, "potash", BASE, rows)
            self.assertIsNone(why)
            self.assertEqual(got, {"b": B.kg_value(foreign_kg, B.DEC), "d": B.kg_value(domestic_kg, B.DEC)})

    def test_under_the_share_nothing_is_written(self):
        c, rows = mass("potash", {"1220": 99_001_000}, 999_000)
        self.assertEqual(B.foreign_exports(c, "potash", BASE, rows), (None, None))

    def test_the_share_is_of_the_two_together_not_of_the_domestic_exports_alone(self):
        # a foreign total that is one per cent of the domestic exports is under one per cent of the exports of the Bureau
        c, rows = mass("potash", {"1220": 100_000_000}, 1_000_000)
        self.assertGreaterEqual(1_000_000, B.FOREIGN_SHARE * 100_000_000)
        self.assertLess(1_000_000, B.FOREIGN_SHARE * 101_000_000)
        self.assertEqual(B.foreign_exports(c, "potash", BASE, rows), (None, None))

    def test_nothing_is_written_when_the_file_of_december_has_no_total_for_the_group(self):
        c, rows = mass("potash", {"1220": 1_000_000}, 0, files=december(foreign={"corn": 5_000_000}))
        self.assertEqual(B.foreign_exports(c, "potash", BASE, rows), (None, None), "no entry for the group")
        c, rows = mass("potash", {"1220": 1_000_000}, 0, files=december())
        self.assertEqual(B.foreign_exports(c, "potash", BASE, rows), (None, None), "no year_foreign at all")
        c, rows = mass("potash", {"1220": 1_000_000}, 0, files={})
        self.assertEqual(B.foreign_exports(c, "potash", BASE, rows), (None, None), "no file of December")
        c, rows = mass("potash", {"1220": 1_000_000}, 0, files={DECEMBER: {"foreign": {"potash": 50_000_000}}})
        self.assertEqual(B.foreign_exports(c, "potash", BASE, rows), (None, None), "the foreign total of a month is not the year's")

    def test_the_foreign_total_comes_from_the_year_to_date_of_the_file_of_december_of_the_base_year(self):
        files = {DECEMBER: {"year_foreign": {"potash": 1_000_000}, "foreign": {"potash": 500_000_000}},
                 CM.file_name("2025-12"): {"year_foreign": {"potash": 500_000_000}}}
        c, rows = mass("potash", {"1220": 99_000_000}, 0, files=files)
        self.assertEqual(B.foreign_exports(c, "potash", BASE, rows)[0]["b"], 1)

    def test_the_domestic_total_counts_every_code_of_the_bureau_the_atlas_names_or_not(self):
        named = next(r["code"] for r in CC.read() if r["iso3"])
        unnamed = next(r["code"] for r in CC.read() if not r["iso3"])
        c, rows = mass("potash", {named: 60_000_000, unnamed: 39_000_000}, 1_000_000)
        got, _ = B.foreign_exports(c, "potash", BASE, rows)
        self.assertEqual(got["d"], B.kg_value(99_000_000, B.DEC))
        self.assertNotEqual(got["d"], B.kg_value(60_000_000, B.DEC), "the codes that name no country of the atlas are in the Bureau's total")

    def test_only_the_rows_of_the_base_year_are_summed_not_the_months(self):
        c, rows = mass("potash", {"1220": 99_000_000}, 1_000_000)
        c.rows[("2025-03", "potash", "1220")] = 7_000_000
        c.rows[("2023", "potash", "1220")] = 8_000_000
        self.assertEqual(B.foreign_exports(c, "potash", BASE, rows_of(c, "potash"))[0]["d"], 99)

    def test_a_total_that_rounds_to_zero_is_not_written(self):
        c, rows = mass("potash", {"1220": 400}, 400)
        self.assertEqual(B.foreign_exports(c, "potash", BASE, rows), (None, None))

    def test_a_volume_group_is_converted_with_the_factor_of_its_own_reporter(self):
        code = sorted(MC.census_volume_codes("crude-oil"))[0]
        bpt = 4.0
        c = cache_of(vol={(str(BASE), "crude-oil", code, "1220"): 1_000_000, (str(BASE), "crude-oil", code, "9999"): 500_000}, files=december(volume={"crude-oil": 50_000}))
        rows = B.volume_rows(c, "crude-oil", bpt, ({}, None))[0]
        got, why = B.foreign_exports(c, "crude-oil", BASE, rows, bpt)
        self.assertIsNone(why)
        self.assertEqual(got, {"b": B.kg_value(int(round(50_000 * 1000 / bpt)), B.DEC), "d": B.kg_value(int(round(1_500_000 * 1000 / bpt)), B.DEC)})
        # the factor is the one the figures of the reporter use: the file's, rounded to two decimals as the pages print it
        file_factor = MC.eia_barrels_per_tonne(EIA_FILE)
        rows = B.volume_rows(c, "crude-oil", file_factor, ({}, None))[0]
        got, _ = B.foreign_exports(c, "crude-oil", BASE, rows, file_factor)
        self.assertEqual(got["b"], B.kg_value(int(round(50_000 * 1000 / round(file_factor, 2))), B.DEC))
        self.assertEqual(got["d"], B.kg_value(sum(kg for _, _, kg in rows), B.DEC))

    def test_a_volume_group_without_the_factor_has_no_field(self):
        code = sorted(MC.census_volume_codes("crude-oil"))[0]
        c = cache_of(vol={(str(BASE), "crude-oil", code, "1220"): 1_000_000}, files=december(volume={"crude-oil": 50_000}))
        self.assertEqual(B.foreign_exports(c, "crude-oil", BASE, [], None), (None, None))

    def test_a_group_converted_with_vessel_rows_has_the_field_with_its_one_code_at_the_density_of_the_year(self):
        g = next(g for g, v in MC.VOLUME_GROUPS.items() if v["factor"] == "vessel" and len(MC.census_volume_codes(g)) == 1)
        code = sorted(MC.census_volume_codes(g))[0]
        density = {g: {code: {"kg": 450, "qty": 1000, "rows": MC.MIN_VESSEL_ROWS}}}
        c = cache_of(vol={(str(BASE), g, code, "1220"): 1_000_000}, files=december(volume={g: 100_000}, density=density))
        rows = B.volume_rows(c, g, None, ({}, None))[0]
        got, why = B.foreign_exports(c, g, BASE, rows)
        self.assertIsNone(why)
        self.assertEqual(got, {"b": B.kg_value(45_000, B.DEC), "d": B.kg_value(450_000, B.DEC)})
        # no density for the year: no field
        c = cache_of(vol={(str(BASE), g, code, "1220"): 1_000_000}, files=december(volume={g: 100_000}))
        self.assertEqual(B.foreign_exports(c, g, BASE, []), (None, None))

    def test_a_group_of_several_codes_converted_with_vessel_rows_has_no_field_and_the_run_says_why(self):
        g = next(g for g, v in MC.VOLUME_GROUPS.items() if v["factor"] == "vessel" and len(MC.census_volume_codes(g)) > 1)
        codes = sorted(MC.census_volume_codes(g))
        c = cache_of(vol={(str(BASE), g, codes[0], "1220"): 1_000_000}, files=december(volume={g: 100_000}))
        got, why = B.foreign_exports(c, g, BASE, [])
        self.assertIsNone(got)
        self.assertIn(g, why)
        self.assertIn(f"{len(codes)} codes", why)
        # under the share nothing needs to be said
        c = cache_of(vol={(str(BASE), g, codes[0], "1220"): 1_000_000}, files=december(volume={g: 1_000}))
        self.assertEqual(B.foreign_exports(c, g, BASE, []), (None, None))


@unittest.skipUnless(HAS_CACHE, "the cache of the Census files is not in this tree")
class TheFieldInTheFiles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="census-foreign-")
        build_tree(cls.tmp)
        cls.meta_path = os.path.join(cls.tmp, "pipeline", "cache", "monthly_census_meta.json")
        os.remove(cls.meta_path)    # a link to the tracked file: the tests write their own
        cls.meta = load(os.path.join(CACHE, "monthly_census_meta.json"))
        cls.baseline = cls.build()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    @classmethod
    def build(cls, mutate=None):
        meta = json.loads(json.dumps(cls.meta))
        if mutate:
            mutate(meta)
        with open(cls.meta_path, "w", encoding="utf-8") as f:
            json.dump(meta, f, indent=1, sort_keys=True)
        return B.build(cls.tmp)

    @staticmethod
    def exporter(built, g):
        doc = json.loads(built["files"][f"{g}.json"])
        return doc, next((r for r in doc["reporters"] if r["r"] == MC.US and r["f"] == "X"), None)

    def carriers(self, built):
        out = {}
        for name, text in built["files"].items():
            if name != "index.json":
                doc, rep = self.exporter(built, name[:-5])
                if rep and "foreign" in rep:
                    out[doc["group"]] = rep["foreign"]
        return out

    def test_the_tracked_state_has_the_field_on_exporters_only(self):
        for name, text in self.baseline["files"].items():
            if name == "index.json":
                continue
            for r in json.loads(text)["reporters"]:
                if "foreign" in r:
                    self.assertEqual((r["r"], r["f"], r["s"]), (MC.US, "X", B.CENSUS_SOURCE_ID), name)

    def test_the_importer_never_has_the_field_whatever_its_file_holds(self):
        # every file, the files of the exports too, holds a large total of foreign goods for every group: a group that the atlas has on both flows
        # then has the field on its exporter and never on its importer
        def give_every_file_totals(meta):
            for info in meta["files"].values():
                info["year_foreign"] = {g: 10 ** 12 for g in MC.CODES["census"]}
                info["foreign"] = dict(info["year_foreign"])
        built = self.build(give_every_file_totals)
        both = 0
        for name, text in built["files"].items():
            if name != "index.json":
                flows = {r["f"]: r for r in json.loads(text)["reporters"] if r["r"] == MC.US}
                if "M" in flows:
                    self.assertNotIn("foreign", flows["M"], name)
                    both += "X" in flows and "foreign" in flows["X"]
        if not both:
            self.skipTest("no group of this cache has the United States on both flows: the importer cannot be compared with the exporter")

    def test_a_reason_for_leaving_the_field_out_is_among_the_notes_of_the_build(self):
        line = "a made-up reason for leaving the field out of a group"
        real = B.foreign_exports
        B.foreign_exports = lambda *a, **k: (None, line)
        try:
            built = self.build()
        finally:
            B.foreign_exports = real
        self.assertIn(line, built["notes"])
        self.assertEqual(self.carriers(built), {}, "no reporter carries the field when the build leaves it out of every group")

    def test_the_script_prints_the_notes_of_the_build(self):
        line = "a made-up reason for leaving the field out of a group"
        result = dict(self.baseline, notes=[line])
        real = B.build
        B.build = lambda root: result
        said = io.StringIO()
        try:
            with contextlib.redirect_stdout(said):
                B.main(["--root", self.tmp, "--check"])
        finally:
            B.build = real
        self.assertIn(line, said.getvalue().splitlines())

    def test_the_field_follows_the_meta_of_the_file_of_december_of_the_base_year(self):
        carriers = self.carriers(self.baseline)
        self.assertEqual(carriers, self.carriers(self.build()), "a rebuild from the same files is the same")
        for g, f in carriers.items():
            base = json.loads(self.baseline["files"][f"{g}.json"])["base"]

            def make_it_small(meta, g=g, base=base):
                info = meta["files"][CM.file_name(f"{base}-12")]
                key = "year_foreign_volume" if g in MC.VOLUME_GROUPS else "year_foreign"
                info[key][g] = 1

            def take_it_away(meta, g=g, base=base):
                key = "year_foreign_volume" if g in MC.VOLUME_GROUPS else "year_foreign"
                del meta["files"][CM.file_name(f"{base}-12")][key][g]

            def double_it(meta, g=g, base=base):
                key = "year_foreign_volume" if g in MC.VOLUME_GROUPS else "year_foreign"
                meta["files"][CM.file_name(f"{base}-12")][key][g] *= 2

            self.assertNotIn(g, self.carriers(self.build(make_it_small)))
            self.assertNotIn(g, self.carriers(self.build(take_it_away)))
            doubled = self.carriers(self.build(double_it))[g]
            self.assertAlmostEqual(doubled["b"], 2 * f["b"], delta=0.0011)
            self.assertEqual(doubled["d"], f["d"])

    def test_the_field_changes_nothing_else_in_any_file(self):
        def nothing_has_the_field(meta):
            for info in meta["files"].values():
                info.pop("year_foreign", None)
                info.pop("year_foreign_volume", None)
        bare = self.build(nothing_has_the_field)
        self.assertEqual(self.carriers(bare), {})
        for name, text in self.baseline["files"].items():
            doc = json.loads(text)
            for r in doc.get("reporters", []):
                r.pop("foreign", None)
            self.assertEqual(doc, json.loads(bare["files"][name]), name)
        self.assertEqual(self.baseline["checks"], bare["checks"])


@unittest.skipUnless(HAS_CACHE, "the cache of the Census files is not in this tree")
class TheFieldInThePublishedFiles(unittest.TestCase):
    """The expected field of every reporter of the United States' exports, derived from the tracked cache and meta with the test's own code."""

    @classmethod
    def setUpClass(cls):
        cls.cache = CM.read_cache()
        cls.bpt = MC.eia_barrels_per_tonne()

    def expected(self, g, base):
        info = self.cache.meta["files"].get(CM.file_name(f"{base}-12"), {})
        if g in MC.VOLUME_GROUPS:
            q = (info.get("year_foreign_volume") or {}).get(g)
            codes = sorted(MC.census_volume_codes(g))
            if MC.VOLUME_GROUPS[g]["factor"] == "eia":
                w = 1000.0 / round(self.bpt, 2)
            else:
                e = (info.get("year_density") or {}).get(g, {}).get(codes[0]) if len(codes) == 1 else None
                w = e["kg"] / e["qty"] if e and e["rows"] >= MC.MIN_VESSEL_ROWS and e["qty"] > 0 else None
            if not q or w is None:
                return None
            b_kg = int(round(q * w))
            d_kg = sum(int(round(v * w)) for (m, grp, _, _), v in self.cache.vol.items() if grp == g and m == str(base))
        else:
            b_kg = (info.get("year_foreign") or {}).get(g)
            if not b_kg:
                return None
            d_kg = sum(kg for (m, grp, _), kg in self.cache.rows.items() if grp == g and m == str(base))
        b, d = B.kg_value(b_kg, 3), B.kg_value(d_kg, 3)
        return {"b": b, "d": d} if b > 0 and d > 0 and b / (b + d) >= 0.01 else None

    def test_every_reporter_of_the_exports_carries_the_field_that_the_cache_and_its_meta_give_and_no_other_does(self):
        seen = 0
        for name in sorted(os.listdir(OUT)):
            if name == "index.json":
                continue
            doc = load(os.path.join(OUT, name))
            for r in doc["reporters"]:
                if r["r"] == MC.US and r["f"] == "X":
                    seen += 1
                    self.assertEqual(r.get("foreign"), self.expected(doc["group"], doc["base"]), name)
                else:
                    self.assertNotIn("foreign", r, name)
        self.assertTrue(seen)

    def test_the_share_the_builder_and_the_document_state_is_one_per_cent_of_the_two_together(self):
        self.assertEqual(B.FOREIGN_SHARE, 0.01)
        for name in sorted(os.listdir(OUT)):
            if name != "index.json":
                for r in load(os.path.join(OUT, name))["reporters"]:
                    if "foreign" in r:
                        self.assertGreaterEqual(r["foreign"]["b"] / (r["foreign"]["b"] + r["foreign"]["d"]), B.FOREIGN_SHARE, name)


class TheFactorOfCrudeOilAsTheReporterNamesIt(unittest.TestCase):
    def test_the_words_are_built_from_the_fields_of_the_factor_file(self):
        f = load(EIA_FILE)
        years = MC.eia_factor_years(EIA_FILE)
        self.assertEqual(years, tuple(f["years"]))
        how = B.eia_how(round(f["barrels_per_tonne"], 2), years)
        self.assertEqual(how, f"{round(f['barrels_per_tonne'], 2):.2f} barrels per tonne, the median ratio of the EIA's two series of the United States' crude oil production, "
                              f"in barrels and in tonnes, {f['years'][0]} to {f['years'][1]}")

    def test_another_file_gives_other_words(self):
        with tempfile.TemporaryDirectory(prefix="census-foreign-eia-") as tmp:
            path = os.path.join(tmp, "factor.json")
            with open(path, "w", encoding="utf-8") as fh:
                json.dump({"barrels_per_tonne": 6.5432, "years": [1990, 2001]}, fh)
            years = MC.eia_factor_years(path)
            self.assertEqual(years, (1990, 2001))
            self.assertEqual(B.eia_how(round(MC.eia_barrels_per_tonne(path), 2), years),
                             "6.54 barrels per tonne, the median ratio of the EIA's two series of the United States' crude oil production, in barrels and in tonnes, 1990 to 2001")
            for bad in ({"barrels_per_tonne": 6.5}, {"years": [1990]}, {"years": ["1990", "2001"]}, {"years": [True, False]}, {"years": 1990}):
                with open(path, "w", encoding="utf-8") as fh:
                    json.dump(bad, fh)
                self.assertIsNone(MC.eia_factor_years(path), bad)
        self.assertIsNone(MC.eia_factor_years(os.path.join(ROOT, "pipeline", "cache", "no-such-file.json")))

    def test_without_years_the_words_stop_at_the_two_series(self):
        how = B.eia_how(7.33, None)
        self.assertTrue(how.endswith("in barrels and in tonnes"))
        self.assertNotRegex(how, r"\d{4}")

    def test_the_reporter_carries_the_words_and_the_volume_rows_follow_the_years_given(self):
        code = sorted(MC.census_volume_codes("crude-oil"))[0]
        c = cache_of(vol={("2025-01", "crude-oil", code, "1220"): 1000})
        _, _, how = B.volume_rows(c, "crude-oil", 7.332906965143472, ({}, None), (1980, 1999))
        self.assertEqual(how, B.eia_how(7.33, (1980, 1999)))
        _, _, how = B.volume_rows(c, "crude-oil", 4.0, ({}, None), (1990, 2001))
        self.assertIn("4.00 barrels per tonne", how)
        self.assertIn("1990 to 2001", how)

    def test_the_words_are_in_no_place_as_a_typed_figure_or_year(self):
        for path in (os.path.join(ROOT, "pipeline", "freight", "build_lanes_monthly.py"), os.path.join(ROOT, "pipeline", "trade", "monthly_codes.py")):
            code = [l for l in slurp(path).splitlines() if not l.lstrip().startswith("#")]
            body = "\n".join(code)
            self.assertNotRegex(body, r"7\.33|7\.3\d|\b1980\b|\b1999\b", os.path.basename(path))

    @unittest.skipUnless(HAS_CACHE, "the cache of the Census files is not in this tree")
    def test_the_published_reporter_says_it_in_those_words(self):
        f = load(EIA_FILE)
        want = B.eia_how(round(f["barrels_per_tonne"], 2), tuple(f["years"]))
        got = [r for r in load(os.path.join(OUT, "crude-oil.json"))["reporters"] if r["r"] == MC.US and r["f"] == "X"]
        self.assertEqual([r["how"] for r in got], [want])
        part = json.loads(slurp(os.path.join(CACHE, "monthly_trade_checks.json")))["census"]["volume"]
        self.assertEqual(part["crude-oil"]["how"], want)


METHODOLOGY = slurp(os.path.join(ROOT, "METHODOLOGY.md"))


def between(text, start, end):
    """The text from the first ``start`` to the next ``end`` after it (never a fixed number of characters)."""
    i = text.index(start)
    return text[i:text.index(end, i + len(start))]


class TheDocumentsSayWhatTheFilesHold(unittest.TestCase):
    def test_the_paragraph_of_the_foreign_exports_says_the_field_and_no_longer_says_the_page_cannot_see_them(self):
        p = between(METHODOLOGY, "**Domestic and foreign exports.**", "**Units of the Bureau's files.**")
        self.assertNotIn("are in no file that the page reads", p)
        self.assertNotIn("publishes the domestic exports only", p)
        self.assertIn("The series of the atlas are the domestic exports only", p)
        self.assertIn("the share of the Bureau's exports of the group that `FOREIGN_SHARE` in `pipeline/freight/build_lanes_monthly.py` names (an assumption of the atlas)", p)
        self.assertNotRegex(p, r"\d\s*%", "the subsection of the documents types no share: the value is the constant's")
        for word in ("`foreign`", "`year_foreign`", "`PAIR_KT`", "no comparison sentence"):
            self.assertIn(word, p)
        self.assertIn(f"`PAIR_KT`", p)

    def test_the_lead_of_crude_oil_says_what_the_factor_is_and_states_one_measurement_that_holds_together(self):
        f = load(EIA_FILE)
        lead = between(METHODOLOGY, "**Crude oil** is converted", "**Liquefied natural gas")
        self.assertIn(f"over {f['years'][0]} to {f['years'][1]}", lead)
        self.assertIn("not the crude oil that it exports today", lead)
        self.assertIn("does not use them for crude oil", lead)
        self.assertIn("one crude oil density", lead)
        m = re.search(r"the Bureau's file for September 2026 \(`(EXDB2609\.ZIP)`\): (\d+) domestic export records of crude oil were wholly by vessel, holding "
                      r"(\d+\.\d) % of the ([\d,]+) barrels of the month and weighing ([\d,]+) thousand tonnes over ([\d,]+) barrels, which is (\d+\.\d\d) barrels per tonne; "
                      r"the atlas's (\d+\.\d\d) puts the month's estimate (\d+\.\d) % above", lead)
        self.assertTrue(m, "the measurement is stated with its file, its rows, its share, its weight and its two factors")
        number = lambda s: int(s.replace(",", ""))  # noqa: E731
        share, month_bbl, kt, vessel_bbl = float(m.group(3)), number(m.group(4)), number(m.group(5)), number(m.group(6))
        vessel_factor, atlas_factor, pct = float(m.group(7)), float(m.group(8)), float(m.group(9))
        self.assertEqual(atlas_factor, round(f["barrels_per_tonne"], 2), "the factor is the file's, to two decimals")
        self.assertEqual(share, round(100 * vessel_bbl / month_bbl, 1))
        self.assertEqual(vessel_factor, round(vessel_bbl / (kt * 1000), 2), "the barrels per tonne follow from the barrels and the tonnes written beside them")
        self.assertEqual(pct, round(100 * (vessel_factor / atlas_factor - 1), 1), "the percentage follows from the two factors")

    def test_the_registry_and_its_mirror_say_that_the_page_says_the_total_of_the_re_exports(self):
        mine = {e["id"]: e for e in load(os.path.join(ROOT, "pipeline", "freight", "sources_monthly_trade.json"))}["census-trade-monthly"]
        published = {e["id"]: e for e in load(os.path.join(ROOT, "data", "sources.json"))}["census-trade-monthly"]
        self.assertEqual(mine["use"], published["use"])
        use = mine["use"]
        self.assertIn("not the re-exports of goods of foreign origin", use)
        self.assertIn(f"at least {int(B.FOREIGN_SHARE * 100)} % of the Bureau's exports of a group", use)

    def test_the_guide_to_updating_names_the_field_and_its_share(self):
        text = slurp(os.path.join(ROOT, "docs", "UPDATING.md"))
        bullet = between(text, "- **Domestic exports only.**", "\n- **")
        self.assertIn("`FOREIGN_SHARE`", bullet)
        self.assertIn(f"at least {int(B.FOREIGN_SHARE * 100)} % of the Bureau's exports of the base year", bullet)
        self.assertIn("`foreign`", bullet)


if __name__ == "__main__":
    unittest.main()
