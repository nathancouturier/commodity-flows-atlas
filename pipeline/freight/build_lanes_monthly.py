"""
The monthly series of the lanes: one small file for each group of the monthly cache, written to data/freight/lanes-monthly/.

    .venv/bin/python -I pipeline/freight/build_lanes_monthly.py            # write data/freight/lanes-monthly/*.json and pipeline/cache/monthly_trade_checks.json
    .venv/bin/python -I pipeline/freight/build_lanes_monthly.py --check    # rebuild into a temporary folder and compare with the tracked files (exit 1 on a difference)
    .venv/bin/python -I pipeline/freight/build_lanes_monthly.py --root DIR --out DIR --checks FILE   # for the tests

It reads only tracked files and never the network: the cache of the monthly reading (pipeline/cache/monthly_comext.csv.gz and
_meta.json, written by pipeline/trade/fetch_comext.py), the lane files (data/freight/lanes/<group>.json), the pairs files
(data/freight/pairs/<group>.json), the extract of CEPII BACI (pipeline/cache/baci_flows.csv.gz) and the country list. Nothing under raw/.
The extract is what pipeline/trade/extract_baci.py writes: all modes of transport, before the cleaning rules, and only the pairs of a group and a year
with at least 1,000 tonnes or USD 1 million (the pairs that reach neither are left out; baci_group_totals.csv has the totals before that cut). It
is called "the atlas's extract" wherever a page or a document names it.

A group file (data/freight/lanes-monthly/<group>.json) holds the declarations of the importers, as the reporters made them, by country of
origin and month, in thousand tonnes (net mass, all modes of transport), beside the yearly CEPII BACI flow and never added to it:

    {"group", "label", "u": "kt", "unit", "dec", "from", "base", "to", "reporters": [...], "series": [...]}

  * `from` is the first month of the cache's window (a constant of the reader, never derived from the base year); `v[i]` of a series is
    the month `from` + i. `base` is the lane file's year: the only field that follows CEPII BACI when it moves.
  * `u` is kt; `unit` is the lane file's unit (Mt or kt: the unit the pages print); `dec` is the number of decimals kept: 3 for every group, thousand
    tonnes to the tonne (the sources give a quantity to the kilogram, or Comext's hundreds of kilograms to two decimals, so nothing is lost; a converted volume
    is an estimate and its stored value follows the same rule).
  * `null` in `v` is "no figure" (the month is absent from the answer: no trade, or a flow Eurostat keeps confidential; or the answer holds a
    record with no net mass, a value of zero: some reporters give the record and no quantity; or, for a converted volume, no density for the month), never zero.
    Trailing months with no figure are cut, so a series can be shorter than the window of its reporter. A reporter's `to` is the latest month it reported:
    for Eurostat the latest month with any record of the reporter in the cache (a record with no quantity counts, whatever the code), not later than the
    latest month of the group's codes in the cache's meta and not earlier than the reporter's last figure; for the Census Bureau the latest month whose file of the flow
    was read; for India the latest month the reading holds for the group. The `to` of the file is the latest of its reporters'.
  * a lane series {r: the importer, f: M, p: the origin} exists for a lane (main or history) whose origin is outside the EU and whose
    destination is a member state; a bloc series {r: EU27, ...} for the origins whose total over the whole window of the cache, all the codes of the
    group together, reaches BLOC_MIN_KT (an Atlas assumption), at most twelve of them, the ones with the largest total over the twelve months that end
    with the bloc's `to` (used by the commodity page only). A smaller origin is in the cache and counts in every sum and in the comparison with the
    yearly flows; it is not listed. A series with fewer than 3 months with a figure is not written.
  * a reporter's `codes` are the HS codes it was asked for, `upd` the dataset's own `updated` date and `read` the date the cache was read
    (the oldest of its codes: a page never says it was read later than every code was); both come from the cache's meta, never from today.
  * `cover` (on the bloc): the share of the group's tonnes of the base year in the pairs file whose importer is a member state and whose
    exporter is outside the EU, and the group's total in `unit`. An Atlas calculation on tracked files.
  * `x` and `xk` (on a series, both or neither): the base-year sum the reporter declared for the pair, divided by the extract's figure of the same pair
    (two decimals), and that figure in thousand tonnes (one decimal), written where the ratio lies outside the band below and the pair is tested (the larger
    of its two sides is at least PAIR_KT). An Atlas calculation.
  * `e12` and `eb` (on a series of India, optional): the share (three decimals, written from 0.005) of the mass of the twelve months that end with the reporter's
    `to`, and of the base year, whose net weight UN Comtrade estimated.
  * `foreign` (on the reporter of the United States' exports, optional): {"b", "d"}, both in thousand tonnes (`dec` decimals), the exports of goods of foreign origin
    of the group in the base year (`b`) and its domestic exports in the base year (`d`), each to all destinations: the Bureau's own totals, so `d` adds every
    country code of the cache, the ones the atlas names and the ones it does not. The series are the domestic exports only; the field says what they leave out. It is
    written only when `b` is at least FOREIGN_SHARE of `b` + `d`, and never when the meta of the file of December of the base year has no `year_foreign` (or, for a
    volume group, `year_foreign_volume`) for the group. For a volume group both are converted with the factor that the base-year figures of the reporter use (so
    they are estimates, as the reporter's `est` says); a group converted with the density of vessel rows has the field only when it has one code, because the meta
    holds one quantity of foreign exports for the whole group, and the run says so when it leaves the field out for that reason.

The groups built are the output of a rule (monthly_codes.scope: at least MIN_LANES main lanes into a member state from outside the EU, codes that
can be written down) restricted to the groups whose every code is in the cache with a value in the base year; the others are listed, with the
reason, in the comparison file.

pipeline/cache/monthly_trade_checks.json is written beside them: for each (group, reporter asked for, flow), the base-year sum as the reporter
declared it (only when each of the twelve months has a figure), the extract's sum of the same side (exporter outside the EU, importer the reporter or, for the
bloc, any member state), their ratio, and the pairs that are tested. One rule serves the three sources (pair_rows): a pair is tested when the larger of its two
sides, the sum the reporter declared and the extract's figure, is at least PAIR_KT; a pair with nothing in the extract has no ratio and the note "not in the atlas's
extract"; a pair whose extract figure is under PAIR_KT is tested and marked ``draws_band: false``. The extract reads Taiwan under the code CEPII BACI gives it
through clean.CODE_FIX, the atlas's one mapping. From the ratios of the pairs that have an extract figure of at least PAIR_KT it derives the quantiles and the
band [lo, hi] (the 10th and the 90th percentile), and lists the groups and the pairs outside it. The Census Bureau's two flows have one band: the pairs of both are
its basis. The band is a regression detector, not a test against CEPII BACI: it is derived from the very data it is
then used on, so that it can only flag a change of the data (a code, a unit, a month read wrong). It is derived again at each build, and a reading of
Eurostat or of the Census Bureau that revises the base year can move a group across its limit; the build then goes on. A group outside the band, or
without a ratio, carries the reason of its row in monthly_codes.EXCEPTIONS (``named`` true) when it has one, and otherwise the general statement
(monthly_codes.general_reason: the side of the band, no cause claimed; ``named`` false). The groups that carry the general statement are printed
at the end of the run, so that a person who rebuilds after a change sees at once which groups are newly outside.

A volume group of the United States' exports (crude oil in barrels, LNG and LPG in cubic metres: monthly_codes.VOLUME_GROUPS) is read from the cache in
the file's own unit and converted here, never in the cache: crude oil at the barrels per tonne of pipeline/cache/eia_barrels_per_tonne.json (the file
the commodity pages read), LNG and LPG at the density of the Bureau's own vessel rows of the period the figure is for (the base year of LPG at the
density of pipeline/cache/us_lpg_volumes.json). The density of one period is never applied to another: a month (or the base year) for which a code of
the group has no density has no figure for the group, and is counted in the comparison file. A converted series carries `conv` ("bbl" or "m3") and its
reporter `est: true` and `how` (the factor in words, built from the fields of its file: for crude oil the value, what the two series are and the years of the median): the figure is an estimate of the atlas, not a conversion. The band of the Census is drawn from the
groups read in a mass unit; a converted group is tested against it and does not move it. Only the groups that monthly_codes.PUBLISHED_VOLUME_GROUPS names are
built; the others are left out with a reason in the comparison file. The exports of the United States are the domestic exports: a Census cache that holds an export
file read before the reader told domestic and foreign exports apart (its meta has no `domestic`) gives no export series of the United States, the comparison file says
why and lists the files under `census.not_domestic`, and the build goes on.

India's imports are read from UN Comtrade by hand (pipeline/trade/fetch_comtrade.py; nothing is scheduled): the cache pipeline/cache/monthly_comtrade.csv.gz holds the
atlas's own sums (whole kilograms by group, month and partner). A lane that ends in India gets a series {r: IND, f: M, p: the origin}, and the reporter carries `hand: true` and
`read`, the day of the reading. Its window starts in the base year, so the base-year sum is the twelve months of the series (each must have a figure); the comparison with the extract's
sum of the same side has a band of its own, derived from India's own pairs, under "comtrade" in monthly_trade_checks.json; the groups of the scope not read yet are listed there.
A series of India carries `e12` and `eb` where UN Comtrade estimated part of the net weights (the cache's column `est`).
monthly_codes.PUBLISHED_REPORTERS decides whether India's series are written into the files.

The base year of the files is the lane file's: this builder runs in the same sitting as build_lanes.py when CEPII BACI moves
(docs/UPDATING.md), and web/scripts/validate-freight.mjs fails a commit that forgets it.
"""
import argparse
import csv
import gzip
import json
import math
import os
import sys
import tempfile
from decimal import ROUND_HALF_UP, Decimal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "trade"))
sys.path.insert(0, os.path.join(HERE, ".."))
import census_countries as CC  # noqa: E402
import fetch_census_monthly as FM  # noqa: E402  (only read_cache: no request is made here)
import fetch_comext as FC  # noqa: E402  (only read_cache: no request is made here)
import fetch_comtrade as FT  # noqa: E402  (only read_cache: no request is made here)
import monthly_codes as MC  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SOURCE = FC.SOURCE
CENSUS = "census"                      # the source of the exports of the United States in monthly_codes (CODES, EXCEPTIONS, PUBLISHED_REPORTERS)
CENSUS_IMPORTS = "census-imports"      # the source of the imports of the United States in monthly_codes.EXCEPTIONS (its band is its own)
CENSUS_SOURCE_ID = "census-trade-monthly"
CENSUS_NAME = "United States"
COMTRADE = "comtrade"                  # the source of India's imports in monthly_codes (CODES, EXCEPTIONS, PUBLISHED_REPORTERS)
COMTRADE_SOURCE_ID = "comtrade-monthly"
COMTRADE_NAME = "India"
MIN_FIGURES = 3        # a series with fewer months with a figure is not written
BLOC_PARTNERS = 12     # the most origins listed for the bloc, ranked by their last-twelve-months total among those that reach BLOC_MIN_KT (the tables of the Census Bureau and of UN Comtrade take the same number, with no least total)
BLOC_MIN_KT = 1        # the least total, in kt over the whole window of the cache and all the codes of the group together, of the bloc's imports from an origin for the origin
                       # to be listed (an Atlas assumption, so that an origin of a few hundred kilograms takes no place among the twelve); it decides what is listed, never what is counted
