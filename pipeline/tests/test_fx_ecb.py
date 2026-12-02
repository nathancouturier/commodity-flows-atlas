"""The ECB's exchange rates for the price drawer: pipeline/prices/fx.py, pipeline/cache/fx/ecb-monthly.json, data/price-tools/fx-monthly.json.

Everything here reads tracked files (the committed cache and data file, one fixture, the price series) or builds its own input; no raw/ and no network.
The two tests that read the zip saved on the machine of the person who made the first cache (the file is not on GitHub) skip when it is absent.

The fixture, pipeline/tests/fixtures/eurofxref_hist_excerpt.csv, is a copy of rows of the real file eurofxref-hist.csv (newest first, all 41 columns, the
header as the ECB writes it, with its trailing comma): all the days of January 1999, of March 2005 and of April 2005, and the first three days of May 2005.
Its companion eurofxref_hist_excerpt_about.json says what it is. What the numbers of the fixture are, worked by hand (the rates are in the file):
  January 1999, USD: 20 daily rates; their sum is 23.2156, so the mean is 23.2156 / 20 = 1.16078 (five significant digits: 1.1608).
  January 1999, JPY: 20 daily rates; their sum is 2626.97, so the mean is 2626.97 / 20 = 131.3485 (five significant digits: 131.35).
  JPY per US dollar in January 1999, the quotient of the two monthly means: 131.3485 / 1.16078 = 2626.97 / 23.2156 = 113.1554; the mean of the 20 daily
    quotients is 113.1633: the two differ by 0.007%.
  March 2005: 21 days, CNY quoted on none of them (N/A): null. April 2005: 21 days, CNY quoted on all of them: sum 224.869, mean 224.869 / 21 = 10.70805.
  May 2005: three days only, so May is not a complete month and is not published.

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
import unittest
import zipfile
from datetime import date, datetime, timedelta, timezone
from unittest import mock

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "prices"))
sys.path.insert(0, os.path.join(ROOT, "pipeline"))

import fx  # noqa: E402

FIXTURE = os.path.join(ROOT, "pipeline", "tests", "fixtures", "eurofxref_hist_excerpt.csv")
ABOUT = os.path.join(ROOT, "pipeline", "tests", "fixtures", "eurofxref_hist_excerpt_about.json")
COMMITTED_CACHE = os.path.join(ROOT, "pipeline", "cache", "fx", "ecb-monthly.json")
COMMITTED_DATA = os.path.join(ROOT, "data", "price-tools", "fx-monthly.json")
# the zip the first cache was made from: on the machine of the person who downloaded it, never on GitHub (the tests that use it skip without it)
SAVED_ZIP = "/tmp/claude-0/audit/work/8A/PTOOL/dl/eurofxref-hist.zip"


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

    def test_the_fixture_rows_are_the_rows_of_the_saved_file(self):
        if not os.path.exists(SAVED_ZIP):
            self.skipTest("the saved zip is not on this machine")
        with zipfile.ZipFile(SAVED_ZIP) as z:
            real = z.read(fx.CSV_NAME).decode("utf-8").splitlines()
        by_date = {line[:10]: line for line in real[1:]}
        lines = FIXTURE_TEXT.splitlines()
        self.assertEqual(lines[0], real[0])
        for line in lines[1:]:
            self.assertEqual(line, by_date[line[:10]])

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

    def test_the_cache_equals_what_the_saved_zip_gives(self):
        if not os.path.exists(SAVED_ZIP):
            self.skipTest("the saved zip is not on this machine")
        rows = fx.parse(fx._csv_text(SAVED_ZIP))
        self.assertEqual(fx.check(rows), [])
        mine = fx.monthly(rows)
        if COMMITTED["file"]["bytes"] == os.path.getsize(SAVED_ZIP):
            # the cache was made from this very file
            for k in ("start", "to", "asof", "ccy", "n"):
                self.assertEqual(mine[k], COMMITTED[k], k)
            return
        # another file has replaced it: the months both hold agree within the bound that check() applies
        months = fx.months_between(COMMITTED["start"], min(COMMITTED["to"], mine["to"]))
        for c in fx.CURRENCIES:
            for i in range(len(months)):
                a, b = COMMITTED["ccy"][c][i], mine["ccy"][c][i]
                self.assertEqual(a is None, b is None)
                if a is not None:
                    self.assertLessEqual(abs(a / b - 1), fx.MAX_MOVE)


# ---------------------------------------------------------------- how a rate is used

class CrossRate(unittest.TestCase):
    """A price in US dollars becomes a price in euros by division by the month's USD entry, and a price in another currency by multiplication by
    that currency's entry over the USD entry. METHODOLOGY section 7 ("Currencies") says so; PX8's code does it."""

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
