"""
The US Census Bureau's monthly files of merchandise exports (EXDB<yy><mm>.ZIP), read one at a time into a tracked cache of the atlas's own sums.

    .venv/bin/python -I pipeline/trade/fetch_census_monthly.py --dry-run [--latest YYYY-MM]    # the plan: the requests, the pause (asks for nothing)
    .venv/bin/python -I pipeline/trade/fetch_census_monthly.py --live [--only YYYY-MM] [--max-downloads N]
    .venv/bin/python -I pipeline/trade/fetch_census_monthly.py --from-zip FILE [--cache ...]   # a file already on disk (a test, a hand reading)

What a run asks, in this order, one request at a time and at least MIN_INTERVAL seconds apart (the helper's own pace is 1.5 s), with the helper's
own client name, no account, no key (every request goes through pipeline/common/fetch.py, which this script never bypasses):
  1. the robots file of the host, parsed with urllib.robotparser over the text (the manner of read_eia_security.py): any answer to it other
     than 200 or 404, or a page that is not a robots file, stops the host; a path it disallows is not requested;
  2. the listing page (LISTING), once: the files it links name the latest month of the window (a link inside an HTML comment is a month that is
     not posted yet and is not read as one);
  3. a HEAD of each file of the window (WINDOW_FROM to that latest month), for its `Last-Modified` and its size: a file whose `Last-Modified`
     is the one the cache's meta records is not asked for again; the Bureau posts a file again after its annual revision, so a file that
     changed is read again;
  4. a download of at most `--max-downloads` files, one at a time: the files the cache lacks first (oldest first), then the files that changed
     (newest first). The ZIP goes to a temporary folder, its members are read by streaming and the ZIP is deleted as soon as it was read
     (whatever came of the reading); a file is not asked for when the free disk is under MIN_FREE_BYTES.

What is kept: for each ten-digit Schedule B code of a group (monthly_codes.CODES["census"], read from the tracked table of the codes) whose unit
is KG or T, the quantity of the month (net mass: kilograms, or tonnes times 1,000), summed over districts and over domestic and foreign exports,
by group and by the Bureau's own country code: whole kilograms, nothing else. The value field of the file is not read. A code whose unit is
another one (a number, a dozen, barrels, cubic metres, ...) is left out and counted by group and unit (the report names them): barrels and cubic
metres are another reading (volume).

The layout is read from the `.STR` inside the ZIP at run time and checked against the positions this module reads (check_layout): a layout that
differs, a file that is not a ZIP, one without EXP_DETL.txt, whose rows do not hold the month of its name, whose unit table for the codes of the
crosswalk is not the previous file's, or whose rows are under half those of the previous month is refused: that file keeps the rows it had, the
others are read. Three files in a row that were refused or failed stop the host for the run (HostStopped), as does an answer of HTTP 403 or 429:
nothing is asked again in the run, and nothing is worked around.

The cache, pipeline/cache/monthly_census.csv.gz, has the columns m (YYYY-MM), f (X: an export), group, cty (the Bureau's four-digit country
code), kg (whole kilograms); rows are sorted and written with no time stamp in the archive and a fixed level, so that an unchanged cache is byte for
byte the same file. pipeline/cache/monthly_census_meta.json holds, for each file, its `Last-Modified`, its size, the date it was read, its rows,
and the unit table of the crosswalk it was read with.
"""
import argparse
import csv
import datetime
import gzip
import io
import json
import os
import re
import shutil
import sys
import tempfile
import time
import urllib.robotparser
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
from common import fetch  # noqa: E402
import monthly_codes as MC  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
CACHE_CSV = os.path.join(ROOT, "pipeline", "cache", "monthly_census.csv.gz")
CACHE_META = os.path.join(ROOT, "pipeline", "cache", "monthly_census_meta.json")

HOST = "https://www.census.gov"
ROBOTS = HOST + "/robots.txt"
LISTING = HOST + "/foreign-trade/data/dataproducts.html"
FILE_URL = HOST + "/trade/downloads/{year}/Merch/ex_m/EXDB{yy}{mm}.ZIP"
WINDOW_FROM = "2025-01"        # the first month read: a constant of this module, never derived from the base year of the lane files
MIN_INTERVAL = 3.0             # seconds between two requests to the host (the helper's default is 1.5)
ATTEMPTS = 2                   # attempts of one request (the helper's default is 4)
STOP_AFTER = 3                 # files in a row that were refused or failed: the host is stopped for the run
MAX_DOWNLOADS = 4              # files downloaded by one run unless --max-downloads says more (the first load asks for them all)
FLOW = "X"                     # the cache's flow column: X is an export
FIELDS = ["m", "f", "group", "cty", "kg"]
REFUSED_STATUS = ("HTTP 403", "HTTP 429")  # the site refuses the client: the host is stopped for the run at once

