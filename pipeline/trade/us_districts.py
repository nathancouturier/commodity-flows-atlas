"""
United States exports by customs district and destination country: the vessel shipping weight of ten groups of the lane files, summed from the US Census
Bureau's export detail file (registry entry census-exports) into a small tracked cache. The cache is read by pipeline/freight/build_port_split.py, which
writes the file the lane pages and the country page show beside the gateway port. This module downloads nothing and the builders never read raw/.

    .venv/bin/python -I pipeline/trade/us_districts.py --read 2026-11-24                # reads raw/census/exdb2412/EXDB2412.ZIP
    .venv/bin/python -I pipeline/trade/us_districts.py --zip PATH --read YYYY-MM-DD     # another December file
    .venv/bin/python -I pipeline/trade/us_districts.py --read YYYY-MM-DD --accept       # also accepts a cache that lost more than a fifth of its rows

What it reads: the members EXP_DETL.txt (one record per Schedule B code, destination country and customs district; the year-to-date fields of the
December record are the calendar year), DISTRICT.txt and COUNTRY.txt of the zip, by streaming. No member is unpacked to disk. `--read` is the day the
file was taken, given by the person who runs the program, never the clock: two runs on the same file write the same bytes.

What it keeps: for the rows whose Schedule B code starts with a heading of SCHEDULE_B and whose vessel shipping weight (VES_WGT_YR, kilograms) is above zero,
the sum of that weight by group, Census country code and district, in tonnes with one decimal:
    pipeline/cache/us_district_exports.csv.gz    group,census_country,district,vessel_t (rows sorted; gzip with mtime 0)
    pipeline/cache/us_district_names.csv         code,name: the names of DISTRICT.txt in sentence case (sentence_case)
    pipeline/cache/us_district_exports_meta.json the file (name, sha256, bytes), the layout and the year, the day read, each group's headings and total in kt
It keeps no row of the file, no value in dollars, no count of cards and no container weight.

The weight is the vessel shipping weight only. The containerised vessel weight (CNT_WGT_YR) is a part of it, and is never added: adding it counts every
container cargo twice. Air weight is not read. A shipping weight is not a net tonne: the cache is for shares.

The layout is the Bureau's page https://www.census.gov/foreign-trade/reference/products/layouts/exdb.html as the file itself shows it. The member
DOCUMENTATION/EXP_DETL.STR of the zip lists the vessel value and the vessel weight in the other order, and the positions of the current files differ
from those of the December 2024 file: LAYOUTS has one entry for each year, and a file of a year without an entry stops the run with nothing written.
Every row is checked against the layout it is read with (check_row).

Guards (nothing is written, the exit status is 1, the message says why): a year with no entry in LAYOUTS; a row of another year or of another month than
December; a container weight above the vessel weight; a vessel value above the total value; a group of SCHEDULE_B with no row; a Census country code
with weight that COUNTRY.txt does not list; a district with weight that DISTRICT.txt does not list; fewer rows than 80% of the cache already in the tree
(unless --accept). Without the zip the program says so, exits 0 and leaves the cache as it is: the checks on GitHub run without raw/.

Registry: census-exports (use and access say what is kept). U.S. Census Bureau Public-Use Statement: own estimates from the data, with the Census Bureau
cited as the source of the original data.
"""
import argparse
import csv
import gzip
import hashlib
import io
import json
import os
import re
import sys
import zipfile
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
CACHE = os.path.join(ROOT, "pipeline", "cache")
EXPORTS_FILE = os.path.join(CACHE, "us_district_exports.csv.gz")
NAMES_FILE = os.path.join(CACHE, "us_district_names.csv")
META_FILE = os.path.join(CACHE, "us_district_exports_meta.json")
DEFAULT_ZIP = os.path.join(ROOT, "raw", "census", "exdb2412", "EXDB2412.ZIP")
EXPORTS_HEADER = ["group", "census_country", "district", "vessel_t"]
NAMES_HEADER = ["code", "name"]
ROWS_FLOOR = 0.8  # a new cache with fewer rows than this share of the one in the tree is refused unless --accept: a changed file, not a revision

