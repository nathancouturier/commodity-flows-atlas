"""
The yearly files of export grain inspections of the Federal Grain Inspection Service (USDA Agricultural Marketing Service), reduced to the
weekly and monthly sums by grain that the pace files of the commodity pages are built from.

    .venv/bin/python -I pipeline/season/fgis.py --first-load [--years 2021 2026] --read YYYY-MM-DD
        the robots file of the host, the listing page, then each year file CY<year>.csv into raw/fgis/ (a file that is already there is not asked for
        again), then the three caches. Eight requests with the default years, one at a time, at least five seconds apart, through common/fetch.py.
    .venv/bin/python -I pipeline/season/fgis.py --from-dir <folder> --read YYYY-MM-DD [--cache-dir <folder>]
        the same caches from the files CY<year>.csv of a folder on disk (and its listing.html, when it has one); no request
    run(stage_dir, read)
        the weekly step (pipeline/season/fetch_season.py calls it): the listing page, then the file of each year whose "last updated" text is not the one the
        meta file recorded, and the caches and the four pace files rewritten together only when every file passed its checks. One request when nothing changed.

What a file is. One row per inspection certificate: the Thursday that ends the week (`Thursday`), the date of the certificate (`Cert Date`), the
grain, the marketing year the file gives (`MKT YR`), the weight in metric tons and in pounds. The files are named for the calendar year of the
certificate date. A week ends on a Thursday and can hold certificates of two calendar years, so one Thursday can live in two files; a marketing
year can begin inside a week, so one Thursday can hold two marketing years.

What is kept (pipeline/cache/): the sum of `Metric Ton` by (calendar-year file, marketing year, grain, Thursday) and by (year and month of the
certificate date, grain), for the four grains of the pages; never a row of a file, a destination, a port or a carrier. The facts of the whole
file that no sum of four grains gives back (its latest Thursday, `through`, all grains) are kept in the meta file when the file is read.

Every number of this module that is an assumption is a named constant with the reason (TOTAL_TOLERANCE, ROW_TOLERANCE_T, MAX_BAD_ROW_SHARE,
MIN_SHARE_OF_CACHE). No clock is read: the day of a reading is the --read argument.
"""
import argparse
import csv
import datetime
import json
import os
import re
import sys
import urllib.robotparser
from collections import namedtuple

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(HERE, ".."))
from common import fetch  # noqa: E402

HOST = "https://fgisonline.ams.usda.gov"
ROBOTS = HOST + "/robots.txt"
LISTING = HOST + "/ExportGrainReport/"
FILE_URL = HOST + "/ExportGrainReport/CY{year}.csv"
PAUSE = 5.0     # seconds between two requests to the host: the least that is kept
ATTEMPTS = 2    # one retry after a refusal or a reset, then stop
STEP_PAUSE = 3.0   # seconds between two requests of the weekly step (the helper's 1.5 raised): the listing and at most a few files, once a week
# MIN_FILE_BYTES: the least a year file may weigh. The first file of a new calendar year holds the certificates of a few days, so it is small; an error page or a
# stub is smaller still (the atlas's own limit; the checks of check_new then judge the content).
MIN_FILE_BYTES = 10_000

CACHE_DIR = os.path.join(ROOT, "pipeline", "cache")
STAGE = os.path.join(ROOT, "raw", "fgis")
WEEKLY_NAME, MONTHLY_NAME, META_NAME = "fgis_weekly.csv", "fgis_monthly.csv", "fgis_meta.json"
WEEKLY_HEADER = ("cy", "mkt_yr", "grain", "thursday", "mt")
MONTHLY_HEADER = ("year", "month", "grain", "mt")
FIRST_YEAR, LAST_YEAR = 2021, 2026   # the default years of the first load: the six files the pace files start from

GRAINS = ("CORN", "SOYBEANS", "WHEAT", "SORGHUM")   # the grains of the four pages; the other grains of the files are left out of the caches
# The names of the columns that the reader needs. The header of a file has trailing spaces on some names ("HT ", "BCFM "): every name is stripped.
REQUIRED = ("Thursday", "Cert Date", "Grain", "MKT YR", "Metric Ton", "Pounds")
POUNDS_PER_TONNE = 2204.62   # the factor the files themselves use (measured on the six files: the difference of the totals is the tolerance below)

