"""
The four pace files of the grain pages (data/commodities/pace/<page>.json), built from the three caches of fgis.py and nothing else.

    .venv/bin/python -I pipeline/season/pace.py [--cache-dir <folder>] [--out-dir <folder>]

For each page: the weekly inspections for export of its grain, in thousand tonnes, one array of weeks per marketing year, and the share of each calendar
month in the year's inspections. A file is written only when its content differs (a second run moves no byte). The module reads no raw file, makes no
request and reads no clock.

The weeks. A week ends on a Thursday. Week i of a marketing year ends on `first` + 7 (i - 1) days, `first` being the first Thursday on or after the
marketing year's first day (1 June for wheat, 1 September for the other grains of the table). The first week holds seven days of the year or fewer (fewer
unless the year's first day is a Friday), and so does the last week of the previous year: when the first day is not a Friday, the files split that week
between two marketing years by the date of the certificate. Every array runs from
`first` to `through`, the latest Thursday of the latest file (all grains, kept in the meta file when the file was read), or, for a year that has ended,
to its own last Thursday (the first Thursday on or after the year's last day). A week of the file in which the grain has no row is 0: it is a week with
no inspection of that grain, not a gap. Nothing is stored after `through`. One Thursday can live in two calendar-year files: the cache holds the sums per
file and the weeks are summed over them.
"""
import argparse
import datetime
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import fgis  # noqa: E402

OUT_DIR = os.path.join(ROOT, "data", "commodities", "pace")
SOURCE_ID = "usda-fgis"   # the registry id (data/sources.json)
# The one table of the pages: (page id and file name, the grain of the files, the month in which its marketing year begins; the day is the 1st).
PAGES = (
    ("wheat", "WHEAT", 6),
    ("corn", "CORN", 9),
    ("soybeans", "SOYBEANS", 9),
    ("sorghum", "SORGHUM", 9),
)
THURSDAY = 3   # datetime.date.weekday() of a Thursday
YEARS_FOR_MONTHS = 5   # the months strip is the mean of the five latest complete calendar years (the atlas's choice)
DP = 1   # decimals of a weekly value in thousand tonnes

NOTE = ("Inspections for export certified in the week ending on the Thursday, in thousand tonnes, summed by the atlas over every certificate of the "
        "files of the Federal Grain Inspection Service: all carriers (ship, rail, truck, barge, container, other: the codes 1 to 8 of the listing page) "
        "and all service types of the file; the service types (IW, I, PS) and the shipment types (BU, SA) are not defined on the pages read. They are "
        "counts of inspections, not sales and not customs exports. The weeks end on Thursday; the first week of a marketing year holds seven days or fewer "
        "of it (fewer unless its first day is a Friday) and so does the last week of the year before; when the first day is not a Friday, the files split "
        "that week between two marketing years by the date of the certificate. A week in which the file has no certificate of the grain is 0. Each series runs to the latest Thursday of the latest file "
        "(`through`, all grains), or to the last Thursday of a marketing year that has ended.")
MONTHS_NOTE = ("Share of each calendar month in the year's inspections, in per cent, derived by the atlas from the dates of the certificates: the mean of "
               "the shares of the {n} latest complete calendar years of the monthly sums ({first} to {last}), rounded to one decimal so that the twelve "
               "values sum to 100. It describes when certificates were dated, not a crop calendar or a loading season.")


def thursday_on_or_after(day):
    return day + datetime.timedelta(days=(THURSDAY - day.weekday()) % 7)


def marketing_year_first(k, start_month):
    """The first Thursday on or after the first day of the marketing year whose code in the files is ``k`` ("2627" is 2026/27)."""
    return thursday_on_or_after(datetime.date(2000 + int(k[:2]), start_month, 1))


def marketing_year_last(k, start_month):
    """The last Thursday of the marketing year: the first Thursday on or after its last day (the day before the next year's first day)."""
    return thursday_on_or_after(datetime.date(2001 + int(k[:2]), start_month, 1) - datetime.timedelta(days=1))


def label(k):
    return f"20{k[:2]}/{k[2:]}"


def grain_through(thursdays, through):
    """The latest Thursday of a grain's series in a marketing year: the file's ``through``, whatever the grain (``thursdays`` are the weeks in which
    the grain has a row: a grain with no row in the latest week still has that week, at 0)."""
    return through


def fill_week(by_week, key, thursday):
    """The tonnes of a week: the cache's sum, or 0 for a week in which the grain has no row."""
    return by_week.get((key, thursday), 0)


def weeks_between(first, last):
    n = (last - first).days // 7
    return [first + datetime.timedelta(days=7 * i) for i in range(n + 1)]


def weekly_by_grain(cache, grain):
    """{(marketing year, Thursday): tonnes} of one grain, summed over the calendar-year files of the cache."""
    out = {}
    for _cy, k, g, thursday, mt in cache.weekly:
        if g == grain:
            out[(k, thursday)] = out.get((k, thursday), 0) + mt
    return out


