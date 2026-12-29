"""Vessel classes (audit M-033, M-034, C-058): every band and standard vessel has a page and a year, the bands of a
segment follow each other, the lane rules name classes that exist, and the world fleet comes from UNCTADstat.

    python -m unittest discover -s pipeline/tests -p "test_vessel_classes.py"
"""
import copy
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
sys.path.insert(0, os.path.join(ROOT, "pipeline", "tests"))
import saved_pages  # noqa: E402
from shared_text_runs import MAX_SHARED, copies, longest_shared_run, may_be_quoted, run_words  # noqa: E402


def load(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
        return json.load(f)


CLASSES = {c["id"]: c for c in load("pipeline", "freight", "vessel_classes.json")}
SOURCES = {s["id"]: s for s in load("data", "sources.json")}

MONTH = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
READ_IN = re.compile(r"read in ((?:January|February|March|April|May|June|July|August|September|October|November|December) \d{4})")
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
# registry ids of pages that carry no date of their own, and the address of the Baltic Exchange's service pages (the registry entry `baltic` also
# covers its Guide to Market Benchmarks, which carries a date): the year printed with a figure from one of them is the year it was read. The ship
# manager's page (Wilhelmsen) says "Updated 22. Feb 2024": it is dated, and prints that year.
PAGE_SOURCES = {"wikipedia", "wikipedia-vessel-classes"}
BALTIC_SERVICE_PAGES = "https://www.balticexchange.com/en/data-services/market-information0/"


def carries_no_date(source, url):
    return source in PAGE_SOURCES or bool(url and url.startswith(BALTIC_SERVICE_PAGES))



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
                # the calculator's standard vessel has a year or the month its page was read, and prints "read 2026" for the month (lib/voyage.ts)
                self.assertTrue(isinstance(s.get("y"), int) or re.fullmatch(MONTH, s.get("read", "")), cid)
            self.assertTrue(s["n"] and s["url"], cid)
            for k in ("dwt", "loa", "beam", "draught", "cubic"):
                if k in s:
                    self.assertIsInstance(s[k], (int, float), (cid, k))
            for k in ("speed", "cons"):
                if k in s:
                    self.assertLessEqual(set(s[k]), {"laden", "ballast"}, (cid, k))
            for row in s.get("more", []):
                self.assertEqual({k: set(v) for k, v in row.items()}, {"speed": {"laden", "ballast"}, "cons": {"laden", "ballast"}}, cid)
            if "moreSrc" in s:
                self.assertIn("more", s, cid)
                self.assertIn(s["moreSrc"]["s"], SOURCES, cid)
                self.assertRegex(s["moreSrc"]["read"], MONTH, cid)
                self.assertTrue(s["moreSrc"]["url"].startswith("https://"), cid)

    def test_the_four_capesize_speeds(self):
        """The Baltic's dry services page gives four speeds of its Capesize, laden and in ballast: the hand file and the published one hold them."""
        want = [((14, 14), (52, 44)), ((13, 13), (44, 36)), ((12, 12), (36, 29)), ((11, 11), (29, 23))]
        built = {c["id"]: c for c in load("data", "freight", "vessel-classes.json")}
        for classes in (CLASSES, built):
            s = classes["capesize"]["std"]
            rows = [{"speed": s["speed"], "cons": s["cons"]}, *s["more"]]
            self.assertEqual([tuple((r[k]["laden"], r[k]["ballast"]) for k in ("speed", "cons")) for r in rows], want)

    def test_the_slower_speed_of_the_panamax_and_of_the_handysize(self):
        """A second page that quotes the Baltic's guide gives one slower speed for two more ships; its address and month stand beside the figures."""
        want = {"kamsarmax": ([((13.5, 14), (33, 31)), ((11.5, 12.5), (22, 23))], "bpi"), "handysize": ([((14, 14), (26, 24)), ((12, 12), (18, 17))], "bhsi")}
        built = {c["id"]: c for c in load("data", "freight", "vessel-classes.json")}
        for classes in (CLASSES, built):
            for cid, (speeds, page) in want.items():
                s = classes[cid]["std"]
                rows = [{"speed": s["speed"], "cons": s["cons"]}, *s["more"]]
                self.assertEqual([tuple((r[k]["laden"], r[k]["ballast"]) for k in ("speed", "cons")) for r in rows], speeds, cid)
                self.assertEqual(s["moreSrc"], {"s": "trade-press", "url": f"https://www.aquabridgeshipping.com/indices/en/{page}/", "read": "2026-12"}, cid)
            self.assertNotIn("more", classes["ultramax"]["std"])  # no page that opens gives its slower speeds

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
            self.assertLessEqual(len(s["n"]), 240, cid)  # one sentence of the atlas's own, with the month the page was read
        for sid in ("baltic", "baltic-circulars"):
            lic = SOURCES[sid]["licence"]
            self.assertIn("without the prior written consent of the Baltic", lic, sid)
            # what a visitor reads: the terms, what the atlas does, no internal remark (GR5S.1)
            for w in ("in its own words", "each with a link", "no index value", "offers no download", "not affiliated"):
                self.assertIn(w, lic, sid)
            self.assertNotIn("verdict", lic, sid)
            self.assertNotIn("owner", lic, sid)


class TheYearOfAFigure(unittest.TestCase):
    """A figure whose page carries no date is printed with the month the atlas read it ("read 2026"), never with a year: a record whose page
    is one that carries no date (a Wikipedia article, a service page of the Baltic Exchange) says in its own note "read in <Month YYYY>" and has
    `read`, no other record does. The Baltic's Guide to Market Benchmarks keeps its year (the guide carries its date), the ship manager's page the
    year it says it was updated, an Atlas convention the year it was set, and a version of 2025 read in 2026 keeps 2025."""

    def records(self):
        """(class id, group, source id, record, y key, read key, the text of the class that says when the page was read, the page's address)."""
        out = []
        for cid, c in CLASSES.items():
            z, std = c["size"], c.get("std")
            out.append((cid, "size", z["s"], z, "y", "read", z.get("n"), z.get("url")))
            # the note of the size band names the page of the typical size when that page is not the band's own
            out.append((cid, "typical size", z["typicalS"], z, "typicalY", "typicalRead", z.get("n"), z.get("typicalUrl")))
            if std:
                out.append((cid, "std", std["s"], std, "y", "read", std.get("n"), std.get("url")))
        return out

    def test_a_record_with_read_has_a_note_that_says_when_the_page_was_read(self):
        n = 0
        for cid, group, s, rec, y, read, text, url in self.records():
            if read not in rec:
                continue
            n += 1
            self.assertTrue(carries_no_date(s, url), (cid, group))
            self.assertNotIn(y, rec, (cid, group))  # a reading year is not kept beside the month: it would be printed as a year
            self.assertIn(rec[read], months_read(text), (cid, group, rec[read]))
        self.assertGreater(n, 0)

    def test_every_record_of_a_page_with_no_date_says_when_it_was_read_and_has_read_and_no_other_record_does(self):
        for cid, group, s, rec, y, read, text, url in self.records():
            version = group == "size" and re.search(r"version of (\d{4}) read in", rec["n"])
            expect = carries_no_date(s, url) and not version
            if expect:
                self.assertTrue(months_read(text), (cid, group, "a page that carries no date says when it was read"))
            self.assertEqual(read in rec, expect, (cid, group, s))
            if version:  # the year of the version, not the year it was read
                self.assertEqual(rec[y], int(version.group(1)), (cid, group))

    def test_a_typical_size_from_a_baltic_service_page_is_named_in_the_size_note_with_the_month_the_page_was_read(self):
        n = 0
        for cid, c in CLASSES.items():
            z = c["size"]
            if not (z.get("typicalUrl") or "").startswith(BALTIC_SERVICE_PAGES):
                continue
            n += 1
            m = re.search(r"services page, read in ((?:%s) \d{4})" % "|".join(MONTHS), z["n"])
            self.assertTrue(m, (cid, "the size note names the service page of the typical size and when it was read"))
            self.assertEqual(z["typicalRead"], months_read(m.group(0)).pop(), cid)
        self.assertGreater(n, 4)

    BRACKET_WITH_A_YEAR = re.compile(r"\([A-Z][^(),]*, \d{4}\)")

    def test_no_note_names_a_page_with_a_bare_year_in_brackets(self):
        """A page that carries no date is named with the month it was read, "(Valemax, read in November 2026)": a bracket such as "(Suezmax, 2026)" would
        read as the page's own year. Every string of the file is read, the notes of the size bands and of the standard vessels among them."""
        def strings(v):
            if isinstance(v, str):
                yield v
            elif isinstance(v, list):
                for x in v:
                    yield from strings(x)
            elif isinstance(v, dict):
                for x in v.values():
                    yield from strings(x)
        found = [t for c in CLASSES.values() for t in strings(c) if self.BRACKET_WITH_A_YEAR.search(t)]
        self.assertEqual(found, [])
        # the form the rule refuses, and the form the notes use
        self.assertTrue(self.BRACKET_WITH_A_YEAR.search("The beam is Wikipedia's (Suezmax, 2026)."))
        self.assertFalse(self.BRACKET_WITH_A_YEAR.search("Wikipedia (Valemax, read in November 2026)"))
        self.assertFalse(self.BRACKET_WITH_A_YEAR.search("its Guide to Market Benchmarks (December 2025)"))

    def test_the_guide_the_ship_manager_and_the_atlas_keep_a_year(self):
        kept = [(cid, group) for cid, group, s, rec, y, read, text, url in self.records() if not carries_no_date(s, url)]
        self.assertGreater(len(kept), 20)
        for cid, group, s, rec, y, read, text, url in self.records():
            if not carries_no_date(s, url):
                self.assertIsInstance(rec[y], int, (cid, group))
                self.assertNotIn(read, rec, (cid, group))
        # the Baltic Capesize vessel's page is read, not dated: its figures print "read 2026" (the date of the change is a route record's, below)
        std = CLASSES["capesize"]["std"]
        self.assertEqual((std["s"], std.get("read"), "y" in std), ("baltic", "2026-11", False))
        # the Wilhelmsen page says when it was updated, and the guide the year of its version
        self.assertEqual(CLASSES["vlgc"]["size"]["y"], 2024)
        self.assertEqual(CLASSES["vlgc"]["std"]["y"], 2025)

    def test_the_date_a_note_gives_for_a_baltic_vessel_is_held_by_a_route_record(self):
        """The Capesize note says the vessel moved on 2 Jan 2026. That date is on none of the saved Baltic pages: it is the date the route records
        give for the Baltic's C5TC index (data/freight/routes.json, `since`), which the test reads."""
        m = re.search(r"effective (\d{1,2}) ([A-Z][a-z]{2}) (\d{4})", CLASSES["capesize"]["notes"])
        self.assertTrue(m)
        iso = f"{m.group(3)}-{[x[:3] for x in MONTHS].index(m.group(2)) + 1:02d}-{int(m.group(1)):02d}"
        held = [i for r in load("data", "freight", "routes.json") for i in (r.get("definition") or {}).get("index") or [] if i.get("since") == iso]
        self.assertTrue(held, f"no index of a route record has since {iso}")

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


def saved_path(names):
    return next((p for p in map(saved_pages.find, names) if p), None)


def saved_page(names):
    p = saved_path(names)
    if p is None:
        return None
    with open(p, encoding="utf-8") as f:
        t = re.sub(r"(?s)<(script|style)[^>]*>.*?</\1>", "", f.read())
    return squash(html.unescape(re.sub(r"<[^>]+>", "", t)))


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

    def test_a_page_that_carries_no_date_has_the_month_it_was_read_and_no_other_page_has_it(self):
        for cid, where, p in self.pages():
            self.assertEqual("read" in p, carries_no_date(p["s"], p["url"]), (cid, where, p["url"]))

    def test_a_page_that_says_when_it_was_updated_has_that_date_in_every_record_that_rests_on_it(self):
        """The Wilhelmsen page shows "Updated 22. Feb 2024": its pages say `updated`, its size bands print that year, its quotations carry the date, and
        the saved copy (when this machine holds it) shows it."""
        url = "https://wilhelmsen.com/ship-management/technical-management/lpg-vessel-management"
        dates = {p["updated"] for cid, where, p in self.pages() if p["url"] == url}
        self.assertEqual(len(dates), 1, dates)
        iso = dates.pop()
        for cid, where, p in self.pages():
            if p["url"] == url:
                self.assertEqual(list(set(DATE_FIELDS) & set(p)), ["updated"], (cid, where))
        sized = [cid for cid, c in CLASSES.items() if c["size"].get("url") == url]
        self.assertTrue(sized)
        for cid in sized:
            self.assertEqual(CLASSES[cid]["size"]["y"], int(iso[:4]), cid)
        for q in QUOTATIONS:
            if q["address"] == url:
                self.assertEqual(q["updated"], iso, q["class"])
        for names in (["wilhelmsen.html"],):
            path = saved_path(names)
            if path:
                with open(path, encoding="utf-8") as f:
                    self.assertIn(f'datetime="{iso}"', f.read())

    def test_a_quotation_of_a_dated_page_quotes_the_date_the_page_shows(self):
        n = 0
        for q in QUOTATIONS:
            if "published" in q or "updated" in q:
                n += 1
                self.assertTrue(q.get("dateQuotation"), (q["class"], q["field"], q["address"]))
                page = saved_page(q["saved"]) if "saved" in q else None
                if page is not None:
                    self.assertIn(squash(q["dateQuotation"]), page, (q["class"], q["address"]))
        self.assertGreater(n, 5)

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

    def test_a_sentence_about_the_atlas_rules_says_only_what_the_code_applies_to_the_class(self):
        """Every statement with a page "Atlas rules" says "Does not transit laden", "Transits laden" or that no restriction (no draught limit) is
        applied, and the code agrees: routing.py bars the classes of NO_PANAMA and NO_SUEZ and no other from a canal, and the draught rule of
        vessel_rules.py names straits, never a canal. No statement says that the Atlas compares or checks a ship against a limit."""
        barred = {"panama": routing_set("NO_PANAMA"), "suez": routing_set("NO_SUEZ")}
        n = 0
        for cid, c in CLASSES.items():
            self.assertFalse({"panama", "suez"} & set(VR.avoids(cid)), f"{cid}: the draught rule is for straits")
            for field, i, text, pages in statements(cid):
                self.assertNotRegex(text, r"(?i)\bThe Atlas (compares|checks|tests|calculates|computes)\b", (cid, field, text))
                if not field.startswith("canals."):
                    self.assertNotIn("atlas", [p["s"] for p in pages], (cid, field))
                    continue
                canal = field.split(".")[1]
                none = re.search(r"(?i)no restriction applied by the Atlas rules|the Atlas rules apply no draught limit", text)
                bars = text.startswith("Does not transit laden")
                if any(p["s"] == "atlas" for p in pages):
                    n += 1
                    self.assertTrue(none or bars or text.startswith("Transits laden"), (cid, field, text))
                if none:
                    self.assertNotIn(cid, barred[canal], f"{cid}: {canal}: the text says no restriction, the rules bar the class")
                if text.startswith("Transits laden"):
                    self.assertNotIn(cid, barred[canal], (cid, canal))
        self.assertGreater(n, 30)

    def test_no_statement_gives_the_limit_of_a_ship_to_a_lock(self):
        """The Panamax article gives 32.3 m as the greatest width of a ship in the original locks and 51.25 m as the greatest beam of a New Panamax
        ship; the locks themselves are wider (33.5 m and 55 m). A statement never says that a ship is wider than the locks, or that a lock has a beam."""
        for cid in CLASSES:
            for field, i, text, pages in statements(cid):
                self.assertNotRegex(text, r"(?i)(original|Neopanamax|New Panamax) locks \(\d", (cid, field, text))
                self.assertNotRegex(text, r"(?i)\b(than|within|beam of|width of) the (original|Neopanamax) locks\b", (cid, field, text))
                self.assertNotRegex(text, r"(?i)\d m of the (original|Neopanamax) locks", (cid, field, text))
        panama = [t for cid in CLASSES for f, i, t, _ in statements(cid) if f == "canals.panama"]
        self.assertTrue([t for t in panama if "greatest width of a ship in the original locks" in t])
        self.assertTrue([t for t in panama if "greatest beam of a New Panamax ship" in t])

    def test_a_route_that_has_ended_is_named_with_the_date_the_route_record_gives(self):
        """The statement of the handy tanker names the Baltic's routes of 30,000 t: one of them has ended, and the sentence says it with the date of
        its record (data/freight/routes.json), read from the file: a route that ends later is caught here."""
        routes = {r["id"]: r for r in load("data", "freight", "routes.json")}
        for cid in CLASSES:
            for field, i, text, pages in statements(cid):
                for code in ROUTE_CODE.findall(text):
                    d = (routes.get(code) or {}).get("definition") or {}
                    if d.get("state") == "ended":
                        y, m, day = d["stateDate"].split("-")
                        self.assertIn(f"{int(day)} {MONTHS[int(m) - 1]} {y}", text, (cid, field, code))
                        self.assertRegex(text, rf"{code}[^;]*\b(ceased|ended)\b", (cid, field, code))
                    elif d:
                        self.assertNotRegex(text, rf"{code}[^;]*\b(ceased|ended)\b", (cid, field, code))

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
        """The link between a statement and its page: each quotation is looked for on the saved copy of its page. The copies are on the machine that
        read the pages (SAVED_PAGES names their folders, see saved_pages.py) and are not in the repository, so on GitHub's machines this test finds none
        and is skipped: there the suite holds only what needs no page (each figure of a statement is in the quotations of that statement, the Baltic's quotations are in the
        route definitions of data/freight/routes.json). The comparison of the quotations with the pages is then made by hand, at the January reading
        of the pages (docs/UPDATING.md); METHODOLOGY.md says the same."""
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
            self.skipTest(saved_pages.message(*sorted({n for q in QUOTATIONS for n in q.get("saved", [])})))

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


def words_of_saved_page(path):
    """The text of a saved page for the comparison of words: scripts and styles dropped, tags removed without a space, entities read."""
    with open(path, encoding="utf-8") as f:
        t = re.sub(r"(?s)<(script|style)[^>]*>.*?</\1>", "", f.read())
    return " ".join(html.unescape(re.sub(r"<[^>]+>", "", t)).replace("\xa0", " ").split())


def records_of(quotations):
    """(name, sentence, address, passages) of every record of the fixture. The records that quote the atlas's own route definitions (`checkedAgainst`) are
    held like the others: the definitions are the Baltic Exchange's text as the atlas holds it."""
    for q in quotations:
        yield f"{q['class']}.{q['field']}.{q['index']}", q["sentence"], q["address"], q["quotations"]


def strings_of(value, name):
    if isinstance(value, dict):
        for k, v in value.items():
            yield from strings_of(v, f"{name}.{k}")
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from strings_of(v, f"{name}.{i}")
    elif isinstance(value, str):
        yield name, value


def texts_beside_passages(classes, quotations):
    """(name, text, address, passages) of every text of six words or more of the vessel file beside every page that the fixture quotes."""
    pages = {}
    for q in quotations:
        pages.setdefault(q["address"], []).extend(q["quotations"])
    for c in classes:
        for name, text in strings_of(c, c["id"]):
            if not text.startswith("http") and len(run_words(text)) > MAX_SHARED:
                for address, passages in pages.items():
                    yield name, text, address, passages


class NoTextOfAVesselPageCopiesItsPage(unittest.TestCase):
    """The rule of shared_text_runs.py for the vessel pages: a statement shares no run of more than MAX_SHARED words with the passage quoted for it in
    the fixture, nor, where the page is saved on the machine, with the saved page, whatever the page, unless its publisher lets its text be reused; and no
    other text of the vessel file (a size note, a note of a class) shares such a run with any passage of the fixture."""
    # statements as they stood before they were restated: each shares a long run with its quotation (the mutation of this test)
    COPIES = [
        ("The large dimensions and deep draughts of capesize vessels mean that only the largest deep-water terminals can accommodate them",
         "The large dimensions and deep draughts of such vessels mean that only the largest deep-water terminals can accommodate them."),
        ("With a maximum draught of between 22 and 23 m while loaded, Valemax ships are limited only to a few deepwater ports in Brazil, Europe and China",
         "With a maximum draught of between 22 and 23 metres (72 and 75 ft) while loaded, the ships are limited only to a few deepwater ports in Brazil, Europe and China."),
        ("Because of their size, supertankers often cannot enter port fully loaded: they can take on their cargo at offshore platforms and single-point moorings",
         "These ships can take on their cargo at offshore platforms and single-point moorings."),
        ("Aframax tankers can serve most ports in the world and are optimal for short- to medium-haul crude oil transportation",
         "Due to their favorable size, Aframax tankers can serve most ports in the world."),
    ]

    # other statements as they stood before they were restated, each in its place (class, field, index)
    FORMER_STATEMENTS = [
        ("vlgc", "constraints", 0, "Very Large Gas Carriers are LPG vessels of 70,000 cbm and above, usually fully refrigerated and employed on long-haul "
                                   "trade routes, particularly from the US and Middle East Gulf to Asia"),
        ("mgc", "constraints", 0, "Mid-size gas carriers are fully refrigerated LPG ships of 25,000 to 50,000 cbm, commonly used for intra-regional routes "
                                  "within the Americas or Asia and medium-haul cross-trades in the North Sea and Europe"),
        ("chemical-tanker", "constraints", 1, "The Baltic's chemical and agricultural oil assessments are basis 5,000 mt or 10,000 mt shipments, and 40,000 "
                                              "mt for vegetable oils, more than the 35,000 dwt at the upper end of the range given for oceangoing chemical "
                                              "tankers"),
        ("handy-tanker", "constraints", 0, "The Baltic's TC6, TC23 and TD18 routes carry 30,000 t of clean petroleum products or fuel oil; TC9, which "
                                           "carried the same, ceased from 24 December 2025"),
    ]
    # two size notes: (class, the words of the note today, the words they replace)
    FORMER_NOTES = [
        ("newcastlemax", "and about 185,000 dwt for the biggest ship the port can admit",
         "the largest vessel able to enter the port at about 185,000 dwt"),
        ("chemical-tanker", "the size of oceangoing chemical tankers runs from", "oceangoing chemical tankers range from"),
    ]

    @classmethod
    def setUpClass(cls):
        cls.entries = [q for q in QUOTATIONS if q["address"].startswith("https://en.wikipedia.org/wiki/")]
        cls.built = load("data", "freight", "vessel-classes.json")

    def test_the_fixture_holds_wikipedia_statements_to_check(self):
        self.assertGreater(len(self.entries), 30)
        self.assertGreater(len({q["class"] for q in self.entries}), 10)

    def test_no_statement_shares_a_run_of_six_words_with_the_passage_quoted_for_it(self):
        self.assertEqual(copies(records_of(QUOTATIONS)), [])

    def test_no_text_of_the_vessel_file_shares_a_run_of_six_words_with_a_passage_of_the_fixture(self):
        items = list(texts_beside_passages(self.built, QUOTATIONS))
        self.assertGreater(len({name for name, *_ in items}), 100)
        self.assertEqual(copies(items), [])

    def test_a_statement_that_copies_its_quotation_is_found(self):
        by = {q["sentence"]: q for q in QUOTATIONS}
        for sentence, quotation in self.COPIES:
            self.assertGreater(longest_shared_run(sentence, quotation)[0], MAX_SHARED, sentence)
            self.assertNotIn(sentence, by)  # the published statement is no longer this sentence
        self.assertLessEqual({quotation for _, quotation in self.COPIES}, {x for q in self.entries for x in q["quotations"]})

    def test_a_statement_put_back_as_it_stood_is_found_by_name(self):
        for cid, field, index, former in self.FORMER_STATEMENTS:
            records = copy.deepcopy(QUOTATIONS)
            put = [q for q in records if (q["class"], q["field"], q["index"]) == (cid, field, index)]
            self.assertTrue(put, (cid, field, index))
            for q in put:
                q["sentence"] = former
            self.assertEqual({line.split(":")[0] for line in copies(records_of(records))}, {f"{cid}.{field}.{index}"}, former)
            classes = copy.deepcopy(self.built)
            next(c for c in classes if c["id"] == cid)[field][index] = former
            found = copies(texts_beside_passages(classes, QUOTATIONS))
            self.assertEqual({line.split(":")[0] for line in found}, {f"{cid}.{field}.{index}"}, former)

    def test_a_size_note_put_back_as_it_stood_is_found_by_name(self):
        for cid, today, former in self.FORMER_NOTES:
            classes = copy.deepcopy(self.built)
            size = next(c for c in classes if c["id"] == cid)["size"]
            self.assertIn(today, size["n"], cid)
            size["n"] = size["n"].replace(today, former)
            found = copies(texts_beside_passages(classes, QUOTATIONS))
            self.assertEqual({line.split(":")[0] for line in found}, {f"{cid}.size.n"}, former)

    def test_no_statement_shares_a_run_of_six_words_with_a_saved_page_when_the_page_is_on_the_machine(self):
        """Run only where the pages are saved (saved_pages.py): none saved, skipped; some saved and some not, failed with the missing ones named."""
        records = [q for q in QUOTATIONS if "saved" in q and not may_be_quoted(q["address"])]
        paths = {q["address"]: saved_path(q["saved"]) for q in records}
        missing = sorted(a for a, p in paths.items() if p is None)
        if missing and len(missing) == len(paths):
            self.skipTest(saved_pages.message(*sorted({n for q in records for n in q["saved"]})))
        self.assertEqual(missing, [], "some saved pages are missing, so the comparison with them was not made")
        pages = {path: words_of_saved_page(path) for path in set(paths.values())}
        self.assertEqual(copies((f"{q['class']}.{q['field']}.{q['index']}", q["sentence"], q["address"], [pages[paths[q["address"]]]])
                                for q in records), [])

    def test_the_notice_row_of_the_ship_manager_speaks_of_the_test_of_its_own_statements(self):
        """The row of NOTICE.md says what this class checks for the statements of that page. No test compares every page of the atlas, so the row
        may not say or imply that one does."""
        with open(os.path.join(ROOT, "NOTICE.md"), encoding="utf-8") as f:
            row = next(line for line in f if line.startswith("| Natural Resources Canada (conversion factors), Wilhelmsen"))
        words = {5: "five"}[MAX_SHARED]
        self.assertIn(f"(a test holds each statement to runs of {words} words at most with the sentences quoted from the page)", row)
        self.assertNotIn("every page", row)


class TheLicenceTextsOfTheCanalPages(unittest.TestCase):
    """The registry says what the two canal pages' own terms say, in their words, with the address and the day they were read: the Panama Canal
    Authority's Terms of Use (copying for commercial purposes prohibited without express authorization: no download is offered, terms to be
    confirmed) and the EIA's "Copyrights and Reuse" page for the 2014 article."""
    PCA_TERMS = ["their copying, distribution, transmission, reproduction or publication for commercial or lucrative purposes is prohibited",
                 "requires prior express authorization from the Panama Canal Authority"]
    TERMS_SAVED = "pancanal-terms.txt"  # copies saved outside the repository, found through SAVED_PAGES
    EIA_SAVED = "eia_copyright.txt"
    RELEASE_SAVED = "page-2026-12-01.txt"

    @staticmethod
    def file_text(*parts):
        with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
            return squash(f.read())

    def saved_text(self, name):
        path = saved_pages.find(name)
        if path is None:
            return None
        with open(path, encoding="utf-8") as f:
            return squash(f.read())

    def test_the_panama_canal_authoritys_terms_are_quoted_with_their_address_and_date_and_no_download_is_offered(self):
        lic = SOURCES["pca-vessel-requirements"]["licence"]
        self.assertTrue(lic.rstrip().endswith("(terms to be confirmed)"))
        self.assertIn("https://pancanal.com/en/terms-of-use/, read on 25 November 2026", lic)
        quote = re.search(r'say: "(Copyright @ Panama Canal Authority 2021.*?requires prior express authorization from the Panama Canal Authority\.)" The atlas', lic)
        self.assertTrue(quote)
        for fragment in self.PCA_TERMS:
            self.assertIn(fragment, quote.group(1))
        for doc in ("METHODOLOGY.md", "NOTICE.md"):
            with open(os.path.join(ROOT, doc), encoding="utf-8") as f:
                text = re.sub(r"\s+", " ", f.read())
            for fragment in self.PCA_TERMS:
                self.assertIn(fragment, text, doc)
        self.assertNotIn("No licence stated", lic)
        for w in ("cites one figure", "copies no text", "offers no download"):
            self.assertIn(w, lic)
        # the registry's two copies and the generated table are one text
        copies = [s for s in load("pipeline", "freight", "sources_freight.json") if s["id"] == "pca-vessel-requirements"]
        self.assertEqual(copies[0]["licence"], lic)
        page = self.saved_text(self.TERMS_SAVED)
        if page is not None:
            self.assertIn(squash(quote.group(1)), page)

    def test_the_authoritys_statistics_page_carries_the_same_terms_as_its_release(self):
        """The two pages are on pancanal.com, under the terms of the site: the registry entry of the fiscal-year statistics quotes the same sentence and
        says what the atlas does with the page (cites the transits of one fiscal year as facts, with the address and the fiscal year, copies no text, offers
        no download), and its two copies are one text."""
        stats, release = SOURCES["pca-stats"]["licence"], SOURCES["pca-vessel-requirements"]["licence"]
        sentence = re.search(r'say: "(Copyright @ Panama Canal Authority 2021.*?requires prior express authorization from the Panama Canal Authority\.)"', release)
        self.assertTrue(sentence)
        self.assertIn(sentence.group(1), stats)
        self.assertIn("https://pancanal.com/en/terms-of-use/, read on 25 November 2026", stats)
        self.assertTrue(stats.rstrip().endswith("(terms to be confirmed)"))
        self.assertNotIn("No licence stated", stats)
        for w in ("cites the transits of one fiscal year", "with the page's address and the fiscal year", "copies no text", "offers no download"):
            self.assertIn(w, stats)
        copies = [s for s in load("pipeline", "freight", "sources_chokepoints.json") if s["id"] == "pca-stats"]
        self.assertEqual(copies[0]["licence"], stats)
        with open(os.path.join(ROOT, "NOTICE.md"), encoding="utf-8") as f:
            row = next(line for line in f if line.startswith("| Panama Canal Authority, Suez Canal Authority"))
        self.assertIn(SOURCES["pca-stats"]["url"], row)
        self.assertIn("the vessel pages and the Panama Canal page cite one figure of its news release", row)
        self.assertIn("the Panama Canal page cites the transits of fiscal year 2026 and its tonnage", row)

    def test_no_statement_and_no_registry_text_copies_a_run_of_six_words_of_the_authoritys_release_when_the_page_is_on_the_machine(self):
        """The registry says that the atlas "copies no text of" the Panama Canal Authority's news release of 14 June 2021 and cites one figure of it (the
        15.24 m draft): no statement of a vessel page, no limit of the Panama page, no text of the two registry entries of the Authority (but the name of
        the entry, which is the title of the page it links) and no line of the NOTICE row shares a run of more than five words with the saved release.
        The quotation of the fixture is the release's own sentence and stays word for word: it is the passage the figure is held to."""
        # the release's words stand in the fixture only: the sentence is read from there, and so are the phrase and the tail the checks look for
        quoted = [x for q in QUOTATIONS for x in q["quotations"] if "15.24 meters (50 feet) draft" in x]
        self.assertTrue(quoted)
        self.assertEqual(len(set(quoted)), 1, "the fixture quotes the release's sentence the same way under every statement")
        sentence = quoted[0]
        tail = sentence.split("draft, ", 1)[1].rstrip(".")
        phrase = " ".join(tail.split()[1:4])
        self.assertEqual(len(phrase.split()), 3, "the fixture's quotation of the release is unchanged")
        copy = "the 15.24 m draft that the Panama Canal Authority offers, " + tail
        self.assertGreater(longest_shared_run(copy, sentence)[0], MAX_SHARED)
        texts = {f"{cid} {field}": text for cid in CLASSES for field, i, text, pages in statements(cid)}
        for passage in load("pipeline", "freight", "chokepoints.json"):
            if passage["id"] == "panama":
                texts["panama limits"] = passage["limits"]
        for entry in ("pca-vessel-requirements", "pca-stats"):
            for field in ("licence", "update", "access", "use"):
                texts[f"registry {entry} {field}"] = SOURCES[entry][field]
        with open(os.path.join(ROOT, "NOTICE.md"), encoding="utf-8") as f:
            texts["NOTICE row"] = next(line for line in f if line.startswith("| Panama Canal Authority, Suez Canal Authority"))
        for where, text in texts.items():
            self.assertNotIn(phrase, text, where)
        page, = saved_pages.require(self, self.RELEASE_SAVED)
        with open(page, encoding="utf-8") as f:
            release = f.read()
        self.assertIn(" ".join(tail.split()[1:]), release)
        for where, text in texts.items():
            n, run = longest_shared_run(text, release)
            self.assertLessEqual(n, MAX_SHARED, f"{where}: {n} words in common with the release: {run!r}")

    def test_the_eia_article_carries_the_eias_own_statement(self):
        lic = SOURCES["sca-rules"]["licence"]
        quote = re.search(r'read on 25 November 2026\): "(U\.S\. government publications.*?\(Oct 2008\)\."?)" The same page', lic)
        self.assertTrue(quote)
        self.assertNotIn("No licence stated", lic)
        self.assertIn("public domain and are not subject to copyright protection", quote.group(1))
        # the same words as the entries that already quote the EIA's page
        for other in ("eia-spot", "eia-steo-security"):
            self.assertIn("U.S. government publications are in the public domain and are not subject to copyright protection.", SOURCES[other]["licence"])
        self.assertIn("17 September 2014", lic)
        copies = [s for s in load("pipeline", "freight", "sources_freight.json") if s["id"] == "sca-rules"]
        self.assertEqual(copies[0]["licence"], lic)
        page = self.saved_text(self.EIA_SAVED)
        if page is not None:
            self.assertIn(squash(quote.group(1)), page)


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


class TheAtlasOwnBounds(unittest.TestCase):
    """The tile "Size range" credits the source of the band: where the note of the band says that the band, or one end of it, is the atlas's own, the
    record says it too (`s` atlas for the whole band, `own` "lower" or "upper" for one end), so that no page is credited with a bound it does not
    give. What the note says of the TYPICAL size being the atlas's says nothing of the band."""

    @staticmethod
    def said(note):
        """What a note of a band says is the atlas's: "band" for the whole of it, else the set of its ends ("lower", "upper")."""
        sentences = [x for x in re.split(r"(?:(?<=\.)|(?<=\.\)))\s+(?=[A-Z(])", note) if not x.startswith(("The typical size", "Typical size"))]
        number = r"(\d{1,3}(?:,\d{3})+)"
        # the figures of the sentences that speak for a page: a bound the atlas starts or ends the class at is the page's when the page gives it
        page = {x for t in sentences if not t.startswith("The Atlas") for x in re.findall(number, t)}
        ends = set()
        for t in sentences:
            if re.match(r"An Atlas convention:|The band(, .*?,)? is an Atlas convention", t):
                return "band"
            m = re.match(r"The (lower|upper) end, .*? is an Atlas convention", t)
            if m:
                ends.add(m.group(1))
            elif "Atlas convention" in t:
                raise AssertionError(f"a sentence on an Atlas convention that this test does not read: {t}")
            if t.startswith("The Atlas"):
                for verb, end in ((r"starts (?:the class|it) at", "lower"), (r"ends (?:the class|it) at", "upper")):
                    ends.update(end for x in re.findall(f"{verb} {number}", t) if x not in page)
        return ends

    def test_a_note_that_says_a_bound_is_the_atlas_has_a_record_that_says_it(self):
        found = {}
        for cid, c in CLASSES.items():
            z = c["size"]
            said = self.said(z["n"])
            self.assertIn(z.get("own"), (None, "lower", "upper"), cid)
            if z["s"] == "atlas":
                self.assertNotIn("own", z, cid)  # the whole band carries the label already
                continue
            self.assertNotEqual(said, "band", cid)
            self.assertEqual({z["own"]} if "own" in z else set(), said, (cid, "the end the note says is the atlas's, and no other"))
            if said:
                found[cid] = z["own"]
        self.assertEqual(found, {"capesize": "lower", "lng": "lower", "vlgc": "upper"})

    def test_the_rule_reads_the_band_and_not_the_typical_size(self):
        for cid in ("panamax", "supramax", "chemical-tanker", "mgc", "container"):
            self.assertEqual(self.said(CLASSES[cid]["size"]["n"]), set(), cid)
        self.assertEqual(self.said(CLASSES["newcastlemax"]["size"]["n"]), "band")
        self.assertEqual(self.said("The Atlas starts the class at 85,000 dwt and ends it at 200,000 dwt, where its next band starts. Wikipedia gives 80,000 dwt."),
                         {"lower", "upper"})
        # either verb names the class or says "it"
        self.assertEqual(self.said("Wikipedia gives 80,000 dwt. The Atlas starts it at 85,000 dwt."), {"lower"})
        self.assertEqual(self.said("Wikipedia gives 80,000 dwt. The Atlas ends the class at 190,000 dwt."), {"upper"})

    def test_the_four_classes_whose_band_is_the_atlas_in_whole_or_in_part(self):
        nc = CLASSES["newcastlemax"]["size"]
        self.assertEqual((nc["s"], nc.get("y"), "url" in nc, "read" in nc, "own" in nc), ("atlas", 2026, False, False, False))
        # the typical size keeps its page
        self.assertEqual((nc["typicalS"], nc["typicalUrl"]), ("wikipedia", "https://en.wikipedia.org/wiki/Bulk_carrier"))
        self.assertRegex(nc["typicalRead"], MONTH)
        for cid, source, end in (("capesize", "wikipedia", "lower"), ("lng", "wikipedia", "lower"), ("vlgc", "wilhelmsen-lpg-sizes", "upper")):
            z = CLASSES[cid]["size"]
            self.assertEqual((z["s"], z.get("own")), (source, end), cid)
            self.assertTrue(z["url"].startswith("https://"), cid)
        built = {c["id"]: c for c in load("data", "freight", "vessel-classes.json")}
        for cid in ("newcastlemax", "capesize", "lng", "vlgc"):
            self.assertEqual(built[cid]["size"], CLASSES[cid]["size"], cid)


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


class TheSpeedOfAClass(unittest.TestCase):
    """The laden speed is the atlas's: a table entry for most classes, the default of speed() for a class with no entry."""

    BUILT = {c["id"]: c for c in load("data", "freight", "vessel-classes.json")}

    def test_a_class_with_no_entry_says_it_has_the_default_and_a_class_with_one_says_it_was_assumed_for_it(self):
        no_entry = [c for c in self.BUILT if c not in VR.SPEED]
        self.assertTrue(no_entry, "every class has an entry: the default is unused and this test has nothing to say")
        for cid, c in self.BUILT.items():
            note = c["speed"]["n"]
            self.assertEqual(c["speed"]["v"], VR.speed(cid), cid)
            self.assertEqual(note, c["speedNote"], cid)
            self.assertIn("not a measured speed", note, cid)
            if cid in VR.SPEED:
                self.assertIn("typical laden service speed of the class", note, cid)
                self.assertNotIn("default", note, cid)
            else:
                self.assertEqual(c["speed"]["v"], VR.speed("no-such-class"), f"{cid}: the speed is the default's")
                self.assertIn("default laden service speed", note, cid)
                self.assertNotIn("typical laden service speed of the class", note, cid)

    def test_the_classes_with_no_entry_are_named_in_the_methodology_as_having_the_default(self):
        with open(os.path.join(ROOT, "METHODOLOGY.md"), encoding="utf-8") as f:
            doc = " ".join(f.read().split())
        no_entry = [c for c in self.BUILT if c not in VR.SPEED]
        self.assertIn(f"{VR.speed('no-such-class'):g} kn for a class that has no entry of its own", doc)
        for cid in no_entry:
            self.assertIn(self.BUILT[cid]["name"].lower(), doc.lower(), cid)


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