PAIR_KT = 500          # the pairs of the comparison with CEPII BACI: those of which the larger side (declared or CEPII BACI) is at least this many kt a year
MONTHS = 12
FOREIGN_SHARE = 0.01   # Atlas assumption: the share of the Bureau's exports of a group in the base year (domestic and foreign together) that its exports of goods of foreign origin must reach for the reporter to carry the two totals (`foreign`)
DEC = 3                # decimals of every value: thousand tonnes to the tonne (the sources give kilograms, or hundredths of 100 kg)
NOT_DOMESTIC = ("the cache holds export files that were read before the domestic exports were told apart (the meta of the file has no `domestic`): "
                "the exports of the United States are not built from them")
NOT_IN_EXTRACT = "not in the atlas's extract"   # the note of a pair that a reporter declares and that the extract of CEPII BACI does not hold
QUANTILES = (("p10", 0.10), ("p25", 0.25), ("p50", 0.50), ("p75", 0.75), ("p90", 0.90))
BAND = ("p10", "p90")  # the band is the 10th and the 90th percentile of the ratios of the pairs
MIN_PAIRS = 10         # fewer ratios than this give no band (and no `x`)


def rel(root, *parts):
    return os.path.join(root, *parts)


def month_index(month, first):
    """The offset of a month ("YYYY-MM") from the first month."""
    y, m = int(month[:4]), int(month[5:7])
    y0, m0 = int(first[:4]), int(first[5:7])
    return (y - y0) * 12 + (m - m0)


def month_name(first, i):
    n = int(first[:4]) * 12 + int(first[5:7]) - 1 + i
    return f"{n // 12:04d}-{n % 12 + 1:02d}"


def kt_value(hundredths, dec):
    """Thousand tonnes, ``dec`` decimals (half up), of a count of hundredths of units of 100 kg (the cache keeps two decimals)."""
    d = Decimal(hundredths) * Decimal(str(MC.KT_PER_UNIT)) / Decimal(100)
    q = d.quantize(Decimal(1).scaleb(-dec), rounding=ROUND_HALF_UP)
    f = float(q)
    return int(f) if f == int(f) else f


def hundredths(hkg):
    return int(round(hkg * 100))


def dump(doc, indent=None):
    """JSON text with no trailing newline (as the other files of data/)."""
    if indent:
        return json.dumps(doc, indent=indent, ensure_ascii=False)
    return json.dumps(doc, separators=(",", ":"), ensure_ascii=False)


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def baci_sums(path, groups, base):
    """{(group, exporter, importer): tonnes} of the extract for the base year (all modes, before the cleaning rules except the codes of countries: the
    code that CEPII BACI gives to Taiwan is read as Taiwan, as everywhere in the atlas, through clean.CODE_FIX, with the exception of
    clean.S19_UNSPECIFIED)."""
    from clean import CODE_FIX, S19_UNSPECIFIED, XAS   # the one place that says what that code is; imported here: clean needs pandas, the rest of this module does not
    out = {}
    with gzip.open(path, "rt", encoding="utf-8", newline="") as f:
        for rec in csv.DictReader(f):
            if rec["group"] in groups and rec["year"] == str(base[rec["group"]]):
                t = rec["t"]
                if t:
                    o, d = rec["o"], rec["d"]
                    first = S19_UNSPECIFIED.get((rec["group"], o))
                    d = XAS if d in CODE_FIX and first is not None and int(rec["year"]) >= first else CODE_FIX.get(d, d)
                    k = (rec["group"], CODE_FIX.get(o, o), d)
                    out[k] = out.get(k, 0.0) + float(t)
    return out


def not_ready(cache, g, base):
    """Why a group cannot be built from the cache, or None: a code of the group that the cache does not hold, or that has no value in the base
    year of the lane file (a group whose table cannot be written is not built)."""
    for c in MC.codes_for(SOURCE, g):
        if not cache.meta["to"].get(c):
            return f"the code {c} is not in the cache"
        if str(base) not in cache.years_of(c):
            return f"the code {c} has no value in the base year of the lane file"
    return None


def quantile(values, q):
    """The q-quantile of a list of numbers by linear interpolation between the order statistics (the method numpy calls "linear")."""
    v = sorted(values)
    pos = q * (len(v) - 1)
    i = int(math.floor(pos))
    return v[i] if i + 1 >= len(v) else v[i] + (v[i + 1] - v[i]) * (pos - i)


def declared_matrix(g, cache, a2):
    """{atlas reporter: {atlas partner: {month index: hundredths of units of 100 kg}}} of a group, and the index of its latest month."""
    first = cache.meta["window_from"]
    vals = {}
    last = -1
    for c in MC.codes_for(SOURCE, g):
        for m, r, p, _, hkg in cache.rows.get(c, []):
            ra, pa = MC.reporter_atlas(r), MC.partner_iso3(p, a2)
            if ra is None or pa is None or pa in MC.EU27:
                continue
            i, h = month_index(m, first), hundredths(hkg)
            if i < 0 or h == 0:
                continue   # a record with no net mass is no figure: some reporters give the record and no quantity (every month 0)
            d = vals.setdefault(ra, {}).setdefault(pa, {})
            d[i] = d.get(i, 0) + h
            last = max(last, i)
    return vals, last


