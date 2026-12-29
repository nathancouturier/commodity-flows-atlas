"""pipeline/common/constants.py: every physical or conventional constant of the builders has its page and its date, and no builder types one.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_constants.py"
"""
import calendar
import io
import json
import os
import re
import sys
import tokenize
import unittest
from datetime import date

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "pipeline"))

from common import constants as CN  # noqa: E402

INTL = os.path.join(ROOT, "raw", "eia", "INTL.txt")


def builders():
    """Every Python file of pipeline/ that is not a test and not the constants module."""
    for base, dirs, files in os.walk(os.path.join(ROOT, "pipeline")):
        dirs[:] = [d for d in dirs if d not in ("tests", "__pycache__", "cache")]
        for f in files:
            p = os.path.join(base, f)
            if f.endswith(".py") and p != os.path.join(ROOT, "pipeline", "common", "constants.py"):
                yield p


def numbers(path):
    """[(line, text)] of the numeric literals of a file's code (not its comments or strings)."""
    with open(path, encoding="utf-8") as f:
        src = f.read()
    return [(t.start[0], t.string) for t in tokenize.generate_tokens(io.StringIO(src).readline) if t.type == tokenize.NUMBER]


class Entries(unittest.TestCase):
    def test_every_entry_has_a_page_a_date_and_a_quote(self):
        entries = {**CN.CONSTANTS, **CN.EIA_RATIOS}
        self.assertGreaterEqual(len(entries), 20)
        for k, e in entries.items():
            self.assertRegex(e["url"], r"^https://", k)
            self.assertTrue(re.fullmatch(r"\d{4}-\d{2}-\d{2}", e["read"]), k)
            self.assertLessEqual(date.fromisoformat(e["read"]), date.today(), k)
            self.assertIsNotNone(e["value"], k)
            self.assertTrue(e.get("quote") or e.get("what"), k)
            for u in e.get("also", []):
                self.assertRegex(u, r"^https://", k)
        self.assertRegex(CN.ATOMIC_WEIGHT_PAGE["url"], r"^https://")

    def test_the_constants_the_brief_names_are_there(self):
        for k in ("US_GALLONS_PER_BARREL", "KG_PER_LB", "LB_PER_SHORT_TON", "GRAINS_PER_TROY_OZ", "BCF_PER_MT_LNG"):
            self.assertIn(k, CN.CONSTANTS)
        for el in ("U", "O", "Li", "C", "K", "Cl", "N", "H"):
            self.assertIn("ATOMIC_WEIGHT_" + el.upper(), CN.CONSTANTS)
        self.assertEqual(sorted(CN.EIA_RATIOS), ["BARRELS_PER_TONNE_CRUDE", "BARRELS_PER_TONNE_LPG"])

    def test_the_derived_values_are_the_ones_the_builders_used_before(self):
        self.assertEqual(CN.TONNES_PER_SHORT_TON, 0.90718474)
        self.assertEqual(CN.GRAMS_PER_TROY_OZ, 31.1034768)
        self.assertEqual(CN.MT_PER_1000_COTTON_BALES, 0.00021772434)
        self.assertEqual(CN.MT_PER_1000_COFFEE_BAGS, 0.00006)
        self.assertEqual(CN.KT_PER_1000_COFFEE_BAGS, 0.06)
        self.assertAlmostEqual(CN.KT_PER_1000_COTTON_BALES, 480 * 0.45359237 / 1000)
        self.assertEqual(CN.ATOMIC_WEIGHT["U"], 238.03)  # CIAAW abridged 2024
        self.assertEqual(CN.ATOMIC_WEIGHT["K"], 39.098)
        self.assertEqual(CN.ATOMIC_WEIGHT["Cl"], 35.45)