# The positions (1-based, both ends included) of the fields of EXP_DETL.txt, by the year of the December file. A year with no entry is refused. The year, month,
# commodity, country and district fields are the head of the record; the others are the numeric fields read: the total value of the calendar year, the vessel
# value and weight of the calendar year and the containerised vessel weight (a part of the vessel weight, read only to check that it is).
# The order of the vessel fields is the file's own, not the one DOCUMENTATION/EXP_DETL.STR lists: the vessel value at 264-278 never exceeds the total value
# (it did not on one of 1,554,138 rows of the December 2024 file) and the vessel weight at 279-293 does on 32,756 of them.
LAYOUTS = {
    2024: {
        "commodity": (2, 11), "country": (12, 15), "district": (16, 17), "year": (18, 21), "month": (22, 23),
        "all_val_yr": (219, 233), "ves_val_yr": (264, 278), "ves_wgt_yr": (279, 293), "cnt_wgt_yr": (309, 323),
    },
}
# where the year is read to choose the layout: the head of the record, the same in every layout above
YEAR_AT = (18, 21)

# The one typed table of this module (an Atlas assumption, METHODOLOGY section 3): the group id of the lane files (data/freight/lanes/<group>.json) to the
# headings of Schedule B, the Census Bureau's own classification of its year, which a code of the file starts with. The lane groups are CEPII BACI's HS 1992
# six-digit codes (pipeline/trade/hs_map.py) and the file holds Schedule B of its year (HS 2022): soybeans 120100 became 120190 and others, refined products
# 271000 became several 2710xx codes, so a heading is matched by its first four or six digits and never by the whole code. Left out on purpose: crude oil, coal
# and LNG (each has its own source), the fertiliser groups (their headings are shared by several groups: a split would count a code twice) and every group this
# table does not name.
SCHEDULE_B = {
    "refined-products": ["2710"],
    "lpg": ["271112", "271113"],
    "corn": ["1005"],
    "soybeans": ["1201"],
    "wheat": ["1001"],
    "sorghum": ["1007"],
    "soymeal": ["2304"],
    "rice": ["1006"],
    "cotton": ["5201"],
    "ferrous-scrap": ["7204"],
}


class Stop(Exception):
    """A guard: nothing is written."""


def _span(line, layout, field):
    a, b = layout[field]
    return line[a - 1:b]


def parse_row(line, layout):
    """The fields of one record of EXP_DETL.txt that this module reads, as {commodity, country, district, year, month, all_val, ves_val, ves_wgt,
    cnt_wgt}; the numbers are integers (dollars, dollars, kilograms, kilograms). The air weight and every other field are not read."""
    need = max(b for _, b in layout.values())
    if len(line.rstrip("\r\n")) < need:
        raise Stop(f"a record is shorter than the layout ({len(line.rstrip(chr(13) + chr(10)))} characters, the layout reads to {need})")
    try:
        return {
            "commodity": _span(line, layout, "commodity"), "country": _span(line, layout, "country"), "district": _span(line, layout, "district"),
            "year": _span(line, layout, "year"), "month": _span(line, layout, "month"),
            "all_val": int(_span(line, layout, "all_val_yr")), "ves_val": int(_span(line, layout, "ves_val_yr")),
            "ves_wgt": int(_span(line, layout, "ves_wgt_yr")), "cnt_wgt": int(_span(line, layout, "cnt_wgt_yr")),
        }
    except ValueError as e:
        raise Stop(f"a numeric field of the layout is not a number in the record of {line[1:11]} district {line[15:17]}: {e}") from None