# Atlas assumptions (not the Bureau's): the free disk under which no file is asked for, and the share of the previous month's rows under which
# a file is taken for a partial one.
MIN_FREE_BYTES = 3 * 1024 ** 3
MIN_ROWS_SHARE = 0.5
# two `Last-Modified` of one file that are less than this many seconds apart are one posting: the copies of a file that the host serves differ by
# seconds (11 to 17 s were seen for the same file on one day), a repost after the annual revision is hours or days later
POSTING_SECONDS = 60

MONTH = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
YEAR = re.compile(r"^\d{4}$")
FILE_NAME = re.compile(r"EXDB(\d{2})(0[1-9]|1[0-2])\.ZIP", re.IGNORECASE)
COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)


class HostStopped(Exception):
    """The host is not asked again in this run. ``outcomes`` are the outcomes of the files handled so far."""

    def __init__(self, message, outcomes=()):
        super().__init__(message)
        self.outcomes = list(outcomes)


class FileRefused(Exception):
    """A file that fails a check: it keeps the rows it had."""


class DiskLow(FileRefused):
    """The free disk is under MIN_FREE_BYTES: the file is not asked for."""


# ------------------------------------------------------------------------------------------------------------------ months and addresses
def file_name(month):
    return f"EXDB{month[2:4]}{month[5:7]}.ZIP"


def file_url(month):
    return FILE_URL.format(year=month[:4], yy=month[2:4], mm=month[5:7])


def month_of_name(name):
    m = FILE_NAME.search(name)
    return f"20{m.group(1)}-{m.group(2)}" if m else None