def one_decimal_shares(values):
    """The shares in per cent of ``values`` (tonnes), to one decimal, by the largest-remainder rule so that they sum to 100.0."""
    total = sum(values)
    exact = [1000.0 * v / total for v in values]
    tenths = [int(x) for x in exact]
    order = sorted(range(len(values)), key=lambda i: (exact[i] - tenths[i], -i), reverse=True)
    for i in order[:1000 - sum(tenths)]:
        tenths[i] += 1
    return [t / 10 for t in tenths]


def complete_years(cache, through_year):
    """The calendar years of the monthly cache that are complete: all twelve months have a row (of any of the cache's grains) and the year is before
    the year of `through`."""
    seen = {}
    for year, month, _g, _mt in cache.monthly:
        seen.setdefault(year, set()).add(month)
    return sorted(y for y, months in seen.items() if len(months) == 12 and y < through_year)


def months_block(cache, grain, through):
    """{"from", "to", "v", "n"}: the mean share of each calendar month over the five latest complete years of the monthly cache, or None when no
    year is complete."""
    years = complete_years(cache, int(through[:4]))[-YEARS_FOR_MONTHS:]
    totals = {(y, m): 0 for y in years for m in range(1, 13)}
    for year, month, g, mt in cache.monthly:
        if g == grain and (year, month) in totals:
            totals[(year, month)] += mt
    used = [y for y in years if sum(totals[(y, m)] for m in range(1, 13)) > 0]
    if not used:
        return None
    mean = [sum(totals[(y, m)] / sum(totals[(y, mm)] for mm in range(1, 13)) for y in used) / len(used) for m in range(1, 13)]
    return {"from": used[0], "to": used[-1], "v": one_decimal_shares(mean),
            "n": MONTHS_NOTE.format(n=len(used), first=used[0], last=used[-1])}


def build_page(cache, page, grain, start_month):
    """The pace file of one page, from the cache alone."""
    meta = cache.meta
    through = datetime.date.fromisoformat(meta["through"])
    if through.weekday() != THURSDAY:
        raise fgis.SeasonError(f"`through` {meta['through']} is not a Thursday")
    earliest = min((r[0] for r in cache.weekly), default=None)
    by_week = weekly_by_grain(cache, grain)
    keys = sorted({k for (k, _t) in by_week})
    years = []
    for k in keys:
        if datetime.date(2000 + int(k[:2]), start_month, 1) < datetime.date(earliest, 1, 1):
            continue   # the first months of this year are not in the cache
        first, last = marketing_year_first(k, start_month), marketing_year_last(k, start_month)
        if first > through:
            continue
        seen = sorted(t for (kk, t) in by_week if kk == k)
        for t in seen:
            d = datetime.date.fromisoformat(t)
            if not (first <= d <= last and (d - first).days % 7 == 0):
                raise fgis.SeasonError(f"{grain} {label(k)}: the week {t} of the cache is not a week of the marketing year")
        end = min(last, grain_through(seen, through))
        grid = weeks_between(first, end)
        w = [round(fill_week(by_week, k, d.isoformat()) / 1000, DP) for d in grid]
        years.append({"y": label(k), "k": k, "first": first.isoformat(), "w": w, "done": through >= last})
    doc = {"id": page, "s": SOURCE_ID, "grain": grain, "u": "kt", "dp": DP, "through": meta["through"], "read": meta["read"],
           "listed": meta["listed"][str(fgis.latest_year(meta))], "my": years}
    months = months_block(cache, grain, meta["through"])
    if months:
        doc["months"] = months
    doc["n"] = NOTE
    return doc


def build(cache):
    """{page id: the document of its pace file}."""
    return {page: build_page(cache, page, grain, month) for page, grain, month in PAGES}


def text_of(doc):
    return json.dumps(doc, separators=(",", ":"), ensure_ascii=False) + "\n"


def write(docs, out_dir=OUT_DIR):
    """Write each file only when its text differs from the file's. Returns the names written."""
    os.makedirs(out_dir, exist_ok=True)
    written = []
    for page, doc in docs.items():
        path = os.path.join(out_dir, page + ".json")
        text = text_of(doc)
        if os.path.exists(path):
            with open(path, encoding="utf-8", newline="") as fh:
                if fh.read() == text:
                    continue
        with open(path, "w", encoding="utf-8", newline="") as fh:
            fh.write(text)
        written.append(page + ".json")
    return written


def year_total(cache, grain, k):
    """The tonnes inspected of one grain in one marketing year, summed over the calendar-year files of the cache (the figure of the report)."""
    return sum(mt for _cy, kk, g, _t, mt in cache.weekly if g == grain and kk == k)


def main(argv=None):
    p = argparse.ArgumentParser(description="Build the pace files of the grain pages from the caches of fgis.py")
    p.add_argument("--cache-dir", default=fgis.CACHE_DIR)
    p.add_argument("--out-dir", default=OUT_DIR)
    args = p.parse_args(argv)
    try:
        cache = fgis.load_cache(args.cache_dir)
        if not cache.weekly or not cache.meta.get("through"):
            raise fgis.SeasonError("the caches are empty: run fgis.py --first-load first")
        written = write(build(cache), args.out_dir)
    except fgis.SeasonError as e:
        print("refused: " + str(e), file=sys.stderr)
        return 1
    print("pace files written: " + (", ".join(written) if written else "none (no byte moved)"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
