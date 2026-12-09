"""The four pace files of the grain pages (data/commodities/pace/*.json) as they are published, against the caches they are built from.

The weekly job rewrites these files, so the test asserts only what holds for every state the job can leave: the registry id of the source, one file for each
page of the table in pipeline/season/pace.py, a `through` that is a Thursday and the same in the four files and in the meta file, `first` dates that are
Thursdays, weeks that are non-negative with one decimal and as many as the dates give, `done` true exactly when `through` is on or after the last Thursday of the
year, the sum of a finished year equal to the cache's sum for it within the rounding, the twelve shares of the months summing to 100, and, for a grain that has
no row in the last week of a year's series, a cumulative that does not move in that week. Every expected value is computed here by a naive loop from the cache
(pipeline/cache/fgis_weekly.csv, fgis_monthly.csv, fgis_meta.json); no count of weeks, years or tonnes is typed.

The check is one function, check_file(): the mutation of the last test (a file whose `through` is a Friday) must make it fail.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_pace_files.py"
"""
import copy
import csv
import datetime
import json
import os
import re
import sys
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "season"))
sys.path.insert(0, os.path.join(ROOT, "pipeline"))

import fgis  # noqa: E402
import pace  # noqa: E402

PACE_DIR = os.path.join(ROOT, "data", "commodities", "pace")
CACHE_DIR = os.path.join(ROOT, "pipeline", "cache")
DAY = datetime.timedelta(days=1)
WEEK = datetime.timedelta(days=7)