def check_row(row, year):
    """The assertions made on every record: it is the December record of `year` (its year-to-date fields are the calendar year), the containerised vessel
    weight is a part of the vessel weight, and the vessel value is a part of the total value (which is what shows that the two vessel fields are read in
    the order the file has them)."""
    where = f"commodity {row['commodity']}, district {row['district']}"
    if (row["year"], row["month"]) != (str(year), "12"):
        raise Stop(f"{where}: the record is of {row['year']}-{row['month']}, not of the December of {year}")
    if row["cnt_wgt"] > row["ves_wgt"]:
        raise Stop(f"{where}: the containerised vessel weight ({row['cnt_wgt']}) is above the vessel weight ({row['ves_wgt']}): the layout is wrong")
    if row["ves_val"] > row["all_val"]:
        raise Stop(f"{where}: the vessel value ({row['ves_val']}) is above the total value ({row['all_val']}): the layout is wrong")


def heading_index(table=SCHEDULE_B):
    """[(heading, group)] longest heading first. A heading that two groups share is an error of the table."""
    seen = {}
    for g, hs in table.items():
        for h in hs:
            if h in seen and seen[h] != g:
                raise ValueError(f"the heading {h} is in two groups: {seen[h]} and {g}")
            seen[h] = g
    return sorted(((h, g) for h, g in seen.items()), key=lambda x: (-len(x[0]), x[0]))


def group_of(code, index):
    """The group whose heading the Schedule B code starts with, or None. A code that two groups' headings start is an error of the table."""
    hit = {g for h, g in index if code.startswith(h)}
    if len(hit) > 1:
        raise ValueError(f"the code {code} starts a heading of two groups: {sorted(hit)}")
    return next(iter(hit), None)


def sentence_case(name):
    """The name of a district of DISTRICT.txt as the page writes it, by one rule: every word begins with a capital and goes on in lower case, the state
    that ends a name after a comma keeps its two capitals, and the initials of a dotted abbreviation keep theirs (NEW ORLEANS, LA is New Orleans, LA;
    COLUMBIA-SNAKE, OR is Columbia-Snake, OR; U.S. VIRGIN ISLANDS is U.S. Virgin Islands). Nothing is added: the page never invents a word the file lacks."""
    name = name.strip()
    state = re.search(r", ([A-Z]{2})$", name)
    head = name[:state.start()] if state else name

    def word(w):
        if re.fullmatch(r"(?:[A-Z]\.)+", w):
            return w
        return w.capitalize()

    out = "".join(p if re.fullmatch(r"[ /\-]+", p) else word(p) for p in re.split(r"([ /\-]+)", head))
    return f"{out}, {state.group(1)}" if state else out


def parse_districts(text):
    """{code: name} of DISTRICT.txt: a two-character code, a seven-character abbreviation, the name (fixed width, one record a line)."""
    out = {}
    for line in text.splitlines():
        if len(line.strip()) < 10:
            continue
        code, name = line[0:2], line[9:].strip()
        if code in out:
            raise Stop(f"DISTRICT.txt lists the code {code} twice")
        out[code] = name
    return out


def parse_countries(text):
    """The Census country codes of COUNTRY.txt (positions 1-4 of each record)."""
    return {line[0:4] for line in text.splitlines() if len(line.strip()) >= 5}


def read_rows(lines, layouts=LAYOUTS, table=SCHEDULE_B):
    """Reads the records of EXP_DETL.txt (an iterable of text lines). Returns ({(group, country, district): kilograms}, rows read, layout year). Every record is
    checked (check_row); a record of the table's headings with a vessel weight above zero is summed, vessel weight only."""
    index = heading_index(table)
    sums = defaultdict(int)
    n = 0
    layout = year = None
    for line in lines:
        if layout is None:
            y = line[YEAR_AT[0] - 1:YEAR_AT[1]]
            if not y.isdigit() or int(y) not in layouts:
                raise Stop(f"the file is of the year {y!r} and LAYOUTS has an entry for {sorted(layouts)} only: add the layout of that year, read from the file, first")
            year, layout = int(y), layouts[int(y)]
        row = parse_row(line, layout)
        check_row(row, year)
        n += 1
        if row["ves_wgt"] > 0:
            g = group_of(row["commodity"], index)
            if g is not None:
                sums[(g, row["country"], row["district"])] += row["ves_wgt"]
    if layout is None:
        raise Stop("EXP_DETL.txt has no record")
    return dict(sums), n, year