# Tolerances, measured on the six files read for the first load (CY2021 to CY2026, 148,051 rows):
# TOTAL_TOLERANCE: the total of `Metric Ton` and the total of `Pounds` / POUNDS_PER_TONNE of one file differ by 1.2e-5 to 1.8e-5 of the tonnes;
#   a thousandth is about sixty times the largest, and still refuses a file whose weight column is in another unit (a factor of two or more) or
#   whose two columns have been mixed up.
# ROW_TOLERANCE_T: the files give every row in whole tonnes, so a row differs from its pounds by at most half a tonne plus the effect of the factor
#   on a large lot; the largest difference of a row, over the six files, is 0.568 t, so one tonne.
# MAX_BAD_ROW_SHARE: a row beyond ROW_TOLERANCE_T is a misprint of the source, not a change of unit; a file is refused when more than a thousandth
#   of its rows are (no row of the six files is).
TOTAL_TOLERANCE = 1e-3
ROW_TOLERANCE_T = 1.0
MAX_BAD_ROW_SHARE = 1e-3
# MIN_SHARE_OF_CACHE: a file that gives fewer than half the weekly rows that the cache holds for the same calendar year is not a revision, it is a
# damaged or cut file (the atlas's own limit, the one of the other readers of the weekly job).
MIN_SHARE_OF_CACHE = 0.5

LISTING_PATTERN = re.compile(r"<a href='CY(\d{4})\.csv'>Export Grain Inspection \d{4} \(last updated ([^)]+)\)</a>")
DAY = re.compile(r"\d{8}")
ISO = re.compile(r"\d{4}-\d{2}-\d{2}")
HTML_START = re.compile(rb"^\s*(<!doctype|<html|<head|<body)", re.IGNORECASE)


class SeasonError(Exception):
    """A listing, a file or a cache that is not what this module was written for."""


class HostStopped(SeasonError):
    """The host is not asked for anything more (a robots file that forbids the path, or an answer that is not a robots file)."""


YearRead = namedtuple("YearRead", "grain_rows through rows tonnes pounds bad_rows cert_years")
YearRead.__doc__ = """What read_year gives back. grain_rows: the rows of the four grains, as (thursday, cert_date, grain, mkt_yr, tonnes) with the two dates in
ISO form; through: the latest Thursday of the whole file, all grains, ISO; rows: the number of rows of the whole file; tonnes and pounds: the totals of
the whole file; bad_rows: the rows whose tonnes differ from their pounds by more than ROW_TOLERANCE_T; cert_years: the set of the calendar years of the
certificate dates of the whole file."""

Cache = namedtuple("Cache", "weekly monthly meta")
Cache.__doc__ = """The three caches in memory: weekly rows (cy, mkt_yr, grain, thursday, mt), monthly rows (year, month, grain, mt), the meta dict."""


# ------------------------------------------------------------------------------------------------------------------ the listing
def parse_listing(html):
    """{year: the text the listing gives for its last update} from the listing page, e.g. {"2026": "11/30/2026 2:15:03 PM"}. No time zone is stated, so
    the text is kept as the page gives it, compared for equality and never converted. An empty result is an error."""
    found = {}
    for year, text in LISTING_PATTERN.findall(html or ""):
        found[year] = text.strip()
    if not found:
        raise SeasonError("the listing page names no year file (no link of the form CY<year>.csv with its 'last updated' text)")
    return dict(sorted(found.items()))


# ------------------------------------------------------------------------------------------------------------------ the reader
def iso(day):
    return f"{day[:4]}-{day[4:6]}-{day[6:]}"


def _day(value, name, number):
    if value is None or not DAY.fullmatch(value.strip()):
        raise SeasonError(f"row {number}: {name} is not a date of the form YYYYMMDD")
    day = value.strip()
    try:
        datetime.date(int(day[:4]), int(day[4:6]), int(day[6:]))
    except ValueError:
        raise SeasonError(f"row {number}: {name} {day} is not a date")
    return iso(day)


