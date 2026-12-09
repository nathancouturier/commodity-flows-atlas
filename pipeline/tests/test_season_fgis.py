"""The reader of the yearly export grain inspection files (pipeline/season/fgis.py), the three caches it writes and the builder of the pace files
(pipeline/season/pace.py), on a fixture cut from two of the files.

The fixture pipeline/tests/fixtures/fgis_sample.csv holds rows (some columns of them) of the files CY2025 and CY2026 as the Federal Grain Inspection
Service published them: a week that lives in two calendar-year files (the Thursday 2026-01-01), a week split between two marketing years (the
Thursday 2025-09-04 for corn and soybeans, 2025-06-05 for wheat), certificates dated in the first days of a marketing year, Thursdays with no sorghum row
(among them the file's latest Thursday), rows of grains that the pages do not use, and the column names with a trailing space ("HT ", "BCFM "). The test splits it
by the year of the certificate date into two files, as the host does. The listing page fixture (fgis_listing.html) is cut from the answer of the host.

No count of weeks, years or rows is typed: every expected value is computed here by a naive loop from the fixture. The mutations at the end each break one
rule of the modules and name the test that must then fail.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_season_fgis.py"
"""
import contextlib
import csv
import datetime
import hashlib
import io
import os
import re
import shutil
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "season"))
sys.path.insert(0, os.path.join(ROOT, "pipeline"))

import fgis  # noqa: E402
import pace  # noqa: E402
from common import fetch  # noqa: E402

FIXTURES = os.path.join(ROOT, "pipeline", "tests", "fixtures")
SAMPLE = os.path.join(FIXTURES, "fgis_sample.csv")
LISTING_PAGE = os.path.join(FIXTURES, "fgis_listing.html")
READ = "2026-12-08"
FOUR = tuple(g for _p, g, _m in pace.PAGES)