def x_fields(ratio, baci_kt):
    """{"x", "xk"} of a pair outside the band: the ratio (two decimals) and the CEPII BACI figure in kt (one decimal); None where either would not be above zero."""
    x, xk = round(ratio, 2), round(baci_kt, 1)
    return {"x": x, "xk": xk} if x > 0 and xk > 0 else None


def outside_fields(exact, outside):
    """{key: {"x", "xk"}} of the pairs of ``exact`` ({key: (ratio, CEPII BACI kt)}) that are in ``outside`` (a set of keys)."""
    out = {}
    for key, (ratio, kt) in exact.items():
        if key in outside:
            f = x_fields(ratio, kt)
            if f:
                out[key] = f
    return out


def latest_reported(cache):
    """{atlas reporter: its latest month ("YYYY-MM")} over every record of the cache, whatever the code and the partner: a record with no quantity counts, the
    reporter reported the month. The bloc is the aggregate's own records."""
    out = {}
    for rows in cache.rows.values():
        for m, r, *_ in rows:
            ra = MC.reporter_atlas(r)
            if ra is not None and m > out.get(ra, ""):
                out[ra] = m
    return out


def group_latest(cache, codes):
    """The latest month of the group's own codes in the cache's meta (None when the meta names none): no reporter is later than it."""
    got = [cache.meta["to"][c] for c in codes if cache.meta.get("to", {}).get(c)]
    return max(got) if got else None


def bloc_floor_hundredths():
    """BLOC_MIN_KT in the unit of the declared matrix (hundredths of units of 100 kg), exact: a total is compared with it as integers, never as floats."""
    return Decimal(str(BLOC_MIN_KT)) * 100 / Decimal(str(MC.KT_PER_UNIT))


def build_group(g, lane_doc, pairs_doc, cache, a2, xs=None, latest=None):
    """The file of one group (a dict), and the declared matrix {reporter: {partner: {month index: hundredths}}} for the checks. ``xs`` is
    {(reporter, partner): {"x", "xk"}} for the series that carry them. A reporter's ``to`` is the latest month it reported (``latest``: latest_reported(cache),
    the default), not later than the latest month of the group's codes in the meta and not earlier than its last figure: a series is cut after its last
    figure and can be shorter than its reporter's window."""
    first = cache.meta["window_from"]
    codes = MC.codes_for(SOURCE, g)
    unit = lane_doc["unit"]
    xs = xs or {}
    latest = latest_reported(cache) if latest is None else latest
    cap = group_latest(cache, codes)
    vals, _ = declared_matrix(g, cache, a2)
    series, last_figure = [], {}

    def window_end(r):
        """The index of the latest month of a reporter: its latest record, capped by the group's codes, and not before its last figure."""
        m = latest.get(r)
        m = m if cap is None or m is None else min(m, cap)
        return max(month_index(m, first) if m else -1, last_figure.get(r, -1))

    def written(r, p, by_month):
        got = sorted(by_month)
        if len(got) < MIN_FIGURES:
            return None
        v = [None] * (got[-1] + 1)
        for i, h in by_month.items():
            v[i] = kt_value(h, DEC)
        last_figure[r] = max(last_figure.get(r, -1), got[-1])
        s = {"r": r, "f": "M", "p": p, "v": v}
        if (r, p) in xs:
            s.update(xs[(r, p)])
        return s

    lanes = sorted({(l["d"], l["o"]) for l in lane_doc["lanes"]
                    if l.get("set") in ("main", "history") and l["d"] in MC.EU27 and l["o"] not in MC.EU27})
    for d, o in lanes:
        by_month = vals.get(d, {}).get(o)
        if by_month:
            s = written(d, o, by_month)
            if s:
                series.append(s)
    bloc = vals.get(MC.BLOC, {})
    last = window_end(MC.BLOC)
    lo = max(0, last - MONTHS + 1)
    floor = bloc_floor_hundredths()
    listed = [p for p in bloc if sum(bloc[p].values()) >= floor]
    ranked = sorted(listed, key=lambda p: (-sum(h for i, h in bloc[p].items() if lo <= i <= last), p))[:BLOC_PARTNERS]
    for p in ranked:
        s = written(MC.BLOC, p, bloc[p])
        if s:
            series.append(s)
    reporters = []
    for r in sorted(last_figure, key=lambda x: (x != MC.BLOC, x)):
        mine = [c for c in codes if MC.reporter_comext(r) in cache.meta["reporters"].get(c, [])]
        e = {"r": r, "f": "M", "s": MC.SOURCE_ID}
        if r in MC.REPORTER_NAME:
            e["name"] = MC.REPORTER_NAME[r]
        e["to"] = month_name(first, window_end(r))
        e["codes"] = mine
        e["upd"] = min(cache.meta["updated"][c][:10] for c in mine)
        e["read"] = min(cache.meta["read"][c] for c in mine)
        if r == MC.BLOC:
            e["cover"] = cover(pairs_doc, lane_doc)
        reporters.append(e)
    doc = {"group": g, "label": lane_doc.get("label") or g, "u": "kt", "unit": unit, "dec": DEC, "from": first, "base": lane_doc["y"],
           "to": max((e["to"] for e in reporters), default=first), "reporters": reporters, "series": series}
    return doc, vals


def cover(pairs_doc, lane_doc):
    """The share of the group's recorded tonnes of the base year whose importer is a member state and whose exporter is outside the EU, and
    the total, in the lane file's unit."""
    ix = {c: i for i, c in enumerate(pairs_doc["cols"])}
    total = eu = 0
    for row in pairs_doc["rows"]:
        kt = row[ix["kt"]]
        total += kt
        if row[ix["d"]] in MC.EU27 and row[ix["o"]] not in MC.EU27:
            eu += kt
    tot = round(total / 1000, 1) if lane_doc["unit"] == "Mt" else int(round(total))
    return {"v": round(eu / total, 3) if total else None, "y": lane_doc["y"], "tot": tot}


def base_sum(by_partner, partners, first, base):
    """Hundredths summed over the twelve months of the base year, or None unless each of the twelve has a figure."""
    idx = [(base - int(first[:4])) * 12 + k - (int(first[5:7]) - 1) for k in range(MONTHS)]
    if min(idx) < 0:
        return None
    total = 0
    for i in idx:
        got = [by_partner[p][i] for p in partners if p in by_partner and i in by_partner[p]]
        if not got:
            return None
        total += sum(got)
    return total


def pair_rows(side, partners, declared_kt):
    """The pairs of one reporter that the comparison tests, and {partner: (the ratio, unrounded, the CEPII BACI figure in kt)} of those that have a ratio.
    One rule for the three sources: a pair is tested when the larger of its two sides, the reporter's declared sum of the base year and the CEPII BACI
    figure, is at least PAIR_KT. ``side`` is {partner: kt of CEPII BACI}, ``partners`` the partners the reporter has figures for and ``declared_kt(p)`` the
    kt it declared for the base year (None unless each of the twelve months has a figure). A pair with nothing on the CEPII BACI side has no ratio and says
    so (NOT_IN_EXTRACT); a pair whose CEPII BACI figure is under PAIR_KT is tested and does not draw the band (``draws_band`` false). The pairs come in
    the order of the CEPII BACI figure, the largest first, then those with none, the largest declared first."""
    got = {}
    for p in set(side) | set(partners):
        b = side.get(p, 0.0)
        d = declared_kt(p) if p in partners else None
        if max(b, d or 0.0) >= PAIR_KT:
            got[p] = (b, d)
    pairs, exact = [], {}
    for p in sorted(got, key=lambda k: (-got[k][0], -(got[k][1] or 0.0), k)):
        b, d = got[p]
        row = {"p": p, "declared_kt": None if d is None else round(d, 1), "baci_kt": round(b, 1) if b else None,
               "ratio": None if d is None or not b else round(d / b, 3)}
        if not b:
            row["note"] = NOT_IN_EXTRACT
        elif b < PAIR_KT:
            row["draws_band"] = False
        pairs.append(row)
        if d is not None and b:
            exact[p] = (d / b, b)
    return pairs, exact