def _number(value, name, number):
    try:
        x = float(value)
    except (TypeError, ValueError):
        raise SeasonError(f"row {number}: {name} is not a number")
    if x != x or x < 0:
        raise SeasonError(f"row {number}: {name} is negative or not a number")
    return x


def row_tonnes(weight, pounds):
    """The weight of a row in tonnes: the column `Metric Ton` (the column in pounds is never read as tonnes)."""
    return weight


def check_tolerance(tonnes, pounds, bad_rows, rows):
    """Refuse a file whose tonnes do not agree with its pounds: the totals by TOTAL_TOLERANCE, the rows by ROW_TOLERANCE_T (MAX_BAD_ROW_SHARE of them
    may differ more)."""
    expected = pounds / POUNDS_PER_TONNE
    if tonnes <= 0 or abs(tonnes - expected) > TOTAL_TOLERANCE * tonnes:
        raise SeasonError(f"the tonnes of the file ({tonnes:,.0f}) differ from its pounds / {POUNDS_PER_TONNE} ({expected:,.0f}) by more than "
                          f"{TOTAL_TOLERANCE:g} of the tonnes")
    if bad_rows > MAX_BAD_ROW_SHARE * rows:
        raise SeasonError(f"{bad_rows} of {rows} rows differ from their pounds / {POUNDS_PER_TONNE} by more than {ROW_TOLERANCE_T:g} t")


def read_year(path):
    """Read one calendar-year file: its rows of the four grains and the facts of the whole file (YearRead). Raises SeasonError when the file is an HTML page,
    lacks one of the names in REQUIRED, has a row that is not readable, or has tonnes that disagree with its pounds beyond the tolerance."""
    with open(path, "rb") as fh:
        first = fh.read(2048)
    if HTML_START.match(first.lstrip(b"\xef\xbb\xbf")) or b"<html" in first.lower():
        raise SeasonError("the file is an HTML page, not a CSV file")
    try:
        with open(path, newline="", encoding="utf-8-sig") as fh:
            reader = csv.DictReader(fh)
            names = [(c or "").strip() for c in (reader.fieldnames or [])]
            missing = [n for n in REQUIRED if n not in names]
            if missing:
                raise SeasonError("the file lacks the column " + ", ".join(repr(n) for n in missing))
            reader.fieldnames = names
            grain_rows, through = [], ""
            rows, tonnes, pounds, bad, cert_years = 0, 0.0, 0.0, 0, set()
            for number, row in enumerate(reader, start=2):
                rows += 1
                thursday = _day(row["Thursday"], "Thursday", number)
                cert = _day(row["Cert Date"], "Cert Date", number)
                grain = (row["Grain"] or "").strip().upper()
                weight = _number(row["Metric Ton"], "Metric Ton", number)
                lb = _number(row["Pounds"], "Pounds", number)
                tonnes += weight
                pounds += lb
                if abs(weight - lb / POUNDS_PER_TONNE) > ROW_TOLERANCE_T:
                    bad += 1
                cert_years.add(int(cert[:4]))
                if thursday > through:
                    through = thursday
                if grain in GRAINS:
                    my = (row["MKT YR"] or "").strip()
                    if not re.fullmatch(r"\d{4}", my):
                        raise SeasonError(f"row {number}: MKT YR {my!r} is not four digits")
                    grain_rows.append((thursday, cert, grain, my, row_tonnes(weight, lb)))
    except (UnicodeDecodeError, csv.Error) as e:
        raise SeasonError(f"the file is not a readable CSV file ({e.__class__.__name__})")
    if rows == 0:
        raise SeasonError("the file holds no row")
    check_tolerance(tonnes, pounds, bad, rows)
    return YearRead(grain_rows, through, rows, tonnes, pounds, bad, frozenset(cert_years))


def weekly_rows(rows, cy):
    """[(cy, mkt_yr, grain, thursday, tonnes)]: the sum of the tonnes of the rows of one calendar-year file by (marketing year, grain, Thursday)."""
    total = {}
    for thursday, _cert, grain, my, t in rows:
        key = (my, grain, thursday)
        total[key] = total.get(key, 0.0) + t
    return sorted((cy, my, grain, thursday, int(round(t))) for (my, grain, thursday), t in total.items())


