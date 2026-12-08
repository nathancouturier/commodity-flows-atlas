"""
Where United States crude oil leaves, by customs district: the quantity of the exports of crude petroleum (HS 2709) of calendar 2024 in each district of
the U.S. Census Bureau's export detail file (METHODOLOGY.md section 10, "United States crude, by customs district").

    python pipeline/trade/us_crude_districts.py        # read raw/ and write pipeline/cache/us_crude_districts.json
    import us_crude_districts; us_crude_districts.load()   # -> the cache, or None while it is missing or unreadable (no raw/ needed)

What it reads (nothing is requested, nothing is written under raw/):
  * raw/census/exdb2412/extracted/EXP_DETL.txt, the export detail file of the December 2024 release (EXDB2412.ZIP, registry entry census-exports): one
    fixed-width record per Schedule B code, country, customs district and month; the year-to-date fields of a December record hold the calendar year.
    The positions are read from the layout file that comes with it (DOCUMENTATION__EXP_DETL.STR), never typed here: a layout without the field QTY1_YR
    (the quantity in the unit of the code) is refused.
  * DISTRICT.txt, a member of raw/census/exdb2412/EXDB2412.ZIP, streamed from the archive: the name of each district code.
  * CONCORD.txt, a member of the same archive: the unit of quantity 1 of the codes that start with 2709 must be the barrel, else nothing is written.

What it keeps: the December records of the codes that start with 2709 (a month other than December holds a part of the year and is never added), the
quantity QTY1_YR summed by district, every district with a positive quantity, the largest first, and the total. No value in dollars and no shipping
weight is read or kept: the Bureau's file is used for the quantity only, and the site prints shares of it, an estimate of its own made from the data under the
Bureau's Public-Use Statement (registry entry census-exports). A district is the unit of the file, not a port.
The sum counts every record of the codes, whether the file marks it as a domestic export or as the export of foreign goods.
"""
import io
import json
import os
import re
import sys
import zipfile
from collections import defaultdict

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
CACHE_FILE = os.path.join(ROOT, "pipeline", "cache", "us_crude_districts.json")
RAW_DIR = os.path.join(ROOT, "raw", "census", "exdb2412")
DETAIL = os.path.join(RAW_DIR, "extracted", "EXP_DETL.txt")
LAYOUT = os.path.join(RAW_DIR, "extracted", "DOCUMENTATION__EXP_DETL.STR")
ARCHIVE = os.path.join(RAW_DIR, "EXDB2412.ZIP")
HS = "2709"  # crude petroleum: the Schedule B codes that start with these four digits
DECEMBER = "12"
UNIT = "BBL"  # the unit of quantity 1 of these codes in CONCORD.txt (positions 211 to 213)
READ = "2026-12-02"  # the day the file was read
NEEDED = ("COMMODITY", "DISTRICT", "YEAR", "MONTH", "QTY1_YR")


def read_layout(lines):
    """{field: (start, end)} (0-based, end excluded) of the lines of a layout file ("NAME  C 10  0N", "ALL_VAL_MON 15  0N": the width is the number before
    the decimals). Refuses a layout that lacks a field the reader needs, or that has a line it cannot read."""
    out, pos = {}, 0
    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        m = re.fullmatch(r"(\S+)\s+(?:[CN]\s+)?(\d+)\s+\d+N?", line)
        if not m:
            raise ValueError(f"layout line not understood: {line!r}")
        width = int(m.group(2))
        out[m.group(1)] = (pos, pos + width)
        pos += width
    missing = [k for k in NEEDED if k not in out]
    if missing:
        raise ValueError(f"the layout has no field {', '.join(missing)}")
    return out


def district_names(lines):
    """{code: name} from the lines of DISTRICT.txt (code in positions 1 and 2, a seven-letter abbreviation, then the name)."""
    return {line[0:2]: line[9:59].strip() for line in lines if len(line.strip()) > 9}


def check_unit(lines):
    """The unit of quantity 1 of every code of CONCORD.txt that starts with 2709: the barrel, or a ValueError (a quantity in another unit is not barrels)."""
    units = {line[210:213].strip() for line in lines if line.startswith(HS)}
    if units != {UNIT}:
        raise ValueError(f"the unit of quantity 1 of the codes {HS}... is {sorted(units)}, not {UNIT}")
    return UNIT


def sum_by_district(lines, layout):
    """({district code: barrels}, {years}) of the December records of the codes that start with 2709: QTY1_YR summed by district."""
    sl = {k: slice(*layout[k]) for k in NEEDED}
    by, years = defaultdict(int), set()
    for line in lines:
        if not line[sl["COMMODITY"]].startswith(HS) or line[sl["MONTH"]] != DECEMBER:
            continue
        years.add(line[sl["YEAR"]])
        by[line[sl["DISTRICT"]]] += int(line[sl["QTY1_YR"]])
    return dict(by), years


def build_doc(by, years, names, src):
    """The cache document from the sums. One calendar year only: the year-to-date fields of the December records of two years would add two years."""
    if len(years) != 1:
        raise ValueError(f"the December records are of {sorted(years)}: one year is expected")
    rows = [{"d": d, "name": names.get(d, d), "v": v} for d, v in by.items() if v > 0]
    rows.sort(key=lambda r: (-r["v"], r["d"]))
    return {"s": "census-exports", "hs": HS, "src": src, "y": int(next(iter(years))), "u": "barrels", "read": READ,
            "total": sum(r["v"] for r in rows), "rows": rows}


def build(write=True):
    with open(LAYOUT, encoding="ascii") as f:
        layout = read_layout(f)
    with zipfile.ZipFile(ARCHIVE) as z:
        names = district_names(io.TextIOWrapper(z.open("DISTRICT.txt"), encoding="latin-1"))
        check_unit(io.TextIOWrapper(z.open("CONCORD.txt"), encoding="latin-1"))
    with open(DETAIL, encoding="ascii") as f:
        by, years = sum_by_district(f, layout)
    doc = build_doc(by, years, names, os.path.basename(ARCHIVE))
    if write:
        with open(CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(doc, f, indent=1, ensure_ascii=False)
            f.write("\n")
    return doc


def load(path=CACHE_FILE):
    """The cache, or None while it is missing, unreadable or without rows (the note that uses it is then left out)."""
    try:
        with open(path, encoding="utf-8") as f:
            doc = json.load(f)
    except (OSError, ValueError):
        return None
    return doc if isinstance(doc, dict) and doc.get("rows") and doc.get("total") else None


def sentence_case(name):
    """"HOUSTON-GALVESTON, TX" -> "Houston-Galveston, TX": the district's name as the file gives it, the state code kept in capitals."""
    place, sep, state = name.partition(", ")
    words = re.sub(r"[A-Za-z]+", lambda m: m.group(0).capitalize(), place)
    return words + sep + state


if __name__ == "__main__":
    d = build()
    print(f"{len(d['rows'])} districts, total {d['total']:,} barrels ({d['y']}), written to {os.path.relpath(CACHE_FILE, ROOT)}")
    for r in d["rows"][:5]:
        print(f"  {r['d']} {r['name']}: {r['v']:,} ({r['v'] / d['total']:.1%})")
    sys.exit(0)
