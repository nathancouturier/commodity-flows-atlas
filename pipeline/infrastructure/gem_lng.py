"""
Global Energy Monitor's LNG terminals workbook (Global Gas Infrastructure Tracker): a tracked extract and the capacity sums by country.

    python pipeline/infrastructure/gem_lng.py                       # the newest raw/gem/*/GEM-GGIT-LNG-Terminals-*.xlsx
    python pipeline/infrastructure/gem_lng.py --from-file PATH      # a workbook given on the command line (--downloaded YYYY-MM-DD
                                                                    # when its folder is not named by the day it was downloaded)

The workbook is downloaded by hand through the publisher's form (no scheduled job, no request): this script reads the sheet "LNG Terminals" (one
row per unit, every status) and the sheet "About GGIT LNG", and writes two tracked files, which are all that a build or a test reads:

    pipeline/cache/gem_lng_units.csv.gz   one row per unit, the COLUMNS below in that order, values as the workbook gives them
    pipeline/cache/gem_lng_meta.json      where the workbook came from: release, file, file date, download date, sha256, citation, licence

The same bytes come out of the same workbook (no time stamp; gzip header with mtime 0 and a fixed level), so a second run changes nothing.

The About sheet is checked and never copied: it must still hold the licence sentence and the recommended citation, word for word (the pattern of
pipeline/trade/aus_req_lng.py). If either is missing, or names another release than EXPECTED_RELEASE, the script says which and writes nothing. The
sheet also holds the name and the e-mail address of a person: no cell of it is stored, printed or copied except the two sentences' own words (the
citation goes to the meta file), and the file creation date, read by a pattern.

Other modules import from this module (the tracked extract is the input of every table drawn from this workbook, and the terminals could be drawn from it):
    load_units()                                  the rows of the extract as dicts, numbers as numbers
    meta()                                        the meta file as a dict
    country_table(units, kind, status)            the sums of CapacityinMtpa by country for one kind of facility and one status
"""
import argparse
import csv
import datetime
import glob
import gzip
import hashlib
import io
import json
import math
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
CACHE = os.path.join(ROOT, "pipeline", "cache")
UNITS_FILE = os.path.join(CACHE, "gem_lng_units.csv.gz")
META_FILE = os.path.join(CACHE, "gem_lng_meta.json")
COUNTRIES_FILE = os.path.join(ROOT, "data", "countries", "index.json")
RAW_PATTERN = os.path.join(ROOT, "raw", "gem", "*", "GEM-GGIT-LNG-Terminals-*.xlsx")

SHEET = "LNG Terminals"
ABOUT = "About GGIT LNG"
# the workbook's own header cells, in the order of the extract; a column missing from the header row stops the reader. No owner, parent, operator,
# other name, local name or note column is kept.
COLUMNS = ["ProjectID", "UnitID", "Country/Area", "Wiki", "TerminalName", "UnitName", "FacilityType", "Status", "Capacity", "CapacityUnits",
           "CapacityinMtpa", "ActualStartYear", "LatestPlannedStartYear", "ConstructionYear", "StopYear", "Latitude", "Longitude", "Accuracy",
           "Floating", "FIDStatus", "LastUpdated"]
NUMERIC = {"Capacity", "CapacityinMtpa", "ActualStartYear", "LatestPlannedStartYear", "ConstructionYear", "StopYear", "Latitude", "Longitude"}
BOOLEAN = {"Floating"}

# The release this reader was written for: the About sheet names it in both sentences, and the check compares. A newer release is a decision of a
# person (read what changed, edit this constant, run the reader again).
EXPECTED_RELEASE = "October 2026"
LICENCE_RE = re.compile(
    r"Copyright (?:©|\(c\)) Global Energy Monitor\. Global Gas Infrastructure Tracker, (?P<release>[A-Z][a-z]+ \d{4}) release\. "
    r"Distributed under a Creative Commons Attribution 4\.0 International License\.")
CITATION_RE = re.compile(
    r"Recommended Citation: \"(?P<citation>Global Energy Monitor, Global Gas Infrastructure Tracker, (?P<release>[A-Z][a-z]+ \d{4}) release\.)\"", re.I)
FILE_DATE_RE = re.compile(r"File creation date: (?P<date>[A-Z][a-z]+ \d{1,2}, \d{4})")
LICENCE_SHORT = "CC BY 4.0"
LICENCE_URL = "https://globalenergymonitor.org/creative-commons-license"
SOURCE_ID = "gem-ggit-lng"