def monthly_rows(rows):
    """[(year, month, grain, tonnes)]: the sum of the tonnes by the year and month of the certificate date and by grain."""
    total = {}
    for _thursday, cert, grain, _my, t in rows:
        key = (int(cert[:4]), int(cert[5:7]), grain)
        total[key] = total.get(key, 0.0) + t
    return sorted((year, month, grain, int(round(t))) for (year, month, grain), t in total.items())


# ------------------------------------------------------------------------------------------------------------------ the caches
def empty_cache():
    return Cache([], [], {"listed": {}, "size": {}, "through": "", "read": ""})


def load_cache(cache_dir=CACHE_DIR):
    """The three caches of a folder (empty when a file is not there)."""
    weekly, monthly, meta = [], [], empty_cache().meta
    path = os.path.join(cache_dir, WEEKLY_NAME)
    if os.path.exists(path):
        with open(path, newline="", encoding="utf-8") as fh:
            reader = csv.reader(fh)
            if tuple(next(reader, ())) != WEEKLY_HEADER:
                raise SeasonError(WEEKLY_NAME + " has not the header " + ",".join(WEEKLY_HEADER))
            weekly = [(int(r[0]), r[1], r[2], r[3], int(r[4])) for r in reader if r]
    path = os.path.join(cache_dir, MONTHLY_NAME)
    if os.path.exists(path):
        with open(path, newline="", encoding="utf-8") as fh:
            reader = csv.reader(fh)
            if tuple(next(reader, ())) != MONTHLY_HEADER:
                raise SeasonError(MONTHLY_NAME + " has not the header " + ",".join(MONTHLY_HEADER))
            monthly = [(int(r[0]), int(r[1]), r[2], int(r[3])) for r in reader if r]
    path = os.path.join(cache_dir, META_NAME)
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            meta = json.load(fh)
    return Cache(weekly, monthly, meta)


def _csv_text(header, rows):
    out = [",".join(header)]
    out.extend(",".join(str(v) for v in row) for row in rows)
    return "\n".join(out) + "\n"


def meta_text(meta):
    ordered = {"listed": dict(sorted(meta["listed"].items())), "size": dict(sorted(meta["size"].items())),
               "through": meta["through"], "read": meta["read"]}
    return json.dumps(ordered, indent=1, ensure_ascii=False) + "\n"


def cache_texts(cache):
    """The text of the three files of a cache: sorted rows, a trailing newline, nothing that depends on the clock."""
    return {WEEKLY_NAME: _csv_text(WEEKLY_HEADER, sorted(cache.weekly)),
            MONTHLY_NAME: _csv_text(MONTHLY_HEADER, sorted(cache.monthly)),
            META_NAME: meta_text(cache.meta)}


def write_cache(cache, cache_dir=CACHE_DIR):
    """Write the three files of a cache, each only when its text differs from the file's (a second run moves no byte). Returns the names written."""
    os.makedirs(cache_dir, exist_ok=True)
    written = []
    for name, text in cache_texts(cache).items():
        path = os.path.join(cache_dir, name)
        if os.path.exists(path):
            with open(path, encoding="utf-8", newline="") as fh:
                if fh.read() == text:
                    continue
        with open(path, "w", encoding="utf-8", newline="") as fh:
            fh.write(text)
        written.append(name)
    return written


def replace_year(cache, cy, weekly, monthly):
    """A cache in which the rows of the calendar year ``cy`` (its weekly rows, and the monthly rows of that year) are those given and no other row
    moves. The rows of the year are replaced, never appended to; the cache given is not changed."""
    kept_weekly = [r for r in cache.weekly if r[0] != cy]
    kept_monthly = [r for r in cache.monthly if r[0] != cy]
    return Cache(sorted(kept_weekly + list(weekly)), sorted(kept_monthly + list(monthly)), cache.meta)


def latest_year(meta):
    years = [int(y) for y in meta.get("size", {})]
    return max(years) if years else None


def cache_through(cache, cy):
    """The latest Thursday that the cache knows for the file of the year ``cy``: the meta's `through` (the whole file, all grains) for the latest year,
    the latest Thursday of the cache's rows of the year for another (the whole-file value of an older file is not kept)."""
    if latest_year(cache.meta) == cy and cache.meta.get("through"):
        return cache.meta["through"]
    days = [r[3] for r in cache.weekly if r[0] == cy]
    return max(days) if days else None