def read_json(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as fh:
        return json.load(fh)


def naive_cache():
    """The caches read by the csv and json modules alone: weekly rows, monthly rows and the meta."""
    with open(os.path.join(CACHE_DIR, "fgis_weekly.csv"), newline="", encoding="utf-8") as fh:
        weekly = [(int(r["cy"]), r["mkt_yr"], r["grain"], r["thursday"], int(r["mt"])) for r in csv.DictReader(fh)]
    with open(os.path.join(CACHE_DIR, "fgis_monthly.csv"), newline="", encoding="utf-8") as fh:
        monthly = [(int(r["year"]), int(r["month"]), r["grain"], int(r["mt"])) for r in csv.DictReader(fh)]
    return weekly, monthly, read_json("pipeline", "cache", "fgis_meta.json")


def thursday_on_or_after(day):
    while day.weekday() != 3:
        day += DAY
    return day


def decimals(x):
    text = repr(x)
    return len(text.split(".")[1]) if "." in text else 0


def check_file(case, name, doc, weekly, monthly, meta, registry):
    """Every rule of a published pace file, against the caches. Raises AssertionError at the first rule that does not hold."""
    page, grain, month = next((p, g, m) for p, g, m in pace.PAGES if p + ".json" == name)
    case.assertEqual(doc["id"], os.path.splitext(name)[0])
    case.assertIn(doc["s"], registry)
    case.assertEqual(doc["grain"], grain)
    case.assertEqual((doc["u"], doc["dp"]), ("kt", 1))
    through = datetime.date.fromisoformat(doc["through"])
    case.assertEqual(through.weekday(), 3, "`through` is a Thursday")
    case.assertEqual(doc["through"], meta["through"])
    case.assertEqual(doc["read"], meta["read"])
    case.assertEqual(doc["listed"], meta["listed"][str(max(int(y) for y in meta["listed"]))])
    earliest = min(r[0] for r in weekly)
    keys = sorted({r[1] for r in weekly if r[2] == grain})
    listed = []
    for k in keys:
        start = datetime.date(2000 + int(k[:2]), month, 1)
        if start >= datetime.date(earliest, 1, 1) and thursday_on_or_after(start) <= through:
            listed.append(k)
    case.assertEqual([y["k"] for y in doc["my"]], listed, "a marketing year is listed when its first day is in the cache and it has begun")
    for year in doc["my"]:
        k = year["k"]
        case.assertEqual(year["y"], f"20{k[:2]}/{k[2:]}")
        first = datetime.date.fromisoformat(year["first"])
        case.assertEqual(first.weekday(), 3, "`first` is a Thursday")
        start = datetime.date(2000 + int(k[:2]), month, 1)
        case.assertEqual(first, thursday_on_or_after(start), "week 1 ends on the first Thursday on or after the first day")
        last = thursday_on_or_after(datetime.date(2001 + int(k[:2]), month, 1) - DAY)
        case.assertEqual(year["done"], through >= last, "done exactly when `through` is on or after the last Thursday")
        end = min(last, through)
        grid, day = [], first
        while day <= end:
            grid.append(day)
            day += WEEK
        w = year["w"]
        case.assertEqual(len(w), len(grid), "as many weeks as the Thursdays from `first` to `through` or to the last Thursday")
        case.assertEqual(list(year), ["y", "k", "first", "w", "done"])
        by = {}
        for _cy, kk, g, t, mt in weekly:
            if g == grain and kk == k:
                by[t] = by.get(t, 0) + mt
        case.assertTrue(all(first <= datetime.date.fromisoformat(t) <= last and (datetime.date.fromisoformat(t) - first).days % 7 == 0 for t in by))
        for i, (day, v) in enumerate(zip(grid, w)):
            case.assertIsInstance(v, (int, float))
            case.assertGreaterEqual(v, 0)
            case.assertLessEqual(decimals(v), 1, "one decimal")
            case.assertLessEqual(abs(v - by.get(day.isoformat(), 0) / 1000), 0.05 + 1e-9, (page, k, i))
        if year["done"]:
            case.assertLessEqual(abs(sum(w) - sum(by.values()) / 1000), 0.05 * len(w) + 1e-9, "a finished year sums to the cache's sum within the rounding")
        # a grain with no row in the last week of the series stands still in that week
        if w and grid[-1].isoformat() not in by:
            case.assertEqual(w[-1], 0)
            cum = [sum(w[: i + 1]) for i in range(len(w))]
            if len(w) > 1:
                case.assertEqual(cum[-1], cum[-2])
    months = doc.get("months")
    complete = sorted(y for y in {r[0] for r in monthly} if len({r[1] for r in monthly if r[0] == y}) == 12 and y < through.year)
    if complete:
        case.assertIsNotNone(months)
        used = [y for y in complete[-pace.YEARS_FOR_MONTHS:] if sum(r[3] for r in monthly if r[0] == y and r[2] == grain) > 0]
        case.assertEqual((months["from"], months["to"]), (used[0], used[-1]))
        case.assertEqual(len(months["v"]), 12)
        case.assertTrue(all(0 <= v <= 100 for v in months["v"]))
        case.assertLessEqual(abs(sum(months["v"]) - 100), 0.1)
        shares = []
        for y in used:
            mt = [sum(r[3] for r in monthly if r[:3] == (y, m, grain)) for m in range(1, 13)]
            shares.append([100 * v / sum(mt) for v in mt])
        for m, v in enumerate(months["v"]):
            case.assertLessEqual(abs(v - sum(s[m] for s in shares) / len(shares)), 0.1 + 1e-9)
        case.assertIn("derived by the atlas from the dates of the certificates", months["n"])
    else:
        case.assertIsNone(months)
    case.assertIn("not sales and not customs exports", doc["n"])
    case.assertNotRegex(json.dumps(doc), r"@")


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.weekly, cls.monthly, cls.meta = naive_cache()
        cls.registry = {s["id"] for s in read_json("data", "sources.json")}
        cls.docs = {n: read_json("data", "commodities", "pace", n) for n in sorted(os.listdir(PACE_DIR))}


class Published(Base):
    def test_there_is_one_file_for_each_page_of_the_table_of_the_builder(self):
        self.assertEqual(sorted(self.docs), sorted(p + ".json" for p, _g, _m in pace.PAGES))

    def test_the_source_of_each_file_is_in_the_registry(self):
        for name, doc in self.docs.items():
            self.assertIn(doc["s"], self.registry, name)
            self.assertIn(doc["s"], {s["id"] for s in read_json("pipeline", "freight", "sources_season.json")})

    def test_through_is_a_thursday_and_the_same_in_the_four_files_and_in_the_meta_file(self):
        values = {doc["through"] for doc in self.docs.values()}
        self.assertEqual(values, {self.meta["through"]})
        self.assertEqual(datetime.date.fromisoformat(self.meta["through"]).weekday(), 3)

    def test_every_rule_holds_for_each_file(self):
        for name, doc in self.docs.items():
            with self.subTest(name):
                check_file(self, name, doc, self.weekly, self.monthly, self.meta, self.registry)

    def test_the_files_are_what_the_builder_gives_from_the_caches(self):
        built = pace.build(fgis.load_cache(CACHE_DIR))
        for name, doc in self.docs.items():
            self.assertEqual(doc, built[os.path.splitext(name)[0]], name)

    def test_the_cumulative_of_a_grain_with_no_row_in_the_last_week_does_not_move(self):
        """The sorghum case, computed on the cache by a naive loop: where the cache holds no row of the grain in the last week of the series, the week is 0."""
        for name, doc in self.docs.items():
            grain = doc["grain"]
            for year in doc["my"]:
                last = datetime.date.fromisoformat(year["first"]) + WEEK * (len(year["w"]) - 1)
                rows = [r for r in self.weekly if r[2] == grain and r[1] == year["k"] and r[3] == last.isoformat()]
                if not rows:
                    self.assertEqual(year["w"][-1], 0, (name, year["y"]))

    def test_the_note_on_the_first_week_is_true_of_every_year_listed(self):
        """The note says the first week of a marketing year holds seven days of it or fewer, seven exactly when its first day is a Friday, and that the files
        split that week between two marketing years otherwise. Computed here from the dates and from the cache, for every year of every file."""
        for name, doc in self.docs.items():
            _page, grain, month = next(p for p in pace.PAGES if p[0] + ".json" == name)
            self.assertIn("seven days or fewer", doc["n"])
            self.assertIn("unless its first day is a Friday", doc["n"])
            for year in doc["my"]:
                k = year["k"]
                start = datetime.date(2000 + int(k[:2]), month, 1)
                first = datetime.date.fromisoformat(year["first"])
                days = (first - start).days + 1   # the days of the year in week 1: Friday to Thursday, the year's first day to `first`
                self.assertTrue(1 <= days <= 7, (name, k))
                self.assertEqual(days == 7, start.weekday() == 4, (name, k, "seven days exactly when the first day is a Friday"))
                before = [r for r in self.weekly if r[2] == grain and r[3] == year["first"] and r[1] == f"{int(k[:2]) - 1:02d}{k[:2]}"]
                if days == 7:
                    self.assertEqual(before, [], (name, k, "no certificate of the year before in a week that holds seven days of this one"))

    def test_the_texts_of_the_files_speak_a_visitor_s_words(self):
        """What the site prints from a pace file is read by visitors: no word of the pipeline (the rule of test_release_gr4s.py, for these files)."""
        dev = re.compile(r"on disk|\bbuilder\b|\bcache\b|\bscript\b|\.py\b|the file lists", re.I)

        def texts(o):
            if isinstance(o, dict):
                for v in o.values():
                    yield from texts(v)
            elif isinstance(o, list):
                for v in o:
                    yield from texts(v)
            elif isinstance(o, str):
                yield o
        for name, doc in self.docs.items():
            for t in texts(doc):
                self.assertIsNone(dev.search(t), (name, t[:120]))

    def test_the_numbers_of_the_files_carry_no_address(self):
        for name in self.docs:
            with open(os.path.join(PACE_DIR, name), encoding="utf-8") as fh:
                self.assertNotIn("@", fh.read())


class Mutations(Base):
    """A file whose `through` is a Friday, and the other changes that the rules above must refuse."""

    def fails(self, name, doc):
        with self.assertRaises(AssertionError):
            check_file(self, name, doc, self.weekly, self.monthly, self.meta, self.registry)

    def test_a_file_whose_through_is_a_friday_is_refused(self):
        name = sorted(self.docs)[0]
        doc = copy.deepcopy(self.docs[name])
        doc["through"] = (datetime.date.fromisoformat(doc["through"]) + DAY).isoformat()
        self.fails(name, doc)

    def test_a_first_date_that_is_not_a_thursday_is_refused(self):
        name = sorted(self.docs)[0]
        doc = copy.deepcopy(self.docs[name])
        doc["my"][0]["first"] = (datetime.date.fromisoformat(doc["my"][0]["first"]) + DAY).isoformat()
        self.fails(name, doc)

    def test_a_week_too_many_or_too_few_is_refused(self):
        name = sorted(self.docs)[0]
        for change in (lambda w: w + [0.0], lambda w: w[:-1]):
            doc = copy.deepcopy(self.docs[name])
            doc["my"][-1]["w"] = change(doc["my"][-1]["w"])
            self.fails(name, doc)

    def test_a_negative_week_or_a_week_with_two_decimals_is_refused(self):
        name = sorted(self.docs)[0]
        for value in (-0.1, 12.34):
            doc = copy.deepcopy(self.docs[name])
            doc["my"][0]["w"][3] = value
            self.fails(name, doc)

    def test_a_year_that_is_not_done_when_it_is_or_the_reverse_is_refused(self):
        name = sorted(self.docs)[0]
        doc = copy.deepcopy(self.docs[name])
        doc["my"][0]["done"] = not doc["my"][0]["done"]
        self.fails(name, doc)

    def test_twelve_shares_that_do_not_sum_to_one_hundred_are_refused(self):
        name = sorted(self.docs)[0]
        doc = copy.deepcopy(self.docs[name])
        doc["months"]["v"][0] = round(doc["months"]["v"][0] + 0.5, 1)
        self.fails(name, doc)

    def test_a_source_that_is_not_in_the_registry_is_refused(self):
        name = sorted(self.docs)[0]
        doc = copy.deepcopy(self.docs[name])
        doc["s"] = "usda-fgis-weekly"
        self.fails(name, doc)

    def test_a_sorghum_week_that_moves_the_cumulative_where_no_row_exists_is_refused(self):
        name = "sorghum.json"
        doc = copy.deepcopy(self.docs[name])
        year = doc["my"][-1]
        year["w"][-1] = 5.0
        self.fails(name, doc)


if __name__ == "__main__":
    unittest.main()