# The workbook's country names that the atlas's list (data/countries/index.json, fields `c` and `name`) writes differently; every other name is
# matched by equality. Typed once: an unmatched name among the rows a table uses stops the build.
ALIAS = {"Antigua and Barbuda": "Antigua and Barb.", "Dominican Republic": "Dominican Rep.", "Republic of the Congo": "Congo (Rep.)",
         "Türkiye": "Turkey"}
# The workbook's names that are no country of the atlas's list: their capacity is counted apart (`outside`) and added to no table.
OUTSIDE = {"Gibraltar"}
KINDS = {"export", "import"}
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]


def squash(text):
    return " ".join(text.split())


def check_about(cells):
    """(release, citation, file_date) read from the text cells of the About sheet, or raises ValueError saying which statement is missing or changed.
    Only the matched words leave this function; no other cell is kept, and a cell that holds an e-mail address is not examined at all."""
    lic = cit = fdate = None
    for c in cells:
        if not isinstance(c, str) or "@" in c:
            continue
        t = squash(c)
        m = LICENCE_RE.search(t)
        lic = m.group("release") if m and lic is None else lic
        m = CITATION_RE.search(t)
        if m and cit is None:
            cit = (m.group("citation"), m.group("release"))
        m = FILE_DATE_RE.search(t)
        if m and fdate is None:
            fdate = m.group("date")
    problems = []
    if lic is None:
        problems.append("the About sheet no longer holds the licence sentence (Creative Commons Attribution 4.0 International License)")
    elif lic != EXPECTED_RELEASE:
        problems.append(f"the licence sentence names the release {lic}, not {EXPECTED_RELEASE}")
    if cit is None:
        problems.append("the About sheet no longer holds the recommended citation")
    elif cit[1] != EXPECTED_RELEASE:
        problems.append(f"the recommended citation names the release {cit[1]}, not {EXPECTED_RELEASE}")
    if fdate is None:
        problems.append("the About sheet no longer gives the file creation date")
    if problems:
        raise ValueError("; ".join(problems))
    d = datetime.datetime.strptime(fdate, "%B %d, %Y").date()
    return lic, cit[0], d.isoformat()


def newest_raw():
    found = sorted(glob.glob(RAW_PATTERN), key=lambda p: (os.path.basename(os.path.dirname(p)), os.path.basename(p)))
    return found[-1] if found else None


def text_of(v):
    """A cell as the extract writes it: empty stays empty, a number keeps its own form (an integer is not written as a float)."""
    if v is None:
        return ""
    if isinstance(v, bool):
        return "True" if v else "False"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        return repr(v)
    return str(v)


def read_workbook(path):
    """(about cells, header, rows) of the workbook; the rows are lists of the COLUMNS' cells."""
    import openpyxl

    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        about = [c for r in wb[ABOUT].iter_rows(values_only=True) for c in r if isinstance(c, str)]
        it = wb[SHEET].iter_rows(values_only=True)
        header = list(next(it))
        idx = []
        for name in COLUMNS:
            if name not in header:
                raise ValueError(f"the sheet {SHEET} has no column {name}")
            idx.append(header.index(name))
        rows = []
        for r in it:
            if all(c is None for c in r):
                continue
            row = [r[i] if i < len(r) else None for i in idx]
            for name, v in zip(COLUMNS, row):
                if name in NUMERIC and v is not None and (isinstance(v, bool) or not isinstance(v, (int, float))):
                    raise ValueError(f"column {name} holds {type(v).__name__}, not a number, in the unit {row[1]}")
                if name in BOOLEAN and v is not None and not isinstance(v, bool):
                    raise ValueError(f"column {name} holds {type(v).__name__}, not true or false, in the unit {row[1]}")
            rows.append(row)
    finally:
        wb.close()
    return about, rows


def csv_bytes(rows):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(COLUMNS)
    for r in rows:
        w.writerow([text_of(v) for v in r])
    return buf.getvalue().encode("utf-8")


def gz_bytes(raw):
    out = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=out, compresslevel=9, mtime=0) as g:
        g.write(raw)
    return out.getvalue()


def write_atomic(path, data):
    """Write `data` to `path` through a temporary file; a file that already holds these bytes is not touched. True when it changed."""
    try:
        with open(path, "rb") as f:
            if f.read() == data:
                return False
    except FileNotFoundError:
        pass
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, path)
    return True


def download_day(path, given=None):
    """The day the workbook was downloaded: the name of the folder under raw/gem/ that holds it (never the clock), or the day given."""
    day = given or os.path.basename(os.path.dirname(os.path.abspath(path)))
    try:
        datetime.date.fromisoformat(day)
    except ValueError:
        raise ValueError("the workbook's folder is not named by the day it was downloaded (YYYY-MM-DD): give the day with --downloaded") from None
    return day