def check_new(cy, new, cache, listed):
    """The reasons not to take a new file of the calendar year ``cy`` into the cache (an empty list: it is accepted). ``new`` is the path of the file, or
    the YearRead of it; ``listed`` is the listing's {year: text}. The reasons: the year is not in the listing; any refusal of read_year; fewer than
    MIN_SHARE_OF_CACHE of the weekly rows that the cache holds for the same year; a latest Thursday earlier than the cache's `through` for that year;
    a certificate dated in another calendar year than the file's."""
    problems = []
    if str(cy) not in (listed or {}):
        problems.append(f"the year {cy} is not in the listing")
    if isinstance(new, YearRead):
        read = new
    else:
        try:
            read = read_year(new)
        except SeasonError as e:
            return problems + [str(e)]
        except OSError as e:
            return problems + [f"the file cannot be read ({e.__class__.__name__})"]
    others = sorted(read.cert_years - {cy})
    if others:
        problems.append(f"the file of {cy} holds certificates dated in {', '.join(str(y) for y in others)}")
    have = [r for r in cache.weekly if r[0] == cy]
    got = len(weekly_rows(read.grain_rows, cy))
    if have and got < MIN_SHARE_OF_CACHE * len(have):
        problems.append(f"the file gives {got} weekly rows against {len(have)} in the cache for {cy}: fewer than half")
    known = cache_through(cache, cy)
    if known and read.through < known:
        problems.append(f"the latest Thursday of the file ({read.through}) is earlier than the cache's ({known})")
    return problems


def accept_year(cache, cy, path, listing, read, size=None):
    """(problems, cache): the cache with the file of the year ``cy`` in it when check_new has no objection, else the cache as it was. The meta records the
    listing's text of the year, the size of the file, its `through` (when the year is the latest) and the day of the reading ``read``."""
    try:
        got = path if isinstance(path, YearRead) else read_year(path)
    except (SeasonError, OSError):
        return check_new(cy, path, cache, listing), cache
    problems = check_new(cy, got, cache, listing)
    if problems:
        return problems, cache
    out = replace_year(cache, cy, weekly_rows(got.grain_rows, cy), monthly_rows(got.grain_rows))
    meta = json.loads(json.dumps(cache.meta))
    meta["listed"][str(cy)] = listing[str(cy)]
    if size is None:
        size = os.path.getsize(path)
    meta["size"][str(cy)] = size
    if latest_year(meta) == cy:
        meta["through"] = got.through
    meta["read"] = read
    return [], Cache(out.weekly, out.monthly, meta)


# ------------------------------------------------------------------------------------------------------------------ the host
def robots_rules(get_text):
    """The parsed robots file of the host, or None when the host has none (a 404 answer). Any other answer stops the host."""
    try:
        text = get_text(ROBOTS, min_interval=PAUSE, attempts=ATTEMPTS)
    except fetch.FetchError as e:
        if str(e).startswith("HTTP 404"):
            return None
        raise HostStopped(f"the robots file could not be read ({e}): nothing more is requested")
    if re.search(r"<html|<!doctype", text[:2000], re.IGNORECASE):
        raise HostStopped("the answer to the robots file is a web page, not a robots file: nothing more is requested")
    rules = urllib.robotparser.RobotFileParser()
    rules.parse(text.splitlines())
    return rules


def allowed(rules, url):
    return rules is None or rules.can_fetch(fetch.USER_AGENT, url)


def _validate_day(text, what):
    if not ISO.fullmatch(text or ""):
        raise SeasonError(f"{what} must be a date YYYY-MM-DD")
    datetime.date.fromisoformat(text)
    return text


