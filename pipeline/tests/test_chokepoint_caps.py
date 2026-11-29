"""The "up to" figure of a chokepoint estimate that is capped at IMF PortWatch's volume never reads above the cap printed beside it.

The file stores the cap to three decimals (one under 100 Mt and above, one decimal from 10 Mt) and the note prints that stored figure to
three significant digits: two roundings, so a cap of 9.5046 Mt could be stored as 9.505 and printed "9.51" next to "9.5 Mt". The builder
brings the stored figure down by a unit of its last decimal until the note reads within the cap.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_chokepoint_caps.py"
"""
import json
import os
import re
import sys
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
for sub in ("trade", "freight", "commodities"):
    sys.path.insert(0, os.path.join(ROOT, "pipeline", sub))
sys.path.insert(0, os.path.join(ROOT, "pipeline"))

import build_freight as BF  # noqa: E402

CHOKEPOINTS = os.path.join(ROOT, "data", "freight", "chokepoints.json")
# "up to 9.5 Mt: capped at IMF PortWatch's estimate of the cargo of all ... ships through the passage in 2024 (9.5 Mt, IMF PortWatch ..."
CAPPED = re.compile(r"^up to ([\d,.]+ (?:Mt|kt))(?: may cross it)?: capped at IMF PortWatch's estimate .*? \(([\d,.]+ Mt), IMF PortWatch")


def capped_wheat(cap_mt):
    """chokepoint_shares of one dry group at the Bosphorus whose "up to" figure is cut at ``cap_mt`` (no other group takes a share of it);
    returns its estimate."""
    def row(o, d, t, via=(), alt=()):
        return {"m": 0, "t": t, "via": set(via), "alt": set(alt), "o": o, "d": d, "load": 0}
    pairs = {"wheat": {"seaborne": 5000.0, "rows": [row("UKR", "EGY", 0.003, via=["bosphorus"]), row("RUS", "TUR", 3000.0, alt=["bosphorus"])]}}
    chk = [{"id": "bosphorus", "name": "Turkish Straits", "portwatch": True}]
    pw = {"bosphorus": {2024: {"dry": cap_mt, "tanker": 5000.0, "cargo": 5000.0}, 2023: {"dry": 1e5, "tanker": 5000.0, "cargo": 5000.0}}}
    BF.chokepoint_shares(chk, pairs, pw, {}, {}, 2024, None)
    return chk[0]["estimates"][0]


def read_within_the_cap(e):
    m = CAPPED.match(e["hi"]["n"])
    assert m, e["hi"]["n"]
    return BF.printed_mt(m.group(1)), BF.printed_mt(m.group(2))


class CapNotes(unittest.TestCase):
    def test_a_cap_that_the_second_rounding_would_lift_over_itself(self):
        e = capped_wheat(9.5046)
        self.assertEqual(e["mt"][1], 9.504)  # 9.505 would print as 9.51
        self.assertTrue(e["hi"]["n"].startswith("up to 9.5 Mt: capped at IMF PortWatch's estimate"), e["hi"]["n"])
        self.assertIn("(9.5 Mt, IMF PortWatch", e["hi"]["n"])

    def test_a_cap_above_a_thousand_tonnes_where_the_cap_keeps_its_integer_digits(self):
        # the cap prints as "1,005 Mt" (a total of 1,000 Mt or more keeps its integer digits) and the figure to three digits: 1,010
        e = capped_wheat(1005.4)
        up, cap = read_within_the_cap(e)
        self.assertEqual(cap, 1005.0)
        self.assertLessEqual(up, cap)
        self.assertLessEqual(e["mt"][1], 1005.4)

    def test_no_value_of_the_cap_reads_above_itself(self):
        n = 0
        for scale, lo, hi, step in ((1, 1.0, 10.0, 0.0017), (1, 10.0, 120.0, 0.0431), (1, 990.0, 1030.0, 0.0213)):
            v = lo
            while v < hi:
                e = capped_wheat(round(v, 4))
                if "hi" in e and "capped at" in e["hi"]["n"]:
                    up, cap = read_within_the_cap(e)
                    self.assertLessEqual(up, cap, (v, e["mt"], e["hi"]["n"][:120]))
                    self.assertLessEqual(e["mt"][1], v + (0.05 if v >= 10 else 0.0005) + 1e-9, v)  # at most the usual rounding up
                    n += 1
                v += step
        self.assertGreater(n, 1000)

    def test_a_cap_that_needs_no_correction_is_stored_as_it_was(self):
        self.assertEqual(capped_wheat(9.5041)["mt"][1], 9.504)  # prints 9.50, within the cap 9.5
        self.assertEqual(capped_wheat(60.0)["mt"][1], 60.0)
        self.assertEqual(capped_wheat(104.0)["mt"][1], 104.0)

    def test_printed_figures_are_read_back_in_mt(self):
        self.assertEqual(BF.printed_mt("9.51 Mt"), 9.51)
        self.assertEqual(BF.printed_mt("1,080 Mt"), 1080.0)
        self.assertEqual(BF.printed_mt("412.5 kt"), 0.4125)
        self.assertEqual(BF.printed_mt("under 0.1 kt"), 0.0)


@unittest.skipUnless(os.path.exists(CHOKEPOINTS), "data/freight/chokepoints.json is not in this tree")
class PublishedCapNotes(unittest.TestCase):
    def test_no_up_to_figure_of_the_published_estimates_reads_above_its_cap(self):
        with open(CHOKEPOINTS, encoding="utf-8") as f:
            catalogue = json.load(f)
        n = 0
        for c in catalogue:
            for e in c.get("estimates") or []:
                hi = e.get("hi")
                if not hi or "capped at" not in hi["n"]:
                    continue
                up, cap = read_within_the_cap(e)
                self.assertLessEqual(up, cap, (c["id"], e["p"], hi["n"][:140]))
                n += 1
        self.assertGreater(n, 10)


if __name__ == "__main__":
    unittest.main()
