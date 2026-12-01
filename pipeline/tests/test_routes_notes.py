"""Tests of the figures that the hand-written notes of routes.json carry (pipeline/freight/routes_def.json): a note states no
figure that stands in no field of the data.

Two notes carried one: "(>100 Mt/yr)" of guinea-china-bauxite and "400,000 dwt" of brazil-china-vloc-iron-ore. The first is the
history of the route (a field), the second the size of a class (a field of the vessel classes); a note repeats neither.
The pattern test below reads the notes of every route and finds every figure followed by a rate of tonnes or by a size in dwt:

* a rate ("Mt/yr", "a year", "per year") has no field behind it in a note and is refused;
* a size ("180,000 dwt", "75 kdwt") must be a figure of the route's own data: its definition, or the record of its vessel class.

It does not look at the figures of other units (a cargo of "200kt" in the note of the news-sourced route is the news item's own
figure, named with its source and its date).

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_routes_notes.py"
"""
import json
import os
import re
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def load(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


DEFS = load("pipeline/freight/routes_def.json")
ROUTES = {r["id"]: r for r in load("data/freight/routes.json")}
CLASSES = {c["id"]: c for c in load("data/freight/vessel-classes.json")}
TEXT_FIELDS = ("notes", "cargoNote", "shareNa")

RATE = re.compile(r"(\d[\d,.]*)\s*(?:Mt|kt|million tonnes|tonnes)?\s*(?:/\s*(?:yr|year)\b|a year\b|per year\b)", re.I)
SIZE = re.compile(r"(\d[\d,]*)\s*(k?)dwt", re.I)


def sizes_of(route):
    """The sizes in dwt that the note of a route states, as plain integers."""
    out = []
    for field in TEXT_FIELDS:
        for m in SIZE.finditer(route.get(field) or ""):
            n = int(m.group(1).replace(",", ""))
            out.append(n * 1000 if m.group(2) else n)
    return out


class TheTwoTypedFigures(unittest.TestCase):
    def test_neither_string_is_in_the_hand_written_routes(self):
        with open(os.path.join(ROOT, "pipeline", "freight", "routes_def.json"), encoding="utf-8") as f:
            text = f.read()
        self.assertNotIn(">100 Mt/yr", text)
        self.assertNotIn("400,000 dwt", text)

    def test_the_built_notes_hold_neither_string_either(self):
        for rid in ("guinea-china-bauxite", "brazil-china-vloc-iron-ore"):
            for field in TEXT_FIELDS:
                note = ROUTES[rid].get(field) or ""
                self.assertNotIn("Mt/yr", note, rid)
                self.assertNotIn("400,000 dwt", note, rid)

    def test_the_built_notes_are_the_hand_written_ones(self):
        by_id = {r["id"]: r for r in DEFS}
        for rid in ("guinea-china-bauxite", "brazil-china-vloc-iron-ore"):
            self.assertEqual(ROUTES[rid]["notes"], by_id[rid]["notes"], rid)


class ThePatternOverEveryNote(unittest.TestCase):
    def test_no_note_states_a_rate_of_tonnes_per_year(self):
        found = [(r["id"], field, m.group(0)) for r in DEFS for field in TEXT_FIELDS for m in RATE.finditer(r.get(field) or "")]
        self.assertEqual(found, [], "a rate in a note stands in no field of the route: state it from the history, or cut it")

    def test_every_size_in_dwt_of_a_note_is_a_figure_of_the_data_of_the_route(self):
        missing = []
        for r in DEFS:
            sizes = sizes_of(r)
            if not sizes:
                continue
            route = ROUTES[r["id"]]
            # the figure as the data writes it: 182000 in a class, "182,000 dwt" in a definition (commas removed here)
            haystack = [json.dumps(route.get("definition") or {}).replace(",", ""), json.dumps(CLASSES.get(route["vclass"]) or {})]
            for size in sizes:
                if not any(re.search(rf"(?<!\d){size}(?!\d)", h) for h in haystack):
                    missing.append((r["id"], size))
        self.assertEqual(missing, [], "a size in dwt that neither the definition nor the vessel class of the route holds")

    def test_the_patterns_find_what_they_are_meant_to(self):
        # the patterns refuse the two strings this file is about, and read the sizes the notes use
        self.assertTrue(RATE.search("Largest bauxite flow (>100 Mt/yr); mainly Capesize"))
        self.assertTrue(RATE.search("about 12 Mt a year"))
        self.assertFalse(RATE.search("it weighs 35% in the Capesize timecharter average"))
        self.assertEqual(sizes_of({"notes": "on 400,000 dwt Valemax and the 75 kdwt tanker"}), [400000, 75000])
        self.assertEqual(sizes_of({"notes": "a 15,000 t parcel"}), [])


class TheNewsRoute(unittest.TestCase):
    """The date field of the route whose source is a news item: the newest date its notes give."""

    def test_the_date_is_in_the_notes_as_the_page_writes_dates(self):
        built = ROUTES["simandou-china-iron-ore"]
        by_id = {r["id"]: r for r in DEFS}
        self.assertEqual(built.get("date"), by_id["simandou-china-iron-ore"].get("date"))
        self.assertRegex(built["date"], r"^\d{4}-\d{2}-\d{2}$")
        y, m, d = built["date"].split("-")
        month = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][int(m) - 1]
        self.assertIn(f"{int(d)} {month} {y}", built["notes"])

    def test_it_is_the_newest_date_of_the_notes(self):
        built = ROUTES["simandou-china-iron-ore"]
        months = {"Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6, "Jul": 7, "Aug": 8, "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12}
        days = [(int(y), months[mon], int(d)) for d, mon, y in re.findall(r"\b(\d{1,2}) ([A-Z][a-z]{2}) (\d{4})\b", built["notes"])]
        self.assertTrue(days)
        y, m, d = (int(x) for x in built["date"].split("-"))
        self.assertEqual((y, m, d), max(days))

    def test_no_other_route_carries_a_date_field(self):
        others = [rid for rid, r in ROUTES.items() if "date" in r and rid != "simandou-china-iron-ore"]
        self.assertEqual(others, [])


if __name__ == "__main__":
    unittest.main()