def sha(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def tree_hashes(folder):
    return {n: sha(os.path.join(folder, n)) for n in sorted(os.listdir(folder))}


def naive_rows(path):
    """The rows of a file as dicts with stripped column names, by the csv module alone."""
    with open(path, newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        reader.fieldnames = [c.strip() for c in reader.fieldnames]
        return list(reader)


def iso(day):
    return f"{day[:4]}-{day[4:6]}-{day[6:]}"


def header_of(path):
    with open(path, newline="", encoding="utf-8-sig") as fh:
        return next(csv.reader(fh))


def write_csv(path, rows, header=None):
    header = header or list(rows[0])
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, quoting=csv.QUOTE_ALL, lineterminator="\n")
        w.writerow(header)
        for r in rows:
            w.writerow([r[h] for h in header])


class Case(unittest.TestCase):
    """A temporary folder with the fixture split into the two calendar-year files, and the listing."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.rows = naive_rows(SAMPLE)
        self.header = [c.strip() for c in header_of(SAMPLE)]
        self.files = {}
        for cy in sorted({int(r["Cert Date"][:4]) for r in self.rows}):
            path = os.path.join(self.tmp, f"CY{cy}.csv")
            write_csv(path, [r for r in self.rows if int(r["Cert Date"][:4]) == cy], self.header)
            self.files[cy] = path
        with open(LISTING_PAGE, encoding="utf-8") as fh:
            self.listing = fgis.parse_listing(fh.read())

    def cache_of(self, years=None):
        cache = fgis.empty_cache()
        for cy in years or sorted(self.files):
            problems, cache = fgis.accept_year(cache, cy, self.files[cy], self.listing, READ)
            self.assertEqual(problems, [], cy)
        return cache

    def folder(self, name):
        path = os.path.join(self.tmp, name)
        os.makedirs(path, exist_ok=True)
        return path

    def step(self, cache_dir, out_dir, cy, path):
        """What the weekly step does with a new file, in this order: read and check it, and only when nothing is refused write the caches and the pace
        files. Returns the problems."""
        cache = fgis.load_cache(cache_dir)
        problems, new = fgis.accept_year(cache, cy, path, self.listing, READ)
        if not problems:
            fgis.write_cache(new, cache_dir)
            pace.write(pace.build(new), out_dir)
        return problems

    def seeded(self):
        """Caches and pace files on disk, built from the two files of the fixture: (cache folder, pace folder)."""
        cache_dir, out_dir = self.folder("cache"), self.folder("pace")
        cache = self.cache_of()
        fgis.write_cache(cache, cache_dir)
        pace.write(pace.build(cache), out_dir)
        return cache_dir, out_dir


class Listing(unittest.TestCase):
    def setUp(self):
        with open(LISTING_PAGE, encoding="utf-8") as fh:
            self.html = fh.read()

    def test_every_link_of_the_list_gives_its_year_and_the_text_the_page_gives(self):
        got = fgis.parse_listing(self.html)
        naive = {}
        for item in re.findall(r"<li>(.*?)</li>", self.html):
            year = re.search(r"CY(\d{4})\.csv", item).group(1)
            naive[year] = item.split("(last updated ")[1].split(")</a>")[0]
        self.assertEqual(got, dict(sorted(naive.items())))
        self.assertTrue(all(re.fullmatch(r"\d{4}", y) for y in got))
        self.assertTrue(all(re.fullmatch(r"\d+/\d+/\d{4} \d+:\d{2}:\d{2} [AP]M", t) for t in got.values()), "the text is kept as the page gives it, with no time zone")

    def test_a_page_with_no_year_file_is_an_error(self):
        for page in ("", "<html><body>Service unavailable</body></html>", "<ul><li><a href='notes.csv'>notes</a></li></ul>"):
            with self.assertRaises(fgis.SeasonError):
                fgis.parse_listing(page)

    def test_the_table_of_carrier_codes_is_the_one_the_pages_quote(self):
        cells = [re.sub(r"\s+", " ", re.sub(r"<[^>]+>|&nbsp;", " ", c)).strip() for c in re.findall(r"<span[^>]*>(.*?)</span>", self.html, re.S)]
        pairs = list(zip(cells[2::2], cells[3::2]))
        self.assertEqual(sorted(code for _name, code in pairs), sorted(str(i) for i in range(1, len(pairs) + 1)))
        quoted = ", ".join(f"{name} {code}" for name, code in sorted(pairs, key=lambda p: int(p[1])))
        self.assertIn("SHIP 1", quoted)
        self.assertEqual(quoted, "SHIP 1, RAIL (SINGLE LOT) 2, RAIL (CU-SUM) 3, TRUCK 4, BARGE 5, CONTAINER 6, OTHER 7, RAIL (COMPOSITE) 8")

    def test_the_listing_fixture_names_no_person_and_no_address(self):
        self.assertNotIn("@", self.html)
        self.assertNotIn("mailto", self.html.lower())


class Reader(Case):
    def test_the_names_of_the_columns_are_stripped(self):
        self.assertTrue(any(c != c.strip() for c in header_of(SAMPLE)), "the fixture keeps a name with a trailing space")
        got = fgis.read_year(self.files[2026])
        self.assertTrue(got.grain_rows)

    def test_the_facts_of_the_whole_file_are_those_of_a_naive_pass(self):
        for cy, path in self.files.items():
            rows = naive_rows(path)
            got = fgis.read_year(path)
            self.assertEqual(got.rows, len(rows))
            self.assertEqual(got.tonnes, sum(float(r["Metric Ton"]) for r in rows))
            self.assertEqual(got.pounds, sum(float(r["Pounds"]) for r in rows))
            self.assertEqual(got.through, iso(max(r["Thursday"] for r in rows)))
            self.assertEqual(sorted(got.cert_years), [cy])
            self.assertEqual(len(got.grain_rows), len([r for r in rows if r["Grain"] in FOUR]))

    def test_through_is_the_latest_thursday_of_the_whole_file_and_not_of_the_four_grains(self):
        other = [dict(r) for r in naive_rows(self.files[2026])]
        extra = dict(next(r for r in other if r["Grain"] == "CANOLA"))
        later = datetime.date.fromisoformat(iso(max(r["Thursday"] for r in other))) + datetime.timedelta(days=7)
        extra["Thursday"] = later.strftime("%Y%m%d")
        extra["Cert Date"] = (later - datetime.timedelta(days=1)).strftime("%Y%m%d")
        write_csv(os.path.join(self.tmp, "x.csv"), other + [extra], self.header)
        got = fgis.read_year(os.path.join(self.tmp, "x.csv"))
        self.assertEqual(got.through, later.isoformat())
        self.assertTrue(all(t[0] < got.through for t in got.grain_rows), "no row of the four grains is on that Thursday")

    def test_a_file_that_starts_with_the_mark_of_a_byte_order_is_read(self):
        path = os.path.join(self.tmp, "bom.csv")
        with open(self.files[2025], "rb") as fh, open(path, "wb") as out:
            out.write(b"\xef\xbb\xbf" + fh.read())
        self.assertEqual(fgis.read_year(path).rows, fgis.read_year(self.files[2025]).rows)

    def test_a_file_that_lacks_a_named_column_is_refused_and_the_column_is_named(self):
        for name in fgis.REQUIRED:
            header = [h for h in self.header if h != name]
            path = os.path.join(self.tmp, "missing.csv")
            write_csv(path, [{h: r[h] for h in header} for r in self.rows], header)
            with self.assertRaises(fgis.SeasonError) as e:
                fgis.read_year(path)
            self.assertIn(name, str(e.exception))

    def test_an_html_page_saved_as_csv_is_refused(self):
        for page in ("<!DOCTYPE html>\n<html><head><title>Error</title></head><body>no</body></html>\n", "  <html><body>Service unavailable</body></html>"):
            path = os.path.join(self.tmp, "page.csv")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(page)
            with self.assertRaises(fgis.SeasonError) as e:
                fgis.read_year(path)
            self.assertIn("HTML", str(e.exception))

    def test_a_file_without_a_row_or_with_a_row_that_is_not_readable_is_refused(self):
        path = os.path.join(self.tmp, "empty.csv")
        write_csv(path, [], self.header)
        with self.assertRaises(fgis.SeasonError):
            fgis.read_year(path)
        for column, value in (("Thursday", "2026-01-01"), ("Cert Date", "20261340"), ("Metric Ton", "many"), ("Metric Ton", "-5"), ("MKT YR", "26")):
            rows = [dict(r) for r in self.rows]
            next(r for r in rows if r["Grain"] == "CORN")[column] = value
            write_csv(path, rows, self.header)
            with self.assertRaises(fgis.SeasonError, msg=(column, value)):
                fgis.read_year(path)

    def check_tonnes_must_agree_with_pounds(self):
        """The check that the mutation 'no tolerance check' breaks: a file whose tonnes differ from its pounds is refused."""
        for factor in (2.0, 0.5, 2204.62):
            rows = [dict(r) for r in self.rows]
            for r in rows:
                r["Metric Ton"] = str(int(float(r["Metric Ton"]) * factor))
            path = os.path.join(self.tmp, "weights.csv")
            write_csv(path, rows, self.header)
            with self.assertRaises(fgis.SeasonError, msg=factor):
                fgis.read_year(path)

    def test_a_file_whose_tonnes_differ_from_its_pounds_beyond_the_tolerance_is_refused(self):
        self.check_tonnes_must_agree_with_pounds()

    def test_the_rounding_of_a_small_row_to_a_whole_tonne_is_within_the_tolerance(self):
        rows = [dict(r) for r in self.rows]
        small = rows[0]
        small["Pounds"] = "2000"   # 0.9 t, given as 1 t
        small["Metric Ton"] = "1"
        path = os.path.join(self.tmp, "small.csv")
        write_csv(path, rows, self.header)
        self.assertEqual(fgis.read_year(path).bad_rows, 0)
        self.assertLessEqual(abs(1 - 2000 / fgis.POUNDS_PER_TONNE), fgis.ROW_TOLERANCE_T)

    def test_the_tolerances_are_those_of_the_files_measured(self):
        for cy, path in self.files.items():
            got = fgis.read_year(path)
            self.assertLess(abs(got.tonnes - got.pounds / fgis.POUNDS_PER_TONNE), fgis.TOTAL_TOLERANCE * got.tonnes)
        self.assertLess(fgis.TOTAL_TOLERANCE, 0.01)
        self.assertGreaterEqual(fgis.ROW_TOLERANCE_T, 0.5, "a row is given in whole tonnes: half a tonne of rounding")


class Weekly(Case):
    def test_the_weekly_sums_equal_a_naive_sum_by_grain_marketing_year_and_thursday(self):
        for cy, path in self.files.items():
            naive = {}
            for r in naive_rows(path):
                if r["Grain"] in FOUR:
                    key = (r["MKT YR"], r["Grain"], iso(r["Thursday"]))
                    naive[key] = naive.get(key, 0) + int(r["Metric Ton"])
            got = fgis.weekly_rows(fgis.read_year(path).grain_rows, cy)
            self.assertEqual(got, sorted((cy, my, g, t, v) for (my, g, t), v in naive.items()))

    def test_the_monthly_sums_equal_a_naive_sum_by_the_month_of_the_certificate(self):
        for cy, path in self.files.items():
            naive = {}
            for r in naive_rows(path):
                if r["Grain"] in FOUR:
                    key = (int(r["Cert Date"][:4]), int(r["Cert Date"][4:6]), r["Grain"])
                    naive[key] = naive.get(key, 0) + int(r["Metric Ton"])
            self.assertEqual(fgis.monthly_rows(fgis.read_year(path).grain_rows), sorted((y, m, g, v) for (y, m, g), v in naive.items()))

    def test_the_monthly_cache_sums_equal_the_weekly_ones_for_each_calendar_year(self):
        cache = self.cache_of()
        for cy in self.files:
            self.assertEqual(sum(r[4] for r in cache.weekly if r[0] == cy), sum(r[3] for r in cache.monthly if r[0] == cy))
        # the same on the tracked cache, whatever state the weekly job leaves it in
        tracked = fgis.load_cache()
        for cy in {r[0] for r in tracked.weekly}:
            self.assertEqual(sum(r[4] for r in tracked.weekly if r[0] == cy), sum(r[3] for r in tracked.monthly if r[0] == cy), cy)

    def test_a_week_can_live_in_two_files_and_the_pace_file_sums_them(self):
        cache = self.cache_of()
        split = "2026-01-01"
        in_two = [(g, my) for g, my in {(r[2], r[1]) for r in cache.weekly if r[3] == split}
                  if len({r[0] for r in cache.weekly if r[3] == split and r[2] == g and r[1] == my}) == 2]
        self.assertTrue(in_two, "the fixture holds a week that lives in two files")
        doc = pace.build(cache)
        for g, my in in_two:
            page = next(p for p, gr, _m in pace.PAGES if gr == g)
            year = next(y for y in doc[page]["my"] if y["k"] == my)
            first = datetime.date.fromisoformat(year["first"])
            i = (datetime.date.fromisoformat(split) - first).days // 7
            both = sum(r[4] for r in cache.weekly if r[3] == split and r[2] == g and r[1] == my)
            self.assertEqual(year["w"][i], round(both / 1000, 1))

    def test_a_week_split_between_two_marketing_years_gives_each_its_own_part(self):
        cache = self.cache_of()
        days = [("CORN", "2025-09-04"), ("WHEAT", "2025-06-05")]
        for grain, thursday in days:
            parts = {r[1]: r[4] for r in cache.weekly if r[2] == grain and r[3] == thursday}
            self.assertEqual(len(parts), 2, "two marketing years share the week of " + thursday)
            naive = {}
            for r in naive_rows(self.files[2025]):
                if r["Grain"] == grain and iso(r["Thursday"]) == thursday:
                    naive[r["MKT YR"]] = naive.get(r["MKT YR"], 0) + int(r["Metric Ton"])
            self.assertEqual(parts, naive)
            page = next(p for p, g, _m in pace.PAGES if g == grain)
            newer = max(parts)
            year = next(y for y in pace.build(cache)[page]["my"] if y["k"] == newer)
            self.assertEqual(year["first"], thursday, "a certificate of the first days of the year is in its first week")
            self.assertEqual(year["w"][0], round(parts[newer] / 1000, 1))


class Replace(Case):
    def check_a_year_is_replaced_not_appended(self):
        cache = self.cache_of()
        again = fgis.read_year(self.files[2025])
        out = fgis.replace_year(cache, 2025, fgis.weekly_rows(again.grain_rows, 2025), fgis.monthly_rows(again.grain_rows))
        self.assertEqual(out.weekly, cache.weekly)
        self.assertEqual(out.monthly, cache.monthly)
        shorter = [r for r in cache.weekly if r[0] == 2025][:3]
        out = fgis.replace_year(cache, 2025, shorter, [])
        self.assertEqual([r for r in out.weekly if r[0] == 2025], shorter)
        self.assertEqual([r for r in out.weekly if r[0] != 2025], [r for r in cache.weekly if r[0] != 2025])
        self.assertEqual([r for r in out.monthly if r[0] == 2025], [])
        self.assertEqual(len(cache.weekly), len(self.cache_of().weekly), "the cache given is not changed")

    def test_the_rows_of_one_calendar_year_are_replaced_and_no_other_year_moves(self):
        self.check_a_year_is_replaced_not_appended()

    def test_reading_the_same_file_twice_leaves_the_cache_files_byte_identical(self):
        cache_dir, _out = self.seeded()
        before = tree_hashes(cache_dir)
        self.assertEqual(self.step(cache_dir, self.folder("pace"), 2026, self.files[2026]), [])
        self.assertEqual(tree_hashes(cache_dir), before)
        self.assertEqual(fgis.write_cache(fgis.load_cache(cache_dir), cache_dir), [], "a file is written only when it differs")

    def test_the_cache_files_have_sorted_rows_a_trailing_newline_and_no_clock(self):
        cache_dir, _out = self.seeded()
        for name in (fgis.WEEKLY_NAME, fgis.MONTHLY_NAME):
            with open(os.path.join(cache_dir, name), newline="", encoding="utf-8") as fh:
                text = fh.read()
            self.assertTrue(text.endswith("\n") and not text.endswith("\n\n"))
            lines = text.splitlines()[1:]
            self.assertEqual(lines, sorted(lines, key=lambda l: [int(x) if x.isdigit() else x for x in l.split(",")]))
        with open(os.path.join(cache_dir, fgis.META_NAME), encoding="utf-8") as fh:
            text = fh.read()
        self.assertTrue(text.endswith("}\n"))
        self.assertIn('\n "listed": {\n  "2025":', text, "indent of one space")
        self.assertEqual(fgis.load_cache(cache_dir).meta["read"], READ)


class Refused(Case):
    """A new file that check_new refuses leaves the caches and the pace files byte-identical."""

    def refused(self, cy, path, reason):
        cache_dir, out_dir = self.seeded()
        before = (tree_hashes(cache_dir), tree_hashes(out_dir))
        problems = fgis.check_new(cy, path, fgis.load_cache(cache_dir), self.listing)
        self.assertTrue(problems and any(reason in p for p in problems), (reason, problems))
        self.assertEqual(self.step(cache_dir, out_dir, cy, path), problems)
        self.assertEqual((tree_hashes(cache_dir), tree_hashes(out_dir)), before)
        return problems

    def test_a_file_whose_tonnes_differ_from_its_pounds_is_refused(self):
        rows = [dict(r) for r in self.rows if r["Cert Date"].startswith("2026")]
        for r in rows:
            r["Metric Ton"] = str(int(r["Metric Ton"]) * 2)
        path = os.path.join(self.tmp, "heavy.csv")
        write_csv(path, rows, self.header)
        self.refused(2026, path, "differ from its pounds")

    def test_a_file_without_a_named_column_is_refused(self):
        header = [h for h in self.header if h != "Thursday"]
        path = os.path.join(self.tmp, "nothursday.csv")
        write_csv(path, [{h: r[h] for h in header} for r in self.rows if r["Cert Date"].startswith("2026")], header)
        self.refused(2026, path, "Thursday")

    def test_an_html_page_saved_as_csv_is_refused(self):
        path = os.path.join(self.tmp, "page.csv")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("<!DOCTYPE html><html><body>Maintenance</body></html>")
        self.refused(2026, path, "HTML")

    def test_a_file_with_less_than_half_the_rows_of_the_cache_for_its_year_is_refused(self):
        mine = [r for r in self.rows if r["Cert Date"].startswith("2026")]
        thursdays = sorted({(r["MKT YR"], r["Grain"], r["Thursday"]) for r in mine if r["Grain"] in FOUR})
        keep = {t for t in thursdays[: len(thursdays) // 2 - 1]}
        few = [r for r in mine if (r["MKT YR"], r["Grain"], r["Thursday"]) in keep or r["Grain"] not in FOUR]
        path = os.path.join(self.tmp, "cut.csv")
        write_csv(path, few, self.header)
        self.refused(2026, path, "fewer than half")

    def test_a_file_whose_latest_thursday_is_older_than_the_cache_is_refused(self):
        mine = [r for r in self.rows if r["Cert Date"].startswith("2026")]
        latest = max(r["Thursday"] for r in mine)
        old = [r for r in mine if r["Thursday"] != latest]
        self.assertTrue(old)
        path = os.path.join(self.tmp, "old.csv")
        write_csv(path, old, self.header)
        # the rows stay above half so that only the date can refuse the file
        cache = self.cache_of()
        problems = fgis.check_new(2026, path, cache, self.listing)
        self.assertEqual([p for p in problems if "earlier" in p], [p for p in problems if "fewer than half" not in p])
        cache_dir, out_dir = self.seeded()
        before = (tree_hashes(cache_dir), tree_hashes(out_dir))
        self.assertTrue([p for p in self.step(cache_dir, out_dir, 2026, path) if "earlier" in p])
        self.assertEqual((tree_hashes(cache_dir), tree_hashes(out_dir)), before)

    def test_a_file_of_a_year_the_listing_does_not_name_or_with_certificates_of_another_year_is_refused(self):
        path = self.files[2026]
        self.assertTrue(any("not in the listing" in p for p in fgis.check_new(2026, path, fgis.empty_cache(), {"2025": "x"})))
        self.assertTrue(any("holds certificates dated in 2025" in p for p in fgis.check_new(2026, self.files[2025], fgis.empty_cache(), self.listing)))

    def test_a_good_file_is_accepted_and_changes_only_what_it_changes(self):
        cache_dir, out_dir = self.seeded()
        rows = [dict(r) for r in self.rows if r["Cert Date"].startswith("2026")]
        for r in rows:
            if r["Grain"] == "CORN":
                r["Metric Ton"] = str(int(r["Metric Ton"]) + 1)
                r["Pounds"] = str(int(float(r["Pounds"]) + fgis.POUNDS_PER_TONNE))
                break
        path = os.path.join(self.tmp, "revised.csv")
        write_csv(path, rows, self.header)
        other = tree_hashes(cache_dir)
        self.assertEqual(self.step(cache_dir, out_dir, 2026, path), [])
        cache = fgis.load_cache(cache_dir)
        self.assertEqual(cache.weekly, sorted(cache.weekly))
        self.assertEqual([r for r in cache.weekly if r[0] == 2025], [r for r in self.cache_of().weekly if r[0] == 2025])
        self.assertNotEqual(tree_hashes(cache_dir)[fgis.WEEKLY_NAME], other[fgis.WEEKLY_NAME])


class Weeks(unittest.TestCase):
    @staticmethod
    def naive_first(year, month):
        day = datetime.date(year, month, 1)
        while day.weekday() != 3:
            day += datetime.timedelta(days=1)
        return day

    @staticmethod
    def naive_last(year, month):
        """The first Thursday on or after the last day of the marketing year that begins on the 1st of ``month`` of ``year``."""
        day = datetime.date(year + 1, month, 1) - datetime.timedelta(days=1)
        while day.weekday() != 3:
            day += datetime.timedelta(days=1)
        return day

    def check_the_week_one_rule(self):
        for _page, _grain, month in pace.PAGES:
            for year in range(2015, 2031):
                k = f"{year % 100:02d}{(year + 1) % 100:02d}"
                self.assertEqual(pace.marketing_year_first(k, month), self.naive_first(year, month), (k, month))
                self.assertEqual(pace.marketing_year_last(k, month), self.naive_last(year, month), (k, month))
                self.assertEqual(pace.marketing_year_first(k, month).weekday(), 3)

    def test_week_one_ends_on_the_first_thursday_on_or_after_the_first_day_of_the_marketing_year(self):
        self.check_the_week_one_rule()

    def test_the_table_of_the_pages_is_the_one_of_the_marketing_years_of_the_four_grains(self):
        self.assertEqual({p: (g, m) for p, g, m in pace.PAGES},
                         {"wheat": ("WHEAT", 6), "corn": ("CORN", 9), "soybeans": ("SOYBEANS", 9), "sorghum": ("SORGHUM", 9)})

    def test_the_last_week_of_a_year_ends_on_the_thursday_the_next_year_begins_unless_the_last_day_is_that_thursday(self):
        for _page, _grain, month in pace.PAGES:
            for year in range(2015, 2031):
                k, before = f"{year % 100:02d}{(year + 1) % 100:02d}", f"{(year - 1) % 100:02d}{year % 100:02d}"
                last_day = datetime.date(year, month, 1) - datetime.timedelta(days=1)
                last, first = pace.marketing_year_last(before, month), pace.marketing_year_first(k, month)
                if last_day.weekday() == 3:
                    self.assertEqual((last, first), (last_day, last_day + datetime.timedelta(days=7)))
                else:
                    self.assertEqual(last, first, "the week that holds the last days of a year and the first of the next is the last and the first week")


class Pace(Case):
    def build(self):
        return pace.build(self.cache_of())

    def naive_weeks(self, cache, grain, k, first, last):
        by = {}
        for _cy, kk, g, t, mt in cache.weekly:
            if g == grain and kk == k:
                by[t] = by.get(t, 0) + mt
        out, day = [], first
        while day <= last:
            out.append(by.get(day.isoformat(), 0))
            day += datetime.timedelta(days=7)
        return out

    def check_the_series_run_to_through_with_zero_weeks(self):
        cache = self.cache_of()
        through = max(iso(r["Thursday"]) for r in self.rows)
        self.assertEqual(cache.meta["through"], through)
        for page, grain, month in pace.PAGES:
            doc = pace.build(cache)[page]
            self.assertEqual(doc["through"], through)
            for year in doc["my"]:
                first = datetime.date.fromisoformat(year["first"])
                last = Weeks.naive_last(first.year if first.month >= month else first.year - 1, month)
                end = min(last, datetime.date.fromisoformat(through))
                expected = self.naive_weeks(cache, grain, year["k"], first, end)
                self.assertEqual(year["w"], [round(v / 1000, 1) for v in expected], (page, year["y"]))
                self.assertEqual(year["done"], datetime.date.fromisoformat(through) >= last)
        sorghum = pace.build(cache)["sorghum"]["my"][-1]
        self.assertFalse(any(r[2] == "SORGHUM" and r[3] == through for r in cache.weekly), "no sorghum row in the latest week of the fixture")
        self.assertEqual(sorghum["w"][-1], 0, "a week with no row of the grain is 0")
        cum = [sum(sorghum["w"][: i + 1]) for i in range(len(sorghum["w"]))]
        self.assertEqual(cum[-1], cum[-2], "the sorghum cumulative of the latest week equals the one of the week before")

    def test_every_series_runs_to_through_a_week_with_no_row_of_the_grain_is_zero_and_sorghum_stands_still(self):
        self.check_the_series_run_to_through_with_zero_weeks()

    def test_the_marketing_years_listed_are_those_whose_first_day_is_in_the_cache_and_has_begun(self):
        cache = self.cache_of()
        earliest = min(r[0] for r in cache.weekly)
        through = datetime.date.fromisoformat(cache.meta["through"])
        for page, grain, month in pace.PAGES:
            doc = pace.build(cache)[page]
            keys = {r[1] for r in cache.weekly if r[2] == grain}
            expected = sorted(k for k in keys if datetime.date(2000 + int(k[:2]), month, 1) >= datetime.date(earliest, 1, 1)
                              and Weeks.naive_first(2000 + int(k[:2]), month) <= through)
            self.assertEqual([y["k"] for y in doc["my"]], expected, page)
            self.assertTrue(all(y["y"] == f"20{y['k'][:2]}/{y['k'][2:]}" for y in doc["my"]))

    def test_the_keys_of_a_file_and_no_other(self):
        doc = self.build()["corn"]
        self.assertEqual(list(doc), ["id", "s", "grain", "u", "dp", "through", "read", "listed", "my", "n"])
        self.assertEqual((doc["id"], doc["s"], doc["grain"], doc["u"], doc["dp"]), ("corn", "usda-fgis", "CORN", "kt", 1))
        self.assertEqual((doc["read"], doc["listed"]), (READ, self.listing["2026"]))
        self.assertEqual(list(doc["my"][0]), ["y", "k", "first", "w", "done"])

    def test_the_notes_say_what_the_counts_are_and_what_they_are_not(self):
        doc = self.build()["wheat"]
        for phrase in ("inspections for export", "not sales and not customs exports", "ship, rail, truck, barge, container, other", "(IW, I, PS)", "(BU, SA)",
                       "seven days or fewer of it (fewer unless its first day is a Friday)"):
            self.assertIn(phrase, doc["n"].replace("Inspections for export", "inspections for export"))
        self.assertNotIn("@", doc["n"])
        for word in ("shipments", "shipped", "loaded", "sold"):
            self.assertNotIn(word, doc["n"].lower())

    def test_a_date_that_is_not_a_thursday_is_refused(self):
        cache = self.cache_of()
        meta = dict(cache.meta, through="2026-11-27")
        with self.assertRaises(fgis.SeasonError):
            pace.build(fgis.Cache(cache.weekly, cache.monthly, meta))

    def test_a_week_that_is_not_on_the_weeks_of_the_marketing_year_is_refused(self):
        cache = self.cache_of()
        listed = {y["k"] for y in pace.build(cache)["corn"]["my"]}
        row = next(r for r in cache.weekly if r[2] == "CORN" and r[1] in listed)
        moved = (datetime.date.fromisoformat(row[3]) + datetime.timedelta(days=1)).isoformat()
        weekly = [r if r is not row else (row[0], row[1], row[2], moved, row[4]) for r in cache.weekly]
        with self.assertRaises(fgis.SeasonError):
            pace.build(fgis.Cache(weekly, cache.monthly, cache.meta))


class Months(unittest.TestCase):
    @staticmethod
    def cache(years, missing=(), grains=("CORN", "SOYBEANS")):
        monthly = []
        for y in years:
            for m in range(1, 13):
                if (y, m) in missing:
                    continue
                for g in grains:
                    monthly.append((y, m, g, 1000 * (y - 2000) + 37 * m * (1 if g == "CORN" else 3) + (5000 if m == 3 else 0)))
        return fgis.Cache([], monthly, {"through": "2027-06-03"})

    def test_the_mean_of_the_shares_of_the_five_latest_complete_years_sums_to_one_hundred(self):
        cache = self.cache(range(2018, 2028))
        got = pace.months_block(cache, "CORN", "2027-06-03")
        used = [y for y in range(2018, 2027)][-5:]
        self.assertEqual((got["from"], got["to"]), (used[0], used[-1]), "the year of `through` is not complete")
        shares = []
        for y in used:
            vals = [next(r[3] for r in cache.monthly if r[:3] == (y, m, "CORN")) for m in range(1, 13)]
            shares.append([100 * v / sum(vals) for v in vals])
        mean = [sum(s[m] for s in shares) / len(shares) for m in range(12)]
        self.assertEqual(len(got["v"]), 12)
        self.assertEqual(round(sum(got["v"]), 6), 100.0)
        for a, b in zip(got["v"], mean):
            self.assertLessEqual(abs(a - b), 0.1 + 1e-9)
            self.assertEqual(a, round(a, 1))
        self.assertIn("derived by the atlas from the dates of the certificates", got["n"])

    def test_a_year_with_a_month_missing_is_not_complete(self):
        cache = self.cache(range(2018, 2027), missing={(2024, 7)})
        got = pace.months_block(cache, "CORN", "2027-06-03")
        self.assertNotIn(2024, range(got["from"], got["to"] + 1) if got["to"] - got["from"] == 4 else [])
        self.assertEqual(pace.complete_years(cache, 2027), [y for y in range(2018, 2027) if y != 2024])

    def test_a_month_in_which_one_grain_has_no_row_counts_when_another_grain_has_one(self):
        cache = self.cache(range(2018, 2027))
        cache = fgis.Cache([], [r for r in cache.monthly if not (r[2] == "SOYBEANS" and r[1] == 5)], cache.meta)
        self.assertEqual(len(pace.complete_years(cache, 2027)), 9)
        got = pace.months_block(cache, "SOYBEANS", "2027-06-03")
        self.assertEqual(got["v"][4], 0.0)

    def test_no_complete_year_gives_no_block(self):
        self.assertIsNone(pace.months_block(self.cache([2026], missing={(2026, 1)}), "CORN", "2027-06-03"))

    def test_the_shares_are_rounded_so_that_they_sum_to_one_hundred(self):
        for values in ([1] * 12, [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12], [1000003, 7, 5, 3, 3, 3, 3, 3, 3, 3, 3, 3]):
            got = pace.one_decimal_shares(values)
            self.assertEqual(round(sum(got), 6), 100.0)
            for g, v in zip(got, values):
                self.assertLessEqual(abs(g - 100 * v / sum(values)), 0.1 + 1e-9)


class Files(Case):
    def test_the_pace_files_are_written_once_and_a_second_run_changes_no_byte(self):
        out = self.folder("pace")
        cache = self.cache_of()
        self.assertEqual(sorted(pace.write(pace.build(cache), out)), sorted(p + ".json" for p, _g, _m in pace.PAGES))
        before = tree_hashes(out)
        self.assertEqual(pace.write(pace.build(cache), out), [])
        self.assertEqual(tree_hashes(out), before)
        for name in os.listdir(out):
            with open(os.path.join(out, name), encoding="utf-8") as fh:
                text = fh.read()
            self.assertTrue(text.endswith("}\n") and "\n" not in text[:-1])

    def test_the_command_line_builds_the_files_from_the_caches_alone(self):
        cache_dir, out_dir = self.seeded()
        fresh = self.folder("fresh")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(pace.main(["--cache-dir", cache_dir, "--out-dir", fresh]), 0)
        self.assertEqual(tree_hashes(fresh), tree_hashes(out_dir))

    def test_an_empty_cache_is_refused_by_the_command_line(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(pace.main(["--cache-dir", self.folder("empty"), "--out-dir", self.folder("o")]), 1)

    def test_the_modules_read_no_clock_and_download_only_through_the_shared_downloader(self):
        for name in ("fgis.py", "pace.py"):
            with open(os.path.join(ROOT, "pipeline", "season", name), encoding="utf-8") as fh:
                text = fh.read()
            for bad in ("datetime.now", "utcnow", ".today(", "time.time(", "urllib.request", "urlopen(", "requests.get(", "requests.Session("):
                self.assertNotIn(bad, text, f"{name}: {bad}")
        with open(os.path.join(ROOT, "pipeline", "season", "fgis.py"), encoding="utf-8") as fh:
            self.assertIn("from common import fetch", fh.read())


class FakeFetch:
    """The downloader of common/fetch.py as the first load sees it: answers from the fixtures, and records the requests."""

    FetchError = fetch.FetchError

    def __init__(self, files, listing_html, robots=None):
        self.files, self.listing_html, self.robots = files, listing_html, robots
        self.calls = []

    def get_text(self, url, *, min_interval=None, attempts=None, **_k):
        self.calls.append(("get_text", url, min_interval, attempts))
        if url.endswith("/robots.txt"):
            if self.robots is None:
                raise fetch.FetchError("HTTP 404 for fgisonline.ams.usda.gov/robots.txt")
            return self.robots
        return self.listing_html

    def download(self, url, dest, *, kind=None, min_bytes=1, attempts=None, resume=False, min_interval=None, **_k):
        self.calls.append(("download", url, min_interval, attempts, resume))
        cy = int(re.search(r"CY(\d{4})\.csv$", url).group(1))
        shutil.copyfile(self.files[cy], dest)
        return os.path.getsize(dest)


class FirstLoad(Case):
    def fake(self, **kw):
        with open(LISTING_PAGE, encoding="utf-8") as fh:
            return FakeFetch(self.files, fh.read(), **kw)

    def run_first_load(self, fake, stage, cache_dir, years=None):
        with contextlib.redirect_stdout(io.StringIO()):
            return fgis.first_load(stage, fetch=fake, years=years or (min(self.files), max(self.files)), read=READ, cache_dir=cache_dir)

    def test_the_requests_are_the_robots_file_the_listing_and_each_year_file_one_at_a_time_five_seconds_apart(self):
        fake = self.fake()
        stage, cache_dir = self.folder("raw"), self.folder("cache")
        self.run_first_load(fake, stage, cache_dir)
        kinds = [(c[0], c[1]) for c in fake.calls]
        self.assertEqual(kinds[0], ("get_text", fgis.ROBOTS))
        self.assertEqual(kinds[1], ("get_text", fgis.LISTING))
        self.assertEqual(kinds[2:], [("download", fgis.FILE_URL.format(year=y)) for y in sorted(self.files)])
        for call in fake.calls:
            self.assertGreaterEqual(call[2], 5)
            self.assertEqual(call[3], 2, "one retry after a refusal, then stop")
        self.assertTrue(all(c[4] for c in fake.calls if c[0] == "download"), "downloads resume")
        for y in self.files:
            self.assertTrue(os.path.exists(os.path.join(stage, f"CY{y}.csv")))
        self.assertTrue(os.path.exists(os.path.join(stage, "listing.html")))

    def test_the_caches_are_those_of_the_files_and_a_file_already_there_is_not_asked_for_again(self):
        stage, cache_dir = self.folder("raw"), self.folder("cache")
        self.run_first_load(self.fake(), stage, cache_dir)
        before = tree_hashes(cache_dir)
        self.assertEqual(fgis.load_cache(cache_dir).weekly, self.cache_of().weekly)
        again = self.fake()
        self.run_first_load(again, stage, cache_dir)
        self.assertEqual([c[0] for c in again.calls if c[0] == "download"], [])
        self.assertEqual(tree_hashes(cache_dir), before, "a second run moves no byte")

    def test_a_robots_file_that_forbids_the_path_stops_the_host_before_any_request(self):
        fake = self.fake(robots="User-agent: *\nDisallow: /ExportGrainReport/\n")
        with self.assertRaises(fgis.HostStopped):
            self.run_first_load(fake, self.folder("raw"), self.folder("cache"))
        self.assertEqual([c[1] for c in fake.calls], [fgis.ROBOTS])

    def test_an_answer_that_is_a_web_page_in_place_of_the_robots_file_stops_the_host(self):
        fake = self.fake(robots="<html><body>Service unavailable</body></html>")
        with self.assertRaises(fgis.HostStopped):
            self.run_first_load(fake, self.folder("raw"), self.folder("cache"))

    def test_a_year_the_listing_does_not_name_is_not_requested(self):
        fake = self.fake()
        with self.assertRaises(fgis.SeasonError):
            self.run_first_load(fake, self.folder("raw"), self.folder("cache"), years=(2025, 2099))
        self.assertEqual([c for c in fake.calls if c[0] == "download"], [])

    def test_a_file_that_is_refused_stops_the_load_and_writes_no_cache(self):
        fake = self.fake()
        with open(self.files[2026], "w") as fh:
            fh.write("<html><body>x</body></html>")
        cache_dir = self.folder("cache")
        with self.assertRaises(fgis.SeasonError):
            self.run_first_load(fake, self.folder("raw"), cache_dir)
        self.assertEqual(os.listdir(cache_dir), [])

    def test_from_a_folder_on_disk_the_same_caches_are_built_without_a_request(self):
        stage, cache_dir = self.folder("raw"), self.folder("cache")
        self.run_first_load(self.fake(), stage, cache_dir)
        other = self.folder("other")
        with contextlib.redirect_stdout(io.StringIO()):
            fgis.from_dir(stage, READ, other)
        self.assertEqual(tree_hashes(other), tree_hashes(cache_dir))
        with contextlib.redirect_stdout(io.StringIO()), mock.patch.object(fetch, "request", side_effect=AssertionError("a request")):
            self.assertEqual(fgis.main(["--from-dir", stage, "--read", READ, "--cache-dir", self.folder("third")]), 0)

    def test_a_day_that_is_not_a_date_is_refused(self):
        for bad in (None, "", "08/12/2026", "2026-13-01"):
            with self.assertRaises((fgis.SeasonError, ValueError), msg=bad):
                fgis.first_load(self.folder("raw"), fetch=self.fake(), years=(2025, 2026), read=bad, cache_dir=self.folder("cache"))
            with self.assertRaises((fgis.SeasonError, ValueError), msg=bad):
                fgis.from_dir(self.folder("raw"), bad, self.folder("c"))


class Mutations(Case):
    """Each mutation breaks one rule of the modules and must make the named test fail: the test is run with the rule broken and must raise."""

    def must_fail(self, check, target, replacement):
        with mock.patch.object(target[0], target[1], replacement):
            with self.assertRaises(Exception, msg=f"{check.__name__} still passes with {target[1]} broken"):
                check()

    def case(self, cls, method):
        case = cls(method)
        case.setUp()
        self.addCleanup(case.tearDown)
        return getattr(case, method)

    def test_the_week_index_counted_from_the_first_of_january_fails_the_week_one_rule(self):
        def from_january(k, start_month):
            return Weeks.naive_first(2000 + int(k[:2]), 1)
        weeks = Weeks("check_the_week_one_rule")
        self.must_fail(weeks.check_the_week_one_rule, (pace, "marketing_year_first"), from_january)
        pace_case = self.case(Pace, "check_the_series_run_to_through_with_zero_weeks")
        self.must_fail(pace_case, (pace, "marketing_year_first"), from_january)

    def test_appending_instead_of_replacing_a_year_fails_the_replace_test(self):
        def append(cache, cy, weekly, monthly):
            return fgis.Cache(sorted(cache.weekly + list(weekly)), sorted(cache.monthly + list(monthly)), cache.meta)
        self.must_fail(self.case(Replace, "check_a_year_is_replaced_not_appended"), (fgis, "replace_year"), append)

    def test_dropping_the_tolerance_check_fails_the_tolerance_test(self):
        self.must_fail(self.case(Reader, "check_tonnes_must_agree_with_pounds"), (fgis, "check_tolerance"), lambda *a, **k: None)

    def test_summing_pounds_as_tonnes_fails_the_weekly_sum_test(self):
        case = self.case(Weekly, "test_the_weekly_sums_equal_a_naive_sum_by_grain_marketing_year_and_thursday")
        self.must_fail(case, (fgis, "row_tonnes"), lambda weight, pounds: pounds)

    def test_through_taken_per_grain_fails_the_sorghum_test(self):
        per_grain = lambda thursdays, through: datetime.date.fromisoformat(max(thursdays))
        case = self.case(Pace, "check_the_series_run_to_through_with_zero_weeks")
        self.must_fail(case, (pace, "grain_through"), per_grain)

    def test_a_missing_week_read_as_a_gap_instead_of_zero_fails_the_zero_week_test(self):
        gap = lambda by_week, key, thursday: by_week.get((key, thursday))
        case = self.case(Pace, "check_the_series_run_to_through_with_zero_weeks")
        self.must_fail(case, (pace, "fill_week"), gap)

    def test_the_unmutated_modules_pass_the_checks_the_mutations_break(self):
        for cls, name in ((Weeks, "check_the_week_one_rule"), (Replace, "check_a_year_is_replaced_not_appended"),
                          (Reader, "check_tonnes_must_agree_with_pounds"), (Pace, "check_the_series_run_to_through_with_zero_weeks")):
            self.case(cls, name)()


if __name__ == "__main__":
    unittest.main()