def checks_for(g, vals, baci, first, base, reporters):
    """The records of monthly_trade_checks.json for one group: one for each reporter asked for (the bloc first, then the member states), also
    for a reporter with no figure, so that a reporter that declares nothing is named with the yearly sum it does not match. Returns the
    records and {(reporter, partner): (the ratio of that pair, unrounded, the CEPII BACI figure)}."""
    records, exact = [], {}
    for rep in reporters:
        by_partner = vals.get(rep, {})
        partners = sorted(by_partner)
        dest = set(MC.EU27) if rep == MC.BLOC else {rep}
        side = {}
        for (grp, o, d), t in baci.items():
            if grp == g and d in dest and o not in MC.EU27:
                side[o] = side.get(o, 0.0) + t / 1000.0
        declared = base_sum(by_partner, partners, first, base)
        declared_kt = None if declared is None else declared * MC.KT_PER_UNIT / 100.0
        baci_kt = sum(side.values())
        rec = {"group": g, "r": rep, "f": "M", "base": base,
               "declared_kt": None if declared_kt is None else round(declared_kt, 1), "baci_kt": round(baci_kt, 1),
               "ratio": None if declared_kt is None or not baci_kt else round(declared_kt / baci_kt, 3), "pairs": []}

        def declared_of(p):
            dp = base_sum(by_partner, [p], first, base)
            return None if dp is None else dp * MC.KT_PER_UNIT / 100.0

        rec["pairs"], ex = pair_rows(side, set(partners), declared_of)
        exact.update({(rep, p): v for p, v in ex.items()})
        records.append(rec)
    return records, exact


def band_of(records, source=SOURCE, whole=MC.BLOC, basis=None):
    """The quantiles of the ratios of all the pairs of the records, the band, and what lies outside it, as a dict for the comparison file.
    {"pairs": n, "tested": m, "quantiles", "lo", "hi", "groups_outside", "groups_without_ratio", "pairs_outside"}: ``pairs`` is the number of ratios that draw the band
    (the pairs whose CEPII BACI figure is at least PAIR_KT: ``draws_band`` is false on the others) and ``tested`` the number of pairs that have a ratio;
    the band is None when there are fewer than MIN_PAIRS ratios. Each group outside the band or without a ratio carries a ``reason``: the row of monthly_codes.EXCEPTIONS when there is one
    (``named`` true), otherwise the general statement of monthly_codes.general_reason, built from the side of the band (``named`` false). The band
    moves with each reading, so the build never fails for a group that has crossed its limit; monthly_codes.unnamed_groups lists the ones that carry the
    general statement. The band is each source's own (its pairs' quantiles): the one of the Census is never the one of Eurostat. ``whole`` is the reporter whose record
    is the group's total (the bloc for Eurostat, the United States for the Census). ``basis`` are the records the quantiles are taken from (default: all
    of them): a group whose figures are estimates is tested against the band of the others and does not move it."""
    ratios = [p["ratio"] for rec in (records if basis is None else basis) for p in rec["pairs"] if p["ratio"] is not None and p.get("draws_band", True)]
    out = {"source": source, "pair_kt": PAIR_KT, "pairs": len(ratios), "tested": sum(1 for rec in records for p in rec["pairs"] if p["ratio"] is not None),
           "quantiles": None, "lo": None, "hi": None, "groups_outside": [], "groups_without_ratio": [], "pairs_outside": []}
    if len(ratios) < MIN_PAIRS:
        return out
    out["quantiles"] = {name: round(quantile(ratios, q), 3) for name, q in QUANTILES}
    lo, hi = out["quantiles"][BAND[0]], out["quantiles"][BAND[1]]
    out["lo"], out["hi"] = lo, hi
    for rec in records:
        if rec["r"] == whole:
            row = MC.EXCEPTIONS.get((source, "group", rec["group"]))
            if rec["ratio"] is None:
                out["groups_without_ratio"].append({"group": rec["group"], "baci_kt": rec["baci_kt"],
                                                    "reason": row or MC.general_reason(source), "named": bool(row)})
            elif not lo <= rec["ratio"] <= hi:
                side = "below" if rec["ratio"] < lo else "above"
                out["groups_outside"].append({"group": rec["group"], "ratio": rec["ratio"], "side": side,
                                              "reason": row or MC.general_reason(source, side), "named": bool(row)})
        for p in rec["pairs"]:
            if p["ratio"] is not None and not lo <= p["ratio"] <= hi:
                out["pairs_outside"].append({"group": rec["group"], "r": rec["r"], "p": p["p"], "ratio": p["ratio"], "declared_kt": p["declared_kt"],
                                             "baci_kt": p["baci_kt"], "side": "below" if p["ratio"] < lo else "above"})
    return out


# ------------------------------------------------------------------------------------------------------------------ the United States
# The exports of the United States as the Census Bureau's files declare them (pipeline/cache/monthly_census.csv.gz: whole kilograms by group,
# month and the Bureau's country code; the base year as declared is the year-to-date sum of the file of December, keyed by the year). A lane that
# starts in the United States gets a series {r: USA, f: X, p: the destination}; the commodity page's table lists the partners of the reporter,
# which are the destinations of the lanes and the twelve largest by the last twelve months. The series carry `b`, the sum of the base year as the
# Bureau declares it (the file of December), because the monthly cache starts after the base year.
def kg_value(kg, dec):
    """Thousand tonnes, ``dec`` decimals (half up), of a count of kilograms."""
    q = (Decimal(kg) / Decimal(1000000)).quantize(Decimal(1).scaleb(-dec), rounding=ROUND_HALF_UP)
    f = float(q)
    return int(f) if f == int(f) else f


def http_date(text):
    """"Wed, 04 Nov 2026 13:32:02 GMT" -> "2026-11-04" (the day the header names); None for anything else."""
    from email.utils import parsedate
    got = parsedate(text) if text else None
    return f"{got[0]:04d}-{got[1]:02d}-{got[2]:02d}" if got else None


def iso_of_codes(table):
    """{the Bureau's country code: the atlas's ISO3 or None} of the tracked table of country codes."""
    return {r["code"]: (r["iso3"] or None) for r in table}


def census_rows_by_group(cache, flow="X"):
    """{group: [(m, country code, kg)]} of the cache for a flow (X the exports, M the imports), read once."""
    out = {}
    for (m, g, cty), kg in cache.rows_of(flow).items():
        out.setdefault(g, []).append((m, cty, kg))
    return out


def census_matrix(rows, iso, first, base):
    """For one group: ({partner ISO3: {month index from ``first``: kg}}, {partner: kg of the base year}, kg of the base year of countries the atlas
    does not name, the index of the latest month)."""
    vals, bases, unmapped, last = {}, {}, 0, -1
    for m, cty, kg in rows:
        p = iso.get(cty)
        if len(m) == 4:
            if m == str(base):
                if p is None:
                    unmapped += kg
                else:
                    bases[p] = bases.get(p, 0) + kg
            continue
        if p is None:
            continue
        i = month_index(m, first)
        if i < 0 or kg <= 0:
            continue
        d = vals.setdefault(p, {})
        d[i] = d.get(i, 0) + kg
        last = max(last, i)
    return vals, bases, unmapped, last


def census_not_ready(cache, rows, g, base, flow="X", volume=False):
    """Why a group of the scope cannot be built from the cache, or None: the unit of one of its codes, or no base year read, or no month. A volume group
    (``volume``) has its codes in barrels or cubic metres by design: its rows are the converted ones."""
    why = None if volume else MC.census_unbuilt(g, flow)
    if why:
        return why
    if not any(len(m) == 4 and m == str(base) for m, _, _ in rows):
        return f"the cache holds no figure of the file of December for the base year {base}"
    if not any(len(m) == 7 for m, _, _ in rows):
        return "the cache holds no month of the group"
    return None


def census_cover(pairs_doc, lane_doc, flow="X", country=MC.US):
    """The share of the group's recorded tonnes of the base year whose exporter (flow X) or importer (flow M) is the United States (``country``: or
    India), and the group's total in the lane file's unit."""
    ix = {c: i for i, c in enumerate(pairs_doc["cols"])}
    total = us = 0
    end = "o" if flow == "X" else "d"
    for row in pairs_doc["rows"]:
        kt = row[ix["kt"]]
        total += kt
        if row[ix[end]] == country:
            us += kt
    tot = round(total / 1000, 1) if lane_doc["unit"] == "Mt" else int(round(total))
    return {"v": round(us / total, 3) if total else None, "y": lane_doc["y"], "tot": tot}


