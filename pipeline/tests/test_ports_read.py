"""Tests of the month the port pages were read (PORTS_READ of pipeline/freight/ports.py), which the header of every lane file
carries as `portsRead` and which the lane page and the Route finder print once as "Port pages read in November 2026".

What the test proves, and what it does not. The three modules that hold the gateway rows state, each in its own text, when their
pages were read ("Each page was read on 22 November 2026", "read in November 2026"). The test compares the constant with what
those statements say. It proves the statement of the modules; it does not prove the date of each row, and a row whose page was
read at another date would have to carry its own date (none does today).

The lane files are tracked: the test reads no raw/ file and no saved page.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_ports_read.py"
"""
import glob
import json
import os
import re
import sys
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FREIGHT = os.path.join(ROOT, "pipeline", "freight")
sys.path.insert(0, FREIGHT)

import ports  # noqa: E402

MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
SHAPE = re.compile(r"^(\d{4})-(0[1-9]|1[0-2])$")


def month_year(value):
    """"2026-11" -> "November 2026"."""
    m = SHAPE.match(value)
    return f"{MONTHS[int(m.group(2)) - 1]} {m.group(1)}"


def text_of(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


class TheConstant(unittest.TestCase):
    def test_it_is_a_year_and_a_month(self):
        self.assertRegex(ports.PORTS_READ, SHAPE)

    def test_each_gateway_module_states_the_month_and_year_of_the_constant(self):
        said = month_year(ports.PORTS_READ)
        for name in ports.MODULES:
            text = text_of(f"pipeline/freight/gateways/{name}.py")
            # "read on 22 November 2026", "read in November 2026": the verb "read", never a date of the page
            self.assertRegex(text, rf"\bread (?:on \d{{1,2}} |in ){said}\b", f"{name}.py does not state that its pages were read in {said}")

    def test_the_modules_are_the_three_that_the_loader_merges(self):
        self.assertEqual(sorted(ports.MODULES), ["coasts", "energy", "food"])
        for name in ports.MODULES:
            self.assertTrue(os.path.exists(os.path.join(FREIGHT, "gateways", f"{name}.py")))

    def test_the_builder_writes_it_into_the_header_of_the_lane_file(self):
        self.assertIn('"portsRead": P.PORTS_READ', text_of("pipeline/freight/build_lanes.py"))


class TheLaneFiles(unittest.TestCase):
    def test_every_lane_file_has_the_constant(self):
        files = sorted(glob.glob(os.path.join(ROOT, "data", "freight", "lanes", "*.json")))
        self.assertTrue(files)
        wrong = []
        for path in files:
            with open(path, encoding="utf-8") as f:
                doc = json.load(f)
            if doc.get("portsRead") != ports.PORTS_READ:
                wrong.append((os.path.basename(path), doc.get("portsRead")))
        self.assertEqual(wrong, [])

    def test_the_header_key_is_the_only_new_key_of_the_header(self):
        # the other keys of the header are read by the lane page: the new one comes beside them, not instead
        with open(os.path.join(ROOT, "data", "freight", "lanes", "coal.json"), encoding="utf-8") as f:
            doc = json.load(f)
        for key in ("group", "k", "unit", "y", "s", "years", "seaborne", "world", "ports", "lanes"):
            self.assertIn(key, doc)


if __name__ == "__main__":
    unittest.main()