def first_load(stage=STAGE, fetch=fetch, years=(FIRST_YEAR, LAST_YEAR), read=None, cache_dir=CACHE_DIR, log=print):
    """The first load: the robots file, the listing, the year files into ``stage``, then the caches in ``cache_dir`` (written once, at the end, when every
    file is accepted). ``fetch`` is the module that downloads (common/fetch.py); a test hands another. Returns the cache. A file already in ``stage``
    that read_year accepts, and whose size is the one the meta records when it records one, is not asked for again."""
    _validate_day(read, "--read")
    first, last = years
    wanted = list(range(first, last + 1))
    os.makedirs(stage, exist_ok=True)
    rules = robots_rules(lambda url, **k: _logged(log, fetch.get_text, url, **k))
    log("robots: " + ("none (the host answers 404)" if rules is None else "read, the paths below are allowed" if allowed(rules, LISTING) else "forbids"))
    if not allowed(rules, LISTING) or not all(allowed(rules, FILE_URL.format(year=y)) for y in wanted):
        raise HostStopped("the robots file of the host disallows the listing or a year file: nothing is requested")
    html = _logged(log, fetch.get_text, LISTING, min_interval=PAUSE, attempts=ATTEMPTS)
    with open(os.path.join(stage, "listing.html"), "w", encoding="utf-8", newline="") as fh:
        fh.write(html)
    listing = parse_listing(html)
    absent = [y for y in wanted if str(y) not in listing]
    if absent:
        raise SeasonError("the listing does not name the year(s) " + ", ".join(str(y) for y in absent))
    old = load_cache(cache_dir)
    cache = old
    for year in wanted:
        dest = os.path.join(stage, f"CY{year}.csv")
        have = False
        if os.path.exists(dest):
            try:
                read_year(dest)
                have = old.meta["size"].get(str(year)) in (None, os.path.getsize(dest))
            except SeasonError:
                have = False
        if have:
            log(f"CY{year}.csv: already in {stage} ({os.path.getsize(dest)} bytes), not requested")
        else:
            _logged(log, fetch.download, FILE_URL.format(year=year), dest, kind="csv", min_bytes=1_000_000, resume=True, min_interval=PAUSE,
                    attempts=ATTEMPTS)
        problems, cache = accept_year(cache, year, dest, listing, read)
        if problems:
            raise SeasonError(f"CY{year}.csv is refused: " + "; ".join(problems))
    written = write_cache(cache, cache_dir)
    log("caches written: " + (", ".join(written) if written else "none (no byte moved)"))
    return cache


def _logged(log, call, url, *args, **kwargs):
    import time
    started = time.monotonic()
    try:
        out = call(url, *args, **kwargs)
    except fetch.FetchError as e:
        log(f"GET {url} -> failed ({e}) after {time.monotonic() - started:.1f} s")
        raise
    size = out if isinstance(out, int) else len(out)
    log(f"GET {url} -> ok, {size} {'bytes' if isinstance(out, int) else 'characters'} in {time.monotonic() - started:.1f} s")
    return out


def from_dir(folder, read, cache_dir=CACHE_DIR, years=None, log=print):
    """The caches built from the files CY<year>.csv of a folder (no request). The listing's texts come from ``listing.html`` of the folder when it has one,
    else from the meta already in ``cache_dir``. The cache is the one of ``cache_dir`` with the years of the folder replaced. Returns the cache."""
    _validate_day(read, "--read")
    found = sorted(int(m.group(1)) for n in os.listdir(folder) for m in [re.fullmatch(r"CY(\d{4})\.csv", n)] if m)
    use = [y for y in found if years is None or years[0] <= y <= years[1]]
    if not use:
        raise SeasonError("no file CY<year>.csv in " + folder)
    old = load_cache(cache_dir)
    listing = dict(old.meta.get("listed", {}))
    page = os.path.join(folder, "listing.html")
    if os.path.exists(page):
        with open(page, encoding="utf-8") as fh:
            listing.update(parse_listing(fh.read()))
    cache = old
    for year in use:
        if str(year) not in listing:
            raise SeasonError(f"no listing text for {year}: put listing.html in {folder}")
        problems, cache = accept_year(cache, year, os.path.join(folder, f"CY{year}.csv"), listing, read)
        if problems:
            raise SeasonError(f"CY{year}.csv is refused: " + "; ".join(problems))
    written = write_cache(cache, cache_dir)
    log("caches written: " + (", ".join(written) if written else "none (no byte moved)"))
    return cache