def census_checks_for(g, bases, unmapped, baci, base, flow="X"):
    """The record of monthly_trade_checks.json for the United States as the exporter (flow X) or the importer (flow M) of one group, and {partner:
    (the ratio of that pair, unrounded, the CEPII BACI figure in kt)}: the base year as the Bureau declared it over the CEPII BACI sum of the same side."""
    side = {}
    for (grp, o, d), t in baci.items():
        if grp != g:
            continue
        if flow == "X" and o == MC.US and d != MC.US:
            side[d] = side.get(d, 0.0) + t / 1000.0
        elif flow == "M" and d == MC.US and o != MC.US:
            side[o] = side.get(o, 0.0) + t / 1000.0
    declared_kt = sum(bases.values()) / 1e6 if bases else None
    baci_kt = sum(side.values())
    rec = {"group": g, "r": MC.US, "f": flow, "base": base, "declared_kt": None if declared_kt is None else round(declared_kt, 1),
           "baci_kt": round(baci_kt, 1), "ratio": None if declared_kt is None or not baci_kt else round(declared_kt / baci_kt, 3),
           "unmapped_kt": round(unmapped / 1e6, 1), "pairs": []}
    rec["pairs"], exact = pair_rows(side, set(bases), lambda p: bases[p] / 1e6)
    return rec, exact


def vessel_density(info, key, g, code):
    """kg per unit of one code from the vessel rows a file's meta holds under ``key`` ("density" for the month, "year_density" for the year to date), or
    None when the rows are fewer than MIN_VESSEL_ROWS or hold no quantity."""
    e = (info.get(key) or {}).get(g, {}).get(code)
    if e and e["qty"] > 0 and e["rows"] >= MC.MIN_VESSEL_ROWS:
        return e["kg"] / e["qty"]
    return None


def printed_bpt(bpt):
    """The barrels per tonne of crude oil as the commodity pages print it and convert with it (build_commodities.py rounds it to two decimals, "the factor as
    printed: every converted figure reproduces from it"): the atlas has one crude oil density, and a visitor can recompute a figure from the number in the note."""
    return round(bpt, 2) if bpt else bpt


def unit_weight(cache, g, period, code, bpt, lpg):
    """Kilograms per unit (barrel or cubic metre) of one code of a volume group for a period (a month, or the base year as "YYYY"), or None when the
    period has no factor for it. ``bpt`` is the barrels per tonne of crude oil as printed (printed_bpt); ``lpg`` is ({code: kg per m3}, year) of
    us_lpg_volumes.json. The factor of one period is never applied to another."""
    if MC.VOLUME_GROUPS[g]["factor"] == "eia":
        return 1000.0 / bpt if bpt else None
    if len(period) == 4:
        dens_lpg, lpg_year = lpg
        d = dens_lpg.get(code) if g == "lpg" and lpg_year == int(period) else None
        if d is None:
            d = vessel_density(cache.meta["files"].get(FM.file_name(f"{period}-12", "X"), {}), "year_density", g, code)
        return d
    return vessel_density(cache.meta["files"].get(FM.file_name(period, "X"), {}), "density", g, code)


def eia_how(bpt, years):
    """What the factor of crude oil is, in words, from the fields of its file: the value (two decimals), the two series it is the ratio of and the years of the
    median (``years``: the file's first and last year, or None when the file gives none)."""
    text = f"{bpt:.2f} barrels per tonne, the median ratio of the EIA's two series of the United States' crude oil production, in barrels and in tonnes"
    return f"{text}, {years[0]} to {years[1]}" if years else text


def volume_rows(cache, g, bpt, lpg, years=None):
    """The volume rows of a group of VOLUME_GROUPS converted to kilograms, as ``census_matrix`` reads them: ([(period, country code, kg)], {period: codes
    that have no factor}, how). A period (a month or the base year) is converted only if every code that has a quantity in it has a factor for that
    period: the factor of one period is never applied to another, and a period with a code short of one has no figure for the group at all.
    ``bpt`` is the barrels per tonne of crude oil; ``lpg`` is ({code: kg per m3}, year) of us_lpg_volumes.json; ``years`` are the first and the last year
    of the median that gives ``bpt`` (monthly_codes.eia_factor_years)."""
    spec = MC.VOLUME_GROUPS[g]
    bpt = printed_bpt(bpt)
    by = {}
    for (m, grp, code, cty), q in cache.vol.items():
        if grp == g:
            by.setdefault(m, []).append((code, cty, q))
    rows, left = [], {}
    for period in sorted(by):
        codes = sorted({c for c, _, _ in by[period]})
        per = {}
        for c in codes:
            d = unit_weight(cache, g, period, c, bpt, lpg)
            if d is not None:
                per[c] = d
        if len(per) < len(codes):
            left[period] = [c for c in codes if c not in per]
            continue
        rows += [(period, cty, int(round(q * per[code]))) for code, cty, q in by[period]]
    if spec["factor"] == "eia":
        how = eia_how(bpt, years) if bpt else None
    else:
        how = "the density of the Census Bureau's own vessel rows of the period"
    return rows, left, how


def foreign_exports(cache, g, base, rows, bpt=None, lpg=({}, None)):
    """({"b", "d"}, None) for a group whose exports of goods of foreign origin are at least FOREIGN_SHARE of the Bureau's exports of the base year, else (None, why),
    ``why`` being None unless the field would be written and cannot be. ``b`` is the exports of foreign goods of the group in the base year, to all
    destinations, and ``d`` the domestic exports of the group in the base year, to all destinations, both in thousand tonnes (DEC decimals). ``b`` is the
    ``year_foreign`` (``year_foreign_volume`` for a volume group) of the meta of the file of December of the base year, in kilograms; ``d`` is the sum of the
    base year's rows of ``rows`` (the group's rows, converted for a volume group) over every country code of the Bureau, the ones the atlas names and the ones
    it does not, because it is the Bureau's own total. A volume group is converted with the factor the builder applies to the base-year figures of the same
    reporter: the barrels per tonne of crude oil, or, for a group whose factor is the density of the vessel rows, the density of the base year of its one code
    (the meta holds one quantity of foreign exports for the group, so a group of several codes has no field)."""
    info = cache.meta["files"].get(FM.file_name(f"{base}-12", "X"), {})
    volume = g in MC.VOLUME_GROUPS
    q = (info.get("year_foreign_volume" if volume else "year_foreign") or {}).get(g)
    if not q or q <= 0:
        return None, None
    d_kg = sum(kg for m, _, kg in rows if m == str(base))
    if volume:
        codes = sorted(MC.census_volume_codes(g))
        if MC.VOLUME_GROUPS[g]["factor"] != "eia" and len(codes) != 1:
            d_q = sum(v for (m, grp, _, _), v in cache.vol.items() if grp == g and m == str(base))
            if d_q and q >= FOREIGN_SHARE * (q + d_q):
                return None, (f"{g}: the exports of foreign goods of {base} are {q:,} of {q + d_q:,} {MC.VOLUME_GROUPS[g]['unit']}, but the group has {len(codes)} codes "
                              "and the file gives one total for all of them, which no density converts: no `foreign` is written")
            return None, None
        w = unit_weight(cache, g, str(base), codes[0], printed_bpt(bpt), lpg)
        if w is None:
            return None, None
        b_kg = int(round(q * w))
    else:
        b_kg = q
    b, d = kg_value(b_kg, DEC), kg_value(d_kg, DEC)
    if not (b > 0 and d > 0 and b >= FOREIGN_SHARE * (b + d)):
        return None, None
    return {"b": b, "d": d}, None


def census_latest(cache, flow):
    """The latest month whose file of the flow (X the exports, M the imports) the cache's meta holds, from the first month of the window on: the files
    in the meta are the ones that were read. None when there is none."""
    months = [m for m in (FM.month_of_name(n) for n in cache.files_of(flow)) if m >= cache.meta["window_from"]]
    return max(months) if months else None