def tenths(kg):
    """Kilograms to tonnes in whole tenths of a tonne, half up (integer arithmetic: the same bytes on every machine)."""
    return (kg + 50) // 100


def tenths_text(t10):
    return f"{t10 // 10}.{t10 % 10}"


def cache_rows(sums):
    """[(group, country, district, tenths of a tonne)] sorted. A row that rounds to 0.0 t is left out: the cache holds no zero."""
    rows = [(g, c, d, tenths(kg)) for (g, c, d), kg in sums.items()]
    return sorted(r for r in rows if r[3] > 0)


def exports_text(rows):
    """The csv of the cache, as bytes (header, one line each, LF)."""
    out = io.StringIO(newline="")
    w = csv.writer(out, lineterminator="\n")
    w.writerow(EXPORTS_HEADER)
    for g, c, d, t10 in rows:
        w.writerow([g, c, d, tenths_text(t10)])
    return out.getvalue().encode("ascii")


def names_text(districts):
    out = io.StringIO(newline="")
    w = csv.writer(out, lineterminator="\n")
    w.writerow(NAMES_HEADER)
    for code in sorted(districts):
        w.writerow([code, sentence_case(districts[code])])
    return out.getvalue().encode("utf-8")


def gz_bytes(data):
    """Deterministic gzip: no name, mtime 0."""
    buf = io.BytesIO()
    with gzip.GzipFile(filename="", fileobj=buf, mode="wb", mtime=0, compresslevel=9) as z:
        z.write(data)
    return buf.getvalue()


def meta_doc(rows, file_name, sha256, size, layout_year, year, read, table=SCHEDULE_B):
    total = defaultdict(int)
    for g, _, _, t10 in rows:
        total[g] += t10
    groups = {g: {"headings": list(hs), "kt": round(total[g] / 10000, 1)} for g, hs in table.items()}
    return {"file": file_name, "sha256": sha256, "bytes": size, "layout": layout_year, "year": year, "read": read, "groups": groups}


def meta_text(meta):
    return json.dumps(meta, indent=1, sort_keys=True) + "\n"


def read_cache_rows(path=None):
    """[(group, country, district, tenths)] of the tracked cache, or None where it does not exist."""
    path = path or EXPORTS_FILE
    if not os.path.exists(path):
        return None
    with gzip.open(path, "rt", encoding="ascii", newline="") as f:
        r = csv.DictReader(f)
        if r.fieldnames != EXPORTS_HEADER:
            raise Stop(f"{os.path.basename(path)} has the columns {r.fieldnames}, not {EXPORTS_HEADER}")
        return [(x["group"], x["census_country"], x["district"], round(float(x["vessel_t"]) * 10)) for x in r]


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def extract(zpath, read, previous_rows=None, accept=False, table=SCHEDULE_B, layouts=LAYOUTS):
    """Reads the zip and returns (files, report): files = {path: bytes} to write, report = lines to print. Raises Stop before anything is written."""
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", read or ""):
        raise Stop("--read is the day the file was taken, YYYY-MM-DD")
    z = zipfile.ZipFile(zpath)
    names = set(z.namelist())
    for member in ("EXP_DETL.txt", "DISTRICT.txt", "COUNTRY.txt"):
        if member not in names:
            raise Stop(f"{os.path.basename(zpath)} has no member {member}")
    districts = parse_districts(z.read("DISTRICT.txt").decode("latin-1"))
    countries = parse_countries(z.read("COUNTRY.txt").decode("latin-1"))
    with z.open("EXP_DETL.txt") as fh:
        lines = (raw.decode("ascii") for raw in fh)
        sums, n_rows, year = read_rows(lines, layouts, table)
    rows = cache_rows(sums)
    for g in table:
        if not any(r[0] == g for r in rows):
            raise Stop(f"the group {g} (headings {', '.join(table[g])}) has no row with a vessel weight in the file")
    bad_c = sorted({c for _, c, _, _ in rows} - countries)
    if bad_c:
        raise Stop(f"Census country codes with weight that COUNTRY.txt does not list: {', '.join(bad_c)}")
    bad_d = sorted({d for _, _, d, _ in rows} - set(districts))
    if bad_d:
        raise Stop(f"districts with weight that DISTRICT.txt does not list: {', '.join(bad_d)}")
    if previous_rows is not None and not accept and len(rows) < ROWS_FLOOR * len(previous_rows):
        raise Stop(f"{len(rows)} rows against {len(previous_rows)} in the cache (under {ROWS_FLOOR:.0%}); run again with --accept if the change is real")
    meta = meta_doc(rows, os.path.basename(zpath), sha256_of(zpath), os.path.getsize(zpath), year, year, read, table)
    files = {EXPORTS_FILE: gz_bytes(exports_text(rows)), NAMES_FILE: names_text(districts), META_FILE: meta_text(meta).encode("utf-8")}
    report = [f"us_districts: {os.path.basename(zpath)}, the December {year} file ({n_rows:,} records read, every one checked), layout {year}",
              f"us_districts: {len(rows)} rows of the cache, {len({r[2] for r in rows})} districts, {len({r[1] for r in rows})} Census country codes"]
    for g in table:
        gr = [r for r in rows if r[0] == g]
        report.append(f"us_districts: {g:17s} {len(gr):5d} rows  {meta['groups'][g]['kt']:>10,.1f} kt of vessel shipping weight")
    report.extend(unplaced_report(rows))
    return files, report