def months_between(first, last):
    """Every month from ``first`` to ``last`` (YYYY-MM), both included; empty when ``last`` is before ``first``."""
    y, m = int(first[:4]), int(first[5:7])
    out = []
    while f"{y:04d}-{m:02d}" <= last:
        out.append(f"{y:04d}-{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def listing_months(html):
    """The months the listing page links a file for: a link inside an HTML comment is a month that is not posted yet."""
    return sorted({month_of_name(m.group(0)) for m in re.finditer(r'href="[^"]*?EXDB\d{4}\.ZIP"', COMMENT.sub("", html), re.IGNORECASE)})


def window(latest, first=WINDOW_FROM):
    return months_between(first, latest)


# ------------------------------------------------------------------------------------------------------------------ the host
def robots_rules(get_text):
    """The parsed robots file of the host, or None when the host has none (a 404). Any other answer stops the host."""
    try:
        text = get_text(ROBOTS, min_interval=MIN_INTERVAL, attempts=ATTEMPTS)
    except fetch.FetchError as e:
        if str(e).startswith("HTTP 404"):
            return None
        raise HostStopped(f"the robots file could not be read ({e}): nothing is requested")
    if re.search(r"<html|<!doctype|request rejected", text[:2000], re.IGNORECASE):
        raise HostStopped("the answer to the robots file is a web page, not a robots file: nothing is requested")
    rp = urllib.robotparser.RobotFileParser()
    rp.parse(text.splitlines())
    return rp


def allowed(rules, url):
    return rules is None or rules.can_fetch(fetch.USER_AGENT, url)


def free_bytes(path):
    return shutil.disk_usage(path).free


def check_disk(path, minimum=MIN_FREE_BYTES, free=free_bytes):
    got = free(path)
    if got < minimum:
        raise DiskLow(f"the free disk is {got / 1024 ** 3:.1f} GB, under {minimum / 1024 ** 3:.0f} GB: the file is not asked for")
    return got


def today_utc():
    return datetime.datetime.now(datetime.timezone.utc).date().isoformat()


# ------------------------------------------------------------------------------------------------------------------ the layout
# The positions this module reads (1-based, as the Bureau's layout page gives them) and the length of a record. The layout inside the ZIP (the
# `.STR` of EXP_DETL, one field a line: name, type, width, decimals) is read at run time and must give these positions: a field added before
# one of them shifts it, and the file is refused. Atlas assumption: the fields read are these, and no other.
READ_FIELDS = {
    "DF": (1, 1),
    "COMMODITY": (2, 11),
    "CTY_CODE": (12, 15),
    "DISTRICT": (16, 17),
    "YEAR": (18, 21),
    "MONTH": (22, 23),
    "QTY1_MO": (39, 53),     # the quantity of the month, in the unit of the code
    "QTY1_YR": (189, 203),   # the quantity from January to the month (the December file: the calendar year)
}
RECORD_LENGTH = 323
DETAIL = "EXP_DETL.txt"
LAYOUT = "EXP_DETL.STR"
_FIELD_LINE = re.compile(r"^(.{10})([CN])\s*(\d+)\s+(\d+)")


def parse_layout(text):
    """{field name: (first position, last position)} and the record length of an EXP_DETL.STR (one line for each field: a name of ten
    characters, the type, the width, the decimals)."""
    pos, start = {}, 1
    for line in text.splitlines():
        if not line.strip():
            continue
        m = _FIELD_LINE.match(line)
        if not m:
            raise FileRefused(f"the layout has a line this reader does not know: {line[:40]!r}")
        width = int(m.group(3))
        pos[m.group(1).strip()] = (start, start + width - 1)
        start += width
    return pos, start - 1


def check_layout(text):
    """Raise FileRefused unless the layout gives the positions that READ_FIELDS names and the record length."""
    pos, length = parse_layout(text)
    for name, want in READ_FIELDS.items():
        if pos.get(name) != want:
            raise FileRefused(f"the layout puts {name} at {pos.get(name)}, not at {want}: the file is not read")
    if length != RECORD_LENGTH:
        raise FileRefused(f"the layout has a record of {length} characters, not {RECORD_LENGTH}: the file is not read")
    return pos


# ------------------------------------------------------------------------------------------------------------------ one file
def table_sha(table):
    """A short fingerprint of a table of codes and units (what a changed unit table is detected by)."""
    import hashlib
    return hashlib.sha1("\n".join(f"{c} {u}" for c, u in sorted(table.items())).encode()).hexdigest()[:16]


def restricted(table, groups=None):
    """{code: unit} of the codes of ``groups`` (default: every group of the crosswalk) in a table of codes and units: what the fingerprint of a unit table
    covers. A change of the unit of a code that no group read asks for is not a change of what is read."""
    out = {}
    for g in (MC.CODES["census"] if groups is None else groups):
        for c in MC.census_group_codes(table, g)["all"]:
            out[c] = table[c]
    return out


class Read:
    """What one file gave: ``sums`` {(group, country code): whole kilograms}, ``rows`` (the records of the file), ``kept`` (the records of a
    code of a group in KG or T), ``zero`` (of those, the records with no quantity: not kept), ``left_out`` {(group, unit): records}, ``units``
    (the unit table of the file for the codes of the crosswalk) and ``countries`` (COUNTRY.txt as text)."""

    def __init__(self):
        self.sums, self.left_out, self.year_sums = {}, {}, {}
        self.rows = self.kept = self.zero = 0
        self.units, self.units_sha, self.countries = {}, "", ""
        self.seconds = 0.0


def _member(zf, base):
    """The name of the member whose whole name is ``base`` (case does not matter), at the root of the archive."""
    for n in zf.namelist():
        if n.upper() == base.upper():
            return n
    return None


def _units_of_file(zf):
    name = _member(zf, "CONCORD.txt")
    if name is None:
        raise FileRefused("the file has no CONCORD.txt")
    with zf.open(name) as fh:
        return MC.census_table_from_concord(line.decode("latin-1") for line in fh)


def read_zip(path, month, *, table=None, expected_sha=None, field="mo", groups=None, both=False):
    """Read one monthly ZIP by streaming its members. ``table`` is the tracked table of codes and units ({code: unit}); ``expected_sha`` the
    fingerprint of the unit table the previous file was read with (default: the tracked table's). ``groups`` restricts the reading to those groups
    (default: every group of the crosswalk). ``field`` is the quantity read into ``sums``: the month's ("mo") or the year to date ("yr"); ``both``
    reads the year to date into ``year_sums`` as well, in the same pass (the file of December: the calendar year as declared). Raises FileRefused
    for a file that is not a ZIP, has no EXP_DETL.txt or no layout, whose layout differs, whose unit table is not the expected one, or whose rows
    are not of ``month``."""
    table = MC.read_census_table() if table is None else table
    with open(path, "rb") as fh:
        if fh.read(4) != b"PK\x03\x04":
            raise FileRefused("the file is not a ZIP")
    try:
        zf = zipfile.ZipFile(path)
    except zipfile.BadZipFile as e:
        raise FileRefused(f"the file is not a ZIP: {e}")
    with zf:
        detail = _member(zf, DETAIL)
        if detail is None:
            raise FileRefused(f"the file has no {DETAIL}")
        layouts = [n for n in zf.namelist() if os.path.basename(n).upper() == LAYOUT]
        if not layouts:
            raise FileRefused(f"the file has no {LAYOUT}: the layout cannot be checked")
        texts = {zf.read(n).decode("latin-1") for n in layouts}
        if len(texts) != 1:
            raise FileRefused(f"the copies of {LAYOUT} in the file differ from each other")
        check_layout(texts.pop())
        res = Read()
        res.units = _units_of_file(zf)
        mine, theirs = restricted(res.units, groups), restricted(table, groups)
        res.units_sha = table_sha(mine)
        want = expected_sha or table_sha(theirs)
        if res.units_sha != want:
            changed = sorted(c for c in set(mine) | set(theirs) if mine.get(c) != theirs.get(c))
            raise FileRefused(f"the unit table of the codes of the crosswalk is not the one of the previous file ({len(changed)} codes differ, "
                              f"the first {', '.join(changed[:3])}): the table is read again by hand")
        name = _member(zf, "COUNTRY.txt")
        res.countries = zf.read(name).decode("latin-1") if name else ""
        group_of = {c: g for g in (MC.CODES["census"] if groups is None else groups) for c in MC.census_group_codes(table, g)["all"]}

        lo, hi = READ_FIELDS["QTY1_MO" if field == "mo" else "QTY1_YR"]
        ylo, yhi = READ_FIELDS["QTY1_YR"]
        want_ym = month[:4].encode() + month[5:7].encode()
        started = time.monotonic()
        wrong = 0
        with zf.open(detail) as fh:
            for raw in fh:
                line = raw.rstrip(b"\r\n")
                if not line:
                    continue
                if len(line) != RECORD_LENGTH:
                    raise FileRefused(f"a record of the file has {len(line)} characters, not {RECORD_LENGTH}: the layout is not the one read")
                res.rows += 1
                if line[17:21] + line[21:23] != want_ym:
                    wrong += 1
                    continue
                code = line[1:11].decode("ascii")
                g = group_of.get(code)
                if g is None:
                    continue
                unit = table[code]
                if unit not in MC.CENSUS_KG:
                    res.left_out[(g, unit)] = res.left_out.get((g, unit), 0) + 1
                    continue
                res.kept += 1
                key = (g, line[11:15].decode("ascii"))
                if both:
                    ytd = int(line[ylo - 1:yhi])
                    if ytd > 0:
                        res.year_sums[key] = res.year_sums.get(key, 0) + ytd * MC.CENSUS_KG[unit]
                qty = int(line[lo - 1:hi])
                if qty <= 0:
                    res.zero += 1
                    continue
                res.sums[key] = res.sums.get(key, 0) + qty * MC.CENSUS_KG[unit]
        res.seconds = time.monotonic() - started
    if wrong:
        raise FileRefused(f"{wrong} records of {res.rows} are not of the month {month}")
    if res.rows == 0:
        raise FileRefused("the file has no record")
    return res


# ------------------------------------------------------------------------------------------------------------------ the cache
class Cache:
    """rows {(month, group, country code): kg} and meta {"window_from", "files": {name: {...}}}."""

    def __init__(self, rows=None, meta=None):
        self.rows = dict(rows or {})
        self.meta = meta or {"window_from": WINDOW_FROM, "files": {}}

    def months(self):
        """The months of the cache (YYYY-MM); the base years' rows are keyed by the year and are not months."""
        return sorted({k[0] for k in self.rows if MONTH.match(k[0])})

    def years(self):
        """The base years of the cache (YYYY): the calendar year as declared, taken from the year-to-date fields of the December file."""
        return sorted({k[0] for k in self.rows if YEAR.match(k[0])})

    def replace(self, month, sums, info):
        """A file read again replaces all the rows of its month and no other."""
        for k in [k for k in self.rows if k[0] == month]:
            del self.rows[k]
        for (g, cty), kg in sums.items():
            self.rows[(month, g, cty)] = kg
        self.meta["files"][file_name(month)] = info

    def replace_year(self, year, sums):
        """The December file read again replaces the rows of its year and no other."""
        year = str(year)
        for k in [k for k in self.rows if k[0] == year]:
            del self.rows[k]
        for (g, cty), kg in sums.items():
            self.rows[(year, g, cty)] = kg

    def prune(self, groups):
        """Drop the rows of the groups that are no longer read, and their units left out in the meta of the files; True when something went."""
        gone = [k for k in self.rows if k[1] not in groups]
        for k in gone:
            del self.rows[k]
        dropped = False
        for info in self.meta["files"].values():
            for g in [g for g in info.get("left_out", {}) if g not in groups]:
                del info["left_out"][g]
                dropped = True
            if "left_out" in info and not info["left_out"]:
                del info["left_out"]
        return bool(gone) or dropped

    def previous(self, month):
        """The meta of the file of the month before ``month`` that the cache holds (the latest of the earlier ones), or None."""
        earlier = [n for n in self.meta["files"] if month_of_name(n) < month]
        return self.meta["files"][max(earlier, key=month_of_name)] if earlier else None

    def comparable(self, month):
        """The meta of the file whose number of records ``month``'s is judged against: the latest earlier file of the same calendar year, or for a
        January the file of the January before. The file of December holds the records of the whole year to date and the file of January starts a
        new one, so a January is never compared with the December before it."""
        name = self.comparable_name(month)
        return self.meta["files"].get(name) if name else None

    def comparable_name(self, month):
        year = month[:4]
        same = [n for n in self.meta["files"] if month_of_name(n) < month and month_of_name(n)[:4] == year]
        return max(same, key=month_of_name) if same else file_name(f"{int(year) - 1}{month[4:]}")


def read_cache(csv_path=CACHE_CSV, meta_path=CACHE_META):
    rows, meta = {}, None
    if os.path.exists(csv_path):
        with gzip.open(csv_path, "rt", encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                rows[(r["m"], r["group"], r["cty"])] = int(r["kg"])
    if os.path.exists(meta_path):
        with open(meta_path, encoding="utf-8") as f:
            meta = json.load(f)
    return Cache(rows, meta)


def cache_bytes(cache):
    """The bytes of the two files of the cache: the rows (sorted; no time stamp, a fixed level) and the meta (sorted keys)."""
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(FIELDS)
    for (m, g, cty), kg in sorted(cache.rows.items()):
        w.writerow([m, FLOW, g, cty, kg])
    raw = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=raw, compresslevel=9, mtime=0) as z:
        z.write(buf.getvalue().encode("utf-8"))
    return raw.getvalue(), (json.dumps(cache.meta, indent=1, sort_keys=True) + "\n").encode("utf-8")


def write_cache(cache, csv_path=CACHE_CSV, meta_path=CACHE_META):
    data, meta = cache_bytes(cache)
    for path, blob in ((csv_path, data), (meta_path, meta)):
        if os.path.exists(path):
            with open(path, "rb") as f:
                if f.read() == blob:
                    continue
        with open(path, "wb") as f:
            f.write(blob)


# ------------------------------------------------------------------------------------------------------------------ the reference tables
def write_reference(zip_path, month, last_modified, read, *, countries_csv=None, table_csv=MC.CENSUS_TABLE, meta_json=MC.CENSUS_META):
    """Write the tables that a file of the Bureau gives and the crosswalk rests on, from the ZIP of ``month``: the country table (through
    census_countries.build) and the table of the ten-digit codes of the groups with their units, each with the file it came from."""
    import census_countries as CC
    with zipfile.ZipFile(zip_path) as zf:
        cn = _member(zf, "COUNTRY.txt")
        countries = CC.build(CC.parse_countries(zf.read(cn).decode("latin-1")))
        table = _units_of_file(zf)
    CC.write(countries, countries_csv or CC.TABLE)
    with open(table_csv, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["code", "unit"])
        w.writerows(sorted(table.items()))
    meta = {"file": file_name(month), "last_modified": last_modified, "read": read,
            "countries": {"member": "COUNTRY.txt", "codes": len(countries)},
            "schedule_b": {"member": "CONCORD.txt", "codes": len(table), "sha": table_sha(table)}}
    with open(meta_json, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=1, sort_keys=True)
        f.write("\n")
    return meta


# ------------------------------------------------------------------------------------------------------------------ a run
def same_posting(a, b, tolerance=POSTING_SECONDS):
    """Whether two `Last-Modified` headers name one posting of a file: equal, or (for two dates that read) less than ``tolerance`` seconds apart.
    The copies of one file that the host serves were seen to differ by seconds, and a file posted again after a revision is posted hours or days later."""
    if a == b:
        return True
    from email.utils import parsedate_to_datetime
    try:
        return abs((parsedate_to_datetime(a) - parsedate_to_datetime(b)).total_seconds()) < tolerance
    except (TypeError, ValueError):
        return False


def status_of(month, head, cache):
    """"missing" (the cache holds no file of the month), "changed" (the Bureau's `Last-Modified` is not the one recorded) or "current"."""
    held = cache.meta["files"].get(file_name(month))
    if held is None:
        return "missing"
    return "current" if same_posting(held.get("last_modified"), head.get("last_modified")) else "changed"


def order_downloads(statuses, only=None, limit=MAX_DOWNLOADS):
    """The months to download: the files the cache lacks first (oldest first), then the files that changed (newest first), at most ``limit``;
    ``only`` restricts the choice to one month."""
    missing = sorted(m for m, s in statuses.items() if s == "missing")
    changed = sorted((m for m, s in statuses.items() if s == "changed"), reverse=True)
    todo = [m for m in missing + changed if only is None or m == only]
    return todo[:limit]


def plan_months(latest, bases=(), first=WINDOW_FROM):
    """The months whose file a run asks about: every month of the window and the December of each base year (the file whose year-to-date fields
    give the calendar year as declared), those not later than ``latest``."""
    months = set(window(latest, first))
    for y in bases:
        d = f"{int(y):04d}-12"
        if d <= latest:
            months.add(d)
    return sorted(months)


def compact_left_out(left_out):
    """{(group, unit): records} -> {group: {unit: records}}, sorted: what the meta of a file keeps of the units that were left out."""
    out = {}
    for (g, u), n in sorted(left_out.items()):
        out.setdefault(g, {})[u] = n
    return out


def run_live(cache, *, get_text=None, head=None, download=None, workdir=None, only=None, limit=MAX_DOWNLOADS, read=None,
             free=free_bytes, clock=time.monotonic, window_from=WINDOW_FROM, table=None, bases=(), groups=None, on_read=None, stop_at=None):
    """The robots file, the listing, a HEAD of each file of the window (and of the December of each base year), then the downloads (one at a time,
    the ZIP deleted after it was read). ``groups`` restricts the reading to those groups; ``on_read(cache)`` is called after each file that was read
    (the load writes the cache there, so that it can be stopped and started again). ``stop_at`` is a time of ``clock`` after which nothing more
    is asked. Returns {"outcomes": [...], "latest": month, "requests": [...], "statuses": {...}}; raises HostStopped (its ``outcomes`` and
    ``requests`` say what was done)."""
    get_text = get_text or fetch.get_text
    head = head or fetch.head
    download = download or fetch.download
    read = read or today_utc()
    bases = sorted({int(y) for y in bases})
    requests, outcomes = [], []

    def log(what, url, status, **kw):
        requests.append(dict(what=what, url=url, status=status, **kw))

    def stop(why):
        e = HostStopped(why, outcomes)
        e.requests = requests
        return e

    def late():
        return stop_at is not None and clock() >= stop_at

    rules = robots_rules(lambda url, **k: get_text(url, **k))
    log("GET robots", ROBOTS, 200)
    if not allowed(rules, LISTING):
        raise stop("robots.txt disallows the listing page for this client: nothing is requested")
    try:
        html = get_text(LISTING, min_interval=MIN_INTERVAL, attempts=ATTEMPTS)
    except fetch.FetchError as e:
        raise stop(f"the listing page could not be read ({e}): nothing is requested")
    months = listing_months(html)
    log("GET listing", LISTING, 200)
    if not months:
        raise stop("the listing page names no monthly file: the page changed, nothing is requested")
    latest = months[-1]
    heads, failures = {}, 0
    for m in plan_months(latest, bases, window_from):
        url = file_url(m)
        if late():
            raise stop("the time given to the reading is up: nothing more is asked in this run")
        if not allowed(rules, url):
            raise stop(f"robots.txt disallows {url} for this client: nothing is requested")
        try:
            h = head(url, attempts=ATTEMPTS, min_interval=MIN_INTERVAL)
        except fetch.FetchError as e:
            if str(e).startswith(REFUSED_STATUS):
                log("HEAD", url, str(e)[:12])
                raise stop(f"the site refused the client ({e}): the host is stopped for the run")
            failures += 1
            log("HEAD", url, "failed")
            outcomes.append({"month": m, "status": "head failed", "why": str(e)})
            if failures >= STOP_AFTER:
                raise stop(f"{STOP_AFTER} requests in a row failed: the host is stopped for the run")
            continue
        failures = 0
        size = h.get("Content-Length")
        heads[m] = {"last_modified": h.get("Last-Modified"), "bytes": int(size) if size and size.isdigit() else None}
        log("HEAD", url, 200, **heads[m])
    statuses = {m: status_of(m, h, cache) for m, h in heads.items()}
    own = workdir is None
    work = tempfile.mkdtemp(prefix="census-") if own else workdir
    if os.path.realpath(work).startswith(ROOT + os.sep):
        raise ValueError("a ZIP is never kept in the tracked tree: the working folder is outside it")
    try:
        for m in order_downloads(statuses, only, limit):
            dest = os.path.join(work, file_name(m))
            out = {"month": m, "file": file_name(m), "status": statuses[m]}
            is_base = m[5:7] == "12" and int(m[:4]) in bases
            if late():
                raise stop("the time given to the reading is up: nothing more is asked in this run")
            try:
                out["disk_free_before"] = check_disk(work, free=free)
                started = clock()
                try:
                    out["bytes"] = download(file_url(m), dest, kind="zip", resume=True, min_interval=MIN_INTERVAL, attempts=ATTEMPTS)
                except fetch.FetchError as e:
                    if str(e).startswith(REFUSED_STATUS):
                        log("GET download", file_url(m), str(e)[:12])
                        outcomes.append(dict(out, status="refused", why=str(e)))
                        raise stop(f"the site refused the client ({e}): the host is stopped for the run")
                    raise FileRefused(f"the download failed ({e})")
                out["seconds"] = round(clock() - started, 1)
                log("GET download", file_url(m), 200, bytes=out["bytes"], seconds=out["seconds"])
                prev, comp = cache.previous(m), cache.comparable(m)
                res = read_zip(dest, m, table=table, expected_sha=prev["units_sha"] if prev else None, groups=groups, both=is_base)
                if comp and res.rows < MIN_ROWS_SHARE * comp["rows"]:
                    same_year = month_of_name(cache.comparable_name(m))[:4] == m[:4]
                    raise FileRefused(f"the file has {res.rows} records, under {MIN_ROWS_SHARE:.0%} of the {comp['rows']} of "
                                      + ("the previous month" if same_year else "the same month of the year before"))
                info = {"last_modified": heads[m]["last_modified"], "bytes": out["bytes"], "read": read, "rows": res.rows,
                        "kept": res.kept, "zero": res.zero, "units_sha": res.units_sha}
                if res.left_out:
                    info["left_out"] = compact_left_out(res.left_out)
                if is_base:
                    info["base"] = int(m[:4])
                    cache.replace_year(m[:4], res.year_sums)
                if m >= window_from:
                    cache.replace(m, res.sums, info)
                else:
                    cache.meta["files"][file_name(m)] = info
                out.update(status="read", rows=res.rows, kept=res.kept, zero=res.zero, left_out=res.left_out, sums=len(res.sums),
                           year_sums=len(res.year_sums), read_seconds=round(res.seconds, 1))
                failures = 0
                if on_read:
                    on_read(cache)
            except FileRefused as e:
                out.update(status="refused", why=str(e))
                failures += 1
            finally:
                for p in (dest, dest + ".part"):
                    if os.path.exists(p):
                        os.remove(p)
            outcomes.append(out)
            if failures >= STOP_AFTER:
                raise stop(f"{STOP_AFTER} files in a row were refused or failed: the host is stopped for the run")
    finally:
        if own:
            shutil.rmtree(work, ignore_errors=True)
    # the files the Bureau posted again that this run did not read are `stale`: their months keep the figures of the file read before. A month
    # whose HEAD failed keeps the mark it had.
    read_months = {o["month"] for o in outcomes if o["status"] == "read"}
    stale = {m for m, st in statuses.items() if st == "changed" and m not in read_months}
    stale |= {month_of_name(n) for n in cache.meta.get("stale", []) if month_of_name(n) not in heads}
    cache.meta["stale"] = sorted(file_name(m) for m in stale)
    return {"outcomes": outcomes, "latest": latest, "requests": requests, "statuses": statuses}


def plan_text(latest=None, only=None, limit=MAX_DOWNLOADS, bases=()):
    """The lines a --dry-run prints: the requests in order, the pause, the least time they take."""
    lines = [f"1 GET {ROBOTS}", f"1 GET {LISTING}"]
    if latest:
        w = plan_months(latest, bases)
        lines.append(f"{len(w)} HEAD, one for each month from {w[0]} to {w[-1]} ({file_url(w[0])} ... {file_url(w[-1])})")
        n = 2 + len(w) + (1 if only else limit)
        lines.append(f"at most {1 if only else limit} download{'' if only or limit == 1 else 's'} (the files the cache lacks, then those that changed)")
        lines.append(f"at most {n} requests, at least {MIN_INTERVAL:g} s apart: {n * MIN_INTERVAL:.0f} s at the least")
    else:
        lines.append(f"one HEAD for each month from {WINDOW_FROM} to the latest month the listing names, and for the December of each base year (not known before "
                     f"the listing is read; give --latest YYYY-MM)")
        lines.append(f"at most {1 if only else limit} download(s); at least {MIN_INTERVAL:g} s between two requests")
    lines.append(f"{ATTEMPTS} attempts each, one at a time, the helper's own client name, no account, no key; nothing is asked by --dry-run")
    return lines


def report(result, out=sys.stdout):
    for o in result["outcomes"]:
        extra = (f"{o.get('rows')} records, {o.get('kept')} of the crosswalk, {o.get('zero')} with no quantity, {o.get('sums')} sums"
                 if o["status"] == "read" else o.get("why", ""))
        print(f"{o['month']} {o['status']}: {extra}", file=out)
        if o.get("left_out"):
            by = {}
            for (g, u), n in sorted(o["left_out"].items()):
                by.setdefault(g, {})[u] = n
            for g, units in by.items():
                print(f"    left out ({g}): " + ", ".join(f"{u} {n} records" for u, n in units.items()), file=out)


def request_table(requests, outcomes=(), out=sys.stdout):
    """What was asked: every request with its status, its size and the seconds a download took."""
    print("what, status, bytes, seconds, address", file=out)
    for r in requests:
        print(f"{r['what']}, {r['status']}, {r.get('bytes') if r.get('bytes') is not None else ''}, {r.get('seconds', '')}, {r['url']}", file=out)
    if outcomes:
        print("disk free before each download (bytes): " + ", ".join(f"{o['month']} {o['disk_free_before']}" for o in outcomes if o.get("disk_free_before")), file=out)


def groups_and_bases(root=MC.ROOT):
    """The groups the cache holds (the Census scope of the lane files) and the base years of their lane files."""
    groups = sorted(MC.census_scope(root)["in"])
    return groups, MC.census_base_years(root, groups)


def stamp(cache, table=None, groups=None):
    """The version of the table of units the reading rests on (over the codes of the groups read), and the file of the Bureau it came from (the date
    of its CONCORD.txt)."""
    cache.meta["units_sha"] = table_sha(restricted(MC.read_census_table() if table is None else table, groups))
    try:
        with open(MC.CENSUS_META, encoding="utf-8") as f:
            ref = json.load(f)
        cache.meta["concord"] = {"file": ref["file"], "last_modified": ref["last_modified"]}
    except (OSError, KeyError, ValueError):
        pass


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true", help="print the plan and ask for nothing")
    mode.add_argument("--live", action="store_true", help="the robots file, the listing, the HEADs, then at most --max-downloads downloads")
    mode.add_argument("--load", action="store_true", help="the first load: as --live with every file the cache lacks; the cache is written after each file, so it can be stopped and started again")
    mode.add_argument("--from-zip", metavar="FILE", help="read a ZIP already on disk (it is not deleted); the month is the one in its name")
    mode.add_argument("--write-reference", metavar="FILE", help="write the country table and the table of codes from a ZIP on disk (give --last-modified)")
    ap.add_argument("--latest", help="with --dry-run: the latest month the listing names, to count the HEADs")
    ap.add_argument("--only", metavar="YYYY-MM", help="download this month only")
    ap.add_argument("--max-downloads", type=int, default=MAX_DOWNLOADS)
    ap.add_argument("--last-modified", help="with --write-reference: the file's Last-Modified")
    ap.add_argument("--read", default=None, help="the date the cache records as the read date (default: today, UTC)")
    ap.add_argument("--workdir", default=None, help="a folder outside the repository for the ZIP (default: a temporary folder, removed after the run)")
    ap.add_argument("--cache", default=CACHE_CSV)
    ap.add_argument("--meta", default=CACHE_META)
    args = ap.parse_args(argv)
    if args.write_reference:
        month = month_of_name(os.path.basename(args.write_reference))
        meta = write_reference(args.write_reference, month, args.last_modified, args.read or today_utc())
        print(f"reference tables written from {meta['file']}: {meta['countries']['codes']} country codes, {meta['schedule_b']['codes']} codes of Schedule B")
        return 0
    groups, bases = groups_and_bases()
    if args.dry_run:
        print("\n".join(plan_text(args.latest, args.only, args.max_downloads, bases)))
        print(f"groups read ({len(groups)}) and base years: {', '.join(map(str, bases))}")
        return 0
    cache = read_cache(args.cache, args.meta)
    if args.from_zip:
        month = month_of_name(os.path.basename(args.from_zip))
        prev = cache.previous(month)
        is_base = month[5:7] == "12" and int(month[:4]) in bases
        res = read_zip(args.from_zip, month, expected_sha=prev["units_sha"] if prev else None, groups=groups, both=is_base)
        info = {"last_modified": None, "bytes": os.path.getsize(args.from_zip), "read": args.read or today_utc(), "rows": res.rows,
                "kept": res.kept, "zero": res.zero, "units_sha": res.units_sha}
        if res.left_out:
            info["left_out"] = compact_left_out(res.left_out)
        if is_base:
            info["base"] = int(month[:4])
            cache.replace_year(month[:4], res.year_sums)
        if month >= WINDOW_FROM:
            cache.replace(month, res.sums, info)
        else:
            cache.meta["files"][file_name(month)] = info
        cache.prune(set(groups))
        stamp(cache, groups=groups)
        write_cache(cache, args.cache, args.meta)
        print(f"{month}: {res.rows} records, {res.kept} of the crosswalk, {len(res.sums)} sums; cache written")
        return 0
    limit = 10 ** 6 if args.load else args.max_downloads
    cache.prune(set(groups))
    stamp(cache, groups=groups)

    def save(c):
        write_cache(c, args.cache, args.meta)

    try:
        result = run_live(cache, only=args.only, limit=limit, read=args.read, workdir=args.workdir, bases=bases, groups=set(groups), on_read=save)
    except HostStopped as e:
        report({"outcomes": e.outcomes})
        request_table(getattr(e, "requests", []), e.outcomes)
        if any(o["status"] == "read" for o in e.outcomes):
            save(cache)
        print(f"STOPPED: {e}", file=sys.stderr)
        return 2
    report(result)
    request_table(result["requests"], result["outcomes"])
    save(cache)
    if any(o["status"] == "read" for o in result["outcomes"]):
        print(f"cache written: {len(cache.rows)} rows in {len(cache.months())} months and {len(cache.years())} base year(s)")
    if cache.meta.get("stale"):
        print("stale (posted again, not read again yet): " + ", ".join(cache.meta["stale"]))
    return 0 if all(o["status"] == "read" for o in result["outcomes"]) else 1


if __name__ == "__main__":
    sys.exit(main())
