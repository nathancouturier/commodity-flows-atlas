"""The ECB's exchange rates for the price drawer: pipeline/prices/fx.py, pipeline/cache/fx/ecb-monthly.json, data/price-tools/fx-monthly.json.

Everything here reads tracked files (the committed cache and data file, one fixture, the price series) or builds its own input; no raw/, no network and no
file outside the repository.

The fixture, pipeline/tests/fixtures/eurofxref_hist_excerpt.csv, is a copy of rows of the real file eurofxref-hist.csv (newest first, all 41 columns, the
header as the ECB writes it, with its trailing comma): all the days of January 1999, of March 2005 and of April 2005, and the first three days of May 2005.
Its companion eurofxref_hist_excerpt_about.json says what it is. What the numbers of the fixture are, worked by hand (the rates are in the file):
  January 1999, USD: 20 daily rates; their sum is 23.2156, so the mean is 23.2156 / 20 = 1.16078 (five significant digits: 1.1608).
  January 1999, JPY: 20 daily rates; their sum is 2626.97, so the mean is 2626.97 / 20 = 131.3485 (five significant digits: 131.35).
  JPY per US dollar in January 1999, the quotient of the two monthly means: 131.3485 / 1.16078 = 2626.97 / 23.2156 = 113.1554; the mean of the 20 daily
    quotients is 113.1633: the two differ by 0.007%.
  March 2005: 21 days, CNY quoted on none of them (N/A): null. April 2005: 21 days, CNY quoted on all of them: sum 224.869, mean 224.869 / 21 = 10.70805.
  May 2005: three days only, so May is not a complete month and is not published.

The weekly step (fetch_prices.fetch_fx and the way main() records it) is tested with a mocked downloader: no request is made here, and a test that finds
one fails. The cache and the data file are moved into a temporary folder and the status module is a recorder, so nothing under data/_status is written.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_fx_ecb.py"
"""
import contextlib
import csv
import io
import json
import math
import os
import re
import sys
import tempfile
import time
import unittest
import zipfile
from datetime import date, datetime, timedelta, timezone
from unittest import mock

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "prices"))
sys.path.insert(0, os.path.join(ROOT, "pipeline"))

import fx  # noqa: E402
import fetch_prices as F  # noqa: E402
from common import fetch  # noqa: E402

FIXTURE = os.path.join(ROOT, "pipeline", "tests", "fixtures", "eurofxref_hist_excerpt.csv")
ABOUT = os.path.join(ROOT, "pipeline", "tests", "fixtures", "eurofxref_hist_excerpt_about.json")
COMMITTED_CACHE = os.path.join(ROOT, "pipeline", "cache", "fx", "ecb-monthly.json")
COMMITTED_DATA = os.path.join(ROOT, "data", "price-tools", "fx-monthly.json")