@unittest.skipUnless(os.path.exists(INTL), "raw/eia/INTL.txt is not on this machine")
class EiaRatios(unittest.TestCase):
    """The two ratios are read in EIA's own data: the value of the module is the one the file gives."""

    @staticmethod
    def read(prefix):
        pat = re.compile(rf'^\{{"series_id":"INTL\.{prefix}-USA-(TBPD|MT)\.A"')
        out = {}
        with open(INTL, encoding="utf-8") as f:
            for line in f:
                m = pat.match(line)
                if m:
                    out[m.group(1)] = {int(y): v for y, v in json.loads(line)["data"] if isinstance(v, (int, float))}
        return out

    def ratio(self, prefix, years):
        s = self.read(prefix)
        r = sorted(s["TBPD"][y] * (366 if calendar.isleap(y) else 365) / s["MT"][y] for y in years if y in s["TBPD"] and s["MT"].get(y))
        return r[len(r) // 2]

    def test_crude_oil_7_33(self):
        self.assertAlmostEqual(self.ratio("57-1", range(1980, 2000)), CN.EIA_RATIOS["BARRELS_PER_TONNE_CRUDE"]["value"], places=2)

    def test_lpg_11_6(self):
        self.assertAlmostEqual(self.ratio("67-2", range(1980, 2020)), CN.EIA_RATIOS["BARRELS_PER_TONNE_LPG"]["value"], places=2)

    def test_the_builders_read_the_same_ratio(self):
        sys.path.insert(0, os.path.join(ROOT, "pipeline", "trade"))
        import checks as K

        eia = K.eia_series([("57-1", "TBPD"), ("57-1", "MT")])
        self.assertAlmostEqual(K.barrels_per_tonne(eia), CN.EIA_RATIOS["BARRELS_PER_TONNE_CRUDE"]["value"], places=2)


class NoBuilderTypesAConstant(unittest.TestCase):
    def banned(self):
        v = [CN.KG_PER_LB, CN.GRAMS_PER_TROY_OZ, CN.TONNES_PER_SHORT_TON, CN.BCF_PER_MT_LNG, CN.FOOT_M, CN.KM_PER_NAUTICAL_MILE, CN.EARTH_RADIUS_KM,
             CN.GRAIN_G, CN.MT_PER_1000_COTTON_BALES, CN.MT_PER_1000_COFFEE_BAGS, *CN.ATOMIC_WEIGHT.values(),
             CN.BTU_IT_J, CN.J_PER_KWH, *CN.BUSHEL_KG.values(),  # the units of the price drawer; the bushel weights 60, 56 and 48 are not numbers to ban (below)
             39.0983, 35.453,  # the atomic weights of potassium and chlorine as the builders typed them before the page was read
             CN.EIA_RATIOS["BARRELS_PER_TONNE_CRUDE"]["value"], CN.EIA_RATIOS["BARRELS_PER_TONNE_LPG"]["value"]]
        return {float(x) for x in v}

    def test_no_numeric_literal_of_a_constant_in_a_builder(self):
        banned, found = self.banned(), []
        for p in builders():
            for line, text in numbers(p):
                try:
                    x = float(text.replace("_", ""))
                except ValueError:
                    continue
                if x in banned:
                    found.append(f"{os.path.relpath(p, ROOT)}:{line}: {text}")
        self.assertEqual(found, [])

    def test_the_42_gallons_are_not_typed_next_to_a_barrel(self):
        found = []
        for p in builders():
            with open(p, encoding="utf-8") as f:
                lines = f.read().splitlines()
            for line, text in numbers(p):
                if text in ("42", "42.0") and re.search(r"gallon|barrel|bbl", lines[line - 1], re.I):
                    found.append(f"{os.path.relpath(p, ROOT)}:{line}")
        self.assertEqual(found, [])

    def test_the_bushel_weights_are_not_typed_next_to_a_bushel(self):
        # 60, 56 and 48 occur many times in the builders (seconds, minutes, bags): only a line that names a bushel is looked at
        found = []
        for p in builders():
            with open(p, encoding="utf-8") as f:
                lines = f.read().splitlines()
            for line, text in numbers(p):
                if text in ("60", "56", "48", "60.0", "56.0", "48.0") and re.search(r"bushel|\bbu\b", lines[line - 1], re.I):
                    found.append(f"{os.path.relpath(p, ROOT)}:{line}")
        self.assertEqual(found, [])

    def test_the_builders_import_the_module(self):
        for rel in ("commodities/build_commodities.py", "trade/checks.py", "trade/caveats.py", "freight/build_lanes.py", "freight/ports.py"):
            with open(os.path.join(ROOT, "pipeline", rel), encoding="utf-8") as f:
                self.assertIn("from common import constants as CN", f.read(), rel)

    def test_the_figures_that_reproduce_from_the_constants_are_unchanged(self):
        sys.path.insert(0, os.path.join(ROOT, "pipeline", "commodities"))
        import build_commodities as B

        self.assertEqual(B.U3O8_PER_U, 1.1792)  # 1.1792 t of U3O8 per tonne of uranium, printed on the uranium page
        self.assertEqual(B.LB_U3O8_PER_TU, 2600)
        self.assertEqual(B.LCE_PER_LI, 5.323)
        self.assertEqual(B.BCM_PER_MT_LNG, 1.36)
        self.assertEqual(B.psd_units()["Cotton"][1] if hasattr(B, "psd_units") else B.Psd.UNITS["Cotton"][1], 0.00021772434)


FIXTURE = os.path.join(ROOT, "pipeline", "tests", "fixtures", "unit_factors_quotations.json")


class UnitFactors(unittest.TestCase):
    """The factors of the price drawer's units: each is a definition, a convention of a page or a ratio of EIA, each with the sentences of its page."""

    @classmethod
    def setUpClass(cls):
        with open(FIXTURE, encoding="utf-8") as f:
            cls.fixture = json.load(f)

    @staticmethod
    def flat(x):
        if isinstance(x, dict):
            return " ".join(UnitFactors.flat(v) for v in x.values())
        if isinstance(x, list):
            return " ".join(UnitFactors.flat(v) for v in x)
        return re.sub(r"\s+", " ", str(x))

    def test_the_fixture_says_what_it_is_and_every_page_has_an_address_and_a_date(self):
        self.assertIn("Quotations", self.fixture["about"])
        for name, page in self.fixture["pages"].items():
            self.assertRegex(page["url"], r"^https://", name)
            self.assertTrue(re.fullmatch(r"\d{4}-\d{2}-\d{2}", page["read"]), name)
            self.assertLessEqual(date.fromisoformat(page["read"]), date.today(), name)

    def test_every_sentence_an_entry_quotes_is_a_sentence_of_its_page(self):
        for key, paths in self.fixture["entries"].items():
            entry = CN.CONSTANTS[key]
            text = " ".join(self.flat(self.pick(p)) for p in paths)
            quoted = re.findall(r'"([^"]+)"', entry["quote"])
            self.assertTrue(quoted, key)
            for fragment in quoted:
                self.assertIn(re.sub(r"\s+", " ", fragment), text, f"{key}: {fragment}")

    def pick(self, path):
        page, _, rest = path.partition(".")
        x = self.fixture["pages"][page]
        for part in rest.split("."):
            x = x[part]
        return x

    def test_the_value_of_each_entry_is_the_number_its_page_prints(self):
        # NIST prints a number and a power of ten: 1.0 E+03 kg in a metric ton, 1.055 056 E+03 J in a Btu IT, 3.6 E+06 J in a kilowatt hour
        for key, row in (("KG_PER_TONNE", "metric_ton"), ("BTU_IT_J", "btu_it"), ("J_PER_KWH", "kilowatt_hour")):
            r = self.fixture["pages"]["nist_b8"]["rows"][row]
            printed = float(r["multiply_by"].replace(" ", "")) * 10 ** int(r["power"][1:])
            self.assertAlmostEqual(CN.CONSTANTS[key]["value"] / printed, 1, places=12, msg=key)
            self.assertEqual(CN.CONSTANTS[key]["read"], self.fixture["pages"]["nist_b8"]["read"], key)
        # the page marks the exact factors in boldface: the metric ton and the kilowatt hour are, the Btu IT is not
        rows = self.fixture["pages"]["nist_b8"]["rows"]
        self.assertEqual((rows["metric_ton"]["boldface"], rows["kilowatt_hour"]["boldface"], rows["btu_it"]["boldface"]), (True, True, False))
        # the handbook prints the weight of each bushel in the name of the table's block, and the bushels in a metric ton
        ers = self.fixture["pages"]["ers_ah697"]["quotations"]
        for k in CN.BUSHEL_LB:
            self.assertEqual(int(re.match(r"(\d+)-pound bushel", ers[f"bushel_{k}"]).group(1)), CN.CONSTANTS[f"BUSHEL_LB_{k}"]["value"], k)
            self.assertEqual(float(re.search(r"= ([\d.]+) bushels", ers[f"bushel_{k}_per_tonne"]).group(1)), CN.ERS_BUSHELS_PER_TONNE[k], k)
            self.assertEqual(CN.CONSTANTS[f"BUSHEL_LB_{k}"]["read"], self.fixture["pages"]["ers_ah697"]["read"], k)
        # the pound: Wikipedia's article on the agreement of 1959 prints the eight digits, and says that the pound is exactly that; NIST's row prints
        # seven (4.535 924 E-01, not in boldface), which is the same value rounded
        pound = self.fixture["pages"]["wikipedia_pound"]
        self.assertEqual(CN.CONSTANTS["KG_PER_LB"]["url"], pound["url"])
        self.assertIn(f"the international pound equals {CN.KG_PER_LB} kilograms", pound["quotations"]["equals"])
        self.assertIn(f"the avoirdupois pound as exactly {CN.KG_PER_LB} kilograms", pound["quotations"]["agreement"])
        self.assertIn("signed on 1 July 1959", pound["quotations"]["agreement"])
        r = self.fixture["pages"]["nist_b8"]["rows"]["pound"]
        self.assertAlmostEqual(float(r["multiply_by"].replace(" ", "")) * 10 ** int(r["power"][1:]), round(CN.KG_PER_LB, 7), places=12)
        self.assertFalse(r["boldface"])
        self.assertIn(f"{r['multiply_by']} {r['power']} kg (seven digits)", CN.CONSTANTS["KG_PER_LB"]["quote"])
        # the short ton: NIST's row names its 2,000 pounds and prints its kilograms to seven digits (907.1847, the pounds times the pound, rounded);
        # Wikipedia's article says that it is equal to 2,000 pounds
        r = self.fixture["pages"]["nist_b8"]["rows"]["short_ton"]
        self.assertEqual(r["from"], f"ton, short ({CN.LB_PER_SHORT_TON} lb)")
        self.assertAlmostEqual(float(r["multiply_by"].replace(" ", "")) * 10 ** int(r["power"][1:]), round(CN.LB_PER_SHORT_TON * CN.KG_PER_LB, 4), places=9)
        self.assertFalse(r["boldface"])
        self.assertIn(f'"{r["from"]}" = {r["multiply_by"]} {r["power"]} kg', CN.CONSTANTS["LB_PER_SHORT_TON"]["quote"])
        short = self.fixture["pages"]["wikipedia_short_ton"]
        self.assertEqual(CN.CONSTANTS["LB_PER_SHORT_TON"]["url"], short["url"])
        self.assertIn(f"is a measurement unit equal to {CN.LB_PER_SHORT_TON:,} pounds", short["quotations"]["equal"])
        # the troy ounce: Wikipedia's article prints its grams to the nine digits that the Options window shows, and the grain and the 480 grains that
        # give them (480 x 0.06479891 = 31.1034768)
        troy = self.fixture["pages"]["wikipedia_troy"]
        self.assertEqual(CN.CONSTANTS["GRAINS_PER_TROY_OZ"]["url"], troy["url"])
        self.assertIn(f"it equals {CN.GRAMS_PER_TROY_OZ} grams", troy["quotations"]["equals"])
        self.assertIn(f"a grain of {CN.GRAIN_G} gram (exact, by definition), with {CN.CONSTANTS['GRAINS_PER_TROY_OZ']['value']} grains to a troy ounce",
                      troy["quotations"]["grains"])
        self.assertEqual(CN.GRAMS_PER_TROY_OZ, round(CN.CONSTANTS["GRAINS_PER_TROY_OZ"]["value"] * CN.GRAIN_G, 7))
        # Wikipedia's article gives the same weights for the grains it names (it names no sorghum)
        wp = self.fixture["pages"]["wikipedia_bushel"]["quotations"]
        for word, k in (("wheat", 60), ("soybeans", 60), ("maize", 56), ("barley", 48)):
            self.assertEqual(int(re.search(r": (\d+) lb", wp[word]).group(1)), k, word)

    def test_the_derived_bushels_per_tonne_reproduce_the_digits_the_handbook_prints(self):
        # 1000 / (60 x 0.45359237) = 36.743710 -> 36.7437; 1000 / (56 x 0.45359237) = 39.368261 -> 39.368 (the handbook prints three decimals there);
        # 1000 / (48 x 0.45359237) = 45.929638 -> 45.9296
        for k, lb in CN.BUSHEL_LB.items():
            printed = CN.ERS_BUSHELS_PER_TONNE[k]
            decimals = len(repr(printed).split(".")[1])
            self.assertEqual(round(CN.KG_PER_TONNE / (lb * CN.KG_PER_LB), decimals), printed, k)
        # and the kilograms of a bushel are the pound times the weight: 60 x 0.45359237 = 27.2155422; 56 x ... = 25.40117272; 48 x ... = 21.77243376
        for k, lb in CN.BUSHEL_LB.items():
            self.assertAlmostEqual(CN.BUSHEL_KG[k], lb * CN.KG_PER_LB, places=8)

    def test_eia_3412_btu_per_kwh_agrees_with_the_nist_values(self):
        # NIST: 3.6e6 J per kWh over 1,055.056 J per Btu = 3,412.141 Btu per kWh; EIA prints 3,412: 3412.141 / 3412 = 1.0000414, within 0.01%
        eia = int(re.search(r"=([\d,]+) Btu", self.pick("eia_units.quotations.kilowatthour")).group(1).replace(",", ""))
        btu_per_kwh = CN.J_PER_KWH / CN.BTU_IT_J
        self.assertLess(abs(btu_per_kwh / eia - 1), 1e-4)
        self.assertAlmostEqual(CN.MMBTU_PER_MWH, btu_per_kwh / 1000, places=9)  # a megawatt hour is 1,000 kWh, and a million Btu is 1,000,000 Btu

    def test_the_new_entries_carry_their_own_pages_and_none_says_public_domain(self):
        for key in self.fixture["entries"]:
            e = CN.CONSTANTS[key]
            self.assertRegex(e["url"], r"^https://", key)
            self.assertNotRegex(json.dumps(e).lower(), r"public domain", key)
        self.assertNotRegex(json.dumps(self.fixture).lower().replace("public information", ""), r"public domain")


if __name__ == "__main__":
    unittest.main()
