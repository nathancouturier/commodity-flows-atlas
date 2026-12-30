"""
United States imports by customs port of unlading and country of origin: the vessel shipping weight of the lane groups, summed from the US Census Bureau's
port file of the imports (registry entry census-port-imports) into a small tracked cache. The cache is read by pipeline/freight/build_port_arrivals.py,
which writes the file that the lane builder chooses the port of arrival from. This module downloads nothing and the builders never read raw/.

    .venv/bin/python -I pipeline/trade/us_port_imports.py --read 2026-12-30                # reads raw/census/porths6mm2412/PORTHS6MM2412.ZIP
    .venv/bin/python -I pipeline/trade/us_port_imports.py --zip PATH --read YYYY-MM-DD     # another December file
    .venv/bin/python -I pipeline/trade/us_port_imports.py --read YYYY-MM-DD --accept       # also accepts a cache that lost more than a fifth of its rows

What it reads, by streaming: the one member of the zip (dporths6ir<yy><mm>.txt: one record per six-digit code, country of origin and port of unlading; the
year-to-date fields of the December record are the calendar year), and the Bureau's list of customs districts and ports (Schedule D, dist3.txt: --ports).
`--read` is the day the files were taken, given by the person who runs the program, never the clock: two runs on the same files write the same bytes.

What the Bureau says the record is. The file "presents district and port of unlading, 6-digit HTSUSA commodity code, country of origin, method of
transportation (air, vessel and containerized vessel), value, and shipping weight" (https://www.census.gov/foreign-trade/data/PORTHS6MM.html). The district
or port of unlading is "the district where merchandise is unloaded from the importing vessel or aircraft", and general imports are "the total physical
arrivals of merchandise from foreign countries" (https://www.census.gov/foreign-trade/reference/definitions/index.html). A port of Schedule D is a customs
port: an area that can hold several harbours (Ponce is the south coast of Puerto Rico). Puerto Rico "is a Customs district within the U.S. Customs territory,
and its trade with foreign countries is included in the U.S. export and import statistics" (https://www.census.gov/foreign-trade/guide/sec2.html). The Bureau
may leave out a shipping weight so as not to disclose one company's trade: a weight may be understated.

What it keeps: for the records whose code belongs to a lane group (codes_of) and whose vessel shipping weight (ves_swt_yr, kilograms) is above zero, the sum
of that weight by group, Census country code and port, in tonnes with one decimal:
    pipeline/cache/us_port_imports.csv.gz    group,census_country,port,vessel_t (rows sorted; gzip with mtime 0)
    pipeline/cache/us_port_names.csv         code,name: the names of Schedule D of the ports of the rows, in sentence case (port_name)
    pipeline/cache/us_port_imports_meta.json the two files (name, sha256, bytes), the layout and the year, the day read, each group's codes and total in kt
It keeps no record of the file, no value in dollars and no container weight. The container weight is a part of the vessel weight and is never added.

The layout is the Bureau's page https://www.census.gov/foreign-trade/reference/products/layouts/dporths6i.html, checked on every record (check_row).

Guards (nothing is written, the exit status is 1, the message says why): a year with no entry in LAYOUTS; a record of another year or of another month than
December; a container weight above the vessel weight; a vessel value above the total value; a group with no row; a country code that the atlas's table of
Census countries does not list; a port that Schedule D does not list; fewer rows than 80% of the cache already in the tree (unless --accept). Without the
zip the program says so, exits 0 and leaves the cache as it is: the checks on GitHub run without raw/.
"""
import argparse
import csv
import io
import json
import os
import re
import sys
import zipfile
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import census_countries  # noqa: E402
import hs_map  # noqa: E402
import monthly_codes  # noqa: E402
import us_districts as UD  # noqa: E402  (the reader of the exports: the same guards, the same writing)