def add_census(doc, g, lane_doc, pairs_doc, cache, rows, iso, xs, flow="X", volume=None, foreign=None):
    """Add the United States as the exporter (flow X) or the importer (flow M) of a group to its file (``doc``: the file of Eurostat's reporters, or
    the skeleton of a group that has none): the reporter, and a series for each partner of a lane (main or history; the destination of an export,
    the origin of an import) and for each of the twelve largest by the last twelve months. ``xs`` is {partner: {"x", "xk"}} for the pairs outside the band
    of the Census. The reporter's ``to`` is the latest month whose file of the flow was read (census_latest), and not earlier than the last figure of a series.
    ``foreign`` is the reporter's field of the same name (foreign_exports), written on the exports only."""
    first = doc["from"]
    cfrom = cache.meta["window_from"]
    vals, bases, _, last_figure = census_matrix(rows, iso, first, lane_doc["y"])
    latest = census_latest(cache, flow)
    last = max(month_index(latest, first) if latest else -1, last_figure)
    if flow == "X":
        lanes = sorted({l["d"] for l in lane_doc["lanes"] if l.get("set") in ("main", "history") and l["o"] == MC.US and l["d"] != MC.US})
    else:
        lanes = sorted({l["o"] for l in lane_doc["lanes"] if l.get("set") in ("main", "history") and l["d"] == MC.US and l["o"] != MC.US})
    lo = max(0, last - MONTHS + 1)
    ranked = sorted(vals, key=lambda p: (-sum(kg for i, kg in vals[p].items() if lo <= i <= last), p))[:BLOC_PARTNERS]
    series = []
    for p in lanes + [p for p in ranked if p not in lanes]:
        by_month = vals.get(p)
        if not by_month or len(by_month) < MIN_FIGURES:
            continue
        v = [None] * (max(by_month) + 1)
        for i, kg in by_month.items():
            v[i] = kg_value(kg, DEC)
        s = {"r": MC.US, "f": flow, "p": p, "v": v}
        if p in bases and kg_value(bases[p], DEC) > 0:
            s["b"] = kg_value(bases[p], DEC)
        if p in xs:
            s.update(xs[p])
        if volume:
            s["conv"] = volume["conv"]
        series.append(s)
    if not series:
        return doc
    to = month_name(first, last)
    newest = cache.meta["files"].get(FM.file_name(to, flow), {})
    rep = {"r": MC.US, "f": flow, "s": CENSUS_SOURCE_ID, "name": CENSUS_NAME}
    if cfrom != first:
        rep["from"] = cfrom
    rep["to"] = to
    rep["codes"] = list(MC.census_codes(flow)[g]["codes"]) if not volume else sorted(MC.census_volume_codes(g))
    if volume:
        rep["est"] = True
        rep["how"] = volume["how"]
    upd = http_date(newest.get("last_modified"))
    if upd:
        rep["upd"] = upd
    if newest.get("read"):
        rep["read"] = newest["read"]
    stale = {}
    for name in cache.meta.get("stale", []):
        m = FM.month_of_name(name)
        if FM.flow_of_name(name) == flow and cfrom <= m <= to and cache.meta["files"].get(name, {}).get("read"):
            stale[m] = cache.meta["files"][name]["read"]
    if stale:
        rep["stale"] = dict(sorted(stale.items()))
    rep["cover"] = census_cover(pairs_doc, lane_doc, flow)
    if foreign and flow == "X":
        rep["foreign"] = foreign
    doc["reporters"].append(rep)
    doc["series"].extend(series)
    doc["to"] = max(doc["to"], to)
    return doc


def census_skeleton(g, lane_doc, cfrom):
    """The file of a group that only the United States speaks for: the reporter and the series are added by add_census."""
    unit = lane_doc["unit"]
    return {"group": g, "label": lane_doc.get("label") or g, "u": "kt", "unit": unit, "dec": DEC, "from": cfrom,
            "base": lane_doc["y"], "to": cfrom, "reporters": [], "series": []}


# ------------------------------------------------------------------------------------------------------------------ India
# India's imports as UN Comtrade has them (pipeline/cache/monthly_comtrade.csv.gz: whole kilograms of net weight by group, month and partner, summed over
# the group's codes by the reader, which is run by hand). A lane that ends in India gets a series {r: IND, f: M, p: the origin}; the window starts in the
# base year, so the base-year sum is the twelve months of the series themselves (no `b`). The reporter carries `hand: true` and the date of the reading.
def comtrade_rows_by_group(cache):
    """{group: [(month, partner ISO3, kg)]} of the cache, read once."""
    out = {}
    for (m, g, p), kg in cache.rows.items():
        out.setdefault(g, []).append((m, p, kg))
    return out


def comtrade_matrix(rows, first):
    """For one group: ({partner ISO3: {month index from ``first``: kg}}, the index of the latest month)."""
    vals, last = {}, -1
    for m, p, kg in rows:
        i = month_index(m, first)
        if i < 0 or kg <= 0:
            continue
        d = vals.setdefault(p, {})
        d[i] = d.get(i, 0) + kg
        last = max(last, i)
    return vals, last


def comtrade_not_ready(cache, rows, g, base):
    """Why a group of the scope cannot be built from the cache, or None: no row at all (not read yet), or no month of the base year."""
    if not rows:
        return "not read yet: the cache of the reading by hand holds none of its codes"
    if not any(m.startswith(str(base)) for m, _, _ in rows):
        return f"the cache holds no month of the base year {base}"
    return None


def comtrade_checks_for(g, vals, baci, first, base):
    """The record of monthly_trade_checks.json for India as the importer of one group, and {partner: (the ratio of that pair, unrounded, the CEPII BACI
    figure in kt)}: the base year as India declared it (the twelve months, each with a figure) over the CEPII BACI sum of the same side."""
    side = {}
    for (grp, o, d), t in baci.items():
        if grp == g and d == MC.IND and o != MC.IND:
            side[o] = side.get(o, 0.0) + t / 1000.0
    declared = base_sum(vals, sorted(vals), first, base)
    declared_kt = None if declared is None else declared / 1e6
    baci_kt = sum(side.values())
    rec = {"group": g, "r": MC.IND, "f": "M", "base": base, "declared_kt": None if declared_kt is None else round(declared_kt, 1),
           "baci_kt": round(baci_kt, 1), "ratio": None if declared_kt is None or not baci_kt else round(declared_kt / baci_kt, 3), "pairs": []}

    def declared_of(p):
        dp = base_sum(vals, [p], first, base)
        return None if dp is None else dp / 1e6

    rec["pairs"], exact = pair_rows(side, set(vals), declared_of)
    return rec, exact


def estimated_shares(vals, est, window, base):
    """{partner: {"e12": share, "eb": share}} for India: the share of the mass of a partner (``vals``: {partner: {month index: kg}}) whose net weight UN Comtrade
    estimated (``est``: {partner: {month index: kg}}), over the months of ``window`` (a range of month indexes: the twelve that end with the reporter's ``to``) and
    over those of ``base`` (the twelve of the base year). A share is written only when it is at least 0.005 (three decimals, at most 1)."""
    out = {}
    for p, months in vals.items():
        for key, span in (("e12", window), ("eb", base)):
            mass = sum(months.get(i, 0) for i in span)
            if mass > 0:
                share = round(min(sum(est.get(p, {}).get(i, 0) for i in span) / mass, 1.0), 3)
                if share >= 0.005:
                    out.setdefault(p, {})[key] = share
    return out


