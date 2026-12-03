"""
Monthly average exchange rates for the currency switch of the price drawer: the European Central Bank's euro foreign exchange
reference rates, read from the zip the ECB publishes, kept as monthly means.

    .venv/bin/python -I pipeline/prices/fx.py --from-zip <eurofxref-hist.zip> [--read YYYY-MM-DD] [--last-modified "<header>"]
        check the zip, then write the cache (pipeline/cache/fx/ecb-monthly.json) and the data file (data/price-tools/fx-monthly.json).
        This is the by-hand route (docs/UPDATING.md): download the zip in a browser, then run it.
    .venv/bin/python -I pipeline/prices/fx.py --build
        write the data file from the cache alone (no zip, no request)

This module never downloads anything. The weekly prices job downloads the zip through common/fetch.py and hands the file to
update_from_zip(); the names and shapes below are what that job calls.

What is read. The file eurofxref-hist.csv inside the zip: a header `Date,USD,JPY,...`, then one row per TARGET working day, NEWEST FIRST
(the last row is the oldest, 1999-01-04), each currency quoted against the euro, `N/A` where a currency was not quoted.

What is kept. Six currencies (CURRENCIES; the euro itself is the base and has no array). For each, the arithmetic mean of the daily
rates published in a calendar month, with the number of rates that went into it. A month is kept only when it is complete: when the
file holds a rate dated in a LATER month. So on the file of 30 November the newest complete month is October. A currency has `null`
before its first month (CNY from 2005-04, BRL from 2008-01, INR from 2009-01 in the file read on 1 December 2026).

What a converted price needs. A price in US dollars becomes a price in euros by division by the USD entry of its month, and a price in
another currency by multiplication by that currency's entry over the USD entry (a quotient of two monthly means, which is not the mean
of the daily quotients: METHODOLOGY section 7, "Currencies").

check() refuses a file, and then the cache is not touched, when it does not look like the file this module was written for. One of its
rules rests on an ASSUMPTION, not on a page: that the ECB does not revise a rate it has published, so that a month already in the cache
cannot move by more than MAX_MOVE (0.5%) in a later file. No page read says so; a change that large is treated as a different file.
"""
import argparse
import csv
import io
import json
import math
import os
import sys
import zipfile
from datetime import date, datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))

CACHE = os.path.join(ROOT, "pipeline", "cache", "fx", "ecb-monthly.json")
DATA = os.path.join(ROOT, "data", "price-tools", "fx-monthly.json")

SOURCE_ID = "ecb-fx"  # the registry id (data/sources.json)
ZIP_NAME = "eurofxref-hist.zip"
CSV_NAME = "eurofxref-hist.csv"
FORMAT = 1
BASE = "EUR"
# the six currencies, and why these: METHODOLOGY section 7 ("Currencies"); USD first, because every price is in US dollars
CURRENCIES = ("USD", "JPY", "CNY", "INR", "AUD", "BRL")
START = "1999-01"  # the first month of the file: the euro starts on 1999-01-04
OLDEST_DATE = "1999-01-04"  # the last row of the file
MIN_ROWS = 6500  # a file shorter than this is not the file (it has about 7,100 rows and gains about 250 a year)
MAX_MOVE = 0.005  # a published month may move by at most this share in a later file (an assumption: see the top of the file)
SIG_DIGITS = 5  # the digits of the data file
MAX_CSV_BYTES = 20_000_000  # the csv is about 2 MB; a member declared larger than this is not opened
REASON_CHARS = 300


class FxRefused(Exception):
    """A file that check() refuses (or cannot be read as the rate file). The message is the short reason; nothing was written."""


# ---------------------------------------------------------------- months and dates

def _month_index(month):
    y, m = month.split("-")
    return int(y) * 12 + int(m) - 1