ROOT = UD.ROOT
IMPORTS_FILE = os.path.join(UD.CACHE, "us_port_imports.csv.gz")
NAMES_FILE = os.path.join(UD.CACHE, "us_port_names.csv")
META_FILE = os.path.join(UD.CACHE, "us_port_imports_meta.json")
LANES = os.path.join(ROOT, "data", "freight", "lanes")
DEFAULT_ZIP = os.path.join(ROOT, "raw", "census", "porths6mm2412", "PORTHS6MM2412.ZIP")
DEFAULT_PORTS = os.path.join(ROOT, "raw", "census", "schedule_d", "dist3.txt")
IMPORTS_HEADER = ["group", "census_country", "port", "vessel_t"]

# The positions (1-based, both ends included) of the fields read, by the year of the December file, as the Bureau's layout page gives them. A year with no
# entry is refused: read the layout page and a record of the new file first.
LAYOUTS = {
    2024: {
        "commodity": (1, 6), "country": (7, 10), "port": (11, 14), "year": (15, 18), "month": (19, 20),
        "all_val_yr": (126, 140), "ves_val_yr": (171, 185), "ves_wgt_yr": (186, 200), "cnt_wgt_yr": (216, 230),
    },
}
YEAR_AT = (15, 18)  # where the year is read to choose the layout: the head of the record, the same in every layout above

# The codes of a lane group in the nomenclature of the file (HS 2022), where neither the codes of the yearly CEPII BACI (hs_map, HS 1992) nor the atlas's
# prefixes for the Bureau's monthly files (monthly_codes.census_prefixes) can be used as they stand.
CODES = {
    "steel": ["72"],  # the whole chapter, less the headings of hs_map.STEEL_EXCLUDE
    "sugar": ["1701"],  # 170111 of 1992 became 170112, 170113 and 170114: the heading holds sugar only
    "superphosphates": ["31031"],  # 310310 became 310311 and 310319
    "cobalt": ["260500", "810520"],  # 810510 became 810520 (unwrought cobalt, mattes and powders)
}


def codes_of(group):
    """The beginnings of the six-digit codes of a lane group in the file."""
    return list(CODES.get(group) or monthly_codes.census_prefixes(group))


def lane_groups(lanes_dir=LANES):
    """The groups that have a lane into the United States: the ones read. A new group is read by running the program again."""
    out = []
    for name in sorted(n for n in os.listdir(lanes_dir) if n.endswith(".json")):
        with open(os.path.join(lanes_dir, name), encoding="utf-8") as f:
            doc = json.load(f)
        if any(lane["d"] == "USA" for lane in doc["lanes"]):
            out.append(doc["group"])
    return out


def table(groups=None):
    """{group: [prefixes]} of the groups read."""
    return {g: codes_of(g) for g in (groups or lane_groups())}


def group_of(code, prefixes):
    """The group of a six-digit code, or None. A code that two groups claim is an error of the table."""
    hit = [g for g, ps in prefixes.items() if code.startswith(tuple(ps)) and not (g == "steel" and code.startswith(tuple(hs_map.STEEL_EXCLUDE)))]
    if len(hit) > 1:
        raise ValueError(f"the code {code} is in two groups: {sorted(hit)}")
    return hit[0] if hit else None


def parse_row(line, layout):
    """The fields of one record that this module reads; the numbers are integers (dollars and kilograms of the calendar year)."""
    need = max(b for _, b in layout.values())
    if len(line.rstrip("\r\n")) < need:
        raise UD.Stop(f"a record is shorter than the layout ({len(line.rstrip(chr(13) + chr(10)))} characters, the layout reads to {need})")
    row = {k: line[a - 1:b] for k, (a, b) in layout.items()}
    try:
        for k in ("all_val_yr", "ves_val_yr", "ves_wgt_yr", "cnt_wgt_yr"):
            row[k] = int(row[k])
    except ValueError as e:
        raise UD.Stop(f"a numeric field of the layout is not a number in the record of {row['commodity']} port {row['port']}: {e}") from None
    return row


