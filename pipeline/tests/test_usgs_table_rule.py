"""One rule for every table of the USGS on the 23 metal and mineral pages (audit M-018).

It reads the published files `data/commodities/*.json` (never `raw/`), so it gives the same result with and without
`GITHUB_ACTIONS=true CI=true`, and asserts only what holds for every state the scheduled jobs can leave: no figure and no
count of tables is typed, the tables are counted from the files.

The rule, for each table whose source is `usgs-mcs` (the sections production, refinery and reserves of a page, and every table of its
`extra` list):
  1. with a line "Other countries" (`other`): the world total is the sum of the countries and that line, within the rounding of the
     source's figures (0.05% of the world total and 0.05 of the unit);
  2. without it: the world total is the sum of the countries when a published total is stored beside it (`worldPublished`: the shares were
     moved to the sum of the lines, so the lines are the whole), and otherwise the countries add up to no more than the world total plus
     0.05% (the difference is what the source does not list by country);
  3. `worldPublished`, when present, differs from `world`;
  4. `hidden` (the countries named beyond the rows drawn): its number is the number of rows after `from`, and its sum is the sum of those rows.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_usgs_table_rule.py"
Each test of the rule names the change of a file that it catches (class Mutations).
"""
import copy
import glob
import json
import os
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
COMMOD = os.path.join(ROOT, "data", "commodities")
REL_TOL = 0.0005  # of the world total: the rounding of the source's own figures
ABS_TOL = 0.05    # of the unit
SECTIONS = ("production", "refinery", "reserves")

# Tables that are not a USGS world total of one statistic, listed by (page, key) with the reason. The rule's checks of `worldPublished`
# and `hidden` still apply to them; only the comparison of the world total with the lines is not made. None is listed today.
# (The platinum-group production table adds platinum and palladium, whose two world totals USGS publishes rounded: its `worldPublished`
# is the sum of those two published totals, not a USGS world total of this table. It has the line "Other countries", the sum of the two
# lines of that name, so it falls under the first branch like every other table.)
EXCEPTIONS = {}


def metals_pages():
    with open(os.path.join(COMMOD, "index.json"), encoding="utf-8") as f:
        return [e["id"] for e in json.load(f) if e.get("family") == "metals"]


def usgs_tables(doc):
    """[(key, table)] of the tables of one page file whose source is the USGS's Mineral Commodity Summaries."""
    found = [(k, doc[k]) for k in SECTIONS if isinstance(doc.get(k), dict)]
    found += [(x["key"], x["table"]) for x in doc.get("extra") or []]
    return [(k, t) for k, t in found if t.get("s") == "usgs-mcs"]


def violations(t, check_world=True):
    """The ways in which one table breaks the rule: [] when it keeps it."""
    out = []
    rows, world = t["rows"], t["world"]
    lines = sum(r["v"] for r in rows)
    tol = REL_TOL * world + ABS_TOL
    if check_world:
        if t.get("other") is not None:
            if abs(world - (lines + t["other"])) > tol:
                out.append(f"world {world} is not the sum of the countries {lines} and 'Other countries' {t['other']}")
        elif "worldPublished" in t:
            # the world total was moved off the published one because the lines are the whole: it is their sum. This is what a page
            # that loses its 'Other countries' line breaks (the sum of its countries is then below its world total)
            if abs(world - lines) > tol:
                out.append(f"world {world} differs from the published {t['worldPublished']} but is not the sum of the countries {lines}")
        elif lines > world * (1 + REL_TOL):
            out.append(f"the countries add up to {lines}, more than the world total {world}")
    if "worldPublished" in t and t["worldPublished"] == world:
        out.append("worldPublished equals world: it is stored only when it differs")
    h = t.get("hidden")
    if h:
        after = rows[h["from"]:]
        if h["k"] != len(rows) - h["from"]:
            out.append(f"hidden.k {h['k']} is not the number of rows after {h['from']} ({len(rows) - h['from']})")
        if abs(h["v"] - sum(r["v"] for r in after)) > ABS_TOL:
            out.append(f"hidden.v {h['v']} is not the sum of the rows after {h['from']} ({sum(r['v'] for r in after)})")
    return out


def published():
    """{(page, key): table} of every USGS table of the 23 files."""
    return {(cid, k): t for cid in metals_pages() for k, t in usgs_tables(_load(cid))}


def _load(cid):
    with open(os.path.join(COMMOD, cid + ".json"), encoding="utf-8") as f:
        return json.load(f)


