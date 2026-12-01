"""Vessel classes (audit M-033, M-034, C-058): every band and standard vessel has a page and a year, the bands of a
segment follow each other, the lane rules name classes that exist, and the world fleet comes from UNCTADstat.

    python -m unittest discover -s pipeline/tests -p "test_vessel_classes.py"
"""
import decimal
import html
import json
import os
import re
import sys
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FREIGHT = os.path.join(ROOT, "pipeline", "freight")
sys.path.insert(0, FREIGHT)
import fleet  # noqa: E402
import vessel_rules as VR  # noqa: E402


def load(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
        return json.load(f)


CLASSES = {c["id"]: c for c in load("pipeline", "freight", "vessel_classes.json")}
SOURCES = {s["id"]: s for s in load("data", "sources.json")}

MONTH = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
READ_IN = re.compile(r"read in ((?:January|February|March|April|May|June|July|August|September|October|November|December) \d{4})")
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
# registry ids of pages that carry no date of their own: the year printed with a figure from one of them is the year it was read
PAGE_SOURCES = {"wikipedia", "wikipedia-vessel-classes", "wilhelmsen-lpg-sizes"}


def one_year_or_read(test, rec, y, read, where):
    """A figure carries exactly one of a year (an integer) and the month its page was read (YYYY-MM)."""
    test.assertNotEqual(y in rec, read in rec, f"{where}: exactly one of {y} and {read}")
    if y in rec:
        test.assertIsInstance(rec[y], int, where)
    else:
        test.assertRegex(rec[read], MONTH, where)


def months_read(*texts):
    """The months ("2026-11") that a text says a page was read in ("read in November 2026")."""
    return {f"{y}-{MONTHS.index(m) + 1:02d}" for t in texts for m, y in (x.split() for x in READ_IN.findall(t or ""))}


# size steps of a segment, smallest first: each band ends where the next starts (classes defined by a port or a cargo,
# Newcastlemax, LR2 and the chemical tanker, sit inside these steps on purpose and are checked apart)
DRY = ["handysize", "supramax", "ultramax", "panamax", "kamsarmax", "capesize", "vloc"]
TANKER = ["handy-tanker", "mr", "lr1", "aframax", "suezmax", "vlcc"]


class Bands(unittest.TestCase):
    def test_every_band_and_typical_size_has_a_source_and_a_year(self):
        for cid, c in CLASSES.items():
            z = c["size"]
            self.assertIn(z["s"], SOURCES, cid)
            one_year_or_read(self, z, "y", "read", f"{cid} size")
            self.assertTrue(z["n"], cid)
            self.assertIn(z["typicalS"], SOURCES, cid)
            one_year_or_read(self, z, "typicalY", "typicalRead", f"{cid} typical size")
            self.assertLessEqual(z["min"], z["typical"], cid)
            self.assertLessEqual(z["typical"], z["max"], cid)
            if z["s"] == "wikipedia":
                self.assertTrue(z["url"].startswith("https://en.wikipedia.org/wiki/"), cid)

    def test_no_catch_all_source(self):
        self.assertNotIn("vessel-size-conventions", SOURCES)
        self.assertFalse([s for s in SOURCES.values() if s.get("publisher") == "Various"])
        for cid, c in CLASSES.items():
            self.assertIn(c["s"], SOURCES, cid)

    def test_steps_of_a_segment_neither_overlap_nor_leave_a_gap(self):
        for chain in (DRY, TANKER):
            for a, b in zip(chain, chain[1:]):
                self.assertEqual(CLASSES[a]["size"]["max"], CLASSES[b]["size"]["min"], f"{a} -> {b}")

    def test_classes_defined_by_a_port_or_a_cargo_sit_inside_the_steps(self):
        nc, lr2, ch = CLASSES["newcastlemax"]["size"], CLASSES["lr2"]["size"], CLASSES["chemical-tanker"]["size"]
        self.assertTrue(CLASSES["capesize"]["size"]["min"] <= nc["min"] < nc["max"] <= CLASSES["vloc"]["size"]["max"])
        self.assertEqual((lr2["min"], lr2["max"]), (CLASSES["aframax"]["size"]["min"], CLASSES["aframax"]["size"]["max"]))
        self.assertGreaterEqual(ch["min"], 0)
        self.assertLessEqual(ch["max"], CLASSES["mr"]["size"]["max"])

    def test_suezmax_has_a_typical_ship_not_the_canal_limits(self):
        c = CLASSES["suezmax"]
        self.assertNotIn("dims", c)
        self.assertEqual((c["std"]["dwt"], c["std"]["beam"]), (160000, 48))
        self.assertNotIn("draught", c["std"])  # the 20.1 m of the canal is a limit, not a ship's draught


class StandardVessel(unittest.TestCase):
    def test_shape(self):
        for cid, c in CLASSES.items():
            s = c.get("std")
            if not s:
                continue
            self.assertIn(s["s"], SOURCES, cid)
            one_year_or_read(self, s, "y", "read", f"{cid} standard vessel")
            if "speed" in s or "cons" in s:
                self.assertIn("y", s, cid)  # the calculator's standard vessel keeps its integer year
            self.assertTrue(s["n"] and s["url"], cid)
            for k in ("dwt", "loa", "beam", "draught", "cubic"):
                if k in s:
                    self.assertIsInstance(s[k], (int, float), (cid, k))
            for k in ("speed", "cons"):
                if k in s:
                    self.assertLessEqual(set(s[k]), {"laden", "ballast"}, (cid, k))

    def test_baltic_dry_vessels(self):
        """The four Baltic dry standard vessels, as the Baltic Exchange's dry services page gives them (2026)."""
        want = {"capesize": (182000, 292, 45, 18.2), "kamsarmax": (82500, 229, 32.25, 14.43),
                "ultramax": (63500, 199.98, 32.24, 13.418), "handysize": (38200, 180, 29.8, 10.538)}
        for cid, (dwt, loa, beam, draught) in want.items():
            s = CLASSES[cid]["std"]
            self.assertEqual((s["dwt"], s["loa"], s["beam"], s["draught"], s["s"]), (dwt, loa, beam, draught, "baltic"), cid)
            self.assertEqual(CLASSES[cid]["size"]["typical"], dwt, cid)

    def test_baltic_tanker_and_gas_vessels(self):
        """The Baltic standard tankers and gas carriers of the Guide to Market Benchmarks (version 7.09, December 2025):
        deadweight in tonnes, speed and fuel laden and in ballast; the typical size is the guide's (cbm for gas)."""
        gmb = "https://www.balticexchange.com/content/dam/balticexchange/consumer/data-services-/documents-/ocean-bulk/GMB.pdf"
        want = {"vlcc": (300000, 300000, (13, 12), (57.3, 39.5)), "suezmax": (160000, 160000, (13, 12), (38.5, 28.5)),
                "aframax": (115000, 115000, (13, 12), (35.3, 25.3)), "lr2": (115000, 115000, (13, 12), (35.3, 25.3)),
                "lr1": (75000, 75000, (13, 12), (30.5, 24.5)), "mr": (50000, 50000, (13, 12), (23.3, 17)),
                "handy-tanker": (37800, 37800, (13, 12), (21.3, 16.8)),
                "vlgc": (54500, 84000, (16, 16), (48, 43)), "lng": (93500, 174000, (17, 17), (69, 66))}
        for cid, (dwt, typical, speed, cons) in want.items():
            c = CLASSES[cid]
            s = c["std"]
            self.assertEqual((s["s"], s["url"], s["y"], s["dwt"]), ("baltic", gmb, 2025, dwt), cid)
            self.assertEqual((s["speed"]["laden"], s["speed"]["ballast"]), speed, cid)
            self.assertEqual((s["cons"]["laden"], s["cons"]["ballast"]), cons, cid)
            self.assertEqual(c["size"]["typical"], typical, cid)
        self.assertEqual({k: CLASSES["vlgc"]["std"][k] for k in ("loa", "beam", "draught", "cubic")},
                         {"loa": 225, "beam": 36.5, "draught": 12, "cubic": 84000})
        self.assertEqual({k: CLASSES["lng"]["std"][k] for k in ("loa", "beam", "cubic")}, {"loa": 295, "beam": 47, "cubic": 174000})

    def test_classes_without_benchmarks_point_to_the_class_that_has_them(self):
        for cid, other in (("panamax", "kamsarmax"), ("supramax", "ultramax"), ("newcastlemax", "capesize")):
            self.assertEqual(CLASSES[cid]["bench"]["id"], other)
        for c in CLASSES.values():
            if "bench" in c:
                self.assertIn(c["bench"]["id"], CLASSES)

    def test_baltic_notes_are_the_atlas_own_words(self):
        """The Baltic Exchange's site terms restrict copying (registry entry `baltic`): a standard vessel taken from its
        page keeps the figures and one sentence of the atlas's own, never the page's description."""
        for cid, c in CLASSES.items():
            s = c.get("std")
            if not s or s["s"] != "baltic":
                continue
            for phrase in ("non-scrubber", "salt-water", "maximum age", "bale", "cranes", "the page also gives"):
                self.assertNotIn(phrase, s["n"], cid)
            self.assertLessEqual(len(s["n"]), 220, cid)
        for sid in ("baltic", "baltic-circulars"):
            lic = SOURCES[sid]["licence"]
            self.assertIn("without the prior written consent of the Baltic", lic, sid)
            # what a visitor reads: the terms, what the atlas does, no internal remark (GR5S.1)
            for w in ("in its own words", "each with a link", "no index value", "offers no download", "not affiliated"):
                self.assertIn(w, lic, sid)
            self.assertNotIn("verdict", lic, sid)
            self.assertNotIn("owner", lic, sid)


class TheYearOfAFigure(unittest.TestCase):
    """A figure whose page carries no date is printed with the month the atlas read it ("read 2026"), never with a year: a page record
    whose own text says "read in <Month YYYY>" has `read`, no other record does. A Baltic record keeps its year (the Baltic page or
    guide carries its own date), an Atlas convention keeps the year it was set, and a version of 2025 read in 2026 keeps 2025."""

    def records(self):
        """(class id, group, source id, record, y key, read key, the texts of the class that can say when the page was read)."""
        out = []
        for cid, c in CLASSES.items():
            z, std = c["size"], c.get("std")
            texts = (z.get("n"), (std or {}).get("n"), c.get("notes"))
            out.append((cid, "size", z["s"], z, "y", "read", texts))
            out.append((cid, "typical size", z["typicalS"], z, "typicalY", "typicalRead", texts))
            if std:
                out.append((cid, "std", std["s"], std, "y", "read", texts))
        return out

    def test_a_record_with_read_has_a_note_that_says_when_the_page_was_read(self):
        n = 0
        for cid, group, s, rec, y, read, texts in self.records():
            if read not in rec:
                continue
            n += 1
            self.assertIn(s, PAGE_SOURCES, (cid, group))
            self.assertNotIn(y, rec, (cid, group))  # a reading year is not kept beside the month: it would be printed as a year
            self.assertIn(rec[read], months_read(*texts), (cid, group, rec[read]))
        self.assertGreater(n, 0)

    def test_every_page_record_whose_note_says_read_in_has_read_and_no_other_record_does(self):
        for cid, group, s, rec, y, read, texts in self.records():
            version = group == "size" and re.search(r"version of (\d{4}) read in", rec["n"])
            expect = s in PAGE_SOURCES and not version
            if expect:
                self.assertTrue(months_read(*texts), (cid, group, "a page that carries no date says when it was read"))
            self.assertEqual(read in rec, expect, (cid, group, s))
            if version:  # the year of the version, not the year it was read
                self.assertEqual(rec[y], int(version.group(1)), (cid, group))

    def test_the_baltic_and_atlas_records_keep_their_year(self):
        kept = [(cid, group) for cid, group, s, rec, y, read, texts in self.records() if s not in PAGE_SOURCES]
        self.assertGreater(len(kept), 30)
        for cid, group, s, rec, y, read, texts in self.records():
            if s not in PAGE_SOURCES:
                self.assertIsInstance(rec[y], int, (cid, group))
                self.assertNotIn(read, rec, (cid, group))
        # the Baltic Capesize vessel moved to 182,000 dwt on a date its page carries: 2026 stays a year there
        self.assertEqual((CLASSES["capesize"]["std"]["s"], CLASSES["capesize"]["std"]["y"]), ("baltic", 2026))

    def test_the_published_file_carries_the_same_years_and_months(self):
        built = {c["id"]: c for c in load("data", "freight", "vessel-classes.json")}
        for cid, c in CLASSES.items():
            for k in ("y", "read", "typicalY", "typicalRead"):
                self.assertEqual(built[cid]["size"].get(k), c["size"].get(k), (cid, k))
            for k in ("y", "read"):
                self.assertEqual((built[cid].get("std") or {}).get(k), (c.get("std") or {}).get(k), (cid, "std", k))


# ----------------------------------------------------------------------------------------------------------------------
# The statements of the constraints and canals blocks: each rests on a page that is named with the date it carries or the
# month it was read, or says how the Atlas rules treat the class (source `atlas`, label "Atlas rules").

QUOTATIONS = load("pipeline", "tests", "fixtures", "vessel_statements_quotations.json")["quotations"]
SAVED_IN = [os.path.join("/tmp/claude-0/audit/work", d) for d in
            ("review/GE2/wp", "VC1/wp", "VC1/pages", "review/GVC1/pages", "7A/C111/dl", "CF8/pca")]
DATE_FIELDS = ("y", "published", "updated", "read")
ISO_DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")
ROUTE_CODE = re.compile(r"\b[A-Z]{2,4}\d+(?:_\d+)?\b")


def statements(cid):
    """(field, index, text, pages) of every statement of a class's two blocks."""
    c = CLASSES[cid]
    for i, text in enumerate(c["constraints"]):
        yield "constraints", i, text, c.get("constraintsSrc") or []
    for canal in ("suez", "panama"):
        yield f"canals.{canal}", 0, c["canals"][canal], (c.get("canalsSrc") or {}).get(canal) or []


def figures(text):
    """The numbers of a statement (a route code such as TC20 is a name, not a figure), without their thousands commas."""
    nums = re.findall(r"\d+(?:\.\d+)?", re.sub(r"(?<=\d),(?=\d{3})", "", ROUTE_CODE.sub("", text)))
    return {format(decimal.Decimal(n).normalize(), "f") for n in nums}


def squash(s):
    return re.sub(r"\s+", "", s.replace("\xa0", " ").replace("\u2019", "'").replace("\u201c", '"').replace("\u201d", '"'))


def saved_page(names):
    for n in names:
        for d in SAVED_IN:
            p = os.path.join(d, n)
            if os.path.isfile(p):
                with open(p, encoding="utf-8") as f:
                    t = re.sub(r"(?s)<(script|style)[^>]*>.*?</\1>", "", f.read())
                return squash(html.unescape(re.sub(r"<[^>]+>", "", t)))
    return None


def routing_set(name):
    """A set of class ids of routing.py (read from its text: importing the module loads the routing network)."""
    with open(os.path.join(FREIGHT, "routing.py"), encoding="utf-8") as f:
        m = re.search(rf"^{name} = \{{([^}}]*)\}}", f.read(), re.M)
    return set(re.findall(r'"([a-z-]+)"', m.group(1)))


def date_of(p):
    return next((k, p[k]) for k in DATE_FIELDS if k in p)


class TheStatementsOfTheBlocks(unittest.TestCase):
    def pages(self):
        for cid, c in CLASSES.items():
            for p in c.get("constraintsSrc") or []:
                yield cid, "constraintsSrc", p
            for canal, ps in (c.get("canalsSrc") or {}).items():
                for p in ps:
                    yield cid, f"canalsSrc.{canal}", p

    def test_a_block_that_says_something_has_its_pages_and_a_canal_with_no_restriction_has_none(self):
        for cid, c in CLASSES.items():
            if c["constraints"]:
                self.assertTrue(c.get("constraintsSrc"), f"{cid}: a statement without a page is not published")
            else:
                self.assertNotIn("constraintsSrc", c, cid)
            src = c.get("canalsSrc") or {}
            self.assertLessEqual(set(src), {"suez", "panama"}, cid)
            for canal in ("suez", "panama"):
                if c["canals"][canal].startswith("No restriction"):
                    self.assertNotIn(canal, src, f"{cid}: {canal} says no restriction is applied and needs no page")
                else:
                    self.assertTrue(src.get(canal), f"{cid}: canals.{canal} is a limit or a rule and has no page")

    def test_every_page_has_a_registry_id_an_address_and_exactly_one_date_and_the_atlas_page_is_the_registrys(self):
        n = 0
        for cid, where, p in self.pages():
            n += 1
            at = (cid, where, p.get("label"))
            self.assertIn(p["s"], SOURCES, at)
            self.assertTrue(p["url"].startswith("https://"), at)
            given = [k for k in DATE_FIELDS if k in p]
            self.assertEqual(len(given), 1, f"{at}: exactly one of y, published, updated and read")
            k, v = date_of(p)
            if k == "y":
                self.assertIsInstance(v, int, at)
            elif k == "read":
                self.assertRegex(v, MONTH, at)
            else:
                self.assertRegex(v, ISO_DAY, at)
            if p["s"] == "atlas":
                self.assertEqual(p["label"], "Atlas rules", at)
                self.assertEqual(p["url"], SOURCES["atlas"]["url"], at)
        self.assertGreater(n, 60)

    def test_a_page_that_carries_no_date_has_the_month_it_was_read(self):
        for cid, where, p in self.pages():
            if p["s"] in PAGE_SOURCES:
                self.assertIn("read", p, (cid, where, p["url"]))

    def test_the_published_file_carries_the_same_statements_and_pages(self):
        built = {c["id"]: c for c in load("data", "freight", "vessel-classes.json")}
        for cid, c in CLASSES.items():
            for k in ("constraints", "constraintsSrc", "canals", "canalsSrc"):
                self.assertEqual(built[cid].get(k), c.get(k), (cid, k))

    def test_a_class_the_rules_bar_from_a_canal_says_so_and_no_other_class_does(self):
        barred = {"panama": routing_set("NO_PANAMA"), "suez": routing_set("NO_SUEZ")}
        self.assertTrue(barred["panama"] and barred["suez"])
        for cid, c in CLASSES.items():
            for canal in ("suez", "panama"):
                says = c["canals"][canal].startswith("Does not transit laden")
                self.assertEqual(says, cid in barred[canal], f"{cid}: {canal}: the text and the rule (routing.py) agree")
                if cid not in barred[canal]:
                    self.assertNotRegex(c["canals"][canal], r"(?i)cannot|does not transit|too wide", (cid, canal))

    def test_no_statement_tells_the_visitor_what_to_do(self):
        for cid in CLASSES:
            for field, i, text, pages in statements(cid):
                self.assertNotRegex(text, r"(?i)\b(verify|check)\b ", (cid, field, text))

    def test_a_statement_that_rests_on_a_page_is_quoted_and_a_statement_of_the_rules_is_not(self):
        quoted = {(q["class"], q["field"], q["index"]) for q in QUOTATIONS}
        for cid in CLASSES:
            for field, i, text, pages in statements(cid):
                on_page = any(p["s"] != "atlas" for p in pages)
                if text.startswith("No restriction"):
                    self.assertEqual(pages, [], (cid, field))
                    self.assertNotIn((cid, field, i), quoted, (cid, field))
                    continue
                self.assertEqual((cid, field, i) in quoted, on_page, (cid, field, i, text))
        for q in QUOTATIONS:
            self.assertIn(q["class"], CLASSES, q)

    def test_the_sentences_of_the_fixture_are_the_statements_word_for_word(self):
        by = {(cid, f, i): t for cid in CLASSES for f, i, t, _ in statements(cid)}
        for q in QUOTATIONS:
            self.assertEqual(q["sentence"], by[(q["class"], q["field"], q["index"])], q)

    def test_every_figure_of_a_statement_is_in_the_passages_quoted_for_it(self):
        quotes = {}
        for q in QUOTATIONS:
            quotes.setdefault((q["class"], q["field"], q["index"]), []).append(q)
        n = 0
        for (cid, field, i), qs in quotes.items():
            text = qs[0]["sentence"]
            held = figures(" ".join(x for q in qs for x in q["quotations"]))
            for fig in figures(text):
                n += 1
                self.assertIn(fig, held, f"{cid} {field}: {fig} of '{text}' is in none of its quotations")
        self.assertGreater(n, 60)

    def test_every_statement_with_a_figure_has_a_page_that_holds_it(self):
        quoted = {(q["class"], q["field"], q["index"]) for q in QUOTATIONS}
        for cid in CLASSES:
            for field, i, text, pages in statements(cid):
                if figures(text) and not text.startswith("No restriction"):
                    self.assertIn((cid, field, i), quoted, f"{cid} {field}: a figure that no page quoted holds")

    def test_the_pages_of_a_block_are_the_pages_its_statements_are_quoted_from_with_the_dates_recorded_there(self):
        for cid, c in CLASSES.items():
            for field, src in [("constraints", c.get("constraintsSrc") or [])] + [
                    (f"canals.{k}", v) for k, v in (c.get("canalsSrc") or {}).items()]:
                want = {(p["url"], date_of(p)) for p in src if p["s"] != "atlas"}
                got = {(q["address"], date_of(q)) for q in QUOTATIONS if q["class"] == cid and q["field"] == field}
                self.assertEqual(got, want, (cid, field))

    def test_the_quotations_are_on_the_saved_pages_when_the_pages_are_on_the_machine(self):
        found = 0
        for q in QUOTATIONS:
            if "saved" not in q:
                continue
            page = saved_page(q["saved"])
            if page is None:
                continue
            found += 1
            for quote in q["quotations"]:
                self.assertIn(squash(quote), page, f"{q['class']} {q['field']}: {quote[:80]}")
        if not found:
            self.skipTest("the saved pages are not on this machine")

    def test_the_baltic_guide_quotations_are_the_route_definitions_the_atlas_holds(self):
        text = squash(" ".join(str(v) for r in load("data", "freight", "routes.json") for v in (r.get("definition") or {}).values()
                               if isinstance(v, (str, int))))
        n = 0
        for q in QUOTATIONS:
            if q.get("checkedAgainst") == "data/freight/routes.json":
                for quote in q["quotations"]:
                    n += 1
                    self.assertIn(squash(quote), text, f"{q['class']} {q['field']}: {quote[:80]}")
        self.assertGreater(n, 5)
        for q in QUOTATIONS:  # a quotation names where it is checked: a saved page, or the route definitions
            self.assertTrue(("saved" in q) != ("checkedAgainst" in q), q)


class TypicalSize(unittest.TestCase):
    def test_a_typical_size_from_a_page_links_the_page(self):
        """The ports read the typical deadweight of a class without a standard vessel: a page's figure has its page."""
        for cid, c in CLASSES.items():
            z = c["size"]
            if z["typicalS"] != "atlas":
                self.assertTrue(z.get("typicalUrl", "").startswith("https://"), cid)

    def test_port_and_benchmark_sizes(self):
        nc, pmx = CLASSES["newcastlemax"]["size"], CLASSES["panamax"]["size"]
        # Wikipedia (Bulk carrier): the largest vessel able to enter Newcastle, about 185,000 dwt
        self.assertEqual((nc["typical"], nc["typicalS"]), (185000, "wikipedia"))
        # the size in the name of the Baltic's Panamax 74 average (P4TC): the guide describes no such vessel
        self.assertEqual((pmx["typical"], pmx["typicalS"]), (74000, "atlas"))

    def test_every_page_of_a_class_is_a_page_the_atlas_may_cite(self):
        """The summary of the Baltic definitions on a third-party site (see NOTES_routes.md) is no longer cited: the
        Baltic's own guide and pages, Wikipedia and the LPG ship manager's page are."""
        hosts = ("https://en.wikipedia.org/", "https://www.balticexchange.com/", "https://wilhelmsen.com/")
        for cid, c in CLASSES.items():
            for part in (c["size"], c.get("std") or {}):
                for k in ("url", "typicalUrl"):
                    if part.get(k):
                        self.assertTrue(part[k].startswith(hosts), (cid, k, part[k]))


class RoutesOfAClass(unittest.TestCase):
    def test_a_route_the_class_also_serves_exists_and_the_vegetable_oil_route_is_not_handy(self):
        built = {r["id"]: r for r in load("data", "freight", "routes.json")}
        for cid, c in CLASSES.items():
            for rid in c["routes"]:
                self.assertIn(rid, built, (cid, rid))
        self.assertIn("indo-malay-india-palm-oil", CLASSES["chemical-tanker"]["routes"])
        self.assertNotIn("indo-malay-india-palm-oil", CLASSES["handy-tanker"]["routes"])
        self.assertNotEqual(built["indo-malay-india-palm-oil"]["vclass"], "handy-tanker")


class Rules(unittest.TestCase):
    GROUPS = ["iron-ore", "bauxite", "coal", "manganese", "copper-ore", "wheat", "rice", "potash", "palm-oil", "soyoil",
              "steel", "coffee", "lng", "lpg", "crude-oil", "refined-products", "other"]

    def test_every_class_a_rule_gives_exists(self):
        for g in self.GROUPS:
            for o, d in (("AUS", "CHN"), ("BRA", "CHN"), ("SAU", "JPN"), ("USA", "MEX"), ("IDN", "IND"), ("RUS", "NLD")):
                for t, nm in ((0.2e6, 300), (4e6, 2500), (12e6, 9000)):
                    for c in VR.classes(g, o, d, t, nm):
                        self.assertIn(c, CLASSES, (g, o, d, c))

    def test_vegetable_oils(self):
        """Vegetable oils move in chemical tankers; the MR first (a 40,000 t Baltic parcel), the chemical tanker second."""
        self.assertEqual(VR.classes("palm-oil", "IDN", "IND", 4.4e6, 2758), ["mr", "chemical-tanker"])
        self.assertEqual(VR.classes("soyoil", "ARG", "IND", 2e6, 8500), ["mr", "chemical-tanker"])
        self.assertIn("palm-oil", CLASSES["chemical-tanker"]["cargoes"])
        self.assertIn("palm-oil", CLASSES["mr"]["cargoes"])
        self.assertNotIn("palm-oil", CLASSES["handy-tanker"]["cargoes"])


class WorldFleet(unittest.TestCase):
    def test_fleet_file(self):
        doc = load("data", "freight", "fleet.json")
        self.assertEqual(doc["s"], "unctadstat-fleet")
        self.assertIn(doc["s"], SOURCES)
        names = {t["name"]: t for t in doc["types"]}
        for cid, c in CLASSES.items():
            if c.get("fleetType"):
                self.assertIn(c["fleetType"], names, cid)
        for t in names.values():
            for k in ("ships", "dwt", "age"):
                if t[k]:
                    self.assertEqual((t[k]["y"], t[k]["s"]), (doc["y"], doc["s"]))
            self.assertEqual(t["hist"]["years"][-1], doc["y"])

    def test_the_file_is_the_cache(self):
        """data/freight/fleet.json is what fleet.py builds from the tracked cache."""
        self.assertEqual(fleet.build(fleet.load_cache()), load("data", "freight", "fleet.json"))


if __name__ == "__main__":
    unittest.main()