def check_row(row, year):
    """The assertions made on every record: the December record of `year`, the container weight a part of the vessel weight, the vessel value a part of the
    total value (which shows that the fields are read where the file has them)."""
    where = f"commodity {row['commodity']}, port {row['port']}"
    if (row["year"], row["month"]) != (str(year), "12"):
        raise UD.Stop(f"{where}: the record is of {row['year']}-{row['month']}, not of the December of {year}")
    if row["cnt_wgt_yr"] > row["ves_wgt_yr"]:
        raise UD.Stop(f"{where}: the containerised vessel weight ({row['cnt_wgt_yr']}) is above the vessel weight ({row['ves_wgt_yr']}): the layout is wrong")
    if row["ves_val_yr"] > row["all_val_yr"]:
        raise UD.Stop(f"{where}: the vessel value ({row['ves_val_yr']}) is above the total value ({row['all_val_yr']}): the layout is wrong")


def read_rows(lines, prefixes, layouts=None):
    """Reads the records (an iterable of text lines). Returns ({(group, country, port): kilograms}, records read, year). Every record is checked."""
    layouts = LAYOUTS if layouts is None else layouts
    sums, of, n, layout, year = defaultdict(int), {}, 0, None, None
    for line in lines:
        if layout is None:
            y = line[YEAR_AT[0] - 1:YEAR_AT[1]]
            if not y.isdigit() or int(y) not in layouts:
                raise UD.Stop(f"the file is of the year {y!r} and LAYOUTS has an entry for {sorted(layouts)} only: add the layout of that year, read from the file, first")
            year, layout = int(y), layouts[int(y)]
        row = parse_row(line, layout)
        check_row(row, year)
        n += 1
        c = row["commodity"]
        if c not in of:
            of[c] = group_of(c, prefixes)
        if of[c] and row["ves_wgt_yr"] > 0:
            sums[(of[c], row["country"], row["port"])] += row["ves_wgt_yr"]
    if layout is None:
        raise UD.Stop("the file has no record")
    return dict(sums), n, year


def parse_ports(text):
    """{four-digit code: name} of Schedule D (dist3.txt): the rows whose second column is a code are ports, the others districts."""
    out = {}
    for r in csv.reader(line.strip() for line in text.splitlines()):
        if len(r) == 3 and re.fullmatch(r"\d{4}", r[1]):
            if r[1] in out:
                raise UD.Stop(f"Schedule D lists the port {r[1]} twice")
            out[r[1]] = r[2].strip()
    return out


def port_name(name):
    """The name of a port of Schedule D in sentence case (us_districts.sentence_case), with one comma and one space before the state."""
    return UD.sentence_case(re.sub(r"\s*[,.]\s*([A-Z]{2})$", r", \1", name.strip()))


def cache_bytes(rows):
    out = io.StringIO(newline="")
    w = csv.writer(out, lineterminator="\n")
    w.writerow(IMPORTS_HEADER)
    for g, c, p, t10 in rows:
        w.writerow([g, c, p, UD.tenths_text(t10)])
    return UD.gz_bytes(out.getvalue().encode("ascii"))


def names_bytes(names):
    out = io.StringIO(newline="")
    w = csv.writer(out, lineterminator="\n")
    w.writerow(UD.NAMES_HEADER)
    for code in sorted(names):
        w.writerow([code, port_name(names[code])])
    return out.getvalue().encode("utf-8")


def read_cache_rows(path=None):
    """[(group, country, port, tenths of a tonne)] of the tracked cache, or None where it does not exist."""
    path = path or IMPORTS_FILE
    if not os.path.exists(path):
        return None
    import gzip
    with gzip.open(path, "rt", encoding="ascii", newline="") as f:
        r = csv.DictReader(f)
        if r.fieldnames != IMPORTS_HEADER:
            raise UD.Stop(f"{os.path.basename(path)} has the columns {r.fieldnames}, not {IMPORTS_HEADER}")
        return [(x["group"], x["census_country"], x["port"], round(float(x["vessel_t"]) * 10)) for x in r]