def read_text(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def read_bytes(path):
    with open(path, "rb") as fh:
        return fh.read()


FIXTURE_TEXT = read_text(FIXTURE)
FIXTURE_ROWS = fx.parse(FIXTURE_TEXT)


def own_values(month, column, text=FIXTURE_TEXT):
    """The daily rates of a column in a month of the fixture, by the csv module alone (not by fx.py): the quoted ones, in file order."""
    return [float(r[column]) for r in csv.DictReader(io.StringIO(text)) if r["Date"][:7] == month and r[column] not in ("N/A", "")]


# ---------------------------------------------------------------- a made file with the shape of the real one

HEADER = ["Date", "USD", "JPY", "GBP", "CNY", "INR", "AUD", "BRL"]
FIRST_DAY = {"CNY": "2005-04-01", "INR": "2009-01-01", "BRL": "2008-01-01"}  # where the real file starts quoting them


def made_rows(end="2026-11-30", step=1):
    """Rows as the file has them, newest first: one for each working day (every `step`-th one) from 1999-01-04 to `end`, with rates that
    wander a little. Each is a dict of text cells; N/A before a currency's first day."""
    days = []
    d = date(1999, 1, 4)
    last = date.fromisoformat(end)
    while d <= last:
        if d.weekday() < 5:
            days.append(d)
        d += timedelta(days=1)
    rows = []
    for i, d in enumerate(days):
        if i % step and d != days[-1]:
            continue
        iso = d.isoformat()
        wiggle = ((i * 7919) % 200) / 10000.0
        row = {"Date": iso, "USD": "%.4f" % (1.05 + wiggle), "JPY": "%.2f" % (120 + wiggle * 400), "GBP": "%.5f" % (0.7 + wiggle / 4)}
        row["AUD"] = "%.4f" % (1.6 + wiggle)
        for c in ("CNY", "INR", "BRL"):
            row[c] = "N/A" if iso < FIRST_DAY[c] else "%.4f" % ({"CNY": 7.5, "INR": 90.0, "BRL": 5.5}[c] + wiggle * 10)
        rows.append(row)
    rows.reverse()
    return rows


def to_text(rows, header=HEADER, trailing=True):
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(list(header) + ([""] if trailing else []))
    for r in rows:
        w.writerow([r.get(c, "N/A") for c in header] + ([""] if trailing else []))
    return out.getvalue()


def zip_of(path, text=None, name=fx.CSV_NAME, raw=None):
    if raw is not None:
        with open(path, "wb") as fh:
            fh.write(raw)
        return path
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(name, text)
    return path


def scale_month(rows, month, column, factor):
    out = []
    for r in rows:
        r = dict(r)
        if r["Date"][:7] == month and r[column] != "N/A":
            r[column] = repr(float(r[column]) * factor)
        out.append(r)
    return out


class Tmp(unittest.TestCase):
    """A folder for the zips, and the cache and the data file moved into it, so that the committed ones are never touched."""

    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self.tmp = self._dir.name
        self.cache = os.path.join(self.tmp, "cache", "ecb-monthly.json")
        self.data = os.path.join(self.tmp, "data", "fx-monthly.json")
        for name, path in (("CACHE", self.cache), ("DATA", self.data)):
            p = mock.patch.object(fx, name, path)
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(self._dir.cleanup)

    def zip(self, rows=None, text=None, name="x.zip", **kw):
        return zip_of(os.path.join(self.tmp, name), text if text is not None else to_text(rows), **kw)

    def seed(self, rows=None):
        """Make the cache from a good made file; returns the rows."""
        rows = rows or made_rows()
        fx.update_from_zip(self.zip(rows, name="seed.zip"), read="2026-12-01")
        return rows

    def refused(self, path, pattern=None):
        before = read_bytes(self.cache) if os.path.exists(self.cache) else None
        with self.assertRaises(fx.FxRefused) as cm:
            fx.update_from_zip(path, read="2026-12-02")
        if pattern:
            self.assertRegex(str(cm.exception), pattern)
        # the cache is byte for byte what it was (and absent if it was absent), and no half-written file is left behind
        after = read_bytes(self.cache) if os.path.exists(self.cache) else None
        self.assertEqual(before, after)
        self.assertEqual([f for f in os.listdir(os.path.dirname(self.cache)) if f.endswith(".tmp")] if os.path.isdir(os.path.dirname(self.cache)) else [], [])
        return str(cm.exception)


# ---------------------------------------------------------------- reading the file

class Reading(unittest.TestCase):
    def test_the_fixture_is_a_copy_of_rows_of_the_real_file_and_says_what_it_is(self):
        about = json.loads(read_text(ABOUT))
        self.assertTrue(next(iter(about)) == "about" and about["about"])
        self.assertEqual(about["file"], "eurofxref-hist.csv")
        self.assertEqual(len(FIXTURE_ROWS), about["rows"])
        self.assertEqual(sorted({r["Date"][:7] for r in FIXTURE_ROWS}), about["months"])
        self.assertEqual([r["Date"] for r in FIXTURE_ROWS], sorted((r["Date"] for r in FIXTURE_ROWS), reverse=True))

    def test_the_fixture_has_the_header_the_ecb_writes_and_one_line_for_each_row(self):
        # the rows were copied from the real file and are checked against the committed cache below (the means of its complete months); the file they
        # were copied from is not in the repository, so no test reads it
        lines = FIXTURE_TEXT.splitlines()
        header = next(csv.reader([lines[0]]))
        self.assertEqual((header[0], header[-1], len(header)), ("Date", "", 43))  # the date, 41 currencies and the empty cell after the last comma
        for line in lines[1:]:
            self.assertEqual(len(line.split(",")), len(header), line[:10])

    def test_the_rows_are_in_the_order_of_the_file_and_the_columns_that_are_read_are_the_six_and_the_date(self):
        self.assertEqual(FIXTURE_ROWS[0]["Date"], "2005-05-04")
        self.assertEqual(FIXTURE_ROWS[-1]["Date"], "1999-01-04")
        self.assertEqual(sorted(FIXTURE_ROWS[0]), sorted(("Date",) + fx.CURRENCIES))
        self.assertEqual(len(FIXTURE_ROWS), len(FIXTURE_TEXT.splitlines()) - 1)

    def test_N_A_is_no_rate_and_the_other_cells_are_numbers(self):
        jan = [r for r in FIXTURE_ROWS if r["Date"][:7] == "1999-01"]
        self.assertTrue(jan and all(r["CNY"] is None for r in jan))
        self.assertTrue(all(isinstance(r["USD"], float) for r in jan))
        mar = [r for r in FIXTURE_ROWS if r["Date"][:7] == "2005-03"]
        self.assertTrue(mar and all(r["CNY"] is None and isinstance(r["USD"], float) for r in mar))
        self.assertEqual(fx.parse("Date,USD\n2020-01-02,1.5\n2020-01-03,N/A\n2020-01-06,\n2020-01-07,abc\n"),
                         [{"Date": "2020-01-02", "USD": 1.5}, {"Date": "2020-01-03", "USD": None}, {"Date": "2020-01-06", "USD": None},
                          {"Date": "2020-01-07", "USD": "abc"}])

    def test_a_date_that_is_not_a_date_is_refused(self):
        for bad in ("2020-02-30", "2020-13-01", "20200102", "02/01/2020", "2020-1-2", "", "today"):
            with self.assertRaises(fx.FxRefused, msg=bad):
                fx.parse("Date,USD\n%s,1.5\n" % bad)

    def test_a_header_without_the_date_column_gives_rows_without_a_date(self):
        rows = fx.parse("USD,JPY\n1.5,130\n")
        self.assertEqual(rows, [{"Date": None, "USD": 1.5, "JPY": 130.0}])
        self.assertEqual(fx.parse(""), [])

    def test_the_other_columns_are_not_read(self):
        # a junk cell in a column that is not one of the six is not a reason to refuse the file
        rows = fx.parse("Date,USD,XYZ\n2020-01-02,1.5,not a number\n")
        self.assertEqual(rows, [{"Date": "2020-01-02", "USD": 1.5}])


class Months(unittest.TestCase):
    def test_needed_month_is_the_month_before_the_current_one(self):
        self.assertEqual(fx.needed_month("2026-12-02"), "2026-11")  # a day in the first week of a month
        self.assertEqual(fx.needed_month("2026-12-01"), "2026-11")
        self.assertEqual(fx.needed_month("2026-12-31"), "2026-11")  # the 31st
        self.assertEqual(fx.needed_month("2027-01-01"), "2026-12")  # across the year
        self.assertEqual(fx.needed_month("2027-03-31"), "2027-02")
        self.assertEqual(fx.needed_month(date(2026, 1, 15)), "2025-12")
        self.assertEqual(fx.needed_month(datetime(2026, 7, 1, 0, 5, tzinfo=timezone.utc)), "2026-06")

    def test_needed_month_with_no_day_is_read_from_the_clock_in_utc(self):
        now = datetime.now(timezone.utc)
        expect = (now.replace(day=1) - timedelta(days=1)).strftime("%Y-%m")
        self.assertEqual(fx.needed_month(), expect)

    def test_months_between_includes_both_ends(self):
        self.assertEqual(fx.months_between("1999-01", "1999-01"), ["1999-01"])
        self.assertEqual(fx.months_between("1999-11", "2000-02"), ["1999-11", "1999-12", "2000-01", "2000-02"])
        self.assertEqual(fx.months_between("2000-02", "1999-11"), [])


# ---------------------------------------------------------------- the monthly means

class MonthlyMeans(unittest.TestCase):
    def setUp(self):
        self.doc = fx.monthly(FIXTURE_ROWS)
        self.months = fx.months_between(self.doc["start"], self.doc["to"])

    def test_january_1999_is_the_mean_of_its_daily_rates_and_the_data_file_keeps_five_digits(self):
        # worked in the header: 23.2156 / 20 = 1.16078 (USD) and 2626.97 / 20 = 131.3485 (JPY); here the sums are made by the test itself
        usd = own_values("1999-01", "USD")
        jpy = own_values("1999-01", "JPY")
        self.assertEqual(len(usd), 20)
        self.assertEqual(self.months[0], "1999-01")
        self.assertAlmostEqual(self.doc["ccy"]["USD"][0], sum(usd) / len(usd), places=12)
        self.assertAlmostEqual(self.doc["ccy"]["JPY"][0], sum(jpy) / len(jpy), places=10)
        self.assertEqual(self.doc["n"]["USD"][0], len(usd))
        self.assertEqual(fx.build(self.doc)["ccy"]["USD"][0], float("%.5g" % (sum(usd) / len(usd))))
        self.assertEqual(fx.build(self.doc)["ccy"]["USD"][0], 1.1608)
        self.assertEqual(fx.build(self.doc)["ccy"]["JPY"][0], 131.35)

    def test_a_month_is_published_only_when_a_later_month_is_in_the_file(self):
        # the fixture's last month, May 2005, holds three days: it is not published, April is
        self.assertEqual(self.doc["to"], "2005-04")
        self.assertEqual(self.doc["asof"], FIXTURE_ROWS[0]["Date"])
        self.assertEqual(self.months[-1], "2005-04")
        self.assertNotIn("2005-05", self.months)
        # without the days of May, April is the last month of the file and waits in its turn
        april_last = [r for r in FIXTURE_ROWS if r["Date"][:7] != "2005-05"]
        self.assertEqual(fx.monthly(april_last)["to"], "2005-03")
        # with one day of June, May is complete and published, with its three rates
        june = [{"Date": "2005-06-01", **{c: 1.0 for c in fx.CURRENCIES}}] + FIXTURE_ROWS
        d = fx.monthly(june)
        self.assertEqual(d["to"], "2005-05")
        self.assertEqual(d["n"]["USD"][-1], 3)
        # the month before the first is not asked for: a file that holds one month only has nothing complete
        one = [r for r in FIXTURE_ROWS if r["Date"][:7] == "1999-01"]
        self.assertEqual(fx.monthly(one)["to"], "1998-12")

    def test_N_A_is_null_and_CNY_starts_in_April_2005(self):
        cny = self.doc["ccy"]["CNY"]
        self.assertTrue(all(v is None for v in cny[: self.months.index("2005-04")]))
        self.assertEqual(self.doc["n"]["CNY"][self.months.index("2005-03")], 0)
        april = cny[self.months.index("2005-04")]
        self.assertIsNotNone(april)
        values = own_values("2005-04", "CNY")
        self.assertEqual(len(values), 21)
        self.assertAlmostEqual(april, sum(values) / len(values), places=10)
        self.assertEqual(self.doc["n"]["CNY"][self.months.index("2005-04")], 21)
        for c in ("USD", "JPY", "AUD"):
            self.assertIsNotNone(self.doc["ccy"][c][0])

    def test_the_days_with_no_rate_are_left_out_of_the_mean_and_of_the_count(self):
        rows = [
            {"Date": "2020-02-03", **{c: 2.0 for c in fx.CURRENCIES}},
            {"Date": "2020-01-31", **{c: None for c in fx.CURRENCIES}, "USD": 4.0},
            {"Date": "2020-01-30", **{c: 3.0 for c in fx.CURRENCIES}},
            {"Date": "2020-01-29", **{c: 1.0 for c in fx.CURRENCIES}, "USD": 1.5},
        ]
        d = fx.monthly(rows)
        i = fx.months_between(fx.START, d["to"]).index("2020-01")
        self.assertEqual(d["to"], "2020-01")
        self.assertEqual((d["ccy"]["USD"][i], d["n"]["USD"][i]), ((4.0 + 3.0 + 1.5) / 3, 3))
        self.assertEqual((d["ccy"]["JPY"][i], d["n"]["JPY"][i]), ((3.0 + 1.0) / 2, 2))

    def test_the_order_of_the_rows_does_not_change_the_means(self):
        a = fx.monthly(FIXTURE_ROWS)
        b = fx.monthly(list(reversed(FIXTURE_ROWS)))
        self.assertEqual(a["ccy"], b["ccy"])
        self.assertEqual(a["n"], b["n"])

    def test_the_document_has_the_shape_of_the_cache(self):
        self.assertEqual(list(self.doc), ["format", "base", "start", "to", "asof", "file", "ccy", "n"])
        self.assertEqual((self.doc["format"], self.doc["base"], self.doc["start"]), (1, "EUR", "1999-01"))
        self.assertEqual(list(self.doc["ccy"]), list(fx.CURRENCIES))
        self.assertNotIn("EUR", self.doc["ccy"])
        for k in ("ccy", "n"):
            self.assertTrue(all(len(self.doc[k][c]) == len(self.months) for c in fx.CURRENCIES))

    def test_the_file_entry_is_the_one_given_or_the_one_of_the_cache_it_replaces(self):
        f = {"name": "eurofxref-hist.zip", "bytes": 1, "lastModified": None, "read": "2026-01-01"}
        self.assertEqual(fx.monthly(FIXTURE_ROWS, file=f)["file"], f)
        self.assertEqual(fx.monthly(FIXTURE_ROWS, previous={"file": f})["file"], f)
        self.assertIsNone(fx.monthly(FIXTURE_ROWS)["file"])

    def test_the_cache_is_written_as_text_that_reads_back_the_same(self):
        doc = fx.monthly(FIXTURE_ROWS, file={"name": "a.zip", "bytes": 2, "lastModified": "Mon, 30 Nov 2026 14:56:26 GMT", "read": "2026-12-01"})
        text = fx.dumps_cache(doc)
        self.assertEqual(json.loads(text), doc)
        self.assertEqual(list(json.loads(text)), list(doc))
        self.assertFalse(text.endswith("\n"))
        # the two braces, one line for each of the six plain keys, and for ccy and for n an opening line, one line a currency and a closing line
        self.assertEqual(len(text.splitlines()), 2 + 6 + 2 * (2 + len(fx.CURRENCIES)))


# ---------------------------------------------------------------- what check() refuses

class Refusals(Tmp):
    def test_a_good_file_is_accepted_and_the_cache_is_written(self):
        rows = made_rows()
        self.assertGreater(len(rows), fx.MIN_ROWS)
        self.assertEqual(fx.check(fx.parse(to_text(rows))), [])
        info = fx.update_from_zip(self.zip(rows), read="2026-12-02", last_modified="Mon, 30 Nov 2026 14:56:26 GMT")
        self.assertEqual((info["state"], info["data_to"]), ("updated", "2026-10"))
        doc = json.loads(read_text(self.cache))
        self.assertEqual(doc["file"], {"name": "eurofxref-hist.zip", "bytes": os.path.getsize(os.path.join(self.tmp, "x.zip")),
                                       "lastModified": "Mon, 30 Nov 2026 14:56:26 GMT", "read": "2026-12-02"})
        self.assertEqual(fx.cache_to(), "2026-10")

    def test_a_zip_with_another_file_a_text_that_is_no_zip_or_a_missing_file_is_refused(self):
        self.refused(zip_of(os.path.join(self.tmp, "other.zip"), to_text(made_rows()), name="rates.csv"), "holds no eurofxref-hist.csv")
        self.refused(zip_of(os.path.join(self.tmp, "text.zip"), raw=b"Date,USD\n"), "not a readable zip")
        self.refused(os.path.join(self.tmp, "absent.zip"), "not a readable zip")

    def test_a_csv_that_is_not_text_or_has_a_bad_date_or_holds_no_row_is_refused(self):
        self.refused(self._bytes_zip(b"\xff\xfe\x00\x01Date"), "not utf-8")
        bad = made_rows()
        bad[10]["Date"] = "2012-02-30"
        self.refused(self.zip(bad, name="d.zip"), "not a date")
        self.refused(self.zip(text="Date,USD,JPY,CNY,INR,AUD,BRL,\n", name="e.zip"), "no rows")

    def _bytes_zip(self, data):
        p = os.path.join(self.tmp, "bytes.zip")
        with zipfile.ZipFile(p, "w") as z:
            z.writestr(fx.CSV_NAME, data)
        return p

    def test_a_header_without_Date_USD_or_one_of_the_five_other_currencies_is_refused(self):
        rows = made_rows()
        for gone in ("USD", "JPY", "CNY", "INR", "AUD", "BRL"):
            header = [h for h in HEADER if h != gone]
            problems = fx.check(fx.parse(to_text(rows, header)))
            self.assertEqual(problems, ["the header has no %s column" % gone])
            self.refused(self.zip(text=to_text(rows, header), name="h.zip"), "no %s column" % gone)
        header = [h for h in HEADER if h != "Date"]
        self.assertIn("the header has no Date column", fx.check(fx.parse(to_text(rows, header))))
        # a column that is not one of the six may be missing: GBP is in the made file and is not read
        self.assertEqual(fx.check(fx.parse(to_text(rows, [h for h in HEADER if h != "GBP"]))), [])

    def test_fewer_rows_than_the_floor_is_refused(self):
        few = made_rows(step=2)
        self.assertLess(len(few), fx.MIN_ROWS)
        self.assertEqual(few[-1]["Date"], fx.OLDEST_DATE)
        problems = fx.check(fx.parse(to_text(few)))
        self.assertEqual(len(problems), 1)
        self.assertRegex(problems[0], r"^\d+ rows, fewer than %d$" % fx.MIN_ROWS)
        self.refused(self.zip(few, name="few.zip"), "fewer than")

    def test_an_oldest_row_that_is_not_the_4_January_1999_is_refused_and_it_is_the_last_row_that_is_read(self):
        rows = made_rows()
        self.assertEqual(rows[-1]["Date"], "1999-01-04")
        no_first = rows[:-1]  # the oldest row is now 1999-01-05
        problems = fx.check(fx.parse(to_text(no_first)))
        self.assertTrue(any("is dated 1999-01-05, not 1999-01-04" in p for p in problems), problems)
        self.refused(self.zip(no_first, name="n.zip"), "1999-01-05")
        # a file that starts at 1999-01-04 but is written oldest first is not the file either: its LAST row is the newest
        problems = fx.check(fx.parse(to_text(list(reversed(rows)))))
        self.assertTrue(any("not 1999-01-04" in p for p in problems), problems)
        # and a later start with the right first row is not enough: the row read is the last one
        late = [dict(r) for r in rows[:-1]] + [dict(rows[-1], Date="1999-01-06")]
        self.assertTrue(fx.check(fx.parse(to_text(late))))

    def test_a_date_that_appears_twice_is_refused(self):
        rows = made_rows()
        rows.insert(5, dict(rows[5]))
        self.assertTrue(any("appears twice" in p for p in fx.check(fx.parse(to_text(rows)))))

    def test_a_value_that_is_not_a_positive_number_is_refused_naming_the_currency_and_the_day(self):
        rows = made_rows()
        for bad in ("abc", "0", "-1.2", "nan", "inf", "0.0"):
            for column in ("USD", "BRL"):
                r = [dict(x) for x in rows]
                r[100][column] = bad
                problems = fx.check(fx.parse(to_text(r)))
                self.assertEqual(len(problems), 1, (bad, column, problems))
                self.assertIn("%s on %s is not a positive number" % (column, r[100]["Date"]), problems[0])
        r = [dict(x) for x in rows]
        r[100]["USD"] = "abc"
        self.refused(self.zip(r, name="v.zip"), "USD on .* is not a positive number")
        # N/A, and a cell left empty, are no rate and not an error
        r = [dict(x) for x in rows]
        r[100]["JPY"] = "N/A"
        r[101]["JPY"] = ""
        self.assertEqual(fx.check(fx.parse(to_text(r))), [])

    def test_a_currency_with_no_rate_in_a_month_after_its_first_month_is_refused(self):
        rows = made_rows()
        r = [dict(x, JPY="N/A") if x["Date"][:7] == "2012-05" else x for x in rows]
        problems = fx.check(fx.parse(to_text(r)))
        self.assertEqual(problems, ["JPY has no rate in 2012-05, after its first month 1999-01"])
        # the first month of CNY is not a hole, and a currency with no rate at all is refused
        self.assertEqual(fx.check(fx.parse(to_text(rows))), [])
        r = [dict(x, AUD="N/A") for x in rows]
        self.assertEqual(fx.check(fx.parse(to_text(r))), ["AUD has no rate in any complete month"])
        self.refused(self.zip([dict(x, JPY="N/A") if x["Date"][:7] == "2012-05" else x for x in rows], name="g.zip"), "JPY has no rate in 2012-05")

    def test_a_newest_date_older_than_the_cache_is_refused_and_the_cache_stays_byte_for_byte(self):
        rows = self.seed()
        old = [r for r in rows if r["Date"] <= "2026-09-30"]
        problems = fx.check(fx.parse(to_text(old)), fx.read_cache())
        self.assertTrue(any("is older than the cache's 2026-11-30" in p for p in problems), problems)
        self.refused(self.zip(old, name="old.zip"), "older than the cache's")

    def test_a_month_of_the_cache_that_is_gone_or_has_moved_by_more_than_half_a_per_cent_is_refused(self):
        rows = self.seed()
        previous = fx.read_cache()
        # the bound is a share of the published mean: a month moved by 0.6% is refused, one moved by 0.4% is a change that is accepted
        moved = scale_month(rows, "2010-03", "USD", 1 + 1.2 * fx.MAX_MOVE)
        problems = fx.check(fx.parse(to_text(moved)), previous)
        self.assertEqual(len(problems), 1)
        self.assertRegex(problems[0], r"^USD 2010-03 moved from [\d.]+ to [\d.]+, more than 0\.5%$")
        self.refused(self.zip(moved, name="m.zip"), "USD 2010-03 moved")
        self.assertEqual(fx.check(fx.parse(to_text(scale_month(rows, "2010-03", "USD", 1 - 0.8 * fx.MAX_MOVE))), previous), [])
        self.assertEqual(fx.check(fx.parse(to_text(scale_month(rows, "2010-03", "USD", 1 - 1.2 * fx.MAX_MOVE))), previous)[0][:15], "USD 2010-03 mov")
        # another currency, and the first month
        self.assertTrue(fx.check(fx.parse(to_text(scale_month(rows, "1999-01", "AUD", 1.01))), previous))
        # a month that the file no longer holds
        gone = [r for r in rows if r["Date"][:7] != "2003-07"]
        problems = fx.check(fx.parse(to_text(gone)), previous)
        self.assertTrue(any("USD 2003-07 is in the cache and not in the file" in p for p in problems), problems)
        self.refused(self.zip(gone, name="gone.zip"), "2003-07")

    def test_each_refusal_leaves_no_cache_when_there_was_none(self):
        self.assertFalse(os.path.exists(self.cache))
        self.refused(self.zip(made_rows(step=2), name="a.zip"), "fewer than")
        self.refused(self.zip(text="nothing", name="b.zip"), None)
        self.assertFalse(os.path.exists(self.cache))
        self.assertFalse(os.path.exists(self.data))

    def test_the_declared_size_of_the_csv_is_bounded(self):
        with mock.patch.object(fx, "MAX_CSV_BYTES", 50):
            self.refused(self.zip(made_rows(), name="big.zip"), "declared")


# ---------------------------------------------------------------- the cache, the data file, the update

class Updating(Tmp):
    def test_the_same_file_twice_gives_the_same_bytes_and_the_second_time_is_not_yet(self):
        path = self.zip(made_rows(), name="a.zip")
        first = fx.update_from_zip(path, read="2026-12-01")
        fx.build_file()
        b1, d1 = read_bytes(self.cache), read_bytes(self.data)
        second = fx.update_from_zip(path, read="2026-12-05")
        fx.build_file()
        self.assertEqual((first["state"], second["state"]), ("updated", "not-yet"))
        self.assertEqual(first["data_to"], second["data_to"])
        self.assertEqual((read_bytes(self.cache), read_bytes(self.data)), (b1, d1))
        # and from nothing the same file gives the same bytes again
        os.remove(self.cache)
        os.remove(self.data)
        fx.update_from_zip(path, read="2026-12-01")
        fx.build_file()
        self.assertEqual((read_bytes(self.cache), read_bytes(self.data)), (b1, d1))

    def test_a_file_that_holds_a_new_complete_month_updates_the_cache(self):
        rows = made_rows()
        self.seed([r for r in rows if r["Date"] <= "2026-11-30"])
        self.assertEqual(fx.cache_to(), "2026-10")
        # the first rates of December: November is complete
        more = made_rows(end="2026-12-03")
        info = fx.update_from_zip(self.zip(more, name="dec.zip"), read="2026-12-03")
        self.assertEqual((info["state"], info["data_to"], info["asof"]), ("updated", "2026-11", "2026-12-03"))
        self.assertEqual(fx.cache_to(), "2026-11")
        self.assertEqual(info["records"], len(fx.months_between(fx.START, "2026-11")))
        # a day of the same month later on, and nothing new: not yet, the cache untouched
        before = read_bytes(self.cache)
        again = fx.update_from_zip(self.zip(made_rows(end="2026-12-10"), name="dec2.zip"), read="2026-12-10")
        self.assertEqual((again["state"], again["data_to"]), ("not-yet", "2026-11"))
        self.assertEqual(read_bytes(self.cache), before)

    def test_a_file_whose_newest_rate_is_still_in_the_month_after_the_cache_holds_nothing_new(self):
        self.seed()
        before = read_bytes(self.cache)
        info = fx.update_from_zip(self.zip(made_rows(end="2026-11-30"), name="same.zip"), read="2026-12-02")
        self.assertEqual((info["state"], info["data_to"]), ("not-yet", "2026-10"))
        self.assertEqual(read_bytes(self.cache), before)

    def test_the_cache_to_of_a_missing_unreadable_or_foreign_cache_is_none(self):
        self.assertIsNone(fx.cache_to())
        os.makedirs(os.path.dirname(self.cache))
        for text in ("", "not json", "[]", '{"format":2}', '{"format":1,"base":"EUR","start":"1999-01","to":"2000-01","asof":"2000-02-01","ccy":{},"n":{}}'):
            with open(self.cache, "w") as fh:
                fh.write(text)
            self.assertIsNone(fx.cache_to(), text)
            self.assertIsNone(fx.read_cache(), text)

    def test_an_unreadable_cache_is_rebuilt_from_a_whole_file(self):
        os.makedirs(os.path.dirname(self.cache))
        with open(self.cache, "w") as fh:
            fh.write("{broken")
        info = fx.update_from_zip(self.zip(made_rows(), name="a.zip"), read="2026-12-02")
        self.assertEqual(info["state"], "updated")
        self.assertEqual(fx.cache_to(), "2026-10")

    def test_the_data_file_is_the_cache_to_five_significant_digits_and_nothing_else(self):
        self.seed()
        cache = fx.read_cache()
        doc = fx.build_file()
        self.assertEqual(json.loads(read_text(self.data)), doc)
        self.assertEqual(list(doc), ["s", "base", "start", "to", "asof", "ccy"])
        self.assertEqual((doc["s"], doc["base"], doc["start"], doc["to"], doc["asof"]), ("ecb-fx", "EUR", "1999-01", cache["to"], cache["asof"]))
        for c in fx.CURRENCIES:
            self.assertEqual(len(doc["ccy"][c]), len(cache["ccy"][c]))
            for got, full in zip(doc["ccy"][c], cache["ccy"][c]):
                if full is None:
                    self.assertIsNone(got)
                else:
                    self.assertEqual(got, float(format(full, ".5g")))
                    self.assertLessEqual(abs(got / full - 1), 5e-5)  # five digits keep a value within 5 in 100,000
        text = read_text(self.data)
        self.assertNotIn(" ", text)
        self.assertNotIn("\n", text)

    def test_building_with_no_cache_writes_nothing_and_keeps_the_data_file(self):
        self.assertIsNone(fx.build_file())
        self.assertFalse(os.path.exists(self.data))
        os.makedirs(os.path.dirname(self.data))
        with open(self.data, "w") as fh:
            fh.write("kept")
        self.assertIsNone(fx.build_file())
        self.assertEqual(read_text(self.data), "kept")

    def test_the_command_line_writes_both_files_and_says_why_it_refuses(self):
        path = self.zip(made_rows(), name="cli.zip")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = fx.main(["--from-zip", path, "--read", "2026-12-01", "--last-modified", "Mon, 30 Nov 2026 14:56:26 GMT"])
        self.assertEqual(code, 0, out.getvalue())
        self.assertIn("updated", out.getvalue())
        self.assertEqual(json.loads(read_text(self.cache))["file"]["read"], "2026-12-01")
        self.assertTrue(os.path.exists(self.data))
        d1 = read_bytes(self.data)
        os.remove(self.data)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(fx.main(["--build"]), 0)
        self.assertEqual(read_bytes(self.data), d1)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(fx.main(["--from-zip", self.zip(made_rows(step=2), name="few.zip")]), 1)
        self.assertIn("refused: ", out.getvalue())
        self.assertIn("fewer than", out.getvalue())
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            fx.main([])
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            fx.main(["--build", "--from-zip", path])

    def test_the_command_line_build_with_no_cache_says_so(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(fx.main(["--build"]), 1)
        self.assertIn("no usable cache", out.getvalue())


# ---------------------------------------------------------------- the committed files

COMMITTED = json.loads(read_text(COMMITTED_CACHE))
COMMITTED_DOC = json.loads(read_text(COMMITTED_DATA))


class Committed(unittest.TestCase):
    def test_the_data_file_is_what_build_gives_from_the_cache_byte_for_byte(self):
        # no raw/, no zip: the cache is a tracked file, and the data file is the same bytes as its build
        self.assertEqual(fx.dumps_data(fx.build(fx.read_cache())).encode("utf-8"), read_bytes(COMMITTED_DATA))

    def test_the_cache_is_written_in_the_form_the_writer_gives(self):
        self.assertEqual(fx.dumps_cache(COMMITTED), read_text(COMMITTED_CACHE))

    def test_the_cache_says_where_it_comes_from(self):
        f = COMMITTED["file"]
        self.assertEqual(f["name"], "eurofxref-hist.zip")
        self.assertIsInstance(f["bytes"], int)
        self.assertGreater(f["bytes"], 100_000)
        self.assertRegex(f["read"], r"^\d{4}-\d{2}-\d{2}$")
        self.assertTrue(f["lastModified"] is None or isinstance(f["lastModified"], str))

    def test_every_array_has_one_entry_for_each_month_from_the_start_to_the_last_complete_month(self):
        months = fx.months_between(COMMITTED["start"], COMMITTED["to"])
        self.assertEqual(COMMITTED["start"], "1999-01")
        for key in ("ccy", "n"):
            self.assertEqual(list(COMMITTED[key]), list(fx.CURRENCIES))
            for c in fx.CURRENCIES:
                self.assertEqual(len(COMMITTED[key][c]), len(months), (key, c))
        # the last month is complete: the newest rate is dated in a later month, and in the month right after it or later
        self.assertGreater(COMMITTED["asof"][:7], COMMITTED["to"])
        self.assertEqual(COMMITTED["to"], fx.previous_month(COMMITTED["asof"][:7]))
        self.assertEqual(COMMITTED_DOC["to"], COMMITTED["to"])
        self.assertEqual(COMMITTED_DOC["asof"], COMMITTED["asof"])

    def test_the_first_month_of_each_currency_is_the_one_the_file_gives(self):
        # read in the file of 30 November 2026: USD, JPY and AUD from the first month of the euro, BRL from January 2008, CNY from April 2005, INR from January 2009
        months = fx.months_between(COMMITTED["start"], COMMITTED["to"])
        first = {c: months[next(i for i, v in enumerate(COMMITTED["ccy"][c]) if v is not None)] for c in fx.CURRENCIES}
        self.assertEqual(first, {"USD": "1999-01", "JPY": "1999-01", "AUD": "1999-01", "BRL": "2008-01", "CNY": "2005-04", "INR": "2009-01"})

    def test_a_currency_has_no_hole_after_its_first_month_and_a_count_goes_with_every_value(self):
        for c in fx.CURRENCIES:
            values = COMMITTED["ccy"][c]
            first = next(i for i, v in enumerate(values) if v is not None)
            self.assertTrue(all(v is None for v in values[:first]))
            self.assertTrue(all(v is not None and v > 0 for v in values[first:]), c)
            for v, n in zip(values, COMMITTED["n"][c]):
                self.assertEqual(v is None, n == 0)
                self.assertLess(n, 24)  # a month holds at most 23 working days

    def test_a_rate_for_a_month_is_the_mean_of_what_the_fixture_gives_for_the_same_month(self):
        # the fixture holds January 1999 whole: the committed cache has the same mean (the fixture is a copy of rows of the file the cache was made from)
        usd = own_values("1999-01", "USD")
        self.assertAlmostEqual(COMMITTED["ccy"]["USD"][0], sum(usd) / len(usd), places=10)
        self.assertEqual(COMMITTED["n"]["USD"][0], len(usd))
        april = own_values("2005-04", "CNY")
        i = fx.months_between(COMMITTED["start"], COMMITTED["to"]).index("2005-04")
        self.assertAlmostEqual(COMMITTED["ccy"]["CNY"][i], sum(april) / len(april), places=10)

    def test_every_complete_month_of_the_fixture_has_in_the_cache_the_mean_and_the_count_that_the_fixture_gives(self):
        # the fixture is a copy of rows of the file the cache was made from: for the months it holds whole (January 1999, March and April 2005) every
        # currency of the cache has the mean of the quoted days and the number of them. May 2005 holds three days only and is not a month of the cache's
        # test: it is not complete in the fixture.
        months = fx.months_between(COMMITTED["start"], COMMITTED["to"])
        complete = [m for m in ("1999-01", "2005-03", "2005-04") if m in months]
        self.assertEqual(complete, ["1999-01", "2005-03", "2005-04"])
        for m in complete:
            i = months.index(m)
            for c in fx.CURRENCIES:
                values = own_values(m, c)
                cached = COMMITTED["ccy"][c][i]
                self.assertEqual(COMMITTED["n"][c][i], len(values), (m, c))
                if values:
                    self.assertAlmostEqual(cached, sum(values) / len(values), places=10, msg=(m, c))
                else:
                    self.assertIsNone(cached, (m, c))
        # the whole check that the downloader applies to a file is tested with made files in this module; the means of the other months are not checked
        # here, for no file that holds them is in the repository

# ---------------------------------------------------------------- how a rate is used

class CrossRate(unittest.TestCase):
    """A price in US dollars becomes a price in euros by division by the month's USD entry, and a price in another currency by multiplication by
    that currency's entry over the USD entry. METHODOLOGY section 7 ("Currencies") says so; convertCurrency of web/src/lib/priceUnits.ts does it."""

    def test_JPY_per_US_dollar_is_the_quotient_of_two_monthly_means(self):
        doc = fx.monthly(FIXTURE_ROWS)
        usd, jpy = own_values("1999-01", "USD"), own_values("1999-01", "JPY")
        # worked in the header: 2626.97 / 23.2156 = 113.1554, the 20 days cancelling
        quotient = (sum(jpy) / len(jpy)) / (sum(usd) / len(usd))
        self.assertAlmostEqual(doc["ccy"]["JPY"][0] / doc["ccy"]["USD"][0], quotient, places=9)
        self.assertAlmostEqual(quotient, sum(jpy) / sum(usd), places=9)
        self.assertEqual(round(quotient, 4), 113.1554)
        # it is not the mean of the daily quotients (113.1633 for the month): the assumption, whose gap on the file is measured and written in METHODOLOGY
        mean_of_quotients = sum(j / u for j, u in zip(jpy, usd)) / len(usd)
        self.assertEqual(round(mean_of_quotients, 4), 113.1633)
        self.assertLess(abs(quotient / mean_of_quotients - 1), 0.0025)

    def test_converted_back_with_the_same_rate_a_price_is_the_price_within_the_rounding_of_the_data_file(self):
        doc = fx.monthly(FIXTURE_ROWS)
        data = fx.build(doc)
        price = 100.0  # US dollars
        exact = doc["ccy"]["JPY"][0] / doc["ccy"]["USD"][0]
        in_yen = price * exact
        self.assertAlmostEqual(in_yen / exact, price, places=9)
        # the data file keeps five significant digits of each mean: a quotient of two of them is within 2 * 5e-5 of the quotient of the full means
        rounded = data["ccy"]["JPY"][0] / data["ccy"]["USD"][0]
        self.assertLessEqual(abs(rounded / exact - 1), 1e-4)
        self.assertLessEqual(abs(in_yen / rounded / price - 1), 1e-4)
        # and in euros: a price in dollars over the USD entry
        self.assertAlmostEqual(price / doc["ccy"]["USD"][0] * doc["ccy"]["USD"][0], price, places=9)
        self.assertLessEqual(abs((price / data["ccy"]["USD"][0]) / (price / doc["ccy"]["USD"][0]) - 1), 5e-5)

    def test_copper_in_euros_from_the_files(self):
        # the copper price of the last month that the rate file covers, in US dollars per tonne, over that month's USD entry: the example of the design
        # (October 2026: 14,508 USD/t over 1.1202 USD per euro = 12,951.3 EUR/t on the file of 30 November 2026); both numbers are read from the files here
        copper = json.loads(read_text(os.path.join(ROOT, "data", "prices", "copper-m.json")))
        months = fx.months_between(copper["start"], _month_of_last(copper))
        self.assertEqual(len(months), len(copper["v"]))
        month = min(COMMITTED_DOC["to"], months[-1])
        value = copper["v"][months.index(month)]
        self.assertIsNotNone(value)
        rate_months = fx.months_between(COMMITTED_DOC["start"], COMMITTED_DOC["to"])
        usd = COMMITTED_DOC["ccy"]["USD"][rate_months.index(month)]
        euros = value / usd
        full = COMMITTED["ccy"]["USD"][rate_months.index(month)]
        # the data file's five digits move the quotient by 5e-5 at most
        self.assertLessEqual(abs(euros / (value / full) - 1), 5e-5)
        self.assertGreater(euros, 0)


def _month_of_last(series):
    y, m = int(series["start"][:4]), int(series["start"][5:])
    i = y * 12 + m - 1 + len(series["v"]) - 1
    return "%04d-%02d" % (i // 12, i % 12 + 1)


# ---------------------------------------------------------------- the weekly step

ECB_ZIP = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist.zip"


def rows_through(end, closed=()):
    """Made rows up to `end` (a day, included), without the days the ECB was closed: what the file holds on that day."""
    return [r for r in made_rows(end=end) if r["Date"] not in closed]


class Recorder:
    """Stands for the status module: what main() records, in order."""

    def __init__(self):
        self.calls = []

    def get(self, source):
        return {}

    def record_success(self, source, records=None, data_to=None, note="updated", state=None):
        self.calls.append(("ok", source, note, data_to, records, state))

    def record_failure(self, source, error, **kw):
        self.calls.append(("fail", source, str(error)))

    def of(self, *sources):
        return [c[:3] for c in self.calls if c[1] in sources]


class MockedDownloader(Tmp):
    """The downloader mocked: it writes the zip of the rows the test puts in `serve`, or raises what it puts there, and a request that does not go
    through download(), or that the test did not expect, fails the test."""

    def setUp(self):
        super().setUp()
        quiet = contextlib.redirect_stdout(io.StringIO())  # the step prints what it did, as in the log of the job
        quiet.__enter__()
        self.addCleanup(quiet.__exit__, None, None, None)
        self.stage = os.path.join(self.tmp, "stage")
        os.makedirs(self.stage)
        self.requests = []
        self.serve = None  # the rows the ECB "serves", or an exception
        self.served_headers = {}  # the headers of the answer, handed to the caller through headers_out as the downloader does

        def download(url, dest, **kw):
            self.requests.append((url, dest, kw))
            if isinstance(self.serve, BaseException):
                raise self.serve
            if self.serve is None:
                raise AssertionError("a request was made that the test did not expect: " + url)
            zip_of(dest, to_text(self.serve))
            if kw.get("headers_out") is not None:
                kw["headers_out"].clear()
                kw["headers_out"].update(self.served_headers)
            return os.path.getsize(dest)

        def other(*a, **kw):
            raise AssertionError("a request that does not go through download()")

        for name, repl in (("download", download), ("request", other), ("get_text", other), ("get_json", other), ("head", other)):
            p = mock.patch.object(fetch, name, repl)
            p.start()
            self.addCleanup(p.stop)

    def cache_bytes(self):
        return read_bytes(self.cache) if os.path.exists(self.cache) else None

    def leftovers(self):
        found = []
        for d in (os.path.dirname(self.cache), os.path.dirname(self.data), self.stage):
            if os.path.isdir(d):
                found += [f for f in os.listdir(d) if f.endswith((".tmp", ".part"))]
        return found


class WeeklyStep(MockedDownloader):
    """fetch_prices.fetch_fx and main(), with the downloader mocked."""

    # (a) the cache is current: no request
    def test_no_request_is_made_when_the_cache_ends_at_the_month_before_the_current_one(self):
        self.seed()  # ends at 2026-10, the newest rate is of 30 November
        before = self.cache_bytes()
        info, err, updated = F.fetch_fx(self.stage, today="2026-11-18")  # needed month: October; the download raises if it is called
        self.assertEqual((err, updated), (None, False))
        self.assertEqual((info["note"], info["data_to"], info["asof"]), ("up to date", "2026-10", "2026-11-30"))
        self.assertEqual(info["records"], len(fx.months_between(fx.START, "2026-10")))
        self.assertEqual(self.requests, [])
        self.assertEqual(self.cache_bytes(), before)
        # the first day of the next month: the month before is November, the cache lacks it
        self.assertEqual(fx.needed_month("2026-12-01"), "2026-11")
        self.assertEqual(fx.needed_month("2026-11-30"), "2026-10")

    # (b) the cache is behind: one request, to the ECB's address, through the shared downloader, no identity
    def test_one_request_is_made_when_it_is_not_and_it_carries_no_identity(self):
        self.seed()
        self.serve = rows_through("2026-12-02")
        info, err, updated = F.fetch_fx(self.stage, today="2026-12-02")
        self.assertEqual((err, updated), (None, True))
        self.assertEqual((info["note"], info["data_to"], info["asof"]), ("updated", "2026-11", "2026-12-02"))
        self.assertEqual(fx.cache_to(), "2026-11")
        self.assertEqual(len(self.requests), 1)
        url, dest, kw = self.requests[0]
        self.assertEqual(url, ECB_ZIP)
        self.assertEqual(url, F.ECB_ZIP)
        self.assertEqual(kw["kind"], "zip")
        self.assertGreaterEqual(kw["min_interval"], 5)  # the Crawl-delay of the ECB's robots file
        self.assertGreaterEqual(kw["min_bytes"], 100_000)
        self.assertLessEqual(kw["max_seconds"], 300)  # a trickling download is stopped after a limit of its own
        # the clock is read when a block has arrived: the block must be small (the downloader's default, one MiB, is larger than the file),
        # and a timeout is retried once at most
        self.assertLessEqual(kw["chunk"], 1 << 14)
        self.assertLessEqual(kw["attempts"], 2)
        self.assertIsInstance(kw["headers_out"], dict)  # the Last-Modified header comes back through it
        self.assertTrue(dest.startswith(self.stage))
        # nothing that names the client, the project or a person goes with the request: the downloader's own constant is the only identity
        self.assertEqual(set(kw), {"kind", "min_bytes", "min_interval", "max_seconds", "attempts", "chunk", "headers_out"})
        for text in [url, repr({k: v for k, v in kw.items() if k != "headers_out"})]:
            self.assertIsNone(re.search(r"user-agent|@|atlas|commodity|github|mailto", text, re.I), text)
        self.assertEqual(self.leftovers(), [])

    def test_the_last_modified_header_of_the_file_goes_into_the_cache_as_on_the_route_by_hand(self):
        self.seed()
        self.assertIsNone(fx.read_cache()["file"]["lastModified"])
        self.serve = rows_through("2026-12-02")
        self.served_headers = {"Content-Type": "application/zip", "Last-Modified": "Wed, 02 Dec 2026 15:41:00 GMT"}
        info, err, updated = F.fetch_fx(self.stage, today="2026-12-02")
        self.assertEqual((err, updated), (None, True))
        self.assertEqual(fx.read_cache()["file"]["lastModified"], "Wed, 02 Dec 2026 15:41:00 GMT")
        self.assertEqual(fx.read_cache()["file"]["name"], "eurofxref-hist.zip")
        # the name of a header is not case sensitive (HTTP/2 servers write it in lower case)
        self.seed_again()
        self.served_headers = {"last-modified": "Thu, 03 Dec 2026 09:00:00 GMT"}
        F.fetch_fx(self.stage, today="2026-12-02")
        self.assertEqual(fx.read_cache()["file"]["lastModified"], "Thu, 03 Dec 2026 09:00:00 GMT")
        # no such header: nothing is made up
        self.seed_again()
        self.served_headers = {"Content-Type": "application/zip"}
        F.fetch_fx(self.stage, today="2026-12-02")
        self.assertIsNone(fx.read_cache()["file"]["lastModified"])
        self.assertEqual(F.header_value({"X-A": "1"}, "Last-Modified"), None)
        self.assertEqual(F.header_value(None, "Last-Modified"), None)

    def seed_again(self):
        """The cache back at October (the data file with it), to read the November file again."""
        for path in (self.cache, self.data):
            if os.path.exists(path):
                os.remove(path)
        self.seed()
        fx.build_file()

    def test_a_file_that_holds_no_new_month_leaves_the_header_of_the_cache_as_it_was(self):
        self.seed()
        self.serve = rows_through("2026-11-30")
        self.served_headers = {"Last-Modified": "Mon, 30 Nov 2026 14:56:26 GMT"}
        before = self.cache_bytes()
        info, err, updated = F.fetch_fx(self.stage, today="2026-12-01")
        self.assertEqual((err, updated, info["note"]), (None, False, "not yet"))
        self.assertEqual(self.cache_bytes(), before)

    def test_the_request_is_the_downloaders_and_the_step_names_no_identity(self):
        src = read_text(os.path.join(ROOT, "pipeline", "prices", "fetch_prices.py"))
        body = src[src.index("def header_value("):src.index("def fx_snapshot(")]
        self.assertIn("fetch.download(ECB_ZIP,", body)
        self.assertIsNone(re.search(r"user-agent|headers=|requests\.|urllib|mailto|@", body, re.I))
        self.assertIn('ECB_ZIP = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist.zip"', src)
        self.assertGreaterEqual(F.ECB_MIN_INTERVAL, 5)

    # (c) the download is refused
    def test_a_refused_download_is_a_failure_of_the_rates_and_the_cache_is_untouched(self):
        self.seed()
        before = self.cache_bytes()
        for error in (fetch.FetchError("HTTP 403 for the ECB's address"), fetch.FetchError("Timeout (timeout) after 4 attempts")):
            self.serve = error
            info, err, updated = F.fetch_fx(self.stage, today="2026-12-02")
            self.assertEqual((info, updated), (None, False))
            self.assertRegex(err, r"^download failed: ")
            self.assertEqual(self.cache_bytes(), before)
        self.assertEqual(len(self.requests), 2)
        self.assertEqual(self.leftovers(), [])

    # (d) the file is not the file
    def test_a_zip_that_check_refuses_is_a_failure_and_the_cache_is_untouched(self):
        self.seed()
        before = self.cache_bytes()
        good = rows_through("2026-12-02")
        # shorter: the newest 300 days, so the oldest row is no longer the 4 January 1999
        self.serve = good[:300]
        info, err, updated = F.fetch_fx(self.stage, today="2026-12-02")
        self.assertEqual((info, updated), (None, False))
        self.assertRegex(err, r"^file refused: ")
        self.assertEqual(self.cache_bytes(), before)

        # another header: no USD column
        def other_header(url, dest, **kw):
            self.requests.append((url, dest, kw))
            zip_of(dest, to_text(good, header=[c for c in HEADER if c != "USD"]))
            return 1

        with mock.patch.object(fetch, "download", other_header):
            info, err, updated = F.fetch_fx(self.stage, today="2026-12-02")
        self.assertEqual((info, updated), (None, False))
        self.assertRegex(err, r"USD")
        self.assertEqual(self.cache_bytes(), before)

        # a page that is no zip at all
        def html(url, dest, **kw):
            with open(dest, "wb") as fh:
                fh.write(b"<html>blocked</html>")
            return 20

        with mock.patch.object(fetch, "download", html):
            info, err, updated = F.fetch_fx(self.stage, today="2026-12-02")
        self.assertEqual((info, updated), (None, False))
        self.assertRegex(err, r"^file refused: ")
        self.assertEqual(self.cache_bytes(), before)
        self.assertEqual(self.leftovers(), [])

    # (e) the file holds no rate of a later month: a success
    def test_a_file_with_no_rate_of_the_new_month_is_a_success_not_yet_and_the_cache_is_untouched(self):
        self.seed()
        before = self.cache_bytes()
        self.serve = rows_through("2026-11-30")  # the ECB has published nothing of December
        info, err, updated = F.fetch_fx(self.stage, today="2026-12-01")
        self.assertEqual((err, updated), (None, False))
        self.assertEqual((info["note"], info["data_to"], info["asof"]), ("not yet", "2026-10", "2026-11-30"))
        self.assertEqual(len(self.requests), 1)
        self.assertEqual(self.cache_bytes(), before)
        self.assertEqual(self.leftovers(), [])

    # no cache at all (the file was deleted): the next run reads the whole file
    def test_with_no_cache_the_step_reads_the_file_once_and_makes_the_cache(self):
        self.serve = rows_through("2026-12-02")
        info, err, updated = F.fetch_fx(self.stage, today="2026-12-02")
        self.assertEqual((err, updated, info["note"], info["data_to"]), (None, True, "updated", "2026-11"))
        self.assertEqual(len(self.requests), 1)

    # ---- main(): the four situations leave the price sources as they were
    def run_main(self, fx_today="2026-12-02", rebuild=None, patches=()):
        rec = Recorder()
        real = F.fetch_fx
        rebuilt = []
        stubs = {
            "status": rec,
            "fetch_pink": lambda stage: ({"records": 800, "data_to": "2026-10", "state": {}}, None),
            "fetch_eia": lambda stage: ({"records": 9, "data_to": "2026-11-17", "state": {"last": {}}}, None, 8),
            "fetch_freight": lambda stage: {s: ({"records": 5, "data_to": "2026-10"}, None, True) for s in F.FREIGHT_SOURCES},
            "fetch_fx": lambda stage: real(stage, today=fx_today),
            "rebuild": (lambda: rebuilt.append(1)) if rebuild is None else rebuild,
            "late_series": lambda: {},
            "closed_series": lambda: {},
        }
        with contextlib.ExitStack() as stack:
            for name, value in stubs.items():
                stack.enter_context(mock.patch.object(F, name, value))
            for p in patches:
                stack.enter_context(p)
            with open(os.devnull, "w") as dn, contextlib.redirect_stdout(dn), contextlib.redirect_stderr(dn):
                F.main()
        return rec, rebuilt

    PRICES = [("ok", "wb-pink", "updated"), ("ok", "eia-spot", "updated")]
    FREIGHT = [("ok", s, "updated") for s in ("bls", "dallasfed", "nyfed")]

    def assert_prices_as_before(self, rec, rebuilt):
        self.assertEqual(rec.of("wb-pink", "eia-spot"), self.PRICES)
        self.assertEqual(rec.of("bls", "dallasfed", "nyfed"), self.FREIGHT)
        self.assertEqual(rebuilt, [1])  # data/prices is rebuilt as it always was

    def test_main_cache_current_records_up_to_date_with_no_request(self):
        self.seed()
        rec, rebuilt = self.run_main(fx_today="2026-11-18")
        self.assert_prices_as_before(rec, rebuilt)
        self.assertEqual(self.requests, [])
        (call,) = [c for c in rec.calls if c[1] == "ecb-fx"]
        self.assertEqual(call[:4], ("ok", "ecb-fx", "up to date", "2026-10"))
        self.assertEqual(call[4], len(fx.months_between(fx.START, "2026-10")))
        self.assertEqual(rec.calls[-1][1], "ecb-fx")  # recorded last

    def test_main_stale_cache_reads_the_file_once_builds_the_data_file_and_records_the_month(self):
        self.seed()
        fx.build_file()
        old_data = read_bytes(self.data)
        self.serve = rows_through("2026-12-02")
        rec, rebuilt = self.run_main()
        self.assert_prices_as_before(rec, rebuilt)
        self.assertEqual(len(self.requests), 1)
        (call,) = [c for c in rec.calls if c[1] == "ecb-fx"]
        self.assertEqual(call[:4], ("ok", "ecb-fx", "updated", "2026-11"))
        self.assertEqual(call[5], {"asof": "2026-12-02"})
        # the data file was built from the new cache, byte for byte what build() gives
        self.assertEqual(fx.cache_to(), "2026-11")
        self.assertEqual(read_bytes(self.data), fx.dumps_data(fx.build(fx.read_cache())).encode("utf-8"))
        self.assertNotEqual(read_bytes(self.data), old_data)

    def test_main_refused_download_records_one_failure_of_the_rates_and_nothing_else_changes(self):
        self.seed()
        fx.build_file()
        files = (self.cache_bytes(), read_bytes(self.data))
        self.serve = fetch.FetchError("HTTP 403 for the ECB's address")
        rec, rebuilt = self.run_main()
        self.assert_prices_as_before(rec, rebuilt)
        fails = [c for c in rec.calls if c[0] == "fail"]
        self.assertEqual([c[1] for c in fails], ["ecb-fx"])
        self.assertIn("HTTP 403", fails[0][2])
        self.assertEqual((self.cache_bytes(), read_bytes(self.data)), files)

    def test_main_changed_shape_is_refused_and_nothing_else_changes(self):
        self.seed()
        fx.build_file()
        files = (self.cache_bytes(), read_bytes(self.data))
        self.serve = rows_through("2026-12-02")[:200]
        rec, rebuilt = self.run_main()
        self.assert_prices_as_before(rec, rebuilt)
        fails = [c for c in rec.calls if c[0] == "fail"]
        self.assertEqual([c[1] for c in fails], ["ecb-fx"])
        self.assertIn("file refused", fails[0][2])
        self.assertEqual((self.cache_bytes(), read_bytes(self.data)), files)

    def test_main_a_file_with_no_new_month_is_a_success_not_yet(self):
        self.seed()
        self.serve = rows_through("2026-11-30")
        rec, rebuilt = self.run_main(fx_today="2026-12-01")
        self.assert_prices_as_before(rec, rebuilt)
        (call,) = [c for c in rec.calls if c[1] == "ecb-fx"]
        self.assertEqual(call[:4], ("ok", "ecb-fx", "not yet", "2026-10"))

    # ---- whatever the rates do, the price sources are recorded as before
    def test_a_rates_module_that_raises_marks_the_rates_only(self):
        class Broken:
            FxRefused = fx.FxRefused
            CACHE, DATA, ZIP_NAME = fx.CACHE, fx.DATA, fx.ZIP_NAME

            def needed_month(self, today=None):
                raise RuntimeError("the rates module is broken")

        rec, rebuilt = self.run_main(patches=[mock.patch.object(F, "fx", Broken())])
        self.assert_prices_as_before(rec, rebuilt)
        fails = [c for c in rec.calls if c[0] == "fail"]
        self.assertEqual([c[1] for c in fails], ["ecb-fx"])
        self.assertIn("RuntimeError", fails[0][2])
        self.assertIn("broken", fails[0][2])

    def test_a_rates_module_that_cannot_be_imported_marks_the_rates_only(self):
        rec, rebuilt = self.run_main(patches=[mock.patch.object(F, "fx", None), mock.patch.object(F, "FX_IMPORT_ERROR", "SyntaxError: a made fault")])
        self.assert_prices_as_before(rec, rebuilt)
        fails = [c for c in rec.calls if c[0] == "fail"]
        self.assertEqual([c[1] for c in fails], ["ecb-fx"])
        self.assertIn("cannot be imported", fails[0][2])
        self.assertIn("made fault", fails[0][2])

    def test_a_rates_module_that_fails_when_it_is_imported_does_not_stop_the_price_job_from_loading(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location("fetch_prices_without_rates", os.path.join(ROOT, "pipeline", "prices", "fetch_prices.py"))
        mod = importlib.util.module_from_spec(spec)
        with mock.patch.dict(sys.modules, {"fx": None}):  # `import fx` then raises ImportError
            spec.loader.exec_module(mod)
        self.assertIsNone(mod.fx)
        self.assertRegex(mod.FX_IMPORT_ERROR, r"^(ImportError|ModuleNotFoundError): ")
        info, err, updated = mod.fetch_fx(self.stage, today="2026-12-02")
        self.assertEqual((info, updated), (None, False))
        self.assertIn("cannot be imported", err)
        self.assertEqual(self.requests, [])
        # and the module that loaded is the one the other tests use
        self.assertIsNone(F.FX_IMPORT_ERROR)

    def test_a_step_that_raises_outside_fetch_fx_marks_the_rates_only(self):
        def boom(stage):
            raise ValueError("outside the step's own try")

        rec, rebuilt = self.run_main(patches=[mock.patch.object(F, "fetch_fx", boom)])
        self.assert_prices_as_before(rec, rebuilt)
        fails = [c for c in rec.calls if c[0] == "fail"]
        self.assertEqual([c[1] for c in fails], ["ecb-fx"])

    def test_a_data_file_that_cannot_be_built_puts_the_cache_back_and_marks_the_rates_only(self):
        self.seed()
        fx.build_file()
        files = (self.cache_bytes(), read_bytes(self.data))
        self.serve = rows_through("2026-12-02")
        rec, rebuilt = self.run_main(patches=[mock.patch.object(fx, "build_file", side_effect=OSError("disk full"))])
        self.assert_prices_as_before(rec, rebuilt)
        fails = [c for c in rec.calls if c[0] == "fail"]
        self.assertEqual([c[1] for c in fails], ["ecb-fx"])
        self.assertIn("disk full", fails[0][2])
        # the cache and the data file are what they were: the next run asks again
        self.assertEqual((self.cache_bytes(), read_bytes(self.data)), files)
        self.assertEqual(fx.cache_to(), "2026-10")

    def test_a_failed_rebuild_of_the_prices_does_not_mark_the_rates(self):
        self.seed()
        self.serve = rows_through("2026-12-02")

        def rebuild():
            raise RuntimeError("build_prices failed: the Pink Sheet changed shape")

        rec, rebuilt = self.run_main(rebuild=rebuild)
        self.assertEqual([c[:2] for c in rec.calls if c[1] in ("wb-pink", "eia-spot")], [("fail", "wb-pink"), ("fail", "eia-spot")])
        (call,) = [c for c in rec.calls if c[1] == "ecb-fx"]
        self.assertEqual(call[:3], ("ok", "ecb-fx", "updated"))
        self.assertEqual(fx.cache_to(), "2026-11")

    def test_the_rates_are_not_part_of_rebuild_and_are_read_in_a_step_of_their_own(self):
        import inspect

        for name in ("rebuild", "late_series", "closed_series", "fetch_pink", "fetch_eia", "fetch_freight"):
            self.assertNotRegex(inspect.getsource(getattr(F, name)), r"fx|ecb", name)
        main = inspect.getsource(F.main)
        # the rates come after every other source: fetched, rebuilt, late-checked and recorded; the record of the rates is the last one
        for before in ("fetch_pink(stage)", "fetch_eia(stage)", "fetch_freight(stage)", "rebuild()", "late_series()", "record_success(src"):
            self.assertLess(main.index(before), main.index("fetch_fx(fx_stage)"), before)
        self.assertGreater(main.index('record_success("ecb-fx"'), main.index("record_success(src"))
        self.assertLess(main.index("fetch_fx(fx_stage)"), main.index('record_success("ecb-fx"'))
        self.assertEqual(main.count("fetch_fx("), 1)
        # the data file is built in the block that writes the cache (and not in main()), after the file is read and before the block ends
        self.assertNotIn("build_fx()", main)
        block = inspect.getsource(F.read_ecb)
        self.assertLess(block.index("fx.update_from_zip("), block.index("build_fx()"))
        self.assertLess(block.index("fx_snapshot()"), block.index("fx.update_from_zip("))
        self.assertLess(block.index("build_fx()"), block.index("fx_restore(before)"))
        # the rates are in none of the lists of price sources
        self.assertNotIn("ecb-fx", F.FREIGHT_SOURCES)

    def test_the_data_file_is_built_in_the_same_block_as_the_cache_by_fetch_fx_alone(self):
        self.seed()
        fx.build_file()
        self.serve = rows_through("2026-12-02")
        info, err, updated = F.fetch_fx(self.stage, today="2026-12-02")
        self.assertEqual((err, updated, info["data_to"]), (None, True, "2026-11"))
        self.assertTrue(fx.data_is_current())
        self.assertEqual(json.loads(read_text(self.data))["to"], "2026-11")
        self.assertEqual(self.leftovers(), [])

    def test_a_step_cut_while_the_data_file_is_built_puts_the_two_files_back_and_the_cut_goes_on(self):
        self.seed()
        fx.build_file()
        files = (self.cache_bytes(), read_bytes(self.data))
        self.serve = rows_through("2026-12-02")
        with mock.patch.object(fx, "build_file", side_effect=KeyboardInterrupt("the time limit of the step")):
            with self.assertRaises(KeyboardInterrupt):
                F.fetch_fx(self.stage, today="2026-12-02")
        self.assertEqual((self.cache_bytes(), read_bytes(self.data)), files)
        self.assertEqual(self.leftovers(), [])
        # nothing was recorded here, and the next run reads the file again and writes both
        info, err, updated = F.fetch_fx(self.stage, today="2026-12-02")
        self.assertEqual((err, updated, info["data_to"]), (None, True, "2026-11"))
        self.assertTrue(fx.data_is_current())

    def test_a_data_file_that_cannot_be_built_is_reported_by_fetch_fx_with_the_two_files_as_before(self):
        self.seed()
        fx.build_file()
        files = (self.cache_bytes(), read_bytes(self.data))
        self.serve = rows_through("2026-12-02")
        with mock.patch.object(fx, "build_file", side_effect=OSError("disk full")):
            info, err, updated = F.fetch_fx(self.stage, today="2026-12-02")
        self.assertEqual((info, updated), (None, False))
        self.assertRegex(err, r"^data file not built: OSError: disk full")
        self.assertEqual((self.cache_bytes(), read_bytes(self.data)), files)

    # ---- the data file follows the cache, whatever the ECB answers
    def apart(self):
        """The two files as a step cut between the two writes leaves them: the cache at November, the data file at October (or no data file)."""
        self.seed()
        fx.build_file()
        old = read_bytes(self.data)
        fx.update_from_zip(self.zip(rows_through("2026-12-02"), name="nov.zip"), read="2026-12-02")
        self.assertEqual(fx.cache_to(), "2026-11")
        self.assertFalse(fx.data_is_current())
        self.assertEqual(read_bytes(self.data), old)
        return old

    def assert_healed(self):
        self.assertTrue(fx.data_is_current())
        self.assertEqual(read_bytes(self.data), fx.dumps_data(fx.build(fx.read_cache())).encode("utf-8"))
        self.assertEqual(json.loads(read_text(self.data))["to"], "2026-11")
        self.assertEqual(self.leftovers(), [])

    def test_a_data_file_behind_the_cache_is_built_again_when_the_cache_is_up_to_date(self):
        self.apart()
        info, err, updated = F.fetch_fx(self.stage, today="2026-12-03")  # needed month: November, which the cache holds: no request
        self.assertEqual((err, updated, info["note"], info["data_to"]), (None, False, "up to date", "2026-11"))
        self.assertEqual(self.requests, [])
        self.assert_healed()

    def test_a_data_file_behind_the_cache_is_built_again_when_the_ecb_cannot_be_read(self):
        old = self.apart()
        for error in (fetch.FetchError("HTTP 403 for the ECB's address"), fetch.FetchError("Timeout (timeout) after 2 attempts")):
            fx_data = old
            with open(self.data, "wb") as fh:
                fh.write(fx_data)
            self.assertFalse(fx.data_is_current())
            self.serve = error
            # the cache of the month before the current one is what the job wants: one month later it is behind, the download fails, and the data file is still made to match the cache
            info, err, updated = F.fetch_fx(self.stage, today="2027-01-06")
            self.assertEqual((info, updated), (None, False))
            self.assertRegex(err, r"^download failed: ")  # the failure of the rates is the ECB's, as before
            self.assert_healed()

    def test_a_data_file_behind_the_cache_is_built_again_when_the_file_has_no_new_month_or_is_refused(self):
        self.apart()
        self.serve = rows_through("2026-12-31")  # no rate of January yet: "not yet" in January's first run
        info, err, updated = F.fetch_fx(self.stage, today="2027-01-01")
        self.assertEqual((err, updated, info["note"]), (None, False, "not yet"))
        self.assert_healed()
        with open(self.data, "wb") as fh:
            fh.write(b"{}")
        self.serve = rows_through("2027-01-06")[:200]
        info, err, updated = F.fetch_fx(self.stage, today="2027-01-06")
        self.assertRegex(err, r"^file refused: ")
        self.assert_healed()

    def test_a_data_file_that_is_missing_unreadable_or_not_what_the_cache_gives_is_built_again(self):
        self.seed()
        fx.build_file()
        good = read_bytes(self.data)
        for damage in (None, b"", b"not json", good[:-10], good + b"\n", good.replace(b'"to":"2026-10"', b'"to":"2026-09"')):
            if damage is None:
                os.remove(self.data)
            else:
                with open(self.data, "wb") as fh:
                    fh.write(damage)
            self.assertFalse(fx.data_is_current(), damage)
            info, err, updated = F.fetch_fx(self.stage, today="2026-11-18")
            self.assertEqual((err, updated, info["note"]), (None, False, "up to date"))
            self.assertEqual(read_bytes(self.data), good)
        self.assertEqual(self.requests, [])

    def test_a_data_file_that_is_current_is_not_written_again(self):
        self.seed()
        fx.build_file()
        before = os.stat(self.data).st_mtime_ns
        with mock.patch.object(fx, "build_file", side_effect=AssertionError("built again")):
            info, err, updated = F.fetch_fx(self.stage, today="2026-11-18")
        self.assertEqual((err, updated), (None, False))
        self.assertEqual(os.stat(self.data).st_mtime_ns, before)

    def test_with_no_cache_and_no_data_file_nothing_is_built_and_nothing_is_raised(self):
        self.serve = fetch.FetchError("HTTP 403 for the ECB's address")
        info, err, updated = F.fetch_fx(self.stage, today="2026-12-02")
        self.assertEqual((info, updated), (None, False))
        self.assertRegex(err, r"^download failed: ")
        self.assertFalse(os.path.exists(self.data))
        self.assertTrue(fx.data_is_current())  # nothing to build it from

    def test_a_data_file_that_cannot_be_built_again_is_a_failure_of_the_rates_and_the_download_is_not_hidden(self):
        self.apart()
        with mock.patch.object(fx, "build_file", side_effect=OSError("read-only file system")):
            info, err, updated = F.fetch_fx(self.stage, today="2026-12-03")
        self.assertEqual((info, updated), (None, False))
        self.assertRegex(err, r"^data file not built: OSError: read-only")
        # a failed download and a data file that cannot be built: the failure named is the first, the download's
        self.serve = fetch.FetchError("HTTP 403 for the ECB's address")
        with mock.patch.object(fx, "build_file", side_effect=OSError("read-only file system")):
            info, err, updated = F.fetch_fx(self.stage, today="2027-01-06")
        self.assertRegex(err, r"^download failed: ")

    def test_main_heals_the_data_file_and_records_the_month_that_the_cache_holds(self):
        self.apart()
        rec, rebuilt = self.run_main(fx_today="2026-12-03")
        self.assert_prices_as_before(rec, rebuilt)
        self.assertEqual(self.requests, [])
        (call,) = [c for c in rec.calls if c[1] == "ecb-fx"]
        self.assertEqual(call[:4], ("ok", "ecb-fx", "up to date", "2026-11"))
        self.assert_healed()

    # ---- the order: the rates come last, so a cut or a slow ECB costs `ecb-fx` only
    def run_main_ordered(self, patches=()):
        """main() with every stage stubbed, as run_main, and the order of the calls kept; returns (recorder, order)."""
        order = []
        rec = Recorder()
        real_ok, real_fail = rec.record_success, rec.record_failure

        def ok(source, **kw):
            order.append("record " + source)
            return real_ok(source, **kw)

        def fail(source, error, **kw):
            order.append("record " + source)
            return real_fail(source, error, **kw)

        rec.record_success, rec.record_failure = ok, fail
        real = F.fetch_fx

        def stage_stub(name, value):
            def run(*a, **kw):
                order.append(name)
                return value
            return run

        stubs = {
            "status": rec,
            "fetch_pink": stage_stub("fetch_pink", ({"records": 800, "data_to": "2026-10", "state": {}}, None)),
            "fetch_eia": stage_stub("fetch_eia", ({"records": 9, "data_to": "2026-11-17", "state": {"last": {}}}, None, 8)),
            "fetch_freight": stage_stub("fetch_freight", {s: ({"records": 5, "data_to": "2026-10"}, None, True) for s in F.FREIGHT_SOURCES}),
            "fetch_fx": lambda stage: (order.append("fetch_fx"), real(stage, today="2026-12-02"))[1],
            "rebuild": lambda: order.append("rebuild"),
            "late_series": lambda: {},
            "closed_series": lambda: {},
        }
        with contextlib.ExitStack() as stack:
            for name, value in stubs.items():
                stack.enter_context(mock.patch.object(F, name, value))
            for p in patches:
                stack.enter_context(p)
            with open(os.devnull, "w") as dn, contextlib.redirect_stdout(dn), contextlib.redirect_stderr(dn):
                try:
                    F.main()
                except KeyboardInterrupt:
                    order.append("CUT")
        return rec, order

    def test_the_rates_are_read_after_everything_else_is_fetched_built_and_recorded(self):
        self.seed()
        fx.build_file()
        self.serve = rows_through("2026-12-02")
        rec, order = self.run_main_ordered()
        self.assertEqual(order[:3], ["fetch_pink", "fetch_eia", "fetch_freight"])
        self.assertEqual(order[3], "rebuild")
        self.assertEqual(order[4:], ["record wb-pink", "record eia-spot", "record bls", "record dallasfed", "record nyfed", "fetch_fx", "record ecb-fx"])

    def test_a_step_cut_during_the_rates_leaves_the_prices_rebuilt_and_recorded_and_the_two_files_as_they_were(self):
        self.seed()
        fx.build_file()
        files = (self.cache_bytes(), read_bytes(self.data))
        self.serve = KeyboardInterrupt("the time limit of the step, while the rates are downloaded")
        rec, order = self.run_main_ordered()
        self.assertEqual(order[-1], "CUT")
        self.assertIn("rebuild", order)
        self.assertEqual(rec.of("wb-pink", "eia-spot", "bls", "dallasfed", "nyfed"), self.PRICES + self.FREIGHT)
        self.assertEqual(rec.of("ecb-fx"), [])  # not recorded by the job; the finish action records it as failed (status.interrupted)
        self.assertEqual((self.cache_bytes(), read_bytes(self.data)), files)

    def test_a_step_cut_while_the_data_file_of_the_rates_is_built_leaves_the_prices_recorded_and_the_two_files_as_they_were(self):
        self.seed()
        fx.build_file()
        files = (self.cache_bytes(), read_bytes(self.data))
        self.serve = rows_through("2026-12-02")
        rec, order = self.run_main_ordered(patches=[mock.patch.object(fx, "build_file", side_effect=KeyboardInterrupt("the time limit"))])
        self.assertEqual(order[-1], "CUT")
        self.assertEqual(rec.of("wb-pink", "eia-spot", "bls", "dallasfed", "nyfed"), self.PRICES + self.FREIGHT)
        self.assertEqual((self.cache_bytes(), read_bytes(self.data)), files)

    def test_a_step_cut_before_the_rates_never_reaches_them(self):
        self.seed()
        fx.build_file()
        files = (self.cache_bytes(), read_bytes(self.data))
        self.serve = rows_through("2026-12-02")

        def cut(stage):
            raise KeyboardInterrupt("the time limit, while the freight sources are fetched")

        rec, order = self.run_main_ordered(patches=[mock.patch.object(F, "fetch_freight", cut)])
        self.assertNotIn("fetch_fx", order)
        self.assertEqual(self.requests, [])
        self.assertEqual((self.cache_bytes(), read_bytes(self.data)), files)
        self.assertEqual(rec.calls, [])


# ---------------------------------------------------------------- the first dates

class FirstDates(MockedDownloader):
    """A dry reading of the calendar: the runs of the weekly job (Wednesday 21:43 UTC and Thursday 09:43 UTC) on a made calendar, the cache carried
    from one run to the next. The ECB publishes the rates of a working day in the afternoon (Central European Time): at 21:43 on a Wednesday the
    file holds that Wednesday, at 09:43 on a Thursday it holds up to Wednesday. The calendar is made for the test: every weekday is a working day
    except the days listed; it is not the ECB's."""

    def runs(self, first, last):
        d = date.fromisoformat(first)
        while d <= last:
            if d.weekday() == 2:
                yield d, d  # Wednesday evening: the file holds this day
            if d.weekday() == 3:
                yield d, d - timedelta(days=1)  # Thursday morning: it holds up to the day before
            d += timedelta(days=1)

    def play(self, first, last, closed=()):
        """[(run day, file's newest day, 'none' | 'not yet' | 'updated', the cache's month after the run)] for each run."""
        out = []
        for day, newest in self.runs(first, date.fromisoformat(last)):
            before = len(self.requests)
            self.serve = rows_through(newest.isoformat(), closed)
            info, err, updated = F.fetch_fx(self.stage, today=day)
            self.assertIsNone(err, (day, err))
            asked = len(self.requests) - before
            out.append((day.isoformat(), newest.isoformat(), "none" if asked == 0 else info["note"], fx.cache_to()))
        return out

    def test_the_first_request_is_the_first_run_whose_file_holds_a_rate_of_the_new_month(self):
        # from the cache the seed gives (to October, the newest rate of 30 November) through the Wednesdays and Thursdays of December and January
        self.seed()
        self.assertEqual(fx.cache_to(), "2026-10")
        closed = {"2026-12-25", "2027-01-01"}
        runs = self.play("2026-12-02", "2027-02-11", closed)
        by_day = {r[0]: r for r in runs}
        # Wednesday 2 December: the file holds 1 and 2 December, so November is complete: the one request of the month
        self.assertEqual(by_day["2026-12-02"][2:], ("updated", "2026-11"))
        # Thursday 3 December and every run until the new year: the cache holds November, the month before the current one: no request
        for day, _, did, to in runs:
            if "2026-12-03" <= day <= "2026-12-31":
                self.assertEqual((did, to), ("none", "2026-11"), day)
        # the first Wednesday of January is the 6th (the 1st is closed and no run falls before it): the file holds 4 to 6 January, December is complete
        first_jan = [r for r in runs if r[0] >= "2027-01-01"][0]
        self.assertEqual(first_jan[0], "2027-01-06")
        self.assertEqual(first_jan[2:], ("updated", "2026-12"))
        self.assertEqual(by_day["2027-01-07"][2], "none")
        # never ahead of the file: after every run the cache ends at the month before the newest rate's month, or earlier
        for day, newest, did, to in runs:
            self.assertLessEqual(to, fx.previous_month(newest[:7]), day)
        # one request in each month of the window
        per_month = {}
        for day, _, did, _ in runs:
            per_month[day[:7]] = per_month.get(day[:7], 0) + (did != "none")
        self.assertEqual(per_month, {"2026-12": 1, "2027-01": 1, "2027-02": 1})

    def test_a_run_before_the_first_rate_of_the_month_asks_and_hears_not_yet_then_the_next_run_asks_again(self):
        """The 1st of a month on a Thursday: the run of the morning finds the file without a rate of the month (the day's rate comes in the
        afternoon): a success, 'not yet', and the cache as it was; the next Wednesday completes the month."""
        # 2026-10-01 is a Thursday. The cache ends at July: August is the month the first run of September completes.
        self.serve = rows_through("2026-08-31")
        fx.update_from_zip(self.zip(self.serve, name="aug.zip"), read="2026-09-01")
        self.assertEqual(fx.cache_to(), "2026-07")
        runs = self.play("2026-09-02", "2026-10-08")
        by_day = {r[0]: r for r in runs}
        self.assertEqual(by_day["2026-09-02"][2:], ("updated", "2026-08"))
        self.assertEqual(by_day["2026-09-03"][2], "none")
        self.assertEqual(by_day["2026-09-30"][2], "none")
        self.assertEqual(by_day["2026-10-01"][2:], ("not yet", "2026-08"))  # the file ends on 30 September
        self.assertEqual(by_day["2026-10-07"][2:], ("updated", "2026-09"))
        self.assertEqual(by_day["2026-10-08"][2], "none")

    def test_the_ecb_closed_on_the_first_day_of_the_year_gives_not_yet_until_a_rate_of_the_new_year_exists(self):
        """1 January 2025 was a Wednesday and a closed day: the evening run finds no rate of January, the morning run the next day neither (the
        rate of the 2nd comes in the afternoon), the next Wednesday completes December."""
        closed = {"2025-01-01"}
        self.serve = rows_through("2024-12-31", closed)
        fx.update_from_zip(self.zip(self.serve, name="dec.zip"), read="2025-01-01")
        self.assertEqual(fx.cache_to(), "2024-11")
        runs = self.play("2025-01-01", "2025-01-16", closed)
        self.assertEqual([(r[0], r[2], r[3]) for r in runs], [
            ("2025-01-01", "not yet", "2024-11"),
            ("2025-01-02", "not yet", "2024-11"),
            ("2025-01-08", "updated", "2024-12"),
            ("2025-01-09", "none", "2024-12"),
            ("2025-01-15", "none", "2024-12"),
            ("2025-01-16", "none", "2024-12"),
        ])
        self.assertEqual(fx.needed_month("2025-01-01"), "2024-12")


# ---------------------------------------------------------------- a server that trickles

class Trickling(Tmp):
    """The real downloader against a server of this test (127.0.0.1, a port from 5670 to 5679) that sends its file a few kB at a time, slower than
    the limit the job puts on the download: the limit is checked when a block of F.ECB_CHUNK bytes has arrived, so the download is stopped soon after
    the limit, not when the file ends. (With the downloader's default block of one MiB, a file of this size is never stopped before its end.)"""

    PORTS = range(5670, 5680)
    SLICE, PAUSE, TOTAL = 2048, 0.05, 204_800  # 40 kB a second: the file takes five seconds; a block of 16 KiB takes 0.4 s

    def setUp(self):
        super().setUp()
        import http.server
        import socketserver
        import threading

        test = self
        test.connections = 0

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                test.connections += 1
                try:
                    self.send_response(200)
                    self.send_header("Content-Type", "application/zip")
                    self.send_header("Content-Length", str(test.TOTAL))
                    self.end_headers()
                    sent = 0
                    body = b"PK\x03\x04" + b"0" * (test.SLICE - 4)
                    while sent < test.TOTAL:
                        self.wfile.write(body[:min(test.SLICE, test.TOTAL - sent)])
                        self.wfile.flush()
                        sent += test.SLICE
                        time.sleep(test.PAUSE)
                        body = b"1" * test.SLICE
                except (BrokenPipeError, ConnectionResetError, OSError):
                    pass

            def log_message(self, *a):
                pass

        socketserver.ThreadingTCPServer.allow_reuse_address = True
        self.server = None
        for port in self.PORTS:
            try:
                self.server = socketserver.ThreadingTCPServer(("127.0.0.1", port), Handler)
                break
            except OSError:
                continue
        if self.server is None:
            self.skipTest("no free port from 5670 to 5679")
        self.server.daemon_threads = True
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.url = "http://127.0.0.1:%d/eurofxref-hist.zip" % self.server.server_address[1]
        for name, value in (("ECB_ZIP", self.url), ("ECB_MAX_SECONDS", 1), ("ECB_MIN_INTERVAL", 0)):
            p = mock.patch.object(F, name, value)
            p.start()
            self.addCleanup(p.stop)
        for name, value in (("BACKOFF_BASE", 0.0),):
            p = mock.patch.object(fetch, name, value)
            p.start()
            self.addCleanup(p.stop)
        p = mock.patch.dict(os.environ, {"NO_PROXY": "127.0.0.1", "no_proxy": "127.0.0.1"})
        p.start()
        self.addCleanup(p.stop)
        quiet = contextlib.redirect_stdout(io.StringIO())
        quiet.__enter__()
        self.addCleanup(quiet.__exit__, None, None, None)
        self.stage = os.path.join(self.tmp, "stage")
        os.makedirs(self.stage)

    def test_a_server_that_trickles_is_stopped_soon_after_the_limit_and_the_cache_is_untouched(self):
        self.seed()
        fx.build_file()
        files = (read_bytes(self.cache), read_bytes(self.data))
        t0 = time.monotonic()
        info, err, updated = F.fetch_fx(self.stage, today="2026-12-02")
        took = time.monotonic() - t0
        self.assertEqual((info, updated), (None, False))
        self.assertRegex(err, r"^download failed: .*Timeout.* after %d attempts" % F.ECB_ATTEMPTS)
        # a limit of one second and a block of 0.4 s: each attempt stops after 1.2 s; the whole file would take five seconds an attempt
        self.assertLess(took, 6.0)
        self.assertEqual(self.connections, F.ECB_ATTEMPTS)
        self.assertEqual((read_bytes(self.cache), read_bytes(self.data)), files)
        self.assertEqual([f for f in os.listdir(self.stage)], [])  # no .part left

    def test_the_block_is_what_makes_the_limit_hold_with_the_default_block_the_download_is_stopped_only_when_the_file_ends(self):
        # the control: the downloader's own block (one MiB) with the same limit of one second is checked once, when the file has arrived
        dest = os.path.join(self.stage, "control.zip")
        t0 = time.monotonic()
        with self.assertRaises(fetch.FetchError):
            fetch.download(self.url, dest, kind="zip", min_bytes=1, min_interval=0, max_seconds=1, attempts=1)
        self.assertGreater(time.monotonic() - t0, 4.0)  # the whole file: 204,800 bytes at 40 kB a second


# ---------------------------------------------------------------- the module itself

class Module(unittest.TestCase):
    def test_the_module_downloads_nothing(self):
        text = read_text(os.path.join(ROOT, "pipeline", "prices", "fx.py"))
        for bad in ("urllib.request", "urlopen(", "requests.get(", "requests.Session(", "import requests", "import socket", "http.client"):
            self.assertNotIn(bad, text)
        self.assertNotIn("fetch.download", text)

    def test_the_assumption_that_the_ecb_does_not_revise_a_rate_is_worded_as_one(self):
        text = " ".join(read_text(os.path.join(ROOT, "pipeline", "prices", "fx.py")).split())
        self.assertIn("rests on an ASSUMPTION, not on a page", text)
        self.assertIn("No page read says so", text)
        self.assertEqual(fx.MAX_MOVE, 0.005)

    def test_the_six_currencies_and_the_constants_of_the_file(self):
        self.assertEqual(fx.CURRENCIES, ("USD", "JPY", "CNY", "INR", "AUD", "BRL"))
        self.assertEqual((fx.START, fx.OLDEST_DATE, fx.MIN_ROWS, fx.SIG_DIGITS, fx.SOURCE_ID), ("1999-01", "1999-01-04", 6500, 5, "ecb-fx"))


if __name__ == "__main__":
    unittest.main()