def add_comtrade(doc, g, lane_doc, pairs_doc, cache, rows, xs):
    """Add India as the importer of a group to its file (``doc``: the file of the other reporters, or the skeleton of a group that has none): the reporter, and
    a series for each origin of a lane (main or history) that ends in India and for each of the twelve largest by the last twelve months. ``xs`` is
    {origin: {"x", "xk"}} for the pairs outside the band of India's own pairs. The reporter's ``to`` is the latest month the reading holds for the group (and
    not earlier than the last figure of a series); a series carries ``e12`` and ``eb`` (estimated_shares) where UN Comtrade estimated part of the net weights."""
    first = doc["from"]
    cfrom = cache.meta["window_from"]
    vals, last_figure = comtrade_matrix(rows, first)
    latest = max((m for m, _, _ in rows), default=None)
    last = max(month_index(latest, first) if latest else -1, last_figure)
    lanes = sorted({l["o"] for l in lane_doc["lanes"] if l.get("set") in ("main", "history") and l["d"] == MC.IND and l["o"] != MC.IND})
    lo = max(0, last - MONTHS + 1)
    ranked = sorted(vals, key=lambda p: (-sum(kg for i, kg in vals[p].items() if lo <= i <= last), p))[:BLOC_PARTNERS]
    est = {}
    for (m, grp, p), kg in cache.est.items():
        if grp == g and month_index(m, first) >= 0:
            est.setdefault(p, {})[month_index(m, first)] = kg
    b0 = month_index(f"{lane_doc['y']}-01", first)
    shares = estimated_shares(vals, est, range(lo, last + 1), range(b0, b0 + MONTHS))
    series = []
    for p in lanes + [p for p in ranked if p not in lanes]:
        by_month = vals.get(p)
        if not by_month or len(by_month) < MIN_FIGURES:
            continue
        v = [None] * (max(by_month) + 1)
        for i, kg in by_month.items():
            v[i] = kg_value(kg, DEC)
        s = {"r": MC.IND, "f": "M", "p": p, "v": v}
        if p in xs:
            s.update(xs[p])
        s.update(shares.get(p, {}))
        series.append(s)
    if not series:
        return doc
    to = month_name(first, last)
    info = cache.meta["groups"][g]
    rep = {"r": MC.IND, "f": "M", "s": COMTRADE_SOURCE_ID, "name": COMTRADE_NAME}
    if cfrom != first:
        rep["from"] = cfrom
    rep["to"] = to
    rep["codes"] = list(info["codes"])
    rep["hand"] = True
    released = (cache.meta.get("released") or {}).get(to.replace("-", ""))
    if released:
        rep["upd"] = released[:10]
    rep["read"] = info["read"]
    rep["cover"] = census_cover(pairs_doc, lane_doc, "M", MC.IND)
    doc["reporters"].append(rep)
    doc["series"].extend(series)
    doc["to"] = max(doc["to"], to)
    return doc


def build(root=ROOT):
    """{"files": {name: text}, "checks": text, "notes": [line]} for the tree under ``root``: ``notes`` are lines for the run's output."""
    cache = FC.read_cache(rel(root, "pipeline", "cache", "monthly_comext.csv.gz"), rel(root, "pipeline", "cache", "monthly_comext_meta.json"))
    ccache = FM.read_cache(rel(root, "pipeline", "cache", "monthly_census.csv.gz"), rel(root, "pipeline", "cache", "monthly_census_meta.json"))
    a2 = MC.atlas_a2(root)
    scope = MC.scope(root)
    cscope = MC.census_scope(root) if ccache.rows else {"in": {}, "out": {}}
    vscope = MC.census_volume_scope(root) if ccache.vol else {"in": {}, "out": {}}
    cscope = {"in": {**cscope["in"], **vscope["in"]}, "out": {g: why for g, why in {**cscope["out"], **vscope["out"]}.items() if g not in vscope["in"]}}
    not_domestic = sorted(n for n, info in ccache.files_of("X").items() if info.get("domestic") is not True) if ccache.rows else []
    if not_domestic:
        # the exports of the United States are the domestic exports only: a file read before the reader told them apart counts goods of foreign origin that
        # leave again, and no series is built from it
        cscope = {"in": {}, "out": {**cscope["out"], **{g: NOT_DOMESTIC for g in cscope["in"]}}}
    iscope = MC.census_scope(root, "M") if ccache.imports else {"in": {}, "out": {}}
    tcache = FT.read_cache(rel(root, "pipeline", "cache", "monthly_comtrade.csv.gz"), rel(root, "pipeline", "cache", "monthly_comtrade_meta.json"))
    tscope = MC.comtrade_scope(root, energy_first=False) if tcache.rows else {"in": {}, "out": {}, "first": []}
    lane_docs = {g: load_json(rel(root, "data", "freight", "lanes", f"{g}.json"))
                 for g in sorted(set(scope["in"]) | set(cscope["in"]) | set(iscope["in"]) | set(tscope["in"]))}
    dropped = dict(scope["out"])
    groups = []
    for g in sorted(scope["in"]):
        why = not_ready(cache, g, lane_docs[g]["y"])
        if why:
            dropped[g] = why
        else:
            groups.append(g)
    flows = {}   # the Census's two flows: X the exports of the United States, M its imports
    notes = []   # lines for the run's output: what the build left out and why
    for flow, sc in (("X", cscope), ("M", iscope)):
        rows_by = census_rows_by_group(ccache, flow)
        dropped_f = dict(sc["out"])
        built, converted, foreign = [], {}, {}
        eia_file = rel(root, "pipeline", "cache", "eia_barrels_per_tonne.json")
        bpt, lpg = MC.eia_barrels_per_tonne(eia_file), MC.lpg_density(rel(root, "pipeline", "cache", "us_lpg_volumes.json"))
        for g in sorted(sc["in"]):
            if flow == "X" and g in vscope["in"]:
                rows_by[g], left, how = volume_rows(ccache, g, bpt, lpg, MC.eia_factor_years(eia_file))
                converted[g] = {"conv": MC.VOLUME_GROUPS[g]["conv"], "how": how, "unit": MC.VOLUME_GROUPS[g]["unit"], "periods_without_factor": left}
            why = census_not_ready(ccache, rows_by.get(g, []), g, lane_docs[g]["y"], flow, volume=g in converted)
            if why:
                dropped_f[g] = why
                converted.pop(g, None)
            else:
                built.append(g)
                if flow == "X":
                    foreign[g], left_out = foreign_exports(ccache, g, lane_docs[g]["y"], rows_by[g], bpt, lpg)
                    if left_out:
                        notes.append(left_out)
        flows[flow] = {"rows": rows_by, "dropped": dropped_f, "groups": built, "converted": converted, "foreign": foreign}
    trows = comtrade_rows_by_group(tcache)
    tdropped = dict(tscope["out"])
    tgroups = []
    for g in sorted(tscope["in"]):
        why = comtrade_not_ready(tcache, trows.get(g, []), g, lane_docs[g]["y"])
        if why:
            tdropped[g] = why
        else:
            tgroups.append(g)
    for g in sorted(set(trows) - set(tscope["in"])):
        tdropped.setdefault(g, "the cache holds the group, which is outside the scope")
    base = {g: lane_docs[g]["y"] for g in set(groups) | set(flows["X"]["groups"]) | set(flows["M"]["groups"]) | set(tgroups)}
    baci = baci_sums(rel(root, "pipeline", "cache", "baci_flows.csv.gz"), set(base), base) if base else {}
    records, exact = [], {}
    for g in groups:
        vals, _ = declared_matrix(g, cache, a2)
        asked = {MC.reporter_atlas(r) for c in MC.codes_for(SOURCE, g) for r in cache.meta["reporters"].get(c, [])} - {None}
        recs, ex = checks_for(g, vals, baci, cache.meta["window_from"], base[g], sorted(asked, key=lambda x: (x != MC.BLOC, x)))
        records += recs
        exact.update({(g, r, p): v for (r, p), v in ex.items()})
    band = band_of(records)
    outside = {(p["group"], p["r"], p["p"]) for p in band["pairs_outside"]}
    iso = iso_of_codes(CC.read(rel(root, "pipeline", "cache", "census_country_iso.csv"))) if flows["X"]["groups"] or flows["M"]["groups"] else {}
    for flow in ("X", "M"):
        f = flows[flow]
        f["records"], f["exact"] = [], {}
        for g in f["groups"]:
            _, bases, unmapped, _ = census_matrix(f["rows"][g], iso, ccache.meta["window_from"], base[g])
            rec, ex = census_checks_for(g, bases, unmapped, baci, base[g], flow)
            f["records"].append(rec)
            f["exact"].update({(g, p): v for p, v in ex.items()})
    # the Bureau's two flows share one band: the pairs of both flows are its basis (a group whose figures are estimates is tested against it and does not move it)
    shared = [r for flow in ("X", "M") for r in flows[flow]["records"] if r["group"] not in flows[flow]["converted"]]
    for flow, source in (("X", CENSUS), ("M", CENSUS_IMPORTS)):
        f = flows[flow]
        f["band"] = band_of(f["records"], source, MC.US, basis=shared)
        f["band"]["basis"] = [CENSUS, CENSUS_IMPORTS]
        f["outside"] = {(p["group"], p["p"]) for p in f["band"]["pairs_outside"]}
    trecords, texact = [], {}
    for g in tgroups:
        vals, _ = comtrade_matrix(trows[g], tcache.meta["window_from"])
        rec, ex = comtrade_checks_for(g, vals, baci, tcache.meta["window_from"], base[g])
        trecords.append(rec)
        texact.update({(g, p): v for p, v in ex.items()})
    tband = band_of(trecords, COMTRADE, MC.IND)
    toutside = {(p["group"], p["p"]) for p in tband["pairs_outside"]}
    latest = latest_reported(cache)
    published = CENSUS in MC.PUBLISHED_REPORTERS
    tpublished = COMTRADE in MC.PUBLISHED_REPORTERS
    files = {}
    on = (set(flows["X"]["groups"]) | set(flows["M"]["groups"])) if published else set()
    if tpublished:
        on |= set(tgroups)
    for g in sorted(set(groups) | on):
        pairs_doc = load_json(rel(root, "data", "freight", "pairs", f"{g}.json"))
        if g in groups:
            xs = {(r, p): f for (grp, r, p), f in outside_fields(exact, outside).items() if grp == g}
            doc, _ = build_group(g, lane_docs[g], pairs_doc, cache, a2, xs, latest)
        else:
            doc = census_skeleton(g, lane_docs[g], ccache.meta["window_from"])
        for flow in ("X", "M"):
            f = flows[flow]
            if published and g in f["groups"]:
                cxs = {p: x for (grp, p), x in outside_fields(f["exact"], f["outside"]).items() if grp == g}
                doc = add_census(doc, g, lane_docs[g], pairs_doc, ccache, f["rows"][g], iso, cxs, flow, volume=f["converted"].get(g),
                                 foreign=f.get("foreign", {}).get(g))
        if tpublished and g in tgroups:
            txs = {p: x for (grp, p), x in outside_fields(texact, toutside).items() if grp == g}
            doc = add_comtrade(doc, g, lane_docs[g], pairs_doc, tcache, trows[g], txs)
        if doc["series"]:
            files[f"{g}.json"] = dump(doc)
    names = sorted(n[:-5] for n in files)
    files["index.json"] = dump({"groups": names, "to": max((json.loads(files[f"{g}.json"])["to"] for g in names), default=None)})
    checks = {"from": cache.meta["window_from"], "scope": {"min_lanes": MC.MIN_LANES, "built": groups, "dropped": [{"group": g, "reason": dropped[g]} for g in sorted(dropped)]},
              "band": band}

    def census_part(flow, rows):
        f = flows[flow]
        part = {"from": ccache.meta["window_from"], "published": published,
                "scope": {"min_lanes": MC.MIN_LANES_US, "built": f["groups"], "dropped": [{"group": g, "reason": f["dropped"][g]} for g in sorted(f["dropped"])]},
                "band": f["band"]}
        if f["converted"]:
            part["volume"] = {g: f["converted"][g] for g in sorted(f["converted"])}
        if flow == "X" and not_domestic:
            part["not_domestic"] = not_domestic
        return part if rows else None

    comtrade = None
    if tcache.rows:
        comtrade = {"from": tcache.meta["window_from"], "published": tpublished, "by": tcache.meta.get("by"),
                    "scope": {"min_lanes": MC.MIN_LANES_IND, "built": tgroups, "dropped": [{"group": g, "reason": tdropped[g]} for g in sorted(tdropped)]},
                    "band": tband}
    return {"files": files, "notes": notes,
            "checks": dump_checks(checks, records, census_part("X", ccache.rows), flows["X"]["records"],
                                  census_part("M", ccache.imports), flows["M"]["records"], comtrade, trecords)}