def unplaced_report(rows):
    """Lines that name the Census country codes with weight that no ISO3 of the atlas's table matches, each with its weight in kt, largest first."""
    sys.path.insert(0, HERE)
    import census_countries  # noqa: E402
    table = {r["code"]: r for r in census_countries.read()}
    lost = defaultdict(int)
    for _, c, _, t10 in rows:
        if c not in table or not table[c]["iso3"]:
            lost[c] += t10
    if not lost:
        return ["us_districts: every Census country code with weight has an ISO3 in pipeline/cache/census_country_iso.csv"]
    out = ["us_districts: Census country codes with weight that no ISO3 of the atlas matches (code, name or note, kt):"]
    for c, t10 in sorted(lost.items(), key=lambda x: (-x[1], x[0])):
        label = table[c]["name"] if c in table else "not in the table"
        note = table[c]["note"] if c in table else ""
        out.append(f"us_districts:   {c} {label} ({note}) {t10 / 10000:,.1f} kt" if note else f"us_districts:   {c} {label} {t10 / 10000:,.1f} kt")
    return out


def write_files(files):
    """Writes the files together: each beside and moved into place after all are written."""
    tmp = []
    for path, data in files.items():
        with open(path + ".tmp", "wb") as f:
            f.write(data)
        tmp.append(path)
    for path in tmp:
        os.replace(path + ".tmp", path)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1].strip())
    ap.add_argument("--zip", default=DEFAULT_ZIP, help="the December EXDB zip (default: raw/census/exdb2412/EXDB2412.ZIP)")
    ap.add_argument("--read", help="the day the file was taken, YYYY-MM-DD (given, never the clock)")
    ap.add_argument("--accept", action="store_true", help="write although the cache loses more than a fifth of its rows")
    args = ap.parse_args(argv)
    if not os.path.exists(args.zip):
        print(f"us_districts: {os.path.relpath(args.zip, ROOT) if args.zip.startswith(ROOT) else args.zip} is not here; the cache stays as it is")
        return 0
    try:
        previous = read_cache_rows()
        files, report = extract(args.zip, args.read, previous, args.accept, SCHEDULE_B, LAYOUTS)
    except Stop as e:
        print(f"us_districts: {e}\nus_districts: nothing was written", file=sys.stderr)
        return 1
    write_files(files)
    print("\n".join(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