# ------------------------------------------------------------------------------------------------------------------ the weekly step
def _pace():
    """The module that builds the pace files (it imports this one, so it is imported when the step runs)."""
    import pace
    return pace


def is_not_found(error):
    """True when a download failed because the host has no such file (an answer 404): a year that is not published yet."""
    return str(error).startswith("HTTP 404")


def years_to_read(meta, listing):
    """The calendar years whose file the weekly step asks for, in ascending order: a year of the cache whose "last updated" text in the listing is not the one
    the meta file recorded, and the years after the cache's latest year that the listing names (the file of a new year). A year that the listing does not
    name is not asked for, nor is a year that the cache does not hold and that comes before its latest year (the listing goes back to years the atlas does not
    read). The text is compared for equality, as the page gives it."""
    have = meta.get("listed", {})
    latest = latest_year(meta)
    if latest is None:
        raise SeasonError("the caches are empty: the first load is made by hand (fgis.py --first-load)")
    new = sorted(int(y) for y in listing if int(y) > latest)
    if new != list(range(latest + 1, latest + 1 + len(new))):
        raise SeasonError(f"the listing names the years {', '.join(str(y) for y in new)} after {latest}, with a year missing between them")
    return sorted([int(y) for y in listing if y in have and listing[y] != have[y]] + new)


def plan(cache_dir=None):
    """What the step asks for, without asking: {"max_requests", "pause", "attempts", "text"}. The most it can ask: the listing page and one file for each
    year of the cache and for the next year."""
    years = len(load_cache(cache_dir or CACHE_DIR).meta.get("listed", {}))
    most = 1 + years + 1
    return {"max_requests": most, "pause": STEP_PAUSE, "attempts": ATTEMPTS,
            "text": f"{HOST}: the listing page (1 request), then one file for each year whose 'last updated' text changed, at most {most} requests in all; "
                    f"at least {STEP_PAUSE:g} s apart; {ATTEMPTS - 1} retry after a refusal; the robots file is not asked for"}


def _differs(path, text):
    try:
        with open(path, encoding="utf-8", newline="") as fh:
            return fh.read() != text
    except OSError:
        return True


def _paths(cache_dir, out_dir):
    """The paths of the three caches and of the four pace files, in the order they are moved into place."""
    return ([os.path.join(cache_dir, n) for n in (WEEKLY_NAME, MONTHLY_NAME, META_NAME)]
            + [os.path.join(out_dir, page + ".json") for page, _g, _m in _pace().PAGES])


def _targets(cache, docs, cache_dir, out_dir):
    """[(path, text)] of the three caches and the pace files, in the order they are moved into place."""
    pace = _pace()
    out = [(os.path.join(cache_dir, name), text) for name, text in cache_texts(cache).items()]
    out.extend((os.path.join(out_dir, page + ".json"), pace.text_of(doc)) for page, doc in docs.items())
    return out


def commit(cache, docs, cache_dir, out_dir):
    """Write the caches and the pace files together: each file that changes is written to a temporary file next to it, then every temporary file is moved into
    place; when anything raises, the files as they were before are put back (and a file that did not exist is removed). Returns the names written."""
    changed = [(p, t) for p, t in _targets(cache, docs, cache_dir, out_dir) if _differs(p, t)]
    snapshot = {}
    for path, _text in changed:
        try:
            with open(path, "rb") as fh:
                snapshot[path] = fh.read()
        except OSError:
            snapshot[path] = None
    temps = []
    try:
        for path, text in changed:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            temp = path + ".tmp"
            temps.append(temp)
            with open(temp, "w", encoding="utf-8", newline="") as fh:
                fh.write(text)
        for (path, _text), temp in zip(changed, temps):
            os.replace(temp, path)
    except BaseException:
        for path, old in snapshot.items():
            try:
                if old is None:
                    if os.path.exists(path):
                        os.remove(path)
                else:
                    with open(path, "wb") as fh:
                        fh.write(old)
            except OSError:
                pass
        raise
    finally:
        for temp in temps:
            try:
                os.remove(temp)
            except OSError:
                pass
    return [os.path.basename(p) for p, _t in changed]