def dump_checks(head, records, census=None, census_records=(), imports=None, import_records=(), comtrade=None, comtrade_records=()):
    """The comparison file: the head as compact JSON, one line for each record (the file is read by people and by git). The Census part, when
    there is one, follows with its own head and records (the exports of the United States under "census", its imports under "census_imports"), then India's
    under "comtrade"."""
    lines = ["{"]
    for k, v in head.items():
        lines.append(f'{json.dumps(k)}: {dump(v)},')
    lines.append('"records": [')
    lines.append(",\n".join(dump(r) for r in records))
    lines.append("]")
    for key, part, recs in (("census", census, census_records), ("census_imports", imports, import_records), ("comtrade", comtrade, comtrade_records)):
        if part is None:
            continue
        lines[-1] += ","
        lines.append(f'"{key}": {{')
        for k, v in part.items():
            lines.append(f'{json.dumps(k)}: {dump(v)},')
        lines.append('"records": [')
        lines.append(",\n".join(dump(r) for r in recs))
        lines.append("]")
        lines.append("}")
    lines.append("}")
    return "\n".join(lines)


TEMP = ".tmp"   # the suffix of a file being written: never ".json", which the validators, the guard and the site read


def write_whole(path, text):
    """Write ``text`` to ``path`` through a temporary file of the same folder and os.replace: the file is always the earlier one or the new one."""
    tmp = path + TEMP
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    os.replace(tmp, path)


def write(result, out_dir, checks_path):
    """Write the group files, then the index (which names them), then the comparison file, then remove the files of groups that are no more. Each file is
    written whole, so that a run killed at any point leaves every .json file whole. A temporary file left by an earlier run that was killed is removed
    first."""
    os.makedirs(out_dir, exist_ok=True)
    files = result["files"]
    for name in os.listdir(out_dir):
        if name.endswith(TEMP):
            os.remove(os.path.join(out_dir, name))
    if os.path.exists(checks_path + TEMP):
        os.remove(checks_path + TEMP)
    for name in sorted(files, key=lambda n: n == "index.json"):
        write_whole(os.path.join(out_dir, name), files[name])
    write_whole(checks_path, result["checks"])
    for name in os.listdir(out_dir):
        if name.endswith(".json") and name not in files:
            os.remove(os.path.join(out_dir, name))


def same(a, b):
    """Whether two files exist and hold the same bytes."""
    if not (os.path.exists(a) and os.path.exists(b)):
        return False
    with open(a, "rb") as f, open(b, "rb") as g:
        return f.read() == g.read()


def differences(out_dir, checks_path, tracked_dir, tracked_checks):
    """What differs between two sets of files (a folder of group files and the comparison file): a list of names."""
    diff = []
    have = lambda d: {n for n in os.listdir(d) if n.endswith(".json")} if os.path.isdir(d) else set()  # noqa: E731
    for name in sorted(have(out_dir) | have(tracked_dir)):
        a, b = os.path.join(out_dir, name), os.path.join(tracked_dir, name)
        if not same(a, b):
            diff.append(name)
    if not same(checks_path, tracked_checks):
        diff.append(os.path.basename(tracked_checks))
    return diff


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--root", default=ROOT, help="the tree to read (and write, unless --out is given)")
    ap.add_argument("--out", default=None, help="folder of the group files (default: data/freight/lanes-monthly under --root)")
    ap.add_argument("--checks", default=None, help="the comparison file (default: pipeline/cache/monthly_trade_checks.json under --root)")
    ap.add_argument("--check", action="store_true", help="rebuild into a temporary folder and compare with the tracked files")
    args = ap.parse_args(argv)
    out = args.out or rel(args.root, "data", "freight", "lanes-monthly")
    checks = args.checks or rel(args.root, "pipeline", "cache", "monthly_trade_checks.json")
    result = build(args.root)
    parsed = json.loads(result["checks"])
    unnamed = MC.unnamed_groups(parsed)
    not_domestic = (parsed.get("census") or {}).get("not_domestic")
    if not_domestic:
        print(f"no export series of the United States: {len(not_domestic)} export files of the cache were read before the domestic exports were told apart; read them again")
    for line in result["notes"]:
        print(line)
    if unnamed:
        print("outside the band, or without a ratio, with the general statement (no row in monthly_codes.EXCEPTIONS): " + MC.unnamed_text(unnamed))
    if args.check:
        with tempfile.TemporaryDirectory() as tmp:
            write(result, os.path.join(tmp, "lanes-monthly"), os.path.join(tmp, "monthly_trade_checks.json"))
            diff = differences(os.path.join(tmp, "lanes-monthly"), os.path.join(tmp, "monthly_trade_checks.json"), out, checks)
        if diff:
            print("the tracked files differ from a rebuild: " + ", ".join(diff))
            return 1
        print(f"{len(result['files'])} files and the comparison file are what a rebuild gives")
        return 0
    write(result, out, checks)
    print(f"wrote {len(result['files'])} files to {out} ({sum(len(t) for t in result['files'].values())} bytes) and {checks}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