def build(path, downloaded=None, cache=CACHE):
    """Read the workbook and write the two files of the extract in `cache`. Writes nothing and raises ValueError when the About sheet or the
    header row is not what this reader expects. Returns the meta object."""
    about, rows = read_workbook(path)
    release, citation, file_date = check_about(about)
    with open(path, "rb") as f:
        sha = hashlib.sha256(f.read()).hexdigest()
    meta_doc = {"source": SOURCE_ID, "release": release, "file": os.path.basename(path), "file_date": file_date,
                "downloaded": download_day(path, downloaded), "sha256": sha, "citation": citation, "licence": LICENCE_SHORT,
                "licence_url": LICENCE_URL, "rows": len(rows), "columns": list(COLUMNS)}
    units = gz_bytes(csv_bytes(rows))
    meta_bytes = (json.dumps(meta_doc, indent=1, ensure_ascii=False) + "\n").encode("utf-8")
    os.makedirs(cache, exist_ok=True)
    a = write_atomic(os.path.join(cache, os.path.basename(UNITS_FILE)), units)
    b = write_atomic(os.path.join(cache, os.path.basename(META_FILE)), meta_bytes)
    meta_doc["_changed"] = bool(a or b)
    return meta_doc


# ---------------------------------------------------------------- the extract

def _number(text):
    try:
        return int(text)
    except ValueError:
        return float(text)


