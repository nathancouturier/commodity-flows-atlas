"""Tests of the month the port pages were read (PORTS_READ of pipeline/freight/ports.py), which the header of every lane file
carries as `portsRead` and which the lane page and the Route finder print once as "Port pages read in November 2026".

What the test proves, and what it does not. The three modules that hold the gateway rows state, each in its own text, when their
pages were read ("Each page was read on 22 November 2026", "read in November 2026"). The test compares the constant with what
those statements say, and fails when any module of the gateways folder states a reading month later than the constant (the constant is
typed, so a later reading cannot be forgotten). It proves the statement of the modules; it does not prove the date of each row, and a
row whose page was read at another date would have to carry its own date (none does today).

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


# every way the modules say when a page was read: "read on 22 November 2026", "read in November 2026", "pages read on 23 November 2026"
READING = re.compile(rf"\bread\b[^\n.;]{{0,40}}?\b(?:\d{{1,2}} )?({'|'.join(MONTHS)}) (\d{{4}})\b")


def readings(text):
    """The months ("YYYY-MM") in which the text of a module says that pages were read."""
    return sorted({f"{m.group(2)}-{MONTHS.index(m.group(1)) + 1:02d}" for m in READING.finditer(text)})


def module_readings():
    """module file name -> the months in which it says that pages were read, for every module of the gateways folder."""
    out = {}
    for path in sorted(glob.glob(os.path.join(FREIGHT, "gateways", "*.py"))):
        with open(path, encoding="utf-8") as f:
            out[os.path.basename(path)] = readings(f.read())
    return out


class TheConstant(unittest.TestCase):
    def test_it_is_a_year_and_a_month(self):
        self.assertRegex(ports.PORTS_READ, SHAPE)

    def test_each_gateway_module_states_the_month_and_year_of_the_constant(self):
        said = month_year(ports.PORTS_READ)
        for name in ports.MODULES:
            text = text_of(f"pipeline/freight/gateways/{name}.py")
            # "read on 22 November 2026", "read in November 2026": the verb "read", never a date of the page
            self.assertRegex(text, rf"\bread (?:on \d{{1,2}} |in ){said}\b", f"{name}.py does not state that its pages were read in {said}")

    def test_no_module_states_a_reading_month_later_than_the_constant(self):
        # the constant is typed: when pages are read again the statement of the module changes first, and this test fails until the constant and the
        # sentence that the lane pages print are decided together (a row read at another date would have to carry its own date)
        later = {name: [m for m in months if m > ports.PORTS_READ] for name, months in module_readings().items()}
        later = {name: months for name, months in later.items() if months}
        self.assertEqual(later, {}, f"a module says that pages were read after {month_year(ports.PORTS_READ)}: PORTS_READ is typed, change it with the sentence")

    def test_the_latest_reading_month_of_the_modules_is_the_constant(self):
        found = sorted({m for months in module_readings().values() for m in months})
        self.assertTrue(found)
        self.assertEqual(found[-1], ports.PORTS_READ)

    def test_the_reading_statements_are_found_in_every_form_the_modules_use(self):
        self.assertEqual(readings("Each page was read on 22 November 2026 (Wikipedia)"), ["2026-11"])
        self.assertEqual(readings("(CC BY-SA 4.0, read in November 2026; the note"), ["2026-11"])
        self.assertEqual(readings("Diario (6 February 2024, read on 23 November 2026): about"), ["2026-11"])
        self.assertEqual(readings("pages read on 3 December 2026, and the Argus page of September 2025"), ["2026-12"])
        self.assertEqual(readings("a page read on 3 January 2027 and one read in November 2026"), ["2026-11", "2027-01"])
        self.assertEqual(readings("the loadings of September 2025 on the Argus page"), [])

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
