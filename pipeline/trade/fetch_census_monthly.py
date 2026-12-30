"""
The US Census Bureau's monthly files of merchandise exports (EXDB<yy><mm>.ZIP) and imports (IMDB<yy><mm>.ZIP), read one at a time into a tracked cache
of the atlas's own sums.

    .venv/bin/python -I pipeline/trade/fetch_census_monthly.py --dry-run [--latest YYYY-MM]    # the plan: the requests, the pause (asks for nothing)
    .venv/bin/python -I pipeline/trade/fetch_census_monthly.py --live [--only YYYY-MM] [--max-downloads N] [--flow exports|imports|both]
    .venv/bin/python -I pipeline/trade/fetch_census_monthly.py --from-zip FILE [--last-modified "<the header's value>"] [--cache ...]   # a file already on disk (a test, a hand reading)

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
     (newest first), then, in a reading by hand (--live, --load) and not in the monthly step of the job, the files that were read before the volume groups were asked for
     (status `volume`) or before the reader kept domestic exports only (status `domestic`), oldest first. The ZIP goes to a temporary folder, its members are read by streaming and the ZIP is deleted as soon as it was read
     (whatever came of the reading); a file is not asked for when the free disk is under MIN_FREE_BYTES.

A file that answers HTTP 404 may be there all the same: on 30 December 2026 the host answered 404 and 200 in turn for the same file, and eleven files of
one run got a 404. A HEAD that gets a 404 for a file that the listing page names or that the cache has read before, and a download that gets one after a HEAD
that answered 200, are therefore made once more at the end of the same pass over the flow (its HEADs, then its downloads), with the same pause: the newest months
first, at most MAX_SECOND_REQUESTS in each pass. None of these 404s counts among the three failures in a row that stop the host (below), nor does one end such
a row: a run in which the host answers so for many files goes on to its end. A file that still fails is recorded and keeps the rows it had. A 404 for a file that is
neither named nor read before counts as any other failure.

What is kept: for each ten-digit Schedule B code of a group (monthly_codes.CODES["census"], read from the tracked table of the codes) whose unit
is KG or T, the quantity of the month (net mass: kilograms, or tonnes times 1,000), summed over districts, of the domestic exports only,
by group and by the Bureau's own country code: whole kilograms, nothing else. No value in dollars is read. A code whose unit is another one
(a number, a dozen, a content kilogram, ...) is left out and counted by group and unit (the report names them).

Each record of the exports is marked `DF`: 1 for a domestic export (goods grown, produced or manufactured in the United States) and 2 for a foreign
export (goods of foreign origin that leave the United States again). A lane of the atlas starts in the country of origin, so only the records marked 1 are
added to the sums, of the month, of the year to date, of the volume groups and of their vessel rows alike. What the records marked 2 hold is totalled apart,
by group, and kept in the meta of the file (`foreign`: kilograms for a group in mass, `foreign_volume`: the file's own unit for a volume group; the file of
December also has `year_foreign` and `year_foreign_volume`), so that a document can say what share was left out. A `DF` that is neither 1 nor 2 refuses the
file: the layout is not the one read. The meta of a file read this way says `"domestic": true`; a file of exports that the cache holds without it was
read when both kinds were added, and is read again in a reading by hand. A record of the imports has no such field: it is a record of the country of origin.

The volume groups (monthly_codes.VOLUME_GROUPS: crude oil in barrels, LNG and LPG in cubic metres) are read as well, for the codes the plan names
(monthly_codes.census_volume_plan): the quantity of each ten-digit code in the file's own unit, summed by group, code and country, never converted
here (the builder converts it: build_lanes_monthly.py). For LNG and LPG the fields of the total value, the vessel value and the vessel weight are read
to tell the records whose whole value went by vessel and to total their weight and quantity by code (the density is the builder's division, for the
period the file is for, with the count of records it rests on); none of these values is kept in the cache. The layout is checked for these fields too.

The layout is read from the `.STR` inside the ZIP at run time and checked against the positions this module reads (check_layout): a layout that
differs, a file that is not a ZIP, one without EXP_DETL.txt, whose rows do not hold the month of its name, whose unit table for the codes of the
crosswalk is not the previous file's, or whose rows are under half those of the previous month is refused: that file keeps the rows it had, the
others are read. Three files in a row that were refused or failed stop the host for the run (HostStopped), as does an answer of HTTP 403 or 429 to any
request, a first or a second one: nothing is asked again in the run, and nothing is worked around.

The imports are another file with another layout (IMP_DETL.txt, 688 characters a record, not the 323 of the exports), read from its own `.STR`:
  - the commodity is a ten-digit code of the Harmonized Tariff Schedule (the table of codes and units is pipeline/cache/census_hts.csv, from the import
    file's own CONCORD.txt, not Schedule B's), at positions 1-10 (the exports: 2-11); the country (of origin) at 11-14 (12-15), then the sub-country,
    the entry district, the district of unlading and the rate provision (2 characters each), the year at 23-26 (18-21) and the month at 27-28 (22-23);
  - the file holds, for the month and for the year to date, the quantity of imports for consumption (CON_QY1) and the quantity of general imports
    (GEN_QY1, at 149-163 for the month and 479-493 for the year to date; the exports have one quantity at 39-53 and 189-203): the quantity read is
    the first one of general imports, an assumption of the atlas; the value fields, the charges and the second quantities are not read.
  A record is a code, a country, a pair of districts and a rate provision: the reader sums them by group and country of origin. The base year of the
  imports is read from the year-to-date fields of the file of December, as for the exports; the cache's column f is M for an import.

The cache, pipeline/cache/monthly_census.csv.gz, has the columns m (YYYY-MM), f (X: an export, M: an import), group, cty (the Bureau's four-digit country
code), kg (whole kilograms) and, for a volume row, vol (the quantity in the file's unit), unit (BBL or M3) and code (the ten-digit code; such a row has
no kg, and a row of a mass group has no vol, unit or code); rows are sorted and written with no time stamp in the archive and a fixed level, so that an unchanged cache is byte for
byte the same file. pipeline/cache/monthly_census_meta.json holds, for each file, its `Last-Modified`, its size, the date it was read, its rows,
and the unit table of the crosswalk it was read with; for a file read with the volume groups, `volume` (the groups read) and `density` (and, for the file
of December, `year_density`): by group and code, the vessel weight in kilograms, the quantity and the number of records; for a file of exports, `domestic`
and the foreign exports totalled apart (see above).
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
IMPORT_FILE_URL = HOST + "/trade/downloads/{year}/Merch/im_m/IMDB{yy}{mm}.ZIP"
WINDOW_FROM = "2025-01"        # the first month read: a constant of this module, never derived from the base year of the lane files
MIN_INTERVAL = 3.0             # seconds between two requests to the host (the helper's default is 1.5)
ATTEMPTS = 2                   # attempts of one request (the helper's default is 4)
STOP_AFTER = 3                 # files in a row that were refused or failed: the host is stopped for the run
MAX_DOWNLOADS = 4              # files downloaded by one run unless --max-downloads says more (the first load asks for them all)
MAX_SECOND_REQUESTS = 10       # files asked for once more at the end of one pass over a flow (its HEADs, or its downloads) after an HTTP 404
FLOW = "X"                     # the cache's flow column: X is an export, M an import (the imports' files are IMDB<yy><mm>.ZIP)
FIELDS = ["m", "f", "group", "cty", "kg", "vol", "unit", "code"]   # a row of a mass-unit group has kg and no vol, unit or code; a row of a volume group has vol (in the file's unit), unit and code and no kg
REFUSED_STATUS = ("HTTP 403", "HTTP 429")  # the site refuses the client: the host is stopped for the run at once
NOT_FOUND = "HTTP 404"         # what the host was seen to answer in turn with a 200 for a file it has: asked for once more, at the end of the pass

# Atlas assumptions (not the Bureau's): the free disk under which no file is asked for, and the share of the previous month's rows under which
# a file is taken for a partial one.
MIN_FREE_BYTES = 3 * 1024 ** 3
MIN_ROWS_SHARE = 0.5
# two `Last-Modified` of one file that are less than this many seconds apart are one posting: the copies of a file that the host serves differ by
# seconds (11 to 17 s were seen for the same file on one day), a repost after the annual revision is hours or days later
POSTING_SECONDS = 60

MONTH = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
YEAR = re.compile(r"^\d{4}$")
FILE_NAME = re.compile(r"(EX|IM)DB(\d{2})(0[1-9]|1[0-2])\.ZIP", re.IGNORECASE)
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


class DownloadNotFound(FileRefused):
    """The download got an HTTP 404, after a HEAD that answered 200."""


# ------------------------------------------------------------------------------------------------------------------ months and addresses
def is_refusal(e):
    """Whether the last answer of the site refuses the client (HTTP 403 or 429). fetch.download words a 429 that names a delay by its wait ("download: asks for a wait
    of 3600 sec, not waited for") and keeps the delay in ``retry_after``: it is the same refusal. fetch.head keeps there the delay of a 429 that it waited out, also
    when another failure came next ("HTTP 503 after 2 attempts"): that one is no refusal, so the delay counts with the words of a download only."""
    words = str(e)
    return words.startswith(REFUSED_STATUS) or (words.startswith("download: ") and getattr(e, "retry_after", None) is not None)


def file_name(month, flow=FLOW):
    return f"{'EXDB' if flow == 'X' else 'IMDB'}{month[2:4]}{month[5:7]}.ZIP"


def file_url(month, flow=FLOW):
    return (FILE_URL if flow == "X" else IMPORT_FILE_URL).format(year=month[:4], yy=month[2:4], mm=month[5:7])


def month_of_name(name):
    m = FILE_NAME.search(name)
    return f"20{m.group(2)}-{m.group(3)}" if m else None


def flow_of_name(name):
    """X for the name of a file of exports (EXDB...), M for one of imports (IMDB...), None for any other name."""
    m = FILE_NAME.search(name)
    return None if not m else ("X" if m.group(1).upper() == "EX" else "M")


def months_between(first, last):
    """Every month from ``first`` to ``last`` (YYYY-MM), both included; empty when ``last`` is before ``first``."""
    y, m = int(first[:4]), int(first[5:7])
    out = []
    while f"{y:04d}-{m:02d}" <= last:
        out.append(f"{y:04d}-{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def listing_months(html, flow=FLOW):
    """The months the listing page links a file of the flow for: a link inside an HTML comment is a month that is not posted yet."""
    prefix = "EXDB" if flow == "X" else "IMDB"
    return sorted({month_of_name(m.group(0)) for m in re.finditer(r'href="[^"]*?' + prefix + r'\d{4}\.ZIP"', COMMENT.sub("", html), re.IGNORECASE)})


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
# The fields that a density needs, read only for the codes of a group whose volume is converted by the density of the Bureau's own vessel rows (the
# value fields only tell the rows whose whole value went by vessel: none of them is kept). In the year-to-date block the layout file lists the vessel
# weight before the vessel value, and the layout page and the data have the value first (positions 264 to 278) and the weight second (279 to 293, as
# us_lpg.py reads them, with the check that the vessel value is not above the total value): the layout is checked for the two fields together.
VESSEL_FIELDS = {"ALL_VAL_MO": (69, 83), "VES_VAL_MO": (114, 128), "VES_WGT_MO": (129, 143), "ALL_VAL_YR": (219, 233)}
VESSEL_YEAR = {"VES_VAL_YR": (264, 278), "VES_WGT_YR": (279, 293)}
# The import file is another layout, read from the `.STR` of its own ZIP (IMP_DETL.STR): the positions of the exports are not these. Its names
# are cut to ten characters by the layout file. The commodity is a ten-digit code of the Harmonized Tariff Schedule, the country code is the
# country of origin (the listing page of the Bureau says the file presents "country of origin"), and a record is one commodity, one country,
# one pair of districts and one rate provision. Atlas assumption: the quantity read is the first quantity of GENERAL imports (GEN_QY1), not the one
# of imports for consumption (CON_QY1): the file holds both for each record and they differ for some groups.
IMPORT_FIELDS = {
    "COMMODITY": (1, 10),
    "CTY_CODE": (11, 14),
    "CTY_SUBCO": (15, 16),
    "DIST_ENTRY": (17, 18),
    "DIST_UNLAD": (19, 20),
    "RATE_PROV": (21, 22),
    "YEAR": (23, 26),
    "MONTH": (27, 28),
    "GEN_QY1_MO": (149, 163),   # the quantity of the month, in the unit of the code
    "GEN_QY1_YR": (479, 493),   # the quantity from January to the month (the December file: the calendar year)
}
IMPORT_LENGTH = 688
IMPORT_DETAIL = "IMP_DETL.txt"
IMPORT_LAYOUT = "IMP_DETL.STR"
_FIELD_LINE = re.compile(r"^(.{10})([CN])\s*(\d+)\s+(\d+)")


def spec(flow=FLOW):
    """What the reader of a flow needs: the fields and their positions, the length of a record, the names of the members of the ZIP, the two
    quantity fields (the month's and the year to date) and the tracked table of codes and units."""
    if flow == "X":
        return {"fields": READ_FIELDS, "length": RECORD_LENGTH, "detail": DETAIL, "layout": LAYOUT, "mo": "QTY1_MO", "yr": "QTY1_YR", "table": MC.CENSUS_TABLE,
                "codes": "census", "own_codes": False}
    return {"fields": IMPORT_FIELDS, "length": IMPORT_LENGTH, "detail": IMPORT_DETAIL, "layout": IMPORT_LAYOUT, "mo": "GEN_QY1_MO", "yr": "GEN_QY1_YR",
            "table": MC.CENSUS_HTS_TABLE, "codes": "census_imports", "own_codes": True}


def parse_layout(text):
    """{field name: (first position, last position)} and the record length of an EXP_DETL.STR or IMP_DETL.STR (one line for each field: a name of
    ten characters, the type, the width, the decimals)."""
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


def check_layout(text, flow=FLOW):
    """Raise FileRefused unless the layout gives the positions that the flow's fields name and the record length."""
    sp = spec(flow)
    pos, length = parse_layout(text)
    for name, want in sp["fields"].items():
        if pos.get(name) != want:
            raise FileRefused(f"the layout puts {name} at {pos.get(name)}, not at {want}: the file is not read")
    if length != sp["length"]:
        raise FileRefused(f"the layout has a record of {length} characters, not {sp['length']}: the file is not read")
    if flow == "X":
        for name, want in VESSEL_FIELDS.items():
            if pos.get(name) != want:
                raise FileRefused(f"the layout puts {name} at {pos.get(name)}, not at {want}: the file is not read")
        if sorted(pos.get(n, (0, 0)) for n in VESSEL_YEAR) != sorted(VESSEL_YEAR.values()):
            raise FileRefused("the layout does not hold the vessel value and the vessel weight of the year to date at positions 264 to 293: the file is not read")
    return pos


# ------------------------------------------------------------------------------------------------------------------ one file
def table_sha(table):
    """A short fingerprint of a table of codes and units (what a changed unit table is detected by)."""
    import hashlib
    return hashlib.sha1("\n".join(f"{c} {u}" for c, u in sorted(table.items())).encode()).hexdigest()[:16]


def restricted(table, groups=None, flow=FLOW):
    """{code: unit} of the codes of ``groups`` (default: every group of the crosswalk of the flow) in a table of codes and units: what the fingerprint
    of a unit table covers. A change of the unit of a code that no group read asks for is not a change of what is read."""
    out = {}
    for g in (MC.census_codes(flow) if groups is None else groups):
        for c in MC.census_group_codes(table, g)["all"]:
            out[c] = table[c]
    return out


class Read:
    """What one file gave: ``sums`` {(group, country code): whole kilograms}, ``rows`` (the records of the file), ``kept`` (the records of a
    code of a group in KG or T, domestic exports only for a file of exports), ``zero`` (of those, the records with no quantity: not kept), ``left_out`` {(group, unit): records}, ``units``
    (the unit table of the file for the codes of the crosswalk), ``added`` and ``retired`` (imports only: the codes of the groups read that the file
    has and the tracked table has not, and the other way round) and ``countries`` (COUNTRY.txt as text). The foreign exports (the records marked DF 2)
    are in none of these sums: ``foreign`` {group: kg} and ``foreign_volume`` {group: quantity in the file's unit} total them apart (``year_foreign`` and
    ``year_foreign_volume`` for the year to date of the file of December) and ``foreign_records`` counts them."""

    def __init__(self):
        self.sums, self.left_out, self.year_sums = {}, {}, {}
        self.foreign, self.foreign_volume, self.year_foreign, self.year_foreign_volume = {}, {}, {}, {}
        self.foreign_records = 0
        # the codes of the volume groups (read in the file's own unit, never converted here): {(group, code, country code): quantity} for the period read
        # and, in the file of December, for the year to date; the vessel rows that a density rests on: {(group, code): [vessel weight in kg, quantity, rows]}
        self.vol, self.year_vol, self.density, self.year_density = {}, {}, {}, {}
        self.vol_kept = self.vol_zero = 0
        self.rows = self.kept = self.zero = self.added = self.retired = 0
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


def read_zip(path, month, *, table=None, expected_sha=None, field="mo", groups=None, both=False, flow=FLOW, volume=None):
    """Read one monthly ZIP by streaming its members. ``table`` is the tracked table of codes and units ({code: unit}); ``expected_sha`` the
    fingerprint of the unit table the previous file was read with (default: the tracked table's). ``groups`` restricts the reading to those groups
    (default: every group of the crosswalk). ``field`` is the quantity read into ``sums``: the month's ("mo") or the year to date ("yr"); ``both``
    reads the year to date into ``year_sums`` as well, in the same pass (the file of December: the calendar year as declared). ``flow`` is X for a
    file of exports and M for one of imports: each has its own layout, read from the file. ``volume`` ({group: {"unit", "factor", "codes": {code: unit}}},
    the exports only) reads the codes of those groups in their own unit into ``vol`` (and ``year_vol``), and, for a group whose factor is "vessel", the
    vessel weight and quantity of the rows wholly by vessel into ``density`` (and ``year_density``). Raises FileRefused for a file that is not a ZIP, has no
    detail file or no layout, whose layout differs, whose unit table is not the expected one, or whose rows are not of ``month``."""
    sp = spec(flow)
    table = MC.read_census_table(sp["table"]) if table is None else table
    with open(path, "rb") as fh:
        if fh.read(4) != b"PK\x03\x04":
            raise FileRefused("the file is not a ZIP")
    try:
        zf = zipfile.ZipFile(path)
    except zipfile.BadZipFile as e:
        raise FileRefused(f"the file is not a ZIP: {e}")
    with zf:
        detail = _member(zf, sp["detail"])
        if detail is None:
            raise FileRefused(f"the file has no {sp['detail']}")
        layouts = [n for n in zf.namelist() if os.path.basename(n).upper() == sp["layout"].upper()]
        if not layouts:
            raise FileRefused(f"the file has no {sp['layout']}: the layout cannot be checked")
        texts = {zf.read(n).decode("latin-1") for n in layouts}
        if len(texts) != 1:
            raise FileRefused(f"the copies of {sp['layout']} in the file differ from each other")
        check_layout(texts.pop(), flow)
        res = Read()
        res.units = _units_of_file(zf)
        mine, theirs = restricted(res.units, groups, flow), restricted(table, groups, flow)
        res.units_sha = table_sha(mine)
        if sp["own_codes"]:
            # The Tariff Schedule gains and loses statistical suffixes from one edition and one revision to the next (the file of December 2024 has codes
            # that the table of 2025 no longer has, and the file of February 2026 has two that it lacks), so a file of imports is read with its own table:
            # its codes and its units. What is refused is a code that both tables have with another unit: that would change what a group measures.
            changed = sorted(c for c in set(mine) & set(theirs) if mine[c] != theirs[c])
            if changed:
                raise FileRefused(f"the unit of {len(changed)} codes of the crosswalk is not the tracked one (the first {', '.join(changed[:3])}): "
                                  f"the table is read again by hand")
            res.added, res.retired = len(set(mine) - set(theirs)), len(set(theirs) - set(mine))
            table = res.units
        else:
            want = expected_sha or table_sha(theirs)
            if res.units_sha != want:
                changed = sorted(c for c in set(mine) | set(theirs) if mine.get(c) != theirs.get(c))
                raise FileRefused(f"the unit table of the codes of the crosswalk is not the one of the previous file ({len(changed)} codes differ, "
                                  f"the first {', '.join(changed[:3])}): the table is read again by hand")
        name = _member(zf, "COUNTRY.txt")
        res.countries = zf.read(name).decode("latin-1") if name else ""
        group_of = {c: g for g in (MC.census_codes(flow) if groups is None else groups) for c in MC.census_group_codes(table, g)["all"]}
        vol_codes = {}
        for g, v in (volume or {}).items() if flow == "X" else ():
            for code in v["codes"]:
                if res.units.get(code, v["codes"][code]) != v["codes"][code]:
                    raise FileRefused(f"the unit of {code} ({g}) is {res.units[code]} in the file, not {v['codes'][code]}: the table is read again by hand")
                vol_codes[code] = (g, v["factor"])
        vessel = VESSEL_FIELDS if vol_codes else {}

        fields = sp["fields"]
        f0, f1 = fields.get("DF", (0, 0))   # the exports only: the imports have no such field
        c0, c1 = fields["COMMODITY"]
        k0, k1 = fields["CTY_CODE"]
        y0, y1 = fields["YEAR"]
        m0, m1 = fields["MONTH"]
        lo, hi = fields[sp["mo"] if field == "mo" else sp["yr"]]
        ylo, yhi = fields[sp["yr"]]
        want_ym = month[:4].encode() + month[5:7].encode()
        length = sp["length"]
        started = time.monotonic()
        wrong = 0
        with zf.open(detail) as fh:
            for raw in fh:
                line = raw.rstrip(b"\r\n")
                if not line:
                    continue
                if len(line) != length:
                    raise FileRefused(f"a record of the file has {len(line)} characters, not {length}: the layout is not the one read")
                foreign = False
                if f1:
                    df = line[f0 - 1:f1]
                    if df not in (b"1", b"2"):
                        raise FileRefused(f"a record has DF {df.decode('ascii', 'replace')!r}, neither 1 (domestic) nor 2 (foreign): the layout is not the one read")
                    foreign = df == b"2"
                res.rows += 1
                if line[y0 - 1:y1] + line[m0 - 1:m1] != want_ym:
                    wrong += 1
                    continue
                code = line[c0 - 1:c1].decode("ascii")
                vc = vol_codes.get(code)
                if vc is not None:
                    g, factor = vc
                    cty = line[k0 - 1:k1].decode("ascii")
                    if foreign:
                        res.foreign_records += 1
                    else:
                        res.vol_kept += 1
                    pairs = [(res.vol, res.density, lo, hi, "MO" if field == "mo" else "YR", True)]
                    if both:
                        pairs.append((res.year_vol, res.year_density, ylo, yhi, "YR", False))
                    for vols, dens, a, b, block, main in pairs:
                        qty = int(line[a - 1:b])
                        if foreign:
                            if qty > 0:
                                into = res.foreign_volume if main else res.year_foreign_volume
                                into[g] = into.get(g, 0) + qty
                            continue
                        if qty <= 0:
                            res.vol_zero += main
                            continue
                        vols[(g, code, cty)] = vols.get((g, code, cty), 0) + qty
                        if factor == "vessel":
                            if block == "MO":
                                total, v_val, v_wgt = (int(line[x - 1:y]) for x, y in (vessel["ALL_VAL_MO"], vessel["VES_VAL_MO"], vessel["VES_WGT_MO"]))
                            else:
                                total = int(line[vessel["ALL_VAL_YR"][0] - 1:vessel["ALL_VAL_YR"][1]])
                                v_val, v_wgt = (int(line[x - 1:y]) for x, y in (VESSEL_YEAR["VES_VAL_YR"], VESSEL_YEAR["VES_WGT_YR"]))
                            if v_val > total:
                                raise FileRefused("a record has a vessel value above its total value: the field order of the layout is not the one read")
                            if v_val == total and total > 0:
                                d = dens.setdefault((g, code), [0, 0, 0])
                                d[0] += v_wgt
                                d[1] += qty
                                d[2] += 1
                    continue
                g = group_of.get(code)
                if g is None:
                    continue
                unit = table[code]
                if unit not in MC.CENSUS_KG:
                    res.left_out[(g, unit)] = res.left_out.get((g, unit), 0) + 1
                    continue
                if foreign:
                    res.foreign_records += 1
                    kg_per = MC.CENSUS_KG[unit]
                    if both:
                        ytd = int(line[ylo - 1:yhi])
                        if ytd > 0:
                            res.year_foreign[g] = res.year_foreign.get(g, 0) + ytd * kg_per
                    qty = int(line[lo - 1:hi])
                    if qty > 0:
                        res.foreign[g] = res.foreign.get(g, 0) + qty * kg_per
                    continue
                res.kept += 1
                key = (g, line[k0 - 1:k1].decode("ascii"))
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
    """rows {(month, group, country code): kg} of the exports and ``imports`` the same for the imports; meta {"window_from", "files": {name: {...}}}
    (the files of both flows, by name: EXDB... and IMDB...; what belongs to the imports alone is under "imports")."""

    def __init__(self, rows=None, meta=None, imports=None, vol=None):
        self.rows = dict(rows or {})
        self.imports = dict(imports or {})
        # the exports of the volume groups, in the unit of the file (barrels, cubic metres), never converted in the cache: {(month or year, group, code, country code): quantity}
        self.vol = dict(vol or {})
        self.meta = meta or {"window_from": WINDOW_FROM, "files": {}}

    def rows_of(self, flow=FLOW):
        return self.rows if flow == "X" else self.imports

    def flow_meta(self, flow=FLOW):
        """The part of the meta that belongs to a flow: the top level for the exports, "imports" for the imports (units_sha, concord)."""
        return self.meta if flow == "X" else self.meta.setdefault("imports", {})

    def files_of(self, flow=FLOW):
        return {n: i for n, i in self.meta["files"].items() if flow_of_name(n) == flow}

    def months(self, flow=FLOW):
        """The months of the cache (YYYY-MM); the base years' rows are keyed by the year and are not months."""
        return sorted({k[0] for k in self.rows_of(flow) if MONTH.match(k[0])})

    def years(self, flow=FLOW):
        """The base years of the cache (YYYY): the calendar year as declared, taken from the year-to-date fields of the December file."""
        return sorted({k[0] for k in self.rows_of(flow) if YEAR.match(k[0])})

    def replace(self, month, sums, info, flow=FLOW, vol=None):
        """A file read again replaces all the rows of its month and no other. ``vol`` ({(group, code, country code): quantity}, the exports only) replaces
        the volume rows of the month; None leaves them as they are."""
        rows = self.rows_of(flow)
        for k in [k for k in rows if k[0] == month]:
            del rows[k]
        for (g, cty), kg in sums.items():
            rows[(month, g, cty)] = kg
        if vol is not None and flow == "X":
            self.replace_vol(month, vol)
        self.meta["files"][file_name(month, flow)] = info

    def replace_vol(self, period, vol):
        """The volume rows of a month (or of a year) are those of ``vol``."""
        for k in [k for k in self.vol if k[0] == period]:
            del self.vol[k]
        for (g, code, cty), q in vol.items():
            self.vol[(period, g, code, cty)] = q

    def replace_year(self, year, sums, flow=FLOW, vol=None):
        """The December file read again replaces the rows of its year and no other."""
        year = str(year)
        rows = self.rows_of(flow)
        for k in [k for k in rows if k[0] == year]:
            del rows[k]
        for (g, cty), kg in sums.items():
            rows[(year, g, cty)] = kg
        if vol is not None and flow == "X":
            self.replace_vol(year, vol)

    def prune(self, groups, flow=FLOW, volume=()):
        """Drop the rows of the groups of a flow that are no longer read (``volume`` are the volume groups of the exports that are), and their units left
        out and their densities in the meta of its files; True when something went."""
        rows = self.rows_of(flow)
        gone = [k for k in rows if k[1] not in groups]
        for k in gone:
            del rows[k]
        dropped = False
        if flow == "X":
            gone_vol = [k for k in self.vol if k[1] not in volume]
            for k in gone_vol:
                del self.vol[k]
            gone = gone or gone_vol
            for info in self.files_of(flow).values():
                for key in ("density", "year_density"):
                    for g in [g for g in info.get(key, {}) if g not in volume]:
                        del info[key][g]
                        dropped = True
                    if key in info and not info[key]:
                        del info[key]
                if "volume" in info and sorted(info["volume"]) != sorted(g for g in info["volume"] if g in volume):
                    info["volume"] = sorted(g for g in info["volume"] if g in volume)
                    dropped = True
        if flow == "X":
            for info in self.files_of(flow).values():
                for key, kept in (("foreign", groups), ("year_foreign", groups), ("foreign_volume", volume), ("year_foreign_volume", volume)):
                    for g in [g for g in info.get(key, {}) if g not in kept]:
                        del info[key][g]
                        dropped = True
                    if key in info and not info[key]:
                        del info[key]
        for info in self.files_of(flow).values():
            for g in [g for g in info.get("left_out", {}) if g not in groups and not (flow == "X" and g in volume)]:
                del info["left_out"][g]
                dropped = True
            if "left_out" in info and not info["left_out"]:
                del info["left_out"]
        return bool(gone) or dropped

    def previous(self, month, flow=FLOW):
        """The meta of the file of the month before ``month`` that the cache holds for the flow (the latest of the earlier ones), or None."""
        files = self.files_of(flow)
        earlier = [n for n in files if month_of_name(n) < month]
        return files[max(earlier, key=month_of_name)] if earlier else None

    def comparable(self, month, flow=FLOW):
        """The meta of the file whose number of records ``month``'s is judged against: the latest earlier file of the same calendar year, or for a
        January the file of the January before. The file of December holds the records of the whole year to date and the file of January starts a
        new one, so a January is never compared with the December before it."""
        name = self.comparable_name(month, flow)
        return self.meta["files"].get(name) if name else None

    def comparable_name(self, month, flow=FLOW):
        year = month[:4]
        same = [n for n in self.files_of(flow) if month_of_name(n) < month and month_of_name(n)[:4] == year]
        return max(same, key=month_of_name) if same else file_name(f"{int(year) - 1}{month[4:]}", flow)


def read_cache(csv_path=CACHE_CSV, meta_path=CACHE_META):
    rows, imports, vol, meta = {}, {}, {}, None
    if os.path.exists(csv_path):
        with gzip.open(csv_path, "rt", encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                if r.get("unit"):
                    vol[(r["m"], r["group"], r["code"], r["cty"])] = int(r["vol"])
                else:
                    (rows if r["f"] == "X" else imports)[(r["m"], r["group"], r["cty"])] = int(r["kg"])
    if os.path.exists(meta_path):
        with open(meta_path, encoding="utf-8") as f:
            meta = json.load(f)
    return Cache(rows, meta, imports, vol)


def cache_bytes(cache):
    """The bytes of the two files of the cache: the rows (the exports sorted, then the imports sorted; no time stamp, a fixed level) and the meta
    (sorted keys)."""
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(FIELDS)
    for flow in ("X", "M"):
        for (m, g, cty), kg in sorted(cache.rows_of(flow).items()):
            w.writerow([m, flow, g, cty, kg, "", "", ""])
        if flow == "X":
            for (m, g, code, cty), q in sorted(cache.vol.items()):
                w.writerow([m, flow, g, cty, "", q, MC.VOLUME_GROUPS[g]["unit"], code])
    raw = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=raw, compresslevel=9, mtime=0) as z:
        z.write(buf.getvalue().encode("utf-8"))
    return raw.getvalue(), (json.dumps(cache.meta, indent=1, sort_keys=True) + "\n").encode("utf-8")


def write_cache(cache, csv_path=CACHE_CSV, meta_path=CACHE_META):
    """Write the two files, each through a temporary file and os.replace (the rows first, the meta last), and only those whose bytes change: a run that
    is stopped leaves each file whole, never half written."""
    data, meta = cache_bytes(cache)
    for path, blob in ((csv_path, data), (meta_path, meta)):
        if os.path.exists(path):
            with open(path, "rb") as f:
                if f.read() == blob:
                    continue
        tmp = path + ".tmp"
        with open(tmp, "wb") as f:
            f.write(blob)
        os.replace(tmp, path)


# ------------------------------------------------------------------------------------------------------------------ the reference tables
def write_reference(zip_path, month, last_modified, read, *, countries_csv=None, table_csv=None, meta_json=MC.CENSUS_META, flow=FLOW):
    """Write the tables that a file of the Bureau gives and the crosswalk rests on, from the ZIP of ``month`` of a flow: the country table (through
    census_countries.build; the codes of the table that this file does not list stay, since the import file and the export file list a few different
    ones) and the table of the ten-digit codes of the groups with their units (Schedule B for the exports, the Harmonized Tariff Schedule for the
    imports), each with the file it came from. The exports' part of the meta is its top level, the imports' is under "imports"."""
    import census_countries as CC
    sp = spec(flow)
    table_csv = table_csv or sp["table"]
    countries_csv = countries_csv or CC.TABLE
    with zipfile.ZipFile(zip_path) as zf:
        cn = _member(zf, "COUNTRY.txt")
        theirs = CC.parse_countries(zf.read(cn).decode("latin-1"))
        table = _units_of_file(zf)
    held = [(r["code"], r["name"]) for r in CC.read(countries_csv)] if os.path.exists(countries_csv) else []
    countries = CC.build(CC.union(held, theirs))
    CC.write(countries, countries_csv)
    with open(table_csv, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["code", "unit"])
        w.writerows(sorted(table.items()))
    here = {"file": file_name(month, flow), "last_modified": last_modified, "read": read}
    code_table = {"member": "CONCORD.txt", "codes": len(table), "sha": table_sha(table)}
    try:
        with open(meta_json, encoding="utf-8") as f:
            meta = json.load(f)
    except (OSError, ValueError):
        meta = {}
    meta["countries"] = {"member": "COUNTRY.txt", "codes": len(countries)}
    if flow == "X":
        meta.update(here, schedule_b=code_table)
    else:
        meta["imports"] = dict(here, hts=code_table)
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


def status_of(month, head, cache, flow=FLOW, volume=None, domestic=False):
    """"missing" (the cache holds no file of the month), "changed" (the Bureau's `Last-Modified` is not the one recorded), "domestic" (``domestic``: the
    file is the posting that was read, but it was read when the foreign exports were added to the sums and the cache's meta does not say `domestic`: it is
    read again), "volume" (the file is the posting that was read, but it was read without the volume groups that are asked for now: it is read again
    for them) or "current". The imports are never read again for either reason."""
    held = cache.meta["files"].get(file_name(month, flow))
    if held is None:
        return "missing"
    if not same_posting(held.get("last_modified"), head.get("last_modified")):
        return "changed"
    if domestic and flow == "X" and not held.get("domestic"):
        return "domestic"
    if volume and flow == "X" and sorted(held.get("volume", [])) != sorted(volume):
        return "volume"
    return "current"


def order_downloads(statuses, only=None, limit=MAX_DOWNLOADS):
    """The months to download: the files the cache lacks first (oldest first), then the files that changed (newest first), then the files read before
    their volume groups were asked for or before only the domestic exports were kept (oldest first, one list), at most ``limit``; ``only`` restricts the choice to one month."""
    missing = sorted(m for m, s in statuses.items() if s == "missing")
    changed = sorted((m for m, s in statuses.items() if s == "changed"), reverse=True)
    again = sorted(m for m, s in statuses.items() if s in ("volume", "domestic"))
    todo = [m for m in missing + changed + again if only is None or m == only]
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


def pass_over(months, lost):
    """The requests of one pass over a flow (its HEADs, or its downloads), as (month, again): each of ``months`` once, then once more those that the caller
    has put in ``lost`` meanwhile (an HTTP 404 for a file that the host has), the newest first and at most MAX_SECOND_REQUESTS."""
    for m in months:
        yield m, False
    for m in sorted(lost, reverse=True)[:MAX_SECOND_REQUESTS]:
        yield m, True


def compact_density(density):
    """{(group, code): [vessel kg, quantity, rows]} -> {group: {code: {"kg", "qty", "rows"}}}, sorted: what the meta of a file keeps of the vessel rows
    that a density rests on (the density itself is the division, made by the builder, which applies a density to the period it was read for only)."""
    out = {}
    for (g, code), (kg, qty, n) in sorted(density.items()):
        out.setdefault(g, {})[code] = {"kg": kg, "qty": qty, "rows": n}
    return out


def volume_info(info, res, volume, is_base):
    """Put what a file gave for the volume groups into its meta ``info`` (the groups read, the vessel rows of the month and, for the file of December,
    of the year); returns the volume rows of the period to put in the cache, or None when no volume group is read."""
    if not volume:
        return None
    info["volume"] = sorted(volume)
    if res.density:
        info["density"] = compact_density(res.density)
    if is_base and res.year_density:
        info["year_density"] = compact_density(res.year_density)
    if res.vol_zero:
        info["vol_zero"] = res.vol_zero
    return res.vol


def domestic_info(info, res, is_base):
    """Put into the meta ``info`` of a file of exports that its sums are the domestic exports, and the foreign exports that were left out (totalled apart:
    kilograms by group for the groups in mass, the file's own unit for a volume group; the year to date of the file of December as well)."""
    info["domestic"] = True
    for key, value in (("foreign", res.foreign), ("foreign_volume", res.foreign_volume)) + ((("year_foreign", res.year_foreign),
                                                                                           ("year_foreign_volume", res.year_foreign_volume)) if is_base else ()):
        if value:
            info[key] = dict(sorted(value.items()))


def compact_left_out(left_out):
    """{(group, unit): records} -> {group: {unit: records}}, sorted: what the meta of a file keeps of the units that were left out."""
    out = {}
    for (g, u), n in sorted(left_out.items()):
        out.setdefault(g, {})[u] = n
    return out


def run_live(cache, *, get_text=None, head=None, download=None, workdir=None, only=None, limit=MAX_DOWNLOADS, read=None,
             free=free_bytes, clock=time.monotonic, window_from=WINDOW_FROM, table=None, bases=(), groups=None, on_read=None, stop_at=None,
             flows=(FLOW,), imports=None, volume=None, reread_volume=True):
    """The robots file, the listing, then for each flow in ``flows`` a HEAD of each file of the window (and of the December of each base year) and
    the downloads (one at a time, the ZIP deleted after it was read). A file that the host has and that it answers with an HTTP 404 is asked for once
    more after the other HEADs, or after the other downloads (see the head of this module). ``table``, ``bases`` and ``groups`` are the exports' (flow X); ``imports`` is
    the same as a dict {"table", "bases", "groups"} for the imports (flow M). ``groups`` restricts the reading to those groups; ``on_read(cache)`` is
    called after each file that was read (the load writes the cache there, so that it can be stopped and started again). ``stop_at`` is a time of
    ``clock`` after which nothing more is asked. ``limit`` is the number of downloads of each flow. ``volume`` ({group: {"unit", "factor", "codes"}}) is read from every file that is read; ``reread_volume``
    (the hand reading: True) also puts the files that were read before the volume groups were asked for (status "volume") or before the foreign exports were
    left out of the sums (status "domestic") among the downloads, the monthly step of the job does not (False): it asks for no file it would not ask for without them. The robots file and the listing are asked for
    once, whatever the number of flows. Returns {"outcomes": [...], "latest": month, "requests": [...], "statuses": {...}} (the first flow's
    latest month and statuses; ``latest_by`` and ``statuses_by`` hold each flow's); a request of "requests" has ``again`` true when it is a second one.
    Raises HostStopped (its ``outcomes`` and ``requests`` say what was done)."""
    get_text = get_text or fetch.get_text
    head = head or fetch.head
    download = download or fetch.download
    read = read or today_utc()
    cfg = {"X": {"table": table, "bases": sorted({int(y) for y in bases}), "groups": groups, "volume": volume or None}}
    imp = imports or {}
    cfg["M"] = {"table": imp.get("table"), "bases": sorted({int(y) for y in imp.get("bases", ())}), "groups": imp.get("groups")}
    requests, outcomes = [], {}   # the outcomes by the address of the file: one for each file, the answer to its second request in the place of the first

    def log(what, url, status, **kw):
        requests.append(dict(what=what, url=url, status=status, **kw))

    def stop(why):
        e = HostStopped(why, outcomes.values())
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
    log("GET listing", LISTING, 200)
    failures = 0
    latest_by, statuses_by = {}, {}
    own = workdir is None
    work = tempfile.mkdtemp(prefix="census-") if own else workdir
    if os.path.realpath(work).startswith(ROOT + os.sep):
        if own:
            shutil.rmtree(work, ignore_errors=True)
        raise ValueError("a ZIP is never kept in the tracked tree: the working folder is outside it")
    try:
        listed = {flow: listing_months(html, flow) for flow in flows}
        for flow in flows:   # the page is judged for every flow before any file is asked for
            if not listed[flow]:
                raise stop(f"the listing page names no monthly file of {'exports' if flow == 'X' else 'imports'}: the page changed, nothing is requested")
        for flow in flows:
            c = cfg[flow]
            latest = listed[flow][-1]
            latest_by[flow] = latest
            heads = {}
            known = set(listed[flow]) | {month_of_name(n) for n in cache.files_of(flow)}   # the months whose file the page names or was read before
            lost = []
            for m, again in pass_over(plan_months(latest, c["bases"], window_from), lost):
                url = file_url(m, flow)
                if late():
                    raise stop("the time given to the reading is up: nothing more is asked in this run")
                if not allowed(rules, url):
                    raise stop(f"robots.txt disallows {url} for this client: nothing is requested")
                try:
                    h = head(url, attempts=ATTEMPTS, min_interval=MIN_INTERVAL)
                except fetch.FetchError as e:
                    if is_refusal(e):
                        log("HEAD", url, str(e)[:12], flow=flow, again=again)
                        raise stop(f"the site refused the client ({e}): the host is stopped for the run")
                    not_found = str(e).startswith(NOT_FOUND)
                    log("HEAD", url, NOT_FOUND if not_found else "failed", flow=flow, again=again)
                    outcomes[url] = {"month": m, "flow": flow, "status": "head failed", "why": str(e)}
                    if not_found and m in known:
                        lost.append(m)
                    else:
                        failures += 1
                        if failures >= STOP_AFTER:
                            raise stop(f"{STOP_AFTER} requests in a row failed: the host is stopped for the run")
                    continue
                failures = 0
                outcomes.pop(url, None)
                size = h.get("Content-Length")
                heads[m] = {"last_modified": h.get("Last-Modified"), "bytes": int(size) if size and size.isdigit() else None}
                log("HEAD", url, 200, flow=flow, again=again, **heads[m])
            statuses = {m: status_of(m, h, cache, flow, c.get("volume") if reread_volume else None, domestic=reread_volume) for m, h in heads.items()}
            statuses_by[flow] = statuses
            lost = []
            for m, again in pass_over(order_downloads(statuses, only, limit), lost):
                url = file_url(m, flow)
                dest = os.path.join(work, file_name(m, flow))
                out = {"month": m, "flow": flow, "file": file_name(m, flow), "status": statuses[m]}
                is_base = m[5:7] == "12" and int(m[:4]) in c["bases"]
                if late():
                    raise stop("the time given to the reading is up: nothing more is asked in this run")
                try:
                    out["disk_free_before"] = check_disk(work, free=free)
                    started = clock()
                    try:
                        out["bytes"] = download(url, dest, kind="zip", resume=True, min_interval=MIN_INTERVAL, attempts=ATTEMPTS)
                    except fetch.FetchError as e:
                        if is_refusal(e):
                            log("GET download", url, str(e)[:12] if str(e).startswith(REFUSED_STATUS) else "HTTP 429", flow=flow, again=again)
                            outcomes[url] = dict(out, status="refused", why=str(e))
                            raise stop(f"the site refused the client ({e}): the host is stopped for the run")
                        not_found = str(e).startswith(NOT_FOUND)
                        log("GET download", url, NOT_FOUND if not_found else "failed", flow=flow, again=again)
                        raise (DownloadNotFound if not_found else FileRefused)(f"the download failed ({e})")
                    out["seconds"] = round(clock() - started, 1)
                    log("GET download", url, 200, flow=flow, again=again, bytes=out["bytes"], seconds=out["seconds"])
                    prev, comp = cache.previous(m, flow), cache.comparable(m, flow)
                    res = read_zip(dest, m, table=c["table"], expected_sha=prev["units_sha"] if prev else None, groups=c["groups"], both=is_base, flow=flow,
                                   volume=c.get("volume"))
                    if comp and res.rows < MIN_ROWS_SHARE * comp["rows"]:
                        same_year = month_of_name(cache.comparable_name(m, flow))[:4] == m[:4]
                        raise FileRefused(f"the file has {res.rows} records, under {MIN_ROWS_SHARE:.0%} of the {comp['rows']} of "
                                          + ("the previous month" if same_year else "the same month of the year before"))
                    info = {"last_modified": heads[m]["last_modified"], "bytes": out["bytes"], "read": read, "rows": res.rows,
                            "kept": res.kept, "zero": res.zero, "units_sha": res.units_sha}
                    if res.left_out:
                        info["left_out"] = compact_left_out(res.left_out)
                    if res.added or res.retired:
                        info["codes_added"], info["codes_retired"] = res.added, res.retired
                    vol_here = volume_info(info, res, c.get("volume") if flow == "X" else None, is_base)
                    if flow == "X":
                        domestic_info(info, res, is_base)
                    if is_base:
                        info["base"] = int(m[:4])
                        cache.replace_year(m[:4], res.year_sums, flow, vol=res.year_vol if vol_here is not None else None)
                    if m >= window_from:
                        cache.replace(m, res.sums, info, flow, vol=vol_here)
                    else:
                        cache.meta["files"][file_name(m, flow)] = info
                    out.update(status="read", rows=res.rows, kept=res.kept, zero=res.zero, left_out=res.left_out, sums=len(res.sums),
                               year_sums=len(res.year_sums), read_seconds=round(res.seconds, 1), volume_sums=len(res.vol))
                    failures = 0
                    if on_read:
                        on_read(cache)
                except FileRefused as e:
                    out.update(status="refused", why=str(e))
                    if isinstance(e, DownloadNotFound):
                        lost.append(m)
                    else:
                        failures += 1
                finally:
                    for p in (dest, dest + ".part"):
                        if os.path.exists(p):
                            os.remove(p)
                outcomes[url] = out
                if failures >= STOP_AFTER:
                    raise stop(f"{STOP_AFTER} files in a row were refused or failed: the host is stopped for the run")
            # the files the Bureau posted again that this run did not read are `stale`: their months keep the figures of the file read before. A month
            # whose HEAD failed keeps the mark it had.
            read_months = {o["month"] for o in outcomes.values() if o["status"] == "read" and o.get("flow", FLOW) == flow}
            stale = {m for m, st in statuses.items() if st == "changed" and m not in read_months}
            stale |= {month_of_name(n) for n in cache.meta.get("stale", []) if flow_of_name(n) == flow and month_of_name(n) not in heads}
            cache.meta["stale"] = sorted([n for n in cache.meta.get("stale", []) if flow_of_name(n) != flow] + [file_name(m, flow) for m in stale])
    finally:
        if own:
            shutil.rmtree(work, ignore_errors=True)
    first = flows[0]
    return {"outcomes": list(outcomes.values()), "latest": latest_by[first], "requests": requests, "statuses": statuses_by[first],
            "latest_by": latest_by, "statuses_by": statuses_by}


def second_requests(heads, downloads):
    """The most second requests of a flow in a run that asks for ``heads`` HEADs and ``downloads`` downloads (pass_over)."""
    return min(heads, MAX_SECOND_REQUESTS) + min(downloads, MAX_SECOND_REQUESTS)


def asked_twice(requests):
    """The number of files among the ``requests`` of a run (run_live) that were asked for a second time, by a HEAD or by a download."""
    return len({r["url"] for r in requests if r.get("again")})


def plan_text(latest=None, only=None, limit=MAX_DOWNLOADS, bases=(), imports_bases=None, exports=True, imports_latest=None):
    """The lines a --dry-run prints: the requests in order, the pause, the least time they take. ``imports_bases`` (the base years of the groups of
    the imports, a list that may be empty) adds the imports' files to the plan: the robots file and the listing are asked for once for both;
    ``exports`` false leaves the exports' out; ``imports_latest`` is the imports' own latest month (default: the exports')."""
    lines = [f"1 GET {ROBOTS}", f"1 GET {LISTING}"]
    flows = ([("X", bases)] if exports else []) + ([("M", imports_bases)] if imports_bases is not None else [])
    if latest:
        n = 2
        for flow, b in flows:
            w = plan_months(imports_latest if flow == "M" and imports_latest else latest, b)
            what = "" if len(flows) == 1 and flow == "X" else (" of exports" if flow == "X" else " of imports")
            lines.append(f"{len(w)} HEAD{what}, one for each month from {w[0]} to {w[-1]} ({file_url(w[0], flow)} ... {file_url(w[-1], flow)})")
            lines.append(f"at most {1 if only else limit} download{'' if only or limit == 1 else 's'}{what} (the files the cache lacks, then those that changed)")
            lines.append(f"at most {second_requests(len(w), 1 if only else limit)} second requests{what}, for files that the host has and that got an {NOT_FOUND}")
            n += len(w) + (1 if only else limit) + second_requests(len(w), 1 if only else limit)
        lines.append(f"at most {n} requests, at least {MIN_INTERVAL:g} s apart: {n * MIN_INTERVAL:.0f} s at the least")
    else:
        lines.append(f"one HEAD for each month from {WINDOW_FROM} to the latest month the listing names, and for the December of each base year (not known before "
                     f"the listing is read; give --latest YYYY-MM)")
        lines.append(f"at most {1 if only else limit} download(s) for each flow, and at most {MAX_SECOND_REQUESTS} second requests after its HEADs and as many after its downloads "
                     f"(files that got an {NOT_FOUND}); at least {MIN_INTERVAL:g} s between two requests")
    lines.append(f"{ATTEMPTS} attempts each, one at a time, the helper's own client name, no account, no key; nothing is asked by --dry-run")
    return lines


def plan_request_count(latest, bases, imports_bases=None, limit=MAX_DOWNLOADS, only=None, imports_latest=None):
    """The most requests a run makes: the robots file, the listing, then for each flow a HEAD of each file of its window, at most ``limit``
    downloads and the second requests of both."""
    n = 2
    for last, b in [(latest, bases)] + ([(imports_latest or latest, imports_bases)] if imports_bases is not None else []):
        heads, downloads = len(plan_months(last, b)), 1 if only else limit
        n += heads + downloads + second_requests(heads, downloads)
    return n


def report(result, out=sys.stdout):
    for o in result["outcomes"]:
        extra = (f"{o.get('rows')} records, {o.get('kept')} of the crosswalk, {o.get('zero')} with no quantity, {o.get('sums')} sums"
                 if o["status"] == "read" else o.get("why", ""))
        print(f"{o['month']} {'imports ' if o.get('flow') == 'M' else ''}{o['status']}: {extra}", file=out)
        if o.get("left_out"):
            by = {}
            for (g, u), n in sorted(o["left_out"].items()):
                by.setdefault(g, {})[u] = n
            for g, units in by.items():
                print(f"    left out ({g}): " + ", ".join(f"{u} {n} records" for u, n in units.items()), file=out)


def request_table(requests, outcomes=(), out=sys.stdout):
    """What was asked: every request (a second one says "again") with its status, its size and the seconds a download took."""
    print("what, status, bytes, seconds, address", file=out)
    for r in requests:
        print(f"{r['what']}{' again' if r.get('again') else ''}, {r['status']}, {r.get('bytes') if r.get('bytes') is not None else ''}, {r.get('seconds', '')}, {r['url']}", file=out)
    if outcomes:
        print("disk free before each download (bytes): " + ", ".join(f"{o['month']}{'M' if o.get('flow') == 'M' else ''} {o['disk_free_before']}" for o in outcomes if o.get("disk_free_before")), file=out)


def groups_and_bases(root=MC.ROOT, flow=FLOW):
    """The groups the cache holds for a flow (the Census scope of the lane files) and the base years of their lane files."""
    groups = sorted(MC.census_scope(root, flow)["in"])
    return groups, MC.census_base_years(root, groups, flow)


def stamp(cache, table=None, groups=None, flow=FLOW):
    """The version of the table of units the reading of a flow rests on (over the codes of the groups read), and the file of the Bureau it came from
    (the date of its CONCORD.txt)."""
    sp = spec(flow)
    target = cache.flow_meta(flow)
    target["units_sha"] = table_sha(restricted(MC.read_census_table(sp["table"]) if table is None else table, groups, flow))
    try:
        with open(MC.CENSUS_META, encoding="utf-8") as f:
            ref = json.load(f)
        ref = ref if flow == "X" else ref["imports"]
        target["concord"] = {"file": ref["file"], "last_modified": ref["last_modified"]}
    except (OSError, KeyError, ValueError):
        pass


FLOW_WORDS = {"exports": ("X",), "imports": ("M",), "both": ("X", "M")}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true", help="print the plan and ask for nothing")
    mode.add_argument("--live", action="store_true", help="the robots file, the listing, the HEADs, then at most --max-downloads downloads")
    mode.add_argument("--load", action="store_true", help="the first load: as --live with every file the cache lacks; the cache is written after each file, so it can be stopped and started again")
    mode.add_argument("--from-zip", metavar="FILE", help="read a ZIP already on disk (it is not deleted); the month and the flow are the ones in its name; give --last-modified "
                      "so that the cache records the posting the file is")
    mode.add_argument("--write-reference", metavar="FILE", help="write the country table and the table of codes from a ZIP on disk (give --last-modified); the flow is the one in its name")
    ap.add_argument("--flow", choices=sorted(FLOW_WORDS), default="exports", help="the files to read: exports (the default), imports or both (--live, --load, --dry-run)")
    ap.add_argument("--latest", help="with --dry-run: the latest month the listing names, to count the HEADs")
    ap.add_argument("--only", metavar="YYYY-MM", help="download this month only")
    ap.add_argument("--max-downloads", type=int, default=MAX_DOWNLOADS)
    ap.add_argument("--last-modified", help="with --from-zip or --write-reference: the file's Last-Modified (the posting it is: a run on the network then finds it current)")
    ap.add_argument("--read", default=None, help="the date the cache records as the read date (default: today, UTC)")
    ap.add_argument("--workdir", default=None, help="a folder outside the repository for the ZIP (default: a temporary folder, removed after the run)")
    ap.add_argument("--cache", default=CACHE_CSV)
    ap.add_argument("--meta", default=CACHE_META)
    args = ap.parse_args(argv)
    flows = FLOW_WORDS[args.flow]
    if args.write_reference:
        name = os.path.basename(args.write_reference)
        flow = flow_of_name(name) or FLOW
        meta = write_reference(args.write_reference, month_of_name(name), args.last_modified, args.read or today_utc(), flow=flow)
        part = meta if flow == "X" else meta["imports"]
        code_table = part["schedule_b"] if flow == "X" else part["hts"]
        print(f"reference tables written from {part['file']}: {meta['countries']['codes']} country codes, {code_table['codes']} codes of "
              f"{'Schedule B' if flow == 'X' else 'the Harmonized Tariff Schedule'}")
        return 0
    groups, bases = groups_and_bases()
    igroups, ibases = groups_and_bases(flow="M")
    vplan = MC.census_volume_plan()
    if args.dry_run:
        print("\n".join(plan_text(args.latest, args.only, args.max_downloads, bases, ibases if "M" in flows else None, exports="X" in flows)))
        print(f"groups read ({len(groups)}) and base years: {', '.join(map(str, bases))}")
        print(f"groups read for the imports ({len(igroups)}) and base years: {', '.join(map(str, ibases))}")
        print(f"volume groups read in the file's own unit ({len(vplan)}): " + ", ".join(f"{g} ({v['unit']})" for g, v in vplan.items())
              + "; a file read before them is read again (status volume), "
              "as is a file of exports read before only the domestic exports were kept (status domestic)")
        return 0
    cache = read_cache(args.cache, args.meta)
    if args.from_zip:
        name = os.path.basename(args.from_zip)
        month, flow = month_of_name(name), flow_of_name(name)
        g, b = (groups, bases) if flow == "X" else (igroups, ibases)
        prev = cache.previous(month, flow)
        is_base = month[5:7] == "12" and int(month[:4]) in b
        res = read_zip(args.from_zip, month, expected_sha=prev["units_sha"] if prev else None, groups=g, both=is_base, flow=flow,
                       volume=vplan or None if flow == "X" else None)
        info = {"last_modified": args.last_modified, "bytes": os.path.getsize(args.from_zip), "read": args.read or today_utc(), "rows": res.rows,
                "kept": res.kept, "zero": res.zero, "units_sha": res.units_sha}
        if res.left_out:
            info["left_out"] = compact_left_out(res.left_out)
        if res.added or res.retired:
            info["codes_added"], info["codes_retired"] = res.added, res.retired
        vol_here = volume_info(info, res, vplan if flow == "X" else None, is_base)
        if flow == "X":
            domestic_info(info, res, is_base)
        if is_base:
            info["base"] = int(month[:4])
            cache.replace_year(month[:4], res.year_sums, flow, vol=res.year_vol if vol_here is not None else None)
        if month >= WINDOW_FROM:
            cache.replace(month, res.sums, info, flow, vol=vol_here)
        else:
            cache.meta["files"][file_name(month, flow)] = info
        cache.prune(set(g), flow, volume=set(vplan))
        stamp(cache, groups=g, flow=flow)
        write_cache(cache, args.cache, args.meta)
        print(f"{month}: {res.rows} records, {res.kept} of the crosswalk, {len(res.sums)} sums; cache written")
        return 0
    limit = 10 ** 6 if args.load else args.max_downloads
    cache.prune(set(groups), "X", volume=set(vplan))
    cache.prune(set(igroups), "M")
    stamp(cache, groups=groups)
    stamp(cache, groups=igroups, flow="M")

    def save(c):
        write_cache(c, args.cache, args.meta)

    try:
        result = run_live(cache, only=args.only, limit=limit, read=args.read, workdir=args.workdir, bases=bases, groups=set(groups), on_read=save,
                          flows=flows, imports={"bases": ibases, "groups": set(igroups)}, volume=vplan or None)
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
        print(f"cache written: {len(cache.rows)} rows of exports in {len(cache.months())} months and {len(cache.years())} base year(s), "
              f"{len(cache.imports)} rows of imports in {len(cache.months('M'))} months and {len(cache.years('M'))} base year(s)")
    if cache.meta.get("stale"):
        print("stale (posted again, not read again yet): " + ", ".join(cache.meta["stale"]))
    return 0 if all(o["status"] == "read" for o in result["outcomes"]) else 1


if __name__ == "__main__":
    sys.exit(main())