def load_units(path=UNITS_FILE):
    """The rows of the extract as dicts keyed by COLUMNS: numbers as numbers (an empty cell is None, Floating is True, False or None)."""
    out = []
    with gzip.open(path, "rt", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            u = {}
            for c in COLUMNS:
                v = r[c]
                if v == "":
                    u[c] = None
                elif c in NUMERIC:
                    u[c] = _number(v)
                elif c in BOOLEAN:
                    u[c] = v == "True"
                else:
                    u[c] = v
            out.append(u)
    return out


def meta(path=META_FILE):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def short_release(release):
    """"October 2026" -> "Oct 2026" (the form the tables of the pages print)."""
    month, year = release.split()
    return f"{month[:3]} {year}"


def atlas_countries(path=COUNTRIES_FILE):
    """{name: ISO3} of the atlas's list of countries."""
    with open(path, encoding="utf-8") as f:
        return {c["name"]: c["c"] for c in json.load(f)}


def country_table(units, kind, status, atlas=None):
    """The sums of `CapacityinMtpa` by country for the units of one kind of facility (`export`: liquefaction, `import`: regasification) and one status
    (`operating`, `construction`: GEM's words).

    Returns {"rows": [{"c": ISO3, "v": Mtpa to two decimals, "n": count}], "world": the sum of the rows, "missing": the unit rows of this kind and
    status that give no figure, "outside": [(name, Mtpa)] for the countries that are not in the atlas's list, "dated": [earliest, latest `LastUpdated`]
    of the units that make the rows (None when there is none), "no_row": the countries of the atlas with a unit that gives no figure and no row,
    "unsized": {ISO3: units with no figure}, "units": {ISO3: every unit of this kind and status}, "zero": [{"c": ISO3, "capacity": Capacity,
    "unit": CapacityUnits}] for the countries with no row, not in "no_row", that have a unit whose Mtpa is 0 although `Capacity` is above 0,
    "fid": {FIDStatus or "": {"n": units, "mtpa": sum}} of the units that make the rows, "pre_fid": [{"c", "terminal", "unit", "mtpa"}] of those
    marked Pre-FID}. The rows are in descending order of capacity. `n` is the number of units of that
    country with no figure (the key is absent when there is none): the sum of a country that has some is a floor. A unit whose capacity is 0 enters
    nothing (`zero` looks its country up without ever raising). The names are matched on the units the table uses only: a used unit whose country
    is not ALIAS, OUTSIDE or a name of the atlas raises ValueError with the name; a unit of another kind or status is never looked at."""
    if kind not in KINDS:
        raise ValueError(f"kind {kind!r}: export or import")
    atlas = atlas if atlas is not None else atlas_countries()

    def iso_of(u):
        name = u["Country/Area"]
        if name in OUTSIDE:
            return None
        iso = atlas.get(ALIAS.get(name, name)) if name else None
        if iso is None:
            raise ValueError(f"GEM country {name!r} (unit {u['UnitID']}, {u['TerminalName']}) is not in the atlas's list of countries and is in neither ALIAS nor OUTSIDE")
        return iso

    sums, none, outside, dates, missing = {}, {}, {}, [], []
    count, zeros, entered = {}, [], []
    for u in units:
        if u["FacilityType"] != kind or u["Status"] != status:
            continue
        mt = u["CapacityinMtpa"]
        name = u["Country/Area"]
        known = atlas.get(ALIAS.get(name, name)) if name and name not in OUTSIDE else None
        if known:
            count[known] = count.get(known, 0) + 1
        if mt is not None and mt <= 0:
            if mt == 0 and known and (u["Capacity"] or 0) > 0:
                zeros.append({"c": known, "capacity": u["Capacity"], "unit": u["CapacityUnits"]})
            continue
        iso = iso_of(u)
        if mt is None:
            missing.append(u)
            if iso:
                none[iso] = none.get(iso, 0) + 1
        elif iso is None:
            outside.setdefault(u["Country/Area"], []).append(mt)
        else:
            sums.setdefault(iso, []).append(mt)
            entered.append((iso, u))
            if u["LastUpdated"]:
                dates.append(u["LastUpdated"])
    rows = []
    for iso, vs in sums.items():
        v = round(math.fsum(vs), 2)
        if v > 0:
            rows.append({"c": iso, "v": v, **({"n": none[iso]} if iso in none else {})})
    rows.sort(key=lambda r: (-r["v"], r["c"]))
    have = {r["c"] for r in rows}
    counted = [(iso, u) for iso, u in entered if iso in have]
    fid = {}
    for _, u in counted:
        fid.setdefault(u["FIDStatus"] or "", []).append(u["CapacityinMtpa"])
    pre_fid = sorted(({"c": iso, "terminal": u["TerminalName"], "unit": u["UnitName"], "mtpa": u["CapacityinMtpa"]} for iso, u in counted if u["FIDStatus"] == "Pre-FID"),
                     key=lambda p: (p["c"], p["terminal"] or "", p["unit"] or ""))
    no_row = sorted(iso for iso in none if iso not in have)
    return {"rows": rows, "world": round(math.fsum(r["v"] for r in rows), 2), "missing": missing,
            "outside": sorted((n, round(math.fsum(vs), 2)) for n, vs in outside.items()), "dated": [min(dates), max(dates)] if dates else None,
            "no_row": no_row, "unsized": none, "units": count,
            "zero": sorted((z for z in zeros if z["c"] not in have and z["c"] not in no_row), key=lambda z: (z["c"], z["capacity"])),
            "fid": {k: {"n": len(v), "mtpa": round(math.fsum(v), 2)} for k, v in fid.items()}, "pre_fid": pre_fid}


def report(units=None):
    """The sums and counts the extract gives, as lines of text (for a person who runs the reader)."""
    units = units if units is not None else load_units()
    lines = []
    for kind, what in (("export", "liquefaction"), ("import", "regasification")):
        for status in ("operating", "construction"):
            t = country_table(units, kind, status)
            lines.append(f"{what} {status}: world {t['world']:.2f} Mtpa, {len(t['rows'])} countries, {len(t['missing'])} units without a figure, "
                         f"dated {t['dated'][0] if t['dated'] else '-'} to {t['dated'][1] if t['dated'] else '-'}, outside the atlas's list: {t['outside'] or 'none'}")
    return lines


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--from-file", metavar="PATH", help="the workbook (default: the newest raw/gem/*/GEM-GGIT-LNG-Terminals-*.xlsx)")
    ap.add_argument("--downloaded", metavar="YYYY-MM-DD", help="the day the workbook was downloaded, when its folder is not named by it")
    args = ap.parse_args(argv)
    path = args.from_file or newest_raw()
    if not path or not os.path.exists(path):
        print("no workbook: put GEM-GGIT-LNG-Terminals-*.xlsx in raw/gem/<day>/ or give --from-file PATH")
        return 1
    try:
        m = build(path, args.downloaded)
    except ValueError as e:
        print(f"refused, nothing written: {e}")
        return 1
    changed = m.pop("_changed")
    print(f"{'wrote' if changed else 'unchanged'}: {os.path.relpath(UNITS_FILE, ROOT)}, {os.path.relpath(META_FILE, ROOT)}")
    print(f"workbook {m['file']} (release {m['release']}, file of {m['file_date']}, downloaded {m['downloaded']}), {m['rows']} unit rows, {len(m['columns'])} columns, sha256 {m['sha256']}")
    units = load_units()
    for line in report(units):
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
