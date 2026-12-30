"""Tests of the month the port pages were read (PORTS_READ of pipeline/freight/ports.py), which the header of every lane file
carries as `portsRead` and which the lane page and the Route finder print once as "Port pages read in November 2026".

What the test proves, and what it does not. The three modules read first (food, coasts, energy) state, each in its own text, when their
pages were read ("Each page was read on 22 November 2026", "read in November 2026"): the constant is that month. A row whose page was read
in another month carries that month itself (`read` of the row, "2026-12"), as every row of the modules written later does, and the port entry of
the lane file has it, so that the line under the ports names both months. The test proves what the modules state, not the day of each reading.

The lane files are tracked: the test reads no raw/ file and no saved page.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_ports_read.py"
"""
import glob
import importlib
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


FIRST = ("food", "coasts", "energy")  # read in November 2026: the constant
LATER = ("sourced", "port_pages", "us_districts")  # read in December 2026: every row carries the month
ARRIVALS = "us_arrivals"  # its rows are made from the customs file of the imports, which carries the month it was taken (ports.arrival_rows())


def module_rows(name):
    """Every row of a module: the countries' own (G), those of the customs districts (DISTRICTS) and those of its coast rules."""
    if name == ARRIVALS:
        return list(ports.arrival_rows().values())
    mod = importlib.import_module(f"gateways.{name}")
    rows = [r for L in getattr(mod, "G", {}).values() for r in L] + list(getattr(mod, "DISTRICTS", {}).values())
    rules = getattr(mod, "COAST_RULES", [])
    rules = rules.values() if isinstance(rules, dict) else rules
    return [ports._gw(r) for r in rows + [r for rule in rules for r in rule.get("rows", ())]]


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

    def test_the_modules_read_first_state_the_month_and_year_of_the_constant(self):
        said = month_year(ports.PORTS_READ)
        for name in FIRST:
            text = text_of(f"pipeline/freight/gateways/{name}.py")
            # "read on 22 November 2026", "read in November 2026": the verb "read", never a date of the page
            self.assertRegex(text, rf"\bread (?:on \d{{1,2}} |in ){said}\b", f"{name}.py does not state that its pages were read in {said}")

    def test_a_later_reading_is_carried_by_the_rows(self):
        # a module may say that pages were read after the constant only when the rows read then carry the month: the line of the lane page names it
        rows = {name: {r.read for r in module_rows(name)} for name in ports.MODULES}
        for name, months in module_readings().items():
            name = name.removesuffix(".py")
            for month in (m for m in months if m > ports.PORTS_READ):
                self.assertIn(month, rows[name], f"{name}.py says that pages were read in {month_year(month)}, and no row of it carries the month")

    def test_every_row_of_the_later_modules_carries_its_month(self):
        for name in LATER:
            mod = importlib.import_module(f"gateways.{name}")
            self.assertRegex(mod.READ, SHAPE)
            self.assertGreater(mod.READ, ports.PORTS_READ)
            rows = module_rows(name)
            self.assertTrue(rows)
            self.assertEqual({r.read for r in rows}, {mod.READ}, name)

    def test_a_row_never_carries_the_constant_itself(self):
        # a port entry has `read` only when its page was read in another month than the header's: the validator of the site asks the same
        for name in ports.MODULES:
            for r in module_rows(name):
                self.assertNotEqual(r.read, ports.PORTS_READ, f"{name}: {r.code} {r.url}")

    def test_the_reading_statements_are_found_in_every_form_the_modules_use(self):
        self.assertEqual(readings("Each page was read on 22 November 2026 (Wikipedia)"), ["2026-11"])
        self.assertEqual(readings("(CC BY-SA 4.0, read in November 2026; the note"), ["2026-11"])
        self.assertEqual(readings("Diario (6 February 2024, read on 23 November 2026): about"), ["2026-11"])
        self.assertEqual(readings("pages read on 3 December 2026, and the Argus page of September 2025"), ["2026-12"])
        self.assertEqual(readings("a page read on 3 January 2027 and one read in November 2026"), ["2026-11", "2027-01"])
        self.assertEqual(readings("the loadings of September 2025 on the Argus page"), [])

    def test_the_modules_are_those_that_the_loader_merges(self):
        self.assertEqual(ports.MODULES, FIRST + LATER + (ARRIVALS,))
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

    def test_the_month_of_a_port_is_the_month_of_its_row(self):
        wrong, later = [], 0
        for path in sorted(glob.glob(os.path.join(ROOT, "data", "freight", "lanes", "*.json"))):
            with open(path, encoding="utf-8") as f:
                doc = json.load(f)
            for code, port in doc["ports"].items():
                if "read" not in port:
                    continue
                later += 1
                months = {r.read for r in ports._all_rows() if r.code == code and r.url == port.get("url")}
                months |= {row[4]["read"] for t in ports.TRANSIT.values() for row in t.values() if row and len(row) > 4 and row[4].get("read") and row[2] == port.get("url")}
                if port["read"] not in months:
                    wrong.append((doc["group"], code, port["read"], sorted(map(str, months))))
        self.assertGreater(later, 100)
        self.assertEqual(wrong, [])

    def test_the_header_key_is_the_only_new_key_of_the_header(self):
        # the other keys of the header are read by the lane page: the new one comes beside them, not instead
        with open(os.path.join(ROOT, "data", "freight", "lanes", "coal.json"), encoding="utf-8") as f:
            doc = json.load(f)
        for key in ("group", "k", "unit", "y", "s", "years", "seaborne", "world", "ports", "lanes"):
            self.assertIn(key, doc)


if __name__ == "__main__":
    unittest.main()