def run(stage_dir, read=None, cache_dir=None, out_dir=None, fetch=fetch, log=print):
    """The weekly step of the grain inspections. Reads the listing page (one request); asks for the file of a year only when its "last updated" text is not the
    one the meta file holds, or when it is the file of a year after the cache's latest (a 404 for that one is "nothing new": the file does not exist yet);
    judges each file with accept_year (the checks of check_new); and only when every file asked for was accepted writes the three caches and the four pace
    files together (commit). A source that is down, resets the connection, changes its shape or gives less than before leaves every file as it was and
    raises SeasonError; the driver records it. ``stage_dir`` is a temporary folder for the downloads, ``read`` the day of the run (YYYY-MM-DD), ``fetch`` the
    module that downloads. Returns {"records", "data_to", "note", "changed"}."""
    _validate_day(read, "the day of the reading")
    pace = _pace()
    cache_dir, out_dir = cache_dir or CACHE_DIR, out_dir or pace.OUT_DIR
    cache = load_cache(cache_dir)
    if not cache.weekly or not cache.meta.get("through"):
        raise SeasonError("the caches are empty: the first load is made by hand (fgis.py --first-load)")
    for path in _paths(cache_dir, out_dir):
        try:
            os.remove(path + ".tmp")   # left by a step that was stopped while it wrote
        except OSError:
            pass
    try:
        html = _logged(log, fetch.get_text, LISTING, min_interval=STEP_PAUSE, attempts=ATTEMPTS)
    except fetch.FetchError as e:
        raise SeasonError(f"the listing page could not be read ({e})")
    listing = parse_listing(html)
    todo = years_to_read(cache.meta, listing)
    notes, taken, new = [], [], cache
    if todo:
        os.makedirs(stage_dir, exist_ok=True)
    for year in todo:
        dest = os.path.join(stage_dir, f"CY{year}.csv")
        try:
            size = _logged(log, fetch.download, FILE_URL.format(year=year), dest, kind="csv", min_bytes=MIN_FILE_BYTES, resume=True, min_interval=STEP_PAUSE,
                           attempts=ATTEMPTS)
        except fetch.FetchError as e:
            if is_not_found(e):
                notes.append(f"CY{year}.csv answered 404: nothing new")
                log(notes[-1])
                continue
            raise SeasonError(f"CY{year}.csv could not be downloaded ({e})")
        problems, new = accept_year(new, year, dest, listing, read, size)
        if problems:
            raise SeasonError(f"CY{year}.csv is refused: " + "; ".join(problems))
        taken.append(year)
    if not taken:
        why = "; ".join(notes) if notes else "the listing's texts are those of the last reading"
        return {"records": len(cache.weekly), "data_to": cache.meta["through"], "note": f"unchanged: {why}", "changed": False}
    written = commit(new, pace.build(new), cache_dir, out_dir)
    log("written: " + (", ".join(written) if written else "none (no byte moved)"))
    return {"records": len(new.weekly), "data_to": new.meta["through"],
            "note": "updated: " + ", ".join(f"CY{y}.csv" for y in taken) + " read" + ("; " + "; ".join(notes) if notes else ""), "changed": bool(written)}


run.plan = plan


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--first-load", action="store_true", help="request the robots file, the listing and the year files, then build the caches")
    mode.add_argument("--from-dir", metavar="FOLDER", help="build the caches from the files CY<year>.csv of a folder (no request)")
    p.add_argument("--years", nargs=2, type=int, metavar=("FIRST", "LAST"), default=None)
    p.add_argument("--read", required=True, metavar="YYYY-MM-DD", help="the day of the reading, recorded in the meta file (no clock is read)")
    p.add_argument("--cache-dir", default=CACHE_DIR)
    p.add_argument("--stage", default=STAGE, help="where --first-load keeps the files (default raw/fgis)")
    args = p.parse_args(argv)
    try:
        if args.first_load:
            first_load(args.stage, years=tuple(args.years or (FIRST_YEAR, LAST_YEAR)), read=args.read, cache_dir=args.cache_dir)
        else:
            from_dir(args.from_dir, args.read, args.cache_dir, years=args.years)
    except SeasonError as e:
        print("refused: " + str(e), file=sys.stderr)
        return 1
    except fetch.FetchError as e:
        print("failed: " + str(e), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