def _month_of(index):
    return "%04d-%02d" % (index // 12, index % 12 + 1)


def months_between(start, to):
    """The months from `start` to `to`, both included, as "YYYY-MM"."""
    return [_month_of(i) for i in range(_month_index(start), _month_index(to) + 1)]


def previous_month(month):
    return _month_of(_month_index(month) - 1)


def _day(text):
    """A date as written in the file ("YYYY-MM-DD"), or ValueError."""
    if not isinstance(text, str) or len(text) != 10 or text[4] != "-" or text[7] != "-":
        raise ValueError("not a date: %r" % (text,))
    return date.fromisoformat(text)


def _today(today):
    if today is None:
        return datetime.now(timezone.utc).date()
    if isinstance(today, datetime):
        return today.date()
    if isinstance(today, date):
        return today
    return _day(str(today))


def needed_month(today=None):
    """The month the cache should end at on `today` (a date, a datetime or "YYYY-MM-DD"; the UTC day when omitted): the month before
    the current UTC month, as "YYYY-MM". It is the newest month that can be complete, so a day in the first week of December gives
    November, and the 31st of a month gives the month before it."""
    d = _today(today)
    return previous_month("%04d-%02d" % (d.year, d.month))


# ---------------------------------------------------------------- reading the csv

def _number(text):
    """The value of a cell: None where the ECB quoted no rate (`N/A`, or an empty cell), a float, or the text itself when it is not a
    number (check() names it)."""
    t = (text or "").strip()
    if t in ("", "N/A"):
        return None
    try:
        return float(t)
    except ValueError:
        return t


def parse(text):
    """The rows of eurofxref-hist.csv, in the order of the file, as dicts: "Date" ("YYYY-MM-DD", validated) and one entry for each of
    CURRENCIES that the header names (a float, None for `N/A`, or the text of a cell that is not a number: check() reports it). The
    other columns are not read. A header with no Date column gives rows with "Date" None; a date that is not a date raises FxRefused."""
    reader = csv.reader(io.StringIO(text))
    try:
        header = [h.strip() for h in next(reader)]
    except StopIteration:
        return []
    at = {name: i for i, name in enumerate(header) if name == "Date" or name in CURRENCIES}
    rows = []
    for n, cells in enumerate(reader, start=2):
        if not any(c.strip() for c in cells):
            continue
        row = {}
        for name, i in at.items():
            cell = cells[i] if i < len(cells) else ""
            if name == "Date":
                cell = cell.strip()
                try:
                    _day(cell)
                except ValueError:
                    raise FxRefused("line %d of the csv: %r is not a date" % (n, cell[:20]))
                row[name] = cell
            else:
                row[name] = _number(cell)
        if "Date" not in at:
            row["Date"] = None
        rows.append(row)
    return rows


# ---------------------------------------------------------------- the monthly means

def monthly(rows, previous=None, file=None):
    """The cache document made from the rows (numbers and None only: check() first). One value per currency per month from START to
    `to`, the last complete month: a month is complete when the file holds a rate dated in a later month, so `to` is the month before
    the newest row's month. A value is the arithmetic mean of the daily rates published in the month (the `N/A` days left out), at
    full precision; None before a currency's first month; `n` holds the number of rates behind each value.
    `file` describes the zip the rows came from ({name, bytes, lastModified, read}); when it is not given, the `file` of `previous`
    (the cache this one replaces) is kept."""
    newest = max(r["Date"] for r in rows)
    to = previous_month(newest[:7])
    months = months_between(START, to)
    want = set(months)
    values = {c: {} for c in CURRENCIES}
    for r in sorted(rows, key=lambda r: r["Date"]):
        month = r["Date"][:7]
        if month not in want:
            continue
        for c in CURRENCIES:
            v = r[c]
            if v is None:
                continue
            if isinstance(v, str):
                raise ValueError("%s %s is not a number: %r" % (c, r["Date"], v))
            values[c].setdefault(month, []).append(v)
    ccy = {c: [math.fsum(values[c][m]) / len(values[c][m]) if m in values[c] else None for m in months] for c in CURRENCIES}
    n = {c: [len(values[c].get(m, ())) for m in months] for c in CURRENCIES}
    return {
        "format": FORMAT,
        "base": BASE,
        "start": START,
        "to": to,
        "asof": newest,
        "file": file if file is not None else (previous or {}).get("file"),
        "ccy": ccy,
        "n": n,
    }


# ---------------------------------------------------------------- the refusals

def check(rows, previous=None):
    """The problems that make a file unacceptable, as a list of short sentences (empty: accepted). `previous` is the cache the file
    would replace (None when there is none). The rules: the header has Date, USD and the five other currencies; at least MIN_ROWS
    rows; the oldest row (the LAST of the file, which is newest first) is dated OLDEST_DATE; no date twice; every quoted value is a
    positive number; the newest date is not older than the cache's `asof`; none of the six currencies has a month without a rate after
    its first month; and no month of the cache is gone from the file or has moved by more than MAX_MOVE (an assumption: the ECB is not
    known not to revise a rate)."""
    if not rows:
        return ["the csv holds no rows"]
    problems = []
    head = rows[0]
    if head.get("Date") is None:
        problems.append("the header has no Date column")
    for c in CURRENCIES:
        if c not in head:
            problems.append("the header has no %s column" % c)
    if len(rows) < MIN_ROWS:
        problems.append("%d rows, fewer than %d" % (len(rows), MIN_ROWS))
    if head.get("Date") is not None and rows[-1]["Date"] != OLDEST_DATE:
        problems.append("the oldest row (the last of the file) is dated %s, not %s" % (rows[-1]["Date"], OLDEST_DATE))
    if problems:
        return problems
    seen = set()
    for r in rows:
        if r["Date"] in seen:
            problems.append("the date %s appears twice" % r["Date"])
            break
        seen.add(r["Date"])
    for c in CURRENCIES:
        for r in rows:
            v = r[c]
            if v is not None and (isinstance(v, str) or not math.isfinite(v) or v <= 0):
                problems.append("%s on %s is not a positive number: %r" % (c, r["Date"], v))
                break
    if problems:
        return problems
    newest = max(r["Date"] for r in rows)
    if previous is not None and newest < previous["asof"]:
        problems.append("the newest date %s is older than the cache's %s" % (newest, previous["asof"]))
    new = monthly(rows)
    months = months_between(new["start"], new["to"])
    for c in CURRENCIES:
        first = next((i for i, v in enumerate(new["ccy"][c]) if v is not None), None)
        if first is None:
            problems.append("%s has no rate in any complete month" % c)
            continue
        for i in range(first, len(months)):
            if new["ccy"][c][i] is None:
                problems.append("%s has no rate in %s, after its first month %s" % (c, months[i], months[first]))
                break
    if previous is not None:
        index = {m: i for i, m in enumerate(months)}
        for c in CURRENCIES:
            for j, m in enumerate(months_between(previous["start"], previous["to"])):
                old = previous["ccy"][c][j]
                if old is None:
                    continue
                at = index.get(m)
                cur = new["ccy"][c][at] if at is not None else None
                if cur is None:
                    problems.append("%s %s is in the cache and not in the file" % (c, m))
                    break
                if abs(cur / old - 1) > MAX_MOVE:
                    problems.append("%s %s moved from %.6g to %.6g, more than %g%%" % (c, m, old, cur, MAX_MOVE * 100))
                    break
    return problems


# ---------------------------------------------------------------- the two documents on disk

def significant(x, digits=SIG_DIGITS):
    return float(f"{x:.{digits}g}")


def build(cache):
    """The data document (data/price-tools/fx-monthly.json) made from a cache document: the same months, each value kept to
    SIG_DIGITS significant digits, None where there is no rate. No file is read or written."""
    return {
        "s": SOURCE_ID,
        "base": cache["base"],
        "start": cache["start"],
        "to": cache["to"],
        "asof": cache["asof"],
        "ccy": {c: [None if v is None else significant(v) for v in cache["ccy"][c]] for c in CURRENCIES},
    }


def dumps_data(doc):
    """The data file as written: compact separators, no final newline."""
    return json.dumps(doc, separators=(",", ":"), ensure_ascii=False)


def dumps_cache(doc):
    """The cache as written: one line for each key, and for each currency, so that a weekly change shows as a few changed lines."""
    lines = ["{"]
    keys = [k for k in doc if k not in ("ccy", "n")]
    for k in keys:
        lines.append(" %s:%s," % (json.dumps(k), json.dumps(doc[k], separators=(",", ":"), ensure_ascii=False)))
    for k, last in (("ccy", False), ("n", True)):
        lines.append(" %s:{" % json.dumps(k))
        lines.append(",\n".join("  %s:%s" % (json.dumps(c), json.dumps(doc[k][c], separators=(",", ":"))) for c in CURRENCIES))
        lines.append(" }" + ("" if last else ","))
    lines.append("}")
    return "\n".join(lines)


def _valid_cache(doc):
    try:
        if doc["format"] != FORMAT or doc["base"] != BASE or doc["start"] != START:
            return False
        months = months_between(START, doc["to"])
        _day(doc["asof"])
        for key in ("ccy", "n"):
            if set(doc[key]) != set(CURRENCIES) or any(len(doc[key][c]) != len(months) for c in CURRENCIES):
                return False
        return True
    except (KeyError, TypeError, ValueError, AttributeError):
        return False


def read_cache(path=None):
    """The cache document, or None when there is no cache, it cannot be read or it is not of this format (the next update then
    rebuilds it from a whole file)."""
    try:
        with open(path or CACHE, encoding="utf-8") as fh:
            doc = json.load(fh)
    except (OSError, ValueError):
        return None
    return doc if _valid_cache(doc) else None


def cache_to(path=None):
    """The last month of the cache ("YYYY-MM"), or None when there is no usable cache."""
    doc = read_cache(path)
    return doc["to"] if doc else None


def _write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    os.replace(tmp, path)


def build_file(cache_path=None, data_path=None):
    """Write the data file from the cache. Returns the data document, or None, writing nothing and leaving the data file as it
    is, when there is no usable cache."""
    cache = read_cache(cache_path)
    if cache is None:
        return None
    doc = build(cache)
    _write(data_path or DATA, dumps_data(doc))
    return doc


def data_is_current(cache_path=None, data_path=None):
    """False when the data file is missing, cannot be read or is not, byte for byte, what build() gives from the cache (the rule the
    validator and the tests hold the two files to); True when it is, and also when there is no usable cache (there is nothing to
    build it from). The weekly job builds the data file again from the cache when this is False (a step cut between the two writes)."""
    cache = read_cache(cache_path)
    if cache is None:
        return True
    try:
        with open(data_path or DATA, "rb") as fh:
            return fh.read() == dumps_data(build(cache)).encode("utf-8")
    except OSError:
        return False


# ---------------------------------------------------------------- the zip

def _csv_text(path):
    try:
        with zipfile.ZipFile(path) as z:
            try:
                member = z.getinfo(CSV_NAME)
            except KeyError:
                raise FxRefused("the zip holds no %s" % CSV_NAME)
            if member.file_size > MAX_CSV_BYTES:
                raise FxRefused("%s is declared %d bytes, more than %d" % (CSV_NAME, member.file_size, MAX_CSV_BYTES))
            raw = z.read(member)
    except FxRefused:
        raise
    except (zipfile.BadZipFile, OSError, RuntimeError, EOFError, NotImplementedError) as e:
        raise FxRefused("the file is not a readable zip (%s)" % e.__class__.__name__)
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise FxRefused("%s is not utf-8 text" % CSV_NAME)


def update_from_zip(path, last_modified=None, read=None):
    """Check the zip and, when it holds a complete month the cache lacks, write the cache (the data file is written by build_file()).
    `last_modified` is the file's Last-Modified header when the caller has it; `read` the day it was read ("YYYY-MM-DD", the UTC day
    when omitted). Returns {"records": months in the cache, "data_to": its last month, "state": ..., "asof", "rows"}, where state is
    "updated" (the cache was written) or "not-yet" (the file holds no complete month after the cache's own: nothing was written, the
    ECB having published nothing of the new month yet). Raises FxRefused, with a short reason and the cache untouched, when the zip
    cannot be read or check() finds a problem."""
    rows = parse(_csv_text(path))
    previous = read_cache()
    problems = check(rows, previous)
    if problems:
        raise FxRefused("; ".join(problems)[:REASON_CHARS])
    file = {
        "name": ZIP_NAME,
        "bytes": os.path.getsize(path),
        "lastModified": last_modified,
        "read": read or _today(None).isoformat(),
    }
    new = monthly(rows, previous, file)
    info = {"records": len(months_between(new["start"], new["to"])), "data_to": new["to"], "asof": new["asof"], "rows": len(rows)}
    if previous is not None and new["to"] == previous["to"]:
        info["records"] = len(months_between(previous["start"], previous["to"]))
        info["state"] = "not-yet"
        return info
    _write(CACHE, dumps_cache(new))
    info["state"] = "updated"
    return info


def main(argv=None):
    ap = argparse.ArgumentParser(description="ECB monthly exchange rates: the cache and the data file")
    ap.add_argument("--from-zip", metavar="PATH", help="check the zip, then write the cache and the data file")
    ap.add_argument("--build", action="store_true", help="write the data file from the cache alone")
    ap.add_argument("--read", metavar="YYYY-MM-DD", help="the day the zip was downloaded (default: today, UTC)")
    ap.add_argument("--last-modified", metavar="TEXT", help="the Last-Modified header of the download, if known")
    args = ap.parse_args(argv)
    if bool(args.from_zip) == bool(args.build):
        ap.error("give --from-zip <path> or --build")
    if args.from_zip:
        try:
            info = update_from_zip(args.from_zip, last_modified=args.last_modified, read=args.read)
        except FxRefused as e:
            print("refused: %s" % e)
            return 1
        if info["state"] == "not-yet":
            print("not yet: the file (newest rate %s) holds no complete month after %s; the cache is as it was" % (info["asof"], info["data_to"]))
        else:
            print("updated: %d months to %s, newest rate %s (%d rows)" % (info["records"], info["data_to"], info["asof"], info["rows"]))
    doc = build_file()
    if doc is None:
        print("no usable cache: %s" % os.path.relpath(CACHE, ROOT))
        return 1
    print("data file: %s, %d months to %s" % (os.path.relpath(DATA, ROOT), len(months_between(doc["start"], doc["to"])), doc["to"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