def extract(zpath, ports_path, read, previous_rows=None, accept=False, prefixes=None, layouts=None):
    """Reads the two files and returns (files, report): files = {path: bytes} to write, report = lines to print. Raises Stop before anything is written."""
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", read or ""):
        raise UD.Stop("--read is the day the files were taken, YYYY-MM-DD")
    prefixes = prefixes or table()
    with open(ports_path, encoding="latin-1") as f:
        ports = parse_ports(f.read())
    countries = {r["code"] for r in census_countries.read()}
    with zipfile.ZipFile(zpath) as z:
        members = [n for n in z.namelist() if re.fullmatch(r"dporths6i\w*\.txt", n, re.I)]
        if len(members) != 1:
            raise UD.Stop(f"{os.path.basename(zpath)} has {len(members)} members named like dporths6i<yy><mm>.txt, not one")
        with z.open(members[0]) as fh:
            sums, n_rows, year = read_rows((raw.decode("ascii") for raw in fh), prefixes, layouts)
    rows = UD.cache_rows(sums)
    for g in prefixes:
        if not any(r[0] == g for r in rows):
            raise UD.Stop(f"the group {g} (codes {', '.join(prefixes[g])}) has no row with a vessel weight in the file")
    bad = sorted({c for _, c, _, _ in rows} - countries)
    if bad:
        raise UD.Stop(f"Census country codes with weight that pipeline/cache/census_country_iso.csv does not list: {', '.join(bad)}")
    used = {p for _, _, p, _ in rows}
    if used - set(ports):
        raise UD.Stop(f"ports with weight that Schedule D does not list: {', '.join(sorted(used - set(ports)))}")
    if previous_rows is not None and not accept and len(rows) < UD.ROWS_FLOOR * len(previous_rows):
        raise UD.Stop(f"{len(rows)} rows against {len(previous_rows)} in the cache (under {UD.ROWS_FLOOR:.0%}); run again with --accept if the change is real")
    total = defaultdict(int)
    for g, _, _, t10 in rows:
        total[g] += t10
    meta = {
        "file": os.path.basename(zpath), "sha256": UD.sha256_of(zpath), "bytes": os.path.getsize(zpath), "layout": year, "year": year, "read": read,
        "ports": {"file": os.path.basename(ports_path), "sha256": UD.sha256_of(ports_path), "bytes": os.path.getsize(ports_path)},
        "groups": {g: {"codes": list(ps), "kt": round(total[g] / 10000, 1)} for g, ps in prefixes.items()},
    }
    files = {IMPORTS_FILE: cache_bytes(rows), NAMES_FILE: names_bytes({p: ports[p] for p in used}), META_FILE: UD.meta_text(meta).encode("utf-8")}
    report = [f"us_port_imports: {os.path.basename(zpath)}, the December {year} file ({n_rows:,} records read, every one checked)",
              f"us_port_imports: {len(rows)} rows of the cache, {len(used)} ports, {len({r[1] for r in rows})} Census country codes"]
    report += [f"us_port_imports: {g:27s} {sum(1 for r in rows if r[0] == g):5d} rows  {meta['groups'][g]['kt']:>10,.1f} kt of vessel shipping weight" for g in prefixes]
    return files, report


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1].strip())
    ap.add_argument("--zip", default=DEFAULT_ZIP, help="the December port file of the imports (default: raw/census/porths6mm2412/PORTHS6MM2412.ZIP)")
    ap.add_argument("--ports", default=DEFAULT_PORTS, help="the Bureau's list of districts and ports (default: raw/census/schedule_d/dist3.txt)")
    ap.add_argument("--read", help="the day the files were taken, YYYY-MM-DD (given, never the clock)")
    ap.add_argument("--accept", action="store_true", help="write although the cache loses more than a fifth of its rows")
    args = ap.parse_args(argv)
    for path in (args.zip, args.ports):
        if not os.path.exists(path):
            print(f"us_port_imports: {os.path.relpath(path, ROOT) if path.startswith(ROOT) else path} is not here; the cache stays as it is")
            return 0
    try:
        files, report = extract(args.zip, args.ports, args.read, read_cache_rows(), args.accept)
    except UD.Stop as e:
        print(f"us_port_imports: {e}\nus_port_imports: nothing was written", file=sys.stderr)
        return 1
    UD.write_files(files)
    print("\n".join(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