@unittest.skipUnless(os.path.exists(os.path.join(COMMOD, "index.json")), "data/commodities is absent")
class TheRuleHoldsOnEveryPage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = published()

    def test_every_usgs_table_of_every_metals_page_keeps_the_rule(self):
        self.assertTrue(self.tables, "no USGS table was found in the files: the test checked nothing")
        bad = {f"{c}/{k}": violations(t, check_world=(c, k) not in EXCEPTIONS) for (c, k), t in self.tables.items()}
        self.assertEqual({k: v for k, v in bad.items() if v}, {})

    def test_the_tables_are_counted_from_the_files(self):
        # every page of the family is read, and the count is what the files hold (nothing is typed)
        pages = metals_pages()
        self.assertTrue(pages)
        for cid in pages:
            for k, t in usgs_tables(_load(cid)):
                self.assertIn((cid, k), self.tables)
        self.assertEqual(len(self.tables), sum(len(usgs_tables(_load(c))) for c in pages))

    def test_a_listed_exception_is_still_needed(self):
        # an exception is a statement about a table as it is; when the table is built with its `other` it falls under the first branch
        for key, why in EXCEPTIONS.items():
            t = self.tables.get(key)
            self.assertIsNotNone(t, f"{key} is listed as an exception but is not a USGS table of the files")
            self.assertIsNone(t.get("other"), f"{key} now has an 'Other countries' line: remove it from EXCEPTIONS ({why})")

    def test_every_table_with_an_other_line_has_shares_on_the_sum_of_its_lines(self):
        # the first branch alone, for the tables that have the line (it subsumes `test_every_usgs_table_with_an_other_line_...` of test_metals.py)
        withother = {k: t for k, t in self.tables.items() if t.get("other") is not None and k not in EXCEPTIONS}
        self.assertTrue(withother)
        for (c, k), t in withother.items():
            lines = sum(r["v"] for r in t["rows"]) + t["other"]
            self.assertAlmostEqual(lines, t["world"], delta=REL_TOL * t["world"] + ABS_TOL, msg=f"{c}/{k}")

    def test_the_new_tables_are_among_those_checked(self):
        # the aluminium capacity and ferrosilicon tables are USGS tables of the extra list: the rule reads them too
        extras = {k for (c, k) in self.tables if k not in SECTIONS}
        self.assertTrue({"capacity", "ferro-silicon-production"} <= extras)


@unittest.skipUnless(os.path.exists(os.path.join(COMMOD, "index.json")), "data/commodities is absent")
class Mutations(unittest.TestCase):
    """The rule catches each change of a file that it is written for: each test starts from a real table and changes one thing."""

    @classmethod
    def setUpClass(cls):
        cls.tables = published()

    def table(self, cid, key):
        return copy.deepcopy(self.tables[(cid, key)])

    def test_steels_world_total_set_back_to_its_published_total_is_caught(self):
        # mutation: the world total of a table that has an 'Other countries' line goes back to the rounded figure USGS publishes
        t = self.table("steel", "production")
        self.assertEqual(violations(t), [])
        t["world"] = t["worldPublished"]
        self.assertTrue(violations(t))

    def test_a_page_that_loses_its_other_line_is_caught(self):
        # mutation: one page's `other` is dropped, so that the countries are far from the world total
        t = self.table("zinc", "production")
        self.assertEqual(violations(t), [])
        del t["other"]
        self.assertTrue(violations(t))

    def test_a_world_published_equal_to_world_is_caught(self):
        t = self.table("steel", "production")
        t["worldPublished"] = t["world"]
        self.assertTrue(violations(t))

    def test_a_broken_hidden_count_is_caught(self):
        key = next(k for k, t in self.tables.items() if t.get("hidden"))
        t = self.table(*key)
        self.assertEqual(violations(t), [])
        t["hidden"]["k"] += 1
        self.assertTrue(violations(t))

    def test_a_broken_hidden_sum_is_caught(self):
        key = next(k for k, t in self.tables.items() if t.get("hidden"))
        t = self.table(*key)
        t["hidden"]["v"] += 10
        self.assertTrue(violations(t))

    def test_countries_that_add_up_to_more_than_the_world_total_without_an_other_line_are_caught(self):
        key = next(k for k, t in self.tables.items() if t.get("other") is None and k not in EXCEPTIONS)
        t = self.table(*key)
        self.assertEqual(violations(t), [])
        t["rows"][0]["v"] += t["world"]
        self.assertTrue(violations(t))

    def test_the_platinum_group_production_table_falls_under_the_first_branch(self):
        # the table adds two USGS tables and keeps their two 'Other countries' lines as one: it is read like every other table with `other`
        t = self.table("pgm", "production")
        self.assertIsNotNone(t.get("other"))
        self.assertEqual(violations(t), [])
        self.assertNotIn(("pgm", "production"), EXCEPTIONS)
        # mutation: the table without its `other` (the reason of the exception that was listed) is caught: its countries are far from its world total
        del t["other"]
        self.assertTrue(violations(t))
        # mutation: a world total far from its lines is caught
        t = self.table("pgm", "production")
        t["world"] = sum(r["v"] for r in t["rows"]) * 0.9
        self.assertTrue(violations(t))


if __name__ == "__main__":
    unittest.main()
